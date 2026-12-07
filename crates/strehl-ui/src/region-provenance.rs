//! "Why does this pixel look like this" (X15 of survey 2, section 11.3): a
//! provenance column for the pinned core sample.
//!
//! A ruled stack of rows, read top to bottom, one fact and at most one
//! action each: capture, depth, placement, merge, highlights, restoration,
//! clipping and develop. Every fact comes from something the engine or the
//! desktop recorded, and each row says its scope:
//!
//! - **this region**: the core sample's own counts (support at the noise
//!   gate and the fallback average, from `evidence.strehl`), the render's
//!   depth map (`<result>.depth.tif`, written since this change by every
//!   restored four-shot desktop render), the photograph's own samples, and
//!   the develop recipe's regions at the region's centre;
//! - **these planes**: what the capture journal (X8), the render's log
//!   (one-shot and rebuilt planes) and the highlight report
//!   (`highlight-report.jsonl`, one line per fused plane) say about the
//!   planes leading here;
//! - **whole stack**: placement and restoration, which the engine measures
//!   once for the picture, said as such and never as this region's.
//!
//! Nothing is inferred beyond those records. Where a datum is absent the row
//! says so (an older render, a stack without a capture journal).
use crate::pipeline::PipelineProgress;
use crate::run_events::CaptureRecord;
use std::collections::BTreeMap;
use std::path::{Path, PathBuf};

/// The highlight report's file name in a run folder (`STREHL_HIGHLIGHT_REPORT`).
pub(crate) const HIGHLIGHT_REPORT: &str = "highlight-report.jsonl";
/// The engine's switches the desktop sets for these files.
pub(crate) const HIGHLIGHT_REPORT_ENV: &str = "STREHL_HIGHLIGHT_REPORT";
pub(crate) const DEPTH_MAP_ENV: &str = "STREHL_DEPTH_MAP";

/// A row's scope, said beside it.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) enum Scope {
    Region,
    Planes,
    Stack,
}

impl Scope {
    pub(crate) fn words(self) -> &'static str {
        match self {
            Scope::Region => "this region",
            Scope::Planes => "these planes",
            Scope::Stack => "whole stack",
        }
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) enum RowAction {
    /// Hold this plane (zero-based) beside the photograph.
    HoldPlane(usize),
    /// Shoot the leading planes again (the core sample's Reshoot).
    Reshoot,
    /// Open Develop.
    Develop,
}

#[derive(Clone, Debug, PartialEq)]
pub(crate) struct Row {
    pub stage: &'static str,
    pub scope: Scope,
    pub fact: String,
    pub action: Option<(RowAction, String)>,
}

/// The render's depth map: focus as a fractional index into its folded
/// frames, on a coarse grid over the analysis domain.
#[derive(Clone, Debug, PartialEq)]
pub(crate) struct DepthMap {
    pub cells: [usize; 2],
    pub focus: Vec<f32>,
    /// The folded frames' names, in index order.
    pub frames: Vec<String>,
}

/// One plane's highlight fusion, from the report.
#[derive(Clone, Debug, PartialEq)]
pub(crate) struct HighlightPlane {
    pub companion_plane: u64,
    pub ratio: Option<f64>,
    pub patched_sites: Option<u64>,
    pub refused: Option<String>,
    pub ladder_rungs: Option<u64>,
}

/// What the column reads beside the progress, loaded once per render on a
/// worker ([`load_extras`]).
#[derive(Clone, Debug, Default, PartialEq)]
pub(crate) struct RenderExtras {
    pub depth: Option<DepthMap>,
    /// By plane as the capture numbers them (from 1).
    pub highlights: BTreeMap<u64, HighlightPlane>,
}

