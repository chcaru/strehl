//! Survey item N4 (`docs/proposals/2026-11-improvement-opportunities.md`,
//! section 5.1): low-frequency truth from stopped-down guide frames,
//! `STREHL_GUIDE_TONE` (default off).
//!
//! # Why
//!
//! In a focus stack every plane's coarse pyramid bands hold every other
//! depth's blur: glow around bright features, halos and rims at depth steps
//! live there. A frame taken stopped down (f/22 on the owner's rig) is a
//! physical picture of the subject that is sharp at coarse scales
//! everywhere its depth of field reaches, and a short sweep of them (the
//! capture's `guide/guide.json`) covers the whole subject.
//!
//! # What it does
//!
//! After the band merge has collapsed its planes and before the write:
//!
//! 1. **Guide reference.** Each guide frame is decoded as a capture frame
//!    is, black-subtracted into its four CFA planes, single-photosite
//!    impulses clamped to their neighbours' range, and registered to the
//!    merged result's green: one affine (plus gain and offset) by
//!    coarse-to-fine Gauss-Newton on square-root intensities, levels 5 to
//!    1, robust (Huber) weights; red and blue then refine their own affine
//!    from green's (lateral colour). The frames are fused into one
//!    reference with weights `(E_j / E_merged)^4` from each frame's band-2
//!    energy, pooled over 32 x 32 quad cells, so each region takes its
//!    sharpest guide frames.
//! 2. **Where the reference is not used** (weight 0, before any low-pass):
//!    specular sites (any colour of the merged result or the gain-matched
//!    reference over [`SPECULAR_FRACTION`] of the raw pin, or a guide
//!    photosite at the clip, dilated by [`SPECULAR_DILATE`] quad px; glints
//!    change with aperture), cells where the reference is out of focus at
//!    the replaced scales ([`trust`]), and the guide's borders.
//! 3. **Flux match** per channel: a smooth gain (exp of a quadratic in x,
//!    y: exposure and the aperture's vignetting) fitted robustly on bright,
//!    trusted 32 px cells, then an offset that leaves the darkest cells
//!    (the ground far from the subject) where the stack put them.
//! 4. **Replacement.** With `d = w (g G + b - m)` per channel and `R`,
//!    `E` the pyramid's own REDUCE and EXPAND, the output is
//!    `m + E^K( R^K(d) / max(R^K(w), 1/2) )`: with `w = 1` everywhere this
//!    is exactly the stack's bands finer than `K` with the reference's
//!    bands `K` and coarser and its base (the Laplacian collapse
//!    telescopes); where `w` is 0 the masked sites take the surrounding
//!    correction (normalised convolution) and the correction fades where
//!    less than half of a level-`K` footprint is usable.
//!
//! The fold, both its GPU and CPU paths, is untouched: this is one step on
//! the collapsed planes. Off (unset), nothing here runs.
//!
//! # Values
//!
//! `off` (unset, empty, `0`); `on` (every guide frame); `before` or `after`
//! (only that sweep); placebos `shift:DX,DY` (the reference displaced by DX,
//! DY output pixels after registration) and `far` (fusion weights inverted:
//! each region takes its least sharp guide frames).
//! `STREHL_GUIDE_TONE_LEVEL` sets `K` (default [`DEFAULT_LEVEL`]),
//! `STREHL_GUIDE_TONE_SOURCE` names a `guide.json`, its folder or one RAW
//! (default `<stack>/guide/guide.json`), `STREHL_GUIDE_TONE_DEBUG` a folder
//! for the reference, masks and correction as raw `f32` with a JSON index.
//!
//! Record: `experiments/n4-guide-tone-2026-11-29/README.md`.
// `!(x > y)` is deliberate in places: it also rejects NaN. Small dense
// solves read clearer with indices.
#![allow(clippy::neg_cmp_op_on_partial_ord, clippy::needless_range_loop)]

use anyhow::{Context, Result, bail, ensure};
use rayon::prelude::*;
use std::path::{Path, PathBuf};
use std::time::Instant;
use strehl_core::pyramid::{LevelSize, expand, reduce};

/// The switch.
pub const ENV: &str = "STREHL_GUIDE_TONE";
/// The finest replaced band, `K`.
pub const LEVEL_ENV: &str = "STREHL_GUIDE_TONE_LEVEL";
/// The guide frames: a `guide.json`, the folder holding one, or one RAW.
pub const SOURCE_ENV: &str = "STREHL_GUIDE_TONE_SOURCE";
/// A folder for diagnostic dumps.
pub const DEBUG_ENV: &str = "STREHL_GUIDE_TONE_DEBUG";

/// Bands `K` and coarser, and the base, come from the guide reference.
/// Chosen from the band table of the record (the f/22 reference's band
/// power and coherence against the stack's).
pub const DEFAULT_LEVEL: usize = 4;
/// A site is specular above this fraction of the raw pin (white - black) in
/// any colour of the merged result or of the gain-matched reference.
pub const SPECULAR_FRACTION: f32 = 0.25;
/// A guide photosite at or over this fraction of its pin is clipped.
pub const CLIP_FRACTION: f32 = 0.90;
/// Quad px added around specular and clipped sites.
pub const SPECULAR_DILATE: usize = 6;
/// Pyramid level of the cells that carry fusion weights, trust and gains
/// (32 x 32 quad px).
const CELL_LEVEL: usize = 5;
/// Band whose energy selects among guide frames.
const SHARP_BAND: usize = 2;
/// Exponent of the fusion weights.
const FUSION_POWER: f32 = 4.0;
/// Guide border, quad px, never used.
const GUIDE_MARGIN: f64 = 8.0;
/// Normalised-convolution floor at level `K`.
const COVER_FLOOR: f32 = 0.5;
/// Trust ramp on the reference's band `K-1` power over the stack's.
const TRUST_LO: f32 = 0.35;
const TRUST_HI: f32 = 0.6;

#[derive(Debug, Clone, Copy, PartialEq)]
pub enum When {
    All,
    Before,
    After,
}

#[derive(Debug, Clone, Copy, PartialEq)]
pub enum Placebo {
    None,
    /// Output px, after registration.
    Shift(f64, f64),
    /// Inverted fusion weights.
    Far,
}

#[derive(Debug, Clone, Copy, PartialEq)]
pub enum Mode {
    Off,
    On { when: When, placebo: Placebo },
}

/// Parse a value of [`ENV`].
pub fn parse(v: Option<&str>) -> Result<Mode> {
    let Some(v) = v.map(str::trim) else {
        return Ok(Mode::Off);
    };
    let on = |when, placebo| Ok(Mode::On { when, placebo });
    match v {
        "" | "off" | "0" => Ok(Mode::Off),
        "on" | "1" => on(When::All, Placebo::None),
        "before" => on(When::Before, Placebo::None),
        "after" => on(When::After, Placebo::None),
        "far" => on(When::All, Placebo::Far),
        s if s.starts_with("shift:") => {
            let rest = &s["shift:".len()..];
            let (a, b) = rest
                .split_once(',')
                .with_context(|| format!("{ENV}={s:?}: shift wants DX,DY"))?;
            let dx: f64 = a.trim().parse().with_context(|| format!("{ENV}={s:?}"))?;
            let dy: f64 = b.trim().parse().with_context(|| format!("{ENV}={s:?}"))?;
            ensure!(dx.is_finite() && dy.is_finite(), "{ENV}={s:?}: not finite");
            on(When::All, Placebo::Shift(dx, dy))
        }
        other => bail!("{ENV}={other:?} is not off, on, before, after, far or shift:DX,DY"),
    }
}

/// The switch as set in the environment.
pub fn mode() -> Result<Mode> {
    match std::env::var(ENV) {
        Err(std::env::VarError::NotPresent) => Ok(Mode::Off),
        Err(e) => Err(e).context(ENV),
        Ok(v) => parse(Some(&v)),
    }
}

/// `K`, from [`LEVEL_ENV`].
pub fn level_from(v: Option<&str>) -> Result<usize> {
    match v.map(str::trim) {
        None | Some("") => Ok(DEFAULT_LEVEL),
        Some(s) => {
            let k: usize = s
                .parse()
                .with_context(|| format!("{LEVEL_ENV}={s:?} is not a level"))?;
            ensure!(
                (1..=7).contains(&k),
                "{LEVEL_ENV}={s:?}: the level must be 1 to 7"
            );
            Ok(k)
        }
    }
}

fn level() -> Result<usize> {
    match std::env::var(LEVEL_ENV) {
        Err(std::env::VarError::NotPresent) => level_from(None),
        Err(e) => Err(e).context(LEVEL_ENV),
        Ok(v) => level_from(Some(&v)),
    }
}

// ---------------------------------------------------------------------------
// guide frames
// ---------------------------------------------------------------------------

/// One guide frame.
#[derive(Debug, Clone, PartialEq)]
pub struct GuideFrame {
    pub path: PathBuf,
    /// Lens focus units, when the index says.
    pub position: Option<f64>,
    /// `before` or `after` the stack, when the index says.
    pub when: Option<String>,
    /// The guide's f-number, when the index says.
    pub f_number: Option<f64>,
}

/// Read a `strehl-guide-v1` index. Files are relative to its folder unless
/// absolute.
pub fn read_index(path: &Path) -> Result<Vec<GuideFrame>> {
    let text = std::fs::read_to_string(path).with_context(|| path.display().to_string())?;
    let v: serde_json::Value =
        serde_json::from_str(&text).with_context(|| path.display().to_string())?;
    let schema = v.get("schema").and_then(|s| s.as_str()).unwrap_or("");
    ensure!(
        schema == "strehl-guide-v1",
        "{}: schema {schema:?} is not strehl-guide-v1",
        path.display()
    );
    let dir = path.parent().unwrap_or(Path::new("."));
    let frames = v
        .get("frames")
        .and_then(|f| f.as_array())
        .with_context(|| format!("{}: no frames", path.display()))?;
    let mut out = Vec::new();
    for f in frames {
        let file = f
            .get("file")
            .and_then(|s| s.as_str())
            .with_context(|| format!("{}: a frame without a file", path.display()))?;
        let p = Path::new(file);
        out.push(GuideFrame {
            path: if p.is_absolute() {
                p.to_path_buf()
            } else {
                dir.join(p)
            },
            position: f.get("position").and_then(|x| x.as_f64()),
            when: f.get("when").and_then(|x| x.as_str()).map(str::to_string),
            f_number: f.get("f_number").and_then(|x| x.as_f64()),
        });
    }
    Ok(out)
}

/// The guide frames for a stack: [`SOURCE_ENV`] if set, else
/// `<stack>/guide/guide.json`; `None` when there is none.
pub fn discover(
    stack_dir: &Path,
    source: Option<&Path>,
) -> Result<Option<(PathBuf, Vec<GuideFrame>)>> {
    let p = match source {
        Some(p) => p.to_path_buf(),
        None => {
            let p = stack_dir.join("guide").join("guide.json");
            if !p.is_file() {
                return Ok(None);
            }
            p
        }
    };
    if p.is_dir() {
        let j = p.join("guide.json");
        return Ok(Some((j.clone(), read_index(&j)?)));
    }
    if strehl_raw::is_raw_path(&p) {
        ensure!(p.is_file(), "{}: no such guide frame", p.display());
        return Ok(Some((
            p.clone(),
            vec![GuideFrame {
                path: p,
                position: None,
                when: None,
                f_number: None,
            }],
        )));
    }
    Ok(Some((p.clone(), read_index(&p)?)))
}

fn select(frames: Vec<GuideFrame>, when: When) -> Vec<GuideFrame> {
    let want = match when {
        When::All => return frames,
        When::Before => "before",
        When::After => "after",
    };
    frames
        .into_iter()
        .filter(|f| f.when.as_deref() == Some(want))
        .collect()
}

