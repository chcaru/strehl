//! `STREHL_GLINT_LAYER_SPARE=vouched`: the glint layer spares a lit line or a
//! small glint that one shot vouches for. Off by default. Cause, guard and figures are in
//! `experiments/quality-fixes-2026-12-18/qf-glintlines/README.md`.
//!
//! The layer's weights are made by cells of 8 plane px. The brightest thing near
//! a cell decides for everything in it, and a line or a second glint there is drawn
//! from that thing's shot, where it is out of focus. The merge under it holds it sharp. It also holds
//! the glint's own faults, rings and crumbs that no shot shows, so its fine structure
//! alone says nothing.
//!
//! * **During the fold** each pixel keeps two numbers ([`Seen`]): the most that any
//!   shot shows of a thin lit thing there ([`strength`]), and that shot's light.
//! * **At the write** ([`guard`]) a pixel is spared as far as the merge and the
//!   shot both show it better than the layer does nearby, and the merge holds that
//!   shot's light. No glint of the layer's grows from there, its mask is lowered
//!   there, and the merge stays.
//!
//! No sharpness picks a pixel of the picture: the numbers are a witness, and the mask
//! is lowered by ramps. The noise is the fold's own model of it.
use super::*;

/// Half the width of the opening's square, plane px: a thing up to four px thin is lit.
const REACH: usize = 2;
/// The square of how many noises a thin thing must stand above its ground to count.
pub(super) const FLOOR: f32 = 25.0;
/// The least share of the shot's light that must stand above the ground.
pub(super) const SHARE: f32 = 0.5;
/// How much more of the line than the layer the merge and the shot must show, as a
/// share of theirs, for the merge to stay whole.
const MORE: f32 = 0.2;
/// How far from the shot's light the merge may be and stay whole; at twice this the
/// shot vouches for nothing.
const HOLDS: f32 = 0.12;

/// What each pixel keeps: the greatest [`strength`], and the light of its shot.
#[derive(Default)]
pub(super) struct Seen {
    pub best: Vec<f32>,
    pub light: Vec<f32>,
}

/// One pass of the opening along one axis, the least or the greatest of the samples
/// within [`REACH`], cut off at the edge. What is not a number counts for nothing.
fn pass(v: &[f32], w: usize, h: usize, down: bool, greatest: bool) -> Vec<f32> {
    let mut out = vec![0f32; w * h];
    out.par_chunks_mut(w).enumerate().for_each(|(y, row)| {
        let none = if greatest { -1.0e30 } else { 1.0e30 };
        row.fill(none);
        let mut take = |x: usize, v: f32| {
            let m = &mut row[x];
            if (greatest && v > *m) || (!greatest && v < *m) {
                *m = v;
            }
        };
        if down {
            for from in y.saturating_sub(REACH)..=(y + REACH).min(h - 1) {
                for (x, v) in v[from * w..(from + 1) * w].iter().enumerate() {
                    take(x, *v);
                }
            }
        } else {
            let line = &v[y * w..(y + 1) * w];
            for x in 0..w {
                for v in &line[x.saturating_sub(REACH)..=(x + REACH).min(w - 1)] {
                    take(x, *v);
                }
            }
        }
    });
    out
}

/// What of `y` (`w` by `h`) is too thin for the opening's square.
fn thin(y: &[f32], w: usize, h: usize) -> Vec<f32> {
    let mut o = pass(y, w, h, false, false);
    for (down, greatest) in [(true, false), (false, true), (true, true)] {
        o = pass(&o, w, h, down, greatest);
    }
    o.par_iter_mut().zip(y).for_each(|(o, y)| *o = *y - *o);
    o
}

/// How much one shot shows of a thin lit thing at each pixel, from its luma and the
/// luma's noise variance: what stands above the opening, less [`FLOOR`] variances over
/// it, so nothing at five noises and nearly all of it far above. Nothing where less
/// than [`SHARE`] of the light stands above (`gl_line` on the device).
pub(super) fn strength(luma: &[f32], var: &[f32], w: usize, h: usize) -> Vec<f32> {
    let mut s = thin(luma, w, h);
    s.par_iter_mut().enumerate().for_each(|(i, top)| {
        let t = *top;
        *top = if t > 0.0 && t >= SHARE * luma[i] {
            (t - (f64::from(FLOOR * var[i]) / f64::from(t)) as f32).max(0.0)
        } else {
            0.0
        };
    });
    s
}

