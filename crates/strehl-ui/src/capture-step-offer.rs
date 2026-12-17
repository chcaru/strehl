//! The measured step, offered (lane step-offer; the owner's yes of
//! 2026-12-16 after rig night 7 and its review): "Offer the measured step as
//! an option in Capture, off by default (calibration proposes the step; the
//! owner accepts or keeps their own)".
//!
//! - The option is one switch in Capture's Depth step, saved in its own file
//!   beside `capture.json` (`capture-step-offer.json`, `{"offer": true}`),
//!   written only when the owner turns it on or off. A missing file is off.
//!   Off, nothing here runs: the calibration measures, fills and shows what
//!   it did before, and no file is written.
//! - On, the calibration's survey also measures the finest detail's
//!   through-focus width (`strehl survey --coherent-width`, about 25 more
//!   decodes on this PC; no more frames on the camera), and the planner of
//!   C2 (`capture-step-plan.rs`: its step, its guards and its 10 % rule) works
//!   out the step that width allows. The calibration still fills its own
//!   step, as before; the measured step is only offered, as a line under the
//!   step table with "Use step N" and "Keep mine".
//! - Use: the step, Start and End moved out where the planner needs the
//!   subject's ends seen in focus (never in), and highlight groups spaced no
//!   wider in focus than now. The step is then the owner's (held, rule 2), an
//!   ordinary step value: a later calibration does not replace it and offers
//!   again. Keep: the line goes until the next calibration.
//! - No width, or one the planner cannot use (too shallow, too little saved,
//!   ends the owner's marks hold in): no line; the step field as today.
//! - With C2's own switch on (`capture-plan.json` `plan.step` =
//!   `coherent-width`) the planner already sets the step and nothing is
//!   offered.
use std::path::{Path, PathBuf};
use std::time::SystemTime;

use serde::{Deserialize, Serialize};
use serde_json::Value;

use super::measure::{self, Held};
use super::plan::PlanIntent;
use super::plan_settings::PlanSettings;
use super::step_plan::{self, Decision, Pace};
use crate::capture_client::Snapshot;

/// The file beside `capture.json`.
pub(crate) const FILE: &str = "capture-step-offer.json";

/// The owner's switch.
#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub(crate) struct Setting {
    /// Offer the measured step after a calibration.
    pub offer: bool,
    /// Fields this desktop does not know, kept by a save.
    #[serde(flatten)]
    pub other: serde_json::Map<String, Value>,
}

impl Setting {
    pub fn path(capture_json: &Path) -> PathBuf {
        capture_json.with_file_name(FILE)
    }
    /// The setting at `path`: off when there is no file; an error names a
    /// file that cannot be read (and the option is off).
    pub fn load(path: &Path) -> (Self, Option<String>) {
        match std::fs::read(path) {
            Err(e) if e.kind() == std::io::ErrorKind::NotFound => (Self::default(), None),
            Err(e) => (Self::default(), Some(format!("{}: {e}", path.display()))),
            Ok(bytes) => match serde_json::from_slice::<Self>(&bytes) {
                Ok(s) => (s, None),
                Err(e) => (
                    Self::default(),
                    Some(format!(
                        "{}: {e}; the measured step is not offered",
                        path.display()
                    )),
                ),
            },
        }
    }
    pub fn save(&self, path: &Path) -> anyhow::Result<()> {
        if let Some(dir) = path.parent() {
            std::fs::create_dir_all(dir)?;
        }
        std::fs::write(path, serde_json::to_vec_pretty(self)?)?;
        Ok(())
    }
}

/// What the owner said to an offer.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
#[serde(rename_all = "snake_case")]
pub(crate) enum Answer {
    Used,
    Kept,
}

/// A finished calibration's measured step and the Start and End it needs.
#[derive(Clone, Debug, PartialEq)]
pub(crate) struct Offer {
    pub step: u16,
    /// Low, high: where the planner needs Start and End at this step.
    pub bounds: (u16, u16),
    /// The calibration it came from (its finish).
    pub pass: Option<SystemTime>,
    pub answer: Option<Answer>,
}

impl Offer {
    pub fn public(&self) -> Value {
        serde_json::json!({"step": self.step, "bounds": [self.bounds.0, self.bounds.1],
            "answer": self.answer})
    }
}

