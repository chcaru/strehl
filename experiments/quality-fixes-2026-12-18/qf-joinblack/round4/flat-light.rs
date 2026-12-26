//! The flat-light probe of the review of round 2 (`reviews/qf-joinblack/round2/probe-one-exposure.rs`), with round 4's two
//! values beside off and `on`. An example, put into `crates/strehl-core/examples/` for one run by `flat.sh`.
use strehl_core::pyramid::*;

const W: usize = 192;
const H: usize = 96;
const NOISE: SiteNoise = SiteNoise([[1.78, 0.404]; 3]);
const K: f32 = 80.0;
const E: usize = 14;
const FORMS: [(&str, Option<OneExposureForm>); 4] = [
    ("off", None),
    ("on", Some(OneExposureForm::On)),
    ("bounded", Some(OneExposureForm::Bounded)),
    ("room", Some(OneExposureForm::Room)),
];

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
fn fold(planes: usize, seed: u64, rule: Option<OneExposureForm>, truth: f32, light: &(dyn Fn(usize, usize, usize) -> f32 + Sync), short: &(dyn Fn(usize, usize, usize) -> bool + Sync)) -> Vec<f32> {
    let cfg = MergeConfig { one_exposure: rule.map(|form| OneExposure::of(&NOISE).with(form)), ..MergeConfig::default() };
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
                site[i] = l + (power(l) * if is_short { truth } else { 1.0 }).sqrt() * gauss(&mut s);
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

fn flat_light_by_share_and_true_noise() {
    // Most of the frame keeps the long exposure, so that a plane's own noise is found.
    let rim = |x: usize| !(P0..P1).contains(&x);
    for (planes, seeds) in [(12, 24u64), (182, 4)] {
        for (l, word) in [(60_000.0f32, "clipped, 60,000 DN"), (13_000.0, "on the ramp, 13,000 DN"), (100.0, "dark beside a clip, 100 DN")] {
            for share in [1.0f32, 0.5, 0.1] {
                if l > 20_000.0 && share < 1.0 { continue; }
                for truth in [1.0f32, 1.6] {
                    if truth > 1.0 && share == 0.1 { continue; }
                    let one = (0.5 * K * K * (1.78 + 0.404 * l / K)).sqrt();
                    let light = |_: usize, x: usize, _: usize| if rim(x) { 100.0 } else { l };
                    let short = |q: usize, x: usize, _: usize| !rim(x) && ((q * 37 % planes) as f32) < share * planes as f32;
                    let of = |rule| -> Vec<(Vec<f32>, f32)> { (0..seeds).map(|s| (fold(planes, s + 1, rule, truth, &light, &short), l)).collect() };
                    println!("{planes} planes, {word}, {:.0} % of the planes short, their true noise power {truth} of the model's", 100.0 * share);
                    for (name, form) in FORMS {
                        println!("     {name:<8} {}", told(&of(form), one));
                    }
                }
            }
        }
    }
}

/// Fine texture in clipped light, seen sharp in three planes and weaker in the others: how much of it is kept.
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
            for (name, rule) in FORMS {
                let (mut c, mut p, mut e, mut n) = (0f64, 0f64, 0f64, 0f64);
                for s in 0..6 {
                    let v = fold(planes, s + 1, rule, 1.0, &light, &short);
                    for y in E..H - E {
                        for x in P0 + E..P1 - E {
                            let (d, w) = (f64::from(v[y * W + x] - l), f64::from(a * one * t(x, y)));
                            c += d * w; p += w * w; e += (d - w) * (d - w); n += 1.0;
                        }
                    }
                }
                line += &format!(" | {}: keeps {:.2} of the texture, off the truth by {:.2} of one plane's noise", name, c / p, (e / n).sqrt() / f64::from(one));
            }
            println!("blurred planes {}, texture {a} noises rms{line}", if blurred_clipped { "short too" } else { "long" });
        }
    }
}

fn main() {
    flat_light_by_share_and_true_noise();
    texture_in_clipped_light();
}