// ---------------------------------------------------------------------------
// images
// ---------------------------------------------------------------------------

/// One plane on a grid.
#[derive(Clone)]
pub struct Img {
    pub w: usize,
    pub h: usize,
    pub v: Vec<f32>,
}

impl Img {
    pub fn new(w: usize, h: usize) -> Self {
        Self {
            w,
            h,
            v: vec![0.0; w * h],
        }
    }
    fn size(&self) -> LevelSize {
        LevelSize {
            width: self.w,
            height: self.h,
        }
    }
    #[inline]
    fn at(&self, x: usize, y: usize) -> f32 {
        self.v[y * self.w + x]
    }
    /// Bilinear sample at `(x, y)`, clamped to the grid.
    #[inline]
    fn bilinear(&self, x: f64, y: f64) -> f32 {
        let xm = (self.w - 1) as f64;
        let ym = (self.h - 1) as f64;
        let x = x.clamp(0.0, xm);
        let y = y.clamp(0.0, ym);
        let x0 = (x.floor() as usize).min(self.w.saturating_sub(2));
        let y0 = (y.floor() as usize).min(self.h.saturating_sub(2));
        let fx = (x - x0 as f64) as f32;
        let fy = (y - y0 as f64) as f32;
        let x1 = (x0 + 1).min(self.w - 1);
        let y1 = (y0 + 1).min(self.h - 1);
        let a = self.at(x0, y0) * (1.0 - fx) + self.at(x1, y0) * fx;
        let b = self.at(x0, y1) * (1.0 - fx) + self.at(x1, y1) * fx;
        a * (1.0 - fy) + b * fy
    }
    /// `REDUCE` once.
    pub fn reduced(&self) -> Img {
        let s = self.size();
        let d = s.reduced();
        let mut out = Img::new(d.width, d.height);
        let mut scratch = vec![0.0f32; d.width * self.h];
        reduce(&self.v, s, &mut out.v, &mut scratch);
        out
    }
    /// `REDUCE` `n` times.
    pub fn down(&self, n: usize) -> Img {
        let mut cur = self.clone();
        for _ in 0..n {
            cur = cur.reduced();
        }
        cur
    }
    /// `EXPAND` to `to` (whose `reduced()` is this size).
    fn expanded(&self, to: LevelSize) -> Img {
        let mut out = Img::new(to.width, to.height);
        let mut scratch = vec![0.0f32; to.width * self.h];
        expand(&self.v, self.size(), &mut out.v, to, &mut scratch);
        out
    }
}

/// The sizes `0..=n` from `w x h` by `REDUCE`.
fn chain(w: usize, h: usize, n: usize) -> Vec<LevelSize> {
    let mut s = vec![LevelSize {
        width: w,
        height: h,
    }];
    for _ in 0..n {
        let next = s[s.len() - 1].reduced();
        s.push(next);
    }
    s
}

/// `EXPAND` a level-`n` image back up to level 0 of `sizes`.
fn up(img: &Img, sizes: &[LevelSize]) -> Img {
    let n = sizes.len() - 1;
    assert_eq!((img.w, img.h), (sizes[n].width, sizes[n].height));
    let mut cur = img.clone();
    for k in (0..n).rev() {
        cur = cur.expanded(sizes[k]);
    }
    cur
}

/// Laplacian band `k` of a Gaussian chain: `G_k - EXPAND(G_{k+1})`.
fn band(g: &[Img], k: usize) -> Img {
    let e = g[k + 1].expanded(g[k].size());
    let mut out = g[k].clone();
    out.v
        .par_iter_mut()
        .zip(e.v.par_iter())
        .for_each(|(o, e)| *o -= e);
    out
}

fn gauss_chain(img: &Img, n: usize) -> Vec<Img> {
    let mut g = vec![img.clone()];
    for _ in 0..n {
        let next = g[g.len() - 1].reduced();
        g.push(next);
    }
    g
}

/// Each sample clamped to the range of its eight neighbours: single-site
/// impulses (hot photosites of a 20 s exposure) go, smooth content stays.
fn clamp_impulses(img: &mut Img) {
    let (w, h) = (img.w, img.h);
    if w < 3 || h < 3 {
        return;
    }
    let src = img.v.clone();
    img.v.par_chunks_mut(w).enumerate().for_each(|(y, row)| {
        let ys = [y.saturating_sub(1), y, (y + 1).min(h - 1)];
        for (x, o) in row.iter_mut().enumerate() {
            let xs = [x.saturating_sub(1), x, (x + 1).min(w - 1)];
            let mut lo = f32::INFINITY;
            let mut hi = f32::NEG_INFINITY;
            for (j, &yy) in ys.iter().enumerate() {
                for (i, &xx) in xs.iter().enumerate() {
                    if i == 1 && j == 1 {
                        continue;
                    }
                    let v = src[yy * w + xx];
                    lo = lo.min(v);
                    hi = hi.max(v);
                }
            }
            *o = o.clamp(lo, hi);
        }
    });
}

/// Separable max filter of radius `r` on a 0/1 mask.
fn dilate(mask: &[u8], w: usize, h: usize, r: usize) -> Vec<u8> {
    let mut tmp = vec![0u8; w * h];
    tmp.par_chunks_mut(w).enumerate().for_each(|(y, row)| {
        let src = &mask[y * w..y * w + w];
        // running count in a window
        let mut count: usize = src[..r.min(w)].iter().map(|&v| v as usize).sum();
        for x in 0..w {
            if x + r < w {
                count += src[x + r] as usize;
            }
            if x > r {
                count -= src[x - r - 1] as usize;
            }
            row[x] = u8::from(count > 0);
        }
    });
    let mut out = vec![0u8; w * h];
    out.par_chunks_mut(w).enumerate().for_each(|(y, row)| {
        let y0 = y.saturating_sub(r);
        let y1 = (y + r).min(h - 1);
        for (x, o) in row.iter_mut().enumerate() {
            let mut any = 0u8;
            for yy in y0..=y1 {
                any |= tmp[yy * w + x];
            }
            *o = any;
        }
    });
    out
}

// ---------------------------------------------------------------------------
// a guide frame's planes
// ---------------------------------------------------------------------------

/// A guide frame's CFA planes, black-subtracted DN, in R, G1, G2, B order
/// (sites (0,0), (1,0), (0,1), (1,1)), with its clipped quads.
struct GuideQuad {
    planes: [Img; 4],
    clip: Vec<u8>,
    pin: f32,
    iso: Option<f32>,
}

const SITES: [(f64, f64); 4] = [(0.0, 0.0), (1.0, 0.0), (0.0, 1.0), (1.0, 1.0)];

fn decode_quad(path: &Path) -> Result<GuideQuad> {
    let f = strehl_raw::decode(path).with_context(|| format!("guide frame {}", path.display()))?;
    let w = f.active.width / 2;
    let h = f.active.height / 2;
    ensure!(w > 64 && h > 64, "{}: too small", path.display());
    let black = f.levels.black;
    let pin = f.levels.white - black;
    ensure!(pin > 0.0, "{}: white at or under black", path.display());
    let clip_at = black + CLIP_FRACTION * pin;
    let mut planes = [
        Img::new(w, h),
        Img::new(w, h),
        Img::new(w, h),
        Img::new(w, h),
    ];
    let mut clip = vec![0u8; w * h];
    {
        let [p0, p1, p2, p3] = &mut planes;
        p0.v.par_chunks_mut(w)
            .zip(p1.v.par_chunks_mut(w))
            .zip(p2.v.par_chunks_mut(w))
            .zip(p3.v.par_chunks_mut(w))
            .zip(clip.par_chunks_mut(w))
            .enumerate()
            .for_each(|(y, ((((r, g1), g2), b), c))| {
                let a = f.active_row(2 * y);
                let d = f.active_row(2 * y + 1);
                for x in 0..w {
                    let s = [a[2 * x], a[2 * x + 1], d[2 * x], d[2 * x + 1]];
                    r[x] = f32::from(s[0]) - black;
                    g1[x] = f32::from(s[1]) - black;
                    g2[x] = f32::from(s[2]) - black;
                    b[x] = f32::from(s[3]) - black;
                    c[x] = u8::from(s.iter().any(|&v| f32::from(v) >= clip_at));
                }
            });
    }
    for p in planes.iter_mut() {
        clamp_impulses(p);
    }
    Ok(GuideQuad {
        planes,
        clip,
        pin,
        iso: f.iso,
    })
}

// ---------------------------------------------------------------------------
// registration
// ---------------------------------------------------------------------------

/// `U = A X + T` from output full-resolution coordinates (the analysis
/// grid's own) to guide full-resolution active-area coordinates.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Affine {
    pub a: [f64; 4],
    pub t: [f64; 2],
}

impl Affine {
    #[inline]
    pub fn apply(&self, x: f64, y: f64) -> (f64, f64) {
        (
            self.a[0] * x + self.a[1] * y + self.t[0],
            self.a[2] * x + self.a[3] * y + self.t[1],
        )
    }
    fn shift(t: [f64; 2]) -> Self {
        Self {
            a: [1.0, 0.0, 0.0, 1.0],
            t,
        }
    }
    /// Scale (geometric mean of the singular values, approximately) in ppm
    /// from one, and rotation in mrad.
    fn describe(&self) -> (f64, f64) {
        let det = self.a[0] * self.a[3] - self.a[1] * self.a[2];
        let scale = det.abs().sqrt();
        let rot = (self.a[2] - self.a[1]).atan2(self.a[0] + self.a[3]);
        ((scale - 1.0) * 1e6, rot * 1e3)
    }
}

/// Central-difference gradient of an image.
fn gradient(img: &Img) -> (Img, Img) {
    let (w, h) = (img.w, img.h);
    let mut gx = Img::new(w, h);
    let mut gy = Img::new(w, h);
    gx.v.par_chunks_mut(w)
        .zip(gy.v.par_chunks_mut(w))
        .enumerate()
        .for_each(|(y, (rx, ry))| {
            let yu = y.saturating_sub(1);
            let yd = (y + 1).min(h - 1);
            for x in 0..w {
                let xl = x.saturating_sub(1);
                let xr = (x + 1).min(w - 1);
                rx[x] = (img.at(xr, y) - img.at(xl, y)) / (xr - xl).max(1) as f32;
                ry[x] = (img.at(x, yd) - img.at(x, yu)) / (yd - yu).max(1) as f32;
            }
        });
    (gx, gy)
}

/// What one level of the fit sees: the reference (merged) at level `l`, the
/// moving (guide) image at the same level with its gradient, where each
/// grid's sample sits in full-resolution units, and a validity mask on the
/// reference.
struct FitLevel<'a> {
    reference: &'a Img,
    moving: &'a Img,
    gx: &'a Img,
    gy: &'a Img,
    /// Full-resolution offset of the reference grid's samples (`X = 2^(l+1)
    /// x + p`).
    p_ref: (f64, f64),
    /// The moving grid's site (`i = (U - s) / 2^(l+1)`).
    s_mov: (f64, f64),
    level: usize,
    /// Reference samples to leave out (specular), on the reference grid.
    skip: Option<&'a [u8]>,
    /// A displacement field added to the affine (held fixed by the fit).
    field: Option<&'a Field>,
}