/// The depth map and highlight report of a run folder, when written.
pub(crate) fn load_extras(directory: &Path) -> RenderExtras {
    let mut extras = RenderExtras::default();
    for stem in ["result.partial", "result"] {
        let json = directory.join(format!("{stem}.depth.json"));
        let tif = directory.join(format!("{stem}.depth.tif"));
        if let (Ok(bytes), true) = (std::fs::read(&json), tif.is_file())
            && let Ok(meta) = serde_json::from_slice::<serde_json::Value>(&bytes)
            && let (Some(w), Some(h)) = (meta["cells"][0].as_u64(), meta["cells"][1].as_u64())
            && let Ok(image) = strehl_edit::read_scalar_tiff(
                &tif,
                [w as u32, h as u32],
                (w * h * 4) as usize,
                None,
            )
        {
            extras.depth = Some(DepthMap {
                cells: [w as usize, h as usize],
                focus: image.samples.into_f32(),
                frames: meta["frames"]
                    .as_array()
                    .map(|a| {
                        a.iter()
                            .filter_map(|v| v.as_str().map(String::from))
                            .collect()
                    })
                    .unwrap_or_default(),
            });
            break;
        }
    }
    if let Ok(text) = std::fs::read_to_string(directory.join(HIGHLIGHT_REPORT)) {
        for line in text.lines() {
            let Ok(v) = serde_json::from_str::<serde_json::Value>(line) else {
                continue;
            };
            let Some(plane) = v["plane"].as_u64() else {
                continue;
            };
            // A preview pass's partial account never replaces a whole one.
            if v["partial"].as_bool() == Some(true) && extras.highlights.contains_key(&plane) {
                continue;
            }
            extras.highlights.insert(
                plane,
                HighlightPlane {
                    companion_plane: v["companion_plane"].as_u64().unwrap_or(plane),
                    ratio: v["ratio"].as_f64(),
                    patched_sites: v["patched_sites"].as_u64(),
                    refused: v["refused"].as_str().map(String::from),
                    ladder_rungs: v["ladder"]["rungs"].as_u64(),
                },
            );
        }
    }
    extras
}

/// The highlight report's path for a run folder (the engine appends to it).
pub(crate) fn highlight_report_path(directory: &Path) -> PathBuf {
    directory.join(HIGHLIGHT_REPORT)
}

/// The photograph's samples in a region, counted once per pin.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub(crate) struct PixelStats {
    /// Pixels read, and pixels in the region (more when sampled).
    pub samples: usize,
    pub area: usize,
    /// Pixels with a channel at or above 1.0 (white).
    pub over_white: usize,
    /// Pixels with a channel below 0 (outside sRGB's gamut).
    pub outside: usize,
    pub max: f32,
}

/// The most depth cells the depth row reads in one region.
const CELLS_MAX: usize = 1 << 14;
/// The most pixels [`pixel_stats`] reads in one region.
pub(crate) const SAMPLES_MAX: usize = 1 << 16;

/// Count the region (`uv`, 0..1 of the photograph) of interleaved RGB.
pub(crate) fn pixel_stats(pixels: &[f32], size: [u32; 2], uv: eframe::egui::Rect) -> PixelStats {
    let (w, h) = (size[0] as usize, size[1] as usize);
    if w == 0 || h == 0 || pixels.len() < w * h * 3 {
        return PixelStats::default();
    }
    let x0 = ((uv.left().clamp(0.0, 1.0) * w as f32) as usize).min(w - 1);
    let x1 = ((uv.right().clamp(0.0, 1.0) * w as f32).ceil() as usize).clamp(x0 + 1, w);
    let y0 = ((uv.top().clamp(0.0, 1.0) * h as f32) as usize).min(h - 1);
    let y1 = ((uv.bottom().clamp(0.0, 1.0) * h as f32).ceil() as usize).clamp(y0 + 1, h);
    // A zoomed-out region can hold millions of pixels and is recounted as
    // the zoom changes it: a regular lattice of at most SAMPLES_MAX is read.
    let area = (x1 - x0) * (y1 - y0);
    let step = ((area as f64 / SAMPLES_MAX as f64).sqrt().ceil() as usize).max(1);
    let mut stats = PixelStats {
        area,
        ..PixelStats::default()
    };
    for y in (y0..y1).step_by(step) {
        let row = &pixels[(y * w + x0) * 3..(y * w + x1) * 3];
        for px in row.as_chunks::<3>().0.iter().step_by(step) {
            stats.samples += 1;
            let hi = px[0].max(px[1]).max(px[2]);
            let lo = px[0].min(px[1]).min(px[2]);
            stats.over_white += usize::from(hi >= 1.0);
            stats.outside += usize::from(lo < 0.0);
            stats.max = stats.max.max(hi);
        }
    }
    stats
}

