//! A bounded observer for the engine's real log, not a timer-based progress model.
//!
//! Unknown lines never advance a stage. Current engines opt into explicit frame
//! events. Older engines' merge remains indeterminate until its final summary.
//! Alignment counts are completed reads, pyramid preparations and pair attempts;
//! global solving has named phases, without an invented within-solve percentage.

use std::collections::{BTreeMap, BTreeSet, VecDeque};

#[path = "pipeline-view.rs"]
mod view;
pub(crate) use view::ViewProgress;

#[path = "pipeline-confidence.rs"]
mod confidence;
#[path = "pipeline-diagnostics.rs"]
mod diagnostics;
#[path = "pipeline-live-preview.rs"]
mod live_preview;
pub use confidence::ConfidenceProgress;
pub use diagnostics::{
    BandWork, DiagnosticKind, DiagnosticScale, DiagnosticScope, DiagnosticSurface,
    MergeFrameObservation, MergeStep, RenderStep, SampledMaskHistory, WorkState,
};
#[allow(
    unused_imports,
    reason = "the Stack station (plan P3) reads plane shares"
)]
pub use diagnostics::{PlaneShare, ShareSource};

const MAX_LINE_BYTES: usize = 512 * 1024;
const MAX_EVENTS: usize = 32;
const MAX_FRAME_OBSERVATIONS: usize = 65_536;
const MAX_ALIGNMENT_OBSERVATIONS: usize = 512;
const MAX_ALIGNMENT_EDGE_OBSERVATIONS: usize = 65_536;
pub(crate) const LOG_GAP: &str = "\nLive output skipped ahead; the complete log is saved.\n";

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) struct FringePreviewProgress {
    pub(crate) completed: usize,
    pub(crate) total: usize,
    pub(crate) finished: bool,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) struct SourceRepairProgress {
    pub region: usize,
    pub regions: usize,
    pub first: usize,
    pub last: usize,
    pub current: usize,
    pub completed: usize,
    pub accepted: usize,
    pub finished: bool,
}

#[cfg(test)]
#[path = "pipeline-engine-contract-tests.rs"]
mod engine_contract_tests;
#[cfg(test)]
#[path = "pipeline-history-tests.rs"]
mod history_tests;

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, PartialOrd, Ord)]
pub enum Stage {
    #[default]
    Preparing,
    Alignment,
    Merge,
    Rendering,
    Complete,
    Failed,
    Cancelled,
}

impl Stage {
    pub const ALL: [Self; 4] = [
        Self::Preparing,
        Self::Alignment,
        Self::Merge,
        Self::Rendering,
    ];

    pub fn title(self) -> &'static str {
        match self {
            Self::Preparing => "Read capture",
            Self::Alignment => "Align frames",
            Self::Merge => "Build the stack",
            Self::Rendering => "Render & save",
            Self::Complete => "Stack complete",
            Self::Failed => "Stopped with an error",
            Self::Cancelled => "Stack cancelled",
        }
    }

    pub fn description(self) -> &'static str {
        match self {
            Self::Preparing => "Read the RAW capture and resolve its sensor noise model.",
            Self::Alignment => "Fit frame placements and find the area shared by the stack.",
            Self::Merge => {
                "Gather RAW samples and blend detail at each Laplacian scale, averaging below the noise gate."
            }
            Self::Rendering => {
                "Reconstruct colour, apply the viewing tone, and write the 16-bit TIFF."
            }
            Self::Complete => "The TIFF has been checked and saved.",
            Self::Failed => "The engine stopped. Open the saved log for its full explanation.",
            Self::Cancelled => "The owned render process has stopped.",
        }
    }
}

#[derive(Clone, Debug)]
pub struct PipelineEvent {
    pub stage: Stage,
    pub detail: String,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum FrameObservation {
    Started,
    Processed,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub enum AlignmentPhase {
    Cache,
    Planes,
    Pyramids,
    Pairs,
    CycleCheck,
    Solve,
    Validate,
    Complete,
    Bypassed,
}

impl AlignmentPhase {
    pub fn title(self) -> &'static str {
        match self {
            Self::Cache => "Load saved alignment",
            Self::Planes => "Read alignment frames",
            Self::Pyramids => "Prepare image scales",
            Self::Pairs => "Compare frame pairs",
            Self::CycleCheck => "Check graph consistency",
            Self::Solve => "Place frames together",
            Self::Validate => "Check held-out pairs",
            Self::Complete => "Alignment ready",
            Self::Bypassed => "Alignment bypassed",
        }
    }
}

/// An individual result is known only when the published cumulative delta
/// identifies every result in that interval. Mixed sampled gaps stay unknown.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum AlignmentOutcome {
    Accepted,
    Refused,
    Unknown,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct AlignmentEdgeObservation {
    pub pair: [usize; 2],
    pub outcome: AlignmentOutcome,
    pub completed: usize,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct MemoryPlan {
    pub chunks: usize,
    pub frame_workers: usize,
    pub retained_accumulators: usize,
    pub scratch_accumulators: usize,
    pub threads: usize,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum CoveragePlan {
    Whole,
    Scaled(f32),
    Cropped {
        width: usize,
        height: usize,
        x: usize,
        y: usize,
        grid_width: usize,
        grid_height: usize,
    },
    Uncovered,
}

/// The engine's optical restoration of the finished stack, as it reported
/// it (`STREHL_UI_PROGRESS event=optical-restore`).
#[derive(Clone, Debug, PartialEq)]
pub(crate) enum OpticalRestore {
    /// Restored with the cutoff fitted on this stack (green, cycles/px).
    Measured { cutoff: f32 },
    /// Restored with another capture's stored fit, because this stack's own
    /// fit failed.
    Stored {
        cutoff: f32,
        from: String,
        from_focus: f32,
        focus: f32,
        /// The engine's `why=` token, when it gave one (hunt log Q25).
        why: Option<String>,
        /// Which stored fit, `<origin> <build> <recorded ms>`, from the
        /// engine's `fit_*` tokens when it gave them (hunt log Q60).
        fit: Option<String>,
    },
    /// Restored with a cutoff given by the operator's environment.
    Given { cutoff: f32 },
    /// Not restored, with the engine's reason (one token) and, when the
    /// engine gave them (lane restore-short, `STREHL_RESTORE_SAY_WHY=on`),
    /// the owner's plain words (`plain=`), shown in place of the reason.
    Off {
        reason: String,
        plain: Option<String>,
    },
}

impl OpticalRestore {
    fn parse<'a>(field: &impl Fn(&str) -> Option<&'a str>) -> Option<Self> {
        let number = |name: &str| {
            field(name)
                .and_then(|v| v.parse::<f32>().ok())
                .filter(|v| v.is_finite())
        };
        match field("state")? {
            "measured" => Some(Self::Measured {
                cutoff: number("cutoff")?,
            }),
            "given" => Some(Self::Given {
                cutoff: number("cutoff")?,
            }),
            "stored" => Some(Self::Stored {
                cutoff: number("cutoff")?,
                from: field("from")?.chars().take(80).collect(),
                from_focus: number("from_focus")?,
                focus: number("focus")?,
                why: field("why").map(|w| w.chars().take(40).collect()),
                fit: match (
                    field("fit_origin"),
                    field("fit_build"),
                    field("fit_recorded"),
                ) {
                    (Some(o), Some(b), Some(r)) => {
                        Some(format!("{o} {b} {r}").chars().take(128).collect())
                    }
                    _ => None,
                },
            }),
            "off" => Some(Self::Off {
                reason: reason_words(field("reason").unwrap_or("unstated")),
                plain: field("plain").map(plain_words),
            }),
            _ => None,
        }
    }

    /// The Stack station's check line.
    pub(crate) fn fact(&self) -> String {
        match self {
            Self::Measured { cutoff } => {
                format!(
                    "Restored \u{b7} lens cutoff measured on this stack ({cutoff:.3} cycles/px)"
                )
            }
            Self::Stored {
                cutoff,
                from,
                from_focus,
                focus,
                why,
                ..
            } => format!(
                "Restored with a stored lens cutoff ({cutoff:.3} cycles/px from {from}, focus \
                 {from_focus:.0}; this stack {focus:.0}): this stack could not measure its own{}",
                // Hunt log Q25: why, in words, when the engine said.
                match why.as_deref() {
                    Some("own-fit-at-limit") => " (its own fits reached the limit)",
                    Some("own-fit-mismatch") => " (one aperture did not fit its three colours)",
                    Some("too-few-tiles") => " (too few in-focus tiles)",
                    Some("screen-failed") => " (its own fit failed the screen)",
                    _ => "",
                }
            ),
            Self::Given { cutoff } => {
                format!(
                    "Restored \u{b7} lens cutoff given by the environment ({cutoff:.3} cycles/px)"
                )
            }
            Self::Off {
                plain: Some(plain), ..
            } => format!("Not restored: {plain}"),
            Self::Off { reason, .. } => format!("Not restored: {reason}"),
        }
    }
}

/// The engine's `check=` token in words: each flagged check of the cutoff
/// used (lane restore-gear, round 4); `None` for `ok` or no token.
fn restore_check_words(token: Option<&str>) -> Option<String> {
    let token = token?;
    if token == "ok" {
        return None;
    }
    // One plain line: what was found, then what to do.
    let mut found: Vec<String> = Vec::new();
    let mut sharp = false;
    for part in token.split(',') {
        if let Some(r) = part
            .strip_prefix("own-fit-")
            .and_then(|v| v.strip_suffix("-of-cutoff-used"))
            .and_then(|v| v.parse::<f64>().ok())
            .filter(|r| r.is_finite() && *r > 0.0)
        {
            if r > 1.0 {
                sharp = true;
                found.push(format!(
                    "the saved value is {:.0} % below what this stack shows, so it may be over-sharpened",
                    100.0 * (1.0 - 1.0 / r)
                ));
            } else {
                found.push(format!(
                    "the saved value is {:.0} % above what this stack shows, so it was restored more \
                     gently than it could be",
                    100.0 * (1.0 / r - 1.0)
                ));
            }
        } else if part.starts_with("signal-past-cutoff-") {
            sharp = true;
            found.push(
                "this stack shows fine detail beyond what that value allows, so it looks too low"
                    .into(),
            );
        } else {
            found.push(part.chars().take(60).collect());
        }
    }
    Some(format!(
        "Lens value: {}. {}heck that the lens, converter, aperture and focus are as recorded.",
        found.join("; "),
        if sharp {
            "Look at edges and glints, and c"
        } else {
            "C"
        }
    ))
}

/// The tiles the restoration measured its response on, and what it did
/// with glints (`event=optical-restore ... tiles= planned= hot= glints=`;
/// specular-subject plan GU1). Older engines omit them.
#[derive(Clone, Copy, Debug, PartialEq)]
pub(crate) struct RestoreTiles {
    pub used: usize,
    pub planned: usize,
    /// Planned tiles left out for being near clipping.
    pub hot: usize,
    /// `Some(true)`: glints were split off and carried around the filter;
    /// `Some(false)`: kept out by the highlight guard.
    pub glints_carried: Option<bool>,
}

impl RestoreTiles {
    fn parse<'a>(field: &impl Fn(&str) -> Option<&'a str>) -> Option<Self> {
        let count = |name: &str| field(name)?.parse::<usize>().ok();
        let (used, planned, hot) = (count("tiles")?, count("planned")?, count("hot")?);
        (used <= planned && hot <= planned).then(|| Self {
            used,
            planned,
            hot,
            glints_carried: match field("glints") {
                Some("carried") => Some(true),
                Some("guarded") => Some(false),
                _ => None,
            },
        })
    }

    /// For example `36 of 200 tiles measured (164 near clipping) · glints
    /// carried around the filter`.
    pub(crate) fn fact(&self) -> String {
        let mut line = format!("{} of {} tiles measured", self.used, self.planned);
        if self.hot > 0 {
            line.push_str(&format!(" ({} near clipping)", self.hot));
        }
        match self.glints_carried {
            Some(true) => line.push_str(" \u{b7} glints carried around the filter"),
            Some(false) => line.push_str(" \u{b7} glints held out by the highlight guard"),
            None => {}
        }
        line
    }
}

/// The in-focus alignment's census (`event=alignment-census`; plan GU1):
/// span-4 medians of the in-focus solve and of the ordinary map, px, and
/// which map the render used.
#[derive(Clone, Copy, Debug, PartialEq)]
pub(crate) struct AlignmentCensus {
    pub span4: Option<f32>,
    pub ordinary_span4: Option<f32>,
    pub score: f32,
    pub ordinary_score: f32,
    pub infocus_chosen: bool,
}

impl AlignmentCensus {
    fn parse<'a>(field: &impl Fn(&str) -> Option<&'a str>) -> Option<Self> {
        let number = |name: &str| {
            field(name)
                .and_then(|v| v.parse::<f32>().ok())
                .filter(|v| v.is_finite())
        };
        // `na`: a span with no tiles.
        let span = |name: &str| match field(name)? {
            "na" => Some(None),
            v => v.parse::<f32>().ok().filter(|v| v.is_finite()).map(Some),
        };
        Some(Self {
            span4: span("span4")?,
            ordinary_span4: span("ordinary_span4")?,
            score: number("score")?,
            ordinary_score: number("ordinary_score")?,
            infocus_chosen: match field("chosen")? {
                "infocus" => true,
                "ordinary" => false,
                _ => return None,
            },
        })
    }

    /// For example `In-focus census 0.26 px (ordinary map 0.42 px) · in-focus
    /// map chosen`.
    pub(crate) fn fact(&self) -> String {
        let px = |v: Option<f32>| v.map_or("not measured".into(), |v| format!("{v:.2} px"));
        format!(
            "In-focus census {} (ordinary map {}) \u{b7} {} map chosen",
            px(self.span4),
            px(self.ordinary_span4),
            if self.infocus_chosen {
                "in-focus"
            } else {
                "ordinary"
            }
        )
    }
}

/// The SDR photograph's gamut knee (plan GT3/GU1,
/// `event=gamut-knee share=<0..1> limit=<distance>`): the share of output
/// samples the knee compressed and the picture's limit. Written by an
/// engine whose photograph uses the knee; none does yet.
#[derive(Clone, Copy, Debug, PartialEq)]
pub(crate) struct GamutKneeUse {
    pub share: f32,
    pub limit: f32,
}

impl GamutKneeUse {
    fn parse<'a>(field: &impl Fn(&str) -> Option<&'a str>) -> Option<Self> {
        let number = |name: &str| {
            field(name)
                .and_then(|v| v.parse::<f32>().ok())
                .filter(|v| v.is_finite())
        };
        let (share, limit) = (number("share")?, number("limit")?);
        ((0.0..=1.0).contains(&share) && limit >= 0.0).then_some(Self { share, limit })
    }

    /// For example `0.84 % of samples brought into sRGB by the knee (limit 1.42)`.
    pub(crate) fn fact(&self) -> String {
        if self.share == 0.0 {
            return "Every sample inside sRGB; the knee changed nothing".into();
        }
        format!(
            "{:.2} % of samples brought into sRGB by the knee (limit {:.2})",
            self.share * 100.0,
            self.limit
        )
    }
}

