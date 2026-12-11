//! Reviewer of lane c3c2 (scratch; not a product path). Controls on the
//! stillness probe and the coherent width, using the lane's public functions.
//!
//!   synth                      planted controls on synthetic frames
//!   levels <run> <long>,<short>  per-tile level linearity between two groups
//!   dark <run>                 mean green above black, every frame
//!   memb <run> <memberstack.json>  Rust offsets on its own and on the Python's windows
//!   width <dirs...>            coherent width: tile subsets and other tile choices
use std::path::PathBuf;
use strehl_cli::aperture_check_cmd::{C64, fft};
use strehl_cli::coherent_width as cw;
use strehl_cli::stillness::{self, FramePowers};

// ------------------------------------------------------------------ synthetic

struct Rng(u64);
impl Rng {
    fn u(&mut self) -> f64 {
        self.0 ^= self.0 << 13;
        self.0 ^= self.0 >> 7;
        self.0 ^= self.0 << 17;
        ((self.0 >> 11) as f64 + 0.5) / (1u64 << 53) as f64
    }
    fn g(&mut self) -> f64 {
        let (a, b) = (self.u(), self.u());
        (-2.0 * a.ln()).sqrt() * (2.0 * std::f64::consts::PI * b).cos()
    }
}

fn freq(k: usize, n: usize) -> f64 {
    if k < n.div_ceil(2) { k as f64 / n as f64 } else { k as f64 / n as f64 - 1.0 }
}

fn fft2(x: &mut [C64], n: usize, inverse: bool) {
    if inverse {
        for v in x.iter_mut() {
            v.im = -v.im;
        }
    }
    for row in x.chunks_mut(n) {
        fft(row);
    }
    let mut col = vec![C64::default(); n];
    for c in 0..n {
        for r in 0..n {
            col[r] = x[r * n + c];
        }
        fft(&mut col);
        for r in 0..n {
            x[r * n + c] = col[r];
        }
    }
    if inverse {
        let s = 1.0 / (n * n) as f64;
        for v in x.iter_mut() {
            v.re *= s;
            v.im *= -s;
        }
    }
}

fn j1(x: f64) -> f64 {
    let (mut term, mut sum) = (x / 2.0, 0.0);
    for k in 0..60 {
        sum += term;
        term *= -(x / 2.0) * (x / 2.0) / ((k + 1) as f64 * (k + 2) as f64);
    }
    sum
}

/// Scene spectrum shape: 1/f-like times an optical cutoff.
#[derive(Clone, Copy)]
enum Optics {
    /// Hard cut at this frequency (the lane's synthetic scene: below 0.24).
    Band(f64),
    /// Diffraction MTF with this cutoff (cycles/px): content up to it.
    Diffraction(f64),
}

#[derive(Clone, Copy)]
enum Blur {
    None,
    Gauss(f64),
    /// Pillbox (defocus) of this radius, photosites.
    Disc(f64),
}

const N: usize = 2048;

/// The white-noise base spectrum of a scene.
fn base(seed: u64) -> Vec<C64> {
    let mut r = Rng(seed | 1);
    let mut x: Vec<C64> = (0..N * N).map(|_| C64 { re: r.g(), im: 0.0 }).collect();
    fft2(&mut x, N, false);
    x
}

/// Contrast field (zero mean) of a scene seen through optics and a blur,
/// normalised by the unblurred field's sd (given).
fn field(b: &[C64], optics: Optics, blur: Blur) -> Vec<f64> {
    let mut x = b.to_vec();
    for y in 0..N {
        for xx in 0..N {
            let (fy, fx) = (freq(y, N), freq(xx, N));
            let f = fy.hypot(fx);
            let mut h = if f == 0.0 { 0.0 } else { 1.0 / (1.0 + f / 0.03) };
            h *= match optics {
                Optics::Band(c) => f64::from(u8::from(f < c)),
                Optics::Diffraction(c) => {
                    let v = (f / c).min(1.0);
                    (2.0 / std::f64::consts::PI) * (v.acos() - v * (1.0 - v * v).sqrt())
                }
            };
            h *= match blur {
                Blur::None => 1.0,
                Blur::Gauss(s) => (-2.0 * std::f64::consts::PI.powi(2) * s * s * f * f).exp(),
                Blur::Disc(r) => {
                    let a = 2.0 * std::f64::consts::PI * f * r;
                    if a < 1e-9 { 1.0 } else { 2.0 * j1(a) / a }
                }
            };
            let v = &mut x[y * N + xx];
            v.re *= h;
            v.im *= h;
        }
    }
    fft2(&mut x, N, true);
    x.iter().map(|v| v.re).collect()
}

