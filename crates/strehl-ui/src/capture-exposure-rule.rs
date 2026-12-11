//! C1 of the image-quality plan (`docs/proposals/2026-12-image-quality-frontier/capture.md`):
//! expose by capture time. Behind `capture-plan.json`'s `plan.exposure =
//! by-capture-time`; off (`as-today`, the default) nothing here runs.
//!
//! A stack is photon-limited and the camera collects nothing between
//! exposures. Per scene point and band, what a stack holds per second of
//! capture is proportional to (DERIVED, `experiments/frontier-2026-12-10/exposure.md` section 3)
//!
//! ```text
//! Q(T, ISO) = M_s(T)^2 * d(T) / (1 + r(ISO)^2 / (e T))
//! ```
//!
//! with `d(T)` the share of capture time the shutter is open (the camera's
//! cadence), `M_s(T)^2` the power kept through the motion inside one
//! exposure (the stillness probe, else the quiet curve), `r` the read noise
//! at the ISO and `e` the electrons a second the body's lower quartile
//! delivers. The focus step is not in it. Candidates are every offered
//! shutter at the base ISO up to the full exposure (the body's top at 0.8 of
//! full scale) and the shutter cap, and the same at the low-noise ISOs where
//! the body's top stays under 0.8 there; ISOs between the base and the
//! low-noise switch are never candidates. The largest `Q` wins; among
//! candidates within 3 % of it, the shortest shutter.
//!
//! Nothing here assumes a camera or a rig. Read noise, gain, the low-noise
//! ISO, the cadence and the shutter cap are the camera's data profile
//! (`profiles/<model>.json`, or the user's own `capture-camera.json` beside
//! `capture.json`); without one the rule keeps the ISO as set, takes a group
//! as `4 T + 4 s` and caps the shutter at the calibration's 1.3 s. Without a
//! stillness probe it assumes the quiet curve measured on 2026-12-10.
use std::path::{Path, PathBuf};

use serde::{Deserialize, Serialize};
use serde_json::Value;
use strehl_cli::survey_cmd::{code_seconds, effective_seconds};

/// The user's own profile, beside `capture.json` (by hand, no driver).
pub(crate) const PROFILE_FILE: &str = "capture-camera.json";

/// The profiles that ship, by the camera's model name.
const SHIPPED: [(&str, &str); 1] = [("ILCE-7CR", include_str!("../profiles/ilce-7cr.json"))];

/// Candidates within this share of the best are ties: the shortest shutter
/// of them is taken (less exposed to one disturbance, less drift between a
/// group's members).
pub(crate) const TIE: f64 = 0.03;

/// One ISO's measured gain and read noise.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(crate) struct SensorPoint {
    pub iso: u64,
    pub gain_dn_per_e: f64,
    pub read_noise_e: f64,
}

/// What one exposure costs in capture time.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(crate) struct Cadence {
    /// A four-shot group takes `4 T + 4 overhead_s_per_shot`, ...
    pub overhead_s_per_shot: f64,
    /// ... and at least this.
    #[serde(default)]
    pub group_floor_s: f64,
    /// A single RAW takes `T + single_overhead_s` (the per-shot overhead when
    /// absent).
    #[serde(default)]
    pub single_overhead_s: Option<f64>,
}

impl Cadence {
    /// Seconds a plane's base exposure takes with `shots` a plane.
    pub fn seconds(&self, t: f64, shots: u64) -> f64 {
        if shots >= 2 {
            let n = shots as f64;
            (n * t + n * self.overhead_s_per_shot).max(self.group_floor_s)
        } else {
            t + self.single_overhead_s.unwrap_or(self.overhead_s_per_shot)
        }
    }
    /// The share of capture time the shutter is open, `d(T)`.
    pub fn duty(&self, t: f64, shots: u64) -> f64 {
        let n = shots.max(1) as f64;
        let total = self.seconds(t, shots);
        if total > 0.0 { n * t / total } else { 0.0 }
    }
}

/// The exposure part of a camera's data profile.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(crate) struct ExposureProfile {
    #[serde(default)]
    pub source: String,
    /// The analogue base ISO; `None`: the ISO as set is the only one.
    #[serde(default)]
    pub base_iso: Option<u64>,
    /// Where the low-noise conversion gain starts.
    #[serde(default)]
    pub low_noise_from_iso: Option<u64>,
    #[serde(default)]
    pub black_dn: Option<f64>,
    #[serde(default)]
    pub white_dn: Option<f64>,
    /// Gain and read noise per ISO; empty: no gain data.
    #[serde(default)]
    pub sensor: Vec<SensorPoint>,
    pub cadence: Cadence,
    /// The longest shutter the rule (and, with the rule on, the
    /// calibration's long frames) may use.
    pub shutter_max_s: f64,
}

