//! The subject page (plan 7.3): one specimen with all of its stacks, each
//! stack's life on one line, the lineage from renders to versions to exports,
//! and a journal. Self-contained like the Library station: it reads the
//! catalog and returns `LibraryIntent`s; editing the subject is an intent too.
#![allow(
    dead_code,
    reason = "the subject page is composed into the shell in P4 stage 2"
)]
use crate::{
    library_menu::{self as menu, BarAction, ContextMenu, MenuEntry, MenuOutcome, Selection},
    library_paint::{self as paint, ButtonStyle, Glyph, LibraryPalette, Mark},
    library_previews::{LibraryPreviews, TILE_SIDE},
    library_station::{LibraryIntent, RigCapture},
    workspace_history::{
        Catalog, ImportGroup, NodeId, NodeKind, Optics, PhotoVersion, RunState, ScaleCalibration,
        ScaleSource, SourcesState, StackLifecycle, StepState, SubjectEdit, SubjectMeta, timestamp,
    },
    workspace_icons::Icon,
};
use eframe::egui::{
    self, Align2, Color32, CornerRadius, Pos2, Rect, Sense, TextureHandle, Ui, Vec2,
};
use std::{
    collections::HashMap,
    path::{Path, PathBuf},
};

/// The right column's inputs: depth signatures, the queue, run records.
type RightColumnFacts<'a> = (
    Option<&'a HashMap<NodeId, Vec<f32>>>,
    QueueView<'a>,
    Option<&'a crate::depth_signature::DepthSignatures>,
);

pub(crate) const LEFT_WIDTH: f32 = 500.0;
const ROW: f32 = 116.0;
const LINEAGE: f32 = 158.0;
const JOURNAL_ROW: f32 = 34.0;
/// The note of a subject without stacks.
const EMPTY: f32 = 96.0;
const MAX_JOURNAL: usize = 40;

pub(crate) struct SubjectInputs<'a> {
    pub catalog: &'a Catalog,
    /// Changes whenever the catalog does (for example `Catalog::generation`).
    pub revision: u64,
    pub subject: NodeId,
    pub previews: &'a mut LibraryPreviews,
    pub palette: &'a LibraryPalette,
    pub rig: Option<&'a RigCapture>,
    /// The Library's sources check (`LibraryStation::sources`).
    pub sources: &'a HashMap<NodeId, SourcesState>,
    /// Depth signatures by stack (`depth_signature`): its newest render's
    /// rail, at most 128 values; negative values have no evidence.
    pub signatures: Option<&'a HashMap<NodeId, Vec<f32>>>,
    /// The stack queue, for each row's Stack / Stack next.
    pub queue: QueueView<'a>,
    /// Each render's kept checks (X1; `run-record.rs`).
    pub records: Option<&'a crate::depth_signature::DepthSignatures>,
}

/// The stack queue as the stack rows show it.
#[derive(Clone, Copy, Debug, Default)]
pub(crate) struct QueueView<'a> {
    /// The stack rendering now.
    pub running: Option<NodeId>,
    /// Stacks waiting in the queue.
    pub waiting: &'a [NodeId],
    /// A stack renders: a new one waits for it ("Stack next").
    pub busy: bool,
}

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub(crate) enum StackOrder {
    #[default]
    Newest,
    Name,
}

#[derive(Clone, Debug)]
pub(crate) struct RenderItem {
    /// 1-based, oldest first, as "Render N".
    pub number: usize,
    pub directory: PathBuf,
    pub label: String,
    pub state: RunState,
    pub created: u64,
    pub frames: usize,
    pub output: PathBuf,
    pub versions: Vec<VersionItem>,
}
#[derive(Clone, Debug)]
pub(crate) struct VersionItem {
    pub version: PhotoVersion,
    pub exports: Vec<ExportItem>,
}
#[derive(Clone, Debug)]
pub(crate) struct ExportItem {
    pub path: PathBuf,
    pub name: String,
    pub detail: String,
    pub created: u64,
}
#[derive(Clone, Debug)]
pub(crate) struct StackRow {
    pub id: NodeId,
    pub name: String,
    pub source: PathBuf,
    pub planes: usize,
    pub bytes: u64,
    pub life: StackLifecycle,
    /// Saved renders newest first, then the first source.
    pub pictures: Vec<(PathBuf, bool)>,
    pub renders: Vec<RenderItem>,
    /// Newest render, version or export; else 0.
    pub last: u64,
}
#[derive(Clone, Debug, PartialEq)]
pub(crate) struct JournalLine {
    pub at: u64,
    pub mark: Mark,
    pub text: String,
}
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
struct Key {
    revision: u64,
    subject: NodeId,
    nodes: usize,
    runs: usize,
    versions: usize,
    exports: usize,
}
pub(crate) struct SubjectModel {
    key: Key,
    pub name: String,
    pub collection: Option<String>,
    pub notes: String,
    pub meta: SubjectMeta,
    /// Catalog order (oldest first); the page orders them for display.
    pub stacks: Vec<StackRow>,
    pub journal: Vec<JournalLine>,
    pub bytes: u64,
}
impl SubjectModel {
    pub(crate) fn build(catalog: &Catalog, subject: NodeId, revision: u64) -> Option<Self> {
        let node = catalog
            .node(subject)
            .filter(|n| n.kind == NodeKind::Subject)?;
        let meta = node.subject.clone().unwrap_or_else(|| SubjectMeta::new(0));
        let mut collection = None;
        let mut at = node.parent;
        let mut guard = 0;
        while let Some(id) = at {
            guard += 1;
            let Some(parent) = catalog.node(id).filter(|_| guard < 64) else {
                break;
            };
            collection = Some(parent.name.clone());
            at = parent.parent;
        }
        let mut journal = vec![JournalLine {
            at: meta.created,
            mark: Mark::Plain,
            text: format!("Subject \"{}\" created", node.name),
        }];
        let mut stacks = Vec::new();
        for stack in catalog.stacks_of(subject) {
            let Some(stack_node) = catalog.node(stack) else {
                continue;
            };
            let Some(draft) = stack_node.stack.as_ref() else {
                continue;
            };
            // A stack always has a lifecycle; skip a record that does not.
            let Some(life) = catalog.stack_lifecycle(stack) else {
                continue;
            };
            let mut renders = Vec::new();
            for (index, directory) in stack_node.revisions.iter().enumerate() {
                let Some(run) = catalog.runs.iter().find(|r| &r.directory == directory) else {
                    continue;
                };
                let state = RunState::of(&run.status);
                let versions: Vec<VersionItem> = catalog
                    .photo_versions
                    .iter()
                    .filter(|v| v.owner.run.as_ref() == Some(directory))
                    .map(|version| VersionItem {
                        exports: catalog
                            .photo_exports
                            .iter()
                            .filter(|e| e.version == version.id)
                            .map(|export| ExportItem {
                                name: export
                                    .path
                                    .file_name()
                                    .map(|n| n.to_string_lossy().into_owned())
                                    .unwrap_or_default(),
                                detail: format!(
                                    "{:?}{}",
                                    export.settings.format,
                                    if export.settings.hdr { " · HDR" } else { "" }
                                )
                                .to_uppercase(),
                                path: export.path.clone(),
                                created: export.created,
                            })
                            .collect(),
                        version: version.clone(),
                    })
                    .collect();
                journal.push(JournalLine {
                    at: run.created,
                    mark: match state {
                        RunState::Saved => Mark::Ok,
                        RunState::Stacking => Mark::Run,
                        RunState::Failed => Mark::Bad,
                        _ => Mark::Warn,
                    },
                    text: format!(
                        "Render {} of {}: {} · {} planes{}",
                        index + 1,
                        stack_node.name,
                        match state {
                            RunState::Saved => "saved",
                            RunState::Stacking => "stacking",
                            RunState::Failed => "failed",
                            RunState::Cancelled => "cancelled",
                            RunState::Interrupted => "interrupted",
                            RunState::Unknown => "unknown state",
                        },
                        run.frames,
                        if run.label == stack_node.name || run.label.is_empty() {
                            String::new()
                        } else {
                            format!(" · {}", run.label)
                        }
                    ),
                });
                for item in &versions {
                    journal.push(JournalLine {
                        at: item.version.created,
                        mark: Mark::Ok,
                        text: format!(
                            "Version \"{}\" developed from render {} of {}",
                            item.version.name,
                            index + 1,
                            stack_node.name
                        ),
                    });
                    for export in &item.exports {
                        journal.push(JournalLine {
                            at: export.created,
                            mark: Mark::Ok,
                            text: format!(
                                "Exported {} from version \"{}\"",
                                export.name, item.version.name
                            ),
                        });
                    }
                }
                renders.push(RenderItem {
                    number: index + 1,
                    directory: directory.clone(),
                    label: run.label.clone(),
                    state,
                    created: run.created,
                    frames: run.frames,
                    output: run.output.clone(),
                    versions,
                });
            }
            if life.captured_at > 0 {
                journal.push(JournalLine {
                    at: life.captured_at,
                    mark: Mark::Plain,
                    text: format!(
                        "{} captured · {}",
                        stack_node.name,
                        paint::plural(draft.sources.len(), "plane", "planes")
                    ),
                });
            }
            let mut pictures: Vec<(PathBuf, bool)> = renders
                .iter()
                .rev()
                .filter(|r| r.state == RunState::Saved)
                .take(3)
                .map(|r| (r.output.clone(), false))
                .collect();
            pictures.extend(draft.sources.first().map(|s| (s.path.clone(), true)));
            stacks.push(StackRow {
                id: stack,
                name: stack_node.name.clone(),
                source: draft.source.clone(),
                planes: draft.sources.len(),
                bytes: draft.sources.iter().map(|s| s.bytes).sum(),
                last: life.last_dated(),
                life,
                pictures,
                renders,
            });
        }
        journal.retain(|line| line.at > 0);
        journal.sort_by_key(|line| std::cmp::Reverse(line.at));
        journal.truncate(MAX_JOURNAL);
        Some(Self {
            key: Key {
                revision,
                subject,
                nodes: catalog.nodes.len(),
                runs: catalog.runs.len(),
                versions: catalog.photo_versions.len(),
                exports: catalog.photo_exports.len(),
            },
            name: node.name.clone(),
            collection,
            notes: node.notes.clone(),
            bytes: stacks.iter().map(|s| s.bytes).sum(),
            meta,
            stacks,
            journal,
        })
    }
    /// Stack indices in display order.
    pub(crate) fn order(&self, order: StackOrder) -> Vec<usize> {
        let mut indices: Vec<usize> = (0..self.stacks.len()).collect();
        match order {
            // Newest activity first; never-rendered stacks by catalog order, newest last added first.
            StackOrder::Newest => indices.sort_by(|&a, &b| {
                self.stacks[b]
                    .last
                    .cmp(&self.stacks[a].last)
                    .then(b.cmp(&a))
            }),
            StackOrder::Name => indices.sort_by(|&a, &b| {
                self.stacks[a]
                    .name
                    .to_lowercase()
                    .cmp(&self.stacks[b].name.to_lowercase())
            }),
        }
        indices
    }
}

