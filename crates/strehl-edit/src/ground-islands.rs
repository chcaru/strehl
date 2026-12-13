//! `STREHL_GROUND_ISLANDS=clear` (default off): a small faint island on the
//! keyed ground becomes ground (lane p2-hits, 2026-12-13).
//!
//! The ground key keeps a disc around every lit point ([`super::GroundKernel`]),
//! so a mote of dust on the backdrop, or a hit the fold kept, shows as a faint
//! disc of 20 to 30 px alone on the black (MEASURED on three beetles: 4 to 8 a
//! picture after plan P2, peak display codes 9 to 57). An island is a set of
//! pixels the key keeps (membership under 1), 8-connected, that the key's
//! ground surrounds. It is cleared only when every limit holds, each in units
//! of the key's own disc radius `r` (8 px on the A7CR's 9 504 px master; the
//! same fraction of the long edge on a preview raster, so preview and export
//! agree) or of the picture's white:
//!
//! - **size**: its bounding box at most `5 r` each way (a point's disc is about
//!   `3.5 r`; the largest island measured was `4.1 r`);
//! - **area**: at most `pi (2.5 r)^2` (measured: under `pi (1.8 r)^2`);
//! - **round**: it fills at least half its bounding box (a point's disc fills
//!   about 0.78; a hair or a bristle cut by the key is long and thin);
//! - **faint**: its brightest master luminance at most a tenth of the
//!   picture's white (display code about 89; measured dust to 57, a lit leg or
//!   antenna is brighter);
//! - **alone**: no other kept pixel within `4 r` of it (twice the reach of the
//!   key's disc: a hair tip the key cut from the subject sits closer).
//!
//! It never touches a pixel of a kept region that is larger, brighter,
//! elongated, near another, or meets the picture's edge, nor anything on a
//! picture without a ground key or a display white.
use super::{GroundKernel, Neighbourhood};
use crate::{Backdrop, recipe::luma};

pub(crate) fn enabled() -> bool {
    crate::finish_switches::ground_islands_clear()
}

/// The limits at one raster size, in its pixels; `None` on a raster too small.
pub(super) struct Limits {
    size: usize,
    area: usize,
    gap: usize,
    peak: f32,
}

impl Limits {
    pub(super) fn new(kernel: &GroundKernel, white: f32) -> Option<Self> {
        let r = kernel.radius;
        (r > 0 && white > 0.0).then(|| Self {
            size: 5 * r,
            area: (std::f64::consts::PI * (2.5 * r as f64).powi(2)) as usize,
            gap: 4 * r,
            peak: 0.1 * white,
        })
    }

    /// How far an output pixel's result reaches: the island and its gap.
    pub(super) fn reach(&self) -> usize {
        self.size + self.gap + 1
    }
}

