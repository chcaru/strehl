//! The plan run on the processor: point steps a block of places at a time, with no compiler, and
//! the few gathers by hand.
use crate::graph::{Bin, Cluster, Graph, Op, Plan, Rect, Un, Unit, dims};
use rayon::prelude::*;
use std::collections::HashMap;
use std::sync::{Arc, Mutex};

pub const BLOCK: usize = 256;

/// Used memory is handed on, since a fresh page costs more than the arithmetic on it.
static POOL: Mutex<Vec<Vec<f32>>> = Mutex::new(Vec::new());
pub struct Buf(pub Vec<f32>);
impl Buf {
    pub fn new(n: usize) -> Buf {
        let mut pool = POOL.lock().unwrap();
        if let Some(i) = pool.iter().position(|v| v.capacity() >= n && v.capacity() <= 2 * n + 4096) {
            let mut v = pool.swap_remove(i);
            drop(pool);
            if v.len() < n { v.resize(n, 0.0) } else { v.truncate(n) }
            return Buf(v);
        }
        drop(pool);
        Buf(vec![0.0; n])
    }
}
impl Drop for Buf {
    fn drop(&mut self) {
        let mut pool = POOL.lock().unwrap();
        let held: usize = pool.iter().map(|v| v.capacity()).sum();
        if pool.len() < 256 && held + self.0.capacity() < 1 << 29 { pool.push(std::mem::take(&mut self.0)); }
    }
}
pub type Field = (Rect, Arc<Buf>);

/// Fields worked out before, by what made them.
#[derive(Default)]
pub struct Store { map: HashMap<u64, (Field, u64)>, clock: u64, bytes: usize, pub limit: usize }
impl Store {
    pub fn new(limit: usize) -> Store { Store { limit, ..Default::default() } }
    pub fn get(&mut self, h: u64, r: &Rect) -> Option<Field> {
        self.clock += 1;
        let c = self.clock;
        self.map.get_mut(&h).filter(|((have, _), _)| have.holds(r)).map(|(f, t)| { *t = c; f.clone() })
    }
    pub fn put(&mut self, h: u64, f: &Field) {
        self.clock += 1;
        self.bytes += f.1.0.len() * 4;
        if let Some((old, _)) = self.map.insert(h, (f.clone(), self.clock)) { self.bytes -= old.1.0.len() * 4; }
        while self.bytes > self.limit {
            let Some((&k, _)) = self.map.iter().min_by_key(|(_, (_, t))| *t) else { break };
            let ((_, b), _) = self.map.remove(&k).unwrap();
            self.bytes -= b.0.len() * 4;
        }
    }
    pub fn clear(&mut self) { self.map.clear(); self.bytes = 0; }
    pub fn bytes(&self) -> usize { self.bytes }
}

pub struct Inputs<'a> {
    pub w: usize,
    pub h: usize,
    pub base: usize,
    /// Each source's values on its grid, whole.
    pub sources: Vec<(&'a [f32], [usize; 2])>,
    /// Planes, then channels.
    pub planes: Vec<Vec<&'a [f32]>>,
    pub handles: &'a [f32],
    /// The library's own power and logarithm, so that the engine's bits can be met.
    pub exact: bool,
}

#[inline(always)]
fn log2(x: f32) -> f32 {
    let x = if x > f32::MIN_POSITIVE { x } else { f32::MIN_POSITIVE };
    let b = x.to_bits();
    let e = (b.wrapping_sub(0x3f35_04f3) as i32) >> 23;
    let m = f32::from_bits(b.wrapping_sub((e << 23) as u32));
    let t = (m - 1.0) / (m + 1.0);
    let q = t * t;
    e as f32 + t * (2.885_390_1 + q * (0.961_796_7 + q * (0.577_078_04 + q * (0.412_198_6 + q * 0.320_598_9))))
}
#[inline(always)]
fn exp2(x: f32) -> f32 {
    let x = if x < -126.0 { -126.0 } else if x > 127.0 { 127.0 } else { x };
    let k = (x + 127.5) as i32 - 127;
    let f = (x - k as f32) * std::f32::consts::LN_2;
    let p = 1.0 + f * (1.0 + f * (0.5 + f * (1.0 / 6.0 + f * (1.0 / 24.0 + f * (1.0 / 120.0 + f * (1.0 / 720.0))))));
    p * f32::from_bits(((k + 127) as u32) << 23)
}

