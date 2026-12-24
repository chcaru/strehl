//! The one source against the engine's own CPU code: bits and speed.
use crate::data::{Dump, bands, time};
use crate::kernels::{self, AtEvidence, ContrastFloor, Empty, Level};
use crate::lang::{self, BLOCK, Interp, Val};
use rayon::prelude::*;
use strehl_core::portable_math as pm;
use strehl_core::pyramid::noise_unit_min;

pub const GATE: f32 = 2.0;
pub const RATIO: f32 = 2.0;

/// `pyramid.rs: fused_pooled_level` with its `select_weight`, copied word for word
/// for the default route (both are private); `fold` checks the copy against the
/// engine's own merge.
#[allow(clippy::too_many_arguments)]
#[inline(never)]
pub fn engine_level(
    first: bool, beta: f32, p: f32, levels: f32,
    sq: &[f32], vv: &[f32], lv: &[f32], ev_next: &[f32],
    ev: &mut [f32], w: &mut [f32], held: [&mut [f32]; 4],
) {
    const CHUNK: usize = 1 << 13;
    let unit_min = noise_unit_min();
    let unit = |v: f32| (beta * v.max(0.0)).max(unit_min);
    let select = |excess: f32, floor: f32, p: f32| -> f32 {
        if excess <= 0.0 { return 0.0; }
        let r = excess / floor.max(1.0) / 64.0;
        if p == 1.0 { r } else if p == 2.0 { r * r } else { pm::exp((p * pm::ln(r)).clamp(-60.0, 80.0)) }
    };
    let one = |i: usize, ev: &mut f32, w: &mut f32| {
        let (v, e) = (vv[i], sq[i]);
        *ev = if first { e / unit(v) } else { RATIO * ev_next[i] + e / unit(v) };
        let eff = unit(v) * *ev / levels;
        let floor = GATE * beta * v.max(0.0);
        *w = select((eff - floor).max(0.0), floor, p);
    };
    let [zmax, zsum, lsum, esum] = held;
    ev.par_chunks_mut(CHUNK)
        .zip(w.par_chunks_mut(CHUNK))
        .zip(zmax.par_chunks_mut(CHUNK))
        .zip(zsum.par_chunks_mut(CHUNK))
        .zip(lsum.par_chunks_mut(CHUNK))
        .zip(esum.par_chunks_mut(CHUNK))
        .enumerate()
        .for_each(|(c, (((((evc, wc), zmc), zsc), lsc), esc))| {
            for j in 0..evc.len() {
                let i = c * CHUNK + j;
                one(i, &mut evc[j], &mut wc[j]);
                let e = sq[i];
                let z = e / (beta * vv[i].max(0.0)).max(unit_min);
                zmc[j] = zmc[j].max(z);
                zsc[j] += z;
                lsc[j] += lv[i];
                esc[j] += e;
            }
        });
}

/// The one source, sixteen lanes at a time (one, without AVX-512).
#[allow(clippy::too_many_arguments)]
#[inline(never)]
pub fn wide_level(
    first: bool, beta: f32, p: f32, levels: f32, patch: &(impl AtEvidence + Sync),
    sq: &[f32], vv: &[f32], lv: &[f32], ev_next: &[f32], light: &[f32],
    out: [&mut [f32]; 6],
) {
    const CHUNK: usize = 1 << 13;
    let n = sq.len();
    let out = out.map(|o| o.as_mut_ptr() as usize);
    (0..n.div_ceil(CHUNK)).into_par_iter().for_each(|c| {
        let (a, b) = (c * CHUNK, ((c + 1) * CHUNK).min(n));
        #[cfg(target_feature = "avx512f")]
        let a = unsafe {
            use crate::lang::wide::F16;
            use core::arch::x86_64::*;
            let ld = |s: &[f32], i: usize| F16(_mm512_loadu_ps(s.as_ptr().add(i)));
            let k = numbers::<F16>(beta, p, levels);
            let mut i = a;
            while i + 16 <= b {
                let o = out.map(|o| (o as *mut f32).add(i));
                let held = [2, 3, 4, 5].map(|h| F16(_mm512_loadu_ps(o[h])));
                let r = kernels::level(&k, first, patch, ld(sq, i), ld(vv, i), ld(lv, i), || ld(ev_next, i), || ld(light, i), held);
                for (o, r) in o.iter().zip(r) { _mm512_storeu_ps(*o, r.0) }
                i += 16;
            }
            i
        };
        let k = numbers::<f32>(beta, p, levels);
        for i in a..b {
            unsafe {
                let o = out.map(|o| (o as *mut f32).add(i));
                let held = [2, 3, 4, 5].map(|h| *o[h]);
                let r = kernels::level(&k, first, patch, sq[i], vv[i], lv[i], || ev_next[i], || light[i], held);
                for (o, r) in o.iter().zip(r) { **o = r }
            }
        }
    });
}
pub fn numbers<V: Val>(beta: f32, p: f32, levels: f32) -> Level<V> {
    Level { beta: V::k(beta), gate: V::k(GATE), p: V::k(p), ratio: V::k(RATIO), levels: V::k(levels), unit_min: V::k(noise_unit_min()) }
}

