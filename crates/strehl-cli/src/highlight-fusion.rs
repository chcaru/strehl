//! Plan X4: highlight fusion at the gather
//! (`docs/proposals/2026-11-subject-highlights-and-detail-plan.md`, X3-X4;
//! the capture format is `experiments/subject-highlights-detail-2026-11-23/impl/tiers.md`).
//!
//! A capture may take, at a focal plane, a second four-shot group at a
//! shorter shutter (tier `highlight`). Only base groups make the stack; a
//! base frame gets its plane's highlight group as a *companion*, or, when the
//! plan takes one every `every` planes, the nearest plane's.
//!
//! # What happens to a base frame with a companion
//!
//! 1. **Ratio.** The commanded shutter ratio is only the start: the ratio is
//!    measured by the estimator `strehl survey` uses for the same quantity
//!    ([`crate::exposure_ratio`]: 8-photosite cells well exposed in both
//!    groups, the median of base over companion), with the companion read
//!    through its placement. It must lie within 0.25 EV of the start, two
//!    interleaved halves of its cells must agree within 1 %, and the
//!    hand-over sites (the base at 0.50 to 0.75 of the pin, nothing brighter
//!    near) must read 1.00 within 3 % after it when there are 400 of them
//!    and the companion is its own plane's (a borrowed one sees another
//!    focus). A pair with too few cells takes the commanded ratio when its
//!    hand-over sites confirm it. Motion between the groups is judged by the
//!    companion's measured shift, refused over two photosites. A refused
//!    ratio leaves the frame the base exposure alone, and the log says so
//!    (capture calibration spec, 5.7: the earlier patch fit and its texture
//!    test refused every plane of a dark subject under a deep highlight
//!    group).
//! 2. **Where.** A site of the gathered plane is replaced where any colour
//!    of the base group within the site's resampling footprint, widened by a
//!    two-photosite guard, is near the raw pin: a smooth ramp from 0.75 to
//!    0.90 of the pin on the brightest of the four samples each photosite
//!    holds, so all colours of a site switch together.
//! 3. **Value.** The companion's own sample at the same output site, gathered
//!    through its own placement (its plane's placement plus the shift of its
//!    member 1 against that plane's base member 1, measured as member offsets
//!    are), times the ratio.
//! 4. **Storage.** The base plane stays u16; replaced sites travel as a
//!    sparse list (site, weight, value) applied when the planes are lifted to
//!    f32, on the CPU here and on the GPU in its preparation, before luma and
//!    variance.
//! 5. **Noise.** The same injected model, evaluated on the companion's sample
//!    and scaled by the ratio squared, blended by the weight.
//!
//! The focus election is untouched (M54): it receives planes whose pinned
//! sites hold real values. `STREHL_HIGHLIGHT_FUSION=off` renders a tiered
//! capture as its base exposure alone.
// `!(x < limit)` is deliberate: it also rejects NaN.
#![allow(clippy::neg_cmp_op_on_partial_ord)]
use anyhow::{Context, Result};
use rayon::prelude::*;
use std::collections::{BTreeMap, HashMap};
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex};
use strehl_core::CfaPlane;
use strehl_core::align::{Cx, Similarity};
use strehl_core::clip::CONTAINER_MAX_DN;
use strehl_core::noise::NoiseModel;
use strehl_core::optics::{Channel, OpticalProfile};
use strehl_core::plane::PlaneGeometry;

use crate::align_cmd::{CARRIED_SITES, MeasuredGroup, WarpScratch};
use crate::merge_cmd::fold_trace::Step;
use crate::pixel_shift_cmd::{GroupJournal, RecordedGroup, ResidualMode, Tier};

#[path = "highlight-plan-journal.rs"]
pub(crate) mod plan_journal;
use plan_journal::PlanJournal;
#[path = "highlight-bounds.rs"]
pub(crate) mod bounds;
#[path = "highlight-edge.rs"]
pub(crate) mod edge;

/// `STREHL_HIGHLIGHT_FUSION`: `on` (the default) fuses a capture's highlight
/// groups; `off` renders it as its base exposure alone.
pub const ENV: &str = "STREHL_HIGHLIGHT_FUSION";
/// `STREHL_HIGHLIGHT_RATIO_PLANT=<factor>`: multiply the starting exposure
/// ratio by `factor` (a gate: a 5 % error must be corrected, 25 % refused).
pub const PLANT_ENV: &str = "STREHL_HIGHLIGHT_RATIO_PLANT";
/// `STREHL_HIGHLIGHT_REPORT=<path>`: one JSON line per fused frame.
pub const REPORT_ENV: &str = "STREHL_HIGHLIGHT_REPORT";
/// `STREHL_HIGHLIGHT_LADDER`: `on` (the default) fuses a plane's shorter
/// highlight groups into its longest (survey N13, [`merge_ladder`]); `off`
/// uses each plane's last highlight group alone, as before the ladder.
pub const LADDER_ENV: &str = "STREHL_HIGHLIGHT_LADDER";
/// `STREHL_HIGHLIGHT_SHIFT` (specular-subject plan GH1, default `refuse`):
/// what a companion whose shift against its base group fails the structure
/// test gets. `refuse` leaves the plane the base exposure alone, as before.
/// `fallback` accepts the measured shift when its standard error is at most
/// [`SHIFT_SE_MAX`] photosites, and otherwise fuses at zero shift (the rig
/// holds a short group within about 0.1 photosite of its base group): a
/// plane with pinned light is never left on the base exposure alone because
/// its dark content could not register a frame 80 times shorter.
pub const SHIFT_ENV: &str = "STREHL_HIGHLIGHT_SHIFT";
/// Largest standard error, photosites, at which a shift that failed the
/// structure test is still used under `STREHL_HIGHLIGHT_SHIFT=fallback`.
pub const SHIFT_SE_MAX: f64 = 0.15;
/// Largest such shift used, photosites; a larger one is fused at zero. On
/// the green scarab of 2026-12-04 the 94 shifts that passed the structure
/// test measured at most 0.456 (median 0.161), while four that failed it
/// read 0.61 to 1.47 at standard errors of 0.03 to 0.12: a standard error
/// assumes the model holds, which a structure near zero says it does not.
pub const SHIFT_FALLBACK_MAX: f64 = 0.5;

fn shift_fallback() -> bool {
    static CHOICE: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
    // The fallback is the default since 2026-12-04 (rule 51 record:
    // experiments/specular-subject-impl-2026-12-04/).
    *CHOICE.get_or_init(|| match std::env::var(SHIFT_ENV) {
        Err(_) => true,
        Ok(v) => match v.trim() {
            "refuse" | "off" => false,
            "" | "fallback" | "on" => true,
            other => {
                eprintln!(
                    "highlights      : {SHIFT_ENV}={other:?} is not refuse or fallback; falling back, the default"
                );
                true
            }
        },
    })
}

/// Shifts taken by `STREHL_HIGHLIGHT_SHIFT=fallback`: by their standard
/// error, and at zero.
static SHIFT_FALLBACKS: [std::sync::atomic::AtomicUsize; 2] = [
    std::sync::atomic::AtomicUsize::new(0),
    std::sync::atomic::AtomicUsize::new(0),
];

/// Survey A23: how a highlight group's members are placed.
pub const ROW_TERM_ENV: &str = "STREHL_HIGHLIGHT_ROW_TERM";

/// [`ROW_TERM_ENV`]. Off (unset, empty, `off`; the default): a passing
/// highlight group is assembled by the gate's assembly, a refused one
/// rebuilt from its members' whole-frame fits (N11), and a ladder's rungs
/// are placed by their whole-frame shifts. `refused`: the groups rebuilt
/// anyway place each member by its whole-frame fit plus its row term
/// (`measured_assembly::measure_row_terms`), and a ladder's shorter rung is
/// placed by its shift plus its row term against the longer rung; passing
/// groups as before. `rows`: as `refused`, and every passing group rebuilt
/// too. `translation`: every group rebuilt by its fits alone (the control:
/// the same assembly without the row term). `negate`: `rows` with every row
/// term reversed (the placebo).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum RowTermMode {
    Off,
    Refused,
    Rows,
    Translation,
    Negate,
}

impl RowTermMode {
    /// Whether a group its gate passes is rebuilt too.
    fn rebuilds_passing(self) -> bool {
        matches!(self, Self::Rows | Self::Translation | Self::Negate)
    }

    /// The sign the row terms are applied with (`None`: not measured).
    fn sign(self) -> Option<f64> {
        match self {
            Self::Refused | Self::Rows => Some(1.0),
            Self::Negate => Some(-1.0),
            Self::Off | Self::Translation => None,
        }
    }
}

fn row_term_mode() -> Result<RowTermMode> {
    match std::env::var(ROW_TERM_ENV) {
        Err(std::env::VarError::NotPresent) => Ok(RowTermMode::Off),
        Err(e) => Err(e).context(ROW_TERM_ENV),
        Ok(v) => match v.trim() {
            "" | "off" | "0" => Ok(RowTermMode::Off),
            "refused" | "on" | "1" => Ok(RowTermMode::Refused),
            "rows" => Ok(RowTermMode::Rows),
            "translation" => Ok(RowTermMode::Translation),
            "negate" => Ok(RowTermMode::Negate),
            other => anyhow::bail!(
                "{ROW_TERM_ENV}={other:?} is not off, refused, rows, translation or negate"
            ),
        },
    }
}

fn ladder_enabled() -> Result<bool> {
    match std::env::var(LADDER_ENV) {
        Err(std::env::VarError::NotPresent) => Ok(true),
        Err(e) => Err(e).context(LADDER_ENV),
        Ok(v) => match v.trim() {
            "" | "on" | "1" => Ok(true),
            "off" | "0" => Ok(false),
            other => anyhow::bail!("{LADDER_ENV}={other:?} is not on or off"),
        },
    }
}

/// The replacement ramp, as fractions of the raw pin above black.
pub const RAMP_LO: f32 = 0.75;
pub const RAMP_HI: f32 = 0.90;
/// Photosites added around a site's resampling footprint.
pub const GUARD: isize = 2;
/// The measured ratio's largest departure from the start, EV.
const CORRECTION_LIMIT_EV: f32 = 0.25;
/// Two interleaved halves of the ratio's cells agree within this fraction.
const HALVES_LIMIT: f64 = 0.01;
/// The hand-over sites read 1 within this fraction after the ratio, when
/// there are at least [`MIN_HANDOVER`] of them and the companion is its own
/// plane's. A companion borrowed from the next plane sees the scene at
/// another focus, and near highlights that moves its hand-over sites more
/// than the ratio does (MEASURED on the dragonfly of 2026-11-26: own planes
/// 0.990 to 1.002 over 117 pairs, borrowed 0.971 to 1.019 over 96, their
/// cell ratios within 0.11 % between halves): there the sites are reported,
/// and gate only a commanded ratio the cells could not measure.
const HANDOVER_LIMIT: f64 = 0.03;
const MIN_HANDOVER: usize = 400;

/// `STREHL_HIGHLIGHT_HANDOVER` (fix round 2, evening of 2026-12-09; default
/// `window`): how the hand-over sites compare the scaled companion with the
/// base. `site`, as before: one photosite against the companion interpolated
/// at its placement. `window`: the sums over a square of
/// `2 HANDOVER_RADIUS + 1` photosites about the site, only where the base
/// is flat there (its largest sample at most [`HANDOVER_FLAT`] times its
/// smallest) and the window's mean lies in the hand-over band.
///
/// MEASURED on the rig (`experiments/fixes2-2026-12-09/longbase.md`): two
/// identical 1.6 s exposures read 0.88 to 1.09 at the per-site hand-over and
/// two identical 0.4 s ones 0.95 to 0.97, so the per-site test read frame
/// movement and sharpness at bright edges as an exposure disagreement, and
/// refused five of 16 planes of the 1.6 s overexposed capture. A flat window
/// is moved or blurred by a fraction of a photosite without changing its
/// sum much, while a wrong ratio or a compressed response changes it all.
pub const HANDOVER_ENV: &str = "STREHL_HIGHLIGHT_HANDOVER";
/// Photosites either side of a `window` hand-over site.
const HANDOVER_RADIUS: isize = 3;
/// A `window` site's base samples span at most this ratio, largest over
/// smallest.
const HANDOVER_FLAT: f32 = 1.5;
/// `window` sites are taken every this many photosites (a window apart, near
/// enough: the per-site test's 3 would read each sample about five times).
const HANDOVER_STEP: usize = 6;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum HandoverMode {
    Site,
    Window,
}

fn handover_mode() -> Result<HandoverMode> {
    match std::env::var(HANDOVER_ENV) {
        Err(std::env::VarError::NotPresent) => Ok(HandoverMode::Window),
        Err(e) => Err(e).context(HANDOVER_ENV),
        Ok(v) => match v.trim() {
            "" | "window" => Ok(HandoverMode::Window),
            "site" => Ok(HandoverMode::Site),
            other => anyhow::bail!("{HANDOVER_ENV}={other:?} is not window or site"),
        },
    }
}

/// Whether [`HANDOVER_LIMIT`] gates a pair with `cells` ratio cells (0: the
/// commanded ratio), `sites` hand-over sites and a companion `borrowed` from
/// the next plane: enough sites, and a companion of its own plane or a ratio
/// the cells could not measure. Otherwise the hand-over is only reported
/// (fix round 2 of 2026-12-09: M1's four planes outside 1 +- 0.03, at 0.943
/// to 1.041, had 57 to 175 sites, three of them borrowed; the render's line
/// said none of this).
fn handover_gated(cells: usize, sites: usize, borrowed: bool) -> bool {
    sites >= MIN_HANDOVER && (cells == 0 || !borrowed)
}
/// Cells this far inside the active area (the companion must cover them).
const RATIO_MARGIN: usize = 128;
/// The companion moved against its base group by more than this, in
/// photosites: refused. Its placement includes the shift, so this is a
/// guard against gross motion, not a tolerance on it (MEASURED on the
/// dragonfly: median 0.21, largest 0.83 over 213 pairs, on a rig whose
/// four-shot members are 0.14 to 0.50 px apart; spec 5.7 point 3 said one
/// photosite, which that rig would reach).
const MAX_SHIFT_PX: f64 = 2.0;
/// Bright-map tile side, photosites.
const TILE: usize = 16;

fn enabled() -> Result<bool> {
    match std::env::var(ENV) {
        Err(std::env::VarError::NotPresent) => Ok(true),
        Err(e) => Err(e).context(ENV),
        Ok(v) => match v.trim() {
            "" | "on" | "1" => Ok(true),
            "off" | "0" => Ok(false),
            other => anyhow::bail!("{ENV}={other:?} is not on or off"),
        },
    }
}

fn plant() -> Result<f64> {
    match std::env::var(PLANT_ENV) {
        Err(std::env::VarError::NotPresent) => Ok(1.0),
        Err(e) => Err(e).context(PLANT_ENV),
        Ok(v) if v.trim().is_empty() => Ok(1.0),
        Ok(v) => {
            let f: f64 = v
                .trim()
                .parse()
                .with_context(|| format!("{PLANT_ENV}={v:?} is not a number"))?;
            anyhow::ensure!(
                f.is_finite() && f > 0.0,
                "{PLANT_ENV}={v:?} must be positive"
            );
            Ok(f)
        }
    }
}

/// One base frame's companion: which highlight group, which base group of
/// its own plane it was taken with, and the commanded ratio.
pub struct CompanionRef {
    /// The base frame's plane.
    pub plane: u64,
    /// The base frame's index in the stack (frame order of `planes` in
    /// [`companions`]).
    pub base_index: usize,
    /// The highlight group's plane (the base plane, or the nearest).
    pub companion_plane: u64,
    /// The highlight group's id.
    pub key: String,
    pub paths: [PathBuf; 4],
    /// Member 1 of the base group of the companion's plane, taken in the
    /// same visit: the companion's shift is measured against it.
    pub anchor_m1: PathBuf,
    /// That frame's index in the stack (for its placement), if it is in it.
    pub anchor_index: Option<usize>,
    /// Commanded base / highlight exposure, from the shutter codes.
    pub nominal: Option<f64>,
    /// [`PLANT_ENV`].
    pub plant: f64,
    /// Survey N13: the companion plane's shorter highlight groups, each
    /// shorter than the one before, fused into this one when it is decoded
    /// ([`merge_ladder`]). Empty without a ladder.
    pub rungs: Vec<Rung>,
    journal: Option<Arc<GroupJournal>>,
    residual: ResidualMode,
    /// The base frame's plane's four files (member 1 first).
    pub base_paths: [PathBuf; 4],
    /// [`plan_journal::ENV`]: the capture's highlight-plan journal.
    plan: Option<Arc<PlanJournal>>,
}

impl CompanionRef {
    /// The fused companion's inputs for a plan-journal key: its files and
    /// its rungs' (archive SHA-256), and the commanded ratios and plant;
    /// `None` if a file is not an archive.
    fn plan_ids(&self) -> Option<String> {
        let mut paths: Vec<&Path> = self.paths.iter().map(PathBuf::as_path).collect();
        for rung in &self.rungs {
            paths.extend(rung.paths.iter().map(PathBuf::as_path));
        }
        let ids = plan_journal::file_ids(&paths)?;
        let nominal = |n: Option<f64>| n.map_or("none".into(), plan_journal::fbits);
        let rungs: Vec<String> = self.rungs.iter().map(|g| nominal(g.nominal)).collect();
        Some(format!(
            "companion {} nominal {} rungs {} plant {}",
            ids.join(","),
            nominal(self.nominal),
            rungs.join(","),
            plan_journal::fbits(self.plant)
        ))
    }
}

/// A shorter highlight group of a ladder.
#[derive(Clone, Debug)]
pub struct Rung {
    pub key: String,
    pub paths: [PathBuf; 4],
    /// Commanded exposure of the rung before over this one's.
    pub nominal: Option<f64>,
}

/// The render's companions by the base frame's member-1 path
/// ([`companions`] installs them, [`Render`] clears them).
fn table() -> &'static Mutex<HashMap<PathBuf, Arc<CompanionRef>>> {
    static TABLE: std::sync::OnceLock<Mutex<HashMap<PathBuf, Arc<CompanionRef>>>> =
        std::sync::OnceLock::new();
    TABLE.get_or_init(Default::default)
}

/// Pair every complete four-shot base plane of `base` that the stack holds
/// (`planes`, member-1 paths in frame order) with its highlight companion,
/// install them for the render, and return the banner's line.
pub(crate) fn companions(
    dir: &Path,
    all: &[RecordedGroup],
    base: &[RecordedGroup],
    planes: &[PathBuf],
    journal: Option<Arc<GroupJournal>>,
    residual: ResidualMode,
) -> Result<Option<String>> {
    let (map, line) = pair(dir, all, base, planes, journal, residual)?;
    let mut refs: Vec<Arc<CompanionRef>> = map.values().cloned().collect();
    refs.sort_by_key(|c| c.plane);
    *order().lock().unwrap_or_else(|e| e.into_inner()) = refs;
    *table().lock().unwrap_or_else(|e| e.into_inner()) = map;
    Ok(line)
}

type Paired = (HashMap<PathBuf, Arc<CompanionRef>>, Option<String>);

fn pair(
    dir: &Path,
    all: &[RecordedGroup],
    base: &[RecordedGroup],
    planes: &[PathBuf],
    journal: Option<Arc<GroupJournal>>,
    residual: ResidualMode,
) -> Result<Paired> {
    // Survey N13: with the ladder on, a plane's longest highlight group is
    // its companion and the shorter ones its rungs; off, its last group
    // alone (as before the ladder).
    // Read only when the capture has a highlight group (as `ENV` is).
    let any = all
        .iter()
        .any(|g| g.tier == Tier::Highlight && g.complete && g.files.len() == 4);
    let ladder = any && ladder_enabled()?;
    let ladders = if ladder {
        crate::pixel_shift_cmd::highlight_ladders(all)
    } else {
        BTreeMap::new()
    };
    let highlights: BTreeMap<u64, RecordedGroup> = if ladder {
        ladders
            .iter()
            .map(|(p, rungs)| (*p, rungs[0].clone()))
            .collect()
    } else {
        crate::pixel_shift_cmd::tier_groups(all.to_vec(), &Tier::Highlight)
            .into_iter()
            .filter(|(_, g)| g.complete && g.files.len() == 4)
            .collect()
    };
    let other = all
        .iter()
        .filter(|g| matches!(g.tier, Tier::Other(_)))
        .count();
    let other_line = (other > 0).then(|| {
        format!("exposure tiers  : {other} groups of another tier are recorded and not used")
    });
    // Said in every case below but with the fusion off, which uses none.
    let with_missing = |line: Option<String>| match (line, missing_line(all, base)) {
        (Some(a), Some(b)) => Some(format!("{a}\n{b}")),
        (a, b) => a.or(b),
    };
    if highlights.is_empty() {
        return Ok((HashMap::new(), with_missing(other_line)));
    }
    if !enabled()? {
        return Ok((
            HashMap::new(),
            Some(format!(
                "highlights      : {} highlight groups recorded, NOT fused ({ENV}=off): the \
                 stack is the base exposure alone",
                highlights.len()
            )),
        ));
    }
    // A typo in the scheduling switch is refused before anything is read.
    warm_mode()?;
    handover_mode()?;
    let plan = crate::pixel_shift_cmd::highlight_plan(dir);
    let every = plan.every.unwrap_or(1).max(1);
    let plant = plant()?;
    let index: HashMap<&Path, usize> = planes
        .iter()
        .enumerate()
        .map(|(i, p)| (p.as_path(), i))
        .collect();
    let four: BTreeMap<u64, &RecordedGroup> = base
        .iter()
        .filter(|g| g.complete && g.files.len() == 4)
        .map(|g| (g.plane, g))
        .collect();
    let seconds = crate::pixel_shift_cmd::shutter_seconds;
    let plan_j = PlanJournal::open(dir)?.map(Arc::new);
    let mut out = HashMap::new();
    let (mut own, mut near, mut uncommanded) = (0usize, 0usize, 0usize);
    let (mut laddered, mut most_rungs) = (0usize, 0usize);
    let mut ladder_line: Option<String> = None;
    for g in four.values() {
        let m1 = &g.files[0].path;
        if !index.contains_key(m1.as_path()) {
            continue;
        }
        let q = if highlights.contains_key(&g.plane) {
            Some(g.plane)
        } else if every > 1 {
            highlights
                .keys()
                .copied()
                .filter(|q| q.abs_diff(g.plane) < every)
                .min_by_key(|q| (q.abs_diff(g.plane), *q))
        } else {
            None
        };
        // A highlight group is measured against the base group it was
        // taken with, so that plane needs one.
        let Some((q, anchor)) = q.and_then(|q| four.get(&q).map(|a| (q, a))) else {
            continue;
        };
        let h = &highlights[&q];
        let nominal = g
            .shutter
            .or(plan.base_shutter)
            .and_then(seconds)
            .zip(h.shutter.or(plan.shutter).and_then(seconds))
            .map(|(b, s)| b / s);
        if nominal.is_none() {
            uncommanded += 1;
        }
        if q == g.plane {
            own += 1;
        } else {
            near += 1;
        }
        let paths: [PathBuf; 4] = std::array::from_fn(|k| h.files[k].path.clone());
        let rungs: Vec<Rung> = ladders
            .get(&q)
            .map(|l| {
                l.windows(2)
                    .map(|w| Rung {
                        key: w[1].key(),
                        paths: std::array::from_fn(|k| w[1].files[k].path.clone()),
                        nominal: w[0]
                            .shutter
                            .and_then(seconds)
                            .zip(w[1].shutter.and_then(seconds))
                            .map(|(a, b)| a / b),
                    })
                    .collect()
            })
            .unwrap_or_default();
        if !rungs.is_empty() {
            laddered += 1;
            most_rungs = most_rungs.max(rungs.len() + 1);
        }
        out.insert(
            m1.clone(),
            Arc::new(CompanionRef {
                plane: g.plane,
                base_index: index[m1.as_path()],
                companion_plane: q,
                key: h.key(),
                paths,
                anchor_m1: anchor.files[0].path.clone(),
                anchor_index: index.get(anchor.files[0].path.as_path()).copied(),
                nominal,
                plant,
                rungs,
                journal: journal.clone(),
                residual,
                base_paths: std::array::from_fn(|k| g.files[k].path.clone()),
                plan: plan_j.clone(),
            }),
        );
    }
    if laddered > 0 {
        ladder_line = Some(format!(
            "\nexposure ladder : {laddered} planes' highlight groups fused shortest into longest \
             (up to {most_rungs} rungs; {LADDER_ENV}=off uses each plane's last group alone)"
        ));
    }
    let mut line = format!(
        "highlights      : {} of {} four-shot planes have a highlight companion ({own} their own \
         plane's, {near} the nearest plane's; every {every}); replaced near the raw pin at the \
         gather, ratio measured per pair{}",
        out.len(),
        four.len(),
        if uncommanded > 0 {
            format!(" ({uncommanded} without a commanded exposure: started from the data)")
        } else {
            String::new()
        }
    );
    if plant != 1.0 {
        line += &format!("\n                  {PLANT_ENV}={plant}: the starting ratio is planted");
    }
    if let Some(l) = ladder_line {
        line += &l;
    }
    if let Some(j) = &plan_j {
        line += &format!(
            "\nhighlight plan  : journal ON ({}=on): shifts and ratio fits measured by an earlier \
             render with the same files and settings are read from {}",
            plan_journal::ENV,
            j.counts().2.display()
        );
    }
    if let Some(o) = other_line {
        line += &format!("\n{o}");
    }
    Ok((out, with_missing(Some(line))))
}

/// The names of the shots among `paths` that are not there (any more).
pub(crate) fn not_there<'a>(paths: impl IntoIterator<Item = &'a PathBuf>) -> Vec<String> {
    let gone = paths.into_iter().filter(|p| !p.is_file());
    gone.map(|p| {
        p.file_name()
            .unwrap_or_default()
            .to_string_lossy()
            .into_owned()
    })
    .collect()
}

/// The recorded short exposures of stacked planes that cannot be used because a
/// shot of theirs is not in the folder: said, for the rest of the stack goes on
/// without them. Not one whose exposure was taken again and is whole.
fn missing_line(all: &[RecordedGroup], base: &[RecordedGroup]) -> Option<String> {
    const NAMED: usize = 8;
    let short = || all.iter().filter(|g| g.tier == Tier::Highlight);
    let stacked = |plane: u64| {
        base.iter()
            .any(|g| g.plane == plane && g.complete && g.files.len() == 4)
    };
    let again = |g: &RecordedGroup| {
        short().any(|o| o.complete && o.plane == g.plane && o.shutter == g.shutter)
    };
    let lost: Vec<String> = short()
        .filter(|g| !g.complete && stacked(g.plane) && !again(g))
        .filter_map(|g| {
            let gone = not_there(g.files.iter().map(|f| &f.path));
            (!gone.is_empty()).then(|| format!("plane {} ({})", g.plane, gone.join(", ")))
        })
        .collect();
    (!lost.is_empty()).then(|| {
        let more = match lost.len().saturating_sub(NAMED) {
            0 => String::new(),
            n => format!(" and {n} more"),
        };
        format!(
            "highlights      : {} recorded short exposures are left out, for shots of theirs are \
             missing: {}{more}",
            lost.len(),
            lost[..lost.len().min(NAMED)].join(", ")
        )
    })
}

// ---------------------------------------------------------------------------
// the companion's data, loaded once and kept for the next frame that uses it
// ---------------------------------------------------------------------------

struct Loaded {
    /// Member 1 and the group (members 2-4, measured; `None` when the group
    /// is demoted): read in place by the device's frames and the decoders'
    /// planning, taken by a CPU gather and put back.
    frames: std::sync::RwLock<Option<(strehl_raw::Frame, Option<MeasuredGroup>)>>,
    /// The group's demotion, if the stack's own gate refuses it: then it is
    /// used as its member 1 alone.
    gate: Option<String>,
    /// The gate refused it and it was rebuilt from where its members were
    /// measured (N11): the group is the virtual one; its placed members'
    /// mean robustness weight.
    rebuilt: bool,
    rebuilt_weight: Option<f32>,
    /// Survey N13: the shorter highlight groups fused into it.
    ladder: Option<LadderOutcome>,
    /// [`PinnedHue::Auto`]: [`clipped_photosites`] of the shortest rung fused
    /// into it (its own member 1 without a ladder), counted at decode; 0 for
    /// any other setting (not counted).
    clipped: usize,
}

impl Drop for Loaded {
    /// The companion's sample buffers serve the next companion's decode.
    fn drop(&mut self) {
        let frames = self
            .frames
            .get_mut()
            .unwrap_or_else(|e| e.into_inner())
            .take();
        if let Some((m1, group)) = frames {
            recycle_buffer(m1.data);
            for f in group.into_iter().flat_map(|g| g.members) {
                recycle_buffer(f.data);
            }
        }
    }
}

/// Sample buffers of companions no longer kept, for the next companions'
/// decodes ([`decode_companion`]): at most [`SPARE_KEPT`], emptied when the
/// run ends ([`Run`]).
fn spare_buffers() -> &'static Mutex<Vec<Vec<u16>>> {
    static SPARE: std::sync::OnceLock<Mutex<Vec<Vec<u16>>>> = std::sync::OnceLock::new();
    SPARE.get_or_init(Default::default)
}

/// Two companions' buffers (about 1 GB at 61 MP).
const SPARE_KEPT: usize = 8;

fn spare_buffer() -> Option<Vec<u16>> {
    spare_buffers()
        .lock()
        .unwrap_or_else(|e| e.into_inner())
        .pop()
}

/// At the end of a pass's fold, while the pass is open: what lets go the
/// companions it kept decoded, and the spare buffers. A stack of so few
/// companions that all are kept keeps them, for its render after its preview
/// ([`LOADED_KEPT`]). One that is asked for again is decoded again, to the
/// same samples.
pub(crate) fn idle() -> impl FnOnce() + Send + 'static {
    let few = pass()
        .read()
        .unwrap_or_else(|e| e.into_inner())
        .as_ref()
        .is_some_and(|p| p.uses.len() <= LOADED_KEPT);
    move || {
        if !few {
            let kept =
                std::mem::take(&mut *loaded_cache().lock().unwrap_or_else(|e| e.into_inner()));
            drop(kept);
        }
        // After the companions, whose buffers come here.
        let spare = std::mem::take(&mut *spare_buffers().lock().unwrap_or_else(|e| e.into_inner()));
        drop(spare);
    }
}

fn recycle_buffer(data: Vec<u16>) {
    let mut spare = spare_buffers().lock().unwrap_or_else(|e| e.into_inner());
    if spare.len() < SPARE_KEPT && RUNS.load(std::sync::atomic::Ordering::SeqCst) > 0 {
        spare.push(data);
    }
}

/// Each companion's shift (by group id) against its plane's base member 1,
/// photosites, measured once per render.
fn shifts() -> &'static Mutex<HashMap<String, Measured<[f64; 2]>>> {
    static SHIFTS: std::sync::OnceLock<Mutex<HashMap<String, Measured<[f64; 2]>>>> =
        std::sync::OnceLock::new();
    SHIFTS.get_or_init(Default::default)
}

/// A measurement, or why it was refused.
type Measured<T> = std::result::Result<T, String>;

/// Signalled, under the [`shifts`] lock, when a shift is published or a
/// companion's measuring frame gives up ([`abandoned`]).
fn shift_published() -> &'static std::sync::Condvar {
    static CV: std::sync::OnceLock<std::sync::Condvar> = std::sync::OnceLock::new();
    CV.get_or_init(Default::default)
}

/// Companions whose pass's first frame was planned on its decoder without
/// measuring their shift (it was refused earlier, or left to the fold): a
/// decoder waiting for that shift stops waiting.
fn abandoned() -> &'static Mutex<std::collections::HashSet<String>> {
    static GIVEN_UP: std::sync::OnceLock<Mutex<std::collections::HashSet<String>>> =
        std::sync::OnceLock::new();
    GIVEN_UP.get_or_init(Default::default)
}

/// How long a decoder waits for another decoder's shift before leaving its
/// frame's ratio to the fold, as it did before it waited. A guard only: the
/// measuring frame is claimed first and its decoder is running.
const SHIFT_WAIT: std::time::Duration = std::time::Duration::from_secs(20);

/// On a decoder: the shift of companion `key` that its pass's first frame
/// measures on another decoder, once published; `None` if that frame gives
/// up or the wait runs out (then the fold measures the ratio, as before).
/// Waiting cannot change what is measured: the shift is the first frame's,
/// as the fold would find it.
fn await_shift(key: &str) -> Option<Measured<[f64; 2]>> {
    let deadline = std::time::Instant::now() + SHIFT_WAIT;
    // X1: a pass that ends (a failed fold, a lost device) wakes its waiting
    // decoders at once instead of after SHIFT_WAIT; their frames are not
    // folded.
    let pass_gen = PASS_GEN.load(std::sync::atomic::Ordering::SeqCst);
    let mut known = shifts().lock().unwrap_or_else(|e| e.into_inner());
    loop {
        if let Some(s) = known.get(key) {
            return Some(s.clone());
        }
        if PASS_GEN.load(std::sync::atomic::Ordering::SeqCst) != pass_gen {
            return None;
        }
        // X1 second review: a decoder that began planning while the pass ran
        // ([`warm`]) can reach this wait after the fold failed and
        // [`end_pass`] ran; the generation it read above is then the ended
        // pass's, so only this sees it (MEASURED: a 20 s stop after a lost
        // device, one in seven). Checked under the shifts' lock, which
        // `end_pass` takes after clearing the pass, so no wake-up is lost.
        // Only `end_pass` clears a pass while its decoders run.
        if pass().read().unwrap_or_else(|e| e.into_inner()).is_none() {
            return None;
        }
        if abandoned()
            .lock()
            .unwrap_or_else(|e| e.into_inner())
            .contains(key)
        {
            return None;
        }
        let left = deadline.saturating_duration_since(std::time::Instant::now());
        if left.is_zero() {
            return None;
        }
        known = shift_published()
            .wait_timeout(known, left)
            .unwrap_or_else(|e| e.into_inner())
            .0;
    }
}

/// The pass's first frame of companion `key` was planned without publishing
/// its shift: wake the decoders waiting for it.
fn abandon_shift(key: &str) {
    let known = shifts().lock().unwrap_or_else(|e| e.into_inner());
    if !known.contains_key(key) {
        abandoned()
            .lock()
            .unwrap_or_else(|e| e.into_inner())
            .insert(key.to_string());
    }
    drop(known);
    shift_published().notify_all();
}

/// Every shift the run has measured, by companion, measuring frame and
/// scale: a pure function of those, kept from pass to pass while a [`Run`]
/// lives ([`shifts`] is each pass's own choice among them).
fn shift_memo() -> &'static Mutex<HashMap<String, Measured<[f64; 2]>>> {
    static MEMO: std::sync::OnceLock<Mutex<HashMap<String, Measured<[f64; 2]>>>> =
        std::sync::OnceLock::new();
    MEMO.get_or_init(Default::default)
}

/// `id`, naming base files whose samples a measurement reads, with the
/// hot-site map those samples are repaired with (nothing without one):
/// a render's preview reads them as they are, its fold repaired. The
/// companions' own files are never repaired and carry no map.
fn of_base_samples(id: String) -> String {
    id + &crate::hot_sites::key_suffix()
}

/// [`of_base_samples`] for a key of the plan journal, which outlives this
/// process. `None`: nothing may be kept.
fn of_kept_base_samples(id: String) -> Option<String> {
    Some(id + &crate::hot_sites::kept_key_suffix()?)
}

/// One companion's place in the cache, decoded outside the cache's lock.
///
/// A thread that finds it being decoded waits only if it is not a rayon
/// worker: the decode itself runs on the rayon pool, and a worker that
/// blocks (or, while it waits inside the decode's own parallel loop, steals
/// a job that asks for the same companion) could starve or re-enter it. A
/// worker decodes its own copy instead; the cost is a duplicate decode, never
/// a deadlock (one was observed with a `OnceLock` here). A decoder's own
/// one-thread pool ([`WARM_ENV`]) runs nothing else, so it waits too.
struct Slot {
    /// The companion's group id ([`CompanionRef::key`]).
    key: String,
    paths: [PathBuf; 4],
    state: Mutex<SlotState>,
    ready: std::sync::Condvar,
}

/// Trim the cache after an insertion (the newest slot is last and is kept).
///
/// During a fold pass the pass knows, for every companion, the plan
/// positions of the frames that use it, and how far the fold has planned
/// ([`FOLD_AT`]): a companion none of whose users is still to come is
/// dropped at once, and beyond the pass's capacity the one needed again
/// furthest ahead goes first (Belady's rule). The capacity covers every
/// companion the decode-ahead window can need at once, so the decoders'
/// planning and the fold always find the companion they need decoded, and
/// none is decoded twice (MEASURED on a 216-plane stack with a group every
/// second plane: with the old eight-slot first-in-first-out cache the main
/// pass decoded its 108 companions 209 times, some on the fold's thread).
/// Outside a pass, the oldest goes first beyond [`LOADED_KEPT`]. Which
/// companion stays decoded is scheduling only: a decode is a pure function
/// of the files.
fn evict(cache: &mut Vec<Arc<Slot>>) {
    let pass = pass().read().unwrap_or_else(|e| e.into_inner()).clone();
    let Some(p) = pass else {
        while cache.len() > LOADED_KEPT {
            cache.remove(0);
        }
        return;
    };
    let at = FOLD_AT.load(std::sync::atomic::Ordering::Relaxed);
    // The next plan position at which the slot's companion is used, if any.
    let next = |s: &Slot| {
        p.uses
            .get(&s.key)
            .and_then(|u| u.iter().copied().find(|&q| q >= at))
    };
    let Some(newest) = cache.pop() else {
        return;
    };
    cache.retain(|s| next(s).is_some());
    while cache.len() + 1 > p.cap {
        let Some(victim) = (0..cache.len()).max_by_key(|&i| next(&cache[i])) else {
            break;
        };
        cache.remove(victim);
    }
    cache.push(newest);
}

/// The plan position up to which the current pass's fold has planned its
/// frames' fusion (one past the last), for [`evict`].
static FOLD_AT: std::sync::atomic::AtomicUsize = std::sync::atomic::AtomicUsize::new(0);

enum SlotState {
    Empty,
    Loading,
    Ready(std::result::Result<Arc<Loaded>, String>),
}

