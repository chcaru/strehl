//! The rig log page (X17), in the Library's canvas: small ruled charts of
//! the rig's measurements over time, one point per stack, with the owner's
//! notes of changes as rules across them, and a before/after comparison per
//! setup around the chosen note (`rig-log.rs` says what is comparable).
//!
//! Work: the capture journals are read on one worker when the page opens
//! (and again when the catalog changes); the renders' records come from the
//! Library's cache (`depth-signature.rs`), asked for here. Painting reads
//! the joined points; nothing per frame reads a file.
use super::*;
use crate::jobs::{self, Task};
use crate::rig_log::{self, Metric, RecordFigures, RigEntry, RigPoint, Setup};
use crate::run_events::CaptureRecord;
use crate::studio_theme::{self, scale};
use crate::studio_widgets as w;
use crate::workspace_history::{NodeId, NodeKind};
use eframe::egui::{Color32, Rect, Stroke};
use std::path::PathBuf;
use std::sync::Arc;

/// A stack with a capture journal: its id, "subject · stack", its newest
/// saved render's folder, and the journal read.
type Journal = (NodeId, String, Option<PathBuf>, Arc<CaptureRecord>);

#[derive(Default)]
pub(super) struct RigLogState {
    /// The page is shown in place of the Library's grid.
    pub(super) open: bool,
    opened: bool,
    path: Option<PathBuf>,
    entries: Vec<RigEntry>,
    error: Option<String>,
    task: Option<Task<Vec<Journal>>>,
    /// The catalog revision the journals were read for.
    read_for: Option<u64>,
    journals: Vec<Journal>,
    /// Points joined for (journals generation, records revision).
    key: Option<(u64, u64)>,
    generation: u64,
    points: Vec<RigPoint>,
    selected: Option<usize>,
    draft_date: String,
    draft_text: String,
}

/// "2026-12-12" in local time.
fn day_of(unix: u64) -> String {
    chrono::DateTime::from_timestamp(unix as i64, 0)
        .map(|t| {
            t.with_timezone(&chrono::Local)
                .format("%Y-%m-%d")
                .to_string()
        })
        .unwrap_or_default()
}

/// Local noon of "YYYY-MM-DD".
fn unix_of(day: &str) -> Option<u64> {
    let date = chrono::NaiveDate::parse_from_str(day.trim(), "%Y-%m-%d").ok()?;
    let noon = date.and_hms_opt(12, 0, 0)?;
    let local = noon.and_local_timezone(chrono::Local).earliest()?;
    u64::try_from(local.timestamp()).ok()
}

/// The journals of every stack that has one (on the worker).
fn read_journals(stacks: Vec<(NodeId, String, PathBuf, Option<PathBuf>)>) -> Vec<Journal> {
    let mut out = Vec::new();
    for (id, name, source, render) in stacks {
        if let Ok(Some(record)) = crate::run_events::read_folder(&source)
            && record.started_ms.is_some()
        {
            out.push((id, name, render, Arc::new(record)));
        }
    }
    out
}

impl StrehlApp {
    fn rig_log_stacks(&self) -> Vec<(NodeId, String, PathBuf, Option<PathBuf>)> {
        let catalog = &self.catalog;
        let mut out = Vec::new();
        for node in catalog.nodes.iter().filter(|n| n.kind == NodeKind::Stack) {
            let Some(draft) = &node.stack else {
                continue;
            };
            let subject = {
                let mut at = node.parent;
                let mut name = None;
                for _ in 0..64 {
                    let Some(parent) = at.and_then(|id| catalog.node(id)) else {
                        break;
                    };
                    if parent.kind == NodeKind::Subject {
                        name = Some(parent.name.clone());
                        break;
                    }
                    at = parent.parent;
                }
                name
            };
            let render =
                node.revisions
                    .iter()
                    .rev()
                    .find(|d| {
                        catalog.runs.iter().any(|r| {
                            &r.directory == *d && r.status == "Saved" && r.imported.is_none()
                        })
                    })
                    .cloned();
            let name = match subject {
                Some(subject) => format!("{subject} \u{b7} {}", node.name),
                None => node.name.clone(),
            };
            out.push((node.id, name, draft.source.clone(), render));
        }
        out
    }

