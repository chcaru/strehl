//! Relative evidence across planes: sums kept apart by evidence, weighed at the end.
//!
//! # Why
//!
//! At a coarse level of the fold a plane should lose weight where another plane
//! at the same place shows fine detail that it lacks (the rule of
//! `experiments/quality-fixes-2026-12-18/qf-hazerule.md`). With `e` a plane's
//! evidence at the finest level and `M` the greatest `e` of all planes there,
//! its weight is multiplied by `g = min(1, e / M / r0) ^ (k t)`, where the ramp
//! `t` goes from 0 to 1 as `M` rises over the noise floor. A fold sees one plane
//! after the other and knows `M` only after the last, so it cannot apply `g`.
//!
//! # What a place keeps
//!
//! `M` so far, and [`SLOTS`] sums of the plane's weight and of its weighted
//! coefficients. [`LIVE`] of them stand for nodes, fixed values of evidence
//! ([`NODES_PER_OCTAVE`] in each octave, equally far apart inside it), from the
//! node next above `M` downwards. The last one, the tail, holds everything
//! below. A plane goes to the two nodes round its evidence, in linear shares, so
//! the `g` applied in the end is a straight line between nodes and has no steps.
//! When `M` passes a node, the nodes that leave the window go into the tail. A
//! node is a fixed value, so the order of the planes changes nothing but
//! rounding, and two half-stacks can be joined.
//!
//! `g` is only taken at the nodes, at the end ([`Rule::gains`], [`weigh`]).
//! MEASURED on made arrays: at `k` 16 and `r0` 0.5 this acts as the exact rule
//! with an `r0` between 0.403 and 0.533.
//!
//! # Arithmetic
//!
//! f32 throughout: additions, multiplications, divisions, comparisons, bit
//! shifts and [`crate::portable_math`], which a device repeats bit for bit. The
//! reference is `qf-hazerule/scripts/slots.py` of that experiment; the vectors
//! in `evidence-slots-golden.txt` come from it.
//!
//! Its caller is `pyramid-relative-evidence.rs`.

use crate::portable_math;
use crate::pyramid::WEIGHT_LN_MIN;

/// Nodes in each octave of evidence: a power of two. The one place to change it.
pub const NODES_PER_OCTAVE: u32 = 2;
/// Slots that stand for a node: from the one above `M` down to two octaves under
/// the one at or below `M`.
pub const LIVE: usize = 2 * NODES_PER_OCTAVE as usize + 2;
/// All slots of a place: the live ones and the tail.
pub const SLOTS: usize = LIVE + 1;
/// The slot of everything below the live nodes.
pub const TAIL: usize = LIVE;
/// The `e / M` the tail is counted at. MEASURED on three crops: 1/4 gives back
/// only half of the lost texture, so this is not free to rise.
pub const TAIL_RATIO: f32 = 1.0 / 16.0;
/// Evidence under this counts as this. It lies in the tail wherever `M` is over
/// six times as much, and no ramp in use starts that low. `M` starts here.
pub const LEAST_EVIDENCE: f32 = 1.0 / 16.0;

/// The least scale [`weigh`] divides by, where every slot is empty.
pub const LEAST_SCALE: f32 = 1e-38;

/// A node's number is the top bits of its value: the exponent and as many bits
/// of the fraction as there are nodes in an octave.
const SHIFT: u32 = 23 - NODES_PER_OCTAVE.trailing_zeros();
const _: () = assert!(NODES_PER_OCTAVE.is_power_of_two());

/// The number of the node at or under `e` (`e` positive and finite).
#[inline]
pub fn node_under(e: f32) -> u32 {
    e.to_bits() >> SHIFT
}

/// The evidence node `n` stands for.
#[inline]
pub fn node_value(n: u32) -> f32 {
    f32::from_bits(n << SHIFT)
}

/// The highest live node while the greatest evidence is `greatest`: the one
/// above it.
#[inline]
pub fn top_node(greatest: f32) -> u32 {
    node_under(greatest) + 1
}

