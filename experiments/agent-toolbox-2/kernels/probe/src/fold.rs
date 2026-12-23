//! Three folds of one real region (its green light only, one plane of the merge),
//! all finished by the engine's own finish:
//!   the engine's f32 sums; sums in exact integers, from which a plane can be taken
//!   out again; and the few strongest planes of each place kept, so that a rule can
//!   be changed after the fold.
use crate::cpu::{differ, engine_level};
use crate::data::{Dump, bands};
use rayon::prelude::*;
use std::time::Instant;
use strehl_core::pyramid::{BandMerge, FrameWorkspace, LevelSize, MergeConfig, Workspace, reduce};

/// One plane at one level, as every fold below reads it.
pub struct Plane {
    /// By level: the coefficient, the pooled evidence, the weight, the unit of
    /// noise, the energy's own ratio to it, the plain energy.
    pub l: Vec<Vec<f32>>,
    pub ev: Vec<Vec<f32>>,
    pub w: Vec<Vec<f32>>,
    pub var: Vec<Vec<f32>>,
    pub light: Vec<Vec<f32>>,
    pub z: Vec<Vec<f32>>,
    pub e: Vec<Vec<f32>>,
    pub luma: Vec<f32>,
    pub beta: Vec<f32>,
}
const POWERS: [f32; 7] = [8.0, 8.0, 8.0, 8.0, 7.8399997, 5.6, 4.0];

pub fn plane(d: &Dump, j: usize, sizes: &[LevelSize], power: &[f32]) -> (Plane, Vec<f32>) {
    let p = d.read(j);
    let luma: Vec<f32> = p[1].par_iter().zip(&p[2]).map(|(a, b)| 0.5 * (a + b)).collect();
    let b = bands(&luma, &p[12], sizes);
    let nb = sizes.len() - 1;
    let mut o = Plane { l: vec![], ev: vec![], w: vec![], var: vec![], light: vec![], z: vec![], e: vec![], luma, beta: d.beta[j].clone() };
    let mut scratch = vec![0.0f32; sizes[0].pixels() + sizes[0].width];
    for k in 0..nb {
        let n = sizes[k].pixels();
        let mut next = vec![0.0f32; n];
        if k > 0 { reduce(&o.ev[k - 1], sizes[k - 1], &mut next, &mut scratch) }
        let (mut ev, mut w, mut z, mut s, mut a, mut c) = (vec![0.0; n], vec![0.0; n], vec![0.0f32; n], vec![0.0; n], vec![0.0; n], vec![0.0; n]);
        engine_level(k == 0, o.beta[k], power[k], ((1u32 << (k + 1)) - 1) as f32, &b.energy[k], b.variance.level(k), b.luma.level(k), &next, &mut ev, &mut w, [&mut z, &mut s, &mut a, &mut c]);
        o.ev.push(ev); o.w.push(w); o.z.push(s);
        o.l.push(b.luma.level(k).to_vec());
        o.var.push(b.variance.level(k).to_vec());
        o.light.push(b.light.level(k).to_vec());
        o.e.push(b.energy[k].clone());
    }
    let mut base = vec![0.0f32; sizes[nb].pixels()];
    reduce(&o.w[nb - 1], sizes[nb - 1], &mut base, &mut scratch);
    o.w.push(base);
    o.l.push(b.luma.level(nb).to_vec());
    (o, p[12].clone())
}

