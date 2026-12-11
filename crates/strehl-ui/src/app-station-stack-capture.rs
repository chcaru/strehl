//! The Stack station's **Capture** tab (X8): the capture's events follow the
//! stack. The journal is read once per stack and document on a worker
//! (`run-events.rs`); painting reads the kept record and allocates nothing
//! per event beyond the rows on screen.
use super::*;
use crate::jobs::{self, Task};
use crate::run_events::{CaptureEvent, CaptureRecord, Weight};
use crate::studio_theme::{self, scale};
use crate::studio_widgets as w;
use eframe::egui::Rect;
use std::path::PathBuf;
use std::sync::Arc;

/// The journal behind the open stack, read on a worker.
#[derive(Default)]
pub(crate) struct CaptureEvents {
    key: Option<(PathBuf, u64)>,
    task: Option<Task<Option<CaptureRecord>>>,
    pub(crate) record: Option<Arc<CaptureRecord>>,
    pub(crate) error: Option<String>,
    /// C8 step 7, lane c8b: the stillness trace from the render's per-group
    /// record beside its output (and the capture's journal for its holds):
    /// keyed by the record's path, its size and time, so a record written
    /// when the render ends is read then. Looked at once a second at most.
    trace_key: Option<(PathBuf, Option<(u64, std::time::SystemTime)>)>,
    trace_checked: Option<std::time::Instant>,
    trace_task: Option<Task<Option<strehl_cli::stillness_trace::Trace>>>,
    pub(crate) trace: Option<Arc<strehl_cli::stillness_trace::Trace>>,
    pub(crate) trace_error: Option<String>,
    /// The stack's render left no per-group record (lane c8b: said plainly
    /// rather than showing nothing).
    pub(crate) trace_missing: bool,
    /// Fixtures only (`--capture-fixture plan+stack-trace`): the tab is drawn
    /// from a fabricated journal and record without a stack open.
    pub(crate) fixture: bool,
}

/// The fixture behind `plan+stack-trace` (review of c8b: the tab opens only
/// on a click with a stack open): a 60-group four-shot stack, 20 s a group,
/// held by "Heating" with its cap releasing it from plane 41; planes 26 to
/// 37 shaken. A version-2 record with member times and sigmas.
pub(crate) fn trace_fixture() -> (CaptureRecord, strehl_cli::stillness_trace::Trace) {
    use serde_json::json;
    let t0: u64 = 1_796_900_000_000;
    let at = |plane: u64| t0 + 60_000 + plane * 20_000;
    let mut groups = Vec::new();
    for p in 1..=60u64 {
        let shake = if (26..=37).contains(&p) { 0.35 } else { 0.08 };
        let w = |k: u64| ((p * 37 + k * 11) % 17) as f64 / 8.0 - 1.0;
        let members: Vec<serde_json::Value> = (2..=4u64)
            .map(|m| {
                let base = [[0.0, -1.0], [1.0, -1.0], [1.0, 0.0]][(m - 2) as usize];
                let pos = [base[0] + shake * w(m), base[1] + shake * w(m + 5)];
                json!({"member": m, "offset": [base[0] as i64, base[1] as i64],
                    "residual": [pos[0] - base[0], pos[1] - base[1]], "position": pos,
                    "structure": 1.0, "gain": 1.0, "sigma": [0.01, 0.01],
                    "captured_unix_ms": at(p) + (m - 1) * 2500})
            })
            .collect();
        groups.push(
            json!({"frame": p - 1, "plane": p, "group_id": format!("g{p}"),
            "captured_unix_ms": at(p) + 7500, "member1_captured_unix_ms": at(p),
            "measured_by": "windows", "members": members, "verdict": "assembled",
            "members_used": 4}),
        );
    }
    let record = json!({"version": 2, "groups": groups});
    let events = [
        json!({"event":"created","unix_ms":t0,"data":{}}),
        json!({"event":"hold_applied","unix_ms":t0 + 1000,"data":{"name":"Heating","route":"command","on":"host","held_at_unix_ms":t0 + 1000,"outcome":"held","on_fail":"stop"}}),
        json!({"event":"holds_settled","unix_ms":t0 + 31_000,"data":{"settled_at_unix_ms":t0 + 31_000,"holds":["Heating"]}}),
        json!({"event":"hold_marked","unix_ms":at(41),"data":{"name":"Heating","from_plane":41,"reason":"cap"}}),
        json!({"event":"hold_released","unix_ms":at(60) + 30_000,"data":{"name":"Heating","route":"command","held_at_unix_ms":t0 + 1000,"settled_at_unix_ms":t0 + 31_000,"released_at_unix_ms":at(41),"ended":"cap","outcome":"held"}}),
        json!({"event":"holds","unix_ms":at(60) + 30_001,"data":{"held":false,"holds":[{"name":"Heating","route":"command","ended":"cap","outcome":"held"}]}}),
    ];
    let journal: String = events.iter().map(|e| e.to_string() + "\n").collect();
    let trace = strehl_cli::stillness_trace::trace(&record, Some(&journal))
        .expect("the fixture's record reads");
    (crate::run_events::read(&journal), trace)
}

