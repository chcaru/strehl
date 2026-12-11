//! Lane p4b, P4 steps 3-5: the exact assembly's design and application
//! outside a render, for the bars that compare it with the Python
//! prototype, and its decision on every group of a capture.
//!
//!   cargo run --release -p strehl-cli --example p4b-exact-probe -- design IN.json OUT.json
//!   cargo run --release -p strehl-cli --example p4b-exact-probe -- crops CAPTURE TILES.json POS.json OUTDIR
//!   cargo run --release -p strehl-cli --example p4b-exact-probe -- groups CAPTURE OUT.json [--windows]
//!
//! `design`: IN is `{"s2": .., "radius": [r, g, b], "prior": "scene"|"flat",
//! "sets": [{"name": .., "pos": [[x, y] x 4]}]}`; for each set, colour and
//! output parity the kernel (`exact_assembly::design`, that `s2`, no ladder:
//! taps `[member, dx, dy, w]`, gain, error), and the engine's own
//! `design_group` summary under `exact_assembly::SETTINGS`.
//!
//! `crops`: TILES is the fusion lane's `member-tiles.json` (tile centres `[y,
//! x]` in active photosites; a crop of 480 from 48 above and left), POS is
//! `{"groups": [{"index": i, "pos": [[x, y] x 4]}], "s2": .., "radius": [..]}`.
//! For each listed group of CAPTURE (its four-shot groups in order): the
//! members' crops, `u16` as decoded (`gNN-crops.bin`, tiles x 4 x 480 x 480),
//! and the kernel applied to them by `exact_assembly::assemble_band`
//! (`gNN-rust.bin`, tiles x 3 x 480 x 480 `f32`, black subtracted; clipping
//! off), with `meta.json`.
//!
//! `groups`: every four-shot group measured as a render measures it (the
//! witness; with `--windows` the group's own windows where the witness
//! failed), the gate's verdict, and what `STREHL_PIXEL_SHIFT_ASSEMBLY=exact`
//! does with it (`pixel_shift_cmd::decide_exact`, which measures every group
//! from its own windows, reusing a windows measurement already made).
use anyhow::{Context, Result, bail, ensure};
use serde_json::{Value, json};
use std::io::Write;
use std::path::PathBuf;
use strehl_cli::pixel_shift_cmd as ps;
use strehl_core::exact_assembly as ea;
use strehl_core::pixel_shift::MemberView;

const N: usize = 480;
const P: usize = 48;

fn noise_of(f: &strehl_raw::Frame) -> strehl_core::noise::NoiseModel {
    strehl_core::profile::noise_model_for(
        &f.camera,
        f.iso,
        strehl_core::noise::Levels {
            black: f.levels.black,
            white: f.levels.white,
        },
    )
}

fn pos_of(v: &Value) -> Result<[[f64; 2]; 4]> {
    let a = v.as_array().context("pos")?;
    ensure!(a.len() == 4, "four positions");
    let mut p = [[0.0; 2]; 4];
    for (k, q) in a.iter().enumerate() {
        p[k] = [q[0].as_f64().context("x")?, q[1].as_f64().context("y")?];
    }
    Ok(p)
}

fn settings_of(v: &Value) -> ea::Settings {
    let mut s = ea::SETTINGS;
    if let Some(x) = v["s2"].as_f64() {
        s.s2 = x;
    }
    if let Some(r) = v["radius"].as_array() {
        for (c, x) in r.iter().enumerate().take(3) {
            s.radius[c] = x.as_f64().unwrap_or(s.radius[c]);
        }
    }
    if v["prior"].as_str() == Some("flat") {
        s.prior = ea::Prior::Flat;
    }
    s
}

fn design_cmd(inp: &str, out: &str) -> Result<()> {
    let v: Value = serde_json::from_str(&std::fs::read_to_string(inp)?)?;
    let s = settings_of(&v);
    let mut rows = Vec::new();
    for set in v["sets"].as_array().context("sets")? {
        let pos = pos_of(&set["pos"])?;
        let colours: Vec<Value> = (0..3)
            .map(|c| {
                let parity: Vec<Value> = (0..4)
                    .map(|p| {
                        let d = ea::design(&pos, c, (p % 2, p / 2), s.radius[c], s.s2, s.prior)
                            .unwrap_or_default();
                        json!({
                            "taps": d.taps.iter().map(|t| json!([t.member, t.dx, t.dy, t.w])).collect::<Vec<_>>(),
                            "gain": d.gain,
                            "error": d.error,
                        })
                    })
                    .collect();
                json!(parity)
            })
            .collect();
        let g = ea::design_group(&pos, &[1.0; 4], &ea::SETTINGS);
        rows.push(json!({
            "name": set["name"],
            "pos": pos,
            "colours": colours,
            "engine": {
                "noise_factor": [g.noise_factor(0), g.noise_factor(1), g.noise_factor(2)],
                "gain": g.colour.iter().map(|c| c.gain).collect::<Vec<_>>(),
                "worst_gain": g.colour.iter().map(|c| c.worst_gain).collect::<Vec<_>>(),
                "nominal_gain": g.colour.iter().map(|c| c.nominal_gain).collect::<Vec<_>>(),
                "s2": g.colour.iter().map(|c| c.s2).collect::<Vec<_>>(),
                "singular": g.singular(),
                "loo_gain": g.loo_gain,
            },
        }));
    }
    std::fs::write(
        out,
        serde_json::to_string(
            &json!({"settings": {"s2": s.s2, "radius": s.radius, "prior": format!("{:?}", s.prior)}, "sets": rows}),
        )?,
    )?;
    println!("wrote {out}");
    Ok(())
}

