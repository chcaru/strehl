//! The light during a capture: steps between planes, read on member 1 of
//! each group (lane qf-lightwarn, after qf-lampsteps and its review).
//!
//! A failing lamp stepped the light by 9 to 10 % between planes on two of the
//! owner's captures and by a fifth in two rig sessions. The engine divides out
//! a step between the members of one four-shot group, but nothing reported a
//! step between planes. This module measures it, for a warning only: it
//! changes no pixel.
//!
//! # The measure
//!
//! A frame's [`Signature`] is, on a grid of [`BLOCK`] x [`BLOCK`] photosite
//! blocks inside the decoded active area (less a [`MARGIN`]), each CFA site's
//! sum over black, and whether any photosite of the block is at or over
//! [`NEAR_CLIP`] of the range (there the sensor is not linear). The [`step`]
//! between two frames is the median, over blocks and sites that qualify in
//! both (no near-clip photosite, a mean of at least [`MIN_MEAN_DN`] over
//! black), of the log ratio of the block sums; per site, the same median over
//! that site's blocks. Defocus spreads light but keeps a large block's sum
//! nearly unchanged, so a focus change moves single blocks up and down; a
//! change of the light moves all of them together, and the median follows it.
//!
//! The estimator is qf-lampsteps' `analyse.py` as its review restated it
//! (`scripts/deadband.py`): member 1 only, consecutive planes, the median of
//! per-block log ratios. It is fooled by flux moving across block edges with
//! focus and breathing (the median, and the closure check of [`Reading`]), a
//! change of the light confined to near-clip blocks (dropped), and a dark
//! ground (blocks under the minimum give no reading).
//!
//! # The reading
//!
//! [`Reading::of`] takes the steps between planes (links of 1, 2, 4, 8 and 16
//! planes) and the gains the four-shot gate measured inside each group, and
//! finds the steps between neighbouring planes, of the light and of its
//! colour, the largest change over [`WINDOW`] planes (from links of one plane,
//! confirmed by links of four: the closure check), and the largest step
//! between the shots of one plane. It warns when one passes its threshold
//! ([`STEP_WARN`], [`COLOUR_WARN`], [`WINDOW_WARN`], [`INSIDE_WARN`]); the
//! thresholds and their data are in
//! `experiments/quality-fixes-2026-12-18/qf-lightwarn.md`. A change is always
//! a share of the light before it: a fall of 10 % is 10 %.
//!
//! What it cannot say is that the light was steady. A slow change over many
//! planes cannot be told from the lens and the scene, which move a frame's
//! light by tens of percent over a stack (a review measured 10 to 39 % by three
//! routes on one capture); planes at another exposure, or beyond a gap that no
//! link crosses, are not compared at all. So a quiet reading says what was
//! compared, and no more.
use rayon::prelude::*;

/// Block side, photosites (an even number: every block holds all four sites).
pub const BLOCK: usize = 128;
/// Photosites left out at each edge of the active area.
pub const MARGIN: usize = 64;
/// A block and site qualify with at least this mean over black (DN) in both
/// frames compared.
pub const MIN_MEAN_DN: f32 = 300.0;
/// A photosite at or over this share of the range over black marks its block
/// as near the clip.
pub const NEAR_CLIP: f32 = 0.95;
/// Fewest qualifying (block, site) pairs for a step.
pub const MIN_PAIRS: usize = 8;
/// The link lengths, planes, a capture records.
pub const LINKS: [u64; 5] = [1, 2, 4, 8, 16];
/// The window, planes, over which a change made of many small steps is read.
pub const WINDOW: u64 = 16;
/// Warn at a step between neighbouring planes of this share or more.
pub const STEP_WARN: f64 = 0.04;
/// Warn at a change over [`WINDOW`] planes of this share or more (read from
/// links of one plane and of four, the smaller).
pub const WINDOW_WARN: f64 = 0.06;
/// For every whole [`WINDOW_LENS`] the lens moved over a window (focus units of
/// the camera), its line is raised by [`WINDOW_LENS_SHARE`]: the lens's own
/// change of the light. The review measured 1.0 % of it at 240 units, 1.3 % at
/// 356 and 2.7 % at 678.
pub const WINDOW_LENS: f64 = 300.0;
/// See [`WINDOW_LENS`].
pub const WINDOW_LENS_SHARE: f64 = 0.012;
/// Warn at red or blue stepping this share or more against green between
/// neighbouring planes. The joint step cannot show it: two of the four sites
/// are green, and the median stays with them.
pub const COLOUR_WARN: f64 = 0.03;
/// Warn at a member of a four-shot group this share or more from member 1's
/// light (the gate's gains).
pub const INSIDE_WARN: f64 = 0.06;
/// A step's colour is named when one colour's step differs from the joint
/// step by this share or more.
pub const COLOUR_NAMED: f64 = 0.02;

