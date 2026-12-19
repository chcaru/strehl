//! The calibration pass (capture calibration spec 4, ledger rows
//! `cpf-f3-light`, `cpf-s1-sweep`, `cpf-s2-pass`): one button measures, the
//! owner decides.
//!
//! | Stage | What it does |
//! | --- | --- |
//! | Sweep | 33 lens positions over 6,000 units around the seed, the preview read after each move: per-tile peaks give the range, the busiest position and a depth map ([`super::sweep`]) |
//! | Light | Waits until the light has been on [`LIGHT_SETTLED`]: its output falls 11 % in its first 140 s (MEASURED, grounding R4), and every later stage measures exposure |
//! | Test | One position, the busiest, at two shutters (the camera's, at most 1.3 s, and five stops under), read by `strehl survey`: the body's top with the highlights set aside chooses the survey's shutters. A single RAW cannot: on a subject whose glints are 48 times the body's top, its top 0.1 % is the glints at any shutter |
//! | Survey | The grid of spec 4.2 around the sweep's range at the long shutter, every second position and the ends at the short, and the dense cluster at the busiest position; read by `strehl survey` |
//! | Return | The lens back to the busiest position, the camera's exposure as it was |
//!
//! The test and the survey run on the workspace's survey machinery
//! (`tools::Calibration`): one RAW a plane, the run measured on this PC and
//! deleted, four-shot set again whatever happens. A camera reporting the
//! last session's shutter (the highlight groups' 1/40 s, grounding R4) no
//! longer sets the survey's exposure.

use std::time::{Duration, Instant};

use serde_json::{Value, json};

use super::sweep::{self, Peaks, Sweep};

/// The light must have been on this long before exposure is measured.
pub(crate) const LIGHT_SETTLED: Duration = Duration::from_secs(150);
/// The sharp depth assumed before one is known at this lens position
/// (spec 4.2: the dragonfly's 45, the 2x teleconverter's typical).
pub(crate) const DEFAULT_DEPTH: f64 = 45.0;
/// The survey's long shutter at most, seconds.
pub(crate) const LONG_MAX_S: f64 = 1.3;
/// The short shutter, stops under the long.
pub(crate) const SHORT_STOPS: f64 = 5.0;
/// The body's top is placed here by the long shutter (spec 4.2).
pub(crate) const BODY_TARGET: f64 = 0.5;
/// The dense cluster: positions, and their spacing in sharp depths (never
/// under 4 units). Its span, 4.8 depths: a cluster under four reads the
/// depth low (grounding R5).
pub(crate) const CLUSTER: usize = 25;
pub(crate) const CLUSTER_SPACING_DEPTHS: f64 = 0.2;

#[derive(Debug)]
pub(crate) enum Stage {
    Idle,
    /// The lens's preferred aperture before the first frame (the owner's
    /// decision 2 of 2026-12-07), then `next`: the pass sweeps, surveys and
    /// compares at it.
    Aperture {
        f_number: u64,
        sent: Option<Instant>,
        since: Instant,
        next: Box<Stage>,
    },
    /// The whole lens travel, [`sweep::SEARCH_SPACING`] apart (W1, W13):
    /// asked for, or when the sweep around the seed found nothing.
    Search {
        sweep: Box<Sweep>,
    },
    Sweep {
        sweep: Box<Sweep>,
        /// The window was moved once already (the subject ran off an end).
        moved: bool,
    },
    Light {
        /// The light was switched on by the pass.
        sent: bool,
    },
    /// The workspace's survey machinery takes and reads the test pair.
    Test {
        position: u16,
        shutters: (u64, u64),
    },
    /// ... and then the survey.
    Survey {
        shutters: (u64, u64),
        positions: usize,
    },
    /// Short sweeps at the neighbouring apertures, read against the survey's
    /// cluster by `strehl aperture-check`.
    Compare(Box<Compare>),
    /// The camera's exposure as it was, then the lens to `target`: one
    /// command at a time (a host given both in one frame applied the first
    /// and dropped the second, MEASURED on the rig 2026-11-27); a move not
    /// seen done is sent again.
    Return {
        target: u16,
        exposure_sent: bool,
        moved: Option<Instant>,
    },
    Done,
    Failed(String),
}

/// An aperture arm's single RAWs (the owner's decision 2 of 2026-12-07).
/// Lane qf-apcompare: 17, a quarter of the measured sharp depth apart, so
/// they span four sharp depths. Nine 0.6 depths apart (72 units at the
/// close-up) left a fine ring's through-focus peak (about 90 units wide)
/// between frames: its free-width fit read f/5.6 at 0.81 to 3.06 of f/8 by
/// where the frames fell, and three calibrations flipped (rig day 12).
pub(crate) const ARM_POSITIONS: usize = 17;
/// Their spacing in sharp depths as the survey measured them (the reference
/// cluster's own spacing is a fifth to a quarter): a third of the narrowest
/// fine ring's through-focus width (f/5.6 at the close-up, 0.75 of the sharp
/// depth; experiments/quality-fixes-2026-12-18/qf-apcompare.md).
pub(crate) const ARM_SPACING_DEPTHS: f64 = 0.25;
/// An arm's shutter at most, seconds (f/11 after a 1.3 s survey is 2.5 s).
pub(crate) const ARM_LONG_MAX_S: f64 = 4.0;
/// The camera takes a new aperture within this, or the pass goes on
/// without it.
pub(crate) const APERTURE_WAIT: Duration = Duration::from_secs(30);

/// One aperture arm: its RAWs' positions and shutters.
#[derive(Clone, Debug, PartialEq)]
pub(crate) struct Arm {
    pub f_number: u64,
    pub positions: Vec<u16>,
    pub shutters: Vec<u64>,
}

#[derive(Debug)]
pub(crate) enum CompareStep {
    /// The camera to the arm's aperture.
    Aperture {
        sent: Option<Instant>,
        since: Instant,
    },
    /// The arm's RAWs, on the workspace's survey machinery.
    Capturing,
    /// `strehl aperture-check` over the survey's cluster and the arms.
    Checking {
        job: Box<super::tools::EngineJob>,
        deadline: Instant,
    },
    /// The camera to the aperture the pass leaves it at.
    Leaving {
        f_number: u64,
        sent: Option<Instant>,
        since: Instant,
    },
}

/// The compare stage: the arms planned, the one being taken, the runs taken.
#[derive(Debug)]
pub(crate) struct Compare {
    /// The survey's aperture.
    pub reference: u64,
    pub arms: Vec<Arm>,
    pub next: usize,
    pub runs: Vec<(u64, std::path::PathBuf)>,
    pub step: CompareStep,
    pub started: Instant,
    /// The survey's calibration result, put back on the workspace's
    /// calibration once the arms are done (the plan reads it there).
    pub result: Value,
}

/// Deletes a calibration's run (only a folder with a capture's journal and
/// manifest, never a stack: lane g1, [`super::own_run::remove`]).
pub(crate) fn remove_run(run: &std::path::Path) {
    super::own_run::remove(run, None);
}

/// The cluster's spacing at sharp depth `w0` (see [`survey_grid`]).
pub(crate) fn cluster_spacing(w0: f64) -> f64 {
    (CLUSTER_SPACING_DEPTHS * w0).max(4.0)
}

/// The survey's cluster, as a focus window (both ends inside).
pub(crate) fn cluster_window(busiest: f64, w0: f64) -> (f64, f64) {
    let half = cluster_spacing(w0) * (CLUSTER as f64 - 1.0) / 2.0;
    (busiest - half - 1.0, busiest + half + 1.0)
}

/// An arm's spacing at sharp depth `width` (never under 4 units, as the
/// cluster's).
pub(crate) fn arm_spacing(width: f64) -> f64 {
    (ARM_SPACING_DEPTHS * width).max(4.0)
}

/// The sharp depth the arms are spaced for: the survey's measured one,
/// else the one its cluster was planned for.
pub(crate) fn arm_width(survey: Option<&Value>, planned: f64) -> f64 {
    survey
        .and_then(|v| v["step"]["width"].as_f64())
        .filter(|w| w.is_finite() && *w > 0.0)
        .unwrap_or(planned)
}

/// The arms against the survey at `reference`: for each aperture the
/// camera offers, [`ARM_POSITIONS`] positions [`arm_spacing`] apart around
/// the busiest moved by the lens's focus offset (`offset(f)`, lens units
/// from the reference to `f`: each arm centred where its own aperture
/// focuses), at the survey's long shutter scaled by the light (at most `max`
/// seconds: [`ARM_LONG_MAX_S`], or C1's shutter cap when longer). `at` is
/// the busiest position and the sharp depth the survey measured
/// ([`arm_width`]).
#[allow(clippy::too_many_arguments)]
pub(crate) fn arms(
    reference: u64,
    compare: &[u64],
    (busiest, width): (f64, f64),
    long: u64,
    options: &[u64],
    reach: (u16, u16),
    offset: impl Fn(u64) -> f64,
    max: f64,
) -> Vec<Arm> {
    let (near, far) = (f64::from(reach.0), f64::from(reach.1.max(reach.0)));
    let spacing = arm_spacing(width);
    let Some(t) = seconds(long) else {
        return Vec::new();
    };
    compare
        .iter()
        .filter(|f| **f != reference && **f > 0)
        .filter_map(|&f| {
            let k = (f as f64 / reference as f64).powi(2);
            let shutter = nearest(options, t * k, max)?;
            let centre = busiest + offset(f);
            let positions: Vec<u16> = (0..ARM_POSITIONS)
                .map(|i| {
                    let p = centre + spacing * (i as f64 - (ARM_POSITIONS - 1) as f64 / 2.0);
                    p.round().clamp(near, far).clamp(0.0, 65535.0) as u16
                })
                .collect();
            Some(Arm {
                f_number: f,
                shutters: vec![shutter; positions.len()],
                positions,
            })
        })
        .collect()
}

/// The arms' price by the host's own timing: RAWs and seconds of capture
/// (each arm its own run; the aperture changes and the reading on this PC
/// are not in it). `None` seconds when a shutter is not known.
pub(crate) fn arms_price(arms: &[Arm], settle_ms: u32) -> Value {
    let each: Vec<Value> = arms
        .iter()
        .map(|a| {
            json!({"f_number": a.f_number, "raws": a.positions.len(),
                "spacing": a.positions.windows(2).map(|w| f64::from(w[1]) - f64::from(w[0]))
                    .find(|d| *d > 0.0),
                "seconds": single_run_seconds(&a.shutters, settle_ms)})
        })
        .collect();
    let raws: usize = arms.iter().map(|a| a.positions.len()).sum();
    let seconds: Option<f64> = arms
        .iter()
        .map(|a| single_run_seconds(&a.shutters, settle_ms))
        .sum();
    json!({"raws": raws, "seconds": seconds, "arms": each})
}

/// `strehl aperture-check`'s arguments: the survey's cluster at the
/// reference, each arm's run.
pub(crate) fn check_args(
    reference: u64,
    survey_run: &std::path::Path,
    window: (f64, f64),
    runs: &[(u64, std::path::PathBuf)],
) -> Vec<std::ffi::OsString> {
    let mut args: Vec<std::ffi::OsString> = vec![
        "aperture-check".into(),
        "--reference".into(),
        reference.to_string().into(),
        "--arm".into(),
    ];
    let mut arm = std::ffi::OsString::from(format!("{reference}="));
    arm.push(survey_run.as_os_str());
    args.push(arm);
    args.push("--window".into());
    args.push(format!("{reference}={:.0}..{:.0}", window.0, window.1).into());
    for (f, run) in runs {
        args.push("--arm".into());
        let mut arm = std::ffi::OsString::from(format!("{f}="));
        arm.push(run.as_os_str());
        args.push(arm);
    }
    args
}

/// The survey restated at aperture `to` from `from`: the in-focus range and
/// suggested bounds moved `units` (where those planes are in focus there),
/// every advised shutter scaled by the light to the nearest offered, the
/// long shutter's seconds with them, and the sharp depth by `width_ratio`
/// (a narrower aperture's is deeper). The measured survey is kept beside it.
pub(crate) fn at_aperture(
    survey: &Value,
    from: u64,
    to: u64,
    units: f64,
    width_ratio: f64,
    options: &[u64],
) -> Value {
    let mut v = survey.clone();
    let k = (to as f64 / from as f64).powi(2);
    let scale = |c: &Value| -> Value {
        c.as_u64()
            .and_then(seconds)
            .and_then(|t| super::aperture::nearest_code(options, t * k))
            .map_or(c.clone(), |c| json!(c))
    };
    for key in [
        "suggested_start",
        "suggested_end",
        "in_focus_first",
        "in_focus_last",
    ] {
        if let Some(p) = v["depth"][key].as_f64() {
            v["depth"][key] = json!(p + units);
        }
    }
    let advice = &mut v["advice"];
    for path in [
        ["highlight_pass", "base_code"],
        ["highlight_pass", "short_code"],
        ["protect", "code"],
        ["accept", "code"],
    ] {
        if !advice[path[0]][path[1]].is_null() {
            advice[path[0]][path[1]] = scale(&advice[path[0]][path[1]]);
        }
    }
    if let Some(codes) = advice["ladder"]["codes"].as_array().cloned() {
        advice["ladder"]["codes"] = Value::Array(codes.iter().map(scale).collect());
    }
    if let Some(t) = v["shutters"]["long_effective_s"].as_f64() {
        v["shutters"]["long_effective_s"] = json!(t * k);
    }
    if width_ratio.is_finite() && width_ratio > 0.0 {
        for key in ["width", "width_p10", "width_p90"] {
            if let Some(w) = v["step"][key].as_f64() {
                v["step"][key] = json!(w * width_ratio);
            }
        }
        if let Some(w) = v["step"]["width"].as_f64() {
            v["step"]["suggested_step"] = json!(step_for(w));
        }
    }
    // Lane qf-apcompare: the summary says what the readout and the plan now
    // use (the chosen aperture's), then what was measured, named as such.
    if from != to
        && let Some(measured) = survey["summary"].as_str()
    {
        v["summary"] = json!(format!(
            "{} As measured at {}: {measured}",
            restated_sentence(&v, to),
            super::aperture::f_label(from)
        ));
    }
    v["aperture"] = json!({"from": from, "to": to, "focus_units": units,
        "width_ratio": width_ratio, "measured": survey.clone()});
    v
}

/// The restated survey in a sentence: "At f/5.6, the aperture chosen: in
/// focus from 56192 to 62379; detail stays sharp over about 109 focus
/// units; a step of 15 suits it."
fn restated_sentence(v: &Value, to: u64) -> String {
    let mut parts = Vec::new();
    if let (Some(a), Some(b)) = (
        v["depth"]["in_focus_first"].as_f64(),
        v["depth"]["in_focus_last"].as_f64(),
    ) {
        parts.push(format!("in focus from {a:.0} to {b:.0}"));
    }
    if let Some(w) = v["step"]["width"].as_f64() {
        parts.push(format!("detail stays sharp over about {w:.0} focus units"));
    }
    if let Some(st) = v["step"]["suggested_step"].as_u64() {
        parts.push(format!("a step of {st} suits it"));
    }
    format!(
        "At {}, the aperture chosen: {}.",
        super::aperture::f_label(to),
        if parts.is_empty() {
            "the survey as measured".to_owned()
        } else {
            parts.join("; ")
        }
    )
}

/// The verdict of `strehl aperture-check` as the pass uses it: the choice,
/// and for it the focus shift and width ratio against the reference (the
/// measured shift when its error is under 3 units, else `table`).
pub(crate) fn verdict(check: &Value, table: impl Fn(u64) -> f64) -> Option<(u64, f64, f64)> {
    let choice = check["choice"].as_u64()?;
    let reference = check["reference"].as_u64()?;
    if choice == reference {
        return Some((choice, 0.0, 1.0));
    }
    let arm = check["compared"]
        .as_array()?
        .iter()
        .find(|c| c["f_number"].as_u64() == Some(choice))?;
    let shift = match (
        arm["focus_shift"].as_f64(),
        arm["focus_shift_error"].as_f64(),
    ) {
        (Some(s), Some(e)) if e < 3.0 => s,
        _ => table(choice),
    };
    let width = arm["width_ratio"]
        .as_f64()
        .filter(|w| w.is_finite() && *w > 0.0)
        .unwrap_or(1.0);
    Some((choice, shift, width))
}

impl std::fmt::Debug for Sweep {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        let (a, b) = self.progress();
        write!(f, "Sweep({a} of {b})")
    }
}

