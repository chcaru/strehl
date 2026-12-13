//! Lane restore-gear, round 4: switches for the optical restoration, each
//! separate. Off, each is skipped and a render's bytes are those of before.
//! All are off by default except [`STORED_WHEN_SHORT_ENV`], on by default
//! since the owner's yes of 2026-12-11 ([`STORED_WHEN_SHORT_DEFAULT`]); `off`
//! gives the eight-tile rule of before.
//!
//! * [`STORED_WHEN_SHORT_ENV`] (on unless `=off`): a stack with at least one
//!   usable in-focus tile but fewer than the eight the cutoff fit needs is
//!   restored with a screened stored cutoff of the same gear within
//!   [`FOCUS_WINDOW`] ([`super::cutoffs::nearest_screened`]), when one stands
//!   in, instead of not at all, with a blend transfer of 1 (round 5: the
//!   candidate; the spectra still come from the usable tiles). A stack that
//!   measures its own cutoff is as before. With no usable tile nothing is
//!   restored. Before, the eight-tile test came first and the store was read
//!   only when a fit failed (lane restore-gear, Part 1).
//! * [`BLEND_ENV`] `=one`: the blend transfer is 1 at every frequency. The
//!   measured one is still computed and logged, not used, with the median of
//!   each tile's own ratio, split by the tiles' depth extent. Lane
//!   restore-gear round 2 and its review: tiles shallower than a depth of
//!   field read 1.02 to 1.04 (0.96 to 1.02 shallow and tile-weighted, the
//!   review); deeper tiles read 1.3 to 1.7, because two single frames cannot
//!   stand for a merge sharp over that depth; one bright tile can set the
//!   pooled value (the green scarab's 0.50).
//! * [`BLEND_ENV`] `=floor` (round 5, an experiment arm): the measured
//!   blend transfer held at no less than [`BLEND_FLOOR`] on every stack.
//! * [`CUTOFF_CHECK_ENV`] `=on`: two checks on the cutoff used, in the log
//!   and as `check=` in the desktop's report. A, when the cutoff is not the
//!   stack's own fit: green's own fit over the green cutoff used, flagged
//!   outside 0.90 to 1.10 (the review of round 2: green's own fit, not the
//!   joint fit, which reads B5 22 % high). B, one-sided and physical: green's
//!   pooled reference signal-to-noise between the cutoff used and 0.47
//!   cycles/px; diffraction passes nothing above the true cutoff, so over 1
//!   says the cutoff used is too low. Neither changes a pixel.
use super::*;

pub(super) const STORED_WHEN_SHORT_ENV: &str = "STREHL_RESTORE_STORED_WHEN_SHORT";
pub(super) const BLEND_ENV: &str = "STREHL_RESTORE_BLEND";
pub(super) const CUTOFF_CHECK_ENV: &str = "STREHL_RESTORE_CUTOFF_CHECK";

/// Check A's band: green's own fit over the green cutoff used.
pub(super) const OWN_OVER_USED: (f64, f64) = (0.90, 1.10);
/// Check B reads the pooled signal-to-noise up to this frequency.
pub(super) const PAST_CUTOFF_TO: f64 = 0.47;
/// Check B flags a pooled signal-to-noise over this.
pub(super) const PAST_CUTOFF_SNR: f64 = 1.0;

/// [`STORED_WHEN_SHORT_ENV`] unset or empty.
pub(super) const STORED_WHEN_SHORT_DEFAULT: bool = true;

/// A switch read as `on` or `off`; unset or empty gives `default`.
fn switch(name: &str, default: bool) -> Result<bool> {
    match std::env::var(name) {
        Err(std::env::VarError::NotPresent) => Ok(default),
        Err(e) => Err(e).context(name.to_string()),
        Ok(v) => parse_switch(name, &v, default),
    }
}

fn parse_switch(name: &str, v: &str, default: bool) -> Result<bool> {
    match v.trim() {
        "" => Ok(default),
        "off" => Ok(false),
        "on" => Ok(true),
        other => anyhow::bail!("{name}={other:?} is not on or off"),
    }
}