/// What the develop recipe does at the region's centre.
#[derive(Clone, Debug, Default, PartialEq)]
pub(crate) struct DevelopHere {
    pub global: Vec<String>,
    /// Regions acting here: name and weight at the centre.
    pub regions: Vec<(String, f32)>,
    pub glints: Option<f32>,
    pub backdrop: bool,
    pub heals: usize,
}

fn adjustments_words(a: &strehl_edit::Adjustments) -> Vec<String> {
    let mut out = Vec::new();
    if a.exposure != 0.0 {
        out.push(format!("exposure {:+.2}", a.exposure));
    }
    for (name, v) in [
        ("contrast", a.contrast),
        ("highlights", a.highlights),
        ("shadows", a.shadows),
        ("whites", a.whites),
        ("blacks", a.blacks),
        ("vibrance", a.vibrance),
        ("saturation", a.saturation),
        ("temperature", a.temperature),
        ("tint", a.tint),
    ] {
        if v != 0.0 {
            out.push(format!("{name} {v:+.0}"));
        }
    }
    out
}

pub(crate) fn develop_here(
    recipe: &strehl_edit::DevelopmentRecipe,
    centre: [f32; 2],
) -> DevelopHere {
    DevelopHere {
        global: adjustments_words(&recipe.global),
        regions: recipe
            .regions
            .iter()
            .filter(|r| r.enabled)
            .filter_map(|r| {
                let weight = r.shape.weight(centre, r.feather);
                (weight > 0.0).then(|| (r.name.clone(), weight))
            })
            .collect(),
        glints: recipe.glints,
        backdrop: recipe.backdrop.is_some(),
        heals: recipe.heals.len(),
    }
}

/// The column's inputs for one pinned region.
pub(crate) struct Inputs<'a> {
    /// Aperture UV of the region.
    pub region: eframe::egui::Rect,
    /// The detail size's words ("12 px").
    pub size: &'a str,
    /// The core sample's sentence: where the region's support comes from.
    pub support: &'a str,
    /// The core sample's leading planes (zero-based), strongest first.
    pub leading: &'a [usize],
    pub planes: usize,
    pub progress: &'a PipelineProgress,
    pub capture: Option<&'a CaptureRecord>,
    pub extras: Option<&'a RenderExtras>,
    pub pixels: Option<PixelStats>,
    /// The photograph is scene-linear (a master): above white is headroom.
    pub scene_linear: bool,
    pub develop: Option<&'a DevelopHere>,
}

fn percent(n: usize, of: usize) -> String {
    if of == 0 {
        return "-".into();
    }
    let p = 100.0 * n as f64 / of as f64;
    if p > 0.0 && p < 0.1 {
        "under 0.1 %".into()
    } else {
        format!("{p:.1} %")
    }
}

