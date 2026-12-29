//! The neighbourhood stage: heals, then the layers before the curve, then
//! backdrop clean-up, then glints, on the master's linear samples before the
//! per-pixel development.
//!
//! Every output pixel is a function of the samples within `halo()` of it
//! (edges repeated), evaluated in a fixed order, so a patch computed with its
//! halo is bit-identical to the same pixels of a whole-photograph pass. The
//! export and `render_display_region_mode` both use `Neighbourhood::region`.
//!
//! Supports are fixed fractions of the photograph's long edge, so a preview
//! raster and the master see the same physical neighbourhood: the backdrop
//! key averages over about 1/3000 of the long edge and the backdrop smooths
//! over about 1/800 (2 and 9 px on a 7032 px master). The ground key blurs
//! over sigma 3/9504 of the long edge and takes its maximum over a disc of
//! 8/9504: the engine's GT1 supports (1.5 and 4 quads) on the A7CR's 9504 px
//! four-shot master, 3 and 8 px there.
use crate::{Backdrop, BackdropKey, DevelopmentRecipe, Heal, LinearImage, recipe::luma};
use rayon::prelude::*;

const KEY_FRACTION: f64 = 1.0 / 3000.0;
const SMOOTH_FRACTION: f64 = 1.0 / 800.0;
/// The ground key's blur, sigma as a fraction of the long edge.
pub(crate) const GROUND_SIGMA_FRACTION: f64 = 3.0 / 9504.0;
/// The radius of the disc the ground key takes its maximum over.
pub(crate) const GROUND_RADIUS_FRACTION: f64 = 8.0 / 9504.0;
/// Inner part of a heal at full strength; the rest is a smooth edge.
const HEAL_FEATHER: f32 = 0.3;
/// The ring that matches source tone to destination, in radii.
const HEAL_RING: [f64; 2] = [1.05, 1.35];
const BAND_ROWS: usize = 256;

pub(crate) struct PreparedHeal {
    centre: [f64; 2],
    radius: [f64; 2],
    pub offset: [i64; 2],
    pub gain: [f32; 3],
    lo: [i64; 2],
    hi: [i64; 2],
}

impl PreparedHeal {
    /// How much of this heal lies over a pixel; `None` where nothing of it does.
    #[inline]
    pub(crate) fn weight(&self, x: i64, y: i64) -> Option<f32> {
        if x < self.lo[0] || x > self.hi[0] || y < self.lo[1] || y > self.hi[1] {
            return None;
        }
        let dx = (x as f64 + 0.5 - self.centre[0]) / self.radius[0];
        let dy = (y as f64 + 0.5 - self.centre[1]) / self.radius[1];
        let w = crate::recipe::feathered_weight(1.0 - dx.hypot(dy) as f32, HEAL_FEATHER);
        (w > 0.0).then_some(w)
    }

    /// The columns of row `y` that it may lie over.
    pub(crate) fn columns(&self, y: i64) -> std::ops::RangeInclusive<i64> {
        let here = (self.lo[1]..=self.hi[1]).contains(&y);
        self.lo[0]..=if here { self.hi[0] } else { self.lo[0] - 1 }
    }
}

/// The ground key's operator at one image size.
#[derive(Clone, Debug)]
pub(crate) struct GroundKernel {
    /// Normalised Gaussian taps, `2 * reach + 1` of them.
    weights: Vec<f32>,
    reach: usize,
    /// Disc radius.
    radius: usize,
    /// The disc's distinct half widths, ascending, and the index among them
    /// of the half width at each row offset `0..=radius`.
    widths: Vec<usize>,
    width_of: Vec<usize>,
}

impl GroundKernel {
    pub(crate) fn new(long_edge: u32) -> Self {
        let long = f64::from(long_edge);
        // On a tiny raster the blur is the identity, never a division by 0.
        let sigma = ((long * GROUND_SIGMA_FRACTION) as f32).max(0.1);
        let reach = (3.0 * sigma).ceil().max(1.0) as usize;
        let taps: Vec<f32> = (0..=2 * reach)
            .map(|j| {
                let d = j as f32 - reach as f32;
                (-0.5 * d * d / (sigma * sigma)).exp()
            })
            .collect();
        let sum: f32 = taps.iter().sum();
        let weights = taps.iter().map(|w| w / sum).collect();
        let radius = (long * GROUND_RADIUS_FRACTION).round() as usize;
        let half: Vec<usize> = (0..=radius)
            .map(|d| (((radius * radius - d * d) as f64).sqrt()).floor() as usize)
            .collect();
        let mut widths = half.clone();
        widths.sort_unstable();
        widths.dedup();
        let width_of = half
            .iter()
            .map(|h| widths.binary_search(h).unwrap())
            .collect();
        Self {
            weights,
            reach,
            radius,
            widths,
            width_of,
        }
    }

    /// Source pixels a key sample depends on.
    pub(crate) fn halo(&self) -> usize {
        self.reach + self.radius
    }