/// What the pass has measured, each with where it came from.
#[derive(Debug, Default)]
pub(crate) struct Facts {
    pub peaks: Option<Peaks>,
    pub sweep_seconds: Option<f64>,
    pub sweep_positions: usize,
    /// The busiest position (the sweep's), where the test and the cluster
    /// are taken and the lens is left.
    pub busiest: Option<u16>,
    /// The test pair's body top at its long shutter, and the shutters the
    /// survey used (codes).
    pub test_top: Option<f64>,
    pub shutters: Option<(u64, u64)>,
    /// Seconds the light had been on when the first RAW was taken.
    pub light_on_seconds: Option<f64>,
    /// The aperture (FNumber value) the pass measured at: best focus moves
    /// with it, so another aperture makes the pass stale.
    pub f_number: Option<u64>,
    /// The survey's `strehl survey` JSON (restated at the chosen aperture
    /// when the compare chose another; see [`at_aperture`]).
    pub survey: Option<Value>,
    /// `strehl aperture-check`'s JSON, and why apertures were not compared
    /// (held, another lens, the camera did not take one).
    pub aperture_check: Option<Value>,
    pub aperture_note: Option<String>,
    /// Lane qf-apcompare: the arms as planned, [`arms_price`].
    pub compare_plan: Option<Value>,
    /// The sweep's preview size (its tiles cover part of it).
    pub preview_size: Option<[usize; 2]>,
    /// Counts every change of the facts the lenses draw.
    pub revision: u64,
    /// The proof planes taken since the pass (spec 5.8), and how many more
    /// are asked for.
    pub proofs: Vec<ProofResult>,
    pub proofs_wanted: usize,
    /// The survey's run, kept until Start, New capture or the next
    /// calibration (the owner's decision 2): the core sample reads it.
    pub survey_run: Option<std::path::PathBuf>,
    /// C3: the stillness probe's `strehl stillness probe` JSON (its
    /// `captured_unix_ms` says when; see [`probe_unix_ms`]), and whether one
    /// is asked for.
    pub stillness: Option<Value>,
    pub stillness_wanted: bool,
    /// C1 second rework, point 1: what the survey left out to fit its time
    /// limit (the rule's switch on only).
    pub survey_left_out: Option<String>,
    /// C1, behind `plan.exposure`: the exposure rule's choice, or why there
    /// is none (absent with the switch off).
    pub exposure_rule: Option<Result<super::exposure_rule::Choice, String>>,
    /// Lane closeup-cal (`STREHL_SWEEP_EXTEND`): the lens's travel ends
    /// (low, high) the kept range reaches with the subject still in focus
    /// there (`met`: stood at in this pass; else the host's recorded end,
    /// which may be short of the real one). The range and the survey stop
    /// there.
    pub lens_cut: (Option<sweep::LensEnd>, Option<sweep::LensEnd>),
    /// Lane qf-survey: the sweep's curve width (median over its kept
    /// tiles, focus units) and how many tiles gave one
    /// ([`sweep::curve_width`]).
    pub sweep_curve: Option<(f64, usize)>,
    /// Lane qf-survey: the survey as planned before its Start
    /// ([`fit_survey`]): its seed, grid, cluster, RAWs, the host's time for
    /// them and the deadline that follows.
    pub survey_plan: Option<SurveyPlanned>,
    /// Lane qf-survey: the survey's RAWs taken of those planned, and the
    /// seconds left by the pace so far (the running line).
    pub survey_progress: Option<(u64, u64, Option<f64>)>,
}

/// Lane qf-survey: the survey's plan as the pass reports it (snapshot
/// `capture.tools.calibration.pass.survey_plan`).
#[derive(Clone, Debug, PartialEq)]
pub(crate) struct SurveyPlanned {
    /// The sharp depth the grid and the cluster were planned for, and where
    /// it came from: "lens memory", "sweep" or "default".
    pub w0: f64,
    pub source: &'static str,
    /// The grid's spacing (w0, or wider to fit the limit) and the cluster.
    pub spacing: f64,
    pub cluster: Cluster,
    pub raws: usize,
    /// The host's own time for the RAWs ([`single_run_seconds`]).
    pub seconds: Option<f64>,
    /// The deadline the survey's capture is given, from its Start.
    pub deadline_s: f64,
}

impl SurveyPlanned {
    pub fn public(&self) -> Value {
        json!({"w0": self.w0, "source": self.source, "spacing": self.spacing,
            "cluster": {"count": self.cluster.count, "spacing": self.cluster.spacing},
            "raws": self.raws, "seconds": self.seconds, "deadline_s": self.deadline_s})
    }
}

/// Lane closeup-cal (review F3): the focus a survey may use. A survey runs
/// upward and its first position is approached from `approach` below, which
/// the host's travel check refuses past the near end; so with `extend` the
/// low end is held `approach` inside the near end. Off, `travel` as before.
pub(crate) fn survey_reach(travel: (u16, u16), approach: u16, extend: bool) -> (u16, u16) {
    if extend {
        (travel.0.saturating_add(approach).min(travel.1), travel.1)
    } else {
        travel
    }
}

/// Lane closeup-cal: the readout's words for a range that reaches the
/// lens's end: "cut off" only for an end met in this pass (review F2).
pub(crate) fn lens_end_words(
    cut: (Option<sweep::LensEnd>, Option<sweep::LensEnd>),
) -> &'static str {
    let ends = [cut.0, cut.1];
    if ends.iter().flatten().all(|e| e.met) {
        ", cut off at the lens's end of travel"
    } else {
        ", to the lens's recorded end of travel"
    }
}

/// When a stillness probe's RAWs were taken (Unix ms): its
/// `captured_unix_ms` (the latest RAW's write time), else, for a probe that
/// does not carry it, `measured_unix_ms` (when it was analysed). A probe of
/// old RAWs analysed now is as old as its RAWs.
pub(crate) fn probe_unix_ms(v: &Value) -> Option<u64> {
    v["captured_unix_ms"]
        .as_u64()
        .or_else(|| v["measured_unix_ms"].as_u64())
}

impl Facts {
    /// The stillness probe if its RAWs were taken at or after `since` (C1
    /// treats a probe older than the session as absent; C3 spec 5).
    pub fn stillness_since(&self, since: std::time::SystemTime) -> Option<&Value> {
        let v = self.stillness.as_ref()?;
        let at = std::time::UNIX_EPOCH + Duration::from_millis(probe_unix_ms(v)?);
        (at >= since).then_some(v)
    }
}

/// C3: the stillness probe after a calibration (spec 1): a test run
/// at the busiest position of two four-shot groups, the plan's shutter and
/// the offered shutter nearest an eighth of it, then `strehl stillness
/// probe` on it; the run deleted once read.
#[derive(Debug, Default)]
pub(crate) enum StillProbe {
    #[default]
    Idle,
    /// One of the probe's two runs: a test shot is one focus position on
    /// every host, so the long group and the short group are two runs, the
    /// long one first (C1 second rework, point 5).
    Capturing {
        /// Its run, found by the request (lane g1: a helper capture reads
        /// or removes only the run it started).
        run: super::own_run::OwnRun,
        /// The long run's folder, once taken: this run is the short one.
        long_dir: Option<std::path::PathBuf>,
        /// Where, and the short group's shutter.
        at: u16,
        short: u64,
        /// The plan's shutter, put back after the short group.
        long: u64,
        since: Instant,
        /// This run's time limit ([`probe_run_limit`]); it holds also when
        /// the host stops answering (C1 second rework, point 6).
        deadline: Instant,
    },
    Measuring {
        /// The long run's folder and the short run's.
        runs: Vec<std::path::PathBuf>,
        job: Box<super::tools::EngineJob>,
        /// The reading's time limit ([`reading_limit`]).
        deadline: Instant,
    },
    Failed(String),
}

impl StillProbe {
    pub fn running(&self) -> bool {
        matches!(self, Self::Capturing { .. } | Self::Measuring { .. })
    }
}

/// The probe's two shutters: the plan's `long` and the offered shutter
/// nearest an eighth of it (three stops), if it is shorter.
pub(crate) fn probe_shutters(offered: &[u64], long: u64) -> Option<(u64, u64)> {
    use strehl_capture::timing::shutter_seconds;
    let t = shutter_seconds(long)? / 8.0;
    let short = offered
        .iter()
        .filter_map(|&c| Some((c, shutter_seconds(c)?)))
        .min_by(|a, b| (a.1 / t).log2().abs().total_cmp(&(b.1 / t).log2().abs()))?
        .0;
    (shutter_seconds(short)? < shutter_seconds(long)? * 0.75).then_some((long, short))
}

/// One probe run's time limit: its four-shot group at `shutter_s` by the
/// host's timing, the run's setup, the light's warm-up when the host
/// manages power, and a minute for the host and the transfer (C1 second
/// rework, point 6).
pub(crate) fn probe_run_limit(shutter_s: f64, settle_ms: u32, warmup: Duration) -> Duration {
    let settle = f64::from(settle_ms) / 1000.0;
    let group = (shutter_s + 0.55).max(0.83) * 4.0 + 1.0 + (settle - 0.55).max(0.0);
    Duration::from_secs_f64(group + settle + 1.0 + 60.0) + warmup
}

/// A reading's time limit: the engine decodes `raws` RAWs (about 2 s each
/// on this PC's CPU), with a minute to start and room for a loaded host.
pub(crate) fn reading_limit(raws: usize) -> Duration {
    Duration::from_secs(60 + 15 * raws as u64)
}

/// `strehl stillness probe`'s arguments for a probe taken as two runs:
/// the long group's run and the short group's.
pub(crate) fn probe_pair_args(
    long: &std::path::Path,
    short: &std::path::Path,
) -> Vec<std::ffi::OsString> {
    vec![
        "stillness".into(),
        "probe".into(),
        "--long".into(),
        long.as_os_str().to_owned(),
        "--short".into(),
        short.as_os_str().to_owned(),
    ]
}

/// `strehl stillness probe`'s arguments for a probe run of both groups (a
/// run taken by hand; the desktop takes two runs: [`probe_pair_args`]).
#[cfg(test)]
pub(crate) fn probe_args(run: &std::path::Path) -> Vec<std::ffi::OsString> {
    vec![
        "stillness".into(),
        "probe".into(),
        run.as_os_str().to_owned(),
    ]
}

/// The readout's row for a stillness probe (C3 spec 3 and 4): what the long
/// exposure kept and the one blur that fits, and the members' drift.
pub(crate) fn stillness_row(v: &Value) -> Option<[String; 3]> {
    let p = &v["probe"];
    let (b1, b2, blur) = (
        p["kept"][0].as_f64()?,
        p["kept"][1].as_f64()?,
        p["blur_px"].as_f64()?,
    );
    let drift = v["long_placement"]["drift_rms"]
        .as_array()
        .and_then(|d| Some((d.first()?.as_f64()?, d.get(1)?.as_f64()?)))
        .map(|(x, y)| format!("; shots drift {:.2} px", x.hypot(y)))
        .unwrap_or_default();
    let past = v["long_placement"]["past_half"]
        .as_array()
        .filter(|a| !a.is_empty())
        .map(|a| format!(", {} past half a photosite", a.len()))
        .unwrap_or_default();
    let shutters = match (v["long_s"].as_f64(), v["short_s"].as_f64()) {
        (Some(l), Some(s)) => format!("{} against {}", seconds_label(l), seconds_label(s)),
        _ => "long against short".into(),
    };
    // One probe's error (`kept_err`; absent in probes before the rework).
    let err = match (p["kept_err"][0].as_f64(), p["kept_err"][1].as_f64()) {
        (Some(e1), Some(e2)) => format!(" (+-{e1:.3} / {e2:.3})"),
        _ => String::new(),
    };
    let what = if p["inconclusive"].as_bool() == Some(true) {
        let why = p["reasons"][0]
            .as_str()
            .unwrap_or("the bands do not fit motion");
        format!("inconclusive, not motion: {why}; {b1:.3} / {b2:.3} of B1 / B2 kept{err}")
    } else {
        let blur = match (p["blur_px_lo"].as_f64(), p["blur_px_hi"].as_f64()) {
            (Some(lo), Some(hi)) if lo <= 0.0 => {
                format!("no blur resolved (under {hi:.2} px rms)")
            }
            (Some(lo), Some(hi)) => format!("blur {blur:.2} px rms ({lo:.2} to {hi:.2})"),
            _ => format!("blur {blur:.2} px rms"),
        };
        format!("{blur}: {b1:.3} / {b2:.3} of B1 / B2 kept{err}")
    };
    // Without the camera's noise model the folds are read from the frames
    // and the blur can read low (`stillness::ALIAS_RESIDUAL_NO_PROFILE`).
    let model = if p["noise_model"].as_bool() == Some(false) {
        "; no noise model for this camera: may read stiller"
    } else {
        ""
    };
    Some([
        "Stillness".into(),
        format!("{what}{drift}{past}"),
        format!(
            "RAWs, {shutters}, {} tiles{model}",
            p["tiles"].as_u64().unwrap_or(0)
        ),
    ])
}

/// The readout's row for the survey's coherent width (C2 spec 2): the
/// finest band with signal, its width and the step it supports, and the
/// planes that step gives over the measured bounds. `planned`: with C2's
/// switch on, the planner's step and its share of the width
/// (`step_plan::SHARE`), stated instead of the estimator's own 0.45; `None`
/// gives the row exactly as before.
pub(crate) fn coherent_row(
    survey: &Value,
    bounds: Option<(u16, u16)>,
    planned: Option<(u16, f64)>,
) -> Option<[String; 3]> {
    let c = &survey["step"]["coherent"];
    if !c.is_object() {
        return None;
    }
    let band = c["finest_band"]
        .as_u64()
        .and_then(|b| c["bands"].get(b as usize))
        .and_then(|b| Some((b["lo"].as_f64()?, b["hi"].as_f64()?)));
    let (Some(w), Some(mut step), Some((lo, hi))) =
        (c["width"].as_f64(), c["step_offered"].as_u64(), band)
    else {
        return Some([
            "Coherent width".into(),
            "not measured".into(),
            c["notes"][0]
                .as_str()
                .unwrap_or("no band with signal in the cluster")
                .to_owned(),
        ]);
    };
    let share = match planned {
        Some((s, share)) => {
            step = u64::from(s);
            format!("{share:.2}")
        }
        None => "0.45".to_owned(),
    };
    let planes = bounds
        .map(|(a, b)| {
            // On: counted as the plan counts its positions (`step_plan::planes`).
            let n = match planned {
                Some((s, _)) => super::step_plan::planes(b.abs_diff(a), s) as u64,
                None => (b.abs_diff(a) as u64) / step.max(1) + 1,
            };
            format!(", {n} planes over Start to End")
        })
        .unwrap_or_default();
    Some([
        "Coherent width".into(),
        format!("{w:.0} units: step {step} ({share} of it){planes}"),
        format!(
            "{lo:.2}-{hi:.2} cycles/px, {} tiles, {} RAWs",
            c["tiles"].as_u64().unwrap_or(0),
            c["positions"].as_u64().unwrap_or(0)
        ),
    ])
}

/// C2 behind its switch: the step a finished pass sets comes from the
/// survey's coherent width by [`super::step_plan::choose`] (when measured and
/// the step is not held), in the intents; the words are set by
/// [`plan_fill`] once the exposure is known. Off, nothing changes. Lane
/// step-offer reads it too (`capture-step-offer.rs`), to offer the step.
pub(crate) fn plan_step(
    survey: &Value,
    held: Held,
    marks: Option<(u16, u16)>,
    intents: &mut [super::plan::PlanIntent],
    set: &mut Vec<String>,
) -> Option<(
    super::step_plan::StepChoice,
    Option<super::step_plan::Bounds>,
)> {
    use super::plan::PlanIntent;
    if held.step {
        return None;
    }
    let today = intents.iter().find_map(|i| match i {
        PlanIntent::SetStep(s) => Some(*s),
        _ => None,
    })?;
    // The calibration's own bounds when it sets them, else the owner's marks.
    // Per side: `measured_bounds` keeps the owner's mark on a side with no
    // suggestion, and that side stays the owner's.
    let m = marks.map(|(a, b)| (a.min(b), a.max(b)));
    let d = &survey["depth"];
    let bounds = intents
        .iter()
        .find_map(|i| match i {
            PlanIntent::UseSubjectBounds(lo, hi) => Some(super::step_plan::Bounds {
                lo: *lo,
                hi: *hi,
                lo_owner: d["suggested_start"].is_null() && m.is_some_and(|m| m.0 == *lo),
                hi_owner: d["suggested_end"].is_null() && m.is_some_and(|m| m.1 == *hi),
            }),
            _ => None,
        })
        .or(m.map(|(lo, hi)| super::step_plan::Bounds {
            lo,
            hi,
            lo_owner: true,
            hi_owner: true,
        }));
    let span = bounds.map(|b| b.hi - b.lo);
    match super::step_plan::choose(&survey["step"]["coherent"], today, span) {
        Ok(choice) => {
            for i in intents.iter_mut() {
                if let PlanIntent::SetStep(s) = i {
                    *s = choice.step;
                }
            }
            Some((choice, bounds))
        }
        Err(why) => {
            set.push(format!("step not from the coherent width: {why}"));
            None
        }
    }
}

/// One proof plane (spec 5.8): a four-shot group exactly as the plan stands
/// at the busiest position, checked as the capture checks its groups, and
/// the highlight group after it when the plan has them.
#[derive(Clone, Debug, PartialEq)]
pub(crate) struct ProofResult {
    /// "pass", "demote" or "retake" (the check's verdict), and its reason.
    pub verdict: String,
    pub reason: Option<String>,
    /// The capture would have retaken it.
    pub retake: bool,
    /// The shots' local disagreement at the 99th percentile and its limit
    /// (photosites), and the largest member residual.
    pub local_px: Option<f64>,
    pub limit_px: Option<f64>,
    pub residual_px: Option<f64>,
    /// Seconds the plane took (base and highlight groups).
    pub seconds: f64,
    /// The check's per-tile local disagreement (the Still lens): columns,
    /// rows, sensor pixels a tile, values (NaN where not measured).
    pub map: Option<(usize, usize, f32, Vec<f32>)>,
}

