//! The steps of the open photograph's history as a list, each with its switch
//! (build step P2, part b). It stands in the Versions tab, below the versions,
//! and only with `STREHL_EDIT_HISTORY=on`.
use super::*;
use crate::develop_station::style::{self, Mark, StudioPalette};
use crate::edit_workspace::history::{IN_MERGE, Row};
use eframe::egui::{Align2, FontId, Rect, Sense};

const ROW: f32 = 44.0;
/// Only the person says it, by this.
const BELONGS: &str = "Same photograph, merged again";
pub(crate) const SHUT_OUT: &str = "Shut out the damaged line";
pub(super) const ALLOW: &str = "Allow layers";
const FORBID: &str = "No longer";
const LAYERS_ALLOWED: &str = "An agent may lay its own light over photographs of this library.";
const LAYERS_NOT_ALLOWED: &str = "An agent may not lay its own light over photographs of this library. \
     Allow such layers only if every Strehl that opens the library keeps them: an older one writes \
     over them, or exports without them, and does not say so.";

/// The day where it is not today, and the time of day.
fn when(at: u64) -> String {
    use chrono::{Local, TimeZone as _};
    let Some(at) = i64::try_from(at)
        .ok()
        .and_then(|at| Local.timestamp_opt(at, 0).single())
    else {
        return "no known time".into();
    };
    if at.date_naive() == Local::now().date_naive() {
        at.format("%H:%M").to_string()
    } else {
        at.format("%Y-%m-%d %H:%M").to_string()
    }
}

/// `text` on one line of `width`, cut with an ellipsis.
fn line(
    painter: &egui::Painter,
    at: egui::Pos2,
    width: f32,
    text: &str,
    size: f32,
    color: egui::Color32,
) {
    let mut job = egui::text::LayoutJob::simple_singleline(
        text.to_owned(),
        FontId::proportional(size),
        color,
    );
    job.wrap = egui::text::TextWrapping::truncate_at_width(width);
    let galley = painter.layout_job(job);
    painter.galley(at - egui::vec2(0.0, galley.size().y / 2.0), galley, color);
}

/// What a click on the switch does.
fn switch_does(row: &Row) -> String {
    let n = row.n;
    let mut does = match row.on {
        true => format!("Click: step {n} is taken back. Every other step stays"),
        false => format!("Click: step {n} counts again. Every other step stays"),
    };
    if row.merge {
        does.push_str(if row.on {
            ", and the picture goes back to the master before it"
        } else {
            ", and the picture is its master again"
        });
    }
    if row.in_merge {
        does.push_str(", and the picture changes when the stack is merged again");
    }
    does + "."
}

/// All that the row says, with nothing cut.
fn hover(row: &Row) -> String {
    let mut said = vec![format!("Step {}, {}: {}", row.n, row.who, row.says)];
    if !row.why.is_empty() {
        said.push(format!("Why: {}", row.why));
    }
    if !row.off_by.is_empty() {
        said.push(format!("Taken back by {}", row.off_by));
    }
    if row.waits {
        said.push("It is on, and what it changes is not there.".into());
    }
    if row.in_merge {
        said.push(IN_MERGE.into());
    }
    said.join("\n")
}

fn step_row(ui: &egui::Ui, pal: &StudioPalette, rect: Rect, row: &Row) -> (egui::Response, Rect) {
    let id = ui.id().with(("history step", row.n));
    let whole = ui.interact(rect, id, Sense::hover());
    let switch = Rect::from_min_size(
        egui::pos2(rect.left(), rect.center().y - 7.0),
        egui::vec2(26.0, 14.0),
    );
    let hit = ui.interact(switch.expand(6.0), id.with("switch"), Sense::click());
    let painter = ui.painter();
    if whole.hovered() || hit.hovered() {
        painter.rect_filled(rect, egui::CornerRadius::ZERO, pal.raised);
    }
    style::hairline(painter, rect.left_bottom(), rect.right_bottom(), pal.line);
    style::paint_toggle(painter, switch, pal, row.on);
    let left = rect.left() + 38.0;
    let number = painter.text(
        egui::pos2(rect.right(), rect.top() + 14.0),
        Align2::RIGHT_CENTER,
        row.n,
        FontId::monospace(10.5),
        pal.ink_3,
    );
    line(
        painter,
        egui::pos2(left, rect.top() + 14.0),
        number.left() - 8.0 - left,
        &row.says,
        style::BODY,
        if row.on { pal.ink } else { pal.ink_3 },
    );
    let mut below = format!("{} \u{b7} {}", row.who, when(row.at));
    for more in [
        (row.waits, "nothing to act on"),
        (row.in_merge, "acts in the merge"),
    ] {
        if more.0 {
            below.push_str(" \u{b7} ");
            below.push_str(more.1);
        }
    }
    let why = if row.on { &row.why } else { &row.off_by };
    if !why.is_empty() {
        below.push_str(if row.on { " \u{b7} " } else { " \u{b7} off: " });
        below.push_str(why);
    }
    line(
        painter,
        egui::pos2(left, rect.top() + 31.0),
        rect.right() - left,
        &below,
        style::SMALL,
        if row.on { pal.ink_2 } else { pal.ink_3 },
    );
    whole.on_hover_ui(|ui| {
        ui.label(format!("{}\n\n{}", hover(row), switch_does(row)));
    });
    // The switch lies over the row, which hears nothing of a pointer there.
    let hit = hit.on_hover_ui(|ui| {
        ui.label(format!("{}\n\n{}", switch_does(row), hover(row)));
    });
    (hit, switch)
}

