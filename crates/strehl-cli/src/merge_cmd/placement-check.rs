//! `STREHL_PLACEMENT_CHECK` (default off; Q6 of the 2026-11-28 survey):
//! per-frame placement scored where the merge consumes it.
//!
//! # What it measures
//!
//! After the fold, every frame is gathered again exactly as the fold gathered
//! it ([`load_frame`]: the render's own warp map, its resampler, the
//! pixel-shift assembly and highlight companions included), and its green
//! luma is registered tile by tile against the merged result's green luma on
//! the same analysis grid. Only the tiles where that frame is the in-focus
//! one count (the frame of greatest band-passed energy at the tile, among all
//! frames), because that is where the merge takes it. Per frame it reports
//! the tiles used, the residual field's mean, rms and worst tile with its
//! location, and a similarity fit of the field (scale, rotation,
//! translation). It reads the merged planes and writes a JSON report beside
//! the output (`<stem>.placement.json`); it changes no pixel.
//!
//! **Gauge.** Reference = the merged result (band planes after the finish,
//! before restoration and the output transform). Units are plane px (two
//! sensor px a plane px); tile positions are full-plane px. A residual `d`
//! means the content at `x` in the merged result sits at `x + d` in the
//! gathered frame.
//!
//! **Known bias (self-inclusion).** Where a frame is the in-focus one the
//! merge took much of the tile's fine detail from that same frame, so a real
//! misplacement of that frame is partly in the reference too and reads short.
//! The instrument's response to a real misplacement is therefore below one
//! and must be measured (a placement edited in the map the render itself
//! uses), not assumed; a plant in the instrument's gather alone measures the
//! estimator, not this response. MEASURED on a synthetic focus stack through
//! the real render (`placement_check_through_the_render`): 0.01 to 0.21 on
//! the in-focus tiles, rising with the depth of field. The report also
//! scores each frame's near-focus tiles (a candidate there, not the
//! sharpest), where the response was 0.70 to 0.97 on the same fixture
//! where no misplaced frame held the reference; but there the reference is
//! the frames the merge took instead, so the reading is the frame's
//! placement less theirs: beside a frame misplaced by (3, 1) px, one
//! misplaced by (0.3, -0.2) px read (-0.40, -0.38) px, a response of -0.33. Neither is an absolute per-frame
//! placement; a reference without the frame (a half-stack or leave-one-out
//! merge) is the open step.
//!
//! # Estimator
//!
//! Both images are band-passed (difference of Gaussians, sigma
//! [`SIGMA_FINE`] and [`SIGMA_COARSE`] plane px). Per [`TILE`] px tile: an
//! integer zero-mean normalised cross-correlation search over
//! +-[`SEARCH`] px, then Gauss-Newton (Lucas-Kanade) refinement of
//! translation with a gain and an offset, the frame sampled by a Catmull-Rom
//! cubic. Acceptance: converged, final correlation at least [`MIN_ZNCC`],
//! structure tensor not degenerate ([`MIN_ISOTROPY`]), nominal standard error
//! at most [`MAX_SE`] px. The nominal standard error assumes independent
//! residuals; the band-pass correlates neighbours, so it understates.
//!
//! # Modes and controls
//!
//! - `on`: the frame against the merged result.
//! - `self`: the null. The frame gathered through the render's map against
//!   the same frame gathered through the instrument's map; with no plant the
//!   two are one image and the residual must be zero.
//! - `STREHL_PLACEMENT_CHECK_PLANT=k:dx:dy[,k:dx:dy...]`: the instrument
//!   gathers frame `k` with its content moved by `(dx, dy)` plane px (the
//!   placement composed with a translation); the render is untouched. Under
//!   `self` the frame must read `(dx, dy)`; under `on` the plant adds to
//!   whatever the frame already reads.
//! - `STREHL_PLACEMENT_CHECK_GLINTS=exclude` (default `keep`): a tile is not
//!   registered when the merged result or the gathered frame reaches
//!   [`GLINT_LEVEL`] of the pin anywhere within [`GLINT_MARGIN`] px of it. A
//!   glint is the lamp's image: it moves through focus on its own and, once
//!   fused (GH1), carries 8 to 40 times the body's contrast into a tile's
//!   fit. Clipped and fused glints both reach the level, so the excluded
//!   tiles are the same whether or not highlight fusion ran there.
use super::*;
use strehl_core::align::{Cx, Similarity};

pub(super) const ENV: &str = "STREHL_PLACEMENT_CHECK";
pub(super) const PLANT_ENV: &str = "STREHL_PLACEMENT_CHECK_PLANT";
pub(super) const GLINT_ENV: &str = "STREHL_PLACEMENT_CHECK_GLINTS";
/// Near clipping: this fraction of the pin (white less black).
const GLINT_LEVEL: f32 = 0.75;
/// Reach of the band-pass (three coarse sigmas), plane px.
const GLINT_MARGIN: usize = 9;

fn exclude_glints() -> Result<bool> {
    match std::env::var(GLINT_ENV).ok().as_deref().map(str::trim) {
        None | Some("") | Some("keep") => Ok(false),
        Some("exclude") => Ok(true),
        Some(other) => anyhow::bail!("{GLINT_ENV}={other:?} is not keep or exclude"),
    }
}

/// Per tile: does `luma` reach `level` within `GLINT_MARGIN` of it?
fn glint_tiles(
    luma: &[f32],
    w: usize,
    h: usize,
    origins: &[(usize, usize)],
    level: f32,
) -> Vec<bool> {
    origins
        .par_iter()
        .map(|&(x0, y0)| {
            let (xa, ya) = (
                x0.saturating_sub(GLINT_MARGIN),
                y0.saturating_sub(GLINT_MARGIN),
            );
            let xb = (x0 + TILE + GLINT_MARGIN).min(w);
            let yb = (y0 + TILE + GLINT_MARGIN).min(h);
            (ya..yb).any(|y| luma[y * w + xa..y * w + xb].iter().any(|v| *v >= level))
        })
        .collect()
}

/// Tile side, plane px.
const TILE: usize = 64;
/// Integer search radius, plane px.
const SEARCH: i32 = 8;
/// Band-pass: difference of Gaussians of these sigmas, plane px.
const SIGMA_FINE: f32 = 1.0;
const SIGMA_COARSE: f32 = 3.0;
/// There is no structure gate on energy: a first one (four times the 10th
/// percentile of tile energies) rejected every tile of a scene with no flat
/// ground. Flat tiles fail [`MIN_ZNCC`] instead, since their noise is not
/// the reference's (the merge averages there).
///
/// A frame is registered at a tile only when its band energy there is at
/// least this fraction of the reference's: frames far from focus are skipped.
const CANDIDATE: f64 = 0.25;
const MIN_ZNCC: f64 = 0.6;
/// Smaller over larger eigenvalue of the tile's gradient tensor.
const MIN_ISOTROPY: f64 = 0.05;
const MAX_SE: f64 = 0.2;
const MAX_ITERATIONS: usize = 30;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(super) enum Mode {
    Off,
    On,
    SelfNull,
}

pub(super) fn mode() -> Result<Mode> {
    #[cfg(test)]
    if let Some((m, _)) = FORCE.with(|f| f.borrow().clone()) {
        return Ok(m);
    }
    parse_mode(std::env::var(ENV).ok().as_deref())
}

fn plants() -> Result<Vec<Plant>> {
    #[cfg(test)]
    if let Some((_, p)) = FORCE.with(|f| f.borrow().clone()) {
        return Ok(p);
    }
    parse_plants(std::env::var(PLANT_ENV).ok().as_deref())
}

// Tests drive the check through the real render on this thread without
// touching the process environment.
#[cfg(test)]
thread_local! {
    static FORCE: std::cell::RefCell<Option<(Mode, Vec<Plant>)>> =
        const { std::cell::RefCell::new(None) };
}

fn parse_mode(v: Option<&str>) -> Result<Mode> {
    match v.map(str::trim) {
        None | Some("") | Some("0") | Some("off") => Ok(Mode::Off),
        Some("1") | Some("on") => Ok(Mode::On),
        Some("self") => Ok(Mode::SelfNull),
        Some(other) => anyhow::bail!("{ENV}={other:?} is not off, on or self"),
    }
}

/// One planted content shift: frame, dx, dy (plane px).
type Plant = (usize, f64, f64);