/// Gauss-Newton on `r = R(x) - alpha M(W(x)) - beta` with Huber weights.
/// `which` selects the warp parameters: all six (affine) or the two
/// translations.
fn fit_level(
    lv: &FitLevel,
    aff: &mut Affine,
    photo: &mut [f64; 2],
    affine: bool,
    iters: usize,
) -> f64 {
    let scale = (1usize << (lv.level + 1)) as f64;
    let (w, h) = (lv.reference.w, lv.reference.h);
    let (mw, mh) = (lv.moving.w as f64, lv.moving.h as f64);
    let margin = GUIDE_MARGIN / (1usize << lv.level) as f64;
    // Centre and scale of the parameterisation, full-res.
    let cx = scale * w as f64 / 2.0;
    let cy = scale * h as f64 / 2.0;
    let sc = cx.max(cy);
    let stride = ((w * h) as f64 / 400_000.0).sqrt().floor().max(1.0) as usize;
    let np = if affine { 8 } else { 4 };
    let mut last_rms = f64::NAN;
    for _ in 0..iters {
        let a = *aff;
        let (al, be) = (photo[0], photo[1]);
        // First pass: residual scale.
        let rows: Vec<usize> = (0..h).step_by(stride).collect();
        let res: Vec<f32> = rows
            .par_iter()
            .flat_map_iter(|&y| {
                let mut v = Vec::new();
                for x in (0..w).step_by(stride) {
                    if lv.skip.is_some_and(|s| s[y * w + x] != 0) {
                        continue;
                    }
                    let xf = scale * x as f64 + lv.p_ref.0;
                    let yf = scale * y as f64 + lv.p_ref.1;
                    let (u, vv) = warp_point(&a, lv.field, xf, yf);
                    let i = (u - lv.s_mov.0) / scale;
                    let j = (vv - lv.s_mov.1) / scale;
                    if i < margin || j < margin || i > mw - 1.0 - margin || j > mh - 1.0 - margin {
                        continue;
                    }
                    let m = lv.moving.bilinear(i, j) as f64;
                    let r = lv.reference.at(x, y) as f64 - al * m - be;
                    v.push(r.abs() as f32);
                }
                v
            })
            .collect();
        if res.len() < 64 {
            return f64::NAN;
        }
        let mut sorted = res;
        let mid = sorted.len() / 2;
        sorted.select_nth_unstable_by(mid, |a, b| a.total_cmp(b));
        let mad = sorted[mid] as f64;
        let k = 1.5 * (1.4826 * mad).max(1e-6);
        // Normal equations.
        let (ata, atb, ss, n) = rows
            .par_iter()
            .map(|&y| {
                let mut ata = [[0.0f64; 8]; 8];
                let mut atb = [0.0f64; 8];
                let mut ss = 0.0f64;
                let mut n = 0.0f64;
                for x in (0..w).step_by(stride) {
                    if lv.skip.is_some_and(|s| s[y * w + x] != 0) {
                        continue;
                    }
                    let xf = scale * x as f64 + lv.p_ref.0;
                    let yf = scale * y as f64 + lv.p_ref.1;
                    let (u, vv) = warp_point(&a, lv.field, xf, yf);
                    let i = (u - lv.s_mov.0) / scale;
                    let j = (vv - lv.s_mov.1) / scale;
                    if i < margin || j < margin || i > mw - 1.0 - margin || j > mh - 1.0 - margin {
                        continue;
                    }
                    let m = lv.moving.bilinear(i, j) as f64;
                    let r = lv.reference.at(x, y) as f64 - al * m - be;
                    let wgt = if r.abs() <= k { 1.0 } else { k / r.abs() };
                    // dM/dU = grad / scale (grid units per full-res px).
                    let gu = al * lv.gx.bilinear(i, j) as f64 / scale;
                    let gv = al * lv.gy.bilinear(i, j) as f64 / scale;
                    let xn = (xf - cx) / sc;
                    let yn = (yf - cy) / sc;
                    // d(alpha M + beta)/d theta; r decreases by this.
                    let jac: [f64; 8] = if affine {
                        [gu * xn, gu * yn, gu, gv * xn, gv * yn, gv, m, 1.0]
                    } else {
                        [gu, gv, m, 1.0, 0.0, 0.0, 0.0, 0.0]
                    };
                    for p in 0..np {
                        atb[p] += wgt * jac[p] * r;
                        for q in p..np {
                            ata[p][q] += wgt * jac[p] * jac[q];
                        }
                    }
                    ss += wgt * r * r;
                    n += wgt;
                }
                (ata, atb, ss, n)
            })
            // Rows in order, summed serially: a work-stealing reduction tree
            // would make the fit, and so the render, differ run to run.
            .collect::<Vec<_>>()
            .into_iter()
            .fold(
                ([[0.0f64; 8]; 8], [0.0f64; 8], 0.0, 0.0),
                |mut a, b| {
                    for p in 0..8 {
                        a.1[p] += b.1[p];
                        for q in 0..8 {
                            a.0[p][q] += b.0[p][q];
                        }
                    }
                    a.2 += b.2;
                    a.3 += b.3;
                    a
                },
            );
        let mut m = ata;
        for p in 0..np {
            for q in 0..p {
                m[p][q] = m[q][p];
            }
        }
        let Some(d) = solve(&m, &atb, np) else {
            break;
        };
        last_rms = (ss / n.max(1.0)).sqrt();
        // Apply: U = A X + T, with the update in centred, scaled
        // coordinates: dU = dA' (X - c) / sc + dT'.
        let mut na = a;
        if affine {
            let (da0, da1, dt0, da2, da3, dt1) =
                (d[0] / sc, d[1] / sc, d[2], d[3] / sc, d[4] / sc, d[5]);
            na.a[0] += da0;
            na.a[1] += da1;
            na.a[2] += da2;
            na.a[3] += da3;
            na.t[0] += dt0 - da0 * cx - da1 * cy;
            na.t[1] += dt1 - da2 * cx - da3 * cy;
            photo[0] += d[6];
            photo[1] += d[7];
        } else {
            na.t[0] += d[0];
            na.t[1] += d[1];
            photo[0] += d[2];
            photo[1] += d[3];
        }
        *aff = na;
        // Largest movement of a sample, full-res px.
        let step = if affine {
            (d[0].abs() + d[1].abs() + d[2].abs()).max(d[3].abs() + d[4].abs() + d[5].abs())
        } else {
            d[0].abs().max(d[1].abs())
        };
        if step < 0.002 * scale {
            break;
        }
    }
    last_rms
}

/// Solve `m x = b` (n <= 8) by Gaussian elimination with partial pivoting.
fn solve(m: &[[f64; 8]; 8], b: &[f64; 8], n: usize) -> Option<[f64; 8]> {
    let mut a = *m;
    let mut x = *b;
    for c in 0..n {
        let p = (c..n).max_by(|&i, &j| a[i][c].abs().total_cmp(&a[j][c].abs()))?;
        if !(a[p][c].abs() > 1e-12) {
            return None;
        }
        a.swap(c, p);
        x.swap(c, p);
        for r in c + 1..n {
            let f = a[r][c] / a[c][c];
            for k in c..n {
                a[r][k] -= f * a[c][k];
            }
            x[r] -= f * x[c];
        }
    }
    for c in (0..n).rev() {
        let mut s = x[c];
        for k in c + 1..n {
            s -= a[c][k] * x[k];
        }
        x[c] = s / a[c][c];
    }
    x.iter().take(n).all(|v| v.is_finite()).then_some(x)
}

fn sqrt_img(img: &Img) -> Img {
    Img {
        w: img.w,
        h: img.h,
        v: img.v.par_iter().map(|&v| v.max(0.0).sqrt()).collect(),
    }
}

/// Top level of the registration's coarse-to-fine fit.
const REG_TOP: usize = 5;

/// The merged result as the registration sees it, built once per render:
/// square-root intensity chains per colour, and the specular samples to
/// leave out at every level.
struct RegTarget {
    chains: [Vec<Img>; 3],
    skips: Vec<Vec<u8>>,
}

impl RegTarget {
    fn new(merged: &Channels, pin: f32) -> Self {
        let (w, h) = (merged.w, merged.h);
        let chains = [0, 1, 2].map(|c| gauss_chain(&sqrt_img(&merged.c[c]), REG_TOP));
        let skip: Vec<u8> = (0..w * h)
            .into_par_iter()
            .map(|i| u8::from((0..3).any(|c| !(merged.c[c].v[i] <= SPECULAR_FRACTION * pin))))
            .collect();
        let skip = dilate(&skip, w, h, SPECULAR_DILATE);
        // A level-l sample is left out when any sample of its level-0 block is.
        let skips = (0..=REG_TOP)
            .map(|l| {
                let (wl, hl) = (chains[1][l].w, chains[1][l].h);
                let f = 1usize << l;
                let mut out = vec![0u8; wl * hl];
                for y in 0..h {
                    for x in 0..w {
                        if skip[y * w + x] != 0 {
                            out[(y / f).min(hl - 1) * wl + (x / f).min(wl - 1)] = 1;
                        }
                    }
                }
                out
            })
            .collect();
        Self { chains, skips }
    }
}

/// Register a guide image (`moving`, site `s_mov`, guide quad grid) to the
/// merged colour `c` (output quad grid, sample offset `p_ref`), from `init`,
/// over levels `top` down to `bottom`.
#[allow(clippy::too_many_arguments)]
fn register(
    target: &RegTarget,
    c: usize,
    p_ref: (f64, f64),
    moving: &Img,
    s_mov: (f64, f64),
    init: Affine,
    top: usize,
    bottom: usize,
) -> (Affine, f64) {
    let r = &target.chains[c];
    let m = gauss_chain(&sqrt_img(moving), top);
    // Photometric start: ratio of means.
    let mr = r[top].v.iter().map(|&v| v as f64).sum::<f64>() / r[top].v.len() as f64;
    let mm = m[top].v.iter().map(|&v| v as f64).sum::<f64>() / m[top].v.len() as f64;
    let mut photo = [if mm > 0.0 { mr / mm } else { 1.0 }, 0.0];
    let mut aff = init;
    let mut rms = f64::NAN;
    for l in (bottom..=top).rev() {
        let (gx, gy) = gradient(&m[l]);
        // A level-l sample of a reduced plane sits on its level-0 sample
        // 2^l x: the offsets are the level-0 ones.
        let lv = FitLevel {
            reference: &r[l],
            moving: &m[l],
            gx: &gx,
            gy: &gy,
            p_ref,
            s_mov,
            level: l,
            skip: Some(&target.skips[l]),
            field: None,
        };
        rms = fit_level(&lv, &mut aff, &mut photo, true, 30);
    }
    (aff, rms)
}

/// A smooth displacement on a grid of tile centres, full-res px, added to
/// an affine in guide coordinates: `U = A X + T + D(X)`.
#[derive(Debug, Clone)]
pub struct Field {
    nx: usize,
    ny: usize,
    /// Full-res position of tile (0, 0)'s centre and the spacing.
    x0: f64,
    y0: f64,
    step_x: f64,
    step_y: f64,
    dx: Vec<f32>,
    dy: Vec<f32>,
}

impl Field {
    #[inline]
    fn at(&self, x: f64, y: f64) -> (f64, f64) {
        let fx = ((x - self.x0) / self.step_x).clamp(0.0, (self.nx - 1) as f64);
        let fy = ((y - self.y0) / self.step_y).clamp(0.0, (self.ny - 1) as f64);
        let i0 = (fx.floor() as usize).min(self.nx.saturating_sub(2));
        let j0 = (fy.floor() as usize).min(self.ny.saturating_sub(2));
        let i1 = (i0 + 1).min(self.nx - 1);
        let j1 = (j0 + 1).min(self.ny - 1);
        let (ax, ay) = (fx - i0 as f64, fy - j0 as f64);
        let g = |v: &[f32]| -> f64 {
            let a = v[j0 * self.nx + i0] as f64 * (1.0 - ax) + v[j0 * self.nx + i1] as f64 * ax;
            let b = v[j1 * self.nx + i0] as f64 * (1.0 - ax) + v[j1 * self.nx + i1] as f64 * ax;
            a * (1.0 - ay) + b * ay
        };
        (g(&self.dx), g(&self.dy))
    }
}

