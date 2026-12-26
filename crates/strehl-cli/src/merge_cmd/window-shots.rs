//! `strehl shots`: the sensor's own samples of one place, from every plane of a
//! stack, with where each lies. The bench's `lost` reads them: was the detail
//! ever caught? Decodes and cuts; corrects nothing and merges nothing.
use super::*;
use serde_json::{Value, json};
use strehl_core::align::Similarity;
use strehl_core::warpmap::{FrameWarp, StackIdentity};

/// Sensor pixels cut round the place, for a reader that resamples and searches.
const ROUND: f64 = 12.0;

/// Cut one place out of the shots of a stack, as the sensor wrote them. A bench
/// instrument: no promise is made about its speed.
#[derive(clap::Args)]
pub(crate) struct ShotsArgs {
    /// The stack's folder.
    stack: PathBuf,
    /// The place, in pixels of the master as it lies on disk; a fifth number
    /// gives it in the picture turned that many quarters to the left.
    #[arg(long, value_name = "X,Y,W,H[,TURN]")]
    at: String,
    /// The warp map the stack was rendered with, or a kept window's map.txt.
    #[arg(long)]
    map: PathBuf,
    /// Only these planes, counted from 0. Without it, every plane.
    #[arg(long, value_delimiter = ',', value_name = "N,N...")]
    planes: Vec<usize>,
    /// Every shot of a plane, not only its first.
    #[arg(long)]
    members: bool,
    /// The shots of each plane's shorter exposures too, with `--members`.
    #[arg(long, requires = "members")]
    shorter: bool,
    /// Also join each of `--planes` as a render does, one at a time, and write
    /// its place: the joined plane, and the same without its shorter exposure.
    /// Takes about 8 GB of commit for a plane never seen, and about 6.5 GB after.
    #[arg(long, requires = "planes")]
    joined: bool,
    /// With `--joined`: the joined planes alone, each with its luma noise variance
    /// after them, as a kept window holds them.
    #[arg(long, requires = "joined")]
    for_window: bool,
    /// The log of the render whose lateral colour measurement `--joined` takes.
    #[arg(long, value_name = "LOG", requires = "joined")]
    colour_from: Option<PathBuf>,
    /// The folder the samples are written to.
    #[arg(long)]
    out: PathBuf,
}

/// The sensor rectangle that shows `place` in a frame laid by `t`: even corners,
/// so its first sample is red's site; `None` where it reaches outside.
fn sensor_rect(place: [usize; 4], t: Similarity, g: PlaneGeometry) -> Option<[usize; 4]> {
    let [x, y, w, h] = place.map(|v| v as f64);
    let centre = (g.width as f64 * 0.5, g.height as f64 * 0.5);
    let corners = [(x, y), (x + w, y), (x, y + h), (x + w, y + h)].map(|(x, y)| {
        let (x, y) = t.apply_at(0.5 * x, 0.5 * y, centre.0, centre.1);
        (2.0 * x, 2.0 * y)
    });
    let axis = |of: fn(&(f64, f64)) -> f64, whole: usize| {
        let least = corners.iter().map(of).fold(f64::MAX, f64::min) - ROUND;
        let most = corners.iter().map(of).fold(f64::MIN, f64::max) + ROUND;
        let from = (least.max(0.0) as usize) & !1;
        let to = (most.ceil().max(0.0) as usize).min(2 * whole);
        (to > from + 2 * ROUND as usize).then(|| (from, to - from))
    };
    let (x, w) = axis(|c| c.0, g.width)?;
    let (y, h) = axis(|c| c.1, g.height)?;
    Some([x, y, w, h])
}

/// Photosites round a clipped one in which a joined plane is judged.
const NEAR: isize = 4;
/// Noises that a value may lie outside the shots' own samples.
const NOISES: f32 = 4.0;
/// Quads of a cut up to which the bounds are written beside the planes.
const SMALL: usize = 1 << 21;

