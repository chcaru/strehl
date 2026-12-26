//! `STREHL_PYRAMID_ONE_EXPOSURE=on` or `bounded`: the fold holds every plane's detail against
//! the long exposure's noise (`strehl_core::pyramid::OneExposure`), as a render
//! asks for it. An experiment, off by default. Here: which renders are refused,
//! and what goes into the fold's configuration.
use super::*;
use crate::highlight_fusion::edge::EDGE_ENV;
use strehl_core::pyramid::{
    ONE_EXPOSURE_ENV as ENV, OneExposure, OneExposureForm as Form, PITS_ENV, SiteNoise,
    one_exposure_default, pits_default,
};

/// Stop a render that cannot fold with the rule. Nothing is ignored in silence.
pub(super) fn preflight(opts: &MergeOptions) -> Result<()> {
    if one_exposure_default().is_none() {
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
        Some(why) => anyhow::bail!("{ENV} is not possible here: {why}"),
        None => Ok(()),
    }
}

/// What is said of planes that `STREHL_HIGHLIGHT_EDGE` joined, where the fold does
/// not hold them against the long exposure's noise: their glints come out dim. Said,
/// not refused, so that the two can still be told apart by eye.
pub(super) fn without_the_rule(edge: Option<&str>, rule: bool) -> Option<String> {
    let edge = edge.map(str::trim).filter(|e| !matches!(*e, "" | "off"))?;
    (!rule).then(|| {
        format!(
            "WARNING: {EDGE_ENV}={edge} without {ENV}=on dims the core of one glint in five; set \
             both"
        )
    })
}

/// This pass's configuration. The lateral-colour preview folds without the rule,
/// so that what it measures, and what is kept of it, stays today's.
pub(super) fn for_pass(cfg: MergeConfig, noise: &NoiseModel, preview: bool) -> MergeConfig {
    let form = one_exposure_default().filter(|_| !preview);
    let on = form.is_some_and(|form| form != Form::Room);
    let edge = std::env::var(EDGE_ENV).ok();
    if let Some(said) = without_the_rule(edge.as_deref(), on || preview) {
        eprintln!("one exposure    : {said}");
    }
    if on {
        eprintln!(
            "one exposure    : detail is held against the long exposure's noise{} ({ENV}, an \
             experiment)",
            if form == Some(Form::Bounded) {
                ", and bounded in filled light by what the finer sizes show"
            } else {
                ""
            }
        );
    }
    if form == Some(Form::Room) {
        eprintln!(
            "one exposure    : no rule, only more room under the weights' ceiling ({ENV}=room, an \
             experiment)"
        );
    }
    MergeConfig {
        one_exposure: form.map(|form| OneExposure::of(&SiteNoise::of(noise)).with(form)),
        ..cfg
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Planes joined with `long` or `colour` and folded without the rule dim one glint
    /// in five: that is said. With the rule, or as joined today, nothing is.
    #[test]
    fn a_join_that_needs_the_rule_says_so_without_it() {
        for edge in ["long", "colour"] {
            let said = without_the_rule(Some(edge), false).expect("a word");
            assert!(said.contains(ENV) && said.contains(edge), "{said}");
            assert_eq!(without_the_rule(Some(edge), true), None);
        }
        for edge in [None, Some("off"), Some("")] {
            assert_eq!(without_the_rule(edge, false), None);
        }
    }
}
