//! Develop and Export stations, app side: building their views from app state,
//! applying the intents that need the app (looks, the white-balance sample,
//! versions, export), the depth repair's background re-stack (P7c), and the
//! Export station's preset library, batch and history.
//!
//! The depth repair runs as its own render job, beside `self.job`: the
//! photograph stays loaded and Export stays enabled, exporting the master's
//! baked repairs (`EditorState::export_recipe`) with a visible note.
#![allow(
    dead_code,
    reason = "the Studio 2 shell (P1) calls the show_* parts; the editor polls the rest"
)]
use super::*;
use crate::develop_station::{
    self as station, DevelopIntent, DevelopPanel, DevelopView, RepairView, VersionRow,
    style::StudioPalette,
};
use crate::export_presets::{self as presets, NameFields};
use crate::export_station::{
    self as exporting, BatchContext, BatchDone, BatchProgress, BatchText, ExportIntent,
    ExportPanel, ExportView, HistoryRow, HistoryStatus,
};
use std::{collections::HashMap, path::Path, sync::Arc};
use strehl_edit::{AdaptiveIntent, DevelopmentRecipe};

/// The depth repair's own re-stack.
pub(super) struct DepthRepair {
    job: jobs::RenderJob,
    progress: PipelineProgress,
    pub(super) document: PathBuf,
    recipe: DevelopmentRecipe,
    started: Instant,
    run: Option<crate::workspace_history::Run>,
    stack: Option<crate::workspace_history::NodeId>,
    pub(super) route: RepairRoute,
    /// The whole-stack re-render a region-only rebuild falls back to if it
    /// stops, with its library record.
    fallback: Option<(RenderRequest, crate::workspace_history::Run)>,
}

/// How a depth repair rebuilds (implementation plan E4).
#[derive(Clone, Debug, PartialEq, Eq)]
pub(super) enum RepairRoute {
    /// Only the painted regions, against the open render's master: their
    /// frames alone are decoded and every other pixel keeps its bytes.
    Region,
    /// The whole stack again, and why the region-only rebuild was not used.
    Full(String),
}

impl DepthRepair {
    pub(super) fn status(&self) -> String {
        let seconds = self.started.elapsed().as_secs();
        let area = match self.progress.source_repair {
            Some(repair) if !repair.finished && repair.regions > 1 => {
                format!(" · area {} of {}", repair.region + 1, repair.regions)
            }
            _ => String::new(),
        };
        match self.route {
            RepairRoute::Region => format!("Rebuilding the painted area only{area} · {seconds} s"),
            RepairRoute::Full(_) => format!("Re-stacking the whole stack{area} · {seconds} s"),
        }
    }

    /// Why the whole stack is re-stacked, or what the region-only rebuild keeps.
    pub(super) fn detail(&self) -> String {
        match &self.route {
            RepairRoute::Region => {
                "Region-only: only the painted frames are read; the rest of the photograph keeps its pixels"
                    .into()
            }
            RepairRoute::Full(why) => format!("Whole stack: {why}"),
        }
    }
}

/// App-side state of the two stations.
#[derive(Default)]
pub(super) struct DevelopApp {
    pub(super) panel: DevelopPanel,
    pub(super) repair: Option<DepthRepair>,
    /// The repaired render, opened once the editor is idle.
    repair_ready: Option<Task<PathBuf>>,
    pub(super) notice: Option<String>,
    notice_shown: Option<String>,
    /// The theme's palette, refreshed each frame the station draws.
    pub(super) palette: StudioPalette,
    carry: Option<Task<DevelopmentRecipe>>,
    /// A `--overlay develop-*` or `export-*` state for offscreen checks,
    /// applied once the photograph and the export presets are open.
    pub(super) launch: Option<String>,
}

impl DevelopApp {
    /// Dismiss the inline notice; the same words later are a new notice.
    pub(super) fn dismiss_notice(&mut self) {
        self.notice = None;
        self.notice_shown = None;
    }
}

/// A presets save's result: the bytes written, the one-file marks as now on
/// disk (with the switch on), and the marked ids the window held when it saved.
type PresetsSaved = (
    Vec<u8>,
    Option<crate::gain_map_marks::Marks>,
    std::collections::BTreeSet<String>,
);

/// One recorded export's check: its id, its file's state, its version's
/// recipe (to flag files older than the current edit), and whether its file
/// is a one-file gain-map AVIF (only looked at while the choice is offered).
type HistoryCheck = (
    String,
    HistoryStatus,
    Option<(String, DevelopmentRecipe)>,
    bool,
);

/// App-side state of the Export station.
#[derive(Default)]
pub(super) struct ExportApp {
    pub(super) panel: ExportPanel,
    pub(super) library: Option<presets::Library>,
    library_bytes: Option<Vec<u8>>,
    loading: Option<Task<(presets::LoadedLibrary, crate::gain_map_marks::Marks)>>,
    /// The saved bytes, the marks as now on disk (with the switch on), and
    /// the marked ids this window held when it saved.
    saving: Option<Task<PresetsSaved>>,
    /// Which presets write one file for SDR and HDR (lane d6-gainmap), as
    /// read from their own file beside the presets. With the switch off they
    /// are read only to say that a marked preset wrote an HDR file.
    pub(super) marks: crate::gain_map_marks::Marks,
    /// The ticked presets of the running batch that ask for one file while
    /// the switch is off: their names, for the result's line.
    one_file_off: Vec<String>,
    /// This window's exports from such presets: their history rows say so.
    /// Kept for the window only; with the switch off nothing is written to
    /// record it (the catalog has no field for it, and the marks files are
    /// not touched).
    one_file_off_ids: std::collections::HashSet<String>,
    save_again: bool,
    pub(super) batch: Option<RunningBatch>,
    checked: HashMap<String, HistoryStatus>,
    /// Recorded exports whose file is a one-file gain-map AVIF, found by
    /// reading the file (so a mark an older build lost still shows).
    one_file_files: std::collections::HashSet<String>,
    version_recipes: HashMap<String, DevelopmentRecipe>,
    checking: Option<Task<Vec<HistoryCheck>>>,
    folder: Option<Task<Option<PathBuf>>>,
    /// Reveal and Open folder, kept so a failure is reported, not dropped.
    reveals: Vec<Task<()>>,
    pub(super) error: Option<String>,
    error_shown: Option<String>,
    /// The last success in words, and whether it offers Open folder.
    pub(super) done: Option<(String, bool)>,
}

impl ExportApp {
    /// An error replaces the last success at the head of the inspector.
    pub(super) fn fail(&mut self, error: impl Into<String>) {
        self.error = Some(error.into());
        self.done = None;
    }

    pub(super) fn succeed(&mut self, text: impl Into<String>, folder: bool) {
        self.done = Some((text.into(), folder));
        self.error = None;
        self.error_shown = None;
    }

    pub(super) fn dismiss(&mut self) {
        self.error = None;
        self.error_shown = None;
        self.done = None;
    }
}

pub(super) struct RunningBatch {
    pub(super) progress: Arc<BatchProgress>,
    task: Task<(Option<crate::workspace_history::PhotoVersion>, BatchDone)>,
    /// Where the files go, for the result line.
    folder: PathBuf,
}

/// Local `9 Nov 22:10` for a Unix time.
fn when_text(seconds: u64) -> String {
    chrono::DateTime::from_timestamp(seconds as i64, 0)
        .map(|t| {
            t.with_timezone(&chrono::Local)
                .format("%-d %b %H:%M")
                .to_string()
        })
        .unwrap_or_default()
}

/// Today's local date for the `{date}` name token.
fn date_text() -> String {
    chrono::Local::now().format("%Y-%m-%d").to_string()
}

impl StrehlApp {
    // ------------------------------------------------------------- develop

    /// The subject of the open photograph: its key, name and calibration.
    pub(super) fn develop_subject(&self) -> (String, String, Option<f64>) {
        let stack = self.active_stack;
        let subject = stack.and_then(|id| self.catalog.subject_of(id));
        if let Some(node) = subject.and_then(|id| self.catalog.node(id)) {
            let scale = node
                .subject
                .as_ref()
                .and_then(|meta| meta.scale.as_ref())
                .map(|s| s.um_per_px);
            return (format!("subject-{}", node.id), node.name.clone(), scale);
        }
        let name = self
            .editor
            .path
            .as_ref()
            .and_then(|p| p.parent())
            .and_then(|p| p.file_name())
            .map_or_else(|| "photograph".into(), |n| n.to_string_lossy().into_owned());
        (format!("photo-{name}"), name, None)
    }

    fn develop_versions(&self) -> Vec<VersionRow> {
        let mut rows = vec![VersionRow {
            id: String::new(),
            name: "Edited now".into(),
            detail: format!(
                "{} layer{}",
                self.editor.recipe.regions.len(),
                if self.editor.recipe.regions.len() == 1 {
                    ""
                } else {
                    "s"
                }
            ),
            current: true,
        }];
        if let Some(path) = &self.editor.path {
            rows.extend(
                self.catalog
                    .photo_versions
                    .iter()
                    .rev()
                    .filter(|v| &v.owner.output == path)
                    .take(32)
                    .map(|v| VersionRow {
                        id: v.id.clone(),
                        name: v.name.clone(),
                        detail: when_text(v.created),
                        current: false,
                    }),
            );
        }
        rows
    }

    fn look_state(&self) -> (Option<usize>, Option<f32>) {
        let field = self
            .editor
            .recipe
            .adaptive_scope(self.editor.selected.as_deref());
        let look = field.and_then(|f| {
            station::looks()
                .iter()
                .position(|look| look.parameters == f.parameters)
        });
        (look, field.map(|f| f.amount))
    }

