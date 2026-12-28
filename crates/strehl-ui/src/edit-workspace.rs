//! Nondestructive photo edits. Decoding, development and export never run in a UI frame.
use crate::development_job::{DevelopmentJob, DevelopmentToken};
use crate::jobs::{Task, spawn_task};
use eframe::egui::{self, TextureHandle};
use std::{
    collections::{BTreeMap, BTreeSet},
    path::{Path, PathBuf},
    sync::Arc,
    time::{Duration, Instant},
};
use strehl_edit::{Adjustments, DevelopmentRecipe, LinearImage, RegionAdjustment, RegionShape};

#[path = "edit-history.rs"]
pub(crate) mod history;
#[path = "edit-key-areas.rs"]
pub(crate) mod key_areas;
#[path = "edit-magic.rs"]
mod magic;
#[path = "edit-plate.rs"]
pub(crate) mod plate;
#[path = "edit-recovery.rs"]
mod recovery;
#[path = "edit-regions.rs"]
mod regions;
#[path = "edit-unread-settings.rs"]
pub(crate) mod unread;

pub(crate) struct LoadedPhoto {
    pub coverage: Option<Arc<crate::photo_coverage::Coverage>>,
    pub image: Arc<LinearImage>,
    pub preview: Arc<LinearImage>,
    pub recipe: DevelopmentRecipe,
    pub source: PathBuf,
    pub warnings: Vec<String>,
    /// What the opening found of the dots file (lane spot-tool).
    pub spots: SpotsLoad,
    /// What the opening found of Relief's file (lane relief).
    pub relief: SpotsLoad,
    /// What the opening found of the plate's file (lane qf-plate).
    pub plate: SpotsLoad,
    /// What the opening found of the key areas' file (lane qf-keyarea).
    pub key_areas: SpotsLoad,
}

/// What this session knows of a photograph's settings file, or of its dots
/// file or another side file (lanes spot-tool and qf-settings-stop). A
/// save deletes or replaces the file only when it is the one this session
/// read or wrote.
#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub(crate) enum SpotsBasis {
    /// Nothing known: an existing file is kept unless it holds what is written.
    #[default]
    Unknown,
    /// There was no such file.
    Absent,
    /// The file's bytes, by SHA-256, when last read or written.
    Read(String),
    /// Kept as it is for this session: unreadable, or without its edits.
    Held,
}

/// The opening's finding: the basis, and while the file is held, the tool's
/// words for a click.
#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub(crate) struct SpotsLoad {
    pub basis: SpotsBasis,
    pub held: Option<String>,
    /// Held dots that can be moved aside (orphans, another size): how many.
    pub held_count: Option<usize>,
    /// Why the settings file these belong to could not be read; only the
    /// dots' finding carries it (lane qf-settings-stop).
    pub edits_unread: Option<String>,
    /// The basis of that settings file; carried the same way.
    pub edits_basis: SpotsBasis,
}

/// The basis of each settings file and of its side files, each under its own
/// path, shared with the save worker.
pub(crate) type SpotBases = Arc<std::sync::Mutex<BTreeMap<PathBuf, SpotsBasis>>>;

pub(crate) struct DevelopedPreview {
    pub snapshot: DevelopmentToken,
    pub revision: u64,
    pub before: bool,
    pub hdr: bool,
    pub prepared: crate::photo_viewport::PreparedPhoto,
    /// Luminance histogram of the same development, for the Develop inspector.
    pub histogram: Option<Arc<crate::develop_station::Histogram>>,
}

/// Clipping marks for the current development: pure black in information
/// blue, pure white in warning orange, and in green what a Keep area holds back
/// from the key's black, over the photograph.
pub(crate) struct ClipOverlay {
    pub image: Arc<LinearImage>,
    pub revision: u64,
    pub texture: TextureHandle,
}

/// The split view's "before": one overview per photograph and display
/// state, developed and uploaded on a worker, with its own detail tiles
/// (`EditorState::before_view`). It does not depend on edits, so it is
/// never redeveloped while a slider moves.
pub(crate) struct BeforeOverview {
    pub image: Arc<LinearImage>,
    pub texture: TextureHandle,
    pub uv: [[f32; 2]; 2],
    /// The default recipe on this photograph: one job, so its tiles stay
    /// valid across edits.
    job: DevelopmentJob,
    hdr: bool,
}

/// What the "before" worker returns; published on the UI thread.
pub(crate) struct BeforeDevelopment {
    image: Arc<LinearImage>,
    job: DevelopmentJob,
    hdr: bool,
    prepared: crate::photo_viewport::PreparedPhoto,
}

#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub(crate) enum DrawingTool {
    #[default]
    Navigate,
    Select,
    Ellipse,
    Rectangle,
    Polygon,
    Lasso,
    MagicLasso,
}

/// A capture's own subject outline, in the photograph's 0 to 1.
pub(crate) type CaptureOutline = Arc<Vec<[f32; 2]>>;

/// What an outline was read from: read again when any of it changes.
struct OutlineOf {
    image: std::sync::Weak<LinearImage>,
    backdrop: Option<strehl_edit::Backdrop>,
    capture: Option<CaptureOutline>,
}

#[derive(Default)]
pub(crate) struct EditorState {
    pub path: Option<PathBuf>,
    pub loaded: Option<LoadedPhoto>,
    pub recipe: DevelopmentRecipe,
    pub selected: Option<String>,
    pub tool: DrawingTool,
    pub before: bool,
    pub show_regions: bool,
    pub fit_view_requested: bool,
    pub drag: Option<egui::Pos2>,
    pub polygon: Vec<[f32; 2]>,
    region_interaction: regions::RegionInteraction,
    magic: magic::MagicState,
    pub texture: Option<TextureHandle>,
    pub loading: Option<Task<LoadedPhoto>>,
    pub developing: Option<Task<DevelopedPreview>>,
    development: Option<(u64, bool, DevelopmentJob)>,
    developing_snapshot: Option<DevelopmentToken>,
    painted_snapshot: Option<DevelopmentToken>,
    developing_revision: Option<u64>,
    developing_before: bool,
    developing_hdr: bool,
    painted_before: bool,
    painted_hdr: bool,
    pub(crate) viewport: crate::photo_viewport::ViewportRefinement,
    pub exporting: Option<Task<PathBuf>>,
    pub dialog: Option<Task<Option<PathBuf>>>,
    pub dialog_kind: Option<&'static str>,
    pub preset: Option<(u64, Task<strehl_edit::XmpImport>)>,
    pub last_export: Option<PathBuf>,
    pub warnings: Vec<String>,
    pub error: Option<String>,
    pub revision: u64,
    pub painted_revision: Option<u64>,
    painted_side: u32,
    pub changed: Option<Instant>,
    pub saved_revision: Option<u64>,
    pub saving: Option<Task<u64>>,
    save_failed: bool,
    pub pending_edit: Option<(DevelopmentRecipe, f64)>,
    undo: Vec<DevelopmentRecipe>,
    redo: Vec<DevelopmentRecipe>,
    history_revision: u64,
    history_commits: u64,
    // Keep only recipes, never pixels or textures from another photograph.
    recoveries: BTreeMap<PathBuf, DevelopmentRecipe>,
    recovery_files: BTreeMap<PathBuf, PathBuf>,
    recovered_from_disk: BTreeSet<PathBuf>,
    /// What to say when a record from disk is restored: choices left out.
    recovery_words: BTreeMap<PathBuf, Vec<String>>,
    pub(crate) recovery_root: Option<PathBuf>,
    /// Develop tools on the canvas; kept across photographs.
    pub(crate) develop: crate::develop_station::DevelopCanvas,
    /// Histogram of the painted development.
    pub(crate) histogram: Option<Arc<crate::develop_station::Histogram>>,
    pub(crate) before_overview: Option<BeforeOverview>,
    before_task: Option<Task<BeforeDevelopment>>,
    /// The split view's "before" detail: a second viewport, wanted only
    /// while Split is shown and only for the part left of the line.
    pub(crate) before_view: crate::photo_viewport::ViewportRefinement,
    pub(crate) clip_overlay: Option<ClipOverlay>,
    clip_task: Option<Task<ClipOverlay>>,
    /// The subject's scale calibration, set by the app for the overlay.
    pub(crate) um_per_px: Option<f64>,
    /// "Measure the ground": the photograph it runs for and its worker.
    ground: Option<(PathBuf, Task<strehl_edit::GroundKey>)>,
    /// The outline's worker, and what the outline shown was read from.
    outline_task: Option<Task<Option<strehl_edit::SubjectOutline>>>,
    outline_of: Option<OutlineOf>,
    /// The capture's own outline of its subject, photograph fractions; the
    /// app sets it for the open photograph.
    pub(crate) capture_outline: Option<CaptureOutline>,
    /// Why the last measurement found no ground key.
    ground_refused: Option<String>,
    /// What the last click of the ground-spot tool did (lane spot-tool).
    pub(crate) spot_status: Option<String>,
    /// The photograph's dots file is held (unreadable, or its edits file is
    /// missing): kept as it was, and the tool clears nothing; its words.
    pub(crate) spots_held: Option<String>,
    /// How many held dots can be moved aside (orphans, another size).
    held_count: Option<usize>,
    /// "Discard these dots" was pressed once and waits for its answer.
    pub(crate) discard_asking: bool,
    /// What is known of each settings file and side file, by path (kept across
    /// photographs, like recoveries).
    pub(crate) spot_bases: SpotBases,
    /// Relief's file is held (unreadable, or its edits file is missing):
    /// kept as it was, and Relief stays off here; its words (lane relief).
    pub(crate) relief_held: Option<String>,
    /// The plate's file is held, as Relief's is; the tool's words (lane
    /// qf-plate).
    pub(crate) plate_held: Option<String>,
    /// The key areas' file is held, the same way; the tool's words (lane
    /// qf-keyarea).
    pub(crate) key_areas_held: Option<String>,
    /// The photograph's settings file could not be read (lane
    /// qf-settings-stop), as `unread_files` has it.
    pub(crate) settings_unread: Option<unread::UnreadSettings>,
    unread_files: unread::UnreadFiles,
    /// Read again was asked for a file that changed: when the photograph
    /// arrives the file is shown, not the edits kept from the refused save.
    file_first: bool,
    /// The crop an older build left beside the plate, once a new frame took
    /// it: the tool says so until it is put away.
    dropped_crop: Option<strehl_edit::Crop>,
    /// The ground key's region rule is the first one (the largest region
    /// alone, not every pocket); the app sets it from the render settings'
    /// "Find the ground in every pocket" each frame.
    pub(crate) ground_largest_only: bool,
    /// The photograph's history on disk, with `STREHL_EDIT_HISTORY=on` only
    /// (build step P2, part b); without it `undo` and `redo` above are all.
    pub(crate) history: history::HistoryLink,
}

impl EditorState {
    /// Reuse one immutable job for every consumer of this image/recipe state.
    /// No pixel validation, hashing or asset work happens in this frame path
    /// (Relief's wish reads 64 samples of the photograph for its identity).
    /// Recipe mutations must use the existing changed/begin_edit/replace hooks;
    /// comparing all spatial coefficients here is more expensive than cloning.
    pub(crate) fn development_job(&mut self, before: bool) -> Option<DevelopmentJob> {
        let loaded = self.loaded.as_ref()?;
        if let Some((revision, previous_before, job)) = &self.development
            && *revision == self.revision
            && *previous_before == before
            && job.matches_source(&loaded.image)
        {
            return Some(job.clone());
        }
        let recipe = if before {
            DevelopmentRecipe::default()
        } else {
            self.recipe.clone()
        };
        if !before {
            // The Relief the editor wants now: a field build for another
            // strength stops once nothing waits for it (no pixel work here).
            strehl_edit::relief_want(&loaded.image, &recipe);
        }
        let job = DevelopmentJob::new(loaded.image.clone(), loaded.preview.clone(), recipe)
            .with_coverage(loaded.coverage.clone());
        self.development = Some((self.revision, before, job.clone()));
        Some(job)
    }