fn sd(v: &[f64]) -> f64 {
    let m = v.iter().sum::<f64>() / v.len() as f64;
    (v.iter().map(|x| (x - m).powi(2)).sum::<f64>() / v.len() as f64).sqrt()
}

/// A frame: level `level` DN, contrast 0.3 x field / norm, Poisson-like
/// noise (gain 3.15 e/DN, read 1 DN), plus `offset` DN that the black
/// level does not remove.
fn frame(field: &[f64], norm: f64, level: f64, offset: f64, seed: u64) -> strehl_raw::Frame {
    let mut r = Rng(seed | 1);
    let data: Vec<u16> = field
        .iter()
        .map(|v| {
            let s = (level * (1.0 + 0.3 * v / norm)).max(0.0);
            let n = (s / 3.15 + 1.0).sqrt() * r.g();
            (512.0 + s + offset + n).round().clamp(0.0, 16383.0) as u16
        })
        .collect();
    strehl_raw::Frame {
        data,
        stride: N,
        buffer_height: N,
        active: strehl_raw::Region { x: 0, y: 0, width: N, height: N },
        levels: strehl_core::noise::Levels { black: 512.0, white: 16383.0 },
        iso: Some(100.0),
        wb_coeffs: [1.0; 4],
        xyz_to_cam_rgbe: [[0.0; 3]; 4],
        color_matrices: Vec::new(),
        camera: "synthetic".into(),
        path: PathBuf::from("synthetic"),
    }
}

fn powers(field: &[f64], norm: f64, level: f64, offset: f64, seed0: u64, members: usize) -> Vec<FramePowers> {
    (0..members)
        .map(|k| stillness::frame_powers(&frame(field, norm, level, offset, seed0 + k as u64), 0.0))
        .collect()
}

fn line(tag: &str, p: &anyhow::Result<stillness::Probe>) {
    match p {
        Ok(p) => {
            // Residual of the one-blur fit, per band, in its own error.
            let spec_ok = p.kept_se[0] > 0.0;
            println!(
                "{tag}: kept {:.4} {:.4} se {:.4} {:.4} blur {:.3} +- {:.3} tiles {} short_snr {:.1} {:.2}{}",
                p.kept[0], p.kept[1], p.kept_se[0], p.kept_se[1], p.blur_px, p.blur_px_se, p.tiles,
                p.short_snr[0], p.short_snr[1], if spec_ok { "" } else { " (se 0)" }
            );
        }
        Err(e) => println!("{tag}: refused: {e}"),
    }
}