impl StrehlApp {
    /// `--capture-fixture plan+stack-trace`: the Stack station's Capture tab
    /// from [`trace_fixture`].
    pub(crate) fn load_stack_trace_fixture(&mut self) {
        let (record, trace) = trace_fixture();
        let c = &mut self.stack_station.capture;
        c.record = Some(Arc::new(record));
        c.trace = Some(Arc::new(trace));
        c.fixture = true;
        self.stack_station.tab = super::station_stack::StationTab::Capture;
    }
}

/// What the tab says when the stack's render left no per-group record.
pub(crate) const NO_RECORD: &str = "No stillness trace: this render left no record of its four-shot groups. Only a four-shot stack rendered by this version keeps one beside its photograph.";

/// Reads a render's per-group record and the capture's journal into the
/// stillness trace; `Ok(None)` when the render wrote no record.
fn read_trace(
    record: &std::path::Path,
    capture: Option<&std::path::Path>,
) -> anyhow::Result<Option<strehl_cli::stillness_trace::Trace>> {
    use anyhow::Context;
    if !record.is_file() {
        return Ok(None);
    }
    anyhow::ensure!(
        std::fs::metadata(record)?.len() <= 64 << 20,
        "the per-group record is too large"
    );
    let value: serde_json::Value =
        serde_json::from_slice(&std::fs::read(record).context("reading the per-group record")?)
            .context("the per-group record is not JSON")?;
    let journal = capture
        .map(|c| c.join(crate::run_events::FILE_NAME))
        .filter(|j| j.is_file() && std::fs::metadata(j).is_ok_and(|m| m.len() <= 256 << 20))
        .and_then(|j| std::fs::read_to_string(j).ok());
    strehl_cli::stillness_trace::trace(&value, journal.as_deref()).map(Some)
}

impl CaptureEvents {
    /// Follow `source` (the stack's capture folder) for document `epoch`:
    /// a new key starts one read; the same key costs a comparison.
    pub(crate) fn follow(&mut self, source: Option<&std::path::Path>, epoch: u64) {
        let key = source.map(|s| (s.to_path_buf(), epoch));
        if key == self.key {
            return;
        }
        self.key = key.clone();
        self.record = None;
        self.error = None;
        if let Some(task) = self.task.take() {
            task.cancel();
        }
        if let Some((folder, _)) = key {
            self.task = Some(jobs::spawn_task("strehl-capture-events", move |_| {
                crate::run_events::read_folder(&folder)
            }));
        }
    }

    /// Take a finished read; true when something changed.
    pub(crate) fn poll(&mut self) -> bool {
        let Some(task) = &self.task else {
            return false;
        };
        match task.receiver.try_recv() {
            Ok(result) => {
                self.task = None;
                match result {
                    Ok(record) => self.record = record.map(Arc::new),
                    Err(error) => self.error = Some(error),
                }
                true
            }
            Err(std::sync::mpsc::TryRecvError::Disconnected) => {
                self.task = None;
                true
            }
            Err(std::sync::mpsc::TryRecvError::Empty) => false,
        }
    }

    pub(crate) fn pending(&self) -> bool {
        self.task.is_some()
    }