/// Whether a capture's highlight groups reached the picture
/// (`event=highlights`; capture calibration spec 5.7 point 6).
#[derive(Clone, Debug, PartialEq)]
pub(crate) struct HighlightUse {
    /// Planes with a highlight companion, and how many were fused.
    pub planes: usize,
    pub used: usize,
    /// Why the first unused plane was not.
    pub reason: Option<String>,
    /// With a plane left unfused, whether the fused planes raised the white
    /// ceiling for the whole picture (`Some(true)`, `ceiling=raised`) or it
    /// was held at the clip (`Some(false)`, `ceiling=held`). Older engines
    /// omit it.
    pub ceiling_raised: Option<bool>,
    /// Lane qf-pinned (log Q17): the planes whose highlights stayed clipped
    /// in the shortest exposure, how many and the first and last
    /// (`clipped_planes`, `clipped_first`, `clipped_last`), and whether the
    /// clipped colours were lifted (`clipped_hue=lift`). Older engines omit
    /// them.
    pub clipped: Option<(u64, u64, u64)>,
    pub clipped_lifted: bool,
}

impl HighlightUse {
    fn parse<'a>(field: &impl Fn(&str) -> Option<&'a str>) -> Option<Self> {
        let planes = field("planes")?.parse().ok()?;
        let used: usize = field("used")?.parse().ok()?;
        (used <= planes).then(|| Self {
            planes,
            used,
            reason: field("reason").map(reason_words),
            ceiling_raised: match field("ceiling") {
                Some("raised") => Some(true),
                Some("held") => Some(false),
                _ => None,
            },
            clipped: match (
                field("clipped_planes").and_then(|n| n.parse().ok()),
                field("clipped_first").and_then(|n| n.parse().ok()),
                field("clipped_last").and_then(|n| n.parse().ok()),
            ) {
                (Some(n), Some(a), Some(b)) if n > 0 && a <= b => Some((n, a, b)),
                _ => None,
            },
            clipped_lifted: field("clipped_hue") == Some("lift"),
        })
    }

    /// The check's line: "Used on 151 of 151 planes", or with the reason and
    /// what the white ceiling did.
    pub(crate) fn fact(&self) -> String {
        let mut line = format!("Used on {} of {} planes", self.used, self.planes);
        if let (Some(r), true) = (&self.reason, self.used < self.planes) {
            line.push_str(&format!("; plane not fused: {r}"));
        }
        match self.ceiling_raised {
            Some(true) => line.push_str(
                "; the fused planes raised the white ceiling, so an unfused plane's clipped \
                 glints may render coloured",
            ),
            Some(false) => line
                .push_str("; the white ceiling was held at the clip, so unfused glints stay white"),
            None => {}
        }
        if let Some((n, first, last)) = self.clipped {
            let on = if n == 1 {
                format!("plane {first}")
            } else {
                format!("{n} planes ({first} to {last})")
            };
            line.push_str(&format!(
                "; highlights still clipped in the shortest exposure on {on}; colour there is not \
                 true{}",
                if self.clipped_lifted {
                    " (clipped colours lifted)"
                } else {
                    ""
                }
            ));
        }
        line
    }

    /// Every plane with a highlight group used it.
    pub(crate) fn complete(&self) -> bool {
        self.used == self.planes
    }

    /// Every plane used it and nothing stayed clipped in the shortest
    /// exposure: the check reads without a warning.
    pub(crate) fn clean(&self) -> bool {
        self.complete() && self.clipped.is_none()
    }
}

/// The most graphics-card notes one render keeps ([`PipelineProgress::gpu_notes`]).
pub(crate) const MAX_GPU_NOTES: usize = 16;

/// X1: the words for an engine's `gpu-lost` or `gpu-room` event, or `None`
/// for a state that needs none (room came after a wait).
pub(crate) fn gpu_note<'a>(field: &impl Fn(&str) -> Option<&'a str>) -> Option<String> {
    let reason = || {
        field("reason")
            .map(reason_words)
            .filter(|w| !w.is_empty())
            .map(|w| format!(": {w}"))
            .unwrap_or_default()
    };
    match field("event")? {
        "gpu-lost" => {
            let second = field("count").and_then(|c| c.parse::<usize>().ok()) >= Some(2);
            Some(match (field("cause")?, field("action")?) {
                ("graphics-error", "cpu") => format!(
                    "Graphics error, finished on the CPU (the same pixels, more slowly){}",
                    reason()
                ),
                ("graphics-error", _) => format!("Graphics error: the render stopped{}", reason()),
                (_, "retry") => format!(
                    "The graphics card was lost; this pass renders again on a fresh device in 10 s{}",
                    reason()
                ),
                (_, "cpu") if second => format!(
                    "The graphics card was lost a second time; finishing on the CPU (the same \
                     pixels, more slowly){}",
                    reason()
                ),
                (_, "cpu") => format!(
                    "The graphics card was lost; finishing on the CPU (the same pixels, more \
                     slowly){}",
                    reason()
                ),
                _ => format!("The graphics card was lost; the render stopped{}", reason()),
            })
        }
        "gpu-room" => {
            let (free, need) = (field("free_mb")?, field("need_mb")?);
            match field("state")? {
                "waiting" => Some(format!(
                    "Not enough graphics memory ({free} MB free, {need} MB needed): waiting up to \
                     {} s for another program to free some",
                    field("wait_s").unwrap_or("30")
                )),
                "refused" => Some(format!(
                    "Not enough graphics memory ({free} MB free, {need} MB needed): this pass \
                     folds on the CPU (the same pixels, more slowly)"
                )),
                _ => None,
            }
        }
        _ => None,
    }
}

/// X1 (frontier plan 2026-12-10, section 8.5): a running render with no
/// progress event for this long is reported as stalled, never shown as a
/// progress bar that merely stopped.
pub const STALL_AFTER: std::time::Duration = std::time::Duration::from_secs(60);

#[derive(Debug, Default)]
pub struct PipelineProgress {
    /// When the engine's last progress event (`STREHL_UI_PROGRESS`) arrived.
    pub(crate) last_progress: Option<std::time::Instant>,
    /// X1: what the engine said about the graphics card during this render
    /// (a lost device, a graphics error, no room for a fold), in order, as
    /// the words the desktop shows at once (at most [`MAX_GPU_NOTES`]).
    pub(crate) gpu_notes: Vec<String>,
    pub(crate) view: Option<ViewProgress>,
    pub(crate) view_observations_missing: bool,
    /// Inside the engine's lateral-CA preview pass (`--refine-ca`): a partial
    /// run whose banner (frames, folds, alignment) describes the preview, not
    /// the render, so it is not read as the render's.
    ca_preview: bool,
    pub(crate) view_expected: bool,
    pub stage: Stage,
    pub observed_stages: BTreeSet<Stage>,
    pub diagnostic_surfaces: VecDeque<DiagnosticSurface>,
    pub(crate) live_preview: live_preview::LivePreview,
    /// Spatial admission and revision evidence is captured before image-ring eviction.
    pub(crate) admission_archive: crate::process_provenance::AdmissionArchive,
    pub(crate) revisions: crate::process_revision::RevisionField,
    pub(crate) diagnostic_epoch: u64,
    /// Per-position sampled-mask evidence survives recent image-packet eviction.
    pub sampled_mask_history: Vec<SampledMaskHistory>,
    /// The newest map sequence accepted from the log; the log's own maps
    /// arrive in sequence order, the evidence file's beside them.
    last_log_surface: Option<u64>,
    /// The evidence file the engine named (`event=evidence-file`), a plain
    /// file name inside the run's folder, with its format version.
    pub(crate) evidence_file: Option<(String, u32)>,
    /// Its live side file (`event=live-file`): the newest generation's
    /// coefficient maps and coarse preview.
    pub(crate) live_file: Option<(String, u32)>,
    /// Maps taken from the evidence file, and records refused at ingestion.
    pub(crate) evidence_records: usize,
    pub(crate) evidence_refused: usize,
    /// Frames the alignment left unplaced (`event=frame-unplaced`), with the
    /// engine's reason. They have no maps; a view shows them as refused.
    pub(crate) unplaced_frames: BTreeMap<usize, String>,
    pub merge_step: Option<MergeStep>,
    pub merge_step_frame: Option<usize>,
    pub merge_step_level: Option<usize>,
    pub merge_step_state: Option<WorkState>,
    pub merge_bands: BTreeMap<usize, BandWork>,
    /// Only identities and levels actually present in the bounded event stream.
    /// Cumulative counts never fill in unobserved frames or level prefixes.
    pub merge_frame_observations: BTreeMap<usize, MergeFrameObservation>,
    pub render_step: Option<RenderStep>,
    pub render_step_state: Option<WorkState>,
    pub confidence: Option<ConfidenceProgress>,
    pub(crate) source_repair: Option<SourceRepairProgress>,
    /// The engine's lateral-CA preview (`--refine-ca`): frames taken, frames
    /// planned, and whether it has finished.
    pub(crate) fringe_preview: Option<FringePreviewProgress>,
    pub frames_total: Option<usize>,
    pub folded: Option<(usize, usize)>,
    pub frames_processed: Option<usize>,
    pub frames_accepted: Option<usize>,
    pub processing_frame: Option<usize>,
    pub reference_frame: Option<usize>,
    pub placed: Option<usize>,
    pub refused: Option<usize>,
    pub bands: Option<usize>,
    pub camera: Option<String>,
    pub iso: Option<String>,
    pub levels: Option<String>,
    pub noise_model: Option<String>,
    pub lateral_ca: Option<String>,
    pub planes: Option<String>,
    pub selection: Option<String>,
    pub gate: Option<String>,
    pub exponents: Option<String>,
    pub base: Option<String>,
    pub alignment: Option<String>,
    pub alignment_error: Option<String>,
    /// The four-shot groups the gather assembles (the `pixel shift` banner),
    /// and the planes stacked from their first member alone, with the
    /// engine's reason (Q29: no count of this reached the desktop).
    pub four_shot_groups: Option<usize>,
    pub demoted: BTreeMap<usize, String>,
    /// Refused planes the engine rebuilt from where their shots were
    /// measured (survey N11: "frame N assembled from measured positions"):
    /// four-shot light, not one shot.
    pub rebuilt: BTreeSet<usize>,
    pub alignment_phase: Option<AlignmentPhase>,
    pub alignment_phase_history: BTreeSet<AlignmentPhase>,
    pub alignment_planes: Option<(usize, usize)>,
    pub alignment_pyramids: Option<(usize, usize)>,
    pub alignment_plane_observations: BTreeSet<usize>,
    pub alignment_pyramid_observations: BTreeSet<usize>,
    /// Completed attempts, accepted direct fits, planned attempts. Refusals
    /// contribute to completed work, never to accepted geometry.
    pub alignment_pairs: Option<(usize, usize, usize)>,
    pub alignment_pairs_started: Option<usize>,
    /// Latest emitted started comparison; several workers may be active.
    pub alignment_current_pair: Option<[usize; 2]>,
    pub alignment_latest_pair: Option<[usize; 2]>,
    /// Completed comparisons actually present in the bounded live stream.
    /// This is a sampled history, not the complete graph or fit acceptance.
    pub alignment_observed_pairs: VecDeque<[usize; 2]>,
    /// Durable first observations for the additive atlas, separate from the
    /// recent-pair lane. Once full, later events cannot erase earlier evidence.
    pub alignment_edge_observations: VecDeque<AlignmentEdgeObservation>,
    /// Valid received edge events omitted only after the atlas reached its cap.
    /// This never includes comparisons absent from a sampled progress stream.
    pub alignment_edge_history_omitted: usize,
    pub alignment_source: Option<String>,
    pub coverage: Option<String>,
    pub memory: Option<String>,
    pub averaged: Option<String>,
    pub measured_floor: Option<String>,
    /// All numeric band vectors use the engine's fine-to-coarse index order.
    /// The exponent banner alone prints coarse-to-fine and is reversed on read.
    pub band_exponents: Vec<f32>,
    pub band_averaged: Vec<f32>,
    pub band_floor: Vec<f32>,
    pub band_white: Vec<f32>,
    pub plane_size: Option<[usize; 2]>,
    /// Actual cropped working domain used by sampled merge diagnostics.
    pub analysis_size: Option<[usize; 2]>,
    pub analysis_origin: Option<[usize; 2]>,
    /// The writer's original TIFF dimensions and sampling mode, never a GPU overview.
    pub(crate) output_geometry: Option<crate::process_output_space::OutputGeometry>,
    pub(crate) output_domain: crate::process_output_space::OutputDomain,
    pub memory_plan: Option<MemoryPlan>,
    pub coverage_plan: Option<CoveragePlan>,
    pub frame_observations: BTreeMap<usize, FrameObservation>,
    pub tone: Option<String>,
    /// What the optical restoration did (`event=optical-restore`).
    pub(crate) optical_restore: Option<OpticalRestore>,
    /// Its tiles and glints, from the same line (newer engines only).
    pub(crate) restore_tiles: Option<RestoreTiles>,
    /// A flagged lens-cutoff check from the same line, in words
    /// (`check=`, `STREHL_RESTORE_CUTOFF_CHECK`; `ok` or absent: `None`).
    pub(crate) restore_check: Option<String>,
    /// The designed rise and its budget when the rise exceeds the budget
    /// (`rise_within=no` on the same line; hunt log Q25).
    pub(crate) restore_over_budget: Option<(f32, f32)>,
    /// The in-focus alignment's census (`event=alignment-census`).
    pub(crate) alignment_census: Option<AlignmentCensus>,
    /// The photograph's gamut knee (`event=gamut-knee`).
    pub(crate) gamut_knee: Option<GamutKneeUse>,
    /// Whether the highlight groups were used (`event=highlights`).
    pub(crate) highlights: Option<HighlightUse>,
    /// Whether the lateral-colour refinement went into the render, and the
    /// engine's words for what it did (Q40: "NOT APPLIED" reached only the
    /// log).
    pub(crate) fringe: Option<(bool, String)>,
    /// The render's summary lines, in [`SUMMARY_LINES`] order, the last
    /// pass's value of each (U29: a saved render's Activity showed nothing).
    pub(crate) summary: Vec<(&'static str, String)>,
    /// A saved render reopened without its activity (X56): the log's size in
    /// bytes, above the replay limit. Only the engine's plain lines at its
    /// head and tail were read; no per-plane event or map was.
    pub(crate) replay_withheld: Option<u64>,
    /// Why a failed render stopped (X2), read once from its log's end.
    /// Dismissing the sheet clears it; the run stays failed.
    pub(crate) failure: Option<Box<crate::render_failure::FailureReport>>,
    pub events: VecDeque<PipelineEvent>,
    pending: String,
    discarding_line: bool,
}

impl PipelineProgress {
    #[cfg(test)]
    pub fn alignment_edge_history_saturated(&self) -> bool {
        self.alignment_edge_history_omitted > 0
    }