fn synth() {
    let b = base(17);
    for (oname, optics) in [("band0.24", Optics::Band(0.24)), ("diff0.55", Optics::Diffraction(0.55))] {
        let f0 = field(&b, optics, Blur::None);
        let norm = sd(&f0);
        // Pure noise (no scene): the cross must read zero.
        if oname == "band0.24" {
            for level in [1000.0, 60.0] {
                let flat = vec![0.0; N * N];
                let p = powers(&flat, 1.0, level, 0.0, 900, 4);
                let (mut c, mut a, mut cs) = ([0.0; 2], [0.0; 2], [Vec::new(), Vec::new()]);
                for fp in &p {
                    for t in &fp.tiles {
                        for k in 0..2 {
                            c[k] += t.cross[k];
                            a[k] += t.auto[k];
                            cs[k].push(t.cross[k]);
                        }
                    }
                }
                let nt = cs[0].len() as f64;
                for k in 0..2 {
                    let z = (c[k] / nt) / (sd(&cs[k]) / nt.sqrt());
                    println!(
                        "noise only, level {level}: B{} mean cross / mean auto {:+.5}, z {:+.2} over {} tiles",
                        k + 1, c[k] / a[k], z, nt
                    );
                }
                line(&format!("noise only, level {level}, probe"), &stillness::probe(&p, &powers(&flat, 1.0, level, 0.0, 950, 4), 40.0));
            }
        }
        for short_level in [1000.0, 250.0, 60.0] {
            let short = powers(&f0, norm, short_level, 0.0, 100, 4);
            for s in [0.0, 0.1, 0.2, 0.3, 0.5, 0.7, 1.0] {
                let fl = if s > 0.0 { field(&b, optics, Blur::Gauss(s)) } else { f0.clone() };
                for rep in 0..2u64 {
                    let long = powers(&fl, norm, 8.0 * short_level, 0.0, 200 + 10 * rep, 4);
                    let short_r = if rep == 0 { short.clone() } else { powers(&f0, norm, short_level, 0.0, 300, 4) };
                    line(&format!("{oname} short {short_level} DN (long x8) gauss {s} rep {rep}"), &stillness::probe(&long, &short_r, 40.0));
                }
            }
            // A level offset the black level does not remove, short only.
            for off in [-2.0, -1.0, 1.0, 2.0] {
                let long = powers(&f0, norm, 8.0 * short_level, 0.0, 400, 4);
                let sh = powers(&f0, norm, short_level, off, 500, 4);
                line(&format!("{oname} short {short_level} DN offset {off:+} DN in the short, still"), &stillness::probe(&long, &sh, 40.0));
            }
            // Same level both (the spec's ISO x8 has equal DN levels): a level change only.
            let long = powers(&f0, norm, short_level, 0.0, 600, 4);
            line(&format!("{oname} long = short level {short_level}, still"), &stillness::probe(&long, &short, 40.0));
            // A focus change between the exposures (defocus disc in the long).
            for r in [0.3, 0.6, 1.0] {
                let fl = field(&b, optics, Blur::Disc(r));
                let long = powers(&fl, norm, 8.0 * short_level, 0.0, 700, 4);
                let p = stillness::probe(&long, &short, 40.0);
                line(&format!("{oname} short {short_level} DN defocus disc r {r}"), &p);
                if let Ok(p) = p {
                    // What the fitted blur predicts in each band against what was read.
                    println!("    (disc r {r} has rms radius {:.3} px per axis)", r / 2.0);
                    let _ = p;
                }
            }
        }
    }
}

// ------------------------------------------------------------------ real data

fn decode(p: &std::path::Path) -> strehl_raw::Frame {
    strehl_raw::decode(p).unwrap_or_else(|e| panic!("{}: {e}", p.display()))
}

fn levels(dir: PathBuf, pair: &str) {
    let groups = stillness::run_groups(&dir).unwrap();
    let (l, s) = pair.split_once(',').unwrap();
    let (gl, gs) = (&groups[l.parse::<usize>().unwrap()], &groups[s.parse::<usize>().unwrap()]);
    println!("long {:?} s, short {:?} s", gl.shutter_s, gs.shutter_s);
    for k in 0..gl.files.len().min(gs.files.len()) {
        let (fl, fs) = (decode(&gl.files[k]), decode(&gs.files[k]));
        let (pl, ps) = (stillness::frame_powers(&fl, 0.0), stillness::frame_powers(&fs, 0.0));
        // Least squares L_long = a L_short + b over unclipped tiles with some light.
        let pts: Vec<(f64, f64, f64)> = pl
            .tiles
            .iter()
            .zip(&ps.tiles)
            .filter(|(a, b)| !a.clipped && !b.clipped && b.level > 5.0)
            .map(|(a, b)| (b.level, a.level, a.cross[0] / b.cross[0].max(1e-30)))
            .collect();
        let n = pts.len() as f64;
        let (mx, my) = (pts.iter().map(|p| p.0).sum::<f64>() / n, pts.iter().map(|p| p.1).sum::<f64>() / n);
        let sxy: f64 = pts.iter().map(|p| (p.0 - mx) * (p.1 - my)).sum();
        let sxx: f64 = pts.iter().map(|p| (p.0 - mx).powi(2)).sum();
        let a = sxy / sxx;
        let b = my - a * mx;
        println!(
            "member {}: {} tiles, L_long = {:.4} L_short {:+.2} DN (short offset equivalent {:+.2} DN); short level range {:.1}..{:.1}",
            k + 1, pts.len(), a, b, b / a,
            pts.iter().map(|p| p.0).fold(f64::INFINITY, f64::min),
            pts.iter().map(|p| p.0).fold(0.0, f64::max)
        );
        // Level ratio in bins of the short level.
        for (lo, hi) in [(5.0, 20.0), (20.0, 40.0), (40.0, 80.0), (80.0, 160.0), (160.0, 400.0), (400.0, 2000.0), (2000.0, 20000.0)] {
            let v: Vec<f64> = pts.iter().filter(|p| p.0 >= lo && p.0 < hi).map(|p| p.1 / p.0).collect();
            if !v.is_empty() {
                let mut w = v.clone();
                w.sort_by(f64::total_cmp);
                println!("   short level {lo:>6}..{hi:<6}: {:3} tiles, level ratio median {:.4}", v.len(), w[w.len() / 2]);
            }
        }
    }
}