/// Whether node `n` lies below the live nodes under `top`.
#[inline]
fn in_tail(n: u32, top: u32) -> bool {
    n + LIVE as u32 <= top
}

/// The slot node `n` belongs to while `top` is the highest live node.
#[inline]
pub fn slot_of(n: u32, top: u32) -> usize {
    if in_tail(n, top) {
        TAIL
    } else {
        n as usize % LIVE
    }
}

/// The node a live slot stands for while `top` is the highest live node.
#[inline]
pub fn node_in(slot: usize, top: u32) -> u32 {
    debug_assert!(slot < LIVE);
    top - (top + LIVE as u32 - slot as u32) % LIVE as u32
}

/// The node under `e`, and the share of a plane that goes to the node above it.
/// The rest, `1 - share`, goes to the node under it.
#[inline]
pub fn split(e: f32) -> (u32, f32) {
    let n = node_under(e);
    let (under, over) = (node_value(n), node_value(n + 1));
    (n, (e - under) / (over - under))
}

/// Raise a place's greatest evidence to `to` and move the nodes that leave the
/// window into the tail. `sums` holds [`SLOTS`] slots of equal length, one after
/// the other: in each the sum of `w`, then the sums of the weighted
/// coefficients.
#[inline]
pub fn rise(greatest: &mut f32, sums: &mut [f32], to: f32) {
    debug_assert!(to >= *greatest);
    let (before, after) = (top_node(*greatest), top_node(to));
    *greatest = to;
    if before == after {
        return;
    }
    let each = sums.len() / SLOTS;
    let (live, tail) = sums.split_at_mut(TAIL * each);
    for (slot, held) in live.chunks_exact_mut(each).enumerate() {
        if in_tail(node_in(slot, before), after) {
            for (t, h) in tail.iter_mut().zip(held) {
                *t += *h;
                *h = 0.0;
            }
        }
    }
}

/// Put one plane into a place: its evidence `e` and its terms, the weight and
/// the weighted coefficients, as they also go into today's plain sums.
#[inline]
pub fn add(greatest: &mut f32, sums: &mut [f32], e: f32, terms: &[f32]) {
    debug_assert_eq!(sums.len(), SLOTS * terms.len());
    let e = e.max(LEAST_EVIDENCE);
    rise(greatest, sums, greatest.max(e));
    let top = top_node(*greatest);
    let (n, share) = split(e);
    for (n, share) in [(n, 1.0 - share), (n + 1, share)] {
        let at = slot_of(n, top) * terms.len();
        for (s, x) in sums[at..].iter_mut().zip(terms) {
            *s += x * share;
        }
    }
}

/// Add another half-stack's place to this one, both under the greater `M`. The
/// other place is only read: what would leave its window is added to its tail on
/// the way, in the order [`rise`] adds it, so the bits are those of raising it
/// first.
#[inline]
pub fn join(greatest: &mut f32, sums: &mut [f32], other: f32, others: &[f32]) {
    debug_assert_eq!(sums.len(), others.len());
    rise(greatest, sums, greatest.max(other));
    let (theirs, top) = (top_node(other), top_node(*greatest));
    let each = sums.len() / SLOTS;
    for term in 0..each {
        let mut tail = others[TAIL * each + term];
        for slot in 0..LIVE {
            let o = others[slot * each + term];
            if in_tail(node_in(slot, theirs), top) {
                tail += o;
            } else {
                sums[slot * each + term] += o;
            }
        }
        sums[TAIL * each + term] += tail;
    }
}

/// The rule's numbers.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Rule {
    /// A plane with at least this share of `M` keeps its weight.
    r0: f32,
    /// The power, where the ramp is full.
    k: f32,
    /// Where the ramp starts, in noise floors, and how wide it is.
    start: f32,
    width: f32,
}

