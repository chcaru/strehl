//! The text that a rule's trial runs: the rule, with every branch of it taken.
//!
//! A trial that asks the rule as it is meets only what its own few pixels and its one plane
//! lead to. `if h.plane > 100.0 { ... }` would pass as the cheapest rule there is. So the
//! trial's own text is told, at every `if` and `switch`, which side to go: each pixel of a
//! group goes one of the [`Way`]s through the text, and together the ways come to every
//! line that can be reached. The card runs the pixels of a group side by side and waits for
//! the longest, so no side is told as free. The questions themselves are still worked out,
//! for they can be what is dear.
//!
//! What it tells is no upper bound. Sums on a side take as long for one pixel as for a whole
//! group, but where only one pixel of 32 goes through memory the card moves a 32nd of the
//! data: such lines were told up to six times too cheap, and 32 times is the worst.
use std::collections::{BTreeMap, BTreeSet};

use naga::{
    BinaryOperator, Block, Expression, Function, Handle, Literal, Module, Range, Span, Statement,
    SwitchValue,
};

/// The most ways: as many as the pixels that this card runs side by side.
pub(super) const MOST: usize = 32;
/// The word of `rule.wgsl` that says which way a pixel goes: one bit, or none outside a trial.
const WAYS: &str = "rule_ways";

/// Where a list of lines ends, the best for what follows last.
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
enum Goes {
    Return,
    /// Out of the `switch` around it.
    Break,
    On,
}

/// One way through a text: the side taken at each branch, by its number, where it is
/// another than the usual one.
#[derive(Clone, Debug)]
struct Way {
    sides: BTreeMap<usize, usize>,
    /// The ways through called functions that it goes, by their place among that one's ways.
    calls: BTreeSet<(Handle<Function>, usize)>,
    goes: Goes,
}

/// The branches of all functions, in the order in which they are come to.
#[derive(Default)]
struct Branches {
    /// The usual side of each.
    usual: Vec<usize>,
    /// The ways through each function, the usual one first.
    ways: BTreeMap<Handle<Function>, Vec<Way>>,
}

impl Branches {
    fn new_branch(&mut self) -> usize {
        self.usual.push(0);
        self.usual.len() - 1
    }

    /// The ways on from a branch of these sides, each with its number. The usual side is one
    /// that what follows is reached by, if there is one.
    fn at(&mut self, branch: usize, sides: Vec<(usize, Vec<Way>)>) -> (Goes, Vec<Way>) {
        let best = sides.iter().map(|(i, ways)| (ways[0].goes, *i)).max();
        let (goes, usual) = best.unwrap_or((Goes::On, 0));
        self.usual[branch] = usual;
        let mut others = Vec::new();
        for (i, ways) in sides {
            let known = usize::from(i == usual);
            others.extend(ways.into_iter().skip(known).map(|mut way| {
                if i != usual {
                    way.sides.insert(branch, i);
                }
                way
            }));
        }
        (goes, others)
    }