/// [`strength`] of a frame from its planes.
pub(super) fn of_frame(planes: &[Vec<f32>], var: &[f32], w: usize, h: usize) -> Vec<f32> {
    let luma: Vec<f32> = planes[1]
        .par_iter()
        .zip(&planes[2])
        .map(|(a, b)| 0.5 * (a + b))
        .collect();
    strength(&luma, var, w, h)
}

impl Seen {
    /// A frame's [`strength`] and its greens: kept where no frame before showed more.
    pub fn add(&mut self, strength: &[f32], g1: &[f32], g2: &[f32]) {
        self.best.resize(strength.len(), 0.0);
        self.light.resize(strength.len(), 0.0);
        self.best
            .par_iter_mut()
            .zip(&mut self.light)
            .enumerate()
            .for_each(|(i, (best, light))| {
                if strength[i] > *best {
                    *best = strength[i];
                    *light = 0.5 * (g1[i] + g2[i]);
                }
            });
    }
}

/// How far each pixel is spared, 0 to 1, from the merge's green `ye` and the
/// layer's `yg`.
pub(super) fn guard(seen: &Seen, ye: &[f32], yg: &[f32], w: usize, h: usize) -> Vec<f32> {
    let held = thin(ye, w, h);
    let drawn = glint_layer::max_filter(&thin(yg, w, h), w, h, REACH);
    let line: Vec<f32> = (0..w * h)
        .into_par_iter()
        .map(|i| {
            let (t, light) = (held[i].min(seen.best[i]), seen.light[i]);
            if !(t > 0.0 && light > 0.0) {
                return 0.0;
            }
            let more = ((t - drawn[i]) / (MORE * t)).clamp(0.0, 1.0);
            let off = (ye[i] - light).abs() / light;
            more * (2.0 - off / HOLDS).clamp(0.0, 1.0)
        })
        .collect();
    let grown = glint_layer::max_filter(&line, w, h, REACH);
    glint_layer::box_filter(&grown, w, h, 1)
}

#[cfg(test)]
mod tests {
    use super::*;

    const W: usize = 96;
    const H: usize = 96;
    const SHOTS: usize = 12;
    /// The glints' shot and the line's.
    const NEAR: usize = 2;
    const FAR: usize = 10;
    /// The line runs down this column, the glint stands beside it.
    const LINE: usize = 46;
    const GLINT: (usize, usize) = (36, 32);
    /// A small glint, sharp in the line's shot.
    const SMALL: (usize, usize) = (23, 31);
    /// The glint round which the merge holds a ring that no shot shows.
    const RINGED: (usize, usize) = (72, 68);

    fn away(i: usize, (x, y): (usize, usize)) -> f32 {
        ((i % W) as f32 - x as f32).hypot((i / W) as f32 - y as f32)
    }

    fn glints(i: usize) -> f32 {
        let disc = |at| 12_000.0 * (3.0 - away(i, at)).clamp(0.0, 1.0);
        disc(GLINT) + disc(RINGED)
    }

    fn line(i: usize) -> f32 {
        let small =
            (SMALL.0..SMALL.0 + 3).contains(&(i % W)) && (SMALL.1..SMALL.1 + 3).contains(&(i / W));
        if small || (LINE..LINE + 2).contains(&(i % W)) && i / W < 60 {
            3000.0
        } else {
            0.0
        }
    }

    fn on_ring(i: usize) -> bool {
        (5.5..6.5).contains(&away(i, RINGED))
    }

