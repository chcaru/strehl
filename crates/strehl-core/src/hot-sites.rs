//! Hot sensor sites found in the stack itself, and taken out of its samples.
//!
//! At long exposures some photosites read tens to hundreds of DN too high at
//! ISO 100. Each keeps its place on the sensor while the alignment carries
//! the picture across it, so the fold draws it once a plane, along a line.
//!
//! # Finding them
//!
//! No dark frame is asked for. In a four-shot group the sensor moves by one
//! photosite between shots, so light moves on the photosites and a hot site
//! does not. [`stand_outs`] lists the sites that stand over their same-colour
//! neighbours in all four shots by the injected noise model. A small bright
//! glint can do that too, for as long as it stays on the site, so
//! [`recurring`] keeps a site only when it stands out in most of the groups
//! sampled across the stack **and** the alignment carried the picture over
//! it by at least [`MIN_TRAVEL`] between those groups.
//!
//! The alignment speaks for the picture as a whole. A mirror's reflection of
//! the lamp can rest on the sensor while the picture moves, and then stands
//! out in every group. The photosites that touch the site tell the two apart:
//! over a group's four shots each of them reads two of the same four places
//! of the picture, so about half of any light on the site shows on them too,
//! and nothing of a hot site's excess does ([`StandOut::light`]). Where they
//! are clipped they say nothing, and nothing is mapped on their silence.
//!
//! Where the picture does not move, the lens decides: a hot site's excess
//! sits on one site, and a blurred glint must light the ring too. How much
//! is read from the stack's own glints ([`isolation_limit`]), because a
//! sharper lens than the one this was measured on lights it less.
//!
//! # Taking them out
//!
//! [`HotSites::repair`] works on one decoded frame. The dark signal follows
//! the sensor's temperature (one pass began 55 % over its end), so a fixed
//! subtraction leaves a remainder. The excess the frame itself shows over
//! the site's neighbours is used where the neighbours are quiet. Where they
//! carry detail it is the mapped excess, scaled by the one factor the
//! frame's quiet sites agree on. Either way no more is taken than the
//! stack's own samples of that site allow. A clipped sample is left alone.
//!
//! Sites switch on and off within a stack, some from shot to shot. A sample
//! that rules the mapped excess out by the injected noise model is therefore
//! left as it is, or loses only what it clearly shows itself.

use std::collections::BTreeMap;

use rayon::prelude::*;

use crate::CfaPlane;
use crate::noise::NoiseModel;
use crate::pixel_shift::CLIP_FRACTION;

/// How far, in sigma of the injected model, a site stands over its second
/// highest same-colour neighbour in every shot of a group.
pub const STAND_OUT_SIGMA: f32 = 3.0;
/// The least the picture must have moved over a site, in sensor px, between
/// the groups that show it. A glint that fills one site and not the next of
/// its colour (at most two px away) has left it within this distance.
pub const MIN_TRAVEL: f32 = 3.0;
/// The most of its excess a still site's ring may show, whatever the
/// stack's glints say. On the lens this was measured on (cutoff 0.36 to 0.47
/// cycles a px) diffraction alone puts 0.15 or more there.
const MAX_SHARE: f32 = 0.10;
/// The most of a site's excess that the photosites touching it may show: half
/// of what the four shots' geometry puts there for light. By diffraction alone
/// a white point leaves 0.54 there on the lens this was measured on and 0.41
/// on one twice as sharp.
const MAX_LIGHT: f32 = 0.25;
/// Groups in which the photosites round a site can be read, at least.
const MIN_WITNESSES: usize = 2;
/// Fewer glints than this say nothing about the lens.
const MIN_GLINTS: usize = 200;
/// Quiet sites a frame needs before their common factor is used.
const MIN_QUIET: usize = 8;
/// Groups sampled across the stack.
pub const SAMPLED_GROUPS: usize = 8;
/// The fewest groups a map is made from.
pub const MIN_GROUPS: usize = 4;
/// Sites this close to the edge of the active area have no full ring of
/// neighbours and are not looked at.
const EDGE: usize = 2;
/// The eight nearest photosites of a red or blue one's colour.
const RING: [(isize, isize); 8] = [
    (-2, -2),
    (0, -2),
    (2, -2),
    (-2, 0),
    (2, 0),
    (-2, 2),
    (0, 2),
    (2, 2),
];
/// The eight nearest greens of a green one, both green planes.
const RING_GREEN: [(isize, isize); 8] = [
    (-1, -1),
    (1, -1),
    (-1, 1),
    (1, 1),
    (0, -2),
    (0, 2),
    (-2, 0),
    (2, 0),
];

