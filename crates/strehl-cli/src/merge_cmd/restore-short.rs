//! Lane restore-short (2026-12-14): a stack the optical restoration skips.
//!
//! * [`SAY_WHY_ENV`] (on unless `off`; on by default since the root's ruling
//!   after the review of 2026-12-14): when the restoration is on by default
//!   and a render is written without it, the render also says why in plain
//!   words: one log line ("optical restore : NOT RESTORED -- ...") and a
//!   `plain=` field on the desktop's `event=optical-restore state=off` line,
//!   which the Stack station's checks show in place of the engine's own
//!   reason. No pixel changes. `off`: the log and the event are candidate
//!   10's, byte for byte. Every branch that can skip a defaulted restoration
//!   gets its own sentence ([`blocked`], [`depth_failed`], [`half_empty`],
//!   [`too_few_tiles`], [`short_no_stored`], [`unmeasurable_no_stored`], and
//!   [`engine_error`] for any other failure).
//! * [`STAND_IN_ENV`] (`on`; off by default and **not offered**): a stack
//!   with 1 to 7 usable tiles that finds no screened stored fit within the
//!   short path's window, and whose own fit cannot measure the cutoff either
//!   (the long path's condition), takes the stored fit a long stack of the
//!   same gear takes then (`stand_in`). **It reads unscreened values, which
//!   is unsafe:** an unscreened record may come from a contaminated
//!   reference, few effective tiles or a grid end, and the short stack can
//!   check nothing against it, since its own fit cannot measure. The review
//!   of 2026-12-14 planted an unscreened f/5.6 record of 0.55 beside the
//!   owner's 0.876; it was taken without a word (designed noise rise x2.07
//!   against x1.61, the edge undershoot 1.45 times deeper). The test
//!   `the_stand_in_takes_a_planted_unscreened_value_unchecked` documents it.
use super::*;

pub(super) const SAY_WHY_ENV: &str = "STREHL_RESTORE_SAY_WHY";
pub(super) const STAND_IN_ENV: &str = "STREHL_RESTORE_SHORT_STAND_IN";

/// A switch read as `on` or `off`; unset or empty gives `default`.
fn switch(name: &str, default: bool) -> Result<bool> {
    match std::env::var(name) {
        Err(std::env::VarError::NotPresent) => Ok(default),
        Err(e) => Err(e).context(name.to_string()),
        Ok(v) => parse(name, &v, default),
    }
}

fn parse(name: &str, v: &str, default: bool) -> Result<bool> {
    match v.trim() {
        "" => Ok(default),
        "off" => Ok(false),
        "on" => Ok(true),
        other => anyhow::bail!("{name}={other:?} is not on or off"),
    }
}

/// Both switches read once where the restoration is switched on, so a typo
/// fails the render there and not where a skipped restoration is reported.
pub(super) fn check() -> Result<()> {
    switch(SAY_WHY_ENV, true)?;
    switch(STAND_IN_ENV, false)?;
    Ok(())
}

/// [`SAY_WHY_ENV`], on unless `off`; a value [`check`] refused reads as on.
pub(super) fn say_why() -> bool {
    switch(SAY_WHY_ENV, true).unwrap_or(true)
}

/// [`STAND_IN_ENV`], off unless `on`.
pub(super) fn stand_in_on() -> Result<bool> {
    switch(STAND_IN_ENV, false)
}

/// A skipped restoration's error: `detail` is the engine's reason, exactly
/// as before (its `Display`, so the log does not change); `plain` the
/// owner's words. `short` marks a short stack no stored fit stood in for,
/// whose words [`recount`] completes with the tile counts.
#[derive(Debug)]
pub(super) struct Skipped {
    detail: String,
    plain: String,
    short: bool,
    /// Lane qf-cutoff: `key=value` tokens added to the desktop's
    /// `state=off` line (`STREHL_RESTORE_STEADY_CUTOFF`); none otherwise.
    fields: Option<String>,
}

impl std::fmt::Display for Skipped {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str(&self.detail)
    }
}

impl std::error::Error for Skipped {}

pub(super) fn skipped(detail: String, plain: String) -> anyhow::Error {
    anyhow::Error::new(Skipped {
        detail,
        plain,
        short: false,
        fields: None,
    })
}

/// [`skipped`] for a short stack that no stored fit stood in for.
pub(super) fn skipped_short(detail: String, used: usize) -> anyhow::Error {
    anyhow::Error::new(Skipped {
        detail,
        plain: short_no_stored(used, used, 0, 0),
        short: true,
        fields: None,
    })
}

