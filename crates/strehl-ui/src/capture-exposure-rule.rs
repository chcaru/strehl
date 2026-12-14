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
//! exposure (this rig's stillness probes), `r` the read noise
//! at the ISO and `e` the electrons a second the body's lower quartile
//! delivers. The focus step is not in it. Candidates are every offered
//! shutter at the base ISO up to the full exposure (the body's top at 0.8 of
//! full scale) and the shutter cap, and the same at the low-noise ISOs where
//! the body's top stays under 0.8 there; ISOs between the base and the
//! low-noise switch are never candidates. The largest `Q` wins; among
//! candidates within 3 % of it, the shortest shutter.
//!
//! Nothing here assumes a camera or a rig. What is true of the camera body
//! (read noise, gain, the low-noise ISO, the cadence) is the `exposure`
//! table of its data profile (strehl-core's `profiles/<model>.toml`, one per
//! camera model, read by `strehl_core::profile::data_document`; or the
//! user's own `capture-camera.toml` of the same form beside `capture.json`);
//! without one the rule keeps the ISO as set and takes a
//! group as `4 T + 4 s`. What is true of the stand (how still it is, the
//! longest shutter its stillness was measured at, how much one probe
//! scatters about the next) is this rig's own record ([`super::stand`]);
//! without one the shutter stays within the calibration's 1.3 s, no
//! stillness curve is assumed, and the plan says so.
use std::path::{Path, PathBuf};

use serde::{Deserialize, Serialize};
use serde_json::Value;
use strehl_cli::survey_cmd::{code_seconds, effective_seconds};

/// The user's own profile, beside `capture.json` (by hand, no driver): a
/// camera data profile in the shipped profiles' form (TOML).
pub(crate) const PROFILE_FILE: &str = "capture-camera.toml";

/// Candidates within this share of the best are ties: the shortest shutter
/// of them is taken (less exposed to one disturbance, less drift between a
/// group's members).
pub(crate) const TIE: f64 = 0.03;

/// The item's line on lit texture (C1 acceptance): signal amplitude not
/// below 0.97 of the as-today plan's. The rule never chooses a shutter whose
/// measured kept detail (B2 amplitude, `sqrt(M_s^2)`) is under this share of
/// the as-today shutter's on the same stand (rework 1).
pub(crate) const DETAIL_LINE: f64 = 0.97;

/// Highlight groups every second plane, as today's plan takes them.
pub(crate) const EVERY: u16 = 2;

/// A base past the full exposure (lane expose-long): its capture time at the
/// plan's step may be at most this share over the as-today plan's. The step
/// from the measured width (`plan.step`) is what holds it.
pub(crate) const TIME_HELD: f64 = 1.02;

/// The body's top sits at 0.8 of full scale at the full exposure; the
/// highlight fusion reads a rung from 0.75 (`strehl survey`'s
/// `LADDER_HANDOVER`). A rung at most this share of the full exposure reads
/// every body site the longer base clips below the hand-over.
pub(crate) const COVER: f64 = 0.75 / 0.8;

/// The restoration measures the lens from at least this many usable in-focus
/// tiles, else it needs a stored fit (`optical-restore.rs`, `MIN_TILES`).
pub(crate) const MIN_RESTORE_TILES: f64 = 8.0;

/// The fewest planes over the subject at which night 5's stacks gave the
/// restoration a depth map and tiles to plan (C: 13 planes at step 23, 68 to
/// 73 tiles planned). 8 planes over half the span gave none; between 8 and
/// 13 is untested (lane expose-long, section 13).
pub(crate) const MIN_DEPTH_PLANES: usize = 13;

/// A stored lens fit counts within this many focus units of the plan
/// (`restore-gear.rs`, `FOCUS_WINDOW`).
pub(crate) const STORE_FOCUS_WINDOW: f64 = 1_000.0;

/// The census's percentiles as shares of the subject's sites: 99.9th,
/// 99.99th, and the brightest site taken as 1 in 10 million (a survey frame
/// holds a few times 10^7 subject sites).
const CENSUS_SHARES: [(&str, f64); 3] = [("p999", 1e-3), ("p9999", 1e-4), ("max", 1e-7)];

/// The share of the subject's sites of each colour (R, G, B) above `level`
/// (in units of the survey's long shutter's full scale), from the survey's
/// highlight census (`census.{r,g,b}`: subject radiance, highlights
/// included), interpolated in log share between its percentiles; at least
/// 1e-3 under the 99.9th percentile, 0 over the brightest site. `None`
/// without a census.
pub(crate) fn share_above(survey: &Value, level: f64) -> Option<[f64; 3]> {
    let mut out = [0.0; 3];
    for (i, c) in ["r", "g", "b"].iter().enumerate() {
        let pts: Vec<(f64, f64)> = CENSUS_SHARES
            .iter()
            .map(|(k, sh)| Some((survey["census"][*c][*k].as_f64()?, *sh)))
            .collect::<Option<_>>()?;
        out[i] = if level <= pts[0].0 {
            pts[0].1
        } else if level > pts[2].0 {
            0.0
        } else {
            let j = if level <= pts[1].0 { 0 } else { 1 };
            let ((a, sa), (b, sb)) = (pts[j], pts[j + 1]);
            let u = if b > a { (level - a) / (b - a) } else { 1.0 };
            10f64.powf(sa.log10() + u * (sb.log10() - sa.log10()))
        };
    }
    Some(out)
}

/// What a base would clip, from the survey's census scaled to it (the
/// rung policy, the root's rules 1 and 2). `Clear`: no subject site reaches
/// full scale. `Isolated`: some do, but fewer than 1 in 10 000 of every
/// colour. `Areas`: at least 1 in 10 000 of some colour.
///
/// The line is where the census stops resolving (its 99.99th percentile),
/// not a measured threshold of what the owner sees: nothing between 1e-5 and
/// 1e-3 has been tied to a picture. The subjects measured sit far from it:
/// night 5's beetle clipped about 2e-7 of its green sites at 3.2 s, the
/// scarab's head about 4e-6 (cores white either way), and the scarab's
/// pronotum survey puts over 1e-4 past full scale already at 1 s (lane
/// expose-long, section 13).
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
pub(crate) enum ClipClass {
    Clear,
    Isolated,
    Areas,
}

/// The share of subject sites at which clipping counts as areas.
pub(crate) const AREA_SHARE: f64 = 1e-4;

