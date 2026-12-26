//! Probes of the review of round 2: what the rule of one exposure's noise does to light WITHOUT
//! detail, against the truth (temporal noise: a new set of noise for each seed, the light known).
//! Put in as a test module of `pyramid.rs`; run with --nocapture.
use super::*;

const W: usize = 192;
const H: usize = 96;
const NOISE: SiteNoise = SiteNoise([[1.78, 0.404]; 3]);
const K: f32 = 80.0;
const E: usize = 14;

fn gauss(seed: &mut u64) -> f32 {
    let mut u = || {
        *seed = seed.wrapping_mul(6_364_136_223_846_793_005).wrapping_add(1_442_695_040_888_963_407);
        (((*seed >> 40) as f64 + 0.5) / (1u64 << 24) as f64) as f32
    };
    let (a, b) = (u(), u());
    (-2.0 * a.ln()).sqrt() * (std::f32::consts::TAU * b).cos()
}

/// `light(q, x, y)`, `short(q, x, y)`: this site of this plane comes from the shorter exposure.
/// `truth` times the model is the shorter exposure's TRUE noise power; the merge is told the model.
#[allow(clippy::too_many_arguments)]
fn fold(planes: usize, seed: u64, rule: bool, truth: [f32; 2], light: &(dyn Fn(usize, usize, usize) -> f32 + Sync), short: &(dyn Fn(usize, usize, usize) -> bool + Sync)) -> Vec<f32> {
    let cfg = MergeConfig { one_exposure: rule.then(|| OneExposure::of(&NOISE)), ..MergeConfig::default() };
    let mut merge = BandMerge::new(W, H, 4, cfg);
    let mut ws = FrameWorkspace::new(merge.sizes(), 4);
    for q in 0..planes {
        let mut s = (seed * 1000 + q as u64 + 1).wrapping_mul(0x9E37_79B9_7F4A_7C15);
        let mut sites = vec![vec![0f32; W * H]; 4];
        let mut var = vec![0f32; W * H];
        let [dark, gain] = NOISE.0[1];
        for i in 0..W * H {
            let (x, y) = (i % W, i / W);
            let l = light(q, x, y);
            let is_short = short(q, x, y);
            let power = |l: f32| if is_short { K * K * (dark + gain * l.max(0.0) / K) } else { dark + gain * l.max(0.0) };
            for site in &mut sites {
                site[i] = l + (power(l) * if is_short { truth[q % 2] } else { 1.0 }).sqrt() * gauss(&mut s);
            }
            var[i] = 0.5 * power(0.5 * (sites[1][i] + sites[2][i]));
        }
        let refs: Vec<&[f32]> = sites.iter().map(Vec::as_slice).collect();
        let luma: Vec<f32> = sites[1].iter().zip(&sites[2]).map(|(a, b)| 0.5 * (a + b)).collect();
        ws.next_frame();
        merge.add_frame_with_gain(&refs, &luma, &var, None, &mut ws);
    }
    let out = merge.finish(&mut Workspace::new(merge.sizes()));
    out[1].iter().zip(&out[2]).map(|(a, b)| 0.5 * (a + b)).collect()
}

/// The flat patch lies at x from 100 to 176, 40 % of the frame: over half of it, and the rule goes out (last two tests).
const P0: usize = 100;
const P1: usize = 176;

/// Errors inside the patch over `seeds`: rms, most, and how many pixels are off by over half of one plane's noise.
fn told(v: &[(Vec<f32>, f32)], one: f32) -> String {
    let (mut s, mut n, mut most, mut half, mut m) = (0f64, 0usize, 0f32, 0usize, 0f64);
    for (v, l) in v {
        for y in E..H - E {
            for x in P0 + E..P1 - E {
                let e = v[y * W + x] - l;
                s += f64::from(e * e);
                m += f64::from(e);
                n += 1;
                most = most.max(e.abs());
                half += usize::from(e.abs() > 0.5 * one);
            }
        }
    }
    format!("rms {:.3} of one short plane's noise, most {:.2}, over half of it at {half} of {n} px, mean {:+.1} DN", (s / n as f64).sqrt() / f64::from(one), most / one, m / n as f64)
}

#[test]
fn flat_light_by_share_and_true_noise() {
    // Most of the frame keeps the long exposure, so that a plane's own noise is found.
    let rim = |x: usize| !(P0..P1).contains(&x);
    for (planes, seeds) in [(12, 24u64), (182, 4)] {
        for (l, word) in [(60_000.0f32, "clipped, 60,000 DN"), (13_000.0, "on the ramp, 13,000 DN"), (100.0, "dark beside a clip, 100 DN")] {
            for share in [1.0f32, 0.5, 0.1] {
                if l > 20_000.0 && share < 1.0 { continue; }
                for truth in [1.0f32, 1.3, 1.6, 2.0] {
                    if truth > 1.0 && share == 0.1 { continue; }
                    let one = (0.5 * K * K * (1.78 + 0.404 * l / K)).sqrt();
                    let light = |_: usize, x: usize, _: usize| if rim(x) { 100.0 } else { l };
                    let short = |q: usize, x: usize, _: usize| !rim(x) && ((q * 37 % planes) as f32) < share * planes as f32;
                    let of = |rule| -> Vec<(Vec<f32>, f32)> { (0..seeds).map(|s| (fold(planes, s + 1, rule, [truth; 2], &light, &short), l)).collect() };
                    println!("{planes} planes, {word}, {:.0} % of the planes short, their true noise power {truth} of the model's\n     off: {}\n     on:  {}", 100.0 * share, told(&of(false), one), told(&of(true), one));
                }
            }
        }
    }
}

