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
//! - Use is the owner setting values by hand, nothing more (root's ruling
//!   after the review): the step, Start and End moved out where the planner
//!   needs the subject's ends seen in focus (never in, inside the lens's
//!   travel), and highlight groups spaced no wider in focus, each listed in
//!   the line and each held as the owner's own (rule 2), as a hand edit is.
//!   A later calibration does not move them. "In use" only after Use, while
//!   the plan still is the offer; Accept all takes the calibration's values
//!   and ends it. Keep: the line goes until the next calibration.
//! - No width, a width the planner cannot use (too shallow, too little
//!   saved), a stale calibration, or nothing to change: no line; the step
//!   field as today. Marks set by hand are not narrowed; the offer may move
//!   them out, with Use.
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

/// A finished calibration's measured step, the Start and End it needs and
/// the highlight groups' spacing at it.
#[derive(Clone, Debug, PartialEq)]
pub(crate) struct Offer {
    pub step: u16,
    /// Low, high: where the planner needs Start and End at this step.
    pub bounds: (u16, u16),
    /// The calibration's own step (the planner's "today").
    pub today: u16,
    /// The groups' spacing the planner set at this step (C2's rule against
    /// the calibration's step and spacing); `None` when the calibration
    /// planned no groups (the host's are then spaced from `today`).
    pub every: Option<u16>,
    /// The calibration it came from (its finish).
    pub pass: Option<SystemTime>,
    pub answer: Option<Answer>,
}

impl Offer {
    pub fn public(&self) -> Value {
        serde_json::json!({"step": self.step, "bounds": [self.bounds.0, self.bounds.1],
            "today": self.today, "every": self.every, "answer": self.answer})
    }
}

/// The measured step a calibration's survey allows, as C2's planner works it
/// out with its switch on (its step, guards and 10 % rule, its Start and End
/// and its groups' spacing), against the calibration's own fill with the
/// planner's switches as they are. The owner's step is not a reason to offer
/// nothing: the step is worked out as if it were not held. Marks the owner
/// set by hand are not a reason either (review D9): the offer may move them
/// out, never in, and only with Use. `Err` says why there is none.
pub(crate) fn measured_step(
    survey: &Value,
    held: Held,
    marks: Option<(u16, u16)>,
    body: Option<measure::BodyFirstFill>,
    switches: &PlanSettings,
    rule: Option<&Result<super::exposure_rule::Choice, String>>,
    pace: Option<Pace>,
) -> Result<Offer, String> {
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
    // The owner's marks are moved out only with the owner's Use.
    let bounds = bounds.map(|b| step_plan::Bounds {
        lo_owner: false,
        hi_owner: false,
        ..b
    });
    let every_of = |intents: &[PlanIntent]| {
        intents.iter().find_map(|i| match i {
            PlanIntent::UseAdvice {
                highlight: Some(_),
                every,
                ..
            }
            | PlanIntent::UseExposure {
                highlight: Some(_),
                every,
                ..
            } => Some(*every),
            _ => None,
        })
    };
    let every_before = intents.iter().find_map(|i| match i {
        PlanIntent::UseAdvice { every, .. } | PlanIntent::UseExposure { every, .. } => Some(*every),
        _ => None,
    });
    match step_plan::decide(&choice, survey, bounds, &mut intents, every_before, pace) {
        Decision::Kept(why) => Err(why),
        Decision::Planned { spans } => {
            let ends = match (spans, bounds) {
                // Widened for the subject's ends (`decide` moved only the
                // calibration's own bounds in its intents; with the owner's
                // marks the ends are worked out here the same way).
                (Some(_), Some(b)) if choice.step != choice.today => {
                    step_plan::ends(survey, choice.step, choice.width, b).unwrap_or((b.lo, b.hi))
                }
                _ => intents
                    .iter()
                    .find_map(|i| match i {
                        PlanIntent::UseSubjectBounds(lo, hi) => Some((*lo, *hi)),
                        _ => None,
                    })
                    .or(bounds.map(|b| (b.lo, b.hi)))
                    .ok_or("the calibration gave no Start and End")?,
            };
            Ok(Offer {
                step: choice.step,
                bounds: ends,
                today: choice.today,
                every: every_of(&intents),
                pass: None,
                answer: None,
            })
        }
    }
}