    pub fn ingest(&mut self, chunk: &str) {
        // A queue/backlog gap must never splice the beginning and end of
        // unrelated lines into what looks like a real observation.
        let chunk = if let Some(chunk) = chunk.strip_prefix(LOG_GAP) {
            self.view_gap();
            self.pending.clear();
            // File reads resume at an arbitrary byte, so the first resumed
            // line is incomplete too. Resume parsing after its terminator.
            self.discarding_line = true;
            self.record("Some live output was skipped; the saved log is complete.".into());
            chunk
        } else {
            chunk
        };
        for character in chunk.chars() {
            if character == '\n' || character == '\r' {
                if !self.discarding_line {
                    let line = std::mem::take(&mut self.pending);
                    self.line(&line);
                }
                self.pending.clear();
                self.discarding_line = false;
            } else if !self.discarding_line {
                if self.pending.len() + character.len_utf8() > MAX_LINE_BYTES {
                    self.pending.clear();
                    self.discarding_line = true;
                } else {
                    self.pending.push(character);
                }
            }
        }
    }

    pub fn finish(&mut self) {
        if !self.discarding_line {
            let line = std::mem::take(&mut self.pending);
            self.line(&line);
        }
        self.pending.clear();
        self.discarding_line = false;
    }

    /// How long a running render has gone without a progress event, once
    /// that is [`STALL_AFTER`] or more; `None` while events arrive or after
    /// the render ended. `started` stands in until the first event.
    pub fn stalled(
        &self,
        now: std::time::Instant,
        started: Option<std::time::Instant>,
    ) -> Option<std::time::Duration> {
        if self.stage > Stage::Rendering {
            return None;
        }
        let since = now.saturating_duration_since(self.last_progress.or(started)?);
        (since >= STALL_AFTER).then_some(since)
    }

    pub fn mark_complete(&mut self) {
        self.finish();
        self.stage = Stage::Complete;
    }

    pub fn mark_failed(&mut self) {
        self.finish();
        self.stage = Stage::Failed;
    }

    pub fn mark_cancelled(&mut self) {
        self.finish();
        self.stage = Stage::Cancelled;
    }

    fn advance(&mut self, stage: Stage) {
        if self.stage <= Stage::Rendering && stage >= self.stage {
            self.observed_stages.insert(stage);
            if stage > self.stage {
                self.stage = stage;
            }
        }
    }

    /// Keep a summary line's latest value. The lateral-colour preview's
    /// lines never reach here (`line` skips them), so a later pass's value
    /// replaces only an earlier full pass's.
    fn summarise(&mut self, key: &str, value: &str) {
        let Some(&(_, label)) = SUMMARY_LINES.iter().find(|(k, _)| *k == key) else {
            return;
        };
        // The engine prints a line per refused highlight plane; the summary
        // keeps its closing count.
        if key == "highlights" && !value.contains(" planes fused") {
            return;
        }
        // The four-shot line (frontier P4 step 1) runs past 400 characters
        // on a stack with several kinds of refusal (416 on the frontier
        // product stack, 519 with its windows clause), and its residuals
        // come last.
        let cap = if key == "four-shot groups" { 800 } else { 400 };
        let value: String = value.chars().take(cap).collect();
        match self.summary.iter_mut().find(|(l, _)| *l == label) {
            Some(entry) => entry.1 = value,
            None => {
                self.summary.push((label, value));
                let order = |l: &str| SUMMARY_LINES.iter().position(|(_, x)| *x == l);
                self.summary.sort_by_key(|(l, _)| order(l));
            }
        }
    }

    /// A slice of a log too large to replay (X56): only its summary lines
    /// and the write receipt, never a progress event or a per-plane line,
    /// so no check counts what it saw of a part of the stack. `partial`
    /// drops the first and last lines, which a slice may have cut.
    pub(crate) fn ingest_summary(&mut self, text: &str, partial: (bool, bool)) {
        let mut lines: Vec<&str> = text.split(['\n', '\r']).collect();
        if partial.1 {
            lines.pop();
        }
        for (index, line) in lines.into_iter().enumerate() {
            if (index == 0 && partial.0) || line.len() > MAX_LINE_BYTES {
                continue;
            }
            let trimmed = line.trim();
            if trimmed.starts_with("STREHL_UI") {
                continue;
            }
            let Some((key, _)) = trimmed.split_once(':') else {
                continue;
            };
            let key = key.trim();
            if key == "wrote" || SUMMARY_LINES.iter().any(|(k, _)| *k == key) {
                self.line(trimmed);
            }
        }
    }

    /// X56's sentence for a render reopened without its activity.
    pub(crate) fn withheld_note(&self) -> Option<String> {
        self.replay_withheld.map(|bytes| {
            format!(
                "This render's activity is too large to replay ({:.2} GB). The photograph, its \
                 versions and exports are open; its per-plane evidence is not.",
                bytes as f64 / 1e9
            )
        })
    }

    /// The summary as text, for Copy.
    pub(crate) fn summary_text(&self) -> String {
        self.summary
            .iter()
            .map(|(label, value)| format!("{label}: {value}\n"))
            .collect()
    }

    fn record(&mut self, detail: String) {
        if self
            .events
            .back()
            .is_some_and(|event| event.detail == detail)
        {
            return;
        }
        if self.events.len() == MAX_EVENTS {
            self.events.pop_front();
        }
        self.events.push_back(PipelineEvent {
            stage: self.stage,
            detail,
        });
    }

    fn line(&mut self, line: &str) {
        let line = line.trim();
        if let Some(context) = line.strip_prefix("STREHL_UI_VIEW ") {
            self.view_context(context);
            return;
        }
        if self.view_observations_missing {
            return;
        }
        if let Some(fields) = line.strip_prefix("STREHL_UI_PROGRESS ") {
            self.last_progress = Some(std::time::Instant::now());
            self.progress_event(fields);
            return;
        }
        if let Some(rest) = line.strip_prefix("CA refinement") {
            let value = rest.trim_start().trim_start_matches(':').trim();
            self.ca_preview = value.starts_with("PREVIEW");
            if let Some(fringe) = fringe_state(value) {
                self.fringe = Some(fringe);
            }
            self.record(if self.ca_preview {
                "Fringe refinement · measuring a quick preview of the stack".to_string()
            } else {
                format!("Fringe refinement · {value}")
            });
            return;
        }
        if self.ca_preview {
            return;
        }
        // The measured fit's verdict follows on its own indented line.
        if let Some(rest) = line.strip_prefix("NOT APPLIED -- beyond the bounds") {
            self.fringe = Some((
                false,
                format!(
                    "Measured beyond the bounds {}; rendered with the lens profile alone",
                    rest.trim()
                ),
            ));
            return;
        }
        if line.starts_with("APPLIED on top of the profile") {
            self.fringe = Some((true, "Measured on this stack and applied".into()));
            return;
        }
        if line.starts_with("align: track prior ") {
            self.record(format!("Alignment configuration · {line}"));
            return;
        }
        let Some((key, value)) = line.split_once(':') else {
            return;
        };
        let key = key.trim();
        let value = value.trim();
        if value.is_empty() {
            return;
        }
        self.summarise(key, value);
        let observation = match key {
            "camera" => {
                self.observed_stages.insert(Stage::Preparing);
                self.camera = Some(value.into());
                format!("Camera · {value}")
            }
            "iso" => {
                self.observed_stages.insert(Stage::Preparing);
                self.iso = Some(value.into());
                format!("ISO · {value}")
            }
            "levels" => {
                self.levels = Some(value.into());
                return;
            }
            "noise model" => {
                self.noise_model = Some(value.into());
                format!("Noise model · {value}")
            }
            "lateral CA" => {
                self.lateral_ca = Some(value.into());
                format!("Lateral colour correction · {value}")
            }
            "frames" => {
                let Some(count) = leading_usize(value) else {
                    return;
                };
                if !value.contains(" from ") {
                    return;
                }
                if count == 0 || self.view.as_ref().is_some_and(|v| count != v.source_count) {
                    return;
                }
                self.observed_stages.insert(Stage::Preparing);
                self.frames_total = Some(count);
                format!("{count} RAW frames in filename order")
            }
            "planes" => {
                self.planes = Some(value.into());
                self.plane_size = dimensions(value);
                if self.plane_size.is_some() {
                    self.observed_stages.insert(Stage::Preparing);
                }
                format!("RAW working grid · {value}")
            }
            "analysis domain" => {
                let Some(size) = dimensions(value) else {
                    return;
                };
                let Some(origin) = value
                    .split_once("at full-plane origin (")
                    .and_then(|(_, tail)| tail.split_once(')'))
                    .and_then(|(pair, _)| pair.split_once(','))
                    .and_then(|(x, y)| {
                        Some([
                            x.trim().parse::<usize>().ok()?,
                            y.trim().parse::<usize>().ok()?,
                        ])
                    })
                else {
                    return;
                };
                if self.analysis_size.or(self.plane_size) != Some(size)
                    || self.analysis_origin.unwrap_or([0, 0]) != origin
                {
                    self.diagnostic_epoch = self.diagnostic_epoch.wrapping_add(1);
                    self.admission_archive = Default::default();
                    self.revisions = Default::default();
                    self.live_preview = Default::default();
                    self.diagnostic_surfaces.clear();
                    self.last_log_surface = None;
                    self.sampled_mask_history.clear();
                }
                self.analysis_size = Some(size);
                self.analysis_origin = Some(origin);
                format!("Merge working domain · {value}")
            }
            "bands" => {
                let Some(count) = leading_usize(value) else {
                    return;
                };
                if !value.contains(" Laplacian levels") {
                    return;
                }
                self.bands = Some(count);
                format!("{count} detail bands plus a tone base")
            }
            "selection" => {
                self.selection = Some(value.into());
                return;
            }
            "noise gate" => {
                self.gate = Some(value.into());
                format!("Noise gate · {value}")
            }
            "per-band exp" => {
                self.exponents = Some(value.into());
                self.band_exponents = numeric_list(value, false).unwrap_or_default();
                self.band_exponents.reverse();
                return;
            }
            "base band" => {
                self.base = Some(value.into());
                return;
            }
            "alignment" => {
                self.alignment = Some(value.into());
                self.reference_frame = number_after(value, "reference frame ");
                self.placed = number_before(value, " placed");
                self.refused = number_before(value, " refused");
                self.advance(Stage::Alignment);
                format!("Alignment · {value}")
            }
            "held-out err" => {
                self.alignment_error = Some(value.into());
                return;
            }
            "pixel shift" => {
                // "frame 7 demoted to member 1: <reason>", once per plane.
                if let Some((frame, why)) = value
                    .strip_prefix("frame ")
                    .and_then(|rest| rest.split_once(" demoted to member 1: "))
                    && let Ok(frame) = frame.trim().parse::<usize>()
                    && frame < MAX_FRAME_OBSERVATIONS
                {
                    self.demoted.insert(frame, why.trim().to_owned());
                    return;
                }
                // "frame 7 assembled from measured positions (...)": N11.
                if let Some((frame, _)) = value
                    .strip_prefix("frame ")
                    .and_then(|rest| rest.split_once(" assembled from measured positions"))
                    && let Ok(frame) = frame.trim().parse::<usize>()
                    && frame < MAX_FRAME_OBSERVATIONS
                {
                    self.rebuilt.insert(frame);
                    return;
                }
                // "... -- 216 focal planes: 216 four-shot groups assembled ..."
                if let Some((before, _)) = value.split_once(" four-shot groups assembled")
                    && let Some(n) = before
                        .rsplit(' ')
                        .next()
                        .and_then(|n| n.parse::<usize>().ok())
                {
                    self.four_shot_groups = Some(n);
                }
                return;
            }
            "coverage" => {
                self.coverage = Some(value.into());
                self.coverage_plan = coverage_plan(value);
                format!("Shared field of view · {value}")
            }
            "memory plan" => {
                self.memory = Some(value.into());
                self.memory_plan = memory_plan(value);
                self.advance(Stage::Merge);
                format!("Memory plan · {value}")
            }
            "folded" => {
                let Some((done, rest)) = value.split_once(" / ") else {
                    return;
                };
                let (Ok(done), Some(total)) = (done.parse::<usize>(), leading_usize(rest)) else {
                    return;
                };
                if total == 0 || done > total || !rest.contains(" frames in ") {
                    return;
                }
                self.folded = Some((done, total));
                // This is a terminal fold summary, including any refused
                // frames; only a structured render-stage event or the colour
                // output proves reconstruction has actually started.
                self.advance(Stage::Merge);
                format!("{done} / {total} frames folded")
            }
            "averaged" => {
                self.averaged = Some(value.into());
                self.band_averaged = numeric_list(value, true).unwrap_or_default();
                format!("Averaged below the gate, by band · {value}")
            }
            "measured floor" => {
                self.measured_floor = Some(value.into());
                self.band_floor = numeric_list(value, false).unwrap_or_default();
                return;
            }
            "band noise gain" => {
                self.band_white = numeric_list(value, false).unwrap_or_default();
                return;
            }
            "colour" => {
                self.advance(Stage::Rendering);
                format!("Colour transform · {value}")
            }
            "tone" => {
                self.tone = Some(value.into());
                self.advance(Stage::Rendering);
                format!("Viewing tone · {value}")
            }
            "output domain" => {
                self.output_domain = crate::process_output_space::OutputDomain::parse(value);
                return;
            }
            "wrote" => {
                self.output_geometry = crate::process_output_space::OutputGeometry::parse(value);
                self.advance(Stage::Rendering);
                "TIFF written; checking the completed file before publication.".into()
            }
            _ => return,
        };
        self.record(observation);
    }