/// An affine and an optional field.
#[derive(Debug, Clone)]
pub struct Warp {
    pub aff: Affine,
    pub field: Option<Field>,
}

#[inline]
fn warp_point(a: &Affine, field: Option<&Field>, x: f64, y: f64) -> (f64, f64) {
    let (u, v) = a.apply(x, y);
    match field {
        Some(f) => {
            let (dx, dy) = f.at(x, y);
            (u + dx, v + dy)
        }
        None => (u, v),
    }
}

impl Warp {
    #[inline]
    fn apply(&self, x: f64, y: f64) -> (f64, f64) {
        warp_point(&self.aff, self.field.as_ref(), x, y)
    }
}

/// Side of the local registration's tiles, at its level (level 1: 96 quad
/// px).
const TILE_SIDE: usize = 48;
/// Level of the local registration.
const TILE_LEVEL: usize = 1;

/// One tile's translation fit: its shift against the warp it started from
/// (full-res px), its texture, and whether it is usable.
#[derive(Debug, Clone, Copy)]
struct TileFit {
    dx: f64,
    dy: f64,
    texture: f64,
    ok: bool,
}

/// Translation-only fits on a grid of `side` x `side` tiles at level `l`,
/// starting from `warp`.
#[allow(clippy::too_many_arguments)]
fn tile_fits(
    target: &RegTarget,
    p_ref: (f64, f64),
    moving: &Img,
    s_mov: (f64, f64),
    warp: &Warp,
    l: usize,
    side: usize,
) -> (usize, usize, Vec<TileFit>) {
    let r = &target.chains[1][l];
    let skip = &target.skips[l];
    let m = sqrt_img(moving).down(l);
    let (gx, gy) = gradient(&m);
    let nx = (r.w / side).max(1);
    let ny = (r.h / side).max(1);
    let f = (1usize << (l + 1)) as f64;
    let fits: Vec<TileFit> = (0..nx * ny)
        .into_par_iter()
        .map(|t| {
            let (tx, ty) = (t % nx, t / nx);
            let mut tile = Img::new(side, side);
            let mut tskip = vec![0u8; side * side];
            for y in 0..side {
                for x in 0..side {
                    let (sx, sy) = ((tx * side + x).min(r.w - 1), (ty * side + y).min(r.h - 1));
                    tile.v[y * side + x] = r.at(sx, sy);
                    tskip[y * side + x] = skip[sy * r.w + sx];
                }
            }
            let skipped = tskip.iter().filter(|&&v| v != 0).count();
            let (tgx, tgy) = gradient(&tile);
            let texture = tgx
                .v
                .iter()
                .zip(&tgy.v)
                .zip(&tskip)
                .filter(|(_, s)| **s == 0)
                .map(|((a, b), _)| (a * a + b * b) as f64)
                .sum::<f64>()
                / (side * side - skipped).max(1) as f64;
            let p = (
                p_ref.0 + f * (tx * side) as f64,
                p_ref.1 + f * (ty * side) as f64,
            );
            let lv = FitLevel {
                reference: &tile,
                moving: &m,
                gx: &gx,
                gy: &gy,
                p_ref: p,
                s_mov,
                level: l,
                skip: Some(&tskip),
                field: warp.field.as_ref(),
            };
            let mut a = warp.aff;
            let mut photo = [1.0, 0.0];
            let rms = fit_level(&lv, &mut a, &mut photo, false, 20);
            let (dx, dy) = (a.t[0] - warp.aff.t[0], a.t[1] - warp.aff.t[1]);
            let ok = rms.is_finite()
                && dx.is_finite()
                && dy.is_finite()
                && (dx * dx + dy * dy).sqrt() < 48.0
                && skipped * 2 < side * side;
            TileFit {
                dx,
                dy,
                texture,
                ok,
            }
        })
        .collect();
    (nx, ny, fits)
}

/// Median, p90 and max of the shifts of the textured half of usable tiles.
fn tile_stats(fits: &[TileFit]) -> (f64, f64, f64) {
    let mut tex: Vec<f64> = fits.iter().filter(|t| t.ok).map(|t| t.texture).collect();
    if tex.is_empty() {
        return (f64::NAN, f64::NAN, f64::NAN);
    }
    tex.sort_by(|a, b| a.total_cmp(b));
    let cut = tex[tex.len() / 2];
    let mut mags: Vec<f64> = fits
        .iter()
        .filter(|t| t.ok && t.texture >= cut)
        .map(|t| (t.dx * t.dx + t.dy * t.dy).sqrt())
        .collect();
    mags.sort_by(|a, b| a.total_cmp(b));
    let n = mags.len();
    (mags[n / 2], mags[(n * 9 / 10).min(n - 1)], mags[n - 1])
}

/// The local field from tile fits: textured tiles that agree with their
/// neighbours' median within 3 px keep their shift; the others are filled
/// from their neighbours; then one binomial smoothing.
fn local_field(
    nx: usize,
    ny: usize,
    fits: &[TileFit],
    l: usize,
    side: usize,
    p_ref: (f64, f64),
    base: Option<&Field>,
) -> (Field, usize) {
    let mut tex: Vec<f64> = fits.iter().filter(|t| t.ok).map(|t| t.texture).collect();
    tex.sort_by(|a, b| a.total_cmp(b));
    let cut = if tex.is_empty() {
        f64::INFINITY
    } else {
        0.25 * tex[tex.len() / 2]
    };
    let f = (1usize << (l + 1)) as f64;
    let step = f * side as f64;
    let x0 = p_ref.0 + step / 2.0;
    let y0 = p_ref.1 + step / 2.0;
    // Start from the base field's displacement at each centre.
    let base_at = |i: usize, j: usize| -> (f64, f64) {
        base.map(|b| b.at(x0 + step * i as f64, y0 + step * j as f64))
            .unwrap_or((0.0, 0.0))
    };
    let mut good: Vec<bool> = fits.iter().map(|t| t.ok && t.texture >= cut).collect();
    let mut dx: Vec<f64> = fits.iter().map(|t| t.dx).collect();
    let mut dy: Vec<f64> = fits.iter().map(|t| t.dy).collect();
    // Outliers against the neighbourhood median.
    let med = |v: &mut Vec<f64>| -> f64 {
        v.sort_by(|a, b| a.total_cmp(b));
        v[v.len() / 2]
    };
    let snapshot = good.clone();
    for j in 0..ny {
        for i in 0..nx {
            let t = j * nx + i;
            if !snapshot[t] {
                continue;
            }
            let (mut nxv, mut nyv) = (Vec::new(), Vec::new());
            for jj in j.saturating_sub(2)..=(j + 2).min(ny - 1) {
                for ii in i.saturating_sub(2)..=(i + 2).min(nx - 1) {
                    let u = jj * nx + ii;
                    if u != t && snapshot[u] {
                        nxv.push(dx[u]);
                        nyv.push(dy[u]);
                    }
                }
            }
            if nxv.len() >= 3 {
                let (mx, my) = (med(&mut nxv), med(&mut nyv));
                if ((dx[t] - mx).powi(2) + (dy[t] - my).powi(2)).sqrt() > 3.0 {
                    good[t] = false;
                }
            }
        }
    }
    let kept = good.iter().filter(|&&g| g).count();
    // Fill by diffusion from the kept tiles (none kept: no displacement).
    for t in 0..nx * ny {
        if !good[t] {
            dx[t] = 0.0;
            dy[t] = 0.0;
        }
    }
    if kept > 0 {
        let mut known = good.clone();
        for _ in 0..(nx + ny) * 2 {
            let mut changed = false;
            let (sx, sy, sk) = (dx.clone(), dy.clone(), known.clone());
            for j in 0..ny {
                for i in 0..nx {
                    let t = j * nx + i;
                    if good[t] {
                        continue;
                    }
                    let (mut ax, mut ay, mut n) = (0.0, 0.0, 0.0);
                    for (ii, jj) in [
                        (i.wrapping_sub(1), j),
                        (i + 1, j),
                        (i, j.wrapping_sub(1)),
                        (i, j + 1),
                    ] {
                        if ii < nx && jj < ny && sk[jj * nx + ii] {
                            ax += sx[jj * nx + ii];
                            ay += sy[jj * nx + ii];
                            n += 1.0;
                        }
                    }
                    if n > 0.0 {
                        dx[t] = ax / n;
                        dy[t] = ay / n;
                        if !known[t] {
                            known[t] = true;
                            changed = true;
                        }
                    }
                }
            }
            if !changed && known.iter().all(|&k| k) {
                break;
            }
        }
    }
    // One [1 2 1] smoothing each way.
    let smooth = |v: &[f64]| -> Vec<f64> {
        let mut out = vec![0.0; v.len()];
        for j in 0..ny {
            for i in 0..nx {
                let (mut s, mut n) = (0.0, 0.0);
                for (dj, wj) in [(-1isize, 1.0), (0, 2.0), (1, 1.0)] {
                    for (di, wi) in [(-1isize, 1.0), (0, 2.0), (1, 1.0)] {
                        let (ii, jj) = (i as isize + di, j as isize + dj);
                        if ii >= 0 && jj >= 0 && (ii as usize) < nx && (jj as usize) < ny {
                            s += wi * wj * v[jj as usize * nx + ii as usize];
                            n += wi * wj;
                        }
                    }
                }
                out[j * nx + i] = s / n;
            }
        }
        out
    };
    let (dx, dy) = (smooth(&dx), smooth(&dy));
    let mut fx = Vec::with_capacity(nx * ny);
    let mut fy = Vec::with_capacity(nx * ny);
    for j in 0..ny {
        for i in 0..nx {
            let (bx, by) = base_at(i, j);
            fx.push((bx + dx[j * nx + i]) as f32);
            fy.push((by + dy[j * nx + i]) as f32);
        }
    }
    (
        Field {
            nx,
            ny,
            x0,
            y0,
            step_x: step,
            step_y: step,
            dx: fx,
            dy: fy,
        },
        kept,
    )
}

// ---------------------------------------------------------------------------
// the reference
// ---------------------------------------------------------------------------

/// The merged result per colour: the mean of the planes carrying it, and
/// where (full-res, inside the quad) that mean sits.
pub struct Channels {
    pub w: usize,
    pub h: usize,
    pub c: [Img; 3],
    pub pos: [(f64, f64); 3],
}

/// `(dx, dy, channel)` of each plane, the merged planes' layout.
pub fn channels(
    planes: &[Vec<f32>],
    sites: &[(usize, usize, usize)],
    w: usize,
    h: usize,
) -> Result<Channels> {
    ensure!(planes.len() == sites.len(), "planes and sites differ");
    let mut c = [Img::new(w, h), Img::new(w, h), Img::new(w, h)];
    let mut pos = [(0.0, 0.0); 3];
    for (ch, img) in c.iter_mut().enumerate() {
        let idx: Vec<usize> = (0..sites.len()).filter(|&i| sites[i].2 == ch).collect();
        ensure!(!idx.is_empty(), "no plane carries channel {ch}");
        let n = idx.len() as f32;
        img.v.par_iter_mut().enumerate().for_each(|(i, o)| {
            let mut s = 0.0f32;
            for &p in &idx {
                s += planes[p][i];
            }
            *o = s / n;
        });
        let (sx, sy) = idx.iter().fold((0.0, 0.0), |a, &p| {
            (a.0 + sites[p].0 as f64, a.1 + sites[p].1 as f64)
        });
        pos[ch] = (sx / idx.len() as f64, sy / idx.len() as f64);
    }
    Ok(Channels { w, h, c, pos })
}