/// One frame's light, block by block (see the module notes).
#[derive(Clone, Debug, PartialEq)]
pub struct Signature {
    pub cols: usize,
    pub rows: usize,
    /// Per block, row-major, per CFA site `2 * (y % 2) + x % 2` of the active
    /// area: the sum over black of the block's photosites of that site.
    pub sums: Vec<[f32; 4]>,
    /// Per block: a photosite at or over [`NEAR_CLIP`] of the range.
    pub near_clip: Vec<bool>,
    /// Samples of one site in one block.
    pub samples: u32,
}

impl Signature {
    /// The signature of a mosaiced frame: `data` with row `stride`, the active
    /// area at (`x`, `y`) of `width` x `height`, and its black and usable
    /// white levels. Statistics over the active area only, never padding.
    #[allow(clippy::too_many_arguments)]
    pub fn of(
        data: &[u16],
        stride: usize,
        x: usize,
        y: usize,
        width: usize,
        height: usize,
        black: f32,
        white: f32,
    ) -> Self {
        let cols = width.saturating_sub(2 * MARGIN) / BLOCK;
        let rows = height.saturating_sub(2 * MARGIN) / BLOCK;
        let near = black + NEAR_CLIP * (white - black);
        // The smallest code at or over `near`.
        let near_code = near.ceil().clamp(0.0, 65536.0) as u32;
        let samples = (BLOCK * BLOCK / 4) as u32;
        let per_row: Vec<(Vec<[f32; 4]>, Vec<bool>)> = (0..rows)
            .into_par_iter()
            .map(|by| {
                let mut acc = vec![[0u64; 4]; cols];
                let mut clip = vec![false; cols];
                for dy in 0..BLOCK {
                    let ry = MARGIN + by * BLOCK + dy;
                    let start = (y + ry) * stride + x + MARGIN;
                    let row = &data[start..start + cols * BLOCK];
                    let parity = 2 * (ry % 2);
                    for (bx, chunk) in row.as_chunks::<BLOCK>().0.iter().enumerate() {
                        let a = &mut acc[bx];
                        let mut even = 0u64;
                        let mut odd = 0u64;
                        let mut top = 0u16;
                        for pair in chunk.as_chunks::<2>().0 {
                            even += u64::from(pair[0]);
                            odd += u64::from(pair[1]);
                            top = top.max(pair[0]).max(pair[1]);
                        }
                        // MARGIN and BLOCK are even, so a block row starts on
                        // an even column of the active area.
                        a[parity] += even;
                        a[parity + 1] += odd;
                        if u32::from(top) >= near_code {
                            clip[bx] = true;
                        }
                    }
                }
                let base = f64::from(black) * f64::from(samples);
                let sums = acc
                    .iter()
                    .map(|a| a.map(|s| (s as f64 - base) as f32))
                    .collect();
                (sums, clip)
            })
            .collect();
        let mut sums = Vec::with_capacity(rows * cols);
        let mut near_clip = Vec::with_capacity(rows * cols);
        for (s, c) in per_row {
            sums.extend(s);
            near_clip.extend(c);
        }
        Self {
            cols,
            rows,
            sums,
            near_clip,
            samples,
        }
    }
}

/// The light of one frame against another's: log ratios, `ln(b / a)`.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Step {
    /// The median over every qualifying block and site.
    pub joint: f64,
    /// Per CFA site (`2 * (y % 2) + x % 2`), `None` with too few blocks.
    pub sites: [Option<f64>; 4],
    /// Qualifying (block, site) pairs.
    pub pairs: usize,
}