fn parse_plants(v: Option<&str>) -> Result<Vec<Plant>> {
    let Some(v) = v.map(str::trim).filter(|v| !v.is_empty()) else {
        return Ok(Vec::new());
    };
    let mut out = Vec::new();
    for item in v.split([',', ';']).map(str::trim).filter(|s| !s.is_empty()) {
        let parts: Vec<&str> = item.split(':').map(str::trim).collect();
        ensure!(parts.len() == 3, "{PLANT_ENV}: {item:?} is not frame:dx:dy");
        let k: usize = parts[0]
            .parse()
            .with_context(|| format!("{PLANT_ENV}: frame {:?}", parts[0]))?;
        let dx: f64 = parts[1]
            .parse()
            .with_context(|| format!("{PLANT_ENV}: dx {:?}", parts[1]))?;
        let dy: f64 = parts[2]
            .parse()
            .with_context(|| format!("{PLANT_ENV}: dy {:?}", parts[2]))?;
        ensure!(
            dx.is_finite() && dy.is_finite(),
            "{PLANT_ENV}: {item:?} is not finite"
        );
        ensure!(
            !out.iter().any(|(j, _, _)| *j == k),
            "{PLANT_ENV}: frame {k} planted twice"
        );
        out.push((k, dx, dy));
    }
    Ok(out)
}

/// `t` with the gathered content moved by `(dx, dy)`: the pull reads
/// `t(z - d)`, so `b' = b - a d`.
fn planted(t: Similarity, dx: f64, dy: f64) -> Similarity {
    Similarity {
        a: t.a,
        b: Cx::new(
            t.b.re - (t.a.re * dx - t.a.im * dy),
            t.b.im - (t.a.re * dy + t.a.im * dx),
        ),
    }
}

fn planted_map(map: &WarpMap, plants: &[Plant]) -> Result<WarpMap> {
    let mut warps = map.warps().to_vec();
    for &(k, dx, dy) in plants {
        let w = warps
            .get_mut(k)
            .with_context(|| format!("{PLANT_ENV}: no frame {k} ({} frames)", map.len()))?;
        match w {
            FrameWarp::Placed(t) => *t = planted(*t, dx, dy),
            FrameWarp::Refused(_) => anyhow::bail!("{PLANT_ENV}: frame {k} was refused"),
        }
    }
    let mut out = WarpMap::new(
        map.provenance().clone(),
        map.geometry(),
        map.resampler(),
        warps,
    );
    out.set_resampler(map.resampler());
    Ok(out)
}

// ---- image operators -------------------------------------------------------

fn gaussian_kernel(sigma: f32) -> Vec<f32> {
    let r = (3.0 * sigma).ceil() as i32;
    let mut k: Vec<f32> = (-r..=r)
        .map(|i| (-(i * i) as f32 / (2.0 * sigma * sigma)).exp())
        .collect();
    let s: f32 = k.iter().sum();
    k.iter_mut().for_each(|v| *v /= s);
    k
}

fn reflect(i: isize, n: usize) -> usize {
    let n = n as isize;
    let mut i = i;
    if i < 0 {
        i = -i - 1;
    }
    if i >= n {
        i = 2 * n - i - 1;
    }
    i.clamp(0, n - 1) as usize
}

/// Separable Gaussian blur, reflected at the borders.
fn blur(src: &[f32], w: usize, h: usize, sigma: f32) -> Vec<f32> {
    let k = gaussian_kernel(sigma);
    let r = (k.len() / 2) as isize;
    let mut rows = vec![0.0f32; w * h];
    rows.par_chunks_mut(w).enumerate().for_each(|(y, out)| {
        let line = &src[y * w..(y + 1) * w];
        for (x, o) in out.iter_mut().enumerate() {
            let mut s = 0.0f32;
            for (j, kv) in k.iter().enumerate() {
                s += kv * line[reflect(x as isize + j as isize - r, w)];
            }
            *o = s;
        }
    });
    let mut out = vec![0.0f32; w * h];
    out.par_chunks_mut(w).enumerate().for_each(|(y, o)| {
        for (j, kv) in k.iter().enumerate() {
            let yy = reflect(y as isize + j as isize - r, h);
            let line = &rows[yy * w..(yy + 1) * w];
            for (v, s) in o.iter_mut().zip(line) {
                *v += kv * s;
            }
        }
    });
    out
}

/// Difference of Gaussians: fine minus coarse.
pub(super) fn band_pass(luma: &[f32], w: usize, h: usize) -> Vec<f32> {
    let fine = blur(luma, w, h, SIGMA_FINE);
    let coarse = blur(luma, w, h, SIGMA_COARSE);
    fine.iter().zip(&coarse).map(|(f, c)| f - c).collect()
}

/// Catmull-Rom weights for fractional offset `t` in [0, 1).
fn cubic_weights(t: f64) -> [f64; 4] {
    let t2 = t * t;
    let t3 = t2 * t;
    [
        0.5 * (-t3 + 2.0 * t2 - t),
        0.5 * (3.0 * t3 - 5.0 * t2 + 2.0),
        0.5 * (-3.0 * t3 + 4.0 * t2 + t),
        0.5 * (t3 - t2),
    ]
}

/// Samples `img` on the grid `(x0 + i + dx, y0 + j + dy)` for
/// `i, j in 0..n`. The caller keeps every tap inside the image.
fn sample_patch(
    img: &[f32],
    w: usize,
    x0: isize,
    y0: isize,
    n: usize,
    dx: f64,
    dy: f64,
) -> Vec<f64> {
    let fx = dx.floor();
    let fy = dy.floor();
    let wx = cubic_weights(dx - fx);
    let wy = cubic_weights(dy - fy);
    let (ox, oy) = (fx as isize, fy as isize);
    let mut out = vec![0.0f64; n * n];
    for j in 0..n {
        let yb = y0 + j as isize + oy - 1;
        for i in 0..n {
            let xb = x0 + i as isize + ox - 1;
            let mut s = 0.0;
            for (b, wyb) in wy.iter().enumerate() {
                let row = ((yb + b as isize) as usize) * w;
                let mut r = 0.0;
                for (a, wxa) in wx.iter().enumerate() {
                    r += wxa * f64::from(img[row + (xb + a as isize) as usize]);
                }
                s += wyb * r;
            }
            out[j * n + i] = s;
        }
    }
    out
}

/// One tile's registration of `test` against `reference`.
#[derive(Clone, Copy, Debug, PartialEq)]
pub(super) struct TileFit {
    pub dx: f64,
    pub dy: f64,
    pub zncc: f64,
    pub se_x: f64,
    pub se_y: f64,
    pub isotropy: f64,
    pub converged: bool,
}

impl TileFit {
    fn accepted(&self) -> bool {
        self.converged
            && self.zncc >= MIN_ZNCC
            && self.isotropy >= MIN_ISOTROPY
            && self.se_x.max(self.se_y) <= MAX_SE
            && self.dx.abs() <= f64::from(SEARCH)
            && self.dy.abs() <= f64::from(SEARCH)
    }
}

fn zncc(a: &[f64], b: &[f64]) -> f64 {
    let n = a.len() as f64;
    let ma = a.iter().sum::<f64>() / n;
    let mb = b.iter().sum::<f64>() / n;
    let (mut sab, mut saa, mut sbb) = (0.0, 0.0, 0.0);
    for (x, y) in a.iter().zip(b) {
        let (x, y) = (x - ma, y - mb);
        sab += x * y;
        saa += x * x;
        sbb += y * y;
    }
    if saa <= 0.0 || sbb <= 0.0 {
        return 0.0;
    }
    sab / (saa * sbb).sqrt()
}

/// Solves the 4x4 system `m x = v` by Gaussian elimination with partial
/// pivoting; `None` when singular.
fn solve4(mut m: [[f64; 4]; 4], mut v: [f64; 4]) -> Option<[f64; 4]> {
    for c in 0..4 {
        let p = (c..4).max_by(|&a, &b| m[a][c].abs().total_cmp(&m[b][c].abs()))?;
        if m[p][c].abs() < 1e-300 {
            return None;
        }
        m.swap(c, p);
        v.swap(c, p);
        for r in c + 1..4 {
            let f = m[r][c] / m[c][c];
            let pivot = m[c];
            for (dst, src) in m[r][c..].iter_mut().zip(&pivot[c..]) {
                *dst -= f * src;
            }
            v[r] -= f * v[c];
        }
    }
    let mut x = [0.0; 4];
    for c in (0..4).rev() {
        let mut s = v[c];
        for k in c + 1..4 {
            s -= m[c][k] * x[k];
        }
        x[c] = s / m[c][c];
    }
    Some(x)
}

