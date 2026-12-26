//! Bench instrument (lane qf-joinblack): what the base exposure's own samples
//! allow at each site of a joined plane. A pixel under all of the sixteen
//! samples its pull reads, by more than their noise, was in no shot; so was one
//! over all of them. Nothing here acts on a render.
use super::*;

/// What the base group says of one gathered plane, by quad of a cut.
pub(crate) struct Bounds {
    /// Whether a clipped photosite lies within the asked reach of the site.
    pub near: Vec<bool>,
    /// Whether the photosite nearest the site is clipped itself.
    pub own: Vec<bool>,
    /// Whether none lies near, but one bright enough that a render lets a shorter
    /// exposure in.
    pub bright: Vec<bool>,
    /// The least of the samples of the site's colour that its pull reads, DN.
    pub low: Vec<f32>,
    /// The most of them; infinite where one of their photosites is clipped.
    pub high: Vec<f32>,
    /// The noise of one sample at `low` and at `high`, DN.
    pub noise: [Vec<f32>; 2],
}

/// The brightness of `frame`'s group, for [`of`].
pub(crate) struct Light(Bright);

pub(crate) fn light(frame: &strehl_raw::Frame, group: Option<&MeasuredGroup>) -> Light {
    Light(Bright::new_rows(frame, group, None))
}

/// The bounds of the fold's plane `p` over the quads `cut` (x, y, width,
/// height) of the full plane, with `near` counted within `reach` photosites.
#[allow(clippy::too_many_arguments)]
pub(crate) fn of(
    p: usize,
    Light(bright): &Light,
    frame: &strehl_raw::Frame,
    group: Option<&MeasuredGroup>,
    t: Similarity,
    full: PlaneGeometry,
    cut: [usize; 4],
    carry: bool,
    noise: &NoiseModel,
    reach: isize,
) -> Result<Bounds> {
    let ident = strehl_raw::identity_cached(&frame.path);
    let ca: Option<&'static OpticalProfile> =
        strehl_core::optics::profile_for_capture_env(ident.model.as_deref(), ident.lens_type3)?;
    let base = Assembled::new(frame, group);
    let pin = CONTAINER_MAX_DN - 2;
    let black = frame.levels.black;
    let ramp = (black + RAMP_LO * (f32::from(CONTAINER_MAX_DN) - black)) as u16;
    let centre = (full.width as f64 * 0.5, full.height as f64 * 0.5);
    let [cx, cy, cw, ch] = cut;
    let (dx, dy, c) = fold_sites(carry)[p];
    {
        let t = OpticalProfile::compose(ca, channel_of(c), t);
        let plane = [CfaPlane::R, CfaPlane::G1, CfaPlane::B][c];
        let rows: Vec<Vec<(u16, f32, f32, bool)>> = (0..ch)
            .into_par_iter()
            .map(|y| {
                let py = (cy + y) as f64 + dy as f64 * 0.5;
                (0..cw)
                    .map(|x| {
                        let px = (cx + x) as f64 + dx as f64 * 0.5;
                        let (sx, sy) = t.apply_at(px, py, centre.0, centre.1);
                        let (fx, fy) = (2.0 * sx, 2.0 * sy);
                        let (rx, ry) = (fx.round() as isize, fy.round() as isize);
                        let near = bright.max(rx - reach, ry - reach, rx + reach, ry + reach, true);
                        let (x0, y0) = (fx.floor() as isize, fy.floor() as isize);
                        let (mut low, mut high) = (f32::INFINITY, f32::NEG_INFINITY);
                        for v in y0 - 1..=y0 + 2 {
                            for u in x0 - 1..=x0 + 2 {
                                let s = base.sample(c, u, v);
                                low = low.min(s);
                                let clipped = bright.max(u, v, u, v, true) >= pin;
                                high = high.max(if clipped { f32::INFINITY } else { s });
                            }
                        }
                        (near, low, high, bright.max(rx, ry, rx, ry, true) >= pin)
                    })
                    .collect()
            })
            .collect();
        let all = rows.concat();
        let sd = |v: f32| {
            if v.is_finite() {
                noise.variance(plane, v).sqrt()
            } else {
                0.0
            }
        };
        Ok(Bounds {
            near: all.iter().map(|v| v.0 >= pin).collect(),
            own: all.iter().map(|v| v.3).collect(),
            bright: all.iter().map(|v| v.0 >= ramp && v.0 < pin).collect(),
            low: all.iter().map(|v| v.1).collect(),
            high: all.iter().map(|v| v.2).collect(),
            noise: [
                all.iter().map(|v| sd(v.1)).collect(),
                all.iter().map(|v| sd(v.2)).collect(),
            ],
        })
    }
}

/// Where plane `p`'s sites of the quads `cut` read a frame laid by `t`: the
/// photosite, less twice the cut's corner, column and row in turn.
pub(crate) fn pulls(
    p: usize,
    path: &Path,
    t: Similarity,
    full: PlaneGeometry,
    [cx, cy, cw, ch]: [usize; 4],
    carry: bool,
) -> Result<Vec<f32>> {
    let ident = strehl_raw::identity_cached(path);
    let ca: Option<&'static OpticalProfile> =
        strehl_core::optics::profile_for_capture_env(ident.model.as_deref(), ident.lens_type3)?;
    let centre = (full.width as f64 * 0.5, full.height as f64 * 0.5);
    let (dx, dy, c) = fold_sites(carry)[p];
    let t = OpticalProfile::compose(ca, channel_of(c), t);
    Ok((0..cw * ch)
        .flat_map(|i| {
            let (x, y) = ((cx + i % cw) as f64, (cy + i / cw) as f64);
            let (sx, sy) = t.apply_at(x + dx as f64 * 0.5, y + dy as f64 * 0.5, centre.0, centre.1);
            [
                (2.0 * (sx - cx as f64)) as f32,
                (2.0 * (sy - cy as f64)) as f32,
            ]
        })
        .collect())
}

/// The shots of frame `path`'s shorter exposures, longest first, as (exposure,
/// file); empty when it has none.
pub(crate) fn shorter_shots(path: &Path) -> Vec<(usize, PathBuf)> {
    let Some(r) = companion_of(path) else {
        return Vec::new();
    };
    std::iter::once(&r.paths)
        .chain(r.rungs.iter().map(|rung| &rung.paths))
        .enumerate()
        .flat_map(|(k, paths)| paths.iter().map(move |p| (k + 1, p.clone())))
        .collect()
}

/// The first of `paths` that takes the shorter exposure frame `i` takes: a fold
/// measures that exposure's shift there, once.
pub(crate) fn first_taker(paths: &[PathBuf], i: usize) -> usize {
    let key = |p: &Path| companion_of(p).map(|r| r.key.clone());
    match key(&paths[i]) {
        Some(own) => (0..i)
            .find(|&j| key(&paths[j]).as_ref() == Some(&own))
            .unwrap_or(i),
        None => i,
    }
}

/// Render the frames after this as their base exposure alone.
pub(crate) fn forget_companions() {
    table().lock().unwrap_or_else(|e| e.into_inner()).clear();
}

/// The fold's planes as (column, row, colour) in the quad.
pub(crate) fn sites(carry: bool) -> Vec<(usize, usize, usize)> {
    fold_sites(carry)
}
