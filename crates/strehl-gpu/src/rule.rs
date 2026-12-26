//! A rule for one kept window: a few lines of WGSL from outside this program,
//! read and checked here before any plane is. Off unless one is given
//! (`strehl window --rule`); the record is
//! `experiments/agent-toolbox-build/s3/README.md`.
//!
//! # What a rule is
//!
//! A text with one or more of four functions, of which `bounds` is built:
//!
//! ```wgsl
//! // Only planes within 4 of the leading one may set the darkest value.
//! fn bounds(h: Here) -> vec2f {
//!     return vec2f(step(abs(h.plane - field(NEAR, h)), 4.0), 1.0);
//! }
//! ```
//!
//! # What the check is for
//!
//! The text may be a stranger's. It is first read alone, in front of nothing
//! but `Here`, `field` and the names of the handed-in arrays, so that every
//! other word of the engine is unknown to it, and a message names the line that
//! was typed. Then it is walked: no loop, no buffer, no shared memory, and no
//! more than [`MOST_WORK`] steps on all its paths together, so that every rule
//! ends. Only then is it compiled in front of the engine's own lines. A rule can
//! make a bad picture of its window; it reaches no file and no other memory.
use std::collections::{BTreeMap, BTreeSet};

use naga::valid::{Capabilities, ValidationFlags, Validator};
use naga::{Expression, Handle, Statement, TypeInner};

use crate::{SHADER, strict};

const KERNELS: &str = include_str!("rule.wgsl");
/// The kernels of `rule.wgsl`, in the order of [`crate::Kernel`]'s last four.
pub(crate) const ENTRY_POINTS: [&str; 4] = ["rule_start", "rule_hull", "rule_join", "rule_clamp"];
/// What a rule is told of the pixel it is asked about, all in one kind of number.
const HERE: &str = "struct Here { plane: f32, x: f32, y: f32, size: f32 }\n";
/// `field` as the check reads it: the real one is in `rule.wgsl`.
const STUB: &str = "fn field(name: u32, h: Here) -> f32 { return h.x + f32(name); }\n";
/// The words that begin the part of `fold.wgsl` which a rule's kernels do not need.
const HEAD_ENDS: &str = "// consts layout:";
/// The functions of a rule, those built, and how each is written.
const FUNCTIONS: [(&str, bool, &str); 4] = [
    ("bounds", true, "fn bounds(h: Here) -> vec2f"),
    ("vote", false, ""),
    ("give", false, ""),
    ("share", false, ""),
];

/// The longest text, in bytes.
pub const MOST_TEXT: usize = 64 << 10;
/// The most arrays that can be handed in.
pub const MOST_ARRAYS: usize = 8;
/// The most work a rule may ask for at one pixel of one plane: every step of
/// every branch counted once for each number it makes, a root, a power or a
/// sine as 16, a division as 4 and a read of an array as 8.
pub const MOST_WORK: u64 = 4000;
/// The largest table a rule may write down, in bytes.
const MOST_TABLE: u32 = 4096;

/// A rule that was read and may run.
#[derive(Clone, Debug)]
pub struct Rule {
    pub text: String,
    /// Which of the four functions it has.
    pub functions: Vec<&'static str>,
    /// The handed-in arrays' names, as handed in.
    pub arrays: Vec<String>,
    /// Whether it asks which plane it is shown. A placebo of one that does not
    /// is the rule itself.
    pub reads_plane: bool,
    /// The work it asks for at a pixel at most, as [`MOST_WORK`] counts.
    pub work: u64,
    pub(crate) words: Vec<u32>,
}

/// The engine's own text that a rule is compiled with, for a record to name.
pub fn engine_text() -> String {
    format!("{HERE}{}{KERNELS}", head())
}

fn head() -> &'static str {
    let end = SHADER.find(HEAD_ENDS).expect("fold.wgsl's head");
    &SHADER[..end]
}

/// The word by which a text reads the array `name`.
pub fn word_of(name: &str) -> String {
    name.to_ascii_uppercase()
}

fn names_of(arrays: &[String]) -> String {
    arrays
        .iter()
        .enumerate()
        .map(|(i, name)| format!("const {}: u32 = {i}u;\n", word_of(name)))
        .collect()
}

/// One word or sign of a text, and where it begins.
#[derive(Clone, Copy, Debug)]
struct Token<'a> {
    text: &'a str,
    at: usize,
}

impl Token<'_> {
    fn is_word(&self) -> bool {
        self.text
            .starts_with(|c: char| c.is_alphabetic() || c == '_')
    }
}