fn invert4_diag(m: [[f64; 4]; 4]) -> Option<[f64; 2]> {
    let a = solve4(m, [1.0, 0.0, 0.0, 0.0])?;
    let b = solve4(m, [0.0, 1.0, 0.0, 0.0])?;
    Some([a[0], b[1]])
}

/// Registers the `TILE` square at `(x0, y0)` of `reference` against `test`
/// (both band-passed, `w` wide, `h` high): `reference(x) ~ g test(x + d) + c`.
/// The tile must lie at least `SEARCH + 4` px inside the image.
pub(super) fn register_tile(
    reference: &[f32],
    test: &[f32],
    w: usize,
    h: usize,
    x0: usize,
    y0: usize,
) -> Option<TileFit> {
    let n = TILE;
    let margin = SEARCH as usize + 4;
    if x0 < margin || y0 < margin || x0 + n + margin > w || y0 + n + margin > h {
        return None;
    }
    let r: Vec<f64> = (0..n * n)
        .map(|i| f64::from(reference[(y0 + i / n) * w + x0 + i % n]))
        .collect();
    // Integer search.
    let mut best = (f64::NEG_INFINITY, 0i32, 0i32);
    let mut t = vec![0.0f64; n * n];
    for oy in -SEARCH..=SEARCH {
        for ox in -SEARCH..=SEARCH {
            for j in 0..n {
                let row = (y0 as isize + j as isize + oy as isize) as usize * w;
                let xs = (x0 as isize + ox as isize) as usize;
                for i in 0..n {
                    t[j * n + i] = f64::from(test[row + xs + i]);
                }
            }
            let c = zncc(&r, &t);
            if c > best.0 {
                best = (c, ox, oy);
            }
        }
    }
    let (mut dx, mut dy) = (f64::from(best.1), f64::from(best.2));
    let (x0i, y0i) = (x0 as isize, y0 as isize);
    let mut converged = false;
    let mut normal = [[0.0f64; 4]; 4];
    let mut rss = 0.0;
    let mut g = 1.0f64;
    let mut c = 0.0f64;
    // A first gain and offset from the integer peak.
    {
        let p = sample_patch(test, w, x0i, y0i, n, dx, dy);
        let mp = p.iter().sum::<f64>() / (n * n) as f64;
        let mr = r.iter().sum::<f64>() / (n * n) as f64;
        let (mut spr, mut spp) = (0.0, 0.0);
        for (a, b) in p.iter().zip(&r) {
            spr += (a - mp) * (b - mr);
            spp += (a - mp) * (a - mp);
        }
        if spp > 0.0 {
            g = spr / spp;
            c = mr - g * mp;
        }
    }
    // Outside the search window, or not finite (a NaN fails every `>`), the
    // patch's taps leave the image: refuse the tile. N3 (2026-11-29) met a
    // final step that left it, and the last resample below then indexed out
    // of bounds on stack-1795947971615-23060.
    let outside = |dx: f64, dy: f64| {
        !(dx.abs() <= f64::from(SEARCH) + 1.0 && dy.abs() <= f64::from(SEARCH) + 1.0)
    };
    for _ in 0..MAX_ITERATIONS {
        if outside(dx, dy) {
            return None;
        }
        // Patch with a one-pixel border for central differences.
        let m = n + 2;
        let p = sample_patch(test, w, x0i - 1, y0i - 1, m, dx, dy);
        normal = [[0.0; 4]; 4];
        let mut v = [0.0f64; 4];
        rss = 0.0;
        for j in 0..n {
            for i in 0..n {
                let q = (j + 1) * m + i + 1;
                let pv = p[q];
                let gx = 0.5 * (p[q + 1] - p[q - 1]);
                let gy = 0.5 * (p[q + m] - p[q - m]);
                let res = r[j * n + i] - (g * pv + c);
                rss += res * res;
                let jac = [g * gx, g * gy, pv, 1.0];
                for a in 0..4 {
                    v[a] += jac[a] * res;
                    for b in 0..4 {
                        normal[a][b] += jac[a] * jac[b];
                    }
                }
            }
        }
        let step = solve4(normal, v)?;
        dx += step[0];
        dy += step[1];
        g += step[2];
        c += step[3];
        if step[0].hypot(step[1]) < 1e-4 {
            converged = true;
            break;
        }
    }
    // Final correlation and the nominal standard error at the solution.
    if outside(dx, dy) {
        return None;
    }
    let p = sample_patch(test, w, x0i, y0i, n, dx, dy);
    let corr = zncc(&r, &p);
    let dof = (n * n) as f64 - 4.0;
    let sigma2 = rss / dof;
    let diag = invert4_diag(normal)?;
    let (sxx, syy, sxy) = (normal[0][0], normal[1][1], normal[0][1]);
    let tr = sxx + syy;
    let det = sxx * syy - sxy * sxy;
    let disc = (0.25 * tr * tr - det).max(0.0).sqrt();
    let (l1, l2) = (0.5 * tr + disc, 0.5 * tr - disc);
    Some(TileFit {
        dx,
        dy,
        zncc: corr,
        se_x: (sigma2 * diag[0]).max(0.0).sqrt(),
        se_y: (sigma2 * diag[1]).max(0.0).sqrt(),
        isotropy: if l1 > 0.0 { l2 / l1 } else { 0.0 },
        converged,
    })
}

// ---- tiles and selection ---------------------------------------------------

/// The tile origins of the analysis grid, row-major, inside the margin.
fn tile_origins(w: usize, h: usize) -> Vec<(usize, usize)> {
    let margin = SEARCH as usize + 4;
    let mut out = Vec::new();
    let mut y = margin;
    while y + TILE + margin <= h {
        let mut x = margin;
        while x + TILE + margin <= w {
            out.push((x, y));
            x += TILE;
        }
        y += TILE;
    }
    out
}

fn tile_energy(img: &[f32], w: usize, x0: usize, y0: usize) -> f64 {
    let mut s = 0.0f64;
    for j in 0..TILE {
        let row = &img[(y0 + j) * w + x0..(y0 + j) * w + x0 + TILE];
        s += row
            .iter()
            .map(|v| f64::from(*v) * f64::from(*v))
            .sum::<f64>();
    }
    s / (TILE * TILE) as f64
}

/// One frame's registration at one tile.
#[derive(Clone, Copy, Debug)]
struct Record {
    frame: usize,
    tile: usize,
    fit: TileFit,
}

/// Per-frame summary of its in-focus tiles. `tiles` are (x, y, dx, dy) with
/// `x, y` the tile centre relative to the plane centre, plane px.
#[derive(Clone, Debug, Default, PartialEq)]
pub(super) struct FrameScore {
    pub tiles: usize,
    pub mean: [f64; 2],
    pub rms: f64,
    pub rms_about_mean: f64,
    pub worst: Option<(f64, [f64; 2], [f64; 2])>,
    /// Least-squares `d = alpha z + beta` over the tiles (needs three):
    /// scale (ppm), rotation (mrad), translation (px).
    pub similarity: Option<[f64; 4]>,
}

