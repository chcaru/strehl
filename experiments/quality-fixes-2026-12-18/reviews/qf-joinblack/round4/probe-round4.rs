//! The fourth review of qf-joinblack: made data against the two mends (`bounded`, and `room` alone), beside off and `on`.
//! 1. order: the same planes in four orders. 2. no short: a stack without a shorter exposure, faint and strong texture, light of
//! the long exposure only: `on` gives today's bytes there, do `room` and `bounded`? 3. glow: a true bright thing that is coarse,
//! filled from the shorter exposure, over a range of widths and brightness. 4. the same glow with a blurred second plane and grain.
use strehl_core::pyramid::*;

const W: usize = 192;
const H: usize = 128;
const NOISE: SiteNoise = SiteNoise([[1.78, 0.404]; 3]);
const K: f32 = 80.0;
const CLIP: f32 = 14_848.0;
const FORMS: [(&str, Option<OneExposureForm>); 4] = [("off", None), ("on", Some(OneExposureForm::On)), ("bounded", Some(OneExposureForm::Bounded)), ("room", Some(OneExposureForm::Room))];

fn gauss(seed: &mut u64) -> f32 {
    let mut u = || {
        *seed = seed.wrapping_mul(6_364_136_223_846_793_005).wrapping_add(1_442_695_040_888_963_407);
        (((*seed >> 40) as f64 + 0.5) / (1u64 << 24) as f64) as f32
    };
    let (a, b) = (u(), u());
    (-2.0 * a.ln()).sqrt() * (std::f32::consts::TAU * b).cos()
}
type Light<'a> = &'a (dyn Fn(usize, f32, f32) -> f32 + Sync);
/// Folds `order` (plane numbers); light over the clip, and 3 px round it, comes from the shorter exposure where `fill`.
fn fold(order: &[usize], seed: u64, form: Option<OneExposureForm>, light: Light, fill: bool) -> Vec<f32> {
    let cfg = MergeConfig { one_exposure: form.map(|f| OneExposure::of(&NOISE).with(f)), ..MergeConfig::default() };
    let mut merge = BandMerge::new(W, H, 4, cfg);
    let mut ws = FrameWorkspace::new(merge.sizes(), 4);
    for &q in order {
        let mut s = (seed * 1000 + q as u64 + 1).wrapping_mul(0x9E37_79B9_7F4A_7C15);
        let l: Vec<f32> = (0..W * H).map(|i| light(q, (i % W) as f32, (i / W) as f32)).collect();
        let over: Vec<bool> = l.iter().map(|&v| fill && v > CLIP).collect();
        let short = |x: usize, y: usize| (y.saturating_sub(3)..(y + 4).min(H)).any(|v| (x.saturating_sub(3)..(x + 4).min(W)).any(|u| over[v * W + u]));
        let [dark, gain] = NOISE.0[1];
        let mut sites = vec![vec![0f32; W * H]; 4];
        let mut var = vec![0f32; W * H];
        for i in 0..W * H {
            let far = fill && short(i % W, i / W);
            let power = |l: f32| if far { K * K * (dark + gain * l.max(0.0) / K) } else { dark + gain * l.max(0.0) };
            for site in &mut sites { site[i] = l[i] + power(l[i]).sqrt() * gauss(&mut s); }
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
fn apart(a: &[f32], b: &[f32]) -> (usize, f32) { a.iter().zip(b).fold((0, 0.0), |(n, m), (a, b)| (n + usize::from(a.to_bits() != b.to_bits()), m.max((a - b).abs()))) }
fn blob(x: f32, y: f32, s: f32) -> f32 { (-((x - 96.0).powi(2) + (y - 64.0).powi(2)) / (2.0 * s * s)).exp() }

fn main() {
    let up: Vec<usize> = (0..12).collect();
    println!("1. ORDER: twelve planes, a clipped glint and bright texture sharp in plane 5");
    let scene = |q: usize, x: f32, y: f32| { let b = 1.0 + 0.8 * (q as f32 - 5.0).abs(); 900.0 + 90_000.0 / (b * b) * blob(x, y, 2.5 * b) + 600.0 / (b * b) * ((x * 0.9).sin() * (y * 0.8).sin()) };
    let orders: [Vec<usize>; 4] = [up.clone(), up.iter().rev().copied().collect(), vec![5, 0, 11, 1, 10, 2, 9, 3, 8, 4, 7, 6], vec![0, 2, 4, 6, 8, 10, 1, 3, 7, 9, 11, 5]];
    for (name, f) in FORMS {
        let v: Vec<_> = orders.iter().map(|o| fold(o, 1, f, &scene, true)).collect();
        println!("   {name:<8} most that an order changes {:.4} DN of a top of {:.0}", v[1..].iter().map(|b| apart(&v[0], b).1).fold(0.0, f32::max), v[0].iter().copied().fold(0.0, f32::max));
    }
    println!("2. NO SHORTER EXPOSURE: 24 planes, texture sharp in planes 11 to 13, a tenth of it in the others; period in px, height in noises of one plane; share kept, distance from the truth in noises");
    let planes: Vec<usize> = (0..24).collect();
    for period in [6.0f32, 12.0, 24.0] {
        for a in [0.15f32, 0.25, 0.4, 0.6, 1.0, 1.5, 3.0, 20.0, 300.0] {
            let l = if a > 50.0 { 9_000.0f32 } else { 1_000.0 };
            let one = (0.5 * (1.78 + 0.404 * l)).sqrt();
            let w = std::f32::consts::TAU / period;
            let t = |x: f32, y: f32| 2.0 * (x * w).sin() * (y * w * 0.9).sin();
            let light = |q: usize, x: f32, y: f32| l + a * one * t(x, y) * if (11..14).contains(&q) { 1.0 } else { 0.1 };
            let mut line = format!("   period {period:>2} height {a:<5}");
            let mut first: Vec<Vec<f32>> = vec![];
            for (name, f) in FORMS {
                let (mut c, mut p, mut e, mut n) = (0f64, 0f64, 0f64, 0f64);
                let mut d_ = (0usize, 0f32);
                for s in 0..6u64 {
                    let v = fold(&planes, s + 1, f, &light, false);
                    for y in 16..H - 16 { for x in 16..W - 16 {
                        let (d, k) = (f64::from(v[y * W + x] - l), f64::from(a * one * t(x as f32, y as f32)));
                        c += d * k; p += k * k; e += (d - k) * (d - k); n += 1.0;
                    } }
                    if f.is_none() { first.push(v) } else { let q = apart(&first[s as usize], &v); d_ = (d_.0 + q.0, d_.1.max(q.1)); }
                }
                line += &format!(" | {name} {:.3} {:.3}{}", c / p, (e / n).sqrt() / f64::from(one), if f.is_none() { String::new() } else { format!(" ({} px, most {:.2} noises)", d_.0, d_.1 / one) });
            }
            println!("{line}");
        }
    }
    println!("3. GLOW: 24 planes, a round smooth light of width s px that is sharp in plane 12 and wider and lower elsewhere (blur 0.35 s a plane); its top and its error, as shares of the true top; the mean of 6 seeds");
    for grain in [0.0f32, 0.03] {
        for top in [20_000.0f32, 60_000.0, 400_000.0] {
            for s in [1.5f32, 3.0, 6.0, 12.0, 20.0] {
                let light = |q: usize, x: f32, y: f32| {
                    let b = (1.0 + (0.35 * (q as f32 - 12.0)).powi(2)).sqrt();
                    let g = grain * (x * 1.9).sin() * (y * 1.7).sin() * if q == 12 { 1.0 } else { 0.1 };
                    400.0 + top / (b * b) * blob(x, y, s * b) * (1.0 + g)
                };
                let mut line = format!("   grain {grain:<4} top {top:>6} width {s:>4}");
                for (name, f) in FORMS {
                    let (mut m, mut e, mut n) = (0f64, 0f64, 0f64);
                    for seed in 0..6u64 {
                        let v = fold(&planes, seed + 1, f, &light, true);
                        for y in 0..H { for x in 0..W {
                            let r = ((x as f32 - 96.0).powi(2) + (y as f32 - 64.0).powi(2)).sqrt();
                            let k = light(12, x as f32, y as f32);
                            if r <= 0.5 * s.max(2.0) { m += f64::from((v[y * W + x] - 400.0) / (k - 400.0)); n += 1.0; }
                            if r <= 2.5 * s && r < 60.0 { e = e.max(f64::from((v[y * W + x] - k).abs() / top)); }
                        } }
                    }
                    line += &format!(" | {name} {:.3} off {:.3}", m / n, e);
                }
                println!("{line}");
            }
        }
    }
}