/// The photosites that touch a site.
const TOUCHING: [(isize, isize); 4] = [(0, -1), (0, 1), (-1, 0), (1, 0)];
/// The photosites of the touching ones' colours two and three px away.
const AROUND: [(isize, isize); 12] = [
    (-1, -2),
    (1, -2),
    (-2, -1),
    (2, -1),
    (-2, 1),
    (2, 1),
    (-1, 2),
    (1, 2),
    (0, -3),
    (-3, 0),
    (3, 0),
    (0, 3),
];

#[inline]
fn ring_at(x: usize, y: usize) -> &'static [(isize, isize); 8] {
    if (x + y) % 2 == 1 { &RING_GREEN } else { &RING }
}

/// Of `n` sampled groups, how many must show a site.
pub fn needed(n: usize) -> usize {
    (5 * n).div_ceil(8).max(MIN_GROUPS)
}

/// One decoded frame's samples: the whole buffer and its active area.
#[derive(Clone, Copy)]
pub struct Samples<'a> {
    pub data: &'a [u16],
    pub stride: usize,
    pub x: usize,
    pub y: usize,
    pub width: usize,
    pub height: usize,
    pub black: f32,
}

impl Samples<'_> {
    #[inline]
    fn at(&self, x: usize, y: usize) -> u16 {
        self.data[(self.y + y) * self.stride + self.x + x]
    }

    /// The ring's samples, ascending.
    #[inline]
    fn ring(&self, x: usize, y: usize) -> [u16; 8] {
        let mut r = ring_at(x, y)
            .map(|(dx, dy)| self.at(x.wrapping_add_signed(dx), y.wrapping_add_signed(dy)));
        r.sort_unstable();
        r
    }
}

/// A site that stands over its neighbours in all four shots of one group.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct StandOut {
    pub x: u32,
    pub y: u32,
    /// Mean over the four shots of the sample less its ring's median, DN.
    pub excess: f32,
    /// Mean over the four shots of the ring's spread (second highest less
    /// second lowest), DN: how quiet the surroundings are.
    pub spread: f32,
    /// How much of the excess the photosites touching the site show, as a
    /// share of it: about half and more for light, zero for a hot site.
    /// `None` where they cannot say: one of those read for it is clipped, or
    /// their own light is so weak that they would not show [`MAX_LIGHT`] of it
    /// over the injected noise.
    pub light: Option<f32>,
}

impl StandOut {
    /// The ring's spread as a share of the site's excess: near zero for a
    /// strong hot site, large for light that came through a lens.
    fn share(&self) -> f32 {
        self.spread / self.excess
    }
}

/// The sample's excess over its ring's median and the ring's spread, when
/// it stands out.
#[inline]
fn stands_out(f: &Samples<'_>, noise: &NoiseModel, x: usize, y: usize) -> Option<(f32, f32)> {
    let v = f.at(x, y);
    // Cheap first: at most one neighbour may reach the sample.
    if v <= f.at(x - 2, y) && v <= f.at(x + 2, y) {
        return None;
    }
    let r = f.ring(x, y);
    if v <= r[6] {
        return None;
    }
    let sigma = noise.sigma(CfaPlane::rggb_at(x, y), f32::from(r[6]) - f.black);
    if f32::from(v - r[6]) <= STAND_OUT_SIGMA * sigma {
        return None;
    }
    let median = (f32::from(r[3]) + f32::from(r[4])) / 2.0;
    Some((f32::from(v) - median, f32::from(r[6] - r[1])))
}

