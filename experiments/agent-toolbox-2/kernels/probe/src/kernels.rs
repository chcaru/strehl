//! The kernels, each written once.
use crate::lang::{Mem, Val};
use strehl_core::evidence_slots as slots;
use strehl_core::pyramid::{WEIGHT_LN_MAX, WEIGHT_LN_MIN};

/// A run's numbers at one level.
#[derive(Clone, Copy)]
pub struct Level<V> {
    pub beta: V,
    pub gate: V,
    pub p: V,
    pub ratio: V,
    pub levels: V,
    pub unit_min: V,
}

/// A patch at the socket "evidence": what a plane's evidence at a place becomes.
/// `energy` is the band's, `unit` the noise's in the same measure, `light` the
/// plane's light there.
pub trait AtEvidence {
    fn apply<V: Val>(&self, ev: V, energy: V, unit: V, light: V) -> V;
}
/// No patch: the socket is empty and leaves no trace in what is compiled.
pub struct Empty;
impl AtEvidence for Empty {
    #[inline(always)]
    fn apply<V: Val>(&self, ev: V, _: V, _: V, _: V) -> V {
        ev
    }
}

/// portable_math's square root: a seed from the bits and three Newton steps.
#[inline(always)]
pub fn root<V: Val>(x: V) -> V {
    let mut y = V::of_bits(V::usub(V::uk(0x5F37_59DF), V::ushr(x.bits(), 1)));
    for _ in 0..3 {
        y = y.mul(V::k(1.5).sub(V::k(0.5).mul(x).mul(y).mul(y)));
    }
    x.mul(y)
}

/// The contrast floor (lane `qf-hazefloor`): detail that is faint beside the
/// plane's own light is no evidence.
pub struct ContrastFloor {
    pub least: f32,
    pub full: f32,
}
impl ContrastFloor {
    #[inline(always)]
    pub fn evidence<V: Val>(&self, e: V, unit: V, light: V) -> V {
        let some = V::and(light.gt(V::k(0.0)), e.gt(V::k(1.0)));
        V::when(some, V::k(0.0), || {
            let l = light.max(V::k(1.0));
            let (none, all) = (V::k(self.least).mul(l), V::k(self.full).mul(l));
            let detail = root(e.sub(V::k(1.0)).mul(unit));
            let part = e.mul(detail.sub(none).div(all.sub(none)));
            let v = V::sel(detail.ge(all), e, part);
            V::sel(detail.le(none), V::k(0.0), v)
        })
    }
}
impl AtEvidence for ContrastFloor {
    #[inline(always)]
    fn apply<V: Val>(&self, ev: V, _: V, unit: V, light: V) -> V {
        self.evidence(ev, unit, light)
    }
}

/// `select_weight` with no significance floor, for a power other than 1 and 2.
#[inline(always)]
pub fn weight<V: Val>(excess: V, floor: V, p: V) -> V {
    V::when(excess.gt(V::k(0.0)), V::k(0.0), || {
        let r = excess.div(floor.max(V::k(1.0))).div(V::k(64.0));
        let z = p.mul(r.ln());
        z.max(V::k(WEIGHT_LN_MIN)).min(V::k(WEIGHT_LN_MAX)).exp()
    })
}

/// What one plane does to one place at one level: its evidence, its weight, and
/// the four running sums of the ensemble gate. `pyramid.rs: fused_pooled_level`,
/// `fold.wgsl: level`.
#[allow(clippy::too_many_arguments)]
#[inline(always)]
pub fn level<V: Val>(
    c: &Level<V>,
    first: bool,
    patch: &impl AtEvidence,
    energy: V,
    variance: V,
    band: V,
    finer: impl FnOnce() -> V,
    light: impl FnOnce() -> V,
    held: [V; 4],
) -> [V; 6] {
    let v = variance.max(V::k(0.0));
    let unit = c.beta.mul(v).max(c.unit_min);
    let z = energy.div(unit);
    let ev = if first { z } else { c.ratio.mul(finer()).add(z) };
    let ev = patch.apply(ev, energy, unit, light());
    let eff = unit.mul(ev).div(c.levels);
    let floor = c.gate.mul(c.beta).mul(v);
    let w = weight(eff.sub(floor).max(V::k(0.0)), floor, c.p);
    [ev, w, held[0].max(z), held[1].add(z), held[2].add(band), held[3].add(energy)]
}

/// One coefficient into its running sums: `accumulate_level`, `accum`.
#[inline(always)]
pub fn accumulate<V: Val>(w: V, l: V, num: V, sum: V) -> [V; 2] {
    [num.add(w.mul(l.div(V::k(65536.0)))), sum.add(l)]
}

// ------------------------------------------------ the rule of relative evidence
const SHIFT: u32 = 23 - slots::NODES_PER_OCTAVE.trailing_zeros();

#[inline(always)]
fn top<V: Val>(m: V) -> V::U {
    V::uadd(V::ushr(m.bits(), SHIFT), V::uk(1))
}
#[inline(always)]
fn in_tail<V: Val>(n: V::U, top: V::U) -> V::M {
    V::ule(V::uadd(n, V::uk(slots::LIVE as u32)), top)
}
#[inline(always)]
fn node_in<V: Val>(slot: u32, top: V::U) -> V::U {
    let live = slots::LIVE as u32;
    V::usub(top, V::umod6(V::usub(V::uadd(top, V::uk(live)), V::uk(slot))))
}