fn loaded_cache() -> &'static Mutex<Vec<Arc<Slot>>> {
    static CACHE: std::sync::OnceLock<Mutex<Vec<Arc<Slot>>>> = std::sync::OnceLock::new();
    CACHE.get_or_init(Default::default)
}

/// Companions kept decoded, four frames each (about 0.5 GB at 61 MP): the
/// decode-ahead preloads a few frames before the fold uses them, and a
/// short stack's render pass finds the companions its preview pass decoded
/// ([`Run`]).
const LOADED_KEPT: usize = 8;

/// How many companions a pass keeps decoded, where the frames within reach
/// need `needed` and the stack has `all`. A stack of few keeps all of them
/// from its preview for its render. A longer one would keep the preview's
/// last ones, half a gigabyte each at 61 MP, for the whole of the render.
fn kept_in_pass(needed: usize, all: usize) -> usize {
    match all {
        0..=LOADED_KEPT => (needed + 2).max(LOADED_KEPT),
        _ => needed + 2,
    }
}

/// The render's companions in plane order, for loading the next one while
/// the fold uses this one.
fn order() -> &'static Mutex<Vec<Arc<CompanionRef>>> {
    static ORDER: std::sync::OnceLock<Mutex<Vec<Arc<CompanionRef>>>> = std::sync::OnceLock::new();
    ORDER.get_or_init(Default::default)
}

/// Start decoding the companion that follows `r`'s in plane order, in the
/// background: the fold takes planes in order, so it is usually next.
fn load_next(r: &CompanionRef) {
    let next = {
        let order = order().lock().unwrap_or_else(|e| e.into_inner());
        order
            .iter()
            .skip_while(|c| c.plane <= r.plane)
            .find(|c| c.paths != r.paths)
            .cloned()
    };
    if let Some(next) = next {
        // Its own thread, not a rayon worker: it may wait (see [`Slot`]).
        std::thread::spawn(move || {
            let _ = load(&next);
        });
    }
}

thread_local! {
    /// This thread is a decoder's own one-thread pool ([`warm`]): nothing
    /// else runs on it, so it may wait for a companion another thread
    /// decodes.
    static PRIVATE_POOL: std::cell::Cell<bool> = const { std::cell::Cell::new(false) };
}

/// Whether this thread may wait for what another thread of the engine holds
/// or makes: a plain thread, or a decoder's own pool of one. A thread of a
/// shared pool may not. While it waits for the pieces of one loop it may
/// begin another item of the pool, so what it would wait for can lie under
/// it on its own stack, or need the very piece that it left standing.
pub(crate) fn thread_may_wait() -> bool {
    rayon::current_thread_index().is_none() || PRIVATE_POOL.with(|p| p.get())
}

/// Run `f` as [`warm`] runs a decoder's work: this thread counts as a
/// decoder's own pool of one meanwhile.
#[cfg(test)]
pub(crate) fn as_private_pool<T>(f: impl FnOnce() -> T) -> T {
    PRIVATE_POOL.with(|p| p.set(true));
    let out = f();
    PRIVATE_POOL.with(|p| p.set(false));
    out
}

fn load(r: &CompanionRef) -> Result<Arc<Loaded>> {
    let slot = {
        let mut cache = loaded_cache().lock().unwrap_or_else(|e| e.into_inner());
        match cache.iter().find(|s| s.paths == r.paths) {
            Some(s) => Arc::clone(s),
            None => {
                let s = Arc::new(Slot {
                    key: r.key.clone(),
                    paths: r.paths.clone(),
                    state: Mutex::new(SlotState::Empty),
                    ready: std::sync::Condvar::new(),
                });
                cache.push(Arc::clone(&s));
                evict(&mut cache);
                s
            }
        }
    };
    let may_wait = thread_may_wait();
    let decode_here = {
        let mut st = slot.state.lock().unwrap_or_else(|e| e.into_inner());
        loop {
            match &*st {
                SlotState::Ready(r) => return r.clone().map_err(|e| anyhow::anyhow!(e)),
                SlotState::Loading if may_wait => {
                    st = slot.ready.wait(st).unwrap_or_else(|e| e.into_inner());
                }
                SlotState::Loading => break false,
                SlotState::Empty => {
                    *st = SlotState::Loading;
                    break true;
                }
            }
        }
    };
    let loaded = decode_companion(r).map_err(|e| format!("{e:#}"));
    if decode_here {
        *slot.state.lock().unwrap_or_else(|e| e.into_inner()) = SlotState::Ready(loaded.clone());
        slot.ready.notify_all();
    }
    loaded.map_err(|e| anyhow::anyhow!(e))
}

fn decode_companion(r: &CompanionRef) -> Result<Arc<Loaded>> {
    tr(Step::HlCompanion, || decode_companion_traced(r))
}

fn tr<T>(step: Step, f: impl FnOnce() -> T) -> T {
    crate::merge_cmd::fold_trace::time(step, f)
}

fn decode_companion_traced(r: &CompanionRef) -> Result<Arc<Loaded>> {
    let (mut m1, mut group, gate, rebuilt, noise) = decode_group(
        &r.paths,
        r.journal.as_deref(),
        r.companion_plane,
        r.residual,
    )?;
    // Lane qf-pinned-auto: the companion's own clipping, counted on the
    // decoded samples before a ladder rewrites them, only for `auto`.
    let auto = matches!(pinned_hue(), Ok(PinnedHue::Auto));
    let own = if auto {
        group_clipped_photosites(&m1, group.as_ref())
    } else {
        0
    };
    // Survey N13: the plane's shorter highlight groups, fused into this one.
    let (ladder, rung_clipped) = if r.rungs.is_empty() {
        (None, Vec::new())
    } else {
        let (o, c) = merge_ladder(r, &mut m1, &mut group, &noise, auto);
        (Some(o), c)
    };
    // The shortest rung fused: the companion itself, or the ladder's last.
    let clipped = match &ladder {
        Some(o) if o.rungs > 1 => rung_clipped.get(o.rungs - 2).copied().unwrap_or(0),
        _ => own,
    };
    Ok(Arc::new(Loaded {
        frames: std::sync::RwLock::new(Some((m1, group))),
        gate,
        rebuilt: rebuilt.is_some(),
        rebuilt_weight: rebuilt,
        ladder,
        clipped,
    }))
}

/// A highlight group decoded and judged: member 1, the group (`None` when
/// demoted and not rebuilt), the demotion, when it was rebuilt from measured
/// positions its placed members' mean robustness weight, and the noise model.
type Decoded = (
    strehl_raw::Frame,
    Option<MeasuredGroup>,
    Option<String>,
    Option<f32>,
    NoiseModel,
);

fn decode_group(
    paths: &[PathBuf; 4],
    journal: Option<&GroupJournal>,
    plane: u64,
    residual: ResidualMode,
) -> Result<Decoded> {
    // Each file on one thread, the four side by side: the frames
    // `strehl_raw::decode` returns, for about two thirds of its CPU time
    // (MEASURED on the A7CR's 61 MP files: 94 ms of CPU a file decoded alone,
    // against 600 ms for four decoded each in parallel), which the decoders
    // and the fold need beside it.
    // Into the sample buffers of companions no longer kept, when there are
    // any: no fresh 120 MB allocations to fault in (every sample is
    // overwritten).
    let frames: Vec<strehl_raw::Frame> = tr(Step::HlFiles, || {
        paths
            .par_iter()
            .map(|p| {
                strehl_raw::decode_serial(p, spare_buffer())
                    .with_context(|| p.display().to_string())
            })
            .collect::<Result<_>>()
    })?;
    let first = &frames[0];
    let noise = strehl_core::profile::noise_model_for(
        &first.camera,
        first.iso,
        strehl_core::noise::Levels {
            black: first.levels.black,
            white: first.levels.white,
        },
    );
    // P6 (`STREHL_FILLED_SITES=noise`): the ratio fit reads blue per cell.
    let noise = crate::filled_sites::attach_quiet(noise, &first.camera, first.active)?;
    let m = tr(Step::HlMeasure, || {
        crate::pixel_shift_cmd::measure_cached(
            journal,
            [&paths[0], &paths[1], &paths[2], &paths[3]].map(PathBuf::as_path),
            [&frames[0], &frames[1], &frames[2], &frames[3]],
            &noise,
            plane as usize,
        )
    });
    // A highlight group's own check, under the witness's signal floor.
    let gate = crate::pixel_shift_cmd::judge_highlight(&m, residual);
    let mut it = frames.into_iter();
    let mut m1 = it.next().expect("four frames");
    let members: [strehl_raw::Frame; 3] = [
        it.next().expect("four frames"),
        it.next().expect("four frames"),
        it.next().expect("four frames"),
    ];
    let c = &m.check;
    let group = MeasuredGroup {
        members,
        offsets: c.offsets,
        gains: c.gains,
        residuals: residual.sign().map(|s| (c.residual, s)),
        keep: true,
        noise_scales: None,
    };
    // A demoted group is used as its member 1 alone, as the stack folds a
    // demoted base group; or, as the stack does with a refused base group
    // (survey N11, `STREHL_PIXEL_SHIFT_ASSEMBLY`), rebuilt from where its
    // members were measured into a virtual group.
    let rows = row_term_mode()?;
    let (group, gate, rebuilt) = match gate {
        // Survey A23: a passing group rebuilt too, its members placed by
        // their row terms; as the gate's assembly assembles it when none
        // could be placed.
        None if rows.rebuilds_passing() => {
            let (offsets, gains, residuals) = (group.offsets, group.gains, group.residuals);
            match tr(Step::HlRebuild, || {
                rebuild_companion(&mut m1, group, &noise, &m, rows)
            }) {
                Ok((g, w)) => (Some(g), None, Some(w)),
                Err(members) => match <[strehl_raw::Frame; 3]>::try_from(members) {
                    Ok(members) => (
                        Some(MeasuredGroup {
                            members,
                            offsets,
                            gains,
                            residuals,
                            keep: true,
                            noise_scales: None,
                        }),
                        None,
                        None,
                    ),
                    Err(members) => {
                        for f in members {
                            recycle_buffer(f.data);
                        }
                        (
                            None,
                            Some("its members could not be read back".into()),
                            None,
                        )
                    }
                },
            }
        }
        None => (Some(group), None, None),
        Some(why)
            if crate::measured_assembly::mode().rebuilds_refused() || rows.rebuilds_passing() =>
        {
            match tr(Step::HlRebuild, || {
                rebuild_companion(&mut m1, group, &noise, &m, rows)
            }) {
                Ok((g, w)) => (Some(g), None, Some(w)),
                Err(members) => {
                    for f in members {
                        recycle_buffer(f.data);
                    }
                    (None, Some(why), None)
                }
            }
        }
        Some(why) => {
            for f in group.members {
                recycle_buffer(f.data);
            }
            (None, Some(why), None)
        }
    };
    Ok((m1, group, gate, rebuilt, noise))
}

/// What a companion's ladder came to ([`merge_ladder`]).
#[derive(Clone, Debug, Default)]
struct LadderOutcome {
    /// Rungs fused, the first included (1: none of the shorter ones).
    rungs: usize,
    /// The companion's samples were stored divided by this (above black),
    /// so the shortest rung's range fits a u16: its ratio is this much
    /// larger, its variance is computed at `ratio / scale`.
    scale: f64,
    /// The stored companion's ceiling over its own full scale: the shortest
    /// fused rung's pin, in the stored units.
    top: f64,
    /// Each fused rung's measured ratio to the rung before, and its shift
    /// against it.
    ratios: Vec<f64>,
    shifts: Vec<[f64; 2]>,
    /// Why a rung was not fused (the ones after it are not either).
    refused: Option<String>,
    /// Photosites (over the members) that took a shorter rung's value.
    replaced: u64,
}

/// The u16 container's room above black for a stored companion sample.
const STORE_MAX: f32 = 65535.0;

/// A ladder's unblended samples stored at its scale, in place: each is
/// `(((v - black) * inv + black).round().clamp(0, STORE_MAX)) as u16`, as
/// [`fuse_ladder`] writes a sample, in integer steps a compiler vectorises.
/// For `black >= 0` and `0 < inv <= 1` the value is at least zero and at
/// most the container's top, where rounding half away from zero is its
/// truncation plus one when the (exact) remainder is at least one half.
fn rescale_run(p: &mut [u16], black: f32, inv: f32) {
    for v in p.iter_mut() {
        let x = (f32::from(*v) - black) * inv + black;
        let t = x as i32;
        let r = t + i32::from(x - t as f32 >= 0.5);
        *v = r.clamp(0, STORE_MAX as i32) as u16;
    }
}

/// Survey N13: fuse the companion plane's shorter highlight groups into its
/// longest, in place, so the fold sees one companion whose samples reach
/// the shortest rung's pin. Where a photosite of the longest rung lies
/// within [`GUARD`] photosites of a sample on its ramp (0.75 to 0.90 of the
/// pin, as the base frame's hand-over), its value is blended toward the
/// next rung's sample at the same scene point (that rung's own assembled
/// colour at the measured shift, Catmull-Rom), times the measured ratio;
/// and so on down the ladder. Every member is rebuilt so (its own colour
/// and placement), so the gather assembles the fused group as it would the
/// longest rung. The stored samples are divided by `scale` above black when
/// the shortest rung's range would not fit a u16.
///
/// Each rung is measured against the rung before as a companion against its
/// base: its shift ([`measure_shift`]) and its ratio ([`fit_pair`], the
/// shared estimator, its hand-over gate as its own plane's); a rung that
/// cannot be measured ends the ladder there (said in the log).
fn merge_ladder(
    r: &CompanionRef,
    m1: &mut strehl_raw::Frame,
    group: &mut Option<MeasuredGroup>,
    noise: &NoiseModel,
    count: bool,
) -> (LadderOutcome, Vec<usize>) {
    let decoded: Vec<RungInput> = r
        .rungs
        .iter()
        .map(|rung| RungInput {
            key: rung.key.clone(),
            nominal: rung.nominal,
            frames: decode_group(
                &rung.paths,
                r.journal.as_deref(),
                r.companion_plane,
                r.residual,
            )
            .map(|(m1, group, ..)| (m1, group))
            .map_err(|e| {
                let why = format!("it could not be read: {e:#}");
                note_unread(r.companion_plane, rung, &why);
                why
            }),
        })
        .collect();
    // The plan journal keeps each rung's pair measurement under the fused
    // companion's whole identity (every rung's files and commanded ratio).
    let plan = r.plan.as_deref().and_then(|j| Some((j, r.plan_ids()?)));
    // Lane qf-pinned-auto: each rung's own clipping, before the fuse rescales
    // it (0 for a rung that could not be read, and when not counting).
    let clipped: Vec<usize> = decoded
        .iter()
        .map(|rung| match (&rung.frames, count) {
            (Ok((f, g)), true) => group_clipped_photosites(f, g.as_ref()),
            _ => 0,
        })
        .collect();
    let outcome = tr(Step::HlLadder, || {
        fuse_ladder_planned(m1, group, noise, decoded, plan)
    });
    (outcome, clipped)
}

/// A rung's pair measurement (its ratio to the rung before and its shift
/// against it, or why it was refused) and its shift's note, as a journal
/// value.
fn rung_json(
    pair: &std::result::Result<(f64, [f64; 2]), String>,
    note: &Option<ShiftNote>,
) -> serde_json::Value {
    use plan_journal::fbits;
    match pair {
        Ok((k, d)) => serde_json::json!({
            "ok": { "k": fbits(*k), "d": [fbits(d[0]), fbits(d[1])] },
            "note": ShiftNote::json(note),
        }),
        Err(why) => serde_json::json!({ "err": why, "note": ShiftNote::json(note) }),
    }
}

type RungPair = (
    std::result::Result<(f64, [f64; 2]), String>,
    Option<ShiftNote>,
);

fn rung_from_json(v: &serde_json::Value) -> Option<RungPair> {
    use plan_journal::unfbits;
    let note = ShiftNote::from_json(&v["note"])?;
    if let Some(why) = v["err"].as_str() {
        return Some((Err(why.to_string()), note));
    }
    let d = v["ok"]["d"].as_array()?;
    (d.len() == 2).then_some(())?;
    Some((
        Ok((unfbits(&v["ok"]["k"])?, [unfbits(&d[0])?, unfbits(&d[1])?])),
        note,
    ))
}

/// A shorter rung, decoded ([merge_ladder]).
struct RungInput {
    key: String,
    nominal: Option<f64>,
    frames: std::result::Result<(strehl_raw::Frame, Option<MeasuredGroup>), String>,
}

/// [merge_ladder] on decoded rungs.
#[cfg(test)]
fn fuse_ladder(
    m1: &mut strehl_raw::Frame,
    group: &mut Option<MeasuredGroup>,
    noise: &NoiseModel,
    decoded: Vec<RungInput>,
) -> LadderOutcome {
    fuse_ladder_planned(m1, group, noise, decoded, None)
}

/// [fuse_ladder], each rung's pair measurement read from and kept in a
/// plan journal (`plan`: the journal and the fused companion's identity,
/// [`CompanionRef::plan_ids`]) when no row term is measured.
fn fuse_ladder_planned(
    m1: &mut strehl_raw::Frame,
    group: &mut Option<MeasuredGroup>,
    noise: &NoiseModel,
    decoded: Vec<RungInput>,
    plan: Option<(&PlanJournal, String)>,
) -> LadderOutcome {
    let mut out = LadderOutcome {
        rungs: 1,
        scale: 1.0,
        top: 1.0,
        ..Default::default()
    };
    let black = m1.levels.black;
    let full = f32::from(CONTAINER_MAX_DN) - black;
    // The rungs decoded and measured, each against the one before.
    struct Measured {
        m1: strehl_raw::Frame,
        group: Option<MeasuredGroup>,
        /// Ratio to rung 1 (cumulative) and shift against rung 1's member 1
        /// (cumulative): rung 1's photosite `x` sees what this rung's
        /// `x + shift` does.
        k: f64,
        shift: [f64; 2],
        /// Survey A23/A24: the row term against rung 1's member 1
        /// (cumulative), added to `shift` at each row.
        rows: Option<crate::measured_assembly::RowTerm>,
        /// Its brightness, built only once a shorter rung needs it (the
        /// shortest rung's is never read).
        bright: Option<Bright>,
    }
    let row_mode = row_term_mode().unwrap_or(RowTermMode::Off);
    let mut rungs: Vec<Measured> = Vec::new();
    let first_bright = Bright::new_rows(m1, group.as_ref(), None);
    let (gw, gh) = (m1.active.width / 2, m1.active.height / 2);
    let centre = (gw as f64 * 0.5, gh as f64 * 0.5);
    let identity = Similarity {
        a: Cx::new(1.0, 0.0),
        b: Cx::new(0.0, 0.0),
    };
    for (i, rung) in decoded.into_iter().enumerate() {
        let RungInput {
            key,
            nominal,
            frames,
        } = rung;
        // The rung before is measured against now: its brightness is read.
        if frames.is_ok()
            && let Some(p) = rungs.last_mut()
            && p.bright.is_none()
        {
            p.bright = Some(Bright::new_rows(&p.m1, p.group.as_ref(), None));
        }
        let measured = tr(
            Step::HlLadderMeasure,
            || -> std::result::Result<Measured, String> {
                let (rm1, rgroup) = frames?;
                let (prev_m1, prev_group, prev_bright, prev_k, prev_shift, prev_rows) =
                    match rungs.last() {
                        Some(p) => (
                            &p.m1,
                            p.group.as_ref(),
                            p.bright.as_ref().expect("built for the next rung"),
                            p.k,
                            p.shift,
                            p.rows,
                        ),
                        None => (&*m1, group.as_ref(), &first_bright, 1.0, [0.0, 0.0], None),
                    };
                if rm1.levels != prev_m1.levels
                    || rm1.active != prev_m1.active
                    || rm1.stride != prev_m1.stride
                    || rm1.buffer_height != prev_m1.buffer_height
                {
                    return Err("its geometry or levels differ from the longer group's".into());
                }
                let base = Assembled::new(prev_m1, prev_group);
                let comp = Assembled::new(&rm1, rgroup.as_ref());
                // The pair measurement, from the plan journal when it keeps it
                // (not under a row term, which measures the pair again).
                let rung_plan =
                    plan.as_ref()
                        .filter(|_| row_mode.sign().is_none())
                        .map(|(j, ids)| {
                            (
                                *j,
                                plan_journal::key("rung", &[ids.clone(), format!("rung {i}")]),
                            )
                        });
                let kept = rung_plan
                    .as_ref()
                    .and_then(|(j, k)| rung_from_json(&j.get(k)?));
                let (fit_k, d, scale) = match kept {
                    Some((pair, note)) => {
                        if let Some(n) = note {
                            n.apply();
                        }
                        let (k, d) = pair?;
                        (k, d, None)
                    }
                    None => {
                        let mut note = None;
                        let pair = (|| -> std::result::Result<(f64, [f64; 2], f64), String> {
                            let start_data = data_ratio(&base, &comp, full);
                            let (start, commanded) = match (nominal, start_data) {
                                (Some(n), _) => (n, true),
                                (None, Some(d)) => (d, false),
                                (None, None) => {
                                    return Err(
                                        "no commanded exposure and too few well-exposed sites"
                                            .into(),
                                    );
                                }
                            };
                            let (d, said) =
                                measure_shift_noted(prev_m1, &rm1, start_data.unwrap_or(start));
                            if let Some(n) = &said {
                                n.apply();
                            }
                            note = said;
                            let d = d?;
                            if !(d[0].hypot(d[1]) <= MAX_SHIFT_PX) {
                                return Err(format!(
                                    "it moved {:.2} photosites against the longer group",
                                    d[0].hypot(d[1])
                                ));
                            }
                            let t_c = Similarity {
                                a: identity.a,
                                b: Cx::new(0.5 * d[0], 0.5 * d[1]),
                            };
                            let maps = [0, 1, 2]
                                .map(|_| PointMap::new(identity, t_c, centre).expect("invertible"));
                            let fit = fit_pair(
                                &base,
                                &comp,
                                prev_bright,
                                &maps,
                                noise,
                                start,
                                commanded,
                                false,
                                black,
                                full,
                            )
                            .map_err(|why| format!("its exposure ratio was refused: {why}"))?;
                            Ok((fit.k, d, start_data.unwrap_or(start)))
                        })();
                        if let Some((j, k)) = rung_plan {
                            j.put(
                                k,
                                rung_json(
                                    &pair.as_ref().map(|p| (p.0, p.1)).map_err(String::clone),
                                    &note,
                                ),
                            );
                        }
                        let (k, d, scale) = pair?;
                        (k, d, Some(scale))
                    }
                };
                let rows = match row_mode.sign() {
                    Some(sign) => {
                        let scale = scale.expect("measured under a row term");
                        let own = measure_shift_rows(prev_m1, &rm1, scale, d)
                            .map(|r| if sign < 0.0 { r.negated() } else { r });
                        if std::env::var("STREHL_HIGHLIGHT_ROW_TERM_TRACE").is_ok() {
                            eprintln!(
                                "row term pair   : {} against {} shift {:?} term {}",
                                rm1.path.display(),
                                prev_m1.path.display(),
                                d,
                                own.map_or("none".into(), |r| format!("{:?}", r.knots))
                            );
                        }
                        match (prev_rows, own) {
                            (Some(a), Some(b)) => Some(a.plus(&b)),
                            (a, b) => a.or(b),
                        }
                    }
                    None => None,
                };
                Ok(Measured {
                    k: prev_k * fit_k,
                    shift: [prev_shift[0] + d[0], prev_shift[1] + d[1]],
                    rows,
                    m1: rm1,
                    group: rgroup,
                    bright: None,
                })
            },
        );
        match measured {
            Ok(m) => {
                out.ratios.push(m.k / rungs.last().map_or(1.0, |p| p.k));
                let prev = rungs.last().map_or([0.0, 0.0], |p| p.shift);
                out.shifts
                    .push([m.shift[0] - prev[0], m.shift[1] - prev[1]]);
                rungs.push(m);
            }
            Err(why) => {
                out.refused = Some(format!("rung {} ({key}): {why}", i + 2));
                break;
            }
        }
    }
    if rungs.is_empty() {
        return out;
    }
    out.rungs = 1 + rungs.len();
    let k_top = rungs.last().expect("one").k;
    // Stored above black divided by `scale`: the shortest rung's pin fits.
    let need = (k_top * f64::from(full)) / f64::from(STORE_MAX - black);
    out.scale = need.max(1.0);
    out.top = k_top / out.scale;
    let inv_scale = (1.0 / out.scale) as f32;
    let views: Vec<Assembled<'_>> = rungs
        .iter()
        .map(|m| Assembled::new(&m.m1, m.group.as_ref()))
        .collect();
    let lo = (black + RAMP_LO * full) as u16;
    // The longest rung's members and where each sits: its photosite `q`
    // sees what member 1 sees at `q - shift`.
    let member_shift = |j: usize, g: &MeasuredGroup| -> [f64; 2] {
        let (ox, oy) = g.offsets[j];
        let (rx, ry) = match g.residuals {
            Some((r, s)) => (f64::from(s) * r[j][0], f64::from(s) * r[j][1]),
            None => (0.0, 0.0),
        };
        [ox as f64 + rx, oy as f64 + ry]
    };
    // The value at scene point `(x, y)` of rung 1's member-1 grid, colour
    // `c`, from rung `n` (0-based among `rungs`) down: rung 1 units.
    let value_from = |c: usize, x: f64, y: f64| -> f32 {
        let mut n = rungs.len() - 1;
        // From the shortest up: each longer rung keeps its own sample where
        // its brightness is under the ramp.
        let place = |m: &Measured| -> (f64, f64) {
            let r = m.rows.map_or([0.0, 0.0], |r| r.at(y));
            (x + m.shift[0] + r[0], y + m.shift[1] + r[1])
        };
        let at = |n: usize| {
            let m = &rungs[n];
            let (u, v) = place(m);
            (m.k as f32) * views[n].interpolate(c, u, v)
        };
        let mut acc = at(n);
        while n > 0 {
            n -= 1;
            let m = &rungs[n];
            let (u, v) = place(m);
            let (ui, vi) = (u.round() as isize, v.round() as isize);
            // Built when rung `n + 1` was measured against it.
            let top = m.bright.as_ref().expect("a longer rung's brightness").max(
                ui - GUARD,
                vi - GUARD,
                ui + GUARD,
                vi + GUARD,
                true,
            );
            let w = ramp(top, black, full);
            if w < 1.0 {
                let own = at(n);
                acc = own * (1.0 - w) + acc * w;
            }
        }
        acc
    };
    let (aw, ah) = (m1.active.width, m1.active.height);
    // Tiles of rung 1 whose window reaches the ramp, dilated by one tile
    // (a member sits within 3 photosites of member 1).
    let (tw, th) = (aw.div_ceil(TILE), ah.div_ceil(TILE));
    let hot: Vec<bool> = (0..tw * th)
        .into_par_iter()
        .map(|t| {
            let (tx, ty) = ((t % tw) as isize, (t / tw) as isize);
            let s = TILE as isize;
            first_bright.max(
                (tx - 1) * s - GUARD,
                (ty - 1) * s - GUARD,
                (tx + 2) * s + GUARD,
                (ty + 2) * s + GUARD,
                false,
            ) >= lo
        })
        .collect();
    let replaced = std::sync::atomic::AtomicU64::new(0);
    // One member: its raw buffer rewritten in place.
    let rewrite = |data: &mut [u16], stride: usize, origin: (usize, usize), shift: [f64; 2]| {
        let rows = data[origin.1 * stride..(origin.1 + ah) * stride].par_chunks_mut(stride);
        rows.enumerate().for_each(|(y, row)| {
            let ty = y / TILE;
            let mut n = 0u64;
            for (tx, &tile_hot) in hot[ty * tw..(ty + 1) * tw].iter().enumerate() {
                let (xa, xb) = (tx * TILE, ((tx + 1) * TILE).min(aw));
                // A tile under the ramp only changes scale: its photosites
                // at once, the same arithmetic ([`rescale_run`]).
                if !tile_hot && black >= 0.0 {
                    if out.scale > 1.0 {
                        rescale_run(&mut row[origin.0 + xa..origin.0 + xb], black, inv_scale);
                    }
                    continue;
                }
                for x in xa..xb {
                    let at = origin.0 + x;
                    let raw = row[at];
                    let mut v = f32::from(raw) - black;
                    let mut blended = false;
                    if tile_hot {
                        // The scene point member 1 sees at this photosite.
                        let (sx, sy) = (x as f64 - shift[0], y as f64 - shift[1]);
                        let (si, sj) = (sx.round() as isize, sy.round() as isize);
                        let top =
                            first_bright.max(si - GUARD, sj - GUARD, si + GUARD, sj + GUARD, true);
                        let w = ramp(top, black, full);
                        if w > 0.0 {
                            let c = strehl_core::pixel_shift::cfa_colour(x as isize, y as isize);
                            let shorter = value_from(c, sx, sy);
                            v = v * (1.0 - w) + shorter * w;
                            n += 1;
                            blended = true;
                        }
                    }
                    if out.scale > 1.0 {
                        v *= inv_scale;
                    }
                    if out.scale > 1.0 || blended {
                        row[at] = (v + black).round().clamp(0.0, STORE_MAX) as u16;
                    }
                }
            }
            replaced.fetch_add(n, std::sync::atomic::Ordering::Relaxed);
        });
    };
    let origin = (m1.active.x, m1.active.y);
    let stride = m1.stride;
    rewrite(&mut m1.data, stride, origin, [0.0, 0.0]);
    if let Some(g) = group.as_mut() {
        let shifts: Vec<[f64; 2]> = (1..4).map(|j| member_shift(j, g)).collect();
        for (k, f) in g.members.iter_mut().enumerate() {
            let (s, o) = (f.stride, (f.active.x, f.active.y));
            rewrite(&mut f.data, s, o, shifts[k]);
        }
    }
    out.replaced = replaced.into_inner();
    drop(views);
    for m in rungs {
        recycle_buffer(m.m1.data);
        for f in m.group.into_iter().flat_map(|g| g.members) {
            recycle_buffer(f.data);
        }
    }
    out
}

/// A refused highlight group rebuilt from where its members were measured
/// (N11, as `StackGroups::assemble_measured` rebuilds a base group, by
/// their whole-frame fits without fields): the virtual group at the output
/// offsets. `Err` (the members, unchanged) when no member could be placed.
/// `rows` ([`ROW_TERM_ENV`]): each member's row term added (`Rows`), or
/// reversed (`Negate`).
fn rebuild_companion(
    m1: &mut strehl_raw::Frame,
    group: MeasuredGroup,
    noise: &NoiseModel,
    m: &crate::pixel_shift_cmd::GroupMeasurement,
    rows: RowTermMode,
) -> std::result::Result<(MeasuredGroup, f32), Vec<strehl_raw::Frame>> {
    let fits = crate::measured_assembly::fits_of_check(&m.check);
    let members: Vec<strehl_raw::Frame> = group.members.into();
    // Placed by the whole-frame fits alone: a highlight group's tiles are
    // mostly dark, and its fields read noise (MEASURED on the 2026-11-29
    // wing: corners at 0.96 px median against the base groups' 0.23,
    // taken seconds apart on the same rig; `field-sizes.py` in
    // `experiments/exposure-ladder-2026-12-04`). Survey A23: those fields
    // were a real local slope of the rig's motion during the readout,
    // extended to the corners; `STREHL_HIGHLIGHT_ROW_TERM` places each
    // member by a bounded function of the row instead
    // (`experiments/software-round-2026-12-07/a23.md`).
    // `STREHL_HIGHLIGHT_REBUILD_FIELDS=measure` (diagnostic): measure them
    // as a base group's are, to compare the members' agreement each way.
    let fields = match rows.sign() {
        Some(sign) => crate::measured_assembly::measure_row_terms(m1, &members, &fits)
            .into_iter()
            .map(|r| {
                r.map(|r| {
                    crate::measured_assembly::Field::of_rows(if sign < 0.0 {
                        r.negated()
                    } else {
                        r
                    })
                })
            })
            .collect(),
        _ if std::env::var("STREHL_HIGHLIGHT_REBUILD_FIELDS").is_ok_and(|v| v == "measure") => {
            crate::measured_assembly::measure_fields(m1, &members, &fits)
        }
        _ => vec![None; members.len()],
    };
    if rows != RowTermMode::Off && std::env::var("STREHL_HIGHLIGHT_ROW_TERM_TRACE").is_ok() {
        // Diagnostic: the measured terms, for scoring against glints.
        let terms: Vec<String> = fields
            .iter()
            .map(|f| match f.and_then(|f| f.rows) {
                Some(r) => format!("{:?}", r.knots),
                None => "none".into(),
            })
            .collect();
        eprintln!(
            "row term        : {} fits {:?} terms [{}]",
            m1.path.display(),
            fits.iter()
                .map(|f| [
                    f.offset.0 as f64 + f.residual[0],
                    f.offset.1 as f64 + f.residual[1]
                ])
                .collect::<Vec<_>>(),
            terms.join("; ")
        );
    }
    match crate::measured_assembly::assemble_group(
        m1,
        members,
        &fits,
        &fields,
        1.0,
        noise,
        &crate::measured_assembly::PARAMS,
    ) {
        Ok((outcome, three, rest)) => {
            for f in rest {
                recycle_buffer(f.data);
            }
            // The placed members' mean robustness weight (member 1's is 1).
            let w: Vec<f32> = outcome
                .mean_weight
                .iter()
                .skip(1)
                .zip(outcome.shifts.iter().skip(1))
                .filter(|(_, s)| s.is_some())
                .map(|(w, _)| *w)
                .collect();
            let weight = w.iter().sum::<f32>() / w.len().max(1) as f32;
            Ok((
                MeasuredGroup {
                    members: three,
                    offsets: crate::measured_assembly::OUTPUT_OFFSETS,
                    gains: [1.0; 4],
                    residuals: None,
                    keep: true,
                    noise_scales: None,
                },
                weight,
            ))
        }
        Err(members) => Err(members),
    }
}

// ---------------------------------------------------------------------------
// the base group's brightness, per photosite
// ---------------------------------------------------------------------------

/// The brightest of the four samples each photosite of a group holds (its
/// red, two greens and blue), raw codes, over the active area; and its
/// maximum per [`TILE`] square.
struct Bright {
    w: usize,
    h: usize,
    b: Vec<u16>,
    tw: usize,
    tiles: Vec<u16>,
}

impl Bright {
    /// A group's, or a lone frame's (each photosite its own sample).
    #[cfg(test)]
    fn new(frame: &strehl_raw::Frame, group: Option<&MeasuredGroup>) -> Self {
        Self::new_rows(frame, group, None)
    }

    /// [`Self::new`] over only the tile rows `rows` marks (by tile row);
    /// every other photosite and tile reads 0 and must not be read.
    fn new_rows(
        frame: &strehl_raw::Frame,
        group: Option<&MeasuredGroup>,
        rows: Option<&[bool]>,
    ) -> Self {
        match group {
            Some(group) => Self::of(
                frame,
                &[
                    &frame.data,
                    &group.members[0].data,
                    &group.members[1].data,
                    &group.members[2].data,
                ],
                &group.offsets,
                rows,
            ),
            None => Self::of(frame, &[&frame.data], &[(0, 0)], rows),
        }
    }

    /// Over the members `sources` (member 1 first; buffers of `frame`'s
    /// geometry) at their measured `offsets`: each photosite the largest of
    /// the members' samples that lie inside the buffer, 0 if none does.
    /// Computed a row and a member at a time over the columns where the
    /// member's shifted row is inside the buffer: the same maxima as testing
    /// each sample, in an order a maximum does not see.
    fn of(
        frame: &strehl_raw::Frame,
        sources: &[&[u16]],
        offsets: &[(isize, isize)],
        rows: Option<&[bool]>,
    ) -> Self {
        let (ax, ay) = (frame.active.x as isize, frame.active.y as isize);
        let (w, h) = (frame.active.width, frame.active.height);
        let (stride, bh) = (frame.stride as isize, frame.buffer_height as isize);
        let (tw, th) = (w.div_ceil(TILE), h.div_ceil(TILE));
        let mut b = vec![0u16; w * h];
        let mut tiles = vec![0u16; tw * th];
        b.par_chunks_mut(TILE * w)
            .zip(tiles.par_chunks_mut(tw))
            .enumerate()
            .for_each(|(ty, (band, trow))| {
                if rows.is_some_and(|r| !r.get(ty).copied().unwrap_or(false)) {
                    return;
                }
                for (k, row) in band.chunks_mut(w).enumerate() {
                    let y = (ty * TILE + k) as isize;
                    for (src, &(ox, oy)) in sources.iter().zip(offsets) {
                        let by = ay + y + oy;
                        if by < 0 || by >= bh {
                            continue;
                        }
                        // Columns x with 0 <= ax + x + ox < stride.
                        let x0 = (-(ax + ox)).clamp(0, w as isize) as usize;
                        let x1 = (stride - (ax + ox)).clamp(0, w as isize) as usize;
                        if x0 >= x1 {
                            continue;
                        }
                        let start = (by * stride + ax + ox + x0 as isize) as usize;
                        let line = &src[start..start + (x1 - x0)];
                        for (o, &v) in row[x0..x1].iter_mut().zip(line) {
                            *o = (*o).max(v);
                        }
                    }
                    for (chunk, t) in row.chunks(TILE).zip(trow.iter_mut()) {
                        *t = chunk.iter().copied().fold(*t, u16::max);
                    }
                }
            });
        Self { w, h, b, tw, tiles }
    }

    /// Maximum over the inclusive window, clamped to the active area, of the
    /// tiles (`exact` false, an upper bound) or the photosites.
    fn max(&self, x0: isize, y0: isize, x1: isize, y1: isize, exact: bool) -> u16 {
        let cx = |x: isize| x.clamp(0, self.w as isize - 1) as usize;
        let cy = |y: isize| y.clamp(0, self.h as isize - 1) as usize;
        let (x0, x1, y0, y1) = (cx(x0), cx(x1), cy(y0), cy(y1));
        let mut m = 0u16;
        if exact {
            for y in y0..=y1 {
                for &v in &self.b[y * self.w + x0..=y * self.w + x1] {
                    m = m.max(v);
                }
            }
        } else {
            for ty in y0 / TILE..=y1 / TILE {
                for tx in x0 / TILE..=x1 / TILE {
                    m = m.max(self.tiles[ty * self.tw + tx]);
                }
            }
        }
        m
    }
}