/// The measured step a calibration's survey allows, as C2's planner works it
/// out with its switch on (its step, guards and 10 % rule, and its Start and
/// End), against the calibration's own fill with the planner's switches as
/// they are. The owner's step is not a reason to offer nothing: the step is
/// worked out as if it were not held. `Err` says why there is none.
pub(crate) fn measured_step(
    survey: &Value,
    held: Held,
    marks: Option<(u16, u16)>,
    body: Option<measure::BodyFirstFill>,
    switches: &PlanSettings,
    rule: Option<&Result<super::exposure_rule::Choice, String>>,
    pace: Option<Pace>,
) -> Result<(u16, (u16, u16)), String> {
    let held = Held {
        step: false,
        ..held
    };
    let (mut intents, _, _) = measure::plan_fill(survey, held, marks, body, switches, rule, pace);
    let mut why = Vec::new();
    let Some((choice, bounds)) = measure::plan_step(survey, held, marks, &mut intents, &mut why)
    else {
        return Err(why
            .pop()
            .unwrap_or_else(|| "the calibration measured no step".into()));
    };
    let every_before = intents.iter().find_map(|i| match i {
        PlanIntent::UseAdvice { every, .. } | PlanIntent::UseExposure { every, .. } => Some(*every),
        _ => None,
    });
    match step_plan::decide(&choice, survey, bounds, &mut intents, every_before, pace) {
        Decision::Kept(why) => Err(why),
        Decision::Planned { .. } => {
            let ends = intents
                .iter()
                .find_map(|i| match i {
                    PlanIntent::UseSubjectBounds(lo, hi) => Some((*lo, *hi)),
                    _ => None,
                })
                .or(bounds.map(|b| (b.lo, b.hi)))
                .ok_or("the calibration gave no Start and End")?;
            Ok((choice.step, ends))
        }
    }
}

/// Whether the line asks or says the offer is in use.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
#[serde(rename_all = "snake_case")]
pub(crate) enum State {
    Suggested,
    InUse,
}

/// The line under the step table.
#[derive(Clone, Debug, PartialEq, Serialize)]
pub(crate) struct View {
    pub state: State,
    pub line: String,
    /// The two actions' words.
    #[serde(rename = "use")]
    pub use_label: String,
    pub keep: String,
    pub step: u16,
    /// Start and End as Use leaves them (low, high).
    pub bounds: (u16, u16),
    /// Where the planner needs them at the measured step (low, high).
    pub ends: (u16, u16),
    pub planes: usize,
    pub planes_now: usize,
}

/// The option and its line, for the Depth step.
#[derive(Clone, Debug, Default, PartialEq)]
pub(crate) struct Shown {
    pub on: bool,
    pub view: Option<View>,
}

/// What Use sends: Start and End (moved out only), the step, and the
/// highlight groups' spacing.
#[derive(Clone, Debug, PartialEq)]
pub(crate) struct Change {
    pub bounds: Option<(u16, u16)>,
    /// Where the planner needs Start and End (moved with the aperture).
    pub ends: (u16, u16),
    pub step: u16,
    pub every: Option<u16>,
    pub planes: usize,
    pub planes_now: usize,
    /// Seconds now and after, by the host's timing.
    pub seconds: Option<(f64, f64)>,
}

/// Highlight groups at a coarser step, spaced no wider in focus than now
/// (C2's rule: `max(1, floor(every x now / step))`); a finer step keeps them.
pub(crate) fn spaced(every: u16, now: u16, step: u16) -> u16 {
    if step <= now {
        return every;
    }
    ((u32::from(every) * u32::from(now)) / u32::from(step)).clamp(1, u32::from(every.max(1))) as u16
}

/// What Use would change against the plan the host holds now, with the
/// offer's bounds moved by `units` (the focus offset between the
/// calibration's aperture and the camera's now). `None` without a plan.
pub(crate) fn change(offer: &Offer, s: &Snapshot, units: f64) -> Option<Change> {
    let plan = s.host.plan.as_ref()?;
    let shift = |p: u16| {
        if units.abs() >= 0.5 {
            super::focus_offsets::shift(p, units)
        } else {
            p
        }
    };
    let (lo, hi) = (shift(offer.bounds.0), shift(offer.bounds.1));
    let now = (plan.start.min(plan.end), plan.start.max(plan.end));
    let target = if s.host.bounds_set() {
        (now.0.min(lo), now.1.max(hi))
    } else {
        (lo, hi)
    };
    let step_now = plan.step.max(1);
    let planes_now = super::plan::plane_count(now.0, now.1, step_now);
    let planes = super::plan::plane_count(target.0, target.1, offer.step);
    let h = plan.highlight;
    let every = h
        .map(|h| spaced(h.every, step_now, offer.step))
        .filter(|e| h.is_some_and(|h| h.every != *e));
    let seconds = s
        .host
        .exposure
        .as_ref()
        .and_then(|e| e.shutter)
        .and_then(|shutter| {
            let pace = super::step_plan_pace(s);
            let groups: Vec<u64> = h.map(|h| h.shutters().collect()).unwrap_or_default();
            let every_now = h.map_or(1, |h| h.every);
            let before = step_plan::stack_seconds(planes_now, shutter, &groups, every_now, pace)?;
            let after = step_plan::stack_seconds(
                planes,
                shutter,
                &groups,
                every.unwrap_or(every_now),
                pace,
            )?;
            Some((before, after))
        });
    Some(Change {
        bounds: (!s.host.bounds_set() || target != now).then_some(target),
        ends: (lo, hi),
        step: offer.step,
        every,
        planes,
        planes_now,
        seconds,
    })
}