impl ProofResult {
    /// From `strehl pixel-shift --json`'s first group.
    pub fn from_report(v: &Value, seconds: f64) -> Option<Self> {
        let g = v["groups"].as_array()?.first()?;
        let residual = g["residual_px"].as_array().map(|r| {
            r.iter()
                .filter_map(|p| Some(p.get(0)?.as_f64()?.hypot(p.get(1)?.as_f64()?)))
                .fold(0.0, f64::max)
        });
        let map = (|| {
            let grid = g["tile_grid"].as_array()?;
            let (cols, rows) = (
                grid.first()?.as_u64()? as usize,
                grid.get(1)?.as_u64()? as usize,
            );
            let tile = g["tile"].as_f64()? as f32 * 2.0;
            let values: Vec<f32> = g["tile_local_map"]
                .as_array()?
                .iter()
                .map(|v| v.as_f64().map_or(f32::NAN, |x| x as f32))
                .collect();
            (values.len() == cols * rows).then_some((cols, rows, tile, values))
        })();
        Some(Self {
            verdict: g["verdict"].as_str().unwrap_or("unknown").to_owned(),
            reason: g["gate"]["reason"].as_str().map(str::to_owned),
            retake: g["gate"]["retake"].as_bool().unwrap_or(false),
            local_px: g["gate"]["local_px"].as_f64(),
            limit_px: g["gate"]["local_tolerance_px"].as_f64(),
            residual_px: residual,
            seconds,
            map,
        })
    }

    /// Clean: the checker passed it (its shots agree). A group the capture's
    /// gate keeps can still be demoted by the checker (MEASURED on the rig
    /// 2026-11-27: kept at 0.29 px local, demoted for its witness pairs).
    pub fn clean(&self) -> bool {
        self.reason.is_none() && self.verdict.starts_with("pass")
    }
}

/// The proof's stages, driven once a frame by the workspace.
#[derive(Debug, Default)]
pub(crate) enum Proof {
    #[default]
    Idle,
    /// A test run being taken: the base group, then the highlight group.
    /// `run` finds the group's run (lane g1: only the run asked for).
    Base {
        run: super::own_run::OwnRun,
        since: Instant,
    },
    Highlight {
        run: super::own_run::OwnRun,
        base: std::path::PathBuf,
        since: Instant,
        base_seconds: f64,
    },
    /// The base group being checked by the engine.
    Checking {
        base: std::path::PathBuf,
        others: Vec<std::path::PathBuf>,
        job: Box<super::tools::EngineJob>,
        seconds: f64,
    },
    Failed(String),
}

impl std::fmt::Debug for super::tools::EngineJob {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(f, "EngineJob({:.0} s)", self.elapsed().as_secs_f64())
    }
}

impl Proof {
    pub fn running(&self) -> bool {
        matches!(
            self,
            Self::Base { .. } | Self::Highlight { .. } | Self::Checking { .. }
        )
    }
}

/// "3 of 5 groups clean, 1 would be retaken" (spec 5.8).
pub(crate) fn proof_line(proofs: &[ProofResult]) -> Option<String> {
    let last = proofs.last()?;
    let clean = proofs.iter().filter(|p| p.clean()).count();
    let retaken = proofs.iter().filter(|p| p.retake).count();
    let secs = proofs.iter().map(|p| p.seconds).sum::<f64>() / proofs.len() as f64;
    Some(if proofs.len() == 1 {
        let within = match (last.local_px, last.limit_px) {
            (Some(l), Some(m)) => format!(": its shots within {l:.2} px (limit {m:.2})"),
            _ => String::new(),
        };
        format!(
            "{}{within}; {secs:.1} s a plane",
            if last.clean() {
                "clean"
            } else if last.retake {
                "would be retaken"
            } else {
                "not clean, kept"
            }
        )
    } else {
        format!(
            "{clean} of {} groups clean, {retaken} would be retaken; {secs:.1} s a plane",
            proofs.len()
        )
    })
}

/// What calibrations taught about the lens (spec 8), by focus position to
/// the nearest [`MEMORY_BIN`] units, newest last: the sharp depth and the
/// coarse-to-fine offset. They seed the next calibration there; they are
/// never shown as a subject's figures (the sharp depth differed by a third
/// between subjects at one position, grounding R5).
#[derive(Clone, Debug, Default, PartialEq, serde::Serialize, serde::Deserialize)]
pub(crate) struct LensMemory {
    pub entries: Vec<LensEntry>,
    /// By catalog subject: its last calibration's in-focus range and when
    /// (spec 8). A new calibration of it centres its sweep there.
    #[serde(default)]
    pub subjects: std::collections::BTreeMap<String, SubjectEntry>,
    /// When the light was last seen switched on and off (unix seconds), so
    /// a desktop opened with the light on knows how long it has been.
    #[serde(default)]
    pub light_on_unix: Option<u64>,
    #[serde(default)]
    pub light_off_unix: Option<u64>,
    /// A survey run kept for the core sample: a desktop that starts finds
    /// it here and deletes it (the run outlived the desktop that kept it).
    #[serde(default)]
    pub kept_survey: Option<std::path::PathBuf>,
    /// What this rig measured of its stand (C1, C3): its stillness probes.
    /// Not written while empty.
    #[serde(
        default,
        skip_serializing_if = "super::stand::StandData::is_empty",
        deserialize_with = "super::stand::lenient"
    )]
    pub stand: super::stand::StandData,
}

#[derive(Clone, Debug, PartialEq, serde::Serialize, serde::Deserialize)]
pub(crate) struct SubjectEntry {
    pub in_focus: [f64; 2],
    pub unix: u64,
}

#[derive(Clone, Debug, PartialEq, serde::Serialize, serde::Deserialize)]
pub(crate) struct LensEntry {
    pub bin: u32,
    pub width: Option<f64>,
    pub offset: Option<f64>,
    pub unix: u64,
}

/// Focus units a remembered figure covers.
pub(crate) const MEMORY_BIN: u32 = 2000;
/// Entries kept in all.
const MEMORY_KEPT: usize = 64;

impl LensMemory {
    pub fn load(path: &std::path::Path) -> Self {
        std::fs::read_to_string(path)
            .ok()
            .and_then(|t| serde_json::from_str(&t).ok())
            .unwrap_or_default()
    }
    pub fn save(&self, path: &std::path::Path) -> std::io::Result<()> {
        let text = serde_json::to_string_pretty(self).map_err(std::io::Error::other)?;
        let tmp = path.with_extension("json.tmp");
        std::fs::write(&tmp, text)?;
        std::fs::rename(&tmp, path)
    }
    fn bin(position: f64) -> u32 {
        ((position / f64::from(MEMORY_BIN)).round().max(0.0) as u32) * MEMORY_BIN
    }
    pub fn record(&mut self, position: f64, width: Option<f64>, offset: Option<f64>, unix: u64) {
        if width.is_none() && offset.is_none() {
            return;
        }
        self.entries.push(LensEntry {
            bin: Self::bin(position),
            width,
            offset,
            unix,
        });
        if self.entries.len() > MEMORY_KEPT {
            self.entries.drain(..self.entries.len() - MEMORY_KEPT);
        }
    }
    /// The light's time on as remembered: seconds since it was switched
    /// on, if it was seen switched on after it was last seen off.
    pub fn light_on_seconds(&self, now_unix: u64) -> Option<u64> {
        let on = self.light_on_unix?;
        (self.light_off_unix.is_none_or(|off| off < on)).then(|| now_unix.saturating_sub(on))
    }
    /// The newest sharp depth and offset remembered at `position`'s bin.
    pub fn seed(&self, position: f64) -> (Option<f64>, Option<f64>) {
        let bin = Self::bin(position);
        let at = || self.entries.iter().rev().filter(move |e| e.bin == bin);
        (at().find_map(|e| e.width), at().find_map(|e| e.offset))
    }
}

/// The lens's coarse-to-fine offset as this pass measured it (spec 5.3
/// point 6): the median, over preview tiles the sweep kept, of the RAW
/// survey's focus at the tile's centre less the sweep's peak (without the
/// offset it added). `None` under 30 tiles.
pub(crate) fn measured_offset(
    peaks: &Peaks,
    preview: [usize; 2],
    maps: &Value,
    active: [f64; 2],
) -> Option<f64> {
    let (cols, rows) = (
        maps["cols"].as_u64()? as usize,
        maps["rows"].as_u64()? as usize,
    );
    let tile = maps["tile_px"].as_f64().unwrap_or(64.0);
    let focus = maps["focus"].as_array()?;
    let mut d = Vec::new();
    for (t, f) in peaks.focus.iter().enumerate() {
        let Some(f) = f else { continue };
        let (tx, ty) = (t % peaks.cols, t / peaks.cols);
        let fx = (tx as f64 + 0.5) * super::sweep::TILE as f64 / preview[0].max(1) as f64;
        let fy = (ty as f64 + 0.5) * super::sweep::TILE as f64 / preview[1].max(1) as f64;
        let (rx, ry) = (
            (fx * active[0] / tile) as usize,
            (fy * active[1] / tile) as usize,
        );
        if rx >= cols || ry >= rows {
            continue;
        }
        if let Some(raw) = focus.get(ry * cols + rx).and_then(Value::as_f64) {
            d.push(raw - (f - peaks.offset));
        }
    }
    if d.len() < 30 {
        return None;
    }
    d.sort_by(f64::total_cmp);
    Some(d[d.len() / 2])
}

/// Values the owner set by hand since "New capture" (spec 3, rule 2): a
/// calibration never changes them; its own values fill the rest.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub(crate) struct Held {
    pub bounds: bool,
    pub step: bool,
    pub exposure: bool,
    /// The owner chose the aperture: the pass measures at it and compares
    /// none (the owner's decision 2 of 2026-12-07).
    pub aperture: bool,
}

/// The retained-detail target of the suggested step (owner, 2026-11-26 and
/// 2026-11-27: 99 %).
pub(crate) const DETAIL_TARGET: f64 = 0.99;

/// Review of lane qf-survey after rig day 12 (the ratchet): a width the
/// survey read from every long position (its fall-back) is trusted only from
/// a grid of at least this many long frames a width. Rig night 11's survey:
/// its grid at 2.8 frames a width read 126.3 against 125.8; at 1.4 it read
/// 147, at 0.9 165. Rig day 12's lens-memory passes fell back to grids of
/// about 1.3 and 1.0 and read 146.3 and 167.0 against about 114.
pub(crate) const FALLBACK_MIN_FRAMES_PER_WIDTH: f64 = 2.5;

/// The rule: **a width read by the fall-back from a grid of fewer than
/// [`FALLBACK_MIN_FRAMES_PER_WIDTH`] long frames a width is never remembered,
/// and the step uses the smaller of it and the width the survey was planned
/// for (`planned`: the lens memory's or the sweep's; `None` for the default
/// 45, which is no measurement).** With no planned width (a first
/// calibration with nothing remembered and no sweep seed) the dense
/// cluster's own reading caps it when the cluster gave one (the architect's
/// decision after the check of the rig-day-12 fix: the finer step); when it
/// gave none the reading is used as it is. The survey JSON's `step.width`
/// and `step.suggested_step` are set to the width used, the reading kept as
/// `step.held` (`read`, `planned`, `cluster`, `grid_frames_per_width`), and
/// the summary says so. Returns whether it applied.
pub(crate) fn hold_sparse_fallback(survey: &mut Value, planned: Option<f64>) -> bool {
    let Some(read) = survey["step"]["width"].as_f64() else {
        return false;
    };
    let Some(fpw) = survey["step"]["fallback"]["grid_frames_per_width"].as_f64() else {
        return false;
    };
    if fpw >= FALLBACK_MIN_FRAMES_PER_WIDTH {
        return false;
    }
    let cluster = survey["step"]["fallback"]["cluster"]["width"]
        .as_f64()
        .filter(|w| w.is_finite() && *w > 0.0);
    let width = match (planned, cluster) {
        (Some(p), _) => read.min(p),
        (None, Some(c)) => read.min(c),
        (None, None) => read,
    };
    let line = if width < read && planned.is_some() {
        format!(
            " The sharp depth is held at {width:.0} units, the width this survey was planned for: it read {read:.0} from too few frames to trust, so the step is not made coarser and the reading is not remembered."
        )
    } else if width < read {
        format!(
            " The sharp depth is held at {width:.0} units, what the survey's dense cluster read: every position together read {read:.0} from too few frames to trust, so the step is not made coarser and the reading is not remembered."
        )
    } else {
        format!(
            " The sharp depth {read:.0} was read from too few frames to trust: it is used as it is and not remembered."
        )
    };
    let step = &mut survey["step"];
    step["held"] =
        json!({"read": read, "planned": planned, "cluster": cluster, "grid_frames_per_width": fpw});
    step["width"] = json!(width);
    step["suggested_step"] = json!(step_for(width));
    if let Some(t) = survey["summary"].as_str() {
        survey["summary"] = json!(format!("{t}{line}"));
    }
    true
}

/// The width a finished survey leaves in the lens memory: none after
/// [`hold_sparse_fallback`] applied (review of lane qf-survey, rig day 12).
pub(crate) fn width_to_remember(survey: &Value) -> Option<f64> {
    if survey["step"]["held"].is_object() {
        return None;
    }
    survey["step"]["width"].as_f64()
}

/// The coarsest step whose kept detail is at least [`DETAIL_TARGET`] at the
/// sharp depth `width` (spec 5.4), by the measured retention curve.
pub(crate) fn step_for(width: f64) -> u16 {
    let mut best = 1u16;
    for step in 1..=(width.max(1.0).ceil() as u16) {
        if super::guide::detail_kept(width / f64::from(step)).low >= DETAIL_TARGET {
            best = step;
        }
    }
    best
}

/// The values a calibration gives, for the column's markers (rule 2).
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub(crate) struct Calibrated {
    pub bounds: Option<(u16, u16)>,
    pub step: Option<u16>,
    pub shutter: Option<u64>,
    /// C1: the ISO the exposure rule chose (absent as today: the camera's).
    pub iso: Option<u64>,
}

/// The bounds a calibration gives against the marks the host holds (low,
/// high). On a side the survey suggests nothing (the subject was still in
/// focus at its end frame, so it may go on) a mark already beyond the
/// measured in-focus end stays; otherwise the measured end is used. Keeping
/// any mark there left the previous staging's marks, 23,600 units from the
/// subject, beside a new step and exposure (W2: 2026-11-28, twice).
pub(crate) fn measured_bounds(survey: &Value, marks: Option<(u16, u16)>) -> Option<(u16, u16)> {
    let d = &survey["depth"];
    let unit = |v: &Value| v.as_f64().map(|f| f.round().clamp(0.0, 65535.0) as u16);
    let (first, last) = (unit(&d["in_focus_first"]), unit(&d["in_focus_last"]));
    let marks = marks.map(|(a, b)| (a.min(b), a.max(b)));
    let lo = unit(&d["suggested_start"]).or_else(|| {
        let f = first?;
        Some(marks.map(|m| m.0).filter(|m| *m <= f).unwrap_or(f))
    })?;
    let hi = unit(&d["suggested_end"]).or_else(|| {
        let l = last?;
        Some(marks.map(|m| m.1).filter(|m| *m >= l).unwrap_or(l))
    })?;
    (lo < hi).then_some((lo, hi))
}

pub(crate) fn calibrated(survey: &Value, marks: Option<(u16, u16)>) -> Calibrated {
    let advice = &survey["advice"];
    Calibrated {
        bounds: measured_bounds(survey, marks),
        step: survey["step"]["width"].as_f64().map(step_for),
        shutter: match advice["suggested"].as_str() {
            Some("highlight_pass") => advice["highlight_pass"]["base_code"].as_u64(),
            Some(k @ ("protect" | "accept")) => advice[k]["code"].as_u64(),
            _ => None,
        },
        iso: None,
    }
}

/// Fix round 2026-12-09 (exposure lane): "Body first", the calibration's
/// base exposed for the body (`advice.body_first`, `strehl survey`) with
/// highlight groups on every plane whose first is the usual base. The sway
/// inside a longer exposure is what limits it at high magnification (a 1 s
/// group kept 0.53 of the finest band against 1/4 s at closest focus,
/// audit 2026-12-08), so the base is held to the stillness check's longest
/// still exposure.
#[derive(Clone, Debug, PartialEq)]
pub(crate) struct BodyChoice {
    pub shutter: u64,
    /// The highlight groups: the first, then the shorter ones.
    pub highlight: u64,
    pub ladder: Vec<u64>,
    pub every: u16,
    /// Stops more light on the body than the usual base, after any hold.
    pub stops: f64,
    /// The survey's stops, before the stillness hold.
    pub wanted_stops: f64,
    /// The stillness check has not run: nothing holds the base yet.
    pub unchecked: bool,
}

/// A longer base must give the body this much more light (two thirds of a
/// stop; `strehl survey`'s `BODY_FIRST_MIN_STOPS`).
const BODY_FIRST_MIN_STOPS: f64 = 0.6;

