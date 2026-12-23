//! Other readings of the same tape: its hash, what it costs, the range of every
//! value, and what its tests are worth (broken copies made by the machine).
use crate::cpu::tape_of;
use crate::data::{Dump, bands};
use crate::kernels::{AtEvidence, ContrastFloor, Empty};
use crate::lang::{BLOCK, Interp, Op, Val};
use std::hash::{Hash, Hasher};

/// The hash of what an output needs, each step named by its own hash, so that a step
/// nobody needs leaves no trace.
fn hash(t: &[Op]) -> u64 {
    let of = |x: &dyn Fn(&mut std::collections::hash_map::DefaultHasher)| { let mut h = std::collections::hash_map::DefaultHasher::new(); x(&mut h); h.finish() };
    let gone = dead(t);
    let mut name: Vec<u64> = Vec::new();
    let mut all = Vec::new();
    for (i, o) in t.iter().enumerate() {
        let kind = format!("{o:?}");
        let word = kind.split('(').next().unwrap().to_string();
        let args = reads(o);
        // numbers that are not steps: a constant's bits, an array, an output
        let plain = if args.is_empty() { kind } else if let Op::Out(k, _) = o { format!("Out {k}") } else if let Op::UShr(_, n) | Op::UShl(_, n) = o { format!("{word} {n}") } else { word };
        let n = of(&|h| { plain.hash(h); for a in &args { name[*a as usize].hash(h) } });
        name.push(n);
        if !gone[i] && matches!(o, Op::Out(..) | Op::Set(..) | Op::Store(..) | Op::If(_)) { all.push(n) }
    }
    of(&|h| all.hash(h))
}
/// The level kernel written out with no socket in its text, to compare hashes with.
fn no_socket() -> Vec<Op> {
    use crate::lang::{T, input as i, output, param, record};
    let k = T::k;
    record(|| {
        let v = i(1).max(k(0.0));
        let unit = param(0).mul(v).max(k(strehl_core::pyramid::noise_unit_min()));
        let ev = i(0).div(unit);
        let eff = unit.mul(ev).div(k(1.0));
        let floor = k(crate::cpu::GATE).mul(param(0)).mul(v);
        let w = crate::kernels::weight(eff.sub(floor).max(k(0.0)), floor, param(1));
        for (n, r) in [ev, w, i(5).max(ev), i(6).add(ev), i(7).add(i(2)), i(8).add(i(0))].into_iter().enumerate() { output(n as u8, r) }
    })
}

/// The contrast floor with its width taken once: `(full - least) l` in place of
/// `full l - least l`. Another rounding, and a divisor a range reading can bound.
struct Bounded(ContrastFloor);
impl AtEvidence for Bounded {
    fn apply<V: Val>(&self, e: V, _: V, unit: V, light: V) -> V {
        V::when(V::and(light.gt(V::k(0.0)), e.gt(V::k(1.0))), V::k(0.0), || {
            let l = light.max(V::k(1.0));
            let detail = crate::kernels::root(e.sub(V::k(1.0)).max(V::k(0.0)).mul(unit));
            let over = detail.sub(V::k(self.0.least).mul(l)).div(V::k(self.0.full - self.0.least).mul(l));
            e.mul(over.max(V::k(0.0)).min(V::k(1.0)))
        })
    }
}

/// The steps no output needs, by number (numbers are kept, so that a finding can be read).
fn dead(t: &[Op]) -> Vec<bool> {
    let mut need: Vec<bool> = t.iter().map(|o| matches!(o, Op::Out(..) | Op::Set(..) | Op::Store(..))).collect();
    for i in (0..t.len()).rev() {
        if need[i] { for a in reads(&t[i]) { need[a as usize] = true } }
    }
    need.iter().map(|n| !n).collect()
}
fn reads(o: &Op) -> Vec<u32> {
    match *o {
        Op::Add(a, b) | Op::Sub(a, b) | Op::Mul(a, b) | Op::Div(a, b) | Op::Max(a, b) | Op::Min(a, b) | Op::Gt(a, b) | Op::Ge(a, b) | Op::And(a, b) | Op::Set(a, b) | Op::USub(a, b) | Op::UAdd(a, b) | Op::UEq(a, b) | Op::ULe(a, b) => vec![a, b],
        Op::Sel(a, b, c) | Op::USel(a, b, c) => vec![a, b, c],
        Op::Out(_, a) | Op::Ln(a) | Op::Exp(a) | Op::Sqrt(a) | Op::Var(a) | Op::Bits(a) | Op::OfBits(a) | Op::Not(a) | Op::UShr(a, _) | Op::UShl(a, _) | Op::UMod6(a) | Op::If(a) => vec![a],
        Op::Load(a, _) => vec![a],
        Op::Store(a, b, _, c) => vec![a, b, c],
        _ => vec![],
    }
}