    /// Build the Develop view for this frame and run `show` with it.
    fn with_develop_view<R>(
        &mut self,
        show: impl FnOnce(
            &DevelopView<'_>,
            &[station::layers::LayerRow],
            &mut DevelopPanel,
            &station::DevelopCanvas,
        ) -> R,
    ) -> Option<R> {
        self.with_develop_view_and_rail(|view, rows, panel, canvas, _| {
            show(view, rows, panel, canvas)
        })
    }

    /// `with_develop_view`, plus the Stack station's depth rail for the brush.
    fn with_develop_view_and_rail<R>(
        &mut self,
        show: impl FnOnce(
            &DevelopView<'_>,
            &[station::layers::LayerRow],
            &mut DevelopPanel,
            &station::DevelopCanvas,
            &mut dyn station::DepthRail,
        ) -> R,
    ) -> Option<R> {
        let loaded = self.editor.loaded.as_ref()?;
        let palette = self.edit_pane.develop.palette;
        let (_, _, um_per_px) = self.develop_subject();
        let (look, look_amount) = self.look_state();
        let versions = self.develop_versions();
        let baked = loaded.image.baked_recipe.clone();
        let pending_ids: Vec<String> = {
            let held = baked
                .as_ref()
                .map(|b| {
                    b.regions
                        .iter()
                        .filter(|r| r.enabled && r.source_range.is_some())
                        .cloned()
                        .collect::<Vec<_>>()
                })
                .unwrap_or_default();
            self.editor
                .recipe
                .regions
                .iter()
                .filter(|r| r.enabled && r.source_range.is_some())
                .filter(|r| {
                    !held.iter().any(|h| {
                        h.id == r.id
                            && h.shape == r.shape
                            && h.feather == r.feather
                            && h.source_range == r.source_range
                    })
                })
                .map(|r| r.id.clone())
                .collect()
        };
        let rows =
            station::layers::layer_rows(&self.editor.recipe, |r| pending_ids.contains(&r.id));
        let render = self
            .editor
            .path
            .as_ref()
            .and_then(|p| p.parent())
            .and_then(|p| p.file_name())
            .map_or_else(
                || "this render".into(),
                |n| n.to_string_lossy().into_owned(),
            );
        // Plan S4: whether the capture has an outline, read once a capture.
        let capture = self.stack.as_ref().map(|s| s.directory.clone());
        if self.develop_subject.as_ref().map(|c| &c.0) != capture.as_ref() {
            self.develop_subject = capture.map(|c| {
                let points = match subject_polygon(&c) {
                    Some(strehl_edit::RegionShape::Polygon { points }) => Some(Arc::new(points)),
                    _ => None,
                };
                (c, points)
            });
            self.editor.capture_outline = self.develop_subject.as_ref().and_then(|c| c.1.clone());
        }
        let subject_outline = self.develop_subject.as_ref().is_some_and(|c| c.1.is_some());
        let view = DevelopView {
            subject_outline,
            palette: &palette,
            recipe: &self.editor.recipe,
            scope: self.editor.selected.as_deref(),
            histogram: self.editor.histogram.as_deref(),
            look,
            look_amount,
            look_busy: self.adaptive_busy() || self.presets_busy(),
            versions: &versions,
            render: &render,
            repair: RepairView {
                pending: self.editor.repairs_pending(),
                running: self
                    .edit_pane
                    .develop
                    .repair
                    .as_ref()
                    .map(DepthRepair::status),
            },
            planes: self.stack.as_ref().map(|s| s.frames.len()),
            um_per_px,
            image_size: [loaded.image.width, loaded.image.height],
            hdr_photo: loaded.image.origin == strehl_edit::ImageOrigin::SceneLinear,
            hdr_available: self.editor.viewport.hdr_available(loaded.image.origin),
            hdr_display: self.editor.viewport.hdr_active(loaded.image.origin),
            display: self.develop_display_lines(),
            ground_status: self.editor.ground_status(),
            ground_robust: self.controls.settings.ground_robust,
            spot_status: self.editor.spot_status.clone(),
            relief_held: self.editor.relief_held.clone(),
            plate_held: self.editor.plate_held.clone(),
            key_areas_held: self.editor.key_areas_held.clone(),
            plate_note: self.editor.plate_note(),
            plate: (self.editor.develop.tool == station::DevelopTool::Crop)
                .then_some(&self.editor.develop.plate),
        };
        let canvas = &self.editor.develop;
        let panel = &mut self.edit_pane.develop.panel;
        let mut rail = super::station_stack::DevelopRangeRail {
            station: &mut self.stack_station,
            progress: &self.progress,
        };
        Some(show(&view, &rows, panel, canvas, &mut rail))
    }

    /// The tools strip, for the shell's 44 px column, with the Develop keys.
    pub(super) fn show_develop_tools(&mut self, ui: &mut egui::Ui) {
        self.edit_pane.develop.palette = StudioPalette::of(ui.ctx());
        let palette = self.edit_pane.develop.palette;
        let mut intents = Vec::new();
        if let Some(tool) = station::tools_strip(ui, &palette, self.editor.develop.tool) {
            intents.push(DevelopIntent::SelectTool(tool));
        }
        if let Some(tool) = station::tool_shortcut(ui.ctx()) {
            intents.push(DevelopIntent::SelectTool(tool));
        }
        intents.extend(station::view_shortcuts(ui.ctx(), &self.editor.develop));
        let time = ui.input(|i| i.time);
        self.handle_develop_intents(intents, time);
    }

    /// The control strip, drawn into the shell's 36 px row.
    pub(super) fn show_develop_strip(&mut self, ui: &mut egui::Ui) {
        self.edit_pane.develop.palette = StudioPalette::of(ui.ctx());
        let intents = self
            .with_develop_view(|view, _, _, canvas| station::control_strip(ui, view, canvas))
            .unwrap_or_default();
        let time = ui.input(|i| i.time);
        self.handle_develop_intents(intents, time);
    }

    /// The rail slot while the depth brush is out: the Stack station's depth
    /// rail, so the painted area's planes read as they do in Stack.
    pub(super) fn show_develop_rail(&mut self, ui: &mut egui::Ui) {
        let intents = self
            .with_develop_view_and_rail(|view, _, _, canvas, rail| {
                station::depth_rail(ui, view, canvas, rail)
            })
            .unwrap_or_default();
        let time = ui.input(|i| i.time);
        self.handle_develop_intents(intents, time);
    }

    /// The inspector's tab captions and the open tab.
    pub(super) fn develop_tab_labels(
        &mut self,
    ) -> Option<([(station::InspectorTab, String); 3], station::InspectorTab)> {
        self.with_develop_view(|view, rows, panel, _| (station::tab_labels(view, rows), panel.tab))
    }

    /// The open tab, for a body the caller pads and scrolls.
    pub(super) fn show_develop_tab(&mut self, ui: &mut egui::Ui) -> Vec<DevelopIntent> {
        self.with_develop_view(|view, rows, panel, _| station::tab_contents(ui, panel, view, rows))
            .unwrap_or_default()
    }

    /// What the display reports, for Develop's Display group.
    fn develop_display_lines(&self) -> Vec<String> {
        let Some(presenter) = &self.editor.viewport.presenter else {
            return Vec::new();
        };
        let display = presenter.status();
        let mut lines = vec![
            if display.active {
                "Display · HDR active".to_owned()
            } else {
                "Display · SDR".to_owned()
            },
            display.monitor.clone(),
            display.reason.clone(),
        ];
        if display.active {
            lines.push(format!(
                "{:.0} nits white · {:.0} nits peak",
                display.sdr_white_nits, display.peak_nits
            ));
        }
        lines.retain(|line| !line.is_empty());
        lines
    }

    /// The inspector footer: Export… and Save version.
    pub(super) fn show_develop_footer(&mut self, ui: &mut egui::Ui) {
        let intents = self
            .with_develop_view(|view, _, _, _| station::inspector_footer(ui, view))
            .unwrap_or_default();
        let time = ui.input(|i| i.time);
        self.handle_develop_intents(intents, time);
    }

    /// Export is enabled whenever a photograph is open and idle; a pending
    /// depth repair no longer blocks it (P7c).
    pub(super) fn develop_can_export(&self) -> bool {
        self.develop_export_blocker().is_none()
    }