fn median(v: &mut [f64]) -> f64 {
    v.sort_by(f64::total_cmp);
    let n = v.len();
    if n % 2 == 1 {
        v[n / 2]
    } else {
        0.5 * (v[n / 2 - 1] + v[n / 2])
    }
}

/// The step from frame `a` to frame `b`; `None` when the grids differ or
/// fewer than [`MIN_PAIRS`] blocks and sites qualify.
pub fn step(a: &Signature, b: &Signature) -> Option<Step> {
    if a.cols != b.cols || a.rows != b.rows || a.samples != b.samples {
        return None;
    }
    let min = f64::from(MIN_MEAN_DN) * f64::from(a.samples);
    let mut all = Vec::new();
    let mut per: [Vec<f64>; 4] = Default::default();
    for i in 0..a.sums.len() {
        if a.near_clip[i] || b.near_clip[i] {
            continue;
        }
        for (s, site) in per.iter_mut().enumerate() {
            let (x, y) = (f64::from(a.sums[i][s]), f64::from(b.sums[i][s]));
            if x >= min && y >= min {
                let r = (y / x).ln();
                all.push(r);
                site.push(r);
            }
        }
    }
    if all.len() < MIN_PAIRS {
        return None;
    }
    let pairs = all.len();
    let sites = per.map(|mut v| (v.len() >= MIN_PAIRS).then(|| median(&mut v)));
    Some(Step {
        joint: median(&mut all),
        sites,
        pairs,
    })
}

/// A step between two planes (`from` < `to` by plane number), as a capture
/// recorded it: `ln(light at to / light at from)`.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Link {
    pub from: u64,
    pub to: u64,
    pub step: Step,
}

impl Step {
    /// How far red and blue moved against green, as shares; 0 for a colour
    /// that was not read.
    fn colours(&self) -> [(&'static str, f64); 2] {
        let green = match (self.sites[1], self.sites[2]) {
            (Some(a), Some(b)) => Some(0.5 * (a + b)),
            (g, None) | (None, g) => g,
        };
        let against = |s: Option<f64>| s.zip(green).map_or(0.0, |(s, g)| (s - g).exp_m1());
        [
            ("red", against(self.sites[0])),
            ("blue", against(self.sites[3])),
        ]
    }
    /// The larger of the two, 0 when a colour was not read.
    pub fn colour(&self) -> f64 {
        self.colours().iter().map(|c| c.1.abs()).fold(0.0, f64::max)
    }
}

/// A step between neighbouring planes.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct StepAt {
    pub from: u64,
    pub to: u64,
    pub step: Step,
}

/// A change of the light between two planes, as a log ratio, and the share at
/// which it warns ([`WINDOW_WARN`] and the lens's part, [`WINDOW_LENS`]).
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Change {
    pub from: u64,
    pub to: u64,
    pub log: f64,
    pub line: f64,
}

impl Change {
    fn warns(&self) -> bool {
        self.log.exp_m1().abs() >= self.line
    }
    /// A change over its line before one that is not, then the larger.
    fn over(&self, other: Option<Self>) -> bool {
        other.is_none_or(|o| (self.warns(), percent(self.log)) > (o.warns(), percent(o.log)))
    }
}

/// What a capture's light did (see the module notes).
#[derive(Clone, Debug, Default, PartialEq)]
pub struct Reading {
    /// Planes whose member 1 was read.
    pub planes: usize,
    /// Neighbouring planes compared (links of one plane).
    pub neighbours: usize,
    /// Runs of planes not compared with each other (another exposure, or a
    /// gap no link crosses); 1 when all were.
    pub parts: usize,
    pub largest_step: Option<StepAt>,
    /// Every step of [`STEP_WARN`] or more, by plane.
    pub steps: Vec<StepAt>,
    /// Every other step in which red or blue moved by [`COLOUR_WARN`] or more
    /// against green, by plane.
    pub colour_steps: Vec<StepAt>,
    /// The largest change over at most [`WINDOW`] planes, read from links of
    /// one plane and of four (the smaller of the two, same sign), or across a
    /// gap by the link that bridges it. One over its line comes first.
    pub window: Option<Change>,
    /// The same, over windows that hold no step of [`STEP_WARN`] or more: a
    /// drift made of small steps, read apart from a warning step that a
    /// larger window would also hold.
    pub drift: Option<Change>,
    /// The largest share by which a member of a four-shot group differed from
    /// member 1's light, and its plane.
    pub inside: Option<(u64, f64)>,
}