/// The inline editor's fields.
#[derive(Clone, Debug, Default, PartialEq)]
struct Draft {
    name: String,
    notes: String,
    camera: String,
    lens: String,
    entered: bool,
    um_per_px: String,
    slide: String,
    magnification: String,
    pitch_um: String,
    error: Option<String>,
}
impl Draft {
    fn of(model: &SubjectModel) -> Self {
        let optics = model.meta.optics.clone().unwrap_or_default();
        let mut draft = Self {
            name: model.name.clone(),
            notes: model.notes.clone(),
            camera: optics.camera,
            lens: optics.lens,
            ..Default::default()
        };
        if let Some(scale) = &model.meta.scale {
            match &scale.source {
                ScaleSource::Measured { slide } => {
                    draft.um_per_px = format!("{}", scale.um_per_px);
                    draft.slide.clone_from(slide);
                }
                ScaleSource::Entered {
                    magnification,
                    pitch_um,
                } => {
                    draft.entered = true;
                    draft.magnification = format!("{magnification}");
                    draft.pitch_um = format!("{pitch_um}");
                }
            }
        }
        draft
    }
    /// The edit to save, or why not.
    fn edit(&self) -> Result<(String, SubjectEdit), String> {
        let name = self.name.trim();
        if name.is_empty() {
            return Err("Give the subject a name".into());
        }
        let number = |text: &str, what: &str| {
            text.trim()
                .replace(',', ".")
                .parse::<f64>()
                .map_err(|_| format!("{what} must be a number"))
        };
        let scale = if self.entered {
            if self.magnification.trim().is_empty() && self.pitch_um.trim().is_empty() {
                None
            } else {
                Some(
                    ScaleCalibration::entered(
                        number(&self.magnification, "Magnification")?,
                        number(&self.pitch_um, "Pixel pitch")?,
                    )
                    .map_err(|e| e.to_string())?,
                )
            }
        } else if self.um_per_px.trim().is_empty() {
            None
        } else {
            Some(
                ScaleCalibration::measured(number(&self.um_per_px, "Scale")?, &self.slide)
                    .map_err(|e| e.to_string())?,
            )
        };
        let optics =
            (!self.camera.trim().is_empty() || !self.lens.trim().is_empty()).then(|| Optics {
                camera: self.camera.trim().to_owned(),
                lens: self.lens.trim().to_owned(),
            });
        Ok((
            name.to_owned(),
            SubjectEdit {
                notes: Some(self.notes.clone()),
                hero: None,
                optics: Some(optics),
                scale: Some(scale),
            },
        ))
    }
}

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub(crate) struct SubjectStats {
    pub model_builds: u64,
    pub spark_builds: u64,
    pub rows_painted: usize,
}

#[derive(Default)]
pub(crate) struct SubjectPage {
    pub order: StackOrder,
    /// The stack whose lineage is open.
    pub open: Option<NodeId>,
    focus_render: Option<PathBuf>,
    focus_version: Option<String>,
    editing: Option<Draft>,
    model: Option<SubjectModel>,
    /// Pooled depth signatures: (series identity, width) -> column heights.
    sparks: paint::SparkCache,
    stats: SubjectStats,
    /// Ctrl or Shift click, Ctrl A: the stacks bulk actions apply to.
    pub selection: Selection,
    /// The right-click menu (or the selection bar's), while open.
    context: Option<ContextMenu>,
    /// A press that dismissed the menu is not also a click on a row.
    swallow_click: bool,
    /// This frame's row input, handled once the rows are painted.
    row_input: Option<RowInput>,
    /// The first stack row painted (offscreen menus open on it).
    first_row: Option<(NodeId, Rect)>,
}

/// A stack row's pointer input this frame.
#[derive(Clone, Copy, Debug, PartialEq)]
enum RowInput {
    /// Ctrl or Shift click: the selection.
    Select(NodeId, egui::Modifiers),
    /// Right-click: the stack's menu.
    Menu(NodeId, Pos2),
    /// Right-click on the subject's picture or name: the subject's menu.
    SubjectMenu(Pos2),
    /// "Move to subject…" in a stack's lineage: the subjects to move it
    /// (or the selection it is in) to, under the button.
    MoveMenu(NodeId, Rect),
}

impl SubjectPage {
    pub(crate) fn stats(&self) -> SubjectStats {
        self.stats
    }
    /// The stack whose renders are shown (its row is open).
    pub(crate) fn open_stack(&self) -> Option<NodeId> {
        self.open
    }
    pub(crate) fn model(&self) -> Option<&SubjectModel> {
        self.model.as_ref()
    }
    pub(crate) fn editing(&self) -> bool {
        self.editing.is_some()
    }

    fn refresh(&mut self, catalog: &Catalog, subject: NodeId, revision: u64) {
        let key = Key {
            revision,
            subject,
            nodes: catalog.nodes.len(),
            runs: catalog.runs.len(),
            versions: catalog.photo_versions.len(),
            exports: catalog.photo_exports.len(),
        };
        if self.model.as_ref().is_some_and(|m| m.key == key) {
            return;
        }
        if self.model.as_ref().is_none_or(|m| m.key.subject != subject) {
            self.open = None;
            self.focus_render = None;
            self.focus_version = None;
            self.editing = None;
            self.sparks.clear();
            self.selection.clear();
            self.context = None;
        }
        self.model = SubjectModel::build(catalog, subject, revision);
        self.stats.model_builds += 1;
        if let Some(model) = &self.model {
            let ids: Vec<NodeId> = model.stacks.iter().map(|s| s.id).collect();
            self.selection.retain_in(&ids);
        }
        if self.open.is_none() {
            // Open the newest stack that has a render.
            self.open = self.model.as_ref().and_then(|m| {
                m.order(StackOrder::Newest)
                    .into_iter()
                    .map(|i| &m.stacks[i])
                    .find(|s| !s.renders.is_empty())
                    .map(|s| s.id)
            });
        }
    }

