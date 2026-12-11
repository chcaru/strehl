//! `strehl lamp-check <folder>`: the lamp's steadiness from a series of
//! identical frames (frontier item C5, step 1,
//! `docs/proposals/2026-12-image-quality-frontier/capture.md`).
//!
//! Each frame's level is the mean of its whole active area over black (all
//! four CFA sites pooled); the series is divided by its median. The report
//! gives the rms of that ratio, the largest step between neighbouring
//! frames (and where), and the trend over the series. Over [`STEADY_RMS`]
//! the lamp is not steady. No warm-up time is assumed: on the night of
//! 2026-12-10 the same 25 minutes after a switch-on read 1.9 % once and
//! 0.18 % once.
//!
//! The frames come from a capture's journal (`events.jsonl`: member 1 of
//! each group, in recording order, at the exposure most of them share), or,
//! for frames taken by hand into a folder with no journal, from every RAW
//! file in it in name order. Frames whose headers state different shutters,
//! ISOs or apertures are reported as such and the lamp is not judged.
//! Read-only over the folder.

use anyhow::{Context, Result, bail, ensure};
use rayon::prelude::*;
use serde::Serialize;
use std::path::{Path, PathBuf};

/// Over this rms (a fraction of the level) the lamp is not steady (C5:
/// settled 0.10 to 0.3 %, unsettled 1 to 2.6 %, MEASURED 2026-12-10).
pub const STEADY_RMS: f64 = 0.005;
/// Frames the desktop's check takes: twenty identical single RAWs (about
/// 40 s at 0.4 s).
pub const FRAMES: usize = 20;
/// Fewer frames than this give no steadiness.
pub const MIN_FRAMES: usize = 3;

#[derive(clap::Args, Debug)]
pub struct LampCheckArgs {
    /// A capture folder (its journal lists the frames), or a folder of
    /// identical frames taken by hand (every RAW file, in name order).
    pub dir: PathBuf,
    /// Write the report JSON to this file (outside the capture folder).
    #[arg(long, visible_alias = "out")]
    pub json: Option<PathBuf>,
    /// Print the report JSON on stdout (the summary goes to stderr).
    #[arg(long)]
    pub print_json: bool,
    /// Use at most this many frames, the first ones (default: all).
    #[arg(long)]
    pub frames: Option<usize>,
    /// Frames decoded at once.
    #[arg(long, default_value_t = 4)]
    pub decodes: usize,
}

/// The steadiness of a series of levels, each relative to the series'
/// median.
#[derive(Clone, Debug, PartialEq, Serialize)]
pub struct Steadiness {
    pub frames: usize,
    /// Standard deviation of level / median (a fraction: 0.004 is 0.4 %).
    pub rms: f64,
    pub min: f64,
    pub max: f64,
    /// The largest |level[i] - level[i - 1]| (relative), and `i`: the frame
    /// (0-based) the step leads into.
    pub largest_step: f64,
    pub largest_step_at: usize,
    /// The rms of the neighbour steps.
    pub step_rms: f64,
    /// The least-squares line's change from the first frame to the last
    /// (relative; signed: a lamp brightening reads positive).
    pub trend: f64,
    /// `rms <= STEADY_RMS`.
    pub steady: bool,
    pub threshold: f64,
}