    /// What an export waits for, in words; `None` when it can start.
    pub(super) fn develop_export_blocker(&self) -> Option<&'static str> {
        if self.editor.loaded.is_none() {
            Some("Open a completed photograph first")
        } else if self.editor.loading.is_some() || self.editor.path != self.result {
            Some("Wait for the photograph to finish opening")
        } else if self.editor.shown_without_settings() {
            Some(crate::edit_workspace::unread::UNREAD_BLOCKER)
        } else if self.editor.exporting.is_some() {
            Some("Wait for the current export to finish")
        } else if self.photo_history_busy() {
            Some("Wait for the version being saved to finish")
        } else if self.editor.dialog.is_some() {
            Some("Close the open file dialog first")
        } else if self.adaptive_busy() {
            Some("Wait for the look to finish calculating")
        } else if self.presets_busy() {
            Some("Wait for the saved look to finish applying")
        } else {
            None
        }
    }

    /// Shown wherever an export starts while a repair waits.
    pub(super) fn repair_export_note(&self) -> Option<&'static str> {
        self.editor
            .repairs_pending()
            .then_some("A depth repair is pending: this export uses the last finished pixels.")
    }

    pub(super) fn handle_develop_intents(&mut self, intents: Vec<DevelopIntent>, time: f64) {
        for intent in intents {
            if let Err(error) = self.handle_develop_intent(&intent, time) {
                self.edit_pane.develop.notice = Some(error.to_string());
            }
        }
    }

    fn handle_develop_intent(&mut self, intent: &DevelopIntent, time: f64) -> anyhow::Result<()> {
        if let DevelopIntent::SetGroundRobust(on) = *intent {
            // One setting with the render settings' "Find the ground in every
            // pocket"; a measured key is measured again under the new rule.
            self.controls.settings.ground_robust = on;
            self.editor.ground_largest_only = !on;
            let measured = self
                .editor
                .recipe
                .backdrop
                .is_some_and(|b| b.key == strehl_edit::BackdropKey::Ground);
            if measured {
                self.editor
                    .apply_develop(&DevelopIntent::MeasureGround, time)?;
            }
            return Ok(());
        }
        if *intent == DevelopIntent::SubjectRegion {
            // Plan S4: the capture's outline (its outer rings; the
            // photograph is the active area) as a polygon region.
            let capture = self
                .stack
                .as_ref()
                .map(|s| s.directory.clone())
                .ok_or_else(|| anyhow::anyhow!("Open the stack this photograph came from"))?;
            let shape = subject_polygon(&capture)
                .ok_or_else(|| anyhow::anyhow!("This capture has no subject outline"))?;
            let id = self.editor.add_region(shape)?;
            if let Some(region) = self.editor.recipe.regions.iter_mut().find(|r| r.id == id) {
                region.name = "Subject".into();
            }
            return Ok(());
        }
        if self.editor.apply_develop(intent, time)? {
            return Ok(());
        }
        let keep_amount = || self.look_state().1.unwrap_or(1.0);
        match intent {
            DevelopIntent::PickLook(i) | DevelopIntent::ResetToLook(i) => {
                let look = station::looks()
                    .get(*i)
                    .copied()
                    .ok_or_else(|| anyhow::anyhow!("No such look"))?;
                let amount = keep_amount();
                self.start_adaptive_parameters(
                    amount,
                    AdaptiveIntent::Balance,
                    look.parameters,
                    false,
                )?;
            }
            DevelopIntent::Recalculate => {
                let field = self
                    .editor
                    .recipe
                    .adaptive_scope(self.editor.selected.as_deref())
                    .ok_or_else(|| anyhow::anyhow!("Choose a look first"))?;
                let (parameters, amount) = (field.parameters, field.amount);
                // Recalculate keeps the amount (it reset to 1.00 before P7).
                self.start_adaptive_parameters(amount, AdaptiveIntent::Balance, parameters, false)?;
            }
            DevelopIntent::SetLookAmount(amount) => {
                self.editor.refuse_unread_settings("not changed")?;
                let before = self.editor.recipe.clone();
                self.set_spatial_amount(*amount)?;
                if self.editor.recipe != before {
                    self.editor.begin_edit(before, time);
                }
            }
            DevelopIntent::PickNeutral => {
                self.editor.develop.tool = station::DevelopTool::WhiteBalance;
            }
            DevelopIntent::SampleNeutral(uv) => {
                self.editor.refuse_unread_settings("not changed")?;
                let pick = self
                    .editor
                    .loaded
                    .as_ref()
                    .and_then(|loaded| loaded.image.pick_white_balance(*uv, 3))
                    .ok_or_else(|| {
                        anyhow::anyhow!(
                            "That spot has no light to balance; pick something neutral and lit"
                        )
                    })?;
                let before = self.editor.recipe.clone();
                let index = self
                    .editor
                    .selected
                    .as_ref()
                    .and_then(|id| self.editor.recipe.regions.iter().position(|r| &r.id == id));
                let adjustments = match index {
                    Some(i) => &mut self.editor.recipe.regions[i].adjustments,
                    None => &mut self.editor.recipe.global,
                };
                adjustments.temperature = pick.temperature;
                adjustments.tint = pick.tint;
                self.editor.before = false;
                self.editor.begin_edit(before, time);
                self.editor.commit_edit();
                self.edit_pane.develop.notice = pick.clamped.then(|| {
                    "This neutral needs more than warmth and tint can give (a factor of 2); it is partly corrected.".into()
                });
            }
            DevelopIntent::StartRepair => self.start_depth_repair()?,
            DevelopIntent::SaveVersion => {
                // The name field is at the head of Versions, where the saved
                // version will be listed.
                self.open_save_edit_version();
                self.edit_pane.develop.panel.tab = station::InspectorTab::Versions;
            }
            DevelopIntent::OpenVersion(id) if !id.is_empty() => self.restore_edit_version(id)?,
            DevelopIntent::CarryVersion(id) if !id.is_empty() => self.carry_version(id)?,
            DevelopIntent::Export => {
                // Export… is the way to the next station (mockup
                // `data-go="export"`), carrying the edit as it stands.
                self.editor.commit_edit();
                self.go_station(super::studio_route::Station::Export);
            }
            DevelopIntent::SetHdr(on) => self.editor.viewport.prefer_sdr = !on,
            _ => {}
        }
        Ok(())
    }

    /// Apply a version's recipe to the current render, keeping this master's
    /// repairs: "carry to the new render". The payload is read on a worker.
    fn carry_version(&mut self, id: &str) -> anyhow::Result<()> {
        anyhow::ensure!(
            self.edit_pane.develop.carry.is_none(),
            "A version is already being carried"
        );
        let record = self
            .catalog
            .photo_versions
            .iter()
            .find(|v| v.id == id)
            .cloned()
            .ok_or_else(|| anyhow::anyhow!("This version is no longer listed"))?;
        let root = self
            .catalog
            .history_root()
            .ok_or_else(|| anyhow::anyhow!("No project storage folder is available"))?;
        self.edit_pane.develop.carry = Some(jobs::spawn_task("strehl-carry-version", move |_| {
            crate::workspace_history::photographs::read_preview_recipe(&root, &record)
        }));
        Ok(())
    }

    /// Per frame, from `poll_editing`.
    pub(super) fn poll_develop(&mut self, ctx: &egui::Context) {
        let develop = &mut self.edit_pane.develop;
        if develop.notice.is_some() && develop.notice != develop.notice_shown {
            develop.notice_shown = develop.notice.clone();
            let text = develop.notice.clone().unwrap_or_default();
            self.shell.notices.push(
                crate::notices::Severity::Warning,
                crate::notices::Source::Develop,
                text,
                None,
            );
        }
        let station = &mut self.export_pane.station;
        if station.error.is_some() && station.error != station.error_shown {
            station.error_shown = station.error.clone();
            let text = station.error.clone().unwrap_or_default();
            self.shell.notices.push(
                crate::notices::Severity::Warning,
                crate::notices::Source::Export,
                text,
                None,
            );
        }
        let (_, _, um_per_px) = self.develop_subject();
        self.editor.um_per_px = um_per_px;
        // Crop and straighten's choices are kept with the preferences.
        let plate = &mut self.editor.develop.plate;
        if !plate.settings_known {
            plate.settings = self.shell.prefs.plate;
            plate.settings_known = true;
        } else if plate.settings != self.shell.prefs.plate {
            self.shell.prefs.plate = plate.settings;
            self.shell.prefs_dirty = true;
        }
        self.apply_develop_launch(ctx);
        if self.editor.loaded.is_some()
            && self.editor.develop.plate.launch.is_some()
            && let Some(action) = self.editor.develop.plate.launch_action()
        {
            self.handle_develop_intents(vec![DevelopIntent::Plate(action)], 0.0);
        }
        let intents = self.editor.develop.take_intents();
        if !intents.is_empty() {
            let time = ctx.input(|i| i.time);
            self.handle_develop_intents(intents, time);
        }
        if let Some(result) = self
            .edit_pane
            .develop
            .carry
            .as_ref()
            .and_then(|task| task.receiver.try_recv().ok())
        {
            self.edit_pane.develop.carry = None;
            match result {
                Ok(recipe) => {
                    let baked = self
                        .editor
                        .loaded
                        .as_ref()
                        .and_then(|loaded| loaded.image.baked_recipe.clone());
                    let carried = recipe.with_baked_repairs(baked.as_ref());
                    if let Err(error) = self.editor.replace(carried) {
                        self.edit_pane.develop.notice = Some(error.to_string());
                    }
                }
                Err(error) => self.edit_pane.develop.notice = Some(error),
            }
        }
        self.poll_depth_repair(ctx);
        self.poll_export_station(ctx);
    }

    /// The `--overlay` states of these stations, for offscreen screenshots:
    /// Save version's name field, the HDR (AVIF) preset in the editor, and
    /// a sample result line (its words are a fixture; nothing is written).
    fn apply_develop_launch(&mut self, ctx: &egui::Context) {
        if self.edit_pane.develop.launch.is_none()
            || self.editor.loaded.is_none()
            || self.editor.path.is_none()
            || self.export_pane.station.library.is_none()
        {
            return;
        }
        let Some(launch) = self.edit_pane.develop.launch.take() else {
            return;
        };
        match launch.as_str() {
            "develop-save-version" => {
                let time = ctx.input(|i| i.time);
                self.handle_develop_intents(vec![DevelopIntent::SaveVersion], time);
            }
            // The Backdrop tool with the first region that has a choice (else
            // the first) selected, for `marks` with Clipping on; or the lasso
            // out: the screenshot path cannot click or draw.
            "develop-key-area" | "develop-key-marks" => {
                let recipe = &self.editor.recipe;
                let region = recipe.key_areas.first().map(|a| a.region.clone());
                self.editor.selected =
                    region.or_else(|| recipe.regions.first().map(|r| r.id.clone()));
                let mut intents = vec![DevelopIntent::SelectTool(
                    crate::develop_station::DevelopTool::Backdrop,
                )];
                if launch == "develop-key-marks" {
                    intents.push(DevelopIntent::ToggleClipping);
                }
                self.handle_develop_intents(intents, 0.0);
            }
            // The Versions tab, where the steps of the history are listed.
            "develop-steps" => {
                self.edit_pane.develop.panel.tab = station::InspectorTab::Versions;
            }
            "develop-lasso" => {
                self.handle_develop_intents(vec![DevelopIntent::RegionDrawing(4)], 0.0);
            }
            "export-hdr" => {
                let station = &mut self.export_pane.station;
                station.panel.selected = station.library.as_ref().and_then(|library| {
                    library
                        .presets
                        .iter()
                        .find(|p| p.name == "HDR")
                        .map(|p| p.id.clone())
                });
            }
            "export-result" => {
                let text = format!(
                    "Wrote 2 files to {}",
                    crate::display_path::display_path(&self.output)
                );
                self.export_pane.station.succeed(text, true);
            }
            // "Copyright and description" on, with sample text, in memory
            // only: an offscreen launch never saves preferences, the catalog
            // or the presets.
            "export-words" | "export-words-off" => {
                let on = launch == "export-words";
                if on {
                    self.shell.prefs.artist = "A. N. Photographer".into();
                    self.shell.prefs.copyright = "© 2026 A. N. Photographer".into();
                    if let Some(path) = self.editor.path.clone() {
                        self.catalog
                            .photo_descriptions
                            .insert(path, "Weevil on moss, dorsal view".into());
                    }
                }
                if let Some(library) = self.export_pane.station.library.as_mut() {
                    for preset in &mut library.presets {
                        if let presets::PresetOutput::Image(image) = &mut preset.output {
                            image.copyright = on;
                            image.description = on;
                        }
                    }
                }
            }
            _ => {}
        }
        ctx.request_repaint();
    }

    // -------------------------------------------------------- depth repair

    /// Re-stack with the recipe's repairs as a separate job. The photograph
    /// stays loaded and editable; `self.job` stays free.
    pub(super) fn start_depth_repair(&mut self) -> anyhow::Result<()> {
        anyhow::ensure!(
            self.edit_pane.develop.repair.is_none(),
            "A depth repair is already rebuilding"
        );
        if let Some(blocker) = self.stack_start_blocker() {
            anyhow::bail!(blocker);
        }
        anyhow::ensure!(
            self.editor.loaded.is_some() && self.editor.path == self.result,
            "Open the stack's photograph first"
        );
        anyhow::ensure!(
            self.controls.settings.session.is_none(),
            "Session stacking does not yet support source-range repairs"
        );
        let (Some(stack), Some(engine), Some(document)) = (
            self.stack.as_ref(),
            self.engine.clone(),
            self.editor.path.clone(),
        ) else {
            anyhow::bail!("Choose the stack's source photos first");
        };
        self.editor.commit_edit();
        let recipe = self.editor.recipe.clone();
        let mut run = crate::workspace_history::Run {
            directory: PathBuf::new(),
            source: stack.directory.clone(),
            output: PathBuf::new(),
            log: PathBuf::new(),
            label: format!(
                "{} · repaired",
                stack
                    .directory
                    .file_name()
                    .unwrap_or_default()
                    .to_string_lossy()
            ),
            created: crate::workspace_history::timestamp(),
            status: "Stacking".into(),
            frames: self
                .controls
                .settings
                .frame_limit
                .unwrap_or(stack.frames.len())
                .min(stack.frames.len()),
            sources: crate::workspace_history::source_identities(stack),
            settings: self.controls.settings.clone(),
            exposure: self.controls.exposure,
            gate: self.controls.gate,
            workers: self.controls.workers,
            pinned: false,
            imported: None,
        };
        let full = RenderRequest {
            history_of: self.keeps_a_history(),
            cpu_fold: false,
            executable: engine.clone(),
            source: stack.directory.clone(),
            output_parent: self.output.clone(),
            exposure_ev: self.controls.exposure,
            pyramid_gate: self.controls.gate,
            worker_threads: Some(self.controls.workers),
            settings: self.controls.settings.clone(),
            retain_master: true,
            recipe: Some(recipe.clone()),
        };
        let (job, route, fallback) = match self.region_only_source(&engine, &recipe) {
            Ok((original, request)) => {
                let fallback = (full, run.clone());
                run.label = run.label.replace("· repaired", "· region repaired");
                run.settings = request.settings.clone();
                run.exposure = request.exposure_ev;
                run.gate = request.pyramid_gate;
                (
                    jobs::start_render_with(request, Some(original)),
                    RepairRoute::Region,
                    Some(fallback),
                )
            }
            Err(why) => (jobs::start_render(full), RepairRoute::Full(why), None),
        };
        self.edit_pane.develop.repair = Some(DepthRepair {
            job,
            progress: PipelineProgress::default(),
            document,
            recipe,
            started: Instant::now(),
            run: Some(run),
            stack: self.active_stack,
            route,
            fallback,
        });
        self.edit_pane.develop.notice = None;
        Ok(())
    }

    /// The open photograph, where its edits have a history: that goes along with them.
    fn keeps_a_history(&self) -> Option<PathBuf> {
        let photo = self.editor.path.clone();
        photo.filter(|_| self.editor.history.on)
    }

    /// The open render, when a region-only rebuild can repair it: its
    /// master, photograph, log and warp map, and the request its own
    /// settings make. Otherwise why the whole stack must be re-stacked.
    pub(super) fn region_only_source(
        &self,
        engine: &Path,
        recipe: &DevelopmentRecipe,
    ) -> Result<(jobs::RegionOnlySource, RenderRequest), String> {
        let result = self.result.as_ref().ok_or("no render is open")?;
        let run = self
            .catalog
            .runs
            .iter()
            .find(|run| run.owns_output(result))
            .ok_or("the open render is not in the library")?;
        if run.status != "Saved" {
            return Err(format!("its render is {}", run.status.to_lowercase()));
        }
        if run.settings.session.is_some() || run.settings.temporal_energy {
            return Err("its render is a session or uses temporal smoothing".into());
        }
        let stack = self
            .stack
            .as_ref()
            .ok_or("its source photos are not open")?;
        let master = self
            .editor
            .loaded
            .as_ref()
            .map(|loaded| loaded.source.clone())
            .filter(|master| master != &run.output && master.is_file())
            .ok_or("its render kept no linear master")?;
        if !run.output.is_file() || !run.log.is_file() {
            return Err("its photograph or render log is missing".into());
        }
        // Renders before the shared engine cache kept their alignment in
        // their own folder; later ones find it in the shared cache.
        let warp_map = std::fs::read_dir(run.directory.join("cache"))
            .ok()
            .map(|entries| {
                entries
                    .flatten()
                    .map(|entry| entry.path())
                    .filter(|path| path.to_string_lossy().ends_with(".warpmap.txt"))
                    .collect::<Vec<_>>()
            })
            .filter(|maps| maps.len() == 1)
            .and_then(|mut maps| maps.pop());
        let mut settings = run.settings.clone();
        // A second pass over every frame; the repaired render has none.
        settings.confidence_map = false;
        Ok((
            jobs::RegionOnlySource {
                master,
                photo: run.output.clone(),
                log: run.log.clone(),
                warp_map,
            },
            RenderRequest {
                history_of: self.keeps_a_history(),
                cpu_fold: false,
                executable: engine.to_path_buf(),
                source: stack.directory.clone(),
                output_parent: self.output.clone(),
                exposure_ev: run.exposure,
                pyramid_gate: run.gate,
                worker_threads: Some(self.controls.workers),
                settings,
                retain_master: true,
                recipe: Some(recipe.clone()),
            },
        ))
    }

    /// The repair in the activity tray, saying which rebuild runs.
    pub(super) fn report_depth_repair(&self, activities: &mut crate::activity::Activities) {
        let Some(repair) = &self.edit_pane.develop.repair else {
            return;
        };
        let mut status = crate::activity::ActivityStatus::new(
            crate::activity::ActivityKind::Repair,
            "depth-repair",
            match repair.route {
                RepairRoute::Region => "Depth repair · painted area only".to_owned(),
                RepairRoute::Full(_) => "Depth repair · whole stack".to_owned(),
            },
            crate::activity::Lane::Heavy,
        )
        .with_phase(repair.status())
        .with_cancel(crate::activity::CancelMode::Cooperative);
        status.facts = repair.detail();
        if let Some(r) = repair.progress.source_repair {
            status.done = Some(r.completed as u64);
            status.total = Some((r.last + 1 - r.first) as u64);
        }
        activities.report(status);
    }

    pub(super) fn cancel_depth_repair(&mut self) {
        if let Some(repair) = &self.edit_pane.develop.repair {
            repair.job.cancel();
        }
    }

    fn poll_depth_repair(&mut self, ctx: &egui::Context) {
        let mut events = Vec::new();
        if let Some(repair) = &self.edit_pane.develop.repair {
            while events.len() < 256
                && let Ok(event) = repair.job.receiver.try_recv()
            {
                events.push(event);
            }
            ctx.request_repaint_after(Duration::from_millis(250));
        }
        for event in events {
            match event {
                RenderEvent::Started {
                    directory,
                    output,
                    log,
                } => {
                    let Some(repair) = self.edit_pane.develop.repair.as_mut() else {
                        break;
                    };
                    if let Some(mut run) = repair.run.take() {
                        run.directory = directory;
                        run.output = output;
                        run.log = log;
                        match repair.stack {
                            Some(id) => {
                                if self.catalog.add_revision(id, run.clone()).is_err() {
                                    self.catalog.add(run);
                                }
                            }
                            None => self.catalog.add(run),
                        }
                        self.persist_catalog();
                    }
                }
                RenderEvent::Log(text) => {
                    if let Some(repair) = self.edit_pane.develop.repair.as_mut() {
                        repair.progress.ingest(&text);
                    }
                }
                // The repair shows only its progress line. Its per-plane maps
                // are read from the evidence file when the repaired render opens.
                RenderEvent::Evidence(_) => {}
                RenderEvent::Finished(outcome) => {
                    let Some(repair) = self.edit_pane.develop.repair.take() else {
                        break;
                    };
                    match outcome {
                        RenderOutcome::Completed {
                            directory, output, ..
                        } => {
                            self.catalog.finish(&directory, "Saved");
                            self.persist_catalog();
                            self.finish_depth_repair(repair, output);
                        }
                        RenderOutcome::Cancelled { directory } => {
                            self.catalog.finish(&directory, "Cancelled");
                            self.persist_catalog();
                            self.edit_pane.develop.notice = Some(
                                "The depth repair was cancelled; the photograph is unchanged."
                                    .into(),
                            );
                        }
                        RenderOutcome::Failed { directory, message } => {
                            if let Some(path) = &directory {
                                self.catalog.finish(path, "Failed");
                                self.persist_catalog();
                            }
                            // A region-only rebuild that stops falls back to
                            // the whole stack, and says so.
                            if let (RepairRoute::Region, Some((full, run))) =
                                (&repair.route, repair.fallback)
                            {
                                self.edit_pane.develop.notice = Some(format!(
                                    "Rebuilding only the painted area stopped ({message}); \
                                     re-stacking the whole stack instead."
                                ));
                                self.edit_pane.develop.repair = Some(DepthRepair {
                                    job: jobs::start_render(full),
                                    progress: PipelineProgress::default(),
                                    document: repair.document,
                                    recipe: repair.recipe,
                                    started: Instant::now(),
                                    run: Some(run),
                                    stack: repair.stack,
                                    route: RepairRoute::Full(format!(
                                        "the region-only rebuild stopped: {message}"
                                    )),
                                    fallback: None,
                                });
                                break;
                            }
                            self.edit_pane.develop.notice =
                                Some(format!("The depth repair stopped: {message}"));
                        }
                    }
                }
            }
        }
        // Open the repaired render once the editor is idle.
        if let Some(result) = self
            .edit_pane
            .develop
            .repair_ready
            .as_ref()
            .and_then(|task| task.receiver.try_recv().ok())
        {
            self.edit_pane.develop.repair_ready = None;
            match result {
                Ok(output) => {
                    self.result = Some(output.clone());
                    self.open_result(output);
                    self.edit_pane.develop.notice =
                        Some("The depth repair is finished; this is the repaired render.".into());
                }
                Err(error) => self.edit_pane.develop.notice = Some(error),
            }
        }
    }

    /// Carry the live edit to the repaired render, then open it.
    fn finish_depth_repair(&mut self, repair: DepthRepair, output: PathBuf) {
        let current = self.editor.path.as_ref() == Some(&repair.document);
        // Edits made during the re-stack travel with the photograph; repairs
        // painted meanwhile stay pending against the new master.
        let recipe = if current && !self.editor.shown_without_settings() {
            self.editor.commit_edit();
            self.editor.recipe.clone()
        } else {
            repair.recipe
        };
        if !current {
            self.edit_pane.develop.notice = Some(format!(
                "The depth repair is finished: {}",
                crate::display_path::display_path(&output)
            ));
            return;
        }
        self.edit_pane.develop.repair_ready =
            Some(jobs::spawn_task("strehl-repair-carry", move |_| {
                let sidecar = crate::edit_workspace::recipe_path(&output);
                if !sidecar.exists() {
                    let bytes = serde_json::to_vec_pretty(&recipe)?;
                    let mut file = std::fs::OpenOptions::new()
                        .write(true)
                        .create_new(true)
                        .open(&sidecar)?;
                    std::io::Write::write_all(&mut file, &bytes)?;
                    file.sync_all()?;
                    crate::edit_workspace::write_new_ground_spots(&sidecar, &recipe.ground_spots)?;
                    crate::edit_workspace::write_new_relief(
                        &sidecar,
                        &strehl_edit::ReliefFile::of(&recipe),
                    )?;
                    crate::edit_workspace::plate::write_new_plate(&sidecar, recipe.plate)?;
                    crate::edit_workspace::key_areas::write_new_key_areas(
                        &sidecar,
                        &strehl_edit::KeyAreasFile::of(&recipe),
                    )?;
                }
                Ok(output)
            }));
    }

    // ------------------------------------------------------------- export

    fn export_library_path(&self) -> Option<PathBuf> {
        self.catalog.path.as_deref().map(presets::library_path)
    }

    /// This photograph's description for its exports (empty: none).
    pub(super) fn photo_description(&self) -> String {
        self.editor
            .path
            .as_ref()
            .and_then(|path| self.catalog.photo_descriptions.get(path))
            .cloned()
            .unwrap_or_default()
    }

    /// The text "Copyright and description" writes, as a batch takes it:
    /// cleaned as Preferences keeps it, the description as the catalog does.
    pub(super) fn export_batch_text(&self) -> BatchText {
        use crate::studio_preferences::{MAX_ARTIST_BYTES, MAX_COPYRIGHT_BYTES, export_line};
        BatchText {
            artist: export_line(&self.shell.prefs.artist, MAX_ARTIST_BYTES),
            copyright: export_line(&self.shell.prefs.copyright, MAX_COPYRIGHT_BYTES),
            description: self.photo_description(),
        }
    }

    /// Keep what was typed into a words line in Export: the artist and
    /// copyright in Preferences (`studio.json`), the description in the
    /// catalog against this photograph. Empty removes it.
    pub(super) fn set_export_words(
        &mut self,
        field: exporting::WordsField,
        text: &str,
    ) -> anyhow::Result<()> {
        use crate::studio_preferences::{MAX_ARTIST_BYTES, MAX_COPYRIGHT_BYTES, export_line};
        use exporting::WordsField;
        match field {
            WordsField::Artist | WordsField::Copyright => {
                let max = if field == WordsField::Artist {
                    MAX_ARTIST_BYTES
                } else {
                    MAX_COPYRIGHT_BYTES
                };
                let line = export_line(text, max);
                let prefs = &mut self.shell.prefs;
                let slot = if field == WordsField::Artist {
                    &mut prefs.artist
                } else {
                    &mut prefs.copyright
                };
                if *slot != line {
                    *slot = line;
                    self.shell.prefs_dirty = true;
                }
            }
            WordsField::Description => {
                let path = self
                    .editor
                    .path
                    .clone()
                    .ok_or_else(|| anyhow::anyhow!("Open a photograph first"))?;
                let description = text
                    .replace("\r\n", "\n")
                    .lines()
                    .map(str::trim_end)
                    .collect::<Vec<_>>()
                    .join("\n")
                    .trim()
                    .to_owned();
                strehl_edit::ExportMetadata {
                    description: description.clone(),
                    ..Default::default()
                }
                .validate()?;
                let previous = if description.is_empty() {
                    self.catalog.photo_descriptions.remove(&path)
                } else {
                    self.catalog
                        .photo_descriptions
                        .insert(path.clone(), description)
                };
                if let Err(error) = self.catalog.save() {
                    match previous {
                        Some(previous) => {
                            self.catalog.photo_descriptions.insert(path, previous);
                        }
                        None => {
                            self.catalog.photo_descriptions.remove(&path);
                        }
                    }
                    return Err(error.context("The description was not saved"));
                }
            }
        }
        Ok(())
    }

    /// X1: the checks kept with the render the open photograph came from,
    /// named as the subject page names it; asked for when not yet kept.
    fn export_checks(&mut self) -> Option<(String, crate::run_record::RunRecord)> {
        let path = self.editor.path.clone()?;
        let run = self
            .catalog
            .runs
            .iter()
            .find(|run| run.owns_output(&path))?;
        let directory = run.directory.clone();
        let label = self
            .catalog
            .nodes
            .iter()
            .find_map(|node| {
                node.revisions
                    .iter()
                    .position(|d| *d == directory)
                    .map(|i| format!("Render {} of {}", i + 1, node.name))
            })
            .unwrap_or_else(|| run.label.clone());
        match self.run_record(&directory) {
            Some(record) => Some((label, record.clone())),
            None => {
                self.want_run_record(&directory);
                None
            }
        }
    }

    /// Build the Export view for this frame and run `show` with it.
    fn with_export_view<R>(
        &mut self,
        show: impl FnOnce(&ExportView<'_>, &mut ExportPanel) -> R,
    ) -> Option<R> {
        let library = self.export_pane.station.library.clone()?;
        // X1: the render's kept checks (may ask for its record).
        let checks = self.export_checks();
        let loaded = self.editor.loaded.as_ref()?;
        let palette = self.edit_pane.develop.palette;
        let (subject_key, subject_name, um_per_px) = self.develop_subject();
        let size = self
            .editor
            .recipe
            .frame_size(loaded.image.width, loaded.image.height);
        let view_name = self
            .editor
            .path
            .as_ref()
            .and_then(|p| p.file_stem())
            .map_or_else(|| "photograph".into(), |s| s.to_string_lossy().into_owned());
        let date = date_text();
        let photo_key = self
            .editor
            .path
            .as_ref()
            .map(|p| p.to_string_lossy().into_owned())
            .unwrap_or_default();
        let name = library.name_for(&photo_key).to_owned();
        let history = self.export_history_rows();
        let destination = library.destination(&subject_key).map(Path::to_path_buf);
        let note = self.repair_export_note();
        let blocker = self.develop_export_blocker();
        // Owned here: the panel is lent mutably beside the view.
        let (error, done) = (
            self.export_pane.station.error.clone(),
            self.export_pane.station.done.clone(),
        );
        let feedback = match (&error, &done) {
            (Some(error), _) => Some(exporting::Feedback {
                ok: false,
                text: error.as_str(),
                folder: false,
            }),
            (None, Some((text, folder))) => Some(exporting::Feedback {
                ok: true,
                text: text.as_str(),
                folder: *folder,
            }),
            (None, None) => None,
        };
        let (artist, copyright) = (
            self.shell.prefs.artist.clone(),
            self.shell.prefs.copyright.clone(),
        );
        let description = self.photo_description();
        let view = ExportView {
            palette: &palette,
            library: &library,
            name: &name,
            fields: NameFields {
                subject: &subject_name,
                view: &view_name,
                preset: "",
                date: &date,
            },
            destination: destination.as_deref(),
            size,
            has_scale_bar: self.editor.recipe.scale_bar.is_some_and(|b| b.enabled),
            calibrated: um_per_px.is_some(),
            hdr_photo: loaded.image.origin == strehl_edit::ImageOrigin::SceneLinear,
            one_file: if !crate::gain_map_marks::offered() {
                exporting::OneFile::Hidden
            } else if self.export_pane.station.marks.unreadable()
                || self.catalog.gain_map_marks_unreadable()
            {
                exporting::OneFile::Unreadable
            } else {
                exporting::OneFile::Offered
            },
            history: &history,
            batch: self
                .export_pane
                .station
                .batch
                .as_ref()
                .map(|b| b.progress.snapshot()),
            blocker,
            feedback,
            note,
            view_bundle: self
                .view_bundle_source()
                .map(|_| self.view_bundle_export.is_some()),
            words: exporting::Words {
                artist: &artist,
                copyright: &copyright,
                description: &description,
            },
            checks: checks
                .as_ref()
                .map(|(render, record)| (render.as_str(), record)),
        };
        let panel = &mut self.export_pane.station.panel;
        Some(show(&view, panel))
    }

    pub(super) fn show_export_inspector(&mut self, ui: &mut egui::Ui) {
        self.edit_pane.develop.palette = StudioPalette::of(ui.ctx());
        let intents = self
            .with_export_view(|view, panel| exporting::inspector_body(ui, panel, view))
            .unwrap_or_default();
        self.handle_export_intents(ui.ctx(), intents);
    }

    pub(super) fn show_export_footer(&mut self, ui: &mut egui::Ui) {
        let intents = self
            .with_export_view(|view, _| exporting::inspector_footer(ui, view))
            .unwrap_or_default();
        self.handle_export_intents(ui.ctx(), intents);
    }

    /// The selected preset, for the canvas preview: its settings, if an image.
    pub(super) fn export_preview_settings(&self) -> Option<strehl_edit::ExportSettings> {
        let station = &self.export_pane.station;
        let library = station.library.as_ref()?;
        let preset = station
            .panel
            .selected
            .as_ref()
            .and_then(|id| library.presets.iter().find(|p| &p.id == id))
            .or_else(|| library.ticked().next())?;
        match &preset.output {
            presets::PresetOutput::Image(image) => Some(image.settings.clone()),
            presets::PresetOutput::Archive => None,
        }
    }

    pub(super) fn show_export_strip(&mut self, ui: &mut egui::Ui) {
        let intents = self
            .with_export_view(|view, panel| exporting::control_strip(ui, panel, view))
            .unwrap_or_default();
        self.handle_export_intents(ui.ctx(), intents);
    }

    pub(super) fn show_export_history(&mut self, ui: &mut egui::Ui) {
        let intents = self
            .with_export_view(|view, _| exporting::history_table(ui, view))
            .unwrap_or_default();
        self.handle_export_intents(ui.ctx(), intents);
    }

    pub(super) fn export_history_rows(&self) -> Vec<HistoryRow> {
        let Some(path) = &self.editor.path else {
            return Vec::new();
        };
        let versions: HashMap<&str, &crate::workspace_history::PhotoVersion> = self
            .catalog
            .photo_versions
            .iter()
            .filter(|v| &v.owner.output == path)
            .map(|v| (v.id.as_str(), v))
            .collect();
        let station = &self.export_pane.station;
        self.catalog
            .photo_exports
            .iter()
            .rev()
            .filter(|e| versions.contains_key(e.version.as_str()))
            .take(64)
            .map(|e| {
                let version = versions[e.version.as_str()];
                let mut status = station
                    .checked
                    .get(&e.id)
                    .copied()
                    .unwrap_or(HistoryStatus::Checking);
                if status == HistoryStatus::Unchanged
                    && station
                        .version_recipes
                        .get(&e.version)
                        .is_some_and(|recipe| recipe != &self.editor.recipe)
                {
                    status = HistoryStatus::Older;
                }
                let one_file = crate::gain_map_marks::offered()
                    && (e.settings.gain_map || station.one_file_files.contains(&e.id));
                let one_file_off = station.one_file_off_ids.contains(&e.id);
                HistoryRow {
                    id: e.id.clone(),
                    path: e.path.clone(),
                    // The history's column is narrow: the colour space gives
                    // way to the words a one-file export needs.
                    preset: if one_file {
                        "AVIF · both in one file".to_owned()
                    } else if one_file_off {
                        crate::gain_map_marks::OFF_ROW.to_owned()
                    } else {
                        format!(
                            "{} {}",
                            match e.settings.format {
                                strehl_edit::ExportFormat::Avif => "AVIF",
                                strehl_edit::ExportFormat::Tiff => "TIFF",
                                strehl_edit::ExportFormat::Png => "PNG",
                                strehl_edit::ExportFormat::Jpeg => "JPEG",
                            },
                            e.settings.color_space.label(),
                        )
                    },
                    size: exporting::human_bytes(e.bytes),
                    version: version.name.clone(),
                    when: when_text(e.created),
                    status,
                }
            })
            .collect()
    }

    fn poll_export_station(&mut self, ctx: &egui::Context) {
        let station = &mut self.export_pane.station;
        // The library is read and written on workers only.
        if station.library.is_none()
            && station.loading.is_none()
            && let Some(path) = self.catalog.path.as_deref().map(presets::library_path)
        {
            station.loading = Some(jobs::spawn_task("strehl-export-presets-load", move |_| {
                let loaded = presets::load(&path)?;
                Ok((loaded, crate::gain_map_marks::read(&path)))
            }));
        }
        if let Some(result) = station
            .loading
            .as_ref()
            .and_then(|t| t.receiver.try_recv().ok())
        {
            station.loading = None;
            match result {
                Ok((loaded, marks)) => {
                    let mut library = loaded.library;
                    if crate::gain_map_marks::offered() {
                        crate::gain_map_marks::apply_to_presets(&mut library, &marks);
                    }
                    station.library = Some(library);
                    station.library_bytes = loaded.bytes;
                    station.marks = marks;
                }
                Err(error) => station.fail(error),
            }
        }
        if let Some(result) = station
            .saving
            .as_ref()
            .and_then(|t| t.receiver.try_recv().ok())
        {
            station.saving = None;
            match result {
                Ok((bytes, marks, mine)) => {
                    station.library_bytes = Some(bytes);
                    if let Some(marks) = marks {
                        // Another window's marks merged in: show them, keeping
                        // what this window changed since the save began.
                        if let Some(library) = station.library.as_mut() {
                            let now = crate::gain_map_marks::preset_ids(library);
                            let mut view: std::collections::BTreeSet<String> = marks
                                .ids()
                                .into_iter()
                                .filter(|id| !(mine.contains(id) && !now.contains(id)))
                                .collect();
                            view.extend(now.difference(&mine).cloned());
                            crate::gain_map_marks::apply_to_presets(
                                library,
                                &crate::gain_map_marks::Marks::of(view),
                            );
                        }
                        station.marks = marks;
                    }
                }
                Err(error) => station.fail(error),
            }
        }
        let mut failed = None;
        station
            .reveals
            .retain(|task| match task.receiver.try_recv() {
                Ok(Err(error)) => {
                    failed = Some(error);
                    false
                }
                Ok(Ok(())) | Err(std::sync::mpsc::TryRecvError::Disconnected) => false,
                Err(std::sync::mpsc::TryRecvError::Empty) => true,
            });
        if let Some(error) = failed {
            station.fail(format!("Could not show the file: {error}"));
        }
        if station.save_again && station.saving.is_none() {
            station.save_again = false;
            self.save_export_library();
        }
        let station = &mut self.export_pane.station;
        if let Some(result) = station
            .folder
            .as_ref()
            .and_then(|t| t.receiver.try_recv().ok())
        {
            station.folder = None;
            if let Err(error) = &result {
                station.fail(format!("The folder dialog failed: {error}"));
            }
            if let Ok(Some(folder)) = result {
                let (key, _, _) = self.develop_subject();
                if let Some(library) = self.export_pane.station.library.as_mut() {
                    match library.remember_destination(&key, &folder) {
                        Ok(()) => {
                            self.save_export_library();
                            self.export_pane.station.succeed(
                                format!(
                                    "Files for this subject go to {}",
                                    crate::display_path::display_path(&folder)
                                ),
                                true,
                            );
                        }
                        Err(error) => self.export_pane.station.fail(error.to_string()),
                    }
                }
            }
        }
        self.poll_export_batch(ctx);
        self.poll_history_checks();
    }

    pub(super) fn save_export_library(&mut self) {
        let station = &mut self.export_pane.station;
        if station.saving.is_some() {
            station.save_again = true;
            return;
        }
        let (Some(library), Some(path)) = (
            station.library.clone(),
            self.catalog.path.as_deref().map(presets::library_path),
        ) else {
            return;
        };
        let expected = station.library_bytes.clone();
        let mine = crate::gain_map_marks::preset_ids(&library);
        // The marks go with the presets, under their lock (rule 56); with the
        // switch off the marks file is not touched.
        let change = crate::gain_map_marks::offered().then(|| presets::MarksChange {
            base: station.marks.ids(),
            mine: mine.clone(),
        });
        station.saving = Some(jobs::spawn_task("strehl-export-presets-save", move |_| {
            let (bytes, marks) =
                presets::save_with_marks(&path, &library, expected.as_deref(), change)?;
            Ok((bytes, marks, mine))
        }));
    }

    fn poll_history_checks(&mut self) {
        let rows: Vec<crate::workspace_history::PhotoExport> = {
            let Some(path) = &self.editor.path else {
                return;
            };
            let versions: Vec<&str> = self
                .catalog
                .photo_versions
                .iter()
                .filter(|v| &v.owner.output == path)
                .map(|v| v.id.as_str())
                .collect();
            self.catalog
                .photo_exports
                .iter()
                .filter(|e| versions.contains(&e.version.as_str()))
                .cloned()
                .collect()
        };
        let station = &mut self.export_pane.station;
        if let Some(result) = station
            .checking
            .as_ref()
            .and_then(|t| t.receiver.try_recv().ok())
        {
            station.checking = None;
            if let Ok(checked) = result {
                for (id, status, recipe, one_file) in checked {
                    if one_file {
                        station.one_file_files.insert(id.clone());
                    }
                    station.checked.insert(id, status);
                    if let Some((version, recipe)) = recipe {
                        station.version_recipes.insert(version, recipe);
                    }
                }
            }
        }
        let unchecked: Vec<_> = rows
            .into_iter()
            .filter(|e| !station.checked.contains_key(&e.id))
            .collect();
        if unchecked.is_empty() || station.checking.is_some() {
            return;
        }
        let root = self.catalog.history_root();
        let versions: Vec<crate::workspace_history::PhotoVersion> = self
            .catalog
            .photo_versions
            .iter()
            .filter(|v| unchecked.iter().any(|e| e.version == v.id))
            .cloned()
            .collect();
        let station = &mut self.export_pane.station;
        station.checking = Some(jobs::spawn_task(
            "strehl-export-history-check",
            move |cancelled| {
                Ok(unchecked
                    .into_iter()
                    .map(|record| {
                        let status = if !record.path.exists() {
                            HistoryStatus::Missing
                        } else if crate::workspace_history::photographs::verify_export(
                            &record, &cancelled,
                        )
                        .is_ok()
                        {
                            HistoryStatus::Unchanged
                        } else {
                            HistoryStatus::Changed
                        };
                        let recipe = root.as_ref().and_then(|root| {
                            let version = versions.iter().find(|v| v.id == record.version)?;
                            crate::workspace_history::photographs::read_preview_recipe(
                                root, version,
                            )
                            .ok()
                            .map(|r| (version.id.clone(), r))
                        });
                        let one_file = crate::gain_map_marks::offered()
                            && crate::gain_map_marks::is_gain_map_file(&record.path);
                        (record.id, status, recipe, one_file)
                    })
                    .collect())
            },
        ));
    }

    pub(super) fn handle_export_intents(
        &mut self,
        ctx: &egui::Context,
        intents: Vec<ExportIntent>,
    ) {
        for intent in intents {
            if let Err(error) = self.handle_export_intent(ctx, intent) {
                self.export_pane.station.fail(error.to_string());
            }
        }
    }

    fn handle_export_intent(
        &mut self,
        ctx: &egui::Context,
        intent: ExportIntent,
    ) -> anyhow::Result<()> {
        let mut changed = false;
        {
            let library = self
                .export_pane
                .station
                .library
                .as_mut()
                .ok_or_else(|| anyhow::anyhow!("The export presets are still loading"))?;
            match &intent {
                ExportIntent::Tick(id, on) => {
                    library.set_enabled(id, *on)?;
                    changed = true;
                }
                ExportIntent::Edit(id, output) => {
                    library.update(id, output.clone())?;
                    changed = true;
                }
                ExportIntent::NewPreset => {
                    let mut n = library.presets.len() + 1;
                    let name = loop {
                        let name = format!("Preset {n}");
                        if !library
                            .presets
                            .iter()
                            .any(|p| p.name.eq_ignore_ascii_case(&name))
                        {
                            break name;
                        }
                        n += 1;
                    };
                    let id = library.add(&name, presets::default_presets()[0].output.clone())?;
                    self.export_pane.station.panel.selected = Some(id);
                    changed = true;
                }
                ExportIntent::SetTemplate(template) => {
                    library.set_template(template)?;
                    changed = true;
                }
                ExportIntent::SetName(name) => {
                    let photo = self
                        .editor
                        .path
                        .as_ref()
                        .map(|p| p.to_string_lossy().into_owned())
                        .unwrap_or_default();
                    library.set_name(&photo, name.as_deref())?;
                    changed = true;
                }
                _ => {}
            }
        }
        if changed {
            self.save_export_library();
            return Ok(());
        }
        match intent {
            ExportIntent::ChangeDestination => {
                anyhow::ensure!(
                    self.export_pane.station.folder.is_none(),
                    "A folder dialog is already open"
                );
                self.export_pane.station.folder =
                    Some(jobs::spawn_task("strehl-export-folder", |_| {
                        Ok(rfd::FileDialog::new()
                            .set_title("Export folder for this subject")
                            .pick_folder())
                    }));
            }
            ExportIntent::OpenFolder => {
                let (key, _, _) = self.develop_subject();
                let folder = self
                    .export_pane
                    .station
                    .library
                    .as_ref()
                    .and_then(|l| l.destination(&key))
                    .map(Path::to_path_buf)
                    .ok_or_else(|| anyhow::anyhow!("No folder is chosen for this subject yet"))?;
                let task = jobs::spawn_task("strehl-open-export-folder", move |_| {
                    crate::reveal_path::reveal(&folder)?;
                    Ok(())
                });
                self.export_pane.station.reveals.push(task);
            }
            ExportIntent::Reveal(path) => {
                let task = jobs::spawn_task("strehl-reveal-export", move |_| {
                    crate::reveal_path::reveal(&path)?;
                    Ok(())
                });
                self.export_pane.station.reveals.push(task);
            }
            ExportIntent::CopyPath(path) => {
                let text = crate::display_path::display_path(&path);
                ctx.copy_text(text.clone());
                self.export_pane
                    .station
                    .succeed(format!("Copied {text}"), false);
            }
            ExportIntent::DismissFeedback => self.export_pane.station.dismiss(),
            ExportIntent::ShowChecks => self.go_station(super::studio_route::Station::Stack),
            ExportIntent::SetWords(field, text) => self.set_export_words(field, &text)?,
            ExportIntent::ExportTicked => self.start_export_batch(None)?,
            ExportIntent::ExportAgain(id) => self.start_export_batch(Some(id))?,
            ExportIntent::ExportViewBundle => {
                anyhow::ensure!(
                    self.view_bundle_export.is_none(),
                    "A view bundle is already being written"
                );
                anyhow::ensure!(!self.picker_active(), "A file dialog is already open");
                self.pick(Dialog::ViewBundleExport);
            }
            ExportIntent::CancelViewBundle => {
                if let Some(task) = &self.view_bundle_export {
                    task.cancel();
                }
            }
            ExportIntent::CancelBatch => {
                if let Some(batch) = &self.export_pane.station.batch {
                    batch
                        .progress
                        .cancelled
                        .store(true, std::sync::atomic::Ordering::Relaxed);
                }
            }
            _ => {}
        }
        Ok(())
    }

    /// Start the ticked presets (or one recorded export again) as one job.
    /// The Export station's state for the control interface's snapshot.
    pub(super) fn export_station_snapshot(&self) -> serde_json::Value {
        let station = &self.export_pane.station;
        serde_json::json!({
            "loaded": station.library.is_some(),
            "ticked": station.library.as_ref().map(|library| library
                .ticked()
                .map(|p| serde_json::json!({"id": p.id, "name": p.name,
                    "summary": exporting::preset_summary(&p.output)}))
                .collect::<Vec<_>>()),
            "running": station.batch.is_some(),
            "result": station.done.as_ref().map(|(text, _)| text),
            "error": station.error,
            "one_file": if !crate::gain_map_marks::offered() {
                "hidden"
            } else if station.marks.unreadable() || self.catalog.gain_map_marks_unreadable() {
                "unreadable"
            } else {
                "offered"
            },
        })
    }

    pub(super) fn start_export_batch(&mut self, again: Option<String>) -> anyhow::Result<()> {
        anyhow::ensure!(
            self.export_pane.station.batch.is_none(),
            "An export batch is already running"
        );
        self.editor.refuse_unread_settings("not exported")?;
        self.editor.refuse_without_marks()?;
        if let Some(blocker) = self.develop_export_blocker() {
            anyhow::bail!(blocker);
        }
        let library = self
            .export_pane
            .station
            .library
            .clone()
            .ok_or_else(|| anyhow::anyhow!("The export presets are still loading"))?;
        let (key, subject, um_per_px) = self.develop_subject();
        let folder = library
            .destination(&key)
            .map(Path::to_path_buf)
            .ok_or_else(|| anyhow::anyhow!("Choose where this subject's files go"))?;
        jobs::validate_export_destination(
            self.stack.as_ref().map(|s| s.directory.as_path()),
            &folder,
        )?;
        // A preset that asks for one file while the switch is off writes its
        // HDR file; the result says so.
        let one_file_off: Vec<String> = if again.is_none() && !crate::gain_map_marks::offered() {
            library
                .ticked()
                .filter(|p| {
                    self.export_pane.station.marks.contains(&p.id)
                        && matches!(&p.output, presets::PresetOutput::Image(i)
                            if i.settings.format == strehl_edit::ExportFormat::Avif && i.settings.hdr)
                })
                .map(|p| p.name.clone())
                .collect()
        } else {
            Vec::new()
        };
        let library = match &again {
            None => library,
            Some(id) => {
                let record = self
                    .catalog
                    .photo_exports
                    .iter()
                    .find(|e| &e.id == id)
                    .cloned()
                    .ok_or_else(|| anyhow::anyhow!("This export is no longer listed"))?;
                let mut settings = record.settings.clone();
                // A one-file export whose mark an older build lost is known by
                // its file; with the switch off it is written as HDR.
                settings.gain_map = crate::gain_map_marks::offered()
                    && settings.format == strehl_edit::ExportFormat::Avif
                    && settings.hdr
                    && (settings.gain_map || crate::gain_map_marks::is_gain_map_file(&record.path));
                // Again with the switches the file was written with; the
                // text is today's (a preset never carries it).
                let written = std::mem::take(&mut settings.metadata);
                let (copyright, description) = (
                    !(written.artist.is_empty() && written.copyright.is_empty()),
                    !written.description.is_empty(),
                );
                let mut one = library.clone();
                one.presets.clear();
                let stem = record
                    .path
                    .file_stem()
                    .unwrap_or_default()
                    .to_string_lossy()
                    .into_owned();
                one.template = "{preset}".into();
                one.add(
                    &presets::sanitize_stem(&stem),
                    presets::PresetOutput::Image(presets::ImagePreset {
                        settings,
                        copyright,
                        description,
                    }),
                )?;
                one
            }
        };
        self.editor.commit_edit();
        let job = self
            .editor
            .freeze_export_job()
            .ok_or_else(|| anyhow::anyhow!("Open a completed photograph first"))?;
        let guard_path = self
            .editor
            .path
            .clone()
            .ok_or_else(|| anyhow::anyhow!("Open a photograph first"))?;
        let loaded = self
            .editor
            .loaded
            .as_ref()
            .ok_or_else(|| anyhow::anyhow!("Open a photograph first"))?;
        let image = loaded.image.clone();
        let source = loaded.source.clone();
        let recipe = job.recipe().clone();
        let recipe_json = serde_json::to_vec_pretty(&recipe)?;
        let ground_spots = recipe.ground_spots.clone();
        let relief = strehl_edit::ReliefFile::of(&recipe);
        let plate = recipe.plate;
        let key_areas = strehl_edit::KeyAreasFile::of(&recipe);
        let root = self.catalog.history_root();
        let owner = self.catalog.photo_owner(&guard_path);
        let view = guard_path
            .file_stem()
            .map_or_else(|| "photograph".into(), |s| s.to_string_lossy().into_owned());
        let date = date_text();
        let text = self.export_batch_text();
        // "Export again" names by its own one-preset template; a batch by
        // the photograph's own name, else the template.
        let name = if again.is_some() {
            library.template.clone()
        } else {
            library.name_for(&guard_path.to_string_lossy()).to_owned()
        };
        let planned = exporting::plan_batch(
            &library,
            &name,
            &NameFields {
                subject: &subject,
                view: &view,
                preset: "",
                date: &date,
            },
            &folder,
            &source,
            &text,
            |p| p.exists(),
        )?;
        let progress = BatchProgress::new(&planned);
        let worker_progress = progress.clone();
        let now = {
            let seconds = std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .map_or(0, |d| d.as_secs() as i64);
            let offset = chrono::Local::now().offset().local_minus_utc() / 60;
            strehl_edit::ExportDateTime::from_unix_seconds(seconds, offset as i16)
        };
        let task = jobs::spawn_task("strehl-export-batch", move |cancelled| {
            let version = match root {
                Some(root) => Some(crate::workspace_history::photographs::save_version(
                    &root,
                    owner,
                    "Export batch",
                    recipe,
                    &image,
                    &source,
                    &cancelled,
                )?),
                None => None,
            };
            let context = BatchContext {
                job,
                recipe_json,
                ground_spots,
                relief,
                plate,
                key_areas,
                um_per_px,
                date: Some(now),
                version: version.clone(),
            };
            Ok((
                version,
                exporting::run_batch(planned, &context, &worker_progress),
            ))
        });
        self.export_pane.station.batch = Some(RunningBatch {
            progress,
            task,
            folder: folder.clone(),
        });
        self.export_pane.station.one_file_off = one_file_off;
        self.export_pane.station.dismiss();
        Ok(())
    }

    fn poll_export_batch(&mut self, ctx: &egui::Context) {
        let Some(batch) = &self.export_pane.station.batch else {
            return;
        };
        ctx.request_repaint_after(Duration::from_millis(100));
        let result = match batch.task.receiver.try_recv() {
            Ok(result) => result,
            Err(std::sync::mpsc::TryRecvError::Empty) => return,
            Err(std::sync::mpsc::TryRecvError::Disconnected) => {
                Err("The export worker ended without a result; try again".into())
            }
        };
        let folder = batch.folder.clone();
        self.export_pane.station.batch = None;
        let off_names = std::mem::take(&mut self.export_pane.station.one_file_off);
        let off_note = crate::gain_map_marks::off_note(&off_names);
        match result {
            Ok((version, done)) => {
                let result = (|| -> anyhow::Result<()> {
                    if let Some(version) = version {
                        self.catalog.add_photo_version(version)?;
                    }
                    for (file, record) in &done.written {
                        if let Some(record) = record {
                            self.catalog.add_photo_export(record.clone())?;
                            if off_names.contains(&file.preset) {
                                self.export_pane
                                    .station
                                    .one_file_off_ids
                                    .insert(record.id.clone());
                            }
                        }
                    }
                    self.catalog.save()
                })();
                let written = done.written.len();
                let files = |n: usize| {
                    if n == 1 {
                        "1 file".into()
                    } else {
                        format!("{n} files")
                    }
                };
                let station = &mut self.export_pane.station;
                match (result, done.failed.first()) {
                    (Err(error), _) => station.fail(format!("Recording the exports: {error}")),
                    (Ok(()), Some((path, error))) => station.fail(format!(
                        "{} failed: {error}{}",
                        crate::display_path::display_path(path),
                        if written > 0 {
                            format!(" ({} written)", files(written))
                        } else {
                            String::new()
                        }
                    )),
                    (Ok(()), None) if done.cancelled => station.succeed(
                        format!("Cancelled after {}{off_note}", files(written)),
                        written > 0,
                    ),
                    (Ok(()), None) => {
                        let text = match done.written.as_slice() {
                            [(file, _)] => {
                                format!("Wrote {}", crate::display_path::display_path(&file.path))
                            }
                            _ => format!(
                                "Wrote {} to {}",
                                files(written),
                                crate::display_path::display_path(&folder)
                            ),
                        } + &off_note
                            + &done.left_out.map_or_else(String::new, |w| format!(". {w}"));
                        self.shell.notices.push(
                            crate::notices::Severity::Done,
                            crate::notices::Source::Export,
                            text.clone(),
                            None,
                        );
                        self.export_pane.station.succeed(text, true);
                    }
                }
            }
            Err(error) => self.export_pane.station.fail(error),
        }
    }
}

