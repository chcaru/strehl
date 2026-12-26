//! `STREHL_PYRAMID_ONE_EXPOSURE=on`: the fold holds every plane's detail against
//! the long exposure's noise (`strehl_core::pyramid::OneExposure`), as a render
//! asks for it. An experiment, off by default. Here: which renders are refused,
//! and what goes into the fold's configuration.
use super::*;
use strehl_core::pyramid::{
    ONE_EXPOSURE_ENV as ENV, OneExposure, PITS_ENV, SiteNoise, one_exposure_default, pits_default,
};

/// Stop a render that cannot fold with the rule. Nothing is ignored in silence.
pub(super) fn preflight(opts: &MergeOptions) -> Result<()> {
    if !one_exposure_default() {
        return Ok(());
    }
    let repairs = region_repair::Repairs::load(opts.region_recipe.as_deref())?;
    let why = if opts.backend != MergeBackend::Pyramid {
        Some("it belongs to --merge pyramid".to_string())
    } else if pits_default() {
        Some(format!(
            "the second read of {PITS_ENV} weighs with every plane's own noise"
        ))
    } else if opts.region_only.is_some() || repairs.active() {
        Some("source-region repair does not fold with it".into())
    } else if depth_guide::requested()? || fusion_calibrated::requested() {
        Some("depth-guided fusion (STREHL_FUSION) makes its own selection".into())
    } else if coarse_evidence::temporal_guide(
        std::env::var("STREHL_TEMPORAL_ENERGY").ok().as_deref(),
    ) {
        Some("temporal energy (STREHL_TEMPORAL_ENERGY) puts its own evidence in the fold".into())
    } else {
        BandMerge::one_exposure_refusal(opts.pyramid).map(String::from)
    };
    match why {
        Some(why) => anyhow::bail!("{ENV}=on is not possible here: {why}"),
        None => Ok(()),
    }
}

/// This pass's configuration. The lateral-colour preview folds without the rule,
/// so that what it measures, and what is kept of it, stays today's.
pub(super) fn for_pass(cfg: MergeConfig, noise: &NoiseModel, preview: bool) -> MergeConfig {
    let on = one_exposure_default() && !preview;
    if on {
        eprintln!(
            "one exposure    : detail is held against the long exposure's noise ({ENV}, an experiment)"
        );
    }
    MergeConfig {
        one_exposure: on.then(|| OneExposure::of(&SiteNoise::of(noise))),
        ..cfg
    }
}