/// Join each of `args.planes` with the render's own functions and write the cut
/// of `place`: `joined-<plane>.f32` and `base-<plane>.f32`, by the fold's planes
/// and then row by row, black-subtracted DN; `near-<plane>.u8`, 1 near a clipped sample, 5 at one
/// and 2 near one on the ramp with none clipped; and in a small cut
/// `bounds-<plane>.f32` (least, most and the noise at each).
fn join(
    args: &ShotsArgs,
    paths: &[PathBuf],
    groups: Option<&crate::pixel_shift_cmd::StackGroups>,
    map: &WarpMap,
    place: [usize; 4],
) -> Result<Value> {
    use crate::highlight_fusion::bounds;
    if let Some(log) = &args.colour_from {
        let file = std::fs::File::open(log).with_context(|| log.display().to_string())?;
        ca_refine::install_reused(&ca_refine::parse_reused(std::io::BufReader::new(file))?);
    }
    let g = map.geometry();
    let first = strehl_raw::decode(&paths[0]).context("decoding the first shot")?;
    let (levels, active) = (first.levels, first.active);
    let noise = profile::noise_model_for(&first.camera, first.iso, levels);
    let noise = calibrated_noise(noise, paths);
    let noise = crate::filled_sites::attach(noise, &first.camera, active)?;
    crate::site_hits::install(&noise)?;
    drop(first);
    let _carry = colour_carry::for_kept(if groups.is_some() {
        colour_carry::PLANES
    } else {
        BAND_PLANES
    })?;
    let carry = groups.is_some();
    let domain = PyramidDomain::whole(g);
    let source = RawPyramidSource {
        paths,
        #[cfg(feature = "research-lens-warp")]
        lens: None,
        groups,
        layout: std::sync::OnceLock::new(),
        serial: std::sync::atomic::AtomicBool::new(false),
    };
    let [x, y, w, h] = place;
    let cut = [
        x / 2,
        y / 2,
        (x + w).div_ceil(2) - x / 2,
        (y + h).div_ceil(2) - y / 2,
    ];
    let mut slot = FramePrep::new(domain, MergeConfig::default());
    slot.floor = None;
    let (mut told, mut read_from) = (Vec::new(), Vec::new());
    let write = |name: String, bytes: &mut dyn Iterator<Item = [u8; 4]>| -> Result<()> {
        use std::io::Write;
        let mut out = std::io::BufWriter::new(std::fs::File::create(args.out.join(name))?);
        for b in bytes {
            out.write_all(&b)?;
        }
        Ok(out.flush()?)
    };
    std::fs::create_dir_all(&args.out)?;
    let arms = if args.for_window { 1 } else { 2 };
    for arm in ["joined", "base"].into_iter().take(arms) {
        if arm == "base" {
            bounds::forget_companions();
        }
        for &plane in &args.planes {
            // As in a fold: the first plane that takes a shorter exposure measures
            // its shift, also for the one after it.
            for p in [bounds::first_taker(paths, plane), plane] {
                slot.prepare_planes(domain, &source, p, levels, &noise, Some(map), None, None)?;
            }
            ensure!(slot.accepted, "plane {plane} is not placed");
            let of_cut = |v: &[f32]| -> Vec<f32> {
                (cut[1]..cut[1] + cut[3])
                    .flat_map(|y| {
                        let at = y * g.width + cut[0];
                        v[at..at + cut[2]].iter().copied()
                    })
                    .collect()
            };
            let planes: Vec<Vec<f32>> = slot.planes.iter().map(|v| of_cut(v)).collect();
            let var = args.for_window.then(|| of_cut(&slot.var));
            write(
                format!("{arm}-{plane}.f32"),
                &mut planes.iter().chain(&var).flatten().map(|v| v.to_le_bytes()),
            )?;
            if args.for_window {
                continue;
            }
            let frame = source.decode(plane)?;
            let group = source.take_measured(plane);
            let t = placement_of(map, plane).context("not placed")?;
            let rect = sensor_rect(place, t, g).context("the place is outside this plane")?;
            // The ratio and the placement its shorter exposure was read with.
            let short = slot.warp.fusion.as_ref();
            let short = short.map(|f| (f.ratio(), f.companion_placement()));
            let light = bounds::light(&frame, group.as_ref());
            // The samples both exposures were gathered from, as they were then:
            // hits mended, a refused group rebuilt, a ladder fused.
            let of_group = |f: &Frame, g: Option<&crate::align_cmd::MeasuredGroup>| {
                let [x, y, w, h] = rect;
                let mut samples = Vec::new();
                let others = g.into_iter().flat_map(|g| g.members.iter());
                for shot in std::iter::once(f).chain(others) {
                    for row in y..y + h {
                        samples.extend((x..x + w).map(|col| shot.sample(col, row)));
                    }
                }
                let how = g.map(|g| {
                    json!({"offsets": g.offsets, "gains": g.gains,
                        "residuals": g.residuals.map(|(r, s)| r.map(|r| r.map(|v| v * f64::from(s))))})
                });
                (samples, json!({"rect": rect, "group": how}))
            };
            let short_group = slot.warp.fusion.as_ref();
            let short_group = short_group.and_then(|f| f.with_companion(of_group));
            let small = cut[2] * cut[3] <= SMALL && arm == "joined";
            let (mut near, mut all) = (Vec::new(), Vec::new());
            let mut counts = [[0usize; 3]; 2];
            for (p, values) in planes.iter().enumerate() {
                let b = bounds::of(
                    p,
                    &light,
                    &frame,
                    group.as_ref(),
                    t,
                    g,
                    cut,
                    carry,
                    &noise,
                    NEAR,
                )?;
                for (i, v) in values.iter().enumerate() {
                    let c = match (b.near[i], b.bright[i]) {
                        (true, _) => &mut counts[0],
                        (_, true) => &mut counts[1],
                        _ => continue,
                    };
                    c[0] += 1;
                    c[1] += usize::from(*v < b.low[i] - NOISES * b.noise[0][i]);
                    c[2] += usize::from(*v > b.high[i] + NOISES * b.noise[1][i]);
                }
                near.extend((0..values.len()).map(|i| {
                    u8::from(b.near[i]) + 2 * u8::from(b.bright[i]) + 4 * u8::from(b.own[i])
                }));
                if small {
                    all.push(b);
                }
            }
            if arm == "joined" {
                std::fs::write(args.out.join(format!("near-{plane}.u8")), near)?;
            }
            if small {
                let (mut samples, how) = of_group(&frame, group.as_ref());
                read_from.push(json!({"plane": plane, "base": how,
                    "short": short_group.as_ref().map(|s| &s.1)}));
                samples.extend(short_group.iter().flat_map(|s| &s.0));
                let samples = samples.iter().flat_map(|v| v.to_le_bytes());
                std::fs::write(
                    args.out.join(format!("groups-{plane}.u16")),
                    samples.collect::<Vec<u8>>(),
                )?;
                let mut read = Vec::new();
                for t in std::iter::once(t).chain(short.map(|s| s.1)) {
                    for p in 0..planes.len() {
                        read.extend(bounds::pulls(p, &frame.path, t, g, cut, carry)?);
                    }
                }
                write(
                    format!("pulls-{plane}.f32"),
                    &mut read.iter().map(|v| v.to_le_bytes()),
                )?;
                let of = |k: usize| {
                    all.iter().flat_map(move |b| match k {
                        0 => b.low.iter(),
                        1 => b.high.iter(),
                        _ => b.noise[k - 2].iter(),
                    })
                };
                write(
                    format!("bounds-{plane}.f32"),
                    &mut (0..4).flat_map(of).map(|v| v.to_le_bytes()),
                )?;
            }
            eprintln!(
                "{arm:<16}: plane {plane}, {} of {} samples near a clipped one lie under what the \
                 shots hold there, {} over; near one on the ramp, none clipped, {} of {}, {} over",
                counts[0][1], counts[0][0], counts[0][2], counts[1][1], counts[1][0], counts[1][2]
            );
            told.push(json!({"arm": arm, "plane": plane, "near": counts[0][0], "under": counts[0][1], "over": counts[0][2],
                "ramp": counts[1],
                "ratio": short.map(|s| s.0),
                "group": group.as_ref().map(|m| json!({"offsets": m.offsets, "gains": m.gains,
                    "residuals": m.residuals.map(|r| r.0)}))}));
        }
    }
    Ok(
        json!({"cut": cut, "planes": slot.planes.len(), "sites": bounds::sites(carry), "told": told,
        "read_from": read_from}),
    )
}