    /// The blur's reach: taps either side of a sample.
    pub(crate) fn reach(&self) -> usize {
        self.reach
    }
}

/// Glints (plan GT2): the engine's GR1 split at develop time. Per channel,
/// in the square-root domain, the part of a sample over `cap`, the root of
/// [`crate::GLINT_BODY_CAP`] times the local body level, is scaled by `gain`. The
/// body level is the channel's median over blocks of
/// [`GLINT_BLOCK_FRACTION`] of the long edge (32 px on the 9504 px master),
/// the largest of each block's 3 x 3 neighbourhood, read bilinearly between
/// block centres. Blocks are fixed to the photograph's grid and read from
/// its own samples, so any rectangle equals the same pixels of a whole pass.
#[derive(Clone, Copy, Debug)]
pub(crate) struct Glints {
    gain: f32,
    block: usize,
}

/// The glints' block side as a fraction of the long edge.
pub(crate) const GLINT_BLOCK_FRACTION: f64 = 32.0 / 9504.0;
/// Added before the square root, master units (1 is reference white): the
/// engine's 25 DN on a 14-bit range at unit gain, so noise near black is not
/// split as glints.
pub(crate) const GLINT_ROOT_OFFSET: f32 = 25.0 / 16383.0;

impl Glints {
    fn new(gain: f32, long_edge: u32) -> Self {
        let block = (f64::from(long_edge) * GLINT_BLOCK_FRACTION)
            .round()
            .max(2.0) as usize;
        Self { gain, block }
    }

    /// Source pixels a sample's body level reaches (two blocks and the
    /// interpolation).
    fn halo(&self) -> usize {
        3 * self.block
    }
}

#[derive(Clone, Debug)]
enum PreparedBackdrop {
    /// A light or dark key: its mean radius and smoothing radius.
    Local(Backdrop, usize, usize),
    Ground(Backdrop, GroundKernel),
}

/// The stage prepared for one image (photograph or preview raster).
pub struct Neighbourhood<'a> {
    image: &'a LinearImage,
    heals: Vec<PreparedHeal>,
    /// The black key sees them as it sees a heal, so none can light the ground.
    layers: crate::layers::Layers,
    backdrop: Option<PreparedBackdrop>,
    glints: Option<Glints>,
    /// Cleared dots on the ground key's ground; only with the ground key.
    spots: Option<crate::ground_spots::PreparedSpots>,
    /// Areas in which a person decides what the black key does; `None`
    /// without one, and nothing of them runs.
    areas: Option<crate::key_areas::KeyAreas<'a>>,
    /// The same without the layers, where a key is on: it says what stands beside them.
    /// `None` without a layer, and nothing of it runs.
    bare: Option<Box<Self>>,
}

impl<'a> Neighbourhood<'a> {
    pub fn new(image: &'a LinearImage, recipe: &'a DevelopmentRecipe) -> Self {
        let size = [image.width, image.height];
        let layers = crate::layers::Layers::new(recipe, crate::LayerPlace::Before, size);
        let mut stage = Self::without_layers(image, recipe);
        if !layers.is_empty() {
            let bare = stage.backdrop.is_some();
            stage.bare = bare.then(|| Box::new(Self::without_layers(image, recipe)));
            stage.layers = layers;
        }
        stage
    }

    fn without_layers(image: &'a LinearImage, recipe: &'a DevelopmentRecipe) -> Self {
        let long = f64::from(image.width.max(image.height));
        let heals = recipe
            .heals
            .iter()
            .filter(|h| h.enabled)
            .map(|h| {
                let [w, height] = [image.width, image.height].map(|n| i64::from(n) - 1);
                prepare_heal([image.width, image.height], h, |x, y| {
                    let (x, y) = (x.clamp(0, w) as usize, y.clamp(0, height) as usize);
                    let i = (y * image.width as usize + x) * 3;
                    [image.pixels[i], image.pixels[i + 1], image.pixels[i + 2]]
                })
            })
            .collect();
        let backdrop = recipe.backdrop.filter(|b| b.enabled).map(|b| match b.key {
            BackdropKey::Ground => {
                PreparedBackdrop::Ground(b, GroundKernel::new(image.width.max(image.height)))
            }
            BackdropKey::Light | BackdropKey::Dark => PreparedBackdrop::Local(
                b,
                (long * KEY_FRACTION).round().max(1.0) as usize,
                (long * SMOOTH_FRACTION).round().max(1.0) as usize,
            ),
        });
        let glints = (recipe.glints() != 1.0)
            .then(|| Glints::new(recipe.glints(), image.width.max(image.height)));
        let spots = match backdrop {
            Some(PreparedBackdrop::Ground(..)) => crate::ground_spots::PreparedSpots::new(
                &recipe.ground_spots,
                image.width,
                image.height,
            ),
            _ => None,
        };
        Self {
            image,
            heals,
            layers: crate::layers::Layers::default(),
            backdrop,
            glints,
            spots,
            areas: crate::key_areas::KeyAreas::new(recipe, [image.width, image.height]),
            bare: None,
        }
    }