#[derive(Clone, Copy)]
enum Load { Field(u32), Source(u16), Plane(u16) }
enum Do { Load(Load, u16), X(u16), Y(u16), Un(Un, u16, u16), Bin(Bin, u16, u16, u16), Sel(u16, u16, u16, u16) }
struct Prog { steps: Vec<Do>, constants: Vec<(u16, f32)>, outs: Vec<(u16, u32)>, regs: usize }

/// A step that holds everywhere, worked out once.
pub fn value(g: &Graph, i: u32, handles: &[f32], exact: bool) -> f32 {
    let v = |x| value(g, x, handles, exact);
    match g.nodes[i as usize].op {
        Op::C(c) => c,
        Op::H(k) => handles[k as usize],
        Op::Un(k, a) => un(k, v(a), exact),
        Op::Bin(k, a, b) => bin(k, v(a), v(b), exact),
        Op::Sel(m, a, b) => if v(m) != 0.0 { v(a) } else { v(b) },
        _ => unreachable!(),
    }
}

fn compile(g: &Graph, c: &Cluster, inp: &Inputs, z: usize) -> Prog {
    // Which steps' numbers are read later, so that their places can be handed on.
    let mut last: HashMap<u32, usize> = HashMap::new();
    for (t, &i) in c.steps.iter().enumerate() {
        let (a, n) = g.nodes[i as usize].op.args();
        for &x in &a[..n] { last.insert(x, t); }
    }
    for &o in &c.outs { last.insert(o, usize::MAX); }
    let mut reg: HashMap<u32, u16> = HashMap::new();
    let mut free: Vec<u16> = vec![];
    let mut regs = 0u16;
    let mut steps = vec![];
    let mut constants: Vec<(u16, f32)> = vec![];
    for (t, &i) in c.steps.iter().enumerate() {
        let node = &g.nodes[i as usize];
        let (a, n) = node.op.args();
        let mut r = [0u16; 3];
        for k in 0..n {
            let x = a[k];
            if let Some(&d) = reg.get(&x) { r[k] = d; continue; }
            // Numbers get a place of their own, never handed on, since they are filled once a thread.
            let constant = g.nodes[x as usize].constant;
            let d = if constant { regs += 1; regs - 1 } else { free.pop().unwrap_or_else(|| { regs += 1; regs - 1 }) };
            if constant {
                constants.push((d, value(g, x, inp.handles, inp.exact)));
                last.insert(x, usize::MAX);
            } else {
                steps.push(Do::Load(Load::Field(x), d));
            }
            reg.insert(x, d);
            r[k] = d;
        }
        for k in 0..n {
            if last.get(&a[k]) == Some(&t) && !a[..k].contains(&a[k]) { free.push(r[k]); }
        }
        if let Op::Z = node.op {
            let e = regs;
            regs += 1;
            constants.push((e, z as f32));
            reg.insert(i, e);
            continue;
        }
        let d = free.pop().unwrap_or_else(|| { regs += 1; regs - 1 });
        reg.insert(i, d);
        steps.push(match node.op {
            Op::S(k) => Do::Load(Load::Source(k), d),
            Op::P(k) => Do::Load(Load::Plane(k), d),
            Op::X => Do::X(d),
            Op::Y => Do::Y(d),
            Op::Un(k, _) => Do::Un(k, d, r[0]),
            Op::Bin(k, ..) => Do::Bin(k, d, r[0], r[1]),
            Op::Sel(..) => Do::Sel(d, r[0], r[1], r[2]),
            _ => unreachable!(),
        });
        if !last.contains_key(&i) { free.push(d); }
    }
    let outs = c.outs.iter().map(|o| (reg[o], *o)).collect();
    Prog { steps, constants, outs, regs: regs as usize }
}