    /// Follow the render's per-group record (`record`) for the trace; at
    /// most one look at the file a second.
    pub(crate) fn follow_trace(
        &mut self,
        record: Option<&std::path::Path>,
        capture: Option<&std::path::Path>,
    ) {
        let now = std::time::Instant::now();
        let same_path = self.trace_key.as_ref().map(|(p, _)| p.as_path()) == record;
        if same_path
            && self
                .trace_checked
                .is_some_and(|t| now.duration_since(t) < std::time::Duration::from_secs(1))
        {
            return;
        }
        self.trace_checked = Some(now);
        let key = record.map(|r| {
            let stamp = std::fs::metadata(r)
                .ok()
                .and_then(|m| Some((m.len(), m.modified().ok()?)));
            (r.to_path_buf(), stamp)
        });
        if key == self.trace_key {
            return;
        }
        self.trace_key = key.clone();
        self.trace = None;
        self.trace_error = None;
        self.trace_missing = matches!(key, Some((_, None)));
        if let Some(task) = self.trace_task.take() {
            task.cancel();
        }
        if let Some((record, Some(_))) = key {
            let capture = capture.map(std::path::Path::to_path_buf);
            self.trace_task = Some(jobs::spawn_task("strehl-stillness-trace", move |_| {
                read_trace(&record, capture.as_deref())
            }));
        }
    }

    /// Take a finished trace; true when something changed.
    pub(crate) fn poll_trace(&mut self) -> bool {
        let Some(task) = &self.trace_task else {
            return false;
        };
        match task.receiver.try_recv() {
            Ok(result) => {
                self.trace_task = None;
                match result {
                    Ok(trace) => self.trace = trace.map(Arc::new),
                    Err(error) => self.trace_error = Some(error),
                }
                true
            }
            Err(std::sync::mpsc::TryRecvError::Disconnected) => {
                self.trace_task = None;
                true
            }
            Err(std::sync::mpsc::TryRecvError::Empty) => false,
        }
    }
}

/// "+12:31" from the capture's start.
fn offset(at_s: f64) -> String {
    let s = at_s.max(0.0).round() as u64;
    if s >= 3600 {
        format!("+{}:{:02}:{:02}", s / 3600, (s % 3600) / 60, s % 60)
    } else {
        format!("+{}:{:02}", s / 60, s % 60)
    }
}

impl StrehlApp {
    /// The capture folder behind the open stack.
    fn stack_capture_folder(&self) -> Option<PathBuf> {
        self.expected_run
            .as_ref()
            .map(|run| run.source.clone())
            .or_else(|| self.stack.as_ref().map(|stack| stack.directory.clone()))
    }

    /// Keep the Capture tab's record current; once a frame on the station.
    pub(super) fn stack_capture_tick(&mut self, ctx: &egui::Context) {
        let folder = self.stack_capture_folder();
        // C8 step 7, lane c8b: the render's per-group record, beside its
        // output.
        let record = self
            .expected_run
            .as_ref()
            .map(|run| strehl_cli::stillness_trace::record_path(&run.output));
        let events = &mut self.stack_station.capture;
        events.follow(folder.as_deref(), self.epoch);
        events.follow_trace(record.as_deref(), folder.as_deref());
        let traced = events.poll_trace();
        if events.poll() || traced {
            ctx.request_repaint();
        } else if events.pending() || events.trace_task.is_some() {
            ctx.request_repaint_after(std::time::Duration::from_millis(100));
        }
    }

    /// Events that need a look, for the tab's badge.
    pub(super) fn stack_capture_looks(&self) -> usize {
        self.stack_station
            .capture
            .record
            .as_ref()
            .map_or(0, |r| r.looks())
    }

    /// The held plane's capture events, for the control strip (from 1).
    pub(super) fn stack_plane_events(&self, plane: usize) -> Vec<CaptureEvent> {
        self.stack_station
            .capture
            .record
            .as_ref()
            .map(|r| r.of_plane(plane).cloned().collect())
            .unwrap_or_default()
    }