impl Neighbourhood<'_> {
    /// Clear the islands among the stage output `out` of the rectangle at
    /// `origin` of `size` (interleaved RGB), set to zero. Reads the key over
    /// the rectangle widened by [`Limits::reach`], clipped to the picture; an
    /// island meeting that window's edge is left, so each output pixel's
    /// result is the same whatever band or region it is computed in.
    pub(super) fn clear_islands(
        &self,
        out: &mut [f32],
        origin: [i64; 2],
        size: [usize; 2],
        backdrop: Backdrop,
        kernel: &GroundKernel,
        limits: &Limits,
    ) {
        let reach = limits.reach() as i64;
        let (iw, ih) = (i64::from(self.image.width), i64::from(self.image.height));
        let wx0 = (origin[0] - reach).max(0);
        let wy0 = (origin[1] - reach).max(0);
        let wx1 = (origin[0] + size[0] as i64 + reach).min(iw);
        let wy1 = (origin[1] + size[1] as i64 + reach).min(ih);
        let (w, h) = ((wx1 - wx0) as usize, (wy1 - wy0) as usize);
        if w == 0 || h == 0 {
            return;
        }
        let key = self.ground_key([wx0, wy0], [w, h], backdrop.pedestal, kernel);
        let kept: Vec<bool> = key.iter().map(|k| backdrop.membership(*k) < 1.0).collect();
        // 8-connected components; label 0 is ground.
        let mut label = vec![0u32; w * h];
        let mut next = 0u32;
        let mut stack = Vec::new();
        for start in 0..w * h {
            if !kept[start] || label[start] != 0 {
                continue;
            }
            next += 1;
            label[start] = next;
            stack.push(start);
            let mut pixels = Vec::new();
            let (mut lo, mut hi) = ([usize::MAX; 2], [0usize; 2]);
            let mut edge = false;
            while let Some(i) = stack.pop() {
                let (x, y) = (i % w, i / w);
                if pixels.len() <= limits.area {
                    pixels.push(i);
                }
                lo = [lo[0].min(x), lo[1].min(y)];
                hi = [hi[0].max(x), hi[1].max(y)];
                edge |= x == 0 || y == 0 || x + 1 == w || y + 1 == h;
                for (dx, dy) in AROUND {
                    let (nx, ny) = (x as i64 + dx, y as i64 + dy);
                    if nx < 0 || ny < 0 || nx >= w as i64 || ny >= h as i64 {
                        continue;
                    }
                    let j = ny as usize * w + nx as usize;
                    if kept[j] && label[j] == 0 {
                        label[j] = next;
                        stack.push(j);
                    }
                }
            }
            let (bw, bh) = (hi[0] - lo[0] + 1, hi[1] - lo[1] + 1);
            if edge
                || pixels.len() > limits.area
                || bw > limits.size
                || bh > limits.size
                || 2 * pixels.len() < bw * bh
            {
                continue;
            }
            let peak = pixels
                .iter()
                .map(|&i| luma(self.healed(wx0 + (i % w) as i64, wy0 + (i / w) as i64)))
                .fold(f32::NEG_INFINITY, f32::max);
            if peak > limits.peak
                || !self.alone(&label, &kept, w, h, next, &pixels, lo, hi, limits.gap)
            {
                continue;
            }
            for &i in &pixels {
                let (x, y) = (
                    wx0 + (i % w) as i64 - origin[0],
                    wy0 + (i / w) as i64 - origin[1],
                );
                if x >= 0 && y >= 0 && (x as usize) < size[0] && (y as usize) < size[1] {
                    let o = (y as usize * size[0] + x as usize) * 3;
                    out[o..o + 3].fill(0.0);
                }
            }
        }
    }

    /// No kept pixel of another component within `gap` of island `id`; the
    /// gap ring must lie inside the window, else the island is not alone.
    #[allow(clippy::too_many_arguments)]
    fn alone(
        &self,
        label: &[u32],
        kept: &[bool],
        w: usize,
        h: usize,
        id: u32,
        pixels: &[usize],
        lo: [usize; 2],
        hi: [usize; 2],
        gap: usize,
    ) -> bool {
        if lo[0] < gap || lo[1] < gap || hi[0] + gap >= w || hi[1] + gap >= h {
            return false;
        }
        let g2 = (gap * gap) as i64;
        for y in lo[1] - gap..=hi[1] + gap {
            for x in lo[0] - gap..=hi[0] + gap {
                let j = y * w + x;
                if !kept[j] || label[j] == id {
                    continue;
                }
                let near = pixels.iter().any(|&i| {
                    let (dx, dy) = ((i % w) as i64 - x as i64, (i / w) as i64 - y as i64);
                    dx * dx + dy * dy <= g2
                });
                if near {
                    return false;
                }
            }
        }
        true
    }
}

