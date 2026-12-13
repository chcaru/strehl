//! F3 of the image-quality plan: red and blue taken at their own focus
//! (`STREHL_COLOUR_FOCUS`, default off).
//!
//! The lens focuses red and blue at a different depth from green at close
//! range, and the fold elects on green luma, so red and blue are folded with
//! the weights of the planes where green is sharp. With the switch on, the
//! election is unchanged and a colour whose offset passes the threshold is
//! folded with green's weights moved along the stack by that offset
//! (`strehl_core::pyramid::ColourMix`), with the specification's end rules.
//! The record (`experiments/frontier-impl-2026-12-10/f3-focus.md`, section 1)
//! states the form, the measurement and every reading taken.
//!
//! - The offset `D` (planes of this stack, positive when the colour focuses
//!   later in index order) is measured from the stack before the fold, with
//!   `axial_colour`'s measurement: the median over tiles of the colour's
//!   through-focus peak less green's. A colour is moved only when its band
//!   amplitude at its own focus is at least `axial_colour::MIN_GAIN` of that
//!   at green's focus. `STREHL_COLOUR_FOCUS_D=r,b` replaces the measurement.
//! - Green's weight at a frame `x` frames from the first folded frame moves
//!   to `x + D min(x / ceil(D), 1)` (`noend`: `x + D`), clamped to the last
//!   folded frame and split linearly between the folded frames either side.
//! - A negative `D` (and the placebo's reversed offset) is made causal by
//!   folding the pass in reverse index order.
//! - Twelve planes only (the colour carry); a pass of four planes, a hard-max
//!   or non-mean fallback configuration, or the depth-guided fusion leaves
//!   the fold as it is and says why.
use super::*;
use std::collections::HashMap;
use std::sync::{Arc, Mutex, RwLock};
use strehl_core::pyramid::{ColourMix, SITE_LIFT_PLANES, SITE_LIFT_SLOTS, WeightRing};

pub(super) const ENV: &str = "STREHL_COLOUR_FOCUS";
/// `r,b` in planes of this stack, replacing the measured offsets (plants and
/// experiments). `0` or an empty field leaves that colour unmoved.
pub(super) const D_ENV: &str = "STREHL_COLOUR_FOCUS_D";
/// Acceptance 1's plant: red's energy series re-indexed by this many planes
/// before the measurement's fit, so the measured red offset must move by
/// minus this.
pub(super) const PLANT_ENV: &str = "STREHL_COLOUR_FOCUS_PLANT";
/// Shares below this are dropped: their weight could leave the normal f32
/// range on the device, and they carry under 0.1 % of a green weight.
pub(super) const SHARE_MIN: f64 = 1e-3;
/// A field whose centre and corner differ by more than this many planes is
/// reported: the fold moves the whole frame by one offset.
const FIELD_WARN: f64 = 0.5;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(super) enum Mode {
    Off,
    /// The shift with the end rule at both ends.
    On,
    /// The shift without the ramp at the first frames (the control that must
    /// lose where the subject lies before the first plane).
    NoEnd,
    /// The measured offsets reversed (must lose).
    Placebo,
}

pub(super) fn mode() -> Result<Mode> {
    match std::env::var(ENV) {
        Err(std::env::VarError::NotPresent) => Ok(Mode::Off),
        Err(e) => Err(e).context(ENV),
        Ok(v) => parse(&v),
    }
}

fn parse(v: &str) -> Result<Mode> {
    match v.trim() {
        "" | "0" | "off" => Ok(Mode::Off),
        "on" | "1" => Ok(Mode::On),
        "noend" => Ok(Mode::NoEnd),
        "placebo" => Ok(Mode::Placebo),
        arm @ ("blend" | "component" | "own") => {
            anyhow::bail!("{ENV}={arm}: the specification's arm `{arm}` is not built")
        }
        other => anyhow::bail!("{ENV}={other:?} is not off, on, noend or placebo"),
    }
}

