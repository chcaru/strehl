//! One continuous observation canvas. Geometry never changes with phase.
use crate::{
    pipeline::{DiagnosticKind, DiagnosticScale, PipelineProgress, Stage},
    process_theater::ProcessTheater,
    theme::BG,
    workbench::SourcePhoto,
};
use eframe::egui::{self, Rect, TextureHandle, Ui};
use std::collections::BTreeSet;

#[derive(Clone, Copy)]
pub struct SurfaceMeta {
    pub sequence: u64,
    pub kind: DiagnosticKind,
    pub scale: DiagnosticScale,
    pub min: f32,
    pub max: f32,
    pub samples: [usize; 2],
    pub folded: usize,
}
#[derive(Clone, Copy)]
pub struct Surface<'a> {
    pub epoch: u64,
    pub stage: Stage,
    pub level: usize,
    pub texture: &'a TextureHandle,
    /// None is an accumulated stack, never its last input frame.
    pub frame: Option<usize>,
    pub meta: Option<SurfaceMeta>,
    pub packet: Option<&'a crate::pipeline::DiagnosticSurface>,
}
#[derive(Clone, Copy)]
pub struct Input<'a> {
    pub epoch: u64,
    pub progress: &'a PipelineProgress,
    pub frame_count: usize,
    pub selected: usize,
    pub inspected_pair: Option<[usize; 2]>,
    /// Native contact thumbnails, with no full-image aperture claim.
    pub photos: &'a [SourcePhoto],
    /// Canonical overview/detail only. Never native letterboxed thumbs.
    pub inspection_photos: &'a [SourcePhoto],
    pub surfaces: &'a [Surface<'a>],
    /// Only this session's owned result, never an unrelated opened image.
    pub output: Option<&'a TextureHandle>,
    /// Decoded TIFF dimensions, before a device-limited display overview.
    pub output_size: Option<[u32; 2]>,
}
impl Input<'_> {
    /// A decoded standalone photo has its own UV domain, but no certificate
    /// linking it to capture diagnostics. Never fabricate a merge geometry.
    pub(crate) fn standalone_photo(&self) -> bool {
        self.frame_count == 0
            && self.progress.stage == Stage::Complete
            && self.progress.bands.is_none()
            && self.progress.plane_size.is_none()
            && self.progress.analysis_size.is_none()
            && self.progress.admission_archive.len() == 0
            && self.surfaces.is_empty()
            && self.photos.is_empty()
            && self.inspection_photos.is_empty()
            && self.output.is_some()
            && self
                .output_size
                .is_some_and(|size| size.iter().all(|&value| value > 0 && value <= 32_768))
    }

    /// Engine work may cover a prefix while the capture browser retains the
    /// whole bracket. Observed process counts never borrow that larger axis.
    pub(crate) fn processing_count(&self) -> usize {
        self.progress
            .frames_total
            .unwrap_or(self.frame_count)
            .min(self.frame_count)
    }
}
#[derive(Default, Debug, PartialEq, Eq)]
pub struct Response {
    pub selected: Option<usize>,
    pub compare_pair: Option<[usize; 2]>,
    pub open_sources: bool,
    pub camera_metadata: Option<usize>,
    pub return_live: bool,
    pub exit_space: bool,
}
#[derive(Default)]
pub struct ProcessSpace {
    station_busy: Option<bool>,
    saved_diagnostics: crate::session_diagnostics::SavedDiagnostics,
    capture_groups: Vec<crate::session_workspace::CaptureGroup>,
    session_summary: Option<crate::session_workspace::SessionSummary>,
    session_contacts: Vec<usize>,
    epoch: Option<u64>,
    view_index: Option<usize>,
    visited: BTreeSet<Stage>,
    theater: ProcessTheater,
    journey: crate::process_journey::ProcessJourney,
    output_path: Option<std::path::PathBuf>,
    edit_timeline_height: f32,
}
impl ProcessSpace {
    /// The Stack station's plane lens (P3): a peek is a hover, a hold an
    /// inspected source; the browser requests previews for them as for the
    /// timeline. The station shows inspection in place, without animation.
    pub(crate) fn set_inspection(&mut self, hover: Option<usize>, held: Option<usize>) {
        self.theater.set_inspection(hover, held);
    }
    /// Develop and Export: the photograph alone fills the canvas.
    pub(crate) fn set_photograph_only(&mut self, only: bool) {
        self.theater.photograph_only = only;
    }
    pub(crate) fn set_instant_inspection(&mut self, instant: bool) {
        self.theater.instant_inspection = instant;
    }
    /// The Stack station's filmstrip frames, warmed as visible contacts.
    pub(crate) fn set_station_contacts(&mut self, contacts: Vec<usize>) {
        self.theater.set_station_contacts(contacts);
    }
    pub(crate) fn diagnostics_loading(&self) -> bool {
        self.saved_diagnostics.is_loading()
    }
    pub(crate) fn poll_diagnostics(&mut self, ctx: &egui::Context, path: Option<&std::path::Path>) {
        self.saved_diagnostics.set_output(path);
        self.saved_diagnostics.poll(ctx);
    }
    pub(crate) fn diagnostic_capture_ready(
        &mut self,
        map: &str,
        opacity: Option<f32>,
        sample: Option<[f32; 2]>,
    ) -> anyhow::Result<bool> {
        self.saved_diagnostics.capture_ready(map, opacity, sample)
    }