/// [`ClipClass`] of a base of `t` seconds at the survey's ISO; `None` when
/// the survey has no census or no long shutter to scale it by.
pub(crate) fn clip_class(survey: &Value, t: f64) -> Option<ClipClass> {
    let long = survey["shutters"]["long_effective_s"]
        .as_f64()
        .filter(|s| *s > 0.0)?;
    let share = share_above(survey, long / t)?;
    let most = share.iter().copied().fold(0.0, f64::max);
    Some(if most <= 0.0 {
        ClipClass::Clear
    } else if most < AREA_SHARE {
        ClipClass::Isolated
    } else {
        ClipClass::Areas
    })
}

/// The engine's store of lens fits: `optical-cutoffs.json` in its cache,
/// `STREHL_CACHE_DIR` when set, else the engine's default.
pub(crate) fn engine_store_path() -> std::path::PathBuf {
    engine_store_path_in(std::env::var_os("STREHL_CACHE_DIR"))
}

/// [`engine_store_path`] for a given `STREHL_CACHE_DIR` value.
pub(crate) fn engine_store_path_in(cache_dir: Option<std::ffi::OsString>) -> std::path::PathBuf {
    cache_dir
        .map(std::path::PathBuf::from)
        .unwrap_or_else(strehl_cli::default_cache_root)
        .join("optical-cutoffs.json")
}

/// Why rule 3 left a base past the full exposure out.
#[derive(Clone, Copy, Debug, PartialEq)]
pub(crate) enum Short {
    /// The plan puts fewer than [`MIN_DEPTH_PLANES`] planes over the subject.
    Planes(usize),
    /// No stored lens fit is known near the focus. The plan cannot tell
    /// whether the restoration keeps its tiles: its estimate from the survey
    /// read 2.8 to 3.8 times the tiles night 5's renders planned (section 13).
    NoStore,
}

/// Whether the engine's store (`optical-cutoffs.json` in its cache) holds a
/// screened fit of this camera, lens (with its converter, by name), aperture
/// and a focus within [`STORE_FOCUS_WINDOW`] of `focus`: what a short stack
/// is restored on. The engine matches the lens by `LensType3`; the plan
/// knows the lens's name, which names the converter too.
pub(crate) fn stored_fit_near(
    store: &Value,
    camera: Option<&str>,
    lens: Option<&str>,
    f_number_code: Option<u64>,
    focus: f64,
) -> bool {
    let (Some(camera), Some(lens), Some(f)) = (camera, lens, f_number_code) else {
        return false;
    };
    let f = f as f64 / 100.0;
    store["fits"].as_array().is_some_and(|fits| {
        fits.iter().any(|x| {
            x["camera"].as_str() == Some(camera)
                && x["lens_model"].as_str() == Some(lens)
                && x["f_number"]
                    .as_f64()
                    .is_some_and(|n| (n - f).abs() <= 0.05)
                && x["focus"]
                    .as_f64()
                    .is_some_and(|z| (z - focus).abs() <= STORE_FOCUS_WINDOW)
                && x["screen"]["pass"].as_bool() == Some(true)
        })
    })
}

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
    #[cfg(test)]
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
}