impl ExposureProfile {
    /// No profile for this camera (C1 spec 1): ISO as set, a group `4 T + 4 s`,
    /// the calibration's own 1.3 s cap.
    pub fn conservative() -> Self {
        Self {
            source: "no profile for this camera: the ISO as set, a group as 4 T + 4 s".into(),
            base_iso: None,
            low_noise_from_iso: None,
            black_dn: None,
            white_dn: None,
            sensor: Vec::new(),
            cadence: Cadence {
                overhead_s_per_shot: 1.0,
                group_floor_s: 0.0,
                single_overhead_s: None,
            },
            shutter_max_s: super::measure::LONG_MAX_S,
        }
    }
    /// Gain at `iso`, DN per electron: the table's, linear in ISO between
    /// its points and proportional to ISO past its ends.
    pub fn gain(&self, iso: u64) -> Option<f64> {
        let mut s: Vec<&SensorPoint> = self.sensor.iter().collect();
        s.sort_by_key(|p| p.iso);
        let x = iso as f64;
        if let Some(p) = s.iter().find(|p| p.iso == iso) {
            return Some(p.gain_dn_per_e);
        }
        let below = s.iter().rev().find(|p| p.iso < iso);
        let above = s.iter().find(|p| p.iso > iso);
        match (below, above) {
            (Some(a), Some(b)) => {
                let w = (x - a.iso as f64) / (b.iso as f64 - a.iso as f64);
                Some(a.gain_dn_per_e + w * (b.gain_dn_per_e - a.gain_dn_per_e))
            }
            (Some(p), None) | (None, Some(p)) => Some(p.gain_dn_per_e * x / p.iso as f64),
            (None, None) => None,
        }
    }
    /// Read noise at `iso`, electrons: the table's, else its nearest ISO on
    /// the same side of the low-noise switch.
    pub fn read_noise(&self, iso: u64) -> Option<f64> {
        let low = |i: u64| self.low_noise_from_iso.is_some_and(|l| i >= l);
        self.sensor
            .iter()
            .filter(|p| low(p.iso) == low(iso))
            .min_by(|a, b| {
                let d = |p: &SensorPoint| ((p.iso as f64) / (iso as f64)).ln().abs();
                d(a).total_cmp(&d(b))
            })
            .map(|p| p.read_noise_e)
    }
    /// The ISOs the rule may use (C1 spec 2), as the camera's codes: the
    /// base and the low-noise ones of the table that the camera offers
    /// (`offered`; all of them when the camera lists none); without gain
    /// data, the ISO as set. ISOs between the base and the low-noise switch
    /// are never among them.
    pub fn isos(&self, offered: &[u64], as_set: Option<u64>) -> Vec<u64> {
        let Some(base) = self.base_iso.filter(|_| !self.sensor.is_empty()) else {
            return as_set
                .filter(|c| iso_value(*c).is_some())
                .into_iter()
                .collect();
        };
        let mut v: Vec<u64> = std::iter::once(base)
            .chain(
                self.sensor
                    .iter()
                    .map(|p| p.iso)
                    .filter(|&i| self.low_noise_from_iso.is_some_and(|l| i >= l)),
            )
            .filter_map(|i| {
                if offered.is_empty() {
                    return Some(i);
                }
                // The plain code first (Sony marks extended ISOs in the
                // high bits).
                offered
                    .iter()
                    .copied()
                    .filter(|&c| iso_value(c) == Some(i))
                    .min()
            })
            .collect();
        v.sort_unstable_by_key(|&c| (iso_value(c), c));
        v.dedup();
        v
    }
}

/// Where the profile came from.
#[derive(Clone, Debug, PartialEq)]
pub(crate) enum ProfileFrom {
    Shipped(String),
    ByHand(PathBuf),
    Conservative,
}

#[derive(Clone, Debug, PartialEq)]
pub(crate) struct Profile {
    pub from: ProfileFrom,
    pub exposure: ExposureProfile,
}

impl Profile {
    pub fn label(&self) -> String {
        match &self.from {
            ProfileFrom::Shipped(m) => format!("{m} profile"),
            ProfileFrom::ByHand(p) => format!(
                "your profile ({})",
                p.file_name()
                    .map_or_else(String::new, |f| f.to_string_lossy().into_owned())
            ),
            ProfileFrom::Conservative => "no camera profile".into(),
        }
    }
}