    /// Action boundary, outside frame reuse: also catch callers that changed the
    /// public recipe without advancing its revision before accepting an export.
    pub(crate) fn freeze_export_job(&mut self) -> Option<DevelopmentJob> {
        if self
            .development
            .as_ref()
            .is_some_and(|(_, _, job)| job.recipe() != &self.recipe)
        {
            self.development = None;
        }
        let recipe = self.export_recipe();
        if recipe != self.recipe {
            // A pending depth repair: export what the master holds.
            let loaded = self.loaded.as_ref()?;
            return Some(
                DevelopmentJob::new(loaded.image.clone(), loaded.preview.clone(), recipe)
                    .with_coverage(loaded.coverage.clone()),
            );
        }
        self.development_job(false)
    }
    pub fn display_stats(&self) -> serde_json::Value {
        self.viewport.stats()
    }
    pub fn photo_paint(&self) -> Option<crate::photo_viewport::PhotoPaint> {
        (self.painted_before == self.before)
            .then(|| self.viewport.paint())
            .flatten()
    }
    pub fn display_texture(&self) -> Option<&TextureHandle> {
        (self.painted_before == self.before)
            .then_some(self.texture.as_ref())
            .flatten()
    }
    pub fn request_view(
        &mut self,
        ctx: &egui::Context,
        mapping: (egui::Rect, egui::Rect),
        max_side: u32,
    ) {
        if let Some(loaded) = &self.loaded {
            let size = [loaded.image.width, loaded.image.height];
            // Crop and straighten, and Export with a plate, lay the
            // photograph out themselves: the detail they last painted.
            let laid_out = self.develop.plate.take_demand();
            self.viewport.demand(
                size,
                laid_out.unwrap_or(mapping),
                ctx.pixels_per_point(),
                max_side,
            );
            if laid_out.is_some() {
                self.before_view.demand(
                    size,
                    (egui::Rect::NOTHING, egui::Rect::NOTHING),
                    ctx.pixels_per_point(),
                    max_side,
                );
                return;
            }
            // Split: the "before" detail left of the line (none otherwise).
            let (full, clip) = mapping;
            let left = self
                .develop
                .split_x(full, clip)
                .map_or(egui::Rect::NOTHING, |x| {
                    let visible = full.intersect(clip);
                    egui::Rect::from_min_max(visible.min, egui::pos2(x, visible.bottom()))
                });
            self.before_view
                .demand(size, (full, left), ctx.pixels_per_point(), max_side);
        }
    }
    pub fn import_preset(&mut self, path: PathBuf) -> anyhow::Result<()> {
        anyhow::ensure!(
            self.loaded.is_some() && self.loading.is_none(),
            "Open a completed photograph first"
        );
        anyhow::ensure!(self.preset.is_none(), "A preset is already loading");
        self.history.work_begins("preset file");
        self.preset = Some((
            self.revision,
            spawn_task("strehl-preset-import", move |_| {
                let bytes = read_bounded(&path, 2 * 1024 * 1024)?;
                strehl_edit::import_xmp(std::str::from_utf8(&bytes)?)
            }),
        ));
        Ok(())
    }
    fn apply_preset(&mut self, import: strehl_edit::XmpImport) -> anyhow::Result<()> {
        let mut recipe = self.recipe.clone();
        let imported = import.recipe.global;
        self.warnings = import.warnings;
        for field in import.applied {
            match field.as_str() {
                "Exposure2012" => recipe.global.exposure = imported.exposure,
                "Contrast2012" => recipe.global.contrast = imported.contrast,
                "Highlights2012" => recipe.global.highlights = imported.highlights,
                "Shadows2012" => recipe.global.shadows = imported.shadows,
                "Whites2012" => recipe.global.whites = imported.whites,
                "Blacks2012" => recipe.global.blacks = imported.blacks,
                "Vibrance" => recipe.global.vibrance = imported.vibrance,
                "Saturation" => recipe.global.saturation = imported.saturation,
                _ => self.warnings.push(format!(
                    "{field}: the photograph's current HDR delivery settings were preserved."
                )),
            }
        }
        self.replace(recipe)
    }
    pub fn reset_document(&mut self) {
        let left = self.leave_history();
        let saved = if left {
            self.flush_recoveries()
        } else {
            self.flush_here()
        };
        let history = self.history.next();
        let error = saved
            .err()
            .map(|error| format!("Saving previous photo edits: {error:#}"));
        if error.is_some() {
            if !left {
                self.retain_current_recipe();
            }
            let _ = self.persist_recoveries();
        }
        let recoveries = std::mem::take(&mut self.recoveries);
        let recovery_files = std::mem::take(&mut self.recovery_files);
        let recovered_from_disk = std::mem::take(&mut self.recovered_from_disk);
        let recovery_words = std::mem::take(&mut self.recovery_words);
        let recovery_root = self.recovery_root.take();
        let exporting = self.exporting.take();
        let last_export = self.last_export.take();
        self.viewport.reset();
        let viewport = std::mem::take(&mut self.viewport);
        let mut develop = std::mem::take(&mut self.develop);
        develop.reset_document();
        let um_per_px = self.um_per_px;
        let ground_largest_only = self.ground_largest_only;
        let capture_outline = self.capture_outline.take();
        let spot_bases = Arc::clone(&self.spot_bases);
        let unread_files = Arc::clone(&self.unread_files);
        *self = Self {
            history,
            unread_files,
            capture_outline,
            ground_largest_only,
            spot_bases,
            show_regions: true,
            exporting,
            last_export,
            viewport,
            develop,
            um_per_px,
            error,
            recoveries,
            recovery_files,
            recovered_from_disk,
            recovery_words,
            recovery_root,
            ..Self::default()
        };
    }

    /// Save once at a document/exit boundary. Routine edits are saved by a
    /// worker; waiting here prevents an older write racing the final recipe.
    pub fn flush(&mut self) -> anyhow::Result<()> {
        self.finish_history();
        let here = self.flush_here();
        self.say_what_is_saved();
        self.wait_for_the_left()?;
        here
    }

    /// The same for the open photograph alone, where the program goes on: nobody
    /// waits for the history of another one.
    pub(super) fn flush_here(&mut self) -> anyhow::Result<()> {
        if let Some(task) = self.saving.take() {
            let result = task
                .receiver
                .recv()
                .map_err(|error| anyhow::anyhow!(error))?;
            if let Ok(revision) = result {
                self.saved_revision = Some(revision);
                if revision == self.revision
                    && let Some(path) = self.path.clone()
                {
                    self.forget_recovery(&path);
                }
            }
        }
        if self.loaded.is_some()
            && self.saved_revision != Some(self.revision)
            && let Some(path) = self.path.clone()
        {
            self.save_and_wait(&recipe_path(&path))?;
            self.saved_revision = Some(self.revision);
            self.forget_recovery(&path);
            self.clear_save_error();
        }
        self.flush_recoveries()
    }

    /// The person asks for another try. With a history its thread saves, and no
    /// frame waits for it.
    fn save_again(&mut self) -> anyhow::Result<()> {
        if !self.history.is_open() {
            return self.flush_here();
        }
        self.save_failed = false;
        self.history_rests();
        self.flush_recoveries()
    }

    /// Edits kept from saves that failed are tried again, but for a photograph
    /// that its own thread saves just now.
    fn flush_recoveries(&mut self) -> anyhow::Result<()> {
        let mut failed = None;
        let paths = self
            .recoveries
            .keys()
            .filter(|path| !self.recovered_from_disk.contains(*path))
            .filter(|path| !self.history.is_leaving(path))
            .cloned()
            .collect::<Vec<_>>();
        for path in paths {
            match save_recipe_for(
                &self.spot_bases,
                &self.unread_files,
                &recipe_path(&path),
                &self.recoveries[&path],
            ) {
                Ok(()) => {
                    self.forget_recovery(&path);
                    self.clear_save_error();
                }
                Err(error) => failed = Some(error),
            }
        }
        if let Some(error) = failed {
            return Err(error);
        }
        Ok(())
    }

    /// Edit recipes kept from an earlier session, or a photograph that
    /// failed to open and can be retried: `recovery_panel` has something.
    pub(crate) fn has_recovery(&self) -> bool {
        !self.recoveries.is_empty()
            || (self.loaded.is_none()
                && self.loading.is_none()
                && self.error.is_some()
                && self.path.is_some())
    }

    pub fn recovery_panel(&mut self, ui: &mut egui::Ui) {
        if self.loaded.is_none()
            && self.loading.is_none()
            && self.error.is_some()
            && self.path.is_some()
            && ui.button("Retry opening photograph").clicked()
        {
            let path = self.path.take().unwrap();
            self.open(path);
        }
        if self.recoveries.is_empty() {
            return;
        }
        ui.colored_label(
            crate::theme::AMBER,
            format!("{} retained edit recipe(s)", self.recoveries.len()),
        );
        ui.label("Retained recipes can be restored on their photograph. Recipes recovered from another session are never applied over newer edits automatically.");
        if let Some(path) = self.path.clone()
            && self.recovered_from_disk.contains(&path)
            && self.loaded.is_some()
            && !self.shown_without_settings()
            && ui
                .button("Restore retained edits for this photograph")
                .clicked()
            && let Some(recipe) = self.recoveries.get(&path).cloned()
        {
            self.recovered_from_disk.remove(&path);
            self.warnings
                .extend(self.recovery_words.remove(&path).unwrap_or_default());
            if let Err(error) = self.replace(recipe) {
                self.error = Some(error.to_string());
            }
        }
        ui.horizontal(|ui| {
            if ui.button("Retry saving").clicked() {
                match self.save_again() {
                    Ok(()) => self.error = None,
                    Err(error) => self.error = Some(format!("Saving retained edits: {error:#}")),
                }
                self.note_unread_settings();
            }
            if ui.button("Copy recipes").clicked() {
                let records = self
                    .recoveries
                    .iter()
                    .map(|(path, recipe)| serde_json::json!({"photograph":path, "recipe":recipe}))
                    .collect::<Vec<_>>();
                if let Ok(text) = serde_json::to_string_pretty(&records) {
                    ui.ctx().copy_text(text);
                }
            }
        });
        ui.separator();
    }

    pub fn open(&mut self, path: PathBuf) {
        if self.path.as_ref() == Some(&path) {
            return;
        }
        self.reset_document();
        self.path = Some(path.clone());
        let robust = !self.ground_largest_only;
        let found = self.history.expects();
        let before = self.history.before_opening(&path);
        let word = std::mem::take(&mut self.history.word);
        self.loading = Some(spawn_task("strehl-edit-load", move |cancelled| {
            before.wait(&cancelled)?;
            let master = path.parent().unwrap_or(Path::new(".")).join("master.tiff");
            let mut source = if master.is_file() {
                master
            } else {
                path.clone()
            };
            let mut warnings = Vec::new();
            let mut picture = history::Picture::default();
            if found.is_some() {
                picture = history::picture_of(&recipe_path(&path), word);
            }
            let earlier = picture.file.take().and_then(|file| {
                let size = |file: &Path| image::image_dimensions(file).ok();
                let fits = size(&file).is_some() && size(&file) == size(&path);
                if !fits {
                    warnings.push(format!(
                        "The master before the last merge, {}, has another size, so the picture stays that of the last",
                        file.file_name().unwrap_or_default().to_string_lossy()
                    ));
                }
                fits.then_some(file)
            });
            source = earlier.unwrap_or(source);
            let image = Arc::new(strehl_edit::load_tiff(&source)?);
            if source != path {
                let dimensions = image::ImageReader::open(&path)?
                    .with_guessed_format()?
                    .into_dimensions()?;
                anyhow::ensure!(
                    dimensions == (image.width, image.height),
                    "The scene-linear master dimensions do not match this photograph; its edits were not attached"
                );
            }
            let coverage =
                crate::photo_coverage::Coverage::load(&path, [image.width, image.height])?;
            let preview = Arc::new(image.preview(1600));
            let fallback = image.baked_recipe.clone().unwrap_or_default();
            let sidecar = recipe_path(&path);
            let mut edits_read = false;
            let mut edits_unread = None;
            let mut edits_basis = SpotsBasis::Unknown;
            // The ground's key was seeded by this opening, and is in no file.
            let mut seeded = false;
            let mut seed = |recipe: DevelopmentRecipe| {
                let had = recipe.ground_key_seeded;
                let recipe = seed_ground_key(&image, recipe, robust);
                seeded = recipe.ground_key_seeded && !had;
                recipe
            };
            let mut recipe = match unread::settings_beside(&path) {
                unread::SavedSettings::Read(recipe, _)
                    if found.is_none() && !recipe.layers.is_empty() =>
                {
                    edits_unread = Some(unread::LAYERS_WITHOUT_HISTORY.into());
                    fallback
                }
                unread::SavedSettings::Read(recipe, hash) => {
                    edits_read = true;
                    edits_basis = SpotsBasis::Read(hash);
                    seed(*recipe)
                }
                unread::SavedSettings::Absent => {
                    edits_basis = SpotsBasis::Absent;
                    seed(fallback)
                }
                unread::SavedSettings::Unread(why) => {
                    edits_unread = Some(why);
                    fallback
                }
            };
            // Its other files are held with it, and its own notice says so.
            let mut unsaid = Vec::new();
            let warnings_of_files = if edits_unread.is_some() {
                &mut unsaid
            } else {
                &mut warnings
            };
            let mut spots = open_ground_spots(
                &sidecar,
                edits_read,
                [image.width, image.height],
                &mut recipe,
                warnings_of_files,
            );
            spots.edits_unread = edits_unread;
            spots.edits_basis = edits_basis;
            let relief = open_relief(&sidecar, edits_read, &mut recipe, warnings_of_files);
            let plate = plate::open_plate(
                &sidecar,
                edits_read,
                Some([image.width, image.height]),
                &mut recipe,
                warnings_of_files,
            );
            let key_areas =
                key_areas::open_key_areas(&sidecar, edits_read, &mut recipe, warnings_of_files);
            // Where a history is, it reads them; where it cannot be used, this did.
            let layers = strehl_edit::history::history_files_path(&sidecar);
            recipe.read_layers(&layers, [image.width, image.height]);
            if let Some(found) = found {
                let held = [&spots, &relief, &plate, &key_areas]
                    .iter()
                    .any(|side| side.basis == SpotsBasis::Held);
                let _ = found.send(if held || spots.edits_unread.is_some() {
                    history::Opened::Without(history::UNREAD.into(), false)
                } else {
                    history::opening(&sidecar, edits_read, seeded, &mut recipe, picture)
                });
            }
            Ok(LoadedPhoto {
                coverage,
                image,
                preview,
                recipe,
                source,
                warnings,
                spots,
                relief,
                plate,
                key_areas,
            })
        }));
    }