/// Plan X5's cue, for the in-capture checker: the CFA sites (2 x 2
/// photosite quads of member 1's active area) any of whose colours is at or
/// above [`RAMP_HI`] of the raw pin, the level from which the fusion
/// replaces a site outright. Member 1 alone, so a group the stack demotes
/// counts on the same scale as one it assembles. With the capture's subject
/// (`plan.subject` rings, normalised to the active area), only sites inside
/// it count.
pub(crate) fn pinned_sites(
    frame: &strehl_raw::Frame,
    subject: Option<&[strehl_core::subject::Ring]>,
) -> usize {
    let (ax, ay) = (frame.active.x, frame.active.y);
    let (w, h) = (frame.active.width, frame.active.height);
    let black = frame.levels.black;
    let near = (black + RAMP_HI * (f32::from(CONTAINER_MAX_DN) - black)) as u16;
    let (qw, qh) = (w / 2, h / 2);
    let mask = subject.map(|rings| {
        let (cols, rows) = (qw.div_ceil(TILE), qh.div_ceil(TILE));
        let cell = [2.0 * TILE as f64 / w as f64, 2.0 * TILE as f64 / h as f64];
        strehl_core::subject::rasterize(rings, cols, rows, cell)
    });
    let tw = qw.div_ceil(TILE);
    (0..qh)
        .into_par_iter()
        .map(|qy| {
            let r0 = &frame.data[(ay + 2 * qy) * frame.stride + ax..][..2 * qw];
            let r1 = &frame.data[(ay + 2 * qy + 1) * frame.stride + ax..][..2 * qw];
            (0..qw)
                .filter(|&qx| {
                    let m = r0[2 * qx]
                        .max(r0[2 * qx + 1])
                        .max(r1[2 * qx])
                        .max(r1[2 * qx + 1]);
                    m >= near
                        && mask
                            .as_ref()
                            .is_none_or(|k| k[(qy / TILE) * tw + qx / TILE])
                })
                .count()
        })
        .sum()
}

/// The ramp's weight for a window's brightest raw code.
fn ramp(v: u16, black: f32, full: f32) -> f32 {
    let u = ((f32::from(v) - black) / full - RAMP_LO) / (RAMP_HI - RAMP_LO);
    let u = u.clamp(0.0, 1.0);
    u * u * (3.0 - 2.0 * u)
}

/// `STREHL_HIGHLIGHT_PINNED_HUE` (lane qf-pinned, log Q17): what the blend
/// takes where the companion itself pins. Unset, empty or `off`: each
/// colour's own companion sample, as before (byte-identical); since lane
/// qf-pinned-auto's default commit, unset or empty is `auto`. `lift`: at a
/// photosite where any colour's companion sample reaches its pin
/// (`companion_pin`, raw), each colour whose own sample is at [`LIFT_OWN`]
/// of that pin or more (clipped, or nearly) is raised to the photosite's
/// largest white-balanced level (the largest of its colours' samples times
/// their gains, over the colour's gain); it is never lowered, and a colour
/// under that share keeps its sample. A colour clipped even in the shortest
/// exposure (green on a green-white specular) is so no longer drawn below
/// the colours that are not (violet inside white, green flames beside it),
/// while a saturated glint whose dominant colour clips keeps its hue: that
/// colour is already the largest, and the others are not touched. (The
/// first build's `white`, every colour set to that level, greyed such
/// glints; review of lane qf-pinned, section D.) Without colour carry the
/// photosite's colours are the quad's four sites. The lateral-colour
/// preview takes each colour's own sample whatever the value
/// ([`plan_for`]), so its measurements are the off render's.
///
/// `auto` (lane qf-pinned-auto): each fused frame takes `lift` only when its
/// companion holds [`AUTO_MIN_CLIPPED`] photosite (one is enough) at the
/// companion's own pin in the shortest exposure rung fused into it
/// ([`clipped_photosites`], counted on the decoded companion, a pure function
/// of its files); every other frame takes the off path exactly (no maxima,
/// no extra device planes). A stack with no such frame is the off render byte
/// for byte.
pub(crate) const PINNED_HUE_ENV: &str = "STREHL_HIGHLIGHT_PINNED_HUE";

/// [`PINNED_HUE_ENV`]'s value.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub(crate) enum PinnedHue {
    Off,
    Lift,
    /// [`PINNED_HUE_ENV`]`=auto`, the default (lane qf-pinned-auto, on the
    /// owner's yes): lift on the frames whose companion is clipped
    /// ([`auto_choice`]); a frame's fusion holds `Off` or `Lift`.
    #[default]
    Auto,
}

/// [`PinnedHue::Auto`]: a fused frame takes `lift` when its companion holds
/// this many photosites at the companion's own pin in its shortest fused
/// rung: one. The review of lane qf-pinned-auto (2026-12-20) measured that
/// the lift is local (unlifted planes keep off's colour on most of their
/// flame pixels) and that 98.9 % of the 3406 flame regions on the 12-05
/// scarab are under 256 px, so a higher threshold would leave a small glint
/// its violet. Lift on a frame with no pinned photosite changes no pixel;
/// the off path for a count of 0 saves its work. The ladder capture of
/// 2026-12-06 lifts 8 planes (1 or 2 photosites each, a real glint moving
/// across planes 103 to 116) with the same bytes.
///
/// Not [`STILL_CLIPPED_PLANE_MIN`] (256 samples): that one decides when the
/// desktop's Checks sentence warns that a plane stayed clipped, a warning
/// about the picture, not this choice of path.
pub(crate) const AUTO_MIN_CLIPPED: usize = 1;

/// [`PinnedHue::Auto`]'s choice for a frame whose companion holds `clipped`
/// photosites at its own pin ([`clipped_photosites`]). The same function on
/// every fold and every pass, so the CPU and the device fold decide alike.
pub(crate) fn auto_choice(clipped: usize) -> PinnedHue {
    if clipped >= AUTO_MIN_CLIPPED {
        PinnedHue::Lift
    } else {
        PinnedHue::Off
    }
}

/// What a fused frame's blend takes: `Off` in the lateral-colour preview
/// (which blends as off whatever the setting), [`auto_choice`] of the
/// companion's clipped count under `auto`, else the setting. Its inputs are
/// the setting, the pass and the companion's count: no fold, mode, cache or
/// journal enters it, so the CPU fold, the device's fold and the CPU
/// consumers of a device run decide a frame alike.
pub(crate) fn frame_choice(setting: PinnedHue, preview: bool, clipped: usize) -> PinnedHue {
    match setting {
        _ if preview => PinnedHue::Off,
        PinnedHue::Auto => auto_choice(clipped),
        chosen => chosen,
    }
}

/// Photosites of a decoded frame's active area at the companion's own pin
/// (black-subtracted, at `ramp_levels(full).2` of the container's room above
/// black, the level the blend counts as near the companion's pin): what
/// [`PinnedHue::Auto`] reads, counted once per decoded companion.
pub(crate) fn clipped_photosites(frame: &strehl_raw::Frame) -> usize {
    let black = frame.levels.black;
    let full = f32::from(CONTAINER_MAX_DN) - black;
    let (_, _, pin) = ramp_levels(full);
    // The smallest raw code the f32 test `v - black >= pin` admits, so the
    // pass is one integer comparison a photosite (a compiler vectorises it).
    let Some(at) = (0..=u16::MAX).find(|&v| f32::from(v) - black >= pin) else {
        return 0;
    };
    let (ax, ay) = (frame.active.x, frame.active.y);
    let (w, h) = (frame.active.width, frame.active.height);
    (0..h)
        .into_par_iter()
        .map(|y| {
            let row = &frame.data[(ay + y) * frame.stride + ax..][..w];
            row.iter().map(|&v| usize::from(v >= at)).sum::<usize>()
        })
        .sum()
}

/// [`clipped_photosites`] of a highlight group as the gather assembles it:
/// member 1 and, unless the group is used as member 1 alone, its other three
/// members (hunt log Q63: the lift acts on the assembled group, so a glint
/// pinned only in member 2, 3 or 4 counts). Only `auto`'s choice reads it,
/// at its threshold of one photosite, so summing over members or counting
/// their union gives the same choice.
fn group_clipped_photosites(m1: &strehl_raw::Frame, group: Option<&MeasuredGroup>) -> usize {
    clipped_photosites(m1) + group.map_or(0, |g| g.members.iter().map(clipped_photosites).sum())
}

/// [`PinnedHue::Lift`]: a colour counts as clipped from this share of the
/// companion's pin (a sample interpolated beside a clipped one reads a
/// little under it). The review's prototype value, not tuned.
pub(crate) const LIFT_OWN: f32 = 0.9;

fn parse_pinned_hue(v: Option<&str>) -> std::result::Result<PinnedHue, String> {
    match v.map(str::trim) {
        // The default is `auto`; `off` gives the render of before.
        None | Some("") | Some("auto") => Ok(PinnedHue::Auto),
        Some("off") => Ok(PinnedHue::Off),
        Some("lift") => Ok(PinnedHue::Lift),
        Some(other) => Err(format!(
            "{PINNED_HUE_ENV}={other:?}: expected off, lift or auto"
        )),
    }
}

/// [`PINNED_HUE_ENV`], read once.
pub(crate) fn pinned_hue() -> Result<PinnedHue> {
    static CHOICE: std::sync::OnceLock<std::result::Result<PinnedHue, String>> =
        std::sync::OnceLock::new();
    CHOICE
        .get_or_init(|| parse_pinned_hue(std::env::var(PINNED_HUE_ENV).ok().as_deref()))
        .clone()
        .map_err(|e| anyhow::anyhow!(e))
}

/// The fold planes holding the colours of one photosite ([`fold_sites`]):
/// with colour carry, each CFA site and its two carried channels; without,
/// the quad's four CFA sites.
const PINNED_GROUPS_CARRY: [[usize; 3]; 4] = [[0, 4, 5], [1, 6, 7], [2, 8, 9], [3, 10, 11]];
const PINNED_GROUP_QUAD: [usize; 4] = [0, 1, 2, 3];

/// The planes sharing plane `p`'s photosite ([`PINNED_GROUPS_CARRY`]).
fn pinned_group(p: usize, carry: bool) -> &'static [usize] {
    if carry {
        PINNED_GROUPS_CARRY
            .iter()
            .find(|g| g.contains(&p))
            .map_or(&PINNED_GROUP_QUAD[..0], |g| &g[..])
    } else {
        &PINNED_GROUP_QUAD
    }
}

/// [`PinnedHue::Lift`]'s value for a colour whose raw companion sample is
/// `v` and whose inverse white-balance gain is `inv`, where its photosite's
/// colours reach `raw` at most raw, `wb` at most white balanced (each sample
/// times its gain), and `open` at most white balanced among the colours under
/// [`LIFT_OWN`] of the pin (the unclipped ones; [`LIFT_NONE`] when every colour
/// is at or over it). Once `raw` reaches the companion's pin and `v` is at
/// [`LIFT_OWN`] of it, `v` is raised to the unclipped colours' level, the
/// larger of `v` and `open * inv`: a clipped colour is at least as bright as
/// what the photosite measured truly, and no more is known. A second clipped
/// or near-clipped colour of a saturated glint is so not raised to the first
/// (an orange glint stays orange, a deep blue one blue; re-review of lane
/// qf-pinned, section 1). When every colour is clipped there is no unclipped
/// level and each is raised to the largest balanced level, `wb`: the site is
/// drawn white, its only lower bound. Else `v` (the device's `hl_blend`,
/// operand for operand).
#[inline]
fn pinned_lift(v: f32, inv: f32, [raw, wb, open]: [f32; 3], companion_pin: f32) -> f32 {
    if raw >= companion_pin && v >= LIFT_OWN * companion_pin {
        let level = if open > LIFT_NONE_BELOW { open } else { wb };
        v.max(level * inv)
    } else {
        v
    }
}

/// [`pinned_largest`]'s unclipped level when no colour is unclipped (the
/// device stores the same), and the bound under which a level reads as none.
pub(crate) const LIFT_NONE: f32 = -1.0e30;
const LIFT_NONE_BELOW: f32 = -1.0e29;

/// [`PinnedHue::Lift`] in a CPU blend: the plane's inverse gain, and its
/// photosite's largest raw, white-balanced and unclipped white-balanced
/// companion samples by full quad index ([`pinned_largest`]).
type LiftBlend<'a> = (f32, &'a (dyn Fn(usize) -> [f32; 3] + Sync));

/// The largest raw and white-balanced companion samples of `samples`
/// (`(raw, gain)`), and the largest white-balanced among those under `share`
/// (the unclipped colours), as [`pinned_lift`] takes them; `-inf`, `-inf`
/// and [`LIFT_NONE`] for none.
#[inline]
fn pinned_largest(samples: impl Iterator<Item = (f32, f32)>, share: f32) -> [f32; 3] {
    samples.fold(
        [f32::NEG_INFINITY, f32::NEG_INFINITY, LIFT_NONE],
        |[r, w, o], (v, g)| {
            let b = v * g;
            [r.max(v), w.max(b), if v < share { o.max(b) } else { o }]
        },
    )
}

// ---------------------------------------------------------------------------
// assembled samples of a group (no interpolation of colour)
// ---------------------------------------------------------------------------

/// A four-shot group read as the gather assembles it (`measured_rows`,
/// without white balance): every photosite's red, green (mean of two) and
/// blue, black-subtracted and divided by the member's exposure gain. A group
/// that failed its check is its member 1 alone, a mosaic: there a colour a
/// photosite lacks is the mean of its nearest photosites of that colour
/// (for the ratio's patches and the hand-over check only; the gather
/// demosaics such a frame as it does any).
struct Assembled<'a> {
    sources: [&'a [u16]; 4],
    offsets: [(isize, isize); 4],
    /// `site_members` at each photosite parity (`(y & 1) * 2 + (x & 1)`):
    /// a member's colour at a photosite depends only on the parity of its
    /// position plus its offset, so this is `site_members` everywhere.
    members_at: [[usize; 4]; 4],
    inv: [f32; 4],
    single: bool,
    stride: isize,
    bh: isize,
    origin: (isize, isize),
    size: (isize, isize),
    black: f32,
}

impl<'a> Assembled<'a> {
    fn new(frame: &'a strehl_raw::Frame, group: Option<&'a MeasuredGroup>) -> Self {
        let (sources, offsets, inv) = match group {
            Some(group) => (
                [
                    &frame.data[..],
                    &group.members[0].data[..],
                    &group.members[1].data[..],
                    &group.members[2].data[..],
                ],
                group.offsets,
                group.gains.map(|g| (1.0 / g) as f32),
            ),
            None => ([&frame.data[..]; 4], [(0, 0); 4], [1.0; 4]),
        };
        let members_at = [(0, 0), (1, 0), (0, 1), (1, 1)]
            .map(|(x, y)| strehl_core::pixel_shift::site_members(&offsets, x, y));
        Self {
            sources,
            offsets,
            members_at,
            inv,
            single: group.is_none(),
            stride: frame.stride as isize,
            bh: frame.buffer_height as isize,
            origin: (frame.active.x as isize, frame.active.y as isize),
            size: (frame.active.width as isize, frame.active.height as isize),
            black: frame.levels.black,
        }
    }

    fn at(&self, j: usize, x: isize, y: isize) -> f32 {
        let (ox, oy) = self.offsets[j];
        let bx = (self.origin.0 + x + ox).clamp(0, self.stride - 1);
        let by = (self.origin.1 + y + oy).clamp(0, self.bh - 1);
        (f32::from(self.sources[j][(by * self.stride + bx) as usize]) - self.black) * self.inv[j]
    }

    /// Colour `c` (0 red, 1 green, 2 blue) at photosite `(x, y)`.
    fn sample(&self, c: usize, x: isize, y: isize) -> f32 {
        let x = x.clamp(0, self.size.0 - 1);
        let y = y.clamp(0, self.size.1 - 1);
        if self.single {
            let own = strehl_core::pixel_shift::cfa_colour(x, y);
            if own == c {
                return self.at(0, x, y);
            }
            let near: &[(isize, isize)] = match (c, own) {
                // Green at a red or blue photosite: its four edge neighbours.
                (1, _) => &[(-1, 0), (1, 0), (0, -1), (0, 1)],
                // Red at blue or blue at red: the four diagonals.
                (_, 0 | 2) => &[(-1, -1), (1, -1), (-1, 1), (1, 1)],
                // Red or blue at a green photosite: the row's or the column's.
                _ => {
                    if strehl_core::pixel_shift::cfa_colour(x + 1, y) == c {
                        &[(-1, 0), (1, 0)]
                    } else {
                        &[(0, -1), (0, 1)]
                    }
                }
            };
            let sum: f32 = near
                .iter()
                .map(|&(dx, dy)| self.at(0, x + dx, y + dy))
                .sum();
            return sum / near.len() as f32;
        }
        // `site_members(&self.offsets, x, y)` (`x`, `y` are not negative).
        let sm = &self.members_at[((y & 1) * 2 + (x & 1)) as usize];
        match c {
            0 => self.at(sm[0], x, y),
            2 => self.at(sm[3], x, y),
            _ => (self.at(sm[1], x, y) + self.at(sm[2], x, y)) * 0.5,
        }
    }

    /// Each colour's brightest raw code at a group's photosite `(x, y)`, clamped
    /// as [`Self::sample`]'s.
    fn codes3(&self, x: isize, y: isize) -> [u16; 3] {
        let (x, y) = (x.clamp(0, self.size.0 - 1), y.clamp(0, self.size.1 - 1));
        let sm = &self.members_at[((y & 1) * 2 + (x & 1)) as usize];
        let code = |j: usize| {
            let (ox, oy) = self.offsets[j];
            let bx = (self.origin.0 + x + ox).clamp(0, self.stride - 1);
            let by = (self.origin.1 + y + oy).clamp(0, self.bh - 1);
            self.sources[j][(by * self.stride + bx) as usize]
        };
        [code(sm[0]), code(sm[1]).max(code(sm[2])), code(sm[3])]
    }

    /// `[self.sample(0, x, y), self.sample(1, x, y), self.sample(2, x, y)]`,
    /// the photosite's members found once.
    fn sample3(&self, x: isize, y: isize) -> [f32; 3] {
        if self.single {
            return [0, 1, 2].map(|c| self.sample(c, x, y));
        }
        let x = x.clamp(0, self.size.0 - 1);
        let y = y.clamp(0, self.size.1 - 1);
        let sm = &self.members_at[((y & 1) * 2 + (x & 1)) as usize];
        [
            self.at(sm[0], x, y),
            (self.at(sm[1], x, y) + self.at(sm[2], x, y)) * 0.5,
            self.at(sm[3], x, y),
        ]
    }

    /// Colour `c` at a fractional photosite, Catmull-Rom.
    fn interpolate(&self, c: usize, x: f64, y: f64) -> f32 {
        let (x0, y0) = (x.floor(), y.floor());
        let wx = cr(x - x0);
        let wy = cr(y - y0);
        let (x0, y0) = (x0 as isize, y0 as isize);
        let mut acc = 0.0f32;
        for (j, wyj) in wy.iter().enumerate() {
            let mut row = 0.0f32;
            for (i, wxi) in wx.iter().enumerate() {
                row += self.sample(c, x0 - 1 + i as isize, y0 - 1 + j as isize) * wxi;
            }
            acc += row * wyj;
        }
        acc
    }

    fn inside(&self, x: f64, y: f64, margin: f64) -> bool {
        x >= margin
            && y >= margin
            && x <= self.size.0 as f64 - 1.0 - margin
            && y <= self.size.1 as f64 - 1.0 - margin
    }
}

fn cr(f: f64) -> [f32; 4] {
    let f = f as f32;
    let (f2, f3) = (f * f, f * f * f);
    [
        -0.5 * f3 + f2 - 0.5 * f,
        1.5 * f3 - 2.5 * f2 + 1.0,
        -1.5 * f3 + 2.0 * f2 + 0.5 * f,
        0.5 * f3 - 0.5 * f2,
    ]
}

/// The map from a base photosite to the companion photosite that sees the
/// same scene point, for one colour's lateral-colour transform.
#[derive(Clone, Copy)]
struct PointMap {
    m: Similarity,
    centre: (f64, f64),
}

impl PointMap {
    fn new(base: Similarity, companion: Similarity, centre: (f64, f64)) -> Option<Self> {
        Some(Self {
            m: base.invert()?.then(companion),
            centre,
        })
    }

    fn apply(&self, x: f64, y: f64) -> (f64, f64) {
        let (sx, sy) = self
            .m
            .apply_at(x * 0.5, y * 0.5, self.centre.0, self.centre.1);
        (2.0 * sx, 2.0 * sy)
    }
}

// ---------------------------------------------------------------------------
// the shift and the ratio
// ---------------------------------------------------------------------------

/// Member 1 of the companion against member 1 of its plane's base group, on
/// block luma as member offsets are measured (`pixel_shift::register`),
/// both clipped at 0.6 of the pin and the companion scaled by `k`, so the
/// pinned parts of the base cannot steer it: photosites, the companion's
/// position of the scene point base `(x, y)` sees is `(x + d.x, y + d.y)`.
#[cfg(test)]
fn measure_shift(
    anchor: &strehl_raw::Frame,
    companion: &strehl_raw::Frame,
    k: f64,
) -> std::result::Result<[f64; 2], String> {
    let (shift, note) = measure_shift_noted(anchor, companion, k);
    if let Some(n) = note {
        n.apply();
    }
    shift
}

/// What [`measure_shift`] says when its fallback takes a shift: its log
/// line, and whether it fused at zero ([`SHIFT_FALLBACKS`]). Kept with a
/// journaled shift so a later render says it too.
#[derive(Clone, Debug)]
struct ShiftNote {
    line: String,
    zero: bool,
}

impl ShiftNote {
    fn apply(&self) {
        eprintln!("{}", self.line);
        SHIFT_FALLBACKS[usize::from(self.zero)].fetch_add(1, std::sync::atomic::Ordering::Relaxed);
    }

    fn json(note: &Option<ShiftNote>) -> serde_json::Value {
        match note {
            Some(n) => serde_json::json!({ "line": n.line, "zero": n.zero }),
            None => serde_json::Value::Null,
        }
    }

    /// `None` if `v` is not a note's value; `Some(None)` for no note.
    fn from_json(v: &serde_json::Value) -> Option<Option<ShiftNote>> {
        if v.is_null() {
            return Some(None);
        }
        Some(Some(ShiftNote {
            line: v["line"].as_str()?.to_string(),
            zero: v["zero"].as_bool()?,
        }))
    }
}

/// A shift (or why it was refused) and its note as a journal value.
fn shift_json(m: &Measured<[f64; 2]>, note: &Option<ShiftNote>) -> serde_json::Value {
    use plan_journal::fbits;
    match m {
        Ok(d) => {
            serde_json::json!({ "ok": [fbits(d[0]), fbits(d[1])], "note": ShiftNote::json(note) })
        }
        Err(why) => serde_json::json!({ "err": why, "note": ShiftNote::json(note) }),
    }
}

fn shift_from_json(v: &serde_json::Value) -> Option<(Measured<[f64; 2]>, Option<ShiftNote>)> {
    let note = ShiftNote::from_json(&v["note"])?;
    if let Some(why) = v["err"].as_str() {
        return Some((Err(why.to_string()), note));
    }
    let d = v["ok"].as_array()?;
    (d.len() == 2).then_some(())?;
    Some((
        Ok([plan_journal::unfbits(&d[0])?, plan_journal::unfbits(&d[1])?]),
        note,
    ))
}

/// A ratio fit (or why it was refused) as a journal value, exact bits.
fn fit_json(f: &Measured<PairFit>) -> serde_json::Value {
    use plan_journal::fbits;
    match f {
        Ok(f) => serde_json::json!({ "ok": {
            "k": fbits(f.k),
            "start": fbits(f.start),
            "commanded": f.commanded,
            "correction_ev": fbits(f.correction_ev),
            "cells": f.cells,
            "split": f.split.map(fbits),
            "handover": f.handover.map(|(m, s, n)| serde_json::json!([fbits(m), fbits(s), n])),
        }}),
        Err(why) => serde_json::json!({ "err": why }),
    }
}

fn fit_from_json(v: &serde_json::Value) -> Option<Measured<PairFit>> {
    use plan_journal::unfbits;
    if let Some(why) = v["err"].as_str() {
        return Some(Err(why.to_string()));
    }
    let f = &v["ok"];
    let split = match &f["split"] {
        serde_json::Value::Null => None,
        s => Some(unfbits(s)?),
    };
    let handover = match &f["handover"] {
        serde_json::Value::Null => None,
        h => {
            let h = h.as_array()?;
            (h.len() == 3).then_some(())?;
            Some((unfbits(&h[0])?, unfbits(&h[1])?, h[2].as_u64()? as usize))
        }
    };
    Some(Ok(PairFit {
        k: unfbits(&f["k"])?,
        start: unfbits(&f["start"])?,
        commanded: f["commanded"].as_bool()?,
        correction_ev: unfbits(&f["correction_ev"])?,
        cells: f["cells"].as_u64()? as usize,
        split,
        handover,
    }))
}

/// [`measure_shift`] without saying anything: the shift, and what it
/// would say.
fn measure_shift_noted(
    anchor: &strehl_raw::Frame,
    companion: &strehl_raw::Frame,
    k: f64,
) -> (std::result::Result<[f64; 2], String>, Option<ShiftNote>) {
    if anchor.stride != companion.stride
        || anchor.buffer_height != companion.buffer_height
        || anchor.active != companion.active
    {
        return (
            Err("the companion's geometry differs from its plane's base group".into()),
            None,
        );
    }
    let black = anchor.levels.black;
    let full = f32::from(CONTAINER_MAX_DN) - black;
    let cap = (black + 0.6 * full) as u16;
    let a: Vec<u16> = anchor.data.par_iter().map(|&v| v.min(cap)).collect();
    let kf = k as f32;
    let c: Vec<u16> = companion
        .data
        .par_iter()
        .map(|&v| ((f32::from(v) - black) * kf + black).clamp(0.0, f32::from(cap)) as u16)
        .collect();
    fn view<'a>(
        data: &'a [u16],
        f: &strehl_raw::Frame,
    ) -> strehl_core::pixel_shift::MemberView<'a> {
        strehl_core::pixel_shift::MemberView {
            data,
            stride: f.stride,
            buffer_height: f.buffer_height,
            active: [f.active.x, f.active.y, f.active.width, f.active.height],
            black: f.levels.black,
            white: f.levels.white,
        }
    }
    let fit = strehl_core::pixel_shift::register(&view(&a, anchor), &view(&c, companion), 2, 2);
    if !(fit.structure > 0.8) && shift_fallback() {
        let measured = [
            fit.offset.0 as f64 + fit.residual[0],
            fit.offset.1 as f64 + fit.residual[1],
        ];
        let usable = fit.se <= SHIFT_SE_MAX
            && measured[0].hypot(measured[1]) <= SHIFT_FALLBACK_MAX
            && measured.iter().all(|v| v.is_finite());
        let line = format!(
            "highlights      : {}: structure {:.2}, shift {:.3?} +- {:.3} photosites; {} ({SHIFT_ENV}=fallback)",
            companion.path.display(),
            fit.structure,
            measured,
            fit.se,
            if usable {
                "used"
            } else {
                "fused at zero shift"
            }
        );
        return (
            Ok(if usable { measured } else { [0.0, 0.0] }),
            Some(ShiftNote {
                line,
                zero: !usable,
            }),
        );
    }
    if !(fit.structure > 0.8) {
        return (
            Err(format!(
                "its shift against the base group is unmeasurable (structure {:.2}, offset {:?}, \
                 remainder {:.2?} px, flux ratio {:.3})",
                fit.structure, fit.offset, fit.residual, fit.gain
            )),
            None,
        );
    }
    (
        Ok([
            fit.offset.0 as f64 + fit.residual[0],
            fit.offset.1 as f64 + fit.residual[1],
        ]),
        None,
    )
}

/// Survey A23/A24 (`STREHL_HIGHLIGHT_ROW_TERM`): a ladder's shorter rung
/// against the longer rung's member 1 as [`measure_shift`] reads them (the
/// same clipping and scale), on strips of rows: the two rungs' member 1s
/// each sample the rig's motion row by row, so their displacement is a
/// function of the row about the whole-frame shift `whole`. `None` when
/// fewer than three strips measure.
fn measure_shift_rows(
    anchor: &strehl_raw::Frame,
    companion: &strehl_raw::Frame,
    k: f64,
    whole: [f64; 2],
) -> Option<crate::measured_assembly::RowTerm> {
    let black = anchor.levels.black;
    let full = f32::from(CONTAINER_MAX_DN) - black;
    let cap = (black + 0.6 * full) as u16;
    let a: Vec<u16> = anchor.data.par_iter().map(|&v| v.min(cap)).collect();
    let kf = k as f32;
    let c: Vec<u16> = companion
        .data
        .par_iter()
        .map(|&v| ((f32::from(v) - black) * kf + black).clamp(0.0, f32::from(cap)) as u16)
        .collect();
    fn view<'a>(
        data: &'a [u16],
        f: &strehl_raw::Frame,
    ) -> strehl_core::pixel_shift::MemberView<'a> {
        strehl_core::pixel_shift::MemberView {
            data,
            stride: f.stride,
            buffer_height: f.buffer_height,
            active: [f.active.x, f.active.y, f.active.width, f.active.height],
            black: f.levels.black,
            white: f.levels.white,
        }
    }
    let terms = crate::measured_assembly::row_terms_of(
        &view(&a, anchor),
        &[view(&c, companion)],
        &[Some(whole)],
    );
    terms.into_iter().next().flatten()
}

/// The measured exposure ratio of one base frame and its companion.
#[derive(Clone, Debug)]
struct PairFit {
    /// Base units per companion unit.
    k: f64,
    /// Where the fit started (commanded, planted), and whether it was
    /// commanded at all.
    start: f64,
    commanded: bool,
    /// The correction the measurement applied, `log2(k / start)`.
    correction_ev: f64,
    /// Cells the ratio was measured on (0: the commanded ratio, confirmed
    /// by the hand-over sites), and how far its two halves disagree.
    cells: usize,
    split: Option<f64>,
    /// Scaled companion over base, green, where the base is at 0.50-0.75 of
    /// the pin and nothing near is brighter: median, robust spread, sites.
    handover: Option<(f64, f64, usize)>,
}

fn percentile(values: &[f32], fraction: f32) -> f32 {
    let mut sorted = values.to_vec();
    sorted.sort_by(f32::total_cmp);
    let position = fraction * (sorted.len() - 1) as f32;
    let low = position.floor() as usize;
    let high = position.ceil() as usize;
    sorted[low] + (sorted[high] - sorted[low]) * (position - low as f32)
}

#[allow(clippy::too_many_arguments)]
fn fit_pair(
    base: &Assembled<'_>,
    companion: &Assembled<'_>,
    bright: &Bright,
    maps: &[PointMap; 3],
    noise: &NoiseModel,
    start: f64,
    commanded: bool,
    borrowed: bool,
    black: f32,
    full: f32,
) -> std::result::Result<PairFit, String> {
    let e = ratio_cells(base, companion, bright, maps, noise, black, full);
    let (k, cells, split) = match e.ratio {
        Some(r) => (1.0 / r, e.cells, e.split()),
        // Nothing well exposed in both: the commanded ratio, if the
        // hand-over sites confirm it.
        None if commanded => (start, 0, None),
        None => {
            return Err(format!(
                "only {} cells are well exposed in both groups (need {}), and the capture \
                 records no commanded ratio",
                e.cells,
                crate::exposure_ratio::MIN_CELLS
            ));
        }
    };
    let correction_ev = (k / start).log2();
    if correction_ev.abs() > f64::from(CORRECTION_LIMIT_EV) {
        return Err(format!(
            "the measured ratio is {k:.3} against a start of {start:.3}: a correction of \
             {correction_ev:+.3} EV, beyond the {CORRECTION_LIMIT_EV} EV bound"
        ));
    }
    if let Some(s) = split
        && !(s <= HALVES_LIMIT)
    {
        return Err(format!(
            "two halves of the {cells} cells disagree by {:.2} % (limit {:.0} %)",
            100.0 * s,
            100.0 * HALVES_LIMIT
        ));
    }
    let mode = handover_mode().unwrap_or(HandoverMode::Window);
    let samples = handover_samples(base, companion, bright, maps, k, black, full, mode);
    let handover = (samples.len() >= 50).then(|| {
        let q = |p| f64::from(percentile(&samples, p));
        (q(0.5), 0.7413 * (q(0.75) - q(0.25)), samples.len())
    });
    let confirmed = match handover {
        Some((m, _, n)) if n >= MIN_HANDOVER => {
            if handover_gated(cells, n, borrowed) && !((m - 1.0).abs() <= HANDOVER_LIMIT) {
                return Err(format!(
                    "the {n} hand-over sites read {m:.4} after the {} ratio {k:.3} (limit 1 \
                     +- {HANDOVER_LIMIT})",
                    if cells > 0 { "measured" } else { "commanded" }
                ));
            }
            (m - 1.0).abs() <= HANDOVER_LIMIT
        }
        _ => false,
    };
    if cells == 0 && !confirmed {
        return Err(format!(
            "the exposure ratio could not be measured: {} cells well exposed in both groups \
             (need {}) and {} hand-over sites to confirm the commanded ratio (need \
             {MIN_HANDOVER})",
            e.cells,
            crate::exposure_ratio::MIN_CELLS,
            handover.map_or(0, |h| h.2)
        ));
    }
    Ok(PairFit {
        k,
        start,
        commanded,
        correction_ev,
        cells,
        split,
        handover,
    })
}

/// The shared estimator's cells for a base group and its companion: base
/// samples at each photosite, the companion's at the photosite its
/// placement maps it to (nearest; a cell's mean does not need the
/// fraction). Cells with a base sample at the fusion's ramp do not count.
#[allow(clippy::too_many_arguments)]
fn ratio_cells(
    base: &Assembled<'_>,
    companion: &Assembled<'_>,
    bright: &Bright,
    maps: &[PointMap; 3],
    noise: &NoiseModel,
    black: f32,
    full: f32,
) -> crate::exposure_ratio::Estimate {
    use crate::exposure_ratio::{CELL, Cell, HIGH, LOW};
    let lo = (black + RAMP_LO * full) as u16;
    let floor = (black + LOW * full) as u16;
    let (w, h) = (bright.w, bright.h);
    let cols = w.saturating_sub(2 * RATIO_MARGIN) / CELL;
    let rows = h.saturating_sub(2 * RATIO_MARGIN) / CELL;
    // Samples of each colour a mosaic cell holds: the standard error is
    // taken as a single exposure's, whatever the assembly adds.
    let mosaic = [CELL * CELL / 4, CELL * CELL / 2, CELL * CELL / 4];
    let planes = [CfaPlane::R, CfaPlane::G1, CfaPlane::B];
    let cells: Vec<Cell> = (0..rows)
        .into_par_iter()
        .flat_map_iter(|cy| {
            let mut out = Vec::new();
            for cx in 0..cols {
                let x0 = (RATIO_MARGIN + cx * CELL) as isize;
                let y0 = (RATIO_MARGIN + cy * CELL) as isize;
                let (x1, y1) = (x0 + CELL as isize - 1, y0 + CELL as isize - 1);
                // The brightest raw sample of the four members: a cell at the
                // ramp is pinned, and one under the floor everywhere cannot
                // count (most of a dark subject; it is not read further).
                let top = bright.max(x0, y0, x1, y1, true);
                if top >= lo || top < floor {
                    continue;
                }
                let mut long = [0.0f64; 3];
                for y in y0..=y1 {
                    for x in x0..=x1 {
                        let v = base.sample3(x, y);
                        for (s, v) in long.iter_mut().zip(v) {
                            *s += f64::from(v);
                        }
                    }
                }
                let n = (CELL * CELL) as f64;
                let long = long.map(|s| s / n);
                let share = long.map(|l| (l / f64::from(full)) as f32);
                // Only a cell some colour of which can count reads the
                // companion.
                if !share.iter().any(|s| (LOW..=HIGH).contains(s)) {
                    continue;
                }
                let corners = [(x0, y0), (x1, y0), (x0, y1), (x1, y1)];
                if !corners.iter().all(|&(x, y)| {
                    maps.iter().all(|m| {
                        let (u, v) = m.apply(x as f64, y as f64);
                        companion.inside(u, v, 4.0)
                    })
                }) {
                    continue;
                }
                let mut short = [0.0f64; 3];
                for y in y0..=y1 {
                    for x in x0..=x1 {
                        for (c, s) in short.iter_mut().enumerate() {
                            let (u, v) = maps[c].apply(x as f64, y as f64);
                            *s += f64::from(companion.sample(
                                c,
                                u.round() as isize,
                                v.round() as isize,
                            ));
                        }
                    }
                }
                for c in 0..3 {
                    let s = short[c] / n;
                    // P6: the cell's rows in the companion (one exposure's
                    // mosaic, as the standard error assumes); exactly 1 with
                    // no filled-sites map attached.
                    let filled = if noise.filled_sites().is_some() {
                        let (_, va) = maps[c].apply(x0 as f64, y0 as f64);
                        let (_, vb) = maps[c].apply(x1 as f64, y1 as f64);
                        let (va, vb) = (va.min(vb).round().max(0.0), va.max(vb).round().max(0.0));
                        f64::from(noise.mean_variance_scale(
                            planes[c],
                            va as usize,
                            vb as usize,
                            s.max(0.0) as f32,
                        ))
                    } else {
                        1.0
                    };
                    out.push(Cell {
                        colour: c,
                        long: long[c],
                        long_share: share[c],
                        pinned: false,
                        short: s,
                        short_se: (f64::from(noise.variance(planes[c], s.max(0.0) as f32))
                            / mosaic[c] as f64
                            * filled)
                            .sqrt(),
                    });
                }
            }
            out
        })
        .collect();
    crate::exposure_ratio::estimate(cells)
}

