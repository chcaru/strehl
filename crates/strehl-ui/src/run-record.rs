//! A render's checks, kept with the render (X1 of survey 2, section 11.2).
//!
//! The Stack station's Checks were visible only while that render was open.
//! The rows are computed here once, from what the engine reported
//! ([`checks_of`]: the live or the replayed render log, and the depth rail
//! built from its evidence), and a [`RunRecord`] keeps them with the few
//! numbers the rig log (X17) compares across stacks ([`RunFigures`]).
//!
//! Where a record lives: in the depth-signature cache beside the catalog
//! (`depth-signature.rs`), filled by the same replay that computes a
//! render's signature, or directly from the Stack station's progress when a
//! render finishes or is reopened. Never in a run or capture folder. The
//! Library's cards, a subject page's render rows and Export read it; nothing
//! here reads a file.
//!
//! Honesty: a row's mark is the Stack station's (a mark only where the
//! threshold is a fact), and a figure is absent where the engine did not
//! report it, never zero.
use crate::depth_rail::DepthRail;
use crate::pipeline::PipelineProgress;
use crate::studio_widgets as w;
use serde::{Deserialize, Serialize};

/// The record's version: an older cache entry without it, or with a smaller
/// one, is computed again.
pub(crate) const RECORD_VERSION: u32 = 1;

/// A row's mark as stored.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub(crate) enum RowMark {
    Fine,
    Look,
    Failed,
    /// No mark: a fact.
    Fact,
}

impl RowMark {
    fn of(mark: Option<w::Mark>) -> Self {
        match mark {
            Some(w::Mark::Fine) => Self::Fine,
            Some(w::Mark::Look) => Self::Look,
            Some(w::Mark::Failed) => Self::Failed,
            Some(_) | None => Self::Fact,
        }
    }
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub(crate) struct CheckRow {
    pub title: String,
    pub fact: String,
    pub mark: RowMark,
}

/// One tier of the render's `stillness` line (I6): members' rms placement
/// against their mean over the stack, photosites across and down.
#[derive(Clone, Copy, Debug, PartialEq, Serialize, Deserialize)]
pub(crate) struct Stillness {
    pub across: f32,
    pub down: f32,
    pub groups: usize,
}

/// The numbers the rig log compares (X17), as the engine reported them.
#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub(crate) struct RunFigures {
    pub planes: Option<usize>,
    pub placed: Option<usize>,
    pub refused: Option<usize>,
    /// Planes assembled as four-shot groups, those stacked from one shot,
    /// and those rebuilt from where their shots landed.
    pub four_shot: Option<usize>,
    pub one_shot: usize,
    pub rebuilt: usize,
    /// The held-out alignment error, plane px, when measured.
    pub held_out_px: Option<f32>,
    /// The in-focus census's span-4 median of the map used, plane px.
    pub census_px: Option<f32>,
    pub base_stillness: Option<Stillness>,
    pub highlight_stillness: Option<Stillness>,
    /// Highlight planes fused, of those with a companion.
    pub highlights: Option<[usize; 2]>,
    /// The restoration's cutoff (cycles/px) and whether this stack measured it.
    pub restore_cutoff: Option<f32>,
    pub restore_own: Option<bool>,
    /// The capture a stored fit came from, and which fit (`<origin> <build>
    /// <recorded ms>`) when the engine said (hunt log Q60). Absent in older
    /// records; an older build reading a record with them ignores them.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub restore_from: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub restore_fit: Option<String>,
    /// The render's own total, seconds.
    pub seconds: Option<f32>,
    /// The engine's `build` line.
    pub build: Option<String>,
}

/// A render's checks and figures, as kept.
#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub(crate) struct RunRecord {
    pub version: u32,
    pub rows: Vec<CheckRow>,
    pub figures: RunFigures,
}

