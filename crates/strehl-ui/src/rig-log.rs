//! The rig log (X17 of survey 2, section 11.3): quality across stacks,
//! before and after a change to the bench.
//!
//! The owner is changing the stand, the light and the rail; each change is an
//! experiment on the rig, and every stack already carries measurements that
//! score it. This module joins them, one point per stack with a capture
//! journal:
//!
//! - from the journal (`run-events.rs`): when it ran, its setup, retakes per
//!   plane and planes per minute;
//! - from its newest saved render's record (`run-record.rs`): the members'
//!   stillness by tier (I6), the in-focus census's placement error and the
//!   held-out alignment error.
//!
//! **What is comparable.** A number is compared only with the same number
//! from stacks of the same setup, as each metric defines it
//! ([`Metric::key`]): stillness by tier and shutter (a base member averages
//! its exposure, a highlight member is a frozen sample), retakes only with
//! error correction on, planes per minute only with the same exposures and
//! error correction. Placement errors depend on the subject and the
//! magnification as well, and the log says so. Drift per minute is not
//! recorded by today's stacks (it needs twin or sentinel planes) and is shown
//! as not measured, never as zero.
//!
//! The hand entries ("2026-12-12: rigid frame") are kept in `rig-log.json`
//! beside the catalog. A comparison around an entry takes the medians of up
//! to [`SIDE`] stacks on each side, per setup, and refuses a side with fewer
//! than [`MIN_SIDE`]. No significance test is made; the counts are shown.
use crate::run_events::CaptureRecord;
use crate::run_record::RunRecord;
use anyhow::Result;
use serde::{Deserialize, Serialize};
use std::io::Write;
use std::path::{Path, PathBuf};

pub(crate) const FILE_NAME: &str = "rig-log.json";
const FORMAT: u32 = 1;
/// Stacks per side of a comparison.
pub(crate) const SIDE: usize = 5;
/// Fewer than this on either side: not compared.
pub(crate) const MIN_SIDE: usize = 2;

/// An owner's note of a change to the rig, at a time.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub(crate) struct RigEntry {
    /// Unix seconds.
    pub unix: u64,
    pub text: String,
}

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Stored {
    format: u32,
    #[serde(default)]
    entries: Vec<RigEntry>,
}

pub(crate) fn path_beside(catalog: &Path) -> Option<PathBuf> {
    catalog.parent().map(|dir| dir.join(FILE_NAME))
}

/// The entries in `path`, oldest first; none when it is missing.
pub(crate) fn load(path: &Path) -> Result<Vec<RigEntry>> {
    if !path.is_file() {
        return Ok(Vec::new());
    }
    let file = std::fs::File::open(path)?;
    anyhow::ensure!(
        file.metadata()?.len() <= 4 << 20,
        "the rig log is too large"
    );
    let stored: Stored = serde_json::from_reader(std::io::BufReader::new(file))?;
    anyhow::ensure!(stored.format == FORMAT, "rig log format {}", stored.format);
    let mut entries = stored.entries;
    entries.sort_by_key(|e| e.unix);
    Ok(entries)
}

pub(crate) fn save(path: &Path, entries: &[RigEntry]) -> Result<()> {
    let bytes = serde_json::to_vec_pretty(&Stored {
        format: FORMAT,
        entries: entries.to_vec(),
    })?;
    let temporary = path.with_extension("json.tmp");
    {
        let mut file = std::fs::File::create(&temporary)?;
        file.write_all(&bytes)?;
        file.sync_all()?;
    }
    std::fs::rename(&temporary, path)?;
    Ok(())
}

/// What a stack was captured with, as far as its journal says.
#[derive(Clone, Debug, Default, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub(crate) struct Setup {
    pub camera: String,
    pub lens: Option<String>,
    /// Shots per plane (4 for pixel shift).
    pub shots: usize,
    /// f-number times ten.
    pub aperture: Option<u32>,
    pub base_shutter: Option<String>,
    pub highlight_shutter: Option<String>,
    pub error_correction: bool,
}

impl Setup {
    pub(crate) fn of(capture: &CaptureRecord) -> Self {
        let shutter = |name: &str| {
            capture
                .tiers
                .iter()
                .find(|t| t.name == name)
                .and_then(|t| t.shutter.clone())
        };
        Self {
            camera: capture.camera.clone().unwrap_or_default(),
            lens: capture.lens.clone(),
            shots: capture.shots,
            aperture: capture.aperture.map(|f| (f * 10.0).round() as u32),
            base_shutter: shutter("base"),
            // Sentinel groups (V3) are not a highlight tier.
            highlight_shutter: shutter("highlight"),
            error_correction: capture.error_correction == Some(true),
        }
    }