/// `STREHL_COLOUR_FOCUS_D`: the red and blue offsets in planes, `None` for a
/// colour left unmoved.
fn override_offsets() -> Result<Option<[Option<f64>; 2]>> {
    let Ok(raw) = std::env::var(D_ENV) else {
        return Ok(None);
    };
    let parts: Vec<&str> = raw.split(',').map(str::trim).collect();
    ensure!(
        parts.len() == 2,
        "{D_ENV}={raw:?} is not r,b (planes of this stack)"
    );
    let mut out = [None, None];
    for (o, p) in out.iter_mut().zip(&parts) {
        if p.is_empty() {
            continue;
        }
        let v: f64 = p
            .parse()
            .with_context(|| format!("{D_ENV}={raw:?}: {p:?} is not a number"))?;
        ensure!(v.is_finite(), "{D_ENV}={raw:?}: not finite");
        if v != 0.0 {
            *o = Some(v);
        }
    }
    Ok(Some(out))
}

fn plant() -> Result<i64> {
    match std::env::var(PLANT_ENV) {
        Err(_) => Ok(0),
        Ok(v) if v.trim().is_empty() => Ok(0),
        Ok(v) => v
            .trim()
            .parse()
            .with_context(|| format!("{PLANT_ENV}={v:?} is not a whole number of planes")),
    }
}

/// What a pass folds with: the order, each folded frame's mix, the ring's
/// size and the moved colours' planes.
pub(super) struct Pass {
    /// Each folded frame's position in fold order, by index.
    position: HashMap<usize, usize>,
    /// Per position in fold order: its mix.
    mixes: Vec<ColourMix>,
    colours: Vec<[usize; 4]>,
    slots: usize,
    reversed: bool,
}

static PASS: RwLock<Option<Arc<Pass>>> = RwLock::new(None);
/// The CPU fold's ring, shared by a pass's merges (the two half-stacks read
/// one ring: every frame's green weight, whichever half it folds into).
static RING: Mutex<Option<Arc<Mutex<WeightRing>>>> = Mutex::new(None);
/// The measured offsets, kept for the process: the preview pass and the main
/// pass of a render read the same stack.
type Kept = (Vec<PathBuf>, i64, Measured);
static MEASURED: Mutex<Option<Kept>> = Mutex::new(None);

#[derive(Clone)]
struct Measured {
    /// Red and blue offsets in planes, `None` for a colour under the
    /// threshold or without enough tiles.
    offsets: [Option<f64>; 2],
    lines: Vec<String>,
}

fn pass() -> Option<Arc<Pass>> {
    PASS.read().unwrap_or_else(|e| e.into_inner()).clone()
}

/// Whether this pass moves a colour.
pub(super) fn active() -> bool {
    pass().is_some()
}

/// Whether the pass folds in reverse index order.
pub(super) fn reversed() -> bool {
    pass().is_some_and(|p| p.reversed)
}

/// The mix frame `index` folds with, when the pass moves a colour.
pub(super) fn mix_for(index: usize) -> Option<ColourMix> {
    let p = pass()?;
    let pos = *p.position.get(&index)?;
    Some(p.mixes[pos].clone())
}

/// The ring's slots, for the GPU fold.
pub(super) fn slots() -> Option<usize> {
    pass().map(|p| p.slots)
}

/// `merge` with the pass's moved colours (unchanged when the pass moves
/// none). Every merge of a pass is equipped, so they absorb into each other.
pub(super) fn equip(merge: BandMerge) -> BandMerge {
    match pass() {
        Some(p) => merge.with_colour_planes(&p.colours),
        None => merge,
    }
}

/// Give a CPU-folding merge the pass's ring (made on first use).
pub(super) fn attach_ring(merge: &mut BandMerge) {
    let Some(p) = pass() else {
        return;
    };
    let mut ring = RING.lock().unwrap_or_else(|e| e.into_inner());
    let ring = ring
        .get_or_insert_with(|| Arc::new(Mutex::new(WeightRing::new(merge.sizes(), p.slots))))
        .clone();
    merge.set_colour_ring(ring);
}

/// Clears the pass when it ends, however it ends.
pub(super) struct Installed;