/// [`Steadiness`] of `levels` (any positive unit); `None` with fewer than
/// [`MIN_FRAMES`] or a level that is not positive and finite.
pub fn steadiness(levels: &[f64]) -> Option<Steadiness> {
    let n = levels.len();
    if n < MIN_FRAMES || levels.iter().any(|v| !(v.is_finite() && *v > 0.0)) {
        return None;
    }
    let mut sorted = levels.to_vec();
    sorted.sort_by(f64::total_cmp);
    let median = if n % 2 == 1 {
        sorted[n / 2]
    } else {
        0.5 * (sorted[n / 2 - 1] + sorted[n / 2])
    };
    let rel: Vec<f64> = levels.iter().map(|v| v / median).collect();
    let mean = rel.iter().sum::<f64>() / n as f64;
    let rms = (rel.iter().map(|r| (r - mean).powi(2)).sum::<f64>() / n as f64).sqrt();
    let steps: Vec<f64> = rel.windows(2).map(|w| w[1] - w[0]).collect();
    let (at, largest) = steps
        .iter()
        .enumerate()
        .map(|(i, d)| (i + 1, d.abs()))
        .fold((1, -1.0), |a, b| if b.1 > a.1 { b } else { a });
    let step_mean = steps.iter().sum::<f64>() / steps.len() as f64;
    let step_rms =
        (steps.iter().map(|d| (d - step_mean).powi(2)).sum::<f64>() / steps.len() as f64).sqrt();
    // Least squares over the frame index.
    let xm = (n - 1) as f64 / 2.0;
    let sxx: f64 = (0..n).map(|i| (i as f64 - xm).powi(2)).sum();
    let sxy: f64 = rel
        .iter()
        .enumerate()
        .map(|(i, r)| (i as f64 - xm) * (r - mean))
        .sum();
    let slope = sxy / sxx;
    Some(Steadiness {
        frames: n,
        rms,
        min: rel.iter().copied().fold(f64::INFINITY, f64::min),
        max: rel.iter().copied().fold(f64::NEG_INFINITY, f64::max),
        largest_step: largest,
        largest_step_at: at,
        step_rms,
        trend: slope * (n - 1) as f64,
        steady: rms <= STEADY_RMS,
        threshold: STEADY_RMS,
    })
}

impl Steadiness {
    /// One line for a report: "Lamp steady to 0.04 % rms over 20 frames
    /// (largest step 0.08 %, trend +0.01 %)", or that it is not steady.
    pub fn line(&self) -> String {
        let pct = |x: f64| format!("{:.2} %", 100.0 * x);
        let detail = format!(
            "largest step {} into frame {}, trend {:+.2} %",
            pct(self.largest_step),
            self.largest_step_at + 1,
            100.0 * self.trend
        );
        if self.steady {
            format!(
                "Lamp steady to {} rms over {} frames ({detail})",
                pct(self.rms),
                self.frames
            )
        } else {
            format!(
                "The lamp is not steady: {} rms over {} frames, over the {} limit ({detail})",
                pct(self.rms),
                self.frames,
                pct(self.threshold)
            )
        }
    }
}

/// One frame of the check.
#[derive(Clone, Debug, PartialEq, Serialize)]
pub struct FrameLevel {
    pub name: String,
    /// Mean over black of the whole active area, DN.
    pub level: f64,
    /// Over the series' median.
    pub relative: f64,
}

#[derive(Clone, Debug, PartialEq, Serialize)]
pub struct LampReport {
    pub dir: PathBuf,
    /// "journal" or "folder" (frames taken by hand).
    pub source: &'static str,
    /// The commanded shutter code the frames share, when the journal says.
    pub shutter: Option<u64>,
    /// Frames the journal lists at another exposure, left out.
    pub other_exposures: usize,
    pub frames: Vec<FrameLevel>,
    pub steadiness: Steadiness,
    pub summary: String,
}

/// The whole active area's mean over black, DN.
pub fn frame_level(f: &strehl_raw::Frame) -> f64 {
    let black = f64::from(f.levels.black);
    let mut sum = 0u64;
    for y in 0..f.active.height {
        sum += f.active_row(y).iter().map(|&v| u64::from(v)).sum::<u64>();
    }
    sum as f64 / f.active.pixels().max(1) as f64 - black
}

/// A frame's exposure as its EXIF header writes it (shutter seconds, ISO,
/// f-number); `None` where it does not say.
#[derive(Clone, Copy, Debug, PartialEq, Serialize)]
pub struct Exposure {
    pub shutter_s: Option<f32>,
    pub iso: Option<u32>,
    pub f_number: Option<f32>,
}