/// What a value is, seen from the light it is made of.
#[derive(Clone, Copy, PartialEq, Debug)]
enum Made {
    /// No captured light in it: a weight, a number, a mask. `true`: never negative.
    Free(bool),
    /// A sum of captured lights, each times a factor that is never negative.
    Chosen,
    /// The same, with factors that can be negative.
    Mixed,
    /// Light with something added that no plane captured.
    Added,
}
/// The class of every output, from the kernel's text alone. `light(k)`: is input
/// `k` captured light (or a sum of it); every other input is a weight, 0 or more.
fn made(t: &[Op], light: impl Fn(u8) -> bool) -> Vec<(u8, Made)> {
    use Made::*;
    let mut m: Vec<Made> = Vec::new();
    let mut out = Vec::new();
    for op in t {
        let g = |a: u32| m[a as usize];
        let join = |a: Made, b: Made| match (a, b) {
            (Added, _) | (_, Added) => Added,
            (Free(x), Free(y)) => Free(x && y),
            (Free(_), _) | (_, Free(_)) => Added,
            (Chosen, Chosen) => Chosen,
            _ => Mixed,
        };
        let less = |b: Made| match b { Free(_) => Free(false), Chosen => Mixed, x => x };
        let times = |a: Made, b: Made| match (a, b) {
            (Free(x), Free(y)) => Free(x && y),
            (Free(n), l) | (l, Free(n)) => if l == Chosen && !n { Mixed } else { l },
            _ => Added,
        };
        m.push(match *op {
            Op::K(c) => Free(c >= 0.0),
            Op::In(k) => if light(k) { Chosen } else { Free(true) },
            Op::P(_) => Free(true),
            Op::Add(a, b) => join(g(a), g(b)),
            Op::Sub(a, b) => join(g(a), less(g(b))),
            Op::Mul(a, b) => if a == b && matches!(g(a), Free(_)) { Free(true) } else { times(g(a), g(b)) },
            Op::Div(a, b) => times(g(a), match g(b) { Free(n) => Free(n), _ => Added }),
            Op::Max(a, b) | Op::Min(a, b) => match (g(a), g(b)) { (Free(x), Free(y)) => Free(if matches!(op, Op::Max(..)) { x || y } else { x && y }), (a, b) => join(a, b) },
            Op::Sel(_, a, b) => join(g(a), g(b)),
            Op::Exp(a) | Op::Sqrt(a) => match g(a) { Free(_) => Free(true), _ => Added },
            Op::Var(a) => g(a),
            Op::Out(k, a) => { out.push((k, g(a))); Free(false) }
            _ => Free(false),
        });
    }
    out
}
fn classes() {
    use crate::lang::{T, input as i, output, record};
    let k = T::k;
    let accum = record(|| for c in 0..1u8 { let [n, s] = kernels_accumulate(i(0), i(1), i(2), i(3)); output(c, n); output(4, s) });
    let gain = record(|| output(0, i(1).mul(k(1.013))));
    let sharpen = record(|| output(0, i(1).add(k(0.5).mul(i(1).sub(k(0.25).mul(i(2).add(i(3)).add(i(4)).add(i(5))))))));
    let veil = record(|| output(0, i(1).sub(k(0.02).mul(i(2)))));
    let paint = record(|| output(0, i(1).add(k(12.0))));
    let patch = record(|| output(0, i(0).mul(i(1)).add(k(1.0).sub(i(0)).mul(k(37.0)))));
    let feather = record(|| output(0, i(0).mul(i(1)).add(k(1.0).sub(i(0)).max(k(0.0)).mul(i(2)))));
    for (name, t) in [("the fold's own sum", accum), ("a gain for one plane", gain), ("two folds joined by a soft mask", feather), ("sharpening", sharpen), ("a veil taken away", veil), ("a level lifted by 12 DN", paint), ("a hole filled with 37 DN", patch)] {
        println!("  class of {name}: {:?}", made(&t, |k| k != 0).iter().map(|x| x.1).collect::<Vec<_>>());
    }
}
fn kernels_accumulate(w: crate::lang::T, l: crate::lang::T, n: crate::lang::T, s: crate::lang::T) -> [crate::lang::T; 2] { crate::kernels::accumulate(w, l, n, s) }