#[inline(always)]
fn truth(b: bool) -> f32 { if b { 1.0 } else { 0.0 } }
fn un(k: Un, x: f32, exact: bool) -> f32 {
    match k {
        Un::Neg => -x, Un::Abs => x.abs(), Un::Sqrt => x.max(0.0).sqrt(), Un::Exp => x.exp(), Un::Not => 1.0 - x, Un::Floor => x.floor(),
        Un::Exp2 => if exact { x.exp2() } else { exp2(x) },
        Un::Log2 => if exact { x.log2() } else { log2(x) },
    }
}
fn bin(k: Bin, x: f32, y: f32, exact: bool) -> f32 {
    match k {
        Bin::Add => x + y, Bin::Sub => x - y, Bin::Mul => x * y, Bin::Div => x / y,
        Bin::Min => if x < y { x } else { y }, Bin::Max => if x > y { x } else { y },
        Bin::Gt => truth(x > y), Bin::Ge => truth(x >= y), Bin::And => x * y,
        Bin::Pow => if exact { x.powf(y) } else if x > 0.0 { exp2(y * log2(x)) } else { 0.0 },
    }
}

#[derive(Clone, Copy)]
struct Raw(*mut f32);
unsafe impl Send for Raw {}
unsafe impl Sync for Raw {}

type Reg = [f32; BLOCK];