impl Exposure {
    /// The header's exposure of `path` (any TIFF-based RAW, also inside an
    /// archive); `None` when it cannot be read or says nothing.
    pub fn of(path: &Path) -> Option<Self> {
        let id = strehl_raw::identity::identity(path);
        let e = Self {
            shutter_s: id.exposure_time_s,
            iso: id.iso,
            f_number: id.f_number,
        };
        (e.shutter_s.is_some() || e.iso.is_some() || e.f_number.is_some()).then_some(e)
    }
    /// The two differ in a field both state.
    fn differs(&self, o: &Self) -> bool {
        let close = |a: Option<f32>, b: Option<f32>| match (a, b) {
            (Some(x), Some(y)) => (x - y).abs() <= 1e-4 * x.abs().max(y.abs()),
            _ => true,
        };
        !close(self.shutter_s, o.shutter_s)
            || !close(self.f_number, o.f_number)
            || matches!((self.iso, o.iso), (Some(a), Some(b)) if a != b)
    }
    fn label(&self) -> String {
        let mut parts = Vec::new();
        if let Some(t) = self.shutter_s {
            parts.push(if t < 1.0 {
                format!("1/{:.0} s", 1.0 / t)
            } else {
                format!("{t} s")
            });
        }
        if let Some(iso) = self.iso {
            parts.push(format!("ISO {iso}"));
        }
        if let Some(f) = self.f_number {
            parts.push(format!("f/{f:.1}"));
        }
        parts.join(" ")
    }
}

/// When the frames' headers say they are not one exposure, the sentence
/// that says so (the check then judges nothing); `None` when every frame
/// that states its exposure states the same one.
pub fn mixed_exposures(exposures: &[Option<Exposure>]) -> Option<String> {
    let mut groups: Vec<(Exposure, usize)> = Vec::new();
    for e in exposures.iter().flatten() {
        match groups.iter_mut().find(|g| !g.0.differs(e)) {
            Some(g) => g.1 += 1,
            None => groups.push((*e, 1)),
        }
    }
    (groups.len() > 1).then(|| {
        let list: Vec<String> = groups
            .iter()
            .map(|(e, n)| format!("{n} at {}", e.label()))
            .collect();
        format!(
            "The frames are not one exposure ({}): the lamp check compares identical frames. Take them at one shutter, ISO and aperture",
            list.join(", ")
        )
    })
}

/// A name's sort key: runs of digits compare as numbers ("b-2" before
/// "b-10").
fn natural_key(name: &str) -> Vec<(String, u64)> {
    let mut out = Vec::new();
    let mut text = String::new();
    let mut digits = String::new();
    for ch in name.chars() {
        if ch.is_ascii_digit() {
            digits.push(ch);
        } else {
            if !digits.is_empty() {
                out.push((
                    std::mem::take(&mut text),
                    digits.parse().unwrap_or(u64::MAX),
                ));
                digits.clear();
            }
            text.push(ch.to_ascii_lowercase());
        }
    }
    out.push((text, digits.parse().unwrap_or(0)));
    out
}