    fn progress_event(&mut self, fields: &str) {
        let mut keys = BTreeSet::new();
        for part in fields.split_whitespace() {
            let Some((key, value)) = part.split_once('=') else {
                return;
            };
            if key.is_empty() || value.is_empty() || !keys.insert(key) {
                return;
            }
        }
        let field = |name: &str| {
            fields.split_whitespace().find_map(|part| {
                let (key, value) = part.split_once('=')?;
                (key == name).then_some(value)
            })
        };
        if field("event") == Some("fringe-preview") {
            let number = |name| field(name).and_then(|value| value.parse::<usize>().ok());
            let (Some(completed), Some(total)) = (number("completed"), number("total")) else {
                return;
            };
            let state = field("state");
            if completed > total
                || total > MAX_FRAME_OBSERVATIONS
                || !matches!(state, Some("started" | "folded" | "finished"))
            {
                return;
            }
            let finished = state == Some("finished");
            // Never rewinds within one preview.
            if let Some(previous) = self.fringe_preview
                && !previous.finished
                && !finished
                && completed < previous.completed
            {
                return;
            }
            self.fringe_preview = Some(FringePreviewProgress {
                completed,
                total,
                finished,
            });
            return;
        }
        if field("event") == Some("source-repair") {
            let number = |name| field(name).and_then(|value| value.parse::<usize>().ok());
            let (
                Some(region),
                Some(regions),
                Some(first),
                Some(last),
                Some(current),
                Some(completed),
                Some(accepted),
                Some(total),
            ) = (
                number("region"),
                number("regions"),
                number("first"),
                number("last"),
                number("index"),
                number("completed"),
                number("accepted"),
                number("total"),
            )
            else {
                return;
            };
            let state = field("state");
            if regions == 0
                || regions > 128
                || region >= regions
                || first > last
                || last >= MAX_FRAME_OBSERVATIONS
                || current < first
                || current > last
                || total != last - first + 1
                || completed > total
                || accepted > completed
                || !matches!(state, Some("started" | "folded" | "finished"))
                || state == Some("finished") && completed != total
                || self.stage > Stage::Rendering
            {
                return;
            }
            if let Some(previous) = self.source_repair
                && (region < previous.region
                    || region == previous.region
                        && (completed < previous.completed
                            || previous.finished && state != Some("finished")))
            {
                return;
            }
            self.source_repair = Some(SourceRepairProgress {
                region,
                regions,
                first,
                last,
                current,
                completed,
                accepted,
                finished: state == Some("finished"),
            });
            self.advance(Stage::Rendering);
            self.record(format!(
                "Region {} / {regions} · {completed}/{total} captures rebuilt · {accepted} placed",
                region + 1
            ));
            return;
        }
        if field("event").is_some_and(|event| event.starts_with("align-")) {
            self.alignment_event(fields);
            return;
        }
        if matches!(field("event"), Some("confidence-pass" | "confidence-frame")) {
            self.confidence_event(fields);
            return;
        }
        if matches!(
            field("event"),
            Some("merge-step" | "band-work" | "render-step" | "diagnostic")
        ) {
            self.diagnostic_event(fields);
            return;
        }
        if let Some(event @ ("evidence-file" | "live-file")) = field("event") {
            // The engine's per-plane and live stack maps are in these files,
            // not in the log.
            if let (Some(path), Some(version)) = (
                field("path"),
                field("version").and_then(|value| value.parse::<u32>().ok()),
            ) && crate::evidence_file::named_path(std::path::Path::new(""), path).is_some()
            {
                let named = Some((path.to_owned(), version));
                if event == "evidence-file" {
                    self.evidence_file = named;
                } else {
                    self.live_file = named;
                }
            }
            return;
        }
        if matches!(field("event"), Some("gpu-lost" | "gpu-room")) {
            if let Some(words) = gpu_note(&field)
                && self.gpu_notes.len() < MAX_GPU_NOTES
            {
                self.gpu_notes.push(words);
            }
            return;
        }
        if field("event") == Some("highlights") {
            if let Some(report) = HighlightUse::parse(&field) {
                self.highlights = Some(report);
            }
            return;
        }
        if field("event") == Some("optical-restore") {
            if let Some(report) = OpticalRestore::parse(&field) {
                self.optical_restore = Some(report);
                self.restore_tiles = RestoreTiles::parse(&field);
                self.restore_check = restore_check_words(field("check"));
                let number = |name: &str| {
                    field(name)
                        .and_then(|v| v.parse::<f32>().ok())
                        .filter(|v| v.is_finite())
                };
                self.restore_over_budget =
                    match (field("rise_within"), number("rise"), number("budget")) {
                        (Some("no"), Some(rise), Some(budget)) => Some((rise, budget)),
                        _ => None,
                    };
            }
            return;
        }
        if field("event") == Some("alignment-census") {
            if let Some(census) = AlignmentCensus::parse(&field) {
                self.alignment_census = Some(census);
            }
            return;
        }
        if field("event") == Some("gamut-knee") {
            if let Some(knee) = GamutKneeUse::parse(&field) {
                self.gamut_knee = Some(knee);
            }
            return;
        }
        if field("event") == Some("frame-unplaced") {
            if let Some(frame) = field("frame").and_then(|value| value.parse::<usize>().ok())
                && frame < MAX_FRAME_OBSERVATIONS
                && self.frames_total.is_none_or(|total| frame < total)
                && (self.unplaced_frames.len() < MAX_FRAME_OBSERVATIONS
                    || self.unplaced_frames.contains_key(&frame))
            {
                self.unplaced_frames
                    .insert(frame, reason_words(field("reason").unwrap_or("unstated")));
            }
            return;
        }
        let Some(total) = field("total").and_then(|value| value.parse::<usize>().ok()) else {
            return;
        };
        if total == 0
            || total > MAX_FRAME_OBSERVATIONS
            || self.frames_total.is_some_and(|known| known != total)
            || self.stage > Stage::Rendering
        {
            return;
        }
        match field("event") {
            Some("stage") => {
                let stage = match field("name") {
                    Some("read") => Stage::Preparing,
                    Some("alignment") => Stage::Alignment,
                    Some("merge") => Stage::Merge,
                    Some("render") => Stage::Rendering,
                    _ => return,
                };
                if stage < self.stage {
                    return;
                }
                self.frames_total = Some(total);
                if stage > Stage::Alignment {
                    self.alignment_current_pair = None;
                    self.processing_frame = None;
                }
                self.advance(stage);
                self.record(stage.description().into());
            }
            Some("frame-started") => {
                if self.stage > Stage::Merge {
                    return;
                }
                let Some(index) = field("index").and_then(|value| value.parse::<usize>().ok())
                else {
                    return;
                };
                if index >= total {
                    return;
                }
                self.advance(Stage::Merge);
                self.frames_total = Some(total);
                self.processing_frame = Some(index);
                if self.frame_observations.len() < MAX_FRAME_OBSERVATIONS {
                    self.frame_observations
                        .entry(index)
                        .or_insert(FrameObservation::Started);
                }
            }
            Some("frame-finished") => {
                if self.stage > Stage::Merge {
                    return;
                }
                let number = |name| field(name).and_then(|value| value.parse::<usize>().ok());
                let (Some(index), Some(processed), Some(accepted)) =
                    (number("index"), number("processed"), number("accepted"))
                else {
                    return;
                };
                if index >= total || processed == 0 || processed > total || accepted > processed {
                    return;
                }
                // Never move an already observed count backwards after a gap
                // or an out-of-order event from a future parallel producer.
                if self
                    .frames_processed
                    .is_some_and(|previous| processed < previous)
                {
                    return;
                }
                self.advance(Stage::Merge);
                self.frames_total = Some(total);
                self.frames_processed = Some(processed);
                self.frames_accepted = Some(accepted);
                self.processing_frame = None;
                if self.frame_observations.len() < MAX_FRAME_OBSERVATIONS
                    || self.frame_observations.contains_key(&index)
                {
                    self.frame_observations
                        .insert(index, FrameObservation::Processed);
                }
                self.record(format!(
                    "{processed} / {total} frames processed · {accepted} accepted by alignment"
                ));
            }
            _ => (),
        }
    }