/// The `exposure` section of a data-profile document for `model` (a
/// document without a `model` fits any camera). `Ok(None)`: another
/// camera's.
pub(crate) fn parse_profile(
    text: &str,
    model: Option<&str>,
) -> Result<Option<ExposureProfile>, String> {
    let doc: Value = serde_json::from_str(text).map_err(|e| e.to_string())?;
    if let (Some(want), Some(m)) = (model, doc["model"].as_str())
        && want != m
    {
        return Ok(None);
    }
    if doc["model"].is_string() && model.is_none() {
        return Ok(None);
    }
    let section = doc.get("exposure").ok_or("no \"exposure\" section")?;
    let p: ExposureProfile = serde_json::from_value(section.clone()).map_err(|e| e.to_string())?;
    if !(p.shutter_max_s.is_finite() && p.shutter_max_s > 0.0)
        || !(p.cadence.overhead_s_per_shot.is_finite() && p.cadence.overhead_s_per_shot >= 0.0)
        || p.sensor
            .iter()
            .any(|s| !(s.gain_dn_per_e > 0.0 && s.read_noise_e >= 0.0 && s.iso > 0))
    {
        return Err("a value is out of range".into());
    }
    Ok(Some(p))
}

/// The profile for the camera `model`: the user's own beside `capture_json`
/// when it is for this camera, else the shipped one, else the conservative
/// default. The error names a by-hand file that cannot be read.
pub(crate) fn profile_for(model: Option<&str>, capture_json: &Path) -> (Profile, Option<String>) {
    let mine = capture_json.with_file_name(PROFILE_FILE);
    let mut error = None;
    if let Ok(text) = std::fs::read_to_string(&mine) {
        match parse_profile(&text, model) {
            Ok(Some(exposure)) => {
                return (
                    Profile {
                        from: ProfileFrom::ByHand(mine),
                        exposure,
                    },
                    None,
                );
            }
            Ok(None) => {}
            Err(e) => error = Some(format!("{}: {e}; not used", mine.display())),
        }
    }
    let shipped = model.and_then(|m| {
        SHIPPED
            .iter()
            .find(|(name, _)| *name == m)
            .and_then(|(name, text)| Some((*name, parse_profile(text, Some(name)).ok()??)))
    });
    match shipped {
        Some((name, exposure)) => (
            Profile {
                from: ProfileFrom::Shipped(name.to_string()),
                exposure,
            },
            error,
        ),
        None => (
            Profile {
                from: ProfileFrom::Conservative,
                exposure: ExposureProfile::conservative(),
            },
            error,
        ),
    }
}

/// The quiet stand's power kept in B2 (0.15-0.30 cycles/px) against 0.4 s,
/// furnace off, the house asleep (MEASURED 2026-12-10, capture.md's table:
/// 0.987 at 1 s, 0.982 at 3.2 s, 0.975 at 4 s, 0.86 at 15 s). C1 spec 4:
/// what the rule assumes without a probe. A furnace lowers every shutter
/// alike and does not change the choice (C8's business).
pub(crate) const QUIET_B2: [(f64, f64); 5] = [
    (0.4, 1.0),
    (1.0, 0.987),
    (3.2, 0.982),
    (4.0, 0.975),
    (15.0, 0.86),
];

/// The motion inside one exposure, `M_s(T)^2` in B2 (the finest band the
/// probe reads; R1's cutoff is not built).
#[derive(Clone, Debug, PartialEq)]
pub(crate) enum Stillness {
    /// No probe since the calibration began: the quiet curve.
    Assumed,
    /// The probe's B2 kept at `long_s` against `short_s`. Blur variance is
    /// taken to grow in proportion to the exposure (a drift), so
    /// `M_s(T)^2 = kept^(T / (long_s - short_s))`: interpolation up to the
    /// probe's shutter, a conservative extrapolation past it (the quiet
    /// curve grows slower than that).
    Probe {
        long_s: f64,
        short_s: f64,
        kept: f64,
        /// One probe's error of `kept` (`probe.kept_err`, B2).
        kept_err: f64,
        /// When its RAWs were taken ([`super::measure::probe_unix_ms`]).
        captured_unix_ms: Option<u64>,
        /// The long group's member drift (y, rms), when placed.
        drift_y: Option<f64>,
    },
}

/// The probe's loss must exceed this many of its own stated sigmas
/// (`probe.kept_err`, B2: one probe's error) before the rule acts on it.
pub(crate) const PROBE_SIGMAS: f64 = 2.0;