    pub(crate) fn diagnostic_snapshot(&self) -> serde_json::Value {
        self.saved_diagnostics.snapshot()
    }
    pub(crate) fn inspect_diagnostic(
        &mut self,
        map: Option<&str>,
        opacity: Option<f32>,
        sample_uv: Option<[f32; 2]>,
    ) -> anyhow::Result<()> {
        self.saved_diagnostics.select(map, opacity, sample_uv)
    }
    pub(crate) fn set_session_summary(
        &mut self,
        summary: Option<&crate::session_workspace::SessionSummary>,
    ) {
        if self.session_summary.as_ref() != summary {
            self.session_summary = summary.cloned();
        }
    }
    pub(crate) fn set_capture_groups(&mut self, groups: &[crate::session_workspace::CaptureGroup]) {
        if self.capture_groups != groups {
            self.capture_groups = groups.to_vec();
        }
    }
    pub(crate) fn set_photo_paint(&mut self, paint: Option<crate::photo_viewport::PhotoPaint>) {
        self.theater.set_photo_paint(paint);
    }
    pub(crate) fn photo_canvas(&self) -> Option<Rect> {
        self.theater.photo_canvas
    }
    pub(crate) fn edit_mapping(&self) -> Option<(Rect, Rect)> {
        self.theater.edit_mapping
    }
    pub(crate) fn set_annotation_mode(&mut self, active: bool) {
        self.theater.annotation_mode = active;
    }
    pub(crate) fn set_edit_navigation(&mut self, active: bool) {
        self.theater.edit_navigation = active;
    }
    pub(crate) fn set_edit_focus(&mut self, active: bool) {
        self.theater.edit_focus = active;
    }
    pub(crate) fn set_edit_workspace(&mut self, active: bool) {
        self.theater.edit_workspace = active;
    }
    pub(crate) fn set_photo_view(&mut self, center: [f32; 2], zoom: f32) {
        self.theater
            .set_photo_view(egui::pos2(center[0], center[1]), zoom);
    }
    #[cfg(test)]
    pub(crate) fn requested_photo_view(&self) -> Option<(egui::Pos2, f32)> {
        self.theater.requested_view
    }
    pub(crate) fn fit_edit_view(&mut self) {
        self.theater.fit_edit_view();
    }
    pub(crate) fn set_output_path(&mut self, path: Option<&std::path::Path>) {
        if self.output_path.as_deref() != path {
            self.theater.invalidate_balance();
            self.saved_diagnostics.set_output(path);
            self.output_path = path.map(std::path::Path::to_path_buf);
        }
    }
    pub(crate) fn undo(&mut self) -> bool {
        self.theater.undo()
    }
    pub(crate) fn redo(&mut self) -> bool {
        self.theater.redo()
    }
    pub(crate) fn can_undo(&self) -> bool {
        self.theater.can_undo()
    }
    pub(crate) fn can_redo(&self) -> bool {
        self.theater.can_redo()
    }
    pub(crate) fn history_revision(&self) -> u64 {
        self.theater.history_revision()
    }
    pub(crate) fn history_depths(&self) -> (usize, usize) {
        self.theater.history_depths()
    }
    pub(crate) fn history_commits(&self) -> u64 {
        self.theater.history_commits()
    }
    pub(crate) fn layout(&self) -> crate::workspace_layout::WorkspaceLayout {
        self.theater.layout
    }
    pub(crate) fn set_layout(&mut self, layout: crate::workspace_layout::WorkspaceLayout) {
        self.theater.layout = layout;
    }
    pub fn inspection_frame(&self) -> Option<usize> {
        self.theater.inspection_frame()
    }
    pub fn inspect_frame(&mut self, index: usize) {
        self.theater.inspect_frame(index);
    }
    pub(crate) fn screenshot_ranges(
        &mut self,
        domain: (u64, u64),
        frame_count: usize,
        ranges: &[[usize; 2]],
    ) -> Result<bool, &'static str> {
        if self.epoch != Some(domain.0) {
            return Ok(false);
        }
        self.theater.screenshot_ranges(domain, frame_count, ranges)
    }
    pub fn contact_indices(&self) -> Vec<usize> {
        let mut indices = self.theater.contact_indices();
        indices.extend(&self.session_contacts);
        indices.sort_unstable();
        indices.dedup();
        indices
    }
    pub fn review_focus(&mut self, focus: crate::controls::ReviewFocus, selected: usize) {
        self.theater.review_focus(focus, selected);
    }

    pub fn transitioning(&self) -> bool {
        // While the Stack station owns the canvas the theater is not painted;
        // its last animation never finishes, so the station reports instead.
        self.station_busy
            .unwrap_or_else(|| self.theater.transitioning())
    }
    /// The Stack station painted the canvas this frame (P3), busy while a
    /// region or a long recount is still being prepared.
    pub(crate) fn set_station_busy(&mut self, busy: bool) {
        self.station_busy = Some(busy);
    }

    pub fn show(&mut self, ui: &mut Ui, input: Input<'_>) -> Response {
        self.station_busy = None;
        let view_index = input.progress.active_view().map(|v| v.index);
        if self.epoch != Some(input.epoch) || self.view_index != view_index {
            let layout = self.theater.layout;
            let annotation_mode = self.theater.annotation_mode;
            let edit_navigation = self.theater.edit_navigation;
            let edit_focus = self.theater.edit_focus;
            let edit_workspace = self.theater.edit_workspace;
            let edit_timeline_height = self.edit_timeline_height;
            let photo_paint = self.theater.photo_paint.clone();
            let requested_view = self.theater.requested_view;
            let output_path = self.output_path.take();
            let capture_groups = std::mem::take(&mut self.capture_groups);
            let session_summary = self.session_summary.take();
            let saved_diagnostics = std::mem::take(&mut self.saved_diagnostics);
            *self = Self {
                capture_groups,
                session_summary,
                saved_diagnostics,
                epoch: Some(input.epoch),
                view_index,
                output_path,
                edit_timeline_height,
                ..Default::default()
            };
            self.theater.layout = layout;
            self.theater.annotation_mode = annotation_mode;
            self.theater.edit_navigation = edit_navigation;
            self.theater.edit_focus = edit_focus;
            self.theater.edit_workspace = edit_workspace;
            self.theater.set_photo_paint(photo_paint);
            if let Some((center, zoom)) = requested_view {
                self.theater.set_photo_view(center, zoom);
            }
        }
        let certified = input.output.is_some()
            && input.output_size.is_some_and(|size| {
                crate::process_output_space::OutputSpace::from_progress(input.progress, size)
                    .is_some()
            });
        self.visited.extend(
            input
                .progress
                .observed_stages
                .iter()
                .filter_map(|&s| normal_stage(s)),
        );
        if input.progress.alignment_phase.is_some() {
            self.visited.insert(Stage::Alignment);
        }
        if !input.progress.frame_observations.is_empty() {
            self.visited.insert(Stage::Merge);
        }
        for surface in input.surfaces.iter().filter(|s| s.epoch == input.epoch) {
            if let Some(stage) = normal_stage(surface.stage) {
                self.visited.insert(stage);
            }
        }
        let (mut scene, _) = ui.allocate_exact_size(ui.available_size(), egui::Sense::hover());
        let painter = ui.painter_at(scene);
        painter.rect_filled(scene, 0.0, BG);
        if let Some(view) = input.progress.active_view() {
            let label = if input.progress.view_observations_missing {
                format!(
                    "{} · live observations skipped; saved log is complete",
                    view.label()
                )
            } else {
                format!("{} · local phase and capture numbers below", view.label())
            };
            painter
                .with_clip_rect(Rect::from_min_max(
                    scene.min,
                    egui::pos2(scene.right() - 100.0, scene.top() + 26.0),
                ))
                .text(
                    scene.min + egui::vec2(18.0, 13.0),
                    egui::Align2::LEFT_CENTER,
                    label,
                    egui::FontId::proportional(11.0),
                    crate::theme::ACCENT,
                );
            scene.min.y += 26.0;
        }
        let mut response = Response::default();
        self.theater.navigation_shortcuts(ui, &mut response);
        if input.progress.stage == Stage::Complete
            && let Some(summary) = self.session_summary.clone()
        {
            self.show_session(ui, scene, &input, &summary, &mut response);
            return response;
        }
        self.session_contacts.clear();
        if self.theater.photograph_only && input.progress.stage == Stage::Complete {
            // Develop and Export: no journey, timeline or margins.
            self.theater
                .show_with_ribbon(ui, scene, &input, &mut response, None);
            self.theater.update_balance(ui.ctx(), None, None);
            return response;
        }
        if input.standalone_photo() {
            self.theater
                .show_with_ribbon(ui, scene.shrink(12.0), &input, &mut response, None);
            self.theater.update_balance(ui.ctx(), None, None);
            return response;
        }
        let journey = Rect::from_min_size(
            scene.min + egui::vec2(12.0, 6.0),
            egui::vec2(
                (scene.width() - 24.0).max(240.0),
                crate::process_journey::HEIGHT,
            ),
        );
        let editing = self.theater.edit_workspace && input.progress.stage == Stage::Complete;
        // Pane changes do not start a second geometry animation underneath
        // an image gesture. Source inspection never changes this chrome.
        let edit_chrome = if self.theater.edit_focus && input.progress.stage == Stage::Complete {
            1.0
        } else {
            0.0
        };
        if edit_chrome < 0.001 {
            self.journey.show(ui, journey, input.epoch, input.progress);
        }
        // One persistent timeline owns capture browsing, sampled participation,
        // and source inspection. Its seam never participates in
        // egui's auto-sizing feedback: only a pointer drag changes the fraction.
        let minimum_timeline = if editing {
            crate::process_participation::EDIT_HEIGHT
        } else {
            crate::process_participation::HEIGHT
        } + 25.0;
        let maximum_timeline = (scene.height() - 340.0).clamp(minimum_timeline, 420.0);
        let default_timeline = if editing {
            minimum_timeline
        } else {
            (scene.height() * 0.29).clamp(minimum_timeline, 300.0)
        };
        let lower = if editing {
            &mut self.edit_timeline_height
        } else {
            &mut self.theater.layout.lower
        };
        let height = |lower: f32| {
            (default_timeline + scene.height() * lower).clamp(minimum_timeline, maximum_timeline)
        };
        let boundary = scene.bottom() - height(*lower) - 7.0;
        let seam = Rect::from_min_max(
            egui::pos2(scene.left(), boundary - 7.0),
            egui::pos2(scene.right(), boundary + 1.0),
        );
        let (delta, reset) =
            crate::workspace_layout::seam(ui, "process-timeline-height", seam, false);
        if reset {
            *lower = 0.0;
        } else if delta != 0.0 {
            let next = (height(*lower) - delta).clamp(minimum_timeline, maximum_timeline);
            *lower = (next - default_timeline) / scene.height().max(1.0);
        }
        let bottom = height(*lower) + 14.0;
        let body = Rect::from_min_max(
            scene.min + egui::vec2(12.0, 92.0 - 80.0 * edit_chrome),
            scene.max - egui::vec2(12.0, bottom),
        );
        let detail = Input {
            selected: self
                .inspection_frame()
                .filter(|&i| i < input.frame_count)
                .unwrap_or_else(|| {
                    input
                        .progress
                        .processing_frame
                        .filter(|&i| i < input.frame_count)
                        .unwrap_or(input.selected)
                }),
            ..input
        };
        let mut contacts = Rect::from_min_max(
            egui::pos2(body.left(), scene.bottom() - bottom + 7.0),
            egui::pos2(body.right(), scene.bottom() - 7.0),
        );
        if !self.capture_groups.is_empty() && input.frame_count > 0 {
            let strip = Rect::from_min_size(contacts.min, egui::vec2(contacts.width(), 20.0));
            for group in &self.capture_groups {
                let left = strip.left()
                    + strip.width() * group.range.start as f32 / input.frame_count as f32;
                let right = strip.left()
                    + strip.width() * group.range.end as f32 / input.frame_count as f32;
                let rect = Rect::from_min_max(
                    egui::pos2(left, strip.top()),
                    egui::pos2(right - 2.0, strip.bottom()),
                );
                let selected = group.range.contains(&detail.selected);
                ui.painter().rect_filled(
                    rect,
                    3.0,
                    if selected {
                        crate::theme::PANEL
                    } else {
                        crate::theme::BG
                    },
                );
                let label = format!(
                    "{}{}  ·  {}–{}",
                    if group.primary { "★ " } else { "" },
                    group.name,
                    group.range.start + 1,
                    group.range.end
                );
                ui.painter().with_clip_rect(rect).text(
                    rect.center(),
                    egui::Align2::CENTER_CENTER,
                    &label,
                    egui::FontId::proportional(10.0),
                    if selected {
                        crate::theme::ACCENT
                    } else {
                        crate::theme::MUTED
                    },
                );
                let hit = ui
                    .interact(
                        rect,
                        ui.id().with(("session-capture-pass", group.pass_index)),
                        egui::Sense::click(),
                    )
                    .on_hover_text(format!(
                        "{} · {} captures · {} ordered folder segments{}",
                        group.name,
                        group.range.len(),
                        group.segment_ends.len(),
                        if group.primary {
                            " · primary pass"
                        } else {
                            ""
                        }
                    ));
                if hit.clicked() {
                    response.selected = Some(group.range.start + group.range.len() / 2);
                }
                for &end in group
                    .segment_ends
                    .iter()
                    .take(group.segment_ends.len().saturating_sub(1))
                {
                    let x = strip.left() + strip.width() * end as f32 / input.frame_count as f32;
                    ui.painter().line_segment(
                        [
                            egui::pos2(x, strip.bottom() - 4.0),
                            egui::pos2(x, strip.bottom()),
                        ],
                        egui::Stroke::new(1.0_f32, crate::theme::MUTED),
                    );
                }
            }
            contacts.min.y += 23.0;
        }
        self.theater
            .show_with_ribbon(ui, body, &detail, &mut response, Some(contacts));
        // The theater has now established the epoch and owned photograph.
        // Start optional map loading after those transitions can reset its state.
        self.theater.update_balance(
            ui.ctx(),
            self.output_path.as_deref().filter(|_| certified),
            input
                .progress
                .analysis_size
                .or(input.progress.plane_size)
                .filter(|_| certified),
        );
        if let Some(index) = response.selected.filter(|&i| i < input.frame_count) {
            self.inspect_frame(index);
        }
        if response.compare_pair.is_some() {
            self.theater.resume_live();
        }
        response
    }
}
fn normal_stage(stage: Stage) -> Option<Stage> {
    match stage {
        Stage::Complete => Some(Stage::Rendering),
        Stage::Failed | Stage::Cancelled => None,
        stage => Some(stage),
    }
}
#[cfg(test)]
#[path = "process-space-tests.rs"]
mod tests;

#[cfg(test)]
#[path = "process-session-tests.rs"]
mod session_tests;

#[path = "process-session.rs"]
mod session;
