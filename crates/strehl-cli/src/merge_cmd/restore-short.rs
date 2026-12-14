//! Lane restore-short (2026-12-14): a stack the optical restoration skips.
//! Two switches, both off by default; off, a render's bytes and its log are
//! those of before.
//!
//! * [`SAY_WHY_ENV`] (`on`): when the restoration is on by default and a
//!   render is written without it, the render also says why in plain words:
//!   one log line ("optical restore : NOT RESTORED -- ...") and a `plain=`
//!   field on the desktop's `event=optical-restore state=off` line, which the
//!   Stack station's checks show in place of the engine's own reason. No
//!   pixel changes.
//! * [`STAND_IN_ENV`] (`on`): a stack with 1 to 7 usable tiles that finds no
//!   screened stored fit within the short path's window, and whose own fit
//!   cannot measure the cutoff either (the joint fit runs to its ceiling, or
//!   does not fit and green's own fit runs to its ceiling: the condition under
//!   which a long stack reads the store), takes the stored fit a long stack
//!   of the same gear takes then (`stand_in`: the nearest record within
//!   16 000 focus units, screened or not, the built-in seeds behind it, fits
//!   over the residual limit dropped). The blend transfer stays the short
//!   path's (1). MEASURED on the owner's f/5.6 weevil (lane record): its
//!   11-plane window had 5 usable tiles and an own fit at 0.900; no stored
//!   f/5.6 fit carries a screen, so the short path could not restore it,
//!   while the whole stack is restored on a stored f/5.6 fit.
use super::*;

pub(super) const SAY_WHY_ENV: &str = "STREHL_RESTORE_SAY_WHY";
pub(super) const STAND_IN_ENV: &str = "STREHL_RESTORE_SHORT_STAND_IN";

/// A switch read as `on` or `off`; unset or empty is off.
fn switch(name: &str) -> Result<bool> {
    match std::env::var(name) {
        Err(std::env::VarError::NotPresent) => Ok(false),
        Err(e) => Err(e).context(name.to_string()),
        Ok(v) => parse(name, &v),
    }
}

fn parse(name: &str, v: &str) -> Result<bool> {
    match v.trim() {
        "" | "off" => Ok(false),
        "on" => Ok(true),
        other => anyhow::bail!("{name}={other:?} is not on or off"),
    }
}

/// Both switches read once where the restoration is switched on, so a typo
/// fails the render there and not where a skipped restoration is reported.
pub(super) fn check() -> Result<()> {
    switch(SAY_WHY_ENV)?;
    switch(STAND_IN_ENV)?;
    Ok(())
}

/// [`SAY_WHY_ENV`]; a value [`check`] refused reads as off.
pub(super) fn say_why() -> bool {
    switch(SAY_WHY_ENV).unwrap_or(false)
}

/// [`STAND_IN_ENV`].
pub(super) fn stand_in_on() -> Result<bool> {
    switch(STAND_IN_ENV)
}

/// A skipped restoration's error: `detail` is the engine's reason, exactly
/// as before (its `Display`, so the log does not change); `plain` the
/// owner's words.
#[derive(Debug)]
pub(super) struct Skipped {
    detail: String,
    plain: String,
}

impl std::fmt::Display for Skipped {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str(&self.detail)
    }
}

impl std::error::Error for Skipped {}

pub(super) fn skipped(detail: String, plain: String) -> anyhow::Error {
    anyhow::Error::new(Skipped { detail, plain })
}

/// The plain words carried by `e`, if it is a [`Skipped`].
pub(super) fn plain_of(e: &anyhow::Error) -> Option<&str> {
    e.downcast_ref::<Skipped>().map(|s| s.plain.as_str())
}

/// What every plain reason ends with: what the owner sees in the picture.
const SOFTER: &str = "Fine detail is softer than in a restored picture.";
/// The advice for a stack whose planes do not show focus come and go.
const MORE_PLANES: &str = "More planes, from before the subject's nearest point to past its \
                           farthest, would let it restore.";

/// The depth could not be measured (`depth_guide`: too few cells with a
/// focus peak, or too few placed frames).
pub(super) fn depth_failed() -> String {
    format!(
        "too little of the subject came into focus and went out of it again within the stack's \
         planes to map its depth. {SOFTER} {MORE_PLANES}"
    )
}

/// A half-stack folded no frames.
pub(super) fn half_empty() -> String {
    format!("too few frames were placed to measure the lens. {SOFTER}")
}