/// Summarises one frame's field of residuals at tile centres (plane px,
/// relative to the plane centre).
pub(super) fn score(tiles: &[([f64; 2], [f64; 2])]) -> FrameScore {
    let n = tiles.len();
    if n == 0 {
        return FrameScore::default();
    }
    let nf = n as f64;
    let mean = [
        tiles.iter().map(|t| t.1[0]).sum::<f64>() / nf,
        tiles.iter().map(|t| t.1[1]).sum::<f64>() / nf,
    ];
    let rms = (tiles
        .iter()
        .map(|t| t.1[0] * t.1[0] + t.1[1] * t.1[1])
        .sum::<f64>()
        / nf)
        .sqrt();
    let rms_about_mean = (tiles
        .iter()
        .map(|t| (t.1[0] - mean[0]).powi(2) + (t.1[1] - mean[1]).powi(2))
        .sum::<f64>()
        / nf)
        .sqrt();
    let worst = tiles
        .iter()
        .map(|t| (t.1[0].hypot(t.1[1]), t.0, t.1))
        .max_by(|a, b| a.0.total_cmp(&b.0));
    // d = alpha z + beta, alpha and beta complex: normal equations in
    // (alpha, beta) with sums of |z|^2, z, 1.
    let similarity = (n >= 3).then(|| {
        let (mut szz, mut sz_re, mut sz_im) = (0.0, 0.0, 0.0);
        let (mut sdz_re, mut sdz_im, mut sd_re, mut sd_im) = (0.0, 0.0, 0.0, 0.0);
        for (z, d) in tiles {
            szz += z[0] * z[0] + z[1] * z[1];
            sz_re += z[0];
            sz_im += z[1];
            // conj(z) d
            sdz_re += z[0] * d[0] + z[1] * d[1];
            sdz_im += z[0] * d[1] - z[1] * d[0];
            sd_re += d[0];
            sd_im += d[1];
        }
        // [szz, conj(sz); sz, n] [alpha; beta] = [sum conj(z) d; sum d]
        // Eliminate beta: beta = (sd - alpha sz) / n.
        let denom = szz - (sz_re * sz_re + sz_im * sz_im) / nf;
        if denom.abs() < 1e-9 {
            return [f64::NAN; 4];
        }
        // conj(sz) * sd
        let c_re = sz_re * sd_re + sz_im * sd_im;
        let c_im = sz_re * sd_im - sz_im * sd_re;
        let a_re = (sdz_re - c_re / nf) / denom;
        let a_im = (sdz_im - c_im / nf) / denom;
        let b_re = (sd_re - (a_re * sz_re - a_im * sz_im)) / nf;
        let b_im = (sd_im - (a_re * sz_im + a_im * sz_re)) / nf;
        [a_re * 1e6, a_im * 1e3, b_re, b_im]
    });
    FrameScore {
        tiles: n,
        mean,
        rms,
        rms_about_mean,
        worst,
        similarity: similarity.filter(|s| s.iter().all(|v| v.is_finite())),
    }
}

fn percentile(v: &mut [f64], q: f64) -> f64 {
    if v.is_empty() {
        return f64::NAN;
    }
    v.sort_by(f64::total_cmp);
    let i = ((v.len() - 1) as f64 * q).round() as usize;
    v[i]
}

/// Frames per worker of the check: like the confidence pass, chosen by
/// memory and cores. A worker holds its planes and three to five analysis
/// images, warp scratch on the full plane, and up to four decoded frames.
fn chunk(frames: usize, domain: PyramidDomain, frame_bytes: usize) -> usize {
    let px = domain.analysis().pixels();
    let full = domain.full.pixels();
    let per_worker = 4 * (BAND_PLANES + 6) * px + 9 * full + 4 * frame_bytes;
    let cores = std::thread::available_parallelism().map_or(1, |n| n.get());
    let workers = (MEMORY_BUDGET_BYTES / per_worker.max(1))
        .clamp(1, cores)
        .min(frames.max(1));
    frames.div_ceil(workers).max(1)
}

/// Inputs of the check, as the render holds them after the finish.
pub(super) struct Inputs<'a> {
    pub paths: &'a [PathBuf],
    pub domain: PyramidDomain,
    pub levels: Levels,
    pub warps: Option<&'a WarpMap>,
    pub defect: Option<(&'a crate::stack::DefectPlan, &'a crate::stack::DefectTally)>,
    pub frame_bytes: usize,
    /// The merged band planes (R, G1, G2, B) on the analysis grid.
    pub planes: &'a [Vec<f32>],
    pub out: &'a Path,
}