    /// The ways through `block`, the usual one first. `None` where they are over [`MOST`].
    fn through(&mut self, block: &Block) -> Option<Vec<Way>> {
        let mut all = vec![Way {
            sides: BTreeMap::new(),
            calls: BTreeSet::new(),
            goes: Goes::On,
        }];
        for statement in block.iter() {
            let (goes, others) = match statement {
                Statement::If { accept, reject, .. } => {
                    let branch = self.new_branch();
                    let sides = vec![(0, self.through(accept)?), (1, self.through(reject)?)];
                    self.at(branch, sides)
                }
                Statement::Switch { cases, .. } => {
                    let branch = self.new_branch();
                    let mut sides = Vec::new();
                    // `case 1, 2` is written as an empty case that falls into the next.
                    let real = |c: &(usize, &naga::SwitchCase)| !c.1.fall_through;
                    for (i, case) in cases.iter().enumerate().filter(real) {
                        let mut ways = self.through(&case.body)?;
                        for way in &mut ways {
                            if way.goes == Goes::Break {
                                way.goes = Goes::On;
                            }
                        }
                        sides.push((i, ways));
                    }
                    self.at(branch, sides)
                }
                Statement::Block(b) => {
                    let mut ways = self.through(b)?;
                    (ways.remove(0).goes, ways)
                }
                Statement::Call { function, .. } => {
                    let ways = self.ways.get(function).into_iter().flatten().enumerate();
                    let on = |(i, way): (usize, &Way)| {
                        let mut way = way.clone();
                        way.goes = Goes::On;
                        way.calls.insert((*function, i));
                        way
                    };
                    // One that went this way through the last call goes it here too.
                    let new = |(i, _): &(usize, &Way)| {
                        let went =
                            |w: &Way| w.goes == Goes::On && w.calls.contains(&(*function, *i));
                        !all.iter().any(went)
                    };
                    (Goes::On, ways.skip(1).filter(new).map(on).collect())
                }
                Statement::Return { .. } => (Goes::Return, Vec::new()),
                Statement::Break => (Goes::Break, Vec::new()),
                _ => continue,
            };
            // What nobody reaches is only numbered.
            if all[0].goes != Goes::On {
                continue;
            }
            // A way that goes on can take another side here too, if it has not chosen here yet.
            let before = all.len();
            let mut joined = vec![false; before];
            for other in others {
                let free = (1..before).find(|&i| {
                    !joined[i]
                        && all[i].goes == Goes::On
                        && all[i].sides.keys().all(|k| !other.sides.contains_key(k))
                });
                match free {
                    Some(i) => {
                        joined[i] = true;
                        all[i].sides.extend(other.sides);
                        all[i].calls.extend(other.calls);
                        all[i].goes = other.goes;
                    }
                    None => all.push(other),
                }
            }
            if all.len() > MOST {
                return None;
            }
            for (i, way) in all[..before].iter_mut().enumerate() {
                if !joined[i] && way.goes == Goes::On {
                    way.goes = goes;
                }
            }
        }
        Some(all)
    }
}

/// Every branch of a block told which side to go, by the pixel's bit.
struct Told<'a> {
    branches: &'a Branches,
    ways: &'a [Way],
    word: Handle<naga::GlobalVariable>,
    next: usize,
}

impl Told<'_> {
    /// The ways that take `side` at `branch`, a bit for each.
    fn mask(&self, branch: usize, side: usize) -> u32 {
        let usual = self.branches.usual[branch];
        let takes = |way: &Way| way.sides.get(&branch).copied().unwrap_or(usual) == side;
        let bits = self.ways.iter().enumerate().filter(|(_, w)| takes(w));
        bits.fold(0, |all, (i, _)| all | 1 << i)
    }

    fn block(&mut self, expressions: &mut naga::Arena<Expression>, block: &mut Block) {
        let mut out = Block::with_capacity(block.len());
        for (mut statement, span) in std::mem::take(block).span_into_iter() {
            let mut line = Line {
                expressions: &mut *expressions,
                out: &mut out,
            };
            match &mut statement {
                Statement::If {
                    condition,
                    accept,
                    reject,
                } => {
                    let branch = self.next;
                    self.next += 1;
                    let (word, told) = line.word(self.word);
                    let yes = line.bit(word, self.mask(branch, 0));
                    *condition = line.select(told, yes, *condition);
                    self.block(expressions, accept);
                    self.block(expressions, reject);
                }
                Statement::Switch { selector, cases } => {
                    let branch = self.next;
                    self.next += 1;
                    let (word, told) = line.word(self.word);
                    let as_number = |value: &SwitchValue| match *value {
                        SwitchValue::I32(v) => Some((i64::from(v), Literal::I32(v))),
                        SwitchValue::U32(v) => Some((i64::from(v), Literal::U32(v))),
                        SwitchValue::Default => None,
                    };
                    let taken: Vec<i64> = cases
                        .iter()
                        .filter_map(|c| as_number(&c.value).map(|v| v.0))
                        .collect();
                    let signed = cases.iter().any(|c| matches!(c.value, SwitchValue::I32(_)));
                    let free = (0..).find(|v| !taken.contains(v)).unwrap_or(0);
                    let other = match signed {
                        true => Literal::I32(free as i32),
                        false => Literal::U32(free as u32),
                    };
                    // One of no case but the default goes that way whatever it asks.
                    if !taken.is_empty() {
                        let mut to = line.known(other);
                        for (side, case) in cases.iter().enumerate() {
                            if let Some((_, value)) = as_number(&case.value) {
                                let here = line.bit(word, self.mask(branch, side));
                                let value = line.known(value);
                                to = line.select(here, value, to);
                            }
                        }
                        *selector = line.select(told, to, *selector);
                    }
                    for case in cases {
                        self.block(expressions, &mut case.body);
                    }
                }
                Statement::Block(b) => self.block(expressions, b),
                _ => {}
            }
            out.push(statement, span);
        }
        *block = out;
    }
}