/// [`STORED_WHEN_SHORT_ENV`], on unless set to `off`.
pub(super) fn stored_when_short() -> Result<bool> {
    switch(STORED_WHEN_SHORT_ENV, STORED_WHEN_SHORT_DEFAULT)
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
    Ok(blend_mode()? == BlendMode::One)
}

/// [`BLEND_ENV`]'s three values (experiment arms).
#[derive(Clone, Copy, Debug, PartialEq)]
pub(super) enum BlendMode {
    /// Today's: the transfer measured on the tiles.
    Measured,
    /// 1 at every frequency.
    One,
    /// The measured transfer held at no less than [`BLEND_FLOOR`] (round 5,
    /// the review's suggestion: lift is only reduced, never raised).
    Floor,
}

/// [`BLEND_ENV`]`=floor`'s least value.
pub(super) const BLEND_FLOOR: f64 = 0.95;

/// [`BLEND_ENV`].
pub(super) fn blend_mode() -> Result<BlendMode> {
    match std::env::var(BLEND_ENV) {
        Err(std::env::VarError::NotPresent) => Ok(BlendMode::Measured),
        Err(e) => Err(e).context(BLEND_ENV),
        Ok(v) => parse_blend_mode(&v),
    }
}

#[cfg(test)]
fn parse_blend(v: &str) -> Result<bool> {
    Ok(parse_blend_mode(v)? == BlendMode::One)
}

fn parse_blend_mode(v: &str) -> Result<BlendMode> {
    match v.trim() {
        "" | "measured" => Ok(BlendMode::Measured),
        "one" => Ok(BlendMode::One),
        "floor" => Ok(BlendMode::Floor),
        other => anyhow::bail!("{BLEND_ENV}={other:?} is not measured, one or floor"),
    }
}

/// The measured transfer held at no less than `floor`.
pub(super) fn floored(measured: Vec<f64>, floor: f64) -> Vec<f64> {
    measured.into_iter().map(|v| v.max(floor)).collect()
}

