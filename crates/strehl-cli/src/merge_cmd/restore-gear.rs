//! Lane restore-gear, round 4: default-off switches for the optical
//! restoration, each separate. Off, each is skipped and a render's bytes are
//! today's.
//!
//! * [`STORED_WHEN_SHORT_ENV`] `=on`: a stack with at least one usable
//!   in-focus tile but fewer than the eight the cutoff fit needs is restored
//!   with a stored cutoff of the same gear ([`super::cutoffs::nearest`]), when
//!   one stands in, instead of not at all. The blend transfer and the spectra
//!   still come from the usable tiles. With no usable tile nothing is
//!   restored. Today the eight-tile test came first and the store was read
//!   only when a fit failed (lane restore-gear, Part 1).
use super::*;

pub(super) const STORED_WHEN_SHORT_ENV: &str = "STREHL_RESTORE_STORED_WHEN_SHORT";

fn on_off(name: &str) -> Result<bool> {
    match std::env::var(name) {
        Err(std::env::VarError::NotPresent) => Ok(false),
        Err(e) => Err(e).context(name.to_string()),
        Ok(v) => parse_on_off(name, &v),
    }
}

fn parse_on_off(name: &str, v: &str) -> Result<bool> {
    match v.trim() {
        "" | "off" => Ok(false),
        "on" => Ok(true),
        other => anyhow::bail!("{name}={other:?} is not on or off"),
    }
}

/// [`STORED_WHEN_SHORT_ENV`].
pub(super) fn stored_when_short() -> Result<bool> {
    on_off(STORED_WHEN_SHORT_ENV)
}

/// What a render does with `used` usable tiles against the `min` the
/// cutoff fit needs.
#[derive(Clone, Copy, Debug, PartialEq)]
pub(super) enum ShortRule {
    /// Enough tiles: measure, as today.
    Measure,
    /// Too few to fit the cutoff, at least one: a stored cutoff, if one
    /// stands in ([`STORED_WHEN_SHORT_ENV`]).
    UseStored,
    /// Not restored (today's rule, and always with no usable tile).
    Refuse,
}

pub(super) fn short_rule(used: usize, min: usize, enabled: bool) -> ShortRule {
    if used >= min.max(1) {
        ShortRule::Measure
    } else if enabled && used >= 1 {
        ShortRule::UseStored
    } else {
        ShortRule::Refuse
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_short_stack_uses_a_stored_cutoff_only_when_asked_and_never_with_no_tile() {
        assert_eq!(short_rule(8, 8, false), ShortRule::Measure);
        assert_eq!(short_rule(8, 8, true), ShortRule::Measure);
        assert_eq!(short_rule(7, 8, false), ShortRule::Refuse);
        assert_eq!(short_rule(7, 8, true), ShortRule::UseStored);
        assert_eq!(short_rule(1, 8, true), ShortRule::UseStored);
        assert_eq!(short_rule(0, 8, true), ShortRule::Refuse);
        assert_eq!(short_rule(0, 1, true), ShortRule::Refuse);
    }

    #[test]
    fn the_switches_refuse_typos() {
        assert!(!parse_on_off("X", "").unwrap());
        assert!(!parse_on_off("X", "off").unwrap());
        assert!(parse_on_off("X", " on ").unwrap());
        assert!(parse_on_off("X", "yes").is_err());
    }
}
