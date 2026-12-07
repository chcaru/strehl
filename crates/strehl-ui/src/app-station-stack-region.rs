//! The Stack station's **This region** tab (X15): why the pinned region
//! looks as it does, from what the engine and the desktop recorded
//! (`region-provenance.rs`). The tab appears while a core sample is pinned
//! and is chosen when the pin is made; unpinning returns to the tab before.
//!
//! Work: the render's depth map and highlight report are read once per
//! render on a worker; the photograph's samples under the region are counted
//! once per pin (a region is at most a few hundred pixels square); the rows
//! are built only while the tab is shown.
use super::*;
use crate::jobs::{self, Task};
use crate::region_provenance::{self as provenance, PixelStats, RenderExtras, Row, RowAction};
use crate::studio_theme::{self, scale};
use crate::studio_widgets as w;
use eframe::egui::Rect;
use std::path::PathBuf;
use std::sync::Arc;

#[derive(Default)]
pub(crate) struct RegionTab {
    key: Option<PathBuf>,
    task: Option<Task<RenderExtras>>,
    extras: Option<Arc<RenderExtras>>,
    /// The region and photograph the samples were counted for.
    pixels: Option<(Rect, PathBuf, PixelStats)>,
    /// The tab before the pin chose this one.
    pub(crate) back_to: Option<super::station_stack::StationTab>,
    was_pinned: bool,
    /// The pinned region as last shown: region, detail size, sentence and
    /// leading planes.
    pinned: Option<crate::core_sample::CoreResponse>,
    /// The rows as last built, for which region and when. A zoom changes
    /// the pinned region every frame; the rows follow at most four times a
    /// second, and every second for what else may change (the recipe).
    rows: Option<(Rect, std::time::Instant, Arc<Vec<Row>>)>,
}

impl RegionTab {
    /// Keep the core sample's response when it shows the pinned region
    /// (pinned, or live at the pinned centre just after the click).
    pub(crate) fn note_shown(
        &mut self,
        core: &crate::core_sample::CoreResponse,
        pinned: Option<egui::Pos2>,
    ) {
        let Some(at) = pinned else {
            self.pinned = None;
            return;
        };
        if let Some(region) = core.region
            && (!core.live || region.center().distance(at) < 1e-4)
            && self.pinned.as_ref() != Some(core)
        {
            self.pinned = Some(core.clone());
        }
    }

    fn follow(&mut self, directory: Option<PathBuf>) {
        if directory == self.key {
            return;
        }
        self.key = directory.clone();
        self.extras = None;
        if let Some(task) = self.task.take() {
            task.cancel();
        }
        if let Some(directory) = directory {
            self.task = Some(jobs::spawn_task("strehl-region-provenance", move |_| {
                Ok(provenance::load_extras(&directory))
            }));
        }
    }

    fn poll(&mut self) -> bool {
        let Some(task) = &self.task else {
            return false;
        };
        match task.receiver.try_recv() {
            Ok(result) => {
                self.task = None;
                self.extras = result.ok().map(Arc::new);
                true
            }
            Err(std::sync::mpsc::TryRecvError::Disconnected) => {
                self.task = None;
                true
            }
            Err(std::sync::mpsc::TryRecvError::Empty) => false,
        }
    }
}

impl StrehlApp {
    /// The folder holding the open render's photograph and side files.
    fn stack_render_folder(&self) -> Option<PathBuf> {
        self.result
            .as_ref()
            .and_then(|path| path.parent())
            .map(std::path::Path::to_path_buf)
    }

    /// Choose the tab on a new pin, return on unpin, keep the side files
    /// current. Once a frame on the station.
    pub(super) fn stack_region_tick(&mut self, ctx: &egui::Context) {
        use super::station_stack::StationTab;
        let pinned = self.stack_station.core.pinned();
        let was = self.stack_station.region.was_pinned;
        self.stack_station.region.was_pinned = pinned;
        if pinned && !was {
            if self.stack_station.tab != StationTab::Region {
                self.stack_station.region.back_to = Some(self.stack_station.tab);
            }
            self.set_stack_tab(StationTab::Region);
        } else if !pinned && was && self.stack_station.tab == StationTab::Region {
            let back = self.stack_station.region.back_to.take().unwrap_or_default();
            self.set_stack_tab(back);
        }
        if !pinned {
            return;
        }
        let folder = self.stack_render_folder();
        let tab = &mut self.stack_station.region;
        tab.follow(folder);
        if tab.poll() {
            ctx.request_repaint();
        } else if tab.task.is_some() {
            ctx.request_repaint_after(std::time::Duration::from_millis(100));
        }
    }