/// The lamp's colour as the sensor reads it, from a frame's as-shot white
/// balance (gains for red, green and blue).
///
/// Unknown, it is taken for one that all three answer to alike. A balance that
/// is wrong counts by its error in the ratio of two colours: up to a factor of
/// two, light still shows over [`MAX_LIGHT`]. Either way an error can only
/// leave a hot site in the picture as it is, or light at rest mapped as it was
/// before there was a floor.
pub fn lamp_colour(white_balance: Option<[f32; 3]>) -> [f32; 3] {
    white_balance.map_or([1.0; 3], |g| g.map(|g| 1.0 / g))
}

/// [`StandOut::light`] of a site that stands out, from the means of the
/// group's four shots, which do not depend on the order of the shots.
fn light_beside(
    frames: &[Samples<'_>; 4],
    noise: &NoiseModel,
    lamp: [f32; 3],
    x: usize,
    y: usize,
) -> Option<f32> {
    let (w, h) = (frames[0].width, frames[0].height);
    let green = (x + y) % 2 == 1;
    // A photosite's mean over black: nothing outside the active area, an
    // error when it is clipped in one of the shots.
    let mean = |&(dx, dy): &(isize, isize)| {
        let x = x.checked_add_signed(dx).filter(|x| *x < w)?;
        let y = y.checked_add_signed(dy).filter(|y| *y < h)?;
        let levels = noise.plane(CfaPlane::rggb_at(x, y)).levels;
        let clip = levels.black + CLIP_FRACTION * levels.range();
        let all = frames.map(|f| f32::from(f.at(x, y)));
        if all.iter().any(|v| *v >= clip) {
            return Some(Err(()));
        }
        Some(Ok(all.iter().sum::<f32>() / 4.0 - frames[0].black))
    };
    let level = |places: &[(isize, isize)]| -> Option<f32> {
        let mut v: Vec<f32> = places
            .iter()
            .filter_map(mean)
            .collect::<Result<_, _>>()
            .ok()?;
        (!v.is_empty()).then(|| median(&mut v))
    };
    // A level with a floor of read noise under it, so that the ratio of two
    // dark surroundings stays near one.
    let floored = |level: f32, (dx, dy): (isize, isize)| {
        let plane = CfaPlane::rggb_at(x.wrapping_add_signed(dx), y.wrapping_add_signed(dy));
        level.max(0.0) + noise.sigma(plane, 0.0)
    };
    let of_lamp = |plane: CfaPlane| match plane {
        CfaPlane::R => lamp[0],
        CfaPlane::B => lamp[2],
        _ => lamp[1],
    };
    let ring = level(ring_at(x, y))?;
    let own = level(&[(0, 0)])? - ring;
    let mut beside = [0.0f32; 4];
    let mut sigma = 0.0;
    for (b, at) in beside.iter_mut().zip(TOUCHING) {
        // Greens alone touch a red or blue site; a green one is touched by red
        // on one axis and blue on the other.
        let colour: Vec<_> = AROUND
            .into_iter()
            .filter(|a| !green || (a.1 - at.1) % 2 == 0)
            .collect();
        let around = level(&colour)?;
        // What light of the ground's own colour gives the site for what it
        // gives here. The lamp's reflection keeps the lamp's colour, though,
        // and on ground that is dark in the site's colour it gives more.
        let plane = CfaPlane::rggb_at(x.wrapping_add_signed(at.0), y.wrapping_add_signed(at.1));
        let ground = floored(ring, (0, 0)) / floored(around, at);
        let ratio = ground.max(of_lamp(CfaPlane::rggb_at(x, y)) / of_lamp(plane));
        *b = (level(&[at])? - around) * ratio;
        sigma += ratio * noise.sigma(plane, around.max(0.0)) / 8.0;
    }
    // The middle two: one of the four may be a hot site itself. `sigma` is that
    // of one photosite's mean over the four shots; two together have 0.7 of it.
    (MAX_LIGHT * own >= 0.7 * sigma).then(|| median(&mut beside) / own)
}

/// The sites that stand out in every one of a group's four shots, in row
/// order. The frames must share one geometry.
///
/// `lamp` is what the lamp's white gives red, green and blue photosites
/// ([`lamp_colour`]).
pub fn stand_outs(frames: &[Samples<'_>; 4], noise: &NoiseModel, lamp: [f32; 3]) -> Vec<StandOut> {
    let (w, h) = (frames[0].width, frames[0].height);
    assert!(frames.iter().all(|f| (f.width, f.height) == (w, h)));
    if w <= 2 * EDGE || h <= 2 * EDGE {
        return Vec::new();
    }
    (EDGE..h - EDGE)
        .into_par_iter()
        .flat_map_iter(|y| {
            (EDGE..w - EDGE).filter_map(move |x| {
                let mut sum = (0.0, 0.0);
                for f in frames {
                    let (e, s) = stands_out(f, noise, x, y)?;
                    sum = (sum.0 + e, sum.1 + s);
                }
                Some(StandOut {
                    x: x as u32,
                    y: y as u32,
                    excess: sum.0 / 4.0,
                    spread: sum.1 / 4.0,
                    light: light_beside(frames, noise, lamp, x, y),
                })
            })
        })
        .collect()
}

/// A site of the map.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Site {
    pub x: u32,
    pub y: u32,
    /// The range of excess the stack's own samples allow, DN.
    pub low: f32,
    pub high: f32,
    /// Sampled groups that show it.
    pub seen: u32,
}

/// The largest [`StandOut::share`] a site may have to count as isolated:
/// half of what all but one in a hundred of the stack's own glints show (the
/// places that stand out in one group only), and never over [`MAX_SHARE`].
/// `None` when the stack shows too few glints to say.
fn isolation_limit(glints: &mut [f32]) -> Option<f32> {
    if glints.len() < MIN_GLINTS {
        return None;
    }
    let k = glints.len() / 100;
    let (_, low, _) = glints.select_nth_unstable_by(k, f32::total_cmp);
    Some((*low / 2.0).min(MAX_SHARE))
}

/// The places that recurred as a hot site does and are left alone.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct LeftAlone {
    /// The picture did not move over them ([`MIN_TRAVEL`]) and they are not
    /// isolated ([`isolation_limit`]).
    pub still: usize,
    /// The photosites that touch them show it too ([`StandOut::light`]).
    pub light: usize,
    /// Those photosites cannot say, clipped mostly: nothing tells such a place
    /// from light.
    pub unread: usize,
}