    /// Open the notes file once, start the journals' read when the catalog
    /// changed, collect it, and ask for the renders' records.
    pub(super) fn rig_log_tick(&mut self, ctx: &egui::Context, revision: u64) {
        if !self.rig_log.opened {
            self.rig_log.opened = true;
            self.rig_log.path = self.catalog.path.as_deref().and_then(rig_log::path_beside);
            if let Some(path) = &self.rig_log.path {
                match rig_log::load(path) {
                    Ok(entries) => {
                        // The newest change is compared first.
                        self.rig_log.selected = entries.len().checked_sub(1);
                        self.rig_log.entries = entries;
                    }
                    Err(error) => self.rig_log.error = Some(format!("{error:#}")),
                }
            }
            self.rig_log.draft_date = day_of(crate::workspace_history::timestamp());
        }
        if self.rig_log.read_for != Some(revision) && self.rig_log.task.is_none() {
            self.rig_log.read_for = Some(revision);
            let stacks = self.rig_log_stacks();
            self.rig_log.task = Some(jobs::spawn_task("strehl-rig-log", move |_| {
                Ok(read_journals(stacks))
            }));
        }
        if let Some(task) = &self.rig_log.task {
            match task.receiver.try_recv() {
                Ok(result) => {
                    self.rig_log.task = None;
                    match result {
                        Ok(journals) => self.rig_log.journals = journals,
                        Err(error) => self.rig_log.error = Some(error),
                    }
                    self.rig_log.generation += 1;
                    ctx.request_repaint();
                }
                Err(std::sync::mpsc::TryRecvError::Disconnected) => self.rig_log.task = None,
                Err(std::sync::mpsc::TryRecvError::Empty) => {
                    ctx.request_repaint_after(std::time::Duration::from_millis(100));
                }
            }
        }
        // The renders' records: asked for once each, computed when idle.
        let wanted: Vec<PathBuf> = self
            .rig_log
            .journals
            .iter()
            .filter_map(|(_, _, render, _)| render.clone())
            .filter(|render| self.run_record(render).is_none())
            .collect();
        for render in wanted.iter().take(8) {
            self.want_run_record(render);
        }
        let key = (self.rig_log.generation, self.run_records_revision());
        if self.rig_log.key != Some(key) {
            self.rig_log.key = Some(key);
            let points: Vec<RigPoint> = self
                .rig_log
                .journals
                .iter()
                .map(|(id, name, render, capture)| RigPoint {
                    stack: *id,
                    name: name.clone(),
                    unix: capture.started_ms.unwrap_or(0) / 1000,
                    setup: Setup::of(capture),
                    planes: capture.planes,
                    retakes: capture.retakes,
                    planes_per_minute: capture.planes_per_minute,
                    record: render
                        .as_ref()
                        .and_then(|r| self.run_record(r))
                        .map(RecordFigures::of),
                })
                .collect();
            self.rig_log.points = points;
        }
    }

    /// Whether the page is still reading (offscreen readiness).
    pub(super) fn rig_log_pending(&self) -> bool {
        self.rig_log.task.is_some()
    }

    fn rig_log_save(&mut self) {
        if let Some(path) = &self.rig_log.path
            && let Err(error) = rig_log::save(path, &self.rig_log.entries)
        {
            self.rig_log.error = Some(format!("The rig log was not saved: {error:#}"));
        }
    }