// ------------------------------------------------------------- exact sums
/// A signed number of 256 bits. The weights span 2^-87 to 2^116.
type Big = [u64; 4];
#[inline]
fn put(big: &mut Big, v: i64, shift: u32) {
    let (limb, sh) = ((shift / 64) as usize, shift % 64);
    let v = i128::from(v) << sh;
    let ext = (v >> 127) as u64;
    let parts = [v as u64, (v >> 64) as u64];
    let mut carry = false;
    for (q, b) in big[limb..].iter_mut().enumerate() {
        let x = parts.get(q).copied().unwrap_or(ext);
        let (s, c1) = b.overflowing_add(x);
        let (s, c2) = s.overflowing_add(u64::from(carry));
        *b = s;
        carry = c1 | c2;
        if q >= 1 && !carry && ext == 0 { break }
        if q >= 1 && carry && ext == !0 { break }
    }
}
fn real(b: &Big) -> f64 {
    let neg = b[3] >> 63 == 1;
    let mut m = *b;
    if neg {
        let mut c = true;
        for x in &mut m { let (s, o) = (!*x).overflowing_add(u64::from(c)); *x = s; c = o; }
    }
    let v = m.iter().rev().fold(0.0f64, |a, x| a * 18_446_744_073_709_551_616.0 + *x as f64);
    if neg { -v } else { v }
}
/// A weight as fifteen bits and a power of two (eight were tried first: 0.65 % of
/// the dragonfly's places then moved by over 1 DN).
#[inline]
fn split(w: f32) -> (i64, u32) {
    let b = w.to_bits();
    let m = (((b & 0x007f_ffff) | 0x0080_0000) + (1 << 8)) >> 9;
    (i64::from(m), (b >> 23) - 40)
}
#[inline]
fn fixed(l: f32) -> i64 { (l * 256.0).round_ties_even() as i64 }

/// One weighed coefficient into its three exact sums.
pub fn exact_put(num: &mut Big, den: &mut Big, sum: &mut i64, w: f32, l: f32) {
    let l = fixed(l);
    *sum += l;
    if w > 0.0 {
        let (m, at) = split(w);
        put(num, m * l, at);
        put(den, m, at);
    }
}

/// The two greatest of a value with their planes, so that one can go.
#[derive(Clone, Copy)]
struct Two { a: f32, pa: u16, b: f32 }
impl Two {
    fn none() -> Two { Two { a: f32::NEG_INFINITY, pa: u16::MAX, b: f32::NEG_INFINITY } }
    fn put(&mut self, v: f32, p: u16) { if v > self.a { self.b = self.a; self.a = v; self.pa = p } else if v > self.b { self.b = v } }
    fn without(&self, p: u16) -> f32 { if self.pa == p { self.b } else { self.a } }
}
struct Exact { num: Vec<Vec<Big>>, den: Vec<Vec<Big>>, sum: Vec<Vec<i64>>, z: Vec<Vec<i64>>, e: Vec<Vec<i64>>, zmax: Vec<Vec<Two>>, lo: Vec<Two>, hi: Vec<Two>, n: u32 }
impl Exact {
    fn new(s: &[LevelSize]) -> Self {
        let g = || s.iter().map(|s| vec![[0u64; 4]; s.pixels()]).collect::<Vec<_>>();
        let i = || s.iter().map(|s| vec![0i64; s.pixels()]).collect::<Vec<_>>();
        Exact { num: g(), den: g(), sum: i(), z: i(), e: i(), zmax: s.iter().map(|s| vec![Two::none(); s.pixels()]).collect(), lo: vec![Two::none(); s[0].pixels()], hi: vec![Two::none(); s[0].pixels()], n: 0 }
    }
    /// Put a plane in (`sign` 1) or take it out (`sign` -1).
    fn sums(&mut self, p: &Plane, sign: i64) {
        for k in 0..p.l.len() {
            self.num[k].par_iter_mut().zip(&mut self.den[k]).zip(&mut self.sum[k]).zip(p.w[k].par_iter().zip(&p.l[k])).with_min_len(4096).for_each(|(((n, d), s), (w, l))| {
                let l = fixed(*l);
                *s += sign * l;
                if *w > 0.0 { let (m, at) = split(*w); put(n, sign * m * l, at); put(d, sign * m, at) }
            });
            if k < p.z.len() {
                self.z[k].par_iter_mut().zip(&mut self.e[k]).zip(p.z[k].par_iter().zip(&p.e[k])).with_min_len(4096).for_each(|((z, e), (pz, pe))| { *z += sign * fixed(*pz); *e += sign * fixed(*pe); });
            }
        }
        self.n = self.n.wrapping_add_signed(sign as i32);
    }
    fn add(&mut self, p: &Plane, j: usize) {
        self.sums(p, 1);
        for k in 0..p.z.len() { self.zmax[k].par_iter_mut().zip(&p.z[k]).for_each(|(t, z)| t.put(*z, j as u16)) }
        self.lo.par_iter_mut().zip(&mut self.hi).zip(&p.luma).for_each(|((l, h), v)| { l.put(-*v, j as u16); h.put(*v, j as u16) });
    }
    /// Into the engine's totals; `gone` is a plane taken out of the sums before.
    fn finish(&self, w: usize, h: usize, cfg: MergeConfig, ws: &mut Workspace, gone: u16) -> Vec<f32> {
        let mut m = BandMerge::new(w, h, 1, cfg);
        {
            let t = m.totals_mut();
            for k in 0..self.num.len() {
                for i in 0..self.num[k].len() {
                    let d = real(&self.den[k][i]);
                    if d > 0.0 { t.den[k][i] = 1.0; t.num[k][i] = (real(&self.num[k][i]) / d / 256.0 / 65536.0) as f32 }
                    t.usum[k][i] = (self.sum[k][i] as f64 / 256.0) as f32;
                    if k + 1 < self.num.len() {
                        t.zmax[k][i] = self.zmax[k][i].without(gone).max(0.0);
                        t.zsum[k][i] = (self.z[k][i] as f64 / 256.0) as f32;
                        t.lsum[k][i] = t.usum[k][i];
                        t.esum[k][i] = (self.e[k][i] as f64 / 256.0) as f32;
                    }
                }
            }
            for i in 0..self.lo.len() { t.lo[0][i] = -self.lo[i].without(gone); t.hi[0][i] = self.hi[i].without(gone) }
        }
        for _ in 0..self.n { m.note_external_frame() }
        m.finish(ws).remove(0)
    }
}

