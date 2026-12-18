//! Lane qf-cutoff (quality fixes of 2026-12-18, log entry Q16): a restoration
//! cutoff that does not move between renders of one capture.
//!
//! [`ENV`] (`on`; off by default, and `off` or unset is the build before,
//! byte for byte). Today a stack with enough in-focus tiles restores on its
//! own joint fit whether or not that fit passes the store's screen, and when
//! the fit cannot measure it borrows the nearest stored fit of its gear within
//! 16 000 focus units, screened or not, so another magnification's value can
//! stand in. At the close-up the tiles are few and near clipping: renders of
//! one capture fitted green 0.424 to 0.460, the 0.460 lifted by a blue fit of
//! 0.764 that shows no roll-off of its own (the quality hunt's log, Q16).
//!
//! With [`ENV`] on, in this order:
//!
//! 1. A joint fit that measures (under the ceiling, within the residual
//!    limit) and passes the screen is used and stored as today, unchanged.
//! 2. Otherwise a screened stored fit of the same gear (camera, lens and
//!    converter, aperture, system model) within the short path's focus window
//!    (`gear_rules::FOCUS_WINDOW`, 1 000 units), never this capture's own:
//!    the reader the short path already uses (`stand_in_screened`).
//! 3. Otherwise green's own fit, when it stands on its own ([`Own`]): not at
//!    its grid's ceiling, its roll-off reaching zero inside the fit window,
//!    and no green signal past it. A joint fit that failed the screen is never
//!    used, so a channel that fails its own test cannot lift the cutoff.
//! 4. Otherwise not restored, with the reason in plain words. Nothing is
//!    borrowed from another focus band or from an unscreened record.
//!
//! No new saved state: the store is written only where it is today (a
//! passing joint fit, with its screen), and read only through the screened
//! reader. The log gains one line ("steady cutoff   : ...") and the desktop's
//! `event=optical-restore` line gains tokens ([`Report::tokens`]); every
//! field that was there stays.
use super::*;

pub(super) const ENV: &str = "STREHL_RESTORE_STEADY_CUTOFF";

/// [`ENV`], off unless `on`; a typo is an error.
pub(super) fn on() -> Result<bool> {
    match std::env::var(ENV) {
        Err(std::env::VarError::NotPresent) => Ok(false),
        Err(e) => Err(e).context(ENV),
        Ok(v) => parse(&v),
    }
}

fn parse(v: &str) -> Result<bool> {
    match v.trim() {
        "" | "off" => Ok(false),
        "on" => Ok(true),
        other => anyhow::bail!("{ENV}={other:?} is not on or off"),
    }
}

/// The end of the fit window (`core::fit_cutoff`): a roll-off whose zero lies
/// past it was not seen.
pub(super) const WINDOW_END: f64 = 0.49;

/// Why a channel's own fit does not stand on its own.
#[derive(Clone, Copy, Debug, PartialEq)]
pub(super) enum Fails {
    /// The fit sits within two steps of the grid's ceiling: no roll-off seen.
    Ceiling,
    /// The cube root of its signal reaches no zero inside the fit window
    /// (the close-up's blue, fitted 0.764).
    NoZero,
    /// (Green only.) Its reference signal-to-noise from its own fit to 0.47
    /// cycles/px is over 1: signal where that cutoff passes none.
    SignalPast,
}

impl Fails {
    fn token(self) -> &'static str {
        match self {
            Self::Ceiling => "ceiling",
            Self::NoZero => "no-zero",
            Self::SignalPast => "signal-past",
        }
    }

    fn words(self) -> &'static str {
        match self {
            Self::Ceiling => "sits at its grid's ceiling, so it measures no roll-off",
            Self::NoZero => "its roll-off reaches no zero inside the fit window",
            Self::SignalPast => "its reference carries signal past it",
        }
    }
}

/// One channel's own fit and its own test.
#[derive(Clone, Debug, PartialEq)]
pub(super) struct Own {
    pub fit: f64,
    pub cube_root: Option<f64>,
    pub fails: Option<Fails>,
}