/// The body-first choice from a survey's `advice`, held by the stillness
/// check: `longest` is `None` before the check, `Some(None)` when even its
/// shortest span blurred, else the longest exposure it found still.
/// `offered` are the camera's shutters. `Err` says why there is none.
pub(crate) fn body_first_choice(
    advice: &Value,
    offered: &[u64],
    longest: Option<Option<f64>>,
) -> Result<BodyChoice, String> {
    use strehl_capture::timing::shutter_seconds;
    let b = &advice["body_first"];
    let (Some(code), Some(rungs)) = (b["code"].as_u64(), b["rungs"].as_array()) else {
        return Err(
            "the calibration found no room: a longer base would clip too much of the body".into(),
        );
    };
    let rungs: Vec<u64> = rungs.iter().filter_map(Value::as_u64).collect();
    let (Some(&first), Some(base_s), Some(accept_s)) = (
        rungs.first(),
        shutter_seconds(code),
        rungs.first().and_then(|&c| shutter_seconds(c)),
    ) else {
        return Err("the calibration's body-first advice is incomplete".into());
    };
    let every = b["every"].as_u64().map_or(1, |e| e.clamp(1, 16) as u16);
    let wanted_stops = (base_s / accept_s).log2();
    let choice = |shutter: u64, secs: f64, unchecked: bool| BodyChoice {
        shutter,
        highlight: first,
        ladder: rungs[1..].to_vec(),
        every,
        stops: (secs / accept_s).log2(),
        wanted_stops,
        unchecked,
    };
    match longest {
        None => Ok(choice(code, base_s, true)),
        Some(None) => Err("the stillness check found even its shortest span blurred".into()),
        Some(Some(t)) if base_s <= t * 1.01 => Ok(choice(code, base_s, false)),
        Some(Some(t)) => offered
            .iter()
            .filter_map(|&c| Some((c, shutter_seconds(c)?)))
            .filter(|&(_, x)| x <= t * 1.01 && (x / accept_s).log2() >= BODY_FIRST_MIN_STOPS)
            .max_by(|a, b| a.1.total_cmp(&b.1))
            .map(|(c, x)| choice(c, x, false))
            .ok_or_else(|| {
                format!(
                    "the stillness check holds the base at {}: more light, not time, would give \
                     the body its {wanted_stops:.1} stops",
                    super::style::shutter_label(longest_code(offered, t).unwrap_or(first))
                )
            }),
    }
}

/// The longest offered shutter not longer than `t` seconds.
fn longest_code(offered: &[u64], t: f64) -> Option<u64> {
    offered
        .iter()
        .filter_map(|&c| Some((c, strehl_capture::timing::shutter_seconds(c)?)))
        .filter(|&(_, x)| x <= t * 1.01)
        .max_by(|a, b| a.1.total_cmp(&b.1))
        .map(|(c, _)| c)
}

/// The owner turned "Body first" on: the camera's shutters and the
/// stillness check's longest still exposure (see [`body_first_choice`]).
#[derive(Clone, Debug, PartialEq)]
pub(crate) struct BodyFirstFill {
    pub offered: Vec<u64>,
    pub longest: Option<Option<f64>>,
}

/// What a finished pass sets, value by value: the plan intents to apply for
/// those not held, and the readout's words for both. `marks` are the host's
/// (see [`measured_bounds`]). The product calls [`fill_with`].
#[cfg(test)]
pub(crate) fn fill(
    survey: &Value,
    held: Held,
    marks: Option<(u16, u16)>,
) -> (Vec<super::plan::PlanIntent>, Vec<String>, Vec<String>) {
    fill_with(survey, held, marks, None)
}

/// The pass's fill (`fill` in tests), with "Body first" on when `body` is given: the exposure is the
/// body-first choice once the stillness check has held it; before the
/// check, or without room, the usual advice, and the words say why.
pub(crate) fn fill_with(
    survey: &Value,
    held: Held,
    marks: Option<(u16, u16)>,
    body: Option<BodyFirstFill>,
) -> (Vec<super::plan::PlanIntent>, Vec<String>, Vec<String>) {
    use super::plan::PlanIntent;
    let (mut intents, mut set, mut kept) = (Vec::new(), Vec::new(), Vec::new());
    if let Some((lo, hi)) = measured_bounds(survey, marks) {
        if held.bounds {
            kept.push("Start and End".to_string());
        } else {
            intents.push(PlanIntent::UseSubjectBounds(lo, hi));
            set.push("Start and End".to_string());
        }
    }
    if let Some(w) = survey["step"]["width"].as_f64() {
        let step = step_for(w);
        if held.step {
            kept.push("Step".to_string());
        } else {
            intents.push(PlanIntent::SetStep(step));
            set.push(format!("Step {step}"));
        }
    }
    let advice = &survey["advice"];
    let choice = match advice["suggested"].as_str() {
        // Survey N15: a ladder the survey measured to help is the highlight
        // pass's groups (its last rung is the pass's short shutter).
        Some("highlight_pass") => advice["highlight_pass"]["base_code"].as_u64().map(|b| {
            let rungs = ladder_codes(advice);
            if rungs.len() >= 2 {
                (
                    b,
                    Some(rungs[0]),
                    rungs[1..].to_vec(),
                    "the exposure with an exposure ladder",
                )
            } else {
                (
                    b,
                    advice["highlight_pass"]["short_code"].as_u64(),
                    Vec::new(),
                    "the exposure with highlight groups",
                )
            }
        }),
        Some("protect") => advice["protect"]["code"]
            .as_u64()
            .map(|c| (c, None, Vec::new(), "the exposure")),
        Some("accept") => advice["accept"]["code"]
            .as_u64()
            .map(|c| (c, None, Vec::new(), "the exposure")),
        _ => None,
    };
    let mut choice = choice.map(|(shutter, highlight, ladder, words)| {
        (shutter, highlight, ladder, 2u16, words.to_string())
    });
    let mut note = None;
    if let Some(b) = body.filter(|_| !held.exposure) {
        let mut used = false;
        match body_first_choice(advice, &b.offered, b.longest) {
            Ok(c) if !c.unchecked => {
                choice = Some((
                    c.shutter,
                    Some(c.highlight),
                    c.ladder,
                    c.every,
                    format!("the exposure for the body, {:+.1} stops", c.stops),
                ));
                used = true;
            }
            Ok(_) => note = Some("not body first: check stillness first".to_string()),
            Err(why) => note = Some(format!("not body first: {why}")),
        }
        // The usual advice is held by the stillness check too: the survey
        // places the body's top without regard to sway (a 1/4 s weevil at
        // closest focus would be advised about 3 s).
        if let (false, Some(Some(t)), Some(c)) = (used, b.longest, choice.as_mut()) {
            let secs = strehl_capture::timing::shutter_seconds(c.0);
            if let (Some(x), Some(held_code)) = (secs, longest_code(&b.offered, t))
                && x > t * 1.01
            {
                let held_s = strehl_capture::timing::shutter_seconds(held_code).unwrap_or(x);
                c.0 = held_code;
                c.4 = format!(
                    "{}, held to {} by the stillness check ({:.1} stops of light short)",
                    c.4,
                    super::style::shutter_label(held_code),
                    (x / held_s).log2()
                );
            }
        }
    }
    if let Some((shutter, highlight, ladder, every, words)) = choice {
        if held.exposure {
            kept.push("the exposure".to_string());
        } else {
            intents.push(PlanIntent::UseAdvice {
                shutter,
                highlight,
                ladder,
                every,
            });
            set.push(words);
        }
    }
    set.extend(note);
    (intents, set, kept)
}

/// A pass's fill under the planner's switches (`capture-plan.json`): with
/// every switch off exactly [`fill_with`]. C2 (`plan.step`) puts the
/// coherent width's step in; C1 (`plan.exposure`) puts the exposure rule's
/// choice (`rule`, computed by the workspace) in place of the survey's
/// advice, unless the owner holds the exposure or "Body first" is on (the
/// owner's own choice for the session), and says why when it has none.
pub(crate) fn plan_fill(
    survey: &Value,
    held: Held,
    marks: Option<(u16, u16)>,
    body: Option<BodyFirstFill>,
    switches: &super::plan_settings::PlanSettings,
    rule: Option<&Result<super::exposure_rule::Choice, String>>,
    pace: Option<super::step_plan::Pace>,
) -> (Vec<super::plan::PlanIntent>, Vec<String>, Vec<String>) {
    let body_on = body.is_some();
    let (mut intents, mut set, kept) = fill_with(survey, held, marks, body);
    let planned = if switches.coherent_step() {
        plan_step(survey, held, marks, &mut intents, &mut set)
    } else {
        None
    };
    if switches.by_capture_time() && !held.exposure {
        match rule {
            _ if body_on => set.push("not by capture time: Body first is on".into()),
            Some(Ok(choice)) => {
                super::exposure_rule::apply(choice, &mut intents, &mut set);
            }
            Some(Err(why)) => set.push(format!("not by capture time: {why}")),
            None => {}
        }
    }
    // C2's highlight groups and its line, once the exposure is final.
    if let Some((choice, bounds)) = planned {
        use super::plan::PlanIntent;
        let every_before = intents.iter().find_map(|i| match i {
            PlanIntent::UseAdvice { every, .. } | PlanIntent::UseExposure { every, .. } => {
                Some(*every)
            }
            _ => None,
        });
        // Today's plan stands unless the planned one saves at least
        // `step_plan::MIN_SAVING` (10 %) and, at a coarser step, the
        // subject's ends are seen in focus.
        let line = match super::step_plan::decide(
            &choice,
            survey,
            bounds,
            &mut intents,
            every_before,
            pace,
        ) {
            super::step_plan::Decision::Kept(kept) => kept,
            super::step_plan::Decision::Planned { spans } => {
                super::step_plan::line(&choice, spans, &intents, every_before, held.exposure, pace)
            }
        };
        match set.iter_mut().find(|w| w.starts_with("Step ")) {
            Some(w) => *w = line,
            None => set.push(line),
        }
    }
    (intents, set, kept)
}

/// Survey N15: the advice's ladder shutters, longest first (empty without
/// one).
pub(crate) fn ladder_codes(advice: &serde_json::Value) -> Vec<u64> {
    advice["ladder"]["codes"]
        .as_array()
        .map(|a| a.iter().filter_map(serde_json::Value::as_u64).collect())
        .unwrap_or_default()
}

/// The pass and what it found.
#[derive(Debug)]
pub(crate) struct Pass {
    pub stage: Stage,
    pub facts: Facts,
    pub started: Option<Instant>,
    pub finished: Option<std::time::SystemTime>,
    /// The camera's ISO and shutter before the pass, put back after.
    pub exposure_before: Option<(u64, u64)>,
    /// The camera took four RAWs a plane before the pass.
    pub four_before: bool,
    /// The camera's aperture before the pass, and the one the pass left
    /// (the owner's decision 2 of 2026-12-07).
    pub aperture_before: Option<u64>,
    pub aperture_left: Option<u64>,
    /// The apertures the pass compares after the survey (none: not
    /// compared; the reason is `facts.aperture_note`).
    pub compare: Vec<u64>,
    /// The stage that did not finish, for "Run the rest".
    pub stopped_in: Option<&'static str>,
    /// The sharp depth and the coarse-to-fine offset this pass seeds with
    /// (remembered at this lens position, else the defaults), and the offset
    /// it measured.
    pub w0: f64,
    /// Lane qf-survey: `w0` is the lens memory's (else the default, and the
    /// survey seeds from the sweep).
    pub w0_remembered: bool,
    /// Lane qf-survey: the sharp depth the survey was planned for; the
    /// aperture comparison's arms and window follow it.
    pub survey_w0: Option<f64>,
    pub offset: Option<f64>,
    pub offset_measured: Option<f64>,
    /// What the finished pass set and what it left as the owner had it.
    pub applied: Option<(Vec<String>, Vec<String>)>,
    /// The subject outline the survey was read under (its debug form): a
    /// changed outline makes the pass's facts stale (spec 5.5).
    pub outline_key: Option<String>,
    /// W1: the live frame at the lens's own position when the pass began,
    /// held against a sweep seeded from memory (the marks or the plan).
    pub here: Option<sweep::FrameTiles>,
    /// The whole travel was searched in this pass (it is searched once).
    pub searched: bool,
    /// Where the pass looked instead of its seed, and why: the readout's
    /// value and source.
    pub looked: Option<(String, String)>,
    /// Lane closeup-cal: the sweep grows its window where the subject runs
    /// off an end ([`sweep::EXTEND_ENV`], read when the pass starts; false
    /// is the behaviour before: the window moved once).
    pub extend: bool,
    /// The frames of the earlier sweeps in this place, the windows added,
    /// and when the place's first sweep began (`extend` only).
    pub swept: Vec<sweep::FrameTiles>,
    pub extended: usize,
    pub swept_since: Option<Instant>,
    /// The ends (near, far) a sweep of this pass asked past and the lens
    /// stood at (`extend` only).
    pub met: (Option<u16>, Option<u16>),
}

impl Default for Pass {
    fn default() -> Self {
        Self {
            stage: Stage::Idle,
            facts: Facts::default(),
            started: None,
            finished: None,
            exposure_before: None,
            four_before: false,
            aperture_before: None,
            aperture_left: None,
            compare: Vec::new(),
            stopped_in: None,
            outline_key: None,
            w0: DEFAULT_DEPTH,
            w0_remembered: false,
            survey_w0: None,
            offset: None,
            offset_measured: None,
            applied: None,
            here: None,
            searched: false,
            looked: None,
            extend: false,
            swept: Vec::new(),
            extended: 0,
            swept_since: None,
            met: (None, None),
        }
    }
}

impl Pass {
    pub fn running(&self) -> bool {
        !matches!(self.stage, Stage::Idle | Stage::Done | Stage::Failed(_))
    }

    /// The stage name snapshots and the column report.
    pub fn stage_name(&self) -> &'static str {
        match self.stage {
            Stage::Idle => "idle",
            Stage::Aperture { .. } => "aperture",
            Stage::Search { .. } => "search",
            Stage::Sweep { .. } => "sweep",
            Stage::Light { .. } => "light",
            Stage::Test { .. } => "test",
            Stage::Survey { .. } => "survey",
            Stage::Compare(_) => "compare",
            Stage::Return { .. } => "return",
            Stage::Done => "done",
            Stage::Failed(_) => "failed",
        }
    }

    /// The test pair is being taken: its outline must not become the
    /// subject (it is one position).
    pub fn testing(&self) -> bool {
        matches!(self.stage, Stage::Test { .. })
    }

    /// Stops at once; what was measured stays.
    pub fn stop(&mut self, why: &str) {
        // An aperture comparison's sweeps are never kept.
        if let Stage::Compare(c) = &self.stage {
            for (_, run) in &c.runs {
                remove_run(run);
            }
        }
        if self.running() {
            self.stopped_in = Some(self.stage_name());
            self.stage = Stage::Failed(why.into());
        }
    }

    /// One line of what the pass is doing (the column's running state).
    pub fn doing(&self, now: Instant, light_on: Option<Duration>) -> String {
        match &self.stage {
            Stage::Aperture { f_number, .. } => format!(
                "Setting {}, this lens's aperture until the calibration measures another",
                super::aperture::f_label(*f_number)
            ),
            Stage::Compare(c) => match &c.step {
                CompareStep::Aperture { .. } | CompareStep::Capturing => c
                    .arms
                    .get(c.next)
                    .map(|a| {
                        format!(
                            "Comparing apertures: {} single RAWs at {}",
                            a.positions.len(),
                            super::aperture::f_label(a.f_number)
                        )
                    })
                    .unwrap_or_default(),
                CompareStep::Checking { job, .. } => format!(
                    "Comparing apertures: reading the sweeps on this PC, {:.0} s",
                    job.elapsed().as_secs_f64()
                ),
                CompareStep::Leaving { f_number, .. } => format!(
                    "Setting {} for the capture",
                    super::aperture::f_label(*f_number)
                ),
            },
            Stage::Search { sweep } => {
                let (done, all) = sweep.progress();
                format!(
                    "Searching the lens's whole travel for the subject: {done} of {all} positions, {:.0} s",
                    now.duration_since(sweep.started).as_secs_f64()
                )
            }
            Stage::Sweep { sweep, .. } => {
                let (done, all) = sweep.progress();
                format!(
                    "Sweeping the lens: {done} of {all} positions, {:.0} s",
                    now.duration_since(sweep.started).as_secs_f64()
                )
            }
            Stage::Light { .. } => match light_on {
                Some(on) => format!(
                    "Waiting for the light to settle: {:.0} s of {}",
                    on.as_secs_f64(),
                    LIGHT_SETTLED.as_secs()
                ),
                None => "Switching the light on".into(),
            },
            Stage::Test { .. } => "Test pair at the busiest position: two single RAWs".into(),
            // Lane qf-survey: the RAWs taken and the time left once the host
            // takes them; before, the planned size and time.
            Stage::Survey { positions, .. } => {
                let head = match (self.facts.survey_progress, &self.facts.survey_plan) {
                    (Some((done, total, left)), _) => survey_progress_line(done, total, left),
                    (
                        None,
                        Some(SurveyPlanned {
                            seconds: Some(t), ..
                        }),
                    ) => format!(
                        "Survey: {positions} single RAWs, {}, then read on this PC",
                        about(*t)
                    ),
                    _ => format!("Survey: {positions} single RAWs, then read on this PC"),
                };
                match &self.facts.survey_left_out {
                    Some(why) => format!("{head}; {why}"),
                    None => head,
                }
            }
            Stage::Return { .. } => "Putting the lens and the camera back".into(),
            Stage::Done => "Calibrated".into(),
            Stage::Failed(why) => why.clone(),
            Stage::Idle => String::new(),
        }
    }

    /// For snapshots (`capture.tools.calibration.pass`).
    pub fn public(&self) -> Value {
        let mut v = self.public_before();
        // Lane closeup-cal: only when the sweep met a lens end (a snapshot
        // without one reads as before).
        let (low, high) = self.facts.lens_cut;
        if low.is_some() || high.is_some() {
            v["lens_cut"] = json!({"low": low, "high": high});
        }
        // Lane qf-survey: only once measured or planned (a snapshot without
        // them reads as before).
        if let Some((w, n)) = self.facts.sweep_curve {
            v["sweep_curve_width"] = json!({"width": w, "tiles": n});
        }
        if let Some(p) = &self.facts.survey_plan {
            v["survey_plan"] = p.public();
        }
        if let Some((d, t, l)) = self.facts.survey_progress {
            v["survey_progress"] = json!({"done": d, "total": t, "left_s": l});
        }
        v
    }

    fn public_before(&self) -> Value {
        let p = self.facts.peaks.as_ref();
        json!({
            "stage": self.stage_name(),
            "seconds": self.started.map(|t| t.elapsed().as_secs_f64()),
            "error": match &self.stage { Stage::Failed(w) => Some(w.clone()), _ => None },
            "stopped_in": self.stopped_in,
            "sweep": p.map(|p| json!({
                "range": p.range, "busiest": p.busiest, "kept_tiles": p.kept,
                "kept_by_position": p.histogram(),
                "window": p.window, "offset": p.offset,
                "seconds": self.facts.sweep_seconds, "positions": self.facts.sweep_positions,
            })),
            "busiest": self.facts.busiest,
            "looked": self.looked.as_ref().map(|(v, s)| json!({"where": v, "why": s})),
            "searched": self.searched,
            "seeded": {"sharp_depth": self.w0, "offset": self.offset},
            "offset_measured": self.offset_measured,
            "test_top": self.facts.test_top,
            "shutters": self.facts.shutters,
            "light_on_seconds": self.facts.light_on_seconds,
            "survey_depth": self.facts.survey.as_ref().map(|v| v["depth"].clone()),
            "f_number": self.facts.f_number,
            "aperture": {
                "before": self.aperture_before,
                "left": self.aperture_left,
                "note": self.facts.aperture_note,
                "check": self.facts.aperture_check,
                "plan": self.facts.compare_plan,
            },
        })
    }
}