    /// Held dots that "Discard these dots" can move aside: how many.
    pub(crate) fn held_spot_count(&self) -> Option<usize> {
        self.held_count
            .filter(|_| self.spots_held.is_some() && self.loaded.is_some())
            .filter(|_| !self.shown_without_settings())
    }

    /// Move the held dots' file aside under a dated name in its folder; it
    /// is never deleted. Clearing works again on this photograph.
    pub(crate) fn discard_held_spots(&mut self) -> anyhow::Result<PathBuf> {
        let (Some(count), Some(path)) = (self.held_spot_count(), self.path.clone()) else {
            anyhow::bail!("Only held dots that could be read can be moved aside");
        };
        let edits = recipe_path(&path);
        let file = strehl_edit::ground_spots_path(&edits);
        let stem = file
            .file_name()
            .map(|n| n.to_string_lossy().trim_end_matches(".json").to_owned())
            .unwrap_or_default();
        let stamp = chrono::Local::now().format("%Y-%m-%d-%H%M%S");
        let mut aside = file.with_file_name(format!("{stem}.discarded-{stamp}.json"));
        let mut n = 2;
        while aside.exists() {
            aside = file.with_file_name(format!("{stem}.discarded-{stamp}-{n}.json"));
            n += 1;
        }
        std::fs::rename(&file, &aside)?;
        self.spot_bases
            .lock()
            .unwrap_or_else(std::sync::PoisonError::into_inner)
            .insert(file, SpotsBasis::Absent);
        self.spots_held = None;
        self.held_count = None;
        self.discard_asking = false;
        self.warnings
            .retain(|w| w != ORPHAN_SPOTS_WARNING && w != SIZE_SPOTS_WARNING);
        self.spot_status = Some(format!(
            "{count} held dot{} moved aside as {}",
            if count == 1 { "" } else { "s" },
            aside.file_name().unwrap_or_default().to_string_lossy()
        ));
        Ok(aside)
    }

    /// A save succeeded: the line a refused or failed save left goes, and the
    /// line about another photograph's edits once none are left to save.
    fn clear_save_error(&mut self) {
        let left = self
            .recoveries
            .keys()
            .any(|path| !self.recovered_from_disk.contains(path));
        // Every beginning of a line about edits that are not saved.
        let owed = [
            "Saving previous photo edits",
            "Saving retained edits",
            "Edits could not be saved",
            recovery::RETAINED,
        ];
        if self.error.as_deref().is_some_and(|e| {
            e.starts_with("Saving edits") || (!left && owed.iter().any(|o| e.starts_with(o)))
        }) {
            self.error = None;
        }
        self.free_side_files();
    }

    /// Start measuring the ground key of the open photograph on a worker.
    fn measure_ground(&mut self) -> anyhow::Result<()> {
        let (Some(loaded), Some(path)) = (&self.loaded, &self.path) else {
            anyhow::bail!("Open a completed photograph first");
        };
        if self.ground.is_some() {
            return Ok(());
        }
        let image = Arc::clone(&loaded.image);
        let robust = !self.ground_largest_only;
        self.ground_refused = None;
        self.ground = Some((
            path.clone(),
            spawn_task("strehl-ground-key", move |_| {
                strehl_edit::measure_ground_key_with(&image, robust).map_err(anyhow::Error::msg)
            }),
        ));
        Ok(())
    }

    /// The measured key arrives: it becomes the backdrop, one undo step.
    fn poll_ground(&mut self) {
        let Some(result) = self
            .ground
            .as_ref()
            .and_then(|(_, task)| task.receiver.try_recv().ok())
        else {
            return;
        };
        let (path, _) = self.ground.take().unwrap();
        if self.path.as_ref() != Some(&path) || self.loaded.is_none() {
            return;
        }
        match result {
            Ok(key) => {
                let mut next = self.recipe.clone();
                next.backdrop = Some(key.backdrop);
                if let Err(error) = self.replace(next) {
                    self.error = Some(error.to_string());
                }
            }
            Err(why) => self.ground_refused = Some(why),
        }
    }

    /// Set the crop and straighten frame, one undo step. A frame a crop can
    /// express is kept as one; any other is a plate. Removing a plate brings
    /// back a crop an older build made beside it.
    pub(crate) fn set_frame(&mut self, frame: Option<strehl_edit::Plate>) -> anyhow::Result<()> {
        let Some(loaded) = &self.loaded else {
            anyhow::bail!("Open a completed photograph first");
        };
        let (width, height) = (loaded.image.width, loaded.image.height);
        if let Some(frame) = &frame {
            frame.check(width, height)?;
        }
        let mut next = self.recipe.clone();
        if frame.is_none() && next.plate.is_some() && next.crop.is_some() {
            next.plate = None;
        } else {
            next.set_frame(frame, width, height);
        }
        if next.plate.is_some()
            && let Some(held) = &self.plate_held
        {
            anyhow::bail!("{held}");
        }
        if next.crop == self.recipe.crop && next.plate == self.recipe.plate {
            return Ok(());
        }
        self.before = false;
        if self.develop.compare == crate::develop_station::Compare::Before {
            self.develop.compare = crate::develop_station::Compare::After;
        }
        let beside = self.recipe.plate.and(self.recipe.crop);
        self.replace(next)?;
        if beside.is_some() && self.recipe.crop != beside {
            self.dropped_crop = beside;
            // It says that Reset brings the crop back, which is over.
            self.warnings
                .retain(|w| w != plate::CROP_BESIDE_PLATE_WARNING);
        }
        Ok(())
    }

