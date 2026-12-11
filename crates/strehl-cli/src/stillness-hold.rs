//! "Measure this hold" (the image-quality frontier plan, capture item C8
//! step 6, `docs/proposals/2026-12-image-quality-frontier/capture.md`): what
//! a hold is worth on this rig at this shutter, from C3's stillness probes
//! taken with the hold released and then with it applied.
//!
//! The action runs probes with the hold released for five minutes, applies
//! the hold, probes again for five minutes as often as the probe allows, and
//! releases. This unit is the analysis: [`measure`] over the probes, each
//! read from a `strehl stillness probe` report by [`HoldProbe::from_report`].
//! It knows nothing of what the hold switches.
//!
//! **The figure.** "Mid-band signal kept" is the probe's B2
//! (`probe.kept[1]`, 0.15-0.30 cycles per photosite): the long exposure's
//! signal against the short one's. One is a still stand.
//!
//! **Rules** (design choices inside the item, lane c8b):
//!
//! 1. *Usable probes.* A probe the probe itself calls inconclusive is not
//!    used, nor one whose B2 or its error is not a finite number or whose
//!    error is not positive. Each is counted and said.
//! 2. *Enough probes.* A phase needs at least [`MIN_USED`] usable probes;
//!    with fewer the verdict is [`Verdict::Inconclusive`] and the reasons
//!    say which phase and why.
//! 3. *A phase's figure.* The mean of its usable probes' B2. Its error is
//!    the larger of the sample standard deviation over `sqrt(n)` and the
//!    rms of the probes' stated errors over `sqrt(n)`: the stated error
//!    (`probe.kept_err`) is the probe's honest one-sigma error, floors
//!    included, so a phase can never be read more precisely than its
//!    probes allow, however well a few of them happen to agree.
//! 4. *The difference.* Held minus released; its error the root sum of the
//!    squares of the two phases' errors. Within two of its sigmas (equal
//!    included) the verdict is [`Verdict::NoDifference`]; beyond, positive
//!    is [`Verdict::Helps`] and negative [`Verdict::Worse`] (the stand was
//!    less still with it held).
//! 5. *Settle.* Read only when the hold helps. The held phase's late level
//!    is the mean of the later half of its usable probes in time order (the
//!    last `ceil(n / 2)`). The stand has settled from the first probe from
//!    which every later held probe, itself included, lies within two of its
//!    own stated sigmas of that level. At least two probes must remain from
//!    there (one probe alone cannot show a level held), every usable held
//!    probe needs its time, and the hold's time must be known; otherwise
//!    the settle is not resolvable and none is offered. `settle_s` is that
//!    probe's time less the hold's, rounded up to 10 s (zero when the probe
//!    precedes the hold). A probe takes about half a minute, so the figure
//!    is an upper bound at the probe cadence: the stand had settled by then.
//! 6. *Words.* The lines name no appliance: a hold is the user's own thing.
//!
//! Evidence for the rules' numbers: the probe's stated error is checked
//! against the scatter of real probes in lane c3c2's record
//! (`experiments/frontier-impl-2026-12-10/c3c2.md`, finding 4: 24 of 24
//! of the day's probes within two stated errors of their block's mean).

use std::path::PathBuf;

use anyhow::{Context, Result, ensure};
use serde::{Deserialize, Serialize};

/// The fewest usable probes a phase needs for a verdict.
pub const MIN_USED: usize = 2;
/// The settle time's resolution (seconds).
pub const SETTLE_STEP_S: u64 = 10;

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Phase {
    Released,
    Held,
}

/// One stillness probe of the measurement.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct HoldProbe {
    pub phase: Phase,
    /// When its RAWs were taken (Unix ms): the report's `captured_unix_ms`,
    /// else its `measured_unix_ms`.
    pub at_unix_ms: Option<u64>,
    /// Signal kept [B1, B2], long exposure against short.
    pub kept: [f64; 2],
    /// One probe's one-sigma error of `kept`.
    pub kept_err: [f64; 2],
    pub inconclusive: bool,
    pub blur_px: Option<f64>,
}