/// The words and signs of `text` without its comments, or where one that is
/// never closed begins.
fn tokens(text: &str) -> Result<Vec<Token<'_>>, usize> {
    let mut out = Vec::new();
    let mut at = 0;
    while let Some(c) = text[at..].chars().next() {
        let rest = &text[at..];
        if rest.starts_with("//") {
            at += rest.find(line_ends).unwrap_or(rest.len());
        } else if rest.starts_with("/*") {
            let (from, mut deep) = (at, 0);
            loop {
                let rest = &text[at..];
                if rest.starts_with("/*") {
                    deep += 1;
                    at += 2;
                } else if rest.starts_with("*/") {
                    deep -= 1;
                    at += 2;
                } else {
                    at += rest.chars().next().ok_or(from)?.len_utf8();
                }
                if deep == 0 {
                    break;
                }
            }
        } else if c.is_alphanumeric() || c == '_' {
            let end = rest.find(|c: char| !(c.is_alphanumeric() || c == '_'));
            let text = &rest[..end.unwrap_or(rest.len())];
            out.push(Token { text, at });
            at += text.len();
        } else {
            if !c.is_whitespace() {
                let text = &rest[..c.len_utf8()];
                out.push(Token { text, at });
            }
            at += c.len_utf8();
        }
    }
    Ok(out)
}

/// The characters at which WGSL ends a line, and with it a `//` comment.
fn line_ends(c: char) -> bool {
    matches!(
        c,
        '\n' | '\u{b}' | '\u{c}' | '\r' | '\u{85}' | '\u{2028}' | '\u{2029}'
    )
}

/// `why`, with the line of the text it is about.
fn at_line(text: &str, at: usize, why: &str) -> String {
    let Some(before) = text.get(..at).filter(|_| at < text.len()) else {
        return format!("at the end of the text: {why}");
    };
    let line = before.matches('\n').count();
    let typed = text.lines().nth(line).unwrap_or_default().trim();
    let typed: String = typed.chars().take(120).collect();
    format!("line {}: {why}\n    {typed}", line + 1)
}

impl Rule {
    /// Read and check `text`, which may read the arrays `arrays` (each by its
    /// name in capitals). An error is one or more plain sentences, with the
    /// line where there is one.
    pub fn read(text: &str, arrays: &[String]) -> Result<Self, String> {
        // The compiler goes as deep as the text is nested, 200 deep at most: on
        // a stack of its own that cannot end the program.
        std::thread::scope(|s| {
            std::thread::Builder::new()
                .stack_size(64 << 20)
                .spawn_scoped(s, || Self::read_here(text, arrays))
                .map_err(|e| format!("the text was not read: {e}"))?
                .join()
                .unwrap_or_else(|_| Err("the shader compiler gave up on this text".into()))
        })
    }

    fn read_here(text: &str, arrays: &[String]) -> Result<Self, String> {
        if text.len() > MOST_TEXT {
            return Err(format!(
                "the text has {} bytes, and {MOST_TEXT} are the most",
                text.len()
            ));
        }
        let read = tokens(text).map_err(|at| at_line(text, at, "this comment is never closed"))?;
        names_allowed(arrays)?;
        words_allowed(text, &read, arrays)?;

        // Alone, so that nothing of the engine's is known to it.
        let alone = format!("{text}\n{HERE}{STUB}{}", names_of(arrays));
        let module = naga::front::wgsl::parse_str(&alone).map_err(|e| {
            let at = e.location(&alone).map_or(text.len(), |l| l.offset as usize);
            at_line(text, at, e.message())
        })?;
        let info = Validator::new(ValidationFlags::all(), Capabilities::empty())
            .validate(&module)
            .map_err(|e| {
                let at = e.location(&alone).map_or(text.len(), |l| l.offset as usize);
                let mut why = e.as_inner().to_string();
                let mut source = std::error::Error::source(e.as_inner());
                while let Some(s) = source {
                    why = format!("{why}: {s}");
                    source = s.source();
                }
                at_line(text, at, &why)
            })?;
        let walk = Walk {
            text,
            module: &module,
            info: &info,
        };
        // The words said so already: here the compiler's own account of it.
        if !(module.global_variables.is_empty()
            && module.entry_points.is_empty()
            && module.overrides.is_empty())
        {
            return Err("a rule has functions, tables and names only".into());
        }
        let functions = walk.functions(&read)?;
        let (work, reads_plane) = walk.all(&functions)?;

        let whole = format!("{text}\n{HERE}{}{}{KERNELS}", names_of(arrays), head());
        let (words, _) = strict::compile_restricted(&whole)
            .map_err(|e| format!("the text does not compile with the engine's: {e}"))?;
        Ok(Self {
            text: text.to_owned(),
            functions: functions.into_iter().map(|(name, _)| name).collect(),
            arrays: arrays.to_vec(),
            reads_plane,
            work,
            words,
        })
    }
}