impl Own {
    /// A channel's own fit `fit` with its cube-root zero; `past` is its
    /// reference signal-to-noise from `fit` to 0.47 cycles/px where it is
    /// known (green).
    pub(super) fn of(fit: f64, cube_root: Option<f64>, past: Option<f64>) -> Self {
        let (_, ceiling, step) = gear_rules::GRID;
        let fails = if fit >= ceiling - 2.0 * step - 1e-9 {
            Some(Fails::Ceiling)
        } else if !cube_root.is_some_and(|z| z.is_finite() && z <= WINDOW_END) {
            Some(Fails::NoZero)
        } else if past.is_some_and(|v| v > gear_rules::PAST_CUTOFF_SNR) {
            Some(Fails::SignalPast)
        } else {
            None
        };
        Self {
            fit,
            cube_root,
            fails,
        }
    }

    pub(super) fn stands(&self) -> bool {
        self.fails.is_none()
    }

    fn token(&self) -> String {
        format!("{:.3}:{}", self.fit, self.fails.map_or("ok", Fails::token))
    }

    fn words(&self, name: &str) -> String {
        format!(
            "{name} {:.3} (cube-root {}) {}",
            self.fit,
            self.cube_root.map_or("-".into(), |v| format!("{v:.3}")),
            match self.fails {
                None => "stands".to_string(),
                Some(f) => format!("fails: {}", f.words()),
            }
        )
    }
}

/// Where the cutoff a render restores with came from, under [`ENV`].
#[derive(Clone, Copy, Debug, PartialEq)]
pub(super) enum Used {
    /// This stack's joint fit, which measures and passes the screen.
    Joint,
    /// A screened stored fit of this gear within the focus window.
    Stored,
    /// Green's own fit, which stands.
    Green,
    /// Nothing stands: not restored.
    None,
    /// Given by the environment (`STREHL_OPTICAL_RESTORE_CUTOFF`), before
    /// any rule.
    Given,
}

impl Used {
    /// The source of a restored render's cutoff, read from its event's
    /// leading fields (`state=measured|stored|given`, `fit=green`).
    pub(super) fn of_event(event: &str) -> Self {
        let mut fields = event.split_whitespace();
        match fields.next() {
            Some("state=stored") => Self::Stored,
            Some("state=given") => Self::Given,
            Some("state=measured") if event.split_whitespace().any(|t| t == "fit=green") => {
                Self::Green
            }
            Some("state=measured") => Self::Joint,
            _ => Self::None,
        }
    }
}

/// The rule's order, given what the render found: `measured` (the joint fit
/// under the ceiling and within the residual limit), `pass` (the screen),
/// `stored` (a screened stored fit in the focus window exists) and green's
/// own test.
pub(super) fn decide(measured: bool, pass: bool, stored: bool, green: &Own) -> Used {
    if measured && pass {
        Used::Joint
    } else if stored {
        Used::Stored
    } else if green.stands() {
        Used::Green
    } else {
        Used::None
    }
}

/// What the render found about its own fit, for [`decide`] and the report.
#[derive(Clone, Debug)]
pub(super) struct Found {
    pub screen: super::cutoffs::Screen,
    pub own: [Own; 3],
}

/// The screen's failed tests as short tokens (from its recorded numbers and
/// the fits it was given).
fn screen_tokens(s: &super::cutoffs::Screen, joint: f64, green_own: f64) -> Vec<&'static str> {
    let (_, ceiling, step) = gear_rules::GRID;
    let mut t = Vec::new();
    if gear_rules::at_grid_end(joint) {
        t.push("grid-end");
    }
    if green_own >= ceiling - 2.0 * step - 1e-9 {
        t.push("green-ceiling");
    }
    if s.red_over_green > gear_rules::RED_OVER_GREEN_MAX {
        t.push("red-over-green");
    }
    if s.effective_tiles < gear_rules::MIN_EFFECTIVE_TILES {
        t.push("effective-tiles");
    }
    if s.signal_past_cutoff
        .is_some_and(|v| v > gear_rules::PAST_CUTOFF_SNR)
    {
        t.push("signal-past");
    }
    t
}

/// The account a render gives under [`ENV`]: the log's line and the
/// desktop's tokens.
#[derive(Clone, Debug)]
pub(super) struct Report {
    pub used: Used,
    pub cutoff: Option<f64>,
    pub joint: f64,
    pub found: Found,
    /// The designed noise rise and the Detail budget, when a budget chose
    /// the target; `within` false when even the widest target exceeds it.
    pub rise: Option<(f64, f64, bool)>,
}