/// Why a probe says nothing about motion: "inconclusive" when its bands do
/// not fit motion (a focus change or a level offset between the
/// exposures). Read from `inconclusive` (true, a reason, or an object with
/// `reason`) or a `verdict` / `status` of "inconclusive", at the top level
/// or under `probe`, the reason from `reason` / `inconclusive_reason`.
pub(crate) fn inconclusive(v: &Value) -> Option<String> {
    let reason = || {
        [
            &v["reason"],
            &v["inconclusive_reason"],
            &v["probe"]["reason"],
            &v["probe"]["inconclusive_reason"],
        ]
        .iter()
        .find_map(|r| r.as_str().filter(|s| !s.is_empty()))
        .unwrap_or("its bands do not fit motion")
        .to_string()
    };
    for x in [&v["inconclusive"], &v["probe"]["inconclusive"]] {
        match x {
            Value::Bool(true) => return Some(reason()),
            Value::String(s) if !s.is_empty() => return Some(s.clone()),
            Value::Object(o) => {
                return Some(
                    o.get("reason")
                        .and_then(Value::as_str)
                        .map_or_else(reason, str::to_string),
                );
            }
            _ => {}
        }
    }
    [
        &v["verdict"],
        &v["status"],
        &v["probe"]["verdict"],
        &v["probe"]["status"],
    ]
    .iter()
    .any(|s| s.as_str() == Some("inconclusive"))
    .then(reason)
}

impl Stillness {
    /// From a `strehl stillness probe` JSON. `Err` says why the probe is
    /// not used (the rule then assumes the quiet stand, and says why): it
    /// does not read, it is inconclusive, it states no error, or its loss
    /// in B2 is within [`PROBE_SIGMAS`] of its stated sigmas (no
    /// difference the rule may act on).
    pub fn from_probe(v: &Value) -> Result<Self, String> {
        if let Some(why) = inconclusive(v) {
            return Err(format!("the probe was inconclusive ({why})"));
        }
        let read = (|| {
            let (long_s, short_s) = (v["long_s"].as_f64()?, v["short_s"].as_f64()?);
            let kept = v["probe"]["kept"][1].as_f64()?;
            (long_s > short_s && short_s > 0.0 && kept.is_finite() && kept > 0.0)
                .then_some((long_s, short_s, kept))
        })();
        let Some((long_s, short_s, kept)) = read else {
            return Err("the probe did not read".into());
        };
        // One probe's error (`kept_err`: tiles, members and the stand's
        // floor), not `kept_se` (the tile bootstrap alone, a few times
        // smaller: the stand's own pair-to-pair scatter falls outside it).
        // A probe from before `kept_err` existed states no usable error.
        let Some(se) = v["probe"]["kept_err"][1]
            .as_f64()
            .filter(|s| s.is_finite() && *s >= 0.0)
        else {
            return Err("the probe states no error".into());
        };
        if 1.0 - kept <= PROBE_SIGMAS * se {
            return Err(format!(
                "the probe's loss, {:.3} of B2, is within {PROBE_SIGMAS:.0} of its sigmas ({:.3})",
                1.0 - kept,
                PROBE_SIGMAS * se
            ));
        }
        Ok(Self::Probe {
            long_s,
            short_s,
            kept,
            kept_err: se,
            captured_unix_ms: super::measure::probe_unix_ms(v),
            drift_y: v["long_placement"]["drift_rms"][1].as_f64(),
        })
    }
    /// `M_s(T)^2` in B2.
    pub fn kept(&self, t: f64) -> f64 {
        match self {
            Self::Assumed => quiet(t),
            Self::Probe {
                long_s,
                short_s,
                kept,
                ..
            } => (kept.ln() * t / (long_s - short_s)).exp(),
        }
    }
    /// The probe's long shutter (the rule extrapolates past it).
    pub fn probed_to(&self) -> Option<f64> {
        match self {
            Self::Assumed => None,
            Self::Probe { long_s, .. } => Some(*long_s),
        }
    }
}

/// The quiet curve at `t` seconds: 1 up to 0.4 s, linear in log time
/// between the measured points and past the last.
pub(crate) fn quiet(t: f64) -> f64 {
    let (first, last) = (QUIET_B2[0], QUIET_B2[QUIET_B2.len() - 1]);
    if t <= first.0 {
        return 1.0;
    }
    let (a, b) = QUIET_B2
        .windows(2)
        .map(|w| (w[0], w[1]))
        .find(|(_, b)| t <= b.0)
        .unwrap_or((QUIET_B2[QUIET_B2.len() - 2], last));
    let w = (t / a.0).ln() / (b.0 / a.0).ln();
    (a.1 + w * (b.1 - a.1)).clamp(0.01, 1.0)
}

/// Where a group's second, third and fourth shots land against the first
/// (y, rms photosites) by exposure, from the RAWs of seven captures
/// (capture.md's table, MEASURED; the middle of each range, the "2 to
/// 3.2 s" range placed at 3.2 s). C1 spec 6.
const MEMBER_RMS: [(f64, [f64; 3]); 3] = [
    (0.25, [0.15, 0.23, 0.25]),
    (1.0, [0.155, 0.245, 0.275]),
    (3.2, [0.235, 0.375, 0.425]),
];
/// The members' drift (y, rms about the group's mean) by exposure: the
/// probe's unit, to scale [`MEMBER_RMS`] by a probe's long group.
const DRIFT_Y: [(f64, f64); 3] = [(1.0, 0.075), (3.2, 0.20), (4.0, 0.36)];
/// x moves a third to a half as much as y (MEASURED).
const X_OVER_Y: f64 = 0.4;