impl ExposureProfile {
    /// No profile for this camera (C1 spec 1): ISO as set, a group `4 T + 4 s`.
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
    let doc: Value = strehl_core::profile::data_document(text)?;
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
    if !(p.cadence.overhead_s_per_shot.is_finite() && p.cadence.overhead_s_per_shot >= 0.0)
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
        let text = strehl_core::profile::shipped_data_profile(m)?;
        Some((m, parse_profile(text, Some(m)).ok()??))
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

/// The motion inside one exposure, `M_s(T)^2` in B2 (the finest band the
/// probe reads; R1's cutoff is not built), from this rig's own
/// measurement ([`super::stand`]).
#[derive(Clone, Debug, PartialEq)]
pub(crate) enum Stillness {
    /// Nothing measured on this rig: no loss assumed, and the shutter held
    /// to the calibration's own cap ([`super::measure::LONG_MAX_S`]).
    NotMeasured,
    /// A probe's B2 kept at `long_s` against `short_s`, with its error
    /// (the probe's own and, when measured, the stand's floor). Blur
    /// variance is taken to grow in proportion to the exposure (a drift), so
    /// `M_s(T)^2 = kept^(T / (long_s - short_s))`. A loss within
    /// [`PROBE_SIGMAS`] of the error is no loss.
    Probe {
        long_s: f64,
        short_s: f64,
        kept: f64,
        err: f64,
        /// The loss is past [`PROBE_SIGMAS`] errors (the probe's range does
        /// not grow past such a loss).
        significant: bool,
        /// When its RAWs were taken ([`super::measure::probe_unix_ms`]).
        captured_unix_ms: Option<u64>,
        /// The long group's member drift (x, y), when placed.
        drift: Option<[f64; 2]>,
        /// This calibration's probe (else the stand's newest, from an
        /// earlier one).
        this_calibration: bool,
    },
}

/// The probe's loss must exceed this many of its errors before the rule
/// acts on it.
pub(crate) const PROBE_SIGMAS: f64 = 2.0;

/// Why a probe says nothing about motion: `strehl stillness probe` sets
/// `probe.inconclusive` when its bands do not fit motion (a flat loss: a
/// focus change or a level offset between the exposures; tiles that
/// disagree; a blurred short group), with the reasons in `probe.reasons`.
/// The first reason is given, as the Stillness row gives it.
pub(crate) fn inconclusive(v: &Value) -> Option<String> {
    (v["probe"]["inconclusive"].as_bool() == Some(true)).then(|| {
        v["probe"]["reasons"][0]
            .as_str()
            .filter(|s| !s.is_empty())
            .unwrap_or("its bands do not fit motion")
            .to_string()
    })
}

impl Stillness {
    /// A measured probe with one honest error: the probe's own
    /// (`own_err`) with this stand's floor when it is measured, else the
    /// error the probe states (`kept_err`, with its default floor), else its
    /// own alone (second rework, point 2).
    fn measured(p: &super::stand::StandProbe, floor: Option<f64>, this_calibration: bool) -> Self {
        let err = floor
            .map(|f| p.own_err.hypot(f))
            .or(p.stated_err)
            .unwrap_or(p.own_err)
            .max(p.own_err);
        Self::Probe {
            long_s: p.long_s,
            short_s: p.short_s,
            kept: p.kept,
            err,
            significant: 1.0 - p.kept > PROBE_SIGMAS * err,
            captured_unix_ms: Some(p.captured_unix_ms),
            drift: p.drift,
            this_calibration,
        }
    }
    /// From this calibration's `strehl stillness probe` JSON. `Err` says why
    /// it is not used: it is inconclusive, does not read, or states no
    /// error of its own.
    pub fn from_probe(v: &Value, floor: Option<f64>) -> Result<Self, String> {
        if let Some(why) = inconclusive(v) {
            return Err(format!("the probe was inconclusive ({why})"));
        }
        let read = v["long_s"].as_f64().is_some() && v["probe"]["kept"][1].as_f64().is_some();
        if !read {
            return Err("the probe did not read".into());
        }
        let p = super::stand::StandProbe::from_json(v).ok_or_else(|| {
            if v["probe"]["kept_se"][1].as_f64().is_none() {
                "the probe states no error".to_string()
            } else {
                "the probe did not read".to_string()
            }
        })?;
        Ok(Self::measured(&p, floor, true))
    }
    /// `M_s(T)^2` in B2: the probe's estimate (no gain claimed past 1),
    /// whatever its error; nothing measured, 1 (second rework, point 2: a
    /// loss within its error is not read as no loss).
    pub fn kept(&self, t: f64) -> f64 {
        match self {
            Self::Probe {
                long_s,
                short_s,
                kept,
                ..
            } => (kept.min(1.0).ln() * t / (long_s - short_s)).exp(),
            Self::NotMeasured => 1.0,
        }
    }
    /// One honest error of the probe's `kept` (0 when nothing is measured).
    pub fn err(&self) -> f64 {
        match self {
            Self::Probe { err, .. } => *err,
            Self::NotMeasured => 0.0,
        }
    }
    /// The probe's long shutter (the rule extrapolates past it).
    pub fn probed_to(&self) -> Option<f64> {
        match self {
            Self::NotMeasured => None,
            Self::Probe { long_s, .. } => Some(*long_s),
        }
    }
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

/// The rms (x, y) of a group's second, third and fourth shot against the
/// first, from the members' drift about the group's mean (`drift`, the
/// probe's unit) taken as a random walk between shots (ARGUED): a walk of
/// step variance `v` puts four points `0.625 v` about their mean, and the
/// k-th shot `k v` from the first. `scale` is the step's growth from the
/// probe's shot interval to the plan's (variance in proportion to time).
pub(crate) fn member_rms(drift: [f64; 2], scale: f64) -> [[f64; 2]; 3] {
    let step = |d: f64| d / 0.625f64.sqrt() * scale.max(0.0).sqrt();
    [1.0f64, 2.0, 3.0].map(|k| [step(drift[0]) * k.sqrt(), step(drift[1]) * k.sqrt()])
}

/// The share of four-shot groups with a member past a quarter and past
/// half a photosite from its place on either axis, each member's
/// displacement Gaussian with the given rms (x, y) (ARGUED).
pub(crate) fn placement_shares(members: &[[f64; 2]; 3]) -> [f64; 2] {
    let past = |q: f64| {
        let mut none = 1.0;
        for m in members {
            for s in m {
                let p = erfc(q / (s.max(1e-6) * std::f64::consts::SQRT_2));
                none *= 1.0 - p;
            }
        }
        1.0 - none
    };
    [past(0.25), past(0.5)]
}

/// One candidate exposure and its terms.
#[derive(Clone, Debug, PartialEq, Serialize)]
pub(crate) struct Candidate {
    /// The camera's shutter code and ISO.
    pub shutter: u64,
    pub iso: u64,
    /// Effective seconds.
    pub seconds: f64,
    /// The highlight groups' seconds a plane (taken every [`EVERY`]
    /// planes), counted in `duty`.
    pub rungs_s: f64,
    /// `M_s(T)^2` in B2, `d(T)` (the base's open shutter over the plane's
    /// whole time, highlight groups included), and `1 / (1 + r^2 / (e T))`
    /// (1 without gain data).
    pub kept: f64,
    pub duty: f64,
    pub read: f64,
    pub q: f64,
    /// A base past the full exposure, up to the survey's body-first ceiling
    /// (lane expose-long): what it clips (`clip`) decides its highlight
    /// groups. Isolated glints or nothing: none. Areas: the rung that
    /// carries the clipped sites first, then the survey's shorter ones, on
    /// every second plane, paid for in `rungs_s`.
    #[serde(skip_serializing_if = "std::ops::Not::not")]
    pub past_full: bool,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub clip: Option<ClipClass>,
    #[serde(skip_serializing_if = "Vec::is_empty")]
    pub rungs: Vec<u64>,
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
    /// The chosen shutter's kept B2 amplitude against `detail_against` (the
    /// as-today shutter) on this stand, and how many candidates the detail
    /// line excluded (rework 1). With the step from the measured width the
    /// step's cost on the finest band is in `detail` too (rework 3).
    pub detail: f64,
    pub detail_against: String,
    pub excluded_by_detail: usize,
    /// The capture time with the choice and as today (rework 3).
    pub time: Option<CaptureTime>,
    /// No stillness measured for these conditions: the plan offers to
    /// measure it (second rework, point 4).
    pub measure_offer: bool,
    /// The error of `detail` when the chosen shutter is longer than today's
    /// (judged on `detail - detail_err`), and why the choice stays at
    /// today's shutter when only the measurement's precision holds it
    /// (second rework, point 2).
    pub detail_err: Option<f64>,
    pub why_today: Option<String>,
    /// Why a shutter shorter than today's is chosen, in one sentence with
    /// the numbers and the light given up (second rework, point 3).
    pub shorter_reason: Option<String>,
    /// The probe used shows a loss beyond two errors: its range does not
    /// grow (second rework, point 1).
    pub loss_shown: bool,
    /// The survey's body-first ceiling (seconds at its ISO), when bases past
    /// the full exposure were considered, and how many of them would have
    /// lengthened the capture past today's (lane expose-long).
    pub ceiling_s: Option<f64>,
    pub excluded_by_time: usize,
    /// How many bases past the full exposure were not considered because
    /// they would leave the restoration short (fewer usable tiles than it
    /// needs, as far as the plan can know them, and no stored lens fit near
    /// this focus), and the plan's sentence on why the base is what it is,
    /// for the capture screen.
    pub excluded_by_restoration: usize,
    pub base_words: Option<String>,
}

/// The plan's range and steps (rework 3). The rule does not change the
/// step: `plan.step` does.
#[derive(Clone, Debug, PartialEq)]
pub(crate) struct Depth {
    pub bounds: (u16, u16),
    /// The step the plan takes, and the as-today step (the sharp-depth
    /// rule's, or the owner's when held).
    pub step: u16,
    pub today_step: u16,
    /// C2's measured coherent width of the finest band with signal (lens
    /// units), when `plan.step` takes the step from it.
    pub width: Option<f64>,
}

/// The plan's depth from the survey as the fill sets it: the owner's held
/// bounds and step (`plan`, the host's start, end and step) or the
/// calibration's, and with `coherent` (C2's switch) the step offered from
/// the measured width.
pub(crate) fn depth_for(
    survey: &Value,
    marks: Option<(u16, u16)>,
    held: super::measure::Held,
    plan: Option<(u16, u16, u16)>,
    coherent: bool,
) -> Option<Depth> {
    let c = super::measure::calibrated(survey, marks);
    let bounds = if held.bounds {
        plan.map(|p| (p.0, p.1))?
    } else {
        c.bounds?
    };
    let today_step = if held.step { plan?.2 } else { c.step? };
    let offered = survey["step"]["coherent"]["step_offered"]
        .as_u64()
        .and_then(|v| u16::try_from(v).ok());
    let width = survey["step"]["coherent"]["width"]
        .as_f64()
        .filter(|w| *w > 0.0);
    let (step, width) = match (coherent, held.step, offered) {
        (true, false, Some(o)) => (o, width),
        (true, true, _) => (today_step, width),
        _ => (today_step, None),
    };
    Some(Depth {
        bounds,
        step: step.max(1),
        today_step: today_step.max(1),
        width,
    })
}

/// What the finest band keeps of its amplitude at half a step from focus,
/// for a coherent width `width` (C2's mechanism, fusion.md 5.9).
pub(crate) fn half_step_kept(step: u16, width: f64) -> f64 {
    (-(f64::from(step) / (2.0 * width)).powi(2) / 2.0).exp()
}

/// The capture time with the choice and as today (rework 3).
#[derive(Clone, Debug, PartialEq, Serialize)]
pub(crate) struct CaptureTime {
    pub planes: usize,
    pub step: u16,
    pub seconds: f64,
    /// The as-today plan: its exposure at its step.
    pub today_shutter: Option<u64>,
    pub today_planes: usize,
    pub today_step: u16,
    pub today_seconds: Option<f64>,
    /// With `plan.step` on: the measured width, and what the finest band
    /// keeps at half the plan's step and at half today's.
    pub width: Option<f64>,
    pub step_kept: Option<[f64; 2]>,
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
    /// This rig's own record of its stand (the lens memory's `stand`).
    pub stand: &'a super::stand::StandData,
    /// The plan's range and steps, for the capture time (rework 3).
    pub depth: Option<Depth>,
    /// The lens, aperture and focus the plan is made in: an earlier probe
    /// counts only where it matches (second rework, point 4).
    pub conditions: super::stand::Conditions,
    /// Now (Unix ms), for the age of an earlier probe.
    pub now_unix_ms: u64,
    /// Whether the engine's store holds a screened lens fit near the plan's
    /// focus ([`stored_fit_near`]); `None` when it could not be read.
    pub stored_fit: Option<bool>,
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
    // The stand, as this rig measured it: this calibration's probe, else the
    // stand's newest; its error with the stand's floor when measured. The
    // longest shutter measured is the cap; nothing measured, the
    // calibration's own (C1 spec 5, rework 4).
    let floor = i.stand.floor(&i.conditions);
    let (stillness, unused) = match i.probe.map(|v| Stillness::from_probe(v, floor)) {
        Some(Ok(s)) => (s, None),
        other => (
            i.stand
                .newest(&i.conditions)
                .map_or(Stillness::NotMeasured, |p| {
                    Stillness::measured(p, floor, false)
                }),
            other.and_then(Result::err),
        ),
    };
    // Second rework, point 4: records from another lens, aperture or
    // magnification are not used; the plan says why and offers to measure.
    let why_none = matches!(stillness, Stillness::NotMeasured)
        .then(|| i.stand.why_none(&i.conditions))
        .flatten();
    let measured_max = i
        .stand
        .longest_s(Some(&i.conditions))
        .into_iter()
        .chain(stillness.probed_to())
        .max_by(f64::total_cmp);
    // Never under the calibration's own cap, as the calibration's long
    // frames (`long_max_s`): a stand measured only at short shutters does
    // not cap the rule under what a rig that measured nothing gets.
    let shutter_max_s = measured_max.map_or(super::measure::LONG_MAX_S, |m| {
        m.max(super::measure::LONG_MAX_S)
    });
    if measured_max.is_none() {
        notes.push(match &why_none {
            Some(why) => format!(
                "no stillness measured for this lens, aperture and focus (the stand's record: {why}): the shutter stays within the calibration's {}; measure it with the stillness probe",
                seconds_words(super::measure::LONG_MAX_S)
            ),
            None => format!(
                "this rig's stillness is not measured: the shutter stays within the calibration's {}; measure it with the stillness probe",
                seconds_words(super::measure::LONG_MAX_S)
            ),
        });
    }
    if floor.is_none() && matches!(stillness, Stillness::Probe { .. }) {
        notes.push(format!(
            "this stand's probe floor is not measured ({} probes at the same shutters measure it): the error the probe states is used",
            super::stand::FLOOR_REPEATS
        ));
    }
    let shots = i.shots.max(1);
    let isos = p.isos(i.isos, i.iso_now.or(Some(survey_iso)));
    // The survey's highlight groups (C1 spec 7) for a base at `iso` and
    // `t` seconds: the ladder's rungs (or its one short shutter) moved to the
    // ISO, nearest offered, any not shorter than the base dropped.
    let advice = &survey["advice"];
    let rungs_at = |iso: u64, t: f64| -> Vec<u64> {
        if advice["suggested"].as_str() != Some("highlight_pass") {
            return Vec::new();
        }
        let ladder = super::measure::ladder_codes(advice);
        let rungs: Vec<u64> = if ladder.len() >= 2 {
            ladder
        } else {
            advice["highlight_pass"]["short_code"]
                .as_u64()
                .into_iter()
                .collect()
        };
        let at = iso_value(iso).unwrap_or(survey_iso) as f64;
        let mut mapped: Vec<u64> = Vec::new();
        for r in rungs {
            let Some(rt) = effective(r) else { continue };
            let Some(code) = nearest(i.shutters, rt * survey_iso as f64 / at) else {
                continue;
            };
            if effective(code).is_some_and(|x| x < t * 0.99) && !mapped.contains(&code) {
                mapped.push(code);
            }
        }
        mapped
    };
    // Lane expose-long: a base past the full exposure, up to the survey's
    // body-first ceiling (where at most 1 % of the body's sites reach the
    // fusion's hand-over), at the survey's ISO, only with the step from the
    // measured width (`plan.step`), whose coarser step holds the capture
    // time. Its highlight groups are on every plane: first the rung that
    // reads the clipped body sites below the hand-over, the cheapest one
    // (the longest at that cost), then the survey's shorter rungs.
    let ceiling_s = advice["body_first"]["s"]
        .as_f64()
        .filter(|s| s.is_finite() && *s > 0.0);
    let width_step = i.depth.as_ref().filter(|d| d.width.is_some());
    if ceiling_s.is_some() && width_step.is_none() {
        notes.push(
            "a base past the full exposure is considered only with the step from the measured width (plan.step), which holds the capture time"
                .into(),
        );
    }
    let considered_s = ceiling_s.filter(|_| width_step.is_some());
    let rung_cost = |codes: &[u64]| -> f64 {
        codes
            .iter()
            .filter_map(|&r| effective(r))
            .map(|r| p.cadence.seconds(r, shots))
            .sum()
    };
    let cover_at = |full: f64| -> Option<(u64, f64)> {
        i.shutters
            .iter()
            .filter_map(|&c| Some((c, effective(c)?)))
            .filter(|&(_, r)| r <= full * COVER)
            .min_by(|a, b| {
                p.cadence
                    .seconds(a.1, shots)
                    .total_cmp(&p.cadence.seconds(b.1, shots))
                    .then(b.1.total_cmp(&a.1))
            })
    };
    // The as-today plan's capture time (its exposure at its step), and
    // whether a candidate at the plan's step holds it.
    let today_capture = |d: &Depth| -> Option<f64> {
        let t = super::measure::calibrated(survey, None)
            .shutter
            .and_then(effective)?;
        let rungs = rung_cost(&rungs_at(i.iso_now.unwrap_or(survey_iso), t)) / f64::from(EVERY);
        let planes = super::plan::plane_count(d.bounds.0, d.bounds.1, d.today_step);
        Some(planes as f64 * (p.cadence.seconds(t, shots) + rungs))
    };
    let holds_time = |c: &Candidate| -> bool {
        let Some(d) = width_step else { return false };
        let Some(today) = today_capture(d) else {
            return false;
        };
        let planes = super::plan::plane_count(d.bounds.0, d.bounds.1, d.step);
        planes as f64 * (p.cadence.seconds(c.seconds, shots) + c.rungs_s) <= today * TIME_HELD
    };
    // Second rework, point 3: today's exposure (the survey's advice at the
    // camera's ISO) is always a candidate, past the cap or not.
    let today_code = super::measure::calibrated(survey, None).shutter;
    let today_iso = i
        .iso_now
        .or_else(|| survey["shutters"]["iso"].as_u64())
        .unwrap_or(survey_iso);
    let mut pairs: Vec<(u64, u64)> = isos
        .iter()
        .flat_map(|&iso| i.shutters.iter().map(move |&code| (iso, code)))
        .collect();
    if let Some(tc) = today_code
        && !pairs.contains(&(today_iso, tc))
    {
        pairs.push((today_iso, tc));
    }
    let mut candidates = Vec::new();
    // Lane expose-long, the root's rule 3: the bases past the full exposure
    // left out because they would leave the restoration short, and why.
    let mut short_of_restoration: Vec<(f64, ClipClass, Short)> = Vec::new();
    let mut no_census = false;
    for (iso, code) in pairs {
        let full = full_at(iso);
        let read_e = iso_value(iso).and_then(|v| p.read_noise(v));
        {
            let Some(t) = effective(code) else { continue };
            let today = today_code == Some(code) && iso == today_iso;
            let past_full = !today
                && t > full * 1.02
                && t <= shutter_max_s * 1.02
                && iso_value(iso) == Some(survey_iso)
                && considered_s.is_some_and(|c| t <= c * 1.02);
            if !today && !past_full && (t > full * 1.02 || t > shutter_max_s * 1.02) {
                continue;
            }
            let kept = stillness.kept(t);
            // Rework 2: the highlight groups' time is part of what a plane
            // costs (their light is not the base's).
            let (rungs, rungs_s, clip) = if past_full {
                let Some(class) = clip_class(survey, t) else {
                    no_census = true;
                    continue;
                };
                // Rule 3: never past the full exposure where the restoration
                // could be left short. The plan cannot count its tiles (that
                // needs the stack's depth map), so it is conservative: it
                // lengthens only over enough planes for the depth map and
                // with a stored lens fit near this focus to stand in.
                let planes = width_step.map_or(0, |d| {
                    super::plan::plane_count(d.bounds.0, d.bounds.1, d.step)
                });
                let short = if planes < MIN_DEPTH_PLANES {
                    Some(Short::Planes(planes))
                } else if i.stored_fit != Some(true) {
                    Some(Short::NoStore)
                } else {
                    None
                };
                if let Some(why) = short {
                    short_of_restoration.push((t, class, why));
                    continue;
                }
                match class {
                    // Rule 1: nothing or isolated glints clip: no rung.
                    ClipClass::Clear | ClipClass::Isolated => (Vec::new(), 0.0, Some(class)),
                    // Rule 2: areas clip: the rung that carries them, then
                    // the survey's shorter ones, on every second plane.
                    ClipClass::Areas => {
                        let Some((cover, r)) = cover_at(full) else {
                            continue;
                        };
                        let mut rungs = vec![cover];
                        rungs.extend(rungs_at(iso, r));
                        let s = rung_cost(&rungs) / f64::from(EVERY);
                        (rungs, s, Some(class))
                    }
                }
            } else {
                (
                    Vec::new(),
                    rung_cost(&rungs_at(iso, t)) / f64::from(EVERY),
                    None,
                )
            };
            let duty = shots as f64 * t / (p.cadence.seconds(t, shots) + rungs_s);
            let read = match (electrons, read_e) {
                (Some(e), Some(r)) if e > 0.0 => 1.0 / (1.0 + r * r / (e * t)),
                _ => 1.0,
            };
            candidates.push(Candidate {
                shutter: code,
                iso,
                seconds: t,
                rungs_s,
                kept,
                duty,
                read,
                q: kept * duty * read,
                past_full,
                clip,
                rungs,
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
            shutter_max_s
        ));
    }
    // Rework 1: the detail line against the as-today shutter on this stand
    // (else against the shortest candidate, the most detail on offer).
    let today_s = super::measure::calibrated(survey, None)
        .shutter
        .and_then(effective);
    let (reference, detail_against) = match today_s {
        Some(t) => (stillness.kept(t), format!("today's {}", seconds_words(t))),
        None => (
            candidates.iter().map(|c| c.kept).fold(0.0, f64::max),
            "the shortest shutter".to_string(),
        ),
    };
    let detail_of = |c: &Candidate| (c.kept / reference).sqrt();
    let today_t = today_s.unwrap_or_else(|| {
        candidates
            .iter()
            .map(|c| c.seconds)
            .fold(f64::INFINITY, f64::min)
    });
    let err = stillness.err();
    // Today's candidate (its light per capture second is the floor of the
    // choice's unless a shorter shutter is justified).
    let today_c = candidates
        .iter()
        .find(|c| Some(c.shutter) == today_code && c.iso == today_iso)
        .cloned();
    let shorter = |c: &Candidate| c.seconds < today_t / 1.02;
    // A shorter shutter is justified only when the probe shows, beyond its
    // error, that today's shutter loses detail against it: today's detail
    // relative to it, plus one error, still under the line.
    let measured = matches!(stillness, Stillness::Probe { .. });
    let today_against = |c: &Candidate| (reference / c.kept).sqrt();
    let justified = |c: &Candidate| measured && today_against(c) + err < DETAIL_LINE - 1e-9;
    // With the step from the measured width (C2), its cost on the finest
    // band counts against the same line (rework 3).
    let step_kept = i.depth.as_ref().and_then(|d| {
        let w = d.width?;
        Some([half_step_kept(d.step, w), half_step_kept(d.today_step, w)])
    });
    let step_ratio = step_kept.map_or(1.0, |[a, b]| (a / b).min(1.0));
    // Second rework, point 2: a shutter longer than today's is admitted only
    // when its detail less one honest error is at the line.
    let longer = |c: &Candidate| c.seconds > today_t * 1.02;
    let admitted = |c: &Candidate| {
        if c.past_full && !holds_time(c) {
            return false;
        }
        let r = detail_of(c) * step_ratio;
        let today_light = today_c.as_ref().map_or(0.0, |t| t.duty);
        if shorter(c) {
            justified(c)
        } else if longer(c) {
            r - err >= DETAIL_LINE - 1e-9 && c.duty >= today_light - 1e-9
        } else {
            // Today's shutter (at any ISO): never less light than today's.
            c.duty >= today_light - 1e-9
        }
    };
    // A longer shutter whose estimate meets the line but not its bound: the
    // measurement is too coarse to justify it.
    let coarse = candidates
        .iter()
        .filter(|c| longer(c) && !admitted(c) && detail_of(c) * step_ratio >= DETAIL_LINE - 1e-9)
        .max_by(|a, b| a.seconds.total_cmp(&b.seconds))
        .map(|c| (c.seconds, detail_of(c) * step_ratio));
    // The longer exposures the detail line excluded (shorter ones are not
    // candidates without a measured reason).
    let excluded_by_time = candidates
        .iter()
        .filter(|c| c.past_full && !holds_time(c))
        .count();
    let excluded_by_detail = candidates
        .iter()
        .filter(|c| longer(c) && !admitted(c) && !(c.past_full && !holds_time(c)))
        .count();
    candidates.retain(|c| admitted(c));
    let why_today = match coarse {
        // The step from the measured width loses the line by itself: today's
        // exposure, and why.
        _ if step_ratio < DETAIL_LINE => Some(format!(
            "the step from the measured width alone keeps {step_ratio:.3} of the detail at today's step, under {DETAIL_LINE}"
        )),
        Some((t, r)) if !candidates.iter().any(&longer) => Some(format!(
            "the stillness measurement (+- {err:.3}) is not precise enough to justify a shutter longer than {}: at {} the estimate keeps {r:.3} of its detail, and could keep as little as {:.3}",
            seconds_words(today_t),
            seconds_words(t),
            r - err
        )),
        _ => None,
    };
    if candidates.is_empty() {
        return Err(if step_ratio < DETAIL_LINE {
            format!(
                "the step from the measured width alone keeps {step_ratio:.3} of the detail at today's step, under {DETAIL_LINE}"
            )
        } else {
            format!(
                "no shutter keeps {DETAIL_LINE} of the detail at {detail_against} on this stand"
            )
        });
    }
    let best = candidates
        .iter()
        .map(|c| c.q)
        .fold(f64::NEG_INFINITY, f64::max);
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
    let detail = detail_of(&chosen) * step_ratio;
    // Point 3: a shorter choice is said, with the numbers and the light
    // given up.
    let shorter_reason = (shorter(&chosen)).then(|| {
        format!(
            "shorter than today's: the probe shows today's {} keeps {:.3} +- {err:.3} of the detail at {}, under {DETAIL_LINE} even at its error, so {} is used, giving up {:.0} % of the light a capture second",
            seconds_words(today_t),
            today_against(&chosen),
            seconds_words(chosen.seconds),
            seconds_words(chosen.seconds),
            today_c
                .as_ref()
                .map_or(0.0, |t| 100.0 * (1.0 - chosen.duty / t.duty))
        )
    });
    let detail_err = (longer(&chosen) && err > 0.0).then_some(err);
    let time = i.depth.as_ref().map(|d| {
        let count = |step: u16| super::plan::plane_count(d.bounds.0, d.bounds.1, step);
        let (planes, today_planes) = (count(d.step), count(d.today_step));
        let plane = |t: f64, rungs: f64| p.cadence.seconds(t, shots) + rungs;
        let today_iso = i.iso_now.unwrap_or(survey_iso);
        let today_seconds = today_s.map(|t| {
            let rungs = rungs_at(today_iso, t)
                .iter()
                .filter_map(|&r| effective(r))
                .map(|r| p.cadence.seconds(r, shots))
                .sum::<f64>()
                / f64::from(EVERY);
            today_planes as f64 * plane(t, rungs)
        });
        CaptureTime {
            planes,
            step: d.step,
            seconds: planes as f64 * plane(chosen.seconds, chosen.rungs_s),
            today_shutter: super::measure::calibrated(survey, None).shutter,
            today_planes,
            today_step: d.today_step,
            today_seconds,
            width: d.width,
            step_kept,
        }
    });
    let (stillness_words, stillness_unix_ms) = match &stillness {
        Stillness::NotMeasured => (
            format!(
                "not measured on this rig: no loss assumed within {}{}",
                seconds_words(shutter_max_s),
                unused
                    .as_deref()
                    .map(|w| format!("; {w}"))
                    .unwrap_or_default()
            ),
            None,
        ),
        Stillness::Probe {
            long_s,
            short_s,
            kept,
            err,
            significant,
            captured_unix_ms,
            this_calibration,
            ..
        } => (
            format!(
                "probe: {kept:.3} +- {err:.3} of B2 kept at {} against {}{}{}{}",
                seconds_words(*long_s),
                seconds_words(*short_s),
                if *significant {
                    String::new()
                } else {
                    format!("; its loss is within {PROBE_SIGMAS:.0} errors")
                },
                if *this_calibration {
                    String::new()
                } else {
                    format!(
                        " (an earlier calibration's{})",
                        captured_unix_ms
                            .map(|t| format!(", taken {} ago", age_words(i.now_unix_ms, t)))
                            .unwrap_or_default()
                    )
                },
                unused
                    .as_deref()
                    .map(|w| format!("; this calibration's: {w}"))
                    .unwrap_or_default()
            ),
            *captured_unix_ms,
        ),
    };
    let extrapolated = stillness
        .probed_to()
        .is_some_and(|l| chosen.seconds > l * 1.02);
    let (shares, shares_from) = match (&stillness, shots >= 4) {
        (_, false) => (None, "single shots: no group to place".into()),
        (
            Stillness::Probe {
                long_s,
                drift: Some(d),
                ..
            },
            true,
        ) => {
            let interval = |t: f64| p.cadence.seconds(t, 4) / 4.0;
            let scale = interval(chosen.seconds) / interval(*long_s);
            (
                Some(placement_shares(&member_rms(*d, scale))),
                format!(
                    "from the probe's long group ({}), as a random walk between shots",
                    seconds_words(*long_s)
                ),
            )
        }
        _ => (None, "not measured on this rig".into()),
    };
    let measure_offer = matches!(stillness, Stillness::NotMeasured);
    let loss_shown = matches!(
        stillness,
        Stillness::Probe {
            significant: true,
            ..
        }
    );
    // The survey's highlight groups, at the chosen ISO (C1 spec 7); past the
    // full exposure the candidate's own (none, or every second plane).
    let mut mapped = if chosen.past_full {
        chosen.rungs.clone().into_iter()
    } else {
        rungs_at(chosen.iso, chosen.seconds).into_iter()
    };
    let (highlight, ladder) = (mapped.next(), mapped.collect::<Vec<u64>>());
    let every = EVERY;
    // Why the base is what it is, in one sentence for the capture screen.
    let full_s = full_at(survey_iso);
    let base_words = if chosen.past_full {
        let head = format!(
            "The base is {}, {:.1} stops past the full exposure ({})",
            seconds_words(chosen.seconds),
            (chosen.seconds / full_s).log2(),
            seconds_words(full_s)
        );
        Some(match chosen.clip {
            Some(ClipClass::Areas) => format!(
                "{head}: bright areas clip at it, so highlight groups on every second plane carry them"
            ),
            Some(ClipClass::Isolated) => format!(
                "{head}: only isolated glints clip at it (under 1 in 10 000 subject sites), so no highlight groups"
            ),
            _ => format!("{head}: nothing on the subject clips at it, so no highlight groups"),
        })
    } else if let Some(&(t, class, why)) = short_of_restoration
        .iter()
        .min_by(|a, b| a.0.total_cmp(&b.0))
    {
        let store = match i.stored_fit {
            None => "the store of lens fits could not be read",
            _ => "no stored lens fit lies near this focus",
        };
        let what = match class {
            ClipClass::Areas => "bright areas would clip",
            ClipClass::Isolated => "isolated glints would clip",
            ClipClass::Clear => "nothing would clip",
        };
        Some(match why {
            Short::Planes(n) => format!(
                "The base was not lengthened past the full exposure ({}): the plan puts only {n} planes over the subject, and the restoration's depth map has been seen to need {MIN_DEPTH_PLANES}",
                seconds_words(full_s)
            ),
            Short::NoStore => format!(
                "The base was not lengthened past the full exposure ({}): at {} {what}, the plan cannot tell whether the restoration would keep the {MIN_RESTORE_TILES:.0} clear in-focus tiles it needs, and {store}",
                seconds_words(full_s),
                seconds_words(t)
            ),
        })
    } else if no_census {
        Some(format!(
            "The base was not lengthened past the full exposure ({}): the survey has no highlight census to judge what would clip",
            seconds_words(full_s)
        ))
    } else {
        None
    };
    let excluded_by_restoration = short_of_restoration.len();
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
        every,
        notes,
        detail,
        detail_against,
        excluded_by_detail,
        time,
        measure_offer,
        detail_err,
        why_today,
        shorter_reason,
        loss_shown,
        ceiling_s: considered_s,
        excluded_by_time,
        excluded_by_restoration,
        base_words,
    })
}

/// The stillness probe's long shutter with the rule on (rework 4): the
/// stand's measured range grows by probing past it, at most twice the
/// longest shutter measured (`cap`) and never past the full exposure at
/// the camera's ISO; the plan's shutter when that is longer.
///
/// Second rework, point 1: it does not grow past a measured loss (the
/// probe's loss beyond two errors), and it is held to what fits
/// [`super::measure::RUN_BUDGET`] of the probe's own limit
/// ([`PROBE_LIMIT_S`]: two four-shot groups by the host's timing).
pub(crate) fn probe_long(
    choice: &Choice,
    offered: &[u64],
    iso_now: Option<u64>,
    cap: f64,
    plan: u64,
    settle_ms: u32,
) -> u64 {
    let iso = iso_now.and_then(iso_value).unwrap_or(choice.full_iso);
    let full = choice.full_s * choice.full_iso as f64 / iso as f64;
    let grow = if choice.loss_shown { 1.0 } else { 2.0 };
    let target = full.min(grow * cap);
    let plan_s = effective(plan).unwrap_or(0.0);
    let budget = super::measure::RUN_BUDGET * PROBE_LIMIT_S;
    offered
        .iter()
        .filter_map(|&c| Some((c, effective(c)?)))
        .filter(|(_, t)| *t <= target * 1.02 && *t > plan_s * 1.02)
        .filter(|(_, t)| probe_seconds(*t, settle_ms) <= budget)
        .max_by(|a, b| a.1.total_cmp(&b.1))
        .map_or(plan, |(c, _)| c)
}

/// The stillness probe's time limit (two four-shot groups).
pub(crate) const PROBE_LIMIT_S: f64 = 300.0;

/// Seconds the probe's two four-shot groups take at `long` and an eighth of
/// it, by the host's timing (`strehl_capture::timing::initial_plane`).
pub(crate) fn probe_seconds(long: f64, settle_ms: u32) -> f64 {
    let settle = (f64::from(settle_ms) / 1000.0 - 0.55).max(0.0);
    let group = |t: f64| (t + 0.55).max(0.83) * 4.0 + 1.0 + settle;
    group(long) + group(long / 8.0) + f64::from(settle_ms) / 1000.0 + 1.0
}

/// Rework 5: what the rule adds to a calibration, said before it starts.
/// With the rule on the survey's long frames may run to the longest
/// shutter this stand was measured at (`longest`, not under the
/// calibration's 1.3 s), and with the probe on it may run at up to twice
/// that. Upper bounds: a bright subject's survey stays short. `None` when
/// it adds nothing.
pub(crate) fn calibration_cost(longest: Option<f64>, probe: bool) -> Option<String> {
    let base = super::measure::LONG_MAX_S;
    let frames = super::tools::SURVEY_PLANES + super::tools::SPREAD_PLANES;
    // The survey is planned to fit its limit (second rework, point 1).
    let cap = longest.map_or(base, |l| l.max(base)).min(
        super::measure::longest_fitting_s(frames, 500, super::tools::SURVEY_TIMEOUT.as_secs_f64())
            .max(base),
    );
    let survey = frames as f64 * (cap - base);
    let mut parts = Vec::new();
    if survey >= 1.0 {
        parts.push(format!(
            "on a dim subject the survey's {frames} long frames may run to {} instead of {}: up to about {survey:.0} s more",
            seconds_words(cap),
            seconds_words(base)
        ));
    }
    if probe {
        // Two four-shot groups, at most twice the longest measured and an
        // eighth of it, by the conservative cadence (4 T + 4 s).
        let cadence = ExposureProfile::conservative().cadence;
        let t = 2.0 * cap;
        let secs = cadence.seconds(t, 4) + cadence.seconds(t / 8.0, 4);
        parts.push(format!(
            "the stillness probe may run at up to {} to measure the stand further: up to about {secs:.0} s",
            seconds_words(t)
        ));
    }
    (!parts.is_empty()).then(|| format!("Exposure by capture time: {}.", parts.join("; ")))
}

/// "40 min", "3 h", "2 days": how long ago `then` was.
pub(crate) fn age_words(now_unix_ms: u64, then_unix_ms: u64) -> String {
    let m = now_unix_ms.saturating_sub(then_unix_ms) / 60_000;
    match m {
        0..=89 => format!("{m} min"),
        90..=2879 => format!("{} h", (m + 30) / 60),
        _ => format!("{} days", (m + 720) / 1440),
    }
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
            if self.chosen.past_full && self.highlight.is_some() {
                " past the full exposure, with highlight groups on every second plane"
            } else if self.chosen.past_full {
                " past the full exposure, without highlight groups"
            } else if self.highlight.is_some() {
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
        let time = self
            .time
            .as_ref()
            .map(|t| {
                format!(
                    " Capture {} at step {}{}.",
                    super::style::minutes(t.seconds),
                    t.step,
                    t.today_seconds
                        .map(|x| format!(", as today {}", super::style::minutes(x)))
                        .unwrap_or_default()
                )
            })
            .unwrap_or_default();
        let assumed = if self.notes.is_empty() {
            String::new()
        } else {
            format!(" Assumed: {}.", self.notes.join("; "))
        };
        format!(
            "{} at {}: the shutter open {:.0} % of the capture time. Stillness {:.3} of B2 kept \
             ({}{when}{}); detail {:.3} of that at {}.{time}{shares}{next}{assumed}",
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
            self.detail,
            self.detail_against,
        ) + &self
            .why_today
            .as_ref()
            .or(self.shorter_reason.as_ref())
            .map(|w| {
                let mut c = w.chars();
                let first = c
                    .next()
                    .map(|f| f.to_uppercase().collect::<String>())
                    .unwrap_or_default();
                format!(" {first}{}.", c.as_str())
            })
            .unwrap_or_default()
            + &self
                .base_words
                .as_ref()
                .map(|w| format!(" {w}."))
                .unwrap_or_default()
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
        // The detail line (rework 1).
        rows.push([
            "Detail".into(),
            match self.detail_err {
                Some(e) => format!(
                    "{:.3} +- {e:.3} of the B2 amplitude at {}",
                    self.detail, self.detail_against
                ),
                None => format!(
                    "{:.3} of the B2 amplitude at {}",
                    self.detail, self.detail_against
                ),
            },
            match (&self.why_today, self.excluded_by_detail) {
                _ if self.shorter_reason.is_some() => {
                    self.shorter_reason.clone().unwrap_or_default()
                }
                (Some(why), _) => why.clone(),
                (None, 0) => format!("at least {DETAIL_LINE} after its error: nothing excluded"),
                (None, n) => {
                    format!("at least {DETAIL_LINE} after its error: {n} longer exposures excluded")
                }
            },
        ]);
        // The capture time (rework 3): the rule does not change the step.
        if let Some(t) = &self.time {
            let today = match (t.today_seconds, t.today_shutter) {
                (Some(secs), Some(sh)) => format!(
                    "; as today ({} at step {}): {}",
                    super::style::shutter_label(sh),
                    t.today_step,
                    super::style::minutes(secs)
                ),
                _ => String::new(),
            };
            rows.push([
                "Capture time".into(),
                format!(
                    "{} for {} planes at step {} with {}{today}",
                    super::style::minutes(t.seconds),
                    t.planes,
                    t.step,
                    super::style::shutter_label(c.shutter)
                ),
                match (t.width, t.step_kept) {
                    (Some(w), Some([a, b])) => format!(
                        "step {} from the measured width ({w:.0} units): the finest band keeps {a:.3} at half a step, {b:.3} at today's step {}; with the motion, {:.3} of today's detail",
                        t.step, t.today_step, self.detail
                    ),
                    _ => "the step is the plan's (plan.step); a longer shutter makes a longer capture".into(),
                },
            ]);
        }
        // Lane expose-long: bases past the full exposure, when considered.
        if let Some(ceiling) = self.ceiling_s {
            rows.push([
                "Past full exposure".into(),
                match (c.past_full, c.rungs.is_empty()) {
                    (true, false) => format!(
                        "{}: {:+.1} stops over the full exposure ({}); highlight groups {} on every second plane",
                        super::style::shutter_label(c.shutter),
                        (c.seconds / self.full_s).log2(),
                        seconds_words(self.full_s),
                        c.rungs
                            .iter()
                            .map(|&r| super::style::shutter_label(r))
                            .collect::<Vec<_>>()
                            .join(", ")
                    ),
                    (true, true) => format!(
                        "{}: {:+.1} stops over the full exposure ({}); no highlight groups",
                        super::style::shutter_label(c.shutter),
                        (c.seconds / self.full_s).log2(),
                        seconds_words(self.full_s)
                    ),
                    _ => format!("not chosen; considered up to {}", seconds_words(ceiling)),
                },
                {
                    let mut why = self.base_words.clone().unwrap_or_else(|| {
                        format!(
                            "up to the survey's body-first ceiling ({}), the capture held within {:.0} % of today's",
                            seconds_words(ceiling),
                            100.0 * (TIME_HELD - 1.0)
                        )
                    });
                    if self.excluded_by_time > 0 {
                        why.push_str(&format!(
                            "; {} longer bases would lengthen the capture past today's at this step: not taken",
                            self.excluded_by_time
                        ));
                    }
                    why
                },
            ]);
        }
        // What the rule had to assume, said (rework 4).
        if !self.notes.is_empty() {
            rows.push([
                "Assumed".into(),
                self.notes.join("; "),
                "what was not measured, and what was used instead".into(),
            ]);
        }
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