/// `100 |e^x - 1|`: a change as a share of the light before it.
pub fn percent(log: f64) -> f64 {
    100.0 * log.exp_m1().abs()
}

fn fell_or_rose(log: f64) -> String {
    let verb = if log < 0.0 { "fell" } else { "rose" };
    format!("{verb} {:.0} %", percent(log))
}

/// One change to tell: where, and what the light did there.
struct Event {
    from: u64,
    to: u64,
    place: String,
    what: String,
    colour: bool,
}

/// `advice` after a change between planes; a change inside one plane alone
/// needs none.
fn after(events: &[Event], advice: &str) -> String {
    if events.is_empty() {
        String::new()
    } else {
        format!(" {advice}")
    }
}

const COLOURS: [&str; 4] = ["red", "green", "green", "blue"];

impl Reading {
    /// The reading of a capture from its links (any order; a link between
    /// planes `from` < `to`) and the gate's gains inside each four-shot group
    /// (`(plane, gains of the members against member 1)`), and the lens's
    /// position at each plane where it is known (see [`WINDOW_LENS`]).
    pub fn of(
        links: &[Link],
        inside: &[(u64, Vec<f64>)],
        lens: &std::collections::BTreeMap<u64, f64>,
    ) -> Self {
        use std::collections::{BTreeMap, BTreeSet};
        let mut by: BTreeMap<(u64, u64), Step> = BTreeMap::new();
        let mut planes: BTreeSet<u64> = BTreeSet::new();
        for l in links.iter().filter(|l| l.from < l.to) {
            by.insert((l.from, l.to), l.step);
            planes.insert(l.from);
            planes.insert(l.to);
        }
        let mut r = Self {
            planes: planes.len(),
            ..Self::default()
        };
        // Steps between neighbouring planes.
        for (&(a, b), s) in by.range(..).filter(|((a, b), _)| b - a == 1) {
            r.neighbours += 1;
            let at = StepAt {
                from: a,
                to: b,
                step: *s,
            };
            if r.largest_step
                .is_none_or(|m| percent(s.joint) > percent(m.step.joint))
            {
                r.largest_step = Some(at);
            }
            if s.joint.exp_m1().abs() >= STEP_WARN {
                r.steps.push(at);
            } else if s.colour() >= COLOUR_WARN {
                r.colour_steps.push(at);
            }
        }
        // The level of each plane from links of one plane, a gap bridged by
        // the shortest longer link; a plane no link reaches starts a new
        // segment (its level is not comparable with the one before).
        let mut level: BTreeMap<u64, (usize, f64)> = BTreeMap::new();
        let mut segment = 0;
        for &p in &planes {
            let found = LINKS.iter().find_map(|&d| {
                let q = p.checked_sub(d)?;
                let (seg, l) = level.get(&q)?;
                Some((*seg, l + by.get(&(q, p))?.joint))
            });
            let entry = found.unwrap_or_else(|| {
                if !level.is_empty() {
                    segment += 1;
                }
                (segment, 0.0)
            });
            level.insert(p, entry);
        }
        r.parts = if level.is_empty() { 0 } else { segment + 1 };
        // The level from links of four: per offset class, chained.
        let mut level4: BTreeMap<u64, f64> = BTreeMap::new();
        for &p in &planes {
            let l = p
                .checked_sub(4)
                .and_then(|q| Some(level4.get(&q)? + by.get(&(q, p))?.joint))
                .unwrap_or(0.0);
            level4.insert(p, l);
        }
        let chained4 = |a: u64, b: u64| -> Option<f64> {
            // Every link of four between a and b present.
            let mut q = a;
            let mut sum = 0.0;
            while q < b {
                sum += by.get(&(q, q + 4))?.joint;
                q += 4;
            }
            (q == b).then_some(sum)
        };
        for (&a, &(sa, la)) in &level {
            let next = level.range(a + 1..).next().map(|(&b, _)| b);
            for (&b, &(sb, lb)) in level.range(a + 1..=a + WINDOW) {
                if sa != sb {
                    continue;
                }
                let one = lb - la;
                // Across a gap the bridging link is all there is: no plane
                // between to chain, so none to confirm it.
                let log = if b - a > 1 && next == Some(b) {
                    one
                } else if (b - a) % 4 == 0
                    && let Some(four) = chained4(a, b)
                    && one.signum() == four.signum()
                {
                    if one.abs() < four.abs() { one } else { four }
                } else {
                    continue;
                };
                let moved = lens
                    .get(&a)
                    .zip(lens.get(&b))
                    .map_or(0.0, |(x, y)| (y - x).abs());
                let change = Change {
                    from: a,
                    to: b,
                    log,
                    line: WINDOW_WARN + WINDOW_LENS_SHARE * (moved / WINDOW_LENS).floor(),
                };
                if change.over(r.window) {
                    r.window = Some(change);
                }
                let holds_step = (a..b).any(|q| {
                    by.get(&(q, q + 1))
                        .is_some_and(|s| s.joint.exp_m1().abs() >= STEP_WARN)
                });
                if !holds_step && change.over(r.drift) {
                    r.drift = Some(change);
                }
            }
        }
        for (plane, gains) in inside {
            let worst = gains
                .iter()
                .filter(|g| g.is_finite() && **g > 0.0)
                .map(|g| (g - 1.0).abs())
                .fold(0.0, f64::max);
            if worst > 0.0 && r.inside.is_none_or(|(_, w)| worst > w) {
                r.inside = Some((*plane, worst));
            }
        }
        r
    }

