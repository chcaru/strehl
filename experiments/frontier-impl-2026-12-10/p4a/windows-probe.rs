//! Lane p4a, P4 step 2: the window measurement
//! (`strehl_core::pixel_shift_windows`) on every four-shot group of a
//! capture, beside the witness's verdict; and the planted control on a real
//! frame.
//!
//!   cargo run --release -p strehl-cli --example p4a-windows-probe -- \
//!       CAPTURE OUT.json [--plant GROUP]
//!
//! Every group: member 1-4 decoded, the witness measurement and the gate's
//! verdict (`pixel_shift_cmd::measure`, `judge`), and the windows' positions
//! (`[x, y]` photosites, the group check's convention), spreads, gains and
//! acceptance, as the stack's `STREHL_PIXEL_SHIFT_OFFSETS=windows` measures
//! them (`pixel_shift_cmd::window_settings`).
//!
//! `--plant GROUP`: a group built from that group's member 1 alone, its
//! buffer moved by known whole-photosite offsets for members 2-4 (member
//! `k`'s photosite `p + o_k` holds member 1's `p`), measured back. Odd
//! offsets move the binned cells by half a cell, so the plant tests the
//! sub-cell estimate as well as the convention.
use anyhow::{Context, Result, ensure};
use serde_json::json;
use std::path::PathBuf;
use strehl_cli::pixel_shift_cmd as ps;
use strehl_core::pixel_shift::MemberView;
use strehl_core::pixel_shift_windows as windows;

fn view(f: &strehl_raw::Frame) -> MemberView<'_> {
    MemberView {
        data: &f.data,
        stride: f.stride,
        buffer_height: f.buffer_height,
        active: [f.active.x, f.active.y, f.active.width, f.active.height],
        black: f.levels.black,
        white: f.levels.white,
    }
}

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

/// The stack's window settings, with `P4A_ESTIMATOR=binned|luma|block|
/// iterated|before` to compare estimators (`before`: the lane's settings
/// before the review, `pixel_shift_windows::settings_before_review`; the
/// windowed gate always uses the stack's).
fn settings_of(noise: &strehl_core::noise::NoiseModel) -> windows::Settings {
    let mut s = ps::window_settings(noise);
    match std::env::var("P4A_ESTIMATOR").ok().as_deref() {
        Some("binned") => s.estimator = windows::Estimator::Binned,
        Some("luma") => s.estimator = windows::Estimator::Luma,
        Some("block") => s.estimator = windows::Estimator::Block,
        Some("iterated") => s.estimator = windows::Estimator::Iterated,
        Some("iterated-wb") => s.green_only = false,
        Some("before") => s = windows::settings_before_review(s.level_floor_dn),
        _ => {}
    }
    s
}

fn placement_json(p: &windows::Placement) -> serde_json::Value {
    json!({
        "windows": p.windows,
        "level_dn": p.level_dn,
        "members": p.members.iter().map(|m| json!({
            "position": m.position, "spread": m.spread, "binned": m.binned, "gain": m.gain, "accepted": m.accepted,
            "sigma": m.sigma, "reason": m.reason, "windows_used": m.windows_used,
        })).collect::<Vec<_>>(),
        "fits": p.fits.iter().map(|f| f.iter().map(|m| m.map(|m| json!({
            "position": m.position, "se": m.se, "steps": m.steps, "used": m.used,
        }))).collect::<Vec<_>>()).collect::<Vec<_>>(),
    })
}

/// Member 1's buffer moved so that photosite `p + o` holds `p` (edges
/// repeat the nearest sample).
fn moved(first: &strehl_raw::Frame, o: (isize, isize)) -> strehl_raw::Frame {
    let mut f = first.clone();
    let (w, h) = (first.stride as isize, first.buffer_height as isize);
    for y in 0..h {
        for x in 0..w {
            let (sx, sy) = ((x - o.0).clamp(0, w - 1), (y - o.1).clamp(0, h - 1));
            f.data[(y * w + x) as usize] = first.data[(sy * w + sx) as usize];
        }
    }
    f
}