    pub fn is_identity(&self) -> bool {
        self.heals.is_empty()
            && self.layers.is_empty()
            && self.backdrop.is_none()
            && self.glints.is_none()
    }

    /// Source pixels each output pixel depends on, beyond heal source lookups
    /// (which read the master directly, at any distance).
    pub fn halo(&self) -> u32 {
        self.key_halo().max(self.glints.map_or(0, |g| g.halo())) as u32
    }

    fn key_halo(&self) -> usize {
        match &self.backdrop {
            None => 0,
            Some(PreparedBackdrop::Local(_, k, s)) => k + s,
            Some(PreparedBackdrop::Ground(_, kernel)) => kernel.halo(),
        }
    }

    #[inline]
    fn raw(&self, x: i64, y: i64) -> [f32; 3] {
        let x = x.clamp(0, i64::from(self.image.width) - 1) as usize;
        let y = y.clamp(0, i64::from(self.image.height) - 1) as usize;
        let i = (y * self.image.width as usize + x) * 3;
        let p = &self.image.pixels[i..i + 3];
        [p[0], p[1], p[2]]
    }

    /// Healed sample at a (clamped) pixel, with the layers over it. Heals read
    /// their source from the unhealed master and apply in list order.
    #[inline]
    fn healed(&self, x: i64, y: i64) -> [f32; 3] {
        let x = x.clamp(0, i64::from(self.image.width) - 1);
        let y = y.clamp(0, i64::from(self.image.height) - 1);
        let mut v = self.raw(x, y);
        for heal in &self.heals {
            let Some(w) = heal.weight(x, y) else {
                continue;
            };
            let s = self.raw(x + heal.offset[0], y + heal.offset[1]);
            for c in 0..3 {
                v[c] += (s[c] * heal.gain[c] - v[c]) * w;
            }
        }
        if self.layers.is_empty() {
            return v;
        }
        self.layers.over(v, x as u32, y as u32)
    }

    /// Stage output for the pixel rectangle `[x0, y0, x1, y1)`, interleaved RGB.
    pub fn region(&self, rect: [u32; 4]) -> Vec<f32> {
        let [x0, y0, x1, y1] = rect.map(i64::from);
        let width = (x1 - x0).max(0) as usize;
        let height = (y1 - y0).max(0) as usize;
        let mut out = vec![0.0f32; width * height * 3];
        if width == 0 || height == 0 {
            return out;
        }
        self.keyed(&mut out, [x0, y0], width);
        if let Some(bare) = &self.bare {
            self.leave_what_is_beside_the_layers(bare, &mut out, [x0, y0], width);
        }
        if let Some(glints) = self.glints {
            self.glints_region(&mut out, [x0, y0], [width, height], glints);
        }
        out
    }

    /// A key measures the light round each pixel, so a layer would open it for the ground
    /// beside itself, or close it for the subject there. Outside a layer's own pixels the
    /// photograph is as it is without the layer.
    fn leave_what_is_beside_the_layers(
        &self,
        bare: &Self,
        out: &mut [f32],
        origin: [i64; 2],
        width: usize,
    ) {
        let halo = self.key_halo() as i64;
        let size = [self.image.width, self.image.height];
        for (band, chunk) in out.chunks_mut(BAND_ROWS * width * 3).enumerate() {
            let top = origin[1] + (band * BAND_ROWS) as i64;
            let rows = (chunk.len() / (width * 3)) as i64;
            let place = [origin[0], top, origin[0] + width as i64, top + rows];
            let Some([x0, y0, x1, y1]) = self.layers.reach(place, halo, size) else {
                continue;
            };
            let across = (x1 - x0) as usize;
            let mut plain = vec![0.0f32; across * (y1 - y0) as usize * 3];
            bare.keyed(&mut plain, [x0, y0], across);
            let lines = chunk.par_chunks_mut(width * 3).skip((y0 - top) as usize);
            let from = (x0 - origin[0]) as usize * 3;
            lines
                .zip(plain.par_chunks(across * 3))
                .enumerate()
                .for_each(|(row, (line, plain))| {
                    let line = line[from..from + across * 3].as_chunks_mut::<3>().0;
                    for (col, (o, p)) in line.iter_mut().zip(plain.as_chunks::<3>().0).enumerate() {
                        let (x, y) = (x0 as u32 + col as u32, y0 as u32 + row as u32);
                        if !self.layers.covers(x, y) {
                            *o = *p;
                        }
                    }
                });
        }
    }

