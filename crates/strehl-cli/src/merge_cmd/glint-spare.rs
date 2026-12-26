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
//! * **During the fold** each pixel keeps six numbers ([`Seen`]). Of the shot that shows
//!   the most of a thin lit thing right there: how much ([`strength`]), and its green.
//!   Of the shot that shows the most within two pixels: how much, and its red, green and
//!   blue at this pixel.
//! * **At the write** ([`guard`]) a pixel is spared as far as the merge holds the first
//!   shot's light and the layer does not, unless the layer has a top beside it that is
//!   brighter than the line and that the merge has not: that is a glint, and the layer's
//!   work. Nor is it spared where it stands on a wide glow, which is a glint that a shot
//!   shows out of focus. Two pixels round a line are spared as well, but
//!   only where the merge shows no light, in any colour, that the second shot does not
//!   show there, or is nearer to that shot than the layer is. No glint of the layer's
//!   grows from a spared pixel, its mask is lowered there, and the merge stays.
//!
//! No sharpness picks a pixel of the picture: the numbers are a witness, and the mask
//! is lowered by ramps. The noise is the fold's own model of it.
use super::*;

/// Half the width of the opening's square, plane px: a thing up to four px thin is lit.
const REACH: usize = 2;
/// The same of the wide square that tells a line from a glow.
const WIDE: usize = 4;
/// How much of what is too thin for the wide square must be too thin for the small one
/// too, both meant over 3 by 3: a line or a small glint stands alone, while a glint out
/// of focus lies on a wide glow. None is spared up to the first, all from the second.
const ALONE: [f32; 2] = [0.8, 0.9];
/// The square of how many noises a thin thing must stand above its ground to count.
pub(super) const FLOOR: f32 = 25.0;
/// The least share of the shot's light that must stand above the ground.
pub(super) const SHARE: f32 = 0.5;
/// How much farther than the merge the layer must be from the shot's light, as a share
/// of that light, for the merge to stay whole.
const MORE: f32 = 0.2;
/// How far from the shot's light the merge may be on a line and stay whole; at twice
/// this the shot vouches for nothing.
const HOLDS: f32 = 0.16;
/// The same beside a line, for light the merge has and the shot near does not.
const BESIDE: f32 = 0.12;
/// The same on the line itself. It is wide because the shot near may be another one
/// than the line's own, a little out of focus here.
const ON: f32 = 0.5;
/// The same once more for every spared pixel, after the edges are softened: what is
/// over twice the light of the shot near begins to go, from three times none is spared.
const EDGE: f32 = 1.0;
/// How bright a top of the layer's within [`REACH`] of a line may be that the merge has
/// not, as a share of the line: whole up to the first, nothing is spared from the second.
const TOPS: [f32; 2] = [1.0, 1.2];

/// What each pixel keeps of the shots.
#[derive(Default)]
pub(super) struct Seen {
    /// The greatest [`strength`] at the pixel, and that shot's green.
    pub best: Vec<f32>,
    pub light: Vec<f32>,
    /// The greatest within [`REACH`], and that shot's red, green and blue here.
    pub near: Vec<f32>,
    pub colour: [Vec<f32>; 3],
}

/// What one shot shows of thin lit things: at each pixel, and the most within
/// [`REACH`] of it.
pub(super) struct Shown {
    here: Vec<f32>,
    near: Vec<f32>,
}

/// The line of the log when lines were to be spared and no shot vouches for any.
pub(super) fn nothing(why: &str) -> String {
    format!(
        "glint layer     : NOTHING IS SPARED: {}=vouched was asked for, but {why}",
        glint_layer::SPARE_ENV
    )
}

/// One pass of the opening along one axis, the least or the greatest of the samples
/// within `reach`, cut off at the edge. What is not a number counts for nothing.
fn pass(v: &[f32], [w, h, reach]: [usize; 3], down: bool, greatest: bool) -> Vec<f32> {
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
            for from in y.saturating_sub(reach)..=(y + reach).min(h - 1) {
                for (x, v) in v[from * w..(from + 1) * w].iter().enumerate() {
                    take(x, *v);
                }
            }
        } else {
            let line = &v[y * w..(y + 1) * w];
            for x in 0..w {
                for v in &line[x.saturating_sub(reach)..=(x + reach).min(w - 1)] {
                    take(x, *v);
                }
            }
        }
    });
    out
}

/// What of `y` (`w` by `h`) is too thin for an opening's square of half width `reach`.
fn thin(y: &[f32], w: usize, h: usize, reach: usize) -> Vec<f32> {
    let of = [w, h, reach];
    let mut o = pass(y, of, false, false);
    for (down, greatest) in [(true, false), (false, true), (true, true)] {
        o = pass(&o, of, down, greatest);
    }
    o.par_iter_mut().zip(y).for_each(|(o, y)| *o = *y - *o);
    o
}

