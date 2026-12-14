//! C2 behind its switch (`capture-plan.json` `"plan_step": "coherent-width"`):
//! the step a finished calibration plans from the measured through-focus
//! width, as reviewed on the owner's stacks (lane step-thin and its review,
//! `experiments/frontier-impl-2026-12-10/step-thin.md`).
//!
//! - The step is [`SHARE`] (0.6) of the width of the finest band that carries
//!   signal, rounded down. On the owner's four stacks that is 33 to 42 % fewer
//!   planes than the calibration's own step, inside the range the lane and its
//!   review tested (0.57 to 0.77 of the finest width).
//! - When the estimator fell back to a coarser band (the finest had too little
//!   signal), the step never exceeds 0.6 of the finest band above it that has
//!   a fitted width at all, else the calibration's own step: a coarser band's
//!   width is wider, and 0.6 of it is untested (review hardening: not only the
//!   next band up).
//! - The restoration's guard is the engine's focus test, at the new step
//!   (review of lane restore-short: 20 planes over 171 units planned no tiles;
//!   on the night 5 beetle steps 9, 18, 27, 36 planned 79, 19, 4, 0). The test
//!   (`merge_cmd/axial-colour.rs` `peak`) counts frames: after two 1-2-1
//!   smoothings the maximum must lie at least 2 frames from each end, the peak
//!   be at least twice the curve's lowest value, and at least 4 contiguous
//!   frames lie above 30 % of the peak. With the review's margin the planner
//!   requires, at the new step:
//!   - travel past each end of the subject of at least [`PAST_STEPS`] (3) steps
//!     and at least [`PAST_WIDTHS`] (1.5) measured widths, whichever is more
//!     ([`ends`]); and
//!   - at least [`RUN_FRAMES`] (5) frames above 30 % of a surface's peak at the
//!     worst phase ([`run_step`]), on the calibration's own measured focus
//!     curves: the estimator's per-tile energy widths (`step.coherent.
//!     tile_fits[].energy_sigma`, the sigma of each tile's through-focus
//!     energy in 0.06 to 0.30 cycles/px, lens units). The engine's two 1-2-1
//!     passes add 1 frame squared of variance; above 30 % of the peak lies
//!     `2 sqrt(2 ln(1 / 0.3))` = 3.10 smoothed sigmas; at the worst phase a run
//!     of `L` frames holds `floor(L)`; so 5 frames need `step <= 0.792 x` the
//!     energy sigma. The narrow end is taken robustly: the 10th percentile of
//!     the fitted tiles ([`FIT_PERCENTILE`], with at least [`MIN_FITS`] tiles,
//!     so the index is never the single narrowest), so one noisy tile cannot
//!     decide a plan and no single ring is used at all. Without enough fitted
//!     tiles the fallback is the band's own energy width, `W / sqrt 2`
//!     (narrower than any measured tile curve on the owner's stacks, which are
//!     1.0 to 1.3 W3 at the narrowest), which holds the step to about 0.56 W.
//!     ARGUED, not measured: that the engine's own peak curve (its depth
//!     guide's finest band) is at least as wide as the estimator's fitted
//!     tile curve. If 0.6 of the width fails this, the coarsest step that
//!     passes is planned and the line says so; the 10 % rule then applies.
//!
//!   The subject's ends are the calibration's readout (`depth.in_focus_first`
//!   and `_last`) widened by half the sweep's outward spacing. A side with no
//!   suggested Start or End is taken as the subject reaching past the sweep
//!   (refused), whatever the reach flags say, and a side whose bound is the
//!   owner's mark is never moved: widening only moves the calibration's own
//!   bounds, and can never shorten a span. DERIVED from the code and a
//!   Gaussian model of the curve; UNVERIFIED against the engine's own curves.
//! - Last resort: at least [`MIN_FRAMES`] (7) base planes, because the engine's
//!   focus test refuses a curve of fewer frames outright and the depth map
//!   needs 7 placed frames.
//! - Highlight groups at a coarser step are spaced no wider in focus than
//!   today's: `every = max(1, floor(every_today x today / step))`. What mattered
//!   on the scarab was how far in focus a plane's borrowed group lies: every 12
//!   units kept 0.994 at glints, every 24 units 0.978 with a crenellated fringe
//!   (review of lane step-thin, section 3). On the owner's four stacks this is
//!   every plane. Groups only where the clipping is in focus are not built: they
//!   wait for the rig night.
//!
//! Off, nothing here is called and the fill is exactly `measure::fill_with`.
use serde_json::Value;