fn dark(dir: PathBuf) {
    for g in stillness::run_groups(&dir).unwrap() {
        for p in &g.files {
            let f = decode(p);
            let (a, b, w, h, _) = stillness::lattices(&f);
            let m = |v: &[f32]| v.iter().map(|x| f64::from(*x)).sum::<f64>() / v.len() as f64;
            let mut s: Vec<f32> = a.clone();
            s.sort_by(f32::total_cmp);
            println!(
                "{} {:?} s: green a mean {:+.3} DN above black ({}), b {:+.3}, median a {:+.1}, {}x{}",
                p.file_name().unwrap().to_string_lossy(), g.shutter_s, m(&a), f.levels.black, m(&b), s[s.len() / 2], w, h
            );
        }
    }
}

fn memb(dir: PathBuf, py: PathBuf) {
    let groups = stillness::run_groups(&dir).unwrap();
    let v: serde_json::Value = serde_json::from_str(&std::fs::read_to_string(py).unwrap()).unwrap();
    let mut d_own = Vec::new();
    let mut d_pyw = Vec::new();
    let mut d_ownpy = Vec::new();
    for (gi, g) in groups.iter().enumerate() {
        let frames: Vec<strehl_raw::Frame> = g.files.iter().map(|p| decode(p)).collect();
        let refs: Vec<&strehl_raw::Frame> = frames.iter().collect();
        let own = stillness::group_placement(&refs);
        let pg = &v["groups"][gi];
        let pyw: Vec<[usize; 2]> = pg["windows"]
            .as_array()
            .unwrap()
            .iter()
            .map(|w| [w[1].as_u64().unwrap() as usize, w[0].as_u64().unwrap() as usize])
            .collect();
        let on_py = stillness::group_placement_in(&refs, &pyw);
        // Per window spread on the Python windows, one at a time.
        let per: Vec<stillness::GroupPlacement> = pyw.iter().map(|w| stillness::group_placement_in(&refs, &[*w])).collect();
        for k in 0..3 {
            let pm = &pg["members"][k]["median"];
            let (py_y, py_x) = (pm[0].as_f64().unwrap(), pm[1].as_f64().unwrap());
            // Python (y, x) scene displacement = -(rust y, rust x).
            let o = own.members[k + 1].offset;
            let q = on_py.members[k + 1].offset;
            let e_own = [-o[1] - py_y, -o[0] - py_x];
            let e_pyw = [-q[1] - py_y, -q[0] - py_x];
            let e_ownpy = [o[1] - q[1], o[0] - q[0]];
            let spread_py_windows = [
                sd(&per.iter().filter_map(|p| p.members.get(k + 1)).map(|m| m.offset[1]).filter(|v| v.is_finite()).collect::<Vec<_>>()),
                sd(&per.iter().filter_map(|p| p.members.get(k + 1)).map(|m| m.offset[0]).filter(|v| v.is_finite()).collect::<Vec<_>>()),
            ];
            let flag = e_own.iter().any(|d| d.abs() > 0.05);
            if flag {
                println!(
                    "group {gi:2} member {}: rust-own - py (y,x) {:+.3} {:+.3} | rust-on-py-windows - py {:+.3} {:+.3} | own - on-py {:+.3} {:+.3} | py spread {:.3} {:.3} n {} | rust windows-on-py spread {:.3} {:.3} | own spread {:.3} {:.3}",
                    k + 2, e_own[0], e_own[1], e_pyw[0], e_pyw[1], e_ownpy[0], e_ownpy[1],
                    pg["members"][k]["spread"][0].as_f64().unwrap(), pg["members"][k]["spread"][1].as_f64().unwrap(), pg["members"][k]["n"],
                    spread_py_windows[0], spread_py_windows[1], own.members[k + 1].spread[1], own.members[k + 1].spread[0]
                );
            }
            d_own.extend(e_own);
            d_pyw.extend(e_pyw);
            d_ownpy.extend(e_ownpy);
        }
    }
    let summ = |name: &str, d: &[f64]| {
        let rms = (d.iter().map(|x| x * x).sum::<f64>() / d.len() as f64).sqrt();
        let big = d.iter().filter(|x| x.abs() > 0.05).count();
        let mx = d.iter().fold(0.0f64, |a, x| a.max(x.abs()));
        println!("{name}: n {} rms {:.3} over 0.05: {} ({:.0} %) largest {:.3}", d.len(), rms, big, 100.0 * big as f64 / d.len() as f64, mx);
    };
    summ("rust own windows - python", &d_own);
    summ("rust on python windows - python", &d_pyw);
    summ("rust own windows - rust on python windows", &d_ownpy);
}