impl Rule {
    /// `ramp` in noise floors: the rule is absent where `M` is at or under the
    /// first and full from the second on.
    pub fn new(r0: f64, k: f64, ramp: (f64, f64)) -> Self {
        assert!(r0 > 0.0 && k > 0.0 && ramp.0 > 0.0 && ramp.1 > ramp.0);
        Self {
            r0: r0 as f32,
            k: k as f32,
            start: ramp.0 as f32,
            width: (ramp.1 - ramp.0) as f32,
        }
    }

    /// `r0`, `k`, and the ramp's start and width in noise floors, for a device
    /// that computes [`Self::gains`] itself.
    pub fn numbers(&self) -> [f32; 4] {
        [self.r0, self.k, self.start, self.width]
    }

    /// The setting the review of `qf-haze` judged.
    pub fn reviewed() -> Self {
        Self::new(0.5, 16.0, (0.7, 1.4))
    }

    /// How far the rule has come in at a place, 0 to 1. `floor` is the noise
    /// floor in the evidence's own unit (the fold's gate, 2).
    #[inline]
    pub fn ramp(&self, greatest: f32, floor: f32) -> f32 {
        ((greatest / floor - self.start) / self.width).clamp(0.0, 1.0)
    }

    /// What each slot is multiplied by, or `None` where the ramp is 0: there the
    /// caller uses today's plain sums, and its result is today's to the bit.
    #[inline]
    pub fn gains(&self, greatest: f32, floor: f32) -> Option<[f32; SLOTS]> {
        let power = self.k * self.ramp(greatest, floor);
        if power.is_nan() || power <= 0.0 {
            return None;
        }
        let top = top_node(greatest);
        let mut gains = [self.gain(TAIL_RATIO, power); SLOTS];
        for (slot, gain) in gains.iter_mut().enumerate().take(LIVE) {
            *gain = self.gain(node_value(node_in(slot, top)) / greatest, power);
        }
        Some(gains)
    }

    /// The lower bound of the logarithm is the selection weight's. It is reached
    /// only over `k` 28 at `r0` 0.5, where the product with a sum could otherwise
    /// leave f32.
    #[inline]
    fn gain(&self, ratio: f32, power: f32) -> f32 {
        let ln = portable_math::ln((ratio / self.r0).min(1.0));
        portable_math::exp((power * ln).max(WEIGHT_LN_MIN))
    }
}

impl std::fmt::Display for Rule {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(
            f,
            "min(1, e / M / {})^{}, ramped in from {} to {} noise floors, {NODES_PER_OCTAVE} nodes an octave",
            self.r0,
            self.k,
            self.start,
            self.start + self.width
        )
    }
}

/// The contrast floor: a plane whose finest detail is faint beside its own light
/// gives no evidence.
///
/// Evidence counts in noise units, where the blurred disc of a glint at another
/// depth, smooth but bright, weighs as much as dark skin in focus. Its detail is
/// a few hundredths of its light and the skin's a few tenths, so the contrast
/// tells them apart where the evidence cannot. The record is
/// `experiments/quality-fixes-2026-12-18/qf-hazefloor.md`.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct ContrastFloor {
    /// At or under this contrast a plane gives no evidence.
    least: f32,
    /// At or over this one it gives all of it.
    full: f32,
}

/// Light under this many DN counts as this, so that black gives no contrast.
pub const LEAST_LIGHT: f32 = 1.0;

impl ContrastFloor {
    /// No evidence at or under a contrast of `least`, all of it from `full` on, a
    /// straight line between. Both are shares of the plane's own light.
    pub fn new(least: f64, full: f64) -> Self {
        assert!(least >= 0.0 && full > least && full.is_finite());
        Self {
            least: least as f32,
            full: full as f32,
        }
    }

    /// The setting the review of `qf-hazerule` tried in its replay.
    pub fn reviewed() -> Self {
        Self::new(0.04, 0.08)
    }

    /// The two numbers for a device that computes [`Self::evidence`] itself:
    /// the least contrast and the full one, which is over 0.
    pub fn numbers(&self) -> [f32; 2] {
        [self.least, self.full]
    }