    /// The tool's words about a crop an older build left beside the plate and
    /// a new frame took: that it went, or, after an undo, that it is there.
    pub(crate) fn plate_note(&self) -> Option<&'static str> {
        let dropped = self.dropped_crop?;
        if self.recipe.crop != Some(dropped) {
            Some(crate::develop_station::plate::CROP_DROPPED)
        } else {
            self.recipe.plate.map(|_| plate::CROP_BESIDE_PLATE_WARNING)
        }
    }

    /// The outline is being read: a screenshot waits for it.
    pub(crate) fn outline_reading(&self) -> bool {
        self.outline_task.is_some() || self.develop.plate.launch.is_some()
    }

    /// Read the subject's outline on a worker while crop and straighten is
    /// out and suggestions are on: once for a photograph and its key.
    fn poll_outline(&mut self) {
        use crate::develop_station::{DevelopTool, plate::OutlineState};
        if let Some(result) = self
            .outline_task
            .as_ref()
            .and_then(|task| task.receiver.try_recv().ok())
        {
            self.outline_task = None;
            self.develop.plate.outline = match result {
                Ok(Some(outline)) => OutlineState::Ready(Arc::new(outline)),
                Ok(None) => OutlineState::Absent(
                    "Suggestions need the subject's outline: measure the ground first (the \
                     Backdrop tool). Everything else here works without it."
                        .into(),
                ),
                Err(why) => OutlineState::Absent(format!("No outline to suggest from: {why}")),
            };
        }
        let Some(loaded) = self.loaded.as_ref().filter(|_| {
            self.develop.tool == DevelopTool::Crop && self.develop.plate.settings.suggestions
        }) else {
            return;
        };
        let backdrop = self.recipe.backdrop.filter(|b| b.enabled);
        let current = self.outline_of.as_ref().is_some_and(|of| {
            of.image.as_ptr() == Arc::as_ptr(&loaded.image)
                && of.backdrop == backdrop
                && of.capture == self.capture_outline
        });
        if current {
            return;
        }
        if let Some(task) = self.outline_task.take() {
            task.cancel();
        }
        self.outline_of = Some(OutlineOf {
            image: Arc::downgrade(&loaded.image),
            backdrop,
            capture: self.capture_outline.clone(),
        });
        self.develop.plate.outline = OutlineState::Reading;
        let image = Arc::clone(&loaded.image);
        let capture = self.capture_outline.clone();
        let recipe = DevelopmentRecipe {
            backdrop,
            ..Default::default()
        };
        self.outline_task = Some(spawn_task("strehl-plate-outline", move |cancelled| {
            let keyed = strehl_edit::subject_outline(&image, &recipe, &cancelled);
            match (keyed, capture) {
                (Ok(Some(outline)), _) => Ok(Some(outline)),
                (_, Some(points)) => strehl_edit::outline_from_polygon(
                    &points,
                    [image.width, image.height],
                    &cancelled,
                )
                .map(Some),
                (other, None) => other,
            }
        }));
    }

    /// The ground-spot tool's click (lane spot-tool): restore the cleared dot
    /// under `at`, or clear the dust dot there to the ground key's black. A
    /// change is one undo step. Returns what happened, in the tool's words.
    /// The search reads a window of about 130 px of the master around the
    /// click (on the A7CR's master), so it runs here, on the UI thread.
    pub(crate) fn clear_ground_at(
        &mut self,
        at: [f32; 2],
        reach_px: u32,
    ) -> anyhow::Result<String> {
        let Some(loaded) = &self.loaded else {
            anyhow::bail!("Open a completed photograph first");
        };
        if let Some(held) = &self.spots_held {
            return Ok(held.clone());
        }
        if let Some(index) = self.recipe.ground_spot_at(at, f64::from(reach_px)) {
            let mut next = self.recipe.clone();
            next.ground_spots.remove(index);
            self.replace(next)?;
            return Ok("restored".into());
        }
        let image = Arc::clone(&loaded.image);
        Ok(
            match strehl_edit::find_ground_spot(&image, &self.recipe, at, reach_px) {
                strehl_edit::SpotFinding::Found(spot) => {
                    anyhow::ensure!(
                        self.recipe.ground_spots.len() < strehl_edit::MAX_GROUND_SPOTS,
                        "at most {} dots can be cleared",
                        strehl_edit::MAX_GROUND_SPOTS
                    );
                    let area = spot.area();
                    let mut next = self.recipe.clone();
                    next.ground_spots.push(spot);
                    self.replace(next)?;
                    format!("cleared {area} px")
                }
                strehl_edit::SpotFinding::Ground => "nothing lit here".into(),
                strehl_edit::SpotFinding::Subject { limit_px } => {
                    format!("part of the subject (over {limit_px} px): left as it is")
                }
                strehl_edit::SpotFinding::NoKey => "needs the measured ground key".into(),
            },
        )
    }

    /// The ground measurement's state, in the control strip's words.
    pub(crate) fn ground_status(&self) -> Option<String> {
        if self.ground.is_some() {
            return Some("measuring the ground…".into());
        }
        self.ground_refused
            .as_ref()
            .map(|why| format!("no ground key: {why}"))
    }

    pub fn poll(&mut self, ctx: &egui::Context, max_texture_side: u32) {
        self.poll_magic(ctx);
        self.poll_ground();
        self.poll_outline();
        if let Err(error) = self.poll_left(Duration::ZERO) {
            self.error = Some(format!("Saving previous photo edits: {error:#}"));
        }
        if let Some(result) = self
            .preset
            .as_ref()
            .and_then(|(_, task)| task.receiver.try_recv().ok())
        {
            let (revision, _) = self.preset.take().unwrap();
            if revision != self.revision {
                self.error = Some("The photograph changed while the preset loaded. Import it again to apply it to this revision.".into());
            } else {
                match result {
                    Ok(import) => {
                        self.work_ends("preset file");
                        if let Err(error) = self.apply_preset(import) {
                            self.error = Some(error.to_string());
                        }
                        self.work_came_in();
                    }
                    Err(error) => self.error = Some(error),
                }
            }
        }
        if let Some(result) = self
            .loading
            .as_ref()
            .and_then(|task| task.receiver.try_recv().ok())
        {
            self.loading = None;
            match result {
                Ok(loaded) => {
                    self.opened_settings(&loaded.spots);
                    self.give_way_to_the_file();
                    // Edits kept from before wait while the file cannot be read.
                    let recovered = self
                        .path
                        .as_ref()
                        .filter(|_| !self.shown_without_settings())
                        .filter(|path| !self.recovered_from_disk.contains(*path))
                        .and_then(|path| self.recoveries.get(path))
                        .cloned();
                    self.recipe = recovered.clone().unwrap_or_else(|| loaded.recipe.clone());
                    self.reconcile_selection();
                    self.warnings = loaded.warnings.clone();
                    self.spots_held = loaded.spots.held.clone();
                    self.held_count = loaded.spots.held_count;
                    self.relief_held = loaded.relief.held.clone();
                    self.plate_held = loaded.plate.held.clone();
                    self.key_areas_held = loaded.key_areas.held.clone();
                    if let Some(path) = &self.path {
                        let mut bases = self
                            .spot_bases
                            .lock()
                            .unwrap_or_else(std::sync::PoisonError::into_inner);
                        bases.insert(
                            strehl_edit::ground_spots_path(&recipe_path(path)),
                            loaded.spots.basis.clone(),
                        );
                        bases.insert(
                            strehl_edit::relief_path(&recipe_path(path)),
                            loaded.relief.basis.clone(),
                        );
                        bases.insert(
                            strehl_edit::plate_path(&recipe_path(path)),
                            loaded.plate.basis.clone(),
                        );
                        bases.insert(
                            strehl_edit::key_areas_path(&recipe_path(path)),
                            loaded.key_areas.basis.clone(),
                        );
                    }
                    self.loaded = Some(loaded);
                    self.begin_history(recovered.is_some());
                    self.revision = self.revision.wrapping_add(1);
                    self.saved_revision = recovered.is_none().then_some(self.revision);
                    if recovered.is_some() {
                        self.changed = Some(Instant::now());
                    }
                }
                Err(error) => self.error = Some(error),
            }
        }
        self.poll_history(ctx);
        self.viewport.refresh_display(ctx);
        let hdr = self
            .loaded
            .as_ref()
            .is_some_and(|p| self.viewport.hdr_active(p.image.origin));
        let job = self.development_job(self.before);
        let snapshot = job.as_ref().map(DevelopmentJob::token);
        if let Some(task) = &self.developing
            && (self.developing_revision != Some(self.revision)
                || self.developing_snapshot != snapshot
                || self.developing_before != self.before
                || self.developing_hdr != hdr)
        {
            task.cancel();
        }
        let developed = self
            .developing
            .as_ref()
            .map(|task| task.receiver.try_recv());
        if let Some(result) = developed
            && !matches!(result, Err(std::sync::mpsc::TryRecvError::Empty))
        {
            let cancelled = self.developing.as_ref().is_some_and(Task::is_cancelled);
            self.developing = None;
            let requested_revision = self.developing_revision.take();
            match result {
                Ok(Ok(preview))
                    if !cancelled
                        && preview.revision == self.revision
                        && Some(preview.snapshot) == snapshot
                        && preview.before == self.before
                        && preview.hdr == hdr =>
                {
                    self.painted_side = preview.prepared.size[0].max(preview.prepared.size[1]);
                    if !preview.before {
                        self.histogram = preview.histogram.clone();
                    }
                    self.texture = Some(self.viewport.publish_overview(
                        ctx,
                        crate::photo_viewport::Identity {
                            snapshot,
                            revision: preview.revision,
                            before: preview.before,
                            hdr: preview.hdr,
                        },
                        preview.prepared,
                    ));
                    self.painted_revision = Some(preview.revision);
                    self.painted_snapshot = Some(preview.snapshot);
                    self.painted_before = preview.before;
                    self.painted_hdr = preview.hdr;
                }
                Err(std::sync::mpsc::TryRecvError::Disconnected) => {}
                Ok(Err(error))
                    if !cancelled
                        && requested_revision == Some(self.revision)
                        && self.developing_snapshot == snapshot
                        && self.developing_before == self.before
                        && self.developing_hdr == hdr =>
                {
                    self.error = Some(error);
                    self.painted_revision = Some(self.revision);
                    self.painted_snapshot = snapshot;
                    self.painted_before = self.before;
                    self.painted_hdr = hdr;
                }
                Ok(_) => {} // A newer gesture has superseded this preview.
                Err(_) => {}
            }
        }
        let needs_coarse = self.painted_revision != Some(self.revision)
            || self.painted_snapshot != snapshot
            || self.painted_before != self.before
            || self.painted_hdr != hdr;
        if self.developing.is_none()
            && needs_coarse
            && let Some(job) = job.clone()
        {
            let revision = self.revision;
            let before = self.before;
            let snapshot = job.token();
            self.developing_revision = Some(revision);
            self.developing_snapshot = Some(snapshot);
            self.developing_before = before;
            self.developing_hdr = hdr;
            let presenter = self.viewport.presenter.clone();
            self.developing = Some(spawn_task("strehl-edit-preview", move |cancelled| {
                let image = job.image(true);
                let mut stride = 1u32;
                while image.width.max(image.height).div_ceil(stride) > max_texture_side.max(1) {
                    stride *= 2;
                }
                let prepared = crate::photo_viewport::prepare_job(
                    &job,
                    true,
                    strehl_edit::DisplayRegionRequest {
                        min: [0, 0],
                        max: [image.width, image.height],
                        stride,
                    },
                    &cancelled,
                    presenter.as_ref(),
                    hdr,
                    true,
                )?;
                // A 256 px development is enough for 64 bins.
                let histogram = job
                    .image(true)
                    .render_region_sdr8(job.recipe(), [0.0, 0.0], [1.0, 1.0], 256)
                    .ok()
                    .map(|(_, _, rgb)| {
                        Arc::new(crate::develop_station::Histogram::from_rgb8(&rgb))
                    });
                Ok(DevelopedPreview {
                    snapshot,
                    revision,
                    before,
                    hdr,
                    prepared,
                    histogram,
                })
            }));
        }
        self.viewport.poll_job(
            ctx,
            job,
            crate::photo_viewport::Identity {
                snapshot,
                revision: self.revision,
                before: self.before,
                hdr,
            },
        );
        self.poll_before_overview(ctx, max_texture_side);
        self.poll_clipping(ctx);
        if let Some(result) = self
            .exporting
            .as_ref()
            .and_then(|task| task.receiver.try_recv().ok())
        {
            self.exporting = None;
            match result {
                Ok(path) => self.last_export = Some(path),
                Err(error) => self.error = Some(error),
            }
        }
        if let Some(result) = self
            .saving
            .as_ref()
            .and_then(|task| task.receiver.try_recv().ok())
        {
            self.saving = None;
            self.note_unread_settings();
            match result {
                Ok(revision) => {
                    self.saved_revision = Some(revision);
                    if revision == self.revision
                        && let Some(path) = self.path.clone()
                    {
                        self.forget_recovery(&path);
                    }
                    self.clear_save_error();
                }
                Err(error) => {
                    self.error = Some(format!("Saving edits: {error}"));
                    self.save_failed = true;
                    self.retain_current_recipe();
                    if let Err(backup) = self.persist_recoveries() {
                        self.error = Some(format!(
                            "Saving edits: {error}. Recovery backup also failed: {backup:#}"
                        ));
                    }
                }
            }
        }
        if self.saving.is_none()
            && !self.save_failed
            && self.saved_revision != Some(self.revision)
            && self
                .changed
                .is_some_and(|time| time.elapsed() > Duration::from_millis(500))
            && !self.history.waits_to_save(self.pending_edit.is_some())
            && let Some(path) = &self.path
        {
            let path = recipe_path(path);
            let revision = self.revision;
            self.saving = Some(if self.history.is_open() {
                // Behind the steps that it holds, on the history's own thread.
                let saved = self.history.save(&self.recipe);
                spawn_task("strehl-edit-save", move |_| {
                    saved.recv()?.map_err(anyhow::Error::msg)?;
                    Ok(revision)
                })
            } else {
                let recipe = self.recipe.clone();
                let bases = Arc::clone(&self.spot_bases);
                let unread = Arc::clone(&self.unread_files);
                spawn_task("strehl-edit-save", move |_| {
                    save_recipe_for(&bases, &unread, &path, &recipe)?;
                    Ok(revision)
                })
            });
        }
        if self.loading.is_some()
            || self.developing.is_some()
            || self.ground.is_some()
            || self.outline_task.is_some()
            || self.before_task.is_some()
            || self.clip_task.is_some()
            || self.exporting.is_some()
            || self.preset.is_some()
            || self.saving.is_some()
            || (!self.save_failed
                && self.loaded.is_some()
                && self.saved_revision != Some(self.revision))
        {
            ctx.request_repaint_after(Duration::from_millis(25));
        }
    }

    pub fn changed(&mut self) {
        self.revision = self.revision.wrapping_add(1);
        self.changed = Some(Instant::now());
        self.save_failed = false;
        self.last_export = None;
    }

    pub fn begin_edit(&mut self, before: DevelopmentRecipe, time: f64) {
        if self.shown_without_settings() {
            self.recipe = before;
            return;
        }
        if let Some((_, last)) = &mut self.pending_edit {
            *last = time;
        } else {
            self.pending_edit = Some((before, time));
        }
        self.changed();
    }

    pub fn commit_edit(&mut self) {
        if let Some((before, _)) = self.pending_edit.take()
            && before != self.recipe
        {
            if self.history.is_open() {
                self.history.step(&self.recipe, "");
                self.history.shown_before(before);
                // An agent's step takes no turn in the window's order of undo.
                if self.history.signer.is_none() {
                    self.history_revision = self.history_revision.wrapping_add(1);
                    self.history_commits = self.history_commits.wrapping_add(1);
                }
                return;
            }
            self.undo.push(before);
            if self.undo.len() > 64 {
                self.undo.remove(0);
            }
            self.redo.clear();
            self.history_revision = self.history_revision.wrapping_add(1);
            self.history_commits = self.history_commits.wrapping_add(1);
        }
    }

    pub fn replace(&mut self, mut recipe: DevelopmentRecipe) -> anyhow::Result<()> {
        self.refuse_unread_settings("not changed")?;
        recipe.prune_key_areas();
        // Refuse unsaveable bulk edits before changing pixels or the undo journal.
        recipe_bytes(&recipe)?;
        self.commit_edit();
        if recipe != self.recipe {
            let before = std::mem::replace(&mut self.recipe, recipe);
            self.pending_edit = Some((before, 0.0));
            self.changed();
            self.commit_edit();
        }
        self.reconcile_selection();
        Ok(())
    }

    pub fn reconcile_selection(&mut self) {
        if self
            .selected
            .as_ref()
            .is_some_and(|id| !self.recipe.regions.iter().any(|r| &r.id == id))
        {
            self.selected = None;
            self.cancel_geometry();
        }
    }

    pub fn add_region(&mut self, shape: RegionShape) -> anyhow::Result<String> {
        shape.validate()?;
        let id = format!(
            "region-{}-{}",
            std::process::id(),
            crate::workspace_history::timestamp()
        );
        let mut id = id;
        while self.recipe.regions.iter().any(|region| region.id == id) {
            id.push('x');
        }
        let mut recipe = self.recipe.clone();
        recipe.regions.push(RegionAdjustment {
            id: id.clone(),
            name: format!("Region {}", recipe.regions.len() + 1),
            note: String::new(),
            shape,
            feather: 0.4,
            enabled: true,
            adjustments: Adjustments::default(),
            source_range: None,
        });
        self.replace(recipe)?;
        self.selected = Some(id.clone());
        self.set_tool(DrawingTool::Select);
        self.show_regions = true;
        Ok(id)
    }

    #[cfg(test)]
    pub(crate) fn undo_of_before(&mut self, before: DevelopmentRecipe) {
        self.redo.push(before.clone());
        self.undo.push(before);
    }

    pub fn can_undo(&self) -> bool {
        // What the list in memory still holds is out of reach while a history is open.
        let listed = !self.undo.is_empty() && !self.history.is_open();
        listed || self.pending_edit.is_some() || self.history.can_undo()
    }
    pub fn can_redo(&self) -> bool {
        (!self.redo.is_empty() && !self.history.is_open()) || self.history.can_redo()
    }
    pub fn history_revision(&self) -> u64 {
        self.history_revision
    }
    pub fn history_commits(&self) -> u64 {
        self.history_commits
    }
    pub fn history_depths(&self) -> (usize, usize) {
        (self.undo.len(), self.redo.len())
    }
    pub fn undo(&mut self) -> bool {
        self.commit_edit();
        if self.history.is_open() {
            let can = self.history.can_undo();
            if can {
                self.history.undo(None);
            }
            return can;
        }
        let Some(previous) = self.undo.pop() else {
            return false;
        };
        self.redo
            .push(std::mem::replace(&mut self.recipe, previous));
        self.history_revision = self.history_revision.wrapping_add(1);
        self.changed();
        self.reconcile_selection();
        true
    }
    pub fn redo(&mut self) -> bool {
        if self.history.is_open() {
            self.commit_edit();
            let can = self.history.can_redo();
            if can {
                self.history.redo();
            }
            return can;
        }
        let Some(next) = self.redo.pop() else {
            return false;
        };
        self.undo.push(std::mem::replace(&mut self.recipe, next));
        self.history_revision = self.history_revision.wrapping_add(1);
        self.changed();
        self.reconcile_selection();
        true
    }

    #[cfg(test)]
    pub fn export_with_settings(
        &mut self,
        path: PathBuf,
        settings: strehl_edit::ExportSettings,
    ) -> anyhow::Result<()> {
        let job = self
            .freeze_export_job()
            .ok_or_else(|| anyhow::anyhow!("Open a completed photograph first"))?;
        self.export_job(path, settings, job)
    }

    pub(crate) fn export_job(
        &mut self,
        path: PathBuf,
        settings: strehl_edit::ExportSettings,
        job: DevelopmentJob,
    ) -> anyhow::Result<()> {
        self.refuse_unread_settings("not exported")?;
        settings.validate()?;
        // A master made by recipe carries marks, which only `strehl develop` writes beside a picture yet.
        self.refuse_without_marks()?;
        anyhow::ensure!(self.exporting.is_none(), "An export is already running");
        anyhow::ensure!(
            !path.exists(),
            "Choose a new export filename; existing photographs are never replaced"
        );
        crate::jobs::validate_export_destination(
            None,
            path.parent()
                .ok_or_else(|| anyhow::anyhow!("Choose an export directory"))?,
        )?;
        job.recipe().validate()?;
        self.last_export = None;
        self.exporting = Some(spawn_task("strehl-edit-export", move |cancelled| {
            // The writer publishes without replacement; file options determine color encoding.
            job.export(&path, &settings, &cancelled)?;
            Ok(path)
        }));
        self.error = None;
        Ok(())
    }
}