/// Fewer usable tiles than the fit needs, and the short path does not apply
/// (none usable, or [`gear_rules::STORED_WHEN_SHORT_ENV`] off): why, by the
/// count that ended it.
pub(super) fn too_few_tiles(used: usize, planned: usize, no_ref: usize, hot: usize) -> String {
    if planned == 0 {
        format!(
            "no area of the subject came sharply into focus and went out of it again within the \
             stack's planes, so the lens could not be measured. {SOFTER} {MORE_PLANES}"
        )
    } else if used == 0 && hot > 0 && hot >= no_ref {
        format!(
            "every area sharp enough to measure the lens is too bright there ({hot} of {planned} \
             near clipping), so the lens could not be measured. {SOFTER} A shorter base exposure \
             would keep those areas."
        )
    } else if used == 0 {
        format!(
            "the frames needed to measure the lens could not be gathered for any of its {planned} \
             areas. {SOFTER}"
        )
    } else {
        format!(
            "only {used} clean, sharp areas could measure the lens ({hot} of {planned} too \
             bright), fewer than the {} it needs. {SOFTER}",
            super::MIN_TILES
        )
    }
}

/// A short stack that no stored fit stands in for.
pub(super) fn short_no_stored(used: usize) -> String {
    format!(
        "only {used} clean, sharp areas could measure the lens, fewer than the {} it needs, and \
         no saved lens value matches this lens, aperture and focus. {SOFTER}",
        super::MIN_TILES
    )
}

/// A stack whose cutoff fit fails and no stored fit stands in.
pub(super) fn unmeasurable_no_stored() -> String {
    format!(
        "the lens could not be measured on this stack and no saved lens value matches this \
         lens and aperture. {SOFTER}"
    )
}

/// Under [`SAY_WHY_ENV`], the plain line in the log; the plain words for
/// the desktop's event (`None` when off or unknown).
pub(super) fn say(plain: Option<&str>) -> Option<String> {
    let plain = plain.filter(|_| say_why())?;
    eprintln!("optical restore : NOT RESTORED -- {plain}");
    Some(plain.to_string())
}

/// Whether a long stack's own fit would hand over to a stored fit
/// (`choose_cutoffs_short` after its two measured branches): the joint fit
/// does not stand, and green's own fit does not either.
pub(super) fn own_fit_cannot_measure(joint: f64, joint_rms: f64, green_own: f64) -> bool {
    let joint_stands = joint < super::JOINT_CEILING && joint_rms <= super::JOINT_RESIDUAL_LIMIT;
    let green_stands = joint < super::JOINT_CEILING && green_own < super::JOINT_CEILING;
    !joint_stands && !green_stands
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_switches_are_off_unless_on_and_refuse_a_typo() {
        assert!(!parse("X", "").unwrap());
        assert!(!parse("X", " off ").unwrap());
        assert!(parse("X", "on\n").unwrap());
        for typo in ["1", "ON", "yes", "of"] {
            assert!(parse("X", typo).is_err(), "{typo}");
        }
    }

    #[test]
    fn a_skipped_error_prints_its_detail_and_carries_its_plain_words() {
        let e = skipped("optical restoration: 0 usable".into(), "plain".into());
        assert_eq!(format!("{e:#}"), "optical restoration: 0 usable");
        assert_eq!(plain_of(&e), Some("plain"));
        let other = anyhow::anyhow!("something else");
        assert_eq!(plain_of(&other), None);
    }

    #[test]
    fn the_plain_reason_follows_the_count_that_ended_it() {
        assert!(too_few_tiles(0, 0, 0, 0).starts_with("no area of the subject"));
        let hot = too_few_tiles(0, 200, 0, 200);
        assert!(hot.contains("200 of 200 near clipping"), "{hot}");
        assert!(too_few_tiles(0, 5, 5, 0).starts_with("the frames needed"));
        let short = too_few_tiles(5, 28, 0, 23);
        assert!(short.starts_with("only 5 clean"), "{short}");
        assert!(short.contains("23 of 28 too bright"), "{short}");
        for words in [
            depth_failed(),
            half_empty(),
            too_few_tiles(0, 0, 0, 0),
            short_no_stored(5),
            unmeasurable_no_stored(),
        ] {
            assert!(words.contains(SOFTER), "{words}");
            // The desktop shows at most 480 characters (`plain_words`).
            assert!(words.chars().count() <= 400, "{words}");
            assert!(!words.contains("STREHL_"), "{words}");
            assert!(!words.contains('\u{2014}'), "{words}");
        }
    }

    #[test]
    fn the_stand_in_condition_is_the_long_paths() {
        // The joint fit stands: measured, no store.
        assert!(!own_fit_cannot_measure(0.47, 0.01, 0.47));
        // The joint fit does not fit, green's own stands: green, no store.
        assert!(!own_fit_cannot_measure(0.47, 0.09, 0.46));
        // At the ceiling (the weevil's window: 0.900): the store.
        assert!(own_fit_cannot_measure(0.900, 0.01, 0.900));
        // Does not fit and green's own at its ceiling: the store.
        assert!(own_fit_cannot_measure(0.60, 0.09, 0.90));
    }
}