    /// The heals, the layers and the backdrop, from `origin` on.
    fn keyed(&self, out: &mut [f32], [x0, y0]: [i64; 2], width: usize) {
        match &self.backdrop {
            None => {
                out.par_chunks_mut(width * 3)
                    .enumerate()
                    .for_each(|(row, line)| {
                        for col in 0..width {
                            let v = self.healed(x0 + col as i64, y0 + row as i64);
                            line[col * 3..col * 3 + 3].copy_from_slice(&v);
                        }
                    });
            }
            Some(prepared) => {
                for (band, chunk) in out.chunks_mut(BAND_ROWS * width * 3).enumerate() {
                    let top = y0 + (band * BAND_ROWS) as i64;
                    let rows = chunk.len() / (width * 3);
                    match prepared {
                        PreparedBackdrop::Local(backdrop, key, smooth) => self.backdrop_band(
                            chunk,
                            [x0, top],
                            [width, rows],
                            *backdrop,
                            *key,
                            *smooth,
                        ),
                        PreparedBackdrop::Ground(backdrop, kernel) => {
                            self.ground_band(chunk, [x0, top], [width, rows], *backdrop, kernel)
                        }
                    }
                }
            }
        }
    }

    /// The glints' body level grid over blocks `bx0..=bx1` x `by0..=by1`
    /// (block coordinates on the photograph's grid), per channel: the block
    /// medians grown by their 3 x 3 maximum, read from one block further out.
    fn glint_bodies(
        &self,
        block: usize,
        bx: [usize; 2],
        by: [usize; 2],
    ) -> (Vec<[f32; 3]>, usize, usize) {
        let (w, h) = (self.image.width as usize, self.image.height as usize);
        let (bw, bh) = (w.div_ceil(block), h.div_ceil(block));
        // Medians one block further out on every side, inside the photograph.
        let mx = [bx[0].saturating_sub(1), (bx[1] + 1).min(bw - 1)];
        let my = [by[0].saturating_sub(1), (by[1] + 1).min(bh - 1)];
        let (mw, mh) = (mx[1] - mx[0] + 1, my[1] - my[0] + 1);
        let medians: Vec<[f32; 3]> = (0..mw * mh)
            .into_par_iter()
            .map(|i| {
                let (cx, cy) = (mx[0] + i % mw, my[0] + i / mw);
                let (xs, ys) = (cx * block, cy * block);
                let (xe, ye) = ((xs + block).min(w), (ys + block).min(h));
                let mut v: Vec<f32> = Vec::with_capacity((xe - xs) * (ye - ys));
                std::array::from_fn(|c| {
                    v.clear();
                    for y in ys..ye {
                        let row = &self.image.pixels[(y * w + xs) * 3..(y * w + xe) * 3];
                        v.extend(row.iter().skip(c).step_by(3).filter(|s| s.is_finite()));
                    }
                    if v.is_empty() {
                        return 0.0;
                    }
                    let k = v.len() / 2;
                    *v.select_nth_unstable_by(k, f32::total_cmp).1
                })
            })
            .collect();
        let (gw, gh) = (bx[1] - bx[0] + 1, by[1] - by[0] + 1);
        let grown = (0..gw * gh)
            .map(|i| {
                let (cx, cy) = ((bx[0] + i % gw) as isize, (by[0] + i / gw) as isize);
                let mut m = [f32::NEG_INFINITY; 3];
                for dy in -1..=1 {
                    for dx in -1..=1 {
                        let (x, y) = (cx + dx, cy + dy);
                        if x >= 0 && y >= 0 && x < bw as isize && y < bh as isize {
                            let j = (y as usize - my[0]) * mw + (x as usize - mx[0]);
                            for c in 0..3 {
                                m[c] = m[c].max(medians[j][c]);
                            }
                        }
                    }
                }
                m
            })
            .collect();
        (grown, gw, gh)
    }

    fn glints_region(&self, out: &mut [f32], origin: [i64; 2], size: [usize; 2], g: Glints) {
        let (w, h) = (self.image.width as usize, self.image.height as usize);
        let block = g.block;
        let (bw, bh) = (w.div_ceil(block), h.div_ceil(block));
        let half = block as f32 / 2.0;
        // Fractional block coordinate of a pixel centre, clamped to the grid.
        let fx = |x: usize| ((x as f32 + 0.5 - half) / block as f32).clamp(0.0, (bw - 1) as f32);
        let fy = |y: usize| ((y as f32 + 0.5 - half) / block as f32).clamp(0.0, (bh - 1) as f32);
        let (x0, y0) = (origin[0] as usize, origin[1] as usize);
        let (x1, y1) = (x0 + size[0] - 1, y0 + size[1] - 1);
        let bx = [fx(x0) as usize, (fx(x1) as usize + 1).min(bw - 1)];
        let by = [fy(y0) as usize, (fy(y1) as usize + 1).min(bh - 1)];
        let (grid, gw, _) = self.glint_bodies(block, bx, by);
        let off = GLINT_ROOT_OFFSET;
        let times = crate::recipe::GLINT_BODY_CAP;
        out.par_chunks_mut(size[0] * 3)
            .enumerate()
            .for_each(|(row, line)| {
                let y = y0 + row;
                let ty = fy(y);
                let (ya, ta) = (ty as usize, ty - (ty as usize) as f32);
                let yb = (ya + 1).min(bh - 1);
                for col in 0..size[0] {
                    let x = x0 + col;
                    let tx = fx(x);
                    let (xa, sa) = (tx as usize, tx - (tx as usize) as f32);
                    let xb = (xa + 1).min(bw - 1);
                    let at = |gx: usize, gy: usize| grid[(gy - by[0]) * gw + (gx - bx[0])];
                    let (p00, p10, p01, p11) = (at(xa, ya), at(xb, ya), at(xa, yb), at(xb, yb));
                    let o = &mut line[col * 3..col * 3 + 3];
                    for c in 0..3 {
                        let top = p00[c] + (p10[c] - p00[c]) * sa;
                        let bottom = p01[c] + (p11[c] - p01[c]) * sa;
                        let body = (top + (bottom - top) * ta).max(off);
                        let cap = (times * body + off).sqrt();
                        let r = (o[c].max(0.0) + off).sqrt();
                        if r > cap {
                            let scaled = cap + g.gain * (r - cap);
                            o[c] = scaled * scaled - off;
                        }
                    }
                }
            });
    }