impl Pass {
    /// Stages passed of five, for the column's progress line.
    pub fn passed(&self) -> usize {
        match self.stage {
            Stage::Idle | Stage::Aperture { .. } | Stage::Search { .. } | Stage::Sweep { .. } => 0,
            Stage::Light { .. } => 1,
            Stage::Test { .. } => 2,
            Stage::Survey { .. } | Stage::Compare(_) => 3,
            Stage::Return { .. } => 4,
            Stage::Done => 5,
            Stage::Failed(_) => 0,
        }
    }

    /// The readout (spec 6.4): what, its value, where it came from. Rows
    /// appear as their facts are measured; nothing reflows.
    pub fn rows(&self) -> Vec<[String; 3]> {
        let mut rows = Vec::new();
        let units = |v: f64| super::style::focus_units(v.round().clamp(0.0, 65535.0) as u16);
        let survey = self.facts.survey.as_ref();
        if let Some((value, source)) = &self.looked {
            rows.push(["Looked".into(), value.clone(), source.clone()]);
        }
        let depth = survey.map(|v| &v["depth"]);
        let surveyed = depth.and_then(|d| {
            Some((
                d["in_focus_first"].as_f64()?,
                d["in_focus_last"].as_f64()?,
                d["per_position"].as_array().map_or(0, Vec::len),
                d["reaches_first"].as_bool().unwrap_or(false)
                    || d["reaches_last"].as_bool().unwrap_or(false),
            ))
        });
        if let Some((a, b, n, reaches)) = surveyed {
            rows.push([
                "In focus".into(),
                format!(
                    "{} \u{2013} {}{}",
                    units(a),
                    units(b),
                    match (reaches, self.facts.lens_cut) {
                        (false, _) => "",
                        (true, (None, None)) => ", and past an end",
                        // Lane closeup-cal: the end is the lens's, met in
                        // this pass or as the host recorded it.
                        (true, cut) => lens_end_words(cut),
                    }
                ),
                format!("survey, {n} frames"),
            ]);
        } else if let Some(p) = &self.facts.peaks
            && let Some((a, b)) = p.range
        {
            // Lane closeup-cal: a side the lens cannot focus past is named.
            let (a, b, cut) = match self.facts.lens_cut {
                (None, None) => (a, b, ""),
                (low, high) => (
                    low.map_or(a, |e| f64::from(e.at)),
                    high.map_or(b, |e| f64::from(e.at)),
                    lens_end_words((low, high)),
                ),
            };
            rows.push([
                "In focus".into(),
                format!("{} \u{2013} {}{cut}", units(a), units(b)),
                format!(
                    "live sweep, {} positions in {:.0} s",
                    self.facts.sweep_positions,
                    self.facts.sweep_seconds.unwrap_or(0.0)
                ),
            ]);
        }
        let Some(v) = survey else {
            return rows;
        };
        if let Some((set, kept)) = &self.applied {
            let join = |v: &[String]| match v.len() {
                0 => String::new(),
                1 => v[0].clone(),
                n => format!("{} and {}", v[..n - 1].join(", "), v[n - 1]),
            };
            rows.push([
                "Plan".into(),
                if set.is_empty() {
                    "nothing set".into()
                } else {
                    format!("set {}", join(set))
                },
                if kept.is_empty() {
                    "from this calibration".into()
                } else {
                    format!("{} kept as you set them", join(kept))
                },
            ]);
        }
        if let Some(row) = self.aperture_row() {
            rows.push(row);
        }
        if let Some(line) = proof_line(&self.facts.proofs) {
            rows.push([
                "Proof".into(),
                line,
                format!(
                    "{} at the busiest position, as the plan stands",
                    match self.facts.proofs.len() {
                        1 => "one plane".to_owned(),
                        n => format!("{n} planes"),
                    }
                ),
            ]);
        }
        if let Some(share) = v["subject"]["area_share"].as_f64() {
            rows.push([
                "Outline".into(),
                format!("{:.0} % of the frame", 100.0 * share),
                "from the survey".into(),
            ]);
        }
        let step = &v["step"];
        if let Some(w) = step["width"].as_f64() {
            let spread = match (step["width_p10"].as_f64(), step["width_p90"].as_f64()) {
                (Some(a), Some(b)) => format!("{a:.0} to {b:.0} across the subject \u{b7} "),
                _ => String::new(),
            };
            // Lane qf-apcompare: a depth restated for another aperture says
            // so, and what was measured (the summary says the same).
            let aperture = &v["aperture"];
            let spread = match (
                aperture["from"].as_u64(),
                aperture["to"].as_u64(),
                aperture["measured"]["step"]["width"].as_f64(),
            ) {
                (Some(from), Some(to), Some(measured)) if from != to => format!(
                    "at {}, from {measured:.0} measured at {} \u{b7} {spread}",
                    super::aperture::f_label(to),
                    super::aperture::f_label(from)
                ),
                _ => spread,
            };
            rows.push([
                "Sharp depth".into(),
                format!(
                    "{w:.0} units{}",
                    match step["held"]["read"].as_f64() {
                        // Review of lane qf-survey, rig day 12: a width held.
                        Some(read) if read > w => format!(
                            ", held: the survey read {read:.0} from too few frames; not remembered"
                        ),
                        Some(_) => ", from too few frames; not remembered".to_owned(),
                        None if step["width_low"].as_bool() == Some(true) => {
                            ", low: the cluster was short".to_owned()
                        }
                        None => String::new(),
                    }
                ),
                format!(
                    "{spread}{} RAWs {:.0} apart",
                    step["positions"].as_u64().unwrap_or(0),
                    step["spacing"].as_f64().unwrap_or(0.0)
                ),
            ]);
        }
        // C2 and C3: additive rows (absent unless measured).
        if let Some(row) = coherent_row(v, measured_bounds(v, None), None) {
            rows.push(row);
        }
        if let Some(row) = self.facts.stillness.as_ref().and_then(stillness_row) {
            rows.push(row);
        }
        // C1 second rework, point 1: what the survey left out to fit.
        if let Some(why) = &self.facts.survey_left_out {
            rows.push([
                "Survey".into(),
                why.clone(),
                "planned to finish inside its limit".into(),
            ]);
        }
        // C1, behind its switch: the exposure rule's choice, or why none.
        match &self.facts.exposure_rule {
            Some(Ok(choice)) => rows.extend(choice.rows()),
            Some(Err(why)) => rows.push([
                "By capture time".into(),
                "not used".into(),
                format!("{why}: the exposure as today"),
            ]),
            None => {}
        }
        let top = v["body"]["top"].as_f64().filter(|t| *t > 0.0);
        let long = v["shutters"]["long_effective_s"].as_f64();
        if let (Some(top), Some(long)) = (top, long) {
            let full = long / top;
            let median = v["body"]["g"]["p50"].as_f64();
            rows.push([
                "Body".into(),
                format!(
                    "full scale at {}{}",
                    seconds_label(full),
                    median
                        .map(|m| format!("; median {:.1} %", 100.0 * m))
                        .unwrap_or_default()
                ),
                format!(
                    "{} positions{}",
                    v["positions"]["pairs"].as_u64().unwrap_or(0),
                    self.facts
                        .light_on_seconds
                        .map(|s| format!(", light on {:.0} min", s / 60.0))
                        .unwrap_or_default()
                ),
            ]);
        }
        if let (Some(census), Some(top)) = (v["census"]["top"].as_f64(), top) {
            let stops = (census / top).log2();
            rows.push([
                "Highlights".into(),
                if stops > 0.0 {
                    format!("up to {stops:.1} stops over the body's top")
                } else {
                    "none over the body's top".into()
                },
                format!(
                    "{} positions, short frames",
                    v["positions"]["pairs"].as_u64().unwrap_or(0)
                ),
            ]);
        }
        rows
    }

    /// The readout's aperture row: the check's verdict and what it read, or
    /// why apertures were not compared.
    pub fn aperture_row(&self) -> Option<[String; 3]> {
        let f = |v: u64| super::aperture::f_label(v);
        if let Some(c) = &self.facts.aperture_check {
            let reference = c["reference"].as_u64().unwrap_or(0);
            let arms: Vec<&Value> = c["arms"]
                .as_array()
                .map(|a| {
                    a.iter()
                        .filter(|a| a["f_number"].as_u64() != Some(reference))
                        .collect()
                })
                .unwrap_or_default();
            let names: Vec<String> = arms
                .iter()
                .filter_map(|a| a["f_number"].as_u64().map(f))
                .collect();
            let each = arms.first().and_then(|a| a["frames"].as_u64()).unwrap_or(0);
            let ours = c["arms"]
                .as_array()
                .and_then(|a| a.iter().find(|a| a["f_number"].as_u64() == Some(reference)))
                .and_then(|a| a["frames"].as_u64())
                .unwrap_or(0);
            let tiles = c["compared"]
                .as_array()
                .and_then(|a| a.iter().filter_map(|c| c["tiles"].as_u64()).max())
                .unwrap_or(0);
            return Some([
                "Aperture".into(),
                c["reason"].as_str().unwrap_or("not read").to_owned(),
                format!(
                    "{each} RAWs each at {} against the survey's {ours} at {}; {tiles} tiles, {:.0} s",
                    names.join(" and "),
                    f(reference),
                    c["compare_seconds"]
                        .as_f64()
                        .or_else(|| c["seconds"].as_f64())
                        .unwrap_or(0.0)
                ),
            ]);
        }
        let note = self.facts.aperture_note.as_ref()?;
        Some([
            "Aperture".into(),
            self.facts.f_number.map_or_else(|| "not known".into(), f),
            note.clone(),
        ])
    }

    /// The column's view.
    pub fn view(
        &self,
        now: Instant,
        light_on: Option<Duration>,
        available: bool,
    ) -> super::plan::PassView {
        super::plan::PassView {
            stage: self.stage_name(),
            doing: self.doing(now, light_on),
            passed: self.passed(),
            finished: self.finished,
            rows: self.rows(),
            available,
            proof: proof_line(&self.facts.proofs),
            proving: false,
            lens_cut: self.facts.lens_cut,
            ..Default::default()
        }
    }
}

/// "1.6 s" or "1/40 s".
fn seconds_label(s: f64) -> String {
    if s >= 0.3 {
        format!("{s:.1} s")
    } else {
        format!("1/{:.0} s", 1.0 / s)
    }
}

/// The sweep's seed (spec 4.1): the lens position if the owner moved it
/// since the camera connected; else the middle of the marks the host still
/// holds; else the lens position.
pub(crate) fn seed(position: u16, moved: bool, marks: Option<(u16, u16)>) -> u16 {
    match (moved, marks) {
        (false, Some((a, b))) => ((u32::from(a) + u32::from(b)) / 2) as u16,
        _ => position,
    }
}

pub(crate) fn start_sweep(seed: u16, reach: (u16, u16), now: Instant) -> Stage {
    Stage::Sweep {
        sweep: Box::new(Sweep::new(sweep::window(seed, reach), now)),
        moved: false,
    }
}

/// The whole-travel search (W1, W13).
pub(crate) fn start_search(reach: (u16, u16), now: Instant) -> Stage {
    Stage::Search {
        sweep: Box::new(Sweep::new(sweep::travel_positions(reach), now)),
    }
}

/// The seconds a shutter code exposes for.
fn seconds(code: u64) -> Option<f64> {
    strehl_capture::timing::shutter_seconds(code)
}

/// The offered code nearest `want` seconds (in stops), at most `max`.
pub(crate) fn nearest(options: &[u64], want: f64, max: f64) -> Option<u64> {
    options
        .iter()
        .filter_map(|&c| Some((c, seconds(c)?)))
        .filter(|(_, t)| *t <= max * 1.02)
        .min_by(|a, b| {
            (a.1 / want)
                .ln()
                .abs()
                .total_cmp(&(b.1 / want).ln().abs())
                .then(a.1.total_cmp(&b.1))
        })
        .map(|(c, _)| c)
}

/// The test pair's shutters: the camera's, at most 1.3 s, and five stops
/// under it.
#[cfg(test)]
pub(crate) fn test_shutters(options: &[u64], current: u64) -> Option<(u64, u64)> {
    test_shutters_within(options, current, LONG_MAX_S)
}

/// [`test_shutters`] with the long shutter at most `max` seconds (C1 spec
/// 5: the stand's longest measured shutter with the rule on, else
/// [`LONG_MAX_S`]).
pub(crate) fn test_shutters_within(options: &[u64], current: u64, max: f64) -> Option<(u64, u64)> {
    let t = seconds(current)?.min(max);
    let long = nearest(options, t, max)?;
    let short = nearest(options, seconds(long)? / 2f64.powf(SHORT_STOPS), max)?;
    Some((long, short))
}

/// The survey's shutters from the test pair's body top at its long shutter
/// (spec 4.2): the long puts the top nearest [`BODY_TARGET`], at most
/// 1.3 s; the short is five stops under it. A top that is not measured, or
/// at the pin, keeps the test's long shutter (`None`: keep the test's pair).
#[cfg(test)]
pub(crate) fn survey_shutters(
    options: &[u64],
    test_long: u64,
    top: Option<f64>,
) -> Option<(u64, u64)> {
    survey_shutters_within(options, test_long, top, LONG_MAX_S)
}

/// [`survey_shutters`] with the long shutter at most `max` seconds.
pub(crate) fn survey_shutters_within(
    options: &[u64],
    test_long: u64,
    top: Option<f64>,
    max: f64,
) -> Option<(u64, u64)> {
    let t = seconds(test_long)?;
    let top = top.filter(|v| v.is_finite() && *v > 0.0 && *v < 0.98)?;
    let long = nearest(options, t * BODY_TARGET / top, max)?;
    let short = nearest(options, seconds(long)? / 2f64.powf(SHORT_STOPS), max)?;
    Some((long, short))
}

/// A survey's frames as planned, and what was left out to fit its limit.
#[derive(Clone, Debug, PartialEq)]
pub(crate) struct SurveyPlan {
    pub positions: Vec<u16>,
    pub codes: Vec<u64>,
    pub shutters: (u64, u64),
    pub seconds: Option<f64>,
    pub left_out: Option<String>,
}

/// Seconds a run of single RAWs at `codes` takes by the host's own timing.
pub(crate) fn single_run_seconds(codes: &[u64], settle_ms: u32) -> Option<f64> {
    let frames: Option<f64> = codes
        .iter()
        .map(|&c| strehl_capture::timing::initial_plane(c, settle_ms, 1).map(|d| d.as_secs_f64()))
        .sum();
    Some(frames? + strehl_capture::timing::initial_setup(settle_ms).as_secs_f64())
}

/// The share of a run's time limit its plan may fill (the host's timing
/// is good to about 0.2 s a frame; the rest is margin).
pub(crate) const RUN_BUDGET: f64 = 0.9;

