//! Single-frame photosite hits in a pixel-shift group (frontier plan P2,
//! part 1; `docs/proposals/2026-12-image-quality-frontier/before-the-fold.md`).
//!
//! One photosite of one frame can read far above everything around it: a
//! particle hit or a site that blinks once. On a dark ground it is the only
//! contrast in its plane, so the fold keeps it, and the picture carries a lone
//! pixel of one primary (census.md 3.7: one traced, 3 285 DN in one frame of
//! 728).
//!
//! **The test.** A photosite of member `m` is a hit when all hold:
//!
//! 1. it exceeds the largest of its eight same-colour neighbours by more than
//!    `k` sigma of the injected noise model at that neighbour's level
//!    ([`NoiseModel::sigma_at`], so a filled site of plan P6 is judged on its
//!    own noise when the stack's model carries the map), and by more than
//!    `floor_e` electrons (320: 129 DN at ISO 100). The floor keeps the test
//!    to hits that show (the traced ones are 1 000 to 3 300 DN) and leaves
//!    the swinging sites' tail of tens of DN, which plan P2 part 2 is for, so
//!    the noise statistics the injected model describes are untouched;
//! 2. every other member of the group, at the same scene point, is quiet:
//!    over the same-colour photosites of a `(2 r + 1)` square window centred
//!    where that member sees the scene point, the largest sample stands less
//!    than `witness_alone` times the excess above the hit's own background
//!    (the median of its eight neighbours). Exposure gains are divided out.
//! 3. no sample of any colour is clipped in its own 5 x 5 neighbourhood or in
//!    a witness window. Beside a blown light the unclipped colour swings from
//!    shot to shot by thousands of DN (MEASURED on the granulate scarab, lane
//!    p2-hits), and one colour's window cannot tell that from a hit;
//! 4. its surroundings are dark in every colour: the median of 2., and the
//!    median of the other 24 sites of its 5 x 5, are both under `dim` times
//!    its excess. On a lit animal a real glint changes between the shots, and a blue glint at an
//!    open aperture is hardly wider than a photosite: with a witness of 0.25
//!    and without this test, 19 of the 84 sites taken on 32 planes of a lit
//!    weevil were glints (MEASURED against the same planes' shorter exposure,
//!    lane qf-specks). The site's own colour is not enough: a green scarab's
//!    lit wing case is dark in blue, and there a blue glint passed. Nor is a
//!    quarter: on a dragonfly, where something moved between the shots, light
//!    of 0.24 to 0.5 of the excess stood round sites no strike had made.
//!
//! The witness is the specification's open choice (item 6): the other members
//! of the group replace the two adjacent planes. They see the same scene at the
//! same focus about a second apart, each through a photosite one step away
//! (pixel shift), so a real point of light is in all of them: through the same
//! colour for the other green, and within one or two photosites for the rest,
//! where the optics' blur at f/8 already puts several tenths of the peak. A
//! hit is in one member only. A site that is hot in every frame is in the
//! witnesses too (the window holds the same photosite), so it is left for a
//! noisy-site map (part 2), not taken here.
//!
//! **The repair.** The sample becomes the median of its eight same-colour
//! neighbours (the mean of the middle two, rounded up). Then a second look:
//! every photosite of each repaired site's 5 x 5 square is tested again on the
//! repaired data, by tests 1 to 3 without the floor and with the wider
//! `witness` (a confirmed hit makes its neighbours suspect): a particle leaves a smaller charge in the photosites
//! beside the one it hit (MEASURED on s650: 1 108, 204 and about 100 DN in one
//! frame), and the camera's filled blue rows carry a share of a neighbour (P6).
//!
//! Nothing here allocates per site except the hit list. The scan rejects a
//! site on two loads and a compare unless it stands above its left and right
//! same-colour neighbours by the model's floor ([`floor_dn`]).

use crate::CfaPlane;
use crate::noise::NoiseModel;
use rayon::prelude::*;