    /// The evidence a plane is let in with at a place. `e` is its evidence at the
    /// finest level, brought down to this place; `unit` the energy one unit of it
    /// stands for, the noise's own; `light` the plane's light there, DN. Noise
    /// alone gives an evidence of 1, so that much is taken off before the energy
    /// is held against the light. Light of 0 or less gives no evidence: nothing
    /// can be a share of it.
    #[inline]
    pub fn evidence(&self, e: f32, unit: f32, light: f32) -> f32 {
        if light <= 0.0 || e <= 1.0 {
            return 0.0;
        }
        let light = light.max(LEAST_LIGHT);
        let (least, full) = (self.least * light, self.full * light);
        let detail = portable_math::sqrt_f32((e - 1.0) * unit);
        if detail <= least {
            0.0
        } else if detail >= full {
            e
        } else {
            e * ((detail - least) / (full - least))
        }
    }
}

impl std::fmt::Display for ContrastFloor {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(
            f,
            "no evidence under a contrast of {}, all of it over {}",
            self.least, self.full
        )
    }
}

/// The place's weighed sums into `out`: `sum g w`, then `sum g w L`.
///
/// Both are divided by the greatest slot's `w`, a scale of this place alone, so
/// that a small gain on small sums stays in range. **Only their quotient means
/// anything**: never add the results of two half-stacks, but [`join`] them and
/// weigh the joined slots.
#[inline]
pub fn weigh(sums: &[f32], gains: &[f32; SLOTS], out: &mut [f32]) {
    debug_assert_eq!(sums.len(), SLOTS * out.len());
    let scale = sums
        .chunks_exact(out.len())
        .fold(LEAST_SCALE, |a, slot| a.max(slot[0]));
    out.fill(0.0);
    for (slot, g) in sums.chunks_exact(out.len()).zip(gains) {
        for (o, s) in out.iter_mut().zip(slot) {
            *o += g * (s / scale);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    const GATE: f32 = 2.0;
    /// `sum w L` is kept over this, as in the fold.
    const SCALE: f32 = 65536.0;

    #[derive(Clone)]
    struct Place {
        greatest: f32,
        sums: Vec<f32>,
        plain: Vec<f32>,
    }

    impl Place {
        fn new(terms: usize) -> Self {
            Self {
                greatest: LEAST_EVIDENCE,
                sums: vec![0.0; SLOTS * terms],
                plain: vec![0.0; terms],
            }
        }

        fn add(&mut self, plane: &[f32]) {
            let (e, w) = (plane[0], plane[1]);
            let mut terms = vec![w];
            terms.extend(plane[2..].iter().map(|l| w * (l / SCALE)));
            for (p, x) in self.plain.iter_mut().zip(&terms) {
                *p += x;
            }
            add(&mut self.greatest, &mut self.sums, e, &terms);
        }

        fn join(&mut self, other: Self) {
            join(
                &mut self.greatest,
                &mut self.sums,
                other.greatest,
                &other.sums,
            );
            for (p, o) in self.plain.iter_mut().zip(&other.plain) {
                *p += o;
            }
        }

        fn of<'a>(planes: impl IntoIterator<Item = &'a Vec<f32>>, terms: usize) -> Self {
            let mut s = Self::new(terms);
            planes.into_iter().for_each(|p| s.add(p));
            s
        }

        fn halves<'a>(planes: impl IntoIterator<Item = &'a Vec<f32>>, terms: usize) -> Self {
            let mut s = [Self::new(terms), Self::new(terms)];
            for (i, p) in planes.into_iter().enumerate() {
                s[i % 2].add(p);
            }
            let [mut even, odd] = s;
            even.join(odd);
            even
        }

        /// The weighted mean of each band, as the fold would divide it.
        fn finish(&self, rule: &Rule) -> Vec<f32> {
            let mut v = self.plain.clone();
            if let Some(g) = rule.gains(self.greatest, GATE) {
                weigh(&self.sums, &g, &mut v);
            }
            v[1..]
                .iter()
                .map(|n| if v[0] > 0.0 { n / v[0] * SCALE } else { 0.0 })
                .collect()
        }
    }

    fn bits(v: &[f32]) -> Vec<u32> {
        v.iter().map(|x| x.to_bits()).collect()
    }

    fn ulps(a: f32, b: f32) -> u32 {
        a.to_bits().abs_diff(b.to_bits())
    }

    /// A small generator for made planes; the numbers need only be varied.
    struct Draw(u64);

    impl Draw {
        fn next(&mut self) -> f32 {
            self.0 ^= self.0 << 13;
            self.0 ^= self.0 >> 7;
            self.0 ^= self.0 << 17;
            (self.0 >> 40) as f32 / (1u64 << 24) as f32
        }
    }

    /// Planes round a sharp one, evidence up to `most`, bands of up to 1000 DN.
    fn made(draw: &mut Draw, n: usize, bands: usize, most: f32) -> Vec<Vec<f32>> {
        let (sharp, height) = (draw.next() * n as f32, most * draw.next().powi(3));
        (0..n)
            .map(|j| {
                let z = j as f32 - sharp;
                let e = height * (0.7 + 0.6 * draw.next()) / (1.0 + z * z / 4.0);
                let mut p = vec![e, (120.0 * draw.next() - 50.0).exp()];
                p.extend((0..bands).map(|_| 2000.0 * draw.next() - 1000.0));
                p
            })
            .collect()
    }

    struct Golden {
        planes: Vec<Vec<f32>>,
        /// By the line's words before the numbers.
        lines: Vec<(String, Vec<f32>)>,
    }

    impl Golden {
        fn all(&self, key: &str) -> Vec<f32> {
            let v: Vec<f32> = self
                .lines
                .iter()
                .filter(|l| l.0 == key)
                .flat_map(|l| l.1.clone())
                .collect();
            assert!(!v.is_empty(), "no line {key}");
            v
        }
    }

    fn golden() -> Vec<Golden> {
        let mut places: Vec<Golden> = Vec::new();
        for line in include_str!("evidence-slots-golden.txt").lines() {
            if line.starts_with('#') || line.starts_with("size") {
                continue;
            }
            if line.starts_with("place") {
                places.push(Golden {
                    planes: Vec::new(),
                    lines: Vec::new(),
                });
                continue;
            }
            let words: Vec<&str> = line.split_whitespace().collect();
            let is_hex = |w: &&str| w.len() == 8 && u32::from_str_radix(w, 16).is_ok();
            let first = words.len() - words.iter().rev().take_while(|w| is_hex(w)).count();
            let v = words[first..]
                .iter()
                .map(|w| f32::from_bits(u32::from_str_radix(w, 16).unwrap()))
                .collect();
            let place = places.last_mut().unwrap();
            match words[..first].join(" ").as_str() {
                "plane" => place.planes.push(v),
                key => place.lines.push((key.to_string(), v)),
            }
        }
        assert_eq!(places.len(), 40);
        assert!(places.iter().all(|p| p.planes.len() == 10));
        places
    }

    /// The two settings in the golden file.
    fn rules() -> [(&'static str, Rule); 2] {
        [
            ("reviewed", Rule::reviewed()),
            ("other", Rule::new(0.35, 12.0, (0.35, 0.7))),
        ]
    }

    #[test]
    fn evidence_slots_hold_the_reference_sums_bit_for_bit() {
        for (i, g) in golden().iter().enumerate() {
            let one = Place::of(&g.planes, 4);
            assert_eq!(
                bits(&[one.greatest]),
                bits(&g.all("one greatest")),
                "place {i}"
            );
            assert_eq!(bits(&one.sums), bits(&g.all("one slot")), "place {i}");
            assert_eq!(bits(&one.plain), bits(&g.all("plain")), "place {i}");
            let two = Place::halves(&g.planes, 4);
            assert_eq!(
                bits(&[two.greatest]),
                bits(&g.all("joined greatest")),
                "place {i}"
            );
            assert_eq!(bits(&two.sums), bits(&g.all("joined slot")), "place {i}");
        }
    }

    /// The ramp and, with the reference's gains, the weighed sums are the
    /// reference's bits. The gains themselves are not: the reference takes the
    /// power in f64 and rounds once, the module in f32, where the exponent
    /// `y = k t ln(r)` carries up to three roundings (its logarithm, `k t`, the
    /// product) and one of the ramp's quotient. A relative error of `d` in `y`
    /// is one of `|y| d` in the gain, so the bound is `1 + 4 |y|` last places.
    #[test]
    fn evidence_slots_weigh_as_the_reference() {
        let (mut ramps, mut worst) = ([0; 3], 0);
        for (i, g) in golden().iter().enumerate() {
            let one = Place::of(&g.planes, 4);
            for (name, rule) in rules() {
                let t = rule.ramp(one.greatest, GATE);
                assert_eq!(
                    bits(&[t]),
                    bits(&g.all(&format!("{name} ramp"))),
                    "place {i}"
                );
                ramps[if t == 0.0 {
                    0
                } else {
                    1 + usize::from(t == 1.0)
                }] += 1;
                let want = g.all(&format!("{name} weighed"));
                let Some(gains) = rule.gains(one.greatest, GATE) else {
                    assert_eq!(t, 0.0);
                    assert_eq!(bits(&one.plain), bits(&want), "place {i}");
                    continue;
                };
                let theirs: [f32; SLOTS] = g.all(&format!("{name} gains")).try_into().unwrap();
                let mut out = vec![0.0; 4];
                weigh(&one.sums, &theirs, &mut out);
                assert_eq!(bits(&out), bits(&want), "place {i} {name}");
                for (a, b) in gains.iter().zip(&theirs) {
                    worst = worst.max(ulps(*a, *b));
                    assert!(
                        f64::from(ulps(*a, *b)) <= 1.0 + 4.0 * f64::from(-b.ln()),
                        "place {i} {name}: gain {a:e} against {b:e}"
                    );
                }
            }
        }
        println!("ramp 0, on it, 1: {ramps:?}; gains at most {worst} last places apart");
        assert!(ramps.iter().all(|n| *n >= 5), "{ramps:?}");
    }

    /// Against one f64 sum that knows the greatest evidence beforehand: planes in
    /// order, reversed, dealt anew, as one stack and as two halves. `n` f32
    /// additions of terms that carry a few roundings each are out by at most
    /// about `n + 4` halves of a last place of the sum of their magnitudes, in
    /// `num` and in `den`; the bound takes twice that, and the gains' own.
    #[test]
    fn evidence_slots_do_not_depend_on_order_or_halves() {
        const N: usize = 40;
        let rule = Rule::reviewed();
        let mut draw = Draw(0x9e37_79b9_7f4a_7c15);
        let (mut worst, mut limit) = (0.0_f64, 0.0_f64);
        for _ in 0..400 {
            let planes = made(&mut draw, N, 2, 300.0);
            let most = planes.iter().fold(LEAST_EVIDENCE, |a, p| a.max(p[0]));
            let mut want = [0.0_f64; 3];
            if let Some(gains) = rule.gains(most, GATE) {
                let gain = |n: u32| f64::from(gains[slot_of(n, top_node(most))]);
                for p in &planes {
                    let (n, up) = split(p[0].max(LEAST_EVIDENCE));
                    let g = (1.0 - f64::from(up)) * gain(n) + f64::from(up) * gain(n + 1);
                    let w = f64::from(p[1]) * g;
                    want[0] += w;
                    want[1] += w * f64::from(p[2]);
                    want[2] += w * f64::from(p[3]);
                }
            } else {
                for p in &planes {
                    let w = f64::from(p[1]);
                    want[0] += w;
                    want[1] += w * f64::from(p[2]);
                    want[2] += w * f64::from(p[3]);
                }
            }
            let mut dealt: Vec<&Vec<f32>> = planes.iter().collect();
            for i in (1..N).rev() {
                dealt.swap(i, (draw.next() * (i + 1) as f32) as usize);
            }
            let bound = 1000.0 * 4.0 * (N as f64 + 4.0) * f64::from(f32::EPSILON) / 2.0;
            limit = limit.max(bound);
            for s in [
                Place::of(&planes, 3),
                Place::of(planes.iter().rev(), 3),
                Place::of(dealt.iter().copied(), 3),
                Place::halves(&planes, 3),
                Place::halves(dealt.iter().copied(), 3),
            ] {
                assert_eq!(s.greatest, most);
                for (v, num) in s.finish(&rule).iter().zip(&want[1..]) {
                    let off = (f64::from(*v) - num / want[0]).abs();
                    worst = worst.max(off);
                    assert!(off <= bound, "{v} against {}: {off}", num / want[0]);
                }
            }
        }
        println!("at most {worst:.6} DN apart, bound {limit:.6}, bands up to 1000 DN");
    }

    #[test]
    fn evidence_slots_under_the_ramp_leave_todays_sums() {
        let rule = Rule::reviewed();
        let mut draw = Draw(7);
        for _ in 0..200 {
            let mut planes = made(&mut draw, 30, 2, 1.0);
            for p in &mut planes {
                p[0] = p[0].min(1.399);
            }
            let s = Place::halves(&planes, 3);
            assert_eq!(rule.ramp(s.greatest, GATE), 0.0);
            assert!(rule.gains(s.greatest, GATE).is_none());
            let want: Vec<f32> = s.plain[1..]
                .iter()
                .map(|n| n / s.plain[0] * SCALE)
                .collect();
            assert_eq!(bits(&s.finish(&rule)), bits(&want));
        }
        // and just over it the rule is there, so the test above can fail
        assert!(rule.gains(1.41, GATE).is_some());
        assert!(rule.gains(f32::NAN, GATE).is_none());
    }

    /// The `r0` the exact rule would need for the `g` the slots apply, over all
    /// places of `M` between two nodes: a sharp plane with band 0 and a second
    /// one with `r` of its evidence and band 1, equal weights, so that the mean
    /// is `g / (1 + g)`.
    #[test]
    fn evidence_slots_act_as_the_exact_rule_at_a_near_r0() {
        const R0: f64 = 0.5;
        const K: f64 = 16.0;
        let rule = Rule::new(R0, K, (0.7, 1.4));
        let (mut least, mut most, mut far) = (f64::MAX, 0.0_f64, 0.0_f64);
        for m in 0..97 {
            let greatest = 8.0 * 2.0_f64.powf(f64::from(m) / 97.0);
            for i in 0..4000 {
                let r = 0.02_f64.powf(1.0 - f64::from(i) / 4000.0);
                let planes = [
                    vec![greatest as f32, 1.0, 0.0],
                    vec![(r * greatest) as f32, 1.0, 1.0],
                ];
                let v = f64::from(Place::of(&planes, 2).finish(&rule)[0]);
                let g = (v / (1.0 - v)).clamp(1e-30, 1.0);
                let acts = g.powf(1.0 / K) * R0;
                if r > 0.25 && r < R0 {
                    least = least.min(R0 * r / acts);
                    most = most.max(R0 * r / acts);
                } else if r >= R0 {
                    most = most.max(R0 * R0 / acts);
                } else if r > 0.05 && r < 0.12 {
                    far = far.max(g);
                }
            }
        }
        println!(
            "acts as r0 {least:.4} to {most:.4}; far planes at most 2^{:.1}",
            far.log2()
        );
        // From slots.py (selfcheck.txt): 0.403 to 0.533, and 2^-48.
        assert!((least - 0.403).abs() < 0.001, "{least}");
        assert!((most - 0.533).abs() < 0.001, "{most}");
        assert!((far.log2() + 48.0).abs() < 0.1, "{}", far.log2());
    }

    /// The floor against the same sum in f64, over eight decades of evidence and
    /// five of light, and its two ends.
    #[test]
    fn evidence_slots_contrast_floor() {
        let floor = ContrastFloor::reviewed();
        let mut draw = Draw(0x0C0A_57F1_0042);
        let mut seen = [0usize; 3];
        for _ in 0..20_000 {
            let e = 10f32.powf(8.0 * draw.next() - 2.0);
            let unit = 10f32.powf(4.0 * draw.next());
            let light = 10f32.powf(5.0 * draw.next() - 1.0);
            let got = floor.evidence(e, unit, light);
            let c = ((f64::from(e) - 1.0).max(0.0) * f64::from(unit)).sqrt()
                / f64::from(light).max(1.0);
            let share = (c / 0.04 - 1.0).clamp(0.0, 1.0);
            let off = (f64::from(got) - f64::from(e) * share).abs() / f64::from(e);
            assert!(off < 3e-5, "{e} {unit} {light}: {got}, share {share}");
            if c <= 0.0399 {
                assert_eq!(got, 0.0);
            }
            if c >= 0.0801 {
                assert_eq!(got.to_bits(), e.to_bits());
            }
            seen[if share == 0.0 {
                0
            } else {
                1 + usize::from(share == 1.0)
            }] += 1;
        }
        assert!(seen.iter().all(|n| *n > 500), "{seen:?}");
        // Evidence at the noise's own level has no detail, on black too.
        for light in [0.0, -3.0, 0.5, 100.0] {
            assert_eq!(floor.evidence(1.0, 50.0, light), 0.0);
            assert_eq!(floor.evidence(0.2, 50.0, light), 0.0);
        }
        // Without light there is no share of it, whatever the detail.
        for light in [0.0, -0.0, -3.0] {
            assert_eq!(floor.evidence(1e6, 50.0, light).to_bits(), 0);
        }
        assert_eq!(floor.evidence(1e6, 50.0, 1e-30), 1e6);
        // Light under the least counts as the least: 0.045 DN of detail are 4.5 %.
        let dim = floor.evidence(1.002, 1.0, 0.1);
        assert!(dim > 0.0 && dim < 0.2, "{dim}");
    }

    #[test]
    fn evidence_slots_window() {
        // Nodes are 1, 1.5, 2, 3, 4 ...: equally far apart inside an octave.
        let one = node_under(1.0);
        let v: Vec<f32> = (0..5).map(|i| node_value(one + i)).collect();
        assert_eq!(v, [1.0, 1.5, 2.0, 3.0, 4.0]);
        assert_eq!(split(1.0), (one, 0.0));
        assert_eq!(split(2.25), (one + 2, 0.25));
        for m in [LEAST_EVIDENCE, 0.7, 1.0, 1.49, 2.9, 1e4, 1e30] {
            let top = top_node(m);
            assert!(node_value(top) > m && node_value(top - 1) <= m);
            // Six different nodes, each in the slot that says it holds it; the
            // lowest between a sixth and a quarter of the greatest evidence.
            let mut held: Vec<u32> = (0..LIVE).map(|s| node_in(s, top)).collect();
            for (s, n) in held.iter().enumerate() {
                assert_eq!(slot_of(*n, top), s);
            }
            held.sort_unstable();
            assert_eq!(held, (top + 1 - LIVE as u32..=top).collect::<Vec<_>>());
            let lowest = node_value(held[0]) / m;
            assert!(lowest > 1.0 / 6.0 && lowest <= 0.25, "{lowest}");
            assert_eq!(slot_of(held[0] - 1, top), TAIL);
        }
        // A great power keeps finite gains (the bound of the logarithm).
        let gains = Rule::new(0.5, 64.0, (0.7, 1.4)).gains(100.0, GATE).unwrap();
        assert_eq!(gains[TAIL], portable_math::exp(WEIGHT_LN_MIN));
        assert!(gains.iter().all(|g| *g > 0.0 && *g <= 1.0));
    }
}
