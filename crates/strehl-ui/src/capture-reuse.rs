//! X57, "Shoot again with these settings": the clicked stack's own plan,
//! read once from its capture's `manifest.json` when the button is pressed,
//! and given to the camera host one value at a time through the plan's own
//! intents (the calibration's fill queue), each checked against what the
//! host can take. What cannot be applied is said, not dropped.
//!
//! Read: Start and End, step, settle, approach, exposure timeout (`plan`),
//! the subject outline and highlight groups (`plan.subject`,
//! `plan.highlight`), four-shot (`pixel_shift_shots`) and ISO, shutter and
//! aperture as the camera reported them when the capture began
//! (`initial_status.properties`; a run takes no manual exposure).
use std::path::Path;

use serde_json::Value;
use strehl_capture::model::{Highlight, Plan, Subject};

use super::plan::PlanIntent;
use crate::capture_client::host::{Capabilities, HostState};

/// A manifest larger than this is not a capture's (they are tens of KB).
const MAX_MANIFEST_BYTES: u64 = 4 * 1024 * 1024;

/// An earlier stack's settings, as its capture recorded them.
#[derive(Clone, Debug, PartialEq)]
pub(crate) struct StackPlan {
    pub plan: Plan,
    /// RAWs a plane (1, 4 or 16).
    pub shots: Option<u8>,
    pub iso: Option<u64>,
    pub shutter: Option<u64>,
    /// The camera's FNumber value (f/8 is 800).
    pub f_number: Option<u64>,
}

/// The plan of the capture in `capture` (its `manifest.json`).
pub(crate) fn read(capture: &Path) -> anyhow::Result<StackPlan> {
    let path = capture.join("manifest.json");
    let bytes = std::fs::metadata(&path)
        .map_err(|_| {
            anyhow::anyhow!("This stack has no capture plan (it was not taken by the rig)")
        })?
        .len();
    anyhow::ensure!(
        bytes <= MAX_MANIFEST_BYTES,
        "This stack's capture record is too large to be a plan"
    );
    let manifest: Value = serde_json::from_slice(&std::fs::read(&path)?)?;
    from_manifest(&manifest)
}

pub(crate) fn from_manifest(m: &Value) -> anyhow::Result<StackPlan> {
    // The outline and highlight plan are read on their own: one that no
    // longer reads or validates is left out rather than losing the rest.
    let mut raw = m["plan"].clone();
    let parts = raw
        .as_object_mut()
        .map(|o| (o.remove("subject"), o.remove("highlight")));
    let mut plan: Plan = serde_json::from_value(raw)
        .map_err(|e| anyhow::anyhow!("This stack's capture plan cannot be read: {e}"))?;
    let (subject, highlight) = parts.unwrap_or_default();
    // An outline drawn for another framing (fix round 2 of 2026-12-09) is
    // not this stack's to shoot again with.
    plan.subject = subject
        .and_then(|v| serde_json::from_value::<Subject>(v).ok())
        .filter(|s| s.validate().is_ok())
        .filter(|_| strehl_capture::model::manifest_subject(m).is_ok());
    plan.highlight = highlight
        .and_then(|v| serde_json::from_value::<Highlight>(v).ok())
        .filter(|h| h.validate().is_ok());
    let props = &m["initial_status"]["properties"];
    let value = |name: &str| props[name]["value"].as_u64().filter(|v| *v > 0);
    Ok(StackPlan {
        plan,
        shots: m["pixel_shift_shots"]
            .as_u64()
            .or_else(|| m["camera"]["pixel_shift_shots"].as_u64())
            .and_then(|s| u8::try_from(s).ok()),
        iso: value("IsoSensitivity"),
        shutter: value("ShutterSpeed"),
        f_number: value("FNumber"),
    })
}

/// The highlight groups a host can take: all of them, the first rung alone
/// where it has no ladder, or an error where it has no highlight groups.
pub(crate) fn highlight_for(
    highlight: Option<Highlight>,
    capabilities: &Capabilities,
) -> Result<Option<Highlight>, String> {
    match highlight {
        Some(_) if !capabilities.exposure_tiers => Err(
            "Highlight groups were not set: this camera host cannot take them; update the Pi's Strehl"
                .into(),
        ),
        Some(h) if !capabilities.highlight_ladder && h.shorter.is_some() => Ok(Some(Highlight {
            shorter: None,
            shortest: None,
            ..h
        })),
        // None clears an earlier plan's groups where the host has them.
        other => Ok(other),
    }
}

/// The aperture, where the host can set it to that value.
pub(crate) fn aperture_for(f_number: u64, host: &HostState) -> Result<u64, String> {
    let label = f_label(f_number);
    if !host.capabilities.aperture {
        return Err(format!(
            "The aperture was not set: this camera host cannot set it; set {label} on the camera"
        ));
    }
    let offered = host
        .exposure
        .as_ref()
        .is_some_and(|e| e.f_number_options.contains(&f_number));
    if offered {
        Ok(f_number)
    } else {
        Err(format!(
            "The aperture was not set: the camera does not offer {label} now (another lens or teleconverter?)"
        ))
    }
}