    fn aperture_text(&self) -> String {
        self.aperture
            .map_or_else(|| "f/?".to_owned(), |a| format!("f/{}", a as f32 / 10.0))
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub(crate) enum Metric {
    BaseStillness,
    HighlightStillness,
    Retakes,
    Census,
    HeldOut,
    PlanesPerMinute,
    Drift,
}

impl Metric {
    pub(crate) const ALL: [Metric; 7] = [
        Metric::BaseStillness,
        Metric::HighlightStillness,
        Metric::Retakes,
        Metric::Census,
        Metric::HeldOut,
        Metric::PlanesPerMinute,
        Metric::Drift,
    ];

    pub(crate) fn title(self) -> &'static str {
        match self {
            Metric::BaseStillness => "Members' agreement, base groups",
            Metric::HighlightStillness => "Members' agreement, highlight groups",
            Metric::Retakes => "Retakes per plane",
            Metric::Census => "In-focus placement (census, span 4)",
            Metric::HeldOut => "Held-out alignment error",
            Metric::PlanesPerMinute => "Planes per minute",
            Metric::Drift => "Drift per minute",
        }
    }

    pub(crate) fn unit(self) -> &'static str {
        match self {
            Metric::BaseStillness | Metric::HighlightStillness => "px rms",
            Metric::Retakes => "per plane",
            Metric::Census | Metric::HeldOut => "plane px",
            Metric::PlanesPerMinute => "a minute",
            Metric::Drift => "px a minute",
        }
    }

    /// Lower is better (the chart's direction is said, not coloured).
    pub(crate) fn lower_is_better(self) -> bool {
        !matches!(self, Metric::PlanesPerMinute)
    }

    /// How the number is read, and what it may be compared with.
    pub(crate) fn caution(self) -> &'static str {
        match self {
            Metric::BaseStillness => {
                "I6 from the render: members 2-4 against their mean placement, across and down \
                 combined. Compared only at the same base shutter: a base member averages its \
                 exposure."
            }
            Metric::HighlightStillness => {
                "I6 from the render: frozen samples 0.75 s apart. Compared only at the same \
                 highlight shutter."
            }
            Metric::Retakes => {
                "From the capture's journal. Compared only between captures with error \
                 correction on; without it nothing is retaken."
            }
            Metric::Census => {
                "The render's in-focus census. Depends on the subject and magnification too: \
                 compared at the same camera, shots, lens and aperture, still with care."
            }
            Metric::HeldOut => {
                "The render's held-out corner error, when measured. Depends on the subject too."
            }
            Metric::PlanesPerMinute => {
                "From the capture's journal. Compared only with the same exposures and error \
                 correction."
            }
            Metric::Drift => {
                "Not recorded by these stacks: drift needs the same position photographed again \
                 later (twin or sentinel planes)."
            }
        }
    }

    /// The setup a value is compared within; `None`: this stack's value is
    /// not comparable at all (retakes without error correction).
    pub(crate) fn key(self, setup: &Setup) -> Option<String> {
        let base = format!("{} \u{b7} {} shots", setup.camera, setup.shots);
        Some(match self {
            Metric::BaseStillness => format!(
                "{base} \u{b7} base {}",
                setup.base_shutter.as_deref().unwrap_or("?")
            ),
            Metric::HighlightStillness => format!(
                "{base} \u{b7} highlight {}",
                setup.highlight_shutter.as_deref()?
            ),
            Metric::Retakes => {
                if !setup.error_correction {
                    return None;
                }
                format!("{base} \u{b7} error correction on")
            }
            Metric::Census => format!(
                "{base} \u{b7} {} \u{b7} {}",
                setup.lens.as_deref().unwrap_or("lens unknown"),
                setup.aperture_text()
            ),
            Metric::HeldOut => base,
            Metric::PlanesPerMinute => format!(
                "{base} \u{b7} base {}{} \u{b7} error correction {}",
                setup.base_shutter.as_deref().unwrap_or("?"),
                setup
                    .highlight_shutter
                    .as_deref()
                    .map_or_else(String::new, |s| format!(" + {s}")),
                if setup.error_correction { "on" } else { "off" }
            ),
            Metric::Drift => return None,
        })
    }
}

/// One stack's measurements.
#[derive(Clone, Debug, PartialEq)]
pub(crate) struct RigPoint {
    pub stack: u64,
    /// "Subject · stack".
    pub name: String,
    /// The capture's start, Unix seconds.
    pub unix: u64,
    pub setup: Setup,
    pub planes: usize,
    pub retakes: usize,
    pub planes_per_minute: Option<f64>,
    /// From the newest saved render, when its record is kept.
    pub record: Option<RecordFigures>,
}

/// The render figures a point carries.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub(crate) struct RecordFigures {
    pub base: Option<f64>,
    pub highlight: Option<f64>,
    pub census: Option<f64>,
    pub held_out: Option<f64>,
}

impl RecordFigures {
    pub(crate) fn of(record: &RunRecord) -> Self {
        let rms = |s: &crate::run_record::Stillness| {
            ((f64::from(s.across).powi(2) + f64::from(s.down).powi(2)) / 2.0).sqrt()
        };
        let f = &record.figures;
        Self {
            base: f.base_stillness.as_ref().map(rms),
            highlight: f.highlight_stillness.as_ref().map(rms),
            census: f.census_px.map(f64::from),
            held_out: f.held_out_px.map(f64::from),
        }
    }
}