fn points(g: &Graph, c: &Cluster, inp: &Inputs, z: usize, vals: &[Option<Field>]) -> Vec<(u32, Field)> {
    let prog = compile(g, c, inp, z);
    let r = c.rect;
    let mut bufs: Vec<Buf> = prog.outs.iter().map(|_| Buf::new(r.n())).collect();
    let raws: Vec<Raw> = bufs.iter_mut().map(|b| Raw(b.0.as_mut_ptr())).collect();
    let (w, h) = (r.w(), r.h());
    let scale = (1usize << (inp.base + c.grid as usize)) as f32;
    let row = |y: usize, regs: &mut Vec<Reg>| {
        let raws = &raws;
        for bx in (0..w).step_by(BLOCK) {
            let n = BLOCK.min(w - bx);
            for s in &prog.steps {
                match *s {
                    Do::Load(l, d) => {
                        let (data, at): (&[f32], usize) = match l {
                            Load::Field(i) => {
                                let (q, b) = vals[i as usize].as_ref().expect("a field is missing");
                                (&b.0, (r.y0 + y as i32 - q.y0) as usize * q.w() + (r.x0 - q.x0) as usize + bx)
                            }
                            Load::Source(k) => {
                                let (b, d) = &inp.sources[k as usize];
                                (b, (r.y0 as usize + y) * d[0] + r.x0 as usize + bx)
                            }
                            Load::Plane(k) => (inp.planes[z][k as usize], (r.y0 as usize + y) * inp.w + r.x0 as usize + bx),
                        };
                        regs[d as usize][..n].copy_from_slice(&data[at..at + n]);
                    }
                    Do::X(d) => for j in 0..n { regs[d as usize][j] = ((r.x0 as usize + bx + j) as f32 + 0.5) * scale; },
                    Do::Y(d) => regs[d as usize][..n].fill(((r.y0 as usize + y) as f32 + 0.5) * scale),
                    Do::Un(k, d, a) => {
                        // Places are read before they are written, one by one, so a step may write
                        // over its own argument.
                        let p = regs.as_mut_ptr();
                        let (o, x) = unsafe { ((*p.add(d as usize)).as_mut_ptr(), (*p.add(a as usize)).as_ptr()) };
                        macro_rules! go { ($e:expr) => { for j in 0..BLOCK { unsafe { let f = $e; *o.add(j) = f(*x.add(j)); } } } }
                        match (k, inp.exact) {
                            (Un::Neg, _) => go!(|x: f32| -x),
                            (Un::Abs, _) => go!(|x: f32| x.abs()),
                            (Un::Not, _) => go!(|x: f32| 1.0 - x),
                            (Un::Floor, _) => go!(|x: f32| x.floor()),
                            (Un::Sqrt, _) => go!(|x: f32| if x > 0.0 { x.sqrt() } else { 0.0 }),
                            (Un::Exp2, false) => go!(exp2),
                            (Un::Log2, false) => go!(log2),
                            (k, _) => for j in 0..n { unsafe { *o.add(j) = un(k, *x.add(j), true); } },
                        }
                    }
                    Do::Bin(k, d, a, b) => {
                        let p = regs.as_mut_ptr();
                        let (o, x, y) = unsafe { ((*p.add(d as usize)).as_mut_ptr(), (*p.add(a as usize)).as_ptr(), (*p.add(b as usize)).as_ptr()) };
                        macro_rules! go { ($e:expr) => { for j in 0..BLOCK { unsafe { let f = $e; *o.add(j) = f(*x.add(j), *y.add(j)); } } } }
                        match (k, inp.exact) {
                            (Bin::Add, _) => go!(|x: f32, y: f32| x + y),
                            (Bin::Sub, _) => go!(|x: f32, y: f32| x - y),
                            (Bin::Mul | Bin::And, _) => go!(|x: f32, y: f32| x * y),
                            (Bin::Div, _) => go!(|x: f32, y: f32| x / y),
                            (Bin::Min, _) => go!(|x: f32, y: f32| if x < y { x } else { y }),
                            (Bin::Max, _) => go!(|x: f32, y: f32| if x > y { x } else { y }),
                            (Bin::Gt, _) => go!(|x: f32, y: f32| truth(x > y)),
                            (Bin::Ge, _) => go!(|x: f32, y: f32| truth(x >= y)),
                            (Bin::Pow, false) => go!(|x: f32, y: f32| if x > 0.0 { exp2(y * log2(x)) } else { 0.0 }),
                            (Bin::Pow, true) => for j in 0..n { unsafe { *o.add(j) = (*x.add(j)).powf(*y.add(j)); } },
                        }
                    }
                    Do::Sel(d, m, a, b) => {
                        let p = regs.as_mut_ptr();
                        let (o, m, x, y) = unsafe { ((*p.add(d as usize)).as_mut_ptr(), (*p.add(m as usize)).as_ptr(), (*p.add(a as usize)).as_ptr(), (*p.add(b as usize)).as_ptr()) };
                        for j in 0..BLOCK { unsafe { *o.add(j) = if *m.add(j) != 0.0 { *x.add(j) } else { *y.add(j) }; } }
                    }
                }
            }
            for ((d, _), raw) in prog.outs.iter().zip(raws) {
                unsafe { std::ptr::copy_nonoverlapping(regs[*d as usize].as_ptr(), raw.0.add(y * w + bx), n) };
            }
        }
    };
    let fresh = || { let mut v = vec![[0.0f32; BLOCK]; prog.regs.max(1)]; for (d, c) in &prog.constants { v[*d as usize] = [*c; BLOCK]; } v };
    if r.n() * prog.steps.len() < 200_000 {
        let mut regs = fresh();
        for y in 0..h { row(y, &mut regs); }
    } else {
        (0..h).into_par_iter().with_min_len((h / 128).max(1)).for_each_init(fresh, |regs, y| row(y, regs));
    }
    prog.outs.iter().map(|(_, i)| *i).zip(bufs.into_iter().map(|b| (r, Arc::new(b)))).collect()
}

pub const K: [f32; 5] = [1.0 / 16.0, 4.0 / 16.0, 6.0 / 16.0, 4.0 / 16.0, 1.0 / 16.0];
#[inline]
fn hold(i: i32, n: usize) -> i32 { i.clamp(0, n as i32 - 1) }