fn interpolate(points: &[(f64, f64)], t: f64) -> f64 {
    if t <= points[0].0 {
        return points[0].1;
    }
    for w in points.windows(2) {
        if t <= w[1].0 {
            let f = (t - w[0].0) / (w[1].0 - w[0].0);
            return w[0].1 + f * (w[1].1 - w[0].1);
        }
    }
    let n = points.len();
    let (a, b) = (points[n - 2], points[n - 1]);
    b.1 + (t - b.0) * (b.1 - a.1) / (b.0 - a.0)
}

/// `erfc(x)` (Abramowitz and Stegun 7.1.26, error under 1.5e-7).
fn erfc(x: f64) -> f64 {
    if x < 0.0 {
        return 2.0 - erfc(-x);
    }
    let t = 1.0 / (1.0 + 0.327_591_1 * x);
    let poly = t
        * (0.254_829_592
            + t * (-0.284_496_736
                + t * (1.421_413_741 + t * (-1.453_152_027 + t * 1.061_405_429))));
    poly * (-x * x).exp()
}

/// The share of four-shot groups at `t` seconds with a member past a
/// quarter and past half a photosite from its place (ARGUED: each member's
/// displacement Gaussian with the table's rms, `scale` times it; x at
/// [`X_OVER_Y`] of y). Against the record: 5 % past half at 1/4 s, 0 to
/// 18 % at 1 s, 15 to 36 % at 2 to 3.2 s (this model reads about 7 %, 11 %
/// and 42 % at 3.2 s: high at the long end).
pub(crate) fn placement_shares(t: f64, scale: f64) -> [f64; 2] {
    let past = |q: f64| {
        let mut none = 1.0;
        for k in 0..3 {
            let pts: Vec<(f64, f64)> = MEMBER_RMS.iter().map(|(t, v)| (*t, v[k])).collect();
            let sy = (interpolate(&pts, t) * scale).max(1e-6);
            let sx = sy * X_OVER_Y;
            let p = |s: f64| erfc(q / (s * std::f64::consts::SQRT_2));
            none *= (1.0 - p(sy)) * (1.0 - p(sx));
        }
        1.0 - none
    };
    [past(0.25), past(0.5)]
}

/// How far a probe's long group says this stand moves against the table
/// (1 without a placed long group), held to a quarter to four times.
fn placement_scale(stillness: &Stillness) -> (f64, bool) {
    match stillness {
        Stillness::Probe {
            long_s,
            drift_y: Some(d),
            ..
        } if *d > 0.0 => ((d / interpolate(&DRIFT_Y, *long_s)).clamp(0.25, 4.0), true),
        _ => (1.0, false),
    }
}

/// One candidate exposure and its terms.
#[derive(Clone, Debug, PartialEq, Serialize)]
pub(crate) struct Candidate {
    /// The camera's shutter code and ISO.
    pub shutter: u64,
    pub iso: u64,
    /// Effective seconds.
    pub seconds: f64,
    /// `M_s(T)^2` in B2, `d(T)`, and `1 / (1 + r^2 / (e T))` (1 without gain
    /// data).
    pub kept: f64,
    pub duty: f64,
    pub read: f64,
    pub q: f64,
}

/// The rule's choice and what the readout says of it.
#[derive(Clone, Debug, PartialEq, Serialize)]
pub(crate) struct Choice {
    pub chosen: Candidate,
    /// The best other candidate, and its `Q` against the chosen one's
    /// (percent).
    pub next: Option<Candidate>,
    pub next_pct: Option<f64>,
    pub candidates: usize,
    /// The full exposure (body's top at 0.8 of full scale), seconds at the
    /// base ISO (or the ISO as set), and that ISO.
    pub full_s: f64,
    pub full_iso: u64,
    /// Electrons a second of the body's lower quartile (green).
    pub electrons_per_s: Option<f64>,
    /// The stillness used, in words, and when the probe's RAWs were taken.
    pub stillness: String,
    pub stillness_unix_ms: Option<u64>,
    /// The chosen shutter is past the probe's.
    pub extrapolated: bool,
    /// Expected share of groups with a member past a quarter and past half
    /// a photosite (four-shot only), and from what.
    pub shares: Option<[f64; 2]>,
    pub shares_from: String,
    pub profile: String,
    /// Shots a plane the cadence was taken for.
    pub shots: u64,
    /// The highlight groups at the chosen ISO, as the survey advised them.
    pub highlight: Option<u64>,
    pub ladder: Vec<u64>,
    pub every: u16,
    pub notes: Vec<String>,
}