/// Whether the line offers the step or says the owner's Use is in force.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
#[serde(rename_all = "snake_case")]
pub(crate) enum State {
    Offered,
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
    /// While a Use's groups' spacing stands (review round 2, R1): the plan's
    /// spacing and the one Accept all puts back, for the review card.
    pub spacing: Option<(u16, u16)>,
}

/// What ending a Use puts back that the calibration's values do not name
/// (review round 2, R1): the groups' spacing the plan had before Use, and
/// whether Use took the exposure hold (not one the owner held by hand).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) struct Restore {
    pub every: u16,
    pub took_exposure: bool,
}

/// What Use sends: Start and End (moved out only), the step, and the
/// highlight groups' spacing; each is then held as the owner's own.
#[derive(Clone, Debug, PartialEq)]
pub(crate) struct Change {
    pub bounds: Option<(u16, u16)>,
    /// Where the planner needs Start and End (moved with the aperture,
    /// inside the lens's travel).
    pub ends: (u16, u16),
    /// The same before the lens's travel: an end the travel stops short of
    /// what the planner needs differs here (review round 2, R3).
    pub wanted: (u16, u16),
    pub step: u16,
    pub every: Option<u16>,
    pub planes: usize,
    pub planes_now: usize,
    /// Seconds now and after, by the host's timing.
    pub seconds: Option<(f64, f64)>,
}

/// Highlight groups at a coarser step, spaced no wider in focus than at
/// `now` (C2's rule: `max(1, floor(every x now / step))`); a finer step keeps
/// them.
pub(crate) fn spaced(every: u16, now: u16, step: u16) -> u16 {
    if step <= now {
        return every;
    }
    ((u32::from(every) * u32::from(now)) / u32::from(step)).clamp(1, u32::from(every.max(1))) as u16
}

/// What Use would change against the plan the host holds now, with the
/// offer's bounds moved by `units` (the focus offset between the
/// calibration's aperture and the camera's now) and kept inside the lens's
/// travel. The marks are never moved in. `None` without a plan.
pub(crate) fn change(offer: &Offer, s: &Snapshot, units: f64) -> Option<Change> {
    let plan = s.host.plan.as_ref()?;
    let shift = |p: u16| {
        if units.abs() >= 0.5 {
            super::focus_offsets::shift(p, units)
        } else {
            p
        }
    };
    let (near, far) = s.host.lens_travel.range();
    let (first, last) = (near.min(far), near.max(far));
    let travel = |p: u16| p.clamp(first, last);
    let wanted = (shift(offer.bounds.0), shift(offer.bounds.1));
    let (lo, hi) = (travel(wanted.0), travel(wanted.1));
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
    // The spacing the planner set at the measured step, else the host's
    // groups spaced from the calibration's step: denser only, never sparser.
    let every = h.and_then(|h| {
        let wanted = offer
            .every
            .unwrap_or_else(|| spaced(h.every, offer.today.max(1), offer.step));
        (wanted < h.every).then_some(wanted)
    });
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
        wanted,
        step: offer.step,
        every,
        planes,
        planes_now,
        seconds,
    })
}