/// Whether a render's model takes a blend transfer of 1: under the
/// experiment [`BLEND_ENV`]`=one` on every stack, and under
/// [`STORED_WHEN_SHORT_ENV`] on the short path only (`short`).
pub(super) fn blend_is_one(experiment: bool, short: bool) -> bool {
    experiment || short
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

/// The fit grid's ends (core `fit_cutoff`, `fit_cutoff_joint`): a value
/// within two steps of either is not a measurement of the cutoff.
pub(super) const GRID: (f64, f64, f64) = (0.40, 0.90, 0.004);
/// Screen: red's own fit over green's at most this (diffraction gives 0.89;
/// clean stacks read 0.95 to 1.04; B5 today 1.30, B1 1.18).
pub(super) const RED_OVER_GREEN_MAX: f64 = 1.10;
/// Screen: effective tiles by power at least this (round 3: green's
/// left-out errors within 4.2 % from 8 up; the 8-tile stacks read 3.1-4.5).
pub(super) const MIN_EFFECTIVE_TILES: f64 = 8.0;
/// The candidate's focus window, units (the cutoff moves 1.4 to 2.6 % per
/// 1 000 units on this lens; today's window is 16 000).
pub(super) const FOCUS_WINDOW: f64 = 1_000.0;

/// Round 7, an experiment arm (default off): which reference channels enter
/// the joint cutoff fit. A channel left out is handed to the fit as an
/// all-zero spectrum, which adds nothing at any candidate, so `rgb` (unset)
/// is the shipped fit byte for byte. Its relative residual is then summed
/// over fewer channels.
pub(super) const JOINT_CHANNELS_ENV: &str = "STREHL_RESTORE_JOINT_CHANNELS";
/// `visible`: a channel whose cube-root zero is absent or at or past this
/// (the fit window's end) is left out.
pub(super) const VISIBLE_ZERO_MAX: f64 = 0.49;

/// [`JOINT_CHANNELS_ENV`].
#[derive(Clone, Copy, Debug, PartialEq)]
pub(super) enum JointChannels {
    /// Red, green and blue: the shipped fit.
    All,
    /// Red and green (`rg`).
    NoBlue,
    /// Green, and red or blue where its own spectrum falls to a zero inside
    /// the window (`visible`).
    Visible,
}

pub(super) fn parse_joint_channels(v: &str) -> Result<JointChannels> {
    match v.trim() {
        "" | "rgb" => Ok(JointChannels::All),
        "rg" => Ok(JointChannels::NoBlue),
        "visible" => Ok(JointChannels::Visible),
        other => anyhow::bail!("{JOINT_CHANNELS_ENV}={other:?} is not rgb, rg or visible"),
    }
}

/// [`JOINT_CHANNELS_ENV`], `rgb` when unset.
pub(super) fn joint_channels() -> Result<JointChannels> {
    match std::env::var(JOINT_CHANNELS_ENV) {
        Err(std::env::VarError::NotPresent) => Ok(JointChannels::All),
        Err(e) => Err(e).context(JOINT_CHANNELS_ENV),
        Ok(v) => parse_joint_channels(&v),
    }
}

/// The channels the joint fit takes, given each channel's cube-root zero.
pub(super) fn joint_use(mode: JointChannels, zeros: [Option<f64>; 3]) -> [bool; 3] {
    match mode {
        JointChannels::All => [true; 3],
        JointChannels::NoBlue => [true, true, false],
        JointChannels::Visible => {
            std::array::from_fn(|c| c == 1 || zeros[c].is_some_and(|z| z < VISIBLE_ZERO_MAX))
        }
    }
}

/// Lane restore-gear, R3 (default off): the restoration's target family.
/// `gaussian` (unset) is today's; `aperture` is restoration.md R3's
/// `MTF_diff(f / fc)^g` with the Detail budget choosing `g`
/// ([`strehl_core::optical_restore::choose_aperture`]). Natural and a given
/// sigma keep the Gaussian.
pub(super) const TARGET_ENV: &str = "STREHL_RESTORE_TARGET";

/// [`TARGET_ENV`].
#[derive(Clone, Copy, Debug, PartialEq)]
pub(super) enum TargetFamily {
    Gaussian,
    Aperture,
}

pub(super) fn parse_target_family(v: &str) -> Result<TargetFamily> {
    match v.trim() {
        "" | "gaussian" => Ok(TargetFamily::Gaussian),
        "aperture" => Ok(TargetFamily::Aperture),
        other => anyhow::bail!("{TARGET_ENV}={other:?} is not gaussian or aperture"),
    }
}

/// [`TARGET_ENV`], `gaussian` when unset.
pub(super) fn target_family() -> Result<TargetFamily> {
    match std::env::var(TARGET_ENV) {
        Err(std::env::VarError::NotPresent) => Ok(TargetFamily::Gaussian),
        Err(e) => Err(e).context(TARGET_ENV),
        Ok(v) => parse_target_family(&v),
    }
}

/// Whether `v` sits within two grid steps of the fit grid's floor or ceiling.
pub(super) fn at_grid_end(v: f64) -> bool {
    let (floor, ceiling, step) = GRID;
    v <= floor + 2.0 * step + 1e-9 || v >= ceiling - 2.0 * step - 1e-9
}

/// `(sum p)^2 / sum p^2` over tile powers `p` (negatives as 0).
pub(super) fn effective_tiles(powers: &[f64]) -> f64 {
    let (s, s2) = powers
        .iter()
        .map(|p| p.max(0.0))
        .fold((0.0, 0.0), |(s, s2), p| (s + p, s2 + p * p));
    if s2 > 0.0 { s * s / s2 } else { 0.0 }
}

/// The screen a fit must pass to be stored and read by the candidate:
/// `joint` the joint green fit, `own` each channel's own fit, `n_eff` the
/// effective tiles, `past` green's pooled reference signal-to-noise from
/// `joint` to 0.47 cycles/px.
pub(super) fn screen(
    joint: f64,
    own: [f64; 3],
    n_eff: f64,
    past: Option<f64>,
) -> super::cutoffs::Screen {
    let mut reasons = Vec::new();
    if at_grid_end(joint) {
        reasons.push(format!("the joint fit ({joint:.3}) sits at its grid's end"));
    }
    // Green's own fit only at the ceiling (no roll-off measured): near the
    // floor it can be interior (round 5; the joint fit covers the floor).
    if own[1] >= GRID.1 - 2.0 * GRID.2 - 1e-9 {
        reasons.push(format!(
            "green's own fit ({:.3}) sits at its grid's ceiling",
            own[1]
        ));
    }
    let rog = own[0] / own[1];
    if rog > RED_OVER_GREEN_MAX {
        reasons.push(format!(
            "red's own fit is {rog:.2} x green's (diffraction gives 0.89; over {RED_OVER_GREEN_MAX:.2})"
        ));
    }
    if n_eff < MIN_EFFECTIVE_TILES {
        reasons.push(format!(
            "{n_eff:.1} effective tiles by power (fewer than {MIN_EFFECTIVE_TILES:.0})"
        ));
    }
    if past.is_some_and(|v| v > PAST_CUTOFF_SNR) {
        reasons.push(format!(
            "green signal past the fitted cutoff (signal-to-noise {:.2}, over {PAST_CUTOFF_SNR:.0})",
            past.unwrap_or(f64::NAN)
        ));
    }
    super::cutoffs::Screen {
        version: super::cutoffs::SCREEN_VERSION,
        pass: reasons.is_empty(),
        effective_tiles: n_eff,
        red_over_green: own[0] / own[1],
        signal_past_cutoff: past,
        reasons,
    }
}

/// [`CUTOFF_CHECK_ENV`], off unless set to `on`.
pub(super) fn cutoff_check_on() -> Result<bool> {
    switch(CUTOFF_CHECK_ENV, false)
}

/// [`CUTOFF_CHECK_ENV`]'s result.
#[derive(Clone, Debug, PartialEq)]
pub(super) struct Check {
    /// A: green's own fit over the green cutoff used, when the cutoff used
    /// is not the stack's own fit.
    pub own_over_used: Option<f64>,
    pub a_flagged: bool,
    /// A does not apply: green's own fit sits at its grid's ceiling (round 5:
    /// the green scarab under windows-first read 0.900, 1.17 x its seed).
    pub a_exempt: bool,
    /// B: green's pooled reference signal-to-noise from the cutoff used to
    /// [`PAST_CUTOFF_TO`] (count-weighted); `None` with no bin there.
    pub past_snr: Option<f64>,
    pub b_flagged: bool,
}

impl Check {
    /// The desktop's one-token summary (`check=`).
    pub(super) fn token(&self) -> String {
        let mut parts = Vec::new();
        if self.a_flagged {
            parts.push(format!(
                "own-fit-{:.2}-of-cutoff-used",
                self.own_over_used.unwrap_or(f64::NAN)
            ));
        }
        if self.b_flagged {
            parts.push(format!(
                "signal-past-cutoff-{:.2}",
                self.past_snr.unwrap_or(f64::NAN)
            ));
        }
        if parts.is_empty() {
            "ok".into()
        } else {
            parts.join(",")
        }
    }
}

/// The checks on a green cutoff `used`: `own` is green's own fit, `own_used`
/// whether `used` is the stack's own measurement (then check A does not
/// apply); `signal`, `noise`, `count` the green reference spectrum per bin at
/// `centres`.
pub(super) fn cutoff_check(
    own: f64,
    used: f64,
    own_used: bool,
    centres: &[f64],
    signal: &[f64],
    noise: &[f64],
    count: &[f64],
) -> Check {
    // Exempt at the grid's ceiling only (no roll-off measured): near the
    // floor green's own fit can be interior (round 5's screen; third pass).
    let a_exempt = !own_used && own >= GRID.1 - 2.0 * GRID.2 - 1e-9;
    let own_over_used = (!own_used && !a_exempt && used > 0.0).then(|| own / used);
    let a_flagged =
        own_over_used.is_some_and(|r| !(OWN_OVER_USED.0..=OWN_OVER_USED.1).contains(&r));
    let (mut s, mut n) = (0.0f64, 0.0f64);
    for (i, &f) in centres.iter().enumerate() {
        if f >= used && f < PAST_CUTOFF_TO {
            s += count[i] * signal[i];
            n += count[i] * noise[i].max(0.0);
        }
    }
    let past_snr = (n > 0.0).then(|| s / n);
    Check {
        own_over_used,
        a_flagged,
        a_exempt,
        past_snr,
        b_flagged: past_snr.is_some_and(|v| v > PAST_CUTOFF_SNR),
    }
}

/// [`CUTOFF_CHECK_ENV`]'s log line for `check` on the green cutoff `used`
/// (taken from `source`: "measured", "stored" or "given"), green's own fit
/// `own` and the fit's grid floor `floor`.
pub(super) fn check_words(check: &Check, own: f64, used: f64, source: &str, floor: f64) -> String {
    let a = match check.own_over_used {
        None if check.a_exempt => format!(
            "A: not applicable (green's own fit {own:.3} sits at its grid's ceiling, so it measures \
             no cutoff)"
        ),
        None => format!("A: not applicable (the cutoff used, {used:.3}, is this stack's own fit)"),
        Some(r) => format!(
            "A: green's own fit {own:.3}{} is {r:.2} x the {source} cutoff {used:.3}: {}",
            if own <= floor + 1e-9 {
                " (at its grid floor)"
            } else {
                ""
            },
            if check.a_flagged {
                "OUTSIDE 0.90-1.10 -- the value used may not suit this stack; check that the lens, \
                 converter, aperture and focus are as recorded"
            } else {
                "within 0.90-1.10"
            }
        ),
    };
    let b = match check.past_snr {
        None => "B: no bin between the cutoff used and 0.47 cycles/px".to_string(),
        Some(v) => format!(
            "B: green reference signal-to-noise from {used:.3} to {PAST_CUTOFF_TO} cycles/px pooled {v:.2}: {}",
            if check.b_flagged {
                "OVER 1 -- signal where diffraction at that cutoff passes none, so the cutoff used looks \
                 too low"
            } else {
                "at most 1"
            }
        ),
    };
    format!("{a}; {b}")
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
        for default in [false, true] {
            assert_eq!(parse_switch("X", "", default).unwrap(), default);
            assert_eq!(parse_switch("X", " ", default).unwrap(), default);
            assert!(!parse_switch("X", "off", default).unwrap());
            assert!(parse_switch("X", " on ", default).unwrap());
            assert!(parse_switch("X", "yes", default).is_err());
            assert!(parse_switch("X", "true", default).is_err());
        }
    }

    #[test]
    fn a_short_stack_takes_a_stored_fit_unless_set_off() {
        // The owner's yes of 2026-12-11: on by default, `off` gives the
        // eight-tile rule of before, byte for byte.
        let rule = |v: &str| parse_switch("X", v, STORED_WHEN_SHORT_DEFAULT).unwrap();
        assert!(rule(""));
        assert!(rule("on"));
        assert!(!rule("off"));
        assert_eq!(short_rule(7, 8, rule("")), ShortRule::UseStored);
        assert_eq!(short_rule(7, 8, rule("off")), ShortRule::Refuse);
        assert_eq!(short_rule(0, 8, rule("")), ShortRule::Refuse);
        assert_eq!(short_rule(8, 8, rule("")), ShortRule::Measure);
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

    /// The review's planted input: B5 under windows-first, green's own fit
    /// 0.448 against a stored 0.399 (1.12): check A flags it; against 0.437
    /// it does not; with the stack's own fit used it does not apply.
    #[test]
    fn check_a_flags_own_fit_outside_ten_percent_of_the_cutoff_used() {
        let c = core::centres();
        let zero = vec![0.0; c.len()];
        let one = vec![1.0; c.len()];
        let k = cutoff_check(0.448, 0.399, false, &c, &zero, &one, &one);
        assert!(k.a_flagged, "{k:?}");
        assert!((k.own_over_used.unwrap() - 0.448 / 0.399).abs() < 1e-12);
        let k = cutoff_check(0.448, 0.437, false, &c, &zero, &one, &one);
        assert!(!k.a_flagged, "{k:?}");
        let k = cutoff_check(0.448, 0.448, true, &c, &zero, &one, &one);
        assert_eq!(k.own_over_used, None);
        assert!(!k.a_flagged);
    }

    /// Check B: signal twice the noise below 0.44 flags a cutoff of 0.37
    /// (signal where diffraction at 0.37 passes none) and not one of 0.44.
    #[test]
    fn check_b_flags_correlated_signal_past_the_cutoff_used() {
        let c = core::centres();
        let signal: Vec<f64> = c
            .iter()
            .map(|f| if *f < 0.44 { 2.0 } else { 0.0 })
            .collect();
        let noise = vec![1.0; c.len()];
        let count = vec![1.0; c.len()];
        let k = cutoff_check(0.37, 0.37, true, &c, &signal, &noise, &count);
        assert!(k.b_flagged, "{k:?}");
        assert!(k.past_snr.unwrap() > PAST_CUTOFF_SNR);
        let k = cutoff_check(0.44, 0.44, true, &c, &signal, &noise, &count);
        assert!(!k.b_flagged, "{k:?}");
        assert_eq!(k.token(), "ok");
    }

    /// Round 5: the candidate sets the blend transfer to 1 on the short path
    /// only; a stack that measures its own cutoff keeps today's transfer.
    #[test]
    fn the_short_path_takes_a_blend_transfer_of_one_and_only_it() {
        assert!(!blend_is_one(false, false));
        assert!(blend_is_one(false, true));
        assert!(blend_is_one(true, false));
        assert!(blend_is_one(true, true));
    }

    /// Round 5's screen on the round's stacks: the product stack passes; B5
    /// today (red 1.30 x green, 4.5 effective tiles) fails on both; a green
    /// fit at the ceiling, a joint fit at the floor and signal past the cutoff
    /// each fail alone.
    #[test]
    fn the_screen_keeps_the_product_stack_and_refuses_b5s_contaminated_fit() {
        let prod = screen(0.464, [0.424, 0.436, 0.544], 20.4, Some(0.05));
        assert!(prod.pass, "{prod:?}");
        let b5 = screen(0.572, [0.612, 0.472, 0.544], 4.5, Some(0.2));
        assert!(!b5.pass);
        assert_eq!(b5.reasons.len(), 2, "{b5:?}");
        assert!(!screen(0.700, [0.800, 0.900, 0.900], 30.0, Some(0.0)).pass);
        assert!(!screen(0.404, [0.400, 0.420, 0.480], 30.0, Some(0.0)).pass);
        assert!(!screen(0.464, [0.424, 0.436, 0.544], 20.4, Some(2.1)).pass);
        assert!(at_grid_end(0.408) && at_grid_end(0.892) && !at_grid_end(0.436));
        assert!((effective_tiles(&[1.0, 1.0, 1.0, 1.0]) - 4.0).abs() < 1e-12);
        assert!((effective_tiles(&[10.0, 0.0, -1.0]) - 1.0).abs() < 1e-12);
    }

    /// Round 5: green's own fit at the grid's ceiling (the green scarab under
    /// windows-first, 0.900 against its seed 0.768) or floor measures no
    /// cutoff, so check A does not apply and raises nothing.
    #[test]
    fn check_a_does_not_apply_when_greens_own_fit_sits_at_the_grid_end() {
        let c = core::centres();
        let zero = vec![0.0; c.len()];
        let one = vec![1.0; c.len()];
        // At the ceiling (the green scarab under windows-first, the ladder):
        // exempt, nothing raised.
        let k = cutoff_check(0.900, 0.768, false, &c, &zero, &one, &one);
        assert!(
            !k.a_flagged && k.a_exempt && k.own_over_used.is_none(),
            "{k:?}"
        );
        assert_eq!(k.token(), "ok");
        // Near the floor green can be interior (six stacks near 59 800 read
        // 0.400-0.408, unchanged with the floor at 0.30): A applies there, and
        // a stored value far under it is flagged (third review pass).
        let k = cutoff_check(0.404, 0.360, false, &c, &zero, &one, &one);
        assert!(k.a_flagged && !k.a_exempt, "{k:?}");
        let k = cutoff_check(0.448, 0.399, false, &c, &zero, &one, &one);
        assert!(k.a_flagged && !k.a_exempt, "{k:?}");
    }

    /// Round 5's experiment arm: the measured transfer held at no less than
    /// 0.95 (the green scarab's 0.50 rises; the deep stacks' 1.07 stays).
    #[test]
    fn the_floor_arm_raises_only_a_transfer_under_the_floor() {
        assert_eq!(parse_blend_mode("floor").unwrap(), BlendMode::Floor);
        assert_eq!(
            floored(vec![0.50, 0.97, 1.07], BLEND_FLOOR),
            vec![0.95, 0.97, 1.07]
        );
    }

    /// Round 5, from the offline screen of every probe: near focus 59 800
    /// green's own fit reads 0.400 to 0.408 on six rich stacks, and the
    /// review verified these are interior (unchanged with the grid's floor at
    /// 0.30). A green fit near the floor with an interior joint fit must not
    /// be rejected; one at the ceiling (no roll-off) still is.
    #[test]
    fn green_near_the_floor_with_an_interior_joint_fit_is_kept() {
        let held = screen(0.436, [0.400, 0.404, 0.520], 54.4, Some(0.0));
        assert!(held.pass, "{held:?}");
        assert!(!screen(0.700, [0.800, 0.900, 0.900], 30.0, Some(0.0)).pass);
    }

    #[test]
    fn the_joint_fit_takes_every_channel_unless_asked() {
        assert_eq!(parse_joint_channels("").unwrap(), JointChannels::All);
        assert_eq!(parse_joint_channels(" rgb ").unwrap(), JointChannels::All);
        assert_eq!(parse_joint_channels("rg").unwrap(), JointChannels::NoBlue);
        assert_eq!(
            parse_joint_channels("visible").unwrap(),
            JointChannels::Visible
        );
        assert!(parse_joint_channels("gb").is_err());
        let zeros = [Some(0.41), Some(0.42), None];
        assert_eq!(joint_use(JointChannels::All, zeros), [true, true, true]);
        assert_eq!(joint_use(JointChannels::NoBlue, zeros), [true, true, false]);
        // Visible: a channel whose cube-root zero is absent or past the fit
        // window's end is left out; green always stays.
        assert_eq!(
            joint_use(JointChannels::Visible, zeros),
            [true, true, false]
        );
        assert_eq!(
            joint_use(JointChannels::Visible, [Some(0.493), None, Some(0.452)]),
            [false, true, true]
        );
    }

    #[test]
    fn the_target_is_the_gaussian_unless_asked() {
        assert_eq!(parse_target_family("").unwrap(), TargetFamily::Gaussian);
        assert_eq!(
            parse_target_family(" gaussian ").unwrap(),
            TargetFamily::Gaussian
        );
        assert_eq!(
            parse_target_family("aperture").unwrap(),
            TargetFamily::Aperture
        );
        assert!(parse_target_family("g").is_err());
    }
}
