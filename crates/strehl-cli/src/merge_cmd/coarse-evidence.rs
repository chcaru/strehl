//! `STREHL_PYRAMID_COARSE_EVIDENCE=relative`: the fold's rule of relative
//! evidence across planes (`strehl_core::evidence_slots`), as a render asks for
//! it. An experiment, off by default.
//!
//! The stack command puts the rule into its merge configuration, so every merge
//! of the render has it, those of later chunks and half-stacks too. This module
//! holds what surrounds the fold: which renders are refused, what the log says,
//! and what the render's record says.
use super::*;
use strehl_core::pyramid::{
    COARSE_EVIDENCE_ENV as ENV, RelativeEvidence, coarse_evidence_default,
};

/// Stop a render the rule cannot fold, or does not yet: `bands` are the bands
/// under the base. Nothing is ignored in silence.
pub(super) fn preflight(opts: &MergeOptions, bands: usize) -> Result<()> {
    if opts.pyramid.relative_evidence.is_none() {
        return Ok(());
    }
    let planes = colour_carry::band_planes();
    let repairs = region_repair::Repairs::load(opts.region_recipe.as_deref())?;
    let why = if opts.backend != MergeBackend::Pyramid {
        Some("it belongs to --merge pyramid")
    } else if opts.region_only.is_some() || repairs.active() {
        Some("source-region repair does not fold with it")
    } else if depth_guide::requested()? || fusion_calibrated::requested() {
        Some("depth-guided fusion (STREHL_FUSION) makes its own selection")
    } else {
        BandMerge::relative_evidence_refusal(opts.pyramid, planes, bands)
    };
    match why {
        Some(why) => anyhow::bail!("{ENV}=relative is not possible here: {why}"),
        None => Ok(()),
    }
}

/// This pass's configuration: the lateral-colour preview folds without the
/// rule, so that what it measures, and what is kept of it, stays today's.
pub(super) fn for_pass(cfg: MergeConfig, preview: bool) -> MergeConfig {
    MergeConfig {
        relative_evidence: cfg.relative_evidence.filter(|_| !preview),
        ..cfg
    }
}

/// The log's line, `None` when the render does not ask for the rule.
pub(super) fn banner(asked: MergeConfig, pass: MergeConfig) -> Option<String> {
    let on = asked.relative_evidence?;
    Some(match pass.relative_evidence {
        Some(_) => format!("coarse evidence : {on} ({ENV}, an experiment)"),
        None => format!("coarse evidence : off in this preview pass ({ENV}=relative after it)"),
    })
}

/// The render's record names the rule only when it is on, so that every other
/// record is unchanged.
pub(crate) fn name_in_record(doc: &mut serde_json::Value) {
    name_rule(doc, coarse_evidence_default());
}

pub(super) fn name_rule(doc: &mut serde_json::Value, on: Option<RelativeEvidence>) {
    if let Some(on) = on {
        doc["coarse_evidence"] = serde_json::json!(on.to_string());
    }
}

/// Why this render keeps no restoration cutoff for other renders: its samples
/// are a trial's, and neither file could say so. `None` with the rule off.
pub(super) fn trial_setting() -> Option<String> {
    trial_words(coarse_evidence_default())
}

pub(super) fn trial_words(on: Option<RelativeEvidence>) -> Option<String> {
    on.map(|_| {
        format!("skipped: a trial render with {ENV} on, whose cutoff no other render may take")
    })
}