pub(crate) fn run(args: &ShotsArgs) -> Result<()> {
    let _run = crate::highlight_fusion::Run::begin();
    let _render = crate::highlight_fusion::Render::begin();
    let groups = crate::pixel_shift_cmd::StackGroups::from_env(&args.stack, None)?;
    let paths = match &groups {
        Some(g) => g.planes.clone(),
        None => crate::raw_paths(&args.stack, None)?,
    };
    let text = std::fs::read_to_string(&args.map)
        .with_context(|| format!("reading {}", args.map.display()))?;
    let map = WarpMap::from_text(&text)?;
    let name = args.stack.file_name().unwrap_or_default().to_string_lossy();
    map.check_stack(&StackIdentity::from_paths(&name, &paths)?)?;
    // A kept window's map has the fit in it already, and is fitted by 1.
    let (map, _) = align_cmd::cover_or_explain(map, align_cmd::CoverMode::Scale);
    let g = map.geometry();
    let place = window::place_of(&args.at, g).context("--at")?;
    if let Some(p) = args.planes.iter().find(|p| **p >= paths.len()) {
        bail!(
            "--planes {p}: this stack has planes 0 to {}",
            paths.len() - 1
        );
    }
    let first = strehl_raw::decode(&paths[0]).context("decoding the first shot")?;
    let noise = profile::noise_model_for(&first.camera, first.iso, first.levels);
    let noise = calibrated_noise(noise, &paths[..1]);
    let sites = strehl_core::CfaPlane::ALL.map(|p| {
        let (dark, light) = (noise.variance(p, 0.0), noise.variance(p, 1000.0));
        json!([dark, (light - dark) / 1000.0])
    });
    let mut wanted = Vec::new();
    let mut refused = Vec::new();
    for (plane, path) in paths.iter().enumerate() {
        if !args.planes.is_empty() && !args.planes.contains(&plane) {
            continue;
        }
        let FrameWarp::Placed(t) = &map.warps()[plane] else {
            refused.push(plane);
            continue;
        };
        let others = groups.as_ref().and_then(|g| g.members_of(path));
        let others = others.into_iter().flatten().filter(|_| args.members);
        for (member, path) in std::iter::once(path).chain(others).enumerate() {
            wanted.push((plane, 0, member, path.clone(), *t));
        }
        if args.shorter {
            let shorter = crate::highlight_fusion::bounds::shorter_shots(path);
            for (k, (exposure, path)) in shorter.into_iter().enumerate() {
                wanted.push((plane, exposure, k % 4, path, *t));
            }
        }
    }
    let threads = std::env::var(decode_ahead::DECODERS_ENV).ok();
    let threads = threads.and_then(|v| v.trim().parse().ok()).unwrap_or(4);
    let pool = ThreadPoolBuilder::new().num_threads(threads).build()?;
    let cuts: Vec<(Value, Vec<u16>)> = pool.install(|| {
        wanted
            .par_iter()
            .filter_map(|(plane, exposure, member, path, t)| {
                let [x, y, w, h] = sensor_rect(place, *t, g)?;
                let cut = || -> Result<(Value, Vec<u16>)> {
                    let shot = strehl_raw::decode(path)
                        .with_context(|| format!("a shot of plane {plane}"))?;
                    ensure!(shot.geometry() == g, "plane {plane} has another size");
                    let samples = (y..y + h)
                        .flat_map(|row| (x..x + w).map(move |col| (col, row)))
                        .map(|(col, row)| shot.sample(col, row))
                        .collect();
                    let about = json!({
                        "plane": plane, "member": member, "exposure": exposure, "rect": [x, y, w, h],
                        "file": path.file_name().unwrap_or_default().to_string_lossy(),
                        "a": [t.a.re, t.a.im], "b": [t.b.re, t.b.im],
                    });
                    Ok((about, samples))
                };
                Some(cut())
            })
            .collect::<Result<_>>()
    })?;
    std::fs::create_dir_all(&args.out)?;
    let (mut shots, mut all, mut at) = (Vec::new(), Vec::new(), 0usize);
    for (mut about, samples) in cuts {
        about["at"] = json!(at);
        at += samples.len();
        shots.push(about);
        all.extend(samples.iter().flat_map(|v| v.to_le_bytes()));
    }
    ensure!(!shots.is_empty(), "no shot shows this place");
    std::fs::write(args.out.join("shots.u16"), all)?;
    let joined = match args.joined {
        true => Some(join(args, &paths, groups.as_ref(), &map, place)?),
        false => None,
    };
    let doc = json!({
        "joined": joined, "place": place, "grid": [g.width, g.height], "planes": paths.len(),
        "refused": refused, "black": first.levels.black, "white": first.levels.white,
        "wb": first.wb_gains(), "noise": sites, "shots": shots,
    });
    std::fs::write(args.out.join("shots.json"), serde_json::to_vec(&doc)?)?;
    eprintln!(
        "shots           : {} cut, {} planes not placed",
        shots.len(),
        refused.len()
    );
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_place_is_cut_where_the_placement_says() {
        let g = PlaneGeometry {
            width: 1000,
            height: 800,
        };
        let t = Similarity::IDENTITY;
        let place = [900, 700, 100, 60];
        assert_eq!(sensor_rect(place, t, g), Some([888, 688, 124, 84]));
        // Three merge samples to the right and two up are six and four pixels.
        let mut moved = t;
        moved.b = strehl_core::align::Cx::new(3.0, -2.0);
        assert_eq!(sensor_rect(place, moved, g), Some([894, 684, 124, 84]));
        // Half as large about the middle of the picture.
        let mut small = t;
        small.a = strehl_core::align::Cx::new(0.5, 0.0);
        assert_eq!(sensor_rect(place, small, g), Some([938, 738, 74, 54]));
        assert_eq!(sensor_rect([5000, 0, 10, 10], t, g), None);
    }
}