/// Sample a guide plane at the output grid of a channel.
fn sample(
    guide: &Img,
    site: (f64, f64),
    aff: &Warp,
    pos: (f64, f64),
    w: usize,
    h: usize,
    shift: (f64, f64),
) -> Img {
    let mut out = Img::new(w, h);
    out.v.par_chunks_mut(w).enumerate().for_each(|(y, row)| {
        for (x, o) in row.iter_mut().enumerate() {
            let xf = 2.0 * x as f64 + pos.0 - shift.0;
            let yf = 2.0 * y as f64 + pos.1 - shift.1;
            let (u, v) = aff.apply(xf, yf);
            *o = guide.bilinear((u - site.0) / 2.0, (v - site.1) / 2.0);
        }
    });
    out
}

/// Where a channel's output samples land inside the guide, with margin.
fn coverage(
    gw: usize,
    gh: usize,
    aff: &Warp,
    pos: (f64, f64),
    w: usize,
    h: usize,
    shift: (f64, f64),
) -> Vec<u8> {
    let mut out = vec![0u8; w * h];
    out.par_chunks_mut(w).enumerate().for_each(|(y, row)| {
        for (x, o) in row.iter_mut().enumerate() {
            let xf = 2.0 * x as f64 + pos.0 - shift.0;
            let yf = 2.0 * y as f64 + pos.1 - shift.1;
            let (u, v) = aff.apply(xf, yf);
            let (i, j) = (u / 2.0, v / 2.0);
            *o = u8::from(
                i >= GUIDE_MARGIN
                    && j >= GUIDE_MARGIN
                    && i <= gw as f64 - 1.0 - GUIDE_MARGIN
                    && j <= gh as f64 - 1.0 - GUIDE_MARGIN,
            );
        }
    });
    out
}

/// Nearest-sample a guide u8 mask at a channel's output grid.
fn sample_mask(
    mask: &[u8],
    gw: usize,
    gh: usize,
    aff: &Warp,
    w: usize,
    h: usize,
    shift: (f64, f64),
) -> Vec<u8> {
    let mut out = vec![0u8; w * h];
    out.par_chunks_mut(w).enumerate().for_each(|(y, row)| {
        for (x, o) in row.iter_mut().enumerate() {
            let (u, v) = aff.apply(
                2.0 * x as f64 + 0.5 - shift.0,
                2.0 * y as f64 + 0.5 - shift.1,
            );
            let i = ((u - 0.5) / 2.0).round();
            let j = ((v - 0.5) / 2.0).round();
            if i >= 0.0 && j >= 0.0 && (i as usize) < gw && (j as usize) < gh {
                *o = mask[j as usize * gw + i as usize];
            }
        }
    });
    out
}

/// One registered guide frame's account.
#[derive(Debug, Clone)]
pub struct FrameReport {
    pub path: PathBuf,
    pub position: Option<f64>,
    pub green: Affine,
    pub red: Affine,
    pub blue: Affine,
    pub rms: f64,
    /// Tile shifts against the affine, full-res px: median, p90, max
    /// (textured half of the tiles).
    pub tile_affine: (f64, f64, f64),
    /// The same after the local field.
    pub tile_residual: (f64, f64, f64),
    pub iso: Option<f32>,
    pub pin: f32,
    /// Median of the frame's share of the fusion weight over subject cells.
    pub weight_share: f64,
}

/// The fused guide reference on the merged channels' grids, before flux
/// matching.
pub struct Reference {
    pub g: [Img; 3],
    /// Some guide frame covers the sample.
    pub valid: Vec<u8>,
    /// A guide photosite near the sample is clipped (any frame).
    pub clipped: Vec<u8>,
    pub frames: Vec<FrameReport>,
}

/// Sharpness energy of a green image at [`SHARP_BAND`], pooled to
/// [`CELL_LEVEL`].
fn band_energy(green: &Img, b: usize, to_level: usize) -> Img {
    let g = gauss_chain(green, b + 1);
    let mut e = band(&g, b);
    e.v.par_iter_mut().for_each(|v| *v = *v * *v);
    e.down(to_level - b)
}

/// Build the fused reference.
pub fn build_reference(
    merged: &Channels,
    frames: &[GuideFrame],
    origin: (usize, usize),
    placebo: Placebo,
    pin: f32,
) -> Result<Reference> {
    let (w, h) = (merged.w, merged.h);
    let target = RegTarget::new(merged, pin);
    let shift = match placebo {
        Placebo::Shift(dx, dy) => (dx, dy),
        _ => (0.0, 0.0),
    };
    let sizes = chain(w, h, CELL_LEVEL);
    let e_merged = band_energy(&merged.c[1], SHARP_BAND, CELL_LEVEL);
    let mut num = [Img::new(w, h), Img::new(w, h), Img::new(w, h)];
    let mut den = Img::new(w, h);
    let mut valid_any = vec![0u8; w * h];
    let mut clipped = vec![0u8; w * h];
    let mut reports = Vec::new();
    let mut cell_weights: Vec<Img> = Vec::new();
    let init = Affine::shift([2.0 * origin.0 as f64, 2.0 * origin.1 as f64]);
    let mut prev: Option<Affine> = None;
    for f in frames {
        let t0 = Instant::now();
        let q = decode_quad(&f.path)?;
        let (gw, gh) = (q.planes[0].w, q.planes[0].h);
        // Guide green at the quad centre (0.5, 0.5): the mean of G1 and G2.
        let mut gg = Img::new(gw, gh);
        gg.v.par_iter_mut()
            .zip(q.planes[1].v.par_iter().zip(q.planes[2].v.par_iter()))
            .for_each(|(o, (a, b))| *o = 0.5 * (a + b));
        let start = prev.unwrap_or(init);
        let (green, rms) = register(
            &target,
            1,
            merged.pos[1],
            &gg,
            (0.5, 0.5),
            start,
            REG_TOP,
            1,
        );
        ensure!(
            rms.is_finite(),
            "guide frame {}: the registration found too little overlap",
            f.path.display()
        );
        // Lateral colour: red and blue refine their own affine from green's.
        let (red, _) = register(
            &target,
            0,
            merged.pos[0],
            &q.planes[0],
            SITES[0],
            green,
            3,
            1,
        );
        let (blue, _) = register(
            &target,
            2,
            merged.pos[2],
            &q.planes[3],
            SITES[3],
            green,
            3,
            1,
        );
        // Local registration: tile translations at level 1 against the
        // affine, regularised into a smooth field; a second pass measures
        // what is left.
        let (tnx, tny, fits) = tile_fits(
            &target,
            merged.pos[1],
            &gg,
            (0.5, 0.5),
            &Warp {
                aff: green,
                field: None,
            },
            TILE_LEVEL,
            TILE_SIDE,
        );
        let before_field = tile_stats(&fits);
        let p_tiles = (merged.pos[1].0, merged.pos[1].1);
        let (field, kept) = local_field(tnx, tny, &fits, TILE_LEVEL, TILE_SIDE, p_tiles, None);
        let gwarp = Warp {
            aff: green,
            field: Some(field.clone()),
        };
        let (_, _, fits2) = tile_fits(
            &target,
            merged.pos[1],
            &gg,
            (0.5, 0.5),
            &gwarp,
            TILE_LEVEL,
            TILE_SIDE,
        );
        let tile_residual = tile_stats(&fits2);
        let red = Warp {
            aff: red,
            field: Some(field.clone()),
        };
        let blue = Warp {
            aff: blue,
            field: Some(field),
        };
        let green_aff = green;
        let green = gwarp; // Sample each colour at its output grid.
        let gr = sample(&q.planes[0], SITES[0], &red, merged.pos[0], w, h, shift);
        let g1 = sample(&q.planes[1], SITES[1], &green, merged.pos[1], w, h, shift);
        let g2 = sample(&q.planes[2], SITES[2], &green, merged.pos[1], w, h, shift);
        let mut g_mid = g1;
        g_mid
            .v
            .par_iter_mut()
            .zip(g2.v.par_iter())
            .for_each(|(a, b)| *a = 0.5 * (*a + b));
        let gb = sample(&q.planes[3], SITES[3], &blue, merged.pos[2], w, h, shift);
        let cov = coverage(gw, gh, &green, merged.pos[1], w, h, shift);
        let clip = sample_mask(&q.clip, gw, gh, &green, w, h, shift);
        // Fusion weight on cells, then up to the full grid.
        let e = band_energy(&g_mid, SHARP_BAND, CELL_LEVEL);
        let mut cw = e.clone();
        cw.v.par_iter_mut()
            .zip(e_merged.v.par_iter())
            .for_each(|(o, m)| {
                let r = (*o + 1.0) / (m + 1.0);
                *o = match placebo {
                    Placebo::Far => r.max(1e-6).powf(-FUSION_POWER),
                    _ => r.powf(FUSION_POWER),
                }
                .min(1e30);
            });
        let wfull = up(&cw, &sizes);
        for (n, g) in num.iter_mut().zip([&gr, &g_mid, &gb]) {
            n.v.par_iter_mut()
                .zip(g.v.par_iter())
                .zip(wfull.v.par_iter().zip(cov.par_iter()))
                .for_each(|((n, g), (wt, c))| {
                    if *c != 0 {
                        *n += wt * g;
                    }
                });
        }
        den.v
            .par_iter_mut()
            .zip(wfull.v.par_iter().zip(cov.par_iter()))
            .for_each(|(d, (wt, c))| {
                if *c != 0 {
                    *d += wt;
                }
            });
        valid_any
            .par_iter_mut()
            .zip(cov.par_iter())
            .for_each(|(v, c)| *v |= c);
        clipped
            .par_iter_mut()
            .zip(clip.par_iter())
            .for_each(|(v, c)| *v |= c);
        cell_weights.push(cw);
        eprintln!(
            "guide tone      : {} at {}: scale {:+.0} ppm, rotation {:+.2} mrad, shift ({:+.1}, {:+.1}) px; red/blue scale {:+.0}/{:+.0} ppm against green; fit rms {:.3}; tiles against the affine {:.2}/{:.2}/{:.2} px, after the local field ({kept} of {} tiles kept) {:.2}/{:.2}/{:.2} px (median/p90/max, textured half); {:.1} s",
            f.path
                .file_name()
                .map(|s| s.to_string_lossy().into_owned())
                .unwrap_or_default(),
            f.position
                .map(|p| format!("{p:.0}"))
                .unwrap_or_else(|| "?".into()),
            green_aff.describe().0,
            green_aff.describe().1,
            green_aff.t[0] - 2.0 * origin.0 as f64,
            green_aff.t[1] - 2.0 * origin.1 as f64,
            red.aff.describe().0 - green_aff.describe().0,
            blue.aff.describe().0 - green_aff.describe().0,
            rms,
            before_field.0,
            before_field.1,
            before_field.2,
            tnx * tny,
            tile_residual.0,
            tile_residual.1,
            tile_residual.2,
            t0.elapsed().as_secs_f64()
        );
        reports.push(FrameReport {
            path: f.path.clone(),
            position: f.position,
            green: green_aff,
            red: red.aff,
            blue: blue.aff,
            rms,
            tile_affine: before_field,
            tile_residual,
            iso: q.iso,
            pin: q.pin,
            weight_share: 0.0,
        });
        prev = Some(green_aff);
    }
    // Weight shares on cells.
    if !cell_weights.is_empty() {
        let n = cell_weights[0].v.len();
        let mut shares = vec![Vec::new(); cell_weights.len()];
        for i in 0..n {
            let s: f32 = cell_weights.iter().map(|c| c.v[i]).sum();
            if s > 0.0 {
                for (j, c) in cell_weights.iter().enumerate() {
                    shares[j].push(c.v[i] / s);
                }
            }
        }
        for (r, mut s) in reports.iter_mut().zip(shares) {
            s.sort_by(|a, b| a.total_cmp(b));
            r.weight_share = s.iter().map(|&v| v as f64).sum::<f64>() / s.len().max(1) as f64;
        }
    }
    let mut g = num;
    for gi in g.iter_mut() {
        gi.v.par_iter_mut()
            .zip(den.v.par_iter())
            .for_each(|(v, d)| {
                *v = if *d > 0.0 { *v / d } else { 0.0 };
            });
    }
    let valid: Vec<u8> = valid_any
        .par_iter()
        .zip(den.v.par_iter())
        .map(|(v, d)| u8::from(*v != 0 && *d > 0.0))
        .collect();
    Ok(Reference {
        g,
        valid,
        clipped,
        frames: reports,
    })
}