use super::plan::PlanIntent;

/// The step's share of the measured width.
pub(crate) const SHARE: f64 = 0.6;
/// The fewest base planes from Start to End a coarser step may leave: the
/// engine's focus test refuses a curve of fewer frames (a last resort; the
/// guard is the travel past the subject, [`PAST_STEPS`] and [`PAST_WIDTHS`]).
pub(crate) const MIN_FRAMES: usize = 7;
/// Travel past each end of the subject, in steps of the new plan (the
/// engine's test needs 2 frames; the review's margin is 3).
pub(crate) const PAST_STEPS: f64 = 3.0;
/// ... and in measured widths, so the curve falls below half its peak within
/// the travel (the test's contrast condition).
pub(crate) const PAST_WIDTHS: f64 = 1.5;
/// Frames above 30 % of a surface's peak at the new step (the engine needs 4).
pub(crate) const RUN_FRAMES: f64 = 5.0;
/// The narrow end of the measured focus curves: this percentile of the
/// fitted tiles' energy widths.
pub(crate) const FIT_PERCENTILE: f64 = 0.10;
/// Fewest fitted tiles for it (the estimator's own floor for a step); fewer:
/// the fallback, the band's energy width `W / sqrt 2`.
pub(crate) const MIN_FITS: usize = 10;

/// The coarsest step (lens units, unrounded) that keeps [`RUN_FRAMES`] frames
/// above 30 % of the peak of an energy curve of sigma `e` (lens units): plus 1
/// frame squared from the engine's two 1-2-1 passes; above 30 % lies 3.10
/// smoothed sigmas; at the worst phase `floor(L)` frames fall in a run of `L`.
pub(crate) fn run_step(e: f64) -> f64 {
    let half = (2.0 * (1.0f64 / 0.3).ln()).sqrt();
    let smoothed = RUN_FRAMES / (2.0 * half);
    let frames = (smoothed * smoothed - 1.0).max(1e-9).sqrt();
    e / frames
}

/// The energy width the five-frame rule is read from: the [`FIT_PERCENTILE`]
/// of the fitted tiles' `energy_sigma` when at least [`MIN_FITS`] were fitted,
/// else the band's own energy width `width / sqrt 2`. Returns the width and
/// whether it was measured.
pub(crate) fn curve_width(coherent: &Value, width: f64) -> (f64, bool) {
    let mut e: Vec<f64> = coherent["tile_fits"]
        .as_array()
        .into_iter()
        .flatten()
        .filter_map(|t| t["energy_sigma"].as_f64())
        .filter(|e| e.is_finite() && *e > 0.0)
        .collect();
    if e.len() < MIN_FITS {
        return (width / std::f64::consts::SQRT_2, false);
    }
    e.sort_by(f64::total_cmp);
    (e[(FIT_PERCENTILE * e.len() as f64).floor() as usize], true)
}
/// The least share of today's capture time a changed plan must save, by the
/// fixed timing model, else today's plan stands (the coordinator's ruling:
/// the switch never plans a capture longer than today's). 10 %, not 5: the
/// butterfly of 12-07 reads 6 % by the model and 8 % by its journal, so at 5 %
/// the choice would flip inside the model's error; at 10 % no stack of the
/// owner's four is within 2 points of the line.
pub(crate) const MIN_SAVING: f64 = 0.10;

/// What the plan's time is estimated from: the plan's settle, the shots a
/// plane, and the camera's shutter now (used when the fill sets none).
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub(crate) struct Pace {
    pub settle_ms: u32,
    pub shots: u64,
    pub shutter_now: Option<u64>,
}

/// What held a fallback's step below 0.6 of the width it was read from.
#[derive(Clone, Debug, PartialEq)]
pub(crate) enum Bound {
    /// 0.6 of the finest fitted width above the band used.
    FinerBand { width: f64 },
    /// The calibration's own step (no finer width fitted).
    Today,
}