    pub(super) fn stack_capture_body(&mut self, ui: &mut egui::Ui) {
        let t = studio_theme::tokens(ui.ctx());
        let rect = ui.max_rect();
        let mut child = ui.new_child(
            egui::UiBuilder::new()
                .max_rect(rect.shrink2(egui::vec2(16.0, 0.0)))
                .layout(egui::Layout::top_down(egui::Align::Min)),
        );
        let ui = &mut child;
        ui.add_space(14.0);
        let events = &self.stack_station.capture;
        let Some(record) = events.record.clone() else {
            let words = if events.pending() {
                "Reading the capture's journal\u{2026}".to_owned()
            } else if let Some(error) = &events.error {
                format!("The capture's journal could not be read: {error}")
            } else {
                "This stack's folder has no capture journal: it was not captured by Strehl's \
                 camera host, or its journal was not kept."
                    .to_owned()
            };
            ui.add(
                egui::Label::new(egui::RichText::new(words).size(scale::BODY).color(t.ink2)).wrap(),
            );
            return;
        };
        let looks = record.looks();
        let notes = record.events.len() - looks;
        // The verdict, as Checks draws it: a light numeral, the statement,
        // the capture's headline.
        let (verdict, _) =
            ui.allocate_exact_size(egui::vec2(ui.available_width(), 74.0), egui::Sense::hover());
        let numeral = w::text_galley(
            ui,
            &looks.to_string(),
            crate::studio_fonts::Face::Light,
            56.0,
        );
        w::paint_galley_at(
            ui.painter(),
            verdict.left(),
            verdict.top() + 28.0,
            &numeral,
            if looks > 0 { t.warn } else { t.ok },
        );
        let x = verdict.left() + numeral.size().x + 14.0;
        let statement = w::text_galley(
            ui,
            &format!(
                "capture event{} worth a look",
                if looks == 1 { "" } else { "s" }
            ),
            crate::studio_fonts::Face::Strong,
            scale::STATEMENT,
        );
        w::paint_galley_at(ui.painter(), x, verdict.top() + 16.0, &statement, t.ink);
        let headline = ui.painter().layout(
            record.headline(),
            egui::FontId::proportional(scale::SECONDARY),
            t.ink2,
            verdict.right() - x,
        );
        ui.painter()
            .galley(egui::pos2(x, verdict.top() + 30.0), headline, t.ink2);
        ui.add_space(8.0);
        // The groups by tier, and the retakes by kind.
        let mut facts: Vec<String> = record
            .tiers
            .iter()
            .map(|tier| {
                let mut line = format!(
                    "{}: {} at {}, {} kept",
                    if tier.name == "base" {
                        "Base groups".to_owned()
                    } else {
                        format!("{} groups", capitalise(&tier.name))
                    },
                    tier.groups,
                    tier.shutter.as_deref().unwrap_or("an unrecorded shutter"),
                    tier.kept
                );
                if let Some(s) = tier.median_group_s {
                    line.push_str(&format!(" \u{b7} the camera took {s:.1} s a group"));
                }
                line
            })
            .collect();
        if !record.retake_kinds.is_empty() {
            let kinds: Vec<String> = record
                .retake_kinds
                .iter()
                .map(|(kind, n)| format!("{n} {kind}"))
                .collect();
            facts.push(format!("Retakes: {}", kinds.join("; ")));
        }
        if let Some(rate) = record.planes_per_minute {
            facts.push(format!("{rate:.1} planes a minute"));
        }
        // C8, lane c8b: the line for the stack's holds.
        for line in &record.holds {
            facts.push(format!("Holds: {line}"));
        }
        for fact in facts {
            ui.add(
                egui::Label::new(
                    egui::RichText::new(fact)
                        .size(scale::SECONDARY)
                        .color(t.ink2),
                )
                .wrap(),
            );
        }
        // C8 step 7, lane c8b: the stillness trace along the stack.
        if let Some(trace) = events.trace.clone() {
            ui.add_space(8.0);
            trace_plot(ui, &t, &trace);
        } else if let Some(error) = &events.trace_error {
            ui.add_space(6.0);
            ui.label(
                egui::RichText::new(format!("The stillness trace could not be read: {error}"))
                    .size(scale::SECONDARY)
                    .color(t.warn),
            );
        } else if events.trace_missing {
            ui.add_space(6.0);
            ui.add(
                egui::Label::new(
                    egui::RichText::new(NO_RECORD)
                        .size(scale::SECONDARY)
                        .color(t.ink2),
                )
                .wrap(),
            );
        }
        ui.add_space(10.0);
        let mut hold = None;
        egui::ScrollArea::vertical()
            .id_salt("stack-capture-events")
            .auto_shrink([false, false])
            .max_height((ui.available_height() - 28.0).max(80.0))
            .show(ui, |ui| {
                for (weight, title) in [(Weight::Look, "Worth a look"), (Weight::Note, "Notes")] {
                    let count = record.events.iter().filter(|e| e.weight == weight).count();
                    if count == 0 {
                        continue;
                    }
                    w::section(ui, title, |ui| {
                        ui.label(
                            egui::RichText::new(count.to_string())
                                .size(scale::SECONDARY)
                                .color(t.ink3),
                        );
                    });
                    for event in record.events.iter().filter(|e| e.weight == weight) {
                        if let Some(plane) = event_row(ui, &t, event) {
                            hold = Some(plane);
                        }
                    }
                    ui.add_space(8.0);
                }
            });
        ui.label(
            egui::RichText::new(format!(
                "{} routine events (focus moves, exposures, groups) are not listed{}",
                record.routine,
                if notes + looks == 0 {
                    "; nothing else happened"
                } else {
                    ""
                }
            ))
            .size(scale::SECONDARY)
            .color(t.ink3),
        );
        if let Some(plane) = hold {
            let station = &mut self.stack_station;
            if plane >= 1 && plane <= station.lens.planes() {
                station.lens.hold(plane - 1);
                station.mode = super::station_stack::Lens::Plane;
            }
        }
    }
}