// ------------------------------------------------------- a rule bound later
/// A rule as a function of what is kept of a plane at a place: the weight.
#[derive(Clone, Copy)]
pub struct RuleOf { pub power: f32, pub floor: Option<(f32, f32)>, pub gate: f32 }
fn weigh(r: &RuleOf, k: usize, ev: f32, unit: f32, var: f32, beta: f32, light: f32) -> f32 {
    let floor_of = crate::kernels::ContrastFloor { least: r.floor.map_or(0.0, |f| f.0), full: r.floor.map_or(1.0, |f| f.1) };
    let levels = ((1u32 << (k + 1)) - 1) as f32;
    let eff = unit * ev / levels;
    let (e, f) = (if r.floor.is_some() { floor_of.evidence::<f32>(eff / unit, unit, light) * unit } else { eff }, r.gate * beta * var.max(0.0));
    crate::kernels::weight::<f32>((e - f).max(0.0), f, r.power * POWERS[k] / 8.0)
}
#[derive(Clone, Copy)]
struct Kept { key: f32, l: f32, var: f32, light: f32, j: u16 }
/// The fold of levels 0 to 3 by a rule bound later, from the `n` strongest planes a
/// place kept; coarser levels by the engine's weights.
struct Few { n: usize, at: Vec<Vec<Kept>>, rest: Option<Vec<Vec<Bin>>> }
/// The planes that are not among the strongest, together by the octave of their
/// evidence: how many, and the sums of what a rule reads.
#[derive(Clone, Copy, Default)]
struct Bin { n: f32, l: f32, key: f32, light: f32, unit: f32, var: f32 }
const BINS: usize = 12;
fn bin_of(key: f32) -> usize { (((key.to_bits() >> 23) as i32 - 125).clamp(0, BINS as i32 - 1)) as usize }