type R = [f64; 2];
/// The least and the greatest each value can be; the first value that can be
/// infinite or not a number, or `None`. Bit work is not followed: its result may
/// be anything, and the finding says so.
fn ranges(t: &[Op], inputs: &[R], params: &[R]) -> (Vec<R>, Vec<String>) {
    let big = f64::from(f32::MAX);
    let mut r: Vec<R> = Vec::new();
    let mut bad = Vec::new();
    let any = [f64::NEG_INFINITY, f64::INFINITY];
    for (i, op) in t.iter().enumerate() {
        let g = |a: u32| r[a as usize];
        let four = |x: [f64; 4]| [x.iter().copied().fold(f64::MAX, f64::min), x.iter().copied().fold(f64::MIN, f64::max)];
        let v = match *op {
            Op::K(c) => [f64::from(c); 2],
            Op::In(k) => inputs[k as usize],
            Op::P(k) => params[k as usize],
            Op::Add(a, b) => [g(a)[0] + g(b)[0], g(a)[1] + g(b)[1]],
            Op::Sub(a, b) => [g(a)[0] - g(b)[1], g(a)[1] - g(b)[0]],
            Op::Mul(a, b) => if a == b { let m = g(a)[0].abs().max(g(a)[1].abs()); [0.0, m * m] } else { four([g(a)[0] * g(b)[0], g(a)[0] * g(b)[1], g(a)[1] * g(b)[0], g(a)[1] * g(b)[1]]) },
            Op::Div(a, b) => {
                if g(b)[0] <= 0.0 && g(b)[1] >= 0.0 { bad.push(format!("t{i}: the divisor can be 0 (from {:.3e} to {:.3e})", g(b)[0], g(b)[1])); [-big, big] }
                else { four([g(a)[0] / g(b)[0], g(a)[0] / g(b)[1], g(a)[1] / g(b)[0], g(a)[1] / g(b)[1]]) }
            }
            Op::Max(a, b) => [g(a)[0].max(g(b)[0]), g(a)[1].max(g(b)[1])],
            Op::Min(a, b) => [g(a)[0].min(g(b)[0]), g(a)[1].min(g(b)[1])],
            Op::Sel(_, a, b) => [g(a)[0].min(g(b)[0]), g(a)[1].max(g(b)[1])],
            Op::Ln(a) => { if g(a)[1] < 0.0 { bad.push(format!("t{i}: ln of a negative")) } [g(a)[0].max(1e-45).ln(), g(a)[1].max(1e-45).ln()] }
            Op::Exp(a) => [g(a)[0].exp(), g(a)[1].exp()],
            Op::Sqrt(a) => [g(a)[0].max(0.0).sqrt(), g(a)[1].max(0.0).sqrt()],
            Op::Var(a) => g(a),
            Op::Set(v, a) => { let x = [g(v)[0].min(g(a)[0]), g(v)[1].max(g(a)[1])]; r[v as usize] = x; x }
            Op::Bits(_) | Op::UK(_) | Op::UShr(..) | Op::USub(..) => any,
            // the one bit trick in use: a square root's seed, under 2^64
            Op::OfBits(_) => [0.0, 2f64.powi(64)],
            _ => [0.0, 1.0],
        };
        if !matches!(op, Op::Bits(_) | Op::UK(_) | Op::UShr(..) | Op::USub(..)) && (v[0] < -big || v[1] > big) && bad.len() < 4 { bad.push(format!("t{i}: can leave f32 ({:.1e} to {:.1e}), {op:?}", v[0], v[1])) }
        r.push([v[0].max(-big), v[1].min(big)]);
        if matches!(op, Op::Bits(_) | Op::UK(_) | Op::UShr(..) | Op::USub(..)) { *r.last_mut().unwrap() = any }
    }
    (r, bad)
}