impl RunRecord {
    /// The record of a finished render's `progress`, its planes and the rail
    /// its evidence builds (level 0 when computed off the Stack station).
    pub(crate) fn of(progress: &PipelineProgress, planes: usize, rail: &DepthRail) -> Self {
        let rows = checks_of(progress, planes, rail)
            .into_iter()
            .map(|check| CheckRow {
                title: check.title.to_owned(),
                fact: check.fact,
                mark: RowMark::of(check.mark),
            })
            .collect();
        Self {
            version: RECORD_VERSION,
            rows,
            figures: figures_of(progress),
        }
    }

    /// Rows that need a look.
    pub(crate) fn looks(&self) -> impl Iterator<Item = &CheckRow> {
        self.rows
            .iter()
            .filter(|row| row.mark == RowMark::Look || row.mark == RowMark::Failed)
    }

    /// Rows with a mark (the Stack station's count).
    pub(crate) fn marked(&self) -> usize {
        self.rows
            .iter()
            .filter(|row| row.mark != RowMark::Fact)
            .count()
    }

    /// "2 of 9 checks need a look", or "9 checks fine"; `None` with no
    /// marked row.
    pub(crate) fn tally(&self) -> Option<String> {
        let marked = self.marked();
        if marked == 0 {
            return None;
        }
        let looks = self.looks().count();
        Some(if looks == 0 {
            format!(
                "{marked} {} fine",
                if marked == 1 { "check" } else { "checks" }
            )
        } else {
            format!(
                "{looks} of {marked} checks need{} a look",
                if looks == 1 { "s" } else { "" }
            )
        })
    }
}

/// The first number of `value`, if it parses.
fn leading_number(value: &str) -> Option<f32> {
    value
        .split_whitespace()
        .next()
        .and_then(|n| n.parse::<f32>().ok())
        .filter(|v| v.is_finite())
}

/// Both tiers of a `stillness` line's value: `base members 0.057 / 0.083 px
/// rms across / down over 13 groups; highlight members 0.079 / 0.122 px rms
/// across / down over 22 groups (I6: ...)` (`strehl-cli/src/pixel-shift-cmd.rs`,
/// `stillness_line`). A tier the engine left out is `None`.
pub(crate) fn parse_stillness(value: &str) -> (Option<Stillness>, Option<Stillness>) {
    let value = value.split(" (I6").next().unwrap_or(value);
    let mut base = None;
    let mut highlight = None;
    for part in value.split(';') {
        let part = part.trim();
        let (slot, rest) = if let Some(rest) = part.strip_prefix("base members ") {
            (&mut base, rest)
        } else if let Some(rest) = part.strip_prefix("highlight members ") {
            (&mut highlight, rest)
        } else {
            continue;
        };
        let words: Vec<&str> = rest.split_whitespace().collect();
        // "0.057 / 0.083 px rms across / down over 13 groups"
        if words.len() >= 10
            && words[1] == "/"
            && words[3] == "px"
            && words[8] == "over"
            && let (Ok(across), Ok(down), Ok(groups)) = (
                words[0].parse::<f32>(),
                words[2].parse::<f32>(),
                words[9].parse::<usize>(),
            )
            && across.is_finite()
            && down.is_finite()
        {
            *slot = Some(Stillness {
                across,
                down,
                groups,
            });
        }
    }
    (base, highlight)
}

/// The summary line labelled `label`, if the render printed it.
fn summary<'a>(progress: &'a PipelineProgress, label: &str) -> Option<&'a str> {
    progress
        .summary
        .iter()
        .find(|(l, _)| *l == label)
        .map(|(_, v)| v.as_str())
}

