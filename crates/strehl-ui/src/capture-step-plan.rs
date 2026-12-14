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
//! - A coarser step than the calibration's keeps at least [`MIN_PLANES`] (20)
//!   base planes from Start to End. That is a floor, not a guarantee of the
//!   restoration: it needs 8 usable in-focus tiles, and how many a plan leaves
//!   depends on the subject's in-focus area per plane, which nothing before the
//!   render measures. The one failing case, the halved weevil window, kept 5
//!   from 11 planes (about 0.45 a plane, so about 18 planes for 8); 20 sits
//!   above it. The engine needs 7 placed frames for its depth map at all. Left
//!   for the rig check.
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
/// The fewest base planes from Start to End a coarser step may leave.
pub(crate) const MIN_PLANES: usize = 20;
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
    /// Held to keep [`MIN_PLANES`] base planes from Start to End.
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
    let mut floor = false;
    if let Some(span) = span
        && step > today
        && planes(span, step) < MIN_PLANES
    {
        let most = (span / (MIN_PLANES as u16 - 1)).max(1);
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
    span: u16,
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
        planes(span, c.today),
        shutter,
        &hl,
        every_before.unwrap_or(every_now),
        p,
    )?;
    let after = stack_seconds(planes(span, c.step), shutter, &hl, every_now, p)?;
    Some((before, after))
}

/// The planned step and its groups, or today's plan unchanged when the
/// planned one would not save at least [`MIN_SAVING`] of the capture time
/// (or that cannot be worked out). Returns the owner's line when today's
/// plan stands; then `intents` are left as the calibration filled them
/// except the step, which is put back to today's.
pub(crate) fn decide(
    c: &StepChoice,
    span: Option<u16>,
    intents: &mut Vec<PlanIntent>,
    every_before: Option<u16>,
    pace: Option<Pace>,
) -> Option<String> {
    if c.step == c.today {
        group_spacing(c, every_before.unwrap_or(1), intents);
        return None;
    }
    let mut trial = intents.clone();
    group_spacing(c, every_before.unwrap_or(1), &mut trial);
    let saving = span
        .and_then(|span| times(c, span, &trial, every_before, pace))
        .map(|(before, after)| 1.0 - after / before);
    if saving.is_some_and(|f| f >= MIN_SAVING) {
        *intents = trial;
        return None;
    }
    for i in intents.iter_mut() {
        if let PlanIntent::SetStep(s) = i {
            *s = c.today;
        }
    }
    Some(match saving {
        Some(_) => format!(
            "Step {} kept, with today's highlight groups: step {} would not save at least {:.0} % of the capture time",
            c.today,
            c.step,
            MIN_SAVING * 100.0
        ),
        None => format!(
            "Step {} kept, with today's highlight groups: the time step {} would save could not be worked out",
            c.today, c.step
        ),
    })
}

/// The readout's line, in words for the capture screen: the step chosen
/// against the calibration's own, why, and the planes and minutes it saves.
/// `every_before` is the highlight groups' spacing the calibration planned.
pub(crate) fn line(
    choice: &StepChoice,
    span: Option<u16>,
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
    if c.floor {
        out.push_str(&format!(
            ", held to keep {MIN_PLANES} base planes from Start to End"
        ));
    }
    if let Some(span) = span {
        let (new, old) = (planes(span, c.step), planes(span, c.today));
        out.push_str(&format!("; {new} planes instead of {old}"));
        let minutes = times(c, span, intents, every_before, pace).map(|(b, a)| b - a);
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