/// The capture row: each leading plane's group, as the render and the
/// capture recorded it.
fn capture_row(i: &Inputs<'_>) -> Row {
    let p = i.progress;
    let mut parts = Vec::new();
    for &frame in i.leading.iter().take(3) {
        let plane = frame + 1;
        let mut words = Vec::new();
        match (p.demoted.get(&frame), p.rebuilt.contains(&frame)) {
            (Some(_), true) => words.push("rebuilt from where its four shots landed".to_owned()),
            (Some(why), false) => words.push(format!("from one shot ({why})")),
            (None, _) if p.four_shot_groups.is_some() => words.push("four shots".to_owned()),
            (None, _) => {}
        }
        if let Some(capture) = i.capture {
            match capture.retaken.get(&plane).map(Vec::len) {
                Some(1) => words.push("retaken once".to_owned()),
                Some(n) if n > 1 => words.push(format!("retaken {n} times")),
                _ => {}
            }
        }
        if words.is_empty() {
            words.push("no capture record".into());
        }
        parts.push(format!("plane {plane}: {}", words.join(", ")));
    }
    let fact = if parts.is_empty() {
        "No plane leads here at this detail size.".to_owned()
    } else {
        let mut fact = format!("{}.", capitalise(&parts.join("; ")));
        if i.capture.is_none() {
            fact.push_str(" No capture journal for this stack.");
        }
        fact
    };
    Row {
        stage: "Capture",
        scope: Scope::Planes,
        fact,
        action: i
            .leading
            .first()
            .map(|&f| (RowAction::HoldPlane(f), format!("Show plane {}", f + 1))),
    }
}

/// "5,681,444".
fn thousands(n: u64) -> String {
    let digits = n.to_string();
    let mut out = String::with_capacity(digits.len() + digits.len() / 3);
    for (i, c) in digits.chars().enumerate() {
        if i > 0 && (digits.len() - i).is_multiple_of(3) {
            out.push(',');
        }
        out.push(c);
    }
    out
}

fn capitalise(s: &str) -> String {
    let mut c = s.chars();
    c.next()
        .map(|f| f.to_uppercase().chain(c).collect())
        .unwrap_or_default()
}

fn depth_row(i: &Inputs<'_>) -> Row {
    let map = i.extras.and_then(|e| e.depth.as_ref());
    let Some(map) = map.filter(|m| m.cells[0] > 0 && m.cells[1] > 0) else {
        return Row {
            stage: "Depth",
            scope: Scope::Region,
            fact: format!(
                "No depth map was written for this render (an older render, or not a restored \
                 four-shot stack). At {} the support peaks at plane {}.",
                i.size,
                i.leading
                    .first()
                    .map_or("-".into(), |p| (p + 1).to_string())
            ),
            action: None,
        };
    };
    let [cw, ch] = map.cells;
    let r = i.region;
    let x0 = ((r.left().clamp(0.0, 1.0) * cw as f32) as usize).min(cw - 1);
    let x1 = ((r.right().clamp(0.0, 1.0) * cw as f32).ceil() as usize).clamp(x0 + 1, cw);
    let y0 = ((r.top().clamp(0.0, 1.0) * ch as f32) as usize).min(ch - 1);
    let y1 = ((r.bottom().clamp(0.0, 1.0) * ch as f32).ceil() as usize).clamp(y0 + 1, ch);
    // At most about CELLS_MAX cells, on a regular lattice.
    let step = ((((x1 - x0) * (y1 - y0)) as f64 / CELLS_MAX as f64)
        .sqrt()
        .ceil() as usize)
        .max(1);
    let mut values: Vec<f32> = (y0..y1)
        .step_by(step)
        .flat_map(|y| (x0..x1).step_by(step).map(move |x| (x, y)))
        .filter_map(|(x, y)| map.focus.get(y * cw + x).copied())
        .filter(|v| v.is_finite())
        .collect();
    if values.is_empty() {
        return Row {
            stage: "Depth",
            scope: Scope::Region,
            fact: "The depth map has no value here.".into(),
            action: None,
        };
    }
    values.sort_by(f32::total_cmp);
    let at = |q: f32| values[((values.len() - 1) as f32 * q).round() as usize];
    let (lo, mid, hi) = (at(0.1), at(0.5), at(0.9));
    // The map indexes the folded frames; with none refused that is the plane.
    let all = map.frames.len() == i.planes;
    let fact = if all {
        format!(
            "In focus at plane {:.1} (planes {:.1}\u{2013}{:.1} across the region, 10th to 90th \
             percentile of {} cells).",
            mid + 1.0,
            lo + 1.0,
            hi + 1.0,
            values.len()
        )
    } else {
        format!(
            "In focus at frame {:.1} of the {} folded (frames {:.1}\u{2013}{:.1} across the \
             region; some planes were refused, so frames are not planes).",
            mid + 1.0,
            map.frames.len(),
            lo + 1.0,
            hi + 1.0
        )
    };
    Row {
        stage: "Depth",
        scope: Scope::Region,
        fact,
        action: Some((RowAction::Reshoot, "Shoot these planes again".into())),
    }
}

