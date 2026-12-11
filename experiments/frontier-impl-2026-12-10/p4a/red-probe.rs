//! Lane p4a, P4 step 6: where a rebuilt plane's red lands against an
//! assembled plane's, at the assembly itself (before the gather, the warp
//! and the lateral-colour correction).
//!
//!   cargo run --release -p strehl-cli --example p4a-red-probe -- \
//!       CAPTURE OUT.json [--assembly measured|refused] GROUP [GROUP ...]
//!
//! For each group (an index into the capture's base four-shot planes) the
//! group is measured as the stack measures it, then built two ways:
//!
//! - `default`: `pixel_shift::assemble` at the measured integer offsets,
//!   then the first-order residual compensation (`compensate_rows`), as the
//!   gather assembles a group the gate passes (only when the offsets cover
//!   the four parities);
//! - `n11`: N11's rebuild from the measured positions
//!   (`measured_assembly::assemble_group`), read back through the virtual
//!   group as the gather reads it.
//!
//! On the tiles of the first group with the most green structure (256 x 256
//! photosites, inside 512 of the edges) it registers, by the same
//! cross-correlation the windows use: each arm's red and green against the
//! other arm's of the same group, the same across groups, and each arm's
//! red against its own green. Shifts are `[x, y]` photosites, the shift that
//! registers the second onto the first. Writes every tile's numbers to
//! OUT.json and prints the rms and the mean per comparison.
use anyhow::{Context, Result, ensure};
use serde_json::json;
use std::path::PathBuf;
use strehl_cli::measured_assembly as n11;
use strehl_cli::pixel_shift_cmd as ps;
use strehl_core::pixel_shift::{self, MemberView};

const T: usize = 256;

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

/// Default assembly plus first-order compensation, `[r, g, b]` planes.
fn default_arm(frames: &[strehl_raw::Frame], c: &ps::GroupCheck) -> [Vec<f32>; 3] {
    let m = [
        view(&frames[0]),
        view(&frames[1]),
        view(&frames[2]),
        view(&frames[3]),
    ];
    let wb = frames[0].wb_gains().unwrap_or([1.0; 3]);
    let raw = pixel_shift::assemble(&m, &c.offsets, &c.gains, wb);
    let (w, h) = (frames[0].active.width, frames[0].active.height);
    let mut out = [vec![0f32; w * h], vec![0f32; w * h], vec![0f32; w * h]];
    // Row by row, each with its clamped neighbours, as the gather does.
    let trip = |y: usize| -> Vec<[f32; 3]> {
        (0..w)
            .map(|x| [raw[0][y * w + x], raw[1][y * w + x], raw[2][y * w + x]])
            .collect()
    };
    let [ro, go, bo] = &mut out;
    for y in 0..h {
        let mut rows = trip(y.saturating_sub(1));
        rows.extend(trip(y));
        rows.extend(trip((y + 1).min(h - 1)));
        pixel_shift::compensate_rows(
            &rows,
            w,
            1,
            y as isize,
            &c.offsets,
            &c.residual,
            1.0,
            [
                &mut ro[y * w..(y + 1) * w],
                &mut go[y * w..(y + 1) * w],
                &mut bo[y * w..(y + 1) * w],
            ],
        );
    }
    out
}

/// N11's rebuild of the group from `fits`, `[r, g, b]` planes.
fn n11_arm(
    frames: &[strehl_raw::Frame],
    fits: &[n11::MemberFit],
    noise: &strehl_core::noise::NoiseModel,
) -> Result<([Vec<f32>; 3], n11::Outcome)> {
    let mut first = frames[0].clone();
    let members = frames[1..].to_vec();
    let fields = n11::measure_fields(&first, &members, fits);
    let (o, three, _) =
        n11::assemble_group(&mut first, members, fits, &fields, 1.0, noise, &n11::PARAMS)
            .map_err(|_| anyhow::anyhow!("nothing placed"))?;
    let m = [
        view(&first),
        view(&three[0]),
        view(&three[1]),
        view(&three[2]),
    ];
    let wb = first.wb_gains().unwrap_or([1.0; 3]);
    Ok((
        pixel_shift::assemble(&m, &n11::OUTPUT_OFFSETS, &[1.0; 4], wb),
        o,
    ))
}

