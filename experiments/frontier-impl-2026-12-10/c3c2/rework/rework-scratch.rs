//! Lane c3c2 rework (scratch instrument; not a product path). Controls on
//! the reworked stillness probe and the coherent width's tile floor.
//!
//!   synth                         planted controls on synthetic frames
//!   white <run> [i]               auto-minus-cross per ring over the noise floor
//!   pairs <run> <i,j> ...         probes of run groups by index (zero and default floors)
//!   consecutive <run>             every consecutive pair of a run
//!   byhand <tag> <long dir> <short dir>   a probe of two runs' first complete groups
//!   plant <run> <i,j> <s...>      the planted blur on real frames (quincunx plant)
//!   width <dirs...>               coherent width against the number of tiles
use std::path::PathBuf;
use strehl_cli::aperture_check_cmd::{C64, fft2_any, freq};
use strehl_cli::coherent_width as cw;
use strehl_cli::stillness::{self, Floors, FramePowers, Probe};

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

const N: usize = 2048;

fn base(seed: u64) -> Vec<C64> {
    let mut r = Rng(seed | 1);
    let mut x: Vec<C64> = (0..N * N).map(|_| C64 { re: r.g(), im: 0.0 }).collect();
    fft2_any(&mut x, N, false);
    x
}

/// The OTF of a circular pupil with cutoff `fc` (cycles/px) and defocus
/// `w20` waves at the pupil's edge, on the N x N frequency grid
/// (numerically: |IFFT(pupil)|^2, transformed back, normalised at zero).
fn otf(fc: f64, w20: f64) -> Vec<f64> {
    let mut p = vec![C64::default(); N * N];
    let rad = fc / 2.0;
    for y in 0..N {
        for x in 0..N {
            let (fy, fx) = (freq(y, N), freq(x, N));
            let r = fy.hypot(fx) / rad;
            if r <= 1.0 {
                let ph = 2.0 * std::f64::consts::PI * w20 * r * r;
                p[y * N + x] = C64 { re: ph.cos(), im: ph.sin() };
            }
        }
    }
    fft2_any(&mut p, N, true);
    for v in p.iter_mut() {
        *v = C64 { re: v.re * v.re + v.im * v.im, im: 0.0 };
    }
    fft2_any(&mut p, N, false);
    let z = p[0].re;
    p.iter().map(|v| v.re / z).collect()
}

#[derive(Clone, Copy, Debug)]
enum Optics {
    Band(f64),
    Pupil(f64, f64),
}

fn field(b: &[C64], optics: Optics, gauss: f64, otf_cache: &mut Vec<(String, Vec<f64>)>) -> Vec<f64> {
    let o: Option<Vec<f64>> = match optics {
        Optics::Pupil(fc, w20) => {
            let key = format!("{fc}-{w20}");
            if let Some((_, v)) = otf_cache.iter().find(|(k, _)| *k == key) {
                Some(v.clone())
            } else {
                let v = otf(fc, w20);
                otf_cache.push((key, v.clone()));
                Some(v)
            }
        }
        Optics::Band(_) => None,
    };
    let mut x = b.to_vec();
    for y in 0..N {
        for xx in 0..N {
            let (fy, fx) = (freq(y, N), freq(xx, N));
            let f = fy.hypot(fx);
            let mut h = if f == 0.0 { 0.0 } else { 1.0 / (1.0 + f / 0.03) };
            h *= match optics {
                Optics::Band(c) => f64::from(u8::from(f < c)),
                Optics::Pupil(..) => o.as_ref().unwrap()[y * N + xx],
            };
            h *= (-2.0 * std::f64::consts::PI.powi(2) * gauss * gauss * f * f).exp();
            x[y * N + xx].re *= h;
            x[y * N + xx].im *= h;
        }
    }
    fft2_any(&mut x, N, true);
    x.iter().map(|v| v.re).collect()
}