/// Every word of the engine's text that a rule stands before, but for the four
/// functions, which it asks for.
fn engine_words() -> BTreeSet<String> {
    let text = engine_text();
    let read = tokens(&text).unwrap_or_default();
    let ours = |t: &&Token<'_>| t.is_word() && FUNCTIONS.iter().all(|f| f.0 != t.text);
    read.iter()
        .filter(ours)
        .map(|t| t.text.to_owned())
        .collect()
}

fn names_allowed(arrays: &[String]) -> Result<(), String> {
    if arrays.len() > MOST_ARRAYS {
        return Err(format!(
            "{} arrays are handed in, and {MOST_ARRAYS} are the most",
            arrays.len()
        ));
    }
    let taken = engine_words();
    let mut seen = BTreeSet::new();
    for name in arrays {
        let plain = |c: char| c.is_ascii_lowercase() || c.is_ascii_digit() || c == '_';
        if !name.starts_with(|c: char| c.is_ascii_lowercase()) || !name.chars().all(plain) {
            return Err(format!(
                "an array's name is small letters, figures and _, as in near: {name:?}"
            ));
        }
        if name.ends_with('_') || name.contains("__") || taken.contains(&word_of(name)) {
            return Err(format!(
                "the array {name:?} needs another name: that one is taken"
            ));
        }
        if !seen.insert(name) {
            return Err(format!("the array {name:?} is handed in twice"));
        }
    }
    Ok(())
}

/// What can be told from the words alone.
fn words_allowed(text: &str, read: &[Token<'_>], arrays: &[String]) -> Result<(), String> {
    let refuse = |t: &Token<'_>, why: &str| Err(at_line(text, t.at, why));
    let words: Vec<String> = arrays.iter().map(|a| word_of(a)).collect();
    let handed = match words.is_empty() {
        true => "no array was handed in".to_owned(),
        false => format!("handed in: {}", words.join(", ")),
    };
    let taken = engine_words();
    let mut deep = 0i32;
    for (i, t) in read.iter().enumerate() {
        let next = read.get(i + 1);
        match t.text {
            "{" => deep += 1,
            "}" => deep -= 1,
            "@" => {
                return refuse(
                    t,
                    "a rule has no @: it brings no program and no buffer of its own",
                );
            }
            "enable" | "requires" | "diagnostic" | "override" => {
                return refuse(t, &format!("a rule has no `{}`", t.text));
            }
            "var" if deep == 0 || next.is_some_and(|n| n.text == "<") => {
                return refuse(
                    t,
                    "a rule keeps nothing from one pixel to the next: `var` only inside a function",
                );
            }
            "fn" | "const" | "struct" | "alias" if deep == 0 => {
                let Some(name) = next.filter(|n| n.is_word()) else {
                    continue;
                };
                if let Some(f) = FUNCTIONS.iter().find(|f| f.0 == name.text && !f.1) {
                    return refuse(name, &format!("`{}` is not built yet; `bounds` is", f.0));
                }
                if taken.contains(name.text) {
                    return refuse(
                        name,
                        &format!(
                            "the engine has a word `{}`: call yours something else",
                            name.text
                        ),
                    );
                }
                if words.iter().any(|w| w == name.text) {
                    return refuse(
                        name,
                        &format!("`{}` is the name of an array that was handed in", name.text),
                    );
                }
            }
            "field" => {
                let named = next.is_some_and(|n| n.text == "(")
                    && read
                        .get(i + 2)
                        .is_some_and(|n| words.iter().any(|w| w == n.text));
                if !named {
                    let example = words.first().map_or("NEAR", String::as_str);
                    return refuse(
                        t,
                        &format!(
                            "`field` takes the name of an array in capitals, as in field({example}, h); {handed}"
                        ),
                    );
                }
            }
            // Else `field(NEAR, h)` could mean a number of the text's own.
            word if words.iter().any(|w| w == word) => {
                let before = i.checked_sub(1).map_or("", |i| read[i].text);
                if matches!(before, "let" | "var" | "const") || next.is_some_and(|n| n.text == ":")
                {
                    return refuse(
                        t,
                        &format!("`{word}` is the name of an array that was handed in"),
                    );
                }
            }
            _ => {}
        }
    }
    for (name, word) in arrays.iter().zip(&words) {
        if !read.iter().any(|t| t.text == word) {
            return Err(format!(
                "the array {name:?} was handed in and the text never reads it: field({word}, h) does"
            ));
        }
    }
    Ok(())
}

/// The checked text as the compiler understood it.
struct Walk<'a> {
    text: &'a str,
    module: &'a naga::Module,
    info: &'a naga::valid::ModuleInfo,
}