    pub(super) fn rig_log_canvas(&mut self, ui: &mut egui::Ui, revision: u64) {
        self.rig_log_tick(ui.ctx(), revision);
        let t = studio_theme::tokens(ui.ctx());
        let area = ui.max_rect();
        ui.painter().rect_filled(area, 0.0, t.bg);
        let right_width = 380.0_f32.min(area.width() * 0.4);
        let left = Rect::from_min_max(
            area.min + egui::vec2(28.0, 22.0),
            egui::pos2(area.right() - right_width - 28.0, area.bottom() - 12.0),
        );
        let right = Rect::from_min_max(
            egui::pos2(area.right() - right_width, area.top() + 22.0),
            egui::pos2(area.right() - 20.0, area.bottom() - 12.0),
        );
        hairline(
            ui.painter(),
            egui::pos2(right.left() - 14.0, area.top()),
            egui::pos2(right.left() - 14.0, area.bottom()),
            t.line,
        );
        let mut back = false;
        let mut child = ui.new_child(
            egui::UiBuilder::new()
                .max_rect(left)
                .layout(egui::Layout::top_down(egui::Align::Min)),
        );
        {
            let ui = &mut child;
            ui.horizontal(|ui| {
                if ui.add(w::Button::quiet("\u{2190} Library")).clicked() {
                    back = true;
                }
                w::caps(ui, "Rig log");
            });
            ui.add_space(6.0);
            let points = &self.rig_log.points;
            let statement = if self.rig_log.task.is_some() && points.is_empty() {
                "Reading the capture journals\u{2026}".to_owned()
            } else if points.is_empty() {
                "No stack in the Library has a capture journal yet.".to_owned()
            } else {
                let first = points.iter().map(|p| p.unix).min().unwrap_or(0);
                let last = points.iter().map(|p| p.unix).max().unwrap_or(0);
                format!(
                    "{} with a capture journal, {} to {}",
                    crate::run_events::plural(points.len(), "stack", "stacks"),
                    day_of(first),
                    day_of(last)
                )
            };
            ui.label(
                egui::RichText::new(statement)
                    .size(scale::STATEMENT)
                    .color(t.ink),
            );
            ui.label(
                egui::RichText::new(
                    "One point per stack. Colours are setups: a number is compared only with the \
                     same setup, as each chart says. Rules mark your notes of changes.",
                )
                .size(scale::SECONDARY)
                .color(t.ink3),
            );
            ui.add_space(10.0);
            let selected = self.rig_log.selected;
            egui::ScrollArea::vertical()
                .id_salt("rig-log-charts")
                .auto_shrink([false, false])
                .show(ui, |ui| {
                    for metric in Metric::ALL {
                        chart(ui, &t, metric, points, &self.rig_log.entries, selected);
                    }
                });
        }
        let mut child = ui.new_child(
            egui::UiBuilder::new()
                .max_rect(right)
                .layout(egui::Layout::top_down(egui::Align::Min)),
        );
        self.rig_log_notes(&mut child, &t);
        if back {
            self.rig_log.open = false;
        }
    }

