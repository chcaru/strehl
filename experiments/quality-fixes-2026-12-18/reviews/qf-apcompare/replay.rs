//! Review qf-review-apcompare: a replay harness around the product's own
//! aperture check. Not product code: included only while the review runs.
//!
//! `replay_powers`: each source (a run folder, its window, start, reserve and
//! planted blur) read by the product's `shots`, `arm_shots` and
//! `frame_powers`, cached. `replay_jobs`: arms made of chosen frames of the
//! cached sources (by focus position), judged by the product's `analyse`.

use super::*;
use std::io::{BufRead, Write};

fn env_path(k: &str) -> PathBuf {
    PathBuf::from(std::env::var(k).unwrap_or_else(|_| panic!("{k} not set")))
}

fn write_frames(path: &Path, frames: &[(String, FramePowers)]) {
    let mut out = Vec::new();
    out.extend((frames.len() as u32).to_le_bytes());
    for (name, f) in frames {
        out.extend(f.focus.to_le_bytes());
        out.extend((name.len() as u32).to_le_bytes());
        out.extend(name.as_bytes());
        out.extend((f.cross.len() as u32).to_le_bytes());
        for t in 0..f.cross.len() {
            for v in f.cross[t] {
                out.extend(v.to_le_bytes());
            }
            out.extend(f.level[t].to_le_bytes());
            out.push(u8::from(f.clipped[t]));
        }
    }
    std::fs::write(path, out).unwrap();
}

fn read_frames(path: &Path) -> Vec<(String, FramePowers)> {
    let b = std::fs::read(path).unwrap();
    let mut p = 0usize;
    let u32_ = |p: &mut usize| {
        let v = u32::from_le_bytes(b[*p..*p + 4].try_into().unwrap());
        *p += 4;
        v as usize
    };
    let f64_ = |p: &mut usize| {
        let v = f64::from_le_bytes(b[*p..*p + 8].try_into().unwrap());
        *p += 8;
        v
    };
    let n = u32_(&mut p);
    let mut frames = Vec::with_capacity(n);
    for _ in 0..n {
        let focus = f64_(&mut p);
        let l = u32_(&mut p);
        let name = String::from_utf8(b[p..p + l].to_vec()).unwrap();
        p += l;
        let nt = u32_(&mut p);
        let mut cross = Vec::with_capacity(nt);
        let mut level = Vec::with_capacity(nt);
        let mut clipped = Vec::with_capacity(nt);
        for _ in 0..nt {
            let mut c = [0.0; RINGS];
            for v in c.iter_mut() {
                *v = f64_(&mut p);
            }
            cross.push(c);
            level.push(f64_(&mut p));
            clipped.push(b[p] != 0);
            p += 1;
        }
        frames.push((
            name,
            FramePowers {
                focus,
                cross,
                level,
                clipped,
            },
        ));
    }
    frames
}

fn pair(s: &str) -> (usize, usize) {
    let (a, b) = s.split_once(',').unwrap();
    (a.trim().parse().unwrap(), b.trim().parse().unwrap())
}

/// Sources file, one per line: `key|dir|lo..hi or -|dy,dx|rdy,rdx|blur`.
#[test]
#[ignore]
fn replay_powers() {
    let cache = env_path("REPLAY_CACHE");
    let list = std::fs::read_to_string(env_path("REPLAY_SOURCES")).unwrap();
    let pool = rayon::ThreadPoolBuilder::new()
        .num_threads(4)
        .build()
        .unwrap();
    let spec = Spectrum::new((0.5, -0.5));
    for line in list.lines().filter(|l| !l.trim().is_empty() && !l.starts_with('#')) {
        let f: Vec<&str> = line.split('|').collect();
        let (key, dir) = (f[0], Path::new(f[1]));
        let out = cache.join(format!("{key}.bin"));
        if out.exists() {
            eprintln!("{key}: cached");
            continue;
        }
        let window = (f[2] != "-").then(|| {
            let (lo, hi) = f[2].split_once("..").unwrap();
            (lo.parse::<f64>().unwrap(), hi.parse::<f64>().unwrap())
        });
        let (start, reserve, blur) = (pair(f[3]), pair(f[4]), f[5].parse::<f64>().unwrap());
        let (all, _) = crate::survey_cmd::shots(dir).unwrap();
        let chosen = arm_shots(&all, window);
        let mut frames = Vec::new();
        for chunk in chosen.chunks(4) {
            let decoded: Vec<strehl_raw::Frame> = pool.install(|| {
                chunk
                    .par_iter()
                    .map(|s| strehl_raw::decode(&s.path).unwrap())
                    .collect()
            });
            for (s, fr) in chunk.iter().zip(decoded) {
                let name = s.path.file_name().unwrap().to_string_lossy().to_string();
                frames.push((
                    format!("{name}|{}", s.shutter),
                    frame_powers(&fr, s.focus as f64, &spec, start, reserve, blur),
                ));
            }
        }
        frames.sort_by(|a, b| a.1.focus.total_cmp(&b.1.focus));
        eprintln!(
            "{key}: {} frames, {} .. {}, tiles {}",
            frames.len(),
            frames.first().map_or(0.0, |f| f.1.focus),
            frames.last().map_or(0.0, |f| f.1.focus),
            frames.first().map_or(0, |f| f.1.cross.len())
        );
        write_frames(&out, &frames);
    }
}