/// Every copy with one thing wrong.
fn mutants(t: &[Op]) -> Vec<(String, Vec<Op>)> {
    let mut out = Vec::new();
    let gone = dead(t);
    for (i, op) in t.iter().enumerate().filter(|(i, _)| !gone[*i]) {
        let mut put = |what: &str, o: Op| { let mut m = t.to_vec(); m[i] = o; out.push((format!("t{i} {op:?}: {what}"), m)) };
        match *op {
            Op::K(c) if c != 0.0 => { put("5 % up", Op::K(c * 1.05)); put("doubled", Op::K(c * 2.0)); put("0", Op::K(0.0)) }
            Op::K(_) => put("1", Op::K(1.0)),
            Op::Add(a, b) => { put("minus", Op::Sub(a, b)); put("first only", Op::Mul(a, a)) }
            Op::Sub(a, b) => { put("plus", Op::Add(a, b)); put("turned", Op::Sub(b, a)) }
            Op::Mul(a, b) if a != b => put("a sum", Op::Add(a, b)),
            Op::Div(a, b) => { put("turned", Op::Div(b, a)); put("a product", Op::Mul(a, b)) }
            Op::Max(a, b) => { put("least", Op::Min(a, b)); put("first", Op::Add(a, a)) }
            Op::Min(a, b) => put("greatest", Op::Max(a, b)),
            Op::Gt(a, b) => { put("or equal", Op::Ge(a, b)); put("turned", Op::Gt(b, a)) }
            Op::Ge(a, b) => { put("not equal", Op::Gt(a, b)); put("turned", Op::Ge(b, a)) }
            Op::Sel(m, a, b) => put("turned", Op::Sel(m, b, a)),
            Op::And(a, _) => put("first only", Op::And(a, a)),
            Op::In(k) if k < 5 => put("the next input", Op::In((k + 1) % 5)),
            Op::Set(v, a) if v != a => put("never set", Op::Set(v, v)),
            _ => {}
        }
    }
    out
}

