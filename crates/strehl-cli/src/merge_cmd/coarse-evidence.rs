//! `STREHL_PYRAMID_COARSE_EVIDENCE=relative`: the fold's rule of relative
//! evidence across planes (`strehl_core::evidence_slots`), as a render asks for
//! it. An experiment, off by default.
//!
//! The stack command puts the rule into its merge configuration, so every merge
//! of the render has it, those of later chunks and half-stacks too. This module
//! holds what surrounds the fold: which renders are refused, what the log says,
//! and what the render's record says.
use super::*;
pub(super) use strehl_core::pyramid::COARSE_EVIDENCE_ENV as ENV;
use strehl_core::pyramid::{RelativeEvidence, coarse_evidence_default};

/// The rule this process was asked for, `None` when it is off.
pub(crate) fn asked() -> Option<RelativeEvidence> {
    #[cfg(test)]
    if TEST_ON.with(std::cell::Cell::get) {
        return Some(RelativeEvidence::reviewed());
    }
    coarse_evidence_default()
}

#[cfg(test)]
thread_local! {
    /// The switch is read once a process: a test turns it on for its thread.
    static TEST_ON: std::cell::Cell<bool> = const { std::cell::Cell::new(false) };
}

/// Run `f` on this thread as a render that was asked for the rule.
#[cfg(test)]
pub(crate) fn with_rule<R>(f: impl FnOnce() -> R) -> R {
    struct Restore(bool);
    impl Drop for Restore {
        fn drop(&mut self) {
            TEST_ON.with(|t| t.set(self.0));
        }
    }
    let _restore = Restore(TEST_ON.with(|t| t.replace(true)));
    f()
}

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
    if let Some(on) = asked() {
        doc["coarse_evidence"] = serde_json::json!(on.to_string());
    }
}