/// The test's constants. [`Params::default`] is the specification's.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Params {
    /// Sigmas of the injected model the sample must stand above the largest
    /// of its same-colour neighbours.
    pub k: f32,
    /// In the second look, beside a confirmed hit: a witness member holding
    /// at least this fraction of the excess sees the light, no hit.
    pub witness: f32,
    /// The same fraction in the first look, where the site stands alone.
    pub witness_alone: f32,
    /// Half-size of the witness window, in photosites.
    pub radius: isize,
    /// The smallest excess repaired, in electrons (times each plane's gain
    /// in DN). A hit that shows is hundreds of electrons and more; the
    /// swinging sites' tail, which the injected model does not describe, is
    /// tens. Electrons, not DN: both are charge, so the one floor holds at
    /// every ISO and exposure.
    pub floor_e: f32,
    /// In the first look the light round a hit, in its own colour and over
    /// all three, is under this fraction of its excess: on a lit surface a
    /// glint can pass every other test.
    pub dim: f32,
}

impl Default for Params {
    fn default() -> Self {
        Self {
            k: 8.0,
            witness: 0.25,
            witness_alone: 0.1,
            radius: 2,
            floor_e: 320.0,
            dim: 0.1,
        }
    }
}

/// One member's samples: the decoder's whole buffer and its active area.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Layout {
    pub stride: usize,
    pub buffer_height: usize,
    /// Active area `[x, y, width, height]` in buffer coordinates. The colour
    /// filter is RGGB from the active area's origin.
    pub active: [usize; 4],
    pub black: f32,
    /// Raw white level. A sample within [`CLIP_FRACTION`] of it is clipped.
    pub white: f32,
}

/// Fraction of the black-to-white range above which a sample counts as
/// clipped (as the pixel-shift witness counts it). Near a clipped sample the
/// test stands aside: a blown light's unclipped colour swings from shot to
/// shot, and a window of one colour cannot judge it.
pub const CLIP_FRACTION: f32 = 0.95;

impl Layout {
    fn clip(&self) -> u16 {
        (self.black + CLIP_FRACTION * (self.white - self.black)).clamp(0.0, f32::from(u16::MAX))
            as u16
    }
}

/// One repaired photosite.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Hit {
    /// Index of the member in the group (0 is the frame the stack folds).
    pub member: usize,
    /// Active-area coordinates.
    pub x: usize,
    pub y: usize,
    /// The sample as decoded and as repaired.
    pub value: u16,
    pub repaired: u16,
    /// Above the largest same-colour neighbour, DN.
    pub excess: f32,
    /// Found by the second look around an earlier repair.
    pub second: bool,
}

/// Upper edges of the excess bins of [`Tally::by_excess`], DN; the last bin
/// is open.
pub const EXCESS_BINS: [f32; 4] = [32.0, 128.0, 512.0, 2048.0];

/// What one group's test did.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct Tally {
    /// Photosites tested (every member's active area less a two-site border).
    pub tested: u64,
    /// Sites past the spatial test (1.).
    pub candidates: u64,
    /// Of those, seen by a witness (not hits).
    pub witnessed: u64,
    /// Of those, with a witness window outside a member's active area (left
    /// alone).
    pub unwitnessable: u64,
    /// Of those, with a clipped sample of any colour in its own 5 x 5
    /// neighbourhood or in a witness window (left alone).
    pub near_clipping: u64,
    /// Of those, on a background too bright for the excess (left alone).
    pub on_light: u64,
    /// Hits repaired, per member.
    pub hits: Vec<u64>,
    /// Hits repaired, by excess: `< 32`, `< 128`, `< 512`, `< 2048`, more (DN).
    pub by_excess: [u64; 5],
    /// Of the hits, found by the second look.
    pub second: u64,
}

impl Tally {
    pub fn total(&self) -> u64 {
        self.hits.iter().sum()
    }

    pub fn absorb(&mut self, o: &Tally) {
        self.tested += o.tested;
        self.candidates += o.candidates;
        self.witnessed += o.witnessed;
        self.unwitnessable += o.unwitnessable;
        self.near_clipping += o.near_clipping;
        self.on_light += o.on_light;
        if self.hits.len() < o.hits.len() {
            self.hits.resize(o.hits.len(), 0);
        }
        for (a, b) in self.hits.iter_mut().zip(&o.hits) {
            *a += b;
        }
        for (a, b) in self.by_excess.iter_mut().zip(&o.by_excess) {
            *a += b;
        }
        self.second += o.second;
    }
}