/// Lane qf-cutoff: `e` with `fields` for the desktop's `state=off` line, when
/// it is a [`Skipped`]; any other error unchanged.
pub(super) fn with_fields(e: anyhow::Error, fields: String) -> anyhow::Error {
    match e.downcast::<Skipped>() {
        Ok(mut s) => {
            s.fields = Some(fields);
            anyhow::Error::new(s)
        }
        Err(e) => e,
    }
}

/// The tokens [`with_fields`] added to `e`, if any.
pub(super) fn fields_of(e: &anyhow::Error) -> Option<&str> {
    e.downcast_ref::<Skipped>()?.fields.as_deref()
}

/// A short stack's words with the render's tile counts, which the cutoff
/// choice does not know; any other error unchanged.
pub(super) fn recount(
    e: anyhow::Error,
    used: usize,
    planned: usize,
    no_ref: usize,
    hot: usize,
) -> anyhow::Error {
    match e.downcast::<Skipped>() {
        Ok(mut s) if s.short => {
            s.plain = short_no_stored(used, planned, no_ref, hot);
            anyhow::Error::new(s)
        }
        Ok(s) => anyhow::Error::new(s),
        Err(e) => e,
    }
}

/// The plain words for `e`: its own if it is a [`Skipped`], else
/// [`engine_error`].
pub(super) fn plain_of(e: &anyhow::Error) -> String {
    e.downcast_ref::<Skipped>()
        .map_or_else(engine_error, |s| s.plain.clone())
}

/// What every plain reason ends with: what the owner sees in the picture.
const SOFTER: &str = "Fine detail is softer than in a restored picture.";

/// The restoration not switched on for this render (`activate_if_requested`'s
/// blockers), by the engine's reason.
pub(super) fn blocked(why: &str) -> String {
    let words = if why.starts_with("colour carry is off") {
        "the frames do not carry full colour from four shots, which the restoration needs."
    } else if why.starts_with("the output is not --demosaic") {
        "the output is not a full-colour (demosaicked) picture, which the restoration needs."
    } else if why.starts_with("region repair") {
        "region repair is on, and the two do not run together."
    } else if why.starts_with("STREHL_RESTORE is on") {
        "another sharpening setting of this render is on, and the two do not run together."
    } else if why.starts_with("temporal energy") {
        "a setting that judges focus across neighbouring frames is on, and the two do not run together."
    } else {
        "a setting of this render keeps it off (the render's log names it)."
    };
    format!("{words} {SOFTER}")
}

/// The depth measurement failed; `why` is its error (`depth-guide.rs`), read
/// for the cause it names.
pub(super) fn depth_failed(why: &str) -> String {
    let number_before = |marker: &str| -> Option<usize> {
        let head = &why[..why.find(marker)?];
        head.rsplit(|c: char| !c.is_ascii_digit())
            .find(|s| !s.is_empty())?
            .parse()
            .ok()
    };
    if why.contains("cells show a focus peak") {
        let peaked = number_before(" of ");
        let cells = why
            .find(" of ")
            .and_then(|i| why[i + 4..].split(' ').next()?.parse::<usize>().ok());
        let share = match (peaked, cells) {
            (Some(p), Some(c)) if c > 0 => {
                format!(
                    " ({:.1} % of the picture did; over 2 % is needed)",
                    100.0 * p as f64 / c as f64
                )
            }
            _ => String::new(),
        };
        format!(
            "too little of the subject came into focus and went out of it again within the stack's \
             planes to map its depth{share}. {SOFTER} More planes, running past the subject at both \
             ends, may let it restore."
        )
    } else if why.contains("placed frames; a depth map needs at least") {
        match number_before(" placed frames") {
            Some(n) => format!(
                "only {n} frames could be placed, and mapping the subject's depth needs at least 7. \
                 {SOFTER}"
            ),
            None => format!(
                "too few frames could be placed to map the subject's depth (at least 7 are needed). \
                 {SOFTER}"
            ),
        }
    } else if why.contains("too small for a depth map") {
        format!("the picture is too small to map the subject's depth. {SOFTER}")
    } else {
        format!(
            "the subject's depth could not be measured (the render's log has the engine's reason). \
             {SOFTER}"
        )
    }
}

/// A half-stack folded no frames.
pub(super) fn half_empty() -> String {
    format!(
        "the frames could not be split into the two halves the lens measurement compares. {SOFTER}"
    )
}