fn rows(o: &mut [f32], w: usize, f: impl Fn(usize, &mut [f32]) + Sync) {
    if o.len() < 16_384 { for (y, l) in o.chunks_mut(w).enumerate() { f(y, l) } } else { o.par_chunks_mut(w).with_min_len(4).enumerate().for_each(|(y, l)| f(y, l)) }
}

/// Five taps, edges repeated, down then across, as `relief.rs: down` does it; `step` 2 halves the grid.
fn five(a: &Field, d: [usize; 2], r: Rect, step: i32) -> Buf {
    let (q, b) = (&a.0, &a.1.0);
    let mut tmp = Buf::new(r.h() * q.w());
    rows(&mut tmp.0, q.w(), |i, row| {
        row.fill(0.0);
        for (u, k) in K.iter().enumerate() {
            let s = (hold(step * (r.y0 + i as i32) + u as i32 - 2, d[1]) - q.y0) as usize;
            for (o, v) in row.iter_mut().zip(&b[s * q.w()..(s + 1) * q.w()]) { *o += k * v; }
        }
    });
    let mut out = Buf::new(r.n());
    let t = &tmp.0;
    rows(&mut out.0, r.w(), |i, row| {
        let src = &t[i * q.w()..(i + 1) * q.w()];
        let n = row.len();
        let at = |j: usize, v: usize| (hold(step * (r.x0 + j as i32) + v as i32 - 2, d[0]) - q.x0) as usize;
        // Away from the edges no index is held, and the loop is plain.
        let inner = |j: usize| { let c = step * (r.x0 + j as i32); c >= 2 && c + 2 < d[0] as i32 };
        let lo = (0..n).find(|&j| inner(j)).unwrap_or(n);
        let hi = (lo..n).rev().find(|&j| inner(j)).map_or(lo, |j| j + 1);
        for j in (0..lo).chain(hi..n) {
            let mut acc = 0.0f32;
            for (v, k) in K.iter().enumerate() { acc += k * src[at(j, v)]; }
            row[j] = acc;
        }
        if hi > lo {
            let s = &src[at(lo, 0)..];
            let step = step as usize;
            for (j, o) in row[lo..hi].iter_mut().enumerate() {
                let p = &s[j * step..j * step + 5];
                *o = K[0] * p[0] + K[1] * p[1] + K[2] * p[2] + K[3] * p[3] + K[4] * p[4];
            }
        }
    });
    out
}