impl Report {
    /// The tokens added to `event=optical-restore` (additive; no existing
    /// field changes):
    ///
    /// * `steady=on`;
    /// * `cutoff_from=fitted|stored-band|none`, and with this stack's joint
    ///   fit `fit=joint` (green's own fit is the event's own `fit=green`,
    ///   so each line carries one `fit=` token);
    /// * `own=R:G:B`, each channel's own fit and its own test, as
    ///   `0.428:ok` or `0.764:no-zero` (`ceiling`, `signal-past`), joined by
    ///   commas;
    /// * `screen=pass` or `screen=fail:<tests>` (`grid-end`,
    ///   `green-ceiling`, `red-over-green`, `effective-tiles`,
    ///   `signal-past`, joined by `+`), and `n_eff=` the effective tiles;
    /// * with a budget, `rise=` the designed noise rise, `budget=` the
    ///   Detail budget and `rise_within=yes|no`.
    pub(super) fn tokens(&self) -> String {
        let from = match self.used {
            Used::Joint => "cutoff_from=fitted fit=joint",
            // The event already carries `fit=green` (`Used::of_event` reads
            // it there): one `fit=` token per line (review qf-cutoff).
            Used::Green => "cutoff_from=fitted",
            Used::Stored => "cutoff_from=stored-band",
            Used::None => "cutoff_from=none",
            Used::Given => "cutoff_from=given",
        };
        let own: Vec<String> = self.found.own.iter().map(Own::token).collect();
        let failed = screen_tokens(&self.found.screen, self.joint, self.found.own[1].fit);
        let screen = if self.found.screen.pass {
            "pass".to_string()
        } else if failed.is_empty() {
            "fail".to_string()
        } else {
            format!("fail:{}", failed.join("+"))
        };
        let mut t = format!(
            "steady=on {from} own={} screen={screen} n_eff={:.1}",
            own.join(","),
            self.found.screen.effective_tiles
        );
        if let Some((rise, budget, within)) = self.rise {
            t.push_str(&format!(
                " rise={rise:.2} budget={budget:.2} rise_within={}",
                if within { "yes" } else { "no" }
            ));
        }
        t
    }

    /// The log's line.
    pub(super) fn line(&self) -> String {
        let used = match (self.used, self.cutoff) {
            (Used::Joint, Some(c)) => format!(
                "this stack's joint fit {c:.3}, which passes the screen (used and stored as before)"
            ),
            (Used::Stored, Some(c)) => format!(
                "the screened stored fit {c:.3} of this lens, converter and aperture within {:.0} focus \
                 units, because this stack's own fit (joint {:.3}) fails the screen",
                gear_rules::FOCUS_WINDOW,
                self.joint
            ),
            (Used::Given, Some(c)) => format!("{c:.3}, given by the environment before any rule"),
            (Used::Green, Some(c)) => format!(
                "green's own fit {c:.3}, because the joint fit ({:.3}) fails the screen and no \
                 screened fit of this gear is stored within {:.0} focus units",
                self.joint,
                gear_rules::FOCUS_WINDOW
            ),
            _ => format!(
                "NONE, not restored: the joint fit ({:.3}) fails the screen, no screened fit of this \
                 gear is stored within {:.0} focus units, and green's own fit does not stand",
                self.joint,
                gear_rules::FOCUS_WINDOW
            ),
        };
        let s = &self.found.screen;
        let screen = if s.pass {
            "passes".to_string()
        } else {
            format!("fails ({})", s.reasons.join("; "))
        };
        let rise = match self.rise {
            None => String::new(),
            Some((rise, budget, within)) => format!(
                "; designed noise rise x{rise:.2} against the budget x{budget:.2}: {}",
                if within {
                    "within it"
                } else {
                    "OVER it (even the widest target exceeds the budget)"
                }
            ),
        };
        format!(
            "steady cutoff   : ON ({ENV}=on) -- {used}; each channel's own fit: {}, {}, {}; screen {screen} \
             ({:.1} effective tiles){rise}",
            self.found.own[0].words("R"),
            self.found.own[1].words("G"),
            self.found.own[2].words("B"),
            s.effective_tiles
        )
    }
}