/// Fine texture in clipped light, seen sharp in three planes and weaker in the others: how much of it is kept.
#[test]
fn texture_in_clipped_light() {
    let planes = 24;
    let l = 60_000.0f32;
    let one = (0.5 * K * K * (1.78 + 0.404 * l / K)).sqrt();
    let t = |x: usize, y: usize| (x as f32 * 1.9).sin() * (y as f32 * 1.7).sin() * 2.0;
    for blurred_clipped in [true, false] {
        for a in [0.5f32, 1.0, 1.5, 2.0, 3.0, 5.0, 10.0] {
            // The blurred planes hold a fifth of it; in the second case they lie just under the clip.
            let near = |q: usize| (10..13).contains(&q);
            let light = |q: usize, x: usize, y: usize| if !(P0..P1).contains(&x) { 100.0 } else { l + a * one * t(x, y) * if near(q) { 1.0 } else { 0.2 } };
            let short = |q: usize, x: usize, _: usize| (P0..P1).contains(&x) && (blurred_clipped || near(q));
            let mut line = String::new();
            for rule in [false, true] {
                let (mut c, mut p, mut e, mut n) = (0f64, 0f64, 0f64, 0f64);
                for s in 0..6 {
                    let v = fold(planes, s + 1, rule, [1.0; 2], &light, &short);
                    for y in E..H - E {
                        for x in P0 + E..P1 - E {
                            let (d, w) = (f64::from(v[y * W + x] - l), f64::from(a * one * t(x, y)));
                            c += d * w; p += w * w; e += (d - w) * (d - w); n += 1.0;
                        }
                    }
                }
                line += &format!(" | {}: keeps {:.2} of the texture, off the truth by {:.2} of one plane's noise", if rule { "on" } else { "off" }, c / p, (e / n).sqrt() / f64::from(one));
            }
            println!("blurred planes {}, texture {a} noises rms{line}", if blurred_clipped { "short too" } else { "long" });
        }
    }
}

/// MEND WANTED. A plane of which most is filled from the shorter exposure (a blown ground, or a window laid on a big
/// glint): "what most of the plane has" is then the shorter exposure's noise, and the rule goes out without a word.
#[test]
fn a_bright_ground_does_not_put_the_rule_out() {
    let glint = |q: usize, x: usize, y: usize| {
        let r2 = (x as f32 - 24.0).powi(2) + (y as f32 - 40.0).powi(2);
        let s2 = 2.0 + 1.5 * (q as f32 - 4.0).powi(2);
        200.0 + 160_000.0 / s2 * (-r2 / (2.0 * s2)).exp()
    };
    let mut kept = Vec::new();
    for ground in [192, 120, 100, 92, 80, 72] {
        let light = |q: usize, x: usize, y: usize| if x >= ground { 60_000.0 } else { glint(q, x, y) };
        let short = |q: usize, x: usize, y: usize| light(q, x, y) > 15_000.0;
        let v = |rule| fold(9, 5, rule, [1.0; 2], &light, &short)[40 * W + 24] / glint(4, 24, 40);
        println!("bright ground over {:.0} % of the plane: the glint's top off {:.2}, on {:.2} of the sharp plane's", 100.0 * (192 - ground) as f32 / 192.0, v(false), v(true));
        kept.push(v(true));
    }
    assert!(kept.iter().all(|v| *v > 0.9), "{kept:?}");
}

/// The same with a ground that is clipped in some planes over just under, in others over just over half of the plane.
#[test]
fn planes_are_held_against_one_noise_beside_a_bright_ground() {
    let own: Vec<_> = [80usize, 120].iter().map(|&edge| {
        let l = |i: usize| if i % W < edge { 200.0 } else { 60_000.0 };
        let var: Vec<f32> = (0..W * H).map(|i| if i % W < edge { 0.5 * (1.78 + 0.404 * l(i)) } else { 0.5 * K * K * (1.78 + 0.404 * l(i) / K) }).collect();
        OneExposure::of(&NOISE).of_plane(l, &var).numbers()
    }).collect();
    println!("a plane's own noise found, clipped over 58 % and over 38 %: {own:?}");
    assert_eq!(own[0], own[1]);
}

/// Round 3: every second plane borrows its shorter exposure, and scatters by more than the model.
#[test]
fn every_second_plane_borrowed() {
    let rim = |x: usize| !(P0..P1).contains(&x);
    let planes = 166;
    for (l, word) in [(60_000.0f32, "clipped"), (13_000.0, "on the ramp"), (100.0, "dark beside a clip")] {
        for truth in [[1.0f32, 1.0], [0.69, 1.59], [0.45, 1.34], [1.0, 1.34], [1.0, 1.6], [1.0, 2.0], [0.6, 2.0], [0.6, 2.5], [0.6, 3.0], [0.6, 5.3], [1.2, 1.2], [1.4, 1.4], [1.5, 1.5], [1.6, 1.6], [1.8, 1.8]] {
            let one = (0.5 * K * K * (1.78 + 0.404 * l / K)).sqrt();
            let light = |_: usize, x: usize, _: usize| if rim(x) { 100.0 } else { l };
            let short = |_: usize, x: usize, _: usize| !rim(x);
            let of = |rule| -> Vec<(Vec<f32>, f32)> { (0..3u64).map(|s| (fold(planes, s + 1, rule, truth, &light, &short), l)).collect() };
            println!("{word}, own {} borrowed {} times the model | off: {} | on: {}", truth[0], truth[1], told(&of(false), one), told(&of(true), one));
        }
    }
}