pub fn main(a: &[String]) {
    let (w, h): (usize, usize) = (a[2].parse().unwrap(), a[3].parse().unwrap());
    let d = Dump::open(&a[0], a[1].parse().unwrap(), w, h);
    let step: usize = a[4].parse().unwrap();
    let js: Vec<usize> = (0..d.planes()).step_by(step).collect();
    let cfg = MergeConfig { bands: 7, ..Default::default() };
    let sizes = d.sizes();
    let nl = sizes.len();
    let powers: Vec<f32> = (0..nl - 1).map(|k| cfg.exponent_at(k, nl - 1)).collect();
    println!("data {} region {} of {w} x {h}; {} planes of {}; powers {powers:?}", d.dir, d.region, js.len(), d.planes());
    let mut ws = Workspace::new(&sizes);
    let mut fw = FrameWorkspace::new(&sizes, 1);
    let (mut engine, mut back, mut halves) = (BandMerge::new(w, h, 1, cfg), BandMerge::new(w, h, 1, cfg), [BandMerge::new(w, h, 1, cfg), BandMerge::new(w, h, 1, cfg)]);
    let mut copy = BandMerge::new(w, h, 1, cfg);
    let (mut exact, mut exact_back, mut never) = (Exact::new(&sizes), Exact::new(&sizes), Exact::new(&sizes));
    let gone = js[js.len() / 2];
    let mut f32_less = BandMerge::new(w, h, 1, cfg); // folded with the plane, taken out by subtraction
    let mut f32_never = BandMerge::new(w, h, 1, cfg);
    let rules = [
        ("today", RuleOf { power: 8.0, floor: None, gate: 2.0 }),
        ("power 4", RuleOf { power: 4.0, floor: None, gate: 2.0 }),
        ("power 2", RuleOf { power: 2.0, floor: None, gate: 2.0 }),
        ("gate 4", RuleOf { power: 8.0, floor: None, gate: 4.0 }),
        ("contrast floor 0.04 to 0.08", RuleOf { power: 8.0, floor: Some((0.04, 0.08)), gate: 2.0 }),
    ];
    let mut full: Vec<BandMerge> = rules.iter().map(|_| BandMerge::new(w, h, 1, cfg)).collect();
    let mut few: Vec<Few> = [(8usize, false), (16, false), (4, true), (8, true)].iter().map(|(n, rest)| Few { n: *n, rest: rest.then(|| (0..4).map(|k| vec![Bin::default(); BINS * sizes[k].pixels()]).collect()), at: (0..4).map(|k| vec![Kept { key: -1.0, l: 0.0, var: 0.0, light: 0.0, j: 0 }; n * sizes[k].pixels()]).collect() }).collect();
    let (mut t_f32, mut t_exact, mut t_all) = (0.0, 0.0, Instant::now());
    let _ = &mut t_all;
    for (q, &j) in js.iter().enumerate() {
        let (p, var) = plane(&d, j, &sizes, &powers);
        fw.next_frame();
        engine.add_frame_with_gain(&[&p.luma], &p.luma, &var, Some(&p.beta), &mut fw);
        halves[(q >= js.len() / 2) as usize].add_frame_with_gain(&[&p.luma], &p.luma, &var, Some(&p.beta), &mut fw);
        if j != gone { f32_never.add_frame_with_gain(&[&p.luma], &p.luma, &var, Some(&p.beta), &mut fw) }
        let t = Instant::now();
        sum_f32(&mut copy, &p, None);
        t_f32 += t.elapsed().as_secs_f64();
        hull(&mut copy, &p);
        sum_f32(&mut f32_less, &p, None);
        hull(&mut f32_less, &p);
        let t = Instant::now();
        exact.sums(&p, 1);
        t_exact += t.elapsed().as_secs_f64();
        exact.n -= 1;
        exact.sums(&p, -1);
        exact.n += 1;
        exact.add(&p, j);
        if j != gone { never.add(&p, j) }
        for ((_, r), m) in rules.iter().zip(&mut full) {
            let nw: Vec<Vec<f32>> = (0..4).map(|k| rule_weights(r, k, &p)).collect();
            sum_f32(m, &p, Some(&nw));
            hull(m, &p);
        }
        for f in &mut few {
            for k in 0..4 {
                let n = f.n;
                let mut none: Vec<Bin> = Vec::new();
                let rest = match &mut f.rest { Some(r) => &mut r[k], None => &mut none };
                let bins = if rest.is_empty() { 0 } else { BINS };
                let rest = rest.as_mut_ptr() as usize;
                f.at[k].par_chunks_exact_mut(n).enumerate().with_min_len(4096).for_each(|(i, at)| {
                    let mut x = Kept { key: p.ev[k][i], l: p.l[k][i], var: p.var[k][i], light: p.light[k][i], j: j as u16 };
                    let (q, least) = at.iter().enumerate().fold((0, f32::MAX), |a, (q, x)| if x.key < a.1 { (q, x.key) } else { a });
                    if x.key > least { std::mem::swap(&mut at[q], &mut x) }
                    if bins > 0 && x.key >= 0.0 {
                        // SAFETY: each place has bins of its own.
                        let b = unsafe { &mut *(rest as *mut Bin).add(i * BINS + bin_of(x.key)) };
                        let unit = (d.beta[x.j as usize][k] * x.var.max(0.0)).max(strehl_core::pyramid::noise_unit_min());
                        b.n += 1.0; b.l += x.l; b.key += x.key; b.light += x.light; b.unit += unit; b.var += d.beta[x.j as usize][k] * x.var.max(0.0);
                    }
                });
            }
        }
    }
    // The same planes the other way round.
    for &j in js.iter().rev() {
        let (p, var) = plane(&d, j, &sizes, &powers);
        fw.next_frame();
        back.add_frame_with_gain(&[&p.luma], &p.luma, &var, Some(&p.beta), &mut fw);
        exact_back.add(&p, j);
    }
    let mp = sizes.iter().map(|s| s.pixels()).sum::<usize>() as f64 / 1e6 * js.len() as f64;
    let today = engine.finish(&mut ws);
    let today = &today[0];
    println!("the copied level kernel in the engine's totals against the engine's own merge: {} of {} values differ in bits", differ(&copy.finish(&mut ws)[0], today), today.len());
    say("engine, planes in the other order", &back.finish(&mut ws)[0], today);
    let [mut one, two] = halves;
    one.absorb(&two);
    say("engine, two halves joined", &one.finish(&mut ws)[0], today);
    let ex = exact.finish(w, h, cfg, &mut ws, u16::MAX);
    say("exact sums against the engine", &ex, today);
    say("exact sums, the other order", &exact_back.finish(w, h, cfg, &mut ws, u16::MAX), &ex);
    println!("sums of one plane, 32 threads: f32 {:.2}, exact {:.2} ms a megaplace (weight, coefficient, plain sum; exact also the gate's two sums)", 1e3 * t_f32 / mp, 1e3 * t_exact / mp);
    // One plane taken out again.
    let (p, _) = plane(&d, gone, &sizes, &powers);
    let t = Instant::now();
    exact.sums(&p, -1);
    println!("taking plane {gone} out of the exact sums: {:.0} ms for the region", 1e3 * t.elapsed().as_secs_f64());
    let nv = never.finish(w, h, cfg, &mut ws, u16::MAX);
    say("exact, plane taken out, against never folded", &exact.finish(w, h, cfg, &mut ws, gone as u16), &nv);
    say("  (what the plane had done)", &ex, &nv);
    {
        let t = f32_less.totals_mut();
        for k in 0..nl {
            for i in 0..sizes[k].pixels() {
                t.num[k][i] -= p.w[k][i] * (p.l[k][i] / 65536.0);
                t.den[k][i] -= p.w[k][i];
                t.usum[k][i] -= p.l[k][i];
            }
        }
        // bounds and the gate's sums as if never folded: only the subtraction is on trial
        let f = f32_never.totals_mut();
        for (a, b) in [(t.zmax, f.zmax), (t.zsum, f.zsum), (t.lsum, f.lsum), (t.esum, f.esum), (t.lo, f.lo), (t.hi, f.hi)] { a.clone_from_slice(b) }
    }
    let mut m = f32_less;
    // the count of planes, by a merge that never held it
    let mut n = BandMerge::new(w, h, 1, cfg);
    { let (a, b) = (m.totals_mut(), n.totals_mut());
      for (a, b) in [(a.num, b.num), (a.usum, b.usum), (a.den, b.den), (a.zmax, b.zmax), (a.zsum, b.zsum), (a.lsum, b.lsum), (a.esum, b.esum), (a.lo, b.lo), (a.hi, b.hi)] { b.clone_from_slice(a) } }
    for _ in 1..js.len() { n.note_external_frame() }
    say("f32, plane taken out by subtraction, against never folded", &n.finish(&mut ws)[0], &f32_never.finish(&mut ws)[0]);

    // Rules changed after the fold.
    let base: Vec<Vec<f32>> = full.iter().map(|m| m.finish(&mut ws).remove(0)).collect();
    for ((name, r), exact) in rules.iter().zip(&base) {
        say(&format!("rule '{name}', all planes, against today"), exact, today);
        for f in &few {
            let mut m = BandMerge::new(w, h, 1, cfg);
            { let (a, b) = (engine.totals_mut(), m.totals_mut());
              for (a, b) in [(a.num, b.num), (a.usum, b.usum), (a.den, b.den), (a.zmax, b.zmax), (a.zsum, b.zsum), (a.lsum, b.lsum), (a.esum, b.esum), (a.lo, b.lo), (a.hi, b.hi)] { b.clone_from_slice(a) } }
            for _ in 0..js.len() { m.note_external_frame() }
            let mut t_rule = 0.0;
            for k in 0..4 {
                let t = Instant::now();
                let tot = m.totals_mut();
                let rest = f.rest.as_ref().map(|r| &r[k][..]);
                tot.num[k].par_iter_mut().zip(&mut tot.den[k]).zip(f.at[k].par_chunks_exact(f.n)).enumerate().with_min_len(4096).for_each(|(i, ((n, dn), at))| {
                    (*n, *dn) = (0.0, 0.0);
                    for x in at.iter().filter(|x| x.key > 0.0) {
                        let beta = d.beta[x.j as usize][k];
                        let unit = (beta * x.var.max(0.0)).max(strehl_core::pyramid::noise_unit_min());
                        let w = weigh(r, k, x.key, unit, x.var, beta, x.light);
                        *n += w * (x.l / 65536.0);
                        *dn += w;
                    }
                    for b in rest.map_or(&[][..], |r| &r[i * BINS..(i + 1) * BINS]).iter().filter(|b| b.n > 0.0) {
                        let w = weigh(r, k, b.key / b.n, b.unit / b.n, b.var / b.n, 1.0, b.light / b.n);
                        *n += w * (b.l / 65536.0);
                        *dn += w * b.n;
                    }
                });
                t_rule += t.elapsed().as_secs_f64();
            }
            say(&format!("   from the {} strongest planes a place{} ({:.0} ms)", f.n, if f.rest.is_some() { " and the rest by octave" } else { "" }, 1e3 * t_rule), &m.finish(&mut ws)[0], exact);
        }
    }
}