/// How much one shot shows of a thin lit thing at each pixel, from its luma and the
/// luma's noise variance: what stands above the opening, less [`FLOOR`] variances over
/// it, so nothing at five noises and nearly all of it far above. Nothing where less
/// than [`SHARE`] of the light stands above (`gl_line` on the device).
pub(super) fn strength(luma: &[f32], var: &[f32], w: usize, h: usize) -> Vec<f32> {
    let mut s = thin(luma, w, h, REACH);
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

impl Shown {
    pub fn new(here: Vec<f32>, w: usize, h: usize) -> Self {
        let near = pass(
            &pass(&here, [w, h, REACH], false, true),
            [w, h, REACH],
            true,
            true,
        );
        Self { here, near }
    }

    /// Of a frame from its planes and its luma's noise variance.
    pub fn of_frame(planes: &[Vec<f32>], var: &[f32], w: usize, h: usize) -> Self {
        let luma: Vec<f32> = planes[1]
            .par_iter()
            .zip(&planes[2])
            .map(|(a, b)| 0.5 * (a + b))
            .collect();
        Self::new(strength(&luma, var, w, h), w, h)
    }
}

/// Red, green and blue of pixel `i`: the means of the planes that carry each.
fn colour_at<P: AsRef<[f32]>>(planes: &[P], i: usize) -> [f32; 3] {
    let of = |p: usize| planes[p].as_ref()[i];
    [
        0.25 * (((of(0) + of(6)) + of(8)) + of(10)),
        0.5 * (of(1) + of(2)),
        0.25 * (((of(3) + of(5)) + of(7)) + of(9)),
    ]
}

/// [`colour_at`] of every pixel.
pub(super) fn colours(planes: &[Vec<f32>]) -> Vec<[f32; 3]> {
    (0..planes[0].len())
        .into_par_iter()
        .map(|i| colour_at(planes, i))
        .collect()
}

impl Seen {
    /// A frame's lines and its planes: kept where no frame before showed more
    /// (`gl_keep` on the device).
    pub fn add<P: AsRef<[f32]> + Sync>(&mut self, s: &Shown, planes: &[P]) {
        let n = s.here.len();
        let [r, g, b] = &mut self.colour;
        for v in [&mut self.best, &mut self.light, &mut self.near, r, g, b] {
            v.resize(n, 0.0);
        }
        let own = self.best.par_iter_mut().zip(&mut self.light);
        let near = self.near.par_iter_mut().zip(r).zip(g).zip(b);
        own.zip(near)
            .enumerate()
            .for_each(|(i, ((best, light), (((near, r), g), b)))| {
                if s.here[i] > *best {
                    *best = s.here[i];
                    *light = 0.5 * (planes[1].as_ref()[i] + planes[2].as_ref()[i]);
                }
                if s.near[i] > *near {
                    let c = colour_at(planes, i);
                    // A pixel the shot does not reach is not a number.
                    if c.iter().all(|v| *v > -1.0e30) {
                        *near = s.near[i];
                        [*r, *g, *b] = c;
                    }
                }
            });
    }
}

/// 1 up to `at`, falling to 0 at twice that.
fn within(off: f32, at: f32) -> f32 {
    (2.0 - off / at).clamp(0.0, 1.0)
}

/// How far each pixel is spared, 0 to 1, from the colours of the merge and the layer.
pub(super) fn guard(
    seen: &Seen,
    merge: &[[f32; 3]],
    layer: &[[f32; 3]],
    w: usize,
    h: usize,
) -> Vec<f32> {
    let green = |of: &[[f32; 3]]| of.par_iter().map(|v| v[1]).collect::<Vec<_>>();
    let merged = green(merge);
    let held = thin(&merged, w, h, REACH);
    // How much of a thing stands above its near ground and above its wide one.
    let mean = |mut v: Vec<f32>| {
        v.par_iter_mut()
            .filter(|v| !v.is_finite())
            .for_each(|v| *v = 0.0);
        glint_layer::box_filter(&v, w, h, 1)
    };
    let (narrow, wide) = (mean(held.clone()), mean(thin(&merged, w, h, WIDE)));
    let mut tops = thin(&green(layer), w, h, REACH);
    tops.par_iter_mut()
        .zip(&held)
        .for_each(|(t, m)| *t = (*t - m.max(0.0)).max(0.0));
    let tops = glint_layer::max_filter(&tops, w, h, REACH);
    // Of the shot near: how far the merge and the layer are from its light, in the
    // colour that is farthest, and how much light the merge has over it.
    let against = |i: usize| {
        let (mut m, mut l, mut over) = (0f32, 0f32, f32::NEG_INFINITY);
        for c in 0..3 {
            let light = seen.colour[c][i];
            let unit = light.max(0.25 * seen.colour[1][i]).max(1.0e-6);
            m = m.max((merge[i][c] - light).abs() / unit);
            l = l.max((layer[i][c] - light).abs() / unit);
            over = over.max((merge[i][c] - light) / unit);
        }
        (m, l, over)
    };
    let nearer = |m: f32, l: f32| ((l - m) / MORE).clamp(0.0, 1.0);
    let line: Vec<f32> = (0..w * h)
        .into_par_iter()
        .map(|i| {
            let light = seen.light[i];
            if !(held[i] > 0.0 && seen.best[i] > 0.0 && light > 0.0) {
                return 0.0;
            }
            let off = |v: f32| (v - light).abs() / light;
            let (m, l) = (off(merge[i][1]), off(layer[i][1]));
            let share = tops[i] / held[i].min(seen.best[i]);
            let free = ((TOPS[1] - share) / (TOPS[1] - TOPS[0])).clamp(0.0, 1.0);
            let alone = narrow[i] / wide[i].max(1.0e-6);
            let alone = ((alone - ALONE[0]) / (ALONE[1] - ALONE[0])).clamp(0.0, 1.0);
            within(m, HOLDS) * nearer(m, l) * within(against(i).2, ON) * free * alone
        })
        .collect();
    let mut grown = glint_layer::max_filter(&line, w, h, REACH);
    grown.par_iter_mut().enumerate().for_each(|(i, g)| {
        if !(held[i].is_finite() && seen.near[i] > 0.0) {
            *g = 0.0;
        } else if *g > 0.0 {
            let (m, l, over) = against(i);
            *g *= nearer(m, l).max(within(over, BESIDE)).max(line[i]);
        }
    });
    let mut soft = glint_layer::box_filter(&grown, w, h, 1);
    soft.par_iter_mut().enumerate().for_each(|(i, g)| {
        *g *= if held[i].is_finite() && seen.near[i] > 0.0 {
            within(against(i).2, EDGE)
        } else {
            0.0
        };
    });
    soft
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

    /// What is wrong in the made stack, besides the ring.
    #[derive(Clone, Copy, Debug, PartialEq)]
    enum Wrong {
        Nothing,
        /// The merge's red on the line is three times what any shot shows.
        Red,
        /// The merge has a bright crumb beside the line that no shot shows.
        Crumb,
        /// The glint's shot shows two lines, one at each side of the line's place.
        Doubled,
        /// One shot shows a wide glow beside the glint, out of focus, and the merge kept it.
        Glow,
        /// What the shots showed of lines is lost before the write.
        Forgotten,
    }

    const CRUMB: std::ops::Range<usize> = LINE + 2..LINE + 4;

    /// The middle of the glow, and its light at `i`: too wide for a line, though most of
    /// it is too thin for the opening's square.
    const GLOW: (usize, usize) = (36, 42);

    fn glow(i: usize) -> f32 {
        2500.0 * (-away(i, GLOW).powi(2) / 8.0).exp()
    }

    fn drawn(lines: bool, ring: glint_layer::Ring, radius: usize) -> [f32; 3] {
        picture(lines, ring, radius, Wrong::Nothing).0
    }

    /// A lit line beside a glint, each sharp in a shot of its own, over a dark body.
    /// In the line's shot the glint's haze over it is 8 % of its light, as it is 6 % at
    /// the ridge this was made for. A haze of a quarter of the line hides it from
    /// [`guard`]: the merge then no longer holds that shot's light.
    /// The merge holds both sharp, and a false ring round a second glint. The least
    /// share of the line's light that is left and of the small glint's, and the most
    /// of the ring's. Then the most of the line's red over its green, and the most of
    /// the crumb's light, or of the glow's.
    fn picture(
        lines: bool,
        ring: glint_layer::Ring,
        radius: usize,
        wrong: Wrong,
    ) -> ([f32; 3], f32, f32) {
        let n = W * H;
        glint_layer::tests::start(W, H, lines, ring, radius);
        let of = |f: fn(usize) -> f32| (0..n).map(f).collect::<Vec<_>>();
        for k in 0..SHOTS {
            let at = |sharp: usize| 0.4 + 0.9 * k.abs_diff(sharp) as f64;
            let g = axial_colour::blur(&of(glints), W, H, at(NEAR));
            let mut l = axial_colour::blur(&of(line), W, H, at(FAR));
            if wrong == Wrong::Doubled && k == NEAR {
                let two = |i: usize| i / W < 60 && [LINE - 2, LINE + 3].contains(&(i % W));
                l = (0..n).map(|i| if two(i) { 2700.0 } else { 0.0 }).collect();
            }
            if wrong == Wrong::Glow && k == 6 {
                l.iter_mut().enumerate().for_each(|(i, l)| *l += glow(i));
            }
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
        let mut raw = vec![merge.clone(); colour_carry::PLANES];
        let crumb = |i: usize| CRUMB.contains(&(i % W)) && (30..34).contains(&(i / W));
        for i in 0..n {
            if wrong == Wrong::Red && (LINE..LINE + 2).contains(&(i % W)) && i / W < 60 {
                [0, 6, 8, 10].iter().for_each(|p| raw[*p][i] *= 3.0);
            }
            if wrong == Wrong::Crumb && crumb(i) {
                raw.iter_mut().for_each(|p| p[i] = 2500.0);
            }
            if wrong == Wrong::Glow {
                raw.iter_mut().for_each(|p| p[i] += glow(i));
            }
        }
        if wrong == Wrong::Forgotten {
            glint_layer::tests::forget_lines();
        }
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
        let at = |i: usize, c: usize| out[(2 * (i / W) * 2 * W + 2 * (i % W)) * 3 + c];
        let red = (0..n)
            .filter(|i| i % W == LINE && (26..=38).contains(&(i / W)))
            .map(|i| at(i, 0) / at(i, 1))
            .fold(0.0, f32::max);
        let spot = |i: usize| match wrong {
            Wrong::Glow => (i % W, i / W) == GLOW,
            _ => crumb(i),
        };
        let lump = (0..n).filter(|i| spot(*i)).map(|i| at(i, 1));
        ([left, small, ring], red, lump.fold(0.0, f32::max))
    }

    /// Runs `check` on the made stack with `wrong` in it, without the guard and with
    /// it, in both forms of the layer.
    fn both(me: &str, wrong: Wrong, check: impl Fn(&str, [([f32; 3], f32, f32); 2])) {
        use glint_layer::Ring;
        if !glint_layer::tests::alone(&format!("glint_spare::tests::{me}")) {
            return;
        }
        for (ring, radius) in [(Ring::LowPass, 4), (Ring::Layer, 8)] {
            let p = [false, true].map(|lines| picture(lines, ring, radius, wrong));
            println!("{wrong:?} {ring:?}: {p:?}");
            check(&format!("{ring:?}: {p:?}"), p);
        }
    }

    /// A red that no shot shows does not come back with the line's green.
    #[test]
    fn a_false_red_on_a_line_does_not_come_back() {
        both(
            "a_false_red_on_a_line_does_not_come_back",
            Wrong::Red,
            |say, [off, on]| assert!(on.1 <= off.1.max(1.0) + 0.05, "{say}"),
        );
    }

    /// Nor does a crumb beside it.
    #[test]
    fn a_crumb_beside_a_line_does_not_come_back() {
        both(
            "a_crumb_beside_a_line_does_not_come_back",
            Wrong::Crumb,
            |say, [off, on]| assert!(on.2 <= 1.1 * off.2, "{say}"),
        );
    }

    /// A wide glow that one shot shows out of focus is not a line.
    #[test]
    fn a_wide_glow_beside_a_glint_does_not_come_back() {
        both(
            "a_wide_glow_beside_a_glint_does_not_come_back",
            Wrong::Glow,
            |say, [off, on]| assert!(on.2 <= 1.1 * off.2, "{say}"),
        );
    }

    /// Two lines in the layer beside the line's place are not the line.
    #[test]
    fn a_line_that_the_layer_draws_twice_comes_back_once() {
        both(
            "a_line_that_the_layer_draws_twice_comes_back_once",
            Wrong::Doubled,
            |say, [off, on]| {
                assert!(off.0[0] < 0.6, "no harm: {say}");
                assert!(on.0[0] >= 0.8, "{say}");
            },
        );
    }

    /// Asked for with nothing kept, the guard says so, and the layer is drawn as
    /// without it.
    #[test]
    fn with_nothing_to_go_on_it_says_so() {
        use glint_layer::Ring;
        let me = "glint_spare::tests::with_nothing_to_go_on_it_says_so";
        if let Some(said) = glint_layer::tests::said_alone(me) {
            assert_eq!(said.matches("NOTHING IS SPARED").count(), 1, "{said}");
            assert!(
                said.contains(&format!("none of the {SHOTS} shots")),
                "{said}"
            );
            return;
        }
        let plain = picture(false, Ring::LowPass, 4, Wrong::Nothing);
        assert_eq!(picture(true, Ring::LowPass, 4, Wrong::Forgotten), plain);
        assert_ne!(picture(true, Ring::LowPass, 4, Wrong::Nothing), plain);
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