/// Jobs file, JSON lines: `{"name", "reference", "arms": [{"f", "key",
/// "focus": [...]}]}`; output JSON lines `{"name", "check"}`.
#[test]
#[ignore]
fn replay_jobs() {
    let cache = env_path("REPLAY_CACHE");
    let jobs = std::fs::File::open(env_path("REPLAY_JOBS")).unwrap();
    let mut out = std::fs::File::create(env_path("REPLAY_OUT")).unwrap();
    let mut loaded: std::collections::HashMap<String, Vec<(String, FramePowers)>> =
        Default::default();
    let mut n = 0;
    for line in std::io::BufReader::new(jobs).lines() {
        let line = line.unwrap();
        if line.trim().is_empty() {
            continue;
        }
        let job: serde_json::Value = serde_json::from_str(&line).unwrap();
        let mut arms = Vec::new();
        let mut used = Vec::new();
        for a in job["arms"].as_array().unwrap() {
            let key = a["key"].as_str().unwrap().to_string();
            let frames = loaded
                .entry(key.clone())
                .or_insert_with(|| read_frames(&cache.join(format!("{key}.bin"))));
            let want: Vec<f64> = a["focus"]
                .as_array()
                .unwrap()
                .iter()
                .map(|v| v.as_f64().unwrap())
                .collect();
            let picked: Vec<FramePowers> = frames
                .iter()
                .filter(|(_, f)| want.contains(&f.focus))
                .map(|(_, f)| f.clone())
                .collect();
            assert_eq!(picked.len(), want.len(), "{key}: {want:?}");
            used.push(serde_json::json!({"f": a["f"], "key": key, "n": picked.len()}));
            arms.push(Arm {
                f_number: a["f"].as_u64().unwrap(),
                frames: picked,
                shutter: None,
                dir: None,
            });
        }
        // Fewer tiles: those outside `keep` marked clipped in every frame, so
        // the product's own clean rule leaves them out (tile grid 74 wide).
        let keep = &job["keep"];
        if keep.is_object() {
            let cols = 74usize;
            let inside = |t: usize| {
                let (x, y) = ((t % cols) as u64, (t / cols) as u64);
                let range = |k: &str, v: u64| {
                    keep[k]
                        .as_array()
                        .is_none_or(|r| v >= r[0].as_u64().unwrap() && v < r[1].as_u64().unwrap())
                };
                let m = keep["mod"]
                    .as_u64()
                    .is_none_or(|m| t as u64 % m == keep["rem"].as_u64().unwrap());
                range("x", x) && range("y", y) && m
            };
            for a in arms.iter_mut() {
                for f in a.frames.iter_mut() {
                    for (t, c) in f.clipped.iter_mut().enumerate() {
                        if !inside(t) {
                            *c = true;
                        }
                    }
                }
            }
        }
        let reference = job["reference"].as_u64().unwrap();
        // The focus fits' widths on the tiles each arm is judged on: how many
        // the old grid's top (80) would have refused.
        let widths = {
            let r = arms.iter().position(|a| a.f_number == reference).unwrap();
            let ntiles = arms[r].frames[0].cross.len();
            let lit_level: Vec<f64> = (0..ntiles)
                .map(|t| arms[r].frames.iter().map(|f| f.level[t]).fold(0.0, f64::max))
                .collect();
            let mut sorted = lit_level.clone();
            sorted.sort_by(f64::total_cmp);
            let cut = sorted[(0.4 * (sorted.len() - 1) as f64).round() as usize];
            let tiles: Vec<usize> = (0..ntiles)
                .filter(|&t| {
                    lit_level[t] > cut
                        && arms.iter().all(|a| a.frames.iter().all(|f| !f.clipped[t]))
                })
                .collect();
            let all = |a: &Arm| (0..a.frames.len()).collect::<Vec<_>>();
            let rf = fit_arm(&arms[r], &all(&arms[r]), &tiles);
            arms.iter()
                .enumerate()
                .filter(|(k, _)| *k != r)
                .map(|(_, a)| {
                    let af = fit_arm(a, &all(a), &tiles);
                    let both: Vec<usize> =
                        (0..tiles.len()).filter(|&i| rf[i].good && af[i].good).collect();
                    let wide = both
                        .iter()
                        .filter(|&&i| rf[i].s >= S_MAX || af[i].s >= S_MAX)
                        .count();
                    let mut s: Vec<f64> = both.iter().map(|&i| af[i].s).collect();
                    s.sort_by(f64::total_cmp);
                    let q = |p: f64| s.get(((s.len().max(1) - 1) as f64 * p) as usize).copied();
                    let mut v: Vec<f64> = both.iter().map(|&i| rf[i].s).collect();
                    v.sort_by(f64::total_cmp);
                    let ref_med = v.get(v.len() / 2).copied();
                    serde_json::json!({"f": a.f_number, "judged": both.len(), "s_ge_80": wide,
                        "s_q10_50_90": [q(0.1), q(0.5), q(0.9)], "ref_s_q50": ref_med})
                })
                .collect::<Vec<_>>()
        };
        let check = analyse(reference, &arms);
        let row = match check {
            Ok(c) => {
                serde_json::json!({"name": job["name"], "arms": used, "check": c, "widths": widths})
            }
            Err(e) => serde_json::json!({"name": job["name"], "arms": used, "error": format!("{e:#}")}),
        };
        writeln!(out, "{row}").unwrap();
        n += 1;
        if n % 20 == 0 {
            eprintln!("{n} jobs");
        }
    }
    eprintln!("{n} jobs done");
}