// ---------------------------------------------------------------------------
// flux match, masks, correction
// ---------------------------------------------------------------------------

/// A per-channel gain `exp(poly2(x, y))` (x, y the cell grid normalised to
/// [-1, 1]) and an offset, DN.
#[derive(Debug, Clone, Copy)]
pub struct Flux {
    pub coef: [f64; 6],
    pub offset: f64,
    /// The gain applied (one number per channel).
    pub centre: f64,
    /// The range over the frame of a quadratic fit (diagnostic only).
    pub field_range: (f64, f64),
    pub cells: usize,
}

impl Flux {
    fn gain(&self, xn: f64, yn: f64) -> f64 {
        let c = self.coef;
        (c[0] + c[1] * xn + c[2] * yn + c[3] * xn * xn + c[4] * xn * yn + c[5] * yn * yn).exp()
    }
}

fn poly_terms(xn: f64, yn: f64) -> [f64; 6] {
    [1.0, xn, yn, xn * xn, xn * yn, yn * yn]
}

/// Cell means of `img` where `w` holds, on the cell grid.
fn cell_means(img: &Img, w: &Img, levels: usize) -> (Img, Img) {
    let mut wi = img.clone();
    wi.v.par_iter_mut()
        .zip(w.v.par_iter())
        .for_each(|(v, w)| *v *= w);
    let n = wi.down(levels);
    let d = w.down(levels);
    let mut m = n;
    m.v.par_iter_mut().zip(d.v.par_iter()).for_each(|(v, d)| {
        *v = if *d > 1e-3 { *v / d } else { f32::NAN };
    });
    (m, d)
}

/// Fit the flux match of one channel on cells.
fn fit_flux(m: &Img, g: &Img, cover: &Img, bright: f32, ground_cells: &[usize]) -> Result<Flux> {
    let (w, h) = (m.w, m.h);
    let norm = |x: usize, y: usize| {
        (
            2.0 * (x as f64 + 0.5) / w as f64 - 1.0,
            2.0 * (y as f64 + 0.5) / h as f64 - 1.0,
        )
    };
    let mut pts: Vec<(f64, f64, f64)> = Vec::new();
    for y in 0..h {
        for x in 0..w {
            let i = y * w + x;
            let (mv, gv) = (m.v[i], g.v[i]);
            if cover.v[i] > 0.9 && mv > bright && gv > 0.0 && mv.is_finite() && gv.is_finite() {
                let (xn, yn) = norm(x, y);
                pts.push((xn, yn, (mv as f64 / gv as f64).ln()));
            }
        }
    }
    ensure!(
        pts.len() >= 24,
        "too few bright cells ({}) to match the guide's flux",
        pts.len()
    );
    let mut keep = vec![true; pts.len()];
    let mut coef = [0.0f64; 6];
    for _round in 0..4 {
        let mut ata = [[0.0f64; 8]; 8];
        let mut atb = [0.0f64; 8];
        for (p, k) in pts.iter().zip(&keep) {
            if !*k {
                continue;
            }
            let t = poly_terms(p.0, p.1);
            for a in 0..6 {
                atb[a] += t[a] * p.2;
                for b in 0..6 {
                    ata[a][b] += t[a] * t[b];
                }
            }
        }
        // A little ridge on the curvature terms keeps a sparse cover sane.
        for (a, row) in ata.iter_mut().enumerate().take(6).skip(3) {
            row[a] += 1e-3 * pts.len() as f64;
        }
        let sol = solve(&ata, &atb, 6).context("flux fit is singular")?;
        coef.copy_from_slice(&sol[..6]);
        let mut res: Vec<f64> = pts
            .iter()
            .map(|p| {
                let t = poly_terms(p.0, p.1);
                (p.2 - (0..6).map(|a| t[a] * coef[a]).sum::<f64>()).abs()
            })
            .collect();
        let mut sorted = res.clone();
        sorted.sort_by(|a, b| a.total_cmp(b));
        let mad = sorted[sorted.len() / 2].max(1e-4);
        for (k, r) in keep.iter_mut().zip(res.iter_mut()) {
            *k = *r <= 3.0 * 1.4826 * mad;
        }
    }
    // The quadratic is a diagnostic: how much large-scale difference there
    // is (vignetting changes with aperture; a veil of out-of-focus light
    // over the subject is also smooth, and a fitted field would keep it).
    // The gain applied is one number per channel, the median ratio.
    let field = Flux {
        coef,
        offset: 0.0,
        centre: 0.0,
        field_range: (0.0, 0.0),
        cells: 0,
    };
    let mut field_range = (f64::INFINITY, f64::NEG_INFINITY);
    for y in 0..h {
        for x in 0..w {
            let (xn, yn) = norm(x, y);
            let gn = field.gain(xn, yn);
            field_range.0 = field_range.0.min(gn);
            field_range.1 = field_range.1.max(gn);
        }
    }
    let mut logs: Vec<f64> = pts.iter().map(|p| p.2).collect();
    logs.sort_by(|a, b| a.total_cmp(b));
    let ln_gain = logs[logs.len() / 2];
    let mut flux = Flux {
        coef: [ln_gain, 0.0, 0.0, 0.0, 0.0, 0.0],
        offset: 0.0,
        centre: ln_gain.exp(),

        field_range,
        cells: pts.len(),
    };
    // Offset: the far ground stays where the stack put it.
    let mut diffs: Vec<f64> = ground_cells
        .iter()
        .filter(|&&i| m.v[i].is_finite() && g.v[i].is_finite())
        .map(|&i| {
            let (xn, yn) = norm(i % w, i / w);
            m.v[i] as f64 - flux.gain(xn, yn) * g.v[i] as f64
        })
        .collect();
    if !diffs.is_empty() {
        diffs.sort_by(|a, b| a.total_cmp(b));
        flux.offset = diffs[diffs.len() / 2];
    }
    Ok(flux)
}

/// The gain field of a flux match at full resolution.
fn gain_field(flux: &Flux, w: usize, h: usize, cells: LevelSize) -> Img {
    let mut out = Img::new(w, h);
    let f = (1usize << CELL_LEVEL) as f64;
    out.v.par_chunks_mut(w).enumerate().for_each(|(y, row)| {
        for (x, o) in row.iter_mut().enumerate() {
            // the cell grid's normalised coordinates of this sample
            let cx = x as f64 / f;
            let cy = y as f64 / f;
            let xn = 2.0 * (cx + 0.5) / cells.width as f64 - 1.0;
            let yn = 2.0 * (cy + 0.5) / cells.height as f64 - 1.0;
            *o = flux.gain(xn, yn) as f32;
        }
    });
    out
}

/// The per-band comparison of the matched reference with the stack.
#[derive(Debug, Clone, Copy)]
pub struct BandRow {
    pub level: usize,
    /// Reference band power over the stack's, on subject samples.
    pub power_ratio: f64,
    /// Correlation of the two bands' coefficients, subject samples.
    pub coherence: f64,
    /// On ground samples: the reference's band power over the stack's
    /// (noise), and the reference's band rms, DN.
    pub ground_ratio: f64,
    pub ground_rms: f64,
}

/// What the step did.
pub struct Outcome {
    /// Correction per channel, on the channels' grids.
    pub correction: [Img; 3],
    pub flux: [Flux; 3],
    /// After the equalisation of the replaced bands.
    pub bands: Vec<BandRow>,
    /// Before it: the evidence for `K`.
    pub bands_raw: Vec<BandRow>,
    /// Per channel, the factor applied to each replaced band (`K..`).
    pub equal: Vec<Vec<f64>>,
    /// The flux-matched reference (`g G + b`).
    pub matched: [Img; 3],
    pub weight: Img,
    pub trust_cells: Img,
    pub specular_share: f64,
    pub trusted_share: f64,
    pub ground_level: [f64; 3],
    /// Glints: median of matched reference over stack at bright sites and
    /// at diffuse sites.
    pub glint_ratio: (f64, f64),
    pub frames: Vec<FrameReport>,
    pub level: usize,
}

/// The reference's trust at cells: its band `K-1` power over the stack's,
/// ramped from [`TRUST_LO`] to [`TRUST_HI`]; cells where the stack's band
/// energy is at the ground's (nothing to defocus) count as trusted.
pub fn trust(e_ref: &Img, e_stack: &Img, e_ground: f32) -> Img {
    let mut t = e_ref.clone();
    t.v.par_iter_mut()
        .zip(e_stack.v.par_iter())
        .for_each(|(o, s)| {
            if !(*s > 4.0 * e_ground) {
                *o = 1.0;
                return;
            }
            let r = *o / s;
            *o = ((r - TRUST_LO) / (TRUST_HI - TRUST_LO)).clamp(0.0, 1.0);
        });
    // One cell of erosion: a defocused neighbour's blur reaches over.
    let (w, h) = (t.w, t.h);
    let src = t.v.clone();
    for y in 0..h {
        for x in 0..w {
            let mut m = 1.0f32;
            for yy in y.saturating_sub(1)..=(y + 1).min(h - 1) {
                for xx in x.saturating_sub(1)..=(x + 1).min(w - 1) {
                    m = m.min(src[yy * w + xx]);
                }
            }
            t.v[y * w + x] = m;
        }
    }
    t
}

fn percentile(v: &mut [f32], q: f64) -> f32 {
    if v.is_empty() {
        return f32::NAN;
    }
    let i = ((v.len() - 1) as f64 * q).round() as usize;
    v.select_nth_unstable_by(i, |a, b| a.total_cmp(b));
    v[i]
}