fn placement_row(i: &Inputs<'_>) -> Row {
    let f = crate::run_record::figures_of(i.progress);
    let mut parts = Vec::new();
    if let Some(c) = f.census_px {
        parts.push(format!("in-focus census {c:.2} plane px (span 4, median)"));
    }
    match f.held_out_px {
        Some(e) => parts.push(format!("held-out error {e:.2} plane px")),
        None => parts.push("held-out error not measured".into()),
    }
    if let Some(s) = f.base_stillness {
        parts.push(format!(
            "members still to {:.3} / {:.3} px across / down",
            s.across, s.down
        ));
    }
    Row {
        stage: "Placement",
        scope: Scope::Stack,
        fact: format!(
            "The engine records no placement per region. Across the stack: {}.",
            parts.join("; ")
        ),
        action: None,
    }
}

fn merge_row(i: &Inputs<'_>) -> Row {
    Row {
        stage: "Merge",
        scope: Scope::Region,
        fact: format!(
            "{} Kept is support at the noise gate, not a share of the blend.",
            i.support
        ),
        action: None,
    }
}

fn highlights_row(i: &Inputs<'_>) -> Row {
    let p = i.progress;
    let report = i.extras.map(|e| &e.highlights).filter(|h| !h.is_empty());
    let mut parts = Vec::new();
    if let Some(report) = report {
        for &frame in i.leading.iter().take(3) {
            let plane = frame as u64 + 1;
            match report.get(&plane) {
                Some(h) if h.refused.is_some() => parts.push(format!(
                    "plane {plane}: its highlight group was refused ({}); the base exposure alone",
                    h.refused.as_deref().unwrap_or("")
                )),
                Some(h) => {
                    let mut words = format!(
                        "plane {plane}: fused with {}highlight group",
                        if h.companion_plane == plane {
                            "its own ".to_owned()
                        } else {
                            format!("plane {}'s ", h.companion_plane)
                        }
                    );
                    if let Some(r) = h.ratio {
                        words.push_str(&format!(" (ratio {r:.1}"));
                        if let Some(n) = h.ladder_rungs.filter(|&n| n > 1) {
                            words.push_str(&format!(", {n} rungs"));
                        }
                        words.push(')');
                    }
                    if let Some(sites) = h.patched_sites {
                        words.push_str(&format!(
                            ", {} sites replaced or blended across the plane",
                            thousands(sites)
                        ));
                    }
                    parts.push(words);
                }
                None => parts.push(format!("plane {plane}: no highlight group")),
            }
        }
    }
    let fact = if !parts.is_empty() {
        format!(
            "{}. Which sites of a plane were replaced is not recorded.",
            capitalise(&parts.join("; "))
        )
    } else if let Some(h) = &p.highlights {
        format!(
            "{} The render kept no per-plane report (an older render).",
            h.fact()
        )
    } else {
        "This capture has no highlight groups.".into()
    };
    Row {
        stage: "Highlights",
        scope: Scope::Planes,
        fact,
        action: None,
    }
}