pub(crate) fn figures_of(p: &PipelineProgress) -> RunFigures {
    let (base_stillness, highlight_stillness) = summary(p, "Stillness")
        .map(parse_stillness)
        .unwrap_or((None, None));
    let one_shot = p.demoted.keys().filter(|f| !p.rebuilt.contains(f)).count();
    let rebuilt = p.demoted.keys().filter(|f| p.rebuilt.contains(f)).count();
    let (restore_cutoff, restore_own) = match &p.optical_restore {
        Some(crate::pipeline::OpticalRestore::Measured { cutoff }) => (Some(*cutoff), Some(true)),
        Some(crate::pipeline::OpticalRestore::Given { cutoff })
        | Some(crate::pipeline::OpticalRestore::Stored { cutoff, .. }) => {
            (Some(*cutoff), Some(false))
        }
        _ => (None, None),
    };
    let (restore_from, restore_fit) = match &p.optical_restore {
        Some(crate::pipeline::OpticalRestore::Stored { from, fit, .. }) => {
            (Some(from.clone()), fit.clone())
        }
        _ => (None, None),
    };
    RunFigures {
        planes: p.frames_total,
        placed: p.placed.or(p.frames_accepted),
        refused: p.refused,
        four_shot: p.four_shot_groups,
        one_shot,
        rebuilt,
        held_out_px: p.alignment_error.as_deref().and_then(leading_number),
        census_px: p.alignment_census.and_then(|c| {
            if c.infocus_chosen {
                c.span4
            } else {
                c.ordinary_span4
            }
        }),
        base_stillness,
        highlight_stillness,
        highlights: p.highlights.as_ref().map(|h| [h.used, h.planes]),
        restore_cutoff,
        restore_own,
        restore_from,
        restore_fit,
        seconds: summary(p, "Total").and_then(leading_number),
        build: summary(p, "Build").map(|b| b.chars().take(120).collect()),
    }
}