/// `evidence_slots::add`: one plane into a place's sums, kept apart by evidence.
/// Slot numbers address `terms` values each. Returns the greatest evidence.
#[inline(always)]
pub fn relative_add<V: Val>(
    mem: &impl Mem<V>,
    terms: u32,
    greatest: V,
    e: V,
    w: V,
    coefficient: impl Fn(u32) -> V,
) -> V {
    let least = V::k(slots::LEAST_EVIDENCE);
    let had = greatest.max(least);
    let e = e.max(least);
    let now = had.max(e);
    let (before, after) = (top(had), top(now));
    let tail = V::uk(slots::TAIL as u32);
    V::any(V::not(V::ueq(before, after)), || {
        for slot in 0..slots::LIVE as u32 {
            let gone = in_tail::<V>(node_in::<V>(slot, before), after);
            V::any(gone, || {
                let here = V::uk(slot);
                for t in 0..terms {
                    let sum = mem.load(tail, t).add(mem.load(here, t));
                    mem.store(gone, tail, t, sum);
                    mem.store(gone, here, t, V::k(0.0));
                }
            });
        }
    });
    let n = V::ushr(e.bits(), SHIFT);
    let node = |n| V::of_bits(V::ushl(n, SHIFT));
    let (under, over) = (node(n), node(V::uadd(n, V::uk(1))));
    let share = e.sub(under).div(over.sub(under));
    let all = V::ueq(n, n);
    for (n, share) in [(n, V::k(1.0).sub(share)), (V::uadd(n, V::uk(1)), share)] {
        let slot = V::usel(in_tail::<V>(n, after), tail, V::umod6(n));
        for t in 0..terms {
            let x = if t == 0 { w } else { w.mul(coefficient(t - 1).div(V::k(65536.0))) };
            mem.store(all, slot, t, mem.load(slot, t).add(x.mul(share)));
        }
    }
    now
}

/// `Rule::gains` and `weigh` for the weight and one coefficient: the rule itself,
/// at the finish. Returns the two weighed sums, or `plain` where it is absent.
#[inline(always)]
pub fn relative_weigh<V: Val>(
    mem: &impl Mem<V>,
    term: u32,
    greatest: V,
    floor: V,
    rule: [f32; 4],
    plain: [V; 2],
) -> [V; 2] {
    let [r0, power, start, width] = rule.map(V::k);
    let m = greatest.max(V::k(slots::LEAST_EVIDENCE));
    let ramp = m.div(floor).sub(start).div(width).max(V::k(0.0)).min(V::k(1.0));
    let power = power.mul(ramp);
    let on = power.gt(V::k(0.0));
    let sums: [std::cell::Cell<V>; 2] = plain.map(std::cell::Cell::new);
    for (which, term) in [0, term].into_iter().enumerate() {
        let v = V::when(on, plain[which], || {
            let top = top(m);
            let mut scale = V::k(slots::LEAST_SCALE);
            for s in 0..slots::SLOTS as u32 {
                scale = scale.max(mem.load(V::uk(s), 0));
            }
            let mut sum = V::k(0.0);
            for s in 0..slots::SLOTS as u32 {
                let ratio = if s as usize == slots::TAIL {
                    V::k(slots::TAIL_RATIO)
                } else {
                    V::of_bits(V::ushl(node_in::<V>(s, top), SHIFT)).div(m)
                };
                let l = ratio.div(r0).min(V::k(1.0)).ln();
                let g = power.mul(l).max(V::k(WEIGHT_LN_MIN)).exp();
                sum = sum.add(g.mul(mem.load(V::uk(s), term).div(scale)));
            }
            sum
        });
        sums[which].set(v);
    }
    [sums[0].get(), sums[1].get()]
}

// ------------------------------------------------------------- a hot sensor site
/// `hot_sites::stands_out` for one shot: the sample's excess over its ring's
/// median and the ring's spread, and whether it stands out. The ring is sorted by
/// a network, so every lane does the same work.
#[inline(always)]
pub fn stands_out<V: Val>(v: V, ring: [V; 8], gain: V, read_dn: V, black: V) -> (V::M, V, V) {
    let mut r = ring;
    // Batcher's network for eight.
    for (a, b) in [
        (0, 1), (2, 3), (4, 5), (6, 7), (0, 2), (1, 3), (4, 6), (5, 7), (1, 2), (5, 6),
        (0, 4), (1, 5), (2, 6), (3, 7), (2, 4), (3, 5), (1, 2), (3, 4), (5, 6),
    ] {
        let (x, y) = (r[a], r[b]);
        (r[a], r[b]) = (x.min(y), x.max(y));
    }
    let s = r[6].sub(black).max(V::k(0.0));
    let sigma = gain.mul(s).add(read_dn.mul(read_dn)).sqrt();
    let out = V::and(v.gt(r[6]), v.sub(r[6]).gt(V::k(strehl_core::hot_sites::STAND_OUT_SIGMA).mul(sigma)));
    let median = r[3].add(r[4]).div(V::k(2.0));
    (out, v.sub(median), r[6].sub(r[1]))
}