/// C1 second rework, point 1: the survey planned to fit its time limit
/// (`limit_s`, of which it fills at most [`RUN_BUDGET`]). The longest long
/// shutter goes first: from the shutters asked for down through the
/// offered ones, each with its short frame five stops under, until the
/// grid fits; what was left out is said. With nothing to leave out (the
/// shutters asked for fit), the grid is [`survey_grid`]'s.
/// (Lane qf-survey: the pass uses [`fit_survey`]; this stays for its tests.)
#[cfg(test)]
#[allow(clippy::too_many_arguments)]
pub(crate) fn plan_survey(
    range: (f64, f64),
    busiest: f64,
    w0: f64,
    shutters: (u64, u64),
    reach: (u16, u16),
    options: &[u64],
    settle_ms: u32,
    limit_s: f64,
) -> SurveyPlan {
    plan_survey_with(
        range,
        busiest,
        (w0, Cluster::before(w0)),
        shutters,
        reach,
        options,
        settle_ms,
        limit_s,
    )
}

/// [`plan_survey`] on a grid `grid.0` apart with the cluster `grid.1`
/// (lane qf-survey; with `(w0, Cluster::before(w0))` exactly
/// [`plan_survey`]).
#[allow(clippy::too_many_arguments)]
pub(crate) fn plan_survey_with(
    range: (f64, f64),
    busiest: f64,
    grid: (f64, Cluster),
    shutters: (u64, u64),
    reach: (u16, u16),
    options: &[u64],
    settle_ms: u32,
    limit_s: f64,
) -> SurveyPlan {
    let budget = RUN_BUDGET * limit_s;
    let plan_at = |pair: (u64, u64)| {
        let (positions, codes) = survey_grid_with(range, busiest, grid.0, grid.1, pair, reach);
        let seconds = single_run_seconds(&codes, settle_ms);
        SurveyPlan {
            positions,
            codes,
            shutters: pair,
            seconds,
            left_out: None,
        }
    };
    let first = plan_at(shutters);
    if first.seconds.is_none_or(|t| t <= budget) {
        return first;
    }
    let asked = seconds(shutters.0).unwrap_or(f64::INFINITY);
    let mut longs: Vec<(u64, f64)> = options
        .iter()
        .filter_map(|&c| Some((c, seconds(c)?)))
        .filter(|(_, t)| *t < asked * 0.99)
        .collect();
    longs.sort_by(|a, b| b.1.total_cmp(&a.1));
    let mut last = None;
    for (long, t) in longs {
        let Some(short) = nearest(options, t / 2f64.powf(SHORT_STOPS), t) else {
            continue;
        };
        let plan = plan_at((long, short));
        let fits = plan.seconds.is_some_and(|s| s <= budget);
        last = Some(plan);
        if fits {
            break;
        }
    }
    let mut plan = last.unwrap_or(first.clone());
    plan.left_out = Some(format!(
        "the survey's long frames held to {:.1} s: at {:.1} s its {} frames would take {:.0} s, past {:.0} % of its {:.0} s limit",
        seconds(plan.shutters.0).unwrap_or(0.0),
        asked,
        first.codes.len(),
        first.seconds.unwrap_or(0.0),
        100.0 * RUN_BUDGET,
        limit_s
    ));
    plan
}

/// The longest shutter at which `frames` single RAWs fit [`RUN_BUDGET`] of
/// `limit_s` by the host's timing (each frame `T + 0.55 s + 1 s`, plus the
/// settle past 0.55 s and the run's setup).
pub(crate) fn longest_fitting_s(frames: usize, settle_ms: u32, limit_s: f64) -> f64 {
    let settle = (f64::from(settle_ms) / 1000.0 - 0.55).max(0.0);
    let setup = f64::from(settle_ms) / 1000.0 + 1.0;
    let per = (RUN_BUDGET * limit_s - setup) / frames.max(1) as f64;
    (per - 0.55 - 1.0 - settle).max(0.0)
}

/// The survey grid (spec 4.2): from `first - 3 w0` to `last + 2 w0`, `w0`
/// apart, long at every position, short at every second and at the ends;
/// the dense cluster of [`CLUSTER`] positions `w0 / 5` apart (at least 4)
/// centred on `busiest`, long. In increasing focus, a position's long before
/// its short; inside `reach`. (Lane qf-survey: the pass uses
/// [`survey_grid_with`]; this stays for its tests.)
#[cfg(test)]
pub(crate) fn survey_grid(
    range: (f64, f64),
    busiest: f64,
    w0: f64,
    shutters: (u64, u64),
    reach: (u16, u16),
) -> (Vec<u16>, Vec<u64>) {
    survey_grid_with(range, busiest, w0, Cluster::before(w0), shutters, reach)
}

/// [`survey_grid`] with the grid's margins and spacing `spacing` and the
/// cluster `cluster` (lane qf-survey; `survey_grid` is this with `w0` and
/// [`Cluster::before`]).
pub(crate) fn survey_grid_with(
    range: (f64, f64),
    busiest: f64,
    spacing: f64,
    cluster: Cluster,
    shutters: (u64, u64),
    reach: (u16, u16),
) -> (Vec<u16>, Vec<u64>) {
    let w0 = spacing;
    let (near, far) = (f64::from(reach.0), f64::from(reach.1.max(reach.0)));
    let clamp = |p: f64| p.round().clamp(near, far).clamp(0.0, 65535.0) as u16;
    let (lo, hi) = (range.0 - 3.0 * w0, range.1 + 2.0 * w0);
    let n = (((hi - lo) / w0).ceil() as usize).max(1) + 1;
    let mut taken: Vec<(u16, u8, u64)> = Vec::new();
    for i in 0..n {
        let p = clamp(lo + w0 * i as f64);
        taken.push((p, 0, shutters.0));
        if i % 2 == 0 || i + 1 == n {
            taken.push((p, 1, shutters.1));
        }
    }
    let spacing = cluster.spacing;
    let start = busiest - spacing * (cluster.count as f64 - 1.0) / 2.0;
    for i in 0..cluster.count {
        taken.push((clamp(start + spacing * i as f64), 0, shutters.0));
    }
    taken.sort_by_key(|t| (t.0, t.1));
    taken.dedup();
    taken.into_iter().map(|(p, _, s)| (p, s)).unzip()
}

/// Lane qf-survey (the quality hunt's Q7): a survey's frames are planned to
/// fit this, twice [`super::tools::SURVEY_TIMEOUT`]: the limit a
/// two-shutter survey's capture had before this lane (night 11's 300
/// frames took 816 s against it). They fill at most [`RUN_BUDGET`] of it
/// by the host's timing.
pub(crate) const SURVEY_LIMIT_S: f64 = 720.0;
/// The survey's deadline: the host's own time for its planned RAWs this
/// many times over, plus the light's warm-up and [`SURVEY_TAIL_S`].
pub(crate) const SURVEY_SLACK: f64 = 1.5;
/// For the host's run to end after its last RAW (that RAW's transfer to
/// this PC and the run's close).
pub(crate) const SURVEY_TAIL_S: f64 = 60.0;
/// The stall timer: the survey gives up when no new RAW has been taken and
/// the lens has not moved for the larger of this and
/// [`STALL_INTERVALS`] of its median interval between RAWs.
pub(crate) const STALL_MIN_S: f64 = 60.0;
pub(crate) const STALL_INTERVALS: f64 = 5.0;
/// The sweep's curve width `W` against the RAW sharp depth `w`:
/// `W^2 = SWEEP_FLOOR^2 + (SWEEP_SCALE w)^2`, through the two points known:
/// the dragonfly's real sweep, 570 units at 190 apart for a sharp depth of
/// 45 (grounding R2.4, MEASURED on the rig), and the close-up's, 882 units
/// at 187.5 apart for 126 (night 11's survey RAWs reduced to a live view,
/// `the_sweep_curve_width_simulated_from_raws`; the same simulation gives
/// the dragonfly's dense sweep 431 against the rig's 400).
pub(crate) const SWEEP_FLOOR: f64 = 508.6;
pub(crate) const SWEEP_SCALE: f64 = 5.719;
/// A seed from the sweep is held under this.
pub(crate) const SWEEP_SEED_MAX: f64 = 400.0;
/// A seed from the sweep is good to this factor either way (ARGUED from two
/// points): the cluster is spaced for the lowest width and spans the
/// highest.
pub(crate) const SEED_BAND: f64 = 1.5;
/// Review of lane qf-survey after the architect's decision 2: a dense
/// cluster planned for a known width (the lens memory's, or the default)
/// holds this many long frames, [`CLUSTER_KNOWN_PER_WIDTH`] a width apart:
/// it spans 10 widths. Simulated on rig night 11's survey RAWs (each planned
/// cluster emulated by the nearest long frames): within 2.5 % of every long
/// position's 125.8 at three placements, within 4.2 % with the remembered
/// width 0.7 to 1.5 times the truth; repeated passes settle at 123.2
/// (-2.1 %). The spec's 25 frames `w0 / 5` apart (4.8 widths) read 1 to 7 %
/// low and settled near 113.
pub(crate) const CLUSTER_KNOWN: usize = 41;
pub(crate) const CLUSTER_KNOWN_PER_WIDTH: f64 = 4.0;
/// The same for a width seeded from the sweep: this many long frames,
/// [`CLUSTER_SEEDED_PER_WIDTH`] a width at the band's top (`SEED_BAND w0`),
/// so it spans 12 `w0`. Night 11: -4.2 to +4.7 % for a seed 0.6 to 2 times
/// the truth, -2.2 % at the truth, -5.5 % at 0.5; under 0.45 it falls back.
pub(crate) const CLUSTER_SEEDED: usize = 55;
pub(crate) const CLUSTER_SEEDED_PER_WIDTH: f64 = 3.0;
/// The grid's spacing, in `w0`, tried in turn when the survey does not fit
/// its limit.
pub(crate) const THIN: [f64; 7] = [1.25, 1.5, 2.0, 2.5, 3.0, 4.0, 6.0];

/// The survey's dense cluster: how many long frames, how far apart.
#[derive(Clone, Copy, Debug, PartialEq)]
pub(crate) struct Cluster {
    pub count: usize,
    pub spacing: f64,
}

impl Cluster {
    /// Spec 4.2 before the review: [`CLUSTER`] positions `w0 / 5` apart (at
    /// least 4), as rig night 11's and day 10's surveys were planned. Kept
    /// for the controls that replay them.
    #[cfg(test)]
    pub fn before(w0: f64) -> Self {
        Self {
            count: CLUSTER,
            spacing: cluster_spacing(w0),
        }
    }
    /// A width known (the lens memory's) or the default:
    /// [`CLUSTER_KNOWN`] positions `w0 / 4` apart (at least 4), 10 widths.
    pub fn spec(w0: f64) -> Self {
        Self {
            count: CLUSTER_KNOWN,
            spacing: (w0 / CLUSTER_KNOWN_PER_WIDTH).max(4.0),
        }
    }
    /// For a width known only within `band` either way of `w0` (the
    /// sweep's seed): [`CLUSTER_SEEDED`] positions spaced for
    /// [`CLUSTER_SEEDED_PER_WIDTH`] a width at the band's top
    /// (`w0 / 4.5` at a band of 1.5), spanning `12 w0`. At a band of 1, the
    /// spec's.
    pub fn banded(w0: f64, band: f64) -> Self {
        if band <= 1.0 {
            return Self::spec(w0);
        }
        Self {
            count: CLUSTER_SEEDED,
            spacing: (w0 / (CLUSTER_SEEDED_PER_WIDTH * band)).max(4.0),
        }
    }
}

/// The sharp depth the sweep's curve width implies
/// ([`SWEEP_FLOOR`], [`SWEEP_SCALE`]); `None` at or under
/// [`DEFAULT_DEPTH`] (the default stands, as before this lane).
pub(crate) fn sweep_seed(curve: f64) -> Option<f64> {
    let w = (curve * curve - SWEEP_FLOOR * SWEEP_FLOOR).max(0.0).sqrt() / SWEEP_SCALE;
    (w.is_finite() && w > DEFAULT_DEPTH).then_some(w.min(SWEEP_SEED_MAX))
}

/// The survey's sharp depth, its cluster and where the depth came from:
/// the lens memory's (the spec's cluster); else the sweep's
/// ([`sweep_seed`], the cluster banded by [`SEED_BAND`]); else
/// [`DEFAULT_DEPTH`] as before.
pub(crate) fn survey_seed(
    remembered: Option<f64>,
    curve: Option<f64>,
) -> (f64, Cluster, &'static str) {
    match (remembered, curve.and_then(sweep_seed)) {
        (Some(w), _) => (w, Cluster::spec(w), "lens memory"),
        (None, Some(w)) => (w, Cluster::banded(w, SEED_BAND), "sweep"),
        (None, None) => (DEFAULT_DEPTH, Cluster::spec(DEFAULT_DEPTH), "default"),
    }
}

/// Lane qf-survey (c): the survey fitted to `limit_s` whatever the exposure
/// rule's switch. With `shorten` (the rule on) the long shutter is held
/// shorter first, as [`plan_survey`] does. Then, while it still does not
/// fit, the grid is spaced wider ([`THIN`]), the cluster kept; what was
/// changed is said. The second value is the grid's spacing.
#[allow(clippy::too_many_arguments)]
pub(crate) fn fit_survey(
    range: (f64, f64),
    busiest: f64,
    (w0, cluster): (f64, Cluster),
    shutters: (u64, u64),
    reach: (u16, u16),
    options: &[u64],
    settle_ms: u32,
    (limit_s, shorten): (f64, bool),
) -> (SurveyPlan, f64) {
    let budget = RUN_BUDGET * limit_s;
    let at = |spacing: f64, pair: (u64, u64)| {
        let (positions, codes) = survey_grid_with(range, busiest, spacing, cluster, pair, reach);
        let seconds = single_run_seconds(&codes, settle_ms);
        SurveyPlan {
            positions,
            codes,
            shutters: pair,
            seconds,
            left_out: None,
        }
    };
    let fits = |p: &SurveyPlan| p.seconds.is_none_or(|t| t <= budget);
    let plan = if shorten {
        plan_survey_with(
            range,
            busiest,
            (w0, cluster),
            shutters,
            reach,
            options,
            settle_ms,
            limit_s,
        )
    } else {
        at(w0, shutters)
    };
    if fits(&plan) {
        return (plan, w0);
    }
    let (n, t) = (plan.codes.len(), plan.seconds.unwrap_or(0.0));
    let mut last = (plan.clone(), w0);
    for k in THIN {
        let mut p = at(k * w0, plan.shutters);
        p.left_out = plan.left_out.clone();
        let done = fits(&p);
        last = (p, k * w0);
        if done {
            break;
        }
    }
    let (mut p, spacing) = last;
    let thinned = format!(
        "the survey's grid spaced {spacing:.0} units, {:.2} sharp depths, to finish inside its limit: at {w0:.0} units its {n} RAWs would take {t:.0} s, past {:.0} % of its {limit_s:.0} s limit",
        spacing / w0,
        100.0 * RUN_BUDGET
    );
    p.left_out = Some(match p.left_out.take() {
        Some(held) => format!("{held}; {thinned}"),
        None => thinned,
    });
    (p, spacing)
}

/// The survey capture's deadline after its Start, in seconds: the host's
/// time for its RAWs times [`SURVEY_SLACK`], plus the light's warm-up and
/// [`SURVEY_TAIL_S`]. Without the host's time, the limit before this lane
/// (twice [`super::tools::SURVEY_TIMEOUT`]).
pub(crate) fn survey_deadline_s(seconds: Option<f64>, warmup_s: f64) -> f64 {
    warmup_s + seconds.map_or(SURVEY_LIMIT_S, |t| SURVEY_SLACK * t + SURVEY_TAIL_S)
}

/// Lane qf-survey (d): the survey's price before a pass starts, said beside
/// Calibrate: the plan's range with its middle for the busiest position, the
/// lens memory's sharp depth there (else 45, and the sweep may set a wider
/// one, so fewer RAWs), the test pair's shutters, fitted as the pass fits it.
#[allow(clippy::too_many_arguments)]
pub(crate) fn survey_price(
    range: (f64, f64),
    remembered: Option<f64>,
    shutters: (u64, u64),
    reach: (u16, u16),
    options: &[u64],
    settle_ms: u32,
    shorten: bool,
) -> Option<String> {
    let (lo, hi) = (range.0.min(range.1), range.0.max(range.1));
    if hi <= lo {
        return None;
    }
    let (w0, cluster, _) = survey_seed(remembered, None);
    let (plan, _) = fit_survey(
        (lo, hi),
        0.5 * (lo + hi),
        (w0, cluster),
        shutters,
        reach,
        options,
        settle_ms,
        (SURVEY_LIMIT_S, shorten),
    );
    let t = plan.seconds?;
    Some(match remembered {
        Some(w) => format!(
            "Survey at the plan's range: about {} single RAWs, {} (sharp depth {w:.0} units, remembered here).",
            plan.codes.len(),
            about(t)
        ),
        None => format!(
            "Survey at the plan's range: up to {} single RAWs, {} (no sharp depth remembered here: the sweep may set a wider one, and fewer RAWs).",
            plan.codes.len(),
            about(t)
        ),
    })
}

/// "about 7 min" (a minute or more), else "about 40 s".
pub(crate) fn about(seconds: f64) -> String {
    if seconds >= 90.0 {
        format!("about {:.0} min", seconds / 60.0)
    } else {
        format!("about {:.0} s", seconds.max(1.0))
    }
}