/// What the rule reads.
pub(crate) struct Inputs<'a> {
    /// `strehl survey`'s JSON.
    pub survey: &'a Value,
    /// The camera's offered shutters and ISOs, and its ISO now.
    pub shutters: &'a [u64],
    pub isos: &'a [u64],
    pub iso_now: Option<u64>,
    /// Shots a plane the stack will take (4 for a four-shot group).
    pub shots: u64,
    pub profile: &'a Profile,
    /// The stillness probe measured since the calibration began (an older
    /// one is absent: C3 spec 5).
    pub probe: Option<&'a Value>,
}

/// The ISO number of a camera ISO code (Sony's low 24 bits); `None` for
/// ISO AUTO and zero.
pub(crate) fn iso_value(code: u64) -> Option<u64> {
    let v = code & 0x00ff_ffff;
    (v != 0 && v != 0x00ff_ffff).then_some(v)
}

fn effective(code: u64) -> Option<f64> {
    code_seconds(code).map(effective_seconds)
}

/// The offered code nearest `want` seconds (in stops).
fn nearest(offered: &[u64], want: f64) -> Option<u64> {
    offered
        .iter()
        .filter_map(|&c| Some((c, effective(c)?)))
        .min_by(|a, b| {
            (a.1 / want)
                .ln()
                .abs()
                .total_cmp(&(b.1 / want).ln().abs())
                .then(a.1.total_cmp(&b.1))
        })
        .map(|(c, _)| c)
}