fn main() -> Result<()> {
    let a: Vec<String> = std::env::args().skip(1).collect();
    ensure!(a.len() >= 2, "usage: CAPTURE OUT.json [--plant GROUP]");
    let dir = PathBuf::from(&a[0]);
    let out = PathBuf::from(&a[1]);
    let plant: Option<usize> = a
        .iter()
        .position(|s| s == "--plant")
        .map(|i| a[i + 1].parse())
        .transpose()?;
    let groups: Vec<ps::RecordedGroup> = ps::recorded_groups(&dir)?
        .into_iter()
        .filter(|g| g.complete && g.files.len() == 4)
        .collect();
    let decode = |g: &ps::RecordedGroup| -> Result<Vec<strehl_raw::Frame>> {
        g.files
            .iter()
            .map(|f| strehl_raw::decode(&f.path).with_context(|| f.path.display().to_string()))
            .collect()
    };
    if let Some(gi) = plant {
        let g = groups.get(gi).context("no such group")?;
        let first = strehl_raw::decode(&g.files[0].path)?;
        let noise = noise_of(&first);
        let settings = settings_of(&noise);
        let mut rows = Vec::new();
        for plan in [
            [(0, -1), (1, -1), (1, 0)],
            [(1, 0), (1, 1), (0, 1)],
            [(2, 0), (0, 2), (-2, -2)],
        ] {
            let members: Vec<strehl_raw::Frame> = plan.iter().map(|&o| moved(&first, o)).collect();
            let v = [
                view(&first),
                view(&members[0]),
                view(&members[1]),
                view(&members[2]),
            ];
            let p = windows::measure(&v, &settings);
            let err: Vec<[f64; 2]> = p
                .members
                .iter()
                .zip(plan)
                .map(|(m, o)| [m.position[0] - o.0 as f64, m.position[1] - o.1 as f64])
                .collect();
            let worst = err.iter().flatten().fold(0f64, |w, e| w.max(e.abs()));
            println!(
                "plant {plan:?}: measured {:?}; error {err:?}; worst {worst:.4} photosite; accepted {}; {} windows at {:.0} DN",
                p.members.iter().map(|m| m.position).collect::<Vec<_>>(),
                p.accepted(),
                p.windows.len(),
                p.level_dn
            );
            rows.push(json!({"plan": plan, "placement": placement_json(&p), "error": err, "worst": worst}));
        }
        std::fs::write(
            &out,
            serde_json::to_string_pretty(&json!({"capture": dir, "group": gi, "plants": rows}))?,
        )?;
        println!("wrote {}", out.display());
        return Ok(());
    }
    let mut rows = Vec::new();
    for (gi, g) in groups.iter().enumerate() {
        let frames = decode(g)?;
        let noise = noise_of(&frames[0]);
        let four = [&frames[0], &frames[1], &frames[2], &frames[3]];
        let m = ps::measure(four, &noise);
        let reason = ps::judge(&m, ps::ResidualMode::Compensate);
        let failed = ps::witness_failed(&m, ps::ResidualMode::Compensate);
        let v = [
            view(&frames[0]),
            view(&frames[1]),
            view(&frames[2]),
            view(&frames[3]),
        ];
        let p = windows::measure(&v, &settings_of(&noise));
        let windowed = if failed {
            let (m2, _) = ps::measure_windows(four, &noise, ps::ResidualMode::Compensate, &m);
            m2.map(|m2| ps::judge(&m2, ps::ResidualMode::Compensate))
        } else {
            None
        };
        println!(
            "group {gi:3} plane {:3}: witness {:?} {:?} -> {}; windows {}",
            g.plane,
            &m.check.offsets[1..],
            &m.check.precision[1..],
            reason.as_deref().unwrap_or("pass"),
            p.members
                .iter()
                .map(|q| format!(
                    "({:+.3}, {:+.3}) +- ({:.3}, {:.3}){}",
                    q.position[0],
                    q.position[1],
                    q.spread[0],
                    q.spread[1],
                    if q.accepted { "" } else { " NOT accepted" }
                ))
                .collect::<Vec<_>>()
                .join(", ")
        );
        rows.push(json!({
            "index": gi, "plane": g.plane, "group": g.group_id, "target": g.target,
            "witness": {"offsets": m.check.offsets, "residual": m.check.residual,
                        "structure": m.check.precision, "gains": m.check.gains, "reason": reason,
                        "failed": failed,
                        "pair_shift": m.witness.as_ref().map(|w| w.pair_shift),
                        "pair_members": m.witness.as_ref().map(|w| w.pair_members)},
            "windows": placement_json(&p),
            "windowed_gate": windowed.map(|r| r.unwrap_or_else(|| "pass".into())),
        }));
    }
    std::fs::write(
        &out,
        serde_json::to_string_pretty(&json!({"capture": dir, "groups": rows}))?,
    )?;
    println!("wrote {}", out.display());
    Ok(())
}