fn capitalise(word: &str) -> String {
    let mut chars = word.chars();
    chars
        .next()
        .map(|c| c.to_uppercase().chain(chars).collect())
        .unwrap_or_default()
}

/// One ruled event row: the plane (a link that holds it), the time from the
/// start, the words. Returns the plane (from 1) when its link is clicked.
fn event_row(ui: &mut egui::Ui, t: &studio_theme::Tokens, event: &CaptureEvent) -> Option<usize> {
    let width = ui.available_width();
    let text = ui.painter().layout(
        event.text.clone(),
        egui::FontId::proportional(scale::SECONDARY),
        t.ink,
        width - 112.0,
    );
    let height = (text.size().y + 14.0).max(30.0);
    let sense = if event.plane.is_some() {
        egui::Sense::click()
    } else {
        egui::Sense::hover()
    };
    let (row, hit) = ui.allocate_exact_size(egui::vec2(width, height), sense);
    if hit.hovered() && event.plane.is_some() {
        ui.painter().rect_filled(row, 0.0, t.raised);
    }
    let mark = if event.weight == Weight::Look {
        w::Mark::Look
    } else {
        w::Mark::NotYet
    };
    w::paint_mark(
        ui.painter(),
        egui::pos2(row.left() + 5.0, row.top() + 14.0),
        mark,
        t,
    );
    let label = event
        .plane
        .map_or_else(|| "capture".to_owned(), |p| format!("plane {p}"));
    ui.painter().text(
        egui::pos2(row.left() + 16.0, row.top() + 7.0),
        egui::Align2::LEFT_TOP,
        label,
        egui::FontId::proportional(scale::SECONDARY),
        if event.plane.is_some() {
            t.accent
        } else {
            t.ink3
        },
    );
    ui.painter().text(
        egui::pos2(row.left() + 16.0, row.top() + 21.0),
        egui::Align2::LEFT_TOP,
        offset(event.at_s),
        egui::FontId::monospace(scale::HINT),
        t.ink3,
    );
    ui.painter()
        .galley(egui::pos2(row.left() + 108.0, row.top() + 7.0), text, t.ink);
    let rule = Rect::from_min_max(
        egui::pos2(row.left(), row.bottom() - 1.0),
        row.right_bottom(),
    );
    ui.painter().rect_filled(rule, 0.0, t.line);
    let hit = if event.plane.is_some() {
        hit.on_hover_text("Hold this plane beside the photograph")
    } else {
        hit
    };
    (hit.clicked()).then_some(event.plane).flatten()
}