/// The "before" development's identity: one job per photograph.
fn before_identity(job: &DevelopmentJob, hdr: bool) -> crate::photo_viewport::Identity {
    crate::photo_viewport::Identity {
        snapshot: Some(job.token()),
        revision: 0,
        before: true,
        hdr,
    }
}

impl EditorState {
    /// Develop the split view's "before" once per photograph and display
    /// state, off the UI thread, uploading its texture in the worker; then
    /// its detail tiles through `before_view`, like the photograph's.
    fn poll_before_overview(&mut self, ctx: &egui::Context, max_texture_side: u32) {
        let hdr = self
            .loaded
            .as_ref()
            .is_some_and(|p| self.viewport.hdr_active(p.image.origin));
        if let Some(result) = self
            .before_task
            .as_ref()
            .and_then(|task| task.receiver.try_recv().ok())
        {
            self.before_task = None;
            if let Ok(developed) = result
                && developed.hdr == hdr
                && self
                    .loaded
                    .as_ref()
                    .is_some_and(|loaded| Arc::ptr_eq(&loaded.image, &developed.image))
            {
                let uv = developed.prepared.uv;
                let texture = self.before_view.publish_overview(
                    ctx,
                    before_identity(&developed.job, developed.hdr),
                    developed.prepared,
                );
                self.before_overview = Some(BeforeOverview {
                    image: developed.image,
                    texture,
                    uv,
                    job: developed.job,
                    hdr: developed.hdr,
                });
            }
        }
        let wanted = self.develop.compare == crate::develop_station::Compare::Split;
        let Some(loaded) = self.loaded.as_ref().filter(|_| wanted) else {
            // Its tiles are only for the split view: free them meanwhile.
            if self.before_view.paint().is_some() {
                self.before_view.reset();
                self.before_overview = None;
            }
            return;
        };
        if self.before_view.presenter.is_none() {
            self.before_view.presenter = self.viewport.presenter.clone();
        }
        let current = self
            .before_overview
            .as_ref()
            .filter(|b| Arc::ptr_eq(&b.image, &loaded.image) && b.hdr == hdr);
        if let Some(before) = current {
            let job = before.job.clone();
            let id = before_identity(&job, hdr);
            self.before_view.poll_job(ctx, Some(job), id);
            return;
        }
        if self.before_task.is_some() {
            return;
        }
        // A display change keeps the job (and its identity apart from HDR),
        // so the shown tiles are carried until the new state's arrive.
        let job = self
            .before_overview
            .as_ref()
            .filter(|b| Arc::ptr_eq(&b.image, &loaded.image))
            .map(|b| b.job.clone())
            .unwrap_or_else(|| {
                DevelopmentJob::new(
                    loaded.image.clone(),
                    loaded.preview.clone(),
                    DevelopmentRecipe::default(),
                )
                .with_coverage(loaded.coverage.clone())
            });
        let image = loaded.image.clone();
        let presenter = self.viewport.presenter.clone();
        let ctx = ctx.clone();
        self.before_task = Some(spawn_task("strehl-develop-before", move |cancelled| {
            let overview = job.image(true);
            let mut stride = 1u32;
            while overview.width.max(overview.height).div_ceil(stride) > max_texture_side.max(1) {
                stride *= 2;
            }
            let prepared = crate::photo_viewport::prepare_job(
                &job,
                true,
                strehl_edit::DisplayRegionRequest {
                    min: [0, 0],
                    max: [overview.width, overview.height],
                    stride,
                },
                &cancelled,
                presenter.as_ref(),
                hdr,
                true,
            )?;
            ctx.request_repaint();
            Ok(BeforeDevelopment {
                image,
                job,
                hdr,
                prepared,
            })
        }));
    }

    /// The split view's "before" at full resolution, while Split is shown.
    pub(crate) fn before_paint(&self) -> Option<crate::photo_viewport::PhotoPaint> {
        let loaded = self.loaded.as_ref()?;
        self.before_overview
            .as_ref()
            .filter(|b| Arc::ptr_eq(&b.image, &loaded.image))?;
        self.before_view.paint()
    }

    /// Mark the development's clipping on a worker, once per edit, never
    /// while a pointer button is down; the texture uploads in the worker.
    fn poll_clipping(&mut self, ctx: &egui::Context) {
        if let Some(result) = self
            .clip_task
            .as_ref()
            .and_then(|task| task.receiver.try_recv().ok())
        {
            self.clip_task = None;
            if let Ok(overlay) = result
                && self
                    .loaded
                    .as_ref()
                    .is_some_and(|loaded| Arc::ptr_eq(&loaded.image, &overlay.image))
            {
                self.clip_overlay = Some(overlay);
            }
        }
        if !self.develop.clipping {
            self.clip_overlay = None;
            return;
        }
        let current = self.loaded.as_ref().is_some_and(|loaded| {
            self.clip_overlay.as_ref().is_some_and(|o| {
                Arc::ptr_eq(&o.image, &loaded.image) && o.revision == self.revision
            })
        });
        if current || self.clip_task.is_some() || ctx.input(|i| i.pointer.any_down()) {
            return;
        }
        let Some(job) = self.development_job(false) else {
            return;
        };
        let image = job.image(false).clone();
        let revision = self.revision;
        let (black, white, kept) = (
            crate::studio_theme::tokens(ctx).info,
            crate::studio_theme::tokens(ctx).warn,
            crate::studio_theme::tokens(ctx).ok,
        );
        let ctx = ctx.clone();
        self.clip_task = Some(spawn_task("strehl-develop-clipping", move |_| {
            let (width, height, rgb) =
                job.image(true)
                    .render_region_sdr8(job.recipe(), [0.0, 0.0], [1.0, 1.0], 1024)?;
            // What Keep areas give back: black under the key alone.
            let held = kept_marks(&job, [width, height])?;
            let pixels = rgb
                .as_chunks::<3>()
                .0
                .iter()
                .enumerate()
                .map(|(i, p)| {
                    if held.as_ref().is_some_and(|held| held[i]) {
                        kept.gamma_multiply(0.85)
                    } else if p.iter().any(|&v| v >= 254) {
                        white.gamma_multiply(0.85)
                    } else if p.iter().all(|&v| v <= 1) {
                        black.gamma_multiply(0.85)
                    } else {
                        egui::Color32::TRANSPARENT
                    }
                })
                .collect();
            let picture = egui::ColorImage::new([width as usize, height as usize], pixels);
            let texture =
                ctx.load_texture("develop-clipping", picture, egui::TextureOptions::NEAREST);
            ctx.request_repaint();
            Ok(ClipOverlay {
                image,
                revision,
                texture,
            })
        }));
    }

    /// The recipe the current master can export now: the live recipe, or,
    /// while a depth repair waits for its re-stack, the live tone with the
    /// repairs the master holds (`with_baked_repairs`).
    pub(crate) fn export_recipe(&self) -> DevelopmentRecipe {
        match &self.loaded {
            Some(loaded) if loaded.image.validate_source_repairs(&self.recipe).is_err() => self
                .recipe
                .with_baked_repairs(loaded.image.baked_recipe.as_ref()),
            _ => self.recipe.clone(),
        }
    }

    /// True when the recipe holds repairs the master does not.
    pub(crate) fn repairs_pending(&self) -> bool {
        self.loaded
            .as_ref()
            .is_some_and(|loaded| loaded.image.validate_source_repairs(&self.recipe).is_err())
    }