pub(crate) fn checks_of(p: &PipelineProgress, planes: usize, rail: &DepthRail) -> Vec<StackCheck> {
    let mut checks = Vec::new();
    if let Some(note) = p.withheld_note() {
        // X56: a fact, so the rows below that read "not reported" have
        // their reason.
        checks.push(StackCheck {
            title: "Activity",
            fact: note,
            mark: None,
        });
    }
    let placed = p.placed.or(p.frames_accepted);
    let refused = p.refused.unwrap_or(0);
    checks.push(StackCheck {
        title: "Every plane read and placed",
        fact: match placed {
            Some(placed) => format!(
                "{placed} of {planes} \u{b7} {}",
                if refused == 0 {
                    "none refused".into()
                } else {
                    format!("{refused} refused")
                }
            ),
            None => "Not reported for this render".into(),
        },
        mark: placed.map(|_| {
            if refused == 0 {
                w::Mark::Fine
            } else {
                w::Mark::Look
            }
        }),
    });
    // The engine's four-shot line counts every group of the render from its
    // per-group record; the per-plane lines only name them. Without the
    // line (a render before it), the per-plane lines are counted.
    let line = summary(p, "Four-shot groups").and_then(four_shot_counts);
    match (line, p.four_shot_groups) {
        (Some(counts), _) => checks.push(four_shot_check_counted(&counts, &p.demoted, &p.rebuilt)),
        (None, Some(groups)) => checks.push(four_shot_check(groups, &p.demoted, &p.rebuilt)),
        (None, None) => {}
    }
    // Lane frame-blur: the capture checker's verdict, carried by the render
    // from the capture's check record (only when the checker measured the
    // stack and spoke; its absence says nothing about stillness).
    if let Some(words) = summary(p, "Moved while shooting") {
        checks.push(StackCheck {
            title: "Moved while shooting",
            fact: words
                .strip_prefix("Moved while shooting: ")
                .unwrap_or(words)
                .to_owned(),
            mark: Some(w::Mark::Look),
        });
    }
    checks.push(alignment_check(
        p.alignment.as_deref(),
        p.alignment_error.as_deref(),
    ));
    if let Some(census) = &p.alignment_census {
        // Which map the census chose is the engine's decision, not a
        // threshold: shown without a mark.
        checks.push(StackCheck {
            title: "In-focus alignment",
            fact: census.fact(),
            mark: None,
        });
    }
    if let Some(restore) = &p.optical_restore {
        checks.push(StackCheck {
            title: "Optical restoration",
            fact: {
                let line = match &p.restore_tiles {
                    Some(tiles) => format!("{} \u{b7} {}", restore.fact(), tiles.fact()),
                    None => restore.fact(),
                };
                let line = match &p.restore_check {
                    Some(words) => format!("{line} \u{b7} {words}"),
                    None => line,
                };
                match p.restore_over_budget {
                    Some((rise, budget)) => format!(
                        "{line} \u{b7} designed rise x{rise:.2} exceeds its noise budget \
                         x{budget:.2}, so the picture carries more noise than the budget allows"
                    ),
                    None => line,
                }
            },
            // Whether the stack measured its own cutoff is a fact: a
            // stand-in fit, no restoration, a flagged cutoff check or a rise
            // over its noise budget (hunt log Q25) is marked for a look.
            mark: Some(match restore {
                _ if p.restore_check.is_some() || p.restore_over_budget.is_some() => w::Mark::Look,
                crate::pipeline::OpticalRestore::Measured { .. }
                | crate::pipeline::OpticalRestore::Given { .. } => w::Mark::Fine,
                _ => w::Mark::Look,
            }),
        });
    }
    if let Some(h) = &p.highlights {
        // A capture must never spend its highlight frames silently. A row
        // that says highlights stayed clipped in the shortest exposure
        // (colour there is not true) is marked for a look too, as the
        // capture panel's line is (`HighlightUse::clean`).
        checks.push(StackCheck {
            title: "Highlight groups",
            fact: h.fact(),
            mark: Some(if h.clean() {
                w::Mark::Fine
            } else {
                w::Mark::Look
            }),
        });
    }
    // I6: how still the members stood, as the engine measured it. A fact:
    // no threshold for it has been validated.
    if let Some(value) = summary(p, "Stillness") {
        checks.push(StackCheck {
            title: "Stand stillness",
            fact: value
                .split(" (I6")
                .next()
                .unwrap_or(value)
                .trim()
                .to_owned(),
            mark: None,
        });
    }
    if let Some(knee) = &p.gamut_knee {
        checks.push(StackCheck {
            title: "Colour outside sRGB",
            fact: knee.fact(),
            mark: None,
        });
    }
    if let Some((applied, fact)) = &p.fringe {
        checks.push(StackCheck {
            title: "Colour fringe refinement",
            fact: fact.clone(),
            mark: Some(if *applied {
                w::Mark::Fine
            } else {
                w::Mark::Look
            }),
        });
    }
    if let Some(plan) = p.coverage_plan {
        checks.push(coverage_check(plan));
    }
    let brackets = rail.brackets();
    let ends: Vec<String> = brackets
        .iter()
        .filter(|run| run.start == 0 || run.end == planes)
        .map(|run| format!("{}\u{2013}{}", run.start + 1, run.end))
        .collect();
    checks.push(StackCheck {
        title: "Empty planes at the ends",
        fact: if ends.is_empty() {
            "No run of near-empty planes at either end".into()
        } else {
            format!(
                "Planes {} keep almost no subject detail (display threshold, not validated)",
                ends.join(" and ")
            )
        },
        mark: None,
    });
    let first = (0..planes).find(|&plane| {
        rail.share(plane)
            .is_some_and(|share| share > rail.peak() * crate::depth_rail::NO_DETAIL_FRACTION)
    });
    let last = (0..planes).rev().find(|&plane| {
        rail.share(plane)
            .is_some_and(|share| share > rail.peak() * crate::depth_rail::NO_DETAIL_FRACTION)
    });
    checks.push(StackCheck {
        title: "Range covers the subject",
        fact: match (first, last) {
            (Some(a), Some(b)) => {
                format!("Detail begins at plane {} and ends at {}", a + 1, b + 1)
            }
            _ => "No recorded detail to place".into(),
        },
        mark: None,
    });
    checks.push(StackCheck {
        title: "Soft spots",
        fact: "Not measured for this render".into(),
        mark: None,
    });
    // Lane qf-lightwarn: the light as the render read it from the capture
    // checker's journal: changed is a look; anything else is a plain fact
    // (what was read, or not measured with no checker journal).
    checks.push(match summary(p, "Light") {
        Some(words) => match words.strip_prefix(strehl_core::light_steps::CHANGED) {
            Some(rest) => StackCheck {
                title: "Light",
                fact: rest[..1].to_uppercase() + &rest[1..],
                mark: Some(w::Mark::Look),
            },
            None => StackCheck {
                title: "Light",
                fact: words.to_owned(),
                mark: None,
            },
        },
        None => StackCheck {
            title: "Light",
            fact: "Not measured (four-shot gains only)".into(),
            mark: None,
        },
    });
    checks
}