    fn rig_log_notes(&mut self, ui: &mut egui::Ui, t: &studio_theme::Tokens) {
        w::section(ui, "Changes to the rig", |_| {});
        ui.add_space(4.0);
        let mut add = false;
        ui.horizontal(|ui| {
            ui.add(
                egui::TextEdit::singleline(&mut self.rig_log.draft_date)
                    .desired_width(92.0)
                    .hint_text("YYYY-MM-DD"),
            );
            let response = ui.add(
                egui::TextEdit::singleline(&mut self.rig_log.draft_text)
                    .desired_width((ui.available_width() - 64.0).max(80.0))
                    .hint_text("rigid frame, new lamp\u{2026}"),
            );
            add = response.lost_focus() && ui.input(|i| i.key_pressed(egui::Key::Enter));
            let ready = unix_of(&self.rig_log.draft_date).is_some()
                && !self.rig_log.draft_text.trim().is_empty();
            if ui.add(w::Button::new("Add").enabled(ready)).clicked() {
                add = true;
            }
        });
        if add
            && let Some(unix) = unix_of(&self.rig_log.draft_date)
            && !self.rig_log.draft_text.trim().is_empty()
        {
            let text: String = self.rig_log.draft_text.trim().chars().take(200).collect();
            self.rig_log.entries.push(RigEntry { unix, text });
            self.rig_log.entries.sort_by_key(|e| e.unix);
            self.rig_log.selected = self.rig_log.entries.iter().position(|e| e.unix == unix);
            self.rig_log.draft_text.clear();
            self.rig_log_save();
        }
        if let Some(error) = &self.rig_log.error {
            ui.label(
                egui::RichText::new(error.as_str())
                    .size(scale::SECONDARY)
                    .color(t.warn),
            );
        }
        if self.rig_log.path.is_none() {
            ui.label(
                egui::RichText::new("Notes are not kept in this window (no catalog file).")
                    .size(scale::SECONDARY)
                    .color(t.ink3),
            );
        }
        ui.add_space(6.0);
        let mut remove = None;
        let mut select = None;
        for (index, entry) in self.rig_log.entries.iter().enumerate().rev() {
            let on = self.rig_log.selected == Some(index);
            let (row, hit) = ui
                .allocate_exact_size(egui::vec2(ui.available_width(), 30.0), egui::Sense::click());
            if on {
                ui.painter().rect_filled(row, 0.0, t.accent_soft);
            } else if hit.hovered() {
                ui.painter().rect_filled(row, 0.0, t.raised);
            }
            ui.painter().text(
                egui::pos2(row.left() + 6.0, row.center().y),
                egui::Align2::LEFT_CENTER,
                day_of(entry.unix),
                egui::FontId::monospace(scale::SECONDARY),
                t.ink3,
            );
            ui.painter().text(
                egui::pos2(row.left() + 96.0, row.center().y),
                egui::Align2::LEFT_CENTER,
                &entry.text,
                egui::FontId::proportional(scale::BODY),
                t.ink,
            );
            hairline(ui.painter(), row.left_bottom(), row.right_bottom(), t.line);
            let remove_rect = Rect::from_min_size(
                egui::pos2(row.right() - 58.0, row.top() + 6.0),
                egui::vec2(54.0, 18.0),
            );
            let remove_hit = ui.interact(
                remove_rect,
                ui.id().with(("rig-log-remove", index)),
                egui::Sense::click(),
            );
            if hit.hovered() || remove_hit.hovered() {
                ui.painter().text(
                    remove_rect.center(),
                    egui::Align2::CENTER_CENTER,
                    "Remove",
                    egui::FontId::proportional(scale::SECONDARY),
                    if remove_hit.hovered() { t.bad } else { t.ink3 },
                );
            }
            if remove_hit.clicked() {
                remove = Some(index);
            } else if hit.clicked() {
                select = Some(if on { None } else { Some(index) });
            }
        }
        if self.rig_log.entries.is_empty() {
            ui.label(
                egui::RichText::new(
                    "Note each change to the stand, the light, the rail or the lens here; \
                     the charts and the comparison below score it.",
                )
                .size(scale::SECONDARY)
                .color(t.ink3),
            );
        }
        if let Some(index) = remove {
            self.rig_log.entries.remove(index);
            self.rig_log.selected = None;
            self.rig_log_save();
        } else if let Some(choice) = select {
            self.rig_log.selected = choice;
        }
        ui.add_space(14.0);
        let Some(entry) = self
            .rig_log
            .selected
            .and_then(|i| self.rig_log.entries.get(i))
        else {
            ui.label(
                egui::RichText::new("Choose a change to compare the stacks before and after it.")
                    .size(scale::SECONDARY)
                    .color(t.ink3),
            );
            return;
        };
        w::section(
            ui,
            &format!("Before and after {}", day_of(entry.unix)),
            |_| {},
        );
        let comparisons = rig_log::compare(&self.rig_log.points, entry.unix);
        egui::ScrollArea::vertical()
            .id_salt("rig-log-compare")
            .auto_shrink([false, false])
            .show(ui, |ui| {
                let mut last = None;
                for c in &comparisons {
                    if last != Some(c.metric) {
                        ui.add_space(6.0);
                        ui.label(
                            egui::RichText::new(c.metric.title())
                                .size(scale::BODY)
                                .strong()
                                .color(t.ink),
                        );
                        last = Some(c.metric);
                    }
                    ui.label(egui::RichText::new(&c.key).size(scale::HINT).color(t.ink3));
                    ui.label(
                        egui::RichText::new(c.words())
                            .size(scale::SECONDARY)
                            .color(if c.comparable() { t.ink } else { t.ink3 }),
                    );
                }
                if comparisons.is_empty() {
                    ui.label(
                        egui::RichText::new("No measurement to compare yet.")
                            .size(scale::SECONDARY)
                            .color(t.ink3),
                    );
                }
                ui.add_space(8.0);
                ui.label(
                    egui::RichText::new(format!(
                        "Medians of up to {} stacks each side of the change, per setup; no test \
                         of significance is made. Drift per minute is not recorded by these \
                         stacks.",
                        rig_log::SIDE
                    ))
                    .size(scale::HINT)
                    .color(t.ink3),
                );
            });
    }
}