/// The line, or none. None when the owner kept their own, when the measured
/// step is finer than the plan's, or when nothing would change and the owner
/// did not press Use (a plan equal to the offer by hand is just a plan).
/// "In use" only after Use, while the plan still is the offer. Else what Use
/// would change, each end by its own move, and, past `edge` (the coarsest
/// step the table's rule keeps all the detail at, `guide::detail_edge`;
/// `None` without a sharp depth), what it can cost.
pub(crate) fn view(offer: &Offer, s: &Snapshot, units: f64, edge: Option<u16>) -> Option<View> {
    if offer.answer == Some(Answer::Kept) {
        return None;
    }
    let c = change(offer, s, units)?;
    let plan = s.host.plan.as_ref()?;
    let step_now = plan.step.max(1);
    let target = c
        .bounds
        .unwrap_or((plan.start.min(plan.end), plan.start.max(plan.end)));
    let view = |state, line, use_label| View {
        state,
        line,
        use_label,
        keep: "Keep mine".to_owned(),
        step: offer.step,
        bounds: target,
        ends: c.ends,
        planes: c.planes,
        planes_now: c.planes_now,
    };
    if step_now == offer.step && c.bounds.is_none() && c.every.is_none() {
        return (offer.answer == Some(Answer::Used)).then(|| {
            view(
                State::InUse,
                format!("Step {} from the measured depth.", offer.step),
                format!("Step {}", offer.step),
            )
        });
    }
    // A measured step finer than the owner's is not offered: the offer is a
    // coarser step, or the same step with the ends or groups it needs.
    if offer.step < step_now {
        return None;
    }
    let mut line = format!("Step {} still covers the measured depth", offer.step);
    let mut parts = Vec::new();
    if c.planes != c.planes_now {
        parts.push(format!("{} planes instead of {}", c.planes, c.planes_now));
    }
    if s.host.bounds_set() {
        // Each mark by its own move (Start may be the higher one), against
        // the move it needs before the lens's travel.
        let now = (plan.start.min(plan.end), plan.start.max(plan.end));
        let full = (now.0.min(c.wanted.0), now.1.max(c.wanted.1));
        let low = (now.0 - target.0, now.0 - full.0);
        let high = (target.1 - now.1, full.1 - now.1);
        let (start, end) = if plan.start <= plan.end {
            (low, high)
        } else {
            (high, low)
        };
        let short = start.0 < start.1 || end.0 < end.1;
        let mark = |name: &str, (got, need): (u16, u16)| match (got, need) {
            (0, 0) => None,
            (g, n) if g == n => Some(format!("{name} {g} units further out")),
            (0, n) => Some(format!(
                "{name} cannot move the {n} units out it needs, as the lens's travel ends there"
            )),
            (g, n) => Some(format!(
                "{name} {g} of the {n} units further out it needs, as the lens's travel ends there"
            )),
        };
        let seen = "so the subject's ends are seen in focus";
        parts.push(match (mark("Start", start), mark("End", end)) {
            (None, None) => "Start and End stay where they are".to_owned(),
            (Some(a), None) | (None, Some(a)) if !short => format!("{a} {seen}"),
            (Some(a), None) | (None, Some(a)) => a,
            (Some(_), Some(_)) if !short => format!(
                "Start {} and End {} units further out {seen}",
                start.0, end.0
            ),
            (Some(a), Some(b)) => format!("{a}, {b}"),
        });
    } else {
        parts.push(format!(
            "Start {} and End {}",
            super::style::focus_units(target.0),
            super::style::focus_units(target.1)
        ));
    }
    match c.every {
        // Root's ruling on (a): Use then holds the exposure as the owner's.
        Some(1) => {
            parts.push("highlight groups on every plane; the exposure is then kept as yours".into())
        }
        Some(n) => parts.push(format!(
            "highlight groups every {n} planes; the exposure is then kept as yours"
        )),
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
    line.push_str(": ");
    line.push_str(&parts.join(", "));
    line.push('.');
    // The trade, against the table's own rule (`guide::detail_edge`, the
    // steps it does not mark): said only when the step is past it.
    if offer.step > step_now {
        match edge {
            Some(e) if offer.step > e => line.push_str(&format!(
                " It is coarser than the steps that keep all the detail (up to {e} here) and can cost a little fine detail, most in the brightest areas."
            )),
            Some(_) => {}
            None => line.push_str(
                " It is coarser than the plan's step and can cost a little fine detail, most in the brightest areas.",
            ),
        }
    }
    Some(view(
        State::Offered,
        line,
        format!("Use step {}", offer.step),
    ))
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
