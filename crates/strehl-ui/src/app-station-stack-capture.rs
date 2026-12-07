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
        let events = &mut self.stack_station.capture;
        events.follow(folder.as_deref(), self.epoch);
        if events.poll() {
            ctx.request_repaint();
        } else if events.pending() {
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