    /// The ground key over the pixel rectangle at `origin` of `size`, row
    /// major: the healed luminance over `pedestal` (never below zero),
    /// blurred, then its maximum over the disc. Positions outside the
    /// photograph are read at its edge for the blur and left out of the
    /// disc, as in the engine's GT1. Each sample depends only on its absolute
    /// position, so any rectangle equals the same pixels of a whole pass.
    pub(crate) fn ground_key(
        &self,
        origin: [i64; 2],
        size: [usize; 2],
        pedestal: f32,
        kernel: &GroundKernel,
    ) -> Vec<f32> {
        let r = kernel.radius;
        let bw = size[0] + 2 * r;
        let bh = size[1] + 2 * r;
        let blurred = self.ground_blurred(
            [origin[0] - r as i64, origin[1] - r as i64],
            [bw, bh],
            pedestal,
            kernel,
        );
        // Per row, the running maximum over each half width the disc uses.
        let n = kernel.widths.len();
        let mut spans = vec![0.0f32; bw * bh * n];
        spans
            .par_chunks_mut(bw * n)
            .enumerate()
            .for_each(|(row, out)| {
                let src = &blurred[row * bw..(row + 1) * bw];
                let mut cur = src.to_vec();
                let mut next = 0usize;
                for w in 0..=r {
                    if w > 0 {
                        for (x, c) in cur.iter_mut().enumerate() {
                            if x >= w {
                                *c = c.max(src[x - w]);
                            }
                            if x + w < bw {
                                *c = c.max(src[x + w]);
                            }
                        }
                    }
                    if next < n && kernel.widths[next] == w {
                        out[next * bw..(next + 1) * bw].copy_from_slice(&cur);
                        next += 1;
                    }
                }
            });
        drop(blurred);
        let mut key = vec![f32::NEG_INFINITY; size[0] * size[1]];
        key.par_chunks_mut(size[0])
            .enumerate()
            .for_each(|(row, line)| {
                for dy in 0..=2 * r {
                    let w = kernel.width_of[dy.abs_diff(r)];
                    let src = &spans[((row + dy) * n + w) * bw..][..bw];
                    for (o, s) in line.iter_mut().zip(&src[r..]) {
                        *o = o.max(*s);
                    }
                }
            });
        key
    }

    /// Where the backdrop's key keeps full light, over the rectangle at
    /// `origin` of `size`, row major: the subject as the photograph's own key
    /// draws it. Everywhere without a backdrop.
    pub(crate) fn kept(&self, origin: [i64; 2], size: [usize; 2]) -> Vec<bool> {
        let (backdrop, key) = match &self.backdrop {
            None => return vec![true; size[0] * size[1]],
            Some(PreparedBackdrop::Ground(backdrop, kernel)) => (
                *backdrop,
                self.ground_key(origin, size, backdrop.pedestal, kernel),
            ),
            Some(PreparedBackdrop::Local(backdrop, reach, _)) => {
                (*backdrop, self.placed_mean(origin, size, *reach))
            }
        };
        let mut kept: Vec<bool> = key
            .par_iter()
            .map(|k| backdrop.membership(*k) <= 0.0)
            .collect();
        if let Some(bare) = &self.bare {
            let beside = bare.kept(origin, size);
            for (i, (k, b)) in kept.iter_mut().zip(beside).enumerate() {
                let x =
                    (origin[0] + (i % size[0]) as i64).clamp(0, i64::from(self.image.width) - 1);
                let y =
                    (origin[1] + (i / size[0]) as i64).clamp(0, i64::from(self.image.height) - 1);
                if !self.layers.covers(x as u32, y as u32) {
                    *k = b;
                }
            }
        }
        kept
    }