/// C8 step 7, lane c8b: the stillness trace, drawn along the stack. Each
/// group's shots, how far they landed from their usual places (photosites
/// rms), against capture time; the usual level and the limit as hairlines;
/// spans less still shaded; the spans each hold covered as ruled bands
/// beneath; marks as ticks. Square and ruled; no allocation beyond the
/// points on screen.
fn trace_plot(
    ui: &mut egui::Ui,
    t: &studio_theme::Tokens,
    trace: &strehl_cli::stillness_trace::Trace,
) {
    let points: Vec<(u64, f64, bool)> = trace
        .groups
        .iter()
        .filter_map(|g| Some((g.at_unix_ms?, g.score?, g.less_still)))
        .collect();
    let lanes = {
        let mut names: Vec<&str> = trace.spans.iter().map(|s| s.name.as_str()).collect();
        names.dedup();
        names.len()
    };
    let lane_h = 9.0;
    let plot_h = 92.0;
    let width = ui.available_width();
    let (rect, response) = ui.allocate_exact_size(
        egui::vec2(width, plot_h + 18.0 + lanes as f32 * (lane_h + 3.0)),
        egui::Sense::hover(),
    );
    let painter = ui.painter_at(rect);
    let label = |text: &str, pos: egui::Pos2, align: egui::Align2, color| {
        painter.text(pos, align, text, egui::FontId::proportional(10.5), color);
    };
    label(
        "Stillness along the stack",
        rect.left_top(),
        egui::Align2::LEFT_TOP,
        t.ink2,
    );
    let plot = egui::Rect::from_min_size(
        rect.left_top() + egui::vec2(0.0, 14.0),
        egui::vec2(width, plot_h),
    );
    painter.rect_stroke(
        plot,
        0.0,
        egui::Stroke::new(1.0_f32, t.ink3),
        egui::StrokeKind::Inside,
    );
    if points.len() < 2 {
        label(
            "Too few measured groups to draw",
            plot.center(),
            egui::Align2::CENTER_CENTER,
            t.ink3,
        );
    } else {
        let (t0, t1) = points
            .iter()
            .fold((u64::MAX, 0u64), |(a, b), p| (a.min(p.0), b.max(p.0)));
        let t1 = t1.max(t0 + 1);
        let top = points
            .iter()
            .map(|p| p.1)
            .chain(trace.limit)
            .fold(0.05f64, f64::max)
            * 1.15;
        let x = |ms: u64| {
            plot.left()
                + 4.0
                + (plot.width() - 8.0) * ((ms.saturating_sub(t0)) as f32 / (t1 - t0) as f32)
        };
        let y =
            |v: f64| plot.bottom() - 2.0 - (plot.height() - 4.0) * (v / top).clamp(0.0, 1.0) as f32;
        for run in &trace.less_still {
            if let (Some(a), Some(b)) = (run.from_unix_ms, run.to_unix_ms) {
                let r = egui::Rect::from_x_y_ranges(
                    x(a).min(x(b))..=x(b).max(x(a) + 2.0),
                    plot.y_range(),
                );
                painter.rect_filled(r, 0.0, t.warn.gamma_multiply(0.18));
            }
        }
        for (value, color) in [(trace.baseline, t.ink3), (trace.limit, t.warn)] {
            if let Some(v) = value {
                painter.hline(
                    plot.x_range(),
                    y(v),
                    egui::Stroke::new(1.0_f32, color.gamma_multiply(0.7)),
                );
            }
        }
        let line: Vec<egui::Pos2> = points.iter().map(|p| egui::pos2(x(p.0), y(p.1))).collect();
        painter.add(egui::Shape::line(line, egui::Stroke::new(1.0_f32, t.ink2)));
        for p in &points {
            let c = egui::pos2(x(p.0), y(p.1));
            painter.rect_filled(
                egui::Rect::from_center_size(c, egui::vec2(3.0, 3.0)),
                0.0,
                if p.2 { t.warn } else { t.ink },
            );
        }
        for m in &trace.marks {
            if let Some(at) = m.at_unix_ms {
                painter.vline(x(at), plot.y_range(), egui::Stroke::new(1.0_f32, t.bad));
            }
        }
        let mut lane = 0usize;
        let mut seen: Vec<&str> = Vec::new();
        for span in &trace.spans {
            let i = match seen.iter().position(|n| *n == span.name) {
                Some(i) => i,
                None => {
                    seen.push(&span.name);
                    lane = seen.len() - 1;
                    lane
                }
            };
            let top_y = plot.bottom() + 4.0 + i as f32 * (lane_h + 3.0);
            let a = x(span.from_unix_ms.max(t0));
            let b = x(span.to_unix_ms.unwrap_or(t1).min(t1));
            let band = egui::Rect::from_x_y_ranges(a..=b.max(a + 2.0), top_y..=top_y + lane_h);
            painter.rect_filled(band, 0.0, t.accent.gamma_multiply(0.35));
            painter.rect_stroke(
                band,
                0.0,
                egui::Stroke::new(1.0_f32, t.accent),
                egui::StrokeKind::Inside,
            );
            label(
                &format!("{} held", span.name),
                band.left_center() + egui::vec2(3.0, 0.0),
                egui::Align2::LEFT_CENTER,
                t.ink,
            );
        }
        let _ = lane;
        label(
            &format!("{top:.2} px"),
            plot.right_top() + egui::vec2(-3.0, 2.0),
            egui::Align2::RIGHT_TOP,
            t.ink3,
        );
        if let Some(pos) = response.hover_pos()
            && plot.contains(pos)
            && let Some((i, _)) = points
                .iter()
                .enumerate()
                .map(|(i, p)| (i, (x(p.0) - pos.x).abs()))
                .min_by(|a, b| a.1.total_cmp(&b.1))
        {
            let g = trace
                .groups
                .iter()
                .filter(|g| g.at_unix_ms.is_some() && g.score.is_some())
                .nth(i);
            if let Some(g) = g {
                response.clone().on_hover_text(format!(
                    "Plane {}: shots {:.2} photosite rms from their usual places",
                    g.plane.map_or("?".into(), |p| p.to_string()),
                    g.score.unwrap_or(0.0)
                ));
            }
        }
    }
    for line in &trace.lines {
        ui.add(
            egui::Label::new(
                egui::RichText::new(line)
                    .size(scale::SECONDARY)
                    .color(t.ink2),
            )
            .wrap(),
        );
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Lane c8b: a stack whose render left no per-group record says so; one
    /// that has it is read (once a second the file is looked at again).
    #[test]
    fn a_stack_without_a_record_says_so_and_one_with_it_is_read() {
        let dir = std::env::temp_dir().join(format!(
            "strehl-trace-missing-{}-{}",
            std::process::id(),
            std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .unwrap()
                .as_nanos()
        ));
        std::fs::create_dir_all(&dir).unwrap();
        let record = strehl_cli::stillness_trace::record_path(&dir.join("result.tiff"));
        let mut events = CaptureEvents::default();
        events.follow_trace(Some(&record), None);
        assert!(events.trace_missing && events.trace.is_none());
        assert!(NO_RECORD.starts_with("No stillness trace"));
        let groups: Vec<serde_json::Value> = (1..=8u64)
            .map(|p| {
                serde_json::json!({"frame": p - 1, "plane": p, "captured_unix_ms": 1000 * p,
                    "members": (2..=4u64).map(|m| serde_json::json!({"member": m,
                        "offset": [0, 0], "residual": [0.01 * m as f64, 0.0],
                        "position": [0.01 * m as f64, 0.0], "structure": 1.0, "gain": 1.0}))
                        .collect::<Vec<_>>()})
            })
            .collect();
        std::fs::write(
            &record,
            serde_json::to_vec(&serde_json::json!({"version": 1, "groups": groups})).unwrap(),
        )
        .unwrap();
        events.trace_checked = None;
        events.follow_trace(Some(&record), None);
        assert!(!events.trace_missing);
        let end = std::time::Instant::now() + std::time::Duration::from_secs(20);
        while events.trace.is_none() && std::time::Instant::now() < end {
            events.poll_trace();
            std::thread::sleep(std::time::Duration::from_millis(20));
        }
        assert_eq!(events.trace.as_ref().map(|t| t.groups.len()), Some(8));
        let _ = std::fs::remove_dir_all(&dir);
    }
}