/// The hand-over: where the base is high but below the ramp, the scaled
/// companion must read what the base reads. `k` x companion / base, green,
/// over the sites where the base is at 0.50 to 0.75 of the pin and nothing
/// within four photosites reaches the ramp: per photosite under
/// [`HandoverMode::Site`], over a flat window under
/// [`HandoverMode::Window`] ([`HANDOVER_ENV`]).
#[allow(clippy::too_many_arguments)]
fn handover_samples(
    base: &Assembled<'_>,
    companion: &Assembled<'_>,
    bright: &Bright,
    maps: &[PointMap; 3],
    k: f64,
    black: f32,
    full: f32,
    mode: HandoverMode,
) -> Vec<f32> {
    let lo = (black + RAMP_LO * full) as u16;
    let (w, h) = (bright.w, bright.h);
    let (b_lo, b_hi) = (0.50 * full, RAMP_LO * full);
    let (r, step) = match mode {
        HandoverMode::Site => (0isize, 3usize),
        HandoverMode::Window => (HANDOVER_RADIUS, HANDOVER_STEP),
    };
    let edge = 8 + r as usize;
    let rows: Vec<Vec<f32>> = (edge..h.saturating_sub(edge))
        .step_by(step)
        .collect::<Vec<_>>()
        .into_par_iter()
        .map(|y| {
            let mut out = Vec::new();
            let yi = y as isize;
            for x in (edge..w.saturating_sub(edge)).step_by(step) {
                let xi = x as isize;
                // A window site's centre falls on one photosite colour at a
                // step of six; a lone frame's brightness there is that
                // colour's, so its 3 x 3 is read.
                let top = if r == 0 {
                    bright.b[y * w + x]
                } else {
                    bright.max(xi - 1, yi - 1, xi + 1, yi + 1, true)
                };
                if top < (black + b_lo) as u16 {
                    continue;
                }
                let (x0, y0, x1, y1) = (xi - r - 4, yi - r - 4, xi + r + 4, yi + r + 4);
                if bright.max(x0, y0, x1, y1, false) >= lo && bright.max(x0, y0, x1, y1, true) >= lo
                {
                    continue;
                }
                if mode == HandoverMode::Site {
                    let g = base.sample(1, xi, yi);
                    if !(g >= b_lo && g < b_hi) {
                        continue;
                    }
                    let (u, v) = maps[1].apply(x as f64, y as f64);
                    if !companion.inside(u, v, 4.0) {
                        continue;
                    }
                    out.push((k * f64::from(companion.interpolate(1, u, v)) / f64::from(g)) as f32);
                    continue;
                }
                // The base's window first: flat, and its mean in the band.
                let (mut sum, mut least, mut most) = (0.0f64, f32::INFINITY, f32::NEG_INFINITY);
                for wy in yi - r..=yi + r {
                    for wx in xi - r..=xi + r {
                        let g = base.sample(1, wx, wy);
                        sum += f64::from(g);
                        least = least.min(g);
                        most = most.max(g);
                    }
                }
                let n = ((2 * r + 1) * (2 * r + 1)) as f64;
                let mean = (sum / n) as f32;
                if !(mean >= b_lo && mean < b_hi) || !(least > 0.0 && most <= HANDOVER_FLAT * least)
                {
                    continue;
                }
                let corners = [
                    (xi - r, yi - r),
                    (xi + r, yi - r),
                    (xi - r, yi + r),
                    (xi + r, yi + r),
                ];
                if !corners.iter().all(|&(cx, cy)| {
                    let (u, v) = maps[1].apply(cx as f64, cy as f64);
                    companion.inside(u, v, 4.0)
                }) {
                    continue;
                }
                let mut short = 0.0f64;
                for wy in yi - r..=yi + r {
                    for wx in xi - r..=xi + r {
                        let (u, v) = maps[1].apply(wx as f64, wy as f64);
                        short += f64::from(companion.interpolate(1, u, v));
                    }
                }
                out.push((k * short / sum) as f32);
            }
            out
        })
        .collect();
    rows.into_iter()
        .flatten()
        .filter(|v| v.is_finite())
        .collect()
}

/// A rough ratio from the data, for a companion whose exposure the journal
/// does not record: the median base over companion green where both are
/// well exposed, at the same photosite (the shift is a fraction of one).
fn data_ratio(base: &Assembled<'_>, companion: &Assembled<'_>, full: f32) -> Option<f64> {
    let (w, h) = base.size;
    let mut r: Vec<f32> = Vec::new();
    for y in (64..h - 64).step_by(37) {
        for x in (64..w - 64).step_by(41) {
            let (a, b) = (base.sample(1, x, y), companion.sample(1, x, y));
            if a > 0.1 * full && a < 0.6 * full && b > 20.0 {
                r.push(a / b);
            }
        }
    }
    (r.len() >= 100).then(|| f64::from(percentile(&r, 0.5)))
}

// ---------------------------------------------------------------------------
// one frame's fusion
// ---------------------------------------------------------------------------

/// See [`Fusion::apply_variance`]; `model` is gain and read noise (DN) of
/// the two greens.
pub(crate) fn fused_variance(l: f32, w1: f32, w2: f32, model: [f32; 4], k: f32, ik: f32) -> f32 {
    let s = l.max(0.0);
    let c = s * ik;
    let kk = k * k;
    let base1 = model[0] * s + model[1] * model[1];
    let comp1 = model[0] * c + model[1] * model[1];
    let base2 = model[2] * s + model[3] * model[3];
    let comp2 = model[2] * c + model[3] * model[3];
    let keep1 = 1.0 - w1;
    let keep2 = 1.0 - w2;
    let v1 = keep1 * keep1 * base1 + w1 * w1 * (kk * comp1);
    let v2 = keep2 * keep2 * base2 + w2 * w2 * (kk * comp2);
    0.25 * (v1 + v2)
}

/// The base frame `path`'s companion in this render, if it has one: a cheap
/// test for a consumer.
pub(crate) fn companion_of(path: &Path) -> Option<Arc<CompanionRef>> {
    table()
        .lock()
        .unwrap_or_else(|e| e.into_inner())
        .get(path)
        .cloned()
}

/// What [`plan`] needs of the consumer.
pub(crate) struct Inputs<'a> {
    /// Member 1 of the base group, before the gather writes it.
    pub frame: &'a strehl_raw::Frame,
    /// Its checked group's other members; `None` when the group was demoted
    /// and the frame is folded as member 1 alone.
    pub group: Option<&'a MeasuredGroup>,
    /// The base frame's placement, as its gather uses it.
    pub t: Similarity,
    /// Another frame's placement, as its gather would use it.
    pub placement: &'a dyn Fn(usize) -> Option<Similarity>,
    pub full: PlaneGeometry,
    /// The analysis rectangle: x, y, width, height.
    pub rect: [usize; 4],
    /// Only these gather bands are consumed (`WarpScratch::bands`).
    pub bands: Option<&'a [bool]>,
    /// Of those, only these full-plane columns of each band
    /// (`WarpScratch::columns`, with [`Self::bands`]).
    pub columns: Option<&'a [Vec<(usize, usize)>]>,
    /// The fold carries the eight non-native channels too.
    pub carry: bool,
}

/// The base frame's brightness about each pull, as the fusion weighs a
/// site: per photosite floor `(fx, fy)`, the largest raw code of the
/// group's photosites in `[fx - 1 - r, fx + 2 + r]` each way, each end
/// clamped to the active area ([`Bright::max`]), for `r = widen` (the
/// weight's window) and `r = reach` (the pinned count's). Kept over
/// `[-pad, n + pad)`, beyond which every window clamps to the same
/// photosites. The device builds the same two maps (`hl_dilate_h`, `_v`).
struct Dilated {
    pad: usize,
    /// Padded width and height.
    pw: usize,
    ph: usize,
    wide: Vec<u16>,
    narrow: Vec<u16>,
}

/// The padding [`Dilated`] keeps around the active area for a weight window
/// of `widen`.
fn dilated_pad(widen: usize) -> usize {
    widen + 3
}

/// `out[i]` = the largest of `src[a..=b]`, `(a, b)` the window
/// `[x - 1 - r, x + 2 + r]` about `x = i - pad`, each end clamped to `src`
/// ([`Dilated`]'s row maxima). Where the window lies inside `src` it is the
/// maximum over `4 + 2r` consecutive samples, taken from two overlapping
/// power-of-two windows (a maximum is exact in any grouping); at the ends,
/// sample by sample.
fn row_window_max(src: &[u16], out: &mut [u16], r: usize, pad: usize, pow: &mut Vec<u16>) {
    let n = src.len();
    let len = 4 + 2 * r;
    let span = |x: isize| {
        let c = |v: isize| v.clamp(0, n as isize - 1) as usize;
        (c(x - 1 - r as isize), c(x + 2 + r as isize))
    };
    // Largest power of two not above `len`, and the maxima over windows of
    // that many samples starting at each position.
    let mut p = 1usize;
    while p * 2 <= len {
        p *= 2;
    }
    let interior = n >= len;
    if interior {
        pow.clear();
        pow.extend_from_slice(src);
        let mut have = 1usize;
        while have < p {
            // pow[s] = max(src[s..s + have]) -> max(src[s..s + 2 have]).
            for s in 0..n - have {
                pow[s] = pow[s].max(pow[s + have]);
            }
            have *= 2;
        }
    }
    for (i, o) in out.iter_mut().enumerate() {
        let x = i as isize - pad as isize;
        let start = x - 1 - r as isize;
        if interior && start >= 0 && start as usize + len <= n {
            let s = start as usize;
            *o = pow[s].max(pow[s + len - p]);
        } else {
            let (a, b) = span(x);
            *o = src[a..=b].iter().copied().max().unwrap_or(0);
        }
    }
}

impl Dilated {
    #[cfg(test)]
    fn new(bright: &Bright, widen: usize, reach: usize) -> Self {
        Self::new_rows(bright, widen, reach, None)
    }

    /// [`Self::new`] over only the padded rows `rows` marks (by padded row
    /// index, `y + pad`); other rows read 0 and must not be read. `bright`
    /// must hold every photosite row those rows' windows reach
    /// ([`Dilated::bright_rows`]).
    fn new_rows(bright: &Bright, widen: usize, reach: usize, rows: Option<&[bool]>) -> Self {
        let (w, h) = (bright.w, bright.h);
        let pad = dilated_pad(widen);
        let (pw, ph) = (w + 2 * pad, h + 2 * pad);
        let (wd, rc) = (widen as isize, reach as isize);
        let span = |x: isize, r: isize, n: usize| {
            let c = |v: isize| v.clamp(0, n as isize - 1) as usize;
            (c(x - 1 - r), c(x + 2 + r))
        };
        // The photosite rows the wanted rows' windows read (the narrow
        // window lies inside the wide one).
        let source_rows: Option<Vec<bool>> = rows.map(|m| Self::bright_rows(m, h, widen));
        // Row maxima over the padded columns, both windows.
        let mut rows_wide = vec![0u16; pw * h];
        let mut rows_narrow = vec![0u16; pw * h];
        rows_wide
            .par_chunks_mut(pw)
            .zip(rows_narrow.par_chunks_mut(pw))
            .enumerate()
            .for_each_init(Vec::new, |pow, (y, (rw, rn))| {
                if source_rows.as_ref().is_some_and(|m| !m[y]) {
                    return;
                }
                let src = &bright.b[y * w..(y + 1) * w];
                row_window_max(src, rw, widen, pad, pow);
                row_window_max(src, rn, reach, pad, pow);
            });
        let mut wide = vec![0u16; pw * ph];
        let mut narrow = vec![0u16; pw * ph];
        wide.par_chunks_mut(pw)
            .zip(narrow.par_chunks_mut(pw))
            .enumerate()
            .for_each(|(i, (ow, on))| {
                if rows.is_some_and(|m| !m[i]) {
                    return;
                }
                let y = i as isize - pad as isize;
                for (out, rows, r) in [(ow, &rows_wide, wd), (on, &rows_narrow, rc)] {
                    let (a, b) = span(y, r, h);
                    out.copy_from_slice(&rows[a * pw..(a + 1) * pw]);
                    for k in a + 1..=b {
                        for (o, v) in out.iter_mut().zip(&rows[k * pw..(k + 1) * pw]) {
                            *o = (*o).max(*v);
                        }
                    }
                }
            });
        Self {
            pad,
            pw,
            ph,
            wide,
            narrow,
        }
    }

    /// The photosite rows (of `h`) whose samples the padded rows `rows`
    /// marks read, through the wider window.
    fn bright_rows(rows: &[bool], h: usize, widen: usize) -> Vec<bool> {
        let pad = dilated_pad(widen) as isize;
        let wd = widen as isize;
        let c = |v: isize| v.clamp(0, h as isize - 1) as usize;
        let mut out = vec![false; h];
        for (i, _) in rows.iter().enumerate().filter(|(_, m)| **m) {
            let y = i as isize - pad;
            out[c(y - 1 - wd)..=c(y + 2 + wd)].fill(true);
        }
        out
    }

    /// Both maxima at a photosite floor.
    #[inline]
    fn at(&self, fx: f64, fy: f64) -> (u16, u16) {
        let p = self.pad as f64;
        let x = fx.clamp(-p, (self.pw - self.pad - 1) as f64) + p;
        let y = fy.clamp(-p, (self.ph - self.pad - 1) as f64) + p;
        let i = y as usize * self.pw + x as usize;
        (self.wide[i], self.narrow[i])
    }
}

/// One fused frame's counts: patched sites, sites fully replaced, sites
/// with a pinned base sample in their footprint, those not fully replaced,
/// and companion samples near its own pin.
type Counts = [u64; 5];

/// A frame's fusion (plan X4): planned before its gather ([`plan`], or
/// [`plan_device`] for the device), its companion blended in after it.
///
/// The fold's level-0 planes are blended per site: where the base group's
/// brightest photosite about the site's pull reaches the ramp, weight
/// `w = ramp(max)`, the companion's sample through its own placement
/// times the ratio `k`, `plane = plane * (1 - w) + k v * w`. Every site is
/// weighed where it lies; nothing is listed, sorted or uploaded per site.
pub(crate) struct Fusion {
    r: Arc<CompanionRef>,
    /// The companion's member 1 and group, until the blend.
    comp: CompanionFrames,
    k: f32,
    /// The ratio the variance is computed at ([`LadderOutcome::scale`]):
    /// `k` without a ladder.
    k_var: f32,
    /// The black-subtracted companion level counted as near its own pin.
    companion_pin: f32,
    t: Similarity,
    t_c: Similarity,
    ca: Option<&'static OpticalProfile>,
    black: f32,
    full: f32,
    widen: usize,
    reach: usize,
    carry: bool,
    full_geom: PlaneGeometry,
    rect: [usize; 4],
    bands: Option<Vec<bool>>,
    /// [`Inputs::columns`].
    columns: Option<Vec<Vec<(usize, usize)>>>,
    /// The CPU's brightness map (`None` on the device).
    bright_tiles: Option<Bright>,
    record: Record,
    started: std::time::Instant,
    /// After the blend: planes 1 and 2's weights where blended, for the
    /// variance.
    weights: Option<[Vec<f32>; 2]>,
    /// [`PINNED_HUE_ENV`].
    pinned: PinnedHue,
    /// [`clipped_photosites`] of the companion (0 unless the setting is
    /// [`PinnedHue::Auto`]).
    clipped: usize,
    /// [`edge::EDGE_ENV`] is `long` or `colour` for this frame.
    edge_long: bool,
    /// It is `colour`: each colour's injected noise model (DN of noise power a DN
    /// of light, and at none), for [`edge::apart`].
    edge_apart: Option<[[f32; 2]; 3]>,
    /// Its samples of the long exposure (the CPU's blend; `None` when off).
    long_tiles: Option<edge::LongTiles>,
}

/// The ramp's start and span, the pin, and the companion's pin, as the
/// device takes them (the CPU's [`ramp`] and comparisons, operand for
/// operand).
fn ramp_levels(full: f32) -> ([f32; 2], f32, f32) {
    (
        [RAMP_LO, RAMP_HI - RAMP_LO],
        f32::from(CONTAINER_MAX_DN - 2),
        0.98 * full,
    )
}

/// A frame's fusion planned for the CPU: `None` when it has no companion or
/// the companion cannot be used (said once in the log, and the frame is its
/// base exposure alone).
pub(crate) fn plan(i: Inputs<'_>) -> Result<Option<Fusion>> {
    plan_for(i, Mode::Cpu)
}

/// The same for the device: the brightness is measured there.
pub(crate) fn plan_device(i: Inputs<'_>) -> Result<Option<Fusion>> {
    plan_for(i, Mode::Device)
}

/// Who plans a frame's fusion.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Mode {
    /// The CPU fold: the brightness maps here, the companion taken for its
    /// gather.
    Cpu,
    /// The device's fold: the companion read in place.
    Device,
    /// A decoder, ahead of the fold ([`warm`]): only what the fold would
    /// measure first, into the render's caches.
    Warm,
}

fn plan_for(i: Inputs<'_>, mode: Mode) -> Result<Option<Fusion>> {
    let Some(r) = companion_of(&i.frame.path) else {
        return Ok(None);
    };
    // A value the switch does not know fails the render, not the frame. The
    // lateral-colour preview blends as off, so the refinement it measures,
    // and the reference tiles it predicts, are the off render's.
    let setting = pinned_hue()?;
    let edge = edge::choice()?;
    let preview = crate::merge_cmd::ca_preview_active();
    // The fold has come this far in its pass: companions only earlier frames
    // used need not stay decoded ([`evict`]).
    if i.bands.is_none()
        && let Some(p) = pass().read().unwrap_or_else(|e| e.into_inner()).as_ref()
        && let Some(&pos) = p.position.get(&i.frame.path)
    {
        FOLD_AT.fetch_max(pos, std::sync::atomic::Ordering::Relaxed);
    }
    match prepare(&i, &r, mode) {
        Ok(f) => {
            // The same choice for every `mode`: it takes no fold input.
            let pinned = frame_choice(setting, preview, f.clipped);
            let mut f = Fusion { pinned, ..f };
            // A lone frame's colours come from its neighbours: it blends as off.
            f.edge_long = edge != edge::Edge::Off && !preview && i.group.is_some();
            // The other colours at a site are the carried ones: without them `long`.
            if f.edge_long && edge == edge::Edge::Colour && i.carry {
                let noise = strehl_core::profile::noise_model_for(
                    &i.frame.camera,
                    i.frame.iso,
                    strehl_core::noise::Levels {
                        black: i.frame.levels.black,
                        white: i.frame.levels.white,
                    },
                );
                f.edge_apart = Some([CfaPlane::R, CfaPlane::G1, CfaPlane::B].map(|c| {
                    let m = noise.plane(c);
                    let read = m.read_noise_e * m.gain_dn_per_e;
                    [m.gain_dn_per_e, read * read]
                }));
            }
            if let Some(bright) = f.bright_tiles.as_ref().filter(|_| f.edge_long) {
                let base = Assembled::new(i.frame, i.group);
                let lo = (f.black + RAMP_LO * f.full) as u16;
                f.long_tiles = Some(edge::LongTiles::new(&base, bright, lo));
            }
            if setting == PinnedHue::Auto {
                f.record.auto = Some((pinned == PinnedHue::Lift, f.clipped));
            }
            Ok(Some(f))
        }
        // A partial consumer without the fold's measurements: silently the
        // base exposure (the fold's account stands).
        Err(Refusal(why)) if why.is_empty() => Ok(None),
        Err(Refusal(why)) => {
            note_refused(&r, why);
            Ok(None)
        }
    }
}

struct Refusal(String);

impl<E: std::fmt::Display> From<E> for Refusal {
    fn from(e: E) -> Self {
        Refusal(format!("{e:#}"))
    }
}

/// What one fused frame reports.
#[derive(Clone, Debug, Default)]
struct Record {
    /// Base units per stored companion unit: the fold's multiplier. A
    /// ladder stores its companion divided by the ladder's `scale` (above
    /// black), so this is [`Record::ratio`] times that scale.
    k: f64,
    /// The fused data's ceiling over the base's full scale: `k`, or with a
    /// ladder the shortest rung's pin.
    ceiling: f64,
    /// Survey N13: the ladder fused into the companion.
    ladder: Option<LadderOutcome>,
    fit: Option<PairFit>,
    shift: [f64; 2],
    sites: usize,
    replaced: usize,
    pinned: usize,
    pinned_unreplaced: usize,
    companion_pinned: usize,
    /// Seconds per step: load, shift, bright map, ratio, windows, blend.
    steps: [f64; 6],
    /// The base group, or the companion group, was demoted and is used as
    /// its member 1 alone.
    base_member1: bool,
    companion_member1: Option<String>,
    /// The companion group was refused and rebuilt from measured positions;
    /// its placed members' mean robustness weight.
    companion_rebuilt: bool,
    companion_weight: Option<f32>,
    /// Planned for a consumer of a few bands (counts cover only those).
    partial: bool,
    /// The companion is the next plane's ([`handover_gated`]).
    borrowed: bool,
    /// [`PinnedHue::Auto`]: whether this frame took the lift path, and its
    /// companion's [`clipped_photosites`].
    auto: Option<(bool, usize)>,
}

impl Record {
    /// The hand-over median, and whether [`HANDOVER_LIMIT`] gated it.
    fn handover(&self) -> Option<(f64, bool)> {
        let f = self.fit.as_ref()?;
        let (m, _, n) = f.handover?;
        Some((m, handover_gated(f.cells, n, self.borrowed)))
    }

    /// The exposure ratio a reader means: base over the companion's own
    /// exposure (its longest rung), as the shutter codes and raw medians
    /// read. `k` without a ladder; with one, `k` over the ladder's storage
    /// scale (the butterfly of 2026-12-07 logged its stored 24.2-25.0 for a
    /// shutter ratio of 10).
    fn ratio(&self) -> f64 {
        self.k / self.ladder.as_ref().map_or(1.0, |o| o.scale)
    }

    fn count(&mut self, c: Counts) {
        self.sites = c[0] as usize;
        self.replaced = c[1] as usize;
        self.pinned = c[2] as usize;
        self.pinned_unreplaced = c[3] as usize;
        self.companion_pinned = c[4] as usize;
    }
}

/// A companion's member 1 and group.
type Frames = (strehl_raw::Frame, Option<MeasuredGroup>);

/// A companion's frames taken out of their [`Loaded`] for one frame's use
/// and put back when dropped (unless another copy went back first).
struct Held {
    home: Arc<Loaded>,
    item: Option<Frames>,
}

impl Held {
    fn take(home: Arc<Loaded>, r: &CompanionRef) -> std::result::Result<Self, Refusal> {
        let held = home
            .frames
            .write()
            .unwrap_or_else(|e| e.into_inner())
            .take();
        let item = match held {
            Some(item) => item,
            // In use by another frame now: a copy of its own.
            None => decode_companion(r)?
                .frames
                .write()
                .unwrap_or_else(|e| e.into_inner())
                .take()
                .ok_or_else(|| Refusal("the companion's frames could not be read".into()))?,
        };
        Ok(Self {
            home,
            item: Some(item),
        })
    }

    fn frames(&self) -> &Frames {
        self.item.as_ref().expect("held")
    }
}

impl Drop for Held {
    fn drop(&mut self) {
        if let Some(item) = self.item.take() {
            let mut home = self.home.frames.write().unwrap_or_else(|e| e.into_inner());
            if home.is_none() {
                *home = Some(item);
            }
        }
    }
}

/// A fusion's companion frames: taken for the CPU's gather, read in place
/// for the device, or a copy of its own when another fold had taken them.
enum CompanionFrames {
    Held(Box<Held>),
    Shared(Arc<Loaded>),
    Own(Box<Frames>),
}

impl CompanionFrames {
    /// `f` of member 1 and the group; `None` if a shared companion's frames
    /// are out (taken by a CPU gather).
    fn with<R>(
        &self,
        f: impl FnOnce(&strehl_raw::Frame, Option<&MeasuredGroup>) -> R,
    ) -> Option<R> {
        match self {
            CompanionFrames::Held(h) => {
                let (m, g) = h.frames();
                Some(f(m, g.as_ref()))
            }
            CompanionFrames::Shared(l) => {
                let guard = l.frames.read().unwrap_or_else(|e| e.into_inner());
                guard.as_ref().map(|(m, g)| f(m, g.as_ref()))
            }
            CompanionFrames::Own(b) => Some(f(&b.0, b.1.as_ref())),
        }
    }
}

fn pair_fits() -> &'static Mutex<HashMap<String, Measured<PairFit>>> {
    static FITS: std::sync::OnceLock<Mutex<HashMap<String, Measured<PairFit>>>> =
        std::sync::OnceLock::new();
    FITS.get_or_init(Default::default)
}

fn companion_scratch() -> &'static Mutex<Option<WarpScratch>> {
    static SCRATCH: std::sync::OnceLock<Mutex<Option<WarpScratch>>> = std::sync::OnceLock::new();
    SCRATCH.get_or_init(Default::default)
}

fn bits(t: Similarity) -> String {
    format!(
        "{:x}.{:x}.{:x}.{:x}",
        t.a.re.to_bits(),
        t.a.im.to_bits(),
        t.b.re.to_bits(),
        t.b.im.to_bits()
    )
}

fn channel_of(ci: usize) -> Channel {
    match ci {
        0 => Channel::Red,
        2 => Channel::Blue,
        _ => Channel::Green,
    }
}

/// The fold's sites in plane order: `(dx, dy, channel)`, the four CFA
/// sites then, with `carry`, the eight carried channels.
fn fold_sites(carry: bool) -> Vec<(usize, usize, usize)> {
    [(0, 0), (1, 0), (0, 1), (1, 1)]
        .into_iter()
        .map(|(dx, dy)| (dx, dy, crate::align_cmd::rggb_channel_index(dx, dy)))
        .chain(CARRIED_SITES.iter().copied().filter(|_| carry))
        .collect()
}

/// The columns in both sorted lists of disjoint half-open spans.
fn intersect_spans(a: &[(usize, usize)], b: &[(usize, usize)]) -> Vec<(usize, usize)> {
    let mut out: Vec<(usize, usize)> = Vec::new();
    let (mut i, mut j) = (0, 0);
    while i < a.len() && j < b.len() {
        let (lo, hi) = (a[i].0.max(b[j].0), a[i].1.min(b[j].1));
        if lo < hi {
            match out.last_mut() {
                Some(last) if last.1 == lo => last.1 = hi,
                _ => out.push((lo, hi)),
            }
        }
        if a[i].1 < b[j].1 {
            i += 1;
        } else {
            j += 1;
        }
    }
    out
}

/// The bands and columns of the analysis grid whose sites may need the
/// companion: a block of 32 columns of a band whose pulls (between its
/// corners', the maps being affine) reach no bright tile of the base group
/// (`bright`, at or above `lo`) is skipped; an upper bound, never too few.
/// Only `bands` (all without), and of a consumer of a few columns only
/// those `columns`.
#[allow(clippy::too_many_arguments)]
fn bright_spans(
    geom: PlaneGeometry,
    [rx, ry, lw, lh]: [usize; 4],
    sites: &[(usize, usize, usize)],
    pulls: &[Similarity],
    only: Option<&[bool]>,
    columns: Option<&[Vec<(usize, usize)>]>,
    bright: &Bright,
    widen: usize,
    lo: u16,
) -> Vec<Vec<(usize, usize)>> {
    let (gw, gh) = (geom.width, geom.height);
    let centre = (gw as f64 * 0.5, gh as f64 * 0.5);
    let widen = widen as isize;
    let band_rows = crate::align_cmd::BAND_ROWS;
    let wanted = |py: usize| only.is_none_or(|b| b.get(py / band_rows).copied().unwrap_or(false));
    // Bands and columns a site may need: a block of 32 columns of a band
    // whose pulls (between its corners', the maps being affine) reach no
    // bright tile is skipped. An upper bound: never too few.
    let bands_n = gh.div_ceil(band_rows);
    const BLOCK: usize = 32;
    (0..bands_n)
        .into_par_iter()
        .map(|b| {
            let (y0, y1) = ((b * band_rows).max(ry), ((b + 1) * band_rows).min(ry + lh));
            let mut out: Vec<(usize, usize)> = Vec::new();
            if y0 >= y1 || !(y0..y1).any(wanted) {
                return out;
            }
            for b0 in (0..lw).step_by(BLOCK) {
                let b1 = (b0 + BLOCK).min(lw);
                let bright_here = sites.iter().zip(pulls).any(|(&(dx, dy, _), t)| {
                    let (ox, oy) = (dx as f64 * 0.5, dy as f64 * 0.5);
                    let corners =
                        [(b0, y0), (b1 - 1, y0), (b0, y1 - 1), (b1 - 1, y1 - 1)].map(|(lx, py)| {
                            let (sx, sy) = t.apply_at(
                                (rx + lx) as f64 + ox,
                                py as f64 + oy,
                                centre.0,
                                centre.1,
                            );
                            (2.0 * sx, 2.0 * sy)
                        });
                    let xs = corners.map(|c| c.0);
                    let ys = corners.map(|c| c.1);
                    let (xa, xb) = (
                        xs.iter().copied().fold(f64::INFINITY, f64::min),
                        xs.iter().copied().fold(f64::NEG_INFINITY, f64::max),
                    );
                    let (ya, yb) = (
                        ys.iter().copied().fold(f64::INFINITY, f64::min),
                        ys.iter().copied().fold(f64::NEG_INFINITY, f64::max),
                    );
                    !(xa.is_finite() && xb.is_finite() && ya.is_finite() && yb.is_finite())
                        || bright.max(
                            xa.floor() as isize - 2 - widen,
                            ya.floor() as isize - 2 - widen,
                            xb.floor() as isize + 3 + widen,
                            yb.floor() as isize + 3 + widen,
                            false,
                        ) >= lo
                });
                if bright_here {
                    let (c0, c1) = (rx + b0, rx + b1);
                    match out.last_mut() {
                        Some(last) if last.1 == c0 => last.1 = c1,
                        _ => out.push((c0, c1)),
                    }
                }
            }
            // A consumer of a few columns of the band (the restoration's
            // reference crops) reads only those: the companion is
            // gathered and blended there alone. Each site's gathered value
            // does not depend on the columns gathered beside it.
            if let Some(cols) = columns {
                out = intersect_spans(&out, cols.get(b).map_or(&[][..], Vec::as_slice));
            }
            out
        })
        .collect()
}

/// For a CPU consumer of a few gather bands ([`Inputs::bands`]): the padded
/// rows of [`Dilated`] its sites' pulls can land on, and the tile rows of
/// [`Bright`] those rows' windows and the blend's span test read (by tile
/// row). `None` for a whole frame, or when a pull is not finite: everything.
///
/// Each band's pulls are affine in the output site, so over the band they
/// lie between their values at its corners; two rows of slack each way
/// absorb rounding between the corners and the interior. A row outside these
/// is never read, so the maps built over these alone hold every value read.
fn partial_rows(
    i: &Inputs<'_>,
    ca: Option<&OpticalProfile>,
    widen: usize,
    h: usize,
) -> Option<(Vec<bool>, Vec<bool>)> {
    let bands = i.bands?;
    let band_rows = crate::align_cmd::BAND_ROWS;
    let (gw, gh) = (i.full.width, i.full.height);
    let centre = (gw as f64 * 0.5, gh as f64 * 0.5);
    let [rx, ry, lw, lh] = i.rect;
    if lw == 0 || lh == 0 || h == 0 {
        return None;
    }
    let pad = dilated_pad(widen) as isize;
    let hi_row = h as isize + pad - 1;
    let wd = widen as isize;
    let sites = fold_sites(i.carry);
    let pulls: Vec<Similarity> = sites
        .iter()
        .map(|&(_, _, ci)| OpticalProfile::compose(ca, channel_of(ci), i.t))
        .collect();
    let mut dilated = vec![false; h + 2 * pad as usize];
    let mut direct = vec![false; h];
    let c = |v: isize| v.clamp(0, h as isize - 1) as usize;
    for b in 0..gh.div_ceil(band_rows) {
        if !bands.get(b).copied().unwrap_or(false) {
            continue;
        }
        let (y0, y1) = ((b * band_rows).max(ry), ((b + 1) * band_rows).min(ry + lh));
        if y0 >= y1 {
            continue;
        }
        let (mut lo, mut hi) = (f64::INFINITY, f64::NEG_INFINITY);
        for (&(dx, dy, _), t) in sites.iter().zip(&pulls) {
            let (ox, oy) = (dx as f64 * 0.5, dy as f64 * 0.5);
            for (px, py) in [
                (rx, y0),
                (rx + lw - 1, y0),
                (rx, y1 - 1),
                (rx + lw - 1, y1 - 1),
            ] {
                let (_, sy) = t.apply_at(px as f64 + ox, py as f64 + oy, centre.0, centre.1);
                let fy = 2.0 * sy;
                if !fy.is_finite() {
                    return None;
                }
                lo = lo.min(fy);
                hi = hi.max(fy);
            }
        }
        let (a, z) = (lo.floor() as isize - 2, hi.floor() as isize + 2);
        let (da, dz) = (a.clamp(-pad, hi_row), z.clamp(-pad, hi_row));
        dilated[(da + pad) as usize..=(dz + pad) as usize].fill(true);
        // The blend's span test: tile maxima over
        // `[floor(y) - 2 - widen, floor(y) + 3 + widen]` about the pulls.
        direct[c(a - 2 - wd)..=c(z + 3 + wd)].fill(true);
    }
    let mut rows = Dilated::bright_rows(&dilated, h, widen);
    for (r, d) in rows.iter_mut().zip(&direct) {
        *r |= *d;
    }
    let tiles: Vec<bool> = rows.chunks(TILE).map(|t| t.iter().any(|&r| r)).collect();
    Some((dilated, tiles))
}