    /// Apply a Develop intent that changes the recipe, through the undo
    /// journal. Returns false for intents the app handles (looks, versions,
    /// export, the re-stack, the white-balance sample).
    pub(crate) fn apply_develop(
        &mut self,
        intent: &crate::develop_station::DevelopIntent,
        time: f64,
    ) -> anyhow::Result<bool> {
        use crate::develop_station::{Compare, DevelopIntent as I};
        if matches!(
            intent,
            I::SetHdrLuminance { .. } | I::Adjust(..) | I::SetGlints(_) | I::SetRelief(_)
        ) {
            self.refuse_unread_settings("not changed")?;
        }
        let before = self.recipe.clone();
        match intent {
            I::SelectTool(tool) => {
                self.develop.tool = *tool;
                if *tool != crate::develop_station::DevelopTool::Crop {
                    self.dropped_crop = None;
                }
                self.set_tool(match tool {
                    crate::develop_station::DevelopTool::Region => [
                        DrawingTool::Select,
                        DrawingTool::Ellipse,
                        DrawingTool::Rectangle,
                        DrawingTool::Polygon,
                        DrawingTool::Lasso,
                        DrawingTool::MagicLasso,
                    ][self.develop.region_drawing.min(5)],
                    crate::develop_station::DevelopTool::Move => DrawingTool::Navigate,
                    _ => DrawingTool::Select,
                });
            }
            I::SetCompare(compare) => {
                self.develop.compare = *compare;
                self.before = *compare == Compare::Before;
            }
            I::SetSurround(surround) => {
                self.develop.surround = *surround;
                self.develop.surround_chosen = true;
            }
            I::RegionDrawing(index) => {
                self.develop.tool = crate::develop_station::DevelopTool::Region;
                self.develop.region_drawing = (*index).min(5);
                self.set_tool(
                    [
                        DrawingTool::Select,
                        DrawingTool::Ellipse,
                        DrawingTool::Rectangle,
                        DrawingTool::Polygon,
                        DrawingTool::Lasso,
                        DrawingTool::MagicLasso,
                    ][self.develop.region_drawing],
                );
            }
            I::ToggleClipping => self.develop.clipping = !self.develop.clipping,
            I::SetHdrLuminance {
                peak_nits,
                reference_white_nits,
            } => {
                self.recipe.hdr.peak_nits = peak_nits.clamp(80.0, 10_000.0);
                self.recipe.hdr.reference_white_nits =
                    reference_white_nits.clamp(80.0, self.recipe.hdr.peak_nits.min(500.0));
                if self.recipe != before {
                    self.before = false;
                    self.begin_edit(before, time);
                }
            }
            I::SetBrush { size_px, feather } => {
                if self.develop.tool == crate::develop_station::DevelopTool::Heal {
                    self.develop.heal_px = *size_px;
                } else {
                    self.develop.brush_px = *size_px;
                }
                self.develop.brush_feather = *feather;
            }
            I::SetScope(scope) => {
                self.commit_edit();
                self.selected = scope
                    .clone()
                    .filter(|id| self.recipe.regions.iter().any(|r| &r.id == id));
            }
            I::Adjust(field, value) => {
                let index = self
                    .selected
                    .as_ref()
                    .and_then(|id| self.recipe.regions.iter().position(|r| &r.id == id));
                let adjustments = match index {
                    Some(i) => &mut self.recipe.regions[i].adjustments,
                    None => &mut self.recipe.global,
                };
                field.set(adjustments, *value);
                if self.recipe != before {
                    self.before = false;
                    self.begin_edit(before, time);
                }
            }
            I::SetGlints(value) => {
                let range = strehl_edit::GLINTS_RANGE;
                let value = if value.is_finite() {
                    value.clamp(*range.start(), *range.end())
                } else {
                    1.0
                };
                // Absent at 1, the capture, so untouched sidecars keep their bytes.
                self.recipe.glints = ((value - 1.0).abs() > 1e-3).then_some(value);
                if self.recipe != before {
                    self.before = false;
                    self.begin_edit(before, time);
                }
            }
            I::SetRelief(value) => {
                // A held file stays as it is, and Relief off (lane relief).
                if let Some(held) = &self.relief_held {
                    anyhow::bail!("Relief: {held}");
                }
                let range = strehl_edit::RELIEF_RANGE;
                let value = if value.is_finite() {
                    value.clamp(*range.start(), *range.end())
                } else {
                    0.0
                };
                self.recipe.relief = if value < 0.005 { 0.0 } else { value };
                if self.recipe != before {
                    self.before = false;
                    self.begin_edit(before, time);
                }
            }
            I::Plate(action) => {
                let Some(loaded) = &self.loaded else {
                    anyhow::bail!("Open a completed photograph first");
                };
                let photo = [loaded.image.width, loaded.image.height];
                let keyed = crate::develop_station::plate::keyed(&self.recipe);
                let frame = self.recipe.frame();
                if let Some(frame) = self.develop.plate.act(*action, frame, photo, keyed) {
                    self.set_frame(frame)?;
                }
            }
            I::SetScaleBar(bar) => {
                let mut next = self.recipe.clone();
                next.scale_bar = *bar;
                self.replace(next)?;
            }
            I::SetBackdrop(backdrop) => {
                let mut next = self.recipe.clone();
                next.backdrop = *backdrop;
                self.replace(next)?;
                self.ground_refused = None;
            }
            I::MeasureGround => self.measure_ground()?,
            I::SetKeyChoice(id, choice) => {
                // A held file stays as it is, and no area acts.
                if let Some(held) = &self.key_areas_held {
                    anyhow::bail!("{held}");
                }
                anyhow::ensure!(
                    self.recipe.regions.iter().any(|r| &r.id == id),
                    "This region no longer exists"
                );
                let mut next = self.recipe.clone();
                next.set_key_choice(id, *choice);
                self.before = false;
                self.replace(next)?;
            }
            I::AddHeal(heal) => {
                heal.validate()?;
                let mut next = self.recipe.clone();
                next.heals.push(*heal);
                self.replace(next)?;
            }
            I::SetHealMode(mode) => {
                self.develop.heal_mode = *mode;
                self.spot_status = None;
            }
            I::ClearGround { at, reach_px } => {
                self.spot_status = Some(self.clear_ground_at(*at, *reach_px)?);
            }
            I::RestoreAllGround if self.spots_held.is_some() => {
                self.spot_status = self.spots_held.clone();
            }
            I::RestoreAllGround => {
                let mut next = self.recipe.clone();
                next.ground_spots.clear();
                self.replace(next)?;
                self.spot_status = Some("all restored".into());
            }
            I::PaintStroke {
                points,
                radius,
                feather,
            } => {
                let shape = RegionShape::stroke_from_path(points, *radius);
                let range = self.develop.repair_range;
                let id = self.add_region(shape)?;
                let mut next = self.recipe.clone();
                if let Some(region) = next.regions.iter_mut().find(|r| r.id == id) {
                    let repairs = before
                        .regions
                        .iter()
                        .filter(|r| r.source_range.is_some())
                        .count();
                    region.name = format!("Depth repair {}", repairs + 1);
                    region.feather = feather.clamp(0.0, 1.0);
                    region.source_range =
                        range.map(|(first, last)| strehl_edit::SourceRange { first, last });
                }
                self.replace(next)?;
                self.selected = Some(id);
            }
            I::SetRepairRange(first, last) => {
                self.develop.repair_range = Some((*first, *last));
                let selected = self.selected.clone();
                let mut next = self.recipe.clone();
                if let Some(region) = next
                    .regions
                    .iter_mut()
                    .find(|r| Some(&r.id) == selected.as_ref() && r.source_range.is_some())
                {
                    region.source_range = Some(strehl_edit::SourceRange {
                        first: *first,
                        last: *last,
                    });
                    self.replace(next)?;
                }
            }
            I::AddNote(at) => {
                let shape = RegionShape::Ellipse {
                    center: *at,
                    radius: [0.012, 0.018],
                };
                let notes = self
                    .recipe
                    .regions
                    .iter()
                    .filter(|r| {
                        crate::develop_station::layers::region_kind(r)
                            == crate::develop_station::layers::LayerKind::Note
                    })
                    .count();
                let id = self.add_region(shape)?;
                let mut next = self.recipe.clone();
                if let Some(region) = next.regions.iter_mut().find(|r| r.id == id) {
                    region.name = format!("Note {}", notes + 1);
                    region.note = "Note".into();
                    region.feather = 0.0;
                }
                self.replace(next)?;
            }
            I::Layer(layer) => {
                use crate::develop_station::layers::{LayerId, LayerIntent, apply_layer_intent};
                if let LayerIntent::Select(LayerId::Region(id)) = layer {
                    self.commit_edit();
                    self.selected = Some(id.clone());
                } else if let Some(next) = apply_layer_intent(&self.recipe, layer)? {
                    self.replace(next)?;
                }
            }
            _ => return Ok(false),
        }
        Ok(true)
    }
}

/// The recipe a photograph opens with ([`strehl_edit::seed_ground_key`], which
/// the command line's `develop --seed-ground-key` calls too). Runs on the
/// loader thread; nothing is written until the photograph is edited.
pub(crate) use strehl_edit::seed_ground_key;

/// The load warning when the photograph's dots file cannot be read.
pub(crate) const UNREAD_SPOTS_WARNING: &str = "The cleared dust dots could not be read (a damaged file, or \
     one from a newer build). The photograph opens with its other edits and without the dots; their \
     file is kept as it was, and no dot can be cleared here until a build that reads it opens it.";

/// The tool's words while the photograph's dots file cannot be read.
pub(crate) const UNREAD_SPOTS_STATUS: &str =
    "this photograph's dots file could not be read and is kept as it was: clearing is off";

pub(crate) fn recipe_path(image: &Path) -> PathBuf {
    image.with_extension("strehl-edits.json")
}

/// The load warning when the photograph's dots file has no readable edits.
pub(crate) const ORPHAN_SPOTS_WARNING: &str = "Cleared dust dots were found beside this photograph \
     without its edits file (removed, or unreadable). They are kept on disk as they are and not \
     applied, and no dot can be cleared here; put the edits file back to use them.";

/// The load warning when the dots were made on a picture of another size.
pub(crate) const SIZE_SPOTS_WARNING: &str = "Cleared dust dots were found beside this photograph that \
     were made on a picture of another size. They are kept on disk as they are and not applied, and \
     no dot can be cleared here.";

/// The tool's words while the dots were made on a picture of another size.
pub(crate) const SIZE_SPOTS_STATUS: &str = "this photograph's dots were made on a picture of another \
     size: they are kept and not applied, so clearing is off";

/// A photograph's saved edits with their dots, read without opening it (a
/// queued Start whose photograph is not open). `None` when there is no edits
/// file, an error when it cannot be read; an unreadable dots file is left out.
/// Their size is checked when the new run's photograph opens. `lost` takes the
/// words for each key area left out because its region is another now.
pub(crate) fn read_saved_edits(
    photo: &Path,
    lost: &mut Vec<String>,
) -> anyhow::Result<Option<DevelopmentRecipe>> {
    let edits = recipe_path(photo);
    let mut recipe = match unread::settings_beside(photo) {
        unread::SavedSettings::Absent => return Ok(None),
        unread::SavedSettings::Read(recipe, _)
            if !recipe.layers.is_empty() && !history::switched_on() =>
        {
            anyhow::bail!(
                "the photograph's settings file could not be read: {}",
                unread::LAYERS_WITHOUT_HISTORY
            )
        }
        unread::SavedSettings::Read(recipe, _) => *recipe,
        unread::SavedSettings::Unread(why) => {
            anyhow::bail!("the photograph's settings file could not be read: {why}")
        }
    };
    let mut warnings = Vec::new();
    let frame = recipe
        .ground_spots
        .first()
        .map(|s| s.frame)
        .or_else(|| {
            let file = std::fs::read(strehl_edit::ground_spots_path(&edits)).ok()?;
            let file: strehl_edit::GroundSpotsFile = serde_json::from_slice(&file).ok()?;
            file.ground_spots.first().map(|s| s.frame)
        })
        .unwrap_or_default();
    open_ground_spots(&edits, true, frame, &mut recipe, &mut warnings);
    open_relief(&edits, true, &mut recipe, &mut warnings);
    plate::open_plate(&edits, true, None, &mut recipe, &mut warnings);
    lost.extend(key_areas::load_key_areas(&edits, &mut recipe).unwrap_or_default());
    Ok(Some(recipe))
}

/// Which pixels of a `size` overview Keep areas hold that the key alone
/// would show pure black; `None` without a Keep area in effect. It does not
/// tell skin from ground: over ground it runs on past the subject.
fn kept_marks(job: &DevelopmentJob, size: [u32; 2]) -> anyhow::Result<Option<Vec<bool>>> {
    let recipe = job.recipe();
    let Some(shares) = strehl_edit::key_area_shares(recipe, size)
        .filter(|shares| shares.iter().any(|share| *share < 0.5))
    else {
        return Ok(None);
    };
    let keyed = DevelopmentRecipe {
        key_areas: Vec::new(),
        ..recipe.clone()
    };
    let (_, _, rgb) =
        job.image(true)
            .render_region_sdr8(&keyed, [0.0, 0.0], [1.0, 1.0], size[0].max(size[1]))?;
    Ok(Some(
        rgb.as_chunks::<3>()
            .0
            .iter()
            .zip(shares)
            .map(|(p, share)| share < 0.5 && p.iter().all(|v| *v <= 1))
            .collect(),
    ))
}

/// The load warning when Relief's file cannot be read (lane relief).
pub(crate) const UNREAD_RELIEF_WARNING: &str = "Relief's file beside this photograph could not be \
     read (a damaged file, or one from a newer build). The photograph opens without Relief; the file \
     is kept as it was, and Relief cannot be changed here until a build that reads it opens it.";

/// The control's words while Relief's file cannot be read.
pub(crate) const UNREAD_RELIEF_STATUS: &str =
    "its file could not be read and is kept as it was: off here";

/// The load warning when Relief's file has no readable edits beside it.
pub(crate) const ORPHAN_RELIEF_WARNING: &str = "Relief was found beside this photograph without its \
     edits file (removed, or unreadable). It is kept on disk as it is and not applied; put the edits \
     file back to use it.";

/// The control's words while Relief's file has no edits file.
pub(crate) const ORPHAN_RELIEF_STATUS: &str =
    "kept beside the photograph without its edits: off here";

/// Relief's file at opening (lane relief): applied with readable edits;
/// held (kept, not applied) when it cannot be read or its edits file is
/// missing or unreadable.
fn open_relief(
    edits: &Path,
    edits_read: bool,
    recipe: &mut DevelopmentRecipe,
    warnings: &mut Vec<String>,
) -> SpotsLoad {
    let path = strehl_edit::relief_path(edits);
    (recipe.relief, recipe.relief_bare) = (0.0, false);
    let held = |status: &str| SpotsLoad {
        basis: SpotsBasis::Held,
        held: Some(status.into()),
        ..Default::default()
    };
    if !path.exists() {
        return SpotsLoad {
            basis: SpotsBasis::Absent,
            ..Default::default()
        };
    }
    let read = read_bounded(&path, 64 * 1024).and_then(|bytes| {
        let file: strehl_edit::ReliefFile = serde_json::from_slice(&bytes)?;
        file.validate()?;
        Ok((file, sha256_hex(&bytes)))
    });
    match read {
        Err(_) => {
            warnings.push(UNREAD_RELIEF_WARNING.into());
            held(UNREAD_RELIEF_STATUS)
        }
        Ok(_) if !edits_read => {
            warnings.push(ORPHAN_RELIEF_WARNING.into());
            held(ORPHAN_RELIEF_STATUS)
        }
        Ok((file, hash)) => {
            file.give(recipe);
            SpotsLoad {
                basis: SpotsBasis::Read(hash),
                ..Default::default()
            }
        }
    }
}