    /// A lit line beside a glint, each sharp in a shot of its own, over a dark body.
    /// In the line's shot the glint's haze over it is 8 % of its light, as it is 6 % at
    /// the ridge this was made for. A haze of a quarter of the line hides it from
    /// [`guard`]: the merge then no longer holds that shot's light.
    /// The merge holds both sharp, and a false ring round a second glint. The least
    /// share of the line's light that is left and of the small glint's, and the most
    /// of the ring's.
    fn drawn(lines: bool, ring: glint_layer::Ring, radius: usize) -> [f32; 3] {
        let n = W * H;
        glint_layer::tests::start(W, H, lines, ring, radius);
        let of = |f: fn(usize) -> f32| (0..n).map(f).collect::<Vec<_>>();
        for k in 0..SHOTS {
            let at = |sharp: usize| 0.4 + 0.9 * k.abs_diff(sharp) as f64;
            let g = axial_colour::blur(&of(glints), W, H, at(NEAR));
            let l = axial_colour::blur(&of(line), W, H, at(FAR));
            let shot: Vec<f32> = (0..n).map(|i| 100.0 + g[i] + l[i]).collect();
            let var: Vec<f32> = shot.iter().map(|v| 4.0 + 0.4 * v).collect();
            let [e0, _] = depth_guide::energies(&shot, W, H);
            let planes = vec![shot.as_slice(); colour_carry::PLANES];
            glint_layer::add(&planes, &var, &e0);
        }
        let g = axial_colour::blur(&of(glints), W, H, 0.4);
        let l = axial_colour::blur(&of(line), W, H, 0.4);
        let merge: Vec<f32> = (0..n)
            .map(|i| 100.0 + g[i] + l[i] + if on_ring(i) { 1500.0 } else { 0.0 })
            .collect();
        let raw = vec![merge.clone(); colour_carry::PLANES];
        glint_layer::prepare(&raw, W, H).unwrap();
        let rgb = colour_carry::interleave(&raw, W, H);
        let mut out = rgb.clone();
        let mut l = glint_layer::layered(&rgb, W, H, &raw, 15_000.0, |_, v| v, false)
            .unwrap()
            .expect("a mask");
        glint_layer::blend(&mut out, 2 * W, &mut l);
        let share = |i: usize| {
            let at = (2 * (i / W) * 2 * W + 2 * (i % W)) * 3 + 1;
            (out[at] - 100.0) / (merge[i] - 100.0)
        };
        let left = (0..n)
            .filter(|i| i % W == LINE && (26..=38).contains(&(i / W)))
            .map(share)
            .fold(f32::INFINITY, f32::min);
        let ring = (0..n)
            .filter(|i| on_ring(*i))
            .map(share)
            .fold(0.0, f32::max);
        let small = (0..n)
            .filter(|i| i % W == SMALL.0 + 1 && i / W == SMALL.1 + 1)
            .map(share)
            .fold(f32::INFINITY, f32::min);
        [left, small, ring]
    }

    /// Without the guard the layer blurs the line away; with it the line stays, and
    /// the ring that no shot shows is painted over as before.
    #[test]
    fn what_a_shot_shows_stays_and_a_ring_that_none_shows_goes() {
        use glint_layer::Ring;
        let me = "glint_spare::tests::what_a_shot_shows_stays_and_a_ring_that_none_shows_goes";
        if !glint_layer::tests::alone(me) {
            return;
        }
        for (ring, radius) in [(Ring::LowPass, 4), (Ring::Layer, 8)] {
            let before = drawn(false, ring, radius);
            let after = drawn(true, ring, radius);
            println!("{ring:?}: line, small glint, false ring: {before:?} {after:?}");
            for (k, what) in ["line", "small glint"].iter().enumerate() {
                assert!(
                    before[k] < 0.5,
                    "{ring:?}: no harm to the {what}: {before:?}"
                );
                assert!(after[k] >= 0.8, "{ring:?}: the {what} is lost: {after:?}");
            }
            assert!(after[2] <= before[2] + 0.01, "{ring:?}: the ring is back");
        }
        // The ring round the glint is painted over, so its return would show.
        assert!(drawn(true, Ring::Layer, 8)[2] < 0.7);
    }

    /// A thin thing counts from five noises on, and only where it is most of the light.
    #[test]
    fn a_thin_thing_counts_above_five_noises_and_half_the_light() {
        let (w, h, at) = (16, 16, 8 * 16 + 8);
        let seen = |ground: f32, top: f32, var: f32| {
            let mut y = vec![ground; w * h];
            y[at] = ground + top;
            y[0] = f32::NAN;
            let s = strength(&y, &vec![var; w * h], w, h);
            let any = s.iter().filter(|v| **v > 0.0).count();
            assert_eq!(any, usize::from(s[at] > 0.0));
            s[at]
        };
        assert_eq!(seen(10.0, 40.0, 64.0), 0.0);
        assert!(seen(10.0, 41.0, 64.0) > 0.0);
        assert_eq!(seen(10.0, 40.0, 0.0), 40.0);
        assert_eq!(seen(100.0, 99.0, 0.0), 0.0);
        assert_eq!(seen(100.0, 101.0, 0.0), 101.0);
    }
}