const AROUND: [(i64, i64); 8] = [
    (-1, -1),
    (0, -1),
    (1, -1),
    (-1, 0),
    (1, 0),
    (-1, 1),
    (0, 1),
    (1, 1),
];

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{BackdropKey, DevelopmentRecipe, DisplayBaseline, ImageOrigin, LinearImage};

    const W: u32 = 760;
    const H: u32 = 520;

    /// A grey value `v` at every pixel within `r` of any of `points`.
    fn disc(points: &[(f32, f32)], r: f32, v: f32) -> impl Fn(f32, f32) -> f32 + '_ {
        move |x, y| {
            if points.iter().any(|&(px, py)| (x - px).hypot(y - py) <= r) {
                v
            } else {
                0.0
            }
        }
    }

    /// The scene: a subject, a faint hair tip leaving it, a leg segment alone,
    /// and islands: one inside every limit, one just outside each.
    fn scene() -> LinearImage {
        let subject = disc(&[(150.0, 260.0)], 70.0, 0.5);
        let mut pixels = Vec::with_capacity((W * H * 3) as usize);
        for y in 0..H {
            for x in 0..W {
                let (fx, fy) = (x as f32, y as f32);
                let mut v = subject(fx, fy);
                // a faint hair tip, attached, 60 px long
                if (fy - 260.0).abs() < 0.6 && (220.0..280.0).contains(&fx) {
                    v = v.max(0.02);
                }
                // a dark leg segment alone: 150 x 12 px at 0.3
                if (560.0..710.0).contains(&fx) && (420.0..432.0).contains(&fy) {
                    v = v.max(0.3);
                }
                // A: inside every limit (a mote, 3 px, 0.04 of white)
                v = v.max(disc(&[(400.0, 80.0)], 1.5, 0.04)(fx, fy));
                // B: just too bright (0.11 of white)
                v = v.max(disc(&[(560.0, 80.0)], 1.5, 0.11)(fx, fy));
                // C: just too large: two motes 24 px apart make one island
                // about 44 px across (over 5 r = 40)
                v = v.max(disc(&[(690.0, 80.0), (690.0, 104.0)], 1.5, 0.04)(fx, fy));
                // D: just too near: a mote 58 px out from the subject's edge,
                // its island about 26 px from the subject's kept rim (under
                // 4 r = 32)
                v = v.max(disc(&[(260.0, 326.0)], 1.5, 0.04)(fx, fy));
                // E: inside every limit, a second one in another band
                v = v.max(disc(&[(460.0, 250.0)], 1.5, 0.04)(fx, fy));
                pixels.extend_from_slice(&[v, v, v]);
            }
        }
        LinearImage {
            width: W,
            height: H,
            pixels,
            origin: ImageOrigin::SceneLinear,
            baseline: Some(DisplayBaseline {
                black: 0.0,
                white: 1.0,
                contrast: 0.55,
                exposure_gain: 1.0,
                shoulder: None,
            }),
            baked_recipe: None,
        }
    }

    fn backdrop() -> Backdrop {
        Backdrop {
            threshold: 1e-3,
            softness: 1.0,
            key: BackdropKey::Ground,
            enabled: true,
            pedestal: 0.0,
        }
    }

    /// The image as the stage passed it, then the islands cleared over the
    /// rectangle `[0, y0, W, y1)`, with the A7CR master's kernel (r = 8).
    fn cleared(image: &LinearImage, y0: u32, y1: u32) -> Vec<f32> {
        let recipe = DevelopmentRecipe::default();
        let stage = Neighbourhood::new(image, &recipe);
        let kernel = GroundKernel::new(9504);
        let limits = Limits::new(&kernel, 1.0).unwrap();
        let rows = (y1 - y0) as usize;
        let mut out = image.pixels[(y0 * W * 3) as usize..(y1 * W * 3) as usize].to_vec();
        stage.clear_islands(
            &mut out,
            [0, i64::from(y0)],
            [W as usize, rows],
            backdrop(),
            &kernel,
            &limits,
        );
        out
    }

    fn changed(image: &LinearImage, out: &[f32]) -> Vec<(u32, u32)> {
        let mut v = Vec::new();
        for (i, (a, b)) in image.pixels.chunks(3).zip(out.chunks(3)).enumerate() {
            if a != b {
                v.push((i as u32 % W, i as u32 / W));
            }
        }
        v
    }

    #[test]
    fn only_the_islands_inside_every_limit_are_cleared() {
        let image = scene();
        let out = cleared(&image, 0, H);
        let moved = changed(&image, &out);
        let near = |p: (f32, f32), r: f32| {
            moved
                .iter()
                .filter(|&&(x, y)| (x as f32 - p.0).hypot(y as f32 - p.1) <= r)
                .count()
        };
        // A and E are gone, every lit pixel of them (3 x 3 px, 9 or 13).
        assert!(near((400.0, 80.0), 3.0) >= 9, "A {moved:?}");
        assert!(near((460.0, 250.0), 3.0) >= 9, "E");
        // Nothing else moved: B, C, D, the leg, the subject, its hair tip.
        assert_eq!(
            moved.len(),
            near((400.0, 80.0), 3.0) + near((460.0, 250.0), 3.0)
        );
        for p in moved.iter() {
            let i = (p.1 * W + p.0) as usize * 3;
            assert_eq!(&out[i..i + 3], &[0.0; 3]);
        }
    }

    /// A band boundary through an island changes nothing: bands of 64 rows
    /// give the same pixels as one pass.
    #[test]
    fn bands_give_the_same_pixels_as_one_pass() {
        let image = scene();
        let whole = cleared(&image, 0, H);
        let mut banded = Vec::new();
        for y0 in (0..H).step_by(64) {
            banded.extend(cleared(&image, y0, (y0 + 64).min(H)));
        }
        assert_eq!(whole, banded);
    }

    /// The failing input: with every limit opened wide, the leg, B, C, D and
    /// even the subject are taken, so the limits are what keeps them.
    #[test]
    fn with_the_limits_opened_the_real_parts_would_go() {
        let image = scene();
        let recipe = DevelopmentRecipe::default();
        let stage = Neighbourhood::new(&image, &recipe);
        let kernel = GroundKernel::new(9504);
        let limits = Limits {
            size: 400,
            area: 100_000,
            gap: 1,
            peak: 10.0,
        };
        let mut out = image.pixels.clone();
        stage.clear_islands(
            &mut out,
            [0, 0],
            [W as usize, H as usize],
            backdrop(),
            &kernel,
            &limits,
        );
        let moved = changed(&image, &out);
        let at = |x: u32, y: u32| moved.contains(&(x, y));
        assert!(
            at(600, 425) && at(560, 80) && at(690, 80) && at(260, 326),
            "{}",
            moved.len()
        );
        // Opened that far, the subject itself (alone in this scene) goes too.
        assert!(at(150, 260));
    }

    #[test]
    fn no_display_white_or_a_tiny_raster_clears_nothing() {
        assert!(Limits::new(&GroundKernel::new(9504), 0.0).is_none());
        assert!(Limits::new(&GroundKernel::new(400), 1.0).is_none());
        let l = Limits::new(&GroundKernel::new(9504), 1.0).unwrap();
        assert_eq!((l.size, l.area, l.gap), (40, 1256, 32));
    }
}