/// Relief's file contents (lane relief).
fn relief_bytes(file: &strehl_edit::ReliefFile) -> anyhow::Result<Vec<u8>> {
    file.validate()?;
    Ok(serde_json::to_vec_pretty(file)?)
}

/// The words when another program changed Relief's file while the
/// photograph was open (the save of the edits stops; the caller adds
/// "Saving edits:").
pub(crate) const RELIEF_CHANGED_ELSEWHERE: &str = "Relief's file beside this photograph was changed \
     by another program after the photograph was opened. Nothing was saved and that file is kept as \
     it is; your edits are kept for recovery. Open another photograph and then this one again: your \
     edits come back and are saved, with your Relief, over the other program's file.";

/// Write, replace or remove Relief's file beside `recipe_file` only when it
/// is the file `basis` knows (or holds what is written), as the dots' file
/// is saved: a file this session did not read is never deleted, and Relief
/// is never written over it. Rule 56: a file that already holds this
/// strength is left as it is, and a rewrite carries the fields a later
/// build wrote (at 0 such a file is kept with Relief 0 instead of removed).
/// Planned only: [`save_recipe_checked`] writes nothing until both side
/// files have been checked.
fn plan_relief(
    recipe_file: &Path,
    relief: &strehl_edit::ReliefFile,
    basis: &SpotsBasis,
) -> anyhow::Result<SideSave> {
    let path = strehl_edit::relief_path(recipe_file);
    let current = match read_bounded(&path, 64 * 1024) {
        Ok(bytes) => Some(Some(bytes)),
        Err(_) if !path.exists() => None,
        Err(_) => Some(None),
    };
    let read = match &current {
        Some(Some(bytes)) => serde_json::from_slice::<strehl_edit::ReliefFile>(bytes)
            .ok()
            .filter(|file| file.validate().is_ok()),
        _ => None,
    };
    if !matches!(basis, SpotsBasis::Held)
        && let (Some(Some(bytes)), Some(file)) = (&current, &read)
        && (file.relief, file.bare) == (relief.relief, relief.bare)
    {
        return Ok(SideSave::adopt(path, SpotsBasis::Read(sha256_hex(bytes))));
    }
    let plain = if relief.relief > 0.0 {
        Some(relief_bytes(relief)?)
    } else {
        None
    };
    let ours = match (basis, &current) {
        (SpotsBasis::Held, _) => false,
        (_, None) => true,
        (_, Some(None)) => false,
        (SpotsBasis::Read(hash), Some(Some(bytes))) => {
            *hash == sha256_hex(bytes) || plain.as_ref() == Some(bytes)
        }
        (_, Some(Some(bytes))) => plain.as_ref() == Some(bytes),
    };
    if !ours {
        anyhow::ensure!(plain.is_none(), "{RELIEF_CHANGED_ELSEWHERE}");
        return Ok(SideSave::none(path));
    }
    // Carry a later build's fields through this rewrite.
    let want = match read.filter(|file| !file.extra.is_empty()) {
        Some(mut file) => {
            (file.relief, file.bare) = (relief.relief, relief.bare);
            file.validate()?;
            Some(serde_json::to_vec_pretty(&file)?)
        }
        None => plain,
    };
    Ok(SideSave::write(path, current, want))
}

/// Replace Relief's file beside `recipe_file` (a recovery record), or
/// remove it at 0; a file this build cannot read is kept.
pub(crate) fn save_relief(
    recipe_file: &Path,
    relief: &strehl_edit::ReliefFile,
) -> anyhow::Result<()> {
    let path = strehl_edit::relief_path(recipe_file);
    if path.exists() && load_relief(recipe_file).is_err() {
        anyhow::ensure!(relief.relief <= 0.0, "{UNREAD_RELIEF_STATUS}");
        return Ok(());
    }
    if relief.relief <= 0.0 {
        return match std::fs::remove_file(&path) {
            Err(error) if error.kind() != std::io::ErrorKind::NotFound => Err(error.into()),
            _ => Ok(()),
        };
    }
    write_json_atomic(&path, &relief_bytes(relief)?)
}

/// Write Relief's file beside a newly written recipe file (a copy: never
/// replaces a file). Nothing while Relief is off.
pub(crate) fn write_new_relief(
    recipe_file: &Path,
    relief: &strehl_edit::ReliefFile,
) -> anyhow::Result<()> {
    if relief.relief <= 0.0 {
        return Ok(());
    }
    let bytes = relief_bytes(relief)?;
    let mut file = std::fs::OpenOptions::new()
        .write(true)
        .create_new(true)
        .open(strehl_edit::relief_path(recipe_file))?;
    std::io::Write::write_all(&mut file, &bytes)?;
    file.sync_all()?;
    Ok(())
}

/// Relief saved beside `recipe_file`; off when there is no file.
pub(crate) fn load_relief(recipe_file: &Path) -> anyhow::Result<strehl_edit::ReliefFile> {
    let path = strehl_edit::relief_path(recipe_file);
    if !path.exists() {
        return Ok(strehl_edit::ReliefFile::new(0.0));
    }
    let file: strehl_edit::ReliefFile = serde_json::from_slice(&read_bounded(&path, 64 * 1024)?)?;
    file.validate()?;
    Ok(file)
}

/// The tool's words while the photograph's dots have no edits file.
pub(crate) const ORPHAN_SPOTS_STATUS: &str =
    "this photograph's dots have no edits file: they are kept and not applied, so clearing is off";

/// The dots file at opening: applied with readable edits; held (kept, not
/// applied) when it cannot be read or its edits file is missing or unreadable.
fn open_ground_spots(
    edits: &Path,
    edits_read: bool,
    frame: [u32; 2],
    recipe: &mut DevelopmentRecipe,
    warnings: &mut Vec<String>,
) -> SpotsLoad {
    let path = strehl_edit::ground_spots_path(edits);
    let held = |status: &str, count: Option<usize>| SpotsLoad {
        basis: SpotsBasis::Held,
        held: Some(status.into()),
        held_count: count,
        ..Default::default()
    };
    if !path.exists() {
        // A recipe saved by the lane's first build may hold its dots inline.
        return SpotsLoad {
            basis: SpotsBasis::Absent,
            ..Default::default()
        };
    }
    let read = read_bounded(&path, 2 * 1024 * 1024).and_then(|bytes| {
        let file: strehl_edit::GroundSpotsFile = serde_json::from_slice(&bytes)?;
        file.validate()?;
        Ok((file.ground_spots, sha256_hex(&bytes)))
    });
    match read {
        Err(_) => {
            recipe.ground_spots.clear();
            warnings.push(UNREAD_SPOTS_WARNING.into());
            held(UNREAD_SPOTS_STATUS, None)
        }
        Ok((spots, _)) if !edits_read => {
            recipe.ground_spots.clear();
            warnings.push(ORPHAN_SPOTS_WARNING.into());
            held(ORPHAN_SPOTS_STATUS, Some(spots.len()))
        }
        Ok((spots, _)) if spots.iter().any(|s| s.frame != frame) => {
            recipe.ground_spots.clear();
            warnings.push(SIZE_SPOTS_WARNING.into());
            held(SIZE_SPOTS_STATUS, Some(spots.len()))
        }
        Ok((spots, hash)) => {
            recipe.ground_spots = spots;
            SpotsLoad {
                basis: SpotsBasis::Read(hash),
                ..Default::default()
            }
        }
    }
}

fn sha256_hex(bytes: &[u8]) -> String {
    use sha2::Digest as _;
    sha2::Sha256::digest(bytes)
        .iter()
        .map(|b| format!("{b:02x}"))
        .collect()
}

/// The recipe file, and beside it the ground spots' own file (written first;
/// removed when there are none). The recipe file never holds the dots, so it
/// is the bytes an older build writes and reads. Nothing is known of the dots
/// file here: an existing one is kept unless it holds what is written. The
/// recipe file is taken for the one that was read.
#[cfg(test)]
fn save_recipe(path: &Path, recipe: &DevelopmentRecipe) -> anyhow::Result<()> {
    save_recipe_checked(
        path,
        recipe,
        &mut SpotsBasis::Unknown,
        &mut SpotsBasis::Unknown,
        &mut SpotsBasis::Unknown,
        &mut SpotsBasis::Unknown,
    )
}

#[cfg(test)]
fn save_recipe_checked(
    path: &Path,
    recipe: &DevelopmentRecipe,
    basis: &mut SpotsBasis,
    relief_basis: &mut SpotsBasis,
    plate_basis: &mut SpotsBasis,
    areas_basis: &mut SpotsBasis,
) -> anyhow::Result<()> {
    let mut settings =
        std::fs::read(path).map_or(SpotsBasis::Absent, |b| SpotsBasis::Read(sha256_hex(&b)));
    let sides = [basis, relief_basis, plate_basis, areas_basis];
    save_recipe_over(path, recipe, &mut settings, sides)
}

/// Save against what `bases` knows of the settings file and of its side
/// files. Nothing is written over a file in `unread` that could not be read at
/// the opening, over one that cannot be read now, or over one that is not the
/// file this session read or wrote (rule 56).
fn save_recipe_for(
    bases: &SpotBases,
    unread: &unread::UnreadFiles,
    path: &Path,
    recipe: &DevelopmentRecipe,
) -> anyhow::Result<()> {
    save_recipe_over_ours(bases, unread, path, recipe, &|_| false)
}

/// The same with a history: a settings file that a step of it wrote, by its SHA-256, is
/// known like one that this session wrote.
fn save_recipe_over_ours(
    bases: &SpotBases,
    unread: &unread::UnreadFiles,
    path: &Path,
    recipe: &DevelopmentRecipe,
    ours: &dyn Fn(&str) -> bool,
) -> anyhow::Result<()> {
    unread::refuse_unopened(unread, path)?;
    let mut bases = bases
        .lock()
        .unwrap_or_else(std::sync::PoisonError::into_inner);
    let keys = [
        path.to_path_buf(),
        strehl_edit::ground_spots_path(path),
        strehl_edit::relief_path(path),
        strehl_edit::plate_path(path),
        strehl_edit::key_areas_path(path),
    ];
    let mut known = keys
        .each_ref()
        .map(|key| bases.remove(key).unwrap_or_default());
    let [settings, sides @ ..] = &mut known;
    unread::know_ours(path, settings, ours);
    let result = save_recipe_over(path, recipe, settings, sides.each_mut());
    bases.extend(keys.into_iter().zip(known));
    drop(bases);
    unread::note_save(unread, path, &result);
    result
}

/// `sides`: the bases of the dots', Relief's, the plate's and the key areas'
/// files. The settings file is compared with its basis before anything is
/// written, before the side files are, and last right before the rename.
fn save_recipe_over(
    path: &Path,
    recipe: &DevelopmentRecipe,
    settings: &mut SpotsBasis,
    [dots_basis, relief_basis, plate_basis, areas_basis]: [&mut SpotsBasis; 4],
) -> anyhow::Result<()> {
    let bytes = recipe_bytes(recipe)?;
    unread::may_go_over(path, settings, &bytes)?;
    unread::put_left_behind_aside(
        path,
        [
            (strehl_edit::ground_spots_path(path), &mut *dots_basis),
            (strehl_edit::relief_path(path), &mut *relief_basis),
            (strehl_edit::plate_path(path), &mut *plate_basis),
            (strehl_edit::key_areas_path(path), &mut *areas_basis),
        ],
    )?;
    // Every side file is checked before any is written: a save one of
    // them refuses (changed by another program) writes nothing at all.
    let relief = plan_relief(path, &strehl_edit::ReliefFile::of(recipe), relief_basis)?;
    let dots = plan_ground_spots(path, &recipe.ground_spots, dots_basis)?;
    let plate = plate::plan_plate(path, recipe.plate, plate_basis)?;
    let areas = key_areas::plan_key_areas(path, recipe, areas_basis)?;
    // The slow part (written and synced) comes before the compares.
    let pending = Pending::write(path, &bytes)?;
    unread::may_go_over(path, settings, &bytes)?;
    relief.apply(relief_basis)?;
    plate.apply(plate_basis)?;
    areas.apply(areas_basis)?;
    dots.apply(dots_basis)?;
    unread::may_go_over(path, settings, &bytes)?;
    pending.publish()?;
    *settings = SpotsBasis::Read(sha256_hex(&bytes));
    Ok(())
}