/// The planned step and why.
#[derive(Clone, Debug, PartialEq)]
pub(crate) struct StepChoice {
    pub step: u16,
    /// The step the calibration would set without the switch.
    pub today: u16,
    /// The width the step was read from (lens units) and its band's index.
    pub width: f64,
    pub band: usize,
    /// The finest band had too little signal: `band` is a coarser one, and
    /// `finer` the finest width fitted above it (if any).
    pub fallback: bool,
    pub finer: Option<f64>,
    pub bound: Option<Bound>,
    /// Held to keep [`RUN_FRAMES`] frames above 30 % of a peak: the energy
    /// width it was read from ([`curve_width`]).
    pub run: Option<f64>,
    /// Held to keep [`MIN_FRAMES`] base planes from Start to End.
    pub floor: bool,
}

/// Planes `Plan::positions()` gives over a span at a step.
pub(crate) fn planes(span: u16, step: u16) -> usize {
    usize::from(span).div_ceil(usize::from(step.max(1))) + 1
}

/// The step from the survey's `step.coherent` against the calibration's own
/// step `today`, over a span of `span` lens units when known.
pub(crate) fn choose(
    coherent: &Value,
    today: u16,
    span: Option<u16>,
) -> Result<StepChoice, String> {
    if !coherent.is_object() {
        return Err("no coherent width was measured".into());
    }
    let note = || {
        coherent["notes"][0]
            .as_str()
            .unwrap_or("no band carried signal")
            .to_owned()
    };
    // The estimator's own refusal (too few tiles) stands.
    if coherent["step_offered"].as_u64().is_none() {
        return Err(note());
    }
    let (Some(width), Some(band)) = (
        coherent["width"].as_f64().filter(|w| *w > 0.0),
        coherent["finest_band"].as_u64().map(|b| b as usize),
    ) else {
        return Err(note());
    };
    let bands = coherent["bands"].as_array().map_or(0, Vec::len);
    let share = |w: f64| ((SHARE * w).floor().max(1.0)).min(f64::from(u16::MAX)) as u16;
    let mut step = share(width);
    let mut bound = None;
    let fallback = band + 1 < bands;
    let finer = (band + 1..bands)
        .rev()
        .find_map(|b| coherent["bands"][b]["width"].as_f64().filter(|w| *w > 0.0));
    if fallback {
        match finer {
            Some(f) => {
                if step > share(f) {
                    step = share(f);
                    bound = Some(Bound::FinerBand { width: f });
                }
            }
            None => {
                if step > today {
                    step = today;
                    bound = Some(Bound::Today);
                }
            }
        }
    }
    // Five frames above 30 % of a peak, on the measured focus curves.
    let (narrowest, _) = curve_width(coherent, width);
    let mut run = None;
    let most = run_step(narrowest)
        .floor()
        .max(1.0)
        .min(f64::from(u16::MAX)) as u16;
    if step > most {
        step = most;
        run = Some(narrowest);
    }
    let mut floor = false;
    if let Some(span) = span
        && step > today
        && planes(span, step) < MIN_FRAMES
    {
        let most = (span / (MIN_FRAMES as u16 - 1)).max(1);
        step = most.max(today);
        floor = true;
    }
    Ok(StepChoice {
        step,
        today,
        width,
        band,
        fallback,
        finer: if fallback { finer } else { None },
        bound,
        run,
        floor,
    })
}

/// The step the planner sets from a survey, for the column's step marker and
/// the readout's "Coherent width" row with the switch on: the calibration's
/// own step as today's, Start to End as the fill marks them.
pub(crate) fn planned(survey: &Value, marks: Option<(u16, u16)>) -> Option<u16> {
    let cal = super::measure::calibrated(survey, marks);
    let span = cal.bounds.map(|(a, b)| a.abs_diff(b));
    choose(&survey["step"]["coherent"], cal.step?, span)
        .ok()
        .map(|c| c.step)
}