/// The map's sites, and the places that recurred and are left alone.
///
/// `travel(x, y, groups)` is how far the picture moved over the site between
/// the listed groups, in sensor px.
pub fn recurring(
    groups: &[Vec<StandOut>],
    travel: impl Fn(u32, u32, &[usize]) -> f32,
) -> (Vec<Site>, LeftAlone) {
    if groups.len() < MIN_GROUPS {
        return (Vec::new(), LeftAlone::default());
    }
    let need = needed(groups.len());
    let mut seen: BTreeMap<(u32, u32), Vec<(usize, StandOut)>> = BTreeMap::new();
    for (g, list) in groups.iter().enumerate() {
        for s in list {
            seen.entry((s.y, s.x)).or_default().push((g, *s));
        }
    }
    let mut glints: Vec<f32> = seen
        .values()
        .filter(|at| at.len() == 1)
        .map(|at| at[0].1.share())
        .collect();
    let limit = isolation_limit(&mut glints);
    let mut left = LeftAlone::default();
    let mut kept = Vec::new();
    for ((y, x), at) in seen {
        if at.len() < need {
            continue;
        }
        let which: Vec<usize> = at.iter().map(|(g, _)| *g).collect();
        if travel(x, y, &which) < MIN_TRAVEL {
            let mut shares: Vec<f32> = at.iter().map(|(_, s)| s.share()).collect();
            if limit.is_none_or(|l| median(&mut shares) > l) {
                left.still += 1;
                continue;
            }
        }
        let mut beside: Vec<f32> = at.iter().filter_map(|(_, s)| s.light).collect();
        if beside.len() < MIN_WITNESSES {
            left.unread += 1;
            continue;
        }
        if median(&mut beside) > MAX_LIGHT {
            left.light += 1;
            continue;
        }
        kept.push(((y, x), at));
    }
    // One factor a group, for the sensor's temperature at that moment: the
    // sites' excesses are compared as if all were read at one.
    let mut ratios: Vec<Vec<f32>> = vec![Vec::new(); groups.len()];
    for (_, at) in &kept {
        let mut e: Vec<f32> = at.iter().map(|(_, s)| s.excess).collect();
        let usual = median(&mut e);
        for (g, s) in at.iter().filter(|(_, s)| s.share() < 2.0 * MAX_SHARE) {
            ratios[*g].push(s.excess / usual);
        }
    }
    let factors: Vec<f32> = ratios.iter_mut().map(|r| common_factor(r)).collect();
    let mut sites = Vec::new();
    for ((y, x), mut at) in kept {
        for (g, s) in &mut at {
            s.excess /= factors[*g];
        }
        // The excess is read best where the surroundings are quiet.
        at.sort_by(|a, b| a.1.spread.total_cmp(&b.1.spread));
        let quiet = &at[..at.len().div_ceil(2)];
        let low = quiet.iter().map(|q| q.1.excess).fold(f32::MAX, f32::min);
        let high = quiet.iter().map(|q| q.1.excess).fold(0.0, f32::max);
        sites.push(Site {
            x,
            y,
            low: low * (1.0 - DRIFT),
            high: high * (1.0 + DRIFT),
            seen: at.len() as u32,
        });
    }
    (sites, left)
}