/// How the planned areas were spent: "of P areas sharp enough to measure the
/// lens, H were too bright (near clipping), leaving U of the 8 it needs".
fn spent(used: usize, planned: usize, no_ref: usize, hot: usize) -> String {
    let mut lost = Vec::new();
    if hot > 0 {
        lost.push(format!("{hot} were too bright (near clipping)"));
    }
    if no_ref > 0 {
        lost.push(format!("{no_ref} lacked the frames to measure them"));
    }
    let left = if used == 0 {
        "none".to_string()
    } else {
        format!("{used}")
    };
    if lost.is_empty() {
        format!(
            "only {planned} areas were sharp enough to measure the lens, {left} of the {} it needs",
            super::MIN_TILES
        )
    } else {
        format!(
            "of {planned} areas sharp enough to measure the lens, {}, leaving {left} of the {} it \
             needs",
            lost.join(" and "),
            super::MIN_TILES
        )
    }
}

/// Fewer usable tiles than the fit needs, and the short path does not apply
/// (none usable, or [`gear_rules::STORED_WHEN_SHORT_ENV`] off).
pub(super) fn too_few_tiles(used: usize, planned: usize, no_ref: usize, hot: usize) -> String {
    if planned == 0 {
        format!(
            "no area of the subject came sharply into focus and went out of it again within the \
             stack's planes, so the lens could not be measured. {SOFTER} More planes, running past \
             the subject at both ends, may let it restore."
        )
    } else if used == 0 {
        format!(
            "{}, so the lens could not be measured. {SOFTER}",
            spent(used, planned, no_ref, hot)
        )
    } else {
        format!(
            "{}, and using a saved lens value for a short stack is switched off. {SOFTER}",
            spent(used, planned, no_ref, hot)
        )
    }
}

/// A short stack that no stored fit stands in for: the short path reads
/// only screened ("checked") values within 1 000 focus units.
pub(super) fn short_no_stored(used: usize, planned: usize, no_ref: usize, hot: usize) -> String {
    format!(
        "{}, and no checked lens value is saved for this lens and aperture near this focus. {SOFTER}",
        spent(used, planned, no_ref, hot)
    )
}

/// A stack whose cutoff fit fails and no stored fit stands in (the long
/// path reads every stored value of its gear within 16 000 focus units).
pub(super) fn unmeasurable_no_stored() -> String {
    format!(
        "the lens could not be measured on this stack, and no lens value is saved for this lens and \
         aperture near this focus. {SOFTER}"
    )
}

/// Any other failure of a defaulted restoration.
pub(super) fn engine_error() -> String {
    format!("the restoration stopped on an engine error (the render's log has it). {SOFTER}")
}