    pub(crate) fn show(&mut self, ui: &mut Ui, inputs: SubjectInputs<'_>) -> Option<LibraryIntent> {
        let SubjectInputs {
            catalog,
            revision,
            subject,
            previews,
            palette,
            rig,
            sources,
            signatures,
            queue,
            records,
        } = inputs;
        let ctx = ui.ctx().clone();
        previews.poll(&ctx);
        self.refresh(catalog, subject, revision);
        let area = ui.max_rect();
        ui.painter_at(area)
            .rect_filled(area, CornerRadius::ZERO, palette.bg);
        let left = Rect::from_min_size(area.min, Vec2::new(LEFT_WIDTH, area.height()));
        let right = Rect::from_min_max(Pos2::new(left.right(), area.top()), area.max);
        let mut chosen = None;
        if let Some(open) = self.context.as_mut() {
            match open.show(&ctx, palette, "subject") {
                MenuOutcome::Open => {}
                MenuOutcome::Closed => {
                    self.context = None;
                    self.swallow_click = true;
                }
                MenuOutcome::Chosen(intent) => {
                    self.context = None;
                    chosen = Some(intent);
                }
            }
        }
        self.row_input = None;
        let Some(model) = self.model.take() else {
            paint::text(
                ui.painter(),
                area.center(),
                Align2::CENTER_CENTER,
                "This subject no longer exists",
                14.0,
                palette.ink_2,
                None,
            );
            return Some(LibraryIntent::Back);
        };
        let mut intent = chosen.or(self.left_column(ui, left, &model, previews, palette));
        let bar = (!self.selection.is_empty()).then(|| {
            Rect::from_min_max(
                Pos2::new(right.left(), right.bottom() - menu::BAR_HEIGHT),
                right.max,
            )
        });
        let found = self.right_column(
            ui,
            Rect::from_min_max(
                right.min,
                Pos2::new(right.right(), bar.map_or(right.bottom(), |b| b.top())),
            ),
            &model,
            catalog,
            previews,
            palette,
            rig,
            sources,
            (signatures, queue, records),
        );
        intent = intent.or(found);
        intent = intent.or(self.row_actions(&ctx, catalog, &model, rig, queue));
        if self.swallow_click && !ui.input(|i| i.pointer.any_down()) {
            self.swallow_click = false;
        }
        if let Some(bar) = bar {
            intent = intent.or(self.selection_bar(ui, bar, catalog, palette));
        }
        intent = intent.or(drops(ui, &model, subject));
        let keys_free =
            !ui.ctx().wants_keyboard_input() && self.editing.is_none() && self.context.is_none();
        if keys_free {
            intent = intent.or(self.keys(ui, &model));
        }
        if !ui.ctx().wants_keyboard_input()
            && self.editing.is_none()
            && self.context.is_none()
            && ui.input(|i| i.key_pressed(egui::Key::N))
        {
            intent = intent.or(Some(LibraryIntent::NewStackFromCamera {
                collection: None,
                subject: Some(subject),
            }));
        }
        // Enter opens the stack whose lineage is open, else the first.
        if keys_free && ui.input(|i| i.key_pressed(egui::Key::Enter)) {
            let stack = self.open.or_else(|| {
                let first = *model.order(self.order).first()?;
                Some(model.stacks[first].id)
            });
            intent = intent.or(stack.map(LibraryIntent::OpenStack));
        }
        // A menu opened this pass is shown in it (its sizing pass).
        if let Some(open) = self.context.as_mut().filter(|c| c.is_new(&ctx)) {
            let _ = open.show(&ctx, palette, "subject");
        }
        self.model = Some(model);
        intent
    }

    /// Delete, F2, Ctrl A and Escape on the subject's stacks: the selection,
    /// else the stack whose lineage is open.
    fn keys(&mut self, ui: &Ui, model: &SubjectModel) -> Option<LibraryIntent> {
        let (delete, rename, all, escape) = ui.input(|i| {
            (
                i.key_pressed(egui::Key::Delete),
                i.key_pressed(egui::Key::F2),
                i.modifiers.command && i.key_pressed(egui::Key::A),
                i.key_pressed(egui::Key::Escape),
            )
        });
        if escape {
            self.selection.clear();
        }
        if all {
            let ids: Vec<NodeId> = model
                .order(self.order)
                .into_iter()
                .map(|i| model.stacks[i].id)
                .collect();
            self.selection.set(&ids);
        }
        let targets: Vec<NodeId> = if self.selection.is_empty() {
            self.open.into_iter().collect()
        } else {
            self.selection.ids().to_vec()
        };
        if delete && !targets.is_empty() {
            Some(LibraryIntent::Delete(targets))
        } else if rename && targets.len() == 1 {
            Some(LibraryIntent::Rename(targets[0]))
        } else {
            None
        }
    }

    /// The row input of this frame: selection clicks and the menus.
    fn row_actions(
        &mut self,
        ctx: &egui::Context,
        catalog: &Catalog,
        model: &SubjectModel,
        rig: Option<&RigCapture>,
        queue: QueueView<'_>,
    ) -> Option<LibraryIntent> {
        match self.row_input.take()? {
            RowInput::Select(id, modifiers) => {
                if !self.swallow_click {
                    let order: Vec<NodeId> = model
                        .order(self.order)
                        .into_iter()
                        .map(|i| model.stacks[i].id)
                        .collect();
                    self.selection.click(id, modifiers, &order);
                }
            }
            RowInput::Menu(id, at) => {
                let targets = self.selection.targets(id);
                let flags = menu::StackFlags {
                    capturing: rig.is_some_and(|r| r.stack == Some(id)),
                    queued: queue.running == Some(id) || queue.waiting.contains(&id),
                    busy: queue.busy,
                };
                self.context = Some(ContextMenu::new(
                    ctx,
                    at,
                    menu::stack_menu(catalog, &targets, flags),
                ));
            }
            RowInput::MoveMenu(id, button) => {
                self.move_menu(ctx, catalog, id, button.left_bottom());
            }
            RowInput::SubjectMenu(at) => {
                let flags = menu::SubjectFlags {
                    stacking: queue.busy,
                    capturing: rig.and_then(|r| r.subject),
                };
                let mut entries = menu::subject_menu(catalog, &[model.key.subject], flags);
                // Already open: the subject page has no "Open".
                entries.retain(|e| !matches!(e, MenuEntry::Item { label, .. } if label == "Open"));
                self.context = Some(ContextMenu::new(ctx, at, entries));
            }
        }
        None
    }

    /// The selected stacks' actions along the bottom of the stack list.
    fn selection_bar(
        &mut self,
        ui: &mut Ui,
        bar: Rect,
        catalog: &Catalog,
        palette: &LibraryPalette,
    ) -> Option<LibraryIntent> {
        let caption = paint::plural(self.selection.len(), "stack selected", "stacks selected");
        let actions = [
            BarAction {
                label: "Move to subject",
                style: ButtonStyle::Outline,
            },
            BarAction {
                label: "Delete…",
                style: ButtonStyle::Danger,
            },
        ];
        let (index, button) =
            menu::selection_bar(ui, bar, "subject-selection", &caption, &actions, palette)?;
        // Only a click copies the selection.
        let ids = self.selection.ids().to_vec();
        match index {
            0 => {
                // The submenu that scrolls, open above the button (it keeps
                // to the screen).
                let first = *ids.first()?;
                self.move_menu(ui.ctx(), catalog, first, button.left_top());
                None
            }
            1 => Some(LibraryIntent::Delete(ids)),
            _ => {
                self.selection.clear();
                None
            }
        }
    }