type Function = Handle<naga::Function>;

impl Walk<'_> {
    /// Where a function of the text begins; `None` for one of the engine's.
    fn at(&self, f: Function) -> Option<usize> {
        let span = self.module.functions.get_span(f).to_range()?;
        (span.start < self.text.len()).then_some(span.start)
    }

    fn name(&self, f: Function) -> &str {
        self.module.functions[f].name.as_deref().unwrap_or_default()
    }

    /// The rule's functions by name, each written as it must be.
    fn functions(&self, read: &[Token<'_>]) -> Result<Vec<(&'static str, Function)>, String> {
        let own = |f: &Function| self.at(*f).is_some();
        let all: Vec<Function> = self
            .module
            .functions
            .iter()
            .map(|(f, _)| f)
            .filter(own)
            .collect();
        let mut out = Vec::new();
        for (name, _, form) in FUNCTIONS {
            let Some(&f) = all.iter().find(|f| self.name(**f) == name) else {
                continue;
            };
            let types = &self.module.types;
            let made = &self.module.functions[f];
            let here = made.arguments.len() == 1
                && types[made.arguments[0].ty].name.as_deref() == Some("Here");
            let two = made.result.as_ref().is_some_and(|r| {
                types[r.ty].inner
                    == TypeInner::Vector {
                        size: naga::VectorSize::Bi,
                        scalar: naga::Scalar::F32,
                    }
            });
            if !(here && two) {
                let at = self.at(f).unwrap_or_default();
                return Err(at_line(self.text, at, &format!("it is written `{form}`")));
            }
            out.push((name, f));
        }
        if out.is_empty() {
            let has: Vec<_> = all.iter().map(|f| format!("`{}`", self.name(*f))).collect();
            return Err(format!(
                "the text has no `bounds`, so it would change nothing. It has {}",
                match has.is_empty() {
                    true => "no function".to_owned(),
                    false => has.join(", "),
                }
            ));
        }
        for f in all {
            let name = self.name(f);
            let called = read
                .windows(2)
                .filter(|w| w[0].text == name && w[1].text == "(")
                .count();
            // Written once with a `(` after it, and once more for each call.
            if called < 2 && out.iter().all(|o| o.1 != f) {
                let at = self.at(f).unwrap_or_default();
                return Err(at_line(
                    self.text,
                    at,
                    &format!("nothing calls `{name}`, so it would never run"),
                ));
            }
        }
        Ok(out)
    }

    /// The most work of all the rule's functions, and whether one asks for the
    /// plane.
    fn all(&self, functions: &[(&'static str, Function)]) -> Result<(u64, bool), String> {
        for (ty, made) in self.module.types.iter() {
            if let TypeInner::Array { .. } = made.inner
                && made
                    .inner
                    .try_size(self.module.to_ctx())
                    .is_none_or(|n| n > MOST_TABLE)
            {
                let span = self.module.types.get_span(ty).to_range();
                let at = span.map_or(self.text.len(), |s| s.start);
                return Err(at_line(
                    self.text,
                    at,
                    &format!(
                        "a table of a rule has {MOST_TABLE} bytes at most: hand it in as an array"
                    ),
                ));
            }
        }
        let mut done = BTreeMap::new();
        let mut reads = false;
        // Callees come before their callers in a module that was read.
        for (f, made) in self.module.functions.iter() {
            let mut work = 0u64;
            if self.at(f).is_some() {
                for (e, _) in made.expressions.iter() {
                    work = work.saturating_add(self.expression(f, e)?);
                    reads |= self.asks_plane(f, e);
                }
                work = work.saturating_add(self.block(&made.body, &done)?);
            } else {
                work = 8;
            }
            done.insert(f, work);
        }
        let work = functions
            .iter()
            .map(|(_, f)| done[f])
            .fold(0, u64::saturating_add);
        if work > MOST_WORK {
            return Err(format!(
                "the rule asks for up to {work} steps at every pixel of every plane, and {MOST_WORK} \
                 are the most: work it out in the array that you hand in"
            ));
        }
        Ok((work, reads))
    }

    fn asks_plane(&self, f: Function, e: Handle<Expression>) -> bool {
        let Expression::AccessIndex { base, index: 0 } = self.module.functions[f].expressions[e]
        else {
            return false;
        };
        let types = &self.module.types;
        let of = |ty: &TypeInner| -> bool {
            matches!(ty, TypeInner::Struct { members, .. }
                if members.first().and_then(|m| m.name.as_deref()) == Some("plane"))
        };
        match self.info[f][base].ty.inner_with(types) {
            TypeInner::Pointer { base, .. } => of(&types[*base].inner),
            other => of(other),
        }
    }

    /// What one expression costs, or why a rule cannot have it.
    fn expression(&self, f: Function, e: Handle<Expression>) -> Result<u64, String> {
        use naga::{BinaryOperator as B, MathFunction as M};
        let made = &self.module.functions[f];
        let inner = self.info[f][e].ty.inner_with(&self.module.types);
        let numbers = match inner {
            TypeInner::Pointer { .. } | TypeInner::ValuePointer { .. } => 1,
            other => u64::from(other.try_size(self.module.to_ctx()).unwrap_or(4)).div_ceil(4),
        };
        let each = match made.expressions[e] {
            Expression::Literal(_)
            | Expression::Constant(_)
            | Expression::FunctionArgument(_)
            | Expression::LocalVariable(_)
            | Expression::CallResult(_) => return Ok(0),
            Expression::Math {
                fun: M::Abs | M::Min | M::Max | M::Clamp | M::Saturate | M::Floor | M::Ceil,
                ..
            }
            | Expression::Math {
                fun: M::Step | M::Mix | M::Fract | M::Trunc | M::Round | M::Sign | M::Dot,
                ..
            } => 2,
            Expression::Math { fun: M::Fma, .. } => {
                return self.refuse(
                    f,
                    e,
                    "the engine rounds after every step: write a * b + c, not fma",
                );
            }
            Expression::Math { .. } => 16,
            Expression::Binary {
                op: B::Divide | B::Modulo,
                ..
            } => 4,
            Expression::ZeroValue(_)
            | Expression::Compose { .. }
            | Expression::Access { .. }
            | Expression::AccessIndex { .. }
            | Expression::Splat { .. }
            | Expression::Swizzle { .. }
            | Expression::Load { .. }
            | Expression::Unary { .. }
            | Expression::Binary { .. }
            | Expression::Select { .. }
            | Expression::Relational { .. }
            | Expression::As { .. } => 1,
            _ => {
                return self.refuse(
                    f,
                    e,
                    "a rule cannot use this: it reckons with numbers and arrays only",
                );
            }
        };
        Ok(each * numbers.max(1))
    }

    fn refuse<T>(&self, f: Function, e: Handle<Expression>, why: &str) -> Result<T, String> {
        let span = self.module.functions[f].expressions.get_span(e).to_range();
        Err(at_line(
            self.text,
            span.map_or(self.text.len(), |s| s.start),
            why,
        ))
    }

    /// The work of the calls and the stores of `block`, every branch counted.
    fn block(&self, block: &naga::Block, done: &BTreeMap<Function, u64>) -> Result<u64, String> {
        let mut work = 0u64;
        for (statement, span) in block.span_iter() {
            let at = span.to_range().map_or(self.text.len(), |s| s.start);
            work = work.saturating_add(match statement {
                Statement::Emit(_) => 0,
                Statement::Break | Statement::Return { .. } | Statement::Store { .. } => 1,
                Statement::Block(b) => self.block(b, done)?,
                Statement::If { accept, reject, .. } => self
                    .block(accept, done)?
                    .saturating_add(self.block(reject, done)?),
                Statement::Switch { cases, .. } => {
                    let mut all = 1u64;
                    for case in cases {
                        all = all.saturating_add(self.block(&case.body, done)?);
                    }
                    all
                }
                Statement::Call { function, .. } => done.get(function).copied().unwrap_or(u64::MAX),
                Statement::Loop { .. } => {
                    return Err(at_line(
                        self.text,
                        at,
                        "a rule has no loop, so that it always ends: write the few steps out, or work \
                         it out in the array that you hand in",
                    ));
                }
                _ => {
                    return Err(at_line(
                        self.text,
                        at,
                        "a rule cannot do this: it gives an answer for one pixel and touches nothing else",
                    ));
                }
            });
        }
        Ok(work)
    }
}

#[cfg(test)]
#[path = "rule-tests.rs"]
mod tests;