/// The frames to read, (name, path) in order; where they came from
/// ("journal" or "folder"); the shutter they share; the count left out at
/// other exposures.
pub type Frames = (Vec<(String, PathBuf)>, &'static str, Option<u64>, usize);

/// The frames of `dir` ([`Frames`]).
pub fn frames_of(dir: &Path) -> Result<Frames> {
    if dir.join("events.jsonl").is_file() {
        let groups = crate::pixel_shift_cmd::all_groups(dir)?;
        let firsts: Vec<(Option<u64>, &crate::pixel_shift_cmd::BoundFile)> = groups
            .iter()
            .filter_map(|g| g.files.first().map(|f| (g.shutter, f)))
            .filter(|(_, f)| f.path.is_file())
            .collect();
        // The exposure most frames share (the first such on a tie).
        let mut counts: Vec<(Option<u64>, usize)> = Vec::new();
        for (s, _) in &firsts {
            match counts.iter_mut().find(|c| c.0 == *s) {
                Some(c) => c.1 += 1,
                None => counts.push((*s, 1)),
            }
        }
        let shutter = counts
            .iter()
            .fold(None::<(Option<u64>, usize)>, |a, c| match a {
                Some(b) if b.1 >= c.1 => Some(b),
                _ => Some(*c),
            })
            .and_then(|c| c.0);
        let chosen: Vec<(String, PathBuf)> = firsts
            .iter()
            .filter(|(s, _)| *s == shutter)
            .map(|(_, f)| (f.name.clone(), f.path.clone()))
            .collect();
        let others = firsts.len() - chosen.len();
        return Ok((chosen, "journal", shutter, others));
    }
    let mut files: Vec<(String, PathBuf)> = std::fs::read_dir(dir)
        .with_context(|| format!("read {}", dir.display()))?
        .filter_map(|e| e.ok().map(|e| e.path()))
        .filter(|p| p.is_file() && strehl_raw::is_raw_path(p))
        .map(|p| {
            (
                p.file_name()
                    .map_or_else(String::new, |n| n.to_string_lossy().into_owned()),
                p,
            )
        })
        .collect();
    files.sort_by_key(|a| natural_key(&a.0));
    Ok((files, "folder", None, 0))
}

/// Reads the frames of `dir` (at most `limit`) and measures them.
pub fn measure_folder(dir: &Path, limit: Option<usize>, decodes: usize) -> Result<LampReport> {
    let (mut frames, source, shutter, other_exposures) = frames_of(dir)?;
    if let Some(n) = limit {
        frames.truncate(n);
    }
    ensure!(
        frames.len() >= MIN_FRAMES,
        "{} holds {} usable frame(s); the lamp check needs at least {MIN_FRAMES} identical ones",
        dir.display(),
        frames.len()
    );
    let pool = rayon::ThreadPoolBuilder::new()
        .num_threads(decodes.max(1))
        .build()?;
    // Frames that are not one exposure say nothing about the lamp: their
    // headers are read first, and a mix is reported instead of a judgement.
    let exposures: Vec<Option<Exposure>> =
        pool.install(|| frames.par_iter().map(|(_, p)| Exposure::of(p)).collect());
    if let Some(why) = mixed_exposures(&exposures) {
        bail!("{why} ({})", dir.display());
    }
    let levels: Vec<f64> = pool.install(|| {
        frames
            .par_iter()
            .map(|(_, p)| -> Result<f64> {
                let f = strehl_raw::decode(p).with_context(|| p.display().to_string())?;
                Ok(frame_level(&f))
            })
            .collect::<Result<_>>()
    })?;
    let Some(steadiness) = steadiness(&levels) else {
        bail!("a frame of {} reads no light over black", dir.display());
    };
    let median = {
        let mut s = levels.clone();
        s.sort_by(f64::total_cmp);
        let n = s.len();
        if n % 2 == 1 {
            s[n / 2]
        } else {
            0.5 * (s[n / 2 - 1] + s[n / 2])
        }
    };
    let summary = steadiness.line();
    Ok(LampReport {
        dir: dir.to_path_buf(),
        source,
        shutter,
        other_exposures,
        frames: frames
            .iter()
            .zip(&levels)
            .map(|((name, _), &level)| FrameLevel {
                name: name.clone(),
                level,
                relative: level / median,
            })
            .collect(),
        steadiness,
        summary,
    })
}

pub fn run(args: &LampCheckArgs) -> Result<()> {
    if let Some(out) = &args.json {
        let canon = |p: &Path| std::fs::canonicalize(p).unwrap_or_else(|_| p.to_path_buf());
        let parent = out.parent().filter(|p| !p.as_os_str().is_empty());
        let target = parent.map_or_else(|| canon(Path::new(".")), canon);
        ensure!(
            !target.starts_with(canon(&args.dir)),
            "{} is inside the capture folder; capture folders are read-only",
            out.display()
        );
    }
    let report = measure_folder(&args.dir, args.frames, args.decodes)?;
    eprintln!("{}", report.summary);
    if report.other_exposures > 0 {
        eprintln!(
            "  {} frame(s) at another exposure left out",
            report.other_exposures
        );
    }
    let text = serde_json::to_string_pretty(&report)?;
    if let Some(out) = &args.json {
        std::fs::write(out, &text).with_context(|| format!("write {}", out.display()))?;
    }
    if args.print_json {
        println!("{text}");
    }
    Ok(())
}

#[cfg(test)]
#[path = "lamp-check-cmd-tests.rs"]
mod tests;