    /// A step between neighbouring planes passes [`STEP_WARN`].
    pub fn step_warns(&self) -> bool {
        !self.steps.is_empty()
    }

    /// The change over [`WINDOW`] planes passes its line.
    pub fn window_warns(&self) -> bool {
        self.window.is_some_and(|w| w.warns())
    }

    /// A member of a group passes [`INSIDE_WARN`].
    pub fn inside_warns(&self) -> bool {
        self.inside.is_some_and(|(_, w)| w >= INSIDE_WARN)
    }

    pub fn warns(&self) -> bool {
        self.step_warns()
            || !self.colour_steps.is_empty()
            || self.window_warns()
            || self.inside_warns()
    }

    /// The colour whose step differs most from the joint step, when by
    /// [`COLOUR_NAMED`] or more: its name and its step, percent.
    fn colour(step: &Step) -> Option<(&'static str, f64)> {
        let (site, s) = step
            .sites
            .iter()
            .enumerate()
            .filter_map(|(i, s)| Some((i, (*s)?)))
            .max_by(|a, b| {
                (a.1 - step.joint)
                    .abs()
                    .total_cmp(&(b.1 - step.joint).abs())
            })?;
        ((s.exp_m1() - step.joint.exp_m1()).abs() >= COLOUR_NAMED)
            .then(|| (COLOURS[site], percent(s)))
    }

    /// The changes between planes, by the plane they reached.
    fn events(&self) -> Vec<Event> {
        let at = |s: &StepAt, what: String, colour: bool| Event {
            from: s.from,
            to: s.to,
            place: format!("between planes {} and {}", s.from, s.to),
            what,
            colour,
        };
        let mut out: Vec<Event> = self
            .steps
            .iter()
            .map(|s| at(s, fell_or_rose(s.step.joint), false))
            .chain(
                self.colour_steps
                    .iter()
                    .map(|s| at(s, colour_words(&s.step), true)),
            )
            .collect();
        if let Some(w) = self.window_beyond_step() {
            out.push(Event {
                from: w.from,
                to: w.to,
                place: format!("over planes {} to {}", w.from, w.to),
                what: fell_or_rose(w.log),
                colour: false,
            });
        }
        out.sort_by_key(|e| (e.to, e.from));
        out
    }

    /// The change over a window to name beside the steps: the largest window
    /// change when no step warns, else the drift (a window holding no
    /// warning step), when it passes its line.
    fn window_beyond_step(&self) -> Option<Change> {
        let w = if self.step_warns() {
            self.drift?
        } else {
            self.window?
        };
        w.warns().then_some(w)
    }