/// The result of [`reject`]: every repair, and the counts.
#[derive(Clone, Debug, Default)]
pub struct Outcome {
    pub hits: Vec<Hit>,
    pub tally: Tally,
}

/// The smallest threshold the test can apply anywhere, DN, a little under:
/// the larger of `k` times the model's lowest sigma at black (a filled
/// site's when the model carries the map) and the floor in electrons at the
/// lowest gain. Every hit stands at least this far above its left and right
/// same-colour neighbours.
pub fn floor_dn(noise: &NoiseModel, params: &Params) -> f32 {
    let mut s = CfaPlane::ALL
        .iter()
        .map(|&p| noise.sigma(p, 0.0))
        .fold(f32::INFINITY, f32::min);
    if let Some(f) = noise.filled_sites() {
        s = s.min(noise.sigma(f.plane(), 0.0) * f.read_variance_factor().sqrt());
    }
    ((params.k * s).max(floor_e_dn(noise, params)) * 0.999).max(0.0)
}

/// The floor in electrons in DN at the lowest gain of the model's planes.
pub fn floor_e_dn(noise: &NoiseModel, params: &Params) -> f32 {
    let gain = CfaPlane::ALL
        .iter()
        .map(|&p| noise.plane(p).gain_dn_per_e)
        .fold(f32::INFINITY, f32::min);
    params.floor_e * gain
}

#[inline]
fn colour(x: isize, y: isize) -> u8 {
    match (x.rem_euclid(2), y.rem_euclid(2)) {
        (0, 0) => 0,
        (1, 1) => 2,
        _ => 1,
    }
}

const NEIGHBOURS: [(isize, isize); 8] = [
    (-2, -2),
    (0, -2),
    (2, -2),
    (-2, 0),
    (2, 0),
    (-2, 2),
    (0, 2),
    (2, 2),
];

/// The second look's sites around a repair: its 5 x 5 square, every colour.
/// A particle leaves charge in the photosites beside the one it hit, and
/// the camera's filled rows carry a share of a neighbour; both sit here.
const AROUND: [(isize, isize); 24] = {
    let mut out = [(0, 0); 24];
    let mut i = 0;
    let mut dy = -2;
    while dy <= 2 {
        let mut dx = -2;
        while dx <= 2 {
            if dx != 0 || dy != 0 {
                out[i] = (dx, dy);
                i += 1;
            }
            dx += 1;
        }
        dy += 1;
    }
    out
};

struct Group<'a> {
    data: Vec<&'a [u16]>,
    layouts: &'a [Layout],
    offsets: &'a [(isize, isize)],
    gains: &'a [f64],
    noise: &'a NoiseModel,
    params: Params,
    /// By raw sample value: a lower bound of the spatial test's threshold for
    /// a site whose largest neighbour holds at least that value
    /// ([`thresholds`]).
    at_level: &'a [u16],
}

/// For every raw value `v`, a whole number of DN no greater than `k` times
/// the model's sigma at any plane and any site (a filled one too) at level
/// `v - black` for the largest black of the group. The sigma rises with the
/// level, so a site standing no more than this above its left and right
/// same-colour neighbours cannot pass the spatial test.
fn thresholds(noise: &NoiseModel, params: &Params, black: f32) -> Vec<u16> {
    let (k, floor) = (params.k, floor_e_dn(noise, params));
    let factor = noise.filled_sites().map_or(1.0, |f| {
        1f32.min(f.variance_factor()).min(f.read_variance_factor())
    });
    (0..=u16::MAX)
        .map(|v| {
            let s = (f32::from(v) - black).max(0.0);
            let var = CfaPlane::ALL
                .iter()
                .map(|&p| noise.variance(p, s))
                .fold(f32::INFINITY, f32::min);
            ((k * (factor * var).sqrt()).max(floor) * 0.999)
                .floor()
                .clamp(0.0, f32::from(u16::MAX)) as u16
        })
        .collect()
}