pub fn main(a: &[String]) {
    let floor = ContrastFloor { least: 0.04, full: 0.08 };
    let (bare, with, again) = (tape_of(true, 1.0, &Empty), tape_of(true, 1.0, &floor), tape_of(true, 1.0, &ContrastFloor { least: 0.04, full: 0.081 }));
    let t = std::time::Instant::now();
    let h = [hash(&bare), hash(&no_socket()), hash(&with), hash(&again)];
    println!("hashes: socket empty {:016x}, no socket in the text {:016x}; with the floor {:016x}; its number moved by 0.001 {:016x} ({:.0} us)", h[0], h[1], h[2], h[3], t.elapsed().as_secs_f64() * 1e6);
    for (name, t) in [("level", &bare), ("level with the floor", &with)] {
        let gone = dead(t);
        let c = |f: fn(&Op) -> bool| t.iter().zip(&gone).filter(|(o, g)| !**g && f(o)).count();
        println!("{name}: {} steps, {} of them needed; reads {} arrays, writes {}: {} bytes a place; {} quotients, {} ln, {} exp", t.len(), dead(t).iter().filter(|d| !**d).count(), c(|o| matches!(o, Op::In(_))), c(|o| matches!(o, Op::Out(..))), 4 * (c(|o| matches!(o, Op::In(_))) + c(|o| matches!(o, Op::Out(..)))), c(|o| matches!(o, Op::Div(..))), c(|o| matches!(o, Op::Ln(_))), c(|o| matches!(o, Op::Exp(_))));
    }
    // energy, variance, band, finer, light, four sums of at most 1024 planes
    let e = 65536.0f64 * 65536.0;
    let inputs = [[0.0, e], [0.0, 65536.0], [-65536.0, 65536.0], [0.0, e], [-512.0, 65536.0], [0.0, e * 1024.0], [0.0, e * 1024.0], [-6.8e7, 6.8e7], [0.0, e * 1024.0]];
    let params = [[1e-6, 2.0], [1.0, 8.0]];
    for (name, t) in [("level", bare.clone()), ("level with the floor as this month wrote it", with.clone()), ("level with the floor, its width taken once", tape_of(true, 1.0, &Bounded(ContrastFloor { least: 0.04, full: 0.08 })))] {
        let (_, bad) = ranges(&t, &inputs, &params);
        println!("ranges, {name}: {}", if bad.is_empty() { "every value stays in f32 and no divisor reaches 0".into() } else { bad.join("; ") });
    }
    classes();
    // Broken copies, judged on one real plane and on made edges.
    let (w, hh): (usize, usize) = (a[2].parse().unwrap(), a[3].parse().unwrap());
    let d = Dump::open(&a[0], a[1].parse().unwrap(), w, hh);
    let j: usize = a[4].parse().unwrap();
    let p = d.read(j);
    let luma: Vec<f32> = p[1].iter().zip(&p[2]).map(|(a, b)| 0.5 * (a + b)).collect();
    let b = bands(&luma, &p[12], &d.sizes());
    let blocks: Vec<usize> = (0..w * hh / BLOCK).step_by(37).collect();
    let run = |t: &[Op], edges: bool| -> Vec<u32> {
        let mut it = Interp::new(t);
        let mut out = Vec::new();
        let held: Vec<f32> = (0..BLOCK).map(|i| i as f32).collect();
        let mut go = |ins: &[&[f32]]| {
            let mut o = vec![vec![0.0f32; BLOCK]; 6];
            it.run(t, BLOCK, ins, &[d.beta[j][0], 8.0], &mut o.iter_mut().map(|o| &mut o[..]).collect::<Vec<_>>());
            out.extend(o.iter().flatten().map(|x| x.to_bits()));
        };
        if !edges {
            for q in &blocks {
                let s = |v: &'_ [f32]| -> Vec<f32> { v[q * BLOCK..(q + 1) * BLOCK].to_vec() };
                let v = [s(&b.energy[0]), s(b.variance.level(0)), s(b.luma.level(0)), s(b.energy[0].as_slice()), s(b.light.level(0))];
                go(&[&v[0], &v[1], &v[2], &v[3], &v[4], &held, &held, &held, &held]);
            }
        } else {
            // every pair of the values where a comparison of this kernel can turn
            let v: Vec<f32> = [0.0, 0.5, 1.0, 2.0, 3.0, 64.0, 128.0, 1e4, 1e9].into();
            let l: Vec<f32> = [-1.0, 0.0, 0.5, 1.0, 12.5, 25.0, 1000.0].into();
            let all: Vec<[f32; 3]> = v.iter().flat_map(|e| v.iter().flat_map(|q| l.iter().map(|l| [*e, *q, *l]))).collect();
            let pick = |k: usize, at: usize| -> Vec<f32> { (0..BLOCK).map(|i| all[(at + i) % all.len()][k]).collect() };
            for at in [0, BLOCK] { let v = [pick(0, at), pick(1, at), pick(2, at)]; go(&[&v[0], &v[1], &v[2], &v[0], &v[2], &held, &held, &held, &held]) }
        }
        out
    };
    for (name, tape) in [("level", &bare), ("level with the floor", &with)] {
        let t = std::time::Instant::now();
        let (good, good_e) = (run(tape, false), run(tape, true));
        let all = mutants(tape);
        let mut by = [0usize; 3];
        let mut left = Vec::new();
        for (what, m) in &all {
            if run(m, false) != good { by[0] += 1 } else if run(m, true) != good_e { by[1] += 1 } else { by[2] += 1; left.push(what.clone()) }
        }
        println!("{name}: {} broken copies in {:.2} s; {} caught by one real plane ({} places), {} more by the made edges, {} by neither", all.len(), t.elapsed().as_secs_f64(), by[0], blocks.len() * BLOCK, by[1], by[2]);
        for l in left { println!("    not caught: {l}") }
    }
}