fn sdv(v: &[f64]) -> f64 {
    let m = v.iter().sum::<f64>() / v.len() as f64;
    (v.iter().map(|x| (x - m).powi(2)).sum::<f64>() / v.len() as f64).sqrt()
}

/// A frame: `level` DN times an illumination (1 flat, or a ramp from 0.08
/// to 1 across x), 30 % contrast, Poisson-like noise (3.15 e/DN, read 1 DN),
/// plus `offset` DN black subtraction does not remove.
fn frame(field: &[f64], norm: f64, level: f64, ramp: bool, offset: f64, seed: u64) -> strehl_raw::Frame {
    let mut r = Rng(seed | 1);
    let data: Vec<u16> = field
        .iter()
        .enumerate()
        .map(|(i, v)| {
            let ill = if ramp { 0.08 + 0.92 * (i % N) as f64 / N as f64 } else { 1.0 };
            let s = (level * ill * (1.0 + 0.3 * v / norm)).max(0.0);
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

/// The synthetic frames' own noise model (3.15 e/DN, read 1 DN), injected
/// unless SCRATCH_ANNULUS is set.
fn synth_model() -> Option<strehl_core::noise::NoiseModel> {
    if std::env::var_os("SCRATCH_ANNULUS").is_some() {
        return None;
    }
    let levels = strehl_core::noise::Levels { black: 512.0, white: 16383.0 };
    let p = strehl_core::noise::PlaneNoise { gain_dn_per_e: 1.0 / 3.15, read_noise_e: 3.15, levels };
    Some(strehl_core::noise::NoiseModel::new([p; 4], 100.0, strehl_core::noise::Provenance::Profile))
}

fn powers(field: &[f64], norm: f64, level: f64, ramp: bool, offset: f64, seed0: u64) -> Vec<FramePowers> {
    let m = synth_model();
    (0..4)
        .map(|k| stillness::frame_powers_with_noise(&frame(field, norm, level, ramp, offset, seed0 + k as u64), 0.0, m.as_ref()))
        .collect()
}

fn show(tag: &str, p: &anyhow::Result<Probe>) {
    match p {
        Ok(p) => println!(
            "{tag}: kept {:.4} {:.4} (unc {:.4} {:.4}) err {:.4} {:.4} | blur {:.3} [{:.3}..{:.3}] s2 {:+.4}+-{:.4} | no-folds {:.3} | flat {:+.4}+-{:.4} {} | folded {:.3} {:.3} | offset {} | tiles {}",
            p.kept[0], p.kept[1], p.kept_uncorrected[0], p.kept_uncorrected[1], p.kept_err[0], p.kept_err[1],
            p.blur_px, p.blur_px_lo, p.blur_px_hi, p.blur_s2, p.blur_s2_err, p.blur_px_no_folds,
            p.flat, p.flat_err, if p.inconclusive { "INCONCLUSIVE" } else { "conclusive" },
            p.folded_share[0], p.folded_share[1],
            p.levels.iter().map(|l| if l.used { format!("{:+.2}", l.offset_dn) } else { "-".into() }).collect::<Vec<_>>().join(","),
            p.tiles
        ),
        Err(e) => println!("{tag}: refused: {e}"),
    }
}

fn whitesynth() {
    let b = base(17);
    let mut cache = Vec::new();
    for (oname, optics) in [("pupil0.55", Optics::Pupil(0.55, 0.0)), ("pupil0.75", Optics::Pupil(0.75, 0.0))] {
        let f0 = field(&b, optics, 0.0, &mut cache);
        let norm = sdv(&f0);
        for level in [250.0, 2000.0] {
            let p = stillness::frame_powers(&frame(&f0, norm, level, false, 0.0, 5), 0.0);
            let bins = stillness::ring_bins();
            let n2 = (stillness::TILE * stillness::TILE) as f64;
            let sel: Vec<&stillness::TilePowers> = p.tiles.iter().filter(|t| t.snr(0) > stillness::SNR_MIN).collect();
            let est: f64 = sel.iter().map(|t| t.noise / ((t.level / 3.15 + 1.0) / (n2 * t.level * t.level))).sum::<f64>() / sel.len() as f64;
            println!("{oname} level {level}: {} tiles, estimated noise over true {est:.4}", sel.len());
            for r in 0..stillness::FINE {
                let f = stillness::FINE_LO + (r as f64 + 0.5) * stillness::FINE_WIDTH;
                let (mut d, mut nt, mut c) = (0.0, 0.0, 0.0);
                for t in &sel {
                    let ntrue = (t.level / 3.15 + 1.0) / (n2 * t.level * t.level);
                    d += t.fine_auto[r] - t.fine[r];
                    nt += ntrue * bins[r];
                    c += t.fine[r];
                }
                println!("  ring {f:.3}: (auto-cross)/true noise {:.4}  true folded/cross {:+.4}  cross/noise {:.2}", d / nt, 0.5 * (d - nt) / c, c / nt);
            }
        }
    }
}

fn synth() {
    let b = base(17);
    let mut cache = Vec::new();
    let optics_list = [
        ("band0.24", Optics::Band(0.24)),
        ("pupil0.55", Optics::Pupil(0.55, 0.0)),
        ("pupil0.75", Optics::Pupil(0.75, 0.0)),
    ];
    for (oname, optics) in optics_list {
        let f0 = field(&b, optics, 0.0, &mut cache);
        let norm = sdv(&f0);
        for (lname, short_level, ratio) in [("short 250 long x8", 250.0, 8.0), ("short 60 long x8", 60.0, 8.0), ("equal 400", 400.0, 1.0)] {
            let short = powers(&f0, norm, short_level, false, 0.0, 100);
            for s in [0.0, 0.1, 0.2, 0.3, 0.5, 0.7, 1.0] {
                let fl = if s > 0.0 { field(&b, optics, s, &mut cache) } else { f0.clone() };
                let long = powers(&fl, norm, ratio * short_level, false, 0.0, 200);
                show(&format!("{oname} {lname} motion {s}"), &stillness::probe(&long, &short, 40.0));
            }
        }
    }
    // Offsets and focus changes, realistic optics.
    for (oname, fc) in [("pupil0.55", 0.55), ("pupil0.75", 0.75)] {
        let optics = Optics::Pupil(fc, 0.0);
        let f0 = field(&b, optics, 0.0, &mut cache);
        let norm = sdv(&f0);
        for ramp in [false, true] {
            let rn = if ramp { "ramp" } else { "flat-lit" };
            for short_level in [250.0, 60.0] {
                let short0 = powers(&f0, norm, short_level, ramp, 0.0, 300);
                for off in [-2.0, -1.0, 1.0, 2.0] {
                    let long = powers(&f0, norm, 8.0 * short_level, ramp, 0.0, 400);
                    let sh = powers(&f0, norm, short_level, ramp, off, 500);
                    show(&format!("{oname} {rn} short {short_level} offset {off:+} DN, still"), &stillness::probe(&long, &sh, 40.0));
                }
                // An offset with a motion of 0.3 px.
                let fl = field(&b, optics, 0.3, &mut cache);
                let long = powers(&fl, norm, 8.0 * short_level, ramp, 0.0, 600);
                let sh = powers(&f0, norm, short_level, ramp, 1.0, 700);
                show(&format!("{oname} {rn} short {short_level} offset +1 DN, motion 0.3"), &stillness::probe(&long, &sh, 40.0));
                // Focus changes (wave-optical defocus, W20 waves).
                for w20 in [0.15, 0.25, 0.35, 0.5] {
                    let fd = field(&b, Optics::Pupil(fc, w20), 0.0, &mut cache);
                    let long = powers(&fd, norm, 8.0 * short_level, ramp, 0.0, 800);
                    show(&format!("{oname} {rn} short {short_level} defocus W20 {w20}"), &stillness::probe(&long, &short0, 40.0));
                }
            }
        }
    }
}

// ------------------------------------------------------------------ real data

fn decode(p: &std::path::Path) -> strehl_raw::Frame {
    strehl_raw::decode(p).unwrap_or_else(|e| panic!("{}: {e}", p.display()))
}

fn group_powers(files: &[PathBuf], plant: f64) -> Vec<FramePowers> {
    files.iter().map(|p| stillness::frame_powers(&decode(p), plant)).collect()
}

fn zero() -> Floors {
    Floors { kept: [0.0; 2], s2: 0.0, flat: 0.0 }
}

/// One machine-readable line per probe: zero-floor parts and the default result.
fn record(tag: &str, long: &[FramePowers], short: &[FramePowers]) {
    let z = stillness::probe_with_floors(long, short, 40.0, zero());
    let d = stillness::probe(long, short, 40.0);
    match (z, d) {
        (Ok(z), Ok(d)) => {
            let sd = |v: &[f64]| -> f64 {
                let m = v.iter().sum::<f64>() / v.len() as f64;
                if v.len() < 2 { 0.0 } else { (v.iter().map(|x| (x - m).powi(2)).sum::<f64>() / (v.len() as f64 - 1.0)).sqrt() }
            };
            let rm = (z.members as f64).sqrt();
            println!(
                "ROW {tag} k1 {:.5} k2 {:.5} ku1 {:.5} ku2 {:.5} se1 {:.5} se2 {:.5} ms1 {:.5} ms2 {:.5} s2 {:.5} s2e0 {:.5} s2m {:.5} flat {:.5} fe0 {:.5} fm {:.5} | dflt err1 {:.5} err2 {:.5} s2e {:.5} fe {:.5} blur {:.3} lo {:.3} hi {:.3} nofold {:.3} inc {} off {} tiles {} pm {}",
                z.kept[0], z.kept[1], z.kept_uncorrected[0], z.kept_uncorrected[1], z.kept_se[0], z.kept_se[1],
                z.kept_members_se[0], z.kept_members_se[1], z.blur_s2, z.blur_s2_err, sd(&z.per_member_s2) / rm,
                z.flat, z.flat_err, sd(&z.per_member_flat) / rm,
                d.kept_err[0], d.kept_err[1], d.blur_s2_err, d.flat_err, d.blur_px, d.blur_px_lo, d.blur_px_hi, d.blur_px_no_folds,
                u8::from(d.inconclusive),
                d.levels.iter().map(|l| if l.used { format!("{:+.2}", l.offset_dn) } else { "-".into() }).collect::<Vec<_>>().join(","),
                d.tiles,
                d.per_member.iter().map(|k| format!("{:.4}/{:.4}", k[0], k[1])).collect::<Vec<_>>().join(",")
            );
            println!("    {}", d.reasons.join("; "));
        }
        (Err(e), _) | (_, Err(e)) => println!("ROW {tag} refused: {e}"),
    }
}

/// Per-tile agreement: B2 ratio per tile (members pooled, levels as the
/// probe's uncorrected unit), its weighted spread about the pooled ratio,
/// the members' scatter within a tile, the share of signal in tiles losing.
fn tiles(tag: &str, long: &[FramePowers], short: &[FramePowers]) {
    let t = stillness::probe_tiles(long, short, 40.0);
    if t.len() < 2 {
        println!("TILES {tag}: {} tiles", t.len());
        return;
    }
    let m = long.len();
    let (mut num, mut den) = (0.0, 0.0);
    let mut per = Vec::new();
    for &i in &t {
        let n: f64 = long.iter().map(|f| f.tiles[i].cross[1]).sum();
        let d: f64 = short.iter().map(|f| f.tiles[i].cross[1]).sum();
        let rk: Vec<f64> = (0..m).map(|k| long[k].tiles[i].cross[1] / short[k].tiles[i].cross[1]).collect();
        let mean = rk.iter().sum::<f64>() / m as f64;
        let sdk = if m > 1 { (rk.iter().map(|x| (x - mean).powi(2)).sum::<f64>() / (m as f64 - 1.0)).sqrt() / (m as f64).sqrt() } else { f64::NAN };
        per.push((n / d, d, sdk));
        num += n;
        den += d;
    }
    let k = num / den;
    let w: f64 = per.iter().map(|p| p.1).sum();
    let spread = (per.iter().map(|p| p.1 * (p.0 - k).powi(2)).sum::<f64>() / w).sqrt();
    let mut se: Vec<f64> = per.iter().map(|p| p.2).collect();
    se.sort_by(f64::total_cmp);
    let losing = per.iter().filter(|p| (p.0 < 1.0) == (k < 1.0)).map(|p| p.1).sum::<f64>() / w;
    let chi = per.iter().map(|p| ((p.0 - k) / p.2.max(1e-6)).powi(2)).sum::<f64>() / (per.len() as f64 - 1.0);
    println!(
        "TILES {tag}: B2 {k:.4} loss {:+.4}; tile spread {spread:.4} ({:.2} of the loss); members' se in a tile median {:.4}; spread over it {:.2}; chi2/dof {chi:.1}; signal in tiles with the pooled sign {:.2}; {} tiles",
        1.0 - k, spread / (1.0 - k).abs(), se[se.len() / 2], spread / se[se.len() / 2], losing, per.len()
    );
}

fn pair(dir: &std::path::Path, groups: &[stillness::GroupFiles], spec: &str, plant: f64) -> (Vec<FramePowers>, Vec<FramePowers>, String) {
    let (l, s) = spec.split_once(',').unwrap();
    let (gl, gs) = (&groups[l.parse::<usize>().unwrap()], &groups[s.parse::<usize>().unwrap()]);
    let tag = format!("{}:{spec}:{:?}/{:?}", dir.file_name().unwrap().to_string_lossy(), gl.shutter_s, gs.shutter_s);
    (group_powers(&gl.files, plant), group_powers(&gs.files, 0.0), tag)
}

fn white(dir: PathBuf, which: usize) {
    let groups = stillness::run_groups(&dir).unwrap();
    let f = decode(&groups[which].files[0]);
    let p = stillness::frame_powers(&f, 0.0);
    let bins = stillness::ring_bins();
    // Tiles: lit, unclipped; pooled ratio (auto - cross) / (noise x bins) per ring.
    let sel: Vec<&stillness::TilePowers> = p.tiles.iter().filter(|t| !t.clipped && t.level > 40.0).collect();
    let bright: Vec<&stillness::TilePowers> = sel.iter().copied().filter(|t| t.snr(0) > stillness::SNR_MIN).collect();
    for (name, set) in [("lit tiles", &sel), ("probe-like tiles (B1 SNR > 8)", &bright)] {
        println!("{} {:?} s, {name}: {}", dir.file_name().unwrap().to_string_lossy(), groups[which].shutter_s, set.len());
        if set.is_empty() {
            continue;
        }
        let mut q: Vec<f64> = set.iter().map(|t| t.noise_annulus / t.noise).collect();
        q.sort_by(f64::total_cmp);
        println!("  model used {}; annulus over model: median {:.4}, 10 % {:.4}, 90 % {:.4}", set[0].noise_model, q[q.len() / 2], q[q.len() / 10], q[q.len() * 9 / 10]);
        for r in 0..stillness::FINE {
            let f = stillness::FINE_LO + (r as f64 + 0.5) * stillness::FINE_WIDTH;
            let (mut d, mut nn, mut c) = (0.0, 0.0, 0.0);
            for t in set.iter() {
                d += t.fine_auto[r] - t.fine[r];
                nn += t.noise * bins[r];
                c += t.fine[r];
            }
            println!("  ring {f:.3}: (auto-cross)/noise {:.4}  folded/cross {:+.4}  cross/noise {:.3}", d / nn, 0.5 * (d - nn) / c, c / nn);
        }
    }
}

fn plant(dir: PathBuf, spec: &str, sigmas: &[f64]) {
    let groups = stillness::run_groups(&dir).unwrap();
    for &s in sigmas {
        let (l, sh, tag) = pair(&dir, &groups, spec, s);
        record(&format!("{tag}:plant{s}"), &l, &sh);
    }
}

fn width(dirs: Vec<PathBuf>) {
    let planes = cw::run_planes(&dirs).unwrap();
    let r = cw::measure(&planes, 4, true).unwrap();
    let step = r.step;
    let w3: Vec<usize> = (0..cw::RINGS)
        .filter(|q| {
            let f = cw::ring_centre(*q);
            (cw::BANDS[2].0..cw::BANDS[2].1).contains(&f)
        })
        .collect();
    let all = cw::fit_width(&r.tile_fits, &w3, step);
    println!("all {} tiles: W3 {:?}, step offered {:?}", r.tile_fits.len(), all, r.step_offered);
    let mut rng = Rng(77);
    for n in [3usize, 4, 5, 6, 8, 10, 12, 16] {
        let mut ws = Vec::new();
        let mut steps = Vec::new();
        for _ in 0..400 {
            // n tiles drawn without replacement.
            let mut idx: Vec<usize> = (0..r.tile_fits.len()).collect();
            for i in 0..n {
                let j = i + (rng.u() * (idx.len() - i) as f64) as usize;
                idx.swap(i, j);
            }
            let pick: Vec<cw::TileFit> = idx[..n].iter().map(|i| r.tile_fits[*i].clone()).collect();
            if let Some(w) = cw::fit_width(&pick, &w3, step) {
                ws.push(w);
                steps.push((cw::STEP_SHARE * w).floor());
            }
        }
        ws.sort_by(f64::total_cmp);
        let a = all.unwrap();
        let off = steps.iter().filter(|s| (**s - (cw::STEP_SHARE * a).floor()).abs() > 1.0).count();
        println!(
            "{n:2} tiles (400 draws, {} fitted): W3 sd {:.2}, 5..95 % {:.1}..{:.1}, step more than 1 unit from the 24-tile step in {:.1} %",
            ws.len(), sdv(&ws), ws[ws.len() / 20], ws[ws.len() * 19 / 20], 100.0 * off as f64 / steps.len() as f64
        );
    }
}

/// The furnace series (the record's unit: one member a group, fixed tiles,
/// each group over a reference set's mean) with the blur read by the fold
/// model and by the band-limited one. `off` and `on` are group index ranges.
fn furnace(dir: PathBuf, sets: &[(String, Vec<usize>, Vec<usize>)]) {
    let groups = stillness::run_groups(&dir).unwrap();
    let powers: Vec<FramePowers> = groups.iter().map(|g| stillness::frame_powers(&decode(&g.files[0]), 0.0)).collect();
    let refs: Vec<&FramePowers> = powers.iter().collect();
    let tiles = stillness::series_tiles(&refs, stillness::SERIES_LEVEL_MIN);
    println!("{} groups, {} tiles, noise model {}", groups.len(), tiles.len(), powers[0].tiles[tiles[0]].noise_model);
    let sum = |set: &[usize]| -> [f64; 2] {
        [0, 1].map(|b| set.iter().map(|&g| tiles.iter().map(|&t| powers[g].tiles[t].cross[b]).sum::<f64>()).sum::<f64>() / set.len() as f64)
    };
    for (name, on, off) in sets {
        let (a, r) = (sum(on), sum(off));
        let kept = [a[0] / r[0], a[1] / r[1]];
        // Spectra of the reference groups (the "short" side), averaged.
        let mut sp = stillness::Spectra { cross: vec![0.0; stillness::FINE], folded: vec![0.0; stillness::FINE], alias: [[0.0; 3]; 2] };
        for &g in off {
            for &t in &tiles {
                let tp = &powers[g].tiles[t];
                for q in 0..stillness::FINE {
                    sp.cross[q] += tp.fine[q];
                    sp.folded[q] += tp.fine_alias(q);
                }
                for b in 0..2 {
                    for j in 0..3 {
                        sp.alias[b][j] += tp.alias[b][j];
                    }
                }
            }
        }
        let err = [0.004, 0.012];
        let s2 = stillness::fit_s2(kept, err, &sp);
        let mut nf = sp.clone();
        nf.folded.iter_mut().for_each(|v| *v = 0.0);
        nf.alias = [[0.0; 3]; 2];
        let s2nf = stillness::fit_s2(kept, err, &nf);
        let (fs2, flat) = stillness::fit_flat(kept, &sp, s2);
        // The power the fitted blur keeps of B2's true (alias-free) spectrum.
        let (mut num, mut den) = (0.0, 0.0);
        for q in 0..stillness::FINE {
            let f = stillness::FINE_LO + (q as f64 + 0.5) * stillness::FINE_WIDTH;
            if (0.15..0.30).contains(&f) {
                let p = sp.cross[q] + sp.folded[q];
                num += p * stillness::power_kept_s2(s2, f);
                den += p;
            }
        }
        println!(
            "{name}: lattice cross kept {:.4} / {:.4}; blur (fold model) {:.3} px (s2 {:+.4}), band-limited model {:.3} px; flat {:+.4} at s2 {:+.4}; folded share B2 {:.3}; true-B2 power kept by that blur {:.4}",
            kept[0], kept[1], s2.max(0.0).sqrt(), s2, s2nf.max(0.0).sqrt(), flat, fs2, sp.folded_share(1), num / den
        );
    }
}

fn main() {
    let a: Vec<String> = std::env::args().skip(1).collect();
    match a[0].as_str() {
        "synth" => synth(),
        "whitesynth" => whitesynth(),
        "white" => white(PathBuf::from(&a[1]), a.get(2).map_or(0, |v| v.parse().unwrap())),
        "pairs" => {
            let dir = PathBuf::from(&a[1]);
            let groups = stillness::run_groups(&dir).unwrap();
            for spec in &a[2..] {
                let (l, s, tag) = pair(&dir, &groups, spec, 0.0);
                tiles(&tag, &l, &s);
                record(&tag, &l, &s);
            }
        }
        "consecutive" => {
            let dir = PathBuf::from(&a[1]);
            let groups = stillness::run_groups(&dir).unwrap();
            for i in 0..groups.len() - 1 {
                let (l, s, tag) = pair(&dir, &groups, &format!("{i},{}", i + 1), 0.0);
                tiles(&tag, &l, &s);
                record(&tag, &l, &s);
            }
        }
        "byhand" => {
            let gl = stillness::run_groups(std::path::Path::new(&a[2])).unwrap();
            let gs = stillness::run_groups(std::path::Path::new(&a[3])).unwrap();
            let (l, s) = (group_powers(&gl[0].files, 0.0), group_powers(&gs[0].files, 0.0));
            tiles(&a[1], &l, &s);
            record(&a[1], &l, &s);
        }
        "plant" => plant(PathBuf::from(&a[1]), &a[2], &a[3..].iter().map(|v| v.parse().unwrap()).collect::<Vec<_>>()),
        "furnace" => {
            let r = |a: usize, b: usize| (a..=b).collect::<Vec<usize>>();
            let sets = vec![
                ("furnace on (11-29) over settled off (3-9)".to_string(), r(11, 29), r(3, 9)),
                ("first six on (11-16) over settled off".to_string(), r(11, 16), r(3, 9)),
                ("later on (17-29) over settled off".to_string(), r(17, 29), r(3, 9)),
                ("furnace on (11-29) over all ten off (0-9)".to_string(), r(11, 29), r(0, 9)),
                ("control: odd settled off over even settled off".to_string(), vec![3, 5, 7, 9], vec![4, 6, 8]),
            ];
            furnace(PathBuf::from(&a[1]), &sets)
        }
        "width" => width(a[1..].iter().map(PathBuf::from).collect()),
        _ => panic!("unknown"),
    }
}