    /// "Move to subject…": a new subject and every other subject `id` (or
    /// the selection it is in) can move to, at `at`: the stack menu's own
    /// submenu, open, so a long library scrolls in it.
    fn move_menu(&mut self, ctx: &egui::Context, catalog: &Catalog, id: NodeId, at: Pos2) {
        let targets = self.selection.targets(id);
        let mut entries: Vec<MenuEntry> =
            menu::stack_menu(catalog, &targets, menu::StackFlags::default())
                .into_iter()
                .filter(|e| matches!(e, MenuEntry::Sub { .. } | MenuEntry::Caption(_)))
                .collect();
        let sub = entries
            .iter()
            .position(|e| matches!(e, MenuEntry::Sub { .. }));
        if entries.is_empty() {
            return;
        }
        if let Some(MenuEntry::Sub { label, .. }) = sub.and_then(|i| entries.get_mut(i)) {
            *label = "Move to".into();
        }
        let mut open = ContextMenu::new(ctx, at, entries);
        open.open_sub = sub;
        self.context = Some(open);
    }
    /// Offscreen look checks: the first stack's "Move to subject…" menu,
    /// with its lineage open. False until a row has been painted.
    pub(crate) fn launch_move(&mut self, ctx: &egui::Context, catalog: &Catalog) -> bool {
        let Some((id, row)) = self.first_row else {
            return false;
        };
        self.open = Some(id);
        // Under the lineage's button, where a click opens it.
        let at = Pos2::new(row.right() - 200.0, row.bottom() + 4.0 + 24.0 + 28.0 + 22.0);
        self.move_menu(ctx, catalog, id, at);
        true
    }
    /// Offscreen look checks: open the first stack row's menu (with its
    /// first submenu when `sub`), or select the first `count` stacks.
    pub(crate) fn launch_menu(
        &mut self,
        ctx: &egui::Context,
        catalog: &Catalog,
        sub: bool,
    ) -> bool {
        let Some((id, rect)) = self.first_row else {
            return false;
        };
        let targets = self.selection.targets(id);
        let mut open = ContextMenu::new(
            ctx,
            rect.center(),
            menu::stack_menu(catalog, &targets, menu::StackFlags::default()),
        );
        if sub {
            open.open_sub = open
                .entries
                .iter()
                .position(|e| matches!(e, MenuEntry::Sub { .. }));
        }
        self.context = Some(open);
        true
    }
    pub(crate) fn launch_select(&mut self, count: usize) -> bool {
        let Some(model) = &self.model else {
            return false;
        };
        let ids: Vec<NodeId> = model
            .order(self.order)
            .into_iter()
            .take(count)
            .map(|i| model.stacks[i].id)
            .collect();
        self.selection.set(&ids);
        !ids.is_empty()
    }
    /// The open menu's entries (tests).
    pub(crate) fn menu_entries(&self) -> Option<&[MenuEntry]> {
        self.context.as_ref().map(|c| c.entries.as_slice())
    }

    fn left_column(
        &mut self,
        ui: &mut Ui,
        left: Rect,
        model: &SubjectModel,
        previews: &mut LibraryPreviews,
        palette: &LibraryPalette,
    ) -> Option<LibraryIntent> {
        let painter = ui.painter().clone();
        painter.rect_filled(left, CornerRadius::ZERO, palette.panel);
        paint::vline(
            &painter,
            left.right() - 1.0,
            left.top()..=left.bottom(),
            palette.line,
        );
        let x0 = left.left() + 22.0;
        let x1 = left.right() - 23.0;
        let mut intent = None;
        let back = paint::caps(
            &painter,
            Pos2::new(x0, left.top() + 16.0),
            Align2::LEFT_TOP,
            "‹ Library",
            10.5,
            palette.ink_2,
        );
        if ui
            .interact(
                back.expand(4.0),
                ui.id().with("subject-back"),
                Sense::click(),
            )
            .clicked()
        {
            intent = Some(LibraryIntent::Back);
        }
        let hero = Rect::from_min_size(Pos2::new(x0, left.top() + 42.0), Vec2::new(x1 - x0, 304.0));
        painter.rect_filled(hero, CornerRadius::ZERO, palette.raised);
        let hero_response = ui.interact(hero, ui.id().with("subject-hero"), Sense::click());
        if hero_response.secondary_clicked() {
            self.row_input = Some(RowInput::SubjectMenu(
                hero_response
                    .interact_pointer_pos()
                    .unwrap_or_else(|| hero.center()),
            ));
        }
        // The chosen picture, else the newest stacks' renders, and only then
        // a source frame (as the Library's card: a capture's first plane is
        // usually far out of focus).
        let newest = model.order(StackOrder::Newest);
        let stacked = |source: bool| {
            newest.iter().flat_map(move |&i| {
                model.stacks[i]
                    .pictures
                    .iter()
                    .filter(move |(_, is_source)| *is_source == source)
                    .cloned()
            })
        };
        let picture = model
            .meta
            .hero
            .iter()
            .map(|hero| (hero.clone(), false))
            .chain(stacked(false))
            .chain(stacked(true))
            .find(|(path, source)| !previews.failed(path, *source, crate::library_previews::SIDE));
        if let Some((path, source)) = &picture
            && let Some(texture) = previews.file(path, *source)
        {
            LibraryPreviews::paint_fit(&painter, hero, &texture);
        }
        let mut y = hero.bottom() + 14.0;
        if let Some(draft) = self.editing.as_mut() {
            let (save, cancel) = editor(
                ui,
                Rect::from_min_max(Pos2::new(x0, y), Pos2::new(x1, left.bottom() - 60.0)),
                draft,
                palette,
            );
            if cancel {
                self.editing = None;
            } else if save {
                match draft.edit() {
                    Ok((name, edit)) => {
                        intent = intent.or(Some(LibraryIntent::EditSubject {
                            id: model.key.subject,
                            name,
                            edit,
                        }));
                        self.editing = None;
                    }
                    Err(error) => draft.error = Some(error),
                }
            }
        } else {
            let name = paint::text(
                &painter,
                Pos2::new(x0, y + 16.0),
                Align2::LEFT_CENTER,
                &model.name,
                26.0,
                palette.ink,
                Some(x1 - x0 - 140.0),
            );
            if let Some(collection) = &model.collection {
                paint::text(
                    &painter,
                    Pos2::new(name.right() + 10.0, y + 18.0),
                    Align2::LEFT_CENTER,
                    collection,
                    12.0,
                    palette.ink_2,
                    Some((x1 - name.right() - 90.0).max(20.0)),
                );
            }
            let edit = Rect::from_min_size(Pos2::new(x1 - 52.0, y + 5.0), Vec2::new(52.0, 22.0));
            let response = paint::button(
                ui,
                edit,
                "subject-edit",
                "Edit",
                None,
                ButtonStyle::Quiet,
                palette,
            );
            paint::glyph(
                &painter,
                Pos2::new(edit.left() - 2.0, edit.center().y),
                Glyph::Note,
                palette.ink_2,
            );
            if response.clicked() {
                self.editing = Some(Draft::of(model));
            }
            y += 40.0;
            if !model.notes.trim().is_empty() {
                y += paint::paragraph(
                    &painter,
                    Pos2::new(x0, y),
                    model.notes.trim(),
                    13.0,
                    palette.ink_2,
                    x1 - x0,
                    5,
                ) + 12.0;
            }
            y = optics_card(ui, &painter, x0, x1, y, model, palette, &mut self.editing);
            y = disk_card(&painter, x0, x1, y, model, palette);
            let _ = y;
        }
        let bottom = left.bottom() - 16.0 - 28.0;
        let add_label = "Add folders…";
        let add_width = paint::button_width(&painter, add_label, false, false);
        let add = Rect::from_min_size(
            Pos2::new(x1 - add_width, bottom),
            Vec2::new(add_width, 28.0),
        );
        let new = Rect::from_min_max(
            Pos2::new(x0, bottom),
            Pos2::new(add.left() - 8.0, bottom + 28.0),
        );
        let subject = Some(model.key.subject);
        if paint::button(
            ui,
            new,
            "subject-new-stack",
            "New stack of this subject",
            Some(Icon::Camera),
            ButtonStyle::Primary,
            palette,
        )
        .clicked()
        {
            intent = intent.or(Some(LibraryIntent::NewStackFromCamera {
                collection: None,
                subject,
            }));
        }
        if paint::button(
            ui,
            add,
            "subject-add-folders",
            add_label,
            None,
            ButtonStyle::Outline,
            palette,
        )
        .clicked()
        {
            intent = intent.or(Some(LibraryIntent::PickFolders {
                collection: None,
                subject,
            }));
        }
        intent
    }
    #[allow(clippy::too_many_arguments)]
    fn right_column(
        &mut self,
        ui: &mut Ui,
        right: Rect,
        model: &SubjectModel,
        catalog: &Catalog,
        previews: &mut LibraryPreviews,
        palette: &LibraryPalette,
        rig: Option<&RigCapture>,
        sources: &HashMap<NodeId, SourcesState>,
        (signatures, queue, records): RightColumnFacts<'_>,
    ) -> Option<LibraryIntent> {
        let painter = ui.painter().clone();
        let x0 = right.left() + 26.0;
        let x1 = right.right() - 26.0;
        let top = right.top() + 18.0;
        let caption = paint::caps(
            &painter,
            Pos2::new(x0, top + 12.0),
            Align2::LEFT_CENTER,
            "Stacks",
            10.5,
            palette.ink_2,
        );
        paint::text(
            &painter,
            Pos2::new(caption.right() + 8.0, top + 12.0),
            Align2::LEFT_CENTER,
            &model.stacks.len().to_string(),
            12.5,
            palette.ink_2,
            None,
        );
        let labels = ["Newest first", "By name"];
        let width: f32 = labels
            .iter()
            .map(|l| {
                paint::galley(&painter, l, 12.0, Color32::WHITE, None)
                    .size()
                    .x
                    + 20.0
            })
            .sum();
        let selected = usize::from(self.order == StackOrder::Name);
        let (_, clicked) = paint::segments(
            ui,
            Pos2::new(x1 - width, top),
            "subject-order",
            &labels,
            selected,
            palette,
        );
        if let Some(index) = clicked {
            self.order = if index == 0 {
                StackOrder::Newest
            } else {
                StackOrder::Name
            };
        }
        let order = model.order(self.order);
        let content_height = order
            .iter()
            .map(|&i| {
                if self.open == Some(model.stacks[i].id) {
                    ROW + LINEAGE
                } else {
                    ROW
                }
            })
            .sum::<f32>()
            + 70.0
            + if order.is_empty() { EMPTY } else { 0.0 }
            + model.journal.len() as f32 * JOURNAL_ROW
            + 20.0;
        let body = Rect::from_min_max(Pos2::new(x0, top + 38.0), Pos2::new(x1, right.bottom()));
        self.first_row = None;
        let mut intent = None;
        let mut painted = 0;
        let now = timestamp();
        let history_root = catalog.history_root();
        ui.scope_builder(egui::UiBuilder::new().max_rect(body), |ui| {
            egui::ScrollArea::vertical()
                .id_salt("subject-stacks")
                .auto_shrink([false, false])
                .show_viewport(ui, |ui, viewport| {
                    ui.set_height(content_height);
                    let origin = ui.min_rect().min;
                    // The scroll bar keeps its own gutter.
                    let width = body.width() - 10.0;
                    let mut y = 0.0;
                    for &index in &order {
                        let stack = &model.stacks[index];
                        let open = self.open == Some(stack.id);
                        let height = if open { ROW + LINEAGE } else { ROW };
                        // Only rows in view are laid out.
                        if y + height >= viewport.min.y && y <= viewport.max.y {
                            let rect = Rect::from_min_size(
                                origin + Vec2::new(0.0, y),
                                Vec2::new(width, height),
                            );
                            let capturing = rig.is_some_and(|r| r.stack == Some(stack.id));
                            let moved = matches!(
                                sources.get(&stack.id),
                                Some(SourcesState::Missing | SourcesState::Partial { .. })
                            );
                            let signature =
                                signatures.and_then(|s| s.get(&stack.id)).map(Vec::as_slice);
                            let found = self.stack_row(
                                ui,
                                rect,
                                stack,
                                previews,
                                palette,
                                capturing,
                                moved,
                                (signature, queue),
                                now,
                            );
                            intent = intent.take().or(found);
                            if open {
                                let lineage = Rect::from_min_max(
                                    Pos2::new(rect.left(), rect.top() + ROW),
                                    rect.max,
                                );
                                let found = self.lineage(
                                    ui,
                                    lineage,
                                    stack,
                                    previews,
                                    palette,
                                    (history_root.as_deref(), records),
                                    now,
                                );
                                intent = intent.take().or(found);
                            }
                            painted += 1;
                        }
                        y += height;
                    }
                    if order.is_empty() {
                        // A new, empty subject says how stacks come to it.
                        let painter = ui.painter();
                        let at = |dy: f32| Pos2::new(origin.x, origin.y + y + dy);
                        paint::text(
                            painter,
                            at(28.0),
                            Align2::LEFT_CENTER,
                            "No stacks yet",
                            15.0,
                            palette.ink,
                            None,
                        );
                        paint::text(
                            painter,
                            at(54.0),
                            Align2::LEFT_CENTER,
                            "Move stacks here from another subject: click a stack there and \
                             choose Move to subject…, or right-click it.",
                            12.5,
                            palette.ink_2,
                            Some(width),
                        );
                        paint::text(
                            painter,
                            at(74.0),
                            Align2::LEFT_CENTER,
                            "Or capture a new stack of it (N), or drop folders of photographs here.",
                            12.5,
                            palette.ink_2,
                            Some(width),
                        );
                        y += EMPTY;
                    }
                    paint::hline(
                        ui.painter(),
                        origin.x..=origin.x + width,
                        origin.y + y,
                        palette.line,
                    );
                    y += 26.0;
                    let caption = paint::caps(
                        ui.painter(),
                        Pos2::new(origin.x, origin.y + y),
                        Align2::LEFT_CENTER,
                        "Journal",
                        10.5,
                        palette.ink_2,
                    );
                    paint::text(
                        ui.painter(),
                        Pos2::new(caption.right() + 10.0, origin.y + y),
                        Align2::LEFT_CENTER,
                        "what was done, and with which settings",
                        12.5,
                        palette.ink_2,
                        None,
                    );
                    y += 20.0;
                    paint::hline(
                        ui.painter(),
                        origin.x..=origin.x + width,
                        origin.y + y,
                        palette.line,
                    );
                    for line in &model.journal {
                        if y + JOURNAL_ROW >= viewport.min.y && y <= viewport.max.y {
                            let row = Rect::from_min_size(
                                origin + Vec2::new(0.0, y),
                                Vec2::new(width, JOURNAL_ROW),
                            );
                            paint::text(
                                ui.painter(),
                                Pos2::new(row.left(), row.center().y),
                                Align2::LEFT_CENTER,
                                &paint::moment(line.at, now),
                                12.0,
                                palette.ink_3,
                                Some(104.0),
                            );
                            paint::mark(
                                ui.painter(),
                                Pos2::new(row.left() + 124.0, row.center().y),
                                line.mark,
                                palette,
                            );
                            paint::text(
                                ui.painter(),
                                Pos2::new(row.left() + 140.0, row.center().y),
                                Align2::LEFT_CENTER,
                                &line.text,
                                12.5,
                                palette.ink,
                                Some(width - 140.0),
                            );
                            paint::hline(
                                ui.painter(),
                                row.left()..=row.right(),
                                row.bottom() - 1.0,
                                palette.line,
                            );
                        }
                        y += JOURNAL_ROW;
                    }
                });
        });
        self.stats.rows_painted = painted;
        intent
    }