fn prepare(
    i: &Inputs<'_>,
    r: &Arc<CompanionRef>,
    mode: Mode,
) -> std::result::Result<Fusion, Refusal> {
    let cpu = mode == Mode::Cpu;
    let started = std::time::Instant::now();
    let frame = i.frame;
    let mut clock = std::time::Instant::now();
    let mut steps = [0.0f64; 6];
    let mut lap = |k: usize| {
        steps[k] = clock.elapsed().as_secs_f64();
        clock = std::time::Instant::now();
    };
    // A CPU consumer of a few bands (the restoration's reference crops)
    // whose sites reach no bright tile of the base group blends nothing:
    // it is the base exposure there, without loading the companion (a
    // rebuilt or laddered companion is assembled again at each load).
    // Exactly what the blend would leave ([`bright_spans`] is its test).
    let early_bright = if cpu && i.bands.is_some() {
        let ident = strehl_raw::identity_cached(&frame.path);
        let ca: Option<&'static OpticalProfile> =
            strehl_core::optics::profile_for_capture_env(ident.model.as_deref(), ident.lens_type3)?;
        let reach: usize = if i.group.is_some() { 0 } else { 2 };
        let widen = GUARD as usize + reach;
        let rows = partial_rows(i, ca, widen, frame.active.height);
        let bright = Bright::new_rows(frame, i.group, rows.as_ref().map(|r| &r.1[..]));
        let sites = fold_sites(i.carry);
        let pulls: Vec<Similarity> = sites
            .iter()
            .map(|&(_, _, ci)| OpticalProfile::compose(ca, channel_of(ci), i.t))
            .collect();
        let black = frame.levels.black;
        let lo = (black + RAMP_LO * (f32::from(CONTAINER_MAX_DN) - black)) as u16;
        let spans = bright_spans(
            i.full, i.rect, &sites, &pulls, i.bands, i.columns, &bright, widen, lo,
        );
        if spans.iter().all(Vec::is_empty) {
            return Err(Refusal(String::new()));
        }
        Some(bright)
    } else {
        None
    };
    let l = tr(Step::HlLoad, || load(r))?;
    // The fold takes planes in order, so the next plane's companion is
    // usually next. During a fold pass its loader decodes them ahead
    // ([`begin_pass`]); a partial consumer (the restoration's reference
    // frames) takes its frames grouped by companion, on several slots at
    // once, and a companion loaded ahead for it would only race the slot
    // that needs it.
    let in_pass = pass().read().unwrap_or_else(|e| e.into_inner()).is_some();
    if mode != Mode::Warm && i.bands.is_none() && !in_pass {
        load_next(r);
    }
    lap(0);
    let black = frame.levels.black;
    let full = f32::from(CONTAINER_MAX_DN) - black;
    let (gw, gh) = (i.full.width, i.full.height);
    let centre = (gw as f64 * 0.5, gh as f64 * 0.5);
    // The companion's placement: its own plane's, plus its measured shift.
    let t_anchor = if r.companion_plane == r.plane {
        i.t
    } else {
        let q = r.anchor_index.ok_or_else(|| {
            Refusal(format!(
                "plane {}'s base group is not in this stack",
                r.companion_plane
            ))
        })?;
        (i.placement)(q).ok_or_else(|| {
            Refusal(format!(
                "plane {}'s base group has no placement",
                r.companion_plane
            ))
        })?
    };
    let ident = strehl_raw::identity_cached(&frame.path);
    let ca: Option<&'static OpticalProfile> =
        strehl_core::optics::profile_for_capture_env(ident.model.as_deref(), ident.lens_type3)?;
    // The companion's frames: taken for the CPU's gather (another frame
    // using them meanwhile gets its own copy), else read in place.
    let comp = match mode {
        Mode::Cpu => CompanionFrames::Held(Box::new(Held::take(Arc::clone(&l), r)?)),
        _ if l.frames.read().unwrap_or_else(|e| e.into_inner()).is_some() => {
            CompanionFrames::Shared(Arc::clone(&l))
        }
        // Taken by a CPU gather: a decoder leaves the frame to the fold.
        Mode::Warm => return Err(Refusal(String::new())),
        _ => CompanionFrames::Own(Box::new(
            decode_companion(r)?
                .frames
                .write()
                .unwrap_or_else(|e| e.into_inner())
                .take()
                .ok_or_else(|| Refusal("the companion's frames could not be read".into()))?,
        )),
    };
    let guard = matches!(comp, CompanionFrames::Shared(_))
        .then(|| l.frames.read().unwrap_or_else(|e| e.into_inner()));
    let (cm1, cgroup): (&strehl_raw::Frame, Option<&MeasuredGroup>) = match (&comp, guard.as_ref())
    {
        (CompanionFrames::Held(h), _) => {
            let (m, g) = h.frames();
            (m, g.as_ref())
        }
        (CompanionFrames::Own(b), _) => (&b.0, b.1.as_ref()),
        (CompanionFrames::Shared(_), Some(g)) => match g.as_ref() {
            Some((m, g)) => (m, g.as_ref()),
            None if mode == Mode::Warm => return Err(Refusal(String::new())),
            None => return Err(Refusal("the companion's frames could not be read".into())),
        },
        (CompanionFrames::Shared(_), None) => unreachable!("read above"),
    };
    if cm1.levels != frame.levels
        || cm1.active != frame.active
        || cm1.stride != frame.stride
        || cm1.buffer_height != frame.buffer_height
    {
        return Err(Refusal(
            "its highlight group's geometry or levels differ from the base group's".into(),
        ));
    }
    let base = Assembled::new(frame, i.group);
    let start_data = tr(Step::HlDataRatio, || {
        let comp = Assembled::new(cm1, cgroup);
        data_ratio(&base, &comp, full)
    });
    // A ladder's stored companion is scaled down by `scale` (above black):
    // its ratio to the base is that much larger.
    let scale = l.ladder.as_ref().map_or(1.0, |o| o.scale);
    let (start, commanded) = match (r.nominal, start_data) {
        (Some(n), _) if scale != 1.0 => (n * scale * r.plant, true),
        (Some(n), _) => (n * r.plant, true),
        (None, Some(d)) => (d * r.plant, false),
        (None, None) => {
            return Err(Refusal(
                "no commanded exposure and too few well-exposed sites to start a ratio".into(),
            ));
        }
    };
    // The shift, once per companion (against its own plane's base member 1).
    // A consumer of a few bands decodes only their rows (the restoration's
    // reference crops): the shift and the ratio need the whole frame, so it
    // uses what the fold measured, and without that leaves the frame alone.
    let partial = i.bands.is_some();
    let known = shifts()
        .lock()
        .unwrap_or_else(|e| e.into_inner())
        .get(&r.key)
        .cloned();
    let shift = match known {
        Some(s) => s,
        None if partial => return Err(Refusal(String::new())),
        // A decoder measures only what the fold would measure first: another
        // frame's decoder measures this shift, and this one waits for it.
        None if mode == Mode::Warm && !first_of_companion(i.frame, r) => {
            match tr(Step::HlShiftWait, || await_shift(&r.key)) {
                Some(s) => s,
                None => return Err(Refusal(String::new())),
            }
        }
        None => {
            // Scaled by the data's own ratio where it has one: a scale error
            // reads as residual noise and hides the structure.
            let scale = start_data.unwrap_or(start);
            // The same frame measuring the same companion at the same scale
            // in an earlier pass of the run measured exactly this.
            let memo_key = of_base_samples(format!(
                "{}|{}|{:x}",
                r.key,
                frame.path.display(),
                scale.to_bits()
            ));
            let memo = shift_memo()
                .lock()
                .unwrap_or_else(|e| e.into_inner())
                .get(&memo_key)
                .cloned();
            let measured = match memo {
                Some(m) => m,
                None => {
                    // The plan journal's record of this measurement: the
                    // fused companion, the frame measured against (this
                    // plane's group, or the anchor's member 1 as read) and
                    // the scale.
                    let own = r.companion_plane == r.plane;
                    let plan_key = r.plan.as_deref().and_then(|j| {
                        let against: Vec<&Path> = if own {
                            r.base_paths.iter().map(PathBuf::as_path).collect()
                        } else {
                            vec![r.anchor_m1.as_path()]
                        };
                        let key = plan_journal::key(
                            "shift",
                            &[
                                r.plan_ids()?,
                                of_kept_base_samples(format!(
                                    "{} {}",
                                    if own { "own" } else { "anchor" },
                                    plan_journal::file_ids(&against)?.join(",")
                                ))?,
                                plan_journal::fbits(scale),
                            ],
                        );
                        Some((j, key))
                    });
                    let kept = plan_key
                        .as_ref()
                        .and_then(|(j, k)| shift_from_json(&j.get(k)?));
                    let m = match kept {
                        Some((m, note)) => {
                            if let Some(n) = note {
                                n.apply();
                            }
                            m
                        }
                        None => tr(Step::HlShift, || {
                            let (m, note) = if own {
                                measure_shift_noted(frame, cm1, scale)
                            } else {
                                match strehl_raw::decode_serial(&r.anchor_m1, None) {
                                    Ok(a) => measure_shift_noted(&a, cm1, scale),
                                    // Not kept: a failed read is not a
                                    // measurement.
                                    Err(e) => {
                                        return Err(format!(
                                            "its plane's base member 1 could not be read: {e:#}"
                                        ));
                                    }
                                }
                            };
                            if let Some(n) = &note {
                                n.apply();
                            }
                            if let Some((j, k)) = plan_key {
                                j.put(k, shift_json(&m, &note));
                            }
                            m
                        }),
                    };
                    shift_memo()
                        .lock()
                        .unwrap_or_else(|e| e.into_inner())
                        .insert(memo_key, m.clone());
                    m
                }
            };
            shifts()
                .lock()
                .unwrap_or_else(|e| e.into_inner())
                .insert(r.key.clone(), measured.clone());
            shift_published().notify_all();
            measured
        }
    }
    .map_err(Refusal)?;
    let moved = shift[0].hypot(shift[1]);
    if !(moved <= MAX_SHIFT_PX) {
        return Err(Refusal(format!(
            "its highlight group moved {moved:.2} photosites against its base group (limit \
             {MAX_SHIFT_PX}): motion between the groups"
        )));
    }
    let t_c = Similarity {
        a: t_anchor.a,
        b: t_anchor.b + Cx::new(0.5 * shift[0], 0.5 * shift[1]),
    };
    lap(1);
    // The ratio, once per pair and placement.
    let fit_key = of_base_samples(format!(
        "{}|{}|{}|{}|{}",
        frame.path.display(),
        r.key,
        bits(i.t),
        bits(t_c),
        start.to_bits()
    ));
    let mut known = pair_fits()
        .lock()
        .unwrap_or_else(|e| e.into_inner())
        .get(&fit_key)
        .cloned();
    // The plan journal's record of this fit: the base group's files, the
    // fused companion, both placements, the start and the lateral-colour
    // profile.
    let fit_plan = r.plan.as_deref().and_then(|j| {
        let base: Vec<&Path> = r.base_paths.iter().map(PathBuf::as_path).collect();
        let key = plan_journal::key(
            "fit",
            &[
                of_kept_base_samples(format!("base {}", plan_journal::file_ids(&base)?.join(",")))?,
                r.plan_ids()?,
                format!(
                    "t {} t_c {} start {} commanded {commanded} borrowed {}",
                    bits(i.t),
                    bits(t_c),
                    plan_journal::fbits(start),
                    r.companion_plane != r.plane
                ),
                format!("group {} ca {ca:?}", i.group.is_some()),
            ],
        );
        Some((j, key))
    });
    if known.is_none()
        && let Some(f) = fit_plan
            .as_ref()
            .and_then(|(j, k)| fit_from_json(&j.get(k)?))
    {
        pair_fits()
            .lock()
            .unwrap_or_else(|e| e.into_inner())
            .insert(fit_key.clone(), f.clone());
        known = Some(f);
    }
    // A partial consumer uses the fold's ratio, and without it leaves the
    // frame alone.
    if partial && known.is_none() {
        return Err(Refusal(String::new()));
    }
    // A lone (demoted) frame is demosaiced before the pull: its 5 x 5
    // stencil reaches two photosites beyond the pull's taps.
    let reach: usize = if i.group.is_some() { 0 } else { 2 };
    let widen = GUARD as usize + reach;
    // A CPU consumer of a few bands reads the brightness maps only about
    // their pulls: the maps are built over those rows alone.
    // (Measured above for a CPU consumer of a few bands.)
    let bright = match early_bright {
        Some(bright) => Some(bright),
        None => {
            let rows = if cpu {
                partial_rows(i, ca, widen, frame.active.height)
            } else {
                None
            };
            // The CPU weighs sites from the group's brightness; the device
            // measures it there, so here it is needed only for a ratio not
            // yet fitted.
            (cpu || known.is_none()).then(|| {
                tr(Step::HlBright, || {
                    Bright::new_rows(frame, i.group, rows.as_ref().map(|r| &r.1[..]))
                })
            })
        }
    };
    lap(2);
    let fit = match known {
        Some(f) => f,
        None => {
            let maps: Option<Vec<PointMap>> = [Channel::Red, Channel::Green, Channel::Blue]
                .into_iter()
                .map(|ch| {
                    PointMap::new(
                        OpticalProfile::compose(ca, ch, i.t),
                        OpticalProfile::compose(ca, ch, t_c),
                        centre,
                    )
                })
                .collect();
            let maps: [PointMap; 3] = maps
                .and_then(|m| m.try_into().ok())
                .ok_or_else(|| Refusal("a singular placement".into()))?;
            let noise = strehl_core::profile::noise_model_for(
                &frame.camera,
                frame.iso,
                strehl_core::noise::Levels {
                    black,
                    white: frame.levels.white,
                },
            );
            // P6 (`STREHL_FILLED_SITES=noise`): the ratio fit reads blue per cell.
            let noise = crate::filled_sites::attach_quiet(noise, &frame.camera, frame.active)
                .map_err(|e| Refusal(format!("{e:#}")))?;
            let comp = Assembled::new(cm1, cgroup);
            let f = tr(Step::HlFit, || {
                fit_pair(
                    &base,
                    &comp,
                    bright.as_ref().expect("measured for the fit"),
                    &maps,
                    &noise,
                    start,
                    commanded,
                    r.companion_plane != r.plane,
                    black,
                    full,
                )
            });
            if let Some((j, k)) = fit_plan {
                j.put(k, fit_json(&f));
            }
            pair_fits()
                .lock()
                .unwrap_or_else(|e| e.into_inner())
                .insert(fit_key, f.clone());
            f
        }
    }
    .map_err(|why| Refusal(format!("its exposure ratio was refused: {why}")))?;
    lap(3);
    // The CPU's window maxima are built at the blend, over the rows its
    // bright spans pull from ([`Fusion::apply_planes`]).
    lap(4);
    // A ladder: the fused data reaches the shortest rung's pin, `top` times
    // the stored companion's full scale.
    let top = l.ladder.as_ref().map_or(1.0, |o| o.top);
    let record = Record {
        k: fit.k,
        ceiling: if top == 1.0 { fit.k } else { fit.k * top },
        fit: Some(fit.clone()),
        shift,
        steps,
        base_member1: i.group.is_none(),
        companion_member1: l.gate.clone(),
        companion_rebuilt: l.rebuilt,
        companion_weight: l.rebuilt_weight,
        ladder: l.ladder.clone(),
        partial,
        borrowed: r.companion_plane != r.plane,
        ..Default::default()
    };
    drop(guard);
    let (_, _, companion_pin) = ramp_levels(full);
    Ok(Fusion {
        r: Arc::clone(r),
        comp,
        k: fit.k as f32,
        // The variance at the longest rung's own scale (exact for its
        // samples; a shorter rung's sample is taken as the longest's would
        // be at that level, which underestimates its shot noise by the
        // rungs' ratio).
        k_var: if scale == 1.0 {
            fit.k as f32
        } else {
            (fit.k / scale) as f32
        },
        companion_pin: if top == 1.0 {
            companion_pin
        } else {
            companion_pin * top as f32
        },
        t: i.t,
        t_c,
        ca,
        black,
        full,
        widen,
        reach,
        carry: i.carry,
        full_geom: i.full,
        rect: i.rect,
        bands: i.bands.map(<[bool]>::to_vec),
        columns: i.bands.and(i.columns).map(<[Vec<(usize, usize)>]>::to_vec),
        bright_tiles: if cpu { bright } else { None },
        record,
        started,
        weights: None,
        pinned: PinnedHue::Off,
        clipped: l.clipped,
        edge_long: false,
        edge_apart: None,
        long_tiles: None,
    })
}

impl Fusion {
    /// Base units per companion unit.
    pub(crate) fn ratio(&self) -> f32 {
        self.k
    }

    /// The ratio the variance is computed at: [`Self::ratio`] unless a
    /// ladder stored the companion scaled.
    pub(crate) fn variance_ratio(&self) -> f32 {
        self.k_var
    }

    /// The companion's placement (its own plane's, plus its shift).
    pub(crate) fn companion_placement(&self) -> Similarity {
        self.t_c
    }

    /// `f` of the companion's member 1 and group (`None` when demoted);
    /// `None` if its frames are out.
    pub(crate) fn with_companion<R>(
        &self,
        f: impl FnOnce(&strehl_raw::Frame, Option<&MeasuredGroup>) -> R,
    ) -> Option<R> {
        self.comp.with(f)
    }

    /// The companion's identity, for the device's companion slots.
    pub(crate) fn companion_key(&self) -> u64 {
        use std::hash::{Hash, Hasher};
        let mut h = std::collections::hash_map::DefaultHasher::new();
        self.r.key.hash(&mut h);
        self.r.paths.hash(&mut h);
        // A ladder's fused companion is another upload than its first rung.
        if !self.r.rungs.is_empty() {
            for rung in &self.r.rungs {
                rung.paths.hash(&mut h);
            }
        }
        self.record.companion_member1.is_none().hash(&mut h);
        // A rebuilt companion's virtual group is another upload than its
        // member 1 or its recorded members (only when rebuilt: the key of
        // every other companion is as before).
        if self.record.companion_rebuilt {
            true.hash(&mut h);
        }
        h.finish()
    }

    /// The ramp's full scale and black, the brightness windows (widen,
    /// reach), and the ramp's start and span, the pin and the companion's
    /// pin, as the device takes them.
    pub(crate) fn levels(&self) -> (f32, f32, usize, usize, [f32; 2], f32, f32) {
        let (ramp, pin, _) = ramp_levels(self.full);
        let companion_pin = self.companion_pin;
        (
            self.black,
            self.full,
            self.widen,
            self.reach,
            ramp,
            pin,
            companion_pin,
        )
    }

    /// [`PINNED_HUE_ENV`] is `lift` for this frame: the device blends each
    /// photosite's colours as [`Self::apply_planes`] does.
    pub(crate) fn pinned_lift(&self) -> bool {
        self.pinned == PinnedHue::Lift
    }

    /// [`edge::EDGE_ENV`] is `long` or `colour` for this frame.
    pub(crate) fn edge_long(&self) -> bool {
        self.edge_long
    }

    /// Under `colour`, each colour's noise model for the device's [`edge::apart`].
    pub(crate) fn edge_apart(&self) -> Option<[[f32; 2]; 3]> {
        self.edge_apart
    }

    /// The frame was staged on the device with counts under `tag`: its
    /// account waits for them ([`device_counts`]). The companion's frames
    /// go back for the next frame that uses it.
    pub(crate) fn staged_on_device(self, tag: u32) {
        let seconds = self.started.elapsed().as_secs_f64();
        let Fusion { r, record, .. } = self;
        pending()
            .lock()
            .unwrap_or_else(|e| e.into_inner())
            .insert(tag, (r, record, seconds));
    }

    /// The site pulls of the base frame, as its gather composes them.
    fn base_pulls(&self) -> Vec<Similarity> {
        fold_sites(self.carry)
            .iter()
            .map(|&(_, _, ci)| OpticalProfile::compose(self.ca, channel_of(ci), self.t))
            .collect()
    }

    /// Blend the companion into the gathered planes (black-subtracted,
    /// analysis grid), on the CPU: its gather over only the bands and
    /// columns a site may need, then each site weighed where it lies.
    /// Refused (the frame left as its base exposure) only before any plane
    /// is touched.
    pub(crate) fn apply_planes(&mut self, planes: &mut [Vec<f32>]) -> Result<()> {
        let blend_started = std::time::Instant::now();
        let Some(bright) = self.bright_tiles.as_ref() else {
            anyhow::bail!("a device-planned fusion applied on the CPU");
        };
        let geom = self.full_geom;
        let (gw, gh) = (geom.width, geom.height);
        let centre = (gw as f64 * 0.5, gh as f64 * 0.5);
        let [rx, ry, lw, lh] = self.rect;
        let sites = fold_sites(self.carry);
        let pulls = self.base_pulls();
        let companion_pin = self.companion_pin;
        let (black, full, k) = (self.black, self.full, self.k);
        let lo = (black + RAMP_LO * full) as u16;
        let band_rows = crate::align_cmd::BAND_ROWS;
        let only = self.bands.as_deref();
        let wanted =
            |py: usize| only.is_none_or(|b| b.get(py / band_rows).copied().unwrap_or(false));
        // Bands and columns a site may need ([`bright_spans`]).
        let spans = bright_spans(
            geom,
            self.rect,
            &sites,
            &pulls,
            only,
            self.columns.as_deref(),
            bright,
            self.widen,
            lo,
        );
        let gather_bands: Vec<bool> = spans.iter().map(|s| !s.is_empty()).collect();
        // The window maxima over only the rows the spans' sites pull from:
        // each span's pulls lie between their values at its corners (the
        // maps are affine), with two rows of slack each way for rounding.
        // A site outside the spans has weight 0 and reads none.
        let pad = dilated_pad(self.widen) as isize;
        let h = bright.h as isize;
        let mut rows = vec![false; bright.h + 2 * pad as usize];
        let mut every = false;
        for (b, band) in spans.iter().enumerate() {
            let (y0, y1) = ((b * band_rows).max(ry), ((b + 1) * band_rows).min(ry + lh));
            for &(c0, c1) in band {
                let (mut lo, mut hi) = (f64::INFINITY, f64::NEG_INFINITY);
                for (&(dx, dy, _), t) in sites.iter().zip(&pulls) {
                    let (ox, oy) = (dx as f64 * 0.5, dy as f64 * 0.5);
                    for (px, py) in [(c0, y0), (c1 - 1, y0), (c0, y1 - 1), (c1 - 1, y1 - 1)] {
                        let (_, sy) =
                            t.apply_at(px as f64 + ox, py as f64 + oy, centre.0, centre.1);
                        lo = lo.min(2.0 * sy);
                        hi = hi.max(2.0 * sy);
                    }
                }
                if !(lo.is_finite() && hi.is_finite()) {
                    every = true;
                    continue;
                }
                let a = (lo.floor() as isize - 2).clamp(-pad, h + pad - 1);
                let z = (hi.floor() as isize + 2).clamp(-pad, h + pad - 1);
                rows[(a + pad) as usize..=(z + pad) as usize].fill(true);
            }
        }
        let dilated = Dilated::new_rows(
            bright,
            self.widen,
            self.reach,
            (!every).then_some(&rows[..]),
        );
        let dilated = &dilated;
        let long_tiles = self.long_tiles.as_ref();
        let n = lw * lh;
        let mut weights = [vec![0f32; n], vec![0f32; n]];
        let mut counts: Counts = [0; 5];
        if gather_bands.iter().any(|&b| b) {
            let row_gathered = |py: usize| gather_bands[py / band_rows] && wanted(py);
            // Blend one site's plane from the companion's samples `value`
            // (by full quad index; `None` where it has none). With
            // `lift` ([`PinnedHue::Lift`]), the plane's inverse gain and
            // its photosite's largest raw and white-balanced companion
            // samples ([`pinned_lift`]); the counts stay `value`'s.
            let blend = |s: usize,
                         plane: &mut [f32],
                         weight: Option<&mut [f32]>,
                         value: &(dyn Fn(usize) -> Option<f32> + Sync),
                         lift: Option<LiftBlend<'_>>,
                         apart: Option<&[f32]>|
             -> Counts {
                let (dx, dy, ci) = sites[s];
                let (ox, oy) = (dx as f64 * 0.5, dy as f64 * 0.5);
                let t = pulls[s];
                let rows = plane.par_chunks_mut(lw).enumerate();
                let per_row = |(ly, row): (usize, &mut [f32]), mut wrow: Option<&mut [f32]>| {
                    let mut c: Counts = [0; 5];
                    let py = ry + ly;
                    if !row_gathered(py) {
                        return c;
                    }
                    // Only the band's spans: outside them no site's window
                    // reaches the ramp (its weight is 0 and it is skipped).
                    let columns = spans[py / band_rows]
                        .iter()
                        .flat_map(|&(c0, c1)| c0.max(rx)..c1.min(rx + lw));
                    for px in columns {
                        let lx = px - rx;
                        let x = &mut row[lx];
                        let (sx, sy) =
                            t.apply_at(px as f64 + ox, py as f64 + oy, centre.0, centre.1);
                        let (fx, fy) = (2.0 * sx, 2.0 * sy);
                        if !(fx.is_finite() && fy.is_finite()) {
                            continue;
                        }
                        let (m, near) = dilated.at(fx.floor(), fy.floor());
                        let w = ramp(m, black, full);
                        if w <= 0.0 {
                            continue;
                        }
                        let mut pinned = near >= CONTAINER_MAX_DN - 2;
                        let fi = py * gw + px;
                        let v = value(fi);
                        // `STREHL_HIGHLIGHT_EDGE=long`.
                        if let Some(four) =
                            long_tiles.and_then(|l| l.four(bright, ci, fx.floor(), fy.floor()))
                        {
                            let b = v.map(|v| match lift {
                                None => k * v,
                                Some((inv, m)) => k * pinned_lift(v, inv, m(fi), companion_pin),
                            });
                            let (value, w) = edge::held(
                                *x,
                                b,
                                four,
                                apart.map(|a| a[ly * lw + lx]),
                                m >= CONTAINER_MAX_DN - 2,
                                black,
                                full,
                            );
                            *x = value;
                            let raw = if apart.is_some() { four.own } else { four.raw };
                            pinned = raw >= CONTAINER_MAX_DN - 2;
                            if w > 0.0 {
                                c[0] += 1;
                                c[1] += u64::from(w >= 1.0);
                                c[4] += u64::from(v.is_some_and(|v| v >= companion_pin));
                                if let Some(wr) = wrow.as_deref_mut() {
                                    wr[lx] = w;
                                }
                            }
                            if pinned {
                                c[2] += 1;
                                c[3] += u64::from(w < 1.0);
                            }
                            continue;
                        }
                        if let Some(v) = v {
                            let keep = 1.0 - w;
                            let b = match lift {
                                None => v,
                                Some((inv, m)) => pinned_lift(v, inv, m(fi), companion_pin),
                            };
                            *x = *x * keep + (k * b) * w;
                            c[0] += 1;
                            if w >= 1.0 {
                                c[1] += 1;
                            }
                            if v >= companion_pin {
                                c[4] += 1;
                            }
                            if let Some(wr) = wrow.as_deref_mut() {
                                wr[lx] = w;
                            }
                        }
                        if pinned {
                            c[2] += 1;
                            if v.is_none() || w < 1.0 {
                                c[3] += 1;
                            }
                        }
                    }
                    c
                };
                let add = |a: Counts, b: Counts| std::array::from_fn(|i| a[i] + b[i]);
                match weight {
                    Some(wp) => rows
                        .zip(wp.par_chunks_mut(lw))
                        .map(|(r, wr)| per_row(r, Some(wr)))
                        .reduce(|| [0; 5], add),
                    None => rows.map(|r| per_row(r, None)).reduce(|| [0; 5], add),
                }
            };
            let mut scratch = companion_scratch()
                .lock()
                .unwrap_or_else(|e| e.into_inner())
                .take()
                .unwrap_or_default();
            let CompanionFrames::Held(held) = &mut self.comp else {
                anyhow::bail!("a CPU fusion without its companion's frames");
            };
            let (mut m1, group) = held.item.take().expect("held");
            let lifted = self.pinned == PinnedHue::Lift;
            let edge_apart = self.edge_apart;
            let together = lifted || edge_apart.is_some();
            let cgain = crate::align_cmd::wb_gains(&m1.wb_coeffs);
            // With `lift` or [`edge::Edge::Colour`], the native sites' samples and coverage are kept
            // until every colour of a photosite is in hand, then blended
            // with the carried ones below.
            let mut native: Vec<(Vec<f32>, Vec<bool>)> = Vec::new();
            let [w1, w2] = &mut weights;
            let mut w1 = Some(&mut w1[..]);
            let mut w2 = Some(&mut w2[..]);
            let gathered = crate::align_cmd::gather_companion(
                &mut m1,
                group,
                self.t_c,
                geom,
                &mut scratch,
                gather_bands.clone(),
                spans.clone(),
                self.carry,
                |(dx, dy), dst, cover, inv| {
                    let s = dy * 2 + dx;
                    if together {
                        if native.len() <= s {
                            native.resize_with(s + 1, Default::default);
                        }
                        let n = geom.pixels();
                        native[s] = (
                            dst[..n].par_iter().map(|&d| d * inv).collect(),
                            cover[..n].to_vec(),
                        );
                        return;
                    }
                    let weight = match s {
                        1 => w1.take(),
                        2 => w2.take(),
                        _ => None,
                    };
                    let value = |fi: usize| cover[fi].then(|| dst[fi] * inv);
                    let c = blend(s, &mut planes[s], weight, &value, None, None);
                    for (a, b) in counts.iter_mut().zip(c) {
                        *a += b;
                    }
                },
            );
            let group = match gathered {
                Ok(group) => group,
                Err(e) => {
                    // Before any site was blended: the frame is its base
                    // exposure alone.
                    *companion_scratch()
                        .lock()
                        .unwrap_or_else(|e| e.into_inner()) = Some(scratch);
                    note_refused(&self.r, format!("its gather failed: {e:#}"));
                    return Ok(());
                }
            };
            held.item = Some((m1, group));
            if self.carry {
                anyhow::ensure!(
                    scratch.carried.len() >= CARRIED_SITES.len(),
                    "the companion's carried channels are missing"
                );
            }
            if together {
                anyhow::ensure!(
                    native.len() == 4,
                    "the companion's sites were not all gathered"
                );
                let carried = &scratch.carried;
                // Plane `p`'s companion sample at full quad index `fi`.
                let sample = |p: usize, fi: usize| -> Option<f32> {
                    if p < 4 {
                        let (v, c) = &native[p];
                        c[fi].then_some(v[fi])
                    } else {
                        Some(carried[p - 4][fi])
                    }
                };
                let planes_n = if self.carry {
                    4 + CARRIED_SITES.len()
                } else {
                    4
                };
                // The companion's white balance, as the device takes it.
                let gain = cgain;
                // How far the exposures disagree, a photosite's colours together,
                // before any of its planes is blended.
                let apart_of = |group: &[usize], planes: &[Vec<f32>], noise: [[f32; 2]; 3]| {
                    let mut out = vec![0f32; n];
                    out.par_chunks_mut(lw).enumerate().for_each(|(ly, row)| {
                        let py = ry + ly;
                        if !row_gathered(py) {
                            return;
                        }
                        for &(c0, c1) in &spans[py / band_rows] {
                            for px in c0.max(rx)..c1.min(rx + lw) {
                                for &q in group {
                                    let (dx, dy, ci) = sites[q];
                                    let (ox, oy) = (dx as f64 * 0.5, dy as f64 * 0.5);
                                    let (sx, sy) = pulls[q].apply_at(
                                        px as f64 + ox,
                                        py as f64 + oy,
                                        centre.0,
                                        centre.1,
                                    );
                                    let (fx, fy) = ((2.0 * sx).floor(), (2.0 * sy).floor());
                                    if !(fx.is_finite() && fy.is_finite())
                                        || ramp(dilated.at(fx, fy).0, black, full) <= 0.0
                                    {
                                        continue;
                                    }
                                    let i = px - rx;
                                    let (Some(v), Some(four)) = (
                                        sample(q, py * gw + px),
                                        long_tiles.and_then(|l| l.four(bright, ci, fx, fy)),
                                    ) else {
                                        continue;
                                    };
                                    let long = planes[q][ly * lw + i];
                                    let u = edge::apart(long, v, four, noise[ci], k, black, full);
                                    row[i] = row[i].max(u);
                                }
                            }
                        }
                    });
                    out
                };
                // A photosite's planes one after another. Each blends for itself and
                // the counts are sums, so their order changes nothing else.
                let mut order: Vec<usize> = (0..planes_n).collect();
                if self.carry {
                    order = PINNED_GROUPS_CARRY.concat();
                }
                let mut apart: Option<Vec<f32>> = None;
                for p in order {
                    let group = pinned_group(p, self.carry);
                    if let Some(noise) = edge_apart.filter(|_| group[0] == p) {
                        apart = Some(apart_of(group, planes, noise));
                    }
                    let plane = &mut planes[p];
                    let value = |fi: usize| sample(p, fi);
                    let largest = |fi: usize| {
                        pinned_largest(
                            group
                                .iter()
                                .filter_map(|&q| sample(q, fi).map(|v| (v, gain[sites[q].2]))),
                            LIFT_OWN * companion_pin,
                        )
                    };
                    let inv = 1.0 / gain[sites[p].2];
                    let weight = match p {
                        1 => w1.take(),
                        2 => w2.take(),
                        _ => None,
                    };
                    let lift: Option<LiftBlend<'_>> = lifted.then_some((inv, &largest));
                    let c = blend(p, plane, weight, &value, lift, apart.as_deref());
                    for (a, b) in counts.iter_mut().zip(c) {
                        *a += b;
                    }
                }
            } else if self.carry {
                for k in 0..CARRIED_SITES.len() {
                    let carried = &scratch.carried[k];
                    let value = |fi: usize| Some(carried[fi]);
                    let c = blend(4 + k, &mut planes[4 + k], None, &value, None, None);
                    for (a, b) in counts.iter_mut().zip(c) {
                        *a += b;
                    }
                }
            }
            let mut home = companion_scratch()
                .lock()
                .unwrap_or_else(|e| e.into_inner());
            if home.is_none() {
                *home = Some(scratch);
            }
        }
        self.weights = Some(weights);
        self.record.count(counts);
        self.record.steps[5] = blend_started.elapsed().as_secs_f64();
        note_fused(
            &self.r,
            self.record.clone(),
            self.started.elapsed().as_secs_f64(),
        );
        Ok(())
    }

    /// Replace the luma variance at the fused pixels: per green, the
    /// injected model on the base sample and, times the ratio squared, on
    /// the companion's (the luma over the ratio), blended by the weight
    /// squared. The same expression as the device's `hl_variance`.
    pub(crate) fn apply_variance(&self, luma: &[f32], var: &mut [f32], noise: &NoiseModel) {
        let Some([w1, w2]) = self.weights.as_ref() else {
            return;
        };
        let (g1, g2) = (noise.plane(CfaPlane::G1), noise.plane(CfaPlane::G2));
        let model = [
            g1.gain_dn_per_e,
            g1.read_noise_e * g1.gain_dn_per_e,
            g2.gain_dn_per_e,
            g2.read_noise_e * g2.gain_dn_per_e,
        ];
        let k = self.k_var;
        let ik = 1.0 / k;
        var.par_iter_mut()
            .zip(luma.par_iter())
            .zip(w1.par_iter().zip(w2.par_iter()))
            .for_each(|((v, l), (a, b))| {
                if *a > 0.0 || *b > 0.0 {
                    *v = fused_variance(*l, *a, *b, model, k, ik);
                }
            });
    }
}

// ---------------------------------------------------------------------------
// planning ahead, on the decoders
// ---------------------------------------------------------------------------

/// One fold pass, as its decoders see it: frames in fold order, their
/// placements and the fold's geometry.
struct Pass {
    paths: Vec<PathBuf>,
    placements: Vec<Option<Similarity>>,
    /// Per companion, the pass's first placed frame using it: the frame
    /// whose fold would measure its shift.
    first: HashMap<String, usize>,
    /// Per companion, the plan positions of the placed frames using it, in
    /// order; and each such frame's plan position, by path.
    uses: HashMap<String, Vec<usize>>,
    position: HashMap<PathBuf, usize>,
    /// Companions kept decoded ([`evict`]): every companion any stretch of
    /// the decode-ahead window (and the fold's frame) can need, and the next.
    cap: usize,
    full: PlaneGeometry,
    rect: [usize; 4],
    carry: bool,
}

fn pass() -> &'static std::sync::RwLock<Option<Arc<Pass>>> {
    static PASS: std::sync::OnceLock<std::sync::RwLock<Option<Arc<Pass>>>> =
        std::sync::OnceLock::new();
    PASS.get_or_init(Default::default)
}

/// A fold pass begins: its decoders may plan each frame's fusion as they
/// decode it ([`warm`]). `plan` is the fold's order, `placements` every
/// frame's placement as its gather uses it, `window` how many frames the
/// decoders may hold ahead of the fold.
#[allow(clippy::too_many_arguments)]
pub(crate) fn begin_pass(
    paths: &[PathBuf],
    plan: &[usize],
    placements: Vec<Option<Similarity>>,
    full: PlaneGeometry,
    rect: [usize; 4],
    carry: bool,
    window: usize,
) {
    let mut first: HashMap<String, usize> = HashMap::new();
    let mut uses: HashMap<String, Vec<usize>> = HashMap::new();
    let mut position: HashMap<PathBuf, usize> = HashMap::new();
    // Each plan position's companion, for the capacity.
    let mut keys: Vec<Option<String>> = Vec::with_capacity(plan.len());
    // Each companion with the plan position of its first use, in order.
    let mut ahead: Vec<(usize, Arc<CompanionRef>)> = Vec::new();
    for (pos, &i) in plan.iter().enumerate() {
        let r = paths
            .get(i)
            .filter(|_| placements.get(i).copied().flatten().is_some())
            .and_then(|p| companion_of(p));
        keys.push(r.as_ref().map(|r| r.key.clone()));
        let Some(r) = r else {
            continue;
        };
        uses.entry(r.key.clone()).or_default().push(pos);
        position.insert(paths[i].clone(), pos);
        if !first.contains_key(&r.key) {
            first.insert(r.key.clone(), i);
            ahead.push((pos, r));
        }
    }
    // How far past the fold the loaders decode ([`LOAD_AHEAD_ENV`]): the
    // decoders' window, and as many positions more.
    let (loaders, extra) = loader_plan();
    let reach = window + extra;
    // The most distinct companions in any `reach + 1` consecutive plan
    // positions, one for the next companion loaded ahead ([`load_next`])
    // and one for a slot still being decoded.
    let span = reach + 1;
    let mut cap = 0usize;
    let mut count: HashMap<&str, usize> = HashMap::new();
    for (pos, key) in keys.iter().enumerate() {
        if let Some(k) = key {
            *count.entry(k.as_str()).or_default() += 1;
        }
        if pos >= span
            && let Some(k) = &keys[pos - span]
            && let Some(c) = count.get_mut(k.as_str())
        {
            *c -= 1;
            if *c == 0 {
                count.remove(k.as_str());
            }
        }
        cap = cap.max(count.len());
    }
    let cap = kept_in_pass(cap, first.len());
    FOLD_AT.store(0, std::sync::atomic::Ordering::Relaxed);
    abandoned()
        .lock()
        .unwrap_or_else(|e| e.into_inner())
        .clear();
    let generation = PASS_GEN.fetch_add(1, std::sync::atomic::Ordering::SeqCst) + 1;
    *pass().write().unwrap_or_else(|e| e.into_inner()) = (!first.is_empty()).then(|| {
        Arc::new(Pass {
            paths: paths.to_vec(),
            placements,
            first,
            uses,
            position,
            cap,
            full,
            rect,
            carry,
        })
    });
    // The pass's companions are decoded ahead of the decoders that need them,
    // one after another in the order of their first use, each no further
    // ahead than the decode-ahead window reaches past the fold (so the
    // cache keeps it for its frames): the decoders' planning then finds its
    // companion decoded instead of decoding it on the frame's own path. On
    // its own thread, not a rayon worker: `load` may wait. It stops with the
    // pass. Scheduling only: a decode is a pure function of the files.
    // Several loaders, each taking the next companion in that order: one
    // decodes a companion (four files side by side) in about a quarter of a
    // second under a render's load, slower than the fold uses them.
    let ahead = Arc::new(ahead);
    let next = Arc::new(std::sync::atomic::AtomicUsize::new(0));
    for _ in 0..loaders.min(ahead.len()) {
        let (ahead, next) = (Arc::clone(&ahead), Arc::clone(&next));
        std::thread::spawn(move || {
            loop {
                let Some((q, r)) =
                    ahead.get(next.fetch_add(1, std::sync::atomic::Ordering::SeqCst))
                else {
                    return;
                };
                loop {
                    if PASS_GEN.load(std::sync::atomic::Ordering::SeqCst) != generation {
                        return;
                    }
                    if *q <= FOLD_AT.load(std::sync::atomic::Ordering::Relaxed) + reach {
                        break;
                    }
                    std::thread::sleep(std::time::Duration::from_millis(5));
                }
                let _ = load(r);
            }
        });
    }
}

/// Companion loaders of a pass ([`begin_pass`]), unless [`LOADERS_ENV`].
const LOADERS: usize = 3;

/// `STREHL_HIGHLIGHT_LOADERS=<n>` (1 to 16): companion loaders of a fold
/// pass ([`begin_pass`]); unset, [`LOADERS`]. Scheduling only: a decode is
/// a pure function of the files.
pub const LOADERS_ENV: &str = "STREHL_HIGHLIGHT_LOADERS";

/// `STREHL_HIGHLIGHT_LOAD_AHEAD=<positions>` (0 to 64): how many plan
/// positions beyond the decoders' window the loaders decode a companion
/// before its first frame is folded (the cache keeps that many more);
/// unset, 0. Scheduling only.
pub const LOAD_AHEAD_ENV: &str = "STREHL_HIGHLIGHT_LOAD_AHEAD";

/// [`LOADERS_ENV`] and [`LOAD_AHEAD_ENV`]; a value out of range or not a
/// number is said and the default kept.
fn loader_plan() -> (usize, usize) {
    let read = |name: &str, default: usize, lo: usize, hi: usize| match std::env::var(name) {
        Err(_) => default,
        Ok(v) if v.trim().is_empty() => default,
        Ok(v) => match v.trim().parse::<usize>() {
            Ok(n) if (lo..=hi).contains(&n) => n,
            _ => {
                eprintln!(
                    "highlights      : {name}={v:?} is not a number from {lo} to {hi}; {default}, the default"
                );
                default
            }
        },
    };
    (
        read(LOADERS_ENV, LOADERS, 1, 16),
        read(LOAD_AHEAD_ENV, 0, 0, 64),
    )
}

/// Counts fold passes, so a pass's companion loader stops when it ends.
static PASS_GEN: std::sync::atomic::AtomicUsize = std::sync::atomic::AtomicUsize::new(0);

/// For tests elsewhere in the crate (hunt log Q45, the review's change):
/// open a pass whose companions are only named, as a render with highlight
/// groups does before its decoders plan.
#[cfg(test)]
pub(crate) fn open_named_pass_for_tests() {
    *pass().write().unwrap_or_else(|e| e.into_inner()) = Some(Arc::new(Pass {
        paths: Vec::new(),
        placements: Vec::new(),
        first: HashMap::new(),
        uses: HashMap::new(),
        position: HashMap::new(),
        cap: LOADED_KEPT,
        full: PlaneGeometry {
            width: 8,
            height: 8,
        },
        rect: [0, 0, 8, 8],
        carry: false,
    }));
}