/// The rule (C1 spec 2 and 3). `Err` says why there is no choice (the plan
/// then keeps today's).
pub(crate) fn decide(i: &Inputs<'_>) -> Result<Choice, String> {
    let survey = i.survey;
    let p = &i.profile.exposure;
    let mut notes = Vec::new();
    let accept_s = survey["advice"]["accept"]["s"]
        .as_f64()
        .filter(|s| s.is_finite() && *s > 0.0)
        .ok_or("the calibration measured no full exposure")?;
    let survey_iso = survey["shutters"]["iso"]
        .as_u64()
        .and_then(iso_value)
        .or_else(|| i.iso_now.and_then(iso_value))
        .ok_or("the survey's ISO is not known")?;
    // The full exposure at the ISO code `iso`: the survey's, scaled by the
    // ISO.
    let full_at =
        |iso: u64| accept_s * survey_iso as f64 / iso_value(iso).unwrap_or(survey_iso) as f64;
    // e: the body's lower quartile (green) in electrons a second.
    let levels = survey["levels"]
        .as_array()
        .and_then(|l| Some((l.first()?.as_f64()?, l.get(1)?.as_f64()?)))
        .or_else(|| Some((p.black_dn?, p.white_dn?)));
    let quartile = survey["body"]["g"]["p25"].as_f64().or_else(|| {
        let m = survey["body"]["g"]["p50"].as_f64();
        if m.is_some() {
            notes.push("the survey has no lower quartile: its median is used".into());
        }
        m
    });
    let long_s = survey["shutters"]["long_effective_s"].as_f64();
    let electrons = match (levels, quartile, long_s, p.gain(survey_iso)) {
        (Some((black, white)), Some(q), Some(t), Some(g))
            if white > black && t > 0.0 && g > 0.0 =>
        {
            // A quartile at black (noise about it) is held to one DN.
            let dn = (q * (white - black)).max(1.0);
            if q * (white - black) < 1.0 {
                notes.push("the body's lower quartile is at black: one DN is assumed".into());
            }
            Some(dn / g / t)
        }
        (_, _, _, None) => {
            notes.push("no gain data: read noise is left out".into());
            None
        }
        _ => {
            notes.push("the body's level is not known: read noise is left out".into());
            None
        }
    };
    // An inconclusive probe, one without a stated error, or one whose loss
    // is within two of its sigmas is no probe: the quiet stand, and why.
    let (stillness, unused) = match i.probe.map(Stillness::from_probe) {
        None => (Stillness::Assumed, None),
        Some(Ok(s)) => (s, None),
        Some(Err(why)) => (Stillness::Assumed, Some(why)),
    };
    let shots = i.shots.max(1);
    let isos = p.isos(i.isos, i.iso_now.or(Some(survey_iso)));
    let mut candidates = Vec::new();
    for &iso in &isos {
        let full = full_at(iso);
        let read_e = iso_value(iso).and_then(|v| p.read_noise(v));
        for &code in i.shutters {
            let Some(t) = effective(code) else { continue };
            if t > full * 1.02 || t > p.shutter_max_s * 1.02 {
                continue;
            }
            let kept = stillness.kept(t);
            let duty = p.cadence.duty(t, shots);
            let read = match (electrons, read_e) {
                (Some(e), Some(r)) if e > 0.0 => 1.0 / (1.0 + r * r / (e * t)),
                _ => 1.0,
            };
            candidates.push(Candidate {
                shutter: code,
                iso,
                seconds: t,
                kept,
                duty,
                read,
                q: kept * duty * read,
            });
        }
    }
    let best = candidates
        .iter()
        .map(|c| c.q)
        .fold(f64::NEG_INFINITY, f64::max);
    if candidates.is_empty() || !best.is_finite() || best <= 0.0 {
        return Err(format!(
            "no offered shutter up to the full exposure ({:.2} s) and the {:.1} s cap",
            full_at(isos.first().copied().unwrap_or(survey_iso)),
            p.shutter_max_s
        ));
    }
    let chosen = candidates
        .iter()
        .filter(|c| c.q >= best * (1.0 - TIE))
        .min_by(|a, b| {
            // At one shutter, the lowest ISO: more headroom for what
            // the ladder carries, for a gain inside the tie.
            a.seconds
                .total_cmp(&b.seconds)
                .then(iso_value(a.iso).cmp(&iso_value(b.iso)))
        })
        .cloned()
        .expect("the best is a candidate");
    let next = candidates
        .iter()
        .filter(|c| (c.shutter, c.iso) != (chosen.shutter, chosen.iso))
        .max_by(|a, b| a.q.total_cmp(&b.q).then(b.seconds.total_cmp(&a.seconds)))
        .cloned();
    let next_pct = next.as_ref().map(|n| 100.0 * (n.q / chosen.q - 1.0));
    let (stillness_words, stillness_unix_ms) = match &stillness {
        Stillness::Assumed => (
            format!(
                "assumed: a quiet stand (measured 2026-12-10), {}",
                unused.as_deref().unwrap_or("no probe this calibration")
            ),
            None,
        ),
        Stillness::Probe {
            long_s,
            short_s,
            kept,
            kept_err,
            captured_unix_ms,
            ..
        } => (
            format!(
                "probe: {kept:.3} +- {kept_err:.3} of B2 kept at {} against {}",
                seconds_words(*long_s),
                seconds_words(*short_s)
            ),
            *captured_unix_ms,
        ),
    };
    let extrapolated = stillness
        .probed_to()
        .is_some_and(|l| chosen.seconds > l * 1.02);
    let (shares, shares_from) = if shots >= 4 {
        let (scale, measured) = placement_scale(&stillness);
        (
            Some(placement_shares(chosen.seconds, scale)),
            if measured {
                format!("the record's offsets scaled {scale:.2}x by the probe's long group")
            } else {
                "the record's offsets (seven captures, one stand)".into()
            },
        )
    } else {
        (None, "single shots: no group to place".into())
    };
    // The survey's highlight groups, at the chosen ISO (C1 spec 7).
    let advice = &survey["advice"];
    let (highlight, ladder) = if advice["suggested"].as_str() == Some("highlight_pass") {
        let ladder = super::measure::ladder_codes(advice);
        let rungs: Vec<u64> = if ladder.len() >= 2 {
            ladder
        } else {
            advice["highlight_pass"]["short_code"]
                .as_u64()
                .into_iter()
                .collect()
        };
        let mut mapped: Vec<u64> = Vec::new();
        for r in rungs {
            let Some(t) = effective(r) else { continue };
            let at = iso_value(chosen.iso).unwrap_or(survey_iso) as f64;
            let Some(code) = nearest(i.shutters, t * survey_iso as f64 / at) else {
                continue;
            };
            if effective(code).is_some_and(|x| x < chosen.seconds * 0.99) && !mapped.contains(&code)
            {
                mapped.push(code);
            }
        }
        let mut it = mapped.into_iter();
        (it.next(), it.collect())
    } else {
        (None, Vec::new())
    };
    Ok(Choice {
        full_s: full_at(isos[0]),
        full_iso: iso_value(isos[0]).unwrap_or(survey_iso),
        chosen,
        next,
        next_pct,
        candidates: candidates.len(),
        electrons_per_s: electrons,
        stillness: stillness_words,
        stillness_unix_ms,
        extrapolated,
        shares,
        shares_from,
        profile: i.profile.label(),
        shots,
        highlight,
        ladder,
        every: 2,
        notes,
    })
}

/// "3.2 s" or "1/4 s".
pub(crate) fn seconds_words(s: f64) -> String {
    if s >= 0.3 {
        format!("{s:.1} s")
    } else {
        format!("1/{:.0} s", 1.0 / s)
    }
}

