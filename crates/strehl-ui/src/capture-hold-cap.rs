//! Lane cap-words (rig day 10, step 7): the words for a heating hold's
//! time limit, its cap, on this desktop.
//!
//! - **Before Start**, one line when the hold this capture would use reaches
//!   its cap before the plan's end: when it is released and during which
//!   plane. The time is this desktop's own estimate of the stack, the one
//!   the plan view's "min" and "Ends about" show (`capture-plan.rs`,
//!   `stack_seconds_at` and `seconds_to_end`), laid out plane by plane. The
//!   host's own line used a shorter per-plane time and gave none for day
//!   10's fifth stack, which ran 5.3 min past the cap.
//! - **At the cap**, "Heating released" says the cap released it, and from
//!   which plane the stack is not held (the run's journal,
//!   `hold_marked` with reason `cap`).
//!
//! Words only: when the cap acts, the hold's states and what the host is
//! asked are unchanged. `STREHL_CAP_WORDS=off` gives the words as before.
use super::{Active, View};
use crate::capture_client::Snapshot;

/// The switch: only `off` (trimmed, any case) gives the words as before.
pub(crate) const CAP_WORDS_ENV: &str = "STREHL_CAP_WORDS";
pub(crate) fn cap_words_off(value: Option<&str>) -> bool {
    value.is_some_and(|v| v.trim().eq_ignore_ascii_case("off"))
}
pub(crate) fn cap_words_on() -> bool {
    !cap_words_off(std::env::var(CAP_WORDS_ENV).ok().as_deref())
}

/// The stack as this desktop estimates it, from Start: the time before the
/// holds go on (the camera's warm-up wait, the light's warm-up), the time
/// from the holds to the first plane beyond any settle (the first move),
/// and each plane's time in order (its exposures, its highlight groups, its
/// share of the sentinel visits).
#[derive(Clone, Debug, PartialEq)]
pub(crate) struct StackTimes {
    pub before_s: f64,
    pub setup_s: f64,
    pub planes_s: Vec<f64>,
}

/// The hold a capture would take, and its cap.
#[derive(Clone, Copy, Debug, PartialEq)]
pub(crate) enum CapHold {
    /// Held already (kept for the next stack, or a stand): its cap is fixed,
    /// counted from its first hold-on; it settles until `settle_until_ms`.
    Standing {
        cap_ms: u64,
        settle_until_ms: Option<u64>,
    },
    /// Put on when the capture starts: its cap counts from then, its settle
    /// (`settle_s`) inside it.
    Fresh { settle_s: u64, max_minutes: u64 },
}

/// Where the cap falls in the plan.
#[derive(Clone, Copy, Debug, PartialEq)]
pub(crate) struct CapFall {
    /// The clock time of the cap (ms since the epoch).
    pub cap_ms: u64,
    /// The plane being taken at the cap, from 1; 0 when the cap comes before
    /// the first plane.
    pub plane: usize,
}

/// Where `hold`'s cap falls when the stack `times` starts at `now_ms`, or
/// `None` when the plan ends inside the cap (a plan that ends exactly at the
/// cap ends inside it).
pub(crate) fn cap_fall(now_ms: u64, times: &StackTimes, hold: CapHold) -> Option<CapFall> {
    let ms = |s: f64| (s.max(0.0) * 1000.0).round() as u64;
    let before = now_ms + ms(times.before_s);
    let (cap_ms, first_ms) = match hold {
        CapHold::Standing {
            cap_ms,
            settle_until_ms,
        } => (
            cap_ms,
            before.max(settle_until_ms.unwrap_or(0)) + ms(times.setup_s),
        ),
        CapHold::Fresh {
            settle_s,
            max_minutes,
        } => (
            before + max_minutes * 60_000,
            before + settle_s * 1000 + ms(times.setup_s),
        ),
    };
    if cap_ms < first_ms {
        return Some(CapFall { cap_ms, plane: 0 });
    }
    let mut end = first_ms as f64;
    for (i, s) in times.planes_s.iter().enumerate() {
        end += s.max(0.0) * 1000.0;
        if end.round() as u64 > cap_ms {
            return Some(CapFall {
                cap_ms,
                plane: i + 1,
            });
        }
    }
    None
}

