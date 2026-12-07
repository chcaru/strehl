//! The aperture as a choice in the plan (survey 2, V1; the owner's decision
//! of 2026-12-05).
//!
//! On the green scarab, f/7.1 gave 2 to 35 % and f/8 6 to 42 % more subject
//! detail than f/5.6 (MEASURED, `experiments/opportunities-impl-2026-12-05`),
//! for two thirds of a stop and a stop of light. The camera host has set the
//! aperture since H24; this is the owner's control for it.
//!
//! A new aperture keeps the exposure: the base shutter and every highlight
//! shutter move by the square of the f-number ratio, each to the nearest
//! shutter the camera offers. Where the nearest is off by more than a sixth
//! of a stop, the change says so. ISO is not touched. The intents go through
//! the plan's fill queue, so each is sent once the camera is ready for it.
use strehl_capture::model::Highlight;

use super::focus_offsets::{FocusOffsetSetting, shift};
use super::plan::PlanIntent;
use super::reuse::aperture_for;
use crate::capture_client::host::HostState;

/// A shutter off by more than this (stops) from the one that keeps the
/// exposure is said.
const SAID_STOPS: f64 = 1.0 / 6.0;

/// The commands for a new aperture, and what the owner is told.
#[derive(Clone, Debug, PartialEq)]
pub(crate) struct ApertureChange {
    pub intents: Vec<PlanIntent>,
    /// Said when a shutter could not keep the exposure.
    pub note: Option<String>,
}

fn seconds(code: u64) -> Option<f64> {
    strehl_capture::timing::shutter_seconds(code).filter(|s| s.is_finite() && *s > 0.0)
}

/// The camera's shutter nearest `wanted` seconds (in stops), and how many
/// stops it is off (positive: brighter).
fn nearest(options: &[u64], wanted: f64) -> Option<(u64, f64)> {
    options
        .iter()
        .filter_map(|&c| seconds(c).map(|t| (c, (t / wanted).log2())))
        .min_by(|a, b| a.1.abs().total_cmp(&b.1.abs()))
}

/// The camera's shutter nearest `wanted` seconds, in stops.
pub(crate) fn nearest_code(options: &[u64], wanted: f64) -> Option<u64> {
    nearest(options, wanted).map(|(c, _)| c)
}

/// The label of an FNumber value (f/8 is 800).
pub(crate) fn f_label(f_number: u64) -> String {
    let f = f_number as f64 / 100.0;
    if (f - f.round()).abs() < 1e-9 {
        format!("f/{f:.0}")
    } else {
        format!("f/{f:.1}")
    }
}

/// How the light at `to` compares with `from`: the exposure factor that
/// keeps the picture as bright.
pub(crate) fn exposure_factor(from: u64, to: u64) -> f64 {
    (to as f64 / from as f64).powi(2)
}

/// The intents that set `f_number` and keep the exposure, and (V5) move
/// marked Start and End by the focus offset between the two apertures.
pub(crate) fn change(
    host: &HostState,
    f_number: u64,
    offsets: &FocusOffsetSetting,
) -> Result<ApertureChange, String> {
    let e = host.exposure.as_ref();
    let base = e.and_then(|e| e.iso.zip(e.shutter));
    change_from(host, e.and_then(|e| e.f_number), base, f_number, offsets)
}

/// [`change`] from aperture `from` and the base exposure `base` (ISO,
/// shutter) in place of the camera's: a calibration pass sets apertures and
/// shutters of its own on the way (the owner's decision 2 of 2026-12-07).
pub(crate) fn change_from(
    host: &HostState,
    from: Option<u64>,
    base: Option<(u64, u64)>,
    f_number: u64,
    offsets: &FocusOffsetSetting,
) -> Result<ApertureChange, String> {
    let mut change = change_exposure(host, from, base, f_number)?;
    let to = aperture_for(f_number, host)?;
    let units = offsets.between(host.lens_travel.lens.as_deref(), from, Some(to));
    if host.bounds_set() && units.abs() >= 0.5 {
        let (start, end) = host.plan_bounds();
        change.intents.push(PlanIntent::UseBounds {
            start: shift(start, units),
            end: shift(end, units),
        });
        let moved = format!(
            "Start and End moved {:+.0} focus units: best focus moves as the lens stops down",
            units
        );
        change.note = Some(match change.note {
            Some(note) => format!("{note} {moved}."),
            None => format!(
                "{} from {}: {moved}.",
                f_label(to),
                f_label(from.unwrap_or(0))
            ),
        });
    }
    Ok(change)
}