pub fn differ(a: &[f32], b: &[f32]) -> usize {
    a.iter().zip(b).filter(|(a, b)| a.to_bits() != b.to_bits()).count()
}

/// Repeat a region's samples until they fill a whole frame's merge grid.
fn fill(v: &[f32], n: usize) -> Vec<f32> {
    v.iter().copied().cycle().take(n).collect()
}

/// A plane's evidence chain up to level `k`, and the tape of the level kernel.
pub fn tape_of(first: bool, levels: f32, patch: &impl AtEvidence) -> Vec<lang::Op> {
    use lang::T;
    lang::record(|| {
        let i = lang::input;
        let c = Level { beta: lang::param(0), gate: T::k(GATE), p: lang::param(1), ratio: T::k(RATIO), levels: T::k(levels), unit_min: T::k(noise_unit_min()) };
        let held = [i(5), i(6), i(7), i(8)];
        let r = kernels::level(&c, first, patch, i(0), i(1), i(2), || i(3), || i(4), held);
        for (o, r) in r.into_iter().enumerate() { lang::output(o as u8, r) }
    })
}

pub fn main(a: &[String]) {
    let (w, h): (usize, usize) = (a[2].parse().unwrap(), a[3].parse().unwrap());
    let d = Dump::open(&a[0], a[1].parse().unwrap(), w, h);
    let frame = 4752 * 3168;
    let lanes = if cfg!(target_feature = "avx512f") { "16 lanes, AVX-512" } else { "1 lane, baseline build" };
    println!("data {} region {} of {w} x {h}, plane {}; build: {lanes}", d.dir, d.region, a[4]);
    let j: usize = a[4].parse().unwrap();
    let p = d.read(j);
    let luma: Vec<f32> = p[1].iter().zip(&p[2]).map(|(a, b)| 0.5 * (a + b)).collect();
    let b = bands(&luma, &p[12], &d.sizes());
    let beta = d.beta[j][0];
    let floor = ContrastFloor { least: 0.04, full: 0.08 };
    let src: Vec<Vec<f32>> = [&b.energy[0][..], b.variance.level(0), b.luma.level(0), b.light.level(0)].map(|v| fill(v, frame)).into();
    let zeros = || vec![0.0f32; frame];
    let mut one: [Vec<f32>; 6] = std::array::from_fn(|_| zeros());
    let mut two: [Vec<f32>; 6] = std::array::from_fn(|_| zeros());
    // bits, both forms of the kernel: the finest level, and one with a finer level
    for (first, levels, power) in [(true, 1.0, 8.0), (false, 7.0, 8.0), (false, 31.0, 7.8399997), (false, 63.0, 5.6)] {
        let next = &src[3]; // any positive field serves as the finer level's evidence here
        let [ev, w, h0, h1, h2, h3] = &mut one;
        engine_level(first, beta, power, levels, &src[0], &src[1], &src[2], next, ev, w, [h0, h1, h2, h3]);
        let [ev, w, h0, h1, h2, h3] = &mut two;
        wide_level(first, beta, power, levels, &Empty, &src[0], &src[1], &src[2], next, &src[3], [ev, w, h0, h1, h2, h3]);
        let n: usize = one.iter().zip(&two).map(|(a, b)| differ(a, b)).sum();
        let on = one[1].iter().filter(|w| **w > 0.0).count();
        println!("level, first {first}, power {power}: {n} of {} values differ in bits; {:.1} % of places have a weight", 6 * frame, 100.0 * on as f64 / frame as f64);
    }
    for threads in [1usize, 16] {
        let pool = rayon::ThreadPoolBuilder::new().num_threads(threads).build().unwrap();
        pool.install(|| {
            let t_engine = time(7, || {
                let [ev, w, h0, h1, h2, h3] = &mut one;
                engine_level(true, beta, 8.0, 1.0, &src[0], &src[1], &src[2], &[], ev, w, [h0, h1, h2, h3]);
            });
            let t_one = time(7, || {
                let [ev, w, h0, h1, h2, h3] = &mut two;
                wide_level(true, beta, 8.0, 1.0, &Empty, &src[0], &src[1], &src[2], &[], &src[3], [ev, w, h0, h1, h2, h3]);
            });
            let t_patch = time(7, || {
                let [ev, w, h0, h1, h2, h3] = &mut two;
                wide_level(true, beta, 8.0, 1.0, &floor, &src[0], &src[1], &src[2], &[], &src[3], [ev, w, h0, h1, h2, h3]);
            });
            // The tape, no compiler.
            let tape = tape_of(true, 1.0, &floor);
            let bare = tape_of(true, 1.0, &Empty);
            let mut run = |tape: &[lang::Op]| {
                let out: Vec<usize> = two.iter_mut().map(|o| o.as_mut_ptr() as usize).collect();
                time(5, || {
                    (0..frame.div_ceil(BLOCK * 16)).into_par_iter().for_each_init(|| Interp::new(tape), |it, c| {
                        for q in 0..16 {
                            let at = (c * 16 + q) * BLOCK;
                            if at >= frame { break }
                            let n = BLOCK.min(frame - at);
                            let o: Vec<&mut [f32]> = out.iter().map(|o| unsafe { std::slice::from_raw_parts_mut((*o as *mut f32).add(at), n) }).collect();
                            let held: Vec<Vec<f32>> = o[2..].iter().map(|h| h.to_vec()).collect();
                            let mut o = o;
                            let ins: Vec<&[f32]> = vec![&src[0][at..at + n], &src[1][at..at + n], &src[2][at..at + n], &[], &src[3][at..at + n], &held[0], &held[1], &held[2], &held[3]];
                            it.run(tape, n, &ins, &[beta, 8.0], &mut o);
                        }
                    });
                })
            };
            let t_tape = run(&bare);
            let t_tape_patch = run(&tape);
            let mp = frame as f64 / 1e6;
            println!("{threads:2} threads, ms a megaplace: engine {:.3}, one source {:.3}, with the contrast floor joined in {:.3}, tape with no compiler {:.3}, tape with the floor {:.3}", t_engine / mp, t_one / mp, t_patch / mp, t_tape / mp, t_tape_patch / mp);
        });
    }
    // The tape's bits against the engine's.
    let bare = tape_of(true, 1.0, &Empty);
    let mut it = Interp::new(&bare);
    let n = BLOCK * (w * h / BLOCK);
    let mut o = vec![vec![0.0f32; n]; 6];
    for at in (0..n).step_by(BLOCK) {
        let z = vec![0.0f32; BLOCK];
        let ins: Vec<&[f32]> = vec![&src[0][at..at + BLOCK], &src[1][at..at + BLOCK], &src[2][at..at + BLOCK], &[], &src[3][at..at + BLOCK], &z, &z, &z, &z];
        let mut outs: Vec<&mut [f32]> = o.iter_mut().map(|o| &mut o[at..at + BLOCK]).collect();
        it.run(&bare, BLOCK, &ins, &[beta, 8.0], &mut outs);
    }
    for v in &mut one { v.fill(0.0) }
    let [ev, wt, h0, h1, h2, h3] = &mut one;
    engine_level(true, beta, 8.0, 1.0, &src[0], &src[1], &src[2], &[], ev, wt, [h0, h1, h2, h3]);
    println!("tape against engine: {} of {} values differ in bits", (0..6).map(|q| differ(&o[q], &one[q][..n])).sum::<usize>(), 6 * n);
    slots(&b, &d, j);
    hot();
}