    /// The photograph's samples under the pinned region, counted once per
    /// pin from the editor's copy when it holds this render.
    fn stack_region_pixels(&mut self, region: Rect) -> Option<(PixelStats, bool)> {
        let result = self.result.clone()?;
        let loaded = self
            .editor
            .loaded
            .as_ref()
            .filter(|_| self.editor.path.as_ref() == Some(&result))?;
        let scene_linear = loaded.image.origin == strehl_edit::ImageOrigin::SceneLinear;
        let tab = &mut self.stack_station.region;
        if let Some((r, path, stats)) = &tab.pixels
            && *r == region
            && *path == result
        {
            return Some((*stats, scene_linear));
        }
        let image = &loaded.image;
        let stats = provenance::pixel_stats(&image.pixels, [image.width, image.height], region);
        tab.pixels = Some((region, result, stats));
        Some((stats, scene_linear))
    }

    pub(super) fn stack_region_body(&mut self, ui: &mut egui::Ui) {
        let t = studio_theme::tokens(ui.ctx());
        let rect = ui.max_rect();
        let mut child = ui.new_child(
            egui::UiBuilder::new()
                .max_rect(rect.shrink2(egui::vec2(16.0, 0.0)))
                .layout(egui::Layout::top_down(egui::Align::Min)),
        );
        let ui = &mut child;
        ui.add_space(14.0);
        let core = self.stack_station.region.pinned.clone().unwrap_or_default();
        let Some(region) = core.region.filter(|_| self.stack_station.core.pinned()) else {
            ui.label(
                egui::RichText::new("Pin a region on the photograph to see where it came from.")
                    .size(scale::BODY)
                    .color(t.ink2),
            );
            return;
        };
        let now = std::time::Instant::now();
        let fresh = self
            .stack_station
            .region
            .rows
            .as_ref()
            .filter(|(at, built, _)| {
                let age = now.duration_since(*built);
                (*at == region && age < std::time::Duration::from_secs(1))
                    || age < std::time::Duration::from_millis(250)
            })
            .map(|(at, _, rows)| (*at == region, rows.clone()));
        let rows = match fresh {
            Some((current, rows)) => {
                if !current {
                    ui.ctx()
                        .request_repaint_after(std::time::Duration::from_millis(250));
                }
                rows
            }
            None => {
                let rows = Arc::new(self.stack_region_rows(region, &core));
                self.stack_station.region.rows = Some((region, now, rows.clone()));
                rows
            }
        };
        self.stack_region_paint(ui, &t, region, &core, &rows);
    }

    /// The rows for `region` (reads the photograph's samples once per region).
    fn stack_region_rows(
        &mut self,
        region: Rect,
        core: &crate::core_sample::CoreResponse,
    ) -> Vec<Row> {
        let pixels = self.stack_region_pixels(region);
        let develop = self
            .editor
            .loaded
            .as_ref()
            .filter(|_| self.editor.path.is_some() && self.editor.path == self.result)
            .filter(|_| self.editor.recipe != strehl_edit::DevelopmentRecipe::default())
            .map(|_| {
                let c = region.center();
                provenance::develop_here(&self.editor.recipe, [c.x, c.y])
            });
        let planes = self.stack_planes();
        let capture = self.stack_station.capture.record.clone();
        let extras = self.stack_station.region.extras.clone();
        provenance::rows(&provenance::Inputs {
            region,
            size: &core.size,
            support: &core.sentence,
            leading: &core.leading,
            planes,
            progress: &self.progress,
            capture: capture.as_deref(),
            extras: extras.as_deref(),
            pixels: pixels.map(|p| p.0),
            scene_linear: pixels.is_some_and(|p| p.1),
            develop: develop.as_ref(),
        })
    }