/// Room on either side of the range, for what one factor a frame does not
/// follow: single sites leave it by 8 % rms, 12 % in the first plane.
const DRIFT: f32 = 0.15;

fn median(v: &mut [f32]) -> f32 {
    v.sort_by(f32::total_cmp);
    (v[(v.len() - 1) / 2] + v[v.len() / 2]) / 2.0
}

/// The median of the sites' ratios; one when too few speak.
fn common_factor(ratios: &mut [f32]) -> f32 {
    if ratios.len() < MIN_QUIET {
        return 1.0;
    }
    median(ratios).max(0.0)
}

/// What [`HotSites::repair`] did to one frame.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Repaired {
    pub changed: usize,
    pub clipped: usize,
}

/// What a site's plain neighbours say about its place.
struct Ring {
    median: f32,
    /// Sample variance.
    scatter: f32,
}

/// The stack's hot sites and the noise model their repair reads.
#[derive(Clone, Debug)]
pub struct HotSites {
    width: usize,
    height: usize,
    sites: Vec<Site>,
    /// Bit `i` is set when neighbour `i` of the site's ring is a hot site too.
    hot_neighbours: Vec<u8>,
    noise: NoiseModel,
}

impl HotSites {
    pub fn new(width: usize, height: usize, mut sites: Vec<Site>, noise: NoiseModel) -> Self {
        sites.retain(|s| {
            let (x, y) = (s.x as usize, s.y as usize);
            (EDGE..width.saturating_sub(EDGE)).contains(&x)
                && (EDGE..height.saturating_sub(EDGE)).contains(&y)
        });
        sites.sort_by_key(|s| (s.y, s.x));
        sites.dedup_by_key(|s| (s.y, s.x));
        let hot_neighbours = sites
            .iter()
            .map(|s| {
                ring_at(s.x as usize, s.y as usize).iter().enumerate().fold(
                    0u8,
                    |m, (i, (dx, dy))| {
                        let at = (
                            (s.y as usize).wrapping_add_signed(*dy) as u32,
                            (s.x as usize).wrapping_add_signed(*dx) as u32,
                        );
                        let hot = sites.binary_search_by_key(&at, |t| (t.y, t.x)).is_ok();
                        m | u8::from(hot) << i
                    },
                )
            })
            .collect();
        Self {
            width,
            height,
            sites,
            hot_neighbours,
            noise,
        }
    }

