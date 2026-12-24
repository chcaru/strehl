//! A look as data: a list of steps over fields, and the plan that runs it on a rectangle.
//!
//! Every step is one number at every place. Three kinds exist:
//!   - point steps: arithmetic on the numbers at one place;
//!   - gathers: shrink, grow, soften, most, least (near places), sum and max over the planes;
//!   - sources: a picture's channel, a plane's channel, the place itself, a handle, a constant.
//!
//! The plan walks the list backwards from the rectangle asked for and works out how much of each
//! field is needed, so a region costs the region and not the picture.
use std::collections::HashMap;

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Un { Neg, Abs, Exp2, Log2, Sqrt, Exp, Not, Floor }
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Bin { Add, Sub, Mul, Div, Min, Max, Pow, Gt, Ge, And }
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Op {
    C(f32),
    /// A handle: a number of this run, so that turning it needs no new plan.
    H(u16),
    /// A picture's channel.
    S(u16),
    /// A channel of the plane in hand.
    P(u16),
    /// The number of the plane in hand.
    Z,
    X,
    Y,
    Un(Un, u32),
    Bin(Bin, u32, u32),
    Sel(u32, u32, u32),
    Shrink(u32),
    Grow(u32),
    Soften(u32),
    Most(u32, u16),
    Least(u32, u16),
    /// A field read elsewhere: the field, how far across and down, and the farthest it may reach.
    At(u32, u32, u32, u16),
    OverSum(u32),
    OverMax(u32),
}
impl Op {
    pub fn is_gather(self) -> bool {
        matches!(self, Op::Shrink(_) | Op::Grow(_) | Op::Soften(_) | Op::Most(..) | Op::Least(..) | Op::At(..))
    }
    pub fn is_over(self) -> bool {
        matches!(self, Op::OverSum(_) | Op::OverMax(_))
    }
    pub fn args(self) -> ([u32; 3], usize) {
        match self {
            Op::Un(_, a) | Op::Shrink(a) | Op::Grow(a) | Op::Soften(a) | Op::Most(a, _) | Op::Least(a, _) | Op::OverSum(a) | Op::OverMax(a) => ([a, 0, 0], 1),
            Op::Bin(_, a, b) => ([a, b, 0], 2),
            Op::Sel(m, a, b) | Op::At(m, a, b, _) => ([m, a, b], 3),
            _ => ([0; 3], 0),
        }
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Rect { pub x0: i32, pub y0: i32, pub x1: i32, pub y1: i32 }
impl Rect {
    pub fn w(&self) -> usize { (self.x1 - self.x0).max(0) as usize }
    pub fn h(&self) -> usize { (self.y1 - self.y0).max(0) as usize }
    pub fn n(&self) -> usize { self.w() * self.h() }
    pub fn union(&self, o: &Rect) -> Rect {
        Rect { x0: self.x0.min(o.x0), y0: self.y0.min(o.y0), x1: self.x1.max(o.x1), y1: self.y1.max(o.y1) }
    }
    pub fn holds(&self, o: &Rect) -> bool {
        self.x0 <= o.x0 && self.y0 <= o.y0 && self.x1 >= o.x1 && self.y1 >= o.y1
    }
    fn clip(self, d: [usize; 2]) -> Rect {
        Rect { x0: self.x0.max(0), y0: self.y0.max(0), x1: self.x1.min(d[0] as i32), y1: self.y1.min(d[1] as i32) }
    }
}

/// The size of the picture's grid after `level` halvings.
pub fn dims(w: usize, h: usize, level: usize) -> [usize; 2] {
    let (mut a, mut b) = (w, h);
    for _ in 0..level { a = a.div_ceil(2); b = b.div_ceil(2); }
    [a, b]
}

pub struct Node { pub op: Op, pub grid: u8, pub planar: bool, pub pass: u16, pub stage: u16, pub hash: u64, pub constant: bool }

pub struct Graph { pub nodes: Vec<Node>, pub outs: Vec<u32> }

fn mix(h: u64, x: u64) -> u64 {
    (h ^ x).wrapping_mul(0xff51_afd7_ed55_8ccd).rotate_left(31).wrapping_mul(0x9e37_79b9_7f4a_7c15)
}

impl Graph {
    /// `grids[i]` is the grid of source `i` (0 is the picture's own, 1 half of it, ...).
    /// `base` is the level the look runs at; sources' identities are in `ids`.
    pub fn new(ops: Vec<Op>, outs: Vec<u32>, handles: &[f32], src_grid: &[u8], ids: &[u64], plane_id: u64, base: usize) -> Result<Graph, String> {
        let mut nodes: Vec<Node> = Vec::with_capacity(ops.len());
        for (i, &op) in ops.iter().enumerate() {
            let (a, n) = op.args();
            for &k in &a[..n] {
                if k as usize >= i { return Err(format!("step {i} reads step {k}, which comes later")); }
            }
            let arg = |k: usize| &nodes[a[k] as usize];
            let mut grid = None;
            for k in 0..n {
                if arg(k).constant { continue; }
                match grid { None => grid = Some(arg(k).grid), Some(g) if g == arg(k).grid => {}, Some(g) => return Err(format!("step {i} {op:?} joins grids {g} and {}", arg(k).grid)) }
            }
            let planar = (0..n).any(|k| arg(k).planar);
            let mut pass = (0..n).map(|k| arg(k).pass).max().unwrap_or(0);
            // A planar argument's stage counts only among planar steps of the same pass.
            let mut stage = (0..n).filter(|&k| arg(k).pass == pass && arg(k).planar == planar).map(|k| arg(k).stage).max().unwrap_or(0);
            let mut constant = n > 0 && (0..n).all(|k| arg(k).constant);
            let mut g = grid.unwrap_or(0);
            let mut p = planar;
            let mut h = 0x1234_5678u64;
            match op {
                Op::C(c) => { constant = true; h = mix(h, 1 << 32 | u64::from(c.to_bits())) }
                Op::H(k) => { constant = true; h = mix(h, 1 << 32 | u64::from(handles.get(k as usize).ok_or("no such handle")?.to_bits())) }
                Op::S(k) => { g = *src_grid.get(k as usize).ok_or("no such source")?; h = mix(mix(h, 3), ids[k as usize]) }
                Op::P(k) => { p = true; h = mix(mix(h, 4), mix(plane_id, u64::from(k))) }
                Op::Z => { p = true; h = mix(h, 5) }
                Op::X => h = mix(h, 6),
                Op::Y => h = mix(h, 7),
                Op::Un(k, _) => h = mix(mix(h, 8), k as u64),
                Op::Bin(k, ..) => h = mix(mix(h, 9), k as u64),
                Op::Sel(..) => h = mix(h, 10),
                Op::Shrink(_) => { g += 1; stage += 1; constant = false; h = mix(h, 11) }
                Op::Grow(_) => { if g == 0 { return Err(format!("step {i} grows the picture's own grid")); } g -= 1; stage += 1; constant = false; h = mix(h, 12) }
                Op::Soften(_) => { stage += 1; constant = false; h = mix(h, 13) }
                Op::Most(_, r) => { stage += 1; constant = false; h = mix(mix(h, 14), u64::from(r)) }
                Op::At(.., r) => { stage += 1; constant = false; h = mix(mix(h, 18), u64::from(r)) }
                Op::Least(_, r) => { stage += 1; constant = false; h = mix(mix(h, 15), u64::from(r)) }
                Op::OverSum(_) | Op::OverMax(_) => {
                    if !planar { return Err(format!("step {i} sums over planes what no plane changes")); }
                    p = false; pass += 1; stage = 0; constant = false; h = mix(h, 16 + u64::from(matches!(op, Op::OverMax(_))));
                }
            }
            h = mix(h, base as u64);
            for k in 0..n { h = mix(h, arg(k).hash); }
            if constant { stage = 0; pass = 0; }
            nodes.push(Node { op, grid: g, planar: p, pass, stage, hash: h, constant });
        }
        Ok(Graph { nodes, outs })
    }
}

#[derive(Clone)]
/// Point steps of one grid that run together, place by place.
pub struct Cluster { pub grid: u8, pub steps: Vec<u32>, pub outs: Vec<u32>, pub rect: Rect }
#[derive(Clone)]
pub enum Unit { Gather(u32), Points(Cluster) }

/// What to do, in order. `rects[i]` is what is needed of step `i` where it is written down.
pub struct Plan {
    pub rects: Vec<Option<Rect>>,
    /// For each pass over the planes: the steps before it, and the steps for each plane.
    pub passes: Vec<(Vec<Unit>, Vec<Unit>)>,
    /// Steps whose values were found in the store.
    pub found: Vec<u32>,
    pub over: Vec<Vec<u32>>,
}

pub fn plan(g: &Graph, w: usize, h: usize, base: usize, want: Rect, mut stored: impl FnMut(u64, &Rect) -> bool) -> Plan {
    let n = g.nodes.len();
    let mut rects: Vec<Option<Rect>> = vec![None; n];
    let mut found = vec![];
    let grow = |r: &mut Option<Rect>, a: Rect| *r = Some(r.map_or(a, |b| b.union(&a)));
    for &o in &g.outs { grow(&mut rects[o as usize], want); }
    // Units by (pass, planar, stage), clusters by grid; walked backwards.
    let key = |i: usize| { let x = &g.nodes[i]; (x.pass, x.planar, x.stage) };
    let mut order: Vec<usize> = (0..n).filter(|&i| !g.nodes[i].constant).collect();
    order.sort_by_key(|&i| (key(i), i));
    let mut groups: Vec<Vec<usize>> = vec![];
    for i in order {
        match groups.last_mut() { Some(l) if key(l[0]) == key(i) => l.push(i), _ => groups.push(vec![i]) }
    }
    let passes = g.nodes.iter().map(|x| x.pass).max().unwrap_or(0) as usize + 1;
    let mut out: Vec<(Vec<Unit>, Vec<Unit>)> = (0..passes).map(|_| (vec![], vec![])).collect();
    let mut over: Vec<Vec<u32>> = vec![vec![]; passes];
    let written = |i: usize| g.nodes[i].op.is_gather() || g.nodes[i].op.is_over();
    for group in groups.iter().rev() {
        let (pass, planar, _) = key(group[0]);
        let mut units: Vec<Unit> = vec![];
        // Points first (they come after the gathers of their stage).
        let mut by_grid: HashMap<u8, Vec<usize>> = HashMap::new();
        for &i in group { if !written(i) { by_grid.entry(g.nodes[i].grid).or_default().push(i); } }
        let mut grids: Vec<_> = by_grid.into_iter().collect();
        grids.sort_by_key(|x| x.0);
        for (grid, members) in grids {
            let mut outs = vec![];
            let mut rect: Option<Rect> = None;
            let all = members.iter().filter_map(|&i| rects[i]).reduce(|a, b| a.union(&b));
            let Some(all) = all else { continue };
            for &i in &members {
                if let Some(r) = rects[i] {
                    if !planar && stored(g.nodes[i].hash, &all) { rects[i] = Some(all); found.push(i as u32); continue; }
                    outs.push(i as u32);
                    grow(&mut rect, r);
                }
            }
            let Some(rect) = rect else { continue };
            for &o in &outs { rects[o as usize] = Some(rect); }
            // The steps the outputs need, inside the cluster.
            let mut live = vec![false; n];
            let mut steps = vec![];
            for &o in &outs { live[o as usize] = true; }
            for &i in members.iter().rev() {
                if !live[i] { continue; }
                steps.push(i as u32);
                let (a, k) = g.nodes[i].op.args();
                for &x in &a[..k] {
                    let x = x as usize;
                    if g.nodes[x].constant { continue; }
                    let inside = !written(x) && key(x) == key(i) && g.nodes[x].grid == grid && !found.contains(&(x as u32));
                    if inside { live[x] = true; } else { grow(&mut rects[x], rect); }
                }
            }
            steps.reverse();
            units.push(Unit::Points(Cluster { grid, steps, outs, rect }));
        }
        for &i in group {
            let node = &g.nodes[i];
            if !written(i) { continue; }
            let Some(r) = rects[i] else { continue };
            if !node.planar && stored(node.hash, &r) { found.push(i as u32); continue; }
            let ([a, dx, dy], _) = node.op.args();
            let d = dims(w, h, base + g.nodes[a as usize].grid as usize);
            let need = match node.op {
                Op::Shrink(_) => Rect { x0: 2 * r.x0 - 2, y0: 2 * r.y0 - 2, x1: 2 * r.x1 + 1, y1: 2 * r.y1 + 1 },
                Op::Grow(_) => Rect { x0: (r.x0 - 2).div_euclid(2), y0: (r.y0 - 2).div_euclid(2), x1: (r.x1 + 1).div_euclid(2) + 1, y1: (r.y1 + 1).div_euclid(2) + 1 },
                Op::Soften(_) => Rect { x0: r.x0 - 2, y0: r.y0 - 2, x1: r.x1 + 2, y1: r.y1 + 2 },
                Op::Most(_, k) | Op::Least(_, k) => { let k = i32::from(k); Rect { x0: r.x0 - k, y0: r.y0 - k, x1: r.x1 + k, y1: r.y1 + k } }
                Op::At(.., k) => { let k = i32::from(k) + 2; Rect { x0: r.x0 - k, y0: r.y0 - k, x1: r.x1 + k, y1: r.y1 + k } }
                _ => r,
            }.clip(d);
            if let Op::At(..) = node.op { for x in [dx, dy] { if !g.nodes[x as usize].constant { grow(&mut rects[x as usize], r); } } }
            grow(&mut rects[a as usize], need);
            if node.op.is_over() { over[pass as usize].push(i as u32); } else { units.push(Unit::Gather(i as u32)); }
        }
        // Built backwards: gathers must run before points of the same stage.
        let to = if planar { &mut out[pass as usize].1 } else { &mut out[pass as usize].0 };
        to.extend(units);
    }
    for p in &mut out { p.0.reverse(); p.1.reverse(); }
    // What an earlier pass worked out for each plane is not kept: only one plane is ever held. A
    // later pass that needs it works it out again.
    let reads = |u: &Unit| -> Vec<u32> {
        let steps: Vec<u32> = match u { Unit::Gather(i) => vec![*i], Unit::Points(c) => c.steps.clone() };
        steps.iter().flat_map(|&i| { let (a, k) = g.nodes[i as usize].op.args(); a[..k].to_vec() }).filter(|&a| g.nodes[a as usize].planar).collect()
    };
    for k in 1..passes {
        let mut need: std::collections::HashSet<u32> = out[k].1.iter().flat_map(&reads).collect();
        if k + 1 < passes { need.extend(over[k + 1].iter().map(|&i| g.nodes[i as usize].op.args().0[0])); }
        need.retain(|&i| (g.nodes[i as usize].pass as usize) < k);
        // Units already copied into the pass before stand there in order, so one step back is enough.
        let mut again = vec![];
        for u in out[k - 1].1.iter().rev() {
            let gives: Vec<u32> = match u { Unit::Gather(i) => vec![*i], Unit::Points(c) => c.outs.clone() };
            if gives.iter().any(|i| need.contains(i)) { need.extend(reads(u)); again.push(u.clone()); }
        }
        again.reverse();
        again.append(&mut out[k].1);
        out[k].1 = again;
    }
    Plan { rects, passes: out, found, over }
}