    /// The light or dark key's own measure: the placed light's mean over
    /// `2 reach + 1` pixels each way, as `backdrop_band` takes it.
    fn placed_mean(&self, origin: [i64; 2], size: [usize; 2], reach: usize) -> Vec<f32> {
        let side = 2 * reach + 1;
        let (ew, eh) = (size[0] + 2 * reach, size[1] + 2 * reach);
        let mut across = vec![0.0f32; size[0] * eh];
        across
            .par_chunks_mut(size[0])
            .enumerate()
            .for_each(|(row, line)| {
                let y = origin[1] - reach as i64 + row as i64;
                let light: Vec<f32> = (0..ew)
                    .map(|col| {
                        let v = self.healed(origin[0] - reach as i64 + col as i64, y);
                        luma(self.image.baseline.map_or(v, |b| b.place(v)))
                    })
                    .collect();
                for (col, o) in line.iter_mut().enumerate() {
                    *o = light[col..col + side].iter().sum();
                }
            });
        let area = (side * side) as f32;
        let mut mean = vec![0.0f32; size[0] * size[1]];
        mean.par_chunks_mut(size[0])
            .enumerate()
            .for_each(|(row, line)| {
                for (col, o) in line.iter_mut().enumerate() {
                    let sum: f32 = (0..side).map(|k| across[(row + k) * size[0] + col]).sum();
                    *o = sum / area;
                }
            });
        mean
    }

    /// The ground key's blurred light over the rectangle at `origin` of
    /// `size`, row major: the healed luminance over `pedestal` (never below
    /// zero, and zero on a ground spot), blurred. Positions outside the
    /// photograph are read at its edge for the blur and are `NEG_INFINITY`
    /// in the result.
    pub(crate) fn ground_blurred(
        &self,
        origin: [i64; 2],
        size: [usize; 2],
        pedestal: f32,
        kernel: &GroundKernel,
    ) -> Vec<f32> {
        let reach = kernel.reach;
        let (bw, bh) = (size[0], size[1]);
        let ew = bw + 2 * reach;
        let eh = bh + 2 * reach;
        let ex = origin[0] - reach as i64;
        let ey = origin[1] - reach as i64;
        let mut light = vec![0.0f32; ew * eh];
        light
            .par_chunks_mut(ew)
            .enumerate()
            .for_each(|(row, line)| {
                for (col, l) in line.iter_mut().enumerate() {
                    let v = luma(self.healed(ex + col as i64, ey + row as i64)) - pedestal;
                    *l = if v.is_finite() { v.max(0.0) } else { 0.0 };
                }
            });
        // A cleared spot's light is ground's: it keeps nothing.
        if let Some(mask) = self
            .spots
            .as_ref()
            .and_then(|s| s.window([ex, ey], [ew, eh], false))
        {
            light
                .par_iter_mut()
                .zip(mask.par_iter())
                .for_each(|(l, &m)| {
                    if m {
                        *l = 0.0;
                    }
                });
        }
        // Separable blur, across then down, taps in a fixed order.
        let mut across = vec![0.0f32; bw * eh];
        across
            .par_chunks_mut(bw)
            .enumerate()
            .for_each(|(row, line)| {
                let src = &light[row * ew..(row + 1) * ew];
                for (col, o) in line.iter_mut().enumerate() {
                    let mut acc = 0.0f32;
                    for (j, w) in kernel.weights.iter().enumerate() {
                        acc += w * src[col + j];
                    }
                    *o = acc;
                }
            });
        drop(light);
        let (width, height) = (i64::from(self.image.width), i64::from(self.image.height));
        let (bx, by) = (origin[0], origin[1]);
        let mut blurred = vec![0.0f32; bw * bh];
        blurred
            .par_chunks_mut(bw)
            .enumerate()
            .for_each(|(row, line)| {
                for (j, w) in kernel.weights.iter().enumerate() {
                    let src = &across[(row + j) * bw..(row + j + 1) * bw];
                    for (o, s) in line.iter_mut().zip(src) {
                        *o += w * s;
                    }
                }
                // Outside the photograph: not part of any disc.
                let y = by + row as i64;
                for (col, o) in line.iter_mut().enumerate() {
                    let x = bx + col as i64;
                    if !(0..width).contains(&x) || !(0..height).contains(&y) {
                        *o = f32::NEG_INFINITY;
                    }
                }
            });
        drop(across);
        blurred
    }