/// The fill's base shutter and highlight groups (shutters, every), from its
/// exposure intent.
fn exposure(intents: &[PlanIntent]) -> Option<(u64, Vec<u64>, u16)> {
    intents.iter().find_map(|i| match i {
        PlanIntent::UseAdvice {
            shutter,
            highlight,
            ladder,
            every,
        }
        | PlanIntent::UseExposure {
            shutter,
            highlight,
            ladder,
            every,
            ..
        } => Some((
            *shutter,
            highlight.iter().chain(ladder.iter()).copied().collect(),
            *every,
        )),
        _ => None,
    })
}

/// Highlight groups at a coarser step: spaced no wider in focus than
/// `every_today` planes at today's step, so every
/// `max(1, floor(every_today x today / step))` planes. Returns the spacing
/// set, when an exposure intent with groups was changed.
pub(crate) fn group_spacing(
    choice: &StepChoice,
    every_today: u16,
    intents: &mut [PlanIntent],
) -> Option<u16> {
    if choice.step <= choice.today {
        return None;
    }
    let spaced = ((u32::from(every_today) * u32::from(choice.today)) / u32::from(choice.step))
        .clamp(1, u32::from(every_today)) as u16;
    let mut set = None;
    for i in intents.iter_mut() {
        if let PlanIntent::UseAdvice {
            highlight: Some(_),
            every,
            ..
        }
        | PlanIntent::UseExposure {
            highlight: Some(_),
            every,
            ..
        } = i
            && *every != spaced
        {
            *every = spaced;
            set = Some(spaced);
        }
    }
    set
}

/// Seconds a plan takes by the host's own timing (base groups, highlight
/// groups on every `every`-th plane, setup), when the shutter is known.
pub(crate) fn stack_seconds(
    planes: usize,
    shutter: u64,
    highlights: &[u64],
    every: u16,
    pace: Pace,
) -> Option<f64> {
    use strehl_capture::timing;
    let plane = timing::initial_plane(shutter, pace.settle_ms, pace.shots)?;
    let taking = planes.div_ceil(usize::from(every.max(1)));
    let mut total = plane.mul_f64(planes as f64) + timing::initial_setup(pace.settle_ms);
    for code in highlights {
        total += timing::highlight_group(*code, pace.shots)?.mul_f64(taking as f64);
    }
    Some(total.as_secs_f64())
}

/// Seconds of today's plan and of the planned one over `span`, by the host's
/// timing: the exposure intent's shutter (else the camera's now) and its
/// highlight groups, at `every_before` today and the intent's spacing now.
pub(crate) fn times(
    c: &StepChoice,
    spans: (u16, u16),
    intents: &[PlanIntent],
    every_before: Option<u16>,
    pace: Option<Pace>,
) -> Option<(f64, f64)> {
    let exp = exposure(intents);
    let shutter = exp
        .as_ref()
        .map(|e| e.0)
        .or(pace.and_then(|p| p.shutter_now))?;
    let (hl, every_now) = exp.as_ref().map_or((Vec::new(), 1), |e| (e.1.clone(), e.2));
    let p = pace?;
    let before = stack_seconds(
        planes(spans.0, c.today),
        shutter,
        &hl,
        every_before.unwrap_or(every_now),
        p,
    )?;
    let after = stack_seconds(planes(spans.1, c.step), shutter, &hl, every_now, p)?;
    Some((before, after))
}

/// Start and End as the plan will use them, and whose they are.
#[derive(Clone, Copy, Debug, PartialEq)]
pub(crate) struct Bounds {
    pub lo: u16,
    pub hi: u16,
    /// Per side: the owner's mark (never moved), not the calibration's own.
    pub lo_owner: bool,
    pub hi_owner: bool,
}