/// For tests elsewhere in the crate: wait for companion `key`'s shift as a
/// decoder does; true when the wait ended without one.
#[cfg(test)]
pub(crate) fn await_shift_for_tests(key: &str) -> bool {
    await_shift(key).is_none()
}

/// The pass's decoders plan no more.
pub(crate) fn end_pass() {
    PASS_GEN.fetch_add(1, std::sync::atomic::Ordering::SeqCst);
    *pass().write().unwrap_or_else(|e| e.into_inner()) = None;
    // Under the shifts' lock, so a decoder about to wait sees the new pass.
    drop(shifts().lock().unwrap_or_else(|e| e.into_inner()));
    shift_published().notify_all();
}

/// Is `frame` its pass's first frame of companion `r`?
fn first_of_companion(frame: &strehl_raw::Frame, r: &CompanionRef) -> bool {
    let p = pass().read().unwrap_or_else(|e| e.into_inner()).clone();
    p.is_some_and(|p| {
        p.first
            .get(&r.key)
            .is_some_and(|&i| p.paths.get(i) == Some(&frame.path))
    })
}

/// On a decoder, as frame `index` is decoded: what its fusion's planning
/// would measure on the fold's thread (the companion's decode, its shift,
/// the pair's ratio), into the render's caches, so the fold finds them.
/// The caches hold exactly what the fold would compute: the shift is the
/// one its first frame of the pass measures, the ratio a pure function of
/// the frame, its group and both
/// placements. A frame whose companion's shift is not yet measured leaves
/// its ratio to the fold too (a decoder never waits for another frame).
/// Anything refused is left to the fold, which says why.
pub(crate) fn warm(index: usize, frame: &strehl_raw::Frame, group: Option<&MeasuredGroup>) {
    let Some(p) = pass().read().unwrap_or_else(|e| e.into_inner()).clone() else {
        return;
    };
    let Some(t) = p.placements.get(index).copied().flatten() else {
        return;
    };
    if p.paths.get(index) != Some(&frame.path) {
        return;
    }
    let Some(r) = companion_of(&frame.path) else {
        return;
    };
    let placements = &p.placements;
    let (full, rect, carry) = (p.full, p.rect, p.carry);
    let plan = || {
        let placement = |q: usize| placements.get(q).copied().flatten();
        let inputs = Inputs {
            frame,
            group,
            t,
            placement: &placement,
            full,
            rect,
            bands: None,
            columns: None,
            carry,
        };
        // Into the render's caches; the fold says why anything is refused.
        let _ = prepare(&inputs, &r, Mode::Warm).is_ok();
    };
    if warm_on_one_thread() {
        thread_local! {
            static ONE: Option<rayon::ThreadPool> =
                rayon::ThreadPoolBuilder::new().num_threads(1).build().ok();
        }
        ONE.with(|pool| match pool {
            Some(pool) => pool.install(|| {
                PRIVATE_POOL.with(|p| p.set(true));
                plan();
                PRIVATE_POOL.with(|p| p.set(false));
            }),
            None => plan(),
        });
    } else {
        plan();
    }
    // The pass's first frame of this companion: if it published no shift,
    // the decoders waiting for one leave their frames to the fold.
    if first_of_companion(frame, &r) {
        abandon_shift(&r.key);
    }
}

/// `STREHL_HIGHLIGHT_WARM=one-thread`: each decoder plans its frames'
/// fusion ([`warm`]) on a one-thread pool of its own, as it decodes them
/// under GPU preparation, instead of spreading the planning's loops over
/// the shared pool. Scheduling only (the same arithmetic in the same order);
/// default off until timed (`experiments/fusion-perf-2026-11-29`).
pub const WARM_ENV: &str = "STREHL_HIGHLIGHT_WARM";

/// [`WARM_ENV`]: unset, empty or `pool` the shared pool, `one-thread` a
/// pool of one; anything else is refused ([`companions`] asks first).
fn warm_mode() -> Result<bool> {
    match std::env::var(WARM_ENV) {
        Err(std::env::VarError::NotPresent) => Ok(false),
        Err(e) => Err(e).context(WARM_ENV),
        Ok(v) => match v.trim() {
            "" | "pool" => Ok(false),
            "one-thread" => Ok(true),
            other => anyhow::bail!("{WARM_ENV}={other:?} is not pool or one-thread"),
        },
    }
}

fn warm_on_one_thread() -> bool {
    static ONE: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
    *ONE.get_or_init(|| warm_mode().unwrap_or(false))
}

/// Frames staged on the device, awaiting their counts: by tag, the
/// companion, the account so far and the seconds spent.
type Pending = HashMap<u32, (Arc<CompanionRef>, Record, f64)>;

fn pending() -> &'static Mutex<Pending> {
    static PENDING: std::sync::OnceLock<Mutex<Pending>> = std::sync::OnceLock::new();
    PENDING.get_or_init(Default::default)
}

/// The next device count tag, below `tags`.
pub(crate) fn next_tag(tags: usize) -> u32 {
    static NEXT: std::sync::atomic::AtomicUsize = std::sync::atomic::AtomicUsize::new(0);
    (NEXT.fetch_add(1, std::sync::atomic::Ordering::Relaxed) % tags) as u32
}

/// The tags staged on the device whose counts have not been read.
pub(crate) fn pending_tags() -> Vec<u32> {
    let mut t: Vec<u32> = pending()
        .lock()
        .unwrap_or_else(|e| e.into_inner())
        .keys()
        .copied()
        .collect();
    t.sort_unstable();
    t
}

/// The device's counts for `tags`: each frame's account is complete.
pub(crate) fn device_counts(tags: &[u32], counts: &[[u64; 5]]) {
    for (tag, c) in tags.iter().zip(counts) {
        let entry = pending()
            .lock()
            .unwrap_or_else(|e| e.into_inner())
            .remove(tag);
        if let Some((r, mut record, seconds)) = entry {
            record.count(*c);
            note_fused(&r, record, seconds);
        }
    }
}

// ---------------------------------------------------------------------------
// the render's account
// ---------------------------------------------------------------------------

#[derive(Default)]
struct Stats {
    fused: BTreeMap<u64, Record>,
    refused: BTreeMap<u64, String>,
    /// The shorter exposures that could not be read, by plane and key.
    unread: std::collections::BTreeSet<(u64, String)>,
    /// Each fused frame's seconds from its preparation's start to its
    /// staging (device) or blend (CPU), summed. Frames are prepared on the
    /// decoder threads concurrently, so this is not wall time and can exceed
    /// the pass (P3b: 67.2 s beside a 43.8 s main pass).
    seconds: f64,
    /// GH3's note about unfused planes under a raised ceiling was printed.
    ceiling_noted: bool,
}

fn stats() -> &'static Mutex<Stats> {
    static STATS: std::sync::OnceLock<Mutex<Stats>> = std::sync::OnceLock::new();
    STATS.get_or_init(Default::default)
}

/// Append one JSON line to the highlight report. Planes fuse on several
/// threads at once, and `writeln!` on a `File` issues one write per piece
/// of the formatted line, so two records written together interleaved
/// character by character (fix round 2, 2026-12-09: `e1-site` lines 21-22;
/// the desktop's region provenance reads this file). The line is formatted
/// whole and written in one call, one writer at a time. A diagnostic: a
/// failure to write it is ignored, as before.
fn append_report(path: &Path, line: &serde_json::Value) {
    static WRITER: Mutex<()> = Mutex::new(());
    let text = format!(
        "{line}
"
    );
    let _held = WRITER.lock().unwrap_or_else(|e| e.into_inner());
    if let Ok(mut file) = std::fs::OpenOptions::new()
        .create(true)
        .append(true)
        .open(path)
    {
        use std::io::Write;
        let _ = file.write_all(text.as_bytes());
    }
}

fn note_fused(r: &CompanionRef, record: Record, seconds: f64) {
    if let Ok(path) = std::env::var(REPORT_ENV)
        && !path.trim().is_empty()
    {
        let f = record.fit.as_ref();
        // `ratio` and `ratio_start` in the companion's own exposure;
        // `ratio_stored` is the fold's multiplier (a ladder's scale in it).
        let scale = record.ladder.as_ref().map_or(1.0, |o| o.scale);
        let line = serde_json::json!({
            "plane": r.plane,
            "companion_plane": r.companion_plane,
            "ratio_start": f.map(|f| f.start / scale),
            "commanded": f.map(|f| f.commanded),
            "ratio": record.ratio(),
            "ratio_stored": record.k,
            "correction_ev": f.map(|f| f.correction_ev),
            "ratio_cells": f.map(|f| f.cells),
            "ratio_halves_split": f.and_then(|f| f.split),
            "handover_median_spread_sites": f.and_then(|f| f.handover).map(|h| [h.0, h.1, h.2 as f64]),
            "handover_gated": record.handover().map(|h| h.1),
            "shift_px": record.shift,
            "patched_sites": record.sites,
            "weight_one_sites": record.replaced,
            "base_pinned_sites": record.pinned,
            "pinned_not_fully_replaced": record.pinned_unreplaced,
            "companion_near_pin": record.companion_pinned,
            "pinned_hue_auto": record.auto.map(|(lift, clipped)| serde_json::json!({
                "lift": lift,
                "companion_clipped_photosites": clipped,
            })),
            "seconds": seconds,
            "seconds_load_shift_bright_ratio_sites_gather": record.steps,
            "partial": record.partial,
            "base_member1_only": record.base_member1,
            "companion_member1_only": record.companion_member1,
            "companion_rebuilt": record.companion_rebuilt,
            "companion_weight": record.companion_weight,
            "ceiling": record.ceiling,
            "ladder": record.ladder.as_ref().map(|o| serde_json::json!({
                "rungs": o.rungs, "scale": o.scale, "top": o.top, "ratios": o.ratios,
                "shifts": o.shifts, "refused": o.refused, "replaced": o.replaced,
            })),
        });
        append_report(Path::new(path.trim()), &line);
    }
    let mut s = stats().lock().unwrap_or_else(|e| e.into_inner());
    s.seconds += seconds;
    s.refused.remove(&r.plane);
    // A whole frame's account is not replaced by a few bands'.
    if !(record.partial && s.fused.get(&r.plane).is_some_and(|f| !f.partial)) {
        s.fused.insert(r.plane, record);
    }
}

fn note_refused(r: &CompanionRef, why: String) {
    let mut s = stats().lock().unwrap_or_else(|e| e.into_inner());
    if !s.refused.contains_key(&r.plane) && !s.fused.contains_key(&r.plane) {
        eprintln!(
            "highlights      : plane {}: {why}; this plane is the base exposure alone",
            r.plane
        );
        if let Ok(path) = std::env::var(REPORT_ENV)
            && !path.trim().is_empty()
        {
            append_report(
                Path::new(path.trim()),
                &serde_json::json!({"plane": r.plane, "companion_plane": r.companion_plane, "refused": why}),
            );
        }
        s.refused.insert(r.plane, why);
    }
}

/// A shorter exposure of `plane` that could not be read, once a render: the ladder
/// ends before it, and the render's closing line names one example at most.
fn note_unread(plane: u64, rung: &Rung, why: &str) {
    let mut s = stats().lock().unwrap_or_else(|e| e.into_inner());
    if s.unread.insert((plane, rung.key.clone())) {
        eprintln!("{}", unread_words(plane, &not_there(&rung.paths), why));
    }
}

fn unread_words(plane: u64, gone: &[String], why: &str) -> String {
    let why = match gone {
        [] => why.to_string(),
        _ => format!("{} missing", gone.join(", ")),
    };
    format!(
        "highlights      : plane {plane}: a shorter exposure is left out, and any shorter still: \
         {why}"
    )
}

/// Tell the desktop how many planes with a highlight companion used it
/// ([`crate::ui_progress::highlights`]); nothing when none had one.
pub(crate) fn report_use() {
    let s = stats().lock().unwrap_or_else(|e| e.into_inner());
    let planes = s.fused.len() + s.refused.len();
    if planes == 0 {
        return;
    }
    let raised = !s.refused.is_empty() && s.fused.values().any(|r| r.sites > 0 && r.ceiling > 1.0);
    crate::ui_progress::highlights(
        planes,
        s.fused.len(),
        s.refused.values().next().map(String::as_str),
        raised.then(|| if ceiling_guarded() { "held" } else { "raised" }),
        still_clipped(&s).map(|c| (c, lifted(&s).is_some())),
    );
}

/// Lane qf-pinned (log Q17): a plane counts as still clipped when its fused
/// frame holds this many samples whose companion sample is near its own pin.
/// Samples are counted per colour plane, so about 256 is about 64 quads, the
/// capture's own reaction threshold (`REACT_MIN_SITES`, log Q8): a highlight
/// the shortest exposure did not hold, not a few stray photosites. The
/// owner's renders other than the green-gold scarab of 2026-12-05 hold 0 or
/// 1 in a whole stack. This is the Checks sentence's warning threshold only:
/// `auto`'s choice of the lift path is [`AUTO_MIN_CLIPPED`] (one photosite).
const STILL_CLIPPED_PLANE_MIN: usize = 256;

/// The planes whose highlights stayed clipped even in the shortest exposure
/// ([`STILL_CLIPPED_PLANE_MIN`]): how many, the first and the last.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) struct StillClipped {
    pub(crate) planes: usize,
    pub(crate) first: u64,
    pub(crate) last: u64,
}

/// [`StillClipped`] of a render's fused frames; `None` when no plane counts.
fn still_clipped(s: &Stats) -> Option<StillClipped> {
    let planes: Vec<u64> = s
        .fused
        .iter()
        .filter(|(_, r)| r.companion_pinned >= STILL_CLIPPED_PLANE_MIN)
        .map(|(&plane, _)| plane)
        .collect();
    Some(StillClipped {
        planes: planes.len(),
        first: *planes.first()?,
        last: *planes.last()?,
    })
}

/// Whether the clipped colours were lifted (`lift`, or `auto` on at least
/// one fused frame), as the value of [`PINNED_HUE_ENV`] in force (hunt log
/// Q64: the line named `lift` under `auto`).
fn lifted(s: &Stats) -> Option<&'static str> {
    match pinned_hue() {
        Ok(PinnedHue::Lift) => Some("lift"),
        Ok(PinnedHue::Auto) => s
            .fused
            .values()
            .any(|r| r.auto.is_some_and(|(l, _)| l))
            .then_some("auto"),
        _ => None,
    }
}

/// [`PinnedHue::Auto`]'s account for the highlights line: on how many fused
/// planes it took the lift path, and the companions' largest clipped count.
fn auto_note(s: &Stats) -> Option<String> {
    if !matches!(pinned_hue(), Ok(PinnedHue::Auto)) {
        return None;
    }
    let decided: Vec<(bool, usize)> = s.fused.values().filter_map(|r| r.auto).collect();
    let lifted = decided.iter().filter(|(l, _)| *l).count();
    let most = decided.iter().map(|(_, c)| *c).max().unwrap_or(0);
    Some(format!(
        "{PINNED_HUE_ENV}=auto: the lift path on {lifted} of {} fused planes (a companion with at least \
         {AUTO_MIN_CLIPPED} photosite(s) at its own pin in its shortest rung; the most on a plane {most}){}",
        decided.len(),
        if lifted == 0 {
            ", every plane the off path"
        } else {
            ""
        }
    ))
}

/// The plain words for [`still_clipped`], as the render's highlights line
/// and the desktop's check say them; `lifted` is the setting in force when
/// the clipped colours were lifted.
fn still_clipped_words(c: StillClipped, lifted: Option<&str>) -> String {
    let on = if c.planes == 1 {
        format!("plane {}", c.first)
    } else {
        format!("{} planes ({} to {})", c.planes, c.first, c.last)
    };
    format!(
        "highlights still clipped in the shortest exposure on {on}; colour there is not true{}",
        lifted.map_or(String::new(), |setting| format!(
            " (clipped colours lifted, {PINNED_HUE_ENV}={setting})"
        ))
    )
}

/// The render's summary line, when it had highlight companions.
pub(crate) fn summary() -> Option<String> {
    summary_of(&stats().lock().unwrap_or_else(|e| e.into_inner()))
}

fn summary_of(s: &Stats) -> Option<String> {
    if s.fused.is_empty() && s.refused.is_empty() {
        return None;
    }
    // The exposure ratio (base over the companion's own exposure), not the
    // fold's multiplier: a ladder's storage scale is in that.
    let ks: Vec<f64> = s.fused.values().map(Record::ratio).collect();
    let sites: usize = s.fused.values().map(|r| r.sites).sum();
    let pinned: usize = s.fused.values().map(|r| r.pinned).sum();
    let unreplaced: usize = s.fused.values().map(|r| r.pinned_unreplaced).sum();
    let companion_pinned: usize = s.fused.values().map(|r| r.companion_pinned).sum();
    let lone = (
        s.fused.values().filter(|r| r.base_member1).count(),
        s.fused
            .values()
            .filter(|r| r.companion_member1.is_some())
            .count(),
    );
    let rebuilt = s.fused.values().filter(|r| r.companion_rebuilt).count();
    // Survey N13: frames whose companion fused a ladder, its rungs at most,
    // and the ladders a rung of which was refused.
    let laddered: Vec<&LadderOutcome> =
        s.fused.values().filter_map(|r| r.ladder.as_ref()).collect();
    let ladder_note = if laddered.is_empty() {
        String::new()
    } else {
        let full = laddered.iter().filter(|o| o.refused.is_none()).count();
        let most = laddered.iter().map(|o| o.rungs).max().unwrap_or(1);
        let mut ratios: Vec<f64> = laddered
            .iter()
            .flat_map(|o| o.ratios.iter().copied())
            .collect();
        ratios.sort_by(f64::total_cmp);
        // The base over each plane's shortest fused rung: the ratio a raw
        // median of that rung against the base reads.
        let mut shortest: Vec<f64> = s
            .fused
            .values()
            .filter_map(|r| {
                let o = r.ladder.as_ref()?;
                (!o.ratios.is_empty()).then(|| r.ratio() * o.ratios.iter().product::<f64>())
            })
            .collect();
        shortest.sort_by(f64::total_cmp);
        let refused = laddered.iter().find_map(|o| o.refused.clone());
        format!(
            "; exposure ladder on {} planes ({full} whole, up to {most} rungs; rung ratios {}){}",
            laddered.len(),
            if ratios.is_empty() {
                "none".to_string()
            } else {
                format!(
                    "{:.3}-{:.3}; base to the shortest rung {:.3}-{:.3}",
                    ratios[0],
                    ratios[ratios.len() - 1],
                    shortest[0],
                    shortest[shortest.len() - 1]
                )
            },
            refused
                .map(|r| format!("; a rung not fused, e.g. {r}"))
                .unwrap_or_default()
        )
    };
    let shift_note = {
        use std::sync::atomic::Ordering;
        let (by_se, zero) = (
            SHIFT_FALLBACKS[0].load(Ordering::Relaxed),
            SHIFT_FALLBACKS[1].load(Ordering::Relaxed),
        );
        if by_se + zero > 0 {
            format!(
                "; {by_se} shifts that failed the structure test used by their standard error, {zero} fused at zero shift ({SHIFT_ENV}=fallback)"
            )
        } else {
            String::new()
        }
    };
    let hand: Vec<f64> = s
        .fused
        .values()
        .filter_map(|r| r.handover().map(|h| h.0))
        .collect();
    let handover_note = handover_note(s);
    // The plan journal's use so far this run ([`plan_journal::ENV`]).
    let plan_note = order()
        .lock()
        .unwrap_or_else(|e| e.into_inner())
        .iter()
        .find_map(|r| r.plan.clone())
        .map_or(String::new(), |j| {
            let (used, written, _) = j.counts();
            format!("; highlight plan journal: {used} measurements read, {written} kept")
        });
    let (kmin, kmax) = ks
        .iter()
        .fold((f64::INFINITY, f64::NEG_INFINITY), |(a, b), k| {
            (a.min(*k), b.max(*k))
        });
    let plan_note = match still_clipped(s) {
        Some(c) => format!("{plan_note}; {}", still_clipped_words(c, lifted(s))),
        None => plan_note,
    };
    let plan_note = match auto_note(s) {
        Some(n) => format!("{plan_note}; {n}"),
        None => plan_note,
    };
    Some(format!(
        "highlights      : {} planes fused ({} of them a demoted base group's member 1, {} with a \
         demoted highlight group's member 1), {} the base exposure alone; ratio {:.3}-{:.3}; {sites} \
         sites replaced or blended ({pinned} with a pinned sample in their footprint, {unreplaced} \
         of those not fully replaced; {companion_pinned} near the companion's own pin); hand-over \
         {}; {:.1} s summed over the frames (prepared on the decoder threads at once: not wall \
         time){}{ladder_note}{shift_note}{plan_note}",
        s.fused.len(),
        lone.0,
        lone.1,
        s.refused.len(),
        kmin,
        kmax,
        if hand.is_empty() {
            "not measured".to_string()
        } else {
            let mut h = hand.clone();
            h.sort_by(f64::total_cmp);
            format!(
                "median {:.4} (planes {:.4}-{:.4}{handover_note})",
                h[h.len() / 2],
                h[0],
                h[h.len() - 1]
            )
        },
        s.seconds,
        if rebuilt > 0 {
            format!(
                "; {rebuilt} with a refused highlight group rebuilt from measured positions ({})",
                crate::measured_assembly::ENV
            )
        } else {
            String::new()
        }
    ))
}

/// Which planes' hand-overs [`HANDOVER_LIMIT`] gated, and why the others
/// were only reported, for the summary: empty when every plane was gated.
fn handover_note(s: &Stats) -> String {
    let (mut gated, mut few, mut borrowed, mut outside) = (0usize, 0usize, 0usize, Vec::new());
    for (plane, r) in &s.fused {
        let Some((m, g)) = r.handover() else {
            continue;
        };
        if g {
            gated += 1;
            continue;
        }
        let sites = r.fit.as_ref().and_then(|f| f.handover).map_or(0, |h| h.2);
        if sites < MIN_HANDOVER {
            few += 1;
        } else {
            borrowed += 1;
        }
        if !((m - 1.0).abs() <= HANDOVER_LIMIT) {
            outside.push((*plane, m, sites, r.borrowed));
        }
    }
    if few + borrowed == 0 {
        return String::new();
    }
    outside.sort_by_key(|o| o.0);
    format!(
        "; gated by 1 +- {HANDOVER_LIMIT} on {gated}, only reported on {}: {few} with fewer \
         than {MIN_HANDOVER} sites, {borrowed} borrowed with a measured ratio{}",
        few + borrowed,
        if outside.is_empty() {
            String::new()
        } else {
            format!(
                "; outside the limit, not gated: {}",
                outside
                    .iter()
                    .map(|(p, m, n, b)| format!(
                        "plane {p} {m:.3} ({n} sites{})",
                        if *b { ", borrowed" } else { "" }
                    ))
                    .collect::<Vec<_>>()
                    .join(", ")
            )
        }
    )
}

/// The writer's headroom: the fused data's ceiling over the base exposure's,
/// the smallest ratio of the frames that replaced sites (a site is
/// neutralised only where the companion is pinned too). `None` without
/// fused sites: the writer is exactly as before.
///
/// GH3 of the specular-subject plan: a plane left on the base exposure
/// alone (its ratio refused) keeps its pinned samples at the base pin, which
/// the raised ceiling no longer neutralises. The log says so whenever both
/// hold; under [`CEILING_ENV`]`=guarded` the ceiling then stays at the base
/// pin (no fused glint renders above it, and no pin renders coloured). A
/// per-pixel ceiling (raised only where no unfused plane was pinned) needs
/// the gather to mark those sites; it is not built, and no stack in hand
/// leaves a pinned plane unfused under GH1.
pub(crate) fn ceiling_factor() -> Option<f32> {
    if let Some((factor, _)) = &*handed() {
        return *factor;
    }
    let mut s = stats().lock().unwrap_or_else(|e| e.into_inner());
    let k = s
        .fused
        .values()
        .filter(|r| r.sites > 0)
        .map(|r| r.ceiling as f32)
        .reduce(f32::min)
        .filter(|k| k.is_finite() && *k > 1.0)?;
    if s.refused.is_empty() {
        return Some(k);
    }
    let guarded = ceiling_guarded();
    if !s.ceiling_noted {
        s.ceiling_noted = true;
        eprintln!(
            "highlights      : {} plane(s) left on the base exposure alone; {} ({CEILING_ENV}={})",
            s.refused.len(),
            if guarded {
                "the develop ceiling stays at the base pin so their pins are neutralised"
                    .to_string()
            } else {
                format!(
                    "the develop ceiling is raised x{k:.1} for the fused planes, so a pin on those \
                     planes is not neutralised and may render coloured"
                )
            },
            if guarded { "guarded" } else { "image" }
        );
    }
    (!guarded).then_some(k)
}

/// The factor and the ceilings of the whole render, handed over for a kept window
/// (`strehl window --finish`), which fuses nothing itself.
type Handed = Option<(Option<f32>, Vec<f32>)>;

fn handed() -> std::sync::MutexGuard<'static, Handed> {
    static HANDED: Mutex<Handed> = Mutex::new(None);
    HANDED.lock().unwrap_or_else(|e| e.into_inner())
}

pub(crate) fn hand_ceilings(ceilings: Handed) {
    *handed() = ceilings;
}

/// The fused data's ceilings over the base exposure's full scale, one per
/// exposure the fusion stacked, ascending: 1 (the base), then where each
/// rung pins (the companion's own exposure, then each shorter ladder rung),
/// the last the fused data's ceiling ([`ceiling_factor`] without its note).
/// Each step is the smallest over the frames that replaced sites. Only the
/// base (`[1.0]`) when nothing was fused or a plane was left on the base
/// exposure alone: its pinned samples sit at the base pin, so no higher
/// ceiling describes the whole picture.
///
/// Fix round 2 (2026-12-09, highlights lane): what tone's and the optical
/// restoration's clipping tests read, so a base that clips part of the body
/// is not taken for clipped where a shorter exposure measured it (E1).
pub(crate) fn fused_ceilings() -> Vec<f32> {
    if let Some((_, ceilings)) = &*handed() {
        return ceilings.clone();
    }
    ceilings_of(&stats().lock().unwrap_or_else(|e| e.into_inner()))
}

fn ceilings_of(s: &Stats) -> Vec<f32> {
    if !s.refused.is_empty() {
        return vec![1.0];
    }
    steps_of(s)
}

/// The fused data's ceilings where no plane was left on the base exposure
/// alone, and the frames whose plane was: [`fused_ceilings`] for the picture
/// is only the base whenever that list is not empty, but a part of it drawn
/// from fused planes alone is described by the steps.
///
/// Fix round 2 (2026-12-09, afternoon): the optical restoration's clipping
/// test reads this per tile, so one refused plane does not test every tile
/// at the base's range. On the 1.6 s overexposed capture five of 16 planes
/// were refused and all 200 tiles were refused near clipping (MEASURED,
/// `experiments/fixes2-2026-12-09/overexpose.md`).
pub(crate) fn fused_ceilings_by_frame() -> (Vec<f32>, Vec<usize>) {
    if let Some((_, ceilings)) = &*handed() {
        return (ceilings.clone(), Vec::new());
    }
    let s = stats().lock().unwrap_or_else(|e| e.into_inner());
    let refs = order().lock().unwrap_or_else(|e| e.into_inner());
    let blocked = blocked_frames(&s, &refs);
    (steps_of(&s), blocked)
}

/// The stack indices of the base frames whose plane was refused, ascending.
fn blocked_frames(s: &Stats, refs: &[Arc<CompanionRef>]) -> Vec<usize> {
    let mut out: Vec<usize> = refs
        .iter()
        .filter(|r| s.refused.contains_key(&r.plane))
        .map(|r| r.base_index)
        .collect();
    out.sort_unstable();
    out.dedup();
    out
}

fn steps_of(s: &Stats) -> Vec<f32> {
    let mut steps = vec![1.0f32];
    let chains: Vec<Vec<f64>> = s
        .fused
        .values()
        .filter(|r| r.sites > 0)
        .map(|r| {
            let mut chain = vec![r.ratio()];
            if let Some(o) = &r.ladder {
                for q in &o.ratios {
                    chain.push(chain[chain.len() - 1] * q);
                }
            }
            // The last is the record's own ceiling (a ladder's from its
            // stored top), the writer's.
            let n = chain.len();
            chain[n - 1] = r.ceiling;
            chain
        })
        .collect();
    let Some(top) = chains
        .iter()
        .map(|c| c[c.len() - 1])
        .reduce(f64::min)
        .filter(|k| k.is_finite() && *k > 1.0)
    else {
        return steps;
    };
    let depth = chains.iter().map(Vec::len).max().unwrap_or(0);
    for j in 0..depth {
        let k = chains
            .iter()
            .filter_map(|c| c.get(j).copied())
            .reduce(f64::min)
            .map_or(top, |k| k.min(top));
        if k.is_finite() && k > f64::from(steps[steps.len() - 1]) {
            steps.push(k as f32);
        }
    }
    steps
}

/// `STREHL_HIGHLIGHT_CEILING`: `image` (default) raises the develop ceiling
/// for the whole picture by the smallest fused ratio; `guarded` keeps it at
/// the base pin when any plane was left unfused (GH3).
pub(crate) const CEILING_ENV: &str = "STREHL_HIGHLIGHT_CEILING";

fn ceiling_guarded() -> bool {
    match std::env::var(CEILING_ENV).as_deref().map(str::trim) {
        Ok("guarded") => true,
        Ok("") | Ok("image") | Err(_) => false,
        Ok(other) => {
            eprintln!("highlights      : {CEILING_ENV}={other:?} is not image or guarded; image");
            false
        }
    }
}

/// One render pass's highlight account: cleared when it begins and when it
/// ends, with its measurements and gather scratch, and the decoded
/// companions unless a [`Run`] keeps them.
pub(crate) struct Render;

impl Render {
    pub(crate) fn begin() -> Self {
        clear();
        Render
    }
}

impl Drop for Render {
    fn drop(&mut self) {
        clear();
    }
}

/// A whole run's companions: kept decoded from one render pass to the next
/// (the lateral-colour preview, then the render) while it lives, with every
/// shift measured. A decode is a pure function of the files and a shift of
/// its frame, companion and scale, so a pass finds exactly what it would
/// compute; which frame measures a companion's shift, and every ratio (it
/// depends on the pass's lateral-colour profile), are still each pass's.
pub(crate) struct Run;

static RUNS: std::sync::atomic::AtomicUsize = std::sync::atomic::AtomicUsize::new(0);

impl Run {
    pub(crate) fn begin() -> Self {
        RUNS.fetch_add(1, std::sync::atomic::Ordering::SeqCst);
        Run
    }
}

impl Drop for Run {
    fn drop(&mut self) {
        if RUNS.fetch_sub(1, std::sync::atomic::Ordering::SeqCst) == 1 {
            loaded_cache()
                .lock()
                .unwrap_or_else(|e| e.into_inner())
                .clear();
            shift_memo()
                .lock()
                .unwrap_or_else(|e| e.into_inner())
                .clear();
            spare_buffers()
                .lock()
                .unwrap_or_else(|e| e.into_inner())
                .clear();
        }
    }
}

fn clear() {
    *stats().lock().unwrap_or_else(|e| e.into_inner()) = Stats::default();
    if RUNS.load(std::sync::atomic::Ordering::SeqCst) == 0 {
        loaded_cache()
            .lock()
            .unwrap_or_else(|e| e.into_inner())
            .clear();
        shift_memo()
            .lock()
            .unwrap_or_else(|e| e.into_inner())
            .clear();
    }
    order().lock().unwrap_or_else(|e| e.into_inner()).clear();
    table().lock().unwrap_or_else(|e| e.into_inner()).clear();
    shifts().lock().unwrap_or_else(|e| e.into_inner()).clear();
    abandoned()
        .lock()
        .unwrap_or_else(|e| e.into_inner())
        .clear();
    pair_fits()
        .lock()
        .unwrap_or_else(|e| e.into_inner())
        .clear();
    pending().lock().unwrap_or_else(|e| e.into_inner()).clear();
    end_pass();
    *companion_scratch()
        .lock()
        .unwrap_or_else(|e| e.into_inner()) = None;
}

#[cfg(test)]
mod tests {
    use super::*;

    /// A recorded short exposure with a shot that is not there is named, unless its
    /// exposure was taken again whole, its files are there, or its plane is not in
    /// the stack; and an unread one is said with its missing shot or the reason.
    #[test]
    fn a_missing_short_exposure_is_named() {
        let here = std::env::current_exe().unwrap();
        let group = |plane: u64, tier: Tier, shutter: u64, there: bool| {
            let file = |k: u64| crate::pixel_shift_cmd::BoundFile {
                name: format!("p{plane}-{k}"),
                path: if there || k > 1 {
                    here.clone()
                } else {
                    here.with_file_name(format!("no-such-{plane}.raw"))
                },
                plane,
                group_id: "g".into(),
                member_index: k,
                members: 4,
                sha256: String::new(),
                durable: there || k > 1,
            };
            RecordedGroup {
                plane,
                target: None,
                group_id: "g".into(),
                files: (1..=4).map(file).collect(),
                complete: there,
                tier,
                shutter: Some(shutter),
            }
        };
        let base: Vec<_> = (1..=20).map(|p| group(p, Tier::Base, 1, true)).collect();
        let short = |plane, shutter, there| group(plane, Tier::Highlight, shutter, there);
        let said = |more: Vec<RecordedGroup>| {
            let all: Vec<_> = base.iter().cloned().chain(more).collect();
            missing_line(&all, &base)
        };
        assert_eq!(said(vec![short(3, 2, true)]), None);
        assert_eq!(said(vec![short(3, 2, false), short(3, 2, true)]), None);
        assert_eq!(said(vec![short(99, 2, false)]), None);
        // Another exposure of the plane does not stand for it.
        let line = said(vec![short(3, 2, true), short(3, 5, false)]).unwrap();
        assert!(
            line.ends_with("1 recorded short exposures are left out, for shots of theirs are missing: plane 3 (no-such-3.raw)"),
            "{line}"
        );
        let many = said((1..=10).map(|p| short(p, 2, false)).collect()).unwrap();
        assert!(
            many.contains(": 10 recorded") && many.ends_with("plane 8 (no-such-8.raw) and 2 more")
        );

        let gone = ["shot-7.raw".to_string()];
        assert!(
            unread_words(4, &gone, "a long reason").ends_with("shorter still: shot-7.raw missing")
        );
        assert!(unread_words(4, &[], "a long reason").ends_with("a long reason"));
    }

    /// What a preview measured on base samples as they are is another
    /// record than the fold's on repaired ones; without a map no key changes.
    #[test]
    fn base_samples_are_named_with_the_hot_site_map_they_are_repaired_with() {
        let plain = of_base_samples("base a,b".into());
        assert_eq!(plain, "base a,b");
        let one = crate::hot_sites::with_identity("one", || of_base_samples("base a,b".into()));
        let two = crate::hot_sites::with_identity("two", || of_base_samples("base a,b".into()));
        assert!(one != plain && two != plain && one != two);
    }

    fn noise() -> NoiseModel {
        crate::pixel_shift_cmd::tests::synthetic_noise()
    }

    fn model(n: &NoiseModel) -> [f32; 4] {
        let (g1, g2) = (n.plane(CfaPlane::G1), n.plane(CfaPlane::G2));
        [
            g1.gain_dn_per_e,
            g1.read_noise_e * g1.gain_dn_per_e,
            g2.gain_dn_per_e,
            g2.read_noise_e * g2.gain_dn_per_e,
        ]
    }

    #[test]
    fn a_long_stack_keeps_only_the_companions_in_reach() {
        assert_eq!(kept_in_pass(4, 8), 8, "a short stack keeps them all");
        assert_eq!(kept_in_pass(4, 9), 6);
        assert_eq!(kept_in_pass(7, 150), 9, "never fewer than the reach needs");
    }

    /// A pass whose companions are only named (for the shift-wait tests).
    fn a_pass() -> Arc<Pass> {
        Arc::new(Pass {
            paths: Vec::new(),
            placements: Vec::new(),
            first: HashMap::new(),
            uses: HashMap::new(),
            position: HashMap::new(),
            cap: LOADED_KEPT,
            full: PlaneGeometry {
                width: 8,
                height: 8,
            },
            rect: [0, 0, 8, 8],
            carry: false,
        })
    }

    /// `await_shift` on another thread: how long it took, or `None` past
    /// `limit` (the waiting thread is then left to its own deadline).
    fn timed_wait(key: &'static str, limit: std::time::Duration) -> Option<std::time::Duration> {
        let (tx, rx) = std::sync::mpsc::channel();
        std::thread::spawn(move || {
            let t = std::time::Instant::now();
            assert!(await_shift(key).is_none());
            let _ = tx.send(t.elapsed());
        });
        rx.recv_timeout(limit).ok()
    }

    /// X1 second review, the 20 s stop after a lost device (one in seven
    /// in-pass losses): a decoder planning a frame's fusion (`warm`, begun
    /// while the pass ran) reaches the shift wait only after the fold failed
    /// and `end_pass` ran. It took the ended pass's new generation as its
    /// own and waited out `SHIFT_WAIT` (20 s), and the pass could not stop
    /// until it did. Both orders must end at once: the wait held open and
    /// then the pass ended, and the pass ended before the wait began.
    #[test]
    fn a_shift_wait_ends_at_once_with_its_pass_whichever_comes_first() {
        // The pass is one for the process: a render beside it would fuse by it.
        if !crate::test_alone::alone(
            "highlight_fusion::tests::a_shift_wait_ends_at_once_with_its_pass_whichever_comes_first",
        ) {
            return;
        }
        let limit = std::time::Duration::from_secs(3);
        // Held open, then the fold fails.
        *pass().write().unwrap() = Some(a_pass());
        let open = {
            let (tx, rx) = std::sync::mpsc::channel();
            std::thread::spawn(move || {
                let t = std::time::Instant::now();
                assert!(await_shift("x1-review-held-open").is_none());
                let _ = tx.send(t.elapsed());
            });
            std::thread::sleep(std::time::Duration::from_millis(300));
            end_pass();
            rx.recv_timeout(limit).ok()
        };
        assert!(open.is_some(), "a wait held open outlived its pass");
        // The fold failed and the pass ended first; the decoder arrives late.
        *pass().write().unwrap() = Some(a_pass());
        end_pass();
        let late = timed_wait("x1-review-late", limit);
        assert!(
            late.is_some(),
            "a wait begun after its pass ended ran to SHIFT_WAIT"
        );
    }