/// Under [`SAY_WHY_ENV`], the plain line in the log; the plain words for
/// the desktop's event (`None` when off).
pub(super) fn say(plain: &str) -> Option<String> {
    if !say_why() {
        return None;
    }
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
    fn the_switches_read_their_defaults_and_refuse_a_typo() {
        assert!(parse("X", "", true).unwrap());
        assert!(!parse("X", "", false).unwrap());
        assert!(!parse("X", " off ", true).unwrap());
        assert!(parse("X", "on\n", false).unwrap());
        for typo in ["1", "ON", "yes", "of"] {
            assert!(parse("X", typo, true).is_err(), "{typo}");
        }
    }

    #[test]
    fn a_skipped_error_prints_its_detail_and_carries_its_plain_words() {
        let e = skipped("optical restoration: 0 usable".into(), "plain".into());
        assert_eq!(format!("{e:#}"), "optical restoration: 0 usable");
        assert_eq!(plain_of(&e), "plain");
        let other = anyhow::anyhow!("something else");
        assert_eq!(plain_of(&other), engine_error());
        // A short stack's words gain the render's counts; the detail stays.
        let s = recount(skipped_short("detail".into(), 5), 5, 28, 0, 23);
        assert_eq!(format!("{s:#}"), "detail");
        assert_eq!(
            plain_of(&s),
            "of 28 areas sharp enough to measure the lens, 23 were too bright (near clipping), \
             leaving 5 of the 8 it needs, and no checked lens value is saved for this lens and \
             aperture near this focus. Fine detail is softer than in a restored picture."
        );
        // Other errors are not recounted.
        assert_eq!(plain_of(&recount(e, 5, 28, 0, 23)), "plain");
    }

    /// Lane qf-cutoff: tokens for the `state=off` line ride on a skipped
    /// error, survive the recount and change neither its text nor its
    /// words; any other error takes none.
    #[test]
    fn a_skipped_error_carries_added_fields_only_when_given() {
        let e = skipped("detail".into(), "plain".into());
        assert_eq!(fields_of(&e), None);
        let e = with_fields(e, "steady=on cutoff_from=none".into());
        assert_eq!(fields_of(&e), Some("steady=on cutoff_from=none"));
        let e = recount(e, 5, 28, 0, 23);
        assert_eq!(fields_of(&e), Some("steady=on cutoff_from=none"));
        assert_eq!(format!("{e:#}"), "detail");
        assert_eq!(plain_of(&e), "plain");
        let other = with_fields(anyhow::anyhow!("engine"), "x=1".into());
        assert_eq!(fields_of(&other), None);
        assert_eq!(format!("{other:#}"), "engine");
    }

    /// Every branch that can skip a defaulted restoration, with the engine's
    /// own reason as the code writes it, and the sentence it gets.
    #[test]
    fn every_skipping_branch_gets_its_own_true_sentence() {
        let cases: Vec<(String, &str)> = vec![
            (
                blocked("colour carry is off (single-shot colour cannot show the lens's cutoff)"),
                "the frames do not carry full colour",
            ),
            (
                blocked("the output is not --demosaic"),
                "the output is not a full-colour",
            ),
            (blocked("region repair is on"), "region repair is on"),
            (
                blocked("STREHL_RESTORE is on"),
                "another sharpening setting",
            ),
            (
                blocked("temporal energy is on"),
                "a setting that judges focus across",
            ),
            (blocked("something new"), "a setting of this render"),
            (
                depth_failed(
                    "its depth measurement failed: STREHL_FUSION=depth: only 3908 of 235224 cells \
                     show a focus peak; this stack has no usable depth",
                ),
                "too little of the subject came into focus and went out of it again within the \
                 stack's planes to map its depth (1.7 % of the picture did; over 2 % is needed)",
            ),
            (
                depth_failed(
                    "its depth measurement failed: STREHL_FUSION=depth: 5 placed frames; a depth map \
                     needs at least 7",
                ),
                "only 5 frames could be placed, and mapping the subject's depth needs at least 7",
            ),
            (
                depth_failed(
                    "its depth measurement failed: STREHL_FUSION=depth: the frame is too small for a \
                     depth map",
                ),
                "the picture is too small",
            ),
            (
                depth_failed("its depth measurement failed: a read error"),
                "the subject's depth could not be measured",
            ),
            (
                half_empty(),
                "the frames could not be split into the two halves",
            ),
            (
                too_few_tiles(0, 0, 0, 0),
                "no area of the subject came sharply into focus",
            ),
            (
                too_few_tiles(0, 200, 0, 200),
                "of 200 areas sharp enough to measure the lens, 200 were too bright (near clipping), \
                 leaving none of the 8 it needs, so the lens could not be measured",
            ),
            (
                too_few_tiles(0, 5, 5, 0),
                "of 5 areas sharp enough to measure the lens, 5 lacked the frames to measure them, \
                 leaving none",
            ),
            (
                too_few_tiles(4, 4, 0, 0),
                "only 4 areas were sharp enough to measure the lens, 4 of the 8 it needs, and using \
                 a saved lens value for a short stack is switched off",
            ),
            (
                short_no_stored(4, 4, 0, 0),
                "only 4 areas were sharp enough to measure the lens, 4 of the 8 it needs, and no \
                 checked lens value is saved",
            ),
            (
                unmeasurable_no_stored(),
                "the lens could not be measured on this stack",
            ),
            (engine_error(), "the restoration stopped on an engine error"),
        ];
        for (words, start) in &cases {
            assert!(
                words.starts_with(start),
                "{words}\n  does not start {start:?}"
            );
            assert!(words.ends_with('.'), "{words}");
            assert!(words.contains(SOFTER), "{words}");
            assert!(!words.contains("STREHL_"), "{words}");
            // No internal stage names (the review of 2026-12-14).
            for name in ["gather", "temporal", "tile", "cutoff"] {
                assert!(!words.contains(name), "{name}: {words}");
            }
            assert!(!words.contains('\u{2014}'), "{words}");
        }
        // The longest the counts can make them, against the desktop's 480
        // (`plain_words`) and the event's 480 (`ui-progress.rs`).
        for words in [
            too_few_tiles(7, 200, 200, 200),
            short_no_stored(7, 200, 200, 200),
            depth_failed("only 999999 of 999999 cells show a focus peak"),
            blocked("something new"),
        ] {
            assert!(words.chars().count() <= 400, "{} {words}", words.len());
        }
    }

    #[test]
    fn the_stand_in_condition_is_the_long_paths() {
        assert!(!own_fit_cannot_measure(0.47, 0.01, 0.47));
        assert!(!own_fit_cannot_measure(0.47, 0.09, 0.46));
        assert!(own_fit_cannot_measure(0.900, 0.01, 0.900));
        assert!(own_fit_cannot_measure(0.60, 0.09, 0.90));
    }
}