/// Everything after the reference: flux match, masks, band table and the
/// correction.
pub fn correct(
    merged: &Channels,
    reference: Reference,
    pin: f32,
    k: usize,
    apertures: Option<(f64, f64)>,
) -> Result<Outcome> {
    let (w, h) = (merged.w, merged.h);
    let sizes = chain(w, h, CELL_LEVEL.max(k));
    let cells = sizes[CELL_LEVEL];
    // Specular: either side over the threshold, or a clipped guide site.
    let raw_spec: Vec<u8> = (0..w * h)
        .into_par_iter()
        .map(|i| {
            let over = (0..3).any(|c| {
                !(merged.c[c].v[i] <= SPECULAR_FRACTION * pin)
                    || !(reference.g[c].v[i] <= SPECULAR_FRACTION * pin)
            });
            u8::from(over || reference.clipped[i] != 0)
        })
        .collect();
    let spec = dilate(&raw_spec, w, h, SPECULAR_DILATE);
    let specular_share = spec.iter().map(|&v| v as f64).sum::<f64>() / (w * h) as f64;
    // Ground: the darkest cells of the stack's green.
    let mut base = Img::new(w, h);
    base.v
        .par_iter_mut()
        .enumerate()
        .for_each(|(i, v)| *v = f32::from(spec[i] == 0 && reference.valid[i] != 0));
    let (m_cells_g, cover) = cell_means(&merged.c[1], &base, CELL_LEVEL);
    let mut lv: Vec<f32> = m_cells_g
        .v
        .iter()
        .zip(&cover.v)
        .filter(|(m, c)| m.is_finite() && **c > 0.9)
        .map(|(m, _)| *m)
        .collect();
    ensure!(lv.len() >= 32, "too few usable cells ({})", lv.len());
    let p5 = percentile(&mut lv, 0.05);
    let ground_cut = 2.0 * p5.max(0.0) + 0.002 * pin;
    let ground_cells: Vec<usize> = (0..m_cells_g.v.len())
        .filter(|&i| cover.v[i] > 0.9 && m_cells_g.v[i] <= ground_cut)
        .collect();
    // Bright cells per channel: the top 30 % of usable cells, and at least
    // four times the channel's 5th percentile.
    let bright_of = |mc: &Img, cov: &Img| -> f32 {
        let mut v: Vec<f32> =
            mc.v.iter()
                .zip(&cov.v)
                .filter(|(m, c)| m.is_finite() && **c > 0.9)
                .map(|(m, _)| *m)
                .collect();
        let p70 = percentile(&mut v, 0.70);
        let p5c = percentile(&mut v, 0.05).max(0.0);
        p70.max(4.0 * p5c)
    };
    // Flux match per channel on cells, first without trust, then again
    // with it.
    let match_all = |weight: &Img| -> Result<(Vec<Flux>, Vec<Img>, [f64; 3])> {
        let mut fluxes = Vec::new();
        let mut matched: Vec<Img> = Vec::new();
        let mut ground_level = [0.0; 3];
        for c in 0..3 {
            let (mc, cov) = cell_means(&merged.c[c], weight, CELL_LEVEL);
            let (gc, _) = cell_means(&reference.g[c], weight, CELL_LEVEL);
            let bright = bright_of(&mc, &cov);
            let flux = fit_flux(&mc, &gc, &cov, bright, &ground_cells)
                .with_context(|| ["red", "green", "blue"][c])?;
            let gain = gain_field(&flux, w, h, cells);
            let mut m = reference.g[c].clone();
            m.v.par_iter_mut()
                .zip(gain.v.par_iter())
                .for_each(|(v, g)| *v = *v * g + flux.offset as f32);
            let mut gl: Vec<f32> = ground_cells
                .iter()
                .map(|&i| mc.v[i])
                .filter(|v| v.is_finite())
                .collect();
            ground_level[c] = percentile(&mut gl, 0.5) as f64;
            fluxes.push(flux);
            matched.push(m);
        }
        Ok((fluxes, matched, ground_level))
    };
    let (_, first, _) = match_all(&base)?;
    // Trust from the matched reference's band K-1 against the stack's, at
    // cells.
    let kb = k - 1;
    let tl = CELL_LEVEL.max(kb);
    let e_ref = band_energy(&first[1], kb, tl);
    let e_stack = band_energy(&merged.c[1], kb, tl);
    drop(first);
    let trust_cells = if tl == CELL_LEVEL {
        let e_ground = {
            let mut v: Vec<f32> = ground_cells.iter().map(|&i| e_stack.v[i]).collect();
            if v.is_empty() {
                0.0
            } else {
                percentile(&mut v, 0.5)
            }
        };
        trust(&e_ref, &e_stack, e_ground)
    } else {
        // K-1 coarser than the cell level: trust everything covered.
        let mut t = Img::new(cells.width, cells.height);
        t.v.fill(1.0);
        t
    };
    let trust_full = up(&trust_cells, &sizes[..=CELL_LEVEL]);
    // The usable weight, pixel level.
    let mut weight = Img::new(w, h);
    weight.v.par_iter_mut().enumerate().for_each(|(i, v)| {
        *v = if spec[i] == 0 && reference.valid[i] != 0 {
            trust_full.v[i].clamp(0.0, 1.0)
        } else {
            0.0
        };
    });
    let trusted_share = weight.v.iter().map(|&v| v as f64).sum::<f64>() / (w * h) as f64;
    let (fluxes, matched, ground_level) = match_all(&weight)?;
    // The band table before equalisation is the evidence for K.
    let bands_raw = band_table(&merged.c[1], &matched[1], &weight, &spec, ground_cut, 7);
    // Equalise the reference's replaced bands to the stack's: diffraction
    // at the guide's aperture lowers its coarse-band contrast (the light
    // goes into a wide skirt: glow around bright features in the guide).
    let mut equal = Vec::new();
    let matched: Vec<Img> = matched
        .into_iter()
        .enumerate()
        .map(|(c, g)| {
            let a: Vec<f64> = (k..7)
                .map(|b| match apertures {
                    Some((fs, fg)) => diffraction_factor(c, b, fs, fg),
                    None => 1.0,
                })
                .collect();
            let eq = equalize(&g, k, &a);
            equal.push(a);
            eq
        })
        .collect();
    // Glints and aperture: matched over stack at bright and diffuse sites.
    let glint_ratio = {
        let m1 = merged.c[1].down(1);
        let g1 = matched[1].down(1);
        let clip = &reference.clipped;
        let (w1, _h1) = (m1.w, m1.h);
        let mut bright_r = Vec::new();
        let mut diffuse_r = Vec::new();
        for (i, (mv, gv)) in m1.v.iter().zip(&g1.v).enumerate() {
            let (x, y) = (2 * (i % w1), 2 * (i / w1));
            if x >= w || y >= h || clip[y * w + x] != 0 || reference.valid[y * w + x] == 0 {
                continue;
            }
            if *mv > 0.25 * pin && *mv < 0.75 * pin {
                bright_r.push(gv / mv);
            } else if *mv > 0.02 * pin && *mv < 0.08 * pin {
                diffuse_r.push(gv / mv);
            }
        }
        (
            percentile(&mut bright_r, 0.5) as f64,
            percentile(&mut diffuse_r, 0.5) as f64,
        )
    };
    // Band table on green, after equalisation.
    let bands = band_table(&merged.c[1], &matched[1], &weight, &spec, ground_cut, 7);
    // The correction.
    let den = weight.down(k);
    let mut correction: Vec<Img> = (0..3)
        .map(|c| coarse_correction(&merged.c[c], &matched[c], &weight, &den, k))
        .collect();
    // The ground is never lifted: where the stack's green (level 2) is
    // within twice the ground's level the correction may only darken,
    // ramping to the full correction at four times it.
    let g0 = ground_level[1].max(1.0) as f32;
    let lift = {
        let sizes2 = chain(w, h, 2);
        let l2 = merged.c[1].down(2);
        let mut s = up(&l2, &sizes2);
        s.v.par_iter_mut()
            .for_each(|v| *v = ((*v - 2.0 * g0) / (2.0 * g0)).clamp(0.0, 1.0));
        s
    };
    for corr in correction.iter_mut() {
        corr.v
            .par_iter_mut()
            .zip(lift.v.par_iter())
            .for_each(|(c, s)| {
                if *c > 0.0 {
                    *c *= s;
                }
            });
    }
    let to3 = |v: Vec<Img>| -> [Img; 3] {
        let mut it = v.into_iter();
        [it.next().unwrap(), it.next().unwrap(), it.next().unwrap()]
    };
    Ok(Outcome {
        correction: to3(correction),
        flux: [fluxes[0], fluxes[1], fluxes[2]],
        bands,
        bands_raw,
        equal,
        matched: to3(matched),
        weight,
        trust_cells,
        specular_share,
        trusted_share,
        ground_level,
        glint_ratio,
        frames: reference.frames,
        level: k,
    })
}

/// `N_eff / N` of the owner's rig: N_eff 13.1 MEASURED at f/5.6 on the
/// A7CR with the 100 mm macro and the 2x teleconverter (survey 2026-11-28).
/// Only the guide's diffraction compensation reads it.
pub const NEFF_PER_F: f64 = 13.1 / 5.6;
/// The quad grid's pitch, um (two A7CR photosites of 3.76 um).
pub const PITCH_QUAD_UM: f64 = 7.52;
/// Nominal wavelengths of the three colours, um (as the optical restore).
const LAMBDA_UM: [f64; 3] = [0.600, 0.535, 0.465];

/// The incoherent diffraction MTF of a circular pupil at `x = nu / cutoff`.
fn airy_mtf(x: f64) -> f64 {
    let x = x.clamp(0.0, 1.0);
    (2.0 / std::f64::consts::PI) * (x.acos() - x * (1.0 - x * x).sqrt())
}

/// How much more contrast the stack's aperture passes than the guide's in
/// band `b` of colour `c`: the ratio of the two Airy MTFs at the band's
/// effective frequency, `0.22 / 2^b` cycles per quad px (which reproduces a
/// simulated 1/f field through the engine's pyramid within 1 %:
/// `diffraction.py` in the record).
pub fn diffraction_factor(c: usize, b: usize, f_stack: f64, f_guide: f64) -> f64 {
    let nu = 0.22 / (1u64 << b) as f64;
    let cut = |f: f64| PITCH_QUAD_UM / (LAMBDA_UM[c] * NEFF_PER_F * f);
    let g = airy_mtf(nu / cut(f_guide));
    if !(g > 0.05) {
        return 1.0;
    }
    airy_mtf(nu / cut(f_stack)) / g
}

/// Scale the reference's bands `k..` (to the coarsest of seven) by
/// `factors[b - k]`: the guide's diffraction skirt (light its stopped-down
/// pupil spreads over tens of pixels around everything bright) taken back
/// to the stack's aperture.
fn equalize(refr: &Img, k: usize, factors: &[f64]) -> Img {
    let n = 7usize.min(
        chain(refr.w, refr.h, 7)
            .iter()
            .take_while(|s| s.width >= 16 && s.height >= 16)
            .count()
            - 1,
    );
    let gr = gauss_chain(refr, n);
    let sizes = chain(refr.w, refr.h, n);
    let mut out = refr.clone();
    for b in k..n {
        let a = factors.get(b - k).copied().unwrap_or(1.0);
        if a == 1.0 {
            continue;
        }
        let mut scaled = band(&gr, b);
        scaled.v.par_iter_mut().for_each(|v| *v *= (a - 1.0) as f32);
        let add = up(&scaled, &sizes[..=b]);
        out.v
            .par_iter_mut()
            .zip(add.v.par_iter())
            .for_each(|(o, d)| *o += d);
    }
    out
}
/// `E^K( R^K(w (g - m)) / max(R^K(w), COVER_FLOOR) )`, with `den` =
/// `R^K(w)`: with `w = 1` everywhere, `m` plus this is the stack's bands
/// finer than `K` with `g`'s level-`K` Gaussian collapsed under them.
pub fn coarse_correction(m: &Img, g: &Img, weight: &Img, den: &Img, k: usize) -> Img {
    let sizes = chain(m.w, m.h, k);
    let mut d = g.clone();
    d.v.par_iter_mut()
        .zip(m.v.par_iter())
        .zip(weight.v.par_iter())
        .for_each(|((g, m), wt)| *g = wt * (*g - m));
    let mut n = d.down(k);
    n.v.par_iter_mut()
        .zip(den.v.par_iter())
        .for_each(|(v, d)| *v /= d.max(COVER_FLOOR));
    up(&n, &sizes)
}