/// Where new steps are written, just before a branch.
struct Line<'a> {
    expressions: &'a mut naga::Arena<Expression>,
    out: &'a mut Block,
}

impl Line<'_> {
    fn known(&mut self, value: Literal) -> Handle<Expression> {
        self.expressions
            .append(Expression::Literal(value), Span::UNDEFINED)
    }

    fn step(&mut self, step: Expression) -> Handle<Expression> {
        let made = self.expressions.append(step, Span::UNDEFINED);
        let made_here = Statement::Emit(Range::new_from_bounds(made, made));
        self.out.push(made_here, Span::UNDEFINED);
        made
    }

    /// The pixel's word, and whether it is told anything.
    fn word(
        &mut self,
        of: Handle<naga::GlobalVariable>,
    ) -> (Handle<Expression>, Handle<Expression>) {
        let pointer = self
            .expressions
            .append(Expression::GlobalVariable(of), Span::UNDEFINED);
        let word = self.step(Expression::Load { pointer });
        (word, self.any(word))
    }

    fn any(&mut self, left: Handle<Expression>) -> Handle<Expression> {
        let right = self.known(Literal::U32(0));
        self.step(Expression::Binary {
            op: BinaryOperator::NotEqual,
            left,
            right,
        })
    }

    fn bit(&mut self, left: Handle<Expression>, mask: u32) -> Handle<Expression> {
        let right = self.known(Literal::U32(mask));
        let both = self.step(Expression::Binary {
            op: BinaryOperator::And,
            left,
            right,
        });
        self.any(both)
    }

    fn select(
        &mut self,
        condition: Handle<Expression>,
        accept: Handle<Expression>,
        reject: Handle<Expression>,
    ) -> Handle<Expression> {
        self.step(Expression::Select {
            condition,
            accept,
            reject,
        })
    }
}