fn restoration_row(i: &Inputs<'_>) -> Row {
    let p = i.progress;
    let fact = match &p.optical_restore {
        Some(r) => match &p.restore_tiles {
            Some(t) => format!(
                "{}; {}. One cutoff for the whole picture.",
                r.fact(),
                t.fact()
            ),
            None => format!("{}. One cutoff for the whole picture.", r.fact()),
        },
        None => "Not reported for this render.".into(),
    };
    Row {
        stage: "Restoration",
        scope: Scope::Stack,
        fact,
        action: None,
    }
}

fn clipping_row(i: &Inputs<'_>) -> Row {
    let fact = match i.pixels.filter(|s| s.samples > 0) {
        Some(s) => {
            let mut fact = if s.over_white == 0 {
                "No pixel here reaches white".to_owned()
            } else if i.scene_linear {
                format!(
                    "{} of the pixels here are above white (headroom, up to {:.2}x); SDR files \
                     roll them off",
                    percent(s.over_white, s.samples),
                    s.max
                )
            } else {
                format!(
                    "{} of the pixels here are at white (clipped in this photograph)",
                    percent(s.over_white, s.samples)
                )
            };
            if s.outside > 0 {
                fact.push_str(&format!(
                    "; {} have a colour outside sRGB",
                    percent(s.outside, s.samples)
                ));
                if let Some(k) = &i.progress.gamut_knee {
                    fact.push_str(&format!(
                        "; the knee brought {:.2} % of the picture's samples into sRGB",
                        k.share * 100.0
                    ));
                }
            }
            if s.samples < s.area {
                fact.push_str(&format!(
                    " ({} of its {} pixels read, evenly spaced).",
                    thousands(s.samples as u64),
                    thousands(s.area as u64)
                ));
            } else {
                fact.push_str(&format!(
                    " ({} pixels counted).",
                    thousands(s.samples as u64)
                ));
            }
            fact
        }
        None => "The photograph's pixels are not loaded yet.".into(),
    };
    Row {
        stage: "Clipping",
        scope: Scope::Region,
        fact,
        action: None,
    }
}

fn develop_row(i: &Inputs<'_>) -> Row {
    let fact = match i.develop {
        None => "Not developed: the photograph is shown as rendered.".to_owned(),
        Some(d) => {
            let mut parts = Vec::new();
            if !d.global.is_empty() {
                parts.push(format!("whole photograph: {}", d.global.join(", ")));
            }
            for (name, weight) in &d.regions {
                parts.push(format!("region \"{name}\" at {:.0} %", weight * 100.0));
            }
            if let Some(g) = d.glints.filter(|g| (*g - 1.0).abs() > 1e-3) {
                parts.push(format!("glints x{g:.2}"));
            }
            if d.backdrop {
                parts.push("the ground key".into());
            }
            if d.heals > 0 {
                parts.push(format!(
                    "{} in the photograph (not located here)",
                    crate::run_events::plural(d.heals, "heal", "heals")
                ));
            }
            if parts.is_empty() {
                "No adjustment acts here.".into()
            } else {
                format!("{}.", capitalise(&parts.join("; ")))
            }
        }
    };
    Row {
        stage: "Develop",
        scope: Scope::Region,
        fact,
        action: Some((RowAction::Develop, "Develop".into())),
    }
}

/// The column, top to bottom.
pub(crate) fn rows(i: &Inputs<'_>) -> Vec<Row> {
    let mut rows = vec![
        capture_row(i),
        depth_row(i),
        placement_row(i),
        merge_row(i),
        highlights_row(i),
        restoration_row(i),
        clipping_row(i),
        develop_row(i),
    ];
    // The journal and the highlight report number the capture's planes; the
    // rail numbers the render's. They agree unless planes were refused.
    if i.progress.refused.unwrap_or(0) > 0 {
        for row in rows
            .iter_mut()
            .filter(|r| r.stage == "Capture" || r.stage == "Highlights")
        {
            row.fact.push_str(
                " Some planes were refused, so the capture's plane numbers may differ from the                  render's here.",
            );
        }
    }
    rows
}

#[cfg(test)]
#[path = "region-provenance-tests.rs"]
mod tests;