/// Per level: power ratio and coherence of the reference's band against the
/// stack's on usable subject samples; on ground samples, the noise power
/// ratio and the reference's band rms.
fn band_table(
    stack: &Img,
    refr: &Img,
    weight: &Img,
    spec: &[u8],
    ground_cut: f32,
    n: usize,
) -> Vec<BandRow> {
    let gs = gauss_chain(stack, n);
    let gr = gauss_chain(refr, n);
    let mut usable = Img::new(stack.w, stack.h);
    usable.v.par_iter_mut().enumerate().for_each(|(i, v)| {
        *v = if spec[i] == 0 && weight.v[i] > 0.99 {
            1.0
        } else {
            0.0
        };
    });
    let gu = gauss_chain(&usable, n);
    let mut rows = Vec::new();
    for k in 0..n {
        let bs = band(&gs, k);
        let br = band(&gr, k);
        let (mut sss, mut srr, mut ssr, mut gss, mut grr, mut gn) =
            (0.0f64, 0.0f64, 0.0f64, 0.0f64, 0.0f64, 0.0f64);
        for i in 0..bs.v.len() {
            if gu[k].v[i] < 0.999 {
                continue;
            }
            let (s, r) = (bs.v[i] as f64, br.v[i] as f64);
            if gs[k].v[i] <= ground_cut {
                gss += s * s;
                grr += r * r;
                gn += 1.0;
            } else {
                sss += s * s;
                srr += r * r;
                ssr += s * r;
            }
        }
        rows.push(BandRow {
            level: k,
            power_ratio: srr / sss.max(1e-30),
            coherence: ssr / (sss * srr).sqrt().max(1e-30),
            ground_ratio: grr / gss.max(1e-30),
            ground_rms: (grr / gn.max(1.0)).sqrt(),
        });
    }
    rows
}

/// Add the correction to every plane, each at its own site.
pub fn add_to_planes(
    planes: &mut [Vec<f32>],
    sites: &[(usize, usize, usize)],
    merged_pos: &[(f64, f64); 3],
    corr: &[Img; 3],
) {
    for (p, &(dx, dy, c)) in planes.iter_mut().zip(sites) {
        let img = &corr[c];
        let (ox, oy) = (
            (dx as f64 - merged_pos[c].0) / 2.0,
            (dy as f64 - merged_pos[c].1) / 2.0,
        );
        let w = img.w;
        p.par_chunks_mut(w).enumerate().for_each(|(y, row)| {
            for (x, v) in row.iter_mut().enumerate() {
                *v += img.bilinear(x as f64 + ox, y as f64 + oy);
            }
        });
    }
}

// ---------------------------------------------------------------------------
// the step
// ---------------------------------------------------------------------------

/// What the merge hands over.
pub struct Inputs<'a> {
    pub planes: &'a mut Vec<Vec<f32>>,
    /// `(dx, dy, channel)` per plane.
    pub sites: Vec<(usize, usize, usize)>,
    pub width: usize,
    pub height: usize,
    /// The analysis grid's origin on the full quad grid.
    pub origin: (usize, usize),
    /// The stack's raw pin, white - black, DN.
    pub pin: f32,
    pub stack_dir: &'a Path,
}

/// Run the step if [`ENV`] asks for it. Off: returns at once and touches
/// nothing.
pub fn apply_if_requested(inp: Inputs) -> Result<()> {
    let Mode::On { when, placebo } = mode()? else {
        return Ok(());
    };
    let k = level()?;
    let t0 = Instant::now();
    let source = std::env::var_os(SOURCE_ENV)
        .filter(|s| !s.is_empty())
        .map(PathBuf::from);
    let (index, frames) = discover(inp.stack_dir, source.as_deref())?.with_context(|| {
        format!(
            "{ENV} is on but {} has no guide/guide.json (name one with {SOURCE_ENV})",
            inp.stack_dir.display()
        )
    })?;
    let frames = select(frames, when);
    ensure!(
        !frames.is_empty(),
        "{ENV}: {} lists no guide frames for {when:?}",
        index.display()
    );
    ensure!(
        (1usize << (k + 1)) * 8 <= inp.width.min(inp.height),
        "{LEVEL_ENV}={k}: the output is too small for that level"
    );
    eprintln!(
        "guide tone      : {ENV} {:?} {:?}: bands {k} and coarser and the base from {} guide frame(s) of {}",
        when,
        placebo,
        frames.len(),
        index.display()
    );
    let merged = channels(inp.planes, &inp.sites, inp.width, inp.height)?;
    let reference = build_reference(&merged, &frames, inp.origin, placebo, inp.pin)?;
    let apertures = apertures(inp.stack_dir, &frames);
    match apertures {
        Some((fs, fg)) => eprintln!(
            "guide tone      : stack f/{fs:.1}, guide f/{fg:.1}: the guide's replaced bands are taken back to the stack's aperture (Airy, N_eff/N {NEFF_PER_F:.3})"
        ),
        None => eprintln!(
            "guide tone      : apertures unknown (manifest FNumber or guide f_number missing): no diffraction compensation"
        ),
    }
    let out = correct(&merged, reference, inp.pin, k, apertures)?;
    report(&out, inp.pin);
    if let Some(dir) = std::env::var_os(DEBUG_ENV).filter(|s| !s.is_empty()) {
        dump(
            Path::new(&dir),
            &merged,
            &out,
            &inp.sites,
            inp.pin,
            inp.stack_dir,
            inp.origin,
        )?;
    }
    add_to_planes(inp.planes, &inp.sites, &merged.pos, &out.correction);
    eprintln!(
        "guide tone      : applied in {:.1} s",
        t0.elapsed().as_secs_f64()
    );
    Ok(())
}

/// The stack's f-number (its manifest's `FNumber`, hundredths) and the
/// guide frames' (their index, all equal), when both are known.
pub fn apertures(stack_dir: &Path, frames: &[GuideFrame]) -> Option<(f64, f64)> {
    let text = std::fs::read_to_string(stack_dir.join("manifest.json")).ok()?;
    let v: serde_json::Value = serde_json::from_str(&text).ok()?;
    let fs = v
        .pointer("/initial_status/properties/FNumber/value")
        .and_then(|x| x.as_f64())?
        / 100.0;
    let fg = frames.first()?.f_number?;
    let same = frames.iter().all(|f| f.f_number == Some(fg));
    (same && fs > 0.0 && fg > 0.0).then_some((fs, fg))
}

fn report(out: &Outcome, pin: f32) {
    for (c, f) in out.flux.iter().enumerate() {
        eprintln!(
            "guide tone      : {} gain {:.4} ({} cells; a quadratic would range {:.4}..{:.4} over the frame), offset {:+.2} DN; ground {:.2} DN",
            ["red", "green", "blue"][c],
            f.centre,
            f.cells,
            f.field_range.0,
            f.field_range.1,
            f.offset,
            out.ground_level[c]
        );
    }
    eprintln!(
        "guide tone      : specular/clipped {:.2} % of the frame; weight mean {:.3}; glints at f/22 read {:.3} of the stack (bright sites), diffuse {:.3}",
        100.0 * out.specular_share,
        out.trusted_share,
        out.glint_ratio.0,
        out.glint_ratio.1
    );
    let mut t: Vec<f32> = out.trust_cells.v.clone();
    let low = t.iter().filter(|&&v| v < 0.5).count() as f64 / t.len().max(1) as f64;
    eprintln!(
        "guide tone      : trust cells under 0.5: {:.1} %, median {:.2}",
        100.0 * low,
        percentile(&mut t, 0.5)
    );
    for (b, e) in out.bands_raw.iter().zip(&out.bands) {
        eprintln!(
            "guide tone band : {} power {:.3} coherence {:.3} | ground power {:.2} rms {:.3} DN{}",
            b.level,
            b.power_ratio,
            b.coherence,
            b.ground_ratio,
            b.ground_rms,
            if b.level >= out.level {
                format!(
                    "  (replaced; equalised x{:.3}/{:.3}/{:.3} R/G/B -> power {:.3})",
                    out.equal[0]
                        .get(b.level - out.level)
                        .copied()
                        .unwrap_or(1.0),
                    out.equal[1]
                        .get(b.level - out.level)
                        .copied()
                        .unwrap_or(1.0),
                    out.equal[2]
                        .get(b.level - out.level)
                        .copied()
                        .unwrap_or(1.0),
                    e.power_ratio
                )
            } else {
                String::new()
            }
        );
    }
    let mut cg: Vec<f32> = out.correction[1].v.iter().map(|v| v.abs()).collect();
    let p50 = percentile(&mut cg, 0.5);
    let p99 = percentile(&mut cg, 0.99);
    let p999 = percentile(&mut cg, 0.999);
    eprintln!(
        "guide tone      : |green correction| median {:.3} DN, p99 {:.2}, p99.9 {:.2} (pin {:.0})",
        p50, p99, p999, pin
    );
}

fn write_f32(path: &Path, img: &Img) -> Result<()> {
    let mut bytes = Vec::with_capacity(img.v.len() * 4);
    for v in &img.v {
        bytes.extend_from_slice(&v.to_le_bytes());
    }
    std::fs::write(path, bytes).with_context(|| path.display().to_string())
}

fn dump(
    dir: &Path,
    merged: &Channels,
    out: &Outcome,
    sites: &[(usize, usize, usize)],
    pin: f32,
    stack: &Path,
    origin: (usize, usize),
) -> Result<()> {
    std::fs::create_dir_all(dir)?;
    for c in 0..3 {
        write_f32(&dir.join(format!("merged-{c}.f32")), &merged.c[c])?;
        write_f32(&dir.join(format!("matched-{c}.f32")), &out.matched[c])?;
        write_f32(&dir.join(format!("correction-{c}.f32")), &out.correction[c])?;
    }
    write_f32(&dir.join("weight.f32"), &out.weight)?;
    write_f32(&dir.join("trust-cells.f32"), &out.trust_cells)?;
    let meta = serde_json::json!({
        "width": merged.w, "height": merged.h,
        "cells": [out.trust_cells.w, out.trust_cells.h],
        "pos": merged.pos, "sites": sites, "pin": pin, "level": out.level,
        "stack": stack, "origin": [origin.0, origin.1],
        "flux": out.flux.iter().map(|f| serde_json::json!({"coef": f.coef, "offset": f.offset, "centre": f.centre, "field_range": [f.field_range.0, f.field_range.1], "cells": f.cells})).collect::<Vec<_>>(),
        "ground_level": out.ground_level,
        "frames": out.frames.iter().map(|f| serde_json::json!({
            "path": f.path, "position": f.position, "green": {"a": f.green.a, "t": f.green.t},
            "red": {"a": f.red.a, "t": f.red.t}, "blue": {"a": f.blue.a, "t": f.blue.t},
            "rms": f.rms, "tile_affine": [f.tile_affine.0, f.tile_affine.1, f.tile_affine.2], "tile_residual": [f.tile_residual.0, f.tile_residual.1, f.tile_residual.2],
            "iso": f.iso, "pin": f.pin, "weight_share": f.weight_share})).collect::<Vec<_>>(),
        "bands": out.bands.iter().map(|b| serde_json::json!({"level": b.level, "power_ratio": b.power_ratio, "coherence": b.coherence, "ground_ratio": b.ground_ratio, "ground_rms": b.ground_rms})).collect::<Vec<_>>(),
        "bands_raw": out.bands_raw.iter().map(|b| serde_json::json!({"level": b.level, "power_ratio": b.power_ratio, "coherence": b.coherence, "ground_ratio": b.ground_ratio, "ground_rms": b.ground_rms})).collect::<Vec<_>>(),
        "equal": out.equal,
        "specular_share": out.specular_share, "trusted_share": out.trusted_share, "glint_ratio": [out.glint_ratio.0, out.glint_ratio.1],
    });
    std::fs::write(dir.join("meta.json"), serde_json::to_string_pretty(&meta)?)?;
    Ok(())
}

#[cfg(test)]
#[path = "guide-tone-tests.rs"]
mod tests;
