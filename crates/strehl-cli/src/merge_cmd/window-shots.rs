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

pub(crate) fn run(args: &ShotsArgs) -> Result<()> {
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
            wanted.push((plane, member, path.clone(), *t));
        }
    }
    let threads = std::env::var(decode_ahead::DECODERS_ENV).ok();
    let threads = threads.and_then(|v| v.trim().parse().ok()).unwrap_or(4);
    let pool = ThreadPoolBuilder::new().num_threads(threads).build()?;
    let cuts: Vec<(Value, Vec<u16>)> = pool.install(|| {
        wanted
            .par_iter()
            .filter_map(|(plane, member, path, t)| {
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
                        "plane": plane, "member": member, "rect": [x, y, w, h],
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
    let doc = json!({
        "place": place, "grid": [g.width, g.height], "planes": paths.len(),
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