/// The subject's first and last in-focus surfaces, from the calibration's
/// readout, widened by half the sweep's spacing at each end (a surface may
/// lie up to that far beyond the first sweep frame that holds it in focus),
/// on the outward side of each end.
pub(crate) fn subject_ends(survey: &Value) -> Result<(f64, f64), String> {
    let d = &survey["depth"];
    let (Some(first), Some(last)) = (d["in_focus_first"].as_f64(), d["in_focus_last"].as_f64())
    else {
        return Err("the calibration did not read where the subject is in focus".into());
    };
    // No suggested Start or End means the subject reaches past the sweep on
    // that side (the command line's pairing, made explicit here so it holds
    // even if that pairing changes).
    if d["reaches_first"] == true
        || d["reaches_last"] == true
        || d["suggested_start"].as_f64().is_none()
        || d["suggested_end"].as_f64().is_none()
    {
        return Err("the subject reaches past the calibration's sweep".into());
    }
    let pos: Vec<f64> = d["per_position"]
        .as_array()
        .map(|a| a.iter().filter_map(|p| p[0].as_f64()).collect())
        .unwrap_or_default();
    // Half the sweep's spacing on the outward side of an end (the inward
    // side when the sweep has no frame beyond it).
    let half_gap = |at: f64, outward: isize| {
        let Some(i) =
            (0..pos.len()).min_by(|a, b| (pos[*a] - at).abs().total_cmp(&(pos[*b] - at).abs()))
        else {
            return 0.0;
        };
        let at_offset = |o: isize| {
            let j = i as isize + o;
            (0..pos.len() as isize)
                .contains(&j)
                .then(|| (pos[j as usize] - pos[i]).abs())
        };
        0.5 * at_offset(outward).or(at_offset(-outward)).unwrap_or(0.0)
    };
    Ok((first - half_gap(first, -1), last + half_gap(last, 1)))
}

/// The Start and End a plan at `step` needs for the engine's focus test to
/// see the subject's ends: at least [`PAST_STEPS`] steps and [`PAST_WIDTHS`]
/// widths past each, whichever is more. Never inside the given bounds.
pub(crate) fn ends(survey: &Value, step: u16, width: f64, b: Bounds) -> Result<(u16, u16), String> {
    let (first, last) = subject_ends(survey)?;
    let past = (PAST_STEPS * f64::from(step)).max(PAST_WIDTHS * width);
    let lo = (first - past).floor().clamp(0.0, 65535.0) as u16;
    let hi = (last + past).ceil().clamp(0.0, 65535.0) as u16;
    Ok((b.lo.min(lo), b.hi.max(hi)))
}

/// What the planner does with a step that differs from today's.
#[derive(Clone, Debug, PartialEq)]
pub(crate) enum Decision {
    /// Planned: today's span and the planned one (wider when the calibration
    /// widened its own bounds for the ends).
    Planned { spans: Option<(u16, u16)> },
    /// Today's plan stands; the owner's line says why.
    Kept(String),
}

/// The planned step and its groups, or today's plan unchanged (step, groups
/// and bounds) when the subject's ends would not be seen in focus at the new
/// step with the owner's marks, cannot be checked, or the planned plan would
/// not save at least [`MIN_SAVING`] of the capture time (or that cannot be
/// worked out).
pub(crate) fn decide(
    c: &StepChoice,
    survey: &Value,
    bounds: Option<Bounds>,
    intents: &mut Vec<PlanIntent>,
    every_before: Option<u16>,
    pace: Option<Pace>,
) -> Decision {
    let span = bounds.map(|b| b.hi.abs_diff(b.lo));
    if c.step == c.today {
        group_spacing(c, every_before.unwrap_or(1), intents);
        return Decision::Planned {
            spans: span.map(|s| (s, s)),
        };
    }
    let kept = |intents: &mut Vec<PlanIntent>, why: String| {
        for i in intents.iter_mut() {
            if let PlanIntent::SetStep(s) = i {
                *s = c.today;
            }
        }
        Decision::Kept(format!(
            "Step {} kept, with today's highlight groups: {why}",
            c.today
        ))
    };
    let Some(b) = bounds else {
        return kept(
            intents,
            format!(
                "the time step {} would save could not be worked out",
                c.step
            ),
        );
    };
    let mut trial = intents.clone();
    let (lo, hi) = match ends(survey, c.step, c.width, b) {
        Err(why) => {
            return kept(
                intents,
                format!(
                    "{why}, so step {} cannot be checked against the subject's ends",
                    c.step
                ),
            );
        }
        Ok((lo, hi)) if (lo != b.lo && b.lo_owner) || (hi != b.hi && b.hi_owner) => {
            for i in intents.iter_mut() {
                if let PlanIntent::SetStep(s) = i {
                    *s = c.today;
                }
            }
            return Decision::Kept(format!(
                "Step {} kept: step {} needs Start at {lo} or lower and End at {hi} or higher",
                c.today, c.step
            ));
        }
        Ok((lo, hi)) => {
            if (lo, hi) != (b.lo, b.hi) {
                for i in trial.iter_mut() {
                    if let PlanIntent::UseSubjectBounds(a, z) = i {
                        *a = lo;
                        *z = hi;
                    }
                }
            }
            (lo, hi)
        }
    };
    group_spacing(c, every_before.unwrap_or(1), &mut trial);
    let spans = (b.hi.abs_diff(b.lo), hi.abs_diff(lo));
    let saving =
        times(c, spans, &trial, every_before, pace).map(|(before, after)| 1.0 - after / before);
    if saving.is_some_and(|f| f >= MIN_SAVING) {
        *intents = trial;
        return Decision::Planned { spans: Some(spans) };
    }
    kept(
        intents,
        match saving {
            Some(_) => format!(
                "step {} would not save at least {:.0} % of the capture time",
                c.step,
                MIN_SAVING * 100.0
            ),
            None => format!(
                "the time step {} would save could not be worked out",
                c.step
            ),
        },
    )
}