    fn stack_region_paint(
        &mut self,
        ui: &mut egui::Ui,
        t: &studio_theme::Tokens,
        region: Rect,
        core: &crate::core_sample::CoreResponse,
        rows: &[Row],
    ) {
        // The statement: where, at what size.
        let statement = w::text_galley(
            ui,
            "Why this region looks like this",
            crate::studio_fonts::Face::Strong,
            scale::STATEMENT,
        );
        let (head, _) = ui.allocate_exact_size(
            egui::vec2(ui.available_width(), statement.size().y + 22.0),
            egui::Sense::hover(),
        );
        w::paint_galley_at(
            ui.painter(),
            head.left(),
            head.top() + 2.0,
            &statement,
            t.ink,
        );
        ui.painter().text(
            egui::pos2(head.left(), head.top() + statement.size().y + 6.0),
            egui::Align2::LEFT_TOP,
            format!(
                "Pinned at {:.0} %, {:.0} % \u{b7} detail {} \u{b7} Esc unpins",
                region.center().x * 100.0,
                region.center().y * 100.0,
                core.size
            ),
            egui::FontId::proportional(scale::SECONDARY),
            t.ink3,
        );
        ui.add_space(6.0);
        let mut chosen = None;
        egui::ScrollArea::vertical()
            .id_salt("stack-region-provenance")
            .auto_shrink([false, false])
            .show(ui, |ui| {
                for row in rows {
                    if let Some(action) = provenance_row(ui, t, row) {
                        chosen = Some(action);
                    }
                }
                ui.add_space(8.0);
                ui.add(
                    egui::Label::new(
                        egui::RichText::new(
                            "Each row says what it covers: this region, the planes leading \
                             here, or the whole stack when the engine measures it only once.",
                        )
                        .size(scale::HINT)
                        .color(t.ink3),
                    )
                    .wrap(),
                );
            });
        match chosen {
            Some(RowAction::HoldPlane(plane)) => {
                let station = &mut self.stack_station;
                if plane < station.lens.planes() {
                    station.lens.hold(plane);
                    station.mode = super::station_stack::Lens::Plane;
                }
            }
            Some(RowAction::Reshoot) => {
                let first = core.leading.iter().copied().min().unwrap_or(0);
                let last = core.leading.iter().copied().max().unwrap_or(first);
                self.open_reshoot(region, first, last);
            }
            Some(RowAction::Develop) => self.go_station(super::studio_route::Station::Develop),
            None => {}
        }
    }
}

/// One ruled row: the stage in caps, its scope at the right, the fact, and
/// the action as a link. Returns the action when clicked.
fn provenance_row(ui: &mut egui::Ui, t: &studio_theme::Tokens, row: &Row) -> Option<RowAction> {
    let width = ui.available_width();
    let fact = ui.painter().layout(
        row.fact.clone(),
        egui::FontId::proportional(scale::SECONDARY),
        t.ink,
        width - 96.0,
    );
    let action_height = if row.action.is_some() { 18.0 } else { 0.0 };
    let height = (fact.size().y + 16.0 + action_height).max(34.0);
    let (rect, _) = ui.allocate_exact_size(egui::vec2(width, height), egui::Sense::hover());
    let painter = ui.painter();
    painter.text(
        egui::pos2(rect.left(), rect.top() + 8.0),
        egui::Align2::LEFT_TOP,
        row.stage.to_uppercase(),
        egui::FontId::proportional(scale::HINT),
        t.ink2,
    );
    painter.text(
        egui::pos2(rect.left(), rect.top() + 24.0),
        egui::Align2::LEFT_TOP,
        row.scope.words(),
        egui::FontId::proportional(scale::HINT),
        if row.scope == provenance::Scope::Stack {
            t.ink3
        } else {
            t.accent
        },
    );
    let fact_top = rect.top() + 7.0;
    let fact_height = fact.size().y;
    painter.galley(egui::pos2(rect.left() + 96.0, fact_top), fact, t.ink);
    painter.rect_filled(
        Rect::from_min_max(
            egui::pos2(rect.left(), rect.bottom() - 1.0),
            rect.right_bottom(),
        ),
        0.0,
        t.line,
    );
    let (action, label) = row.action.as_ref()?;
    let text = painter.layout_no_wrap(
        label.clone(),
        egui::FontId::proportional(scale::SECONDARY),
        t.accent,
    );
    let at = egui::pos2(rect.left() + 96.0, fact_top + fact_height + 3.0);
    let link_rect = Rect::from_min_size(at, text.size());
    let link = ui.interact(
        link_rect,
        ui.id().with(("provenance-action", row.stage)),
        egui::Sense::click(),
    );
    let color = if link.hovered() { t.ink } else { t.accent };
    ui.painter().galley(at, text, color);
    if link.hovered() {
        ui.painter().line_segment(
            [link_rect.left_bottom(), link_rect.right_bottom()],
            egui::Stroke::new(1.0_f32, color),
        );
    }
    link.clicked().then_some(*action)
}