fn up_taps(lo: i32, hi: i32, n: usize) -> Vec<[(i32, f32); 3]> {
    (lo..hi).map(|y| {
        let mut taps = [(0i32, 0.0f32); 3];
        let (mut count, mut sum) = (0, 0.0f32);
        for (u, k) in K.iter().enumerate() {
            let s = hold(y + u as i32 - 2, n);
            if s % 2 == 0 {
                let src = s / 2;
                if let Some(t) = taps[..count].iter_mut().find(|t| t.0 == src) { t.1 += k } else { taps[count] = (src, *k); count += 1 }
                sum += k;
            }
        }
        for t in &mut taps[..count] { t.1 /= sum; }
        taps
    }).collect()
}
/// `relief.rs: up`, on a rectangle.
fn grow(a: &Field, d: [usize; 2], r: Rect) -> Buf {
    let (q, b) = (&a.0, &a.1.0);
    let (tx, ty) = (up_taps(r.x0, r.x1, d[0]), up_taps(r.y0, r.y1, d[1]));
    let ix: Vec<[usize; 3]> = tx.iter().map(|t| t.map(|(s, k)| if k == 0.0 { (t[0].0 - q.x0) as usize } else { (s - q.x0) as usize })).collect();
    let mut tmp = Buf::new(q.h() * r.w());
    rows(&mut tmp.0, r.w(), |i, row| {
        let src = &b[i * q.w()..(i + 1) * q.w()];
        for ((o, t), s) in row.iter_mut().zip(&tx).zip(&ix) {
            *o = t[0].1 * src[s[0]] + t[1].1 * src[s[1]] + t[2].1 * src[s[2]];
        }
    });
    let mut out = Buf::new(r.n());
    let t = &tmp.0;
    rows(&mut out.0, r.w(), |y, row| {
        row.fill(0.0);
        for &(s, k) in &ty[y] {
            if k != 0.0 {
                let s = (s - q.y0) as usize;
                for (o, v) in row.iter_mut().zip(&t[s * r.w()..(s + 1) * r.w()]) { *o += k * v; }
            }
        }
    });
    out
}
/// The greatest (or least) value within a square of `k` places each way.
fn most(a: &Field, d: [usize; 2], r: Rect, k: i32, sign: f32) -> Buf {
    let (q, b) = (&a.0, &a.1.0);
    let mut tmp = Buf::new(q.h() * r.w());
    rows(&mut tmp.0, r.w(), |i, row| {
        let src = &b[i * q.w()..(i + 1) * q.w()];
        for (j, o) in row.iter_mut().enumerate() {
            let c = r.x0 + j as i32;
            let (l, h) = ((hold(c - k, d[0]) - q.x0) as usize, (hold(c + k, d[0]) - q.x0) as usize);
            *o = src[l..=h].iter().fold(f32::NEG_INFINITY, |m, v| { let v = sign * v; if v > m { v } else { m } });
        }
    });
    let mut out = Buf::new(r.n());
    let t = &tmp.0;
    rows(&mut out.0, r.w(), |i, row| {
        let c = r.y0 + i as i32;
        row.fill(f32::NEG_INFINITY);
        for y in hold(c - k, d[1])..=hold(c + k, d[1]) {
            let s = (y - q.y0) as usize;
            for (o, v) in row.iter_mut().zip(&t[s * r.w()..(s + 1) * r.w()]) { if *v > *o { *o = *v } }
        }
        for o in row { *o *= sign; }
    });
    out
}

/// The field read `dx`, `dy` places away, by the cubic through four places a side.
fn at(a: &Field, d: [usize; 2], r: Rect, by: [Result<&Field, f32>; 2], reach: f32) -> Buf {
    let (q, b) = (&a.0, &a.1.0);
    let mut out = Buf::new(r.n());
    let read = |f: &Result<&Field, f32>, x: i32, y: i32| match f { Ok((q, b)) => b.0[(y - q.y0) as usize * q.w() + (x - q.x0) as usize], Err(v) => *v }.clamp(-reach, reach);
    rows(&mut out.0, r.w(), |i, row| for (j, o) in row.iter_mut().enumerate() {
        let (x, y) = (r.x0 + j as i32, r.y0 + i as i32);
        let (px, py) = (x as f32 + read(&by[0], x, y), y as f32 + read(&by[1], x, y));
        let (fx, fy) = (px.floor(), py.floor());
        let (wx, wy) = (cubic(px - fx), cubic(py - fy));
        let mut acc = 0.0;
        for (v, wy) in wy.iter().enumerate() {
            let sy = (hold(fy as i32 + v as i32 - 1, d[1]) - q.y0) as usize * q.w();
            for (u, wx) in wx.iter().enumerate() { acc += wx * wy * b[sy + (hold(fx as i32 + u as i32 - 1, d[0]) - q.x0) as usize]; }
        }
        *o = acc;
    });
    out
}
fn cubic(t: f32) -> [f32; 4] {
    let (a, b) = (t * t, t * t * t);
    [0.5 * (-t + 2.0 * a - b), 0.5 * (2.0 - 5.0 * a + 3.0 * b), 0.5 * (t + 4.0 * a - 3.0 * b), 0.5 * (b - a)]
}