fn width(dirs: Vec<PathBuf>) {
    let planes = cw::run_planes(&dirs).unwrap();
    let r = cw::measure(&planes, 4, true).unwrap();
    let step = r.step;
    let rings_of = |b: usize| -> Vec<usize> {
        (0..cw::RINGS)
            .filter(|q| {
                let f = cw::ring_centre(*q);
                (cw::BANDS[b].0..cw::BANDS[b].1).contains(&f)
            })
            .collect()
    };
    let w3 = rings_of(2);
    println!("all {} tiles: W3 {:?} W1 {:?}", r.tile_fits.len(), cw::fit_width(&r.tile_fits, &w3, step), cw::fit_width(&r.tile_fits, &rings_of(0), step));
    // Per tile.
    let mut per: Vec<(f64, f64, f64, f64)> = Vec::new();
    for t in &r.tile_fits {
        let w = cw::fit_width(std::slice::from_ref(t), &w3, step);
        let sl = t.shift_slope[0].hypot(t.shift_slope[1]);
        println!(
            "tile {:5} depth {:8.1} energy sigma {:6.1} kappa {:5.2} level {:7.1} slope {:.4} px/unit: W3 {}",
            t.tile, t.depth, t.energy_sigma, t.kappa.unwrap_or(f64::NAN), t.level, sl,
            w.map_or("-".into(), |v| format!("{v:.1}"))
        );
        if let Some(w) = w {
            per.push((w, t.kappa.unwrap_or(f64::NAN), t.depth, t.level));
        }
    }
    // Halves by kappa (relief), by depth, by level; random halves.
    let half = |key: &dyn Fn(&cw::TileFit) -> f64, name: &str| {
        let mut idx: Vec<usize> = (0..r.tile_fits.len()).collect();
        idx.sort_by(|a, b| key(&r.tile_fits[*a]).total_cmp(&key(&r.tile_fits[*b])));
        let m = idx.len() / 2;
        let lo: Vec<cw::TileFit> = idx[..m].iter().map(|i| r.tile_fits[*i].clone()).collect();
        let hi: Vec<cw::TileFit> = idx[m..].iter().map(|i| r.tile_fits[*i].clone()).collect();
        println!(
            "{name}: low half W3 {:?}, high half W3 {:?}",
            cw::fit_width(&lo, &w3, step), cw::fit_width(&hi, &w3, step)
        );
    };
    half(&|t| t.kappa.unwrap_or(0.0), "by kappa (relief)");
    half(&|t| t.depth, "by depth");
    half(&|t| t.level, "by level");
    half(&|t| t.shift_slope[0].hypot(t.shift_slope[1]), "by breathing slope");
    let mut rng = Rng(77);
    let mut ws = Vec::new();
    for _ in 0..40 {
        let pick: Vec<cw::TileFit> = (0..r.tile_fits.len())
            .map(|_| r.tile_fits[(rng.u() * r.tile_fits.len() as f64) as usize].clone())
            .collect();
        if let Some(w) = cw::fit_width(&pick, &w3, step) {
            ws.push(w);
        }
    }
    ws.sort_by(f64::total_cmp);
    println!(
        "bootstrap over tiles (40): W3 median {:.1}, 5..95 % {:.1}..{:.1}, sd {:.2}",
        ws[ws.len() / 2], ws[2], ws[ws.len() - 3], sd(&ws)
    );
}