/// The running survey's line: "Survey: 142 of 300 RAWs, about 7 min left".
pub(crate) fn survey_progress_line(done: u64, total: u64, left_s: Option<f64>) -> String {
    match left_s {
        _ if done >= total => format!("Survey: {total} RAWs taken, read on this PC"),
        Some(s) => format!("Survey: {done} of {total} RAWs, {} left", about(s)),
        None => format!("Survey: {done} of {total} RAWs"),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Sony codes: numerator << 16 | denominator.
    fn code(n: u64, d: u64) -> u64 {
        (n << 16) | d
    }

    #[test]
    fn c2_step_is_used_only_behind_its_switch_and_not_when_held() {
        use super::super::plan::PlanIntent;
        let survey = json!({"step":{"width":48.0,
            "coherent":{"positions":25,"tiles":20,"bands":[{"lo":0.06,"hi":0.12},{"lo":0.12,"hi":0.18},{"lo":0.18,"hi":0.26}],
                "finest_band":2,"width":44.0,"step_offered":19}},
            "depth":{"in_focus_first":1100.0,"in_focus_last":2900.0,
                "suggested_start":1050.0,"suggested_end":2950.0}});
        // Off (the caller does not call it): the fill is as it was.
        let (intents, _, _) = fill(&survey, Held::default(), None);
        assert!(intents.contains(&PlanIntent::SetStep(step_for(48.0))));
        // On (lane step-thin's rework, `step_plan`): 0.6 of the finest
        // band's width replaces it, in the intents and the words (marks and a
        // shutter given: the saving rule needs the time, lane step-thin round 3).
        let mut on = super::super::plan_settings::PlanSettings::default();
        on.plan.step = super::super::plan_settings::StepRule::CoherentWidth;
        let pace = super::super::step_plan::Pace {
            settle_ms: 500,
            shots: 4,
            shutter_now: Some(code(1, 4)),
        };
        let marks = Some((1000, 3000));
        let (on_i, on_w, _) =
            plan_fill(&survey, Held::default(), marks, None, &on, None, Some(pace));
        // The planner's step: 0.6 of 44 units, held by the five-frame bound
        // (no rings recorded: 0.85 of the width).
        let expect = super::super::step_plan::choose(
            &survey["step"]["coherent"],
            step_for(48.0),
            Some(1900),
        )
        .unwrap()
        .step;
        assert!(expect > step_for(48.0) && expect < 26, "{expect}");
        assert!(on_i.contains(&PlanIntent::SetStep(expect)), "{on_i:?}");
        assert!(!on_i.contains(&PlanIntent::SetStep(step_for(48.0))));
        assert!(
            on_w.iter()
                .any(|w| w.starts_with(&format!("Step {expect} instead of {}", step_for(48.0)))),
            "{on_w:?}"
        );
        // Off through the same call: exactly the fill.
        let off = super::super::plan_settings::PlanSettings::default();
        assert_eq!(
            plan_fill(&survey, Held::default(), None, None, &off, None, None),
            fill(&survey, Held::default(), None)
        );
        // Held: nothing changes.
        let held = Held {
            step: true,
            ..Held::default()
        };
        let (h, _, _) = plan_fill(&survey, held, None, None, &on, None, None);
        assert!(!h.iter().any(|i| matches!(i, PlanIntent::SetStep(_))));
        // Without a measured width: the fill's own step, and the reason.
        let none = json!({"step":{"width":48.0,"coherent":{"error":"too few planes","notes":["too few planes"]}}});
        let (n, nw, _) = plan_fill(&none, Held::default(), None, None, &on, None, None);
        assert!(n.contains(&PlanIntent::SetStep(step_for(48.0))));
        assert!(
            nw.iter()
                .any(|w| w == "step not from the coherent width: too few planes"),
            "{nw:?}"
        );
        // The readout row says what was measured, or why not.
        let row = coherent_row(&survey, Some((1000, 1190)), None).unwrap();
        assert_eq!(row[0], "Coherent width");
        assert!(
            row[1].contains("44 units: step 19") && row[1].contains("11 planes"),
            "{row:?}"
        );
        assert!(row[2].starts_with("0.18-0.26 cycles/px"));
        assert_eq!(coherent_row(&none, None, None).unwrap()[1], "not measured");
        assert!(coherent_row(&json!({"step":{"width":48.0}}), None, None).is_none());
    }

    #[test]
    fn c3_probe_shutters_row_and_age() {
        let offered = vec![
            code(4, 1),
            code(32, 10),
            code(1, 1),
            code(4, 10),
            code(1, 3),
            code(1, 4),
            code(1, 8),
        ];
        // 3.2 s: an eighth is 0.4 s.
        assert_eq!(
            probe_shutters(&offered, code(32, 10)),
            Some((code(32, 10), code(4, 10)))
        );
        // 1 s: 1/8.
        assert_eq!(
            probe_shutters(&offered, code(1, 1)),
            Some((code(1, 1), code(1, 8)))
        );
        // Nothing shorter on offer: no probe.
        assert_eq!(probe_shutters(&[code(1, 8)], code(1, 8)), None);
        let args = probe_args(std::path::Path::new("run"));
        assert_eq!(
            args[..2],
            ["stillness".into(), "probe".into()] as [std::ffi::OsString; 2]
        );
        let v = json!({"measured_unix_ms": 2_000_000u64, "long_s":3.2, "short_s":0.4,
            "probe":{"tiles":32,"kept":[0.977,0.910],"blur_px":0.23},
            "long_placement":{"drift_rms":[0.05,0.2],"past_half":[4]}});
        let row = stillness_row(&v).unwrap();
        assert_eq!(row[0], "Stillness");
        assert!(
            row[1].starts_with("blur 0.23 px rms: 0.977 / 0.910"),
            "{row:?}"
        );
        assert!(row[1].contains("1 past half a photosite"));
        assert!(row[2].contains("32 tiles"));
        // A reworked probe: its error and interval, an unresolved blur, an
        // inconclusive one, and no noise model said.
        let mut r = v.clone();
        r["probe"]["kept_err"] = json!([0.013, 0.043]);
        r["probe"]["blur_px"] = json!(0.27);
        r["probe"]["blur_px_lo"] = json!(0.06);
        r["probe"]["blur_px_hi"] = json!(0.37);
        r["probe"]["noise_model"] = json!(true);
        let row = stillness_row(&r).unwrap();
        assert!(
            row[1].starts_with(
                "blur 0.27 px rms (0.06 to 0.37): 0.977 / 0.910 of B1 / B2 kept (+-0.013 / 0.043)"
            ),
            "{row:?}"
        );
        assert!(!row[2].contains("noise model"), "{row:?}");
        r["probe"]["blur_px_lo"] = json!(0.0);
        r["probe"]["noise_model"] = json!(false);
        let row = stillness_row(&r).unwrap();
        assert!(
            row[1].starts_with("no blur resolved (under 0.37 px rms)"),
            "{row:?}"
        );
        assert!(row[2].contains("may read stiller"), "{row:?}");
        r["probe"]["inconclusive"] = json!(true);
        r["probe"]["reasons"] = json!(["the bands lost alike"]);
        let row = stillness_row(&r).unwrap();
        assert!(
            row[1].starts_with("inconclusive, not motion: the bands lost alike;")
                && !row[1].contains("blur"),
            "{row:?}"
        );
        let facts = Facts {
            stillness: Some(v),
            ..Facts::default()
        };
        let t = |ms: u64| std::time::UNIX_EPOCH + Duration::from_millis(ms);
        // A probe without `captured_unix_ms`: its analysis time.
        assert!(facts.stillness_since(t(1_999_000)).is_some());
        assert!(facts.stillness_since(t(2_000_001)).is_none());
        // A probe of RAWs taken before the pass began, analysed after it:
        // absent (it would pass by `measured_unix_ms`).
        let mut old = facts.stillness.clone().unwrap();
        old["captured_unix_ms"] = json!(1_500_000u64);
        let facts = Facts {
            stillness: Some(old),
            ..Facts::default()
        };
        assert!(facts.stillness_since(t(1_999_000)).is_none());
        assert!(facts.stillness_since(t(1_500_000)).is_some());
    }

    fn options() -> Vec<u64> {
        vec![
            code(13, 10),
            code(1, 1),
            code(1, 2),
            code(1, 4),
            code(1, 8),
            code(1, 15),
            code(1, 30),
            code(1, 40),
            code(1, 60),
            code(1, 125),
            code(2, 1),
        ]
    }

    #[test]
    fn the_test_pair_is_the_cameras_shutter_and_five_stops_under() {
        let (l, s) = test_shutters(&options(), code(2, 1)).unwrap();
        assert_eq!(l, code(13, 10), "at most 1.3 s");
        assert_eq!(s, code(1, 30));
        let (l, _) = test_shutters(&options(), code(1, 40)).unwrap();
        assert_eq!(l, code(1, 40));
    }

    #[test]
    fn the_survey_shutter_puts_the_body_top_at_half() {
        // A camera left at 1/40 s: the top reads 0.0148; the long that puts
        // it at 0.5 is about 0.84 s, the nearest offered 1 s.
        let (l, s) = survey_shutters(&options(), code(1, 40), Some(0.0148)).unwrap();
        assert_eq!(l, code(1, 1));
        assert_eq!(s, code(1, 30));
        // At 1.3 s a top of 0.77: about 0.84 s again.
        let (l, _) = survey_shutters(&options(), code(13, 10), Some(0.77)).unwrap();
        assert_eq!(l, code(1, 1));
        // Never past 1.3 s.
        let (l, _) = survey_shutters(&options(), code(13, 10), Some(0.05)).unwrap();
        assert_eq!(l, code(13, 10));
        assert_eq!(survey_shutters(&options(), code(13, 10), Some(1.0)), None);
        assert_eq!(survey_shutters(&options(), code(13, 10), None), None);
    }

    #[test]
    fn the_grid_spans_the_range_with_its_margins_and_the_cluster() {
        let (p, s) = survey_grid((32_355.0, 33_161.0), 32_742.0, 45.0, (1, 2), (1509, 63_487));
        assert_eq!(p.len(), s.len());
        assert_eq!(p[0], 32_220);
        assert!(*p.last().unwrap() >= 33_251);
        assert!(p.windows(2).all(|w| w[0] <= w[1]), "increasing focus");
        let longs = s.iter().filter(|c| **c == 1).count();
        let shorts = s.iter().filter(|c| **c == 2).count();
        // 24 grid positions, 13 shorts, the cluster's 25 of which five fall
        // on the grid.
        assert_eq!(longs, 24 + 25 - 5);
        assert_eq!(shorts, 13);
        // The cluster: 9 apart around 32,742.
        assert!(p.contains(&32_634) && p.contains(&32_850));
    }

    #[test]
    fn the_step_keeps_ninety_nine_percent() {
        let s = step_for(48.0);
        assert!((4..=9).contains(&s), "{s}");
        assert!(super::super::guide::detail_kept(48.0 / f64::from(s)).low >= DETAIL_TARGET);
        assert!(super::super::guide::detail_kept(48.0 / f64::from(s + 1)).low < DETAIL_TARGET);
        assert!(
            step_for(96.0) >= s,
            "a deeper sharp depth never asks a finer step"
        );
    }

    /// A survey with body-first advice: base 1/2 s over `accept` 1/8 s,
    /// groups at 1/8 then 1/60 on every plane.
    fn body_survey() -> Value {
        json!({"advice":{"suggested":"highlight_pass",
            "highlight_pass":{"base_code":code(1, 8),"short_code":code(1, 60)},
            "body_first":{"code":code(1, 2),"rungs":[code(1, 8), code(1, 60)],"every":1,
                "body_share":0.004,"seconds_per_plane":0.64,"suggested_seconds_per_plane":0.13}}})
    }

    /// Fix round 2026-12-09: body first is held by the stillness check, never
    /// past what it found still, and offers nothing where it would give the
    /// body under two thirds of a stop.
    #[test]
    fn body_first_is_held_by_the_stillness_check() {
        let survey = body_survey();
        let advice = &survey["advice"];
        let o = options();
        // Before the check: the survey's base, marked unchecked.
        let c = body_first_choice(advice, &o, None).unwrap();
        assert_eq!(c.shutter, code(1, 2));
        assert_eq!(
            (c.highlight, c.ladder.clone(), c.every),
            (code(1, 8), vec![code(1, 60)], 1)
        );
        assert!(c.unchecked && (c.stops - 2.0).abs() < 1e-9);
        // Still for a second: the full two stops.
        let c = body_first_choice(advice, &o, Some(Some(1.0))).unwrap();
        assert_eq!(c.shutter, code(1, 2));
        assert!(!c.unchecked);
        // Still for 0.3 s: 1/4 s, one stop, and the two it wanted said.
        let c = body_first_choice(advice, &o, Some(Some(0.3))).unwrap();
        assert_eq!(c.shutter, code(1, 4));
        assert!((c.stops - 1.0).abs() < 1e-9 && (c.wanted_stops - 2.0).abs() < 1e-9);
        // Still only for 0.15 s: no longer base gives two thirds of a stop.
        let e = body_first_choice(advice, &o, Some(Some(0.15))).unwrap_err();
        assert!(e.contains("more light"), "{e}");
        assert!(body_first_choice(advice, &o, Some(None)).is_err());
        // No advice: nothing.
        assert!(body_first_choice(&json!({}), &o, None).is_err());
    }

    /// With "Body first" on, a calibration fills the body-first exposure once
    /// the stillness check has run; before it, or with the exposure held,
    /// the usual advice (or nothing) and the words say why.
    #[test]
    fn body_first_fills_only_after_the_stillness_check() {
        use super::super::plan::PlanIntent;
        let survey = body_survey();
        let on = |longest| {
            Some(BodyFirstFill {
                offered: options(),
                longest,
            })
        };
        let (intents, set, _) = fill_with(&survey, Held::default(), None, on(Some(Some(1.0))));
        assert_eq!(
            intents,
            [PlanIntent::UseAdvice {
                shutter: code(1, 2),
                highlight: Some(code(1, 8)),
                ladder: vec![code(1, 60)],
                every: 1,
            }]
        );
        assert_eq!(set, ["the exposure for the body, +2.0 stops"]);
        let (intents, set, _) = fill_with(&survey, Held::default(), None, on(None));
        assert_eq!(
            intents,
            [PlanIntent::UseAdvice {
                shutter: code(1, 8),
                highlight: Some(code(1, 60)),
                ladder: Vec::new(),
                every: 2,
            }]
        );
        assert_eq!(set[1], "not body first: check stillness first");
        // No room for body first, still for 0.3 s: the usual base (1 s) is
        // held to 1/4 s, the highlight groups as advised.
        let usual = json!({"advice":{"suggested":"highlight_pass",
            "highlight_pass":{"base_code":code(1, 1),"short_code":code(1, 60)}}});
        let (intents, set, _) = fill_with(&usual, Held::default(), None, on(Some(Some(0.3))));
        assert_eq!(
            intents,
            [PlanIntent::UseAdvice {
                shutter: code(1, 4),
                highlight: Some(code(1, 60)),
                ladder: Vec::new(),
                every: 2,
            }]
        );
        assert!(
            set[0].contains("held to 1/4") && set[0].contains("2.0 stops"),
            "{set:?}"
        );
        // Off is the usual fill exactly.
        assert_eq!(
            fill_with(&survey, Held::default(), None, None),
            fill(&survey, Held::default(), None)
        );
        let held = Held {
            exposure: true,
            ..Held::default()
        };
        let (intents, set, kept) = fill_with(&survey, held, None, on(Some(Some(1.0))));
        assert!(intents.is_empty() && set.is_empty());
        assert_eq!(kept, ["the exposure"]);
    }

    #[test]
    fn a_pass_fills_only_what_the_owner_has_not_set() {
        use super::super::plan::PlanIntent;
        let survey = json!({"depth":{"suggested_start":32349.0,"suggested_end":33199.0},
            "step":{"width":48.0},
            "advice":{"suggested":"highlight_pass","highlight_pass":{"base_code":851978,"short_code":65636}}});
        let (intents, set, kept) = fill(&survey, Held::default(), None);
        assert_eq!(intents.len(), 3);
        assert_eq!(intents[0], PlanIntent::UseSubjectBounds(32349, 33199));
        assert!(matches!(intents[1], PlanIntent::SetStep(_)));
        assert_eq!(
            intents[2],
            PlanIntent::UseAdvice {
                shutter: 851978,
                highlight: Some(65636),
                ladder: Vec::new(),
                every: 2,
            }
        );
        assert_eq!(set.len(), 3);
        assert!(kept.is_empty());
        // Survey N15: a ladder the survey measured to help is used.
        let laddered = json!({"advice":{"suggested":"highlight_pass",
            "highlight_pass":{"base_code":851978,"short_code":65636},
            "ladder":{"codes":[65544, 65636]}}});
        let (intents, set, _) = fill(&laddered, Held::default(), None);
        assert_eq!(
            intents,
            [PlanIntent::UseAdvice {
                shutter: 851978,
                highlight: Some(65544),
                ladder: vec![65636],
                every: 2,
            }]
        );
        assert_eq!(set, ["the exposure with an exposure ladder"]);
        let held = Held {
            bounds: false,
            step: true,
            exposure: true,
            aperture: false,
        };
        let (intents, _, kept) = fill(&survey, held, None);
        assert_eq!(intents, [PlanIntent::UseSubjectBounds(32349, 33199)]);
        assert_eq!(kept, ["Step", "the exposure"]);
        // A side the subject reaches has no suggestion: a mark beyond the
        // measured end stays (the subject may go on)...
        let past = json!({"depth":{"suggested_start":32349.0,"suggested_end":null,
            "in_focus_first":32394.0,"in_focus_last":33150.0}});
        assert_eq!(
            fill(&past, Held::default(), Some((32300, 33600))).0,
            [PlanIntent::UseSubjectBounds(32349, 33600)]
        );
        // ...a mark short of it, or marks for another staging, do not (W2,
        // the rig on 2026-11-28: marks 32,332 to 33,169, the wing in focus
        // from 56,805 to past 59,910).
        assert_eq!(
            fill(&past, Held::default(), Some((32300, 33000))).0,
            [PlanIntent::UseSubjectBounds(32349, 33150)]
        );
        let rig = json!({"depth":{"suggested_start":56754.0,"suggested_end":null,
            "in_focus_first":56805.0,"in_focus_last":59910.0,"reaches_last":true}});
        assert_eq!(
            fill(&rig, Held::default(), Some((32332, 33169))).0,
            [PlanIntent::UseSubjectBounds(56754, 59910)]
        );
        assert_eq!(calibrated(&rig, None).bounds, Some((56754, 59910)));
        // Nothing measured: nothing to set.
        assert!(
            fill(&json!({"depth":{}}), Held::default(), None)
                .0
                .is_empty()
        );
    }

    #[test]
    fn the_lens_memory_seeds_by_position() {
        let mut m = LensMemory::default();
        m.record(32_700.0, Some(48.0), Some(27.0), 1);
        m.record(32_900.0, Some(44.0), None, 2);
        m.record(51_000.0, Some(80.0), Some(40.0), 3);
        // 32,700 and 32,900 both fall in the 32,000 bin (nearest 2,000).
        assert_eq!(m.seed(32_500.0), (Some(44.0), Some(27.0)));
        assert_eq!(m.seed(51_400.0), (Some(80.0), Some(40.0)));
        assert_eq!(m.seed(10_000.0), (None, None));
        let path =
            std::env::temp_dir().join(format!("strehl-lens-memory-{}.json", std::process::id()));
        m.save(&path).unwrap();
        assert_eq!(LensMemory::load(&path), m);
        let _ = std::fs::remove_file(&path);
    }

    #[test]
    fn the_offset_is_the_raw_focus_less_the_sweeps_peak() {
        // A 4 x 2 preview grid over a 128 x 64 preview; the RAW grid 2 x 1
        // tiles of 64 px over a 128 x 64 sensor; every RAW tile 30 later.
        let focus: Vec<Option<f64>> = (0..8)
            .map(|i| Some(1000.0 + 10.0 * f64::from(i % 4 / 2) + 5.0))
            .collect();
        let peaks = super::super::sweep::Peaks {
            cols: 4,
            rows: 2,
            focus: focus.clone(),
            range: None,
            busiest: None,
            kept: 8,
            at_first: 0,
            at_last: 0,
            prominent: 8,
            window: (0.0, 1.0),
            offset: 5.0,
        };
        let maps = json!({"cols":2,"rows":1,"tile_px":64,"focus":[1030.0, 1040.0]});
        // Under 30 tiles: not measured.
        assert_eq!(
            measured_offset(&peaks, [128, 64], &maps, [128.0, 64.0]),
            None
        );
        let many = super::super::sweep::Peaks {
            cols: 4,
            rows: 8,
            focus: (0..32)
                .map(|i| Some(1000.0 + 10.0 * f64::from(i % 4 / 2) + 5.0))
                .collect(),
            ..peaks
        };
        assert_eq!(
            measured_offset(&many, [128, 256], &maps, [128.0, 64.0]),
            Some(30.0)
        );
    }

    /// The proof's report as `strehl pixel-shift --json` writes it (the
    /// rig's numbers of 2026-11-27), and the line five of them make.
    #[test]
    fn proofs_read_the_checks_report() {
        let group = |verdict: &str, reason: Option<&str>, retake: bool, local: f64| {
            json!({"groups":[{"verdict":verdict,"gate":{"reason":reason,"retake":retake,
                "local_px":local,"local_tolerance_px":0.51},
                "residual_px":[[0.0,0.0],[0.1,0.05],[0.2,0.1],[0.0,0.3]],
                "tile":32,"tile_grid":[2,1],"tile_local_map":[0.2,null]}]})
        };
        let pass = ProofResult::from_report(&group("pass", None, false, 0.21), 21.9).unwrap();
        assert!(pass.clean());
        assert_eq!(
            pass.map.as_ref().map(|m| (m.0, m.1, m.2)),
            Some((2, 1, 64.0))
        );
        assert!(pass.map.as_ref().unwrap().3[1].is_nan());
        assert!((pass.residual_px.unwrap() - 0.3).abs() < 1e-9);
        let kept = ProofResult::from_report(
            &group(
                "demote: witness pairs misregistered beyond tolerance",
                None,
                false,
                0.34,
            ),
            22.5,
        )
        .unwrap();
        assert!(!kept.clean() && !kept.retake);
        assert!(
            proof_line(std::slice::from_ref(&kept))
                .unwrap()
                .starts_with("not clean, kept")
        );
        let retake = ProofResult::from_report(
            &group(
                "demote: witness pairs misregistered beyond tolerance",
                Some("witness tiles disagree locally"),
                true,
                0.67,
            ),
            22.4,
        )
        .unwrap();
        let five = [retake.clone(), pass, retake.clone(), kept, retake];
        assert_eq!(
            proof_line(&five).unwrap(),
            "1 of 5 groups clean, 3 would be retaken; 22.3 s a plane"
        );
    }

    #[test]
    fn the_lights_time_on_is_remembered_across_desktops() {
        let mut m = LensMemory::default();
        assert_eq!(m.light_on_seconds(1_000), None);
        m.light_on_unix = Some(400);
        assert_eq!(m.light_on_seconds(1_000), Some(600));
        m.light_off_unix = Some(700);
        assert_eq!(m.light_on_seconds(1_000), None, "switched off since");
        // An older file without these fields still reads.
        let old: LensMemory = serde_json::from_str(r#"{"entries":[]}"#).unwrap();
        assert!(old.subjects.is_empty() && old.light_on_unix.is_none());
    }

    #[test]
    fn the_calibrated_values_are_the_fills() {
        let survey = json!({"depth":{"suggested_start":32349.0,"suggested_end":33199.0},
            "step":{"width":48.0},"advice":{"suggested":"protect","protect":{"code":65546}}});
        let c = calibrated(&survey, None);
        assert_eq!(c.bounds, Some((32349, 33199)));
        assert_eq!(c.step, Some(step_for(48.0)));
        assert_eq!(c.shutter, Some(65546));
    }

    /// The engine's verdict as `strehl aperture-check` writes it.
    fn check(choice: u64, shift: f64, shift_error: f64, width: f64) -> Value {
        json!({"reference": 800, "choice": choice, "verdict": "measured",
            "reason": "f/8: finest detail \u{d7}1.29 over f/5.6; f/11 no better and twice the exposure",
            "seconds": 4.2,
            "arms": [{"f_number": 800, "frames": 31}, {"f_number": 560, "frames": 9},
                {"f_number": 1100, "frames": 9}],
            "compared": [
                {"f_number": 560, "tiles": 48, "focus_shift": shift, "focus_shift_error": shift_error,
                    "width_ratio": width},
                {"f_number": 1100, "tiles": 30, "focus_shift": -2.0, "focus_shift_error": 0.5,
                    "width_ratio": 1.4}]})
    }

    #[test]
    fn the_verdict_gives_the_choice_and_its_measured_shift() {
        let table = |f: u64| if f == 560 { 11.5 } else { -2.1 };
        assert_eq!(
            verdict(&check(800, 11.0, 0.5, 0.9), table),
            Some((800, 0.0, 1.0))
        );
        assert_eq!(
            verdict(&check(560, 11.0, 0.5, 0.9), table),
            Some((560, 11.0, 0.9))
        );
        // A shift measured too loosely: the table's.
        assert_eq!(
            verdict(&check(560, 30.0, 6.0, 0.9), table),
            Some((560, 11.5, 0.9))
        );
        assert_eq!(verdict(&json!({}), table), None);
    }

    #[test]
    fn a_survey_restated_at_another_aperture() {
        let survey = json!({"depth":{"suggested_start":32349.0,"suggested_end":33199.0,
                "in_focus_first":32394.0,"in_focus_last":33150.0},
            "step":{"width":48.0,"width_p10":40.0,"width_p90":60.0,"suggested_step":7},
            "shutters":{"long_effective_s":0.5},
            "advice":{"suggested":"highlight_pass",
                "highlight_pass":{"base_code":code(1, 2),"short_code":code(1, 30)},
                "ladder":{"codes":[code(1, 15), code(1, 125)]}}});
        // f/8 to f/5.6: half the light needed, best focus 11 higher, the
        // sharp depth 0.9 of f/8's.
        let v = at_aperture(&survey, 800, 560, 11.0, 0.9, &options());
        assert_eq!(v["depth"]["suggested_start"], json!(32360.0));
        assert_eq!(v["depth"]["in_focus_last"], json!(33161.0));
        assert_eq!(
            v["advice"]["highlight_pass"]["base_code"],
            json!(code(1, 4))
        );
        assert_eq!(
            v["advice"]["highlight_pass"]["short_code"],
            json!(code(1, 60))
        );
        assert_eq!(
            v["advice"]["ladder"]["codes"],
            json!([code(1, 30), code(1, 125)])
        );
        assert!((v["shutters"]["long_effective_s"].as_f64().unwrap() - 0.245).abs() < 1e-9);
        assert!((v["step"]["width"].as_f64().unwrap() - 43.2).abs() < 1e-9);
        assert_eq!(v["step"]["suggested_step"], json!(step_for(43.2)));
        assert_eq!(v["aperture"]["measured"], survey);
        // What the pass fills from it is the restated values.
        let c = calibrated(&v, None);
        assert_eq!(c.bounds, Some((32360, 33210)));
        assert_eq!(c.shutter, Some(code(1, 4)));
        // At the same aperture nothing moves.
        let same = at_aperture(&survey, 800, 800, 0.0, 1.0, &options());
        assert_eq!(same["depth"], survey["depth"]);
        assert_eq!(same["advice"], survey["advice"]);
    }

    /// Lane qf-apcompare: at the close-up (sharp depth 120, f/5.6 best
    /// focus 11.5 higher by the table, f/11 2.1 lower), 17 RAWs an arm a
    /// quarter of the measured sharp depth apart (30 units) about each
    /// aperture's own focus; their price by the host's timing.
    #[test]
    fn the_arms_are_dense_about_their_own_focus_and_priced() {
        let opts = vec![
            code(13, 10),
            code(6, 10),
            code(25, 10),
            code(1, 1),
            code(2, 1),
        ];
        let offset = |f: u64| if f == 560 { 11.5 } else { -2.1 };
        // The measured sharp depth, not the one the survey was planned for.
        let survey = json!({"step": {"width": 120.0}});
        let w = arm_width(Some(&survey), 140.0);
        assert_eq!(w, 120.0);
        assert_eq!(arm_width(None, 140.0), 140.0);
        assert_eq!(arm_width(Some(&json!({})), 140.0), 140.0);
        let a = arms(
            800,
            &[560, 1100],
            (60_142.0, w),
            code(13, 10),
            &opts,
            (1509, 63487),
            offset,
            ARM_LONG_MAX_S,
        );
        assert_eq!(a.len(), 2);
        for (arm, centre) in a.iter().zip([60_153.5f64, 60_139.9]) {
            assert_eq!(arm.positions.len(), 17);
            assert!(
                arm.positions.windows(2).all(|p| p[1] - p[0] == 30),
                "{arm:?}"
            );
            assert_eq!(arm.positions[8], centre.round() as u16);
        }
        assert!(a[0].shutters.iter().all(|c| *c == code(6, 10)));
        assert!(a[1].shutters.iter().all(|c| *c == code(25, 10)));
        let price = arms_price(&a, 500);
        assert_eq!(price["raws"], json!(34));
        assert_eq!(price["arms"][0]["spacing"], json!(30.0));
        let run = |codes: &[u64]| single_run_seconds(codes, 500).unwrap();
        let seconds = price["seconds"].as_f64().unwrap();
        assert!((seconds - run(&a[0].shutters) - run(&a[1].shutters)).abs() < 1e-9);
        // Against nine RAWs an arm (before): 16 more RAWs, under a minute.
        let added = seconds - run(&a[0].shutters[..9]) - run(&a[1].shutters[..9]);
        eprintln!("arms {seconds:.1} s by the host's timing, {added:.1} s more than nine each");
        assert!(added > 30.0 && added < 60.0, "{added}");
        // An arm at the shutter cap still fits its run's limit (each arm is
        // its own run, given the survey machinery's time).
        let capped = single_run_seconds(&[code(4, 1); ARM_POSITIONS], 500).unwrap();
        let limit = super::super::tools::SURVEY_TIMEOUT.as_secs_f64();
        assert!(capped <= RUN_BUDGET * limit, "{capped} of {limit}");
    }

    /// Lane qf-apcompare: a survey restated at the aperture chosen, and the
    /// readout and the summary say the same numbers (the chosen aperture's,
    /// which the plan uses), each naming what was measured at f/8.
    #[test]
    fn the_readout_and_the_summary_agree_after_a_restatement() {
        let survey = json!({"summary": "Subject found (42.3 % of the frame), in focus from 56164 to 62351. Detail stays sharp over about 116 focus units; a step of 16 suits it.",
            "depth": {"in_focus_first": 56164.0, "in_focus_last": 62351.0},
            "step": {"width": 116.0, "width_p10": 100.0, "width_p90": 140.0,
                "suggested_step": 16, "positions": 61, "spacing": 30.0}});
        let v = at_aperture(&survey, 800, 560, 28.0, 0.94, &options());
        let step = step_for(116.0 * 0.94);
        let mut pass = Pass::default();
        pass.facts.survey = Some(v.clone());
        let rows = pass.rows();
        let row = |name: &str| rows.iter().find(|r| r[0] == name).unwrap().clone();
        let depth = row("Sharp depth");
        assert_eq!(depth[1], "109 units");
        assert!(
            depth[2].starts_with("at f/5.6, from 116 measured at f/8 \u{b7} 94 to 132 across"),
            "{}",
            depth[2]
        );
        assert_eq!(
            row("In focus")[1],
            format!(
                "{} \u{2013} {}",
                super::super::style::focus_units(56_192),
                super::super::style::focus_units(62_379)
            )
        );
        let summary = v["summary"].as_str().unwrap();
        assert!(
            summary.starts_with(&format!(
                "At f/5.6, the aperture chosen: in focus from 56192 to 62379; detail stays sharp over about 109 focus units; a step of {step} suits it. As measured at f/8: Subject found"
            )),
            "{summary}"
        );
        // The plan's step is the summary's.
        assert_eq!(calibrated(&v, None).step, Some(step));
        // At the same aperture the summary is the measured one.
        let same = at_aperture(&survey, 800, 800, 0.0, 1.0, &options());
        assert_eq!(same["summary"], survey["summary"]);
    }

    #[test]
    fn the_check_reads_the_surveys_cluster_and_each_arm() {
        let (lo, hi) = cluster_window(32_742.0, 45.0);
        // The cluster: 25 positions 9 apart around the busiest.
        assert_eq!((lo, hi), (32_742.0 - 108.0 - 1.0, 32_742.0 + 108.0 + 1.0));
        let args = check_args(
            800,
            std::path::Path::new("D:/runs/survey"),
            (lo, hi),
            &[(560, "D:/runs/a".into()), (1100, "D:/runs/b".into())],
        );
        let args: Vec<String> = args
            .iter()
            .map(|a| a.to_string_lossy().into_owned())
            .collect();
        assert_eq!(
            args,
            [
                "aperture-check",
                "--reference",
                "800",
                "--arm",
                "800=D:/runs/survey",
                "--window",
                "800=32633..32851",
                "--arm",
                "560=D:/runs/a",
                "--arm",
                "1100=D:/runs/b",
            ]
        );
    }

    #[test]
    fn the_readout_says_the_verdict_and_what_it_read() {
        let mut pass = Pass::default();
        assert_eq!(pass.aperture_row(), None);
        pass.facts.f_number = Some(560);
        pass.facts.aperture_note = Some("as you set it; other apertures not compared".into());
        assert_eq!(
            pass.aperture_row().unwrap(),
            [
                "Aperture".to_string(),
                "f/5.6".into(),
                "as you set it; other apertures not compared".into()
            ]
        );
        let mut v = check(800, 11.0, 0.5, 0.9);
        v["compare_seconds"] = json!(71.6);
        pass.facts.aperture_check = Some(v);
        let row = pass.aperture_row().unwrap();
        assert_eq!(
            row[1],
            "f/8: finest detail \u{d7}1.29 over f/5.6; f/11 no better and twice the exposure"
        );
        assert_eq!(
            row[2],
            "9 RAWs each at f/5.6 and f/11 against the survey's 31 at f/8; 48 tiles, 72 s"
        );
    }

    #[test]
    fn the_seed_follows_the_lens_once_moved() {
        assert_eq!(seed(51_048, false, Some((32_062, 33_262))), 32_662);
        assert_eq!(seed(40_000, true, Some((32_062, 33_262))), 40_000);
        assert_eq!(seed(40_000, false, None), 40_000);
    }
}