    pub fn sites(&self) -> &[Site] {
        &self.sites
    }

    /// Whether the map is of frames with this active area.
    pub fn fits(&self, width: usize, height: usize) -> bool {
        (self.width, self.height) == (width, height)
    }

    /// The map as text, one site a line; its hash identifies the map.
    pub fn to_text(&self) -> String {
        let mut t = format!(
            "strehl hot sites v1 {} {}\nx y low_dn high_dn groups\n",
            self.width, self.height
        );
        for s in &self.sites {
            t += &format!("{} {} {} {} {}\n", s.x, s.y, s.low, s.high, s.seen);
        }
        t
    }

    /// [`Self::to_text`] read back; `None` for anything else.
    pub fn from_text(text: &str, noise: NoiseModel) -> Option<Self> {
        let mut lines = text.lines();
        let mut head = lines
            .next()?
            .strip_prefix("strehl hot sites v1 ")?
            .split(' ');
        let (width, height) = (head.next()?.parse().ok()?, head.next()?.parse().ok()?);
        lines.next()?;
        let sites = lines
            .map(|l| {
                let mut f = l.split(' ');
                Some(Site {
                    x: f.next()?.parse().ok()?,
                    y: f.next()?.parse().ok()?,
                    low: f.next()?.parse().ok()?,
                    high: f.next()?.parse().ok()?,
                    seen: f.next()?.parse().ok()?,
                })
            })
            .collect::<Option<Vec<_>>>()?;
        Some(Self::new(width, height, sites, noise))
    }

    /// The buffer rows a decode of `rows` must also hold: the two above and
    /// the two below every wanted row with a site on it. `top` is the active area's
    /// first buffer row.
    pub fn rows_needed(&self, rows: &[bool], top: usize) -> Vec<bool> {
        let mut out = rows.to_vec();
        for s in &self.sites {
            let y = top + s.y as usize;
            if rows.get(y) == Some(&true) {
                for n in y - 2..=y + 2 {
                    if let Some(r) = out.get_mut(n) {
                        *r = true;
                    }
                }
            }
        }
        out
    }

    /// The factor by which this frame's excesses differ from the map's: the
    /// median over its quiet sites. Of a whole decode only.
    pub fn factor(&self, f: &Samples<'_>, white: f32) -> f32 {
        let mut ratios: Vec<f32> = self
            .sites
            .iter()
            .zip(&self.hot_neighbours)
            .filter_map(|(s, hot)| {
                let (x, y) = (s.x as usize, s.y as usize);
                let ring = ring_of(f, x, y, *hot)?;
                let v = f32::from(f.at(x, y));
                let plane = CfaPlane::rggb_at(x, y);
                let variance = self.noise.variance(plane, ring.median - f.black);
                let mid = (s.low + s.high) / 2.0;
                let strong = mid * mid >= 100.0 * variance;
                (strong && ring.scatter <= 3.0 * variance && v < white)
                    .then(|| (v - ring.median) / mid)
            })
            .collect();
        common_factor(&mut ratios)
    }

