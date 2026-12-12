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
//! * [`BLEND_ENV`] `=one`: the blend transfer is 1 at every frequency. The
//!   measured one is still computed and logged, not used, with the median of
//!   each tile's own ratio, split by the tiles' depth extent. Lane
//!   restore-gear round 2 and its review: tiles shallower than a depth of
//!   field read 1.02 to 1.04 (0.96 to 1.02 shallow and tile-weighted, the
//!   review); deeper tiles read 1.3 to 1.7, because two single frames cannot
//!   stand for a merge sharp over that depth; one bright tile can set the
//!   pooled value (the green scarab's 0.50).
use super::*;

pub(super) const STORED_WHEN_SHORT_ENV: &str = "STREHL_RESTORE_STORED_WHEN_SHORT";
pub(super) const BLEND_ENV: &str = "STREHL_RESTORE_BLEND";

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

/// [`BLEND_ENV`]: whether the blend transfer is set to 1.
pub(super) fn blend_one() -> Result<bool> {
    match std::env::var(BLEND_ENV) {
        Err(std::env::VarError::NotPresent) => Ok(false),
        Err(e) => Err(e).context(BLEND_ENV),
        Ok(v) => parse_blend(&v),
    }
}

fn parse_blend(v: &str) -> Result<bool> {
    match v.trim() {
        "" | "measured" => Ok(false),
        "one" => Ok(true),
        other => anyhow::bail!("{BLEND_ENV}={other:?} is not measured or one"),
    }
}

/// The blend transfer a channel's model takes: `measured`, or 1 at every
/// bin under [`BLEND_ENV`]`=one`.
pub(super) fn blend_for(one: bool, measured: Vec<f64>) -> Vec<f64> {
    if one {
        vec![1.0; measured.len()]
    } else {
        measured
    }
}

/// [`BLEND_ENV`]'s log: green's pooled blend transfer at 0.2 and 0.3
/// cycles/px (measured, not used), and over the tiles `(own signal, reference
/// signal, depth extent in frames)` in 0.10-0.20 cycles/px the median of each
/// tile's own ratio, and of the shallower and deeper halves by extent.
pub(super) fn blend_words(at02: f64, at03: f64, tiles: &[(f64, f64, f32)]) -> String {
    let ratio = |t: &(f64, f64, f32)| (t.0.max(0.0) / t.1.max(1e-30)).sqrt();
    let median = |mut v: Vec<f64>| -> Option<f64> {
        v.retain(|x| x.is_finite());
        if v.is_empty() {
            return None;
        }
        v.sort_by(f64::total_cmp);
        Some(v[v.len() / 2])
    };
    let mut words = format!("green pooled at 0.2/0.3 {at02:.3}/{at03:.3}");
    if let Some(m) = median(tiles.iter().map(ratio).collect()) {
        words.push_str(&format!(
            "; per-tile median at 0.10-0.20 {m:.3} over {} tiles",
            tiles.len()
        ));
    }
    let mut by_depth: Vec<&(f64, f64, f32)> = tiles.iter().filter(|t| t.2.is_finite()).collect();
    if by_depth.len() >= 2 {
        by_depth.sort_by(|a, b| a.2.total_cmp(&b.2));
        let half = by_depth.len() / 2;
        let edge = by_depth[half - 1].2;
        let shallow = median(by_depth[..half].iter().map(|t| ratio(t)).collect());
        let deep = median(by_depth[half..].iter().map(|t| ratio(t)).collect());
        if let (Some(a), Some(b)) = (shallow, deep) {
            words.push_str(&format!(
                "; shallower half (depth extent at most {edge:.1} frames) {a:.3}, deeper half {b:.3}"
            ));
        }
    }
    words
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

    #[test]
    fn the_blend_transfer_is_one_everywhere_only_when_asked() {
        let measured = vec![1.08, 1.08, 0.97];
        assert_eq!(blend_for(false, measured.clone()), measured);
        assert_eq!(blend_for(true, measured), vec![1.0; 3]);
        assert!(!parse_blend("measured").unwrap());
        assert!(parse_blend("one").unwrap());
        assert!(parse_blend("1").is_err());
    }

    #[test]
    fn the_blend_log_splits_tiles_by_depth() {
        let tiles = [
            (1.0, 1.0, 1.0),
            (1.0, 1.0, 2.0),
            (4.0, 1.0, 9.0),
            (4.0, 1.0, 12.0),
        ];
        let w = blend_words(1.08, 1.07, &tiles);
        assert!(
            w.contains("shallower half (depth extent at most 2.0 frames) 1.000"),
            "{w}"
        );
        assert!(w.contains("deeper half 2.000"), "{w}");
        assert!(w.contains("over 4 tiles"), "{w}");
    }
}