/// Runs the plan. Gives the outputs, and leaves what a next question can use in the store.
pub fn run(g: &Graph, p: &Plan, inp: &Inputs, store: &mut Store) -> Vec<Field> {
    let mut vals: Vec<Option<Field>> = vec![None; g.nodes.len()];
    for &i in &p.found {
        let i = i as usize;
        vals[i] = store.get(g.nodes[i].hash, &p.rects[i].unwrap());
        assert!(vals[i].is_some(), "a kept field went away while it was planned");
    }
    let whole = |i: u32| dims(inp.w, inp.h, inp.base + g.nodes[i as usize].grid as usize);
    let unit = |u: &Unit, z: usize, vals: &mut Vec<Option<Field>>| match u {
        Unit::Points(c) => for (i, f) in points(g, c, inp, z, vals) { vals[i as usize] = Some(f); },
        Unit::Gather(i) => {
            let r = p.rects[*i as usize].unwrap();
            let node = &g.nodes[*i as usize];
            let [a, dx, dy] = node.op.args().0;
            let f = vals[a as usize].as_ref().expect("a gather's field is missing");
            let buf = match node.op {
                Op::Shrink(_) => five(f, whole(a), r, 2),
                Op::Soften(_) => five(f, whole(a), r, 1),
                Op::Grow(_) => grow(f, whole(*i), r),
                Op::Most(_, k) => most(f, whole(a), r, i32::from(k), 1.0),
                Op::Least(_, k) => most(f, whole(a), r, i32::from(k), -1.0),
                Op::At(.., k) => {
                    let by = [dx, dy].map(|x| if g.nodes[x as usize].constant { Err(value(g, x, inp.handles, inp.exact)) } else { Ok(vals[x as usize].as_ref().expect("a move's field is missing")) });
                    at(f, whole(a), r, by, f32::from(k))
                }
                _ => unreachable!(),
            };
            vals[*i as usize] = Some((r, Arc::new(buf)));
        }
    };
    for (k, (before, each)) in p.passes.iter().enumerate() {
        for u in before {
            unit(u, 0, &mut vals);
            match u {
                Unit::Points(c) => for &o in &c.outs { store.put(g.nodes[o as usize].hash, vals[o as usize].as_ref().unwrap()); },
                Unit::Gather(i) => store.put(g.nodes[*i as usize].hash, vals[*i as usize].as_ref().unwrap()),
            }
        }
        if each.is_empty() { continue; }
        let sums: Vec<u32> = p.over[k + 1].clone();
        let mut acc: Vec<Buf> = sums.iter().map(|&i| {
            let mut b = Buf::new(p.rects[i as usize].unwrap().n());
            b.0.fill(if matches!(g.nodes[i as usize].op, Op::OverMax(_)) { f32::NEG_INFINITY } else { 0.0 });
            b
        }).collect();
        for z in 0..inp.planes.len() {
            for u in each { unit(u, z, &mut vals); }
            for (&i, o) in sums.iter().zip(&mut acc) {
                let r = p.rects[i as usize].unwrap();
                let node = g.nodes[i as usize].op;
                let (q, b) = vals[node.args().0[0] as usize].as_ref().expect("nothing to sum");
                let greatest = matches!(node, Op::OverMax(_));
                rows(&mut o.0, r.w(), |y, row| {
                    let at = (r.y0 + y as i32 - q.y0) as usize * q.w() + (r.x0 - q.x0) as usize;
                    let s = &b.0[at..at + row.len()];
                    if greatest { for (o, v) in row.iter_mut().zip(s) { if *v > *o { *o = *v } } } else { for (o, v) in row.iter_mut().zip(s) { *o += v } }
                });
            }
        }
        for (i, o) in sums.into_iter().zip(acc) {
            let f = (p.rects[i as usize].unwrap(), Arc::new(o));
            store.put(g.nodes[i as usize].hash, &f);
            vals[i as usize] = Some(f);
        }
    }
    g.outs.iter().map(|&o| vals[o as usize].clone().expect("an output was not made")).collect()
}