impl HoldProbe {
    /// A probe from a `strehl stillness probe` JSON report; `None` when it
    /// carries no `probe.kept` / `probe.kept_err` pair.
    pub fn from_report(phase: Phase, report: &serde_json::Value) -> Option<Self> {
        let p = report.get("probe")?;
        let pair = |key: &str| -> Option<[f64; 2]> {
            let a = p.get(key)?.as_array()?;
            if a.len() != 2 {
                return None;
            }
            Some([a[0].as_f64()?, a[1].as_f64()?])
        };
        Some(Self {
            phase,
            at_unix_ms: report
                .get("captured_unix_ms")
                .and_then(|v| v.as_u64())
                .or_else(|| report.get("measured_unix_ms").and_then(|v| v.as_u64())),
            kept: pair("kept")?,
            kept_err: pair("kept_err")?,
            inconclusive: p
                .get("inconclusive")
                .and_then(|v| v.as_bool())
                .unwrap_or(false),
            blur_px: p.get("blur_px").and_then(|v| v.as_f64()),
        })
    }

    /// Rule 1: used in the figures.
    pub fn usable(&self) -> bool {
        !self.inconclusive
            && self.kept[1].is_finite()
            && self.kept_err[1].is_finite()
            && self.kept_err[1] > 0.0
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Verdict {
    Helps,
    NoDifference,
    Worse,
    Inconclusive,
}

/// A phase's mid-band signal kept (B2): mean and one-sigma error over its
/// usable probes (`used` of `probes`).
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct PhaseFigure {
    pub kept: f64,
    pub err: f64,
    pub probes: usize,
    pub used: usize,
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct HoldMeasure {
    pub verdict: Verdict,
    pub released: Option<PhaseFigure>,
    pub held: Option<PhaseFigure>,
    /// Held minus released, B2.
    pub difference: Option<f64>,
    pub difference_err: Option<f64>,
    /// Offered as the hold's `settle_s` (only when it helps).
    pub settle_s: Option<u32>,
    /// Plain words for a user.
    pub lines: Vec<String>,
    /// Why a figure is missing or a probe was set aside.
    pub reasons: Vec<String>,
}

fn phase_word(p: Phase) -> &'static str {
    match p {
        Phase::Released => "released",
        Phase::Held => "held",
    }
}

/// Rule 3. `None` when no probe of the phase is usable.
fn figure(probes: &[&HoldProbe]) -> Option<PhaseFigure> {
    let used: Vec<&&HoldProbe> = probes.iter().filter(|p| p.usable()).collect();
    let n = used.len();
    if n == 0 {
        return None;
    }
    let nf = n as f64;
    let mean = used.iter().map(|p| p.kept[1]).sum::<f64>() / nf;
    let stated = (used.iter().map(|p| p.kept_err[1].powi(2)).sum::<f64>() / nf).sqrt();
    let sd = if n > 1 {
        (used.iter().map(|p| (p.kept[1] - mean).powi(2)).sum::<f64>() / (nf - 1.0)).sqrt()
    } else {
        0.0
    };
    Some(PhaseFigure {
        kept: mean,
        err: sd.max(stated) / nf.sqrt(),
        probes: probes.len(),
        used: n,
    })
}

/// Two decimals when the error allows, three when it is under 0.005.
fn fmt_kept(v: f64, err: f64) -> String {
    if err < 0.005 {
        format!("{v:.3}")
    } else {
        format!("{v:.2}")
    }
}

/// Rule 5: `Ok(seconds)` or `Err(why not)`.
fn settle(held: &[&HoldProbe], held_at: Option<u64>) -> std::result::Result<u32, String> {
    let held_at = held_at.ok_or("the time the hold was applied is not known")?;
    let mut used: Vec<&HoldProbe> = held.iter().copied().filter(|p| p.usable()).collect();
    if used.iter().any(|p| p.at_unix_ms.is_none()) {
        return Err("a held probe carries no time".into());
    }
    used.sort_by_key(|p| p.at_unix_ms);
    let n = used.len();
    let late = &used[n / 2..];
    let level = late.iter().map(|p| p.kept[1]).sum::<f64>() / late.len() as f64;
    let within = |p: &HoldProbe| (p.kept[1] - level).abs() <= 2.0 * p.kept_err[1];
    let from = (0..n)
        .find(|&i| used[i..].iter().all(|p| within(p)))
        .ok_or("no run of held probes holds one level")?;
    if n - from < MIN_USED {
        return Err(format!(
            "only the last held probe agrees with the held level ({level:.3}); the stand may still have been settling"
        ));
    }
    let at = used[from].at_unix_ms.unwrap();
    let ms = at.saturating_sub(held_at);
    let step = SETTLE_STEP_S * 1000;
    let s = ms.div_ceil(step) * SETTLE_STEP_S;
    Ok(u32::try_from(s).unwrap_or(u32::MAX))
}

/// The measurement (the module notes give the rules).
pub fn measure(probes: &[HoldProbe], held_at_unix_ms: Option<u64>) -> HoldMeasure {
    let of = |ph: Phase| -> Vec<&HoldProbe> { probes.iter().filter(|p| p.phase == ph).collect() };
    let (rel, hel) = (of(Phase::Released), of(Phase::Held));
    let released = figure(&rel);
    let held = figure(&hel);
    let mut reasons = Vec::new();
    let mut lines = Vec::new();
    for (ph, list, fig) in [
        (Phase::Released, &rel, &released),
        (Phase::Held, &hel, &held),
    ] {
        let word = phase_word(ph);
        let unusable = list.len() - fig.as_ref().map_or(0, |f| f.used);
        if list.is_empty() {
            reasons.push(format!("no probe was taken with the hold {word}"));
        } else if fig.as_ref().is_none_or(|f| f.used < MIN_USED) {
            reasons.push(format!(
                "with the hold {word} {} of {} probe{} usable ({} needed)",
                list.len() - unusable,
                list.len(),
                if list.len() == 1 { " was" } else { "s were" },
                MIN_USED
            ));
        }
        if unusable > 0 {
            let line = format!(
                "{unusable} of {} probe{} with the hold {word} could not be read (the probe called {} inconclusive) and {} not used",
                list.len(),
                if list.len() == 1 { "" } else { "s" },
                if unusable == 1 { "it" } else { "them" },
                if unusable == 1 { "is" } else { "are" },
            );
            reasons.push(line.clone());
            lines.push(line);
        }
    }
    let enough = |f: &Option<PhaseFigure>| f.as_ref().is_some_and(|f| f.used >= MIN_USED);
    if !(enough(&released) && enough(&held)) {
        lines.insert(
            0,
            format!(
                "What the hold is worth could not be measured: {}",
                reasons
                    .iter()
                    .filter(|r| !r.contains("could not be read"))
                    .cloned()
                    .collect::<Vec<_>>()
                    .join("; ")
            ),
        );
        return HoldMeasure {
            verdict: Verdict::Inconclusive,
            released,
            held,
            difference: None,
            difference_err: None,
            settle_s: None,
            lines,
            reasons,
        };
    }
    let (r, h) = (released.clone().unwrap(), held.clone().unwrap());
    let d = h.kept - r.kept;
    let e = r.err.hypot(h.err);
    let verdict = if d.abs() <= 2.0 * e {
        Verdict::NoDifference
    } else if d > 0.0 {
        Verdict::Helps
    } else {
        Verdict::Worse
    };
    let words = match verdict {
        Verdict::Helps => "the hold helps".to_string(),
        Verdict::Worse => "the stand was less still with it held".to_string(),
        _ => format!("no measurable difference: within +-{:.2}", 2.0 * e),
    };
    lines.insert(
        0,
        format!(
            "Mid-band signal kept: {} +- {} released, {} +- {} held ({} and {} probes): {words}",
            fmt_kept(r.kept, r.err),
            fmt_kept(r.err, r.err),
            fmt_kept(h.kept, h.err),
            fmt_kept(h.err, h.err),
            r.used,
            h.used,
        ),
    );
    let mut settle_s = None;
    if verdict == Verdict::Helps {
        match settle(&hel, held_at_unix_ms) {
            Ok(s) => {
                settle_s = Some(s);
                lines.push(format!(
                    "The stand settles in about {s} s after the hold; offered as its settle time"
                ));
            }
            Err(why) => {
                lines.push(format!(
                    "How long the stand takes to settle could not be read: {why}"
                ));
                reasons.push(format!("settle not resolvable: {why}"));
            }
        }
    }
    HoldMeasure {
        verdict,
        released,
        held,
        difference: Some(d),
        difference_err: Some(e),
        settle_s,
        lines,
        reasons,
    }
}

// ------------------------------------------------------------------ CLI

#[derive(clap::Args, Debug)]
pub struct HoldArgs {
    /// Probe reports (`strehl stillness probe --json`) taken with the hold
    /// released.
    #[arg(long, num_args = 1..)]
    pub released: Vec<PathBuf>,
    /// Probe reports taken with the hold applied.
    #[arg(long, num_args = 1..)]
    pub held: Vec<PathBuf>,
    /// Probes to take here, with the hold released: `<long run>,<short run>`
    /// folder pairs (each run's first complete group).
    #[arg(long, num_args = 1..)]
    pub released_runs: Vec<String>,
    /// ... and with it applied.
    #[arg(long, num_args = 1..)]
    pub held_runs: Vec<String>,
    /// When the hold was applied (Unix ms), for the settle time.
    #[arg(long)]
    pub held_at: Option<u64>,
    /// Write the JSON here.
    #[arg(long, visible_alias = "out")]
    pub json: Option<PathBuf>,
}

/// A probe of two runs' first complete groups, as `strehl stillness probe
/// --long <long run's RAWs> --short <short run's RAWs>` with its defaults.
pub fn probe_runs(pair: &str) -> Result<serde_json::Value> {
    use crate::stillness::{ProbeArgs, run_groups, run_probe};
    let (l, s) = pair
        .split_once(',')
        .with_context(|| format!("{pair}: give <long run>,<short run>"))?;
    let first = |dir: &str| -> Result<Vec<PathBuf>> {
        let groups = run_groups(std::path::Path::new(dir.trim()))?;
        let g = groups
            .first()
            .with_context(|| format!("{dir}: no complete group"))?;
        Ok(g.files.clone())
    };
    #[derive(clap::Parser)]
    struct Wrap {
        #[command(flatten)]
        probe: ProbeArgs,
    }
    let mut argv = vec!["probe".to_string(), "--long".into()];
    argv.extend(first(l)?.iter().map(|p| p.display().to_string()));
    argv.push("--short".into());
    argv.extend(first(s)?.iter().map(|p| p.display().to_string()));
    let w = <Wrap as clap::Parser>::try_parse_from(argv)?;
    let report = run_probe(&w.probe)?;
    Ok(serde_json::to_value(&report)?)
}

pub fn run_hold(args: &HoldArgs) -> Result<HoldMeasure> {
    let mut probes = Vec::new();
    for (phase, files, runs) in [
        (Phase::Released, &args.released, &args.released_runs),
        (Phase::Held, &args.held, &args.held_runs),
    ] {
        for f in files {
            let text =
                std::fs::read_to_string(f).with_context(|| format!("read {}", f.display()))?;
            let v: serde_json::Value =
                serde_json::from_str(&text).with_context(|| format!("parse {}", f.display()))?;
            probes.push(
                HoldProbe::from_report(phase, &v)
                    .with_context(|| format!("{}: not a stillness probe report", f.display()))?,
            );
        }
        for pair in runs {
            let v = probe_runs(pair)?;
            probes.push(HoldProbe::from_report(phase, &v).context("probe report")?);
        }
    }
    ensure!(
        !probes.is_empty(),
        "give probes with --released/--held or --released-runs/--held-runs"
    );
    Ok(measure(&probes, args.held_at))
}

#[cfg(test)]
#[path = "stillness-hold-tests.rs"]
mod tests;