/// The owner's words when nothing stands in.
pub(super) fn plain_none() -> String {
    "the lens could not be measured on this stack, and no checked lens value is saved for this \
     lens, converter and aperture near this focus. Fine detail is softer than in a restored picture."
        .to_string()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_switch_is_off_unless_on_and_refuses_a_typo() {
        assert!(!parse("").unwrap());
        assert!(!parse(" off ").unwrap());
        assert!(parse("on\n").unwrap());
        for typo in ["1", "ON", "yes", "true"] {
            assert!(parse(typo).is_err(), "{typo}");
        }
    }

    /// The close-up's three channels (the full render's log, qh-capture's
    /// review): red at its grid's floor with a zero, green with a zero, blue
    /// fitted 0.764 with none. Green and red stand, blue does not; a fit at
    /// the ceiling and a green with signal past it do not either.
    #[test]
    fn each_channel_is_tested_on_its_own() {
        assert!(Own::of(0.400, Some(0.396), None).stands());
        assert!(Own::of(0.428, Some(0.427), Some(0.2)).stands());
        assert_eq!(Own::of(0.764, None, None).fails, Some(Fails::NoZero));
        assert_eq!(Own::of(0.620, Some(0.55), None).fails, Some(Fails::NoZero));
        assert_eq!(Own::of(0.900, None, None).fails, Some(Fails::Ceiling));
        assert_eq!(Own::of(0.893, Some(0.45), None).fails, Some(Fails::Ceiling));
        assert_eq!(
            Own::of(0.428, Some(0.427), Some(1.4)).fails,
            Some(Fails::SignalPast)
        );
    }

    #[test]
    fn the_order_is_passing_fit_then_stored_then_green_then_none() {
        let green = Own::of(0.428, Some(0.427), Some(0.1));
        let flat = Own::of(0.900, None, None);
        assert_eq!(decide(true, true, true, &green), Used::Joint);
        assert_eq!(decide(true, false, true, &green), Used::Stored);
        assert_eq!(decide(false, false, true, &flat), Used::Stored);
        assert_eq!(decide(true, false, false, &green), Used::Green);
        assert_eq!(decide(false, true, false, &green), Used::Green);
        assert_eq!(decide(true, false, false, &flat), Used::None);
    }

    #[test]
    fn the_report_names_its_source_each_channel_and_the_rise() {
        let r = Report {
            used: Used::Green,
            cutoff: Some(0.428),
            joint: 0.460,
            found: Found {
                screen: gear_rules::screen(0.460, [0.400, 0.428, 0.764], 2.5, Some(0.1)),
                own: [
                    Own::of(0.400, Some(0.396), None),
                    Own::of(0.428, Some(0.427), Some(0.1)),
                    Own::of(0.764, None, None),
                ],
            },
            rise: Some((4.15, 1.7, false)),
        };
        assert_eq!(
            r.tokens(),
            "steady=on cutoff_from=fitted own=0.400:ok,0.428:ok,0.764:no-zero \
             screen=fail:effective-tiles n_eff=2.5 rise=4.15 budget=1.70 rise_within=no"
        );
        // Review qf-cutoff: the restored event (green's branch writes
        // `fit=green`) with the added tokens holds one `fit=` token.
        let event = format!(
            "state=measured cutoff=0.428 fit=green tiles=9 planned=75 hot=66 glints=carried {}",
            r.tokens()
        );
        assert_eq!(Used::of_event(&event), Used::Green);
        assert_eq!(
            event
                .split_whitespace()
                .filter(|t| t.starts_with("fit="))
                .count(),
            1,
            "{event}"
        );
        let joint = Report {
            used: Used::Joint,
            ..r.clone()
        };
        assert!(joint.tokens().contains(" fit=joint "), "{}", joint.tokens());
        let line = r.line();
        assert!(line.contains("green's own fit 0.428"), "{line}");
        assert!(line.contains("B 0.764 (cube-root -) fails"), "{line}");
        assert!(
            line.contains("x4.15 against the budget x1.70: OVER"),
            "{line}"
        );
        let none = Report {
            used: Used::None,
            cutoff: None,
            rise: None,
            ..r
        };
        assert!(
            none.tokens().contains("cutoff_from=none own="),
            "{}",
            none.tokens()
        );
        assert!(!none.tokens().contains("rise="));
        assert!(none.line().contains("NONE, not restored"));
    }
}