/// The intents that set `f_number` and keep the exposure.
fn change_exposure(
    host: &HostState,
    from: Option<u64>,
    base: Option<(u64, u64)>,
    f_number: u64,
) -> Result<ApertureChange, String> {
    let f_number = aperture_for(f_number, host)?;
    let mut intents = vec![PlanIntent::UseAperture(f_number)];
    let (Some(from), Some(e)) = (from.filter(|f| *f > 0), host.exposure.as_ref()) else {
        return Ok(ApertureChange {
            intents,
            note: None,
        });
    };
    if from == f_number {
        return Ok(ApertureChange {
            intents,
            note: None,
        });
    }
    let k = exposure_factor(from, f_number);
    let mut off = Vec::new();
    // The base shutter.
    let (iso, shutter) = (base.map(|b| b.0), base.map(|b| b.1));
    let base = match (iso, shutter.and_then(|c| seconds(c).map(|t| (c, t)))) {
        (Some(iso), Some((_, t))) => match nearest(&e.shutter_options, t * k) {
            Some((code, stops)) => {
                if stops.abs() > SAID_STOPS {
                    off.push(format!(
                        "the shutter is {:.1} stops {}",
                        stops.abs(),
                        if stops > 0.0 { "over" } else { "under" }
                    ));
                }
                Some((iso, code))
            }
            None => None,
        },
        _ => {
            off.push("the shutter is not timed, so it was left".into());
            None
        }
    };
    // The highlight groups, each shutter by the same factor, kept only
    // while still a valid ladder below the base.
    let highlight = host.plan.as_ref().and_then(|p| p.highlight).map(|h| {
        let moved: Vec<u64> = h
            .shutters()
            .filter_map(|c| seconds(c).and_then(|t| nearest(&e.shutter_options, t * k)))
            .map(|(c, _)| c)
            .collect();
        (h, moved)
    });
    let highlight = match highlight {
        Some((h, moved)) if moved.len() == h.shutters().count() => {
            let scaled = Highlight {
                shutter: moved[0],
                shorter: moved.get(1).copied(),
                shortest: moved.get(2).copied(),
                ..h
            };
            let below = |c: u64| {
                base.and_then(|(_, b)| seconds(b))
                    .zip(seconds(c))
                    .is_none_or(|(b, t)| t < b)
            };
            if scaled.validate().is_ok() && below(scaled.shutter) {
                Some(scaled)
            } else {
                off.push("the highlight groups could not follow, so they were left".into());
                None
            }
        }
        Some(_) => {
            off.push("the highlight groups could not follow, so they were left".into());
            None
        }
        None => None,
    };
    // Stopping down lengthens the base before the highlight groups follow;
    // opening up shortens the highlight groups first: each step keeps them
    // shorter than the base.
    let base = base.map(|(iso, shutter)| PlanIntent::Exposure { iso, shutter });
    let highlight = highlight.map(|h| PlanIntent::UseHighlight(Some(h)));
    if k > 1.0 {
        intents.extend(base);
        intents.extend(highlight);
    } else {
        intents.extend(highlight);
        intents.extend(base);
    }
    let note = (!off.is_empty()).then(|| {
        format!(
            "{} from {}: {}.",
            f_label(f_number),
            f_label(from),
            off.join("; ")
        )
    });
    Ok(ApertureChange { intents, note })
}

/// Why a calibration measured at `measured` no longer holds at `now`;
/// `offset` is the focus offset between them (V5), by which its bounds
/// are moved when taken.
pub(crate) fn stale(measured: Option<u64>, now: Option<u64>, offset: f64) -> Option<String> {
    match (measured, now) {
        (Some(m), Some(n)) if m != n && m > 0 && n > 0 => Some(if offset.abs() >= 0.5 {
            format!(
                "Calibrated at {}, now {}: best focus moves with the aperture, so its bounds are taken {:+.0} focus units over; the depth and exposure were measured at {}",
                f_label(m),
                f_label(n),
                offset,
                f_label(m)
            )
        } else {
            format!(
                "Calibrated at {}, now {}: best focus moves with the aperture (about two planes from f/5.6 to f/8)",
                f_label(m),
                f_label(n)
            )
        }),
        _ => None,
    }
}

#[cfg(test)]
#[path = "capture-aperture-tests.rs"]
mod tests;