/// What the witnesses say about a candidate.
enum Verdict {
    /// Every other member is quiet at its scene point: repaired.
    Hit,
    /// A member sees light there.
    Seen,
    /// A witness window leaves a member's active area.
    Unwitnessable,
    /// A clipped sample in its neighbourhood or a witness window.
    NearClipping,
    /// Unseen by the witnesses, but on a lit background: a glint can be too.
    OnLight,
}

/// A candidate of the spatial test: site, excess, background (median).
#[derive(Clone, Copy)]
struct Candidate {
    x: usize,
    y: usize,
    value: u16,
    excess: f32,
    median: u16,
}

impl Group<'_> {
    #[inline]
    fn sample(&self, m: usize, x: isize, y: isize) -> Option<u16> {
        let l = &self.layouts[m];
        if x < 0 || y < 0 || x as usize >= l.active[2] || y as usize >= l.active[3] {
            return None;
        }
        Some(self.data[m][(l.active[1] + y as usize) * l.stride + l.active[0] + x as usize])
    }

    /// The spatial test at one site of member `m` (inside the border).
    #[inline]
    fn spatial(&self, m: usize, x: usize, y: usize, floored: bool) -> Option<Candidate> {
        let l = &self.layouts[m];
        let row = |yy: usize| &self.data[m][(l.active[1] + yy) * l.stride + l.active[0]..];
        let v = row(y)[x];
        let mut nb = [0u16; 8];
        for (k, (dx, dy)) in NEIGHBOURS.iter().enumerate() {
            nb[k] = row((y as isize + dy) as usize)[(x as isize + dx) as usize];
        }
        let nmax = *nb.iter().max().unwrap();
        if v <= nmax {
            return None;
        }
        let excess = f32::from(v - nmax);
        let level = (f32::from(nmax) - l.black).max(0.0);
        let p = CfaPlane::rggb_at(x, y);
        let floor = if floored {
            self.params.floor_e * self.noise.plane(p).gain_dn_per_e
        } else {
            0.0
        };
        if excess <= (self.params.k * self.noise.sigma_at(p, x, y, level)).max(floor) {
            return None;
        }
        nb.sort_unstable();
        let median = (u32::from(nb[3]) + u32::from(nb[4])).div_ceil(2) as u16;
        Some(Candidate {
            x,
            y,
            value: v,
            excess,
            median,
        })
    }

    /// The median of the other 24 sites of a site's 5 x 5, every colour, over
    /// black (the upper of the middle two). A track of a few sites does not
    /// move it.
    fn around(&self, m: usize, x: isize, y: isize) -> f32 {
        let mut v = [u16::MAX; 24];
        for (o, (dx, dy)) in v.iter_mut().zip(AROUND) {
            // A site off the sensor counts as light: left alone.
            *o = self.sample(m, x + dx, y + dy).unwrap_or(u16::MAX);
        }
        v.sort_unstable();
        f32::from(v[12]) - self.layouts[m].black
    }

    /// The witness test (and the clipping guard) for one candidate.
    fn verdict(&self, m: usize, c: &Candidate, second: bool) -> Verdict {
        let (x, y) = (c.x as isize, c.y as isize);
        // Its own 5 x 5 neighbourhood, every colour: no clipped sample.
        let clip_m = self.layouts[m].clip();
        for wy in y - 2..=y + 2 {
            for wx in x - 2..=x + 2 {
                match self.sample(m, wx, wy) {
                    Some(v) if v >= clip_m && (wx, wy) != (x, y) => return Verdict::NearClipping,
                    _ => {}
                }
            }
        }
        let col = colour(x, y);
        let gm = self.gains[m] as f32;
        let back = (f32::from(c.median) - self.layouts[m].black) / gm;
        let share = if second {
            self.params.witness
        } else {
            self.params.witness_alone
        };
        let limit = share * c.excess / gm;
        let r = self.params.radius;
        // The scene point member `m`'s photosite (x, y) sees, in member 0's
        // frame: member `k` reads it at `s + offsets[k]`.
        let (sx, sy) = (x - self.offsets[m].0, y - self.offsets[m].1);
        let mut seen = false;
        for k in 0..self.data.len() {
            if k == m {
                continue;
            }
            let (cx, cy) = (sx + self.offsets[k].0, sy + self.offsets[k].1);
            let gk = self.gains[k] as f32;
            let black = self.layouts[k].black;
            let clip = self.layouts[k].clip();
            let mut most = f32::NEG_INFINITY;
            for wy in cy - r..=cy + r {
                for wx in cx - r..=cx + r {
                    let Some(v) = self.sample(k, wx, wy) else {
                        return Verdict::Unwitnessable;
                    };
                    if v >= clip {
                        return Verdict::NearClipping;
                    }
                    if colour(wx, wy) == col {
                        most = most.max((f32::from(v) - black) / gk);
                    }
                }
            }
            seen |= most - back >= limit;
        }
        if seen {
            Verdict::Seen
        } else if !second && (back * gm).max(self.around(m, x, y)) >= self.params.dim * c.excess {
            Verdict::OnLight
        } else {
            Verdict::Hit
        }
    }

    /// Member `m`'s candidates over rows `y0..y1` (inside the border).
    fn scan_rows(&self, m: usize, y0: usize, y1: usize, floor: u16, out: &mut Vec<Candidate>) {
        let l = &self.layouts[m];
        let w = l.active[2];
        for y in y0..y1 {
            let start = (l.active[1] + y) * l.stride + l.active[0];
            let row = &self.data[m][start..start + w];
            let mut x0 = 2;
            while x0 < w - 2 {
                let x1 = (x0 + 64).min(w - 2);
                // Two loads and a max per site, no branch: a block none of
                // whose sites stands above its sides by the floor is done.
                let mut most = 0u16;
                for x in x0..x1 {
                    let side = row[x - 2].max(row[x + 2]);
                    most = most.max(row[x].saturating_sub(side));
                }
                if most > floor {
                    for x in x0..x1 {
                        let side = row[x - 2].max(row[x + 2]);
                        // The threshold at the sides' level bounds the one at
                        // the largest neighbour's ([`Self::spatial`]) from below.
                        if row[x].saturating_sub(side) > self.at_level[usize::from(side)]
                            && let Some(c) = self.spatial(m, x, y, true)
                        {
                            out.push(c);
                        }
                    }
                }
                x0 = x1;
            }
        }
    }

    fn scan(&self, m: usize, floor: u16, parallel: bool) -> Vec<Candidate> {
        let h = self.layouts[m].active[3];
        if h < 5 || self.layouts[m].active[2] < 5 {
            return Vec::new();
        }
        const BAND: usize = 64;
        let bands: Vec<(usize, usize)> = (2..h - 2)
            .step_by(BAND)
            .map(|y| (y, (y + BAND).min(h - 2)))
            .collect();
        let one = |&(y0, y1): &(usize, usize)| {
            let mut v = Vec::new();
            self.scan_rows(m, y0, y1, floor, &mut v);
            v
        };
        if parallel {
            bands.par_iter().map(one).flatten().collect()
        } else {
            bands.iter().flat_map(one).collect()
        }
    }

    fn judge(&self, m: usize, cands: Vec<Candidate>, second: bool, out: &mut Outcome) {
        for c in cands {
            out.tally.candidates += 1;
            match self.verdict(m, &c, second) {
                Verdict::Unwitnessable => out.tally.unwitnessable += 1,
                Verdict::NearClipping => out.tally.near_clipping += 1,
                Verdict::Seen => out.tally.witnessed += 1,
                Verdict::OnLight => out.tally.on_light += 1,
                Verdict::Hit => {
                    out.tally.hits[m] += 1;
                    let bin = EXCESS_BINS
                        .iter()
                        .position(|e| c.excess < *e)
                        .unwrap_or(EXCESS_BINS.len());
                    out.tally.by_excess[bin] += 1;
                    if second {
                        out.tally.second += 1;
                    }
                    out.hits.push(Hit {
                        member: m,
                        x: c.x,
                        y: c.y,
                        value: c.value,
                        repaired: c.median,
                        excess: c.excess,
                        second,
                    });
                }
            }
        }
    }
}