/// This desktop's estimate of the plan's stack, plane by plane, from the
/// same parts as its "min" figure (`capture-plan.rs`, `stack_seconds_at`)
/// and its end time (`seconds_to_end`). `None` when the shutter or the plan
/// is not known.
pub(crate) fn stack_times(s: &Snapshot) -> Option<StackTimes> {
    use strehl_capture::timing;
    let plan = s.host.plan.as_ref()?;
    if !s.host.bounds_set() {
        return None;
    }
    let shutter = s.host.exposure.as_ref()?.shutter?;
    let (start, end) = s.host.plan_bounds();
    let planes = super::super::plan::plane_count(start, end, plan.step);
    let plane = timing::initial_plane(shutter, plan.settle_ms, s.host.shots())?.as_secs_f64();
    let group = plan
        .highlight
        .as_ref()
        .and_then(|h| {
            h.shutters()
                .map(|t| timing::highlight_group(t, u64::from(h.shots)))
                .sum::<Option<std::time::Duration>>()
        })
        .map(|d| d.as_secs_f64());
    let (wait, sentinels) = s.host.program.as_ref().map_or((0.0, 0.0), |p| {
        (
            p.warm_up_wait_s.unwrap_or(0.0).max(0.0),
            p.sentinel_seconds.unwrap_or(0.0).max(0.0),
        )
    });
    let share = if planes > 0 {
        sentinels / planes as f64
    } else {
        0.0
    };
    let planes_s = (1..=planes as u64)
        .map(|p| {
            let extra = match (&plan.highlight, group) {
                (Some(h), Some(g)) if h.applies(p) => g,
                _ => 0.0,
            };
            plane + extra + share
        })
        .collect();
    Some(StackTimes {
        before_s: wait + super::super::plan::managed_warmup(s) as f64,
        setup_s: timing::initial_setup(plan.settle_ms).as_secs_f64(),
        planes_s,
    })
}

fn minutes(n: u64) -> String {
    format!("{n} minute{}", if n == 1 { "" } else { "s" })
}

/// The words before Start for `name`'s cap falling at `fall` in a plan of
/// `planned` planes, with the remedy its kind of hold usually has (the
/// tests'; the plan view uses [`before_start_words`]).
#[cfg(test)]
pub(crate) fn before_start_line(
    name: &str,
    fall: CapFall,
    planned: usize,
    hold: CapHold,
    held_min: Option<u64>,
    max_minutes: u64,
) -> String {
    let remedy = match hold {
        CapHold::Standing { .. } => Remedy::ReleaseNow,
        CapHold::Fresh { .. } => Remedy::Longer(Limit::File, max_minutes),
    };
    before_start_words(name, fall, planned, hold, held_min, max_minutes, remedy)
}

/// Where a hold's time limit is set (review R2): a hold made in the
/// desktop, in its "At most, min" field; a hold defined in the camera host's
/// holds file, by its `max_minutes` there.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) enum Limit {
    Form,
    File,
}
/// What helps a plan that runs past a hold's cap (review R1).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) enum Remedy {
    /// A kept or standing hold, when a fresh one would last the plan:
    /// release it now and Start holds it afresh, or split the stack.
    ReleaseNow,
    /// Held afresh it would reach its limit too: split the stack, or set a
    /// longer limit (where, by [`Limit`]; the limit set now).
    Longer(Limit, u64),
}

/// The words for raising a hold's limit, where it is set.
fn longer(limit: Limit, max_minutes: u64) -> String {
    match limit {
        Limit::Form => {
            format!("raise its \"At most, min\" (now {max_minutes}) in the rig settings")
        }
        Limit::File => {
            format!(
                "raise this hold's limit (max_minutes, now {max_minutes}, in the holds file on the camera host)"
            )
        }
    }
}

/// [`before_start_line`] with what helps (`remedy`). The plane is an
/// estimate ("about plane N", review R3); a kept or standing hold's time is
/// its fixed cap, a fresh one's an estimate ("at about").
pub(crate) fn before_start_words(
    name: &str,
    fall: CapFall,
    planned: usize,
    hold: CapHold,
    held_min: Option<u64>,
    max_minutes: u64,
    remedy: Remedy,
) -> String {
    let clock = super::clock_at(fall.cap_ms);
    let when = if fall.plane == 0 {
        format!("before the first of {planned} planes")
    } else {
        format!("about plane {} of {planned}", fall.plane)
    };
    let head = match hold {
        CapHold::Standing { .. } => format!(
            "{name} will be released at {clock}, {when}: it has been held {} of its {}",
            held_min.unwrap_or(0),
            minutes(max_minutes)
        ),
        CapHold::Fresh { settle_s, .. } => {
            let count = if max_minutes == 1 { "counts" } else { "count" };
            let mut head = format!(
                "{name} will be released at about {clock}, {when}: its {} {count} from when it goes on",
                minutes(max_minutes)
            );
            if settle_s > 0 {
                head += &format!(", its {settle_s} s settle included");
            }
            head
        }
    };
    match (hold, remedy) {
        (_, Remedy::ReleaseNow) => format!(
            "{head}; release it now and Start holds it afresh after its settle, or split the stack"
        ),
        // Second look, S1: a held hold keeps the cap it went on with; a
        // longer limit helps only once it is released and held afresh (a
        // fresh hold takes the limit as set when it goes on, so for one the
        // longer limit alone is enough).
        (CapHold::Standing { .. }, Remedy::Longer(limit, now)) => format!(
            "{head}, and held afresh it would reach its limit too; split the stack, or {}, then release it now so Start holds it afresh",
            longer(limit, now)
        ),
        (CapHold::Fresh { .. }, Remedy::Longer(limit, now)) => {
            format!("{head}; split the stack, or {}", longer(limit, now))
        }
    }
}