/// What one side file's save does, decided before anything is written.
struct SideSave {
    path: PathBuf,
    /// `None`: leave the file; `Some(None)`: remove it; `Some(Some(bytes))`:
    /// write it.
    change: Option<Option<Vec<u8>>>,
    /// The file as it was when that was decided; `None`: not there.
    planned_on: Option<Vec<u8>>,
    /// The basis after the save; `None` leaves it.
    basis: Option<SpotsBasis>,
}

impl SideSave {
    fn none(path: PathBuf) -> Self {
        Self {
            path,
            change: None,
            planned_on: None,
            basis: None,
        }
    }

    fn adopt(path: PathBuf, basis: SpotsBasis) -> Self {
        Self {
            path,
            change: None,
            planned_on: None,
            basis: Some(basis),
        }
    }

    /// Ours: write `want` (or remove the file when `want` is `None`),
    /// touching the disk only where it differs from `current`.
    fn write(path: PathBuf, current: Option<Option<Vec<u8>>>, want: Option<Vec<u8>>) -> Self {
        let (change, basis) = match want {
            None => (current.is_some().then_some(None), SpotsBasis::Absent),
            Some(bytes) => {
                let basis = SpotsBasis::Read(sha256_hex(&bytes));
                let change = (current != Some(Some(bytes.clone()))).then_some(Some(bytes));
                (change, basis)
            }
        };
        Self {
            path,
            change,
            planned_on: current.flatten(),
            basis: Some(basis),
        }
    }

    /// The last compare, right before the file is replaced or removed.
    fn still_ours(&self) -> anyhow::Result<()> {
        anyhow::ensure!(
            match std::fs::read(&self.path) {
                Ok(now) => self.planned_on.as_ref() == Some(&now),
                Err(_) => !self.path.exists(),
            },
            "{} beside this photograph was changed by another program during the save. That file is \
             kept as it is, your settings were not saved, and your edits are kept for recovery. \
             Open another photograph and then this one again: your edits come back and are saved, \
             over the other program's file.",
            self.path.file_name().unwrap_or_default().to_string_lossy()
        );
        Ok(())
    }

    fn apply(self, basis: &mut SpotsBasis) -> anyhow::Result<()> {
        match &self.change {
            None => {}
            Some(None) => {
                self.still_ours()?;
                std::fs::remove_file(&self.path)?;
            }
            Some(Some(bytes)) => {
                let pending = Pending::write(&self.path, bytes)?;
                self.still_ours()?;
                pending.publish()?;
            }
        }
        if let Some(new) = self.basis {
            *basis = new;
        }
        Ok(())
    }
}

/// Write, replace or remove the dots file beside `recipe_file` only when it
/// is the file `basis` knows (or holds what is written); a file this session
/// did not read is never deleted, and dots are never written over it. Rule
/// 56: a file that already holds these dots is left as it is, and a rewrite
/// carries the fields a later build wrote (with no dots left such a file is
/// kept with an empty list instead of removed). Planned only, as
/// [`plan_relief`].
fn plan_ground_spots(
    recipe_file: &Path,
    spots: &[strehl_edit::GroundSpot],
    basis: &SpotsBasis,
) -> anyhow::Result<SideSave> {
    let path = strehl_edit::ground_spots_path(recipe_file);
    let current = match read_bounded(&path, 2 * 1024 * 1024) {
        Ok(bytes) => Some(Some(bytes)),
        Err(_) if !path.exists() => None,
        // There, but not readable here: never ours.
        Err(_) => Some(None),
    };
    let read = match &current {
        Some(Some(bytes)) => serde_json::from_slice::<strehl_edit::GroundSpotsFile>(bytes)
            .ok()
            .filter(|file| file.validate().is_ok()),
        _ => None,
    };
    if !matches!(basis, SpotsBasis::Held)
        && let (Some(Some(bytes)), Some(file)) = (&current, &read)
        && file.ground_spots == spots
    {
        return Ok(SideSave::adopt(path, SpotsBasis::Read(sha256_hex(bytes))));
    }
    let plain = if spots.is_empty() {
        None
    } else {
        Some(ground_spots_bytes(spots)?)
    };
    let ours = match (basis, &current) {
        (SpotsBasis::Held, _) => false,
        (_, None) => true,
        (_, Some(None)) => false,
        (SpotsBasis::Read(hash), Some(Some(bytes))) => {
            *hash == sha256_hex(bytes) || plain.as_ref() == Some(bytes)
        }
        (_, Some(Some(bytes))) => plain.as_ref() == Some(bytes),
    };
    if !ours {
        anyhow::ensure!(
            spots.is_empty(),
            "The dust dots were not saved: their file on disk is not the one this photograph opened \
             with, and it is kept as it is"
        );
        return Ok(SideSave::none(path));
    }
    // Carry a later build's fields through this rewrite.
    let want = match read.filter(|file| !file.extra.is_empty()) {
        Some(mut file) => {
            file.ground_spots = spots.to_vec();
            file.validate()?;
            let bytes = serde_json::to_vec_pretty(&file)?;
            anyhow::ensure!(
                bytes.len() <= 2 * 1024 * 1024,
                "The cleared dust dots exceed the 2 MiB document limit"
            );
            Some(bytes)
        }
        None => plain,
    };
    Ok(SideSave::write(path, current, want))
}

/// The ground spots' file contents (lane spot-tool).
pub(crate) fn ground_spots_bytes(spots: &[strehl_edit::GroundSpot]) -> anyhow::Result<Vec<u8>> {
    let file = strehl_edit::GroundSpotsFile::new(spots.to_vec());
    file.validate()?;
    let bytes = serde_json::to_vec_pretty(&file)?;
    anyhow::ensure!(
        bytes.len() <= 2 * 1024 * 1024,
        "The cleared dust dots exceed the 2 MiB document limit"
    );
    Ok(bytes)
}

/// Replace the ground spots' file beside `recipe_file`, or remove it when
/// there are no spots.
pub(crate) fn save_ground_spots(
    recipe_file: &Path,
    spots: &[strehl_edit::GroundSpot],
) -> anyhow::Result<()> {
    let path = strehl_edit::ground_spots_path(recipe_file);
    if path.exists() && load_ground_spots(recipe_file).is_err() {
        // A file this build cannot read is kept as it was, for the build
        // that can; dots are never written over it.
        anyhow::ensure!(spots.is_empty(), "{UNREAD_SPOTS_STATUS}");
        return Ok(());
    }
    if spots.is_empty() {
        return match std::fs::remove_file(&path) {
            Err(error) if error.kind() != std::io::ErrorKind::NotFound => Err(error.into()),
            _ => Ok(()),
        };
    }
    write_json_atomic(&path, &ground_spots_bytes(spots)?)
}

/// Write the ground spots' file beside a newly written recipe file (a copy:
/// never replaces a file). Nothing when there are no spots.
pub(crate) fn write_new_ground_spots(
    recipe_file: &Path,
    spots: &[strehl_edit::GroundSpot],
) -> anyhow::Result<()> {
    if spots.is_empty() {
        return Ok(());
    }
    let bytes = ground_spots_bytes(spots)?;
    let mut file = std::fs::OpenOptions::new()
        .write(true)
        .create_new(true)
        .open(strehl_edit::ground_spots_path(recipe_file))?;
    std::io::Write::write_all(&mut file, &bytes)?;
    file.sync_all()?;
    Ok(())
}

/// The ground spots saved beside `recipe_file`; none when there is no file.
pub(crate) fn load_ground_spots(
    recipe_file: &Path,
) -> anyhow::Result<Vec<strehl_edit::GroundSpot>> {
    let path = strehl_edit::ground_spots_path(recipe_file);
    if !path.exists() {
        return Ok(Vec::new());
    }
    let file: strehl_edit::GroundSpotsFile =
        serde_json::from_slice(&read_bounded(&path, 2 * 1024 * 1024)?)?;
    file.validate()?;
    Ok(file.ground_spots)
}

fn recipe_bytes(recipe: &DevelopmentRecipe) -> anyhow::Result<Vec<u8>> {
    recipe.validate()?;
    let bytes = serde_json::to_vec_pretty(recipe)?;
    anyhow::ensure!(
        bytes.len() <= 2 * 1024 * 1024,
        "These edits exceed the 2 MiB document limit. Reduce selections or Adaptive treatments before saving. Existing saved edits are intact."
    );
    Ok(bytes)
}

fn write_json_atomic(path: &Path, bytes: &[u8]) -> anyhow::Result<()> {
    Pending::write(path, bytes)?.publish()
}

/// A file written beside its place and not yet there; it goes when it is
/// dropped.
struct Pending<'a> {
    temporary: PathBuf,
    path: &'a Path,
}

impl<'a> Pending<'a> {
    fn write(path: &'a Path, bytes: &[u8]) -> anyhow::Result<Self> {
        use std::io::Write;
        crate::jobs::validate_export_destination(
            None,
            path.parent()
                .ok_or_else(|| anyhow::anyhow!("Edits need a parent directory"))?,
        )?;
        let mut nonce = [0u8; 16];
        getrandom::fill(&mut nonce)
            .map_err(|error| anyhow::anyhow!("Creating edit save identifier: {error}"))?;
        let nonce = nonce
            .iter()
            .map(|byte| format!("{byte:02x}"))
            .collect::<String>();
        let pending = Self {
            temporary: path.with_extension(format!("pending-{nonce}")),
            path,
        };
        let mut file = std::fs::OpenOptions::new()
            .create_new(true)
            .write(true)
            .open(&pending.temporary)?;
        file.write_all(bytes)?;
        file.sync_all()?;
        Ok(pending)
    }

    fn publish(self) -> anyhow::Result<()> {
        // Windows std::fs::rename replaces a file atomically on the same filesystem.
        std::fs::rename(&self.temporary, self.path)?;
        Ok(())
    }
}

impl Drop for Pending<'_> {
    fn drop(&mut self) {
        // Nothing is left of it after a rename.
        let _ = std::fs::remove_file(&self.temporary);
    }
}

pub(crate) fn read_bounded(path: &Path, limit: usize) -> anyhow::Result<Vec<u8>> {
    use std::io::Read;
    let file = std::fs::File::open(path)?;
    anyhow::ensure!(
        file.metadata()?.len() <= limit as u64,
        "File exceeds the {} byte limit",
        limit
    );
    let mut bytes = Vec::new();
    file.take(limit as u64 + 1).read_to_end(&mut bytes)?;
    anyhow::ensure!(bytes.len() <= limit, "File grew beyond the size limit");
    Ok(bytes)
}

pub(crate) fn normalized(point: egui::Pos2, image: egui::Rect) -> [f32; 2] {
    [
        ((point.x - image.left()) / image.width()).clamp(0.0, 1.0),
        ((point.y - image.top()) / image.height()).clamp(0.0, 1.0),
    ]
}

pub(crate) fn shape_bounds(shape: &RegionShape) -> [[f32; 2]; 2] {
    match shape {
        RegionShape::Ellipse { center, radius } => [
            [
                (center[0] - radius[0]).max(0.0),
                (center[1] - radius[1]).max(0.0),
            ],
            [
                (center[0] + radius[0]).min(1.0),
                (center[1] + radius[1]).min(1.0),
            ],
        ],
        RegionShape::Rectangle { min, max } => [*min, *max],
        RegionShape::Stroke { .. } => {
            let (min, max) = shape.bounds();
            [min, max]
        }
        RegionShape::Polygon { points } => {
            points
                .iter()
                .fold([[1.0f32, 1.0], [0.0, 0.0]], |mut bounds, point| {
                    for (axis, value) in point.iter().enumerate() {
                        bounds[0][axis] = bounds[0][axis].min(*value);
                        bounds[1][axis] = bounds[1][axis].max(*value);
                    }
                    bounds
                })
        }
    }
}

fn outline(shape: &RegionShape) -> Vec<[f32; 2]> {
    match shape {
        RegionShape::Ellipse { center, radius } => (0..96)
            .map(|i| {
                let angle = i as f32 * std::f32::consts::TAU / 96.0;
                [
                    center[0] + radius[0] * angle.cos(),
                    center[1] + radius[1] * angle.sin(),
                ]
            })
            .collect(),
        RegionShape::Rectangle { min, max } => vec![*min, [max[0], min[1]], *max, [min[0], max[1]]],
        RegionShape::Polygon { points } => points.clone(),
        // The spine, out and back; the depth brush (P7c) draws its own mask.
        RegionShape::Stroke { points, .. } => {
            points.iter().chain(points.iter().rev()).copied().collect()
        }
    }
}

#[cfg(test)]
#[path = "edit-workspace-review-tests.rs"]
mod independent_review_tests;

#[cfg(test)]
#[path = "edit-development-tests.rs"]
mod development_tests;

#[cfg(test)]
#[path = "edit-development-independent-tests.rs"]
mod development_independent_tests;

#[cfg(test)]
#[path = "edit-relief-tests.rs"]
mod relief_tests;