    /// Take the sites' excess out of one frame's samples; `factor` is
    /// [`Self::factor`] of the whole frame, also for a partial decode.
    ///
    /// With `held` (a partial decode's buffer rows), a site whose own or
    /// neighbouring rows are missing is not repaired, and its row is marked
    /// as not held: no caller reads an unrepaired sample.
    pub fn repair(
        &self,
        data: &mut [u16],
        frame: impl Fn(&[u16]) -> Samples<'_>,
        white: f32,
        factor: f32,
        held: Option<&mut Vec<bool>>,
    ) -> Repaired {
        let mut out = Repaired::default();
        // Every new value from the samples as decoded, then written.
        let mut writes: Vec<(usize, u16)> = Vec::with_capacity(self.sites.len());
        let mut lost: Vec<usize> = Vec::new();
        {
            let f = frame(data);
            for (s, hot) in self.sites.iter().zip(&self.hot_neighbours) {
                let (x, y) = (s.x as usize, s.y as usize);
                let row = f.y + y;
                if let Some(h) = held.as_deref() {
                    if !h[row] {
                        continue;
                    }
                    if h[row - 2..=row + 2].contains(&false) {
                        lost.push(row);
                        continue;
                    }
                }
                let v = f.at(x, y);
                if f32::from(v) >= white {
                    out.clipped += 1;
                    continue;
                }
                let new = self.repaired(&f, s, *hot, v, factor);
                if new != v {
                    writes.push((row * f.stride + f.x + x, new));
                }
            }
        }
        out.changed = writes.len();
        for (i, v) in writes {
            data[i] = v;
        }
        if let Some(h) = held {
            for row in lost {
                h[row] = false;
            }
        }
        out
    }

    fn repaired(&self, f: &Samples<'_>, s: &Site, hot: u8, v: u16, factor: f32) -> u16 {
        let (x, y) = (s.x as usize, s.y as usize);
        let v = f32::from(v);
        let (low, high) = (s.low * factor, s.high * factor);
        let mid = (low + high) / 2.0;
        let plane = CfaPlane::rggb_at(x, y);
        let Some(ring) = ring_of(f, x, y, hot) else {
            // Too few plain neighbours to tell the excess from light.
            return v as u16;
        };
        // No sample holds more excess than it reads.
        let holds = v - f.black >= low - STAND_OUT_SIGMA * self.noise.sigma(plane, high);
        let level = ring.median - f.black;
        let sigma = self.noise.sigma(plane, level.max(0.0) + high);
        // The noise is the injected model's alone. `structure` is no estimate of
        // it: it is what the ring's samples differ by beyond that noise, because
        // the picture has an edge or texture there. Twice the noise allows for
        // an eight-sample scatter.
        let structure = (ring.scatter - 2.0 * self.noise.variance(plane, level)).max(0.0);
        let over = v - ring.median;
        if !holds || over < low - STAND_OUT_SIGMA * (sigma * sigma + structure).sqrt() {
            // The site is quiet in this shot, or in a lower state of its own.
            let quiet = (self.noise.variance(plane, level) + structure).sqrt();
            let lower = over > STAND_OUT_SIGMA * quiet;
            return if lower { ring.median.round() } else { v } as u16;
        }
        let shown = over
            .clamp(
                low - STAND_OUT_SIGMA * sigma,
                high + STAND_OUT_SIGMA * sigma,
            )
            .max(0.0);
        // How far the neighbours speak for the site: fully when they scatter
        // like noise, not at all when they scatter far more than the excess
        // is uncertain by.
        let unsure = ((high - low) / 2.0).powi(2);
        let trust = unsure / (unsure + structure).max(f32::MIN_POSITIVE);
        (v - (mid + trust * (shown - mid))).round().max(0.0) as u16
    }
}

/// The ring without the neighbours `hot` marks; `None` with fewer than four.
fn ring_of(f: &Samples<'_>, x: usize, y: usize, hot: u8) -> Option<Ring> {
    let mut ring = [0.0f32; 8];
    let mut n = 0;
    for (i, (dx, dy)) in ring_at(x, y).iter().enumerate() {
        if hot >> i & 1 == 0 {
            ring[n] = f32::from(f.at(x.wrapping_add_signed(*dx), y.wrapping_add_signed(*dy)));
            n += 1;
        }
    }
    if n < 4 {
        return None;
    }
    let ring = &mut ring[..n];
    let mean = ring.iter().sum::<f32>() / n as f32;
    Some(Ring {
        scatter: ring.iter().map(|r| (r - mean) * (r - mean)).sum::<f32>() / (n - 1) as f32,
        median: median(ring),
    })
}

#[cfg(test)]
#[path = "hot-sites-tests.rs"]
mod tests;