fn crop(p: &[f32], w: usize, x0: usize, y0: usize) -> Vec<f32> {
    let mut v = Vec::with_capacity(T * T);
    for y in y0..y0 + T {
        v.extend_from_slice(&p[y * w + x0..y * w + x0 + T]);
    }
    v
}

/// `[x, y]` shift registering `b` onto `a`.
fn shift(a: &[f32], b: &[f32]) -> [f64; 2] {
    let sa = strehl_core::ca_refine::tile_spectrum(a);
    let sb = strehl_core::ca_refine::tile_spectrum(b);
    let (sy, sx) = strehl_core::ca_refine::spectrum_shift(&sa, &sb);
    [sx, sy]
}

fn main() -> Result<()> {
    let a: Vec<String> = std::env::args().skip(1).collect();
    ensure!(
        a.len() >= 3,
        "usage: CAPTURE OUT.json [--assembly MODE] GROUP ..."
    );
    let dir = PathBuf::from(&a[0]);
    let out = PathBuf::from(&a[1]);
    let groups: Vec<usize> = a[2..]
        .iter()
        .filter(|s| !s.starts_with("--"))
        .map(|s| s.parse().context("group index"))
        .collect::<Result<_>>()?;
    let planes: Vec<ps::RecordedGroup> = ps::recorded_groups(&dir)?
        .into_iter()
        .filter(|g| g.complete && g.files.len() == 4)
        .collect();
    // Per group: its arms' tile crops, by channel.
    type Crops = Vec<[Vec<f32>; 3]>;
    let mut tiles: Option<Vec<[usize; 2]>> = None;
    let mut kept: Vec<(usize, Option<Crops>, Crops, serde_json::Value)> = Vec::new();
    for &gi in &groups {
        let g = planes.get(gi).context("no such group")?;
        let frames: Vec<strehl_raw::Frame> = g
            .files
            .iter()
            .map(|f| strehl_raw::decode(&f.path).with_context(|| f.path.display().to_string()))
            .collect::<Result<_>>()?;
        let f0 = &frames[0];
        let noise = strehl_core::profile::noise_model_for(
            &f0.camera,
            f0.iso,
            strehl_core::noise::Levels {
                black: f0.levels.black,
                white: f0.levels.white,
            },
        );
        let m = ps::measure([&frames[0], &frames[1], &frames[2], &frames[3]], &noise);
        let reason = ps::judge(&m, ps::ResidualMode::Compensate);
        let c = m.check.clone();
        println!(
            "group {gi} (plane {}): offsets {:?} residual {:?} gains {:?} structure {:?}; gate: {}",
            g.plane,
            c.offsets,
            c.residual,
            c.gains,
            c.precision,
            reason.as_deref().unwrap_or("pass")
        );
        let (w, h) = (f0.active.width, f0.active.height);
        let def = c.parities.then(|| default_arm(&frames, &c));
        let fits = n11::fits_of_check(&c);
        let (rebuilt, outcome) = n11_arm(&frames, &fits, &noise)?;
        println!("  {}", outcome.report(gi, "probe"));
        if tiles.is_none() {
            // The tiles with the most green structure in the rebuilt plane.
            let gp = &rebuilt[1];
            let mut cand = Vec::new();
            let mut y = 512;
            while y + T + 512 <= h {
                let mut x = 512;
                while x + T + 512 <= w {
                    let mut e = 0f64;
                    let mut ok = true;
                    for yy in (y + 1..y + T - 1).step_by(2) {
                        for xx in (x + 1..x + T - 1).step_by(2) {
                            let v = gp[yy * w + xx];
                            if !v.is_finite() {
                                ok = false;
                            }
                            let gx = gp[yy * w + xx + 1] - gp[yy * w + xx - 1];
                            let gy = gp[(yy + 1) * w + xx] - gp[(yy - 1) * w + xx];
                            e += f64::from(gx * gx + gy * gy);
                        }
                    }
                    if ok {
                        cand.push((e, x, y));
                    }
                    x += T;
                }
                y += T;
            }
            cand.sort_by(|a, b| b.0.total_cmp(&a.0));
            tiles = Some(cand.iter().take(40).map(|c| [c.1, c.2]).collect());
        }
        let ts = tiles.as_ref().expect("chosen");
        let crops_of = |p: &[Vec<f32>; 3]| -> Crops {
            ts.iter()
                .map(|t| std::array::from_fn(|ch| crop(&p[ch], w, t[0], t[1])))
                .collect()
        };
        let dc = def.as_ref().map(crops_of);
        let nc = crops_of(&rebuilt);
        drop(def);
        drop(rebuilt);
        kept.push((
            gi,
            dc,
            nc,
            json!({"group": gi, "plane": g.plane, "offsets": c.offsets, "residual": c.residual,
                   "gate": reason, "outcome": outcome.report(gi, "probe")}),
        ));
    }
    let ts = tiles.unwrap_or_default();
    let rms_mean = |v: &[[f64; 2]]| -> (f64, [f64; 2]) {
        let n = v.len().max(1) as f64;
        let rms = (v.iter().map(|s| s[0] * s[0] + s[1] * s[1]).sum::<f64>() / n).sqrt();
        let mean = [
            v.iter().map(|s| s[0]).sum::<f64>() / n,
            v.iter().map(|s| s[1]).sum::<f64>() / n,
        ];
        (rms, mean)
    };
    let mut report = Vec::new();
    let mut say = |name: String, v: Vec<[f64; 2]>| {
        let (rms, mean) = rms_mean(&v);
        println!(
            "{name:<48} rms {rms:.3} px, mean ({:+.3}, {:+.3}) over {} tiles",
            mean[0],
            mean[1],
            v.len()
        );
        report.push(json!({"comparison": name, "rms": rms, "mean": mean, "tiles": v}));
    };
    for (gi, dc, nc, _) in &kept {
        if let Some(dc) = dc {
            for (ch, cn) in [(0, "red"), (1, "green"), (2, "blue")] {
                say(
                    format!("group {gi}: default {cn} vs n11 {cn}"),
                    dc.iter()
                        .zip(nc)
                        .map(|(d, n)| shift(&d[ch], &n[ch]))
                        .collect(),
                );
            }
            say(
                format!("group {gi}: default green vs default red"),
                dc.iter().map(|d| shift(&d[1], &d[0])).collect(),
            );
        }
        say(
            format!("group {gi}: n11 green vs n11 red"),
            nc.iter().map(|n| shift(&n[1], &n[0])).collect(),
        );
    }
    for i in 0..kept.len() {
        for j in i + 1..kept.len() {
            let (gi, di, ni, _) = &kept[i];
            let (gj, dj, nj, _) = &kept[j];
            for (ch, cn) in [(0, "red"), (1, "green")] {
                if let (Some(di), Some(dj)) = (di, dj) {
                    say(
                        format!("default {cn}: group {gi} vs group {gj}"),
                        di.iter()
                            .zip(dj)
                            .map(|(a, b)| shift(&a[ch], &b[ch]))
                            .collect(),
                    );
                }
                if let Some(di) = di {
                    say(
                        format!("{cn}: default {gi} vs n11 {gj}"),
                        di.iter()
                            .zip(nj)
                            .map(|(a, b)| shift(&a[ch], &b[ch]))
                            .collect(),
                    );
                }
                if let Some(dj) = dj {
                    say(
                        format!("{cn}: n11 {gi} vs default {gj}"),
                        ni.iter()
                            .zip(dj)
                            .map(|(a, b)| shift(&a[ch], &b[ch]))
                            .collect(),
                    );
                }
                say(
                    format!("{cn}: n11 {gi} vs n11 {gj}"),
                    ni.iter()
                        .zip(nj)
                        .map(|(a, b)| shift(&a[ch], &b[ch]))
                        .collect(),
                );
            }
        }
    }
    std::fs::write(
        &out,
        serde_json::to_string_pretty(&json!({
            "capture": dir, "tiles": ts,
            "groups": kept.iter().map(|k| k.3.clone()).collect::<Vec<_>>(),
            "comparisons": report,
        }))?,
    )?;
    println!("wrote {}", out.display());
    Ok(())
}