fn f_label(f_number: u64) -> String {
    let f = f_number as f64 / 100.0;
    if (f - f.round()).abs() < 1e-9 {
        format!("f/{f:.0}")
    } else {
        format!("f/{f:.1}")
    }
}

/// The intents that give `p` to the host, in the order it needs them:
/// shots, exposure, aperture, plan settings, highlight groups (after the
/// exposure they are shorter than), then Start and End, which move the
/// lens. The outline goes as the workspace's pending subject.
pub(crate) fn intents(p: &StackPlan) -> Vec<PlanIntent> {
    let mut out = Vec::new();
    match p.shots {
        Some(1) => out.push(PlanIntent::SetFourShot(false)),
        Some(4) => out.push(PlanIntent::SetFourShot(true)),
        _ => {}
    }
    if let (Some(iso), Some(shutter)) = (p.iso, p.shutter) {
        out.push(PlanIntent::Exposure { iso, shutter });
    }
    if let Some(f) = p.f_number {
        out.push(PlanIntent::UseAperture(f));
    }
    out.push(PlanIntent::UsePlanSettings {
        step: p.plan.step,
        settle_ms: p.plan.settle_ms,
        approach: p.plan.approach,
        capture_timeout_s: p.plan.capture_timeout_s,
    });
    out.push(PlanIntent::UseHighlight(p.plan.highlight));
    out.push(PlanIntent::UseBounds {
        start: p.plan.start,
        end: p.plan.end,
    });
    out
}

/// The outline the next capture takes from `p`.
pub(crate) fn outline(p: &StackPlan) -> Option<Subject> {
    p.plan.subject.clone()
}

/// What "Shoot again" says it took from `stack`, and what the host (when it
/// answers) cannot take.
pub(crate) fn summary(stack: &str, p: &StackPlan, host: Option<&HostState>) -> String {
    use super::style::{iso_label, shutter_label};
    let plan = &p.plan;
    let mut taken = vec![
        format!("Start {} and End {}", plan.start, plan.end),
        format!(
            "step {}, settle {} ms, approach {}",
            plan.step, plan.settle_ms, plan.approach
        ),
    ];
    if let (Some(iso), Some(shutter)) = (p.iso, p.shutter) {
        taken.push(format!("{} at {}", iso_label(iso), shutter_label(shutter)));
    }
    if let Some(f) = p.f_number {
        taken.push(f_label(f));
    }
    match p.shots {
        Some(4) => taken.push("four-shot".into()),
        Some(1) => taken.push("one shot a plane".into()),
        _ => {}
    }
    match &plan.highlight {
        Some(h) => taken.push(format!(
            "highlight groups every {} at {}",
            match h.every {
                1 => "plane".to_owned(),
                2 => "second plane".to_owned(),
                n => format!("{n}th plane"),
            },
            h.shutters()
                .map(shutter_label)
                .collect::<Vec<_>>()
                .join(", ")
        )),
        None => taken.push("no highlight groups".into()),
    }
    taken.push(if plan.subject.is_some() {
        "its subject outline".into()
    } else {
        "no subject outline (it had none)".into()
    });
    let mut out = format!("Shoot again from {stack}: {}.", taken.join(", "));
    let mut missing = Vec::new();
    if p.iso.is_none() || p.shutter.is_none() {
        missing.push("its exposure (not recorded)".to_owned());
    }
    if p.shots == Some(16) {
        missing.push("16-shot (set it on the camera; a stack is taken at 1 or 4)".to_owned());
    }
    match host {
        Some(host) => {
            let c = &host.capabilities;
            if p.f_number.is_some() && !c.aperture {
                missing.push("the aperture (this host cannot set it)".into());
            }
            if plan.highlight.is_some() && !c.exposure_tiers {
                missing.push("highlight groups (this host cannot take them)".into());
            } else if plan.highlight.is_some_and(|h| h.shorter.is_some()) && !c.highlight_ladder {
                missing.push("the highlight ladder's shorter groups (this host takes one)".into());
            }
            if plan.subject.is_some() && !c.subject {
                missing.push("the outline (this host cannot keep one)".into());
            }
            out.push_str(" Each is set once the camera is ready; the lens moves to Start and End to mark them.");
        }
        None => out.push_str(" The camera host is not answering: they are set once it is."),
    }
    if !missing.is_empty() {
        out.push_str(&format!(" Not applied: {}.", missing.join("; ")));
    }
    out
}

#[cfg(test)]
#[path = "capture-reuse-tests.rs"]
mod tests;