/// The probe's ratio in DN^2 with one exposure ratio from the levels'
/// regression slope (offset-free), against the lane's contrast-unit ratio.
fn dn(dir: PathBuf, pair: &str) {
    let groups = stillness::run_groups(&dir).unwrap();
    let (l, s) = pair.split_once(',').unwrap();
    let (gl, gs) = (&groups[l.parse::<usize>().unwrap()], &groups[s.parse::<usize>().unwrap()]);
    let n = gl.files.len().min(gs.files.len());
    let long: Vec<FramePowers> = (0..n).map(|k| stillness::frame_powers(&decode(&gl.files[k]), 0.0)).collect();
    let short: Vec<FramePowers> = (0..n).map(|k| stillness::frame_powers(&decode(&gs.files[k]), 0.0)).collect();
    let tiles = stillness::probe_tiles(&long, &short, 40.0);
    let p = stillness::probe(&long, &short, 40.0).unwrap();
    let (mut num, mut den, mut c_num, mut c_den) = ([0.0; 2], [0.0; 2], [0.0; 2], [0.0; 2]);
    for (pl, ps) in long.iter().zip(&short) {
        // Slope of L_long on L_short over every lit unclipped tile.
        let pts: Vec<(f64, f64)> = pl.tiles.iter().zip(&ps.tiles)
            .filter(|(a, b)| !a.clipped && !b.clipped && b.level > 20.0)
            .map(|(a, b)| (b.level, a.level)).collect();
        let m = pts.len() as f64;
        let (mx, my) = (pts.iter().map(|p| p.0).sum::<f64>() / m, pts.iter().map(|p| p.1).sum::<f64>() / m);
        let a = pts.iter().map(|p| (p.0 - mx) * (p.1 - my)).sum::<f64>() / pts.iter().map(|p| (p.0 - mx).powi(2)).sum::<f64>();
        let off = (my - a * mx) / a;
        for &t in &tiles {
            for b in 0..2 {
                let (tl, ts) = (&pl.tiles[t], &ps.tiles[t]);
                num[b] += tl.cross[b] * tl.level * tl.level;
                den[b] += a * a * ts.cross[b] * ts.level * ts.level;
                // Contrast units with the short level corrected by the offset.
                c_num[b] += tl.cross[b];
                c_den[b] += ts.cross[b] * (ts.level / (ts.level + off)).powi(2);
            }
        }
    }
    println!(
        "{pair}: {:?} s / {:?} s: lane kept {:.4} {:.4} blur {:.3} | DN^2 with slope gain {:.4} {:.4} | contrast with offset-corrected short {:.4} {:.4} | tiles {}",
        gl.shutter_s, gs.shutter_s, p.kept[0], p.kept[1], p.blur_px,
        num[0] / den[0], num[1] / den[1], c_num[0] / c_den[0], c_num[1] / c_den[1], tiles.len()
    );
}

fn main() {
    let a: Vec<String> = std::env::args().skip(1).collect();
    match a[0].as_str() {
        "dn" => dn(PathBuf::from(&a[1]), &a[2]),
        "synth" => synth(),
        "levels" => levels(PathBuf::from(&a[1]), &a[2]),
        "dark" => dark(PathBuf::from(&a[1])),
        "memb" => memb(PathBuf::from(&a[1]), PathBuf::from(&a[2])),
        "width" => width(a[1..].iter().map(PathBuf::from).collect()),
        _ => panic!("unknown"),
    }
}