impl Choice {
    /// The plan intent that applies it.
    pub fn intent(&self) -> super::plan::PlanIntent {
        super::plan::PlanIntent::UseExposure {
            iso: self.chosen.iso,
            shutter: self.chosen.shutter,
            highlight: self.highlight,
            ladder: self.ladder.clone(),
            every: self.every,
        }
    }
    /// The words a fill says it set.
    pub fn words(&self) -> String {
        format!(
            "the exposure by capture time, {} at {}{}",
            super::style::shutter_label(self.chosen.shutter),
            super::style::iso_label(self.chosen.iso),
            if self.highlight.is_some() {
                " with highlight groups"
            } else {
                ""
            }
        )
    }
    /// The Exposure step's line (C1 spec 8): shutter, ISO, the share of
    /// capture time collecting light, the stillness and when, the groups
    /// expected to be rebuilt, the next-best candidate and its cost.
    pub fn line(&self, now_unix_ms: u64) -> String {
        let c = &self.chosen;
        let when = self
            .stillness_unix_ms
            .map(|t| {
                let min = now_unix_ms.saturating_sub(t) / 60_000;
                format!(", {min} min ago")
            })
            .unwrap_or_default();
        let shares = self
            .shares
            .map(|[q, h]| {
                format!(
                    " About {:.0} % of groups expected with a shot past a quarter photosite and \
                     {:.0} % past half (rebuilt by the engine today).",
                    100.0 * q,
                    100.0 * h
                )
            })
            .unwrap_or_default();
        let next = match (&self.next, self.next_pct) {
            (Some(n), Some(pct)) => format!(
                " Next: {} at {}, {:+.0} %.",
                super::style::shutter_label(n.shutter),
                super::style::iso_label(n.iso),
                pct
            ),
            _ => String::new(),
        };
        format!(
            "{} at {}: the shutter open {:.0} % of the capture time. Stillness {:.3} of B2 kept \
             ({}{when}{}).{shares}{next}",
            super::style::shutter_label(c.shutter),
            super::style::iso_label(c.iso),
            100.0 * c.duty,
            c.kept,
            self.stillness,
            if self.extrapolated {
                ", extrapolated past the probe"
            } else {
                ""
            },
        )
    }
    /// The readout's rows (`measure::Pass::rows`).
    pub fn rows(&self) -> Vec<[String; 3]> {
        let c = &self.chosen;
        let mut rows = vec![[
            "By capture time".into(),
            format!(
                "{} at {}: shutter open {:.0} % of the time",
                super::style::shutter_label(c.shutter),
                super::style::iso_label(c.iso),
                100.0 * c.duty
            ),
            format!(
                "{}; full exposure {} at ISO {}; {} candidates",
                self.profile,
                seconds_words(self.full_s),
                self.full_iso,
                self.candidates
            ),
        ]];
        rows.push([
            "Kept in motion".into(),
            format!(
                "{:.3} of B2 at {}{}",
                c.kept,
                seconds_words(c.seconds),
                if self.extrapolated {
                    ", past the probe"
                } else {
                    ""
                }
            ),
            match self.shares {
                Some([q, h]) => format!(
                    "{}; a shot past 1/4 / 1/2 photosite in about {:.0} / {:.0} % of groups ({})",
                    self.stillness,
                    100.0 * q,
                    100.0 * h,
                    self.shares_from
                ),
                None => self.stillness.clone(),
            },
        ]);
        if let (Some(n), Some(pct)) = (&self.next, self.next_pct) {
            rows.push([
                "Next best".into(),
                format!(
                    "{} at {}: {pct:+.1} %",
                    super::style::shutter_label(n.shutter),
                    super::style::iso_label(n.iso)
                ),
                format!(
                    "light a capture second against the choice; within {:.0} % the shorter is taken",
                    100.0 * TIE
                ),
            ]);
        }
        rows
    }
}

/// Puts the rule's choice in a pass's fill (`measure::fill_with`'s output)
/// in place of the survey's advice: its intent for `UseAdvice`, its words
/// for the exposure's. Nothing when the fill set no exposure (held, or no
/// advice).
pub(crate) fn apply(
    choice: &Choice,
    intents: &mut [super::plan::PlanIntent],
    set: &mut [String],
) -> bool {
    let Some(at) = intents
        .iter()
        .position(|i| matches!(i, super::plan::PlanIntent::UseAdvice { .. }))
    else {
        return false;
    };
    intents[at] = choice.intent();
    if let Some(w) = set.iter_mut().find(|w| w.starts_with("the exposure")) {
        *w = choice.words();
    }
    true
}

#[cfg(test)]
#[path = "capture-exposure-rule-tests.rs"]
mod tests;