impl RigPoint {
    pub(crate) fn value(&self, metric: Metric) -> Option<f64> {
        let r = self.record.as_ref();
        match metric {
            Metric::BaseStillness => r?.base,
            Metric::HighlightStillness => r?.highlight,
            Metric::Retakes => (self.setup.error_correction && self.planes > 0)
                .then(|| self.retakes as f64 / self.planes as f64),
            Metric::Census => r?.census,
            Metric::HeldOut => r?.held_out,
            Metric::PlanesPerMinute => self.planes_per_minute,
            Metric::Drift => None,
        }
    }
}

/// One side of a comparison.
#[derive(Clone, Debug, PartialEq)]
pub(crate) struct Side {
    pub n: usize,
    pub median: f64,
    pub min: f64,
    pub max: f64,
}

/// A metric's comparison around an entry, within one setup.
#[derive(Clone, Debug, PartialEq)]
pub(crate) struct Comparison {
    pub metric: Metric,
    pub key: String,
    pub before: Option<Side>,
    pub after: Option<Side>,
}

impl Comparison {
    /// Both sides have at least [`MIN_SIDE`] stacks.
    pub(crate) fn comparable(&self) -> bool {
        self.before.as_ref().is_some_and(|s| s.n >= MIN_SIDE)
            && self.after.as_ref().is_some_and(|s| s.n >= MIN_SIDE)
    }

    /// "0.057 -> 0.041 px rms (5 and 3 stacks; ranges 0.05-0.06, 0.04-0.05)",
    /// or what is missing.
    pub(crate) fn words(&self) -> String {
        let side = |s: &Option<Side>| s.as_ref().map_or(0, |s| s.n);
        if !self.comparable() {
            return format!(
                "not compared: {} before, {} after (at least {MIN_SIDE} each)",
                plural_stacks(side(&self.before)),
                plural_stacks(side(&self.after)),
            );
        }
        let (b, a) = (self.before.as_ref().unwrap(), self.after.as_ref().unwrap());
        format!(
            "{} \u{2192} {} {} (medians of {} and {}; ranges {}\u{2013}{} and {}\u{2013}{})",
            number(b.median),
            number(a.median),
            self.metric.unit(),
            plural_stacks(b.n),
            plural_stacks(a.n),
            number(b.min),
            number(b.max),
            number(a.min),
            number(a.max),
        )
    }
}

fn plural_stacks(n: usize) -> String {
    format!("{n} {}", if n == 1 { "stack" } else { "stacks" })
}

/// Three significant figures, never scientific.
pub(crate) fn number(v: f64) -> String {
    if v == 0.0 {
        return "0".into();
    }
    let digits = (2 - v.abs().log10().floor() as i32).clamp(0, 4) as usize;
    format!("{v:.digits$}")
}

fn side_of(values: &mut [f64]) -> Option<Side> {
    if values.is_empty() {
        return None;
    }
    values.sort_by(f64::total_cmp);
    let n = values.len();
    let median = if n % 2 == 1 {
        values[n / 2]
    } else {
        (values[n / 2 - 1] + values[n / 2]) / 2.0
    };
    Some(Side {
        n,
        median,
        min: values[0],
        max: values[n - 1],
    })
}

/// Every metric's comparisons around `at` (Unix seconds): per setup, the
/// [`SIDE`] stacks nearest before and after. Setups with stacks on one side
/// only are listed with what is missing.
pub(crate) fn compare(points: &[RigPoint], at: u64) -> Vec<Comparison> {
    let mut out = Vec::new();
    for metric in Metric::ALL {
        let mut keys: Vec<String> = points
            .iter()
            .filter(|p| p.value(metric).is_some())
            .filter_map(|p| metric.key(&p.setup))
            .collect();
        keys.sort();
        keys.dedup();
        for key in keys {
            let mut of_key: Vec<(u64, f64)> = points
                .iter()
                .filter(|p| metric.key(&p.setup).as_deref() == Some(key.as_str()))
                .filter_map(|p| Some((p.unix, p.value(metric)?)))
                .collect();
            of_key.sort_by_key(|(t, _)| *t);
            let mut before: Vec<f64> = of_key
                .iter()
                .filter(|(t, _)| *t < at)
                .rev()
                .take(SIDE)
                .map(|(_, v)| *v)
                .collect();
            let mut after: Vec<f64> = of_key
                .iter()
                .filter(|(t, _)| *t >= at)
                .take(SIDE)
                .map(|(_, v)| *v)
                .collect();
            out.push(Comparison {
                metric,
                key,
                before: side_of(&mut before),
                after: side_of(&mut after),
            });
        }
    }
    out
}

#[cfg(test)]
#[path = "rig-log-tests.rs"]
mod tests;