/// The readout's line, in words for the capture screen: the step chosen
/// against the calibration's own, why, and the planes and minutes it saves.
/// `every_before` is the highlight groups' spacing the calibration planned.
pub(crate) fn line(
    choice: &StepChoice,
    spans: Option<(u16, u16)>,
    intents: &[PlanIntent],
    every_before: Option<u16>,
    exposure_held: bool,
    pace: Option<Pace>,
) -> String {
    let c = choice;
    let what = if c.step == c.today {
        format!("Step {} kept", c.step)
    } else {
        format!("Step {} instead of {}", c.step, c.today)
    };
    let w = c.width;
    let mut out = match (c.fallback, c.finer, &c.bound) {
        (false, _, _) => {
            format!("{what}, from how deep the finest detail stays sharp here ({w:.0} units)")
        }
        (true, Some(f), Some(Bound::FinerBand { .. })) => format!(
            "{what}: the finest detail's sharp depth could only be read roughly here ({f:.0} units), so the step is {SHARE:.1} of that"
        ),
        (true, None, Some(Bound::Today)) => {
            format!("{what}: the finest detail's sharp depth could not be read here")
        }
        (true, _, _) => format!(
            "{what}, from how deep coarser detail stays sharp here ({w:.0} units), as the finest could not be read well"
        ),
    };
    if c.run.is_some() {
        out.push_str(&format!(
            ", held to {} so the restoration can still find where each surface is sharpest",
            c.step
        ));
    }
    if c.floor {
        out.push_str(&format!(
            ", held to keep {MIN_FRAMES} base planes from Start to End"
        ));
    }
    if let Some((before, after)) = spans {
        let (new, old) = (planes(after, c.step), planes(before, c.today));
        if after > before {
            out.push_str(&format!(
                "; Start and End {} units further out so the subject's ends are seen in focus",
                after - before
            ));
        }
        out.push_str(&format!("; {new} planes instead of {old}"));
        let minutes = times(c, (before, after), intents, every_before, pace).map(|(b, a)| b - a);
        match minutes {
            Some(m) if m >= 30.0 => out.push_str(&format!(", about {:.0} minutes less", m / 60.0)),
            Some(m) if m <= -30.0 => {
                out.push_str(&format!(", about {:.0} minutes more", -m / 60.0))
            }
            Some(_) => out.push_str(", about the same time"),
            None => out.push_str(" (minutes not known: no shutter)"),
        }
    }
    if c.step > c.today {
        match exposure(intents).filter(|e| !e.1.is_empty()).map(|e| e.2) {
            Some(1) => out.push_str("; highlight groups on every plane"),
            Some(n) => out.push_str(&format!("; highlight groups every {n} planes")),
            None if exposure_held => out.push_str(
                "; the exposure is held: if it has highlight groups, space them no further apart in focus than today's",
            ),
            None => {}
        }
    }
    out
}

#[cfg(test)]
#[path = "capture-step-plan-tests.rs"]
mod tests;