pub(crate) struct StackCheck {
    pub(crate) title: &'static str,
    pub(crate) fact: String,
    pub(crate) mark: Option<w::Mark>,
}

impl StackCheck {
    /// The row as the agent interface reports it (Q40): the same words and
    /// mark the Checks tab draws, from the live or the replayed render log.
    pub(crate) fn public(&self) -> serde_json::Value {
        serde_json::json!({
            "title": self.title,
            "fact": self.fact,
            "mark": match &self.mark {
                Some(w::Mark::Fine) => "fine",
                Some(w::Mark::Look) => "look",
                Some(w::Mark::Failed) => "failed",
                Some(_) => "not_yet",
                None => "fact",
            },
        })
    }
}

/// The engine's own line between a precise alignment solve and one to
/// distrust: `align` says "above T_usable of 4.0 px … not a precise solve"
/// (`strehl-cli/src/align_cmd.rs`), and the render log printed only the
/// number (Q2, U23: 6.5 plane px on the 2026-11-26 dragonfly showed "all
/// placed").
pub(crate) const ALIGNMENT_USABLE_PX: f64 = 4.0;

/// The alignment row: the solve's line, and its held-out corner error
/// marked against [`ALIGNMENT_USABLE_PX`] when measured.
pub(crate) fn alignment_check(alignment: Option<&str>, held_out: Option<&str>) -> StackCheck {
    let error = held_out.and_then(|v| {
        v.split_whitespace()
            .next()
            .and_then(|n| n.parse::<f64>().ok())
    });
    let not_measured = held_out.is_some_and(|v| v.trim_start().starts_with("NOT MEASURED"));
    let mut fact = alignment
        .map(str::to_owned)
        .unwrap_or_else(|| "Not reported for this render".into());
    match (error, not_measured) {
        (Some(e), _) => fact.push_str(&format!(
            " \u{b7} held-out error {e:.1} plane px{}",
            if e > ALIGNMENT_USABLE_PX {
                format!(", above the engine's {ALIGNMENT_USABLE_PX:.0} px line for a precise solve")
            } else {
                String::new()
            }
        )),
        (None, true) => fact.push_str(" \u{b7} held-out error not measured"),
        _ => {}
    }
    StackCheck {
        title: "Alignment",
        fact,
        mark: error.map(|e| {
            if e > ALIGNMENT_USABLE_PX {
                w::Mark::Look
            } else {
                w::Mark::Fine
            }
        }),
    }
}

/// The field-of-view row (Q40): whether every frame reaches every pixel,
/// and the engine's warning when the render may be black where none does.
pub(crate) fn coverage_check(plan: crate::pipeline::CoveragePlan) -> StackCheck {
    use crate::pipeline::CoveragePlan as C;
    let (fact, mark) = match plan {
        C::Whole => ("Every frame covers the whole picture".into(), w::Mark::Fine),
        C::Scaled(k) => (
            format!(
                "Field of view scaled to {k:.4} so every frame covers every pixel ({:.1} % of the width dropped)",
                100.0 * (1.0 - k)
            ),
            w::Mark::Fine,
        ),
        C::Cropped {
            width,
            height,
            grid_width,
            grid_height,
            ..
        } => (
            format!(
                "Cropped to the {width} \u{d7} {height} every frame covers, of {grid_width} \u{d7} {grid_height}"
            ),
            w::Mark::Fine,
        ),
        C::Uncovered => (
            "No fully covered field of view fitted: parts of the picture may be black where no frame reaches".into(),
            w::Mark::Look,
        ),
    };
    StackCheck {
        title: "Field of view",
        fact,
        mark: Some(mark),
    }
}