impl StrehlApp {
    /// The list, the newest step first. Gives where the switches in view lie.
    pub(super) fn develop_history(&mut self, ui: &mut egui::Ui) -> Vec<Rect> {
        let mut switches = Vec::new();
        if !self.editor.history.on || self.editor.loaded.is_none() {
            return switches;
        }
        if self.editor.history.why_not.is_some() {
            return switches; // said above every tab
        }
        let pal = self.edit_pane.develop.palette;
        ui.add_space(8.0);
        let Some(stand) = self.editor.history.stand() else {
            style::sect(ui, &pal, "Steps", None);
            if self.editor.history.is_open() {
                let none = "No step yet. The first change begins this photograph's history.";
                style::text(ui, none, style::SMALL, pal.ink_2);
                self.layers_in_this_library(ui, &pal);
            }
            return switches;
        };
        let on = stand.rows.iter().filter(|r| r.on).count();
        let aside = format!("{on} of {} on", stand.rows.len());
        style::sect(ui, &pal, "Steps", Some(&aside));
        // Only the rows in view are laid out: a history may have thousands.
        let size = egui::vec2(ui.available_width(), ROW * stand.rows.len() as f32);
        let (block, _) = ui.allocate_exact_size(size, Sense::hover());
        let clip = ui.clip_rect();
        let first = ((clip.top() - block.top()) / ROW).floor().max(0.0) as usize;
        let end = ((clip.bottom() - block.top()) / ROW).ceil().max(0.0) as usize;
        let mut pressed = None;
        let rows = stand.rows.iter().rev().enumerate();
        for (i, row) in rows.take(end).skip(first) {
            let rect = Rect::from_min_size(
                block.min + egui::vec2(0.0, ROW * i as f32),
                egui::vec2(block.width(), ROW),
            );
            let (hit, switch) = step_row(ui, &pal, rect, row);
            switches.push(switch);
            if hit.clicked() {
                pressed = Some(row.clone());
            }
        }
        if let Some(row) = pressed {
            self.editor.switch_step(&row);
        }
        self.layers_in_this_library(ui, &pal);
        switches
    }

    /// Whether an agent may lay a layer in this library. Only the person knows which
    /// copies of Strehl open it, so it is asked here and nowhere else.
    fn layers_in_this_library(&mut self, ui: &mut egui::Ui, pal: &StudioPalette) {
        let Some(allowed) = self.editor.history.layers_allowed else {
            return;
        };
        let (said, link) = match allowed {
            true => (LAYERS_ALLOWED, FORBID),
            false => (LAYERS_NOT_ALLOWED, ALLOW),
        };
        ui.add_space(8.0);
        if style::notice_line(ui, pal, Mark::Info, said, &[link]).is_some()
            && let Err(error) = self.editor.allow_layers(!allowed)
        {
            self.editor.history.note = Some(format!("{error:#}"));
        }
    }

    /// What the history has to say, above every tab of Develop.
    pub(super) fn develop_history_notes(&mut self, ui: &mut egui::Ui) {
        if !self.editor.history.on {
            return;
        }
        let pal = self.edit_pane.develop.palette;
        if let Some(why) = &self.editor.history.why_not {
            let why = why.trim_end_matches('.');
            let said = format!(
                "{why}. Your edits are saved all the same. Undo holds those made since, the last \
                 64 of them."
            );
            let damaged = self.editor.history.can_shut_out;
            let links: &[&str] = match self.editor.history.may_belong() {
                true => &[BELONGS],
                false if damaged => &[SHUT_OUT],
                false => &[],
            };
            if style::notice_line(ui, &pal, Mark::Warn, &said, links).is_some() {
                match damaged {
                    true => self.editor.shut_out_damaged_lines(),
                    false => self.editor.belongs_here(),
                }
                return;
            }
        }
        let stand = self.editor.history.stand();
        if let Some(said) = stand.and_then(|s| s.of_the_picture.clone()) {
            let mark = Mark::Warn;
            style::notice_line(
                ui,
                &pal,
                mark,
                &format!("A step of the merge is off: {said}."),
                &[],
            );
        }
        for said in stand.map(|s| s.of_the_layers()).unwrap_or_default() {
            style::notice_line(ui, &pal, Mark::Warn, &said, &[]);
        }
        let noticed = self.editor.history.stand().map(|s| s.noticed.join("; "));
        if let Some(noticed) = noticed.filter(|n| !n.is_empty()) {
            let said = format!("This photograph's history is not as it was written: {noticed}.");
            style::notice_line(ui, &pal, Mark::Warn, &said, &[]);
        }
        if let Some(note) = &self.editor.history.note
            && style::notice_line(ui, &pal, Mark::Warn, note, &["Dismiss"]).is_some()
        {
            self.editor.history.note = None;
        }
    }
}