/// A one-pixel rule.
fn hairline(painter: &egui::Painter, a: egui::Pos2, b: egui::Pos2, color: Color32) {
    painter.line_segment([a, b], Stroke::new(1.0_f32, color));
}

/// The colour of the `index`th setup of a chart.
fn setup_color(t: &studio_theme::Tokens, index: usize) -> Color32 {
    let palette = [
        t.spectrum[1],
        t.spectrum[4],
        t.spectrum[6],
        t.spectrum[2],
        t.spectrum[7],
        t.spectrum[0],
    ];
    palette[index % palette.len()]
}

/// One metric's ruled strip: title, unit and caution, then the points over
/// time, the notes as rules, and a legend of setups.
fn chart(
    ui: &mut egui::Ui,
    t: &studio_theme::Tokens,
    metric: Metric,
    points: &[RigPoint],
    entries: &[RigEntry],
    selected: Option<usize>,
) {
    const PLOT: f32 = 58.0;
    let width = ui.available_width();
    let (rect, response) =
        ui.allocate_exact_size(egui::vec2(width, PLOT + 62.0), egui::Sense::hover());
    let painter = ui.painter();
    painter.text(
        rect.left_top(),
        egui::Align2::LEFT_TOP,
        metric.title(),
        egui::FontId::proportional(scale::BODY),
        t.ink,
    );
    painter.text(
        egui::pos2(rect.right(), rect.top()),
        egui::Align2::RIGHT_TOP,
        format!(
            "{}{}",
            metric.unit(),
            if metric.lower_is_better() {
                " \u{b7} lower is better"
            } else {
                " \u{b7} higher is better"
            }
        ),
        egui::FontId::proportional(scale::HINT),
        t.ink3,
    );
    let plot = Rect::from_min_size(
        rect.min + egui::vec2(40.0, 20.0),
        egui::vec2(width - 40.0, PLOT),
    );
    hairline(painter, plot.left_top(), plot.right_top(), t.line);
    hairline(painter, plot.left_bottom(), plot.right_bottom(), t.line2);
    // Setups with a value, in the order of their first stack.
    let mut keys: Vec<String> = Vec::new();
    let valued: Vec<(&RigPoint, f64, usize)> = points
        .iter()
        .filter_map(|p| {
            let v = p.value(metric)?;
            let key = metric.key(&p.setup)?;
            let index = match keys.iter().position(|k| *k == key) {
                Some(i) => i,
                None => {
                    keys.push(key);
                    keys.len() - 1
                }
            };
            Some((p, v, index))
        })
        .collect();
    let caution_y = plot.bottom() + 6.0;
    if valued.is_empty() {
        painter.text(
            plot.left_center() + egui::vec2(8.0, 0.0),
            egui::Align2::LEFT_CENTER,
            if metric == Metric::Drift {
                "not measured by these stacks"
            } else {
                "no stack carries this yet"
            },
            egui::FontId::proportional(scale::SECONDARY),
            t.ink3,
        );
    }
    let t0 = points
        .iter()
        .map(|p| p.unix)
        .chain(entries.iter().map(|e| e.unix))
        .min()
        .unwrap_or(0);
    let t1 = points
        .iter()
        .map(|p| p.unix)
        .chain(entries.iter().map(|e| e.unix))
        .max()
        .unwrap_or(1)
        .max(t0 + 1);
    let x_of = |unix: u64| {
        plot.left() + 6.0 + (plot.width() - 12.0) * ((unix - t0) as f32 / (t1 - t0) as f32)
    };
    let top = valued.iter().map(|(_, v, _)| *v).fold(0.0_f64, f64::max) * 1.15;
    let top = if top > 0.0 { top } else { 1.0 };
    let y_of = |v: f64| plot.bottom() - 3.0 - (plot.height() - 6.0) * (v / top) as f32;
    painter.text(
        egui::pos2(plot.left() - 6.0, plot.top()),
        egui::Align2::RIGHT_TOP,
        rig_log::number(top),
        egui::FontId::monospace(scale::HINT),
        t.ink3,
    );
    painter.text(
        egui::pos2(plot.left() - 6.0, plot.bottom()),
        egui::Align2::RIGHT_BOTTOM,
        "0",
        egui::FontId::monospace(scale::HINT),
        t.ink3,
    );
    for (index, entry) in entries.iter().enumerate() {
        let x = x_of(entry.unix);
        let on = selected == Some(index);
        painter.line_segment(
            [egui::pos2(x, plot.top()), egui::pos2(x, plot.bottom())],
            Stroke::new(1.0_f32, if on { t.accent } else { t.line2 }),
        );
        if on {
            painter.text(
                egui::pos2(x + 4.0, plot.top() + 2.0),
                egui::Align2::LEFT_TOP,
                day_of(entry.unix),
                egui::FontId::monospace(scale::HINT),
                t.accent,
            );
        }
    }
    let mut nearest: Option<(f32, &RigPoint, f64, usize)> = None;
    let pointer = response.hover_pos();
    for (point, value, index) in &valued {
        let at = egui::pos2(x_of(point.unix), y_of(*value));
        painter.rect_filled(
            Rect::from_center_size(at, egui::vec2(5.0, 5.0)),
            0.0,
            setup_color(t, *index),
        );
        if let Some(p) = pointer {
            let d = p.distance(at);
            if d < 8.0 && nearest.is_none_or(|n| d < n.0) {
                nearest = Some((d, point, *value, *index));
            }
        }
    }
    // Legend: the first setups by colour, then how many more.
    let mut x = rect.left();
    for (index, key) in keys.iter().enumerate().take(3) {
        let swatch = Rect::from_min_size(egui::pos2(x, caution_y + 4.0), egui::vec2(6.0, 6.0));
        painter.rect_filled(swatch, 0.0, setup_color(t, index));
        let galley =
            painter.layout_no_wrap(key.clone(), egui::FontId::proportional(scale::HINT), t.ink2);
        let w = galley.size().x;
        painter.galley(egui::pos2(x + 10.0, caution_y), galley, t.ink2);
        x += w + 24.0;
    }
    if keys.len() > 3 {
        painter.text(
            egui::pos2(x, caution_y),
            egui::Align2::LEFT_TOP,
            format!("+{} setups", keys.len() - 3),
            egui::FontId::proportional(scale::HINT),
            t.ink3,
        );
    }
    let caution = painter.layout(
        metric.caution().to_owned(),
        egui::FontId::proportional(scale::HINT),
        t.ink3,
        width,
    );
    painter.galley(egui::pos2(rect.left(), caution_y + 16.0), caution, t.ink3);
    if let Some((_, point, value, index)) = nearest {
        let key = keys.get(index).cloned().unwrap_or_default();
        response.on_hover_ui_at_pointer(|ui| {
            ui.label(egui::RichText::new(&point.name).strong());
            ui.label(format!(
                "{} \u{b7} {} {}",
                day_of(point.unix),
                rig_log::number(value),
                metric.unit()
            ));
            ui.label(egui::RichText::new(key).color(t.ink3));
        });
    }
}