/// The rule of relative evidence with its floor, at level 2, against
/// `evidence_slots::add`.
fn slots(b: &crate::data::Bands, d: &Dump, j: usize) {
    use strehl_core::evidence_slots as es;
    let n = b.sizes[2].pixels();
    let terms = 13usize;
    let g = |k: usize, i: usize| b.light.level(k)[i];
    let e: Vec<f32> = (0..n).map(|i| b.energy[2][i] / (d.beta[j][2] * b.variance.level(2)[i].max(0.0)).max(noise_unit_min())).collect();
    // Twelve planes of twelve terms: the place's band at several offsets, so that the evidence rises and falls.
    let ev = |p: usize, i: usize| e[(i + 977 * p) % n];
    let w = |p: usize, i: usize| 0.001 + 0.01 * ev(p, i);
    let l = |p: usize, c: usize, i: usize| g(2, (i + 31 * c + 7 * p) % n);
    let mut great = vec![es::LEAST_EVIDENCE; n];
    let mut sums = vec![0.0f32; n * es::SLOTS * terms];
    let planes = 12;
    let ins: Vec<Vec<Vec<f32>>> = (0..planes).map(|p| (0..terms + 1).map(|c| (0..n).map(|i| match c { 0 => ev(p, i), 1 => w(p, i), c => l(p, c - 2, i) }).collect()).collect()).collect();
    let t = std::time::Instant::now();
    for x in &ins {
        great.iter_mut().zip(sums.chunks_exact_mut(es::SLOTS * terms)).enumerate().for_each(|(i, (g, s))| {
            let mut t = [0.0f32; 16];
            t[0] = x[1][i];
            for c in 0..12 { t[c + 1] = x[1][i] * (x[c + 2][i] / 65536.0) }
            es::add(g, s, x[0][i], &t[..terms]);
        });
    }
    let t_engine = t.elapsed().as_secs_f64() * 1e3 / planes as f64;
    // The same source one place at a time, on the engine's own layout.
    struct Beside(std::cell::Cell<*mut f32>);
    impl crate::lang::Mem<f32> for Beside {
        #[inline(always)]
        fn load(&self, slot: u32, term: u32) -> f32 { unsafe { *self.0.get().add(slot as usize * 13 + term as usize) } }
        #[inline(always)]
        fn store(&self, m: bool, slot: u32, term: u32, v: f32) { if m { unsafe { *self.0.get().add(slot as usize * 13 + term as usize) = v } } }
    }
    {
        let mut g3 = vec![es::LEAST_EVIDENCE; n];
        let mut s3 = vec![0.0f32; n * es::SLOTS * terms];
        let t = std::time::Instant::now();
        for x in &ins {
            for i in 0..n {
                let mem = Beside(std::cell::Cell::new(s3[i * es::SLOTS * terms..].as_mut_ptr()));
                g3[i] = kernels::relative_add(&mem, terms as u32, g3[i], x[0][i], x[1][i], |c| x[c as usize + 2][i]);
            }
        }
        let t3 = t.elapsed().as_secs_f64() * 1e3 / planes as f64;
        println!("relative evidence, the one source on the engine's layout, 1 thread: {:.2} ms a megaplace (engine {:.2}); {} values differ in bits", t3 / (n as f64 / 1e6), t_engine / (n as f64 / 1e6), differ(&g3, &great) + differ(&s3, &sums));
    }
    #[cfg(target_feature = "avx512f")]
    {
        use crate::lang::wide::{F16, Planar};
        use core::arch::x86_64::*;
        let mut g2 = vec![es::LEAST_EVIDENCE; n];
        let mut s2 = vec![0.0f32; n * es::SLOTS * terms];
        let m = n / 16 * 16;
        let t = std::time::Instant::now();
        for x in &ins {
            let mut i = 0;
            while i < m {
                unsafe {
                    let ld = |s: &[f32]| F16(_mm512_loadu_ps(s.as_ptr().add(i)));
                    let mem = Planar { at: s2.as_mut_ptr(), n, i, terms };
                    let r = kernels::relative_add(&mem, terms as u32, ld(&g2), ld(&x[0]), ld(&x[1]), |c| ld(&x[c as usize + 2]));
                    _mm512_storeu_ps(g2.as_mut_ptr().add(i), r.0);
                }
                i += 16;
            }
        }
        let t_one = t.elapsed().as_secs_f64() * 1e3 / planes as f64;
        let bad = (0..m).map(|i| usize::from(great[i].to_bits() != g2[i].to_bits()) + (0..es::SLOTS * terms).filter(|q| sums[i * es::SLOTS * terms + q].to_bits() != s2[q * n + i].to_bits()).count()).sum::<usize>();
        println!("relative evidence, one plane into the slots, level 2, 1 thread: engine {:.2}, one source {:.2} ms a megaplace; {bad} of {} values differ in bits", t_engine / (n as f64 / 1e6), t_one / (n as f64 / 1e6), m * (1 + es::SLOTS * terms));
    }
    #[cfg(not(target_feature = "avx512f"))]
    println!("relative evidence, one plane into the slots, 1 thread: engine {:.2} ms a megaplace", t_engine / (n as f64 / 1e6));
}