fn write(data: &mut [&mut [u16]], layouts: &[Layout], hits: &[Hit]) {
    for h in hits {
        let l = &layouts[h.member];
        data[h.member][(l.active[1] + h.y) * l.stride + l.active[0] + h.x] = h.repaired;
    }
}

/// Find and repair the hits of one group, in place. `data[k]` is member
/// `k`'s decoded buffer with `layouts[k]`; member `k` sees member 0's scene
/// site `s` at active `s + offsets[k]`; `gains[k]` is its exposure over
/// member 0's. `parallel` scans rows on the shared pool, else on this thread.
/// A group of one member has no witness: nothing is tested.
pub fn reject(
    data: &mut [&mut [u16]],
    layouts: &[Layout],
    offsets: &[(isize, isize)],
    gains: &[f64],
    noise: &NoiseModel,
    params: Params,
    parallel: bool,
) -> Outcome {
    let n = data.len();
    assert!(
        layouts.len() == n && offsets.len() == n && gains.len() == n,
        "one layout, offset and gain per member"
    );
    for (d, l) in data.iter().zip(layouts) {
        assert!(
            l.active[0] + l.active[2] <= l.stride
                && l.active[1] + l.active[3] <= l.buffer_height
                && d.len() >= l.stride * l.buffer_height,
            "active area inside the buffer"
        );
    }
    let mut out = Outcome {
        hits: Vec::new(),
        tally: Tally {
            hits: vec![0; n],
            ..Tally::default()
        },
    };
    if n < 2 {
        return out;
    }
    let floor = floor_dn(noise, &params).floor().min(f32::from(u16::MAX)) as u16;
    let black = layouts
        .iter()
        .map(|l| l.black)
        .fold(f32::NEG_INFINITY, f32::max);
    let at_level = thresholds(noise, &params, black);
    // Pass 1, every site, on the data as decoded.
    {
        let g = Group {
            data: data.iter().map(|d| &**d).collect(),
            layouts,
            offsets,
            gains,
            noise,
            params,
            at_level: &at_level,
        };
        for (m, l) in layouts.iter().enumerate() {
            out.tally.tested +=
                (l.active[2].saturating_sub(4) * l.active[3].saturating_sub(4)) as u64;
            let cands = g.scan(m, floor, parallel);
            g.judge(m, cands, false, &mut out);
        }
    }
    let first = out.hits.len();
    if first == 0 {
        return out;
    }
    write(data, layouts, &out.hits);
    // Pass 2: the neighbours of each repair, on the repaired data.
    let g = Group {
        data: data.iter().map(|d| &**d).collect(),
        layouts,
        offsets,
        gains,
        noise,
        params,
        at_level: &at_level,
    };
    let mut seen = std::collections::HashSet::new();
    let mut again: Vec<Vec<Candidate>> = vec![Vec::new(); n];
    for h in &out.hits[..first] {
        let l = &layouts[h.member];
        for (dx, dy) in AROUND {
            let (x, y) = (h.x as isize + dx, h.y as isize + dy);
            if x < 2 || y < 2 || x as usize + 2 >= l.active[2] || y as usize + 2 >= l.active[3] {
                continue;
            }
            if !seen.insert((h.member, x, y)) {
                continue;
            }
            if let Some(c) = g.spatial(h.member, x as usize, y as usize, false) {
                again[h.member].push(c);
            }
        }
    }
    let mut more = Outcome {
        hits: Vec::new(),
        tally: Tally {
            hits: vec![0; n],
            ..Tally::default()
        },
    };
    for (m, cands) in again.into_iter().enumerate() {
        g.judge(m, cands, true, &mut more);
    }
    drop(g);
    write(data, layouts, &more.hits);
    out.tally.absorb(&more.tally);
    out.hits.extend(more.hits);
    out
}

#[cfg(test)]
#[path = "site-hits-tests.rs"]
mod tests;