fn four_shot(dir: &PathBuf) -> Result<Vec<ps::RecordedGroup>> {
    Ok(ps::recorded_groups(dir)?
        .into_iter()
        .filter(|g| g.complete && g.files.len() == 4)
        .collect())
}

fn decode(g: &ps::RecordedGroup) -> Result<Vec<strehl_raw::Frame>> {
    g.files
        .iter()
        .map(|f| strehl_raw::decode(&f.path).with_context(|| f.path.display().to_string()))
        .collect()
}

fn crops_cmd(capture: &str, tiles: &str, posf: &str, outdir: &str) -> Result<()> {
    let dir = PathBuf::from(capture);
    let out = PathBuf::from(outdir);
    std::fs::create_dir_all(&out)?;
    let t: Value = serde_json::from_str(&std::fs::read_to_string(tiles)?)?;
    let tiles: Vec<(usize, usize)> = t["tiles"]
        .as_array()
        .context("tiles")?
        .iter()
        .map(|v| {
            (
                v[0].as_u64().unwrap() as usize,
                v[1].as_u64().unwrap() as usize,
            )
        })
        .collect();
    let pv: Value = serde_json::from_str(&std::fs::read_to_string(posf)?)?;
    let s = settings_of(&pv);
    let groups = four_shot(&dir)?;
    let mut meta = Vec::new();
    for g in pv["groups"].as_array().context("groups")? {
        let gi = g["index"].as_u64().context("index")? as usize;
        let pos = pos_of(&g["pos"])?;
        let frames = decode(groups.get(gi).context("no such group")?)?;
        let black = frames[0].levels.black;
        let mut crops: Vec<u16> = Vec::with_capacity(tiles.len() * 4 * N * N);
        let mut planes: Vec<f32> = Vec::with_capacity(tiles.len() * 3 * N * N);
        let grid = ea::KernelGrid::uniform(ea::design_group(&pos, &[1.0; 4], &s));
        for &(ty, tx) in &tiles {
            let (y0, x0) = (ty - P, tx - P);
            ensure!(y0 % 2 == 0 && x0 % 2 == 0, "crop origin must be even");
            let bufs: Vec<Vec<u16>> = frames
                .iter()
                .map(|f| {
                    let mut b = vec![0u16; N * N];
                    for y in 0..N {
                        let src = (f.active.y + y0 + y) * f.stride + f.active.x + x0;
                        b[y * N..(y + 1) * N].copy_from_slice(&f.data[src..src + N]);
                    }
                    b
                })
                .collect();
            for b in &bufs {
                crops.extend_from_slice(b);
            }
            let views: [MemberView<'_>; 4] = std::array::from_fn(|k| MemberView {
                data: &bufs[k],
                stride: N,
                buffer_height: N,
                active: [0, 0, N, N],
                black,
                white: frames[k].levels.white,
            });
            let m = ea::Members {
                views: &views,
                clip: f32::INFINITY,
            };
            let (rgb, _) = ea::assemble_band(&m, &grid, 0, N);
            for c in rgb {
                planes.extend_from_slice(&c);
            }
        }
        let write = |name: String, bytes: &[u8]| -> Result<()> {
            std::fs::File::create(out.join(&name))?.write_all(bytes)?;
            Ok(())
        };
        write(
            format!("g{gi:02}-crops.bin"),
            &crops
                .iter()
                .flat_map(|v| v.to_le_bytes())
                .collect::<Vec<u8>>(),
        )?;
        write(
            format!("g{gi:02}-rust.bin"),
            &planes
                .iter()
                .flat_map(|v| v.to_le_bytes())
                .collect::<Vec<u8>>(),
        )?;
        let k = &grid.sets[0];
        meta.push(json!({
            "index": gi,
            "pos": pos,
            "black": black,
            "gain": k.colour.iter().map(|c| c.gain).collect::<Vec<_>>(),
            "parity_gain": k.colour.iter().map(|c| c.parity.iter().map(|d| d.gain).collect::<Vec<_>>()).collect::<Vec<_>>(),
            "nominal_gain": k.colour.iter().map(|c| c.nominal_gain).collect::<Vec<_>>(),
            "s2": k.colour.iter().map(|c| c.s2).collect::<Vec<_>>(),
            "files": frames.iter().map(|f| f.path.display().to_string()).collect::<Vec<_>>(),
        }));
        println!("group {gi}: {} tiles", tiles.len());
    }
    std::fs::write(
        out.join("meta.json"),
        serde_json::to_string_pretty(&json!({"n": N, "p": P, "tiles": tiles, "kind": t["kind"],
            "settings": {"s2": s.s2, "radius": s.radius}, "groups": meta}))?,
    )?;
    Ok(())
}