    fn alignment_event(&mut self, fields: &str) {
        if self.stage > Stage::Alignment {
            return;
        }
        let mut keys = BTreeSet::new();
        for part in fields.split_whitespace() {
            let Some((key, value)) = part.split_once('=') else {
                return;
            };
            if key.is_empty() || value.is_empty() || !keys.insert(key) {
                return;
            }
        }
        let field = |name: &str| {
            fields.split_whitespace().find_map(|part| {
                let (key, value) = part.split_once('=')?;
                (key == name).then_some(value)
            })
        };
        let number = |name| field(name).and_then(|value| value.parse::<usize>().ok());
        let (Some(frames), Some(total)) = (number("frames"), number("total")) else {
            return;
        };
        if frames == 0
            || frames > MAX_FRAME_OBSERVATIONS
            || self.frames_total.is_some_and(|known| known != frames)
        {
            return;
        }
        let count =
            |index: usize, completed: usize| index < frames && completed > 0 && completed <= total;
        match field("event") {
            Some("align-phase") => {
                let phase = match field("name") {
                    Some("cache") => AlignmentPhase::Cache,
                    Some("planes") => AlignmentPhase::Planes,
                    Some("pyramids") => AlignmentPhase::Pyramids,
                    Some("pairs") => AlignmentPhase::Pairs,
                    Some("cycle-check") => AlignmentPhase::CycleCheck,
                    Some("solve") => AlignmentPhase::Solve,
                    Some("validate") => AlignmentPhase::Validate,
                    _ => return,
                };
                if self
                    .alignment_phase
                    .is_some_and(|previous| phase <= previous)
                {
                    return;
                }
                let frame_phase = matches!(
                    phase,
                    AlignmentPhase::Cache
                        | AlignmentPhase::Planes
                        | AlignmentPhase::Pyramids
                        | AlignmentPhase::Solve
                );
                if frame_phase && total != frames {
                    return;
                }
                if !frame_phase && total > frames * (frames - 1) / 2 {
                    return;
                }
                self.frames_total = Some(frames);
                self.advance(Stage::Alignment);
                self.alignment_phase = Some(phase);
                self.alignment_phase_history.insert(phase);
                self.alignment_current_pair = None;
                self.processing_frame = None;
                match phase {
                    AlignmentPhase::Planes => self.alignment_planes = Some((0, total)),
                    AlignmentPhase::Pyramids => self.alignment_pyramids = Some((0, total)),
                    AlignmentPhase::Pairs => self.alignment_pairs = Some((0, 0, total)),
                    _ => (),
                }
                self.record(phase.title().into());
            }
            // The engine streams alignment: planes keep decoding while the
            // first pairs are measured, so plane events also count once the
            // pairs phase has begun.
            Some("align-plane-start") => {
                let Some(index) = number("index") else { return };
                if !matches!(
                    self.alignment_phase,
                    Some(AlignmentPhase::Planes | AlignmentPhase::Pairs)
                ) || total != frames
                    || index >= frames
                {
                    return;
                }
                if self.alignment_phase == Some(AlignmentPhase::Planes) {
                    self.processing_frame = Some(index);
                }
            }
            Some("align-plane") => {
                let (Some(index), Some(completed)) = (number("index"), number("completed")) else {
                    return;
                };
                if !matches!(
                    self.alignment_phase,
                    Some(AlignmentPhase::Planes | AlignmentPhase::Pairs)
                ) || total != frames
                    || !count(index, completed)
                    || self
                        .alignment_planes
                        .is_some_and(|(previous, _)| completed <= previous)
                {
                    return;
                }
                self.alignment_planes = Some((completed, total));
                self.alignment_plane_observations.insert(index);
                if self.alignment_phase == Some(AlignmentPhase::Planes) {
                    self.processing_frame = Some(index);
                }
            }
            Some("align-pyramid") => {
                let (Some(index), Some(completed)) = (number("index"), number("completed")) else {
                    return;
                };
                if self.alignment_phase != Some(AlignmentPhase::Pyramids)
                    || total != frames
                    || !count(index, completed)
                    || self
                        .alignment_pyramids
                        .is_some_and(|(previous, _)| completed <= previous)
                {
                    return;
                }
                self.alignment_pyramids = Some((completed, total));
                self.alignment_pyramid_observations.insert(index);
                self.processing_frame = Some(index);
            }
            Some("align-pair-start") | Some("align-pair") => {
                let (Some(i), Some(j)) = (number("i"), number("j")) else {
                    return;
                };
                if self.alignment_phase != Some(AlignmentPhase::Pairs)
                    || i >= j
                    || j >= frames
                    || total == 0
                    || self
                        .alignment_pairs
                        .is_none_or(|(_, _, planned)| total != planned)
                {
                    return;
                }
                if field("event") == Some("align-pair-start") {
                    let Some(started) = number("started") else {
                        return;
                    };
                    if started == 0
                        || started > total
                        || self
                            .alignment_pairs_started
                            .is_some_and(|old| started <= old)
                    {
                        return;
                    }
                    self.alignment_pairs_started = Some(started);
                    self.alignment_current_pair = Some([i, j]);
                    self.processing_frame = Some(j);
                } else {
                    let (Some(completed), Some(accepted)) =
                        (number("completed"), number("accepted"))
                    else {
                        return;
                    };
                    let (old, old_accepted, _) = self.alignment_pairs.unwrap();
                    if completed <= old
                        || completed > total
                        || accepted < old_accepted
                        || accepted > completed
                        || accepted - old_accepted > completed - old
                    {
                        return;
                    }
                    self.alignment_pairs = Some((completed, accepted, total));
                    self.alignment_latest_pair = Some([i, j]);
                    let outcome = if accepted == old_accepted {
                        AlignmentOutcome::Refused
                    } else if accepted - old_accepted == completed - old {
                        AlignmentOutcome::Accepted
                    } else {
                        AlignmentOutcome::Unknown
                    };
                    if self.alignment_observed_pairs.len() == MAX_ALIGNMENT_OBSERVATIONS {
                        self.alignment_observed_pairs.pop_front();
                    }
                    self.alignment_observed_pairs.push_back([i, j]);
                    if self.alignment_edge_observations.len() < MAX_ALIGNMENT_EDGE_OBSERVATIONS {
                        self.alignment_edge_observations
                            .push_back(AlignmentEdgeObservation {
                                pair: [i, j],
                                outcome,
                                completed,
                            });
                    } else {
                        self.alignment_edge_history_omitted += 1;
                    }
                    if self.alignment_current_pair == Some([i, j]) {
                        self.alignment_current_pair = None;
                    }
                    self.processing_frame = Some(j);
                    self.record(format!(
                        "{completed} / {total} comparisons · {accepted} accepted fits"
                    ));
                }
            }
            Some("align-result") => {
                if matches!(
                    self.alignment_phase,
                    Some(AlignmentPhase::Complete | AlignmentPhase::Bypassed)
                ) {
                    return;
                }
                let (Some(reference), Some(placed), Some(refused)) =
                    (number("reference"), number("placed"), number("refused"))
                else {
                    return;
                };
                let Some(source) = field("source") else {
                    return;
                };
                let bypassed = matches!(source, "off" | "refused");
                if !matches!(source, "solved" | "cache" | "override" | "off" | "refused")
                    || total != frames
                    || reference >= frames
                    || placed > frames
                    || refused > frames
                    || if bypassed {
                        placed != 0 || refused != 0
                    } else {
                        placed + refused != frames
                    }
                {
                    return;
                }
                self.frames_total = Some(frames);
                self.advance(Stage::Alignment);
                self.alignment_source = Some(source.into());
                self.alignment_phase = Some(if bypassed {
                    AlignmentPhase::Bypassed
                } else {
                    AlignmentPhase::Complete
                });
                self.alignment_phase_history
                    .insert(self.alignment_phase.unwrap());
                self.alignment_current_pair = None;
                if bypassed {
                    self.placed = None;
                    self.refused = None;
                    self.reference_frame = None;
                    self.processing_frame = None;
                } else {
                    self.placed = Some(placed);
                    self.refused = Some(refused);
                    self.reference_frame = Some(reference);
                    self.processing_frame = Some(reference);
                }
                self.record(if bypassed {
                    format!("Alignment bypassed · {source}")
                } else {
                    format!("{placed} / {frames} placed · {refused} refused · {source}")
                });
            }
            _ => (),
        }
    }
}

fn dimensions(text: &str) -> Option<[usize; 2]> {
    let mut words = text.split_whitespace();
    let width = words.next()?.parse().ok()?;
    if words.next()? != "x" {
        return None;
    }
    let height = words.next()?.trim_end_matches(',').parse().ok()?;
    (width > 0 && height > 0).then_some([width, height])
}

fn numeric_list(text: &str, percentages: bool) -> Option<Vec<f32>> {
    let text = text.split('(').next()?;
    let values = text
        .split_whitespace()
        .map(|word| {
            let word = if percentages {
                word.strip_suffix('%')?
            } else {
                word
            };
            let value = word.parse::<f32>().ok()?;
            if !value.is_finite() || value < 0.0 || percentages && value > 100.0 {
                return None;
            }
            Some(if percentages { value / 100.0 } else { value })
        })
        .collect::<Option<Vec<_>>>()?;
    (!values.is_empty()).then_some(values)
}

fn memory_plan(text: &str) -> Option<MemoryPlan> {
    let plan = MemoryPlan {
        chunks: number_before(text, " canonical chunks")?,
        frame_workers: number_before(text, " reusable frame worker")?,
        retained_accumulators: number_before(text, " retained")?,
        scratch_accumulators: number_before(text, " scratch accumulator")?,
        threads: number_before(text, " execution threads")?,
    };
    (plan.chunks > 0 && plan.frame_workers > 0 && plan.threads > 0).then_some(plan)
}

fn coverage_plan(text: &str) -> Option<CoveragePlan> {
    if text.contains("every frame covers the whole grid")
        || text.contains("every frame already covers the whole grid")
    {
        return Some(CoveragePlan::Whole);
    }
    if text.starts_with("WARNING -- could not fit a fully covered grid") {
        return Some(CoveragePlan::Uncovered);
    }
    if let Some(rest) = text.strip_prefix("field of view scaled to ") {
        let scale = rest.split_whitespace().next()?.parse::<f32>().ok()?;
        return (scale.is_finite() && scale > 0.0 && scale <= 1.0)
            .then_some(CoveragePlan::Scaled(scale));
    }
    let rest = text.strip_prefix("CROPPED to the region EVERY frame covers -- ")?;
    let [width, height] = dimensions(rest)?;
    let origin = rest.split_once("plane px at (")?.1;
    let (x, origin) = origin.split_once(", ")?;
    let (y, grid) = origin.split_once(") of ")?;
    let (x, y) = (x.parse::<usize>().ok()?, y.parse::<usize>().ok()?);
    let [grid_width, grid_height] = dimensions(grid.trim_end_matches(','))?;
    if x.checked_add(width)? > grid_width || y.checked_add(height)? > grid_height {
        return None;
    }
    Some(CoveragePlan::Cropped {
        width,
        height,
        x,
        y,
        grid_width,
        grid_height,
    })
}

/// The render log's summary lines (engine key, label shown), in the order
/// shown: what ran, on what, how long each stage took and what was reused.
pub(crate) const SUMMARY_LINES: &[(&str, &str)] = &[
    ("build", "Build"),
    ("frames", "Frames"),
    ("alignment", "Alignment"),
    ("gpu fold", "GPU fold"),
    ("decode ahead", "Decoding"),
    ("file reads", "File reads"),
    ("archive checks", "Archive checks"),
    ("group journal", "Four-shot journal"),
    ("highlights", "Highlights"),
    // I6: the members' stillness, kept for the rig log (X17).
    ("stillness", "Stillness"),
    // Frontier P4 step 1: what was done with each four-shot group.
    ("four-shot groups", "Four-shot groups"),
    // Lane frame-blur: the capture checker's verdict, as the render read it
    // from the capture's check record.
    ("moved", "Moved while shooting"),
    // Lane qf-lightwarn: the light's steps, as the render read them from the
    // capture checker's journal (the warning, or what was compared).
    ("light", "Light"),
    ("folded", "Fold"),
    ("collapse+write", "Collapse and write"),
    ("total", "Total"),
];

/// The lateral-colour refinement's state from a `CA refinement :` line, when
/// the line decides it (a measured fit waits for its APPLIED line).
/// The engine's reason token (`reason=`, `strehl-cli/src/ui-progress.rs`)
/// as words, at most 160 characters (X58). A token with `%` escapes is
/// exact: `-` was a space, `%2D` a minus. An older engine's token wrote `-`
/// for both, and `_` for brackets and the like. There a `-` before a digit
/// that follows `-`, `_`, `(` or the start reads as a minus sign, and an `_`
/// opening a number after a space, paired with one closing a number before
/// a space, `,` or `)`, reads as the `[` and `]` of a printed list; any
/// other `_` stays. At most `limit` characters.
fn words_of(token: &str, limit: usize) -> String {
    let words = if token.contains('%') {
        let mut bytes = Vec::with_capacity(token.len());
        let raw = token.as_bytes();
        let mut i = 0;
        while i < raw.len() {
            let hex = (raw[i] == b'%')
                .then(|| token.get(i + 1..i + 3))
                .flatten()
                .and_then(|h| u8::from_str_radix(h, 16).ok());
            match (raw[i], hex) {
                (b'%', Some(byte)) => {
                    bytes.push(byte);
                    i += 3;
                    continue;
                }
                (b'-', _) => bytes.push(b' '),
                (b, _) => bytes.push(b),
            }
            i += 1;
        }
        String::from_utf8_lossy(&bytes).into_owned()
    } else {
        let chars: Vec<char> = token.chars().collect();
        let minus: Vec<bool> = (0..chars.len())
            .map(|i| {
                chars[i] == '-'
                    && chars.get(i + 1).is_some_and(char::is_ascii_digit)
                    && (i == 0 || matches!(chars[i - 1], '-' | '_' | '('))
            })
            .collect();
        let space = |j: usize| chars[j] == '-' && !minus[j];
        let opens = |i: usize| {
            (i == 0 || space(i - 1) || chars[i - 1] == '(')
                && (chars
                    .get(i + 1)
                    .is_some_and(|c| c.is_ascii_digit() || *c == '(')
                    || minus.get(i + 1).copied().unwrap_or(false))
        };
        let closes = |i: usize| {
            i > 0
                && (chars[i - 1].is_ascii_digit() || chars[i - 1] == ')')
                && (i + 1 == chars.len() || space(i + 1) || matches!(chars[i + 1], ',' | ')'))
        };
        // Brackets only as a pair: a lone `_` after a number may have been
        // a `%` or a unit.
        let mut bracket = vec![None; chars.len()];
        let mut open = None;
        for i in (0..chars.len()).filter(|&i| chars[i] == '_') {
            if open.is_some() && closes(i) {
                bracket[open.take().unwrap()] = Some('[');
                bracket[i] = Some(']');
            } else {
                open = opens(i).then_some(i);
            }
        }
        (0..chars.len())
            .map(|i| match chars[i] {
                '-' if !minus[i] => ' ',
                c => bracket[i].unwrap_or(c),
            })
            .collect()
    };
    words.chars().take(limit).collect()
}

/// [`reason_words`] for a reason token, at most 160 characters.
pub(crate) fn reason_words(token: &str) -> String {
    words_of(token, 160)
}

/// The engine's plain words for a skipped restoration (`plain=`, lane
/// restore-short): one short paragraph, so a longer limit than a reason's
/// (the engine writes at most 480 characters).
fn plain_words(token: &str) -> String {
    words_of(token, 480)
}

fn fringe_state(value: &str) -> Option<(bool, String)> {
    if value.starts_with("NOT APPLIED") {
        return Some((
            false,
            "Not applied: the quick preview gave no fit; rendered with the lens profile alone"
                .into(),
        ));
    }
    if value.starts_with("REUSED -- the earlier render applied none") {
        return Some((
            false,
            "Not applied: reused from an earlier render that applied none".into(),
        ));
    }
    if value.starts_with("REUSED from the earlier render") {
        return Some((true, "Reused from the earlier render of this stack".into()));
    }
    None
}

fn leading_usize(text: &str) -> Option<usize> {
    text.split_whitespace().next()?.parse().ok()
}

fn number_after(text: &str, marker: &str) -> Option<usize> {
    let rest = text.split_once(marker)?.1;
    rest.split(|character: char| !character.is_ascii_digit())
        .next()?
        .parse()
        .ok()
}

fn number_before(text: &str, marker: &str) -> Option<usize> {
    text.split_once(marker)?
        .0
        .split_whitespace()
        .last()?
        .parse()
        .ok()
}

/// Keep at most three trailing bytes while a UTF-8 character spans file reads.
#[derive(Default)]
pub(crate) struct Utf8LogDecoder {
    pending: Vec<u8>,
}

impl Utf8LogDecoder {
    pub(crate) fn decode(&mut self, bytes: &[u8], finished: bool) -> String {
        self.pending.extend_from_slice(bytes);
        let mut decoded = String::new();
        let mut offset = 0;
        while offset < self.pending.len() {
            match std::str::from_utf8(&self.pending[offset..]) {
                Ok(text) => {
                    decoded.push_str(text);
                    offset = self.pending.len();
                }
                Err(error) => {
                    let end = offset + error.valid_up_to();
                    decoded.push_str(
                        std::str::from_utf8(&self.pending[offset..end])
                            .expect("validated UTF-8 prefix"),
                    );
                    offset = end;
                    match error.error_len() {
                        Some(length) => {
                            decoded.push('\u{fffd}');
                            offset += length;
                        }
                        None if finished => {
                            decoded.push('\u{fffd}');
                            offset = self.pending.len();
                        }
                        None => break,
                    }
                }
            }
        }
        self.pending.drain(..offset);
        decoded
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// X58: the scarab's highlight reason, from the engine's new token and
    /// from the token its 2026-12-04 log carries.
    #[test]
    fn reason_tokens_keep_their_minus_signs() {
        let new = "its-shift-against-the-base-group-is-unmeasurable-(structure-0.00,-offset-\
                   (0,-0),-remainder-%5B%2D1.81,-%2D4.47%5D-px,-flux-ratio-1.031)";
        assert_eq!(
            reason_words(new),
            "its shift against the base group is unmeasurable (structure 0.00, offset (0, 0), \
             remainder [-1.81, -4.47] px, flux ratio 1.031)"
        );
        assert_eq!(reason_words("a%3Db-50%25-%C2%B5m"), "a=b 50% µm");
        // A stray `%` is kept.
        assert_eq!(reason_words("50%-of%ZZ"), "50% of%ZZ");
        let old = "its-shift-against-the-base-group-is-unmeasurable-(structure-0.00,-offset-\
                   (0,-0),-remainder-_-1.81,--4.47_-px,-flux-ratio-1.031)";
        assert_eq!(
            reason_words(old),
            "its shift against the base group is unmeasurable (structure 0.00, offset (0, 0), \
             remainder [-1.81, -4.47] px, flux ratio 1.031)"
        );
        // Other underscores in an old token stay.
        assert_eq!(
            reason_words("ratio-50_-of-max_size"),
            "ratio 50_ of max_size"
        );
        assert_eq!(reason_words("at-_3,-4_-and-_5_"), "at [3, 4] and [5]");
        assert_eq!(reason_words("a-_b_-c"), "a _b_ c");
        assert_eq!(reason_words("-2.5-stops-under"), "-2.5 stops under");
        assert_eq!(reason_words("by-1.5-px"), "by 1.5 px");
        let mut progress = PipelineProgress::default();
        progress.ingest(&format!(
            "STREHL_UI_PROGRESS event=highlights planes=182 used=94 ceiling=raised reason={new}\n"
        ));
        assert!(
            progress
                .highlights
                .unwrap()
                .fact()
                .contains("remainder [-1.81, -4.47] px")
        );
    }

    #[test]
    fn regional_repair_progress_is_actual_work_and_never_rewinds_global_counts() {
        let mut progress = PipelineProgress {
            frames_total: Some(197),
            frames_processed: Some(197),
            stage: Stage::Merge,
            ..Default::default()
        };
        progress.ingest("STREHL_UI_PROGRESS event=source-repair region=0 regions=2 first=40 last=49 index=40 completed=0 accepted=0 total=10 state=started\n");
        assert_eq!(progress.stage, Stage::Rendering);
        assert_eq!(progress.frames_total, Some(197));
        assert_eq!(progress.frames_processed, Some(197));
        progress.ingest("STREHL_UI_PROGRESS event=source-repair region=0 regions=2 first=40 last=49 index=45 completed=6 accepted=4 total=10 state=folded\n");
        let observed = progress.source_repair.unwrap();
        assert_eq!(observed.completed, 6);
        assert_eq!(observed.accepted, 4);
        for invalid in [
            "region=0 regions=2 first=40 last=49 index=41 completed=2 accepted=2 total=10 state=folded",
            "region=0 regions=2 first=40 last=49 index=45 completed=6 accepted=7 total=10 state=folded",
            "region=0 regions=2 first=40 last=49 index=45 completed=6 accepted=4 total=10 state=finished",
            "region=0 regions=2 first=40 last=49 index=45 completed=6 accepted=4 total=197 state=folded",
        ] {
            progress.ingest(&format!(
                "STREHL_UI_PROGRESS event=source-repair {invalid}\n"
            ));
            assert_eq!(progress.source_repair, Some(observed));
        }
        progress.ingest("STREHL_UI_PROGRESS event=source-repair region=0 regions=2 first=40 last=49 index=49 completed=10 accepted=8 total=10 state=finished\n");
        assert!(progress.source_repair.unwrap().finished);
        progress.ingest("STREHL_UI_PROGRESS event=source-repair region=1 regions=2 first=80 last=80 index=80 completed=0 accepted=0 total=1 state=started\n");
        assert_eq!(progress.source_repair.unwrap().region, 1);
        assert!(!progress.source_repair.unwrap().finished);
    }

    /// Q40: whether the lateral-colour refinement went into the render, from
    /// each of the engine's outcomes (lines as `merge_cmd.rs` prints them).
    #[test]
    fn the_fringe_refinement_outcome_is_read_from_the_log() {
        let state = |log: &str| {
            let mut progress = PipelineProgress::default();
            progress.ingest("CA refinement   : PREVIEW pass over every 8th of 1548 frames, measuring the lateral CA the profile leaves (default; --refine-ca=off skips it)\n");
            progress.ingest(log);
            progress.fringe
        };
        let applied = state(
            "CA refinement   : measured red t (+0.058, -0.064) px, scale +366.5 ppm (268 of 272 tiles, rms 0.122 px)\n                  measured blue t (+0.010, -0.020) px, scale -120.0 ppm (268 of 272 tiles, rms 0.130 px)\n                  APPLIED on top of the profile for the render below\n                  exact red 0.0003665 0.058 -0.064 blue -0.00012 0.01 -0.02 (scale, tx, ty)\n",
        );
        assert!(applied.is_some_and(|(on, _)| on));
        let bounds = state(
            "CA refinement   : measured red t (+2.0, 0.0) px, scale +9000.0 ppm (1 of 1 tiles, rms 0.1 px)\n                  measured blue t (+0.0, 0.0) px, scale +0.0 ppm (1 of 1 tiles, rms 0.1 px)\n                  NOT APPLIED -- beyond the bounds (2000 ppm, 1.5 px)\n",
        )
        .unwrap();
        assert!(!bounds.0 && bounds.1.contains("(2000 ppm, 1.5 px)"));
        let none = state("CA refinement   : NOT APPLIED -- the preview gave no fit (too little structure, or an output mode the preview cannot measure); rendering with the profile alone\n").unwrap();
        assert!(!none.0 && none.1.contains("no fit"));
        let mut reused = PipelineProgress::default();
        reused
            .ingest("CA refinement   : REUSED from the earlier render (exact); no preview pass\n");
        assert!(reused.fringe.as_ref().is_some_and(|(on, _)| *on));
        reused.ingest(
            "CA refinement   : REUSED -- the earlier render applied none; no preview pass\n",
        );
        assert!(reused.fringe.as_ref().is_some_and(|(on, _)| !*on));
        // A measured fit with no verdict line yet decides nothing, and a
        // render that never refined (refine-ca off) has no row.
        assert_eq!(
            state(
                "CA refinement   : measured red t (+0.1, 0.0) px, scale +1.0 ppm (9 of 9 tiles, rms 0.1 px)\n"
            ),
            None
        );
        assert_eq!(PipelineProgress::default().fringe, None);
    }

    /// U29: a saved render's summary, the full pass's values and not the
    /// lateral-colour preview's (lines from the 2026-11-26 dragonfly's log).
    #[test]
    fn the_summary_keeps_the_full_pass_not_the_preview() {
        let mut progress = PipelineProgress::default();
        progress.ingest(
            "build           : strehl 0.1.0-alpha.6 (desktop-91cc19f0619a9ac4)\n\
             alignment      : 501 of 1008 pairs from the edge journal (3.4 s)\n\
             CA refinement   : PREVIEW pass over every 8th of 952 frames, measuring the lateral CA the profile leaves (default; --refine-ca=off skips it)\n\
             frames          : 151 from D:\\StrehlCaptures\\stack  (first decode 0.02 s)\n\
             folded          : 19 / 151 frames in 12.0 s (0.63 s per frame, 32 execution threads)\n\
             total           : 13.1 s\n\
             CA refinement   : measured red t (+0.106, -0.090) px, scale +145.4 ppm (488 of 497 tiles, rms 0.205 px)\n\
             frames          : 151 from D:\\StrehlCaptures\\stack  (first decode 0.03 s)\n\
             alignment       : ON (sidecar), reference frame 75, 151 placed / 0 refused, 0.0 s\n\
             gpu fold        : ON, NVIDIA GeForce RTX 5090 (2364 MB device memory); bit-identical to the CPU fold\n\
             highlights      : plane 1: its exposure ratio was refused: only 0 patches are well exposed in both groups (need 12); this plane is the base exposure alone\n\
             group journal   : 151 measurements reused, 0 measured and kept\n\
             highlights      : 132 planes fused, 19 the base exposure alone; 4.1 s\n\
             folded          : 151 / 151 frames in 20.2 s (0.13 s per frame, 32 execution threads)\n\
             collapse+write  : 3.0 s\n\
             total           : 27.7 s\n",
        );
        let get = |label: &str| {
            progress
                .summary
                .iter()
                .find(|(l, _)| *l == label)
                .map(|(_, v)| v.as_str())
        };
        assert_eq!(
            get("Fold"),
            Some("151 / 151 frames in 20.2 s (0.13 s per frame, 32 execution threads)")
        );
        assert_eq!(get("Total"), Some("27.7 s"));
        assert!(get("Alignment").is_some_and(|v| v.starts_with("ON (sidecar)")));
        assert!(get("Highlights").is_some_and(|v| v.starts_with("132 planes fused")));
        assert!(get("Frames").is_some_and(|v| v.ends_with("(first decode 0.03 s)")));
        let order: Vec<&str> = progress.summary.iter().map(|(l, _)| *l).collect();
        assert_eq!(
            order,
            [
                "Build",
                "Frames",
                "Alignment",
                "GPU fold",
                "Four-shot journal",
                "Highlights",
                "Fold",
                "Collapse and write",
                "Total"
            ]
        );
        assert!(
            progress
                .summary_text()
                .starts_with("Build: strehl 0.1.0-alpha.6")
        );
    }

    /// Frontier P4 step 1: the engine's four-shot line reaches the stack
    /// report's summary, after the stillness line.
    #[test]
    fn the_four_shot_line_is_a_summary_line() {
        let mut progress = PipelineProgress::default();
        progress.ingest(
            "stillness       : base members 0.051 / 0.083 px rms across / down over 30 groups (I6: each member against its mean placement over the stack, the actuator's own offsets removed; the estimator alone reads about 0.02)\n\
             four-shot groups: 52 groups: 30 assembled from four shots (30 with residuals compensated to first order), 22 rebuilt from measured positions (22 from 4 shots), 0 folded as one shot; refused: 15 offsets do not cover the four CFA parities, 4 witness pairs misregistered, 2 witness tiles disagree locally, 1 offsets unmeasurable; members' residuals 0.310 / 0.120 photosite rms down / across over 48 groups\n\
             total           : 27.7 s\n",
        );
        let order: Vec<&str> = progress.summary.iter().map(|(l, _)| *l).collect();
        assert_eq!(order, ["Stillness", "Four-shot groups", "Total"]);
        assert!(
            progress.summary[1]
                .1
                .starts_with("52 groups: 30 assembled from four shots")
        );
    }

    /// Review of lane p4a: the four-shot line is kept whole, its residuals
    /// last (the line of the frontier product stack with the windows
    /// clause, 519 characters).
    #[test]
    fn the_four_shot_line_is_kept_whole() {
        let line = "four-shot groups: 52 groups: 31 assembled from four shots (31 with residuals compensated to first order), 21 rebuilt from measured positions (17 from 4 shots, 3 from 3 shots, 1 from 2 shots), 0 folded as one shot; refused: 15 offsets do not cover the four CFA parities, 4 witness pairs misregistered, 2 witness tiles disagree locally; 1 of 1 the witness could not place placed from their own windows (STREHL_PIXEL_SHIFT_OFFSETS=windows); members' residuals 0.268 / 0.120 photosite rms down / across over 49 groups";
        let mut progress = PipelineProgress::default();
        progress.ingest(&format!("{line}\n"));
        let value = &progress.summary[0].1;
        assert!(value.ends_with("over 49 groups"), "{value}");
        assert_eq!(value.len(), line.len() - "four-shot groups: ".len());
    }

    /// Q29: the four-shot banner and the per-plane demotions of a render log
    /// (lines as in the 2026-11-28 stack's), not those of the lateral-colour
    /// preview pass before it.
    #[test]
    fn four_shot_demotions_are_counted_from_the_log() {
        let mut progress = PipelineProgress::default();
        progress.ingest("CA refinement   : PREVIEW pass over every 8th of 1548 frames, measuring the lateral CA the profile leaves (default; --refine-ca=off skips it)\n");
        progress.ingest("pixel shift     : REMOSAIC (STREHL_PIXEL_SHIFT) -- 27 focal planes: 27 four-shot groups assembled from measured channels at the gather, 0 single-shot, 0 incomplete (first durable member as an ordinary frame).\n");
        progress.ingest("pixel shift     : frame 80 demoted to member 1: offsets [(0, -2), (1, -2), (1, -1)] do not cover the four CFA parities: a shot slipped by a whole photosite\n");
        progress.ingest("CA refinement   : measured red t (+0.058, -0.064) px, scale +366.5 ppm (268 of 272 tiles, rms 0.122 px)\n");
        assert_eq!(progress.four_shot_groups, None, "the preview's banner");
        assert!(progress.demoted.is_empty(), "the preview's demotion");
        progress.ingest("pixel shift     : REMOSAIC (STREHL_PIXEL_SHIFT) -- 216 focal planes: 216 four-shot groups assembled from measured channels at the gather, 0 single-shot, 0 incomplete (first durable member as an ordinary frame).\n");
        progress.ingest("pixel shift     : frame 7 demoted to member 1: witness tiles disagree locally by 0.56 px at p99 (limit 0.51): motion, a focus slip or a wrong member\n");
        progress.ingest("pixel shift     : frame 76 demoted to member 1: offsets [(0, -1), (1, -1), (1, -1)] do not cover the four CFA parities: a shot slipped by a whole photosite\n");
        progress.ingest("pixel shift     : frame 7 demoted to member 1: witness tiles disagree locally by 0.56 px at p99 (limit 0.51): motion, a focus slip or a wrong member\n");
        assert_eq!(progress.four_shot_groups, Some(216));
        assert_eq!(progress.demoted.len(), 2, "one entry a plane");
        assert!(progress.demoted[&76].contains("whole photosite"));
        assert!(progress.rebuilt.is_empty());
        // N11: the slipped plane rebuilt from measured positions.
        progress.ingest("pixel shift     : frame 76 assembled from measured positions (STREHL_PIXEL_SHIFT_ASSEMBLY, refused by the gate): 3 of 3 members placed (mean weight 1.00); green variance 0.520 of a sample (1.04 x an assembled plane), red 0.700, blue 0.700; 0.0000 % of sites clipped\n");
        assert_eq!(progress.rebuilt.iter().copied().collect::<Vec<_>>(), [76]);
    }

    // Retained output: outputs/strehl-1792271060583-37452-0/render.log.
    const LOG: &str = "align: track prior on, lambda=1 huber=Some(1.0) px\n\
camera          : ILCE-7CM2\n\
noise model     : PROVENANCE=Profile -- camera profile at ISO 100. Trustworthy for ranking.\n\
frames          : 259 from D:\\capture  (first decode 0.13 s)\n\
bands           : 7 Laplacian levels + 1 base, coarsest 28 x 19\n\
alignment       : ON (solved), reference frame 129, 259 placed / 0 refused, 63.9 s\n\
  held-out err  : 2.728 px   resampler: CatmullRom\n\
memory plan     : 4 canonical chunks, 1 reusable frame worker, 1 retained + 1 scratch accumulator, 4 execution threads\n\
folded          : 259 / 259 frames in 344.6 s (1.33 s per frame, 4 execution threads)\n\
tone            : black 0.01568, white 0.51089 (linear), contrast 0.55\n\
wrote           : result.partial.tiff (7032 x 4688, 16-bit RGB)\n";

    /// The restoration's report, as the engine writes it, becomes the Stack
    /// station's check; a malformed one is ignored.
    #[test]
    fn the_optical_restoration_report_names_a_stored_fit() {
        let mut progress = PipelineProgress::default();
        progress.ingest(
            "STREHL_UI_PROGRESS event=optical-restore state=stored cutoff=0.776 \
             from=stack-1795433406862-8651 from_focus=31239 focus=25175 fitted=0.900\n",
        );
        let report = progress.optical_restore.clone().unwrap();
        assert_eq!(
            report,
            OpticalRestore::Stored {
                cutoff: 0.776,
                from: "stack-1795433406862-8651".into(),
                from_focus: 31239.0,
                focus: 25175.0,
                why: None,
                fit: None,
            }
        );
        assert!(report.fact().contains("stack-1795433406862-8651"));
        assert!(report.fact().ends_with("could not measure its own"));
        // Hunt log Q25 and Q60: a newer engine says why, and which fit.
        progress.ingest(
            "STREHL_UI_PROGRESS event=optical-restore state=stored cutoff=0.776 \
             from=stack-1795433406862-8651 from_focus=31239 focus=25175 fitted=0.900 \
             why=own-fit-at-limit fit_origin=measured fit_build=0.1.0-alpha.6 \
             fit_recorded=1796000000000 tiles=9 planned=12 hot=0 glints=carried \
             rise=4.15 budget=1.70 rise_within=no\n",
        );
        let report = progress.optical_restore.clone().unwrap();
        assert!(
            report
                .fact()
                .ends_with("could not measure its own (its own fits reached the limit)"),
            "{}",
            report.fact()
        );
        assert!(matches!(
            &report,
            OpticalRestore::Stored { fit: Some(f), .. } if f == "measured 0.1.0-alpha.6 1796000000000"
        ));
        assert_eq!(progress.restore_over_budget, Some((4.15, 1.70)));
        progress.ingest(
            "STREHL_UI_PROGRESS event=optical-restore state=measured cutoff=0.740 \
             rise=1.20 budget=1.70 rise_within=yes\n",
        );
        assert_eq!(progress.restore_over_budget, None);
        progress.ingest("STREHL_UI_PROGRESS event=optical-restore state=measured cutoff=0.740\n");
        assert_eq!(
            progress.optical_restore,
            Some(OpticalRestore::Measured { cutoff: 0.740 })
        );
        progress.ingest(
            "STREHL_UI_PROGRESS event=optical-restore state=off reason=its-depth-measurement-failed\n",
        );
        assert_eq!(
            progress.optical_restore.as_ref().unwrap().fact(),
            "Not restored: its depth measurement failed"
        );
        progress.ingest("STREHL_UI_PROGRESS event=optical-restore state=stored cutoff=0.7\n");
        assert!(
            matches!(progress.optical_restore, Some(OpticalRestore::Off { .. })),
            "an incomplete report is ignored"
        );
    }

    /// Lane restore-short: the engine's line for the weevil's 11-plane window
    /// as candidate 10 writes it shows the reason cut before its end; with
    /// `plain=` (`STREHL_RESTORE_SAY_WHY=on`) the check shows the plain words.
    #[test]
    fn a_skipped_restoration_reads_in_plain_words_when_the_engine_gives_them() {
        let today = "STREHL_UI_PROGRESS event=optical-restore state=off \
                     reason=optical-restoration:-only-5-usable-in%2Dfocus-tiles,-fewer-than-the-8-\
                     this-stack-needs-to-measure-its-own-cutoff-(STREHL_RESTORE_STORED_WHEN_SHORT-is-\
                     on%3B-its-own-";
        let mut progress = PipelineProgress::default();
        progress.ingest(&format!("{today}\n"));
        let fact = progress.optical_restore.as_ref().unwrap().fact();
        assert!(
            fact.starts_with("Not restored: optical restoration: only 5"),
            "{fact}"
        );
        assert!(fact.contains("is on; its own"), "{fact}");
        assert!(
            !fact.contains("stored fit can"),
            "the reason is lost: {fact}"
        );
        progress.ingest(&format!(
            "{today} plain=of-28-areas-sharp-enough-to-measure-the-lens,-23-were-too-bright-(near-\
             clipping),-leaving-5-of-the-8-it-needs,-and-no-checked-lens-value-is-saved-for-this-\
             lens-and-aperture-near-this-focus.-Fine-detail-is-softer-than-in-a-restored-picture.\n"
        ));
        assert_eq!(
            progress.optical_restore.as_ref().unwrap().fact(),
            "Not restored: of 28 areas sharp enough to measure the lens, 23 were too bright (near \
             clipping), leaving 5 of the 8 it needs, and no checked lens value is saved for this \
             lens and aperture near this focus. Fine detail is softer than in a restored picture."
        );
    }

    /// Lane restore-gear, round 4: a flagged lens-cutoff check reads in words.
    #[test]
    fn a_flagged_cutoff_check_is_read_in_words_and_ok_is_not_shown() {
        let mut progress = PipelineProgress::default();
        progress.ingest(
            "STREHL_UI_PROGRESS event=optical-restore state=stored cutoff=0.399 from=s from_focus=56360 \
             focus=56360 tiles=7 planned=7 hot=0 glints=carried \
             check=own-fit-1.12-of-cutoff-used,signal-past-cutoff-2.10\n",
        );
        assert_eq!(
            progress.restore_check.as_deref(),
            Some(
                "Lens value: the saved value is 11 % below what this stack shows, so it may be \
                 over-sharpened; this stack shows fine detail beyond what that value allows, so it looks \
                 too low. Look at edges and glints, and check that the lens, converter, aperture and \
                 focus are as recorded."
            )
        );
        progress.ingest(
            "STREHL_UI_PROGRESS event=optical-restore state=stored cutoff=0.572 from=s from_focus=56360 \
             focus=56360 tiles=7 planned=7 hot=0 glints=carried check=own-fit-0.79-of-cutoff-used\n",
        );
        assert_eq!(
            progress.restore_check.as_deref(),
            Some(
                "Lens value: the saved value is 27 % above what this stack shows, so it was restored more \
                 gently than it could be. Check that the lens, converter, aperture and focus are as \
                 recorded."
            )
        );
        progress.ingest(
            "STREHL_UI_PROGRESS event=optical-restore state=measured cutoff=0.464 tiles=33 \
             planned=40 hot=7 glints=carried check=ok\n",
        );
        assert_eq!(progress.restore_check, None);
    }

    /// Plan GU1: the restoration's tiles and glints, the in-focus census and
    /// the highlight ceiling; an older engine's lines still read as before.
    #[test]
    fn the_specular_subject_checks_are_read_and_older_lines_still_work() {
        let mut progress = PipelineProgress::default();
        progress.ingest(
            "STREHL_UI_PROGRESS event=optical-restore state=measured cutoff=0.740 \
             tiles=36 planned=200 hot=164 glints=carried\n",
        );
        assert_eq!(
            progress.optical_restore,
            Some(OpticalRestore::Measured { cutoff: 0.740 })
        );
        let tiles = progress.restore_tiles.unwrap();
        assert_eq!(
            tiles.fact(),
            "36 of 200 tiles measured (164 near clipping) \u{b7} glints carried around the filter"
        );
        progress.ingest(
            "STREHL_UI_PROGRESS event=optical-restore state=measured cutoff=0.740 \
             tiles=200 planned=200 hot=0 glints=guarded\n",
        );
        assert_eq!(
            progress.restore_tiles.unwrap().fact(),
            "200 of 200 tiles measured \u{b7} glints held out by the highlight guard"
        );
        // An older engine: no tiles, and none are kept from a previous line.
        progress.ingest("STREHL_UI_PROGRESS event=optical-restore state=measured cutoff=0.700\n");
        assert_eq!(
            progress.optical_restore,
            Some(OpticalRestore::Measured { cutoff: 0.700 })
        );
        assert_eq!(progress.restore_tiles, None);

        progress.ingest(
            "STREHL_UI_PROGRESS event=alignment-census span4=0.264 ordinary_span4=0.421 \
             score=0.500 ordinary_score=0.610 chosen=infocus\n",
        );
        assert_eq!(
            progress.alignment_census.unwrap().fact(),
            "In-focus census 0.26 px (ordinary map 0.42 px) \u{b7} in-focus map chosen"
        );
        progress.ingest(
            "STREHL_UI_PROGRESS event=alignment-census span4=na ordinary_span4=0.432 \
             score=0.700 ordinary_score=0.610 chosen=ordinary\n",
        );
        assert_eq!(
            progress.alignment_census.unwrap().fact(),
            "In-focus census not measured (ordinary map 0.43 px) \u{b7} ordinary map chosen"
        );
        progress.ingest(
            "STREHL_UI_PROGRESS event=alignment-census span4=0.2 ordinary_span4=0.4 \
             score=0.5 ordinary_score=0.6 chosen=maybe\n",
        );
        assert!(
            !progress.alignment_census.unwrap().infocus_chosen,
            "a malformed census is ignored"
        );

        progress.ingest(
            "STREHL_UI_PROGRESS event=highlights planes=182 used=181 ceiling=raised \
             reason=ratio-refused\n",
        );
        let h = progress.highlights.clone().unwrap();
        assert_eq!(h.ceiling_raised, Some(true));
        assert_eq!(
            h.fact(),
            "Used on 181 of 182 planes; plane not fused: ratio refused; the fused planes raised \
             the white ceiling, so an unfused plane's clipped glints may render coloured"
        );
        progress.ingest(
            "STREHL_UI_PROGRESS event=highlights planes=182 used=181 ceiling=held \
             reason=ratio-refused\n",
        );
        assert!(
            progress
                .highlights
                .as_ref()
                .unwrap()
                .fact()
                .ends_with("held at the clip, so unfused glints stay white")
        );
        progress.ingest("STREHL_UI_PROGRESS event=highlights planes=151 used=151\n");
        assert_eq!(progress.highlights.as_ref().unwrap().ceiling_raised, None);

        progress.ingest("STREHL_UI_PROGRESS event=gamut-knee share=0.0084 limit=1.42\n");
        assert_eq!(
            progress.gamut_knee.unwrap().fact(),
            "0.84 % of samples brought into sRGB by the knee (limit 1.42)"
        );
        progress.ingest("STREHL_UI_PROGRESS event=gamut-knee share=2 limit=1.42\n");
        assert_eq!(
            progress.gamut_knee.unwrap().share,
            0.0084,
            "a share over 1 is ignored"
        );
    }

    #[test]
    fn the_highlight_groups_use_is_reported_for_the_checks() {
        let mut progress = PipelineProgress::default();
        progress.ingest("STREHL_UI_PROGRESS event=highlights planes=151 used=151\n");
        let h = progress.highlights.clone().unwrap();
        assert!(h.complete());
        assert_eq!(h.fact(), "Used on 151 of 151 planes");
        progress.ingest(
            "STREHL_UI_PROGRESS event=highlights planes=151 used=0 \
             reason=its-exposure-ratio-was-refused\n",
        );
        let h = progress.highlights.clone().unwrap();
        assert!(!h.complete());
        assert_eq!(
            h.fact(),
            "Used on 0 of 151 planes; plane not fused: its exposure ratio was refused"
        );
        progress.ingest("STREHL_UI_PROGRESS event=highlights planes=3 used=4\n");
        assert_eq!(
            progress.highlights,
            Some(h),
            "an impossible report is ignored"
        );
        // Lane qf-pinned: planes still clipped in the shortest exposure.
        progress.ingest(
            "STREHL_UI_PROGRESS event=highlights planes=135 used=135 clipped_planes=128 \
             clipped_first=4 clipped_last=137\n",
        );
        let h = progress.highlights.clone().unwrap();
        assert!(h.complete() && !h.clean());
        assert_eq!(
            h.fact(),
            "Used on 135 of 135 planes; highlights still clipped in the shortest exposure on 128 \
             planes (4 to 137); colour there is not true"
        );
        progress.ingest(
            "STREHL_UI_PROGRESS event=highlights planes=135 used=135 clipped_planes=1 \
             clipped_first=40 clipped_last=40 clipped_hue=lift\n",
        );
        assert!(
            progress
                .highlights
                .as_ref()
                .unwrap()
                .fact()
                .ends_with("on plane 40; colour there is not true (clipped colours lifted)")
        );
        // The first build's token, or a malformed span, reads as nothing.
        progress
            .ingest("STREHL_UI_PROGRESS event=highlights planes=135 used=135 clipped=3251229\n");
        assert!(progress.highlights.as_ref().unwrap().clean());
        progress.ingest(
            "STREHL_UI_PROGRESS event=highlights planes=135 used=135 clipped_planes=2 \
             clipped_first=9 clipped_last=3\n",
        );
        assert!(progress.highlights.as_ref().unwrap().clean());
        progress.ingest("STREHL_UI_PROGRESS event=highlights planes=151 used=151\n");
        assert!(progress.highlights.as_ref().unwrap().clean());
    }

    #[test]
    fn the_fringe_preview_reports_its_own_progress_and_never_rewinds() {
        let mut progress = PipelineProgress::default();
        let event = |state: &str, completed: usize| {
            format!(
                "STREHL_UI_PROGRESS event=fringe-preview state={state} \
                 completed={completed} total=38\n"
            )
        };
        progress.ingest(&event("started", 0));
        assert_eq!(
            progress.fringe_preview,
            Some(FringePreviewProgress {
                completed: 0,
                total: 38,
                finished: false
            })
        );
        progress.ingest(&event("folded", 12));
        // A lower count (out-of-order lines) does not rewind it.
        progress.ingest(&event("folded", 7));
        assert_eq!(progress.fringe_preview.unwrap().completed, 12);
        // An impossible count is ignored.
        progress.ingest(&event("folded", 40));
        assert_eq!(progress.fringe_preview.unwrap().completed, 12);
        progress.ingest(&event("finished", 38));
        assert!(progress.fringe_preview.unwrap().finished);
        // The preview's events do not touch the render's frame counts.
        assert_eq!(progress.frames_processed, None);
    }

    #[test]
    fn a_lateral_ca_preview_pass_is_not_read_as_the_render() {
        // `--refine-ca` merges a preview of every 8th frame first; its banner
        // describes that preview, so only the render's own lines may count.
        let preview = concat!(
            "CA refinement   : PREVIEW pass over every 8th of 259 frames, measuring the ",
            "lateral CA the profile leaves (default; --refine-ca=off skips it)\n",
            "frames          : 259 from D:/capture  (first decode 0.13 s)\n",
            "folded          : 33 / 259 frames in 14.0 s (0.42 s per frame, 4 execution threads)\n",
            "CA refinement   : measured red t (+0.058, -0.064) px, scale +366.5 ppm ",
            "(268 of 272 tiles, rms 0.122 px)\n",
            "                  measured blue t (-0.060, +0.079) px, scale -203.6 ppm ",
            "(268 of 272 tiles, rms 0.120 px)\n",
            "                  APPLIED on top of the profile for the render below\n",
        );
        let mut progress = PipelineProgress::default();
        progress.ingest(&(preview.to_string() + LOG));
        assert_eq!(progress.folded, Some((259, 259)));
        let notes: Vec<_> = progress.events.iter().map(|e| e.detail.as_str()).collect();
        assert!(
            notes
                .iter()
                .any(|n| n.starts_with("Fringe refinement · measured red")),
            "{notes:?}"
        );
        let mut skipped = PipelineProgress::default();
        skipped.ingest(preview);
        assert_eq!(skipped.folded, None, "the preview's fold count leaked");
    }

    #[test]
    fn retained_engine_lines_survive_arbitrary_chunks_and_carriage_returns() {
        let mut progress = PipelineProgress::default();
        for character in LOG.replace('\n', "\r\n").chars() {
            progress.ingest(&character.to_string());
        }
        assert_eq!(progress.stage, Stage::Rendering);
        assert_eq!(progress.frames_total, Some(259));
        assert_eq!(progress.folded, Some((259, 259)));
        assert_eq!(progress.reference_frame, Some(129));
        assert_eq!((progress.placed, progress.refused), (Some(259), Some(0)));
        assert_eq!(progress.bands, Some(7));
        assert!(
            progress
                .noise_model
                .as_deref()
                .unwrap()
                .contains("PROVENANCE=Profile")
        );
        progress.mark_complete();
        assert_eq!(progress.stage, Stage::Complete);
    }

    #[test]
    fn unrelated_numbers_and_promised_stages_cannot_invent_progress() {
        let mut progress = PipelineProgress::default();
        progress.ingest(
            "Arguments: [stack, --pyramid-bands, 8]\n\
not applied     : photometric gain, clip census, outlier rejection, through-focus statistics\n\
WARN rawler: frames: 99 / 100, wrote: example\n\
folded          : 5 / 3 frames in 1 s\n\
folded          : 1 / 0 frames in 1 s\n",
        );
        assert_eq!(progress.stage, Stage::Preparing);
        assert!(progress.events.is_empty());
        assert_eq!(progress.frames_total, None);
        assert_eq!(progress.folded, None);
        progress.ingest("memory plan     : 4 chunks\n");
        assert_eq!(progress.stage, Stage::Merge);
        assert_eq!(
            progress.folded, None,
            "no count is known during the real fold"
        );
        progress.ingest("folded: 1 / 259 frames in 1 s\n");
        assert_eq!(
            progress.stage,
            Stage::Merge,
            "a partial/refused count cannot imply reconstruction started"
        );
        assert_eq!(progress.folded, Some((1, 259)));
    }

    #[test]
    fn partial_lines_gaps_and_oversize_lines_do_not_fabricate_observations() {
        let mut progress = PipelineProgress::default();
        progress.ingest("frames          : 9");
        progress.ingest(&format!("{LOG_GAP}99 from other capture\n"));
        assert_eq!(progress.frames_total, None);
        progress.ingest(&"x".repeat(MAX_LINE_BYTES + 1));
        progress.ingest("frames: 42 from a misleading long line\r");
        assert_eq!(progress.frames_total, None);
        progress.ingest("frames: 42 from real capture");
        assert_eq!(progress.frames_total, None);
        progress.finish();
        assert_eq!(progress.frames_total, Some(42));
        for index in 0..100 {
            progress.ingest(&format!("iso: {index}\n"));
        }
        assert_eq!(progress.events.len(), MAX_EVENTS);
    }

    #[test]
    fn utf8_split_at_every_byte_is_lossless_and_invalid_bytes_are_bounded() {
        let text = "camera: caméra · スタック\r\n";
        let mut decoder = Utf8LogDecoder::default();
        let mut decoded = String::new();
        for byte in text.as_bytes() {
            decoded.push_str(&decoder.decode(&[*byte], false));
            assert!(decoder.pending.len() <= 3);
        }
        decoded.push_str(&decoder.decode(&[], true));
        assert_eq!(decoded, text);
        assert_eq!(decoder.decode(&[0xff, b'a', 0xe2], false), "\u{fffd}a");
        assert_eq!(decoder.decode(&[], true), "\u{fffd}");
        assert!(decoder.pending.is_empty());
    }

    #[test]
    fn structured_counts_distinguish_processed_from_accepted_and_reject_invalid_events() {
        let mut progress = PipelineProgress::default();
        progress.ingest("STREHL_UI_PROGRESS event=stage name=alignment total=3\n");
        assert_eq!(progress.stage, Stage::Alignment);
        progress.ingest("STREHL_UI_PROGRESS event=frame-started index=0 total=3\n");
        assert_eq!(progress.processing_frame, Some(0));
        progress.ingest(
            "STREHL_UI_PROGRESS event=frame-finished index=0 processed=1 accepted=1 total=3\n\
STREHL_UI_PROGRESS event=frame-finished index=1 processed=2 accepted=1 total=3\n",
        );
        assert_eq!(progress.frames_processed, Some(2));
        assert_eq!(progress.frames_accepted, Some(1));
        assert_eq!(progress.stage, Stage::Merge);
        progress.ingest(
            "STREHL_UI_PROGRESS event=frame-finished index=1 processed=1 accepted=1 total=3\n\
STREHL_UI_PROGRESS event=frame-finished index=3 processed=4 accepted=4 total=3\n\
STREHL_UI_PROGRESS event=frame-finished index=2 processed=3 accepted=4 total=3\n\
STREHL_UI_PROGRESS event=stage name=complete total=3\n",
        );
        assert_eq!(progress.frames_processed, Some(2));
        assert_eq!(progress.stage, Stage::Merge);
        progress.ingest(
            "STREHL_UI_PROGRESS event=frame-finished index=2 processed=3 accepted=2 total=3\n",
        );
        assert_eq!(progress.frames_processed, Some(3));
        assert_eq!(
            progress.stage,
            Stage::Merge,
            "finishing frame processing does not mean the TIFF is saved"
        );
    }

    #[test]
    fn retained_pyramid_statistics_keep_their_actual_band_order_and_units() {
        // The exponent banner reverses the merge's index order. The other
        // banners do not. An un-reversed implementation swaps B0's 98.7%
        // averaging result onto the wrong configured exponent.
        let mut progress = PipelineProgress::default();
        progress.ingest(
            "planes: 3516 x 2344 per CFA plane\n\
per-band exp: 2 3 4 5 8 8 8   (coarsest -> finest)\n\
memory plan: 3 canonical chunks, 1 reusable frame worker, 1 retained + 1 scratch accumulator, 1 execution threads\n\
band noise gain: 0.8898 0.0529 0.0101 0.0024 0.0006 0.0001 0.0000 0.0000\n\
measured floor: 1.0237 0.0490 0.0099 0.0024\n\
averaged: 98.7% 80.1% 41.7% 2.8% 0.0% 0.0% 0.0% 100.0%\n",
        );
        assert_eq!(progress.plane_size, Some([3516, 2344]));
        assert_eq!(progress.band_exponents, [8.0, 8.0, 8.0, 5.0, 4.0, 3.0, 2.0]);
        assert!((progress.band_averaged[0] - 0.987).abs() < 0.0001);
        assert_eq!(progress.band_averaged.last(), Some(&1.0));
        assert_eq!(
            progress.band_floor.len(),
            4,
            "no invented coarse-band measurements"
        );
        assert!((progress.band_floor[0] / progress.band_white[0] - 1.1505).abs() < 0.0001);
        assert_eq!(
            progress.memory_plan,
            Some(MemoryPlan {
                chunks: 3,
                frame_workers: 1,
                retained_accumulators: 1,
                scratch_accumulators: 1,
                threads: 1,
            })
        );
    }

    #[test]
    fn coverage_schematic_requires_a_real_supported_geometry_observation() {
        assert_eq!(
            coverage_plan("field of view scaled to 0.9562 so that EVERY frame covers every pixel"),
            Some(CoveragePlan::Scaled(0.9562))
        );
        assert_eq!(
            coverage_plan(
                "CROPPED to the region EVERY frame covers -- 3300 x 2200 plane px at (100, 60) of 3516 x 2344, emitted at UNITY SCALE. 6.1% of width dropped"
            ),
            Some(CoveragePlan::Cropped {
                width: 3300,
                height: 2200,
                x: 100,
                y: 60,
                grid_width: 3516,
                grid_height: 2344,
            })
        );
        for text in [
            "field of view scaled to NaN",
            "field of view scaled to 1.25",
            "CROPPED to the region EVERY frame covers -- 3300 x 2200 plane px at (300, 60) of 3516 x 2344, emitted at UNITY SCALE.",
            "99.0% of the frames are probably aligned",
        ] {
            assert_eq!(coverage_plan(text), None, "{text}");
        }
        assert_eq!(numeric_list("98% NaN%", true), None);
        assert_eq!(numeric_list("101%", true), None);
        assert_eq!(numeric_list("-1 2", false), None);
        assert_eq!(memory_plan("4 chunks, 20 GiB maybe"), None);
    }

    #[test]
    fn gaps_and_missing_events_leave_frame_identity_unknown() {
        let mut progress = PipelineProgress::default();
        progress.ingest("STREHL_UI_PROGRESS event=frame-started index=0 total=4\n");
        assert_eq!(
            progress.frame_observations.get(&0),
            Some(&FrameObservation::Started)
        );
        progress.ingest(
            "STREHL_UI_PROGRESS event=frame-finished index=0 processed=1 accepted=1 total=4\n",
        );
        progress.ingest(&format!("{LOG_GAP}incomplete line\n"));
        progress.ingest(
            "STREHL_UI_PROGRESS event=frame-finished index=3 processed=4 accepted=3 total=4\n",
        );
        assert_eq!(progress.frames_processed, Some(4));
        assert_eq!(
            progress.frame_observations.get(&0),
            Some(&FrameObservation::Processed)
        );
        assert_eq!(
            progress.frame_observations.get(&3),
            Some(&FrameObservation::Processed)
        );
        assert!(!progress.frame_observations.contains_key(&1));
        assert!(!progress.frame_observations.contains_key(&2));
        assert_eq!(
            progress.frames_accepted,
            Some(3),
            "aggregate acceptance cannot identify which frame refused"
        );
    }

    #[test]
    fn alignment_work_reports_real_counts_and_rejects_regressions_and_impossible_acceptance() {
        // Refused comparisons, missing snapshots and concurrent start/finish
        // order are deliberately different from a sequential all-success log.
        let mut progress = PipelineProgress::default();
        let ingest = |progress: &mut PipelineProgress, fields: &str| {
            progress.ingest(&format!("STREHL_UI_PROGRESS {fields} frames=4\n"));
        };
        ingest(&mut progress, "event=align-phase name=planes total=4");
        ingest(&mut progress, "event=align-plane-start index=3 total=4");
        assert_eq!(progress.processing_frame, Some(3));
        ingest(
            &mut progress,
            "event=align-plane index=3 completed=1 total=4",
        );
        ingest(
            &mut progress,
            "event=align-plane index=1 completed=3 total=4",
        );
        ingest(
            &mut progress,
            "event=align-plane index=2 completed=2 total=4",
        );
        assert_eq!(progress.alignment_planes, Some((3, 4)));
        assert_eq!(progress.processing_frame, Some(1));
        ingest(&mut progress, "event=align-phase name=pyramids total=4");
        ingest(
            &mut progress,
            "event=align-pyramid index=2 completed=4 total=4",
        );
        assert_eq!(progress.alignment_pyramids, Some((4, 4)));
        assert_eq!(progress.processing_frame, Some(2));
        ingest(&mut progress, "event=align-phase name=pairs total=6");
        ingest(
            &mut progress,
            "event=align-pair-start i=0 j=3 started=1 total=6",
        );
        assert_eq!(progress.alignment_current_pair, Some([0, 3]));
        assert_eq!(progress.processing_frame, Some(3));
        ingest(
            &mut progress,
            "event=align-pair i=0 j=3 completed=1 accepted=0 total=6",
        );
        assert_eq!(progress.alignment_current_pair, None);
        assert_eq!(progress.alignment_latest_pair, Some([0, 3]));
        ingest(
            &mut progress,
            "event=align-pair-start i=1 j=3 started=3 total=6",
        );
        ingest(
            &mut progress,
            "event=align-pair i=0 j=2 completed=3 accepted=1 total=6",
        );
        assert_eq!(
            progress.alignment_current_pair,
            Some([1, 3]),
            "Another worker completing must not finish the latest active comparison"
        );
        assert_eq!(progress.alignment_pairs, Some((3, 1, 6)));
        let snapshot = (
            progress.alignment_pairs,
            progress.alignment_current_pair,
            progress.processing_frame,
        );
        for invalid in [
            "event=align-pair i=0 j=1 completed=2 accepted=1 total=6",
            "event=align-pair i=0 j=1 completed=4 accepted=3 total=6",
            "event=align-pair i=0 j=1 completed=4 accepted=0 total=6",
            "event=align-pair i=0 j=4 completed=4 accepted=2 total=6",
            "event=align-pair i=2 j=1 completed=4 accepted=2 total=6",
            "event=align-pair i=1 j=1 completed=4 accepted=2 total=6",
            "event=align-pair i=0 j=1 completed=7 accepted=2 total=6",
            "event=align-pair i=0 j=1 completed=4 accepted=2 total=6 total=3",
            "event=align-pair-start i=0 j=1 started=2 total=6",
            "event=align-phase name=planes total=4",
        ] {
            ingest(&mut progress, invalid);
            assert_eq!(
                (
                    progress.alignment_pairs,
                    progress.alignment_current_pair,
                    progress.processing_frame
                ),
                snapshot,
                "Accepted invalid event: {invalid}"
            );
        }
        ingest(&mut progress, "event=align-phase name=cycle-check total=1");
        ingest(&mut progress, "event=align-phase name=solve total=4");
        assert_eq!(progress.alignment_phase, Some(AlignmentPhase::Solve));
        assert_eq!(
            progress.processing_frame, None,
            "A global solve has no invented active source frame"
        );
        assert_eq!(
            progress.alignment_pairs,
            Some((3, 1, 6)),
            "A phase change cannot manufacture unobserved completions"
        );
        ingest(&mut progress, "event=align-phase name=validate total=1");
        ingest(
            &mut progress,
            "event=align-result source=solved reference=2 placed=3 refused=1 total=4",
        );
        assert_eq!(progress.alignment_phase, Some(AlignmentPhase::Complete));
        assert_eq!(progress.alignment_source.as_deref(), Some("solved"));
        assert_eq!(
            (progress.placed, progress.refused, progress.reference_frame),
            (Some(3), Some(1), Some(2))
        );
        assert_eq!(progress.processing_frame, Some(2));
        progress.ingest("STREHL_UI_PROGRESS event=stage name=merge total=4\nSTREHL_UI_PROGRESS event=frame-started index=1 total=4\n");
        ingest(
            &mut progress,
            "event=align-pair i=0 j=1 completed=6 accepted=4 total=6",
        );
        assert_eq!(progress.stage, Stage::Merge);
        assert_eq!(
            progress.processing_frame,
            Some(1),
            "Late alignment cannot steal merge follow focus"
        );
        assert_eq!(progress.alignment_pairs, Some((3, 1, 6)));
    }

    #[test]
    fn cached_and_bypassed_alignment_never_invents_plane_or_pair_work() {
        for source in ["cache", "override", "off", "refused"] {
            let mut progress = PipelineProgress::default();
            progress.ingest("STREHL_UI_PROGRESS event=stage name=alignment total=8\n");
            if matches!(source, "cache" | "override") {
                progress
                    .ingest("STREHL_UI_PROGRESS event=align-phase name=cache total=8 frames=8\n");
            }
            let (placed, refused) = if matches!(source, "off" | "refused") {
                (0, 0)
            } else {
                (7, 1)
            };
            let event = format!(
                "STREHL_UI_PROGRESS event=align-result source={source} reference=4 placed={placed} refused={refused} total=8 frames=8\n"
            );
            let split = event.len() / 2;
            progress.ingest(&event[..split]);
            assert!(
                progress.alignment_source.is_none(),
                "Partial lines cannot certify a result"
            );
            progress.ingest(&event[split..]);
            assert_eq!(progress.alignment_source.as_deref(), Some(source));
            assert!(progress.alignment_planes.is_none());
            assert!(progress.alignment_pyramids.is_none());
            assert!(progress.alignment_pairs.is_none());
            assert!(progress.alignment_current_pair.is_none());
            assert_eq!(
                progress.alignment_phase,
                Some(if placed == 0 {
                    AlignmentPhase::Bypassed
                } else {
                    AlignmentPhase::Complete
                })
            );
            assert_eq!(progress.placed, (placed > 0).then_some(placed));
        }
        let mut progress = PipelineProgress::default();
        for invalid in [
            "event=align-phase name=planes total=4 frames=0",
            "event=align-phase name=pairs total=100 frames=4",
            "event=align-plane index=0 completed=1 total=4 frames=4",
            "event=align-result source=guessed reference=2 placed=4 refused=0 total=4 frames=4",
            "event=align-result source=solved reference=4 placed=4 refused=0 total=4 frames=4",
            "event=align-result source=solved reference=2 placed=4 refused=1 total=4 frames=4",
            "event=align-result source=off reference=0 placed=4 refused=0 total=4 frames=4",
        ] {
            progress.ingest(&format!("STREHL_UI_PROGRESS {invalid}\n"));
        }
        assert_eq!(progress.stage, Stage::Preparing);
        assert!(progress.alignment_phase.is_none());
        assert!(progress.frames_total.is_none());
    }

    #[test]
    fn alignment_graph_keeps_only_bounded_observed_connections_and_never_fills_gaps() {
        let mut sparse = PipelineProgress::default();
        sparse.ingest(
            "STREHL_UI_PROGRESS event=align-phase name=pairs total=780 frames=40\n\
STREHL_UI_PROGRESS event=align-pair i=0 j=37 completed=37 accepted=19 total=780 frames=40\n\
STREHL_UI_PROGRESS event=align-pair i=5 j=30 completed=250 accepted=125 total=780 frames=40\n",
        );
        assert_eq!(
            sparse.alignment_observed_pairs,
            VecDeque::from([[0, 37], [5, 30]]),
            "A skipped/sampled count cannot manufacture missing graph edges"
        );
        sparse.ingest("STREHL_UI_PROGRESS event=align-pair i=1 j=2 completed=100 accepted=50 total=780 frames=40\n");
        assert_eq!(
            sparse.alignment_observed_pairs.len(),
            2,
            "An out-of-order observation cannot add a connection"
        );

        let pairs: Vec<_> = (0..40)
            .flat_map(|i| (i + 1..40).map(move |j| [i, j]))
            .collect();
        let mut dense = PipelineProgress::default();
        dense.ingest("STREHL_UI_PROGRESS event=align-phase name=pairs total=780 frames=40\n");
        for (index, [i, j]) in pairs.iter().copied().take(600).enumerate() {
            let completed = index + 1;
            dense.ingest(&format!("STREHL_UI_PROGRESS event=align-pair i={i} j={j} completed={completed} accepted={} total=780 frames=40\n", completed / 2));
        }
        assert_eq!(dense.alignment_observed_pairs.len(), 512);
        assert_eq!(dense.alignment_observed_pairs.front(), Some(&pairs[88]));
        assert_eq!(dense.alignment_observed_pairs.back(), Some(&pairs[599]));
        assert_eq!(
            dense.alignment_pairs,
            Some((600, 300, 780)),
            "The graph's memory budget cannot change the aggregate work count"
        );
        assert_ne!(
            sparse.alignment_observed_pairs.len(),
            dense.alignment_observed_pairs.len(),
            "The control must distinguish two observed connections from a populated history"
        );
    }
}
