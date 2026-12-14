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
//!   signal), the step never exceeds 0.6 of the next finer band's width when
//!   that width was fitted at all, else the calibration's own step: a coarser
//!   band's width is wider, and 0.6 of it is untested.
//! - It keeps at least [`MIN_PLANES`] planes over Start to End when it is
//!   coarser than the calibration's step. That is a floor, not a guarantee of
//!   the restoration: the restoration needs 8 usable in-focus tiles, and how
//!   many a plan leaves depends on the subject's in-focus area per plane, which
//!   nothing before the render measures (the halved weevil window kept 5 at 11
//!   planes; the butterfly's every-third window kept enough at 10). The engine
//!   needs at least 7 placed frames for its depth map at all. Left for the rig
//!   check.
//! - When the step is coarser than the calibration's and highlight groups are
//!   planned, they go on every plane: at every second plane of a coarser plan a
//!   plane borrows its group from a neighbour twice as far in focus, which lost
//!   2.5 % of mid-band detail at glints and drew a crenellated fringe on the
//!   scarab (review of lane step-thin, section 3); on every plane it was 0.994.
//!
//! Off, nothing here is called and the fill is exactly `measure::fill_with`.
use serde_json::Value;

use super::plan::PlanIntent;

/// The step's share of the measured width.
pub(crate) const SHARE: f64 = 0.6;
/// The fewest planes over Start to End a coarser step may leave.
pub(crate) const MIN_PLANES: usize = 16;

/// What the plan's time is estimated from: the plan's settle, the shots a
/// plane, and the camera's shutter now (used when the fill sets none).
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub(crate) struct Pace {
    pub settle_ms: u32,
    pub shots: u64,
    pub shutter_now: Option<u64>,
}

/// What held the step below 0.6 of the width it was read from.
#[derive(Clone, Debug, PartialEq)]
pub(crate) enum Bound {
    /// 0.6 of the next finer band's width (the band used was a fallback).
    FinerBand { width: f64 },
    /// The calibration's own step (a fallback with no finer width known).
    Today,
    /// At least [`MIN_PLANES`] planes over Start to End.
    Planes,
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
    /// The finest band had too little signal: `band` is a coarser one.
    pub fallback: bool,
    pub bound: Option<Bound>,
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
    if fallback {
        match coherent["bands"][band + 1]["width"]
            .as_f64()
            .filter(|w| *w > 0.0)
        {
            Some(finer) => {
                if step > share(finer) {
                    step = share(finer);
                    bound = Some(Bound::FinerBand { width: finer });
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
    if let Some(span) = span
        && step > today
        && planes(span, step) < MIN_PLANES
    {
        let most = (span / (MIN_PLANES as u16 - 1)).max(1);
        step = most.max(today);
        bound = Some(Bound::Planes);
    }
    Ok(StepChoice {
        step,
        today,
        width,
        band,
        fallback,
        bound,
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

/// Highlight groups on every plane when the step is coarser than today's:
/// true when an exposure intent's groups were moved from every second plane.
pub(crate) fn every_plane(choice: &StepChoice, intents: &mut [PlanIntent]) -> bool {
    if choice.step <= choice.today {
        return false;
    }
    let mut moved = false;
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
            && *every > 1
        {
            *every = 1;
            moved = true;
        }
    }
    moved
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
    let mut why = format!(
        "{:.1} of the depth this subject's finest detail stays sharp over ({:.0} units, measured)",
        SHARE, c.width
    );
    if c.fallback {
        why.push_str("; the finest detail had too little signal to measure");
    }
    match &c.bound {
        Some(Bound::FinerBand { width }) => why.push_str(&format!(
            ", so held to {SHARE:.1} of its rough width ({width:.0} units)"
        )),
        Some(Bound::Today) => why.push_str(", so held to the calibration's step"),
        Some(Bound::Planes) => why.push_str(&format!(", held to keep {MIN_PLANES} planes")),
        None => {}
    }
    let mut out = format!("{what}: {why}");
    if let Some(span) = span {
        let (new, old) = (planes(span, c.step), planes(span, c.today));
        out.push_str(&format!("; {new} planes instead of {old}"));
        let exp = exposure(intents);
        let shutter = exp
            .as_ref()
            .map(|e| e.0)
            .or(pace.and_then(|p| p.shutter_now));
        let (hl, every_now) = exp.as_ref().map_or((Vec::new(), 1), |e| (e.1.clone(), e.2));
        let minutes = pace.zip(shutter).and_then(|(p, sh)| {
            let after = stack_seconds(new, sh, &hl, every_now, p)?;
            let before = stack_seconds(old, sh, &hl, every_before.unwrap_or(every_now), p)?;
            Some(before - after)
        });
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
        if exp_has_highlights(intents) {
            out.push_str("; highlight groups on every plane");
        } else if exposure_held {
            out.push_str(
                "; the exposure is held: if it has highlight groups, put them on every plane",
            );
        }
    }
    out
}

fn exp_has_highlights(intents: &[PlanIntent]) -> bool {
    exposure(intents).is_some_and(|e| !e.1.is_empty())
}

#[cfg(test)]
#[path = "capture-step-plan-tests.rs"]
mod tests;