#[cfg(test)]
#[path = "app-develop-tests.rs"]
mod tests;

/// The capture's subject outline as one polygon (plan S4): its largest
/// ring, which is the outer outline (holes and small parts are left to the
/// owner's brush). None for an outline drawn for another framing (fix round
/// 2 of 2026-12-09: M1 and E1 carried the butterfly's).
pub(super) fn subject_polygon(capture: &Path) -> Option<strehl_edit::RegionShape> {
    let bytes = std::fs::read(capture.join("manifest.json")).ok()?;
    let manifest: serde_json::Value = serde_json::from_slice(&bytes).ok()?;
    let subject = strehl_capture::model::manifest_subject(&manifest).ok()??;
    let area = |r: &Vec<[f32; 2]>| {
        let n = r.len();
        (0..n)
            .map(|i| r[i][0] * r[(i + 1) % n][1] - r[(i + 1) % n][0] * r[i][1])
            .sum::<f32>()
            .abs()
    };
    let ring = subject
        .rings
        .iter()
        .filter(|r| r.len() >= 3)
        .max_by(|a, b| area(a).total_cmp(&area(b)))?;
    let shape = strehl_edit::RegionShape::Polygon {
        points: ring.clone(),
    };
    shape.validate().ok().map(|()| shape)
}