    /// The sentence for the Checks, when the light changed; `None` when no
    /// change passed its line. It starts with [`CHANGED`].
    pub fn words(&self) -> Option<String> {
        let mut parts = Vec::new();
        if let Some(s) = self.largest_step.filter(|_| self.step_warns()) {
            let mut more = Vec::new();
            if let Some((c, p)) = Self::colour(&s.step) {
                more.push(format!("{c} {p:.0} %"));
            }
            more.extend(count_words(&self.steps, &s, "steps"));
            parts.push(format!(
                "{} between planes {} and {}{}",
                fell_or_rose(s.step.joint),
                s.from,
                s.to,
                if more.is_empty() {
                    String::new()
                } else {
                    format!(" ({})", more.join("; "))
                }
            ));
        }
        if let Some(w) = self.window_beyond_step() {
            parts.push(format!(
                "{} over planes {} to {}",
                fell_or_rose(w.log),
                w.from,
                w.to
            ));
        }
        if let Some(s) = self
            .colour_steps
            .iter()
            .max_by(|a, b| a.step.colour().total_cmp(&b.step.colour()))
        {
            let more = count_words(&self.colour_steps, s, "such changes")
                .map(|w| format!("; {w}"))
                .unwrap_or_default();
            parts.push(format!(
                "changed colour between planes {} and {} ({}{more})",
                s.from,
                s.to,
                colour_words(&s.step)
            ));
        }
        if let Some((plane, w)) = self.inside.filter(|_| self.inside_warns()) {
            parts.push(format!("{}, {CORRECTED}", inside_words(plane, w)));
        }
        let last = parts.pop()?;
        let list = if parts.is_empty() {
            last
        } else {
            format!("{}, and {last}", parts.join(", "))
        };
        let advice = after(
            &self.events(),
            "If the picture shows it, let the light settle and capture again.",
        );
        Some(format!("{CHANGED}{list}.{advice}"))
    }

    /// The line during a capture, when the light changed so far: the one
    /// change, or how many and the latest, and what to do; `None` while no
    /// change passed its line (nothing is shown then).
    pub fn live_words(&self) -> Option<String> {
        let events = self.events();
        let first = match events.as_slice() {
            [] => {
                let (plane, w) = self.inside.filter(|_| self.inside_warns())?;
                format!("{}, {CORRECTED}", inside_words(plane, w))
            }
            [e] if e.colour => format!("changed colour {} ({})", e.place, e.what),
            [e] => format!("{} {}", e.what, e.place),
            [.., e] => format!(
                "changed {} times, last {} ({})",
                events.len(),
                e.place,
                e.what
            ),
        };
        let advice = after(&events, "If it goes on, pause until the light settles.");
        Some(format!("The light {first}.{advice}"))
    }
}

/// How [`Reading::words`] starts: a reader tells a warning from the line of a
/// quiet reading by it.
pub const CHANGED: &str = "During this capture the light ";
/// Of a change between the shots of a plane: the gate divides a member's light
/// out, or refuses the group, and the plane is taken again or keeps one shot.
const CORRECTED: &str = "which the stack corrects";

fn inside_words(plane: u64, share: f64) -> String {
    format!(
        "changed {:.0} % between the shots of plane {plane}",
        100.0 * share
    )
}

/// "red down 15 %": each colour that moved against green by [`COLOUR_WARN`].
fn colour_words(step: &Step) -> String {
    step.colours()
        .iter()
        .filter(|(_, c)| c.abs() >= COLOUR_WARN)
        .map(|(name, c)| {
            let way = if *c < 0.0 { "down" } else { "up" };
            format!("{name} {way} {:.0} %", 100.0 * c.abs())
        })
        .collect::<Vec<_>>()
        .join(", ")
}

/// "the largest of 12 steps, the last between planes 121 and 122".
fn count_words(all: &[StepAt], largest: &StepAt, what: &str) -> Option<String> {
    let last = all.last().filter(|_| all.len() > 1)?;
    Some(if last.to == largest.to {
        format!("the largest of {} {what}, and the last", all.len())
    } else {
        format!(
            "the largest of {} {what}, the last between planes {} and {}",
            all.len(),
            last.from,
            last.to
        )
    })
}

#[cfg(test)]
#[path = "light-steps-tests.rs"]
mod tests;