    #[allow(clippy::too_many_arguments)]
    fn stack_row(
        &mut self,
        ui: &mut Ui,
        rect: Rect,
        stack: &StackRow,
        previews: &mut LibraryPreviews,
        palette: &LibraryPalette,
        capturing: bool,
        moved: bool,
        (signature, queue): (Option<&[f32]>, QueueView<'_>),
        now: u64,
    ) -> Option<LibraryIntent> {
        let row = Rect::from_min_size(rect.min, Vec2::new(rect.width(), ROW));
        let response = ui.interact(row, ui.id().with(("subject-row", stack.id)), Sense::click());
        let painter = ui.painter().clone();
        let marked = self.selection.contains(stack.id);
        if self.first_row.is_none() {
            self.first_row = Some((stack.id, row));
        }
        if response.hovered() || marked {
            painter.rect_filled(row, CornerRadius::ZERO, palette.raised);
        }
        if marked {
            painter.rect_filled(
                Rect::from_min_size(row.min, Vec2::new(2.0, row.height())),
                CornerRadius::ZERO,
                palette.accent,
            );
        }
        paint::hline(&painter, row.left()..=row.right(), row.top(), palette.line);
        let thumb = Rect::from_min_size(row.min + Vec2::new(0.0, 14.0), Vec2::new(132.0, 88.0));
        painter.rect_filled(thumb, CornerRadius::ZERO, palette.raised);
        if let Some(texture) = previews.first_tile(&stack.pictures, TILE_SIDE, stack.id) {
            LibraryPreviews::paint_fit(&painter, thumb, &texture);
        }
        if marked {
            paint::outline(&painter, thumb, 1.5, palette.accent);
            menu::tick(&painter, thumb.min, palette);
        }
        let button_rect = Rect::from_min_size(
            Pos2::new(row.right() - 112.0, row.center().y - 14.0),
            Vec2::new(112.0, 28.0),
        );
        // Stack (or Stack next while another renders) left of Open.
        let stack_rect = button_rect.translate(Vec2::new(-(112.0 + 8.0), 0.0));
        let size_right = stack_rect.left() - 18.0;
        let spark = Rect::from_min_size(
            Pos2::new(size_right - 118.0 - 18.0 - 230.0, row.center().y - 23.0),
            Vec2::new(230.0, 46.0),
        );
        let info_left = thumb.right() + 18.0;
        let info_width = (spark.left() - 18.0 - info_left).max(40.0);
        paint::text(
            &painter,
            Pos2::new(info_left, row.top() + 30.0),
            Align2::LEFT_CENTER,
            &stack.name,
            15.0,
            palette.ink,
            Some(info_width),
        );
        let mut facts = Vec::new();
        let day = paint::day(stack.last, now);
        if !day.is_empty() {
            facts.push(day);
        }
        facts.push(paint::plural(stack.planes, "plane", "planes"));
        facts.push(paint::plural(stack.renders.len(), "render", "renders"));
        paint::text(
            &painter,
            Pos2::new(info_left, row.top() + 50.0),
            Align2::LEFT_CENTER,
            &facts.join(" · "),
            12.5,
            palette.ink_2,
            Some(info_width),
        );
        life_line(
            &painter,
            Pos2::new(info_left, row.top() + 78.0),
            &stack.life,
            capturing,
            palette,
            info_width,
        );
        self.spark(&painter, spark, stack.id, signature, palette);
        paint::text(
            &painter,
            Pos2::new(size_right, row.center().y - 9.0),
            Align2::RIGHT_CENTER,
            &paint::bytes(stack.bytes),
            15.0,
            palette.ink,
            None,
        );
        let mut intent = None;
        if moved {
            let link = paint::text(
                &painter,
                Pos2::new(size_right, row.center().y + 11.0),
                Align2::RIGHT_CENTER,
                "locate sources…",
                12.0,
                palette.bad,
                None,
            );
            if ui
                .interact(
                    link.expand(3.0),
                    ui.id().with(("subject-locate", stack.id)),
                    Sense::click(),
                )
                .clicked()
            {
                intent = Some(LibraryIntent::Locate(stack.id));
            }
        } else {
            paint::text(
                &painter,
                Pos2::new(size_right, row.center().y + 11.0),
                Align2::RIGHT_CENTER,
                "sources",
                12.0,
                palette.ink_3,
                None,
            );
        }
        if !capturing {
            let state = if queue.running == Some(stack.id) {
                Some("Stacking")
            } else if queue.waiting.contains(&stack.id) {
                Some("Queued")
            } else {
                None
            };
            match state {
                Some(words) => {
                    paint::caps(
                        &painter,
                        stack_rect.center(),
                        Align2::CENTER_CENTER,
                        words,
                        10.5,
                        palette.ink_3,
                    );
                }
                None => {
                    let label = if queue.busy { "Stack next" } else { "Stack" };
                    let button = paint::button(
                        ui,
                        stack_rect,
                        ("subject-stack", stack.id),
                        label,
                        None,
                        ButtonStyle::Outline,
                        palette,
                    )
                    .on_hover_text(if queue.busy {
                        "Stack with the saved recipe when the stack rendering now ends"
                    } else {
                        "Stack with the saved recipe now"
                    });
                    if button.clicked() {
                        intent = Some(LibraryIntent::QueueStack(stack.id));
                    }
                }
            }
        }
        let (label, action) = if capturing {
            ("Open capture", LibraryIntent::OpenCapture)
        } else {
            ("Open", LibraryIntent::OpenStack(stack.id))
        };
        if paint::button(
            ui,
            button_rect,
            ("subject-open", stack.id),
            label,
            None,
            ButtonStyle::Outline,
            palette,
        )
        .clicked()
        {
            intent = intent.or(Some(action));
        }
        let modifiers = ui.input(|i| i.modifiers);
        if response.secondary_clicked() {
            self.row_input = Some(RowInput::Menu(
                stack.id,
                response
                    .interact_pointer_pos()
                    .unwrap_or_else(|| row.center()),
            ));
        } else if response.clicked() && intent.is_none() && (modifiers.command || modifiers.shift) {
            self.row_input = Some(RowInput::Select(stack.id, modifiers));
            return None;
        } else if response.clicked() && intent.is_none() && !self.swallow_click {
            self.open = if self.open == Some(stack.id) {
                None
            } else {
                Some(stack.id)
            };
            self.focus_render = None;
            self.focus_version = None;
        }
        if response.double_clicked() || response.triple_clicked() {
            intent = intent.or(Some(LibraryIntent::OpenStack(stack.id)));
        }
        intent
    }

    /// The depth signature (`paint::spark`), cached per stack.
    fn spark(
        &mut self,
        painter: &egui::Painter,
        rect: Rect,
        stack: NodeId,
        series: Option<&[f32]>,
        palette: &LibraryPalette,
    ) {
        if paint::spark(painter, rect, &mut self.sparks, stack, series, palette) {
            self.stats.spark_builds += 1;
        }
    }

    #[allow(clippy::too_many_arguments)]
    fn lineage(
        &mut self,
        ui: &mut Ui,
        rect: Rect,
        stack: &StackRow,
        previews: &mut LibraryPreviews,
        palette: &LibraryPalette,
        (history_root, records): (
            Option<&Path>,
            Option<&crate::depth_signature::DepthSignatures>,
        ),
        now: u64,
    ) -> Option<LibraryIntent> {
        let painter = ui.painter().clone();
        let mut intent = None;
        let top = rect.top() + 4.0;
        let mut x = rect.left() + 150.0;
        let actions_width = 200.0;
        let limit = rect.right() - actions_width - 14.0;
        let focus = self
            .focus_render
            .clone()
            .filter(|f| stack.renders.iter().any(|r| &r.directory == f))
            .or_else(|| {
                stack
                    .renders
                    .iter()
                    .rev()
                    .find(|r| r.state == RunState::Saved)
                    .or(stack.renders.last())
                    .map(|r| r.directory.clone())
            });
        let item = |ui: &mut Ui,
                    at: Pos2,
                    id: (&str, &str),
                    texture: Option<TextureHandle>,
                    title: &str,
                    small: &str,
                    on: bool| {
            let picture = Rect::from_min_size(at, Vec2::new(104.0, 68.0));
            let whole = Rect::from_min_size(at, Vec2::new(104.0, 104.0));
            let response =
                ui.interact(whole, ui.id().with(("subject-lineage", id)), Sense::click());
            let painter = ui.painter();
            painter.rect_filled(picture, CornerRadius::ZERO, palette.raised);
            if let Some(texture) = &texture {
                LibraryPreviews::paint_fit(painter, picture, texture);
            }
            if on {
                paint::outline(painter, picture, 1.5, palette.accent);
            } else if response.hovered() {
                paint::outline(painter, picture, 1.0, palette.ink_3);
            }
            paint::text(
                painter,
                Pos2::new(at.x, picture.bottom() + 5.0),
                Align2::LEFT_TOP,
                title,
                12.0,
                palette.ink,
                Some(104.0),
            );
            paint::text(
                painter,
                Pos2::new(at.x, picture.bottom() + 21.0),
                Align2::LEFT_TOP,
                small,
                11.0,
                palette.ink_3,
                Some(104.0),
            );
            response
        };
        // Renders: the newest that fit, oldest of them first.
        paint::caps(
            &painter,
            Pos2::new(x, top),
            Align2::LEFT_TOP,
            "Renders",
            10.5,
            palette.ink_3,
        );
        let fit = (((limit - x) * 0.45 + 8.0) / 112.0).floor().max(1.0) as usize;
        let shown: Vec<&RenderItem> = stack
            .renders
            .iter()
            .rev()
            .take(fit.min(4))
            .collect::<Vec<_>>()
            .into_iter()
            .rev()
            .collect();
        let group = stack.id ^ 0x5bd1_e995;
        for render in &shown {
            let texture = (render.state == RunState::Saved)
                .then(|| previews.tile(&render.output, false, TILE_SIDE, group))
                .flatten();
            let small = match render.state {
                RunState::Saved => render.label.clone(),
                RunState::Stacking => "stacking…".into(),
                RunState::Failed => "failed".into(),
                RunState::Cancelled => "cancelled".into(),
                RunState::Interrupted => "interrupted".into(),
                RunState::Unknown => "unknown".into(),
            };
            let on = focus.as_ref() == Some(&render.directory);
            let key = render.directory.to_string_lossy();
            let response = item(
                ui,
                Pos2::new(x, top + 22.0),
                ("render", &key),
                texture,
                &format!("Render {}", render.number),
                &small,
                on,
            );
            // X1: the render's checks, kept with it: a mark on its picture
            // and the rows on hover.
            let record = records.and_then(|r| r.record(&render.directory));
            let response = match record {
                Some(record) => {
                    record_mark(
                        &painter,
                        Rect::from_min_size(Pos2::new(x, top + 22.0), Vec2::new(104.0, 68.0)),
                        record,
                        palette,
                    );
                    response.on_hover_ui(|ui| record_rows(ui, record, palette))
                }
                None => response,
            };
            if response.clicked() {
                self.focus_render = Some(render.directory.clone());
                self.focus_version = None;
            }
            if response.double_clicked() || response.triple_clicked() {
                intent = Some(LibraryIntent::OpenRender {
                    stack: stack.id,
                    run: render.directory.clone(),
                });
            }
            x += 112.0;
        }
        if stack.renders.len() > shown.len() {
            paint::text(
                &painter,
                Pos2::new(x, top + 56.0),
                Align2::LEFT_CENTER,
                &format!("+{} older", stack.renders.len() - shown.len()),
                11.5,
                palette.ink_3,
                None,
            );
            x += 60.0;
        }
        let focused = focus
            .as_ref()
            .and_then(|f| stack.renders.iter().find(|r| &r.directory == f));
        if let Some(render) = focused {
            x += 8.0;
            paint::glyph(
                &painter,
                Pos2::new(x + 20.0, top + 56.0),
                Glyph::Arrow,
                palette.ink_3,
            );
            x += 50.0;
            paint::caps(
                &painter,
                Pos2::new(x, top),
                Align2::LEFT_TOP,
                &format!("Versions of render {}", render.number),
                10.5,
                palette.ink_3,
            );
            let version_focus = self
                .focus_version
                .clone()
                .filter(|id| render.versions.iter().any(|v| &v.version.id == id))
                .or_else(|| render.versions.last().map(|v| v.version.id.clone()));
            if render.versions.is_empty() {
                paint::text(
                    &painter,
                    Pos2::new(x, top + 56.0),
                    Align2::LEFT_CENTER,
                    "None developed yet",
                    12.0,
                    palette.ink_3,
                    None,
                );
                x += 150.0;
            }
            for item_version in render
                .versions
                .iter()
                .rev()
                .take(3)
                .collect::<Vec<_>>()
                .into_iter()
                .rev()
            {
                if x + 104.0 > limit {
                    break;
                }
                let (texture, _) = previews.version(history_root, &item_version.version);
                let on = version_focus.as_deref() == Some(item_version.version.id.as_str());
                let response = item(
                    ui,
                    Pos2::new(x, top + 22.0),
                    ("version", &item_version.version.id),
                    texture,
                    &item_version.version.name,
                    &paint::day(item_version.version.created, now),
                    on,
                );
                if response.clicked() {
                    self.focus_version = Some(item_version.version.id.clone());
                }
                if response.double_clicked() || response.triple_clicked() {
                    intent = Some(LibraryIntent::OpenVersion(item_version.version.id.clone()));
                }
                x += 112.0;
            }
            let version =
                version_focus.and_then(|id| render.versions.iter().find(|v| v.version.id == id));
            if let Some(version) = version
                && x + 160.0 < limit
            {
                x += 8.0;
                paint::glyph(
                    &painter,
                    Pos2::new(x + 20.0, top + 56.0),
                    Glyph::Arrow,
                    palette.ink_3,
                );
                x += 50.0;
                paint::caps(
                    &painter,
                    Pos2::new(x, top),
                    Align2::LEFT_TOP,
                    "Exports",
                    10.5,
                    palette.ink_3,
                );
                if version.exports.is_empty() {
                    paint::text(
                        &painter,
                        Pos2::new(x, top + 56.0),
                        Align2::LEFT_CENTER,
                        "Not exported yet",
                        12.0,
                        palette.ink_3,
                        None,
                    );
                }
                for export in version.exports.iter().rev().take(3) {
                    if x + 104.0 > limit {
                        break;
                    }
                    // No AVIF decoder is linked: an AVIF export shows the
                    // version it was made from (U9: blank tiles, and both of
                    // the owner's ticked presets write AVIF).
                    let avif = export
                        .path
                        .extension()
                        .is_some_and(|e| e.eq_ignore_ascii_case("avif"));
                    let texture = if avif {
                        previews.version(history_root, &version.version).0
                    } else {
                        previews.tile(&export.path, false, TILE_SIDE, group)
                    };
                    let key = export.path.to_string_lossy();
                    let small = format!("{} · {}", export.detail, paint::day(export.created, now));
                    if item(
                        ui,
                        Pos2::new(x, top + 22.0),
                        ("export", &key),
                        texture,
                        &export.name,
                        &small,
                        false,
                    )
                    .clicked()
                    {
                        intent = Some(LibraryIntent::RevealPath(export.path.clone()));
                    }
                    x += 112.0;
                }
            }
        }
        // Actions; "Trim sources" is not built (decision D9).
        let actions = Rect::from_min_size(
            Pos2::new(rect.right() - actions_width, top + 24.0),
            Vec2::new(actions_width, 22.0),
        );
        if paint::button(
            ui,
            actions,
            ("subject-shoot-again", stack.id),
            "Shoot again with these settings",
            None,
            ButtonStyle::Outline,
            palette,
        )
        .clicked()
        {
            intent = Some(LibraryIntent::ShootAgain(stack.id));
        }
        // Moving a stack to another subject, said on the stack itself (owner
        // feedback, 2026-11-22); the right-click menu offers the same.
        let move_to = actions.translate(Vec2::new(0.0, 28.0));
        if paint::button(
            ui,
            move_to,
            ("subject-move", stack.id),
            "Move to subject…",
            None,
            ButtonStyle::Outline,
            palette,
        )
        .clicked()
        {
            self.row_input = Some(RowInput::MoveMenu(stack.id, move_to));
        }
        let reveal = actions.translate(Vec2::new(0.0, 56.0));
        if paint::button(
            ui,
            reveal,
            ("subject-reveal", stack.id),
            "Reveal folder",
            None,
            ButtonStyle::Quiet,
            palette,
        )
        .clicked()
        {
            intent = Some(LibraryIntent::RevealPath(stack.source.clone()));
        }
        intent
    }
}

/// X1: a render's kept checks on its picture's corner: a square plate with
/// the warning mark and the count needing a look, or the fine mark.
fn record_mark(
    painter: &egui::Painter,
    picture: Rect,
    record: &crate::run_record::RunRecord,
    palette: &LibraryPalette,
) {
    if record.marked() == 0 {
        return;
    }
    let looks = record.looks().count();
    let label = if looks > 0 {
        looks.to_string()
    } else {
        String::new()
    };
    let width = if looks > 0 { 30.0 } else { 16.0 };
    let plate = Rect::from_min_size(
        Pos2::new(picture.right() - width, picture.top()),
        Vec2::new(width, 16.0),
    );
    painter.rect_filled(plate, CornerRadius::ZERO, palette.plate);
    let center = Pos2::new(plate.left() + 8.0, plate.center().y);
    paint::mark(
        painter,
        center,
        if looks > 0 { Mark::Warn } else { Mark::Ok },
        palette,
    );
    if looks > 0 {
        paint::text(
            painter,
            Pos2::new(plate.left() + 15.0, plate.center().y),
            Align2::LEFT_CENTER,
            &label,
            10.5,
            palette.plate_ink,
            None,
        );
    }
}

/// X1: every kept row of a render, ruled, as the Stack station's Checks
/// words them.
fn record_rows(ui: &mut Ui, record: &crate::run_record::RunRecord, palette: &LibraryPalette) {
    use crate::run_record::RowMark;
    ui.set_max_width(420.0);
    if let Some(tally) = record.tally() {
        ui.label(
            egui::RichText::new(tally)
                .size(12.0)
                .strong()
                .color(palette.ink),
        );
    }
    for row in &record.rows {
        let (mark, color) = match row.mark {
            RowMark::Look => ("\u{25b2} ", palette.warn),
            RowMark::Failed => ("\u{25c6} ", palette.bad),
            RowMark::Fine => ("\u{25cf} ", palette.ok),
            RowMark::Fact => ("\u{2013} ", palette.ink_3),
        };
        ui.separator();
        ui.horizontal_wrapped(|ui| {
            ui.spacing_mut().item_spacing.x = 0.0;
            ui.label(egui::RichText::new(mark).size(11.0).color(color));
            ui.label(
                egui::RichText::new(&row.title)
                    .size(11.5)
                    .color(palette.ink),
            );
        });
        ui.label(
            egui::RichText::new(&row.fact)
                .size(11.0)
                .color(palette.ink_3),
        );
    }
}

fn life_line(
    painter: &egui::Painter,
    at: Pos2,
    life: &StackLifecycle,
    capturing: bool,
    palette: &LibraryPalette,
    width: f32,
) {
    let next = life.next_step();
    let steps = [
        (
            life.captured,
            "Captured",
            if capturing { "Capturing" } else { "Capture" },
        ),
        (life.stacked, "Stacked", "Stack"),
        (life.developed, "Developed", "Develop"),
        (life.exported, "Exported", "Export"),
    ];
    let current = match next {
        crate::workspace_history::NextStep::Stack | crate::workspace_history::NextStep::Wait => {
            Some(1)
        }
        crate::workspace_history::NextStep::Develop => Some(2),
        crate::workspace_history::NextStep::Export => Some(3),
        _ => None,
    };
    let mut x = at.x;
    for (index, (state, done, todo)) in steps.into_iter().enumerate() {
        if x > at.x + width - 40.0 {
            break;
        }
        if index > 0 {
            paint::hline(painter, x..=x + 14.0, at.y, palette.line_2);
            x += 21.0;
        }
        let (mark, label, ink) = if capturing && index == 0 {
            (Mark::Run, todo.to_owned(), palette.ink)
        } else {
            match state {
                StepState::Done => (Mark::Ok, done.to_owned(), palette.ink_2),
                StepState::NeedsLook => {
                    (Mark::Warn, format!("{done} · needs a look"), palette.ink_2)
                }
                StepState::Running => (
                    Mark::Run,
                    format!("{todo}ing").replace("eing", "ing"),
                    palette.ink,
                ),
                StepState::NotYet if current == Some(index) => {
                    (Mark::Run, format!("{todo} next"), palette.ink)
                }
                StepState::NotYet => (Mark::Idle, todo.to_owned(), palette.ink_3),
            }
        };
        paint::mark(painter, Pos2::new(x + 3.5, at.y), mark, palette);
        x = paint::text(
            painter,
            Pos2::new(x + 13.0, at.y),
            Align2::LEFT_CENTER,
            &label,
            12.0,
            ink,
            None,
        )
        .right()
            + 7.0;
    }
}

#[allow(clippy::too_many_arguments)]
fn optics_card(
    ui: &mut Ui,
    painter: &egui::Painter,
    x0: f32,
    x1: f32,
    mut y: f32,
    model: &SubjectModel,
    palette: &LibraryPalette,
    editing: &mut Option<Draft>,
) -> f32 {
    paint::hline(painter, x0..=x1, y, palette.line);
    y += 12.0;
    paint::caps(
        painter,
        Pos2::new(x0, y),
        Align2::LEFT_TOP,
        "Optics and scale",
        10.5,
        palette.ink_3,
    );
    y += 24.0;
    let optics = model.meta.optics.clone().unwrap_or_default();
    let mut rows: Vec<(&str, String)> = Vec::new();
    if !optics.camera.is_empty() {
        rows.push(("Camera", optics.camera.clone()));
    }
    if !optics.lens.is_empty() {
        rows.push(("Lens", optics.lens.clone()));
    }
    match &model.meta.scale {
        Some(scale) => {
            if let ScaleSource::Entered { magnification, .. } = &scale.source {
                rows.push(("Magnification", format!("{magnification} : 1, entered")));
            }
            rows.push(("Scale", format!("1 px = {:.2} µm", scale.um_per_px)));
        }
        None => rows.push(("Scale", "not calibrated".into())),
    }
    for (label, value) in &rows {
        paint::text(
            painter,
            Pos2::new(x0, y + 8.0),
            Align2::LEFT_CENTER,
            label,
            12.5,
            palette.ink_3,
            None,
        );
        let value_rect = if *label == "Scale" && model.meta.scale.is_some() {
            let tag = paint::caps_galley(painter, "Scale bar ready", 9.5, palette.info)
                .size()
                .x
                + 10.0;
            paint::tag(
                painter,
                Pos2::new(x1 - tag, y + 8.0),
                "Scale bar ready",
                palette.info,
            );
            paint::text(
                painter,
                Pos2::new(x1 - tag - 6.0, y + 8.0),
                Align2::RIGHT_CENTER,
                value,
                12.5,
                palette.ink,
                Some(x1 - x0 - 120.0 - tag),
            )
        } else {
            paint::text(
                painter,
                Pos2::new(x1, y + 8.0),
                Align2::RIGHT_CENTER,
                value,
                12.5,
                if model.meta.scale.is_none() && *label == "Scale" {
                    palette.ink_3
                } else {
                    palette.ink
                },
                Some(x1 - x0 - 120.0),
            )
        };
        let _ = value_rect;
        y += 22.0;
    }
    if model.meta.scale.is_none() || model.meta.optics.is_none() {
        let link = paint::caps(
            painter,
            Pos2::new(x1, y + 8.0),
            Align2::RIGHT_CENTER,
            "Set optics and scale…",
            10.5,
            palette.accent,
        );
        if ui
            .interact(
                link.expand(3.0),
                ui.id().with("subject-set-optics"),
                Sense::click(),
            )
            .clicked()
        {
            *editing = Some(Draft::of(model));
        }
        y += 22.0;
    }
    y + 10.0
}

fn disk_card(
    painter: &egui::Painter,
    x0: f32,
    x1: f32,
    mut y: f32,
    model: &SubjectModel,
    palette: &LibraryPalette,
) -> f32 {
    paint::hline(painter, x0..=x1, y, palette.line);
    y += 12.0;
    paint::caps(
        painter,
        Pos2::new(x0, y),
        Align2::LEFT_TOP,
        "On disk",
        10.5,
        palette.ink_3,
    );
    y += 24.0;
    let renders: usize = model.stacks.iter().map(|s| s.renders.len()).sum();
    for (label, value) in [
        (
            "Sources",
            format!(
                "{} in {}",
                paint::bytes(model.bytes),
                paint::plural(model.stacks.len(), "stack", "stacks")
            ),
        ),
        ("Renders", paint::plural(renders, "render", "renders")),
    ] {
        paint::text(
            painter,
            Pos2::new(x0, y + 8.0),
            Align2::LEFT_CENTER,
            label,
            12.5,
            palette.ink_3,
            None,
        );
        paint::text(
            painter,
            Pos2::new(x1, y + 8.0),
            Align2::RIGHT_CENTER,
            &value,
            12.5,
            palette.ink,
            None,
        );
        y += 22.0;
    }
    y
}

/// The inline editor; returns (save, cancel).
fn editor(ui: &mut Ui, rect: Rect, draft: &mut Draft, palette: &LibraryPalette) -> (bool, bool) {
    let mut save = false;
    let mut cancel = false;
    ui.scope_builder(egui::UiBuilder::new().max_rect(rect), |ui| {
        ui.spacing_mut().item_spacing = Vec2::new(8.0, 6.0);
        let field = |ui: &mut Ui, label: &str, value: &mut String, hint: &str| {
            ui.label(
                egui::RichText::new(label.to_uppercase())
                    .size(10.5)
                    .color(palette.ink_3),
            );
            ui.add(
                egui::TextEdit::singleline(value)
                    .hint_text(hint)
                    .desired_width(rect.width()),
            );
        };
        field(ui, "Name", &mut draft.name, "What was photographed");
        ui.label(egui::RichText::new("NOTES").size(10.5).color(palette.ink_3));
        ui.add(
            egui::TextEdit::multiline(&mut draft.notes)
                .char_limit(4000)
                .desired_rows(3)
                .desired_width(rect.width()),
        );
        field(ui, "Camera", &mut draft.camera, "ILCE-7CR");
        field(
            ui,
            "Lens",
            &mut draft.lens,
            "FE 100mm F2.8 Macro GM + 2× converter",
        );
        ui.horizontal(|ui| {
            ui.label(egui::RichText::new("SCALE").size(10.5).color(palette.ink_3));
            ui.radio_value(&mut draft.entered, false, "Measured on a slide");
            ui.radio_value(&mut draft.entered, true, "Magnification and pixel pitch");
        });
        if draft.entered {
            field(ui, "Magnification", &mut draft.magnification, "2.8");
            field(ui, "Pixel pitch (µm)", &mut draft.pitch_um, "3.76");
        } else {
            field(ui, "Micrometres per pixel", &mut draft.um_per_px, "1.34");
            field(
                ui,
                "Reference",
                &mut draft.slide,
                "0.01 mm stage micrometre",
            );
        }
        if let Some(error) = &draft.error {
            ui.label(egui::RichText::new(error).color(palette.warn));
        }
        ui.horizontal(|ui| {
            save = ui.button("Save").clicked();
            cancel = ui.button("Cancel").clicked();
        });
    });
    if ui.input(|i| i.key_pressed(egui::Key::Escape)) {
        cancel = true;
    }
    (save, cancel)
}

/// Folders dropped on a subject become its stacks, one per folder.
fn drops(ui: &mut Ui, model: &SubjectModel, subject: NodeId) -> Option<LibraryIntent> {
    let dropped: Vec<PathBuf> = ui.input(|i| {
        i.raw
            .dropped_files
            .iter()
            .filter_map(|file| file.path.clone())
            .collect()
    });
    let folders: Vec<PathBuf> = dropped.into_iter().filter(|p| p.is_dir()).collect();
    (!folders.is_empty()).then(|| LibraryIntent::ImportFolders {
        collection: None,
        subject: Some(subject),
        groups: vec![ImportGroup {
            subject: model.name.clone(),
            folders,
        }],
    })
}

#[cfg(test)]
#[path = "subject-page-tests.rs"]
mod tests;