pub fn rule_weights(r: &RuleOf, k: usize, p: &Plane) -> Vec<f32> {
    let beta = p.beta[k];
    p.ev[k].par_iter().zip(&p.var[k]).zip(&p.light[k]).map(|((ev, v), l)| {
        let unit = (beta * v.max(0.0)).max(strehl_core::pyramid::noise_unit_min());
        weigh(r, k, *ev, unit, *v, beta, *l)
    }).collect()
}
pub fn sum_f32(m: &mut BandMerge, p: &Plane, weights: Option<&[Vec<f32>]>) {
    let t = m.totals_mut();
    for k in 0..p.l.len() {
        let w = weights.and_then(|w| w.get(k)).unwrap_or(&p.w[k]);
        t.num[k].par_iter_mut().zip(&mut t.usum[k]).zip(&mut t.den[k]).zip(w.par_iter().zip(&p.l[k])).with_min_len(4096).for_each(|(((n, u), d), (w, l))| {
            *d += w;
            *n += w * (l / 65536.0);
            *u += l;
        });
    }
}
pub fn hull(m: &mut BandMerge, p: &Plane) {
    {
        let t = m.totals_mut();
        for k in 0..p.z.len() {
            for i in 0..p.z[k].len() {
                t.zmax[k][i] = t.zmax[k][i].max(p.z[k][i]);
                t.zsum[k][i] += p.z[k][i];
                t.lsum[k][i] += p.l[k][i];
                t.esum[k][i] += p.e[k][i];
            }
        }
        for i in 0..p.luma.len() { t.lo[0][i] = t.lo[0][i].min(p.luma[i]); t.hi[0][i] = t.hi[0][i].max(p.luma[i]) }
    }
    m.note_external_frame();
}
fn say(what: &str, a: &[f32], b: &[f32]) {
    let mut d: Vec<f32> = a.iter().zip(b).map(|(a, b)| (a - b).abs()).collect();
    let bits = differ(a, b);
    let over = d.iter().filter(|d| **d > 1.0).count() as f64 / d.len() as f64;
    let n = d.len();
    let mut q = |f: f64| { let i = ((n - 1) as f64 * f) as usize; *d.select_nth_unstable_by(i, f32::total_cmp).1 };
    println!("{what}: bits differ at {:.2} %, DN apart: median {:.4}, 99 % {:.3}, 99.9 % {:.2}, most {:.1}; over 1 DN at {:.3} %", 100.0 * bits as f64 / n as f64, q(0.5), q(0.99), q(0.999), q(1.0), 100.0 * over);
}