fn groups_cmd(capture: &str, outp: &str, windows: bool) -> Result<()> {
    let dir = PathBuf::from(capture);
    let groups = four_shot(&dir)?;
    let residual = ps::ResidualMode::Compensate;
    let mut rows = Vec::new();
    let mut counts: std::collections::BTreeMap<String, usize> = Default::default();
    for (gi, g) in groups.iter().enumerate() {
        let mut frames = decode(g)?;
        let noise = noise_of(&frames[0]);
        let first = frames.remove(0);
        let members: [strehl_raw::Frame; 3] = frames
            .try_into()
            .map_err(|_| anyhow::anyhow!("four members"))?;
        let four = [&first, &members[0], &members[1], &members[2]];
        let mut m = ps::measure(four, &noise);
        let mut w = None;
        if windows && ps::witness_failed(&m, residual) {
            let (m2, rem) = ps::measure_windows(four, &noise, residual, &m);
            if let Some(m2) = m2 {
                m = m2;
            }
            w = Some(rem);
        }
        let reason = ps::judge(&m, residual);
        let e = ps::decide_exact(&first, &members, reason.as_deref(), w.as_ref(), &noise);
        let verdict = if e.used {
            "exact".to_string()
        } else {
            format!("fallback: {}", e.fallback.as_deref().unwrap_or(""))
        };
        let key = if e.used {
            "exact".to_string()
        } else {
            let f = e.fallback.as_deref().unwrap_or("");
            let k = f.split([':', '(']).next().unwrap_or(f).trim();
            format!(
                "fallback {k} | {}",
                if reason.is_some() {
                    "gate refused"
                } else {
                    "gate passed"
                }
            )
        };
        *counts.entry(key).or_default() += 1;
        println!(
            "group {gi:3} plane {:3}: gate {} -> {verdict}{}",
            g.plane,
            reason.as_deref().unwrap_or("pass"),
            e.guard.map_or(String::new(), |s| format!(
                " (guard {} of {})",
                s.disagree, s.tiles
            ))
        );
        rows.push(json!({
            "index": gi, "plane": g.plane, "group": g.group_id,
            "measured_by": if w.as_ref().is_some_and(|w| w.used) { "windows" } else { "witness" },
            "offsets": m.check.offsets, "residual": m.check.residual, "structure": m.check.precision,
            "gains": m.check.gains, "reason": reason,
            "exact": {
                "used": e.used, "fallback": e.fallback, "positions": e.positions,
                "position_error": e.position_error, "error_from": e.error_from, "field_px": e.field_px,
                "position_sigma": e.position_sigma, "position_scatter": e.position_scatter,
                "windows_measured": e.windows_measured,
                "designs": e.designs, "s2": e.s2, "noise_factor": e.noise_factor, "worst_gain": e.worst_gain,
                "taps": e.taps, "filled": e.filled,
                "guard": e.guard.map(|s| json!({"tiles": s.tiles, "disagree": s.disagree, "culprit": s.culprit,
                    "measurable": s.measurable, "disagree_measurable": s.disagree_measurable,
                    "largest_cluster": s.largest_cluster, "falls_back": s.falls_back()})),
                "guard_map": e.guard_map.as_ref().map(|g| json!({
                    "tx": g.tx, "ty": g.ty, "tile": g.tile,
                    "chi_max": g.chi.iter().map(|c| { let v = c.iter().copied().fold(f32::NAN, f32::max); v.is_finite().then_some(v) }).collect::<Vec<_>>(),
                    "argmax": g.chi.iter().map(|c| c.iter().enumerate().fold((0usize, f32::NEG_INFINITY), |a, (k, v)| if *v > a.1 { (k, *v) } else { a }).0).collect::<Vec<_>>(),
                    "n_min": g.n.iter().map(|n| *n.iter().min().unwrap_or(&0)).collect::<Vec<_>>(),
                    "detail": g.detail.iter().map(|v| v.is_finite().then_some(*v)).collect::<Vec<_>>(),
                })),
            },
        }));
    }
    for (k, v) in &counts {
        println!("{v:4}  {k}");
    }
    std::fs::write(
        outp,
        serde_json::to_string_pretty(
            &json!({"capture": dir, "windows": windows, "counts": counts, "groups": rows}),
        )?,
    )?;
    println!("wrote {outp}");
    Ok(())
}

fn main() -> Result<()> {
    let a: Vec<String> = std::env::args().skip(1).collect();
    match a.first().map(String::as_str) {
        Some("design") if a.len() == 3 => design_cmd(&a[1], &a[2]),
        Some("crops") if a.len() == 5 => crops_cmd(&a[1], &a[2], &a[3], &a[4]),
        Some("groups") if a.len() >= 3 => {
            groups_cmd(&a[1], &a[2], a.iter().any(|s| s == "--windows"))
        }
        _ => bail!(
            "usage: design IN OUT | crops CAPTURE TILES POS OUTDIR | groups CAPTURE OUT [--windows]"
        ),
    }
}