/// Runs the check when [`ENV`] asks for it (never for a lateral-colour
/// preview) and writes `<stem>.placement.json` beside `out`.
pub(super) fn run_if_requested(source: &impl PyramidFrameSource, inp: Inputs<'_>) -> Result<()> {
    let m = mode()?;
    let plants = plants()?;
    let glints = exclude_glints()?;
    if m == Mode::Off {
        ensure!(plants.is_empty(), "{PLANT_ENV} is set but {ENV} is off");
        ensure!(!glints, "{GLINT_ENV} is set but {ENV} is off");
        return Ok(());
    }
    let glint_level = GLINT_LEVEL * (inp.levels.white - inp.levels.black);
    if ca_refine::preview_active() {
        return Ok(());
    }
    let started = Instant::now();
    let g = inp.domain.analysis();
    let (w, h) = (g.width, g.height);
    ensure!(
        inp.planes.len() >= 3 && inp.planes[1].len() == g.pixels(),
        "{ENV}: the merged planes are not on the analysis grid"
    );
    let check_map = match (inp.warps, plants.is_empty()) {
        (_, true) => None,
        (Some(map), false) => Some(planted_map(map, &plants)?),
        (None, false) => anyhow::bail!("{PLANT_ENV} needs an aligned render"),
    };
    let test_warps = check_map.as_ref().or(inp.warps);
    let merged_luma: Vec<f32> = inp.planes[1]
        .iter()
        .zip(&inp.planes[2])
        .map(|(a, b)| 0.5 * (a + b))
        .collect();
    let merged_bp = band_pass(&merged_luma, w, h);
    let origins = tile_origins(w, h);
    let merged_glint = if glints {
        glint_tiles(&merged_luma, w, h, &origins, glint_level)
    } else {
        vec![false; origins.len()]
    };
    drop(merged_luma);
    let merged_energy: Vec<f64> = origins
        .iter()
        .map(|&(x, y)| tile_energy(&merged_bp, w, x, y))
        .collect();
    let structured: Vec<bool> = merged_energy.iter().map(|e| *e > 0.0).collect();
    let glint_excluded = std::sync::atomic::AtomicUsize::new(0);
    let frames = inp.paths.len();
    let indexed: Vec<usize> = (0..frames).collect();
    let per = chunk(frames, inp.domain, inp.frame_bytes);
    type Part = (Vec<(usize, Vec<f64>)>, Vec<Record>, Vec<usize>);
    let parts: Vec<Result<Part>> = indexed
        .par_chunks(per)
        .map(|chunk| -> Result<Part> {
            let px = g.pixels();
            let mut scratch = WarpScratch::new(inp.domain.full);
            let mut planes: Vec<Vec<f32>> = (0..BAND_PLANES).map(|_| vec![0.0; px]).collect();
            let mut luma = vec![0.0f32; px];
            let mut energies = Vec::new();
            let mut records = Vec::new();
            let mut refused = Vec::new();
            for &i in chunk {
                // The null's reference: this frame as the render gathered it.
                let own_bp = if m == Mode::SelfNull {
                    if !load_frame(
                        source,
                        i,
                        inp.domain,
                        inp.levels,
                        inp.warps,
                        inp.defect,
                        &mut scratch,
                        None,
                        &mut planes,
                        &mut luma,
                    )
                    .with_context(|| format!("{ENV}: gathering frame {i}"))?
                    {
                        refused.push(i);
                        continue;
                    }
                    Some(band_pass(&luma, w, h))
                } else {
                    None
                };
                if !load_frame(
                    source,
                    i,
                    inp.domain,
                    inp.levels,
                    test_warps,
                    inp.defect,
                    &mut scratch,
                    None,
                    &mut planes,
                    &mut luma,
                )
                .with_context(|| format!("{ENV}: gathering frame {i}"))?
                {
                    refused.push(i);
                    continue;
                }
                let bp = band_pass(&luma, w, h);
                let frame_glint = if glints {
                    glint_tiles(&luma, w, h, &origins, glint_level)
                } else {
                    vec![false; origins.len()]
                };
                let reference = own_bp.as_deref().unwrap_or(&merged_bp);
                let e: Vec<f64> = origins
                    .iter()
                    .map(|&(x, y)| tile_energy(&bp, w, x, y))
                    .collect();
                let fits: Vec<Option<Record>> = origins
                    .par_iter()
                    .enumerate()
                    .map(|(t, &(x, y))| {
                        if !structured[t] || e[t] < CANDIDATE * merged_energy[t] {
                            return None;
                        }
                        if merged_glint[t] || frame_glint[t] {
                            glint_excluded.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
                            return None;
                        }
                        register_tile(reference, &bp, w, h, x, y).map(|fit| Record {
                            frame: i,
                            tile: t,
                            fit,
                        })
                    })
                    .collect();
                records.extend(fits.into_iter().flatten());
                energies.push((i, e));
            }
            Ok((energies, records, refused))
        })
        .collect();
    let mut energy = vec![Vec::new(); frames];
    let mut records = Vec::new();
    let mut refused = Vec::new();
    for p in parts {
        let (e, r, f) = p?;
        for (i, v) in e {
            energy[i] = v;
        }
        records.extend(r);
        refused.extend(f);
    }
    refused.sort_unstable();
    // The in-focus frame of each tile: greatest band energy among the
    // gathered frames.
    let in_focus: Vec<Option<usize>> = (0..origins.len())
        .map(|t| {
            (0..frames)
                .filter(|&k| !energy[k].is_empty())
                .max_by(|&a, &b| energy[a][t].total_cmp(&energy[b][t]))
                .filter(|_| structured[t])
        })
        .collect();
    let (cx, cy) = (
        inp.domain.full.width as f64 / 2.0,
        inp.domain.full.height as f64 / 2.0,
    );
    let centre_of = |t: usize| -> [f64; 2] {
        let (x, y) = origins[t];
        [
            (inp.domain.rect.x + x) as f64 + TILE as f64 / 2.0,
            (inp.domain.rect.y + y) as f64 + TILE as f64 / 2.0,
        ]
    };
    // In focus: the frame is the tile's sharpest. Near focus: the frame was a
    // candidate there (band energy at least CANDIDATE of the merged tile's)
    // but another frame was sharper, so the merge took less of it.
    let mut per_frame: Vec<Vec<([f64; 2], [f64; 2])>> = vec![Vec::new(); frames];
    let mut per_frame_near: Vec<Vec<([f64; 2], [f64; 2])>> = vec![Vec::new(); frames];
    let mut used = Vec::new();
    let mut near = Vec::new();
    let mut rejected = 0usize;
    for r in &records {
        let focus = in_focus[r.tile] == Some(r.frame);
        if !r.fit.accepted() {
            rejected += usize::from(focus);
            continue;
        }
        let c = centre_of(r.tile);
        let entry = ([c[0] - cx, c[1] - cy], [r.fit.dx, r.fit.dy]);
        if focus {
            per_frame[r.frame].push(entry);
            used.push(*r);
        } else {
            per_frame_near[r.frame].push(entry);
            near.push(*r);
        }
    }
    let in_focus_tiles = in_focus.iter().filter(|f| f.is_some()).count();
    let scores: Vec<FrameScore> = per_frame.iter().map(|t| score(t)).collect();
    let scores_near: Vec<FrameScore> = per_frame_near.iter().map(|t| score(t)).collect();
    let overall_near = score(&per_frame_near.iter().flatten().copied().collect::<Vec<_>>());
    let all: Vec<([f64; 2], [f64; 2])> = per_frame.iter().flatten().copied().collect();
    let overall = score(&all);
    let mut mags: Vec<f64> = all.iter().map(|t| t.1[0].hypot(t.1[1])).collect();
    let p50 = percentile(&mut mags, 0.5);
    let p95 = percentile(&mut mags, 0.95);
    let scored: Vec<usize> = (0..frames).filter(|&k| scores[k].tiles > 0).collect();
    let mut frame_rms: Vec<f64> = scored.iter().map(|&k| scores[k].rms).collect();
    let median_frame_rms = percentile(&mut frame_rms, 0.5);
    let worst_frame = scored
        .iter()
        .copied()
        .max_by(|&a, &b| scores[a].rms.total_cmp(&scores[b].rms));
    let mut ses: Vec<f64> = used.iter().map(|r| r.fit.se_x.max(r.fit.se_y)).collect();
    let median_se = percentile(&mut ses, 0.5);

    let name = |k: usize| {
        inp.paths[k]
            .file_name()
            .map_or_else(String::new, |n| n.to_string_lossy().into_owned())
    };
    let worst_json = |s: &FrameScore| {
        s.worst.map(|(m, z, d)| {
            serde_json::json!({
                "px": m,
                "tile_centre_full_plane_px": [z[0] + cx, z[1] + cy],
                "dx": d[0], "dy": d[1],
            })
        })
    };
    let frames_json: Vec<serde_json::Value> = (0..frames)
        .map(|k| {
            let s = &scores[k];
            let n = &scores_near[k];
            let plant = plants.iter().find(|p| p.0 == k).map(|p| [p.1, p.2]);
            serde_json::json!({
                "near_focus": {
                    "tiles": n.tiles,
                    "mean_px": n.mean,
                    "rms_px": n.rms,
                    "rms_about_mean_px": n.rms_about_mean,
                    "similarity": n.similarity.map(|v| serde_json::json!({
                        "scale_ppm": v[0], "rotation_mrad": v[1], "tx_px": v[2], "ty_px": v[3],
                    })),
                },
                "index": k,
                "file": name(k),
                "gathered": !energy[k].is_empty(),
                "planted": plant,
                "tiles": s.tiles,
                "mean_px": s.mean,
                "rms_px": s.rms,
                "rms_about_mean_px": s.rms_about_mean,
                "worst": worst_json(s),
                "similarity": s.similarity.map(|v| serde_json::json!({
                    "scale_ppm": v[0], "rotation_mrad": v[1], "tx_px": v[2], "ty_px": v[3],
                })),
            })
        })
        .collect();
    let tiles_json: Vec<serde_json::Value> = used
        .iter()
        .map(|r| (r, true))
        .chain(near.iter().map(|r| (r, false)))
        .map(|(r, focus)| {
            let c = centre_of(r.tile);
            serde_json::json!([
                r.frame, focus, c[0], c[1], r.fit.dx, r.fit.dy, r.fit.se_x, r.fit.se_y, r.fit.zncc
            ])
        })
        .collect();
    let provenance = inp.warps.map(|m| {
        let p = m.provenance();
        serde_json::json!({
            "reference_frame": p.reference,
            "strategy": p.strategy,
            "heldout_corner_px": p.heldout_px,
            "cycle_floor_px": p.cycle_floor_px,
            "resampler": format!("{:?}", m.resampler()),
            "placed": m.placed_count(),
            "refused": m.refused_count(),
        })
    });
    let report = serde_json::json!({
        "schema": "strehl-placement-check-v1",
        "mode": match m { Mode::On => "on", Mode::SelfNull => "self", Mode::Off => "off" },
        "gauge": match m {
            Mode::SelfNull => "reference = this frame gathered through the render's own map (the null)",
            _ => "reference = the merged result's green luma (band planes after the finish, before restoration and the output transform)",
        },
        "sign": "d: the content at x in the reference sits at x + d in the gathered frame",
        "units": "plane px (2 sensor px); tile centres in full-plane px",
        "self_inclusion": "where a frame is in focus the merge took detail from it, so a real misplacement reads short (synthetic fixture through the render: response 0.01-0.21 in focus); near focus the reference is the frames the merge took instead, so the reading is this frame's placement less theirs. Neither is an absolute per-frame placement.",
        "method": {
            "band_pass_sigma_px": [SIGMA_FINE, SIGMA_COARSE],
            "tile_px": TILE,
            "integer_search_px": SEARCH,
            "refinement": "Gauss-Newton on translation, gain and offset; Catmull-Rom sampling of the frame",
            "structure": "no energy gate; flat tiles fail the correlation",
            "candidate": format!("frame tile band energy >= {CANDIDATE} x the merged tile's"),
            "in_focus": "the frame of greatest band energy at the tile",
            "accept": {"min_zncc": MIN_ZNCC, "min_isotropy": MIN_ISOTROPY, "max_nominal_se_px": MAX_SE},
            "nominal_se": "independent residuals assumed; the band-pass correlates neighbours, so it understates",
        },
        "plants": plants.iter().map(|p| serde_json::json!({"frame": p.0, "dx": p.1, "dy": p.2})).collect::<Vec<_>>(),
        "alignment": provenance,
        "analysis_origin_full_plane_px": [inp.domain.rect.x, inp.domain.rect.y],
        "analysis_size_plane_px": [w, h],
        "tiles": {
            "grid": origins.len(),
            "with_energy": structured.iter().filter(|s| **s).count(),
            "in_focus": in_focus_tiles,
            "used": used.len(),
            "rejected_in_focus": rejected,
            "near_focus_used": near.len(),
            "glints": if glints { "exclude" } else { "keep" },
            "glint_level_dn": if glints { Some(glint_level) } else { None },
            "glint_tiles_merged": merged_glint.iter().filter(|g| **g).count(),
            "glint_frame_tiles_excluded": glint_excluded.load(std::sync::atomic::Ordering::Relaxed),
        },
        "summary": {
            "frames": frames,
            "frames_scored": scored.len(),
            "refused": refused,
            "tile_rms_px": overall.rms,
            "tile_median_px": p50,
            "tile_p95_px": p95,
            "median_frame_rms_px": median_frame_rms,
            "worst_frame": worst_frame.map(|k| serde_json::json!({
                "index": k, "file": name(k), "rms_px": scores[k].rms, "tiles": scores[k].tiles,
            })),
            "worst_tile": worst_json(&overall),
            "median_nominal_se_px": median_se,
            "near_focus_tile_rms_px": overall_near.rms,
            "near_focus_frames_scored": scores_near.iter().filter(|s| s.tiles > 0).count(),
            "seconds": started.elapsed().as_secs_f64(),
        },
        "frames_detail": frames_json,
        "tile_records": {
            "columns": ["frame", "in_focus", "x", "y", "dx", "dy", "se_x", "se_y", "zncc"],
            "rows": tiles_json,
        },
    });
    let stem = inp.out.with_extension("");
    let json = PathBuf::from(format!("{}.placement.json", stem.display()));
    std::fs::write(&json, serde_json::to_vec_pretty(&report)?)
        .with_context(|| format!("{ENV}: writing {}", json.display()))?;
    eprintln!(
        "placement check : {} of {frames} frames scored on {} in-focus tiles; residual against {} \
         rms {:.3} plane px (median {:.3}, p95 {:.3}; median frame rms {:.3}){}{}; nominal se {:.3} px \
         ({ENV}={}, {:.1} s) -> {}",
        scored.len(),
        used.len(),
        if m == Mode::SelfNull {
            "the frame itself (null)"
        } else {
            "the merged result"
        },
        overall.rms,
        p50,
        p95,
        median_frame_rms,
        worst_frame
            .map(|k| format!(
                "; worst frame {k} rms {:.3} over {} tiles",
                scores[k].rms, scores[k].tiles
            ))
            .unwrap_or_default(),
        overall
            .worst
            .map(|(m, z, _)| format!(
                "; worst tile {m:.3} px at ({:.0}, {:.0})",
                z[0] + cx,
                z[1] + cy
            ))
            .unwrap_or_default(),
        median_se,
        match m {
            Mode::On => "on",
            Mode::SelfNull => "self",
            Mode::Off => "off",
        },
        started.elapsed().as_secs_f64(),
        json.display()
    );
    eprintln!(
        "                  near focus (a candidate, not the sharpest): {} tiles, rms {:.3} plane px; \
         in focus the merge holds much of the frame itself, so a real misplacement reads short there",
        near.len(),
        overall_near.rms
    );
    if glints {
        eprintln!(
            "                  glints excluded ({GLINT_ENV}=exclude, {glint_level:.0} DN): {} of {} \
             merged tiles, {} frame tiles",
            merged_glint.iter().filter(|g| **g).count(),
            origins.len(),
            glint_excluded.load(std::sync::atomic::Ordering::Relaxed)
        );
    }
    for &(k, dx, dy) in &plants {
        let (s, n) = (&scores[k], &scores_near[k]);
        eprintln!(
            "                  plant frame {k} ({dx:+.3}, {dy:+.3}) px: reads mean ({:+.3}, {:+.3}) over {} \
             in-focus tiles, ({:+.3}, {:+.3}) over {} near-focus tiles",
            s.mean[0], s.mean[1], s.tiles, n.mean[0], n.mean[1], n.tiles
        );
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    /// A smooth random texture evaluated at `x - dx, y - dy`: a sum of
    /// sinusoids well below Nyquist, so a shift is exact, not resampled.
    fn texture(w: usize, h: usize, dx: f64, dy: f64, seed: u64) -> Vec<f32> {
        let mut s = seed;
        let mut rnd = || {
            s = s
                .wrapping_mul(6364136223846793005)
                .wrapping_add(1442695040888963407);
            ((s >> 11) as f64) / ((1u64 << 53) as f64)
        };
        let waves: Vec<(f64, f64, f64, f64)> = (0..60)
            .map(|_| {
                let f = 0.05 + 0.2 * rnd();
                let th = std::f64::consts::TAU * rnd();
                (
                    f * th.cos(),
                    f * th.sin(),
                    std::f64::consts::TAU * rnd(),
                    0.5 + rnd(),
                )
            })
            .collect();
        let mut out = vec![0.0f32; w * h];
        for y in 0..h {
            for x in 0..w {
                let (xx, yy) = (x as f64 - dx, y as f64 - dy);
                let v: f64 = waves
                    .iter()
                    .map(|(fx, fy, ph, a)| {
                        a * (std::f64::consts::TAU * (fx * xx + fy * yy) + ph).sin()
                    })
                    .sum();
                out[y * w + x] = (1000.0 + 50.0 * v) as f32;
            }
        }
        out
    }

    fn noise(v: &mut [f32], sigma: f32, seed: u64) {
        let mut s = seed;
        let mut rnd = || {
            s = s
                .wrapping_mul(6364136223846793005)
                .wrapping_add(1442695040888963407);
            ((s >> 11) as f32) / ((1u64 << 53) as f32)
        };
        for x in v.iter_mut() {
            // Irwin-Hall approximation of a unit normal.
            let n: f32 = (0..12).map(|_| rnd()).sum::<f32>() - 6.0;
            *x += sigma * n;
        }
    }

    fn mean_fit(reference: &[f32], test: &[f32], w: usize, h: usize) -> (f64, f64, usize) {
        let (rb, tb) = (band_pass(reference, w, h), band_pass(test, w, h));
        let fits: Vec<TileFit> = tile_origins(w, h)
            .into_iter()
            .filter_map(|(x, y)| register_tile(&rb, &tb, w, h, x, y))
            .filter(TileFit::accepted)
            .collect();
        let n = fits.len();
        (
            fits.iter().map(|f| f.dx).sum::<f64>() / n.max(1) as f64,
            fits.iter().map(|f| f.dy).sum::<f64>() / n.max(1) as f64,
            n,
        )
    }

    /// The null: a tile against itself reads exactly zero.
    #[test]
    fn placement_check_null_reads_zero() {
        let (w, h) = (256, 192);
        let a = texture(w, h, 0.0, 0.0, 7);
        let (dx, dy, n) = mean_fit(&a, &a, w, h);
        assert!(n >= 6, "{n} tiles");
        assert!(dx.abs() < 1e-9 && dy.abs() < 1e-9, "{dx} {dy}");
    }

    /// Planted sub-pixel and multi-pixel shifts are recovered, with noise.
    #[test]
    fn placement_check_recovers_planted_shifts() {
        let (w, h) = (256, 192);
        let a = texture(w, h, 0.0, 0.0, 11);
        for &(px, py) in &[(0.3, -0.2), (3.0, 2.0), (-5.25, 0.5)] {
            let mut b = texture(w, h, px, py, 11);
            let mut a2 = a.clone();
            noise(&mut a2, 1.0, 3);
            noise(&mut b, 1.0, 5);
            let (dx, dy, n) = mean_fit(&a2, &b, w, h);
            assert!(n >= 6, "{n} tiles for ({px}, {py})");
            assert!(
                (dx - px).abs() < 0.02 && (dy - py).abs() < 0.02,
                "planted ({px}, {py}) read ({dx}, {dy})"
            );
        }
    }

    /// The failing input: pure noise has no structure the gate accepts as a
    /// consistent registration; shifts beyond the search are not reported
    /// as small ones.
    #[test]
    fn placement_check_refuses_noise_and_out_of_range() {
        let (w, h) = (256, 192);
        let mut a = vec![1000.0f32; w * h];
        let mut b = a.clone();
        noise(&mut a, 5.0, 1);
        noise(&mut b, 5.0, 2);
        let (_, _, n) = mean_fit(&a, &b, w, h);
        assert_eq!(n, 0, "noise against independent noise accepted {n} tiles");
        let r = texture(w, h, 0.0, 0.0, 13);
        let t = texture(w, h, 14.0, 0.0, 13);
        let (rb, tb) = (band_pass(&r, w, h), band_pass(&t, w, h));
        for (x, y) in tile_origins(w, h) {
            if let Some(f) = register_tile(&rb, &tb, w, h, x, y).filter(TileFit::accepted) {
                assert!(
                    (f.dx - 14.0).abs() > 1.0,
                    "a 14 px shift beyond the search read as {}",
                    f.dx
                );
            }
        }
    }

    /// The plant composes as a content shift: the pull reads `t(z - d)`.
    #[test]
    fn placement_check_plant_is_a_content_shift() {
        let t = Similarity {
            a: Cx::new(1.001, 0.002),
            b: Cx::new(3.0, -1.0),
        };
        let p = planted(t, 0.5, -2.0);
        let z = Cx::new(100.0, 50.0);
        let want = t.apply(Cx::new(z.re - 0.5, z.im + 2.0));
        let got = p.apply(z);
        assert!((want.re - got.re).abs() < 1e-12 && (want.im - got.im).abs() < 1e-12);
    }

    // ---- the real render, on a synthetic focus stack -------------------

    const FW: usize = 448;
    const FH: usize = 288;
    const FRAMES: usize = 6;

    /// Frame `k` of a synthetic focus stack: the texture sharp about tile
    /// column `k` of the analysis domain (full-plane x = 60 + 64 k) and
    /// blended towards its blur away from it, neighbours overlapping; a
    /// grey CFA (all four sites equal) with a little noise. Not a defocus
    /// model: it gives the merge frames sharp in different places.
    fn focus_frame(k: usize, sharp: &[f32], soft: &[f32]) -> Frame {
        focus_frame_width(k, sharp, soft, 50.0)
    }

    fn focus_frame_width(k: usize, sharp: &[f32], soft: &[f32], width: f64) -> Frame {
        let (sw, sh) = (2 * FW, 2 * FH);
        let centre = 60.0 + 64.0 * k as f64;
        let mut plane = vec![0.0f32; FW * FH];
        for y in 0..FH {
            for x in 0..FW {
                let u = (x as f64 - centre) / width;
                let w = (-u * u).exp() as f32;
                let i = y * FW + x;
                plane[i] = w * sharp[i] + (1.0 - w) * soft[i];
            }
        }
        noise(&mut plane, 0.4, 100 + k as u64);
        let mut data = vec![0u16; sw * sh];
        for y in 0..sh {
            for x in 0..sw {
                data[y * sw + x] = (512.0 + 8.0 * plane[(y / 2) * FW + x / 2]).round() as u16;
            }
        }
        Frame {
            data,
            stride: sw,
            buffer_height: sh,
            active: strehl_raw::Region {
                x: 0,
                y: 0,
                width: sw,
                height: sh,
            },
            levels: Levels {
                black: 512.0,
                white: 15360.0,
            },
            iso: Some(200.0),
            wb_coeffs: [1.0, 1.0, 1.0, f32::NAN],
            xyz_to_cam_rgbe: [[0.0; 3]; 4],
            color_matrices: Vec::new(),
            camera: "Q6 synthetic focus stack".into(),
            path: PathBuf::from(format!("Q6-NO-SUCH-RAW-{k}.ARW")),
        }
    }

    struct Fixture(Vec<Frame>);

    impl PyramidFrameSource for Fixture {
        fn len(&self) -> usize {
            self.0.len()
        }
        fn decode(&self, index: usize) -> Result<Frame> {
            Ok(self.0[index].clone())
        }
    }

    fn fixture_options(out: PathBuf) -> MergeOptions {
        MergeOptions {
            linear_master: None,
            sensor_master: Default::default(),
            region_recipe: None,
            region_only: None,
            dir: PathBuf::from("Q6-NO-SUCH-RAW-DIRECTORY"),
            out: Some(out),
            limit: None,
            srgb: false,
            space: image_out::OutputSpace::CameraLinear,
            demosaic: true,
            exposure: 0.0,
            auto_exposure: false,
            gates: vec![2.0],
            focus: None,
            flat_roi: None,
            detail_roi: None,
            index_map: None,
            n_eff_map: None,
            confidence_map: None,
            photometric: PhotometricMode::Off,
            photometric_source: SettingSource::Default,
            target_n_eff: None,
            stats: false,
            stats_placebo: false,
            confidence_tail: 0.05,
            resampler: Resampler::CatmullRom,
            backend: MergeBackend::Pyramid,
            cover: align_cmd::CoverMode::Scale,
            cover_source: SettingSource::Default,
            pyramid: MergeConfig::default(),
        }
    }

    /// Renders the fixture through `run_pyramid_prepared` with `force` as
    /// the check's mode and plants; returns the output bytes and the report.
    fn render(
        dir: &Path,
        name: &str,
        frames: &[Frame],
        placements: Vec<FrameWarp>,
        force: Option<(Mode, Vec<Plant>)>,
    ) -> (Vec<u8>, Option<serde_json::Value>) {
        let out = dir.join(format!("{name}.tif"));
        let opts = fixture_options(out.clone());
        let first = &frames[0];
        let paths: Vec<_> = frames.iter().map(|f| f.path.clone()).collect();
        let geom = first.geometry();
        let levels = first.levels;
        let crop = align_cmd::CropRect {
            x: 16,
            y: 16,
            width: FW - 32,
            height: FH - 32,
        };
        let domain = PyramidDomain::cropped(geom, crop).unwrap();
        let entries: Vec<_> = paths
            .iter()
            .map(|p| (p.to_string_lossy(), first.allocated_bytes() as u64))
            .collect();
        let map = WarpMap::new(
            strehl_core::warpmap::Provenance {
                stack: StackIdentity::from_entries("Q6 fixture", &entries),
                strategy: "Q6 known placements, no solver".into(),
                heldout_px: None,
                cycle_floor_px: None,
                reference: 0,
                note: "placement-check commissioning".into(),
            },
            geom,
            Resampler::CatmullRom,
            placements,
        );
        let local = domain.analysis();
        FORCE.with(|f| *f.borrow_mut() = force);
        let done = run_pyramid_prepared(
            &opts,
            PreparedPyramid {
                paths: &paths,
                geom,
                levels,
                noise: profile::noise_model_for(&first.camera, first.iso, levels),
                wb: first.wb_gains(),
                xyz_to_cam: first.xyz_to_cam_rgb_with_source(),
                frame_bytes: first.allocated_bytes(),
                alignment: Some((
                    map,
                    "Q6-known-input",
                    align_cmd::CoverFit::Cropped { k: 1.0, rect: crop },
                )),
                domain,
                sizes: level_sizes(local.width, local.height, opts.pyramid.bands),
                defect_plan: None,
                prologue_secs: 0.0,
                align_secs: 0.0,
                t_start: Instant::now(),
                exposure: Exposure::resolve(false, 0.0, false).unwrap(),
            },
            &Fixture(frames.to_vec()),
        );
        FORCE.with(|f| *f.borrow_mut() = None);
        done.unwrap();
        let report = dir.join(format!("{name}.placement.json"));
        let json = report
            .is_file()
            .then(|| serde_json::from_slice(&std::fs::read(&report).unwrap()).unwrap());
        (std::fs::read(&out).unwrap(), json)
    }

    fn frame_mean(r: &serde_json::Value, k: usize) -> (f64, f64, u64) {
        let f = &r["frames_detail"][k];
        (
            f["mean_px"][0].as_f64().unwrap_or(f64::NAN),
            f["mean_px"][1].as_f64().unwrap_or(f64::NAN),
            f["tiles"].as_u64().unwrap(),
        )
    }

    /// The check through the real render: it changes no output byte; with
    /// exact placements it reads near zero; a plant in its own gather reads
    /// back; the self null reads zero and its plant exactly; and a
    /// placement edited in the render's own map reads short (the
    /// self-inclusion response), which is printed.
    #[test]
    fn placement_check_through_the_render() {
        let dir = std::env::temp_dir().join(format!("strehl-q6-placement-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        struct Clean(PathBuf);
        impl Drop for Clean {
            fn drop(&mut self) {
                std::fs::remove_dir_all(&self.0).ok();
            }
        }
        let _clean = Clean(dir.clone());
        let sharp = texture(FW, FH, 0.0, 0.0, 21);
        let soft = blur(&sharp, FW, FH, 3.0);
        let frames: Vec<Frame> = (0..FRAMES).map(|k| focus_frame(k, &sharp, &soft)).collect();
        let exact = vec![FrameWarp::Placed(Similarity::IDENTITY); FRAMES];

        let (off, none) = render(&dir, "off", &frames, exact.clone(), None);
        assert!(none.is_none(), "the check wrote a report while off");
        let (on, r) = render(&dir, "on", &frames, exact.clone(), Some((Mode::On, vec![])));
        assert_eq!(off, on, "the check changed the render's output");
        let r = r.expect("no report");
        let mut floor: f64 = 0.0;
        for k in 0..FRAMES {
            let (dx, dy, n) = frame_mean(&r, k);
            eprintln!("Q6 fixture exact     frame {k}: ({dx:+.4}, {dy:+.4}) px over {n} tiles");
            assert!(n >= 2, "frame {k} scored {n} tiles");
            floor = floor.max(dx.hypot(dy));
        }
        assert!(floor < 0.05, "exact placements read {floor} px");

        let plants = vec![(2, 0.3, -0.2), (4, 3.0, 1.0)];
        let (planted_out, p) = render(
            &dir,
            "plant",
            &frames,
            exact.clone(),
            Some((Mode::On, plants.clone())),
        );
        assert_eq!(
            off, planted_out,
            "a plant in the check's gather changed the render"
        );
        let p = p.unwrap();
        let mut instrument_only = Vec::new();
        for &(k, px, py) in &plants {
            let (dx, dy, n) = frame_mean(&p, k);
            eprintln!(
                "Q6 fixture plant     frame {k}: planted ({px:+.3}, {py:+.3}) read ({dx:+.4}, {dy:+.4}) over {n} tiles"
            );
            assert!((dx - px).abs() < 0.05 && (dy - py).abs() < 0.05);
            instrument_only.push((dx, dy));
        }

        let (_, s) = render(
            &dir,
            "self",
            &frames,
            exact.clone(),
            Some((Mode::SelfNull, vec![])),
        );
        let s = s.unwrap();
        for k in 0..FRAMES {
            let (dx, dy, _) = frame_mean(&s, k);
            assert!(
                dx.abs() < 1e-9 && dy.abs() < 1e-9,
                "self null frame {k}: {dx} {dy}"
            );
        }
        let (_, sp) = render(
            &dir,
            "self-plant",
            &frames,
            exact.clone(),
            Some((Mode::SelfNull, plants.clone())),
        );
        let sp = sp.unwrap();
        for &(k, px, py) in &plants {
            let (dx, dy, _) = frame_mean(&sp, k);
            eprintln!(
                "Q6 fixture self plant frame {k}: planted ({px:+.3}, {py:+.3}) read ({dx:+.4}, {dy:+.4})"
            );
            assert!((dx - px).abs() < 0.02 && (dy - py).abs() < 0.02);
        }

        // The same displacements written into the map the render folds with,
        // at three depths of field (the width of each frame's sharp zone,
        // against 64 px between focus centres).
        let mut edited = exact.clone();
        for &(k, px, py) in &plants {
            edited[k] = FrameWarp::Placed(planted(Similarity::IDENTITY, px, py));
        }
        for width in [50.0, 90.0, 140.0] {
            let frames: Vec<Frame> = (0..FRAMES)
                .map(|k| focus_frame_width(k, &sharp, &soft, width))
                .collect();
            let (base, b) = render(
                &dir,
                "unedited",
                &frames,
                exact.clone(),
                Some((Mode::On, vec![])),
            );
            let (moved, e) = render(
                &dir,
                "edited",
                &frames,
                edited.clone(),
                Some((Mode::On, vec![])),
            );
            assert_ne!(base, moved, "the edited map did not reach the render");
            let (b, e) = (b.unwrap(), e.unwrap());
            for (&(k, px, py), &(ix, iy)) in plants.iter().zip(&instrument_only) {
                let response = |r: &serde_json::Value, near: bool| {
                    let f = if near {
                        &r["frames_detail"][k]["near_focus"]
                    } else {
                        &r["frames_detail"][k]
                    };
                    let m = [
                        f["mean_px"][0].as_f64().unwrap_or(f64::NAN),
                        f["mean_px"][1].as_f64().unwrap_or(f64::NAN),
                    ];
                    (m, f["tiles"].as_u64().unwrap())
                };
                let (b0, _) = response(&b, false);
                let (e0, n0) = response(&e, false);
                let (b1, _) = response(&b, true);
                let (e1, n1) = response(&e, true);
                let gain = |b: [f64; 2], e: [f64; 2]| {
                    ((e[0] - b[0]) * px + (e[1] - b[1]) * py) / (px * px + py * py)
                };
                let (g0, g1) = (gain(b0, e0), gain(b1, e1));
                eprintln!(
                    "Q6 fixture edited map, width {width}: frame {k} planted ({px:+.3}, {py:+.3}); \
                     in focus read ({:+.4}, {:+.4}) over {n0} tiles, response {g0:.3}; near focus \
                     read ({:+.4}, {:+.4}) over {n1} tiles, response {g1:.3} (instrument-only plant \
                     read ({ix:+.4}, {iy:+.4}))",
                    e0[0], e0[1], e1[0], e1[1]
                );
                // Self-inclusion: where the frame is in focus the merged
                // result moved with it.
                assert!(
                    g0 < 0.95,
                    "width {width} frame {k}: no self-inclusion loss ({g0})"
                );
                assert!(g0 > -0.1, "width {width} frame {k}: response {g0}");
            }
        }
    }

    /// A glint excludes the tiles within the band-pass's reach of it and no
    /// other; a sample just under the level excludes nothing.
    #[test]
    fn placement_check_glints_exclude_only_their_reach() {
        let (w, h) = (256, 192);
        let origins = tile_origins(w, h);
        let mut luma = vec![10.0f32; w * h];
        let (gx, gy) = (origins[0].0 + TILE + GLINT_MARGIN - 1, origins[0].1 + 5);
        luma[gy * w + gx] = 100.0;
        let g = glint_tiles(&luma, w, h, &origins, 100.0);
        let hit: Vec<usize> = (0..origins.len()).filter(|&t| g[t]).collect();
        // Inside tile 1, and within the margin of tile 0.
        assert_eq!(hit, vec![0, 1], "{origins:?}");
        let none = glint_tiles(&luma, w, h, &origins, 100.5);
        assert!(none.iter().all(|g| !g));
    }

    #[test]
    fn placement_check_switches_parse_strictly() {
        assert_eq!(parse_mode(None).unwrap(), Mode::Off);
        assert_eq!(parse_mode(Some("off")).unwrap(), Mode::Off);
        assert_eq!(parse_mode(Some("on")).unwrap(), Mode::On);
        assert_eq!(parse_mode(Some("self")).unwrap(), Mode::SelfNull);
        assert!(parse_mode(Some("yes")).is_err());
        assert_eq!(
            parse_plants(Some("3:0.25:-1, 9:3:0")).unwrap(),
            vec![(3, 0.25, -1.0), (9, 3.0, 0.0)]
        );
        assert!(parse_plants(Some("3:0.25")).is_err());
        assert!(parse_plants(Some("3:x:0")).is_err());
        assert!(parse_plants(Some("3:1:0,3:2:0")).is_err());
        assert!(parse_plants(Some("")).unwrap().is_empty());
    }

    /// The field summary: a pure translation reads as its mean with zero
    /// spread, and a planted scale is recovered by the similarity fit.
    #[test]
    fn placement_check_score_fits_scale_and_translation() {
        let mut tiles = Vec::new();
        for i in -3..=3 {
            for j in -2..=2 {
                let z = [i as f64 * 300.0, j as f64 * 300.0];
                // 50 ppm scale, 0.2 mrad rotation, (0.1, -0.3) px.
                let (s, r) = (50e-6, 0.2e-3);
                let d = [s * z[0] - r * z[1] + 0.1, s * z[1] + r * z[0] - 0.3];
                tiles.push((z, d));
            }
        }
        let sc = score(&tiles);
        let sim = sc.similarity.unwrap();
        assert!((sim[0] - 50.0).abs() < 1e-6, "{sim:?}");
        assert!((sim[1] - 0.2).abs() < 1e-9, "{sim:?}");
        assert!(
            (sim[2] - 0.1).abs() < 1e-9 && (sim[3] + 0.3).abs() < 1e-9,
            "{sim:?}"
        );
        let flat = score(&[([0.0, 0.0], [0.5, 0.0]), ([10.0, 0.0], [0.5, 0.0])]);
        assert!((flat.rms - 0.5).abs() < 1e-12 && flat.rms_about_mean < 1e-12);
    }
}