    fn ground_band(
        &self,
        out: &mut [f32],
        origin: [i64; 2],
        size: [usize; 2],
        backdrop: Backdrop,
        kernel: &GroundKernel,
    ) {
        let key = self.ground_key(origin, size, backdrop.pedestal, kernel);
        out.par_chunks_mut(size[0] * 3)
            .zip(key.par_chunks(size[0]))
            .enumerate()
            .for_each(|(row, (line, keys))| {
                let shares = self.areas.as_ref().map(|areas| {
                    let mut m: Vec<f32> = keys.iter().map(|k| backdrop.membership(*k)).collect();
                    areas.row(origin[0], origin[1] + row as i64, &mut m);
                    m
                });
                for (col, k) in keys.iter().enumerate() {
                    let v = self.healed(origin[0] + col as i64, origin[1] + row as i64);
                    let m = match &shares {
                        None => backdrop.membership(*k),
                        Some(m) => m[col],
                    };
                    let o = &mut line[col * 3..col * 3 + 3];
                    if m <= 0.0 {
                        o.copy_from_slice(&v);
                    } else {
                        for c in 0..3 {
                            o[c] = v[c] * (1.0 - m);
                        }
                    }
                }
            });
        // A cleared spot is ground: pure black.
        if let Some(mask) = self
            .spots
            .as_ref()
            .and_then(|s| s.window(origin, size, true))
        {
            out.par_chunks_mut(3)
                .zip(mask.par_iter())
                .for_each(|(o, &m)| {
                    if m {
                        o.fill(0.0);
                    }
                });
        }
    }

    fn backdrop_band(
        &self,
        out: &mut [f32],
        origin: [i64; 2],
        size: [usize; 2],
        backdrop: Backdrop,
        key: usize,
        smooth: usize,
    ) {
        let halo = key + smooth;
        let ew = size[0] + 2 * halo;
        let eh = size[1] + 2 * halo;
        let ex = origin[0] - halo as i64;
        let ey = origin[1] - halo as i64;
        // Healed samples and their placed light over the band and its halo.
        let mut healed = vec![0.0f32; ew * eh * 3];
        let mut light = vec![0.0f32; ew * eh];
        healed
            .par_chunks_mut(ew * 3)
            .zip(light.par_chunks_mut(ew))
            .enumerate()
            .for_each(|(row, (line, lum))| {
                for col in 0..ew {
                    let v = self.healed(ex + col as i64, ey + row as i64);
                    line[col * 3..col * 3 + 3].copy_from_slice(&v);
                    let placed = self.image.baseline.map_or(v, |b| b.place(v));
                    lum[col] = luma(placed);
                }
            });
        // Backdrop membership from the light's (2k+1)^2 mean, on the band
        // grown by the smoothing radius. Sums run in a fixed order per pixel.
        let mw = size[0] + 2 * smooth;
        let mh = size[1] + 2 * smooth;
        let mut across = vec![0.0f32; mw * eh];
        across
            .par_chunks_mut(mw)
            .enumerate()
            .for_each(|(row, line)| {
                let src = &light[row * ew..(row + 1) * ew];
                for (col, v) in line.iter_mut().enumerate() {
                    *v = src[col..col + 2 * key + 1].iter().sum();
                }
            });
        let area = ((2 * key + 1) * (2 * key + 1)) as f32;
        let mut member = vec![0.0f32; mw * mh];
        member
            .par_chunks_mut(mw)
            .enumerate()
            .for_each(|(row, line)| {
                for (col, m) in line.iter_mut().enumerate() {
                    let sum: f32 = (0..2 * key + 1).map(|k| across[(row + k) * mw + col]).sum();
                    *m = backdrop.membership(sum / area);
                }
            });
        // Normalized convolution: a smoothed backdrop from backdrop pixels only.
        let side = 2 * smooth + 1;
        let mut weighted = vec![0.0f32; size[0] * mh * 4];
        weighted
            .par_chunks_mut(size[0] * 4)
            .enumerate()
            .for_each(|(row, line)| {
                for col in 0..size[0] {
                    let mut acc = [0.0f32; 4];
                    for k in 0..side {
                        let m = member[row * mw + col + k];
                        let h = (row + key) * ew + col + k + key;
                        let v = &healed[h * 3..h * 3 + 3];
                        acc[0] += m * v[0];
                        acc[1] += m * v[1];
                        acc[2] += m * v[2];
                        acc[3] += m;
                    }
                    line[col * 4..col * 4 + 4].copy_from_slice(&acc);
                }
            });
        out.par_chunks_mut(size[0] * 3)
            .enumerate()
            .for_each(|(row, line)| {
                let member = &member[(row + smooth) * mw + smooth..][..size[0]];
                // Only the dark key has areas (`KeyAreas::new`).
                let shares = self.areas.as_ref().map(|areas| {
                    let mut m = member.to_vec();
                    areas.row(origin[0], origin[1] + row as i64, &mut m);
                    m
                });
                let member = shares.as_deref().unwrap_or(member);
                for col in 0..size[0] {
                    let h = (row + halo) * ew + col + halo;
                    let v = &healed[h * 3..h * 3 + 3];
                    let m = member[col];
                    let o = &mut line[col * 3..col * 3 + 3];
                    o.copy_from_slice(v);
                    if m <= 0.0 {
                        continue;
                    }
                    if backdrop.key == crate::BackdropKey::Dark {
                        // Clean to black, by membership.
                        for c in 0..3 {
                            o[c] = v[c] * (1.0 - m);
                        }
                        continue;
                    }
                    let mut acc = [0.0f32; 4];
                    for k in 0..side {
                        let s = &weighted[((row + k) * size[0] + col) * 4..][..4];
                        for c in 0..4 {
                            acc[c] += s[c];
                        }
                    }
                    if acc[3] > 0.0 {
                        for c in 0..3 {
                            o[c] = v[c] + (acc[c] / acc[3] - v[c]) * m;
                        }
                    }
                }
            });
    }
}