/// The search for hot sites over one made four-shot group against
/// `hot_sites::stand_outs`.
fn hot() {
    use strehl_core::hot_sites::{Samples, stand_outs};
    use strehl_core::noise::{NoiseModel, PlaneNoise, Provenance};
    let (w, h) = (4096usize, 2048usize);
    let mut s = 1u64;
    let mut rnd = || { s ^= s << 13; s ^= s >> 7; s ^= s << 17; (s >> 40) as f32 / 16_777_216.0 };
    let shots: Vec<Vec<u16>> = (0..4).map(|_| (0..w * h).map(|i| {
        let (x, y) = (i % w, i / w);
        let light = 40.0 + 30.0 * ((x as f32 * 0.03).sin() * (y as f32 * 0.021).cos());
        let g: f32 = (0..6).map(|_| rnd()).sum::<f32>() - 3.0;
        (512.0 + light + 4.0 * g + if i % 40_009 == 7 { 90.0 } else { 0.0 }) as u16
    }).collect()).collect();
    let pn = PlaneNoise { gain_dn_per_e: 0.25, read_noise_e: 3.0, levels: strehl_core::noise::Levels { black: 512.0, white: 15360.0 } };
    let noise = NoiseModel::new([pn; 4], 100.0, Provenance::Fallback);
    let f: [Samples<'_>; 4] = std::array::from_fn(|q| Samples { data: &shots[q], stride: w, x: 0, y: 0, width: w, height: h, black: 512.0 });
    let pool = rayon::ThreadPoolBuilder::new().num_threads(1).build().unwrap();
    let mut found = Vec::new();
    let t_engine = pool.install(|| time(3, || found = stand_outs(&f, &noise)));
    #[cfg(target_feature = "avx512f")]
    {
        use crate::lang::wide::F16;
        use core::arch::x86_64::*;
        let mut mine: Vec<(u32, u32, u32, u32)> = Vec::new();
        let read = pn.read_noise_e * pn.gain_dn_per_e;
        const RED: [(isize, isize); 8] = [(-2, -2), (0, -2), (2, -2), (-2, 0), (2, 0), (-2, 2), (0, 2), (2, 2)];
        const GREEN: [(isize, isize); 8] = [(-1, -1), (1, -1), (-1, 1), (1, 1), (0, -2), (0, 2), (-2, 0), (2, 0)];
        let t_one = pool.install(|| time(3, || {
            mine.clear();
            for y in 2..h - 2 {
                let mut x = 2;
                while x < w - 2 {
                    let lanes = (w - 2 - x).min(16);
                    unsafe {
                        // Colour alternates along a row, so both rings are read and each lane takes its own.
                        let ld = |q: usize, dx: isize, dy: isize| {
                            let at = (y as isize + dy) as usize * w + (x as isize + dx) as usize;
                            F16(_mm512_cvtepi32_ps(_mm512_cvtepu16_epi32(_mm256_loadu_si256(shots[q].as_ptr().add(at.min(w * h - 16)).cast()))))
                        };
                        let odd: __mmask16 = if (x + y) % 2 == 1 { 0x5555 } else { 0xAAAA };
                        let mut all: __mmask16 = ((1u32 << lanes) - 1) as u16;
                        let (mut ex, mut sp) = (F16::k(0.0), F16::k(0.0));
                        for q in 0..4 {
                            let v = ld(q, 0, 0);
                            let near = ld(q, -2, 0).min(ld(q, 2, 0));
                            all &= v.gt(near);
                            if all == 0 { break }
                            let ring = std::array::from_fn(|i| F16::sel(odd, ld(q, GREEN[i].0, GREEN[i].1), ld(q, RED[i].0, RED[i].1)));
                            let (m, e, s) = kernels::stands_out(v, ring, F16::k(pn.gain_dn_per_e), F16::k(read), F16::k(512.0));
                            all &= m;
                            if all == 0 { break }
                            (ex, sp) = (ex.add(e), sp.add(s));
                        }
                        if all != 0 {
                            let (ex, sp) = (ex.div(F16::k(4.0)), sp.div(F16::k(4.0)));
                            let (mut a, mut b) = ([0.0f32; 16], [0.0f32; 16]);
                            _mm512_storeu_ps(a.as_mut_ptr(), ex.0);
                            _mm512_storeu_ps(b.as_mut_ptr(), sp.0);
                            for q in 0..16 { if all >> q & 1 == 1 { mine.push(((x + q) as u32, y as u32, a[q].to_bits(), b[q].to_bits())) } }
                        }
                    }
                    x += 16;
                }
            }
        }));
        let same = found.len() == mine.len() && found.iter().zip(&mine).all(|(a, b)| (a.x, a.y, a.excess.to_bits(), a.spread.to_bits()) == *b);
        let mp = (w * h) as f64 / 1e6;
        println!("hot-site search over four shots, 1 thread, made frames: engine {:.2}, one source {:.2} ms a megapixel; {} sites found, the same list and bits: {same}", t_engine / mp, t_one / mp, found.len());
    }
    #[cfg(not(target_feature = "avx512f"))]
    println!("hot-site search, 1 thread: engine {:.2} ms a megapixel, {} found", t_engine / ((w * h) as f64 / 1e6), found.len());
}