    /// An unweighted pixel keeps the injected model's variance; a fully
    /// replaced one is the model on the companion's sample times the ratio
    /// squared (one model, no private estimate).
    #[test]
    fn the_variance_is_the_injected_model_on_each_sample() {
        let n = noise();
        let m = model(&n);
        for l in [0.0f32, 40.0, 900.0, 14000.0, 180_000.0] {
            let plain = 0.25 * (n.variance(CfaPlane::G1, l) + n.variance(CfaPlane::G2, l));
            let v0 = fused_variance(l, 0.0, 0.0, m, 20.0, 1.0 / 20.0);
            assert!(
                (v0 - plain).abs() <= 1e-5 * plain.max(1.0),
                "{l}: {v0} {plain}"
            );
            let c = l / 20.0;
            let comp = 0.25 * (n.variance(CfaPlane::G1, c) + n.variance(CfaPlane::G2, c)) * 400.0;
            let v1 = fused_variance(l, 1.0, 1.0, m, 20.0, 1.0 / 20.0);
            assert!((v1 - comp).abs() <= 1e-4 * comp, "{l}: {v1} {comp}");
            // Replaced samples are noisier than a base sample at the same level.
            if l > 100.0 {
                assert!(v1 > v0);
            }
        }
    }

    /// A ladder rung of a smooth textured scene with bright blobs (the
    /// glints), as one mosaic: exposure `e` of the scene, seen shifted by
    /// `shift` photosites, the injected model's noise, pinned at the raw
    /// container's maximum.
    fn rung_frame(e: f32, shift: [f32; 2], seed: u64) -> strehl_raw::Frame {
        scene_frame(e, seed, &|x, y| truth(x - shift[0], y - shift[1]))
    }

    /// [`rung_frame`]'s mosaic of any `scene` (green units at exposure 1).
    fn scene_frame(e: f32, seed: u64, scene: &dyn Fn(f32, f32) -> f32) -> strehl_raw::Frame {
        let (aw, ah) = (416usize, 400usize);
        let (ox, oy) = (8usize, 8usize);
        let (stride, bh) = (aw + 2 * ox, ah + 2 * oy);
        let n = noise();
        let mut s = 0x9E37_79B9_7F4A_7C15u64 ^ seed;
        let mut uniform = move || {
            s ^= s << 13;
            s ^= s >> 7;
            s ^= s << 17;
            ((s >> 11) as f64 + 0.5) / (1u64 << 53) as f64
        };
        let mut data = vec![0u16; stride * bh];
        for by in 0..bh {
            for bx in 0..stride {
                let (ax, ay) = (bx as f32 - ox as f32, by as f32 - oy as f32);
                let c = strehl_core::pixel_shift::cfa_colour(ax as isize, ay as isize);
                let v = e * [0.8, 1.0, 0.6][c] * scene(ax, ay);
                let sigma = n.variance(CfaPlane::G1, v).sqrt();
                let g = (-2.0 * uniform().ln()).sqrt() * (std::f64::consts::TAU * uniform()).cos();
                data[by * stride + bx] = (512.0 + v + sigma * g as f32)
                    .round()
                    .clamp(0.0, f32::from(CONTAINER_MAX_DN))
                    as u16;
            }
        }
        strehl_raw::Frame {
            data,
            stride,
            buffer_height: bh,
            active: strehl_raw::Region {
                x: ox,
                y: oy,
                width: aw,
                height: ah,
            },
            levels: strehl_core::noise::Levels {
                black: 512.0,
                white: 15360.0,
            },
            iso: Some(100.0),
            wb_coeffs: [2.0, 1.0, 1.5, f32::NAN],
            xyz_to_cam_rgbe: [[0.0; 3]; 4],
            color_matrices: Vec::new(),
            camera: "synthetic".into(),
            path: PathBuf::from(format!("rung-{seed}")),
        }
    }

    /// The ladder test's glints: centre and peak.
    const GLINTS: [(f32, f32, f32); 4] = [
        (200.0, 190.0, 40_000.0),
        (120.0, 300.0, 25_000.0),
        (300.0, 110.0, 14_000.0),
        (330.0, 300.0, 6_000.0),
    ];

    /// The ladder test's scene at exposure 1, green: a textured body and
    /// four Gaussian glints up to 16 times its level.
    fn truth(x: f32, y: f32) -> f32 {
        let body = 2500.0
            + 1200.0 * ((x * 0.11).sin() * (y * 0.07).cos())
            + 600.0 * ((x * 0.031 + y * 0.047).sin());
        let glint = |cx: f32, cy: f32, a: f32| {
            let r2 = (x - cx).powi(2) + (y - cy).powi(2);
            a * (-r2 / (2.0 * 4.0f32.powi(2))).exp()
        };
        GLINTS
            .iter()
            .map(|&(cx, cy, a)| glint(cx, cy, a))
            .sum::<f32>()
            + body
    }

