//! Lane qf-haze: the dumped crop folded by the program's own CPU fold (`BandMerge`), one arm a run.
//!
//!     haze-replay <dump folder> <pass> <rect> <w> <h> <planes to fold: all or a-b> <lift: on|off> <out.f32> [blend files]
//!
//! The arm is chosen by the program's own switches in the environment (`STREHL_HULL`, ...). Writes the
//! twelve finished site planes. With `blend` as the last word the ensemble gate's maps are the device's
//! own of the whole picture (its thresholds come from a window in the picture's centre, which a crop
//! does not hold); without it they are computed on the crop. `HAZE_NOISE=<seed>` adds normal noise of the
//! frame's own variance to every site plane, for the noise an arm lets through. `HAZE_VAR=base` gives a
//! sample replaced by a highlight group's the variance a sample of the long exposure would have
//! (0.202 times its light, plus 0.8, over 2000 DN; read off the dump). `HAZE_REL`, `HAZE_JOINT` and
//! `HAZE_LAMBDA` are the arms of replay-seam.py, which must be run on the source first.
use std::path::Path;
use strehl_core::pyramid::{BandMerge, FrameWorkspace, HAZE_BLEND, HAZE_REF, HazeRel, MergeConfig, Workspace, level_sizes};

fn read(p: &Path) -> Vec<f32> {
    let b = std::fs::read(p).unwrap_or_else(|e| panic!("{}: {e}", p.display()));
    b.chunks_exact(4).map(|c| f32::from_le_bytes(c.try_into().unwrap())).collect()
}

fn main() {
    let a: Vec<String> = std::env::args().skip(1).collect();
    let (dir, pass, rect) = (Path::new(&a[0]), &a[1], &a[2]);
    let (w, h): (usize, usize) = (a[3].parse().unwrap(), a[4].parse().unwrap());
    let n = w * h;
    let notes = std::fs::read_to_string(dir.join("notes.txt")).unwrap();
    let betas: Vec<Vec<f32>> = notes
        .lines()
        .filter(|l| l.starts_with(&format!("frame pass {pass} ")))
        .map(|l| {
            let s = &l[l.find("beta [").unwrap() + 6..];
            s[..s.find(']').unwrap()].split(',').map(|v| v.trim().parse().unwrap()).collect()
        })
        .collect();
    let range = match a[5].split_once('-') {
        Some((x, y)) => x.parse().unwrap()..=y.parse().unwrap(),
        None => 0..=betas.len() - 1,
    };
    let mut cfg = MergeConfig::default();
    if let Ok(v) = std::env::var("HAZE_LAMBDA") {
        cfg.hull_lambda = v.parse().unwrap();
    }
    let cfg = cfg;
    let sizes = level_sizes(w, h, cfg.bands);
    if a.last().is_some_and(|v| v == "blend") {
        // The last finish is the whole stack's.
        let last = (0..9).rev().find(|n| dir.join(format!("finish{n}-r{rect}.f32")).exists()).unwrap();
        let maps = (0..sizes.len())
            .map(|k| {
                let p = dir.join(format!("finish{last}-blend{k}-r{rect}.f32"));
                p.exists().then(|| read(&p))
            })
            .collect();
        assert!(HAZE_BLEND.set(maps).is_ok());
    }
    let mut merge = BandMerge::new(w, h, 12, cfg);
    if !cfg.hull.bounds_each_level() {
        merge = merge.with_site_lift(a[6] == "on");
    }
    let seed: Option<u64> = std::env::var("HAZE_NOISE").ok().map(|v| v.parse().unwrap());
    let base_var = std::env::var("HAZE_VAR").is_ok_and(|v| v == "base");
    let mut fws = FrameWorkspace::new(&sizes, 12);
    let load = |j: usize| {
        let mut v = read(&dir.join(format!("p{pass}-f{j:03}-r{rect}.f32")));
        assert_eq!(v.len(), 13 * n);
        if base_var {
            for i in 0..n {
                let light = 0.5 * (v[n + i] + v[2 * n + i]);
                if light > 2000.0 {
                    v[12 * n + i] = v[12 * n + i].min(0.202 * light + 0.8);
                }
            }
        }
        if let Some(seed) = &seed {
            let mut st = seed.wrapping_mul(0x9E37_79B9_7F4A_7C15) ^ (j as u64 + 1).wrapping_mul(0xD1B5_4A32_D192_ED03);
            let mut unif = || {
                st ^= st << 13;
                st ^= st >> 7;
                st ^= st << 17;
                ((st >> 11) as f32 + 0.5) / (1u64 << 53) as f32
            };
            for i in 0..12 * n {
                let g = (-2.0 * unif().ln()).sqrt() * (std::f32::consts::TAU * unif()).cos();
                v[i] += g * v[12 * n + i % n].max(0.0).sqrt();
            }
        }
        v
    };
    let luma_of = |v: &[f32]| -> Vec<f32> { v[n..2 * n].iter().zip(&v[2 * n..3 * n]).map(|(a, b)| 0.5 * (a + b)).collect() };
    if let Some(mut h) = HazeRel::from_env() {
        for j in range.clone().step_by(h.stride) {
            let v = load(j);
            let ev = merge.haze_fine(&luma_of(&v), &v[12 * n..], Some(&betas[j]), h.from, h.to, &mut fws);
            h.take(&ev);
            if let Ok(d) = std::env::var("HAZE_SAVE") {
                // This plane's fine evidence on level 3's grid.
                let bytes: Vec<u8> = ev[3].iter().flat_map(|v| v.to_le_bytes()).collect();
                std::fs::write(format!("{d}/ev{rect}-{j:03}.f32"), bytes).unwrap();
            }
        }
        assert!(HAZE_REF.set(h).is_ok());
    }
    for j in range {
        let v = load(j);
        let planes: Vec<&[f32]> = v[..12 * n].chunks_exact(n).collect();
        let luma = luma_of(&v);
        fws.next_frame();
        merge.add_frame_with_gain(&planes, &luma, &v[12 * n..], Some(&betas[j]), &mut fws);
    }
    println!(
        "planes {} hull {:?} site lift {}",
        merge.frames(),
        cfg.hull,
        merge.site_lift()
    );
    let out = merge.finish(&mut Workspace::new(&sizes));
    let bytes: Vec<u8> = out.iter().flatten().flat_map(|v| v.to_le_bytes()).collect();
    std::fs::write(&a[7], bytes).unwrap();
}