impl Drop for Installed {
    fn drop(&mut self) {
        *PASS.write().unwrap_or_else(|e| e.into_inner()) = None;
        *RING.lock().unwrap_or_else(|e| e.into_inner()) = None;
    }
}

/// The shares of the push with the end rules (record, section 1). `x[m]`
/// is folded frame `m`'s distance in frames from the first, in fold order,
/// increasing; `d` the offset in frames (positive). Returns, per folded
/// frame `j`, the green frames `i` and the share of `i`'s weight that lands
/// on `j`, in increasing `i`. Every `i <= j`.
pub(super) fn shares(x: &[f64], d: f64, ramp: bool) -> Vec<Vec<(usize, f64)>> {
    let n = x.len();
    let mut out: Vec<Vec<(usize, f64)>> = vec![Vec::new(); n];
    if n == 0 {
        return out;
    }
    let c = d.ceil().max(1.0);
    let last = x[n - 1];
    for (i, &xi) in x.iter().enumerate() {
        let shift = if ramp { d * (xi / c).min(1.0) } else { d };
        let p = (xi + shift).min(last);
        let j = x.partition_point(|&v| v <= p).saturating_sub(1).max(i);
        if j + 1 >= n || x[j] >= p {
            out[j].push((i, 1.0));
        } else {
            let t = (p - x[j]) / (x[j + 1] - x[j]);
            out[j].push((i, 1.0 - t));
            out[j + 1].push((i, t));
        }
    }
    for v in &mut out {
        v.retain(|&(_, a)| a >= SHARE_MIN);
        v.sort_by_key(|t| t.0);
    }
    out
}

/// The ring's slots for these shares: one more than the largest distance in
/// folded frames between a colour plane and a green weight it reads.
fn slots_for(shares: &[Vec<(usize, f64)>]) -> usize {
    shares
        .iter()
        .enumerate()
        .flat_map(|(j, v)| v.iter().map(move |&(i, _)| j - i))
        .max()
        .unwrap_or(0)
        + 1
}

fn measured(paths: &[PathBuf]) -> Result<Measured> {
    let plant = plant()?;
    let mut kept = MEASURED.lock().unwrap_or_else(|e| e.into_inner());
    if let Some((p, k, m)) = kept.as_ref()
        && p.as_slice() == paths
        && *k == plant
    {
        return Ok(m.clone());
    }
    let m = axial_colour::measure_planted(paths, plant)?;
    let mut lines = m.lines.clone();
    if plant != 0 {
        lines.push(format!(
            "{PLANT_ENV}={plant}: red's energy series re-indexed by {plant} planes before the fit"
        ));
    }
    let mut offsets = [None, None];
    for (o, (name, s)) in offsets
        .iter_mut()
        .zip([("red", m.red_stats), ("blue", m.blue_stats)])
    {
        let Some(s) = s else {
            lines.push(format!("{name}: no offset measured; not moved"));
            continue;
        };
        if (s.centre - s.corner).abs() > FIELD_WARN {
            lines.push(format!(
                "{name}: the fitted field's centre {:+.2} and corner {:+.2} differ by more than \
                 {FIELD_WARN} plane; the fold moves the whole frame by the median {:+.2}",
                s.centre, s.corner, s.median
            ));
        }
        if s.gain >= axial_colour::MIN_GAIN {
            *o = Some(s.median);
        } else {
            lines.push(format!(
                "{name}: amplitude at its own focus {:.3} of that at green's, under {}: not moved",
                s.gain,
                axial_colour::MIN_GAIN
            ));
        }
    }
    let out = Measured { offsets, lines };
    *kept = Some((paths.to_vec(), plant, out.clone()));
    Ok(out)
}