/// What the engine's four-shot line (`four-shot groups :`, P4 step 1)
/// counts, from its per-group record: every group of the render, once.
#[derive(Clone, Debug, PartialEq, Eq)]
pub(crate) struct FourShotCounts {
    pub groups: usize,
    /// Assembled from their four shots by the gather.
    pub assembled: usize,
    /// Refused by the gate and rebuilt from where their shots landed (N11).
    pub rebuilt: usize,
    /// The rebuilt groups by how many shots they carry, most first:
    /// `(shots, groups)`.
    pub rebuilt_by_shots: Vec<(usize, usize)>,
    /// Folded as their first shot alone.
    pub one_shot: usize,
}

/// Parse the four-shot line's counts ("52 groups: 30 assembled from four
/// shots (...), 22 rebuilt from measured positions (18 from 4 shots, 3 from
/// 3 shots, 1 from 2 shots), 0 folded as one shot; refused: ..."); `None`
/// when it does not read so.
pub(crate) fn four_shot_counts(line: &str) -> Option<FourShotCounts> {
    let head = line.split(';').next()?;
    let (groups, rest) = head.split_once(" groups: ")?;
    let groups = groups.trim().parse().ok()?;
    // Split at ", " outside parentheses.
    let (mut parts, mut depth, mut start) = (Vec::new(), 0i32, 0usize);
    let bytes = rest.as_bytes();
    for (i, b) in bytes.iter().enumerate() {
        match b {
            b'(' => depth += 1,
            b')' => depth -= 1,
            b',' if depth == 0 => {
                parts.push(rest[start..i].trim());
                start = i + 1;
            }
            _ => {}
        }
    }
    parts.push(rest[start..].trim());
    let lead = |prefix: &str| -> Option<(usize, &str)> {
        parts.iter().find_map(|p| {
            let (n, words) = p.split_once(' ')?;
            words
                .starts_with(prefix)
                .then(|| n.parse().ok().map(|n| (n, &words[prefix.len()..])))
                .flatten()
        })
    };
    let (assembled, _) = lead("assembled from four shots")?;
    let (rebuilt, detail) = lead("rebuilt from measured positions")?;
    let (one_shot, _) = lead("folded as one shot")?;
    let mut rebuilt_by_shots = Vec::new();
    if let Some(inner) = detail
        .trim()
        .strip_prefix('(')
        .and_then(|d| d.strip_suffix(')'))
    {
        for item in inner.split(", ") {
            let (n, shots) = item.split_once(" from ")?;
            let shots = shots.strip_suffix(" shots")?;
            rebuilt_by_shots.push((shots.trim().parse().ok()?, n.trim().parse().ok()?));
        }
    }
    (assembled + rebuilt + one_shot == groups).then_some(FourShotCounts {
        groups,
        assembled,
        rebuilt,
        rebuilt_by_shots,
        one_shot,
    })
}