/// The cap lines before Start, by this desktop's estimate: one for each hold
/// the plan takes that reaches its cap before the plan's end. A hold this
/// desktop cannot time (no estimate) keeps the host's line.
pub(crate) fn plan_cap_lines(view: &View, s: &Snapshot, now_ms: u64) -> Vec<String> {
    let Some(times) = stack_times(s) else {
        return view.cap_lines();
    };
    let planned = times.planes_s.len();
    let taken =
        |name: &str| view.plan_names.is_empty() || view.plan_names.iter().any(|n| n == name);
    let mut lines = Vec::new();
    for e in view
        .entries
        .iter()
        .filter(|e| e.enabled && e.route != "ask" && taken(&e.name))
    {
        let standing = view
            .standing()
            .find(|a| a.name == e.name && a.until_unix_ms.is_some());
        let (hold, held_min, max_minutes) = match standing {
            Some(a) => {
                let cap_ms = a.until_unix_ms.unwrap_or(now_ms);
                let held_min = a.held_at_unix_ms.map(|h| now_ms.saturating_sub(h) / 60_000);
                // The cap it went on with (its settings may have changed since).
                let max = a
                    .held_at_unix_ms
                    .map(|h| cap_ms.saturating_sub(h).div_ceil(60_000))
                    .unwrap_or(e.max_minutes);
                (
                    CapHold::Standing {
                        cap_ms,
                        settle_until_ms: a.settle_until_unix_ms,
                    },
                    held_min,
                    max,
                )
            }
            None => (
                CapHold::Fresh {
                    settle_s: view.settle_s,
                    max_minutes: e.max_minutes,
                },
                None,
                e.max_minutes,
            ),
        };
        if max_minutes == 0 && standing.is_none() {
            continue;
        }
        let Some(fall) = cap_fall(now_ms, &times, hold) else {
            continue;
        };
        // Review R1: release-now helps a standing hold only when a fresh one
        // (its full settle, its limit as set now) would last the plan.
        let limit = if e.defined == "ui" {
            Limit::Form
        } else {
            Limit::File
        };
        let fresh = CapHold::Fresh {
            settle_s: e.settle_s,
            max_minutes: e.max_minutes,
        };
        let remedy = match hold {
            CapHold::Standing { .. } if cap_fall(now_ms, &times, fresh).is_none() => {
                Remedy::ReleaseNow
            }
            _ => Remedy::Longer(limit, e.max_minutes),
        };
        lines.push(before_start_words(
            &e.name,
            fall,
            planned,
            hold,
            held_min,
            max_minutes,
            remedy,
        ));
    }
    lines
}

/// The words for a hold its cap released: "Heating released by its
/// 90-minute cap at 13:55: planes from 54 on were shot without Heating
/// held", the plane when the run's journal has marked it. The minutes are
/// the hold's own (from its hold-on to its cap), else `max_minutes`.
pub(crate) fn capped_line(a: &Active, max_minutes: Option<u64>, from_plane: Option<u64>) -> String {
    let max = a
        .until_unix_ms
        .zip(a.held_at_unix_ms)
        .map(|(u, h)| u.saturating_sub(h).div_ceil(60_000))
        .or(max_minutes);
    let mut line = format!("{} released by its ", a.name);
    match max {
        Some(m) => line += &format!("{m}-minute cap"),
        None => line += "cap",
    }
    if let Some(at) = a.until_unix_ms {
        line += &format!(" at {}", super::clock_at(at));
    }
    // Said as what happened (planes from there were taken and marked, none
    // lost): the review's own words.
    if let Some(p) = from_plane {
        // Second look, S2: the name as the owner wrote it, as every other
        // hold line gives it ("Heating held until 13:55", "Heating released").
        line += &format!(": planes from {p} on were shot without {} held", a.name);
    }
    line
}

/// The plane the run's journal marked the stack from for `a`'s cap: a
/// `hold_marked` with reason `cap` for its name within five minutes of its
/// cap.
pub(crate) fn cap_plane(s: &Snapshot, a: &Active) -> Option<u64> {
    let cap = a.until_unix_ms?;
    s.cap_marks
        .iter()
        .filter(|m| m.name == a.name && m.unix_ms.abs_diff(cap) <= 5 * 60_000)
        .map(|m| m.from_plane)
        .min()
}

#[cfg(test)]
#[path = "capture-hold-cap-tests.rs"]
mod tests;