/// Decide this pass: measure (or read) the offsets, plan the shares for the
/// frames `planned` (indices the pass folds, increasing) and install them.
/// `None` when the switch is off or the pass cannot move a colour (said
/// why).
pub(super) fn prepare(
    paths: &[PathBuf],
    planned: &[usize],
    planes: usize,
    cfg: MergeConfig,
) -> Result<Option<Installed>> {
    let mode = mode()?;
    if mode == Mode::Off {
        return Ok(None);
    }
    let say = |s: &str| eprintln!("colour focus    : {s}");
    let refusal = if planes != SITE_LIFT_PLANES {
        Some(format!(
            "{planes} planes, not the colour carry's {SITE_LIFT_PLANES} (the specification refuses \
             F3 without it)"
        ))
    } else if cfg.select != strehl_core::pyramid::SelectMode::SoftPower {
        Some("the hard-max election".to_string())
    } else if cfg.fallback != strehl_core::pyramid::Fallback::Mean {
        Some("a fallback other than the mean".to_string())
    } else if depth_guide::active().is_some() {
        Some(format!("{}=depth replaces the election", depth_guide::ENV))
    } else {
        None
    };
    if let Some(why) = refusal {
        say(&format!(
            "{ENV}={mode:?} asked, but OFF for this pass: {why}; the fold is today's"
        ));
        return Ok(None);
    }
    let (mut offsets, source) = match override_offsets()? {
        Some(o) => (o, D_ENV.to_string()),
        None => {
            let m = measured(paths)?;
            for l in &m.lines {
                say(l);
            }
            (m.offsets, "measured on this stack".to_string())
        }
    };
    if mode == Mode::Placebo {
        for o in offsets.iter_mut().flatten() {
            *o = -*o;
        }
    }
    // One fold direction for the pass: the colours that move against the
    // larger offset's direction stay as today.
    let lead = offsets
        .iter()
        .flatten()
        .copied()
        .max_by(|a, b| a.abs().total_cmp(&b.abs()));
    let Some(lead) = lead else {
        say(&format!(
            "{ENV}={mode:?}: no colour passes the threshold ({source}); the fold is today's"
        ));
        return Ok(None);
    };
    let reversed = lead < 0.0;
    let moved: Vec<(usize, f64)> = offsets
        .iter()
        .enumerate()
        .filter_map(|(c, o)| o.filter(|v| (*v < 0.0) == reversed).map(|v| (c, v.abs())))
        .collect();
    for (c, o) in offsets.iter().enumerate() {
        if let Some(v) = o
            && (*v < 0.0) != reversed
        {
            say(&format!(
                "{} offset {v:+.2} runs against {lead:+.2}: left unmoved",
                ["red", "blue"][c]
            ));
        }
    }
    let mut order: Vec<usize> = planned.to_vec();
    if reversed {
        order.reverse();
    }
    if order.is_empty() {
        return Ok(None);
    }
    let first = order[0];
    let x: Vec<f64> = order
        .iter()
        .map(|&i| (i as f64 - first as f64).abs())
        .collect();
    let ramp = mode != Mode::NoEnd;
    let plans: Vec<Vec<Vec<(usize, f64)>>> =
        moved.iter().map(|&(_, d)| shares(&x, d, ramp)).collect();
    let slots = plans.iter().map(|s| slots_for(s)).max().unwrap_or(1);
    let mixes: Vec<ColourMix> = (0..order.len())
        .map(|j| ColourMix {
            write: j,
            terms: plans
                .iter()
                .map(|s| s[j].iter().map(|&(i, a)| (i, a as f32)).collect())
                .collect(),
        })
        .collect();
    // Red is `SITE_LIFT_SLOTS[0]`, blue `[2]`: a colour's four site planes,
    // lifted or not.
    let colours: Vec<[usize; 4]> = moved
        .iter()
        .map(|&(c, _)| SITE_LIFT_SLOTS[if c == 0 { 0 } else { 2 }])
        .collect();
    say(&format!(
        "ON ({ENV}={mode:?}; offsets {source}): {} moved by {} planes{}; {} frames folded {}, a ring \
         of {slots} weight pyramids; one canonical chunk",
        moved
            .iter()
            .map(|&(c, _)| ["red", "blue"][c])
            .collect::<Vec<_>>()
            .join(" and "),
        moved
            .iter()
            .map(|&(_, d)| format!("{d:.2}"))
            .collect::<Vec<_>>()
            .join(" and "),
        if ramp {
            ", end rule at both ends"
        } else {
            ", no ramp at the first frames (noend)"
        },
        order.len(),
        if reversed {
            "in REVERSE index order"
        } else {
            "in index order"
        },
    ));
    let position = order.iter().enumerate().map(|(p, &i)| (i, p)).collect();
    *PASS.write().unwrap_or_else(|e| e.into_inner()) = Some(Arc::new(Pass {
        position,
        mixes,
        colours,
        slots,
        reversed,
    }));
    *RING.lock().unwrap_or_else(|e| e.into_inner()) = None;
    Ok(Some(Installed))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn landed(s: &[Vec<(usize, f64)>], n: usize) -> Vec<f64> {
        let mut out = vec![0.0; n];
        for v in s {
            for &(i, a) in v {
                out[i] += a;
            }
        }
        out
    }

    #[test]
    fn every_green_weight_lands_once_and_never_on_an_earlier_frame() {
        let x: Vec<f64> = (0..30).map(f64::from).collect();
        for d in [0.4, 1.0, 3.6, 6.2] {
            for ramp in [true, false] {
                let s = shares(&x, d, ramp);
                for (j, v) in s.iter().enumerate() {
                    assert!(v.iter().all(|&(i, _)| i <= j));
                }
                for (i, total) in landed(&s, x.len()).iter().enumerate() {
                    assert!(
                        (total - 1.0).abs() < 2.0 * SHARE_MIN,
                        "d {d} i {i}: {total}"
                    );
                }
            }
        }
    }

    #[test]
    fn the_first_frame_stays_and_the_shift_is_full_after_the_ramp() {
        let x: Vec<f64> = (0..30).map(f64::from).collect();
        let s = shares(&x, 3.5, true);
        // Frame 0's weight stays on frame 0.
        assert_eq!(s[0], vec![(0, 1.0)]);
        // From frame ceil(3.5) = 4 on, green i lands at i + 3.5: half on
        // i + 3, half on i + 4.
        assert!(s[13].contains(&(10, 0.5)) && s[14].contains(&(10, 0.5)));
        // Without the ramp frame 0 moves the full offset too.
        let n = shares(&x, 3.5, false);
        assert!(n[3].contains(&(0, 0.5)) && n[4].contains(&(0, 0.5)));
        assert!(n[0].is_empty());
    }

    #[test]
    fn weights_pushed_past_the_last_frame_land_on_it() {
        let x: Vec<f64> = (0..10).map(f64::from).collect();
        let s = shares(&x, 3.0, true);
        // Greens 7, 8 and 9 would land past 9: all on 9, with 6's.
        let last: Vec<usize> = s[9].iter().map(|t| t.0).collect();
        assert_eq!(last, vec![6, 7, 8, 9]);
        assert_eq!(slots_for(&s), 4);
    }

    #[test]
    fn a_gap_is_spanned_and_a_stride_pushes_between_its_own_frames() {
        // Every fourth frame (a preview's stride), offset 6 frames.
        let x: Vec<f64> = (0..12).map(|v| f64::from(4 * v)).collect();
        let s = shares(&x, 6.0, false);
        // Green at 8 lands at 14: half on 12, half on 16.
        assert!(s[3].contains(&(2, 0.5)) && s[4].contains(&(2, 0.5)));
        for (i, total) in landed(&s, x.len()).iter().enumerate() {
            assert!((total - 1.0).abs() < 1e-9, "i {i}");
        }
    }

    #[test]
    fn the_switch_parses_its_values_and_refuses_a_typo_and_the_unbuilt_arms() {
        assert_eq!(parse("").unwrap(), Mode::Off);
        assert_eq!(parse("off").unwrap(), Mode::Off);
        assert_eq!(parse("on").unwrap(), Mode::On);
        assert_eq!(parse("noend").unwrap(), Mode::NoEnd);
        assert_eq!(parse("placebo").unwrap(), Mode::Placebo);
        for bad in ["blend", "component", "own", "onn"] {
            assert!(parse(bad).is_err(), "{bad}");
        }
    }
}