/// `module`, a rule in front of the engine's lines, with every branch of the functions that
/// `own` names taken by one pixel of a group or another; and how many ways there are. `None`
/// where there is no branch: the rule is its own trial. An error is the number of ways that
/// were too many.
pub(super) fn every_branch(
    module: &mut Module,
    own: impl Fn(Handle<Function>) -> bool,
) -> Result<Option<u32>, String> {
    let mut branches = Branches::default();
    let own: Vec<_> = module
        .functions
        .iter()
        .map(|(f, _)| f)
        .filter(|f| own(*f))
        .collect();
    // Callees come before their callers in a module that was read.
    for &f in &own {
        let ways = branches.through(&module.functions[f].body).ok_or_else(|| {
            format!(
                "the rule has too many branches: its trial takes each of them, and {MOST} ways \
                 through the text are the most. Write some of them with select(), or work it out in \
                 the array that you hand in"
            )
        })?;
        branches.ways.insert(f, ways);
    }
    let name = |f: &&Handle<Function>| module.functions[**f].name.as_deref() == Some("bounds");
    let ways = own.iter().find(name).and_then(|f| branches.ways.get(f));
    let ways = ways.cloned().unwrap_or_default();
    if branches.usual.is_empty() {
        return Ok(None);
    }
    let word = module
        .global_variables
        .iter()
        .find(|(_, v)| v.name.as_deref() == Some(WAYS))
        .map(|(word, _)| word)
        .ok_or("rule.wgsl without its word for the trial")?;
    let mut told = Told {
        branches: &branches,
        ways: &ways,
        word,
        next: 0,
    };
    for f in own {
        let made = &mut module.functions[f];
        let mut body = std::mem::take(&mut made.body);
        told.block(&mut made.expressions, &mut body);
        made.body = body;
    }
    Ok(Some(ways.len() as u32))
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::rule::Rule;

    fn module(text: &str) -> Module {
        naga::front::wgsl::parse_str(&format!("struct Here {{ plane: f32 }}\n{text}")).unwrap()
    }

    /// Goes one way through `block` and notes the calls, stores and returns that it comes to by
    /// their places in the text, with those of the functions it is in. Its own count of the
    /// branches: nothing of [`Branches`] but the sides.
    fn go(
        module: &Module,
        firsts: &BTreeMap<Handle<Function>, usize>,
        block: &Block,
        next: &mut usize,
        side: &dyn Fn(usize) -> usize,
        live: bool,
        seen: &mut BTreeSet<usize>,
    ) -> Goes {
        let mut goes = Goes::On;
        for (statement, span) in block.span_iter() {
            let here = live && goes == Goes::On;
            let mut inner = |b: &Block, taken: bool, next: &mut usize| {
                go(module, firsts, b, next, side, here && taken, seen)
            };
            let ends = match statement {
                Statement::If { accept, reject, .. } => {
                    let to = side(*next);
                    *next += 1;
                    let a = inner(accept, to == 0, next);
                    let b = inner(reject, to == 1, next);
                    if to == 0 { a } else { b }
                }
                Statement::Switch { cases, .. } => {
                    let mut to = side(*next);
                    *next += 1;
                    while cases[to].fall_through {
                        to += 1;
                    }
                    let mut ends = Goes::On;
                    for (i, case) in cases.iter().enumerate() {
                        let one = inner(&case.body, to == i, next);
                        if to == i && one == Goes::Return {
                            ends = one;
                        }
                    }
                    ends
                }
                Statement::Block(b) => inner(b, true, next),
                Statement::Call { function, .. } if here => {
                    seen.insert(span.to_range().unwrap().start);
                    let mut next = firsts[function];
                    let body = &module.functions[*function].body;
                    go(module, firsts, body, &mut next, side, true, seen);
                    Goes::On
                }
                Statement::Return { .. } => Goes::Return,
                Statement::Break => Goes::Break,
                _ => Goes::On,
            };
            if here
                && matches!(
                    statement,
                    Statement::Return { .. } | Statement::Store { .. }
                )
            {
                seen.extend(span.to_range().map(|s| s.start));
            }
            if goes == Goes::On {
                goes = ends;
            }
        }
        goes
    }

    /// The ways of `text`, which together come to each `mark` of it, and to no `dead` one.
    fn ways(text: &str) -> usize {
        // A mark is a store to `m`.
        let text = text
            .replace("mark;", "m = m * 2.0;")
            .replace("dead;", "m = m * 3.0;");
        let module = module(&text);
        let mut branches = Branches::default();
        let (mut firsts, mut last) = (BTreeMap::new(), None);
        for (f, made) in module.functions.iter() {
            firsts.insert(f, branches.usual.len());
            let ways = branches.through(&made.body).expect("few ways");
            branches.ways.insert(f, ways);
            last = Some(f);
        }
        let bounds = last.unwrap();
        let mut seen = BTreeSet::new();
        for way in &branches.ways[&bounds] {
            let side = |b: usize| way.sides.get(&b).copied().unwrap_or(branches.usual[b]);
            let body = &module.functions[bounds].body;
            go(
                &module,
                &firsts,
                body,
                &mut firsts[&bounds].clone(),
                &side,
                true,
                &mut seen,
            );
        }
        let head = "struct Here { plane: f32 }\n".len();
        let reached = |word: &str| {
            let at = text.match_indices(word).map(|(i, _)| i + head);
            at.map(|i| seen.contains(&i)).collect::<Vec<_>>()
        };
        assert!(reached("m = m * 2.0").iter().all(|r| *r), "{text}");
        assert!(reached("m = m * 3.0").iter().all(|r| !*r), "{text}");
        branches.ways[&bounds].len()
    }

    fn inside(body: &str) -> String {
        format!("fn bounds(h: Here) -> vec2f {{ var m = h.plane;\n{body}\nreturn vec2f(m); }}")
    }

    #[test]
    fn the_ways_together_come_to_every_line() {
        assert_eq!(ways(&inside("mark;")), 1);
        assert_eq!(ways(&inside("if m > 3.0 { mark; }")), 2);
        // One after the other: one more way goes the other side at all of them.
        let row = "if m > 3.0 { mark; } else { mark; }\n".repeat(40);
        assert_eq!(ways(&inside(&row)), 2);
        // Each in the one before: a way for each.
        let deep = "if m > 3.0 { mark; ".repeat(10) + &"}".repeat(10);
        assert_eq!(ways(&inside(&deep)), 11);
        let chain = "if m == 1.0 { mark; } else ".repeat(9) + "{ mark; }";
        assert_eq!(ways(&inside(&chain)), 10);
        // The side that ends is not the usual one; what follows an end is dead.
        assert_eq!(
            ways(&inside("if m > 3.0 { mark; return vec2f(1.0); } mark;")),
            2
        );
        assert_eq!(
            ways(&inside(
                "if m > 3.0 { mark; } else { mark; return vec2f(1.0); } mark;"
            )),
            2
        );
        let ends =
            "if m > 1.0 { mark; return vec2f(1.0); } else { mark; return vec2f(2.0); } dead;";
        assert_eq!(ways(&inside(ends)), 2);
        // One way that ended cannot take the next branch as well.
        let two = "if m > 1.0 { mark; return vec2f(1.0); }\n".repeat(3) + "mark;";
        assert_eq!(ways(&inside(&two)), 4);
        assert_eq!(
            ways(&inside(
                "let a = m > 1.0 && m < 3.0 || m == 7.0; if a { mark; }"
            )),
            2
        );
    }

    #[test]
    fn a_switch_and_its_break_are_ways_too() {
        let cases = "switch i32(m) { case 1, 2: { mark; } case 5: { mark;
            if m > 2.0 { mark; break; } mark; }
            default: { mark; } } mark;";
        assert_eq!(ways(&inside(cases)), 4);
        let ends =
            "switch i32(m) { case 1, 2: { mark; return vec2f(1.0); } default: { mark; } } mark;";
        assert_eq!(ways(&inside(ends)), 2);
        let breaks = "switch i32(m) { case 1: {
            if m > 2.0 { mark; return vec2f(0.0); } else { mark; break; }
            dead; } default: { return vec2f(3.0); } } mark;";
        assert_eq!(ways(&inside(breaks)), 3);
        assert_eq!(
            ways(&inside("switch i32(m) { default: { mark; } } mark;")),
            1
        );
    }

    #[test]
    fn a_function_is_gone_through_wherever_it_is_called() {
        let f = "fn f(a: f32) -> f32 { var m = a;
            if m > 9.0 { mark; if m > 11.0 { mark; } } return m; }\n";
        // Fifty calls in a row are gone through by the same two other ways.
        let row = "m = f(m);\n".repeat(50);
        assert_eq!(ways(&(f.to_owned() + &inside(&row))), 3);
        // A call on a side: that side with each way of the function's.
        assert_eq!(
            ways(&(f.to_owned() + &inside("if m > 1.0 { m = f(m); mark; }"))),
            4
        );
        let both = "if m > 1.0 { m = f(m); mark; } else { m = f(m) + 1.0; mark; }";
        assert_eq!(ways(&(f.to_owned() + &inside(both))), 6);
        let g = "fn g(a: f32) -> f32 { var m = f(a); if m > 2.0 { mark; } return m + f(m); }\n";
        assert_eq!(ways(&(f.to_owned() + g + &inside("m = g(m) + f(m);"))), 3);
    }

    #[test]
    fn a_text_of_too_many_branches_is_refused() {
        let deep = |n: usize| "if m > 3.0 { m += 1.0; ".repeat(n) + &"}".repeat(n);
        let read = |n| Rule::read(&inside(&deep(n)), &[]);
        let rule = read(MOST - 1).unwrap();
        assert_eq!(rule.trial.unwrap().1 as usize, MOST);
        assert!(read(MOST).unwrap_err().contains("too many branches"));
        // Without a branch the rule is its own trial.
        assert!(Rule::read(&inside(""), &[]).unwrap().trial.is_none());
    }
}