    /// Fix round 2, 2026-12-09: report records written by many threads at
    /// once each land as one whole line. Before the fix (`writeln!` on the
    /// file, no lock) this test read interleaved lines.
    #[test]
    fn report_lines_written_together_stay_whole() {
        let dir = std::env::temp_dir().join(format!("strehl-report-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let path = dir.join("highlight-report.jsonl");
        let _ = std::fs::remove_file(&path);
        let (threads, each) = (16usize, 200usize);
        std::thread::scope(|scope| {
            for t in 0..threads {
                let path = &path;
                scope.spawn(move || {
                    for i in 0..each {
                        let filler: Vec<f64> = (0..64).map(|k| (t * 1000 + i + k) as f64).collect();
                        append_report(path, &serde_json::json!({"t": t, "i": i, "filler": filler}));
                    }
                });
            }
        });
        let text = std::fs::read_to_string(&path).unwrap();
        let mut seen = std::collections::HashSet::new();
        for (n, line) in text.lines().enumerate() {
            let v: serde_json::Value = serde_json::from_str(line)
                .unwrap_or_else(|e| panic!("line {} is not one record ({e}): {line:.120}", n + 1));
            assert!(seen.insert((v["t"].as_u64().unwrap(), v["i"].as_u64().unwrap())));
        }
        assert_eq!(seen.len(), threads * each);
        let _ = std::fs::remove_dir_all(&dir);
    }

    /// Fix round 2, evening (the rig's long-base test): a companion a third
    /// of a photosite off and a little softer than its base must not read as
    /// an exposure disagreement, and a wrong ratio or a compressed base must.
    /// The scene: a flat plateau at 0.6 of the pin, and dense bright specks
    /// (sigma 1 px, peaks at 0.73 of the pin) on a darker body. The per-site
    /// hand-over reads the specks' softened cores as several percent low and
    /// fails the gate; the windowed one takes only the plateau. Controls: both
    /// read 1 on a matched pair; the windowed one reads a planted 5 % ratio
    /// error and a 4 % compression of the base at the plateau.
    #[test]
    fn a_soft_or_shifted_companion_is_not_an_exposure_disagreement() {
        let (black, full) = (512.0f32, f32::from(CONTAINER_MAX_DN) - 512.0);
        // `blur` widens the specks (a softer frame), `dx` shifts the scene,
        // `squeeze` scales the plateau (a compressed response).
        let scene = |blur: f32, dx: f32, squeeze: f32| {
            move |x: f32, y: f32| {
                let x = x - dx;
                let soft = |d: f32| 1.0 / (1.0 + (-d / 0.5).exp());
                let plateau = soft(x - 40.0) * soft(200.0 - x) * soft(y - 40.0) * soft(160.0 - y);
                let s2 = 1.0 + blur * blur;
                let (fx, fy) = ((x / 5.0).round() * 5.0, (y / 5.0).round() * 5.0);
                let r2 = (x - fx).powi(2) + (y - fy).powi(2);
                let speck = 1700.0 / s2 * (-r2 / (2.0 * s2)).exp();
                plateau * 2400.0 * squeeze + (1.0 - plateau) * (1200.0 + speck)
            }
        };
        let identity = Similarity {
            a: Cx::new(1.0, 0.0),
            b: Cx::new(0.0, 0.0),
        };
        let maps = [0, 1, 2]
            .map(|_| PointMap::new(identity, identity, (104.0, 100.0)).expect("invertible"));
        let read = |base: &strehl_raw::Frame, comp: &strehl_raw::Frame, k: f64, mode| {
            let v = handover_samples(
                &Assembled::new(base, None),
                &Assembled::new(comp, None),
                &Bright::new_rows(base, None, None),
                &maps,
                k,
                black,
                full,
                mode,
            );
            assert!(v.len() >= 50, "{mode:?}: {} sites", v.len());
            (f64::from(percentile(&v, 0.5)), v.len())
        };
        let base = scene_frame(4.0, 1, &scene(0.0, 0.0, 1.0));
        let matched = scene_frame(1.0, 2, &scene(0.0, 0.0, 1.0));
        let soft = scene_frame(1.0, 3, &scene(1.0, 0.33, 1.0));
        for mode in [HandoverMode::Site, HandoverMode::Window] {
            let (m, sites) = read(&base, &matched, 4.0, mode);
            assert!(
                (m - 1.0).abs() < 0.01,
                "matched, {mode:?}: {m} ({sites} sites)"
            );
        }
        let (site, n_site) = read(&base, &soft, 4.0, HandoverMode::Site);
        assert!(
            site < 1.0 - HANDOVER_LIMIT,
            "the bug: the per-site test fails a sound pair ({site}, {n_site} sites)"
        );
        let (window, n_window) = read(&base, &soft, 4.0, HandoverMode::Window);
        assert!(
            (window - 1.0).abs() < 0.01,
            "windowed: {window} ({n_window} sites)"
        );
        assert!(
            n_window >= MIN_HANDOVER,
            "enough flat sites to gate: {n_window}"
        );
        // A wrong ratio and a compressed base are still read.
        let (wrong, _) = read(&base, &soft, 4.0 * 1.05, HandoverMode::Window);
        assert!((wrong - 1.05).abs() < 0.01, "a 5 % ratio error: {wrong}");
        let squeezed = scene_frame(4.0, 1, &scene(0.0, 0.0, 0.96));
        let (comp, _) = read(&squeezed, &soft, 4.0, HandoverMode::Window);
        assert!(comp > 1.0 + HANDOVER_LIMIT, "a 4 % compressed base: {comp}");
        eprintln!(
            "hand-over: soft companion per site {site:.4} ({n_site} sites), windowed {window:.4} ({n_window}); planted ratio {wrong:.4}, compressed base {comp:.4}"
        );
    }

    /// Survey N13: a shorter rung fused into the longest restores the sites
    /// the longest pinned, at the measured ratio and shift, near the truth;
    /// a site far from any bright one keeps its sample bit for bit; a rung
    /// whose range does not fit a u16 scales the stored companion.
    #[test]
    fn a_shorter_rung_restores_what_the_longest_pinned() {
        let n = noise();
        let shift = [0.4f32, -0.3];
        let e = 1.0f32;
        let long = rung_frame(e, [0.0, 0.0], 1);
        let short = rung_frame(e / 4.0, shift, 2);
        let mut m1 = long.clone();
        let mut group = None;
        let out = fuse_ladder(
            &mut m1,
            &mut group,
            &n,
            vec![RungInput {
                key: "short".into(),
                nominal: Some(4.0),
                frames: Ok((short, None)),
            }],
        );
        assert_eq!(out.refused, None, "{out:?}");
        assert_eq!(out.rungs, 2);
        assert!((out.ratios[0] - 4.0).abs() < 0.04, "{out:?}");
        let d = out.shifts[0];
        assert!(
            (d[0] - 0.4).abs() < 0.1 && (d[1] + 0.3).abs() < 0.1,
            "{out:?}"
        );
        assert_eq!(out.scale, 1.0, "a 4x rung fits a u16");
        assert!(out.replaced > 0);
        let (ox, oy, stride) = (long.active.x, long.active.y, long.stride);
        let pin = CONTAINER_MAX_DN - 2;
        let (mut errs_long, mut errs_fused, mut same, mut far) = (Vec::new(), Vec::new(), 0, 0);
        for y in 0..long.active.height {
            for x in 0..long.active.width {
                let i = (oy + y) * stride + ox + x;
                let c = strehl_core::pixel_shift::cfa_colour(x as isize, y as isize);
                let t = e * [0.8, 1.0, 0.6][c] * truth(x as f32, y as f32);
                let (a, b) = (
                    f32::from(long.data[i]) - 512.0,
                    f32::from(m1.data[i]) - 512.0,
                );
                if long.data[i] >= pin && t < 3.5 * 15_871.0 {
                    errs_long.push(((a - t) / t).abs());
                    errs_fused.push(((b - t) / t).abs());
                }
                let clear = GLINTS
                    .iter()
                    .all(|g| (x as f32 - g.0).hypot(y as f32 - g.1) > 20.0);
                if clear {
                    far += 1;
                    same += usize::from(long.data[i] == m1.data[i]);
                }
            }
        }
        let median = |v: &mut Vec<f32>| {
            v.sort_by(f32::total_cmp);
            v[v.len() / 2]
        };
        assert!(errs_long.len() > 100, "the glints pin the longest rung");
        let (el, ef) = (median(&mut errs_long), median(&mut errs_fused));
        assert!(
            el > 0.15 && ef < 0.03,
            "pinned sites: {el} long, {ef} fused"
        );
        assert_eq!(same, far, "dim sites keep their samples");
        // A rung sixteen times shorter: the stored companion is scaled.
        let mut m1 = long.clone();
        let out = fuse_ladder(
            &mut m1,
            &mut None,
            &n,
            vec![RungInput {
                key: "shortest".into(),
                nominal: Some(16.0),
                frames: Ok((rung_frame(e / 16.0, shift, 3), None)),
            }],
        );
        assert_eq!(out.refused, None, "{out:?}");
        assert!(out.scale > 3.5 && out.scale < 4.5, "{out:?}");
        assert!((out.top * out.scale - out.ratios[0]).abs() < 1e-9);
        let i = (oy + 20) * stride + ox + 20;
        let want = ((f32::from(long.data[i]) - 512.0) / out.scale as f32 + 512.0).round();
        assert_eq!(f32::from(m1.data[i]), want, "an unblended sample scaled");
        // A rung that could not be read ends the ladder.
        let mut m1 = long.clone();
        let out = fuse_ladder(
            &mut m1,
            &mut None,
            &n,
            vec![RungInput {
                key: "lost".into(),
                nominal: Some(4.0),
                frames: Err("it could not be read".into()),
            }],
        );
        assert_eq!(out.rungs, 1);
        assert!(out.refused.is_some());
        assert_eq!(m1.data, long.data, "nothing changed");
    }

    /// A ladder stores its companion divided by its scale, so the fold's
    /// ratio (base per stored unit) is the exposure ratio times that scale:
    /// the fused highlights are right at it, and the log and the report
    /// give the exposure ratio itself (the butterfly of 2026-12-07 logged
    /// 24.2-25.0, its scale times a shutter ratio of 10).
    #[test]
    fn a_ladders_logged_ratio_is_the_companions_own_exposure() {
        let n = noise();
        let (black, full) = (512.0f32, f32::from(CONTAINER_MAX_DN) - 512.0);
        // Base twice the companion's exposure; a rung sixteen times shorter.
        let base = rung_frame(2.0, [0.0, 0.0], 11);
        let mut comp = rung_frame(1.0, [0.0, 0.0], 1);
        let out = fuse_ladder(
            &mut comp,
            &mut None,
            &n,
            vec![RungInput {
                key: "shortest".into(),
                nominal: Some(16.0),
                frames: Ok((rung_frame(1.0 / 16.0, [0.0, 0.0], 3), None)),
            }],
        );
        assert_eq!(out.refused, None, "{out:?}");
        assert!(out.scale > 3.5, "the ladder scaled its companion: {out:?}");
        let identity = Similarity {
            a: Cx::new(1.0, 0.0),
            b: Cx::new(0.0, 0.0),
        };
        let centre = (
            base.active.width as f64 * 0.25,
            base.active.height as f64 * 0.25,
        );
        let maps =
            [0, 1, 2].map(|_| PointMap::new(identity, identity, centre).expect("invertible"));
        let fit = fit_pair(
            &Assembled::new(&base, None),
            &Assembled::new(&comp, None),
            &Bright::new_rows(&base, None, None),
            &maps,
            &n,
            2.0 * out.scale,
            true,
            false,
            black,
            full,
        )
        .expect("the ratio is measured");
        assert!(
            (fit.k / (2.0 * out.scale) - 1.0).abs() < 0.02,
            "the fold's ratio is in stored units: {} against {}",
            fit.k,
            2.0 * out.scale
        );
        let record = Record {
            k: fit.k,
            ceiling: fit.k * out.top,
            ladder: Some(out.clone()),
            fit: Some(fit.clone()),
            sites: 1,
            ..Default::default()
        };
        assert!((record.ratio() - 2.0).abs() < 0.04, "{}", record.ratio());
        // The fused value at the base's pinned sites, at a multiplier:
        // the fold's is right; the exposure ratio applied to the stored
        // samples (a planted mis-scaling) is caught.
        let pin = CONTAINER_MAX_DN - 2;
        let (ox, oy, stride) = (base.active.x, base.active.y, base.stride);
        let error = |k: f64| {
            let mut errs = Vec::new();
            for y in 0..base.active.height {
                for x in 0..base.active.width {
                    let i = (oy + y) * stride + ox + x;
                    let c = strehl_core::pixel_shift::cfa_colour(x as isize, y as isize);
                    let t = 2.0 * [0.8, 1.0, 0.6][c] * truth(x as f32, y as f32);
                    if base.data[i] >= pin && t < 0.9 * 16.0 * 2.0 * full {
                        let fused = k as f32 * (f32::from(comp.data[i]) - black);
                        errs.push(((fused - t) / t).abs());
                    }
                }
            }
            assert!(errs.len() > 100, "the glints pin the base");
            errs.sort_by(f32::total_cmp);
            errs[errs.len() / 2]
        };
        let (right, planted) = (error(record.k), error(record.ratio()));
        assert!(right < 0.03 && planted > 0.5, "{right} {planted}");
        // The log line and its shortest rung.
        let mut stats = Stats::default();
        stats.fused.insert(1, record.clone());
        let line = summary_of(&stats).expect("a fused plane");
        let want = format!("ratio {:.3}-{:.3};", record.ratio(), record.ratio());
        assert!(line.contains(&want), "{want} in {line}");
        let shortest = record.ratio() * out.ratios[0];
        assert!((shortest - 32.0).abs() < 0.7, "{shortest}");
        let want = format!("base to the shortest rung {shortest:.3}-{shortest:.3}");
        assert!(line.contains(&want), "{want} in {line}");
    }

    /// The padded window maxima equal `Bright::max` over each window,
    /// inside the active area, at its edges and far beyond them.
    #[test]
    fn the_window_maxima_are_brights_maxima_everywhere() {
        let (w, h) = (37usize, 29usize);
        let mut seed = 7u64;
        let b: Vec<u16> = (0..w * h)
            .map(|_| {
                seed = seed
                    .wrapping_mul(6364136223846793005)
                    .wrapping_add(1442695040888963407);
                (seed >> 52) as u16
            })
            .collect();
        let bright = Bright {
            w,
            h,
            b,
            tw: 1,
            tiles: Vec::new(),
        };
        for (widen, reach) in [(2usize, 0usize), (4, 2)] {
            let d = Dilated::new(&bright, widen, reach);
            for fy in -14isize..h as isize + 14 {
                for fx in -14isize..w as isize + 14 {
                    let (m, n) = d.at(fx as f64, fy as f64);
                    let (wd, rc) = (widen as isize, reach as isize);
                    let want = bright.max(fx - 1 - wd, fy - 1 - wd, fx + 2 + wd, fy + 2 + wd, true);
                    let near = bright.max(fx - 1 - rc, fy - 1 - rc, fx + 2 + rc, fy + 2 + rc, true);
                    assert_eq!((m, n), (want, near), "{fx},{fy} widen {widen}");
                }
            }
        }
    }

    /// Lane qf-pinned-auto: `auto` parses; its choice turns on at one
    /// clipped photosite, as a pure function of the count, so every fold
    /// and pass that plans a frame decides it alike.
    #[test]
    fn auto_takes_lift_from_one_clipped_photosite() {
        assert_eq!(parse_pinned_hue(Some("auto")), Ok(PinnedHue::Auto));
        assert_eq!(AUTO_MIN_CLIPPED, 1);
        assert_eq!(auto_choice(0), PinnedHue::Off, "nothing pinned: off");
        assert_eq!(
            auto_choice(1),
            PinnedHue::Lift,
            "the ladder capture's lone photosite: lift"
        );
        assert_eq!(auto_choice(2), PinnedHue::Lift);
        assert_eq!(auto_choice(32_903), PinnedHue::Lift);
    }

    /// Lane qf-pinned-auto: the frame's choice, as `plan_for` makes it for
    /// the CPU fold, the device's fold and the CPU consumers alike (it takes
    /// no mode): the preview blends as off whatever the setting; `off` and
    /// `lift` ignore the count; `auto` follows it at the threshold.
    #[test]
    fn a_frames_choice_is_the_setting_the_pass_and_the_count_alone() {
        use PinnedHue::{Auto, Lift, Off};
        for n in [0, 1, 2, 255, 256, 15_019] {
            for s in [Off, Lift, Auto] {
                assert_eq!(frame_choice(s, true, n), Off, "the preview, {s:?} {n}");
            }
            assert_eq!(frame_choice(Off, false, n), Off);
            assert_eq!(frame_choice(Lift, false, n), Lift);
        }
        assert_eq!(frame_choice(Auto, false, 0), Off);
        assert_eq!(frame_choice(Auto, false, 1), Lift);
        assert_eq!(frame_choice(Auto, false, 255), Lift);
        assert_eq!(frame_choice(Auto, false, 15_019), Lift);
    }

    /// Lane qf-pinned-auto: the clipped count reads the active area at the
    /// companion's own pin; a planted frame turns `auto` on and off at the
    /// threshold, and the padding outside the active area does not count.
    #[test]
    fn clipped_photosites_count_the_active_area_at_the_companions_pin() {
        let dark = |x: f32, y: f32| {
            let _ = (x, y);
            100.0
        };
        let mut f = scene_frame(1.0, 7, &dark);
        assert_eq!(clipped_photosites(&f), 0);
        let black = f.levels.black;
        let full = f32::from(CONTAINER_MAX_DN) - black;
        let (_, _, pin) = ramp_levels(full);
        let at = (black + pin).ceil() as u16;
        let under = at - 2;
        let (ax, ay, w) = (f.active.x, f.active.y, f.active.width);
        let plant = |f: &mut strehl_raw::Frame, n: usize, v: u16| {
            for i in 0..n {
                let (x, y) = (ax + i % w, ay + i / w);
                f.data[y * f.stride + x] = v;
            }
        };
        // No photosite at the pin: the off path.
        assert_eq!(auto_choice(clipped_photosites(&f)), PinnedHue::Off);
        // One photosite at the pin: lift.
        plant(&mut f, 1, at);
        assert_eq!(clipped_photosites(&f), 1);
        assert_eq!(auto_choice(clipped_photosites(&f)), PinnedHue::Lift);
        plant(&mut f, 300, at);
        assert_eq!(clipped_photosites(&f), 300);
        // Just under the pin does not count: still the off path.
        let mut g = scene_frame(1.0, 7, &dark);
        plant(&mut g, 1000, under);
        assert_eq!(clipped_photosites(&g), 0);
        assert_eq!(auto_choice(clipped_photosites(&g)), PinnedHue::Off);
        // Clipped samples in the padding outside the active area do not
        // count either.
        let mut h = scene_frame(1.0, 7, &dark);
        for x in 0..f.active.x {
            for y in 0..h.buffer_height {
                let i = y * h.stride + x;
                h.data[i] = CONTAINER_MAX_DN;
            }
        }
        assert_eq!(clipped_photosites(&h), 0);
    }

    /// Hunt log Q63: `auto` counts every member of the group the gather
    /// assembles, so a glint pinned only in member 2, 3 or 4 takes the lift
    /// path; a group with no member at the pin stays on the off path.
    #[test]
    fn the_auto_count_reads_every_member_of_a_four_shot_group() {
        let dark = |x: f32, y: f32| {
            let _ = (x, y);
            100.0
        };
        let frame = || scene_frame(1.0, 7, &dark);
        let group = |members: [strehl_raw::Frame; 3]| MeasuredGroup {
            members,
            offsets: [(0, 0); 4],
            gains: [1.0; 4],
            residuals: None,
            keep: true,
            noise_scales: None,
        };
        let m1 = frame();
        let black = m1.levels.black;
        let (_, _, pin) = ramp_levels(f32::from(CONTAINER_MAX_DN) - black);
        let at = (black + pin).ceil() as u16;
        let plant = |f: &mut strehl_raw::Frame, n: usize| {
            let (ax, ay, w) = (f.active.x, f.active.y, f.active.width);
            for i in 0..n {
                f.data[(ay + i / w) * f.stride + ax + i % w] = at;
            }
        };
        // The control: no member at the pin, the off path.
        let none = group([frame(), frame(), frame()]);
        assert_eq!(group_clipped_photosites(&m1, Some(&none)), 0);
        // Pinned in one member other than member 1 only.
        for k in 0..3 {
            let mut members = [frame(), frame(), frame()];
            plant(&mut members[k], 2);
            let g = group(members);
            assert_eq!(clipped_photosites(&m1), 0, "member 1 holds none");
            assert_eq!(
                group_clipped_photosites(&m1, Some(&g)),
                2,
                "member {} pinned alone",
                k + 2
            );
            assert_eq!(
                auto_choice(group_clipped_photosites(&m1, Some(&g))),
                PinnedHue::Lift
            );
        }
        // Every member counts; a demoted group (member 1 alone) counts it.
        let mut m1p = frame();
        plant(&mut m1p, 1);
        let mut members = [frame(), frame(), frame()];
        plant(&mut members[0], 3);
        plant(&mut members[2], 5);
        assert_eq!(group_clipped_photosites(&m1p, Some(&group(members))), 9);
        assert_eq!(group_clipped_photosites(&m1p, None), 1);
    }

    /// Lane qf-pinned: the switch reads off, lift, or fails.
    #[test]
    fn the_pinned_hue_switch_is_off_unless_lift_and_refuses_anything_else() {
        assert_eq!(
            parse_pinned_hue(None),
            Ok(PinnedHue::Auto),
            "the default is auto"
        );
        assert_eq!(parse_pinned_hue(Some("")), Ok(PinnedHue::Auto));
        assert_eq!(parse_pinned_hue(Some("off")), Ok(PinnedHue::Off));
        assert_eq!(parse_pinned_hue(Some(" lift ")), Ok(PinnedHue::Lift));
        assert!(
            parse_pinned_hue(Some("white")).is_err(),
            "the first build's value is gone"
        );
        assert!(parse_pinned_hue(Some("Lift")).is_err());
        assert_eq!(PinnedHue::default(), PinnedHue::Auto);
    }

    /// Each photosite group is one site's three colours, the same
    /// photosite in every plane of it ([`fold_sites`]).
    #[test]
    fn a_pinned_group_is_one_photosites_three_colours() {
        let sites = fold_sites(true);
        for p in 0..sites.len() {
            let g = pinned_group(p, true);
            assert!(g.contains(&p), "plane {p} in its own group");
            let (dx, dy, _) = sites[p];
            let mut colours: Vec<usize> = g
                .iter()
                .map(|&q| {
                    assert_eq!((sites[q].0, sites[q].1), (dx, dy), "plane {q} beside {p}");
                    sites[q].2
                })
                .collect();
            colours.sort_unstable();
            assert_eq!(colours, vec![0, 1, 2], "plane {p}'s group");
        }
        for p in 0..4 {
            assert_eq!(pinned_group(p, false), &[0, 1, 2, 3]);
        }
    }

    /// Lane qf-pinned: a plane counts as still clipped from 256 samples near
    /// the companion's own pin; the words name the planes.
    #[test]
    fn still_clipped_planes_count_from_256_samples_and_are_named() {
        let mut s = Stats::default();
        assert_eq!(still_clipped(&s), None);
        let put = |s: &mut Stats, plane: u64, n: usize| {
            s.fused.insert(
                plane,
                Record {
                    companion_pinned: n,
                    ..Default::default()
                },
            );
        };
        // A handful of photosites in a few frames (the ladder capture: 6
        // samples in a whole stack) says nothing, nor do 255 on one plane.
        put(&mut s, 3, 4);
        put(&mut s, 9, 2);
        put(&mut s, 12, 255);
        assert_eq!(still_clipped(&s), None);
        put(&mut s, 40, 256);
        assert_eq!(
            still_clipped(&s),
            Some(StillClipped {
                planes: 1,
                first: 40,
                last: 40
            })
        );
        assert_eq!(
            still_clipped_words(still_clipped(&s).unwrap(), None),
            "highlights still clipped in the shortest exposure on plane 40; colour there is not true"
        );
        put(&mut s, 4, 32_903);
        put(&mut s, 137, 14_674);
        let c = still_clipped(&s).unwrap();
        assert_eq!((c.planes, c.first, c.last), (3, 4, 137));
        assert_eq!(
            still_clipped_words(c, None),
            "highlights still clipped in the shortest exposure on 3 planes (4 to 137); colour there is \
             not true"
        );
        assert!(
            still_clipped_words(c, Some("lift"))
                .ends_with("not true (clipped colours lifted, STREHL_HIGHLIGHT_PINNED_HUE=lift)")
        );
        assert!(
            still_clipped_words(c, Some("auto"))
                .ends_with("not true (clipped colours lifted, STREHL_HIGHLIGHT_PINNED_HUE=auto)")
        );
    }

    /// Hunt log Q64: the highlights line names the setting in force. With
    /// the variable unset (this test binary's case) that is `auto`, and a
    /// still-clipped plane that took the lift path must not read `=lift`.
    #[test]
    fn the_highlights_line_names_the_pinned_hue_setting_in_force() {
        let setting = pinned_hue().expect("the test binary runs with a valid setting");
        let mut s = Stats::default();
        s.fused.insert(
            40,
            Record {
                companion_pinned: 300,
                auto: Some((true, 300)),
                ..Default::default()
            },
        );
        let line = summary_of(&s).expect("a fused plane gives a line");
        let named = match setting {
            PinnedHue::Auto => "auto",
            PinnedHue::Lift => "lift",
            PinnedHue::Off => return,
        };
        assert!(
            line.contains(&format!(
                "(clipped colours lifted, STREHL_HIGHLIGHT_PINNED_HUE={named})"
            )),
            "{line}"
        );
        if setting == PinnedHue::Auto {
            assert!(!line.contains("STREHL_HIGHLIGHT_PINNED_HUE=lift"), "{line}");
        }
    }

    /// `lift` on raw samples of one photosite with the A7CR's balance.
    fn lifted(raw: [f32; 3], gain: [f32; 3], cp: f32) -> [f32; 3] {
        let m = pinned_largest((0..3).map(|c| (raw[c], gain[c])), LIFT_OWN * cp);
        std::array::from_fn(|c| pinned_lift(raw[c], 1.0 / gain[c], m, cp))
    }

    /// log2 R/G and log2 B/G once white-balanced.
    fn hue(raw: [f32; 3], gain: [f32; 3]) -> [f32; 2] {
        let b: [f32; 3] = std::array::from_fn(|c| raw[c] * gain[c]);
        [(b[0] / b[1]).log2(), (b[2] / b[1]).log2()]
    }

    /// The 12-05 case is lifted towards neutral; saturated glints that clip
    /// in every rung keep their hue (where the first build's `white` drew
    /// them grey); nothing unclipped moves and nothing is lowered.
    #[test]
    fn lift_raises_only_clipped_colours_and_keeps_saturated_glints() {
        let full = 16383.0f32 - 512.0;
        let (_, _, cp) = ramp_levels(full);
        let gain = [2.6f32, 1.0, 1.6];
        // The green-gold scarab of 2026-12-05: green pinned in the shortest
        // rung, red and blue true, violet once balanced (log2 R/G +0.23,
        // B/G +0.40 as the review read the RAW frames).
        let scarab = [
            0.995 * full * 2f32.powf(0.23) / 2.6,
            0.995 * full,
            0.995 * full * 2f32.powf(0.40) / 1.6,
        ];
        let h0 = hue(scarab, gain);
        assert!((h0[0] - 0.23).abs() < 1e-4 && (h0[1] - 0.40).abs() < 1e-4);
        let out = lifted(scarab, gain, cp);
        assert_eq!(
            [out[0], out[2]],
            [scarab[0], scarab[2]],
            "red and blue keep their samples"
        );
        assert!(out[1] > scarab[1], "green is raised");
        let h = hue(out, gain);
        assert!(
            h[1].abs() < 1e-4,
            "green raised to blue's balanced level: {h:?}"
        );
        assert!((h[0] - (0.23 - 0.40)).abs() < 1e-4, "{h:?}");
        // A blue structural glint whose blue clips in every rung (true log2
        // B/G about +1.74; the review's case): unchanged, blue is already the
        // largest and red and green are under the share.
        let blue = [0.10 * full, 0.30 * full, 0.995 * full];
        assert_eq!(lifted(blue, gain, cp), blue);
        // A saturated green glint: unchanged.
        let green = [0.08 * full, 0.995 * full, 0.20 * full];
        assert_eq!(lifted(green, gain, cp), green);
        // A violet glint with red and blue over the pin: no colour under the
        // share is brighter than either, so neither rises: it keeps off's
        // violet.
        let violet = [0.99 * full, 0.30 * full, 0.995 * full];
        assert_eq!(lifted(violet, gain, cp), violet);
        // A real violet glint with nothing clipped: unchanged.
        let real = [0.36 * full, 0.30 * full, 0.59 * full];
        assert_eq!(lifted(real, gain, cp), real);
        // Just under the companion's pin: nothing triggers.
        let near = [0.3 * full, cp - 1.0, 0.95 * full];
        assert_eq!(lifted(near, gain, cp), near);
        // The re-review's four cases (section 1): a second bright colour of a
        // saturated glint is not raised to the clipped first. A red-orange
        // glint, red and green clipped (the first lift drew it yellow, green
        // x 1.8): unchanged.
        let orange2 = [full, full, 0.10 * full];
        assert_eq!(lifted(orange2, gain, cp), orange2);
        // A deep blue glint, blue and green clipped (first lift: cyan, green
        // x 2.6): unchanged.
        let blue2 = [0.05 * full, full, full];
        assert_eq!(lifted(blue2, gain, cp), blue2);
        // An orange glint, red clipped, green a true reading at 0.93 of the
        // pin (first lift: yellow): unchanged.
        let orange = [full, 0.93 * cp, 0.05 * full];
        assert_eq!(lifted(orange, gain, cp), orange);
        // A blue glint, blue clipped, green true at 0.92 of the pin (first
        // lift: cyan-white): unchanged.
        let blue1 = [0.03 * full, 0.92 * cp, full];
        assert_eq!(lifted(blue1, gain, cp), blue1);
        // Every colour clipped: no unclipped level, so each rises to the
        // largest balanced level and the site is white (as the first lift).
        let all = [full, 0.99 * full, 0.985 * full];
        let out = lifted(all, gain, cp);
        let h = hue(out, gain);
        assert!(
            h[0].abs() < 1e-5 && h[1].abs() < 1e-5,
            "{out:?} not white: {h:?}"
        );
        // The 12-05 scarab's brightest sites, green and blue clipped and red
        // true: both rise to red's balanced level where it is higher.
        let gb = [0.62 * full, full, 0.98 * full];
        let out = lifted(gb, gain, cp);
        assert_eq!(out[0], gb[0]);
        assert!(
            (out[1] * gain[1] - gb[0] * gain[0]).abs() <= 1e-3,
            "{out:?}"
        );
        assert_eq!(out[2], (gb[0] * gain[0] * (1.0 / gain[2])).max(gb[2]));
        // The share's edge: red at the share counts as clipped (no level from
        // it, green keeps its sample); red just under it is an unclipped
        // reading whose balanced level raises green.
        let share = LIFT_OWN * cp;
        let at = [share, cp, 0.1 * full];
        assert_eq!(lifted(at, gain, cp), at);
        let under = [share - 1.0, cp, 0.1 * full];
        let out = lifted(under, gain, cp);
        assert_eq!(out[1], (share - 1.0) * 2.6);
        assert_eq!([out[0], out[2]], [under[0], under[2]]);
        // Never lowered: each output at least its input.
        for raw in [
            scarab, blue, green, violet, real, near, orange2, blue2, orange, blue1, all, gb,
        ] {
            let out = lifted(raw, gain, cp);
            assert!((0..3).all(|c| out[c] >= raw[c]), "{raw:?} -> {out:?}");
        }
        // No sample at all: nothing to take.
        assert_eq!(
            pinned_largest(std::iter::empty(), share),
            [f32::NEG_INFINITY, f32::NEG_INFINITY, LIFT_NONE]
        );
    }

    #[test]
    fn the_ramp_switches_between_three_quarters_and_nine_tenths_of_the_pin() {
        let (black, full) = (512.0f32, 16383.0 - 512.0);
        let at = |f: f32| ramp((black + f * full) as u16, black, full);
        assert_eq!(at(0.5), 0.0);
        assert_eq!(at(0.74), 0.0);
        assert!(at(0.8) > 0.0 && at(0.8) < 1.0);
        assert_eq!(at(0.91), 1.0);
        assert_eq!(ramp(16383, black, full), 1.0);
    }

    /// The checker's pin count: quads with any photosite at 0.9 of the pin,
    /// inside the subject only when one is given.
    #[test]
    fn pinned_sites_count_quads_inside_the_subject() {
        let mut f = crate::pixel_shift_cmd::tests::synthetic_group([(0, 0); 4], [1.0; 4])
            .into_iter()
            .next()
            .unwrap();
        let (ax, ay, s) = (f.active.x, f.active.y, f.stride);
        // Three quads near the pin: two in the left half, one in the right.
        for (x, y) in [(10usize, 10usize), (21, 30), (250, 100)] {
            f.data[(ay + y) * s + ax + x] = 16383;
        }
        f.data[(ay + 50) * s + ax + 50] = 14000; // below 0.9 of the pin
        assert_eq!(pinned_sites(&f, None), 3);
        let left: Vec<strehl_core::subject::Ring> =
            vec![vec![[0.0, 0.0], [0.5, 0.0], [0.5, 1.0], [0.0, 1.0]]];
        assert_eq!(pinned_sites(&f, Some(&left)), 2);
    }

    /// A lone frame reads its own colour where it has it and its
    /// neighbours' otherwise.
    #[test]
    fn a_lone_frame_reads_each_colour_from_its_own_photosites() {
        let f = crate::pixel_shift_cmd::tests::synthetic_group([(0, 0); 4], [1.0; 4])
            .into_iter()
            .next()
            .unwrap();
        let a = Assembled::new(&f, None);
        let raw = |x: usize, y: usize| {
            f32::from(f.data[(f.active.y + y) * f.stride + f.active.x + x]) - 512.0
        };
        // (10, 10) is red: its own red, green from its four neighbours.
        assert_eq!(a.sample(0, 10, 10), raw(10, 10));
        let g = (raw(9, 10) + raw(11, 10) + raw(10, 9) + raw(10, 11)) / 4.0;
        assert!((a.sample(1, 10, 10) - g).abs() < 1e-3);
        // (11, 11) is blue: red from the four diagonals.
        let r = (raw(10, 10) + raw(12, 10) + raw(10, 12) + raw(12, 12)) / 4.0;
        assert!((a.sample(0, 11, 11) - r).abs() < 1e-3);
    }

    fn noise_buffer(n: usize, mut seed: u64) -> Vec<u16> {
        (0..n)
            .map(|_| {
                seed = seed
                    .wrapping_mul(6364136223846793005)
                    .wrapping_add(1442695040888963407);
                (seed >> 50) as u16
            })
            .collect()
    }

    /// The row-wise brightness is the per-sample definition: each photosite
    /// the largest of the members' samples inside the buffer (0 if none),
    /// and each tile the largest of its photosites, for members shifted out
    /// of the buffer on every side; over chosen tile rows it is the same
    /// there.
    #[test]
    fn the_brightness_is_the_largest_sample_inside_the_buffer() {
        let mut f = crate::pixel_shift_cmd::tests::synthetic_group([(0, 0); 4], [1.0; 4])
            .into_iter()
            .next()
            .unwrap();
        let n = f.stride * f.buffer_height;
        f.data = noise_buffer(n, 3);
        let members: Vec<Vec<u16>> = (0..3).map(|k| noise_buffer(n, 11 + k)).collect();
        let (ax, ay) = (f.active.x as isize, f.active.y as isize);
        let (w, h) = (f.active.width, f.active.height);
        let (stride, bh) = (f.stride as isize, f.buffer_height as isize);
        // Offsets reaching past the buffer's left, right, top and bottom.
        let offsets = [(0, 0), (-ax - 3, 2), (stride, -ay - 1), (1, bh)];
        let sources: [&[u16]; 4] = [&f.data, &members[0], &members[1], &members[2]];
        for offsets in [
            &offsets[..],
            &[(0, 0), (1, 0), (0, 1), (1, 1)][..],
            &[(0, 0)][..],
        ] {
            let k = offsets.len();
            let b = Bright::of(&f, &sources[..k], offsets, None);
            let naive = |x: usize, y: usize| {
                let mut m = 0u16;
                for (src, &(ox, oy)) in sources[..k].iter().zip(offsets) {
                    let bx = ax + x as isize + ox;
                    let by = ay + y as isize + oy;
                    if bx >= 0 && by >= 0 && bx < stride && by < bh {
                        m = m.max(src[(by * stride + bx) as usize]);
                    }
                }
                m
            };
            for y in 0..h {
                for x in 0..w {
                    assert_eq!(b.b[y * w + x], naive(x, y), "{x},{y} {offsets:?}");
                }
            }
            for ty in 0..h.div_ceil(TILE) {
                for tx in 0..w.div_ceil(TILE) {
                    let mut m = 0u16;
                    for y in ty * TILE..((ty + 1) * TILE).min(h) {
                        for x in tx * TILE..((tx + 1) * TILE).min(w) {
                            m = m.max(b.b[y * w + x]);
                        }
                    }
                    assert_eq!(b.tiles[ty * b.tw + tx], m, "tile {tx},{ty}");
                }
            }
            let rows: Vec<bool> = (0..h.div_ceil(TILE)).map(|t| t % 3 == 1).collect();
            let some = Bright::of(&f, &sources[..k], offsets, Some(&rows));
            for y in (0..h).filter(|y| rows[y / TILE]) {
                assert_eq!(some.b[y * w..(y + 1) * w], b.b[y * w..(y + 1) * w]);
                let t = y / TILE;
                assert_eq!(
                    some.tiles[t * b.tw..(t + 1) * b.tw],
                    b.tiles[t * b.tw..(t + 1) * b.tw]
                );
            }
        }
    }

    /// Built over chosen rows, the window maxima equal the whole map's
    /// there, given the photosite rows those rows' windows read.
    #[test]
    fn window_maxima_over_chosen_rows_are_the_whole_maps() {
        let (w, h) = (53usize, 61usize);
        let mut b = Bright {
            w,
            h,
            b: noise_buffer(w * h, 5),
            tw: 1,
            tiles: Vec::new(),
        };
        for (widen, reach) in [(2usize, 0usize), (4, 2)] {
            let whole = Dilated::new(&b, widen, reach);
            let ph = h + 2 * dilated_pad(widen);
            let rows: Vec<bool> = (0..ph).map(|i| (i / 5) % 3 == 0 || i == ph - 1).collect();
            // Only the rows the chosen rows read are kept in the source.
            let keep = Dilated::bright_rows(&rows, h, widen);
            let mut thin = b.b.clone();
            for (y, k) in keep.iter().enumerate() {
                if !k {
                    thin[y * w..(y + 1) * w].fill(u16::MAX);
                }
            }
            std::mem::swap(&mut b.b, &mut thin);
            let some = Dilated::new_rows(&b, widen, reach, Some(&rows));
            std::mem::swap(&mut b.b, &mut thin);
            for (i, _) in rows.iter().enumerate().filter(|(_, r)| **r) {
                let row = i * whole.pw..(i + 1) * whole.pw;
                assert_eq!(some.wide[row.clone()], whole.wide[row.clone()], "row {i}");
                assert_eq!(some.narrow[row.clone()], whole.narrow[row], "row {i}");
            }
        }
    }

    /// The ladder's run rescale writes what its per-sample arithmetic
    /// writes, for every raw code, at storage scales from just over one to
    /// sixteen and blacks from none to 2048 (plan lane, round of
    /// 2026-12-08).
    #[test]
    fn rescale_run_is_the_per_sample_rescale() {
        let all: Vec<u16> = (0..=u16::MAX).collect();
        for black in [0.0f32, 0.5, 512.0, 1024.0, 2048.0] {
            for scale in [
                1.000_000_1f64,
                1.000_1,
                1.5,
                2.462_504_854_599_305,
                2.468_093_674_544_923_6,
                4.0,
                16.0,
                101.3,
            ] {
                let inv = (1.0 / scale) as f32;
                let mut run = all.clone();
                rescale_run(&mut run, black, inv);
                for (&raw, &got) in all.iter().zip(&run) {
                    let mut v = f32::from(raw) - black;
                    v *= inv;
                    let want = (v + black).round().clamp(0.0, STORE_MAX) as u16;
                    assert_eq!(got, want, "{raw} {black} {scale}");
                }
            }
        }
    }

    /// A group's three colours at once are its three samples, bit for bit,
    /// and the parity table is `site_members` everywhere, edges included.
    #[test]
    fn sample3_is_three_samples() {
        let f = rung_frame(1.0, [0.0, 0.0], 7);
        for offsets in [
            [(0isize, 0isize), (1, 0), (0, 1), (1, 1)],
            [(0, 0), (-1, 0), (0, -1), (1, 1)],
            [(0, 0), (1, 2), (-2, 1), (3, 3)],
        ] {
            let group = MeasuredGroup {
                members: [
                    rung_frame(1.0, [0.3, 0.0], 8),
                    rung_frame(1.0, [0.0, 0.3], 9),
                    rung_frame(1.0, [0.3, 0.3], 10),
                ],
                offsets,
                gains: [1.0, 1.01, 0.99, 1.02],
                residuals: None,
                keep: true,
                noise_scales: None,
            };
            for g in [Some(&group), None] {
                let a = Assembled::new(&f, g);
                for y in -3..f.active.height as isize + 3 {
                    for x in (-3..f.active.width as isize + 3).step_by(5) {
                        let three = a.sample3(x, y);
                        for (c, v) in three.iter().enumerate() {
                            assert_eq!(v.to_bits(), a.sample(c, x, y).to_bits());
                        }
                        if x >= 0 && y >= 0 {
                            assert_eq!(
                                a.members_at[((y & 1) * 2 + (x & 1)) as usize],
                                strehl_core::pixel_shift::site_members(&a.offsets, x, y)
                            );
                        }
                    }
                }
            }
        }
    }

    /// A ladder fused with the plan journal, first measuring and keeping its
    /// rung's pair, then reading it, writes the same samples and outcome as
    /// without it; a changed identity reads nothing.
    #[test]
    fn a_journaled_ladder_is_the_measured_ladder() {
        let n = noise();
        let long = rung_frame(1.0, [0.0, 0.0], 11);
        let short = rung_frame(1.0 / 16.0, [0.4, -0.3], 12);
        let rung = |f: &strehl_raw::Frame| {
            vec![RungInput {
                key: "short".into(),
                nominal: Some(16.0),
                frames: Ok((f.clone(), None)),
            }]
        };
        let dir =
            std::env::temp_dir().join(format!("strehl-plan-ladder-test-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        let journal = PlanJournal::at(dir.join("j.jsonl"));
        let run = |plan: Option<(&PlanJournal, String)>| {
            let mut m1 = long.clone();
            let out = fuse_ladder_planned(&mut m1, &mut None, &n, rung(&short), plan);
            (m1.data, format!("{out:?}"))
        };
        let plain = run(None);
        let first = run(Some((&journal, "id".into())));
        assert_eq!(journal.counts(), (0, 1, journal.counts().2));
        let again = PlanJournal::at(dir.join("j.jsonl"));
        let second = run(Some((&again, "id".into())));
        assert_eq!(again.counts().0, 1, "the kept pair was read");
        assert!(
            plain == first && first == second,
            "the journal changes nothing"
        );
        let _ = run(Some((&again, "another".into())));
        assert_eq!(
            again.counts(),
            (1, 1, again.counts().2),
            "another identity is measured"
        );
        let _ = std::fs::remove_dir_all(&dir);
    }

    /// Kept fits, shifts and notes come back exactly.
    fn fit_with(cells: usize, handover: Option<(f64, f64, usize)>) -> PairFit {
        PairFit {
            k: 10.0,
            start: 10.0,
            commanded: true,
            correction_ev: 0.0,
            cells,
            split: Some(0.001),
            handover,
        }
    }

    /// Fix round 2 (M1): the gate tests the hand-over median only with at
    /// least 400 sites and a companion of its own plane (or a commanded
    /// ratio); M1's planes outside 1 +- 0.03 had 57 to 175 sites, three
    /// borrowed. The summary now says which planes were gated and names
    /// those outside the limit it did not gate.
    #[test]
    fn the_summary_says_which_hand_overs_were_gated() {
        assert!(handover_gated(20_000, 400, false));
        assert!(!handover_gated(20_000, 399, false));
        assert!(!handover_gated(20_000, 5000, true));
        assert!(handover_gated(0, 5000, true));
        let mut s = Stats::default();
        let record = |cells, h, borrowed| Record {
            k: 10.0,
            ceiling: 10.0,
            fit: Some(fit_with(cells, h)),
            sites: 100,
            borrowed,
            ..Default::default()
        };
        s.fused
            .insert(9, record(24_593, Some((0.991, 0.02, 65)), false));
        s.fused
            .insert(10, record(25_412, Some((0.944, 0.05, 112)), true));
        s.fused
            .insert(11, record(25_872, Some((0.996, 0.07, 900)), false));
        s.fused
            .insert(12, record(25_849, Some((1.050, 0.04, 2000)), true));
        let line = summary_of(&s).unwrap();
        assert!(
            line.contains(
                "gated by 1 +- 0.03 on 1, only reported on 3: 2 with fewer than 400 sites, 1 \
                 borrowed with a measured ratio; outside the limit, not gated: plane 10 0.944 \
                 (112 sites, borrowed), plane 12 1.050 (2000 sites, borrowed)"
            ),
            "{line}"
        );
        // Every plane gated: the line as before.
        let mut all = Stats::default();
        all.fused
            .insert(11, record(25_872, Some((0.996, 0.07, 900)), false));
        let line = summary_of(&all).unwrap();
        assert!(
            line.contains("hand-over median 0.9960 (planes 0.9960-0.9960);"),
            "{line}"
        );
    }

    /// Fix round 2 (E1): the fused data's ceilings, base first, each the
    /// smallest over the frames that replaced sites; only the base when a
    /// plane was left on the base exposure alone or nothing was replaced.
    #[test]
    fn the_fused_ceilings_step_through_the_ladder() {
        let ladder = |ratio: f64, rungs: &[f64], sites| {
            let top: f64 = rungs.iter().product();
            Record {
                k: ratio,
                ceiling: ratio * top,
                sites,
                ladder: (!rungs.is_empty()).then(|| LadderOutcome {
                    rungs: rungs.len() + 1,
                    scale: 1.0,
                    top,
                    ratios: rungs.to_vec(),
                    ..Default::default()
                }),
                ..Default::default()
            }
        };
        let mut s = Stats::default();
        assert_eq!(ceilings_of(&s), vec![1.0]);
        s.fused.insert(1, ladder(4.004, &[16.06], 10));
        s.fused.insert(2, ladder(4.039, &[15.958], 10));
        s.fused.insert(3, ladder(3.0, &[], 0));
        let c = ceilings_of(&s);
        assert_eq!(c.len(), 3, "{c:?}");
        assert_eq!(c[0], 1.0);
        assert!((c[1] - 4.004).abs() < 1e-6, "{c:?}");
        assert!((f64::from(c[2]) - (4.004f64 * 16.06).min(4.039 * 15.958)).abs() < 1e-3);
        // A plane whose ladder stopped at its first rung bounds the last.
        s.fused.insert(4, ladder(4.01, &[], 10));
        assert_eq!(ceilings_of(&s), vec![1.0, 4.004f32, 4.01]);
        s.refused.insert(5, "its exposure ratio was refused".into());
        assert_eq!(ceilings_of(&s), vec![1.0]);
    }

    #[test]
    fn plan_values_round_trip_exactly() {
        let fit = PairFit {
            k: 10.0 / 3.0,
            start: 10.0,
            commanded: true,
            correction_ev: (1.0f64 / 3.0).log2(),
            cells: 1234,
            split: Some(0.1 + 0.2),
            handover: Some((0.9963, 1e-3 / 7.0, 5000)),
        };
        let back = fit_from_json(&fit_json(&Ok(fit.clone()))).unwrap().unwrap();
        assert_eq!(format!("{back:?}"), format!("{fit:?}"));
        assert_eq!(back.k.to_bits(), fit.k.to_bits());
        let bare = PairFit {
            split: None,
            handover: None,
            ..fit
        };
        let back = fit_from_json(&fit_json(&Ok(bare.clone())))
            .unwrap()
            .unwrap();
        assert_eq!(format!("{back:?}"), format!("{bare:?}"));
        let why = "refused: \"quoted\"";
        assert_eq!(
            fit_from_json(&fit_json(&Err(why.into())))
                .unwrap()
                .unwrap_err(),
            why
        );
        let note = Some(ShiftNote {
            line: "highlights      : x: structure 0.12".into(),
            zero: true,
        });
        let (d, n) = shift_from_json(&shift_json(&Ok([0.1 + 0.2, -1.0 / 3.0]), &note)).unwrap();
        assert_eq!(
            d.unwrap().map(f64::to_bits),
            [0.1f64 + 0.2, -1.0 / 3.0].map(f64::to_bits)
        );
        assert_eq!(format!("{n:?}"), format!("{note:?}"));
        let (pair, n) = rung_from_json(&rung_json(&Ok((10.1, [0.25, -0.5])), &None)).unwrap();
        assert_eq!(pair.unwrap(), (10.1, [0.25, -0.5]));
        assert!(n.is_none());
    }

    #[test]
    fn spans_intersect_as_column_sets() {
        let a = [(0, 10), (20, 30), (40, 50)];
        let b = [(5, 25), (28, 45), (50, 60)];
        assert_eq!(
            intersect_spans(&a, &b),
            vec![(5, 10), (20, 25), (28, 30), (40, 45)]
        );
        assert_eq!(intersect_spans(&a, &[]), vec![]);
        assert_eq!(intersect_spans(&[(0, 8)], &[(0, 4), (4, 8)]), vec![(0, 8)]);
    }

    /// Every pull of a wanted band's sites lands on a marked row of the
    /// window maxima, and every photosite row a marked row's window or the
    /// blend's span test reads lies in a marked tile row.
    #[test]
    fn a_partial_consumers_rows_cover_every_pull() {
        let frame = crate::pixel_shift_cmd::tests::synthetic_group([(0, 0); 4], [1.0; 4])
            .into_iter()
            .next()
            .unwrap();
        let h = frame.active.height;
        let full = PlaneGeometry {
            width: frame.active.width / 2,
            height: h / 2,
        };
        let band_rows = crate::align_cmd::BAND_ROWS;
        let bands: Vec<bool> = (0..full.height.div_ceil(band_rows))
            .map(|b| b % 3 == 1)
            .collect();
        let rect = [3, 2, full.width - 7, full.height - 5];
        let t = Similarity {
            a: Cx::new(0.999, 0.004),
            b: Cx::new(1.3, -2.1),
        };
        let none = |_: usize| None;
        for (carry, widen) in [(false, 2usize), (true, 4)] {
            let i = Inputs {
                frame: &frame,
                group: None,
                t,
                placement: &none,
                full,
                rect,
                bands: Some(&bands),
                columns: None,
                carry,
            };
            let (dilated, tiles) = partial_rows(&i, None, widen, h).expect("finite pulls");
            let pad = dilated_pad(widen) as isize;
            let wd = widen as isize;
            let centre = (full.width as f64 * 0.5, full.height as f64 * 0.5);
            let c = |v: isize| v.clamp(0, h as isize - 1) as usize;
            let [rx, ry, lw, lh] = rect;
            for py in (ry..ry + lh).filter(|py| bands[py / band_rows]) {
                for px in rx..rx + lw {
                    for &(dx, dy, ci) in &fold_sites(carry) {
                        let s = OpticalProfile::compose(None, channel_of(ci), t);
                        let (_, sy) = s.apply_at(
                            px as f64 + dx as f64 * 0.5,
                            py as f64 + dy as f64 * 0.5,
                            centre.0,
                            centre.1,
                        );
                        let fy = (2.0 * sy).floor() as isize;
                        let at = fy.clamp(-pad, h as isize + pad - 1);
                        assert!(dilated[(at + pad) as usize], "{px},{py}: row {fy}");
                        for y in c(fy - 2 - wd)..=c(fy + 3 + wd) {
                            assert!(tiles[y / TILE], "{px},{py}: photosite row {y}");
                        }
                    }
                }
            }
            for (k, r) in Dilated::bright_rows(&dilated, h, widen).iter().enumerate() {
                assert!(!r || tiles[k / TILE], "photosite row {k}");
            }
        }
    }

    /// `STREHL_FUSION_BENCH=<stack dir>`: the time of each step of one
    /// frame's fusion planning on a real capture (not a check; run with
    /// `--ignored --nocapture`, release).
    #[test]
    #[ignore]
    fn bench_planning_steps() {
        let Ok(dir) = std::env::var("STREHL_FUSION_BENCH") else {
            return;
        };
        let dir = PathBuf::from(dir);
        let groups = crate::pixel_shift_cmd::StackGroups::discover(
            &dir,
            None,
            crate::pixel_shift_cmd::GroupMode::Remosaic,
        )
        .expect("groups");
        let (path, r) = groups
            .planes
            .iter()
            .find_map(|p| {
                companion_of(p)
                    .filter(|r| r.plane == r.companion_plane)
                    .map(|r| (p.clone(), r))
            })
            .expect("a plane with its own companion");
        // The process's CPU seconds (user and kernel), on Windows.
        let cpu = || -> f64 {
            #[cfg(windows)]
            {
                use windows_sys::Win32::Foundation::FILETIME;
                use windows_sys::Win32::System::Threading::{GetCurrentProcess, GetProcessTimes};
                let z = FILETIME {
                    dwLowDateTime: 0,
                    dwHighDateTime: 0,
                };
                let (mut a, mut b, mut k, mut u) = (z, z, z, z);
                // SAFETY: valid out-pointers for the current process.
                unsafe { GetProcessTimes(GetCurrentProcess(), &mut a, &mut b, &mut k, &mut u) };
                let s = |t: FILETIME| {
                    ((u64::from(t.dwHighDateTime) << 32) | u64::from(t.dwLowDateTime)) as f64 * 1e-7
                };
                s(k) + s(u)
            }
            #[cfg(not(windows))]
            0.0
        };
        let clock = |name: &str, f: &mut dyn FnMut()| {
            let (mut best, mut best_cpu) = (f64::INFINITY, f64::INFINITY);
            for _ in 0..3 {
                let (t, c) = (std::time::Instant::now(), cpu());
                f();
                best = best.min(t.elapsed().as_secs_f64());
                best_cpu = best_cpu.min(cpu() - c);
            }
            eprintln!(
                "{name:<36} {:8.1} ms wall {:8.1} ms CPU (best of 3)",
                best * 1e3,
                best_cpu * 1e3
            );
        };
        let members = groups.members_of(&path).expect("members").clone();
        let files: Vec<PathBuf> = std::iter::once(path.clone()).chain(members).collect();
        let mut frames: Vec<strehl_raw::Frame> = Vec::new();
        clock("base decode (4 files, parallel)", &mut || {
            frames = files
                .par_iter()
                .map(|p| strehl_raw::decode(p).unwrap())
                .collect();
        });
        let noise = strehl_core::profile::noise_model_for(
            &frames[0].camera,
            frames[0].iso,
            strehl_core::noise::Levels {
                black: frames[0].levels.black,
                white: frames[0].levels.white,
            },
        );
        let m = crate::pixel_shift_cmd::measure(
            [&frames[0], &frames[1], &frames[2], &frames[3]],
            &noise,
        );
        let mut it = frames.into_iter();
        let m1 = it.next().unwrap();
        let group = MeasuredGroup {
            members: [it.next().unwrap(), it.next().unwrap(), it.next().unwrap()],
            offsets: m.check.offsets,
            gains: m.check.gains,
            residuals: None,
            keep: true,
            noise_scales: None,
        };
        let mut loaded = None;
        clock("companion decode (journaled check)", &mut || {
            loaded = Some(decode_companion(&r).unwrap());
        });
        let loaded = loaded.unwrap();
        let guard = loaded.frames.read().unwrap();
        let (cm1, cgroup) = guard.as_ref().unwrap();
        let black = m1.levels.black;
        let full = f32::from(CONTAINER_MAX_DN) - black;
        let base = Assembled::new(&m1, Some(&group));
        let comp = Assembled::new(cm1, cgroup.as_ref());
        let mut start = None;
        clock("data ratio", &mut || start = data_ratio(&base, &comp, full));
        let scale = start.unwrap_or(150.0);
        clock("one file, serial decode", &mut || {
            let _ = strehl_raw::decode_serial(&path, None).unwrap();
        });
        clock("shift's two clipped copies", &mut || {
            let cap = (black + 0.6 * full) as u16;
            let a: Vec<u16> = m1.data.par_iter().map(|&v| v.min(cap)).collect();
            let kf = scale as f32;
            let c: Vec<u16> = cm1
                .data
                .par_iter()
                .map(|&v| ((f32::from(v) - black) * kf + black).clamp(0.0, f32::from(cap)) as u16)
                .collect();
            std::hint::black_box((a, c));
        });
        let mut shift = Err(String::new());
        clock("shift", &mut || shift = measure_shift(&m1, cm1, scale));
        let mut bright = None;
        clock("bright", &mut || {
            bright = Some(Bright::new(&m1, Some(&group)))
        });
        let bright = bright.unwrap();
        let s = shift.clone().unwrap_or([0.0, 0.0]);
        let t = Similarity {
            a: Cx::new(1.0, 0.0),
            b: Cx::new(0.0, 0.0),
        };
        let t_c = Similarity {
            a: t.a,
            b: t.b + Cx::new(0.5 * s[0], 0.5 * s[1]),
        };
        let gw = m1.active.width / 2;
        let gh = m1.active.height / 2;
        let centre = (gw as f64 * 0.5, gh as f64 * 0.5);
        let maps: [PointMap; 3] = [Channel::Red, Channel::Green, Channel::Blue].map(|ch| {
            PointMap::new(
                OpticalProfile::compose(None, ch, t),
                OpticalProfile::compose(None, ch, t_c),
                centre,
            )
            .unwrap()
        });
        clock("ratio cells", &mut || {
            let _ = ratio_cells(&base, &comp, &bright, &maps, &noise, black, full);
        });
        clock("hand-over sites (site)", &mut || {
            let _ = handover_samples(
                &base,
                &comp,
                &bright,
                &maps,
                scale,
                black,
                full,
                HandoverMode::Site,
            );
        });
        clock("hand-over sites (window)", &mut || {
            let _ = handover_samples(
                &base,
                &comp,
                &bright,
                &maps,
                scale,
                black,
                full,
                HandoverMode::Window,
            );
        });
        clock("window maxima", &mut || {
            let _ = Dilated::new(&bright, GUARD as usize, 0);
        });
        eprintln!("shift {shift:?}, start {start:?}");
    }

    /// `STREHL_FUSION_BENCH=<stack dir>`: the CPU and wall time of each step
    /// of a laddered companion's planning on a real capture, as a decoder
    /// and a loader run them (plan lane, round of 2026-12-08; not a check:
    /// `--ignored --nocapture`, release). `STREHL_FUSION_BENCH_PLANE=<n>`
    /// picks the n-th plane with its own laddered companion (default 0).
    #[test]
    #[ignore]
    fn bench_ladder_steps() {
        let Ok(dir) = std::env::var("STREHL_FUSION_BENCH") else {
            return;
        };
        let pick: usize = std::env::var("STREHL_FUSION_BENCH_PLANE")
            .ok()
            .and_then(|v| v.parse().ok())
            .unwrap_or(0);
        let dir = PathBuf::from(dir);
        let groups = crate::pixel_shift_cmd::StackGroups::discover(
            &dir,
            None,
            crate::pixel_shift_cmd::GroupMode::Remosaic,
        )
        .expect("groups");
        let (path, r) = groups
            .planes
            .iter()
            .filter_map(|p| {
                companion_of(p)
                    .filter(|r| r.plane == r.companion_plane && !r.rungs.is_empty())
                    .map(|r| (p.clone(), r))
            })
            .nth(pick)
            .expect("a plane with its own laddered companion");
        let cpu = || -> f64 {
            #[cfg(windows)]
            {
                use windows_sys::Win32::Foundation::FILETIME;
                use windows_sys::Win32::System::Threading::{GetCurrentProcess, GetProcessTimes};
                let z = FILETIME {
                    dwLowDateTime: 0,
                    dwHighDateTime: 0,
                };
                let (mut a, mut b, mut k, mut u) = (z, z, z, z);
                // SAFETY: valid out-pointers for the current process.
                unsafe { GetProcessTimes(GetCurrentProcess(), &mut a, &mut b, &mut k, &mut u) };
                let s = |t: FILETIME| {
                    ((u64::from(t.dwHighDateTime) << 32) | u64::from(t.dwLowDateTime)) as f64 * 1e-7
                };
                s(k) + s(u)
            }
            #[cfg(not(windows))]
            0.0
        };
        let clock = |name: &str, f: &mut dyn FnMut()| {
            let (mut best, mut best_cpu) = (f64::INFINITY, f64::INFINITY);
            for _ in 0..3 {
                let (t, c) = (std::time::Instant::now(), cpu());
                f();
                best = best.min(t.elapsed().as_secs_f64());
                best_cpu = best_cpu.min(cpu() - c);
            }
            eprintln!(
                "{name:<40} {:8.1} ms wall {:8.1} ms CPU (best of 3)",
                best * 1e3,
                best_cpu * 1e3
            );
        };
        eprintln!(
            "plane {} companion {} rungs {}",
            r.plane,
            r.key,
            r.rungs.len()
        );
        // The base group, as the decoder has it.
        let members = groups.members_of(&path).expect("members").clone();
        let files: Vec<PathBuf> = std::iter::once(path.clone()).chain(members).collect();
        let frames: Vec<strehl_raw::Frame> = files
            .par_iter()
            .map(|p| strehl_raw::decode(p).unwrap())
            .collect();
        let noise = strehl_core::profile::noise_model_for(
            &frames[0].camera,
            frames[0].iso,
            strehl_core::noise::Levels {
                black: frames[0].levels.black,
                white: frames[0].levels.white,
            },
        );
        let m = crate::pixel_shift_cmd::measure(
            [&frames[0], &frames[1], &frames[2], &frames[3]],
            &noise,
        );
        let mut it = frames.into_iter();
        let m1 = it.next().unwrap();
        let group = MeasuredGroup {
            members: [it.next().unwrap(), it.next().unwrap(), it.next().unwrap()],
            offsets: m.check.offsets,
            gains: m.check.gains,
            residuals: None,
            keep: true,
            noise_scales: None,
        };
        // The loader's steps.
        let journal = r.journal.as_deref();
        let mut comp = None;
        clock("loader: companion files+judge", &mut || {
            comp = Some(decode_group(&r.paths, journal, r.companion_plane, r.residual).unwrap());
        });
        let rung = &r.rungs[0];
        let mut short = None;
        clock("loader: rung files+judge", &mut || {
            short =
                Some(decode_group(&rung.paths, journal, r.companion_plane, r.residual).unwrap());
        });
        let (cm1, cgroup, gate, rebuilt, _) = comp.unwrap();
        let (sm1, sgroup, sgate, srebuilt, _) = short.unwrap();
        eprintln!(
            "companion gate {gate:?} rebuilt {rebuilt:?}; rung gate {sgate:?} rebuilt {srebuilt:?}"
        );
        let black = m1.levels.black;
        let full = f32::from(CONTAINER_MAX_DN) - black;
        let mut cb = None;
        clock("loader: companion bright", &mut || {
            cb = Some(Bright::new_rows(&cm1, cgroup.as_ref(), None))
        });
        let cb = cb.unwrap();
        let cview = Assembled::new(&cm1, cgroup.as_ref());
        let sview = Assembled::new(&sm1, sgroup.as_ref());
        let mut sd = None;
        clock("loader: rung data ratio", &mut || {
            sd = data_ratio(&cview, &sview, full)
        });
        let start = rung.nominal.or(sd).unwrap_or(10.0);
        let mut d = Err(String::new());
        clock("loader: rung shift", &mut || {
            d = measure_shift(&cm1, &sm1, sd.unwrap_or(start))
        });
        let d = d.clone().unwrap_or([0.0, 0.0]);
        let identity = Similarity {
            a: Cx::new(1.0, 0.0),
            b: Cx::new(0.0, 0.0),
        };
        let centre = (
            cm1.active.width as f64 * 0.25,
            cm1.active.height as f64 * 0.25,
        );
        let t_c = Similarity {
            a: identity.a,
            b: Cx::new(0.5 * d[0], 0.5 * d[1]),
        };
        let lmaps = [0, 1, 2].map(|_| PointMap::new(identity, t_c, centre).expect("invertible"));
        clock("loader: rung ratio cells", &mut || {
            let _ = ratio_cells(&cview, &sview, &cb, &lmaps, &noise, black, full);
        });
        clock("loader: rung hand-over (site)", &mut || {
            let _ = handover_samples(
                &cview,
                &sview,
                &cb,
                &lmaps,
                start,
                black,
                full,
                HandoverMode::Site,
            );
        });
        clock("loader: rung hand-over (window)", &mut || {
            let _ = handover_samples(
                &cview,
                &sview,
                &cb,
                &lmaps,
                start,
                black,
                full,
                HandoverMode::Window,
            );
        });
        clock("loader: rung bright (unused at 2 rungs)", &mut || {
            let _ = Bright::new_rows(&sm1, sgroup.as_ref(), None);
        });
        // The whole ladder fuse, once (it rewrites the companion in place).
        let (mut fm1, mut fgroup) = (cm1, cgroup);
        let (t, c) = (std::time::Instant::now(), cpu());
        let outcome = fuse_ladder(
            &mut fm1,
            &mut fgroup,
            &noise,
            vec![RungInput {
                key: rung.key.clone(),
                nominal: rung.nominal,
                frames: Ok((sm1, sgroup)),
            }],
        );
        eprintln!(
            "{:<40} {:8.1} ms wall {:8.1} ms CPU (once)",
            "loader: ladder fuse (all of it)",
            t.elapsed().as_secs_f64() * 1e3,
            (cpu() - c) * 1e3
        );
        eprintln!("ladder {outcome:?}");
        // `STREHL_FUSION_BENCH_DUMP=<dir>`: the fused companion's samples
        // (active area, u16 little-endian) and the tiles the blend can read
        // (16-photosite tiles of the base groups using this companion at or
        // above the ramp, dilated one tile), for sizing a kept companion.
        if let Ok(out) = std::env::var("STREHL_FUSION_BENCH_DUMP") {
            let out = PathBuf::from(out);
            std::fs::create_dir_all(&out).unwrap();
            let (aw, ah) = (fm1.active.width, fm1.active.height);
            let write = |name: &str, f: &strehl_raw::Frame| {
                let mut bytes = Vec::with_capacity(aw * ah * 2);
                for y in 0..ah {
                    let row = &f.data[(f.active.y + y) * f.stride + f.active.x..][..aw];
                    for v in row {
                        bytes.extend_from_slice(&v.to_le_bytes());
                    }
                }
                std::fs::write(out.join(name), bytes).unwrap();
            };
            write("m1.u16", &fm1);
            if let Some(g) = fgroup.as_ref() {
                for (k, f) in g.members.iter().enumerate() {
                    write(&format!("m{}.u16", k + 2), f);
                }
            }
            let lo = (black + RAMP_LO * full) as u16;
            let (tw, th) = (aw.div_ceil(TILE), ah.div_ceil(TILE));
            let mut mask = vec![0u8; tw * th];
            let users: Vec<PathBuf> = groups
                .planes
                .iter()
                .filter(|p| companion_of(p).is_some_and(|c| c.key == r.key))
                .cloned()
                .collect();
            for p in &users {
                let members = groups.members_of(p).expect("members").clone();
                let files: Vec<PathBuf> = std::iter::once(p.clone()).chain(members).collect();
                let fr: Vec<strehl_raw::Frame> = files
                    .par_iter()
                    .map(|p| strehl_raw::decode(p).unwrap())
                    .collect();
                let m = crate::pixel_shift_cmd::measure([&fr[0], &fr[1], &fr[2], &fr[3]], &noise);
                let mut it = fr.into_iter();
                let b1 = it.next().unwrap();
                let g = MeasuredGroup {
                    members: [it.next().unwrap(), it.next().unwrap(), it.next().unwrap()],
                    offsets: m.check.offsets,
                    gains: m.check.gains,
                    residuals: None,
                    keep: true,
                    noise_scales: None,
                };
                let b = Bright::new(&b1, Some(&g));
                for ty in 0..th as isize {
                    for tx in 0..tw as isize {
                        let s = TILE as isize;
                        if b.max(tx * s, ty * s, tx * s + s - 1, ty * s + s - 1, false) >= lo {
                            for dy in -1..=1 {
                                for dx in -1..=1 {
                                    let (x, y) = (tx + dx, ty + dy);
                                    if x >= 0 && y >= 0 && (x as usize) < tw && (y as usize) < th {
                                        mask[y as usize * tw + x as usize] = 1;
                                    }
                                }
                            }
                        }
                    }
                }
            }
            std::fs::write(out.join("mask.u8"), &mask).unwrap();
            std::fs::write(
                out.join("dims.json"),
                format!(
                    "{{\"aw\":{aw},\"ah\":{ah},\"tile\":{TILE},\"tw\":{tw},\"th\":{th},\"users\":{},\"black\":{black},\"scale\":{}}}",
                    users.len(),
                    outcome.scale
                ),
            )
            .unwrap();
            eprintln!(
                "dumped to {} ({} planes use the companion)",
                out.display(),
                users.len()
            );
        }
        // The decoder's steps against the fused companion.
        let base = Assembled::new(&m1, Some(&group));
        let fview = Assembled::new(&fm1, fgroup.as_ref());
        let mut bd = None;
        clock("decoder: data ratio", &mut || {
            bd = data_ratio(&base, &fview, full)
        });
        let scale = outcome.scale;
        let bstart = r.nominal.map_or(bd.unwrap_or(10.0), |n| n * scale);
        let mut s = Err(String::new());
        clock("decoder: shift", &mut || {
            s = measure_shift(&m1, &fm1, bd.unwrap_or(bstart))
        });
        let s = s.clone().unwrap_or([0.0, 0.0]);
        let mut bb = None;
        clock("decoder: base bright", &mut || {
            bb = Some(Bright::new(&m1, Some(&group)))
        });
        let bb = bb.unwrap();
        let tc = Similarity {
            a: identity.a,
            b: Cx::new(0.5 * s[0], 0.5 * s[1]),
        };
        let maps = [0, 1, 2].map(|_| PointMap::new(identity, tc, centre).expect("invertible"));
        clock("decoder: ratio cells", &mut || {
            let _ = ratio_cells(&base, &fview, &bb, &maps, &noise, black, full);
        });
        clock("decoder: hand-over (site)", &mut || {
            let _ = handover_samples(
                &base,
                &fview,
                &bb,
                &maps,
                bstart,
                black,
                full,
                HandoverMode::Site,
            );
        });
        clock("decoder: hand-over (window)", &mut || {
            let _ = handover_samples(
                &base,
                &fview,
                &bb,
                &maps,
                bstart,
                black,
                full,
                HandoverMode::Window,
            );
        });
        clock("decoder: fit_pair (all of it)", &mut || {
            let _ = fit_pair(
                &base, &fview, &bb, &maps, &noise, bstart, true, false, black, full,
            );
        });
    }
}