/// The four-shot row from the engine's own counts ([`FourShotCounts`]):
/// how many planes were assembled from four shots, rebuilt from where their
/// shots landed (with how many shots they carry) and folded from one shot,
/// each plane from one shot named with the engine's reason as
/// [`four_shot_check`] names it. The per-plane lines only name planes; the
/// numbers are the line's.
pub(crate) fn four_shot_check_counted(
    counts: &FourShotCounts,
    demoted: &std::collections::BTreeMap<usize, String>,
    rebuilt: &std::collections::BTreeSet<usize>,
) -> StackCheck {
    let mut fact = format!(
        "{} of {} planes assembled from four shots",
        counts.assembled, counts.groups
    );
    if counts.rebuilt > 0 {
        let by: Vec<String> = counts
            .rebuilt_by_shots
            .iter()
            .map(|(shots, n)| format!("{n} from {shots} shots"))
            .collect();
        fact.push_str(&format!(
            " \u{b7} {} rebuilt from where their shots landed{}",
            counts.rebuilt,
            if by.is_empty() {
                String::new()
            } else {
                format!(" ({})", by.join(", "))
            }
        ));
    }
    if counts.one_shot > 0 {
        fact.push_str(&format!(" \u{b7} {} from one shot", counts.one_shot));
        let single: Vec<String> = demoted
            .iter()
            .filter(|(f, _)| !rebuilt.contains(f))
            .take(3)
            .map(|(frame, why)| format!("plane {}: {why}", frame + 1))
            .collect();
        if !single.is_empty() {
            fact.push_str(&format!(": {}", single.join("; ")));
        }
    }
    StackCheck {
        title: "Four-shot planes",
        fact,
        mark: Some(if counts.one_shot == 0 {
            w::Mark::Fine
        } else {
            w::Mark::Look
        }),
    }
}

/// The four-shot row (Q29) of a render without the engine's four-shot line:
/// planes assembled from four shots, and those stacked from their first
/// member alone, each named with the engine's reason (X60): the first three,
/// then a count by kind. A rebuilt plane counts as one from four shots
/// here, whatever it carries; [`four_shot_check_counted`] says what it
/// carries.
pub(crate) fn four_shot_check(
    groups: usize,
    demoted: &std::collections::BTreeMap<usize, String>,
    rebuilt: &std::collections::BTreeSet<usize>,
) -> StackCheck {
    /// Planes named with their reason before the rest are counted.
    const NAMED: usize = 3;
    // A refused plane rebuilt from where its shots landed (N11) keeps its
    // four shots' light.
    let single: Vec<(usize, &String)> = demoted
        .iter()
        .filter(|(f, _)| !rebuilt.contains(f))
        .map(|(f, why)| (*f, why))
        .collect();
    let remade = demoted.keys().filter(|f| rebuilt.contains(f)).count();
    let one = single.len().min(groups);
    let mut fact = format!("{} of {groups} planes from four shots", groups - one);
    if remade > 0 {
        fact.push_str(&format!(
            " \u{b7} {remade} of them rebuilt from where their shots landed"
        ));
    }
    if one > 0 {
        // The engine's frame index is zero-based; planes are numbered as
        // the rail numbers them, from 1.
        let named: Vec<String> = single
            .iter()
            .take(NAMED)
            .map(|(frame, why)| format!("plane {} from one shot: {why}", frame + 1))
            .collect();
        fact.push_str(&format!(" \u{b7} {}", named.join("; ")));
        let rest = &single[NAMED.min(single.len())..];
        if !rest.is_empty() {
            let (mut slipped, mut local, mut other) = (0, 0, 0);
            for (_, why) in rest {
                if why.contains("slipped by a whole photosite") {
                    slipped += 1;
                } else if why.contains("disagree locally") {
                    local += 1;
                } else {
                    other += 1;
                }
            }
            let kinds: Vec<String> = [
                (local, "where the members disagreed locally"),
                (slipped, "where a shot slipped a whole photosite"),
                (
                    other,
                    if other == 1 {
                        "for another reason"
                    } else {
                        "for other reasons"
                    },
                ),
            ]
            .into_iter()
            .filter(|(n, _)| *n > 0)
            .map(|(n, why)| format!("{n} {why}"))
            .collect();
            fact.push_str(&format!(
                "; {} more from one shot ({})",
                rest.len(),
                kinds.join(", ")
            ));
        }
    }
    StackCheck {
        title: "Four-shot planes",
        fact,
        mark: Some(if one == 0 {
            w::Mark::Fine
        } else {
            w::Mark::Look
        }),
    }
}

#[cfg(test)]
#[path = "run-record-tests.rs"]
mod tests;