/// `pixel` gives the samples of a picture of this size, its edges repeated.
pub(crate) fn prepare_heal(
    size: [u32; 2],
    heal: &Heal,
    pixel: impl Fn(i64, i64) -> [f32; 3],
) -> PreparedHeal {
    let size = size.map(f64::from);
    let centre = [
        f64::from(heal.center[0]) * size[0],
        f64::from(heal.center[1]) * size[1],
    ];
    let radius = [
        (f64::from(heal.radius[0]) * size[0]).max(0.5),
        (f64::from(heal.radius[1]) * size[1]).max(0.5),
    ];
    let offset = [
        (f64::from(heal.source_offset[0]) * size[0]).round() as i64,
        (f64::from(heal.source_offset[1]) * size[1]).round() as i64,
    ];
    let lo = [
        (centre[0] - radius[0]).floor() as i64,
        (centre[1] - radius[1]).floor() as i64,
    ];
    let hi = [
        (centre[0] + radius[0]).ceil() as i64,
        (centre[1] + radius[1]).ceil() as i64,
    ];
    // Match the source's tone to the destination's surroundings, per channel,
    // from the ring just outside the spot (light is multiplicative).
    let mut dest = [0.0f64; 3];
    let mut src = [0.0f64; 3];
    let ring_lo = [
        (centre[0] - radius[0] * HEAL_RING[1]).floor() as i64,
        (centre[1] - radius[1] * HEAL_RING[1]).floor() as i64,
    ];
    let ring_hi = [
        (centre[0] + radius[0] * HEAL_RING[1]).ceil() as i64,
        (centre[1] + radius[1] * HEAL_RING[1]).ceil() as i64,
    ];
    for y in ring_lo[1]..=ring_hi[1] {
        for x in ring_lo[0]..=ring_hi[0] {
            let d = ((x as f64 + 0.5 - centre[0]) / radius[0])
                .hypot((y as f64 + 0.5 - centre[1]) / radius[1]);
            if !(HEAL_RING[0]..=HEAL_RING[1]).contains(&d) {
                continue;
            }
            let a = pixel(x, y);
            let b = pixel(x + offset[0], y + offset[1]);
            for c in 0..3 {
                dest[c] += f64::from(a[c]);
                src[c] += f64::from(b[c]);
            }
        }
    }
    let gain = std::array::from_fn(|c| {
        if src[c] > 1e-9 && dest[c] > 0.0 {
            (dest[c] / src[c]).clamp(0.25, 4.0) as f32
        } else {
            1.0
        }
    });
    PreparedHeal {
        centre,
        radius,
        offset,
        gain,
        lo,
        hi,
    }
}

impl LinearImage {
    /// The photograph after the neighbourhood stage, for export. Returns a
    /// clone of the samples when the recipe has heals or a backdrop.
    pub(crate) fn with_neighbourhood(&self, recipe: &DevelopmentRecipe) -> Option<LinearImage> {
        if !recipe.has_neighbourhood() {
            return None;
        }
        let stage = Neighbourhood::new(self, recipe);
        Some(LinearImage {
            pixels: stage.region([0, 0, self.width, self.height]),
            ..self.clone_without_pixels()
        })
    }

    /// The samples the finish develops for export: the neighbourhood stage,
    /// then Relief's gain when it is on. With Relief off this is exactly
    /// [`Self::with_neighbourhood`] and Relief's code is not entered.
    pub(crate) fn staged_for_finish(
        &self,
        recipe: &DevelopmentRecipe,
        cancel: &std::sync::atomic::AtomicBool,
    ) -> anyhow::Result<Option<LinearImage>> {
        if recipe.relief <= 0.0 {
            return Ok(self.with_neighbourhood(recipe));
        }
        let staged = self.with_neighbourhood(recipe);
        let Some(relief) = crate::relief::relief(self, recipe, staged.as_ref(), cancel)? else {
            return Ok(staged);
        };
        let mut out = staged.unwrap_or_else(|| self.clone());
        relief.apply(self, &mut out, recipe, &self.srgb_knee());
        Ok(Some(out))
    }

    fn clone_without_pixels(&self) -> LinearImage {
        LinearImage {
            width: self.width,
            height: self.height,
            pixels: Vec::new(),
            origin: self.origin,
            baseline: self.baseline,
            baked_recipe: self.baked_recipe.clone(),
        }
    }
}