/// The line, or none: an offer the owner kept their own against, or one
/// finer than the plan's step, has none; one in use is said as such; else
/// what Use would change and, past `edge` (the coarsest step the table's
/// rule keeps all the detail at, `guide::detail_edge`; `None` without a
/// sharp depth), what it can cost.
pub(crate) fn view(offer: &Offer, s: &Snapshot, units: f64, edge: Option<u16>) -> Option<View> {
    if offer.answer == Some(Answer::Kept) {
        return None;
    }
    let c = change(offer, s, units)?;
    let step_now = s.host.plan.as_ref()?.step.max(1);
    let target = c.bounds.unwrap_or_else(|| {
        let (a, b) = s.host.plan_bounds();
        (a.min(b), a.max(b))
    });
    let use_label = format!("Use step {}", offer.step);
    let keep = "Keep mine".to_owned();
    if step_now == offer.step && c.bounds.is_none() && c.every.is_none() {
        return Some(View {
            state: State::InUse,
            line: format!("Step {} from the measured depth.", offer.step),
            use_label: format!("Step {}", offer.step),
            keep,
            step: offer.step,
            bounds: target,
            ends: c.ends,
            planes: c.planes,
            planes_now: c.planes_now,
        });
    }
    // A measured step finer than the owner's is not offered: the offer is a
    // coarser step, or the same step with the ends it needs.
    if offer.step < step_now {
        return None;
    }
    let mut line = format!("Step {} still covers the measured depth", offer.step);
    let mut parts = Vec::new();
    if c.planes != c.planes_now {
        parts.push(format!("{} planes instead of {}", c.planes, c.planes_now));
    }
    if let Some((lo, hi)) = c.bounds {
        let (a, b) = s.host.plan_bounds();
        let span_now = if s.host.bounds_set() {
            a.abs_diff(b)
        } else {
            0
        };
        let wider = hi.abs_diff(lo).saturating_sub(span_now);
        if s.host.bounds_set() && wider > 0 {
            parts.push(format!(
                "Start and End {wider} units further out so the subject's ends are seen in focus"
            ));
        } else if !s.host.bounds_set() {
            parts.push(format!(
                "Start {} and End {}",
                super::style::focus_units(lo),
                super::style::focus_units(hi)
            ));
        }
    }
    match c.every {
        Some(1) => parts.push("highlight groups on every plane".into()),
        Some(n) => parts.push(format!("highlight groups every {n} planes")),
        None => {}
    }
    let minutes = |s: f64| match (s / 60.0).round().max(1.0) as u64 {
        1 => "about 1 minute".to_owned(),
        n => format!("about {n} minutes"),
    };
    match c.seconds.map(|(before, after)| before - after) {
        Some(m) if m >= 30.0 => parts.push(format!("{} less", minutes(m))),
        Some(m) if m <= -30.0 => parts.push(format!("{} more", minutes(-m))),
        Some(_) => parts.push("about the same time".into()),
        None => {}
    }
    if !parts.is_empty() {
        line.push_str(": ");
        line.push_str(&parts.join(", "));
    }
    line.push('.');
    // The trade, against the table's own rule (`guide::detail_edge`, the
    // steps it does not mark): said only when the step is past it.
    if offer.step > step_now {
        match edge {
            Some(e) if offer.step > e => line.push_str(&format!(
                " It is coarser than the steps that keep all the detail (up to {e} here) and can cost a little fine detail in the brightest areas."
            )),
            Some(_) => {}
            None => line.push_str(
                " It is coarser than the plan's step and can cost a little fine detail in the brightest areas.",
            ),
        }
    }
    Some(View {
        state: State::Suggested,
        line,
        use_label,
        keep,
        step: offer.step,
        bounds: target,
        ends: c.ends,
        planes: c.planes,
        planes_now: c.planes_now,
    })
}

/// What Use queues, in the order a calibration's fill sends its values:
/// Start and End, the step, then the highlight groups' spacing.
pub(crate) fn intents(c: &Change) -> Vec<PlanIntent> {
    let mut out = Vec::new();
    if let Some((lo, hi)) = c.bounds {
        out.push(PlanIntent::UseSubjectBounds(lo, hi));
    }
    out.push(PlanIntent::SetStep(c.step));
    if let Some(every) = c.every {
        out.push(PlanIntent::SetHighlightEvery(every));
    }
    out
}

#[cfg(test)]
#[path = "capture-step-offer-unit-tests.rs"]
mod tests;
