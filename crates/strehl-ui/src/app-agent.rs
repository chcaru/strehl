//! Human and agent actions share the same workspace and undo journal.
use super::*;
#[path = "app-agent-metadata.rs"]
mod metadata;
#[path = "app-agent-history.rs"]
mod signed;
use crate::agent_interface::{
    AgentBridge, AgentCommand, AgentImage, AgentReply, IncomingRequest, PreviewTarget, Region,
};
use crate::capture_workspace::hold_measure::MeasureButton;
use crate::capture_workspace::holds::{Draft, HoldIntent};
use serde_json::{Value, json};
use std::{
    collections::BTreeMap,
    hash::{Hash, Hasher},
    sync::Arc,
};

#[derive(Default)]
pub(super) struct AgentState {
    bridge: Option<AgentBridge>,
    pub(super) starting: Option<Task<AgentBridge>>,
    pending: Vec<(IncomingRequest, Task<AgentReply>)>,
    pub revision: u64,
    fingerprint: Option<u64>,
    pub grants: BTreeMap<String, PathBuf>,
    next_grant: u64,
    grant_dialog: Option<Task<Option<PathBuf>>>,
    events: VecDeque<String>,
    /// With a photograph's history: the command that waits for its answer, and
    /// those that came after it.
    pub(super) waits: Option<signed::Waiting>,
    pub(super) held: VecDeque<IncomingRequest>,
    /// An export that waits for what stands to be shown.
    pub(super) export: Option<IncomingRequest>,
    pub(super) export_since: Option<Instant>,
    suggestions: Vec<(String, String, Option<Region>)>,
    error: Option<String>,
}

impl AgentState {
    pub(super) fn add_launch_grant(&mut self, path: PathBuf) {
        self.next_grant = self.next_grant.saturating_add(1);
        self.grants
            .insert(format!("folder-{}", self.next_grant), path);
    }
}

impl StrehlApp {
    pub(super) fn agent_start_error(&self) -> Option<&str> {
        self.agent.error.as_deref()
    }
    pub(super) fn agent_read_pending(&self) -> bool {
        !self.agent.pending.is_empty()
    }
    pub(super) fn close_agent_session(&mut self) {
        self.agent.bridge = None;
    }

    pub(super) fn start_agent_session(&mut self) {
        if self.agent.bridge.is_some() || self.agent.starting.is_some() {
            return;
        }
        let state_path = if self.headless {
            self.catalog.path.clone()
        } else {
            crate::workspace_history::default_path()
        };
        let parent = state_path
            .and_then(|p| p.parent().map(Path::to_path_buf))
            .unwrap_or_else(std::env::temp_dir)
            .join("agent-sessions");
        self.agent.starting = Some(jobs::spawn_task("strehl-agent-start", move |_| {
            AgentBridge::start(&parent)
        }));
    }

    fn sync_agent_revision(&mut self) {
        let state = json!({
            "epoch":self.epoch, "stack":self.active_stack, "selected":self.selected, "output":self.result,
            "settings":self.controls.settings, "exposure":self.controls.exposure,"gate":self.controls.gate,
            "workers":self.controls.workers, "edits":self.editor.revision,"before_preview":self.editor.before,
            "selected_region":self.editor.selected,
            "export_directory":self.export_destination_for_current(),
            "view":self.process_space.history_revision(), "projects":self.project_explorer.history_revision(),
            "running":self.job.is_some(), "opening":self.scan.is_some() || self.replay.is_some() || self.session_import.is_some()
        });
        let mut hash = std::collections::hash_map::DefaultHasher::new();
        state.to_string().hash(&mut hash);
        let fingerprint = hash.finish();
        if self.agent.fingerprint != Some(fingerprint) {
            self.agent.fingerprint = Some(fingerprint);
            self.agent.revision = self.agent.revision.wrapping_add(1);
        }
    }

    pub(super) fn poll_agent(&mut self, ctx: &egui::Context) {
        if let Some(result) = self
            .agent
            .starting
            .as_ref()
            .and_then(|task| task.receiver.try_recv().ok())
        {
            self.agent.starting = None;
            match result {
                Ok(bridge) => self.agent.bridge = Some(bridge),
                Err(error) => self.agent.error = Some(error),
            }
        }
        if let Some(path) = self.agent_session_out.as_ref()
            && let Some(bridge) = self.agent.bridge.as_ref()
        {
            match super::headless::publish_session(path, bridge.descriptor_path()) {
                Ok(()) => self.agent_session_out = None,
                Err(error) => {
                    self.agent.error = Some(format!("Publish agent session: {error:#}"));
                    self.agent.bridge = None;
                }
            }
        }
        if let Some(result) = self
            .agent
            .grant_dialog
            .as_ref()
            .and_then(|task| task.receiver.try_recv().ok())
        {
            self.agent.grant_dialog = None;
            match result {
                Ok(Some(path)) => {
                    self.agent.next_grant = self.agent.next_grant.saturating_add(1);
                    let id = format!("folder-{}", self.agent.next_grant);
                    self.agent.grants.insert(id, path);
                    self.agent.revision = self.agent.revision.wrapping_add(1);
                }
                Ok(None) => {}
                Err(error) => self.agent.error = Some(error),
            }
        }
        let mut index = 0;
        while index < self.agent.pending.len() {
            if let Ok(result) = self.agent.pending[index].1.receiver.try_recv() {
                let (request, _) = self.agent.pending.remove(index);
                request.reply(result.unwrap_or_else(AgentReply::error));
            } else if self.agent.pending[index].0.is_expired() {
                let (request, task) = self.agent.pending.remove(index);
                task.cancel();
                request.reply(AgentReply::error(
                    "The diagnostic request expired; try a smaller region.",
                ));
            } else {
                index += 1;
            }
        }
        if self.agent.bridge.is_some()
            && let Some(path) = self
                .result
                .as_ref()
                .filter(|path| Some(*path) == self.image_path.as_ref())
        {
            self.editor.open(path.clone());
        }
        self.sync_agent_revision();
        self.answer_the_waiting(ctx);
        for _ in 0..4 {
            let Some(incoming) = self.next_agent_request() else {
                break;
            };
            if let Err(error) = incoming.request.check_revision(self.agent.revision) {
                incoming.reply(AgentReply::error(error));
                continue;
            }
            if self.picker_active()
                && !incoming.request.command.is_read_only()
                && !(self.session_import.is_some()
                    && matches!(incoming.request.command, AgentCommand::CancelStack {}))
                && !(self.view_bundle_export.is_some()
                    && matches!(
                        incoming.request.command,
                        AgentCommand::CancelViewBundleExport {}
                    ))
            {
                incoming.reply(AgentReply::error(
                    "A file selection or completed-session import is active. Read state and retry when it finishes.",
                ));
                continue;
            }
            if self.headless_shutdown {
                incoming.reply(AgentReply::error("The headless session is shutting down"));
                continue;
            }
            let command = incoming.request.command.clone();
            if matches!(
                command,
                AgentCommand::Probe { .. }
                    | AgentCommand::Preview { .. }
                    | AgentCommand::Metadata { .. }
            ) {
                if self.agent.pending.len() >= 2 {
                    incoming.reply(AgentReply::error(
                        "Two diagnostic reads are already running.",
                    ));
                } else {
                    match self.agent_read_task(command) {
                        Ok(task) => self.agent.pending.push((incoming, task)),
                        Err(error) => incoming.reply(AgentReply::error(error.to_string())),
                    }
                }
                continue;
            }
            let mutation = !command.is_read_only();
            let description = format!("{command:?}");
            let shutdown = matches!(command, AgentCommand::Shutdown {});
            let signed = self.editor.history.on && mutation && !shutdown;
            let mut incoming = incoming;
            if signed {
                match self.export_when_shown(incoming) {
                    Some(now) => incoming = now,
                    None => continue, // whoever only looks is answered meanwhile
                }
                let (author, why) = (
                    incoming.request.author.clone(),
                    incoming.request.why.clone(),
                );
                match self.agent_signs(&command, author, why) {
                    Ok(signer) => {
                        // What a hand had begun is the hand's.
                        self.editor.commit_edit();
                        self.editor.history.signer = Some(signer);
                    }
                    Err(error) => {
                        incoming.reply(AgentReply::error(error));
                        continue;
                    }
                }
            }
            let asked = self.editor.history.asked();
            let result = if shutdown {
                self.prepare_headless_shutdown(ctx)
            } else {
                self.apply_agent_command(command)
            };
            let asks = signed.then(|| self.waits_for_the_history(asked)).flatten();
            match (result, asks) {
                (Ok(data), Some(asks)) => {
                    self.agent.waits = Some(signed::Waiting {
                        incoming,
                        description,
                        data,
                        asks,
                        since: Instant::now(),
                    });
                }
                (result, _) => self.agent_reply(ctx, incoming, description, mutation, result),
            }
        }
        if self.agent.bridge.is_some()
            || self.agent.starting.is_some()
            || self.agent.grant_dialog.is_some()
        {
            ctx.request_repaint_after(Duration::from_millis(50));
        }
    }

    fn agent_reply(
        &mut self,
        ctx: &egui::Context,
        incoming: IncomingRequest,
        description: String,
        mutation: bool,
        result: anyhow::Result<Value>,
    ) {
        match result {
            Ok(data) => {
                if mutation {
                    self.agent.revision = self.agent.revision.wrapping_add(1);
                    self.agent
                        .events
                        .push_front(description.chars().take(220).collect());
                    self.agent.events.truncate(64);
                    // With a history the command's own step is made already, and
                    // what is under way now is a hand's.
                    if !self.editor.history.is_open() {
                        self.editor.commit_edit();
                    }
                    self.observe_edits(ctx);
                }
                self.sync_agent_revision();
                incoming.reply(AgentReply::success(
                    json!({"revision":self.agent.revision,"result":data}),
                ));
            }
            Err(error) => incoming.reply(AgentReply::error(error.to_string())),
        }
    }

    pub(super) fn agent_panel(&mut self, ui: &mut egui::Ui) {
        ui.label(
            RichText::new("LOCAL COLLABORATION")
                .monospace()
                .size(crate::studio_theme::scale::CAPS)
                .color(ACCENT),
        );
        theme::caption(
            ui,
            "Use Codex, Claude Code, Copilot CLI, or another MCP host with its own login. Strehl does not receive your model credentials.",
        );
        if self.agent.bridge.is_some() {
            ui.horizontal(|ui| {
                ui.colored_label(GREEN, "Agent access enabled");
                if ui.button("Disconnect").clicked() {
                    self.agent.bridge = None;
                    for (request, task) in self.agent.pending.drain(..) {
                        task.cancel();
                        request.reply(AgentReply::error("The human disconnected this workspace."));
                    }
                    self.agent.grants.clear();
                }
            });
            if let Some(bridge) = &self.agent.bridge {
                let executable =
                    std::env::current_exe().unwrap_or_else(|_| PathBuf::from("Strehl.exe"));
                let config = json!({"mcpServers":{"strehl":{"command":executable,"args":["--mcp","--session",bridge.descriptor_path()]}}});
                if ui.button("Copy MCP configuration").clicked() {
                    ui.ctx()
                        .copy_text(serde_json::to_string_pretty(&config).unwrap());
                }
                theme::caption(
                    ui,
                    "This session gives the host access to the current photo, diagnostics, recipes, and project actions. Disconnect revokes access.",
                );
                if ui.button("Copy session path").clicked() {
                    ui.ctx()
                        .copy_text(crate::display_path::display_path(bridge.descriptor_path()));
                }
            }
        } else if ui
            .add_enabled(
                self.agent.starting.is_none(),
                egui::Button::new("Enable agent access"),
            )
            .clicked()
        {
            self.start_agent_session();
        }
        ui.separator();
        theme::caption(
            ui,
            "Circle an issue in Develop and write a note. Your agent can inspect that region, compare captures, suggest changes, and make reversible edits here.",
        );
        if ui.button("Circle an issue").clicked() {
            self.sidebar = Some(workspace::Sidebar::Edit);
            self.editor.tool = crate::edit_workspace::DrawingTool::Ellipse;
            if let Some(path) = &self.result {
                self.editor.open(path.clone());
            }
        }
        ui.add_enabled_ui(self.agent.bridge.is_some(), |ui| {
            if ui.button("Share a folder…").clicked() && self.agent.grant_dialog.is_none() {
                self.agent.grant_dialog = Some(jobs::spawn_task("strehl-agent-share", |_| {
                    Ok(rfd::FileDialog::new()
                        .set_title("Share this folder with the connected agent")
                        .pick_folder())
                }));
            }
        });
        let mut revoke = None;
        for (id, path) in &self.agent.grants {
            ui.horizontal(|ui| {
                ui.label(format!(
                    "{id}: {}",
                    path.file_name().unwrap_or_default().to_string_lossy()
                ));
                if ui.small_button("Revoke").clicked() {
                    revoke = Some(id.clone());
                }
            });
        }
        if let Some(id) = revoke {
            self.agent.grants.remove(&id);
            self.agent.revision = self.agent.revision.wrapping_add(1);
        }
        ui.separator();
        for (title, rationale, region) in &self.agent.suggestions {
            ui.label(RichText::new(title).color(INK));
            ui.label(rationale);
            if let Some(region) = region
                && ui.button("Locate in photograph").clicked()
            {
                let bounds = crate::edit_workspace::shape_bounds(region);
                self.process_space.set_photo_view(
                    [
                        (bounds[0][0] + bounds[1][0]) * 0.5,
                        (bounds[0][1] + bounds[1][1]) * 0.5,
                    ],
                    2.0,
                );
            }
            ui.separator();
        }
        egui::CollapsingHeader::new("Changes made by agent").show(ui, |ui| {
            for event in &self.agent.events {
                ui.label(
                    RichText::new(event)
                        .size(crate::studio_theme::scale::SECONDARY)
                        .color(MUTED),
                );
            }
        });
        if let Some(error) = &self.agent.error {
            ui.colored_label(AMBER, error);
        }
    }

    pub(super) fn agent_snapshot(&self) -> Value {
        let projects: Vec<_> = self.catalog.nodes.iter().take(256).map(|node| json!({
            "id":node.id,"parent":node.parent,"name":node.name,"kind":node.kind,
            "subject":node.subject,
            "revisions":node.revisions.iter().enumerate().rev().take(32).map(|(i,path)| json!({"index":i,"name":path.file_name()})).collect::<Vec<_>>(),
            "revision_count":node.revisions.len()
        })).collect();
        let export_capabilities = json!({"formats":["avif","tiff","png","jpeg"],"color_spaces":["srgb","display_p3","rec2020"],
                "destination":self.export_destination_for_current(),
                "view_bundle":{"available":self.view_bundle_source().is_some(),"busy":self.view_bundle_export.is_some(),"last_export":self.last_view_bundle_export,"scope":"Complete bound artifacts; no original RAWs or developed edit versions"},
                "defaults":strehl_edit::ExportSettings::default(),
                "transparent_coverage":self.editor.loaded.as_ref().is_some_and(|p|p.coverage.is_some()),
                "coverage_preserving_formats":["tiff","png"],
                "hdr_available":self.editor.loaded.as_ref().is_some_and(|p|self.agent_photo_is_current() && p.image.origin==strehl_edit::ImageOrigin::SceneLinear),
                "station":self.export_station_snapshot()});
        let diagnostics = json!({"admission_packets":self.progress.admission_archive.len(),
                "omitted_packets":self.progress.admission_archive.dropped(),
                "evidence_file":self.progress.evidence_file.as_ref().map(|(name, _)| name),
                "evidence_maps":self.progress.evidence_records,"evidence_refused":self.progress.evidence_refused,
                "unplaced_frames":self.progress.unplaced_frames.len(),
                "confidence":self.progress.confidence.as_ref().map(|p|json!({"compared":p.compared,"total":p.total,
                    "meaning":"folded aligned-observation rank: 0 one-sided, 1000 balanced; ties can also read 0; neither end is a quality grade"})),
                "alignment":self.progress.alignment,"placed":self.progress.placed,"refused":self.progress.refused,
                "noise_model":self.progress.noise_model,"geometry_error":self.progress.alignment_error,
                "checks":self.stack_checks().iter().map(|check| check.public()).collect::<Vec<_>>()});
        let session = self.controls.settings.session.as_ref().map(|session|json!({"mode":session.manifest.mode,"primary_pass":session.manifest.primary_pass,"memory_limit_gib":session.memory_limit_gib,"precision_weights":session.precision_weights,"contribution_maps":session.contribution_maps,"focus_evidence":session.focus_evidence,"reproducibility":session.reproducibility,"original_cfa_reconstruction":session.original_cfa_reconstruction,"anchor_lighting_only":session.anchor_lighting_only,"capture_groups":self.session_ui.groups,"layers":self.session_ui.layers,"selected_output":self.result,"selection_busy":self.session_output_selection.is_some(),"primary_scope":if session.manifest.mode == crate::session_workspace::SessionMode::IndependentViews {"Independent view coordinates and focus; no primary or cross-view geometry."} else if session.manifest.mode == crate::session_workspace::SessionMode::Mosaic {"No primary preference; framing follows measured overlap and coverage."} else if session.manifest.mode == crate::session_workspace::SessionMode::Layers {"Common reference frame and first displayed layer; each layer retains its own appearance."} else {"Framing, appearance and disagreement fallback; automatic reference has no fusion preference."}}));
        let mut snapshot = json!({
            "capture":self.capture.snapshot(),
            "revision":self.agent.revision, "application":"Strehl", "version":env!("CARGO_PKG_VERSION"),
            "headless":self.headless,"output_directory":self.output,
            "active_stack":self.active_stack, "projects":projects, "project_list_truncated":self.catalog.nodes.len()>256,
            "source_count":self.stack.as_ref().map(|s|s.frames.len()), "selected_frame":self.selected,
            "frame_index_base":0, "status":self.status, "stage":format!("{:?}",self.progress.stage),
            "busy":{"stack":self.job.is_some(),"opening":self.scan.is_some()||self.replay.is_some()||self.session_import.is_some(),
                "photo":self.editor.loading.is_some(),"preset":self.editor.preset.is_some()||self.presets_busy(),"export":self.editor.exporting.is_some() || self.photo_history_busy()},
            "stack_blocker":self.stack_start_blocker(), "settings":self.controls.settings,
            "session":session,
            "exposure_ev":self.controls.exposure,"pyramid_gate":self.controls.gate,"workers":self.controls.workers,
            "photo_history":self.photo_history_snapshot(), "development":self.editor.recipe,"ground_spots":self.editor.recipe.ground_spots.len(),"relief":self.editor.recipe.relief,"relief_held":self.editor.relief_held,"before_preview":self.editor.before, "photo_ready":self.agent_photo_is_current(),
            "selected_region":self.editor.selected,
            "adaptive":self.adaptive_snapshot(),
            "display":self.editor.display_stats(),
            "frame_performance":self.frame_performance.snapshot(),
            "photo_view":agent_photo_view(self.process_view, self.process_space.edit_mapping()),
            "photo":self.editor.loaded.as_ref().filter(|_|self.agent_photo_is_current()).map(|p|json!({"width":p.image.width,"height":p.image.height,"origin":p.image.origin,"source":p.source})),
            "export":self.editor.last_export,"error":self.editor.error.as_ref().or(self.error.as_ref()),
            "export_capabilities":export_capabilities,
            "grants":self.agent.grants.iter().map(|(id,p)|json!({"id":id,"name":p.file_name()})).collect::<Vec<_>>(),
            "diagnostics":diagnostics,
            "saved_diagnostics":self.process_space.diagnostic_snapshot(),
            "semantics":"Camera previews are unregistered. Admission is sampled gate evidence, not fractional ownership. Annotations use final-photo normalized coordinates. Exports and new runs preserve originals."
        });
        // Studio 2 additions (plan 11): the route, notices and activities.
        for (key, value) in self.studio_snapshot() {
            snapshot[key] = value;
        }
        snapshot["settings_unread"] =
            json!(self.editor.settings_unread.as_ref().map(|u| u.notice().0));
        if self.editor.history.on {
            snapshot["history"] = self.editor.history.snapshot();
        }
        snapshot["plate"] = self.plate_snapshot();
        snapshot["key_areas"] = self.key_areas_snapshot();
        snapshot["relief_maps_built"] = json!(strehl_edit::relief_builds());
        snapshot["view_progress"] =
            serde_json::to_value(self.progress.view.as_ref()).expect("Serializable view progress");
        snapshot["view_progress_observations_missing"] =
            json!(self.progress.view_observations_missing);
        snapshot["progress_source_identity"] = json!({"local_frame":self.progress.processing_frame,
            "parent_frame":self.progress.processing_frame.and_then(|i|self.progress.parent_frame(i)),
            "scope":"Child-local diagnostics map to parent original captures through view_progress"});
        snapshot["imported_session"] = serde_json::to_value(self.expected_run.as_ref().and_then(|r|r.imported.as_ref()).map(|p|json!({"scope":p.scope(),"renderer_bound":p.renderer_bound,"imported_at":p.imported_at,"diagnostic_warnings":p.diagnostic_warnings}))).expect("Serializable import provenance");
        snapshot
    }

    pub(super) fn apply_agent_command(&mut self, command: AgentCommand) -> anyhow::Result<Value> {
        use AgentCommand::*;
        command.validate().map_err(anyhow::Error::msg)?;
        match command {
            OpenCapture {} => {
                self.sidebar = Some(workspace::Sidebar::Capture);
                self.process_view = true;
            }
            StartCaptureReceiver {} => {
                self.capture.start_receiver()?;
            }
            SetCaptureCompression { compressed } => {
                self.capture.set_compression(compressed)?;
            }
            CaptureCommand { request } => {
                self.capture.submit(request)?;
            }
            CalibrateStep {} => {
                self.capture.calibrate()?;
            }
            Calibrate {} => {
                self.capture.calibrate_pass()?;
            }
            SearchWholeTravel {} => {
                self.capture.calibrate_searching()?;
            }
            AcceptCalibration {} => {
                self.capture.accept_calibration()?;
            }
            ProofPicture {} => {
                self.capture.proof_picture()?;
            }
            CheckLamp {} => {
                self.capture.check_lamp()?;
            }
            StartCapture {
                guide_frames,
                subject,
            } => {
                self.capture
                    .start_capture_for_agent(guide_frames, subject.as_deref())?;
            }
            StopCalibration {} => {
                self.capture.stop_calibration();
            }
            Prove { count } => {
                self.capture.prove(count)?;
            }
            MeasureStillness {} => {
                self.capture.measure_stillness()?;
            }
            // Lane ctl: the Cancel links and "Measure this hold"'s buttons,
            // each the code its button runs.
            CancelStillnessProbe {} => {
                self.capture.cancel_still_probe()?;
            }
            CancelLampCheck {} => {
                self.capture.cancel_lamp_check()?;
            }
            HoldMeasureOpen { name } => {
                self.capture.press_hold_measure(MeasureButton::Open(name))?;
            }
            HoldMeasureStart {} => {
                self.capture.press_hold_measure(MeasureButton::Start)?;
            }
            HoldMeasureDone {} => {
                self.capture.press_hold_measure(MeasureButton::Done)?;
            }
            HoldMeasureStop {} => {
                self.capture.press_hold_measure(MeasureButton::Stop)?;
            }
            HoldMeasureClose {} => {
                self.capture.press_hold_measure(MeasureButton::Close)?;
            }
            CaptureHold { button } => {
                self.capture
                    .press_hold(hold_intent(button).map_err(anyhow::Error::msg)?)?;
            }
            UseExposureRule {} => {
                self.capture.use_exposure_rule()?;
            }
            SetStepOffer { enabled } => {
                self.capture.set_step_offer(enabled)?;
            }
            StepOffer { answer } => {
                self.capture
                    .answer_step_offer(answer == crate::agent_interface::StepOfferAnswer::Use)?;
            }
            SetLampSetting {
                check_in_calibration,
                rung_rule,
                ripple_hz,
            } => {
                self.capture
                    .set_lamp_setting(check_in_calibration, rung_rule, ripple_hz)?;
            }
            ResumeCalibration {} => {
                self.capture.resume_pass()?;
            }
            PinCoreSample { column, row } => {
                self.capture.pin_tile((column, row));
            }
            MeasureFocusStep { index } => {
                self.capture.measure_focus_step(index)?;
            }
            CompactCapture { index, apply } => {
                self.capture.compact(index, apply)?;
            }
            ImportCapture { index } => {
                anyhow::ensure!(
                    self.job.is_none()
                        && self.scan.is_none()
                        && self.replay.is_none()
                        && self.session_import.is_none(),
                    "Wait for the active workspace operation"
                );
                self.capture.import_completed(index)?;
            }
            Snapshot {} => return Ok(self.agent_snapshot()),
            Shutdown {} => {
                anyhow::bail!("Shutdown must run through the application command pump");
            }
            SelectStack { id } => {
                anyhow::ensure!(
                    self.job.is_none() && self.scan.is_none() && self.replay.is_none(),
                    "Wait for the active operation"
                );
                anyhow::ensure!(
                    self.catalog
                        .node(id)
                        .is_some_and(|node| node.stack.is_some()),
                    "Unknown stack"
                );
                self.open_project_stack(id);
            }
            SelectRun {
                stack_id,
                run_index,
            } => {
                anyhow::ensure!(
                    self.job.is_none() && self.scan.is_none() && self.replay.is_none(),
                    "Wait for the active operation"
                );
                let path = self
                    .catalog
                    .node(stack_id)
                    .and_then(|node| node.revisions.get(run_index))
                    .ok_or_else(|| anyhow::anyhow!("Unknown revision"))?;
                let run = self
                    .catalog
                    .runs
                    .iter()
                    .find(|run| &run.directory == path)
                    .ok_or_else(|| anyhow::anyhow!("Saved run is unavailable"))?
                    .clone();
                self.reopen_run(run);
            }
            SelectSessionOutput { index } => {
                self.select_session_output(index)?;
                return Ok(
                    json!({"state":"queued","operation":"select_session_output","index":index}),
                );
            }
            SelectSource { frame } => {
                anyhow::ensure!(
                    self.stack
                        .as_ref()
                        .is_some_and(|stack| frame < stack.frames.len()),
                    "Source frame out of range"
                );
                self.inspect_frame(frame);
                self.process_view = true;
            }
            SetSettings { patch } => self.agent_settings(patch)?,
            AdaptiveDevelop { strength, intent } => {
                match intent {
                    crate::agent_interface::AdaptiveDevelopIntent::Balance => {
                        self.start_adaptive(strength)?
                    }
                    crate::agent_interface::AdaptiveDevelopIntent::Highlights => {
                        self.start_highlight_restore(strength)?
                    }
                }
                let state = if self.adaptive_snapshot()["analyzing"] == true {
                    "queued"
                } else {
                    "applied"
                };
                return Ok(
                    json!({"state":state,"operation":"adaptive_develop", "intent":intent,
                    "selected_region":self.editor.selected}),
                );
            }
            ClearGroundSpot { at, reach_px } => {
                anyhow::ensure!(
                    self.agent_photo_is_current(),
                    "The current photograph is still loading"
                );
                let result = self.editor.clear_ground_at(at, reach_px.unwrap_or(8))?;
                self.editor.spot_status = Some(result.clone());
                return Ok(json!({"state":"applied","operation":"clear_ground_spot",
                    "result":result,"ground_spots":self.editor.recipe.ground_spots.len()}));
            }
            SetRelief { strength } => {
                anyhow::ensure!(
                    self.agent_photo_is_current(),
                    "The current photograph is still loading"
                );
                self.editor.apply_develop(
                    &crate::develop_station::DevelopIntent::SetRelief(strength),
                    0.0,
                )?;
                self.editor.commit_edit();
                return Ok(json!({"state":"applied","operation":"set_relief",
                    "relief":self.editor.recipe.relief}));
            }
            SetKeyArea { region_id, choice } => {
                anyhow::ensure!(
                    self.agent_photo_is_current(),
                    "The current photograph is still loading"
                );
                let choice = match choice {
                    crate::agent_interface::KeyAreaChoice::Key => None,
                    crate::agent_interface::KeyAreaChoice::Keep => {
                        Some(strehl_edit::KeyChoice::Keep)
                    }
                    crate::agent_interface::KeyAreaChoice::Black => {
                        Some(strehl_edit::KeyChoice::Black)
                    }
                };
                self.editor.apply_develop(
                    &crate::develop_station::DevelopIntent::SetKeyChoice(region_id, choice),
                    0.0,
                )?;
                return Ok(json!({"state":"applied","operation":"set_key_area",
                    "key_areas":self.key_areas_snapshot()}));
            }
            SetPlate { frame } => {
                let photo = self.agent_photo_size()?;
                let plate = frame
                    .map(|f| strehl_edit::Plate::from_view(photo, f.center, f.size, f.turn_deg));
                self.editor.set_frame(plate)?;
                return Ok(json!({"state":"applied","operation":"set_plate",
                    "plate":self.plate_snapshot()}));
            }
            PlacePlate {
                other_end,
                fill,
                aspect,
            } => {
                use crate::develop_station::{DevelopIntent as I, DevelopTool, plate::PlateAction};
                self.agent_photo_size()?;
                if self.editor.develop.tool != DevelopTool::Crop {
                    self.editor
                        .apply_develop(&I::SelectTool(DevelopTool::Crop), 0.0)?;
                }
                let tool = &mut self.editor.develop.plate;
                tool.settings.suggestions = true;
                match &tool.outline {
                    crate::develop_station::plate::OutlineState::Ready(_) => {}
                    crate::develop_station::plate::OutlineState::Absent(why) => {
                        anyhow::bail!("{why}")
                    }
                    _ => anyhow::bail!(
                        "The outline is being read; send this again when the snapshot's plate.outline is there"
                    ),
                }
                if let Some(fill) = fill {
                    tool.settings.fill = fill;
                }
                if let Some(aspect) = aspect {
                    tool.choose(aspect);
                }
                self.editor
                    .apply_develop(&I::Plate(PlateAction::HeadUp { other: other_end }), 0.0)?;
                return Ok(json!({"state":"applied","operation":"place_plate",
                    "plate":self.plate_snapshot()}));
            }
            RestoreGroundSpots {} => {
                anyhow::ensure!(
                    self.agent_photo_is_current(),
                    "The current photograph is still loading"
                );
                self.editor.apply_develop(
                    &crate::develop_station::DevelopIntent::RestoreAllGround,
                    0.0,
                )?;
            }
            SetDevelop { mut recipe } => {
                anyhow::ensure!(
                    self.agent_photo_is_current(),
                    "The current photograph is still loading"
                );
                // Older clients do not know about measured spatial fields. An
                // absent/empty list must not silently flatten the photograph.
                // ClearAdaptive is the explicit, scoped removal operation.
                if recipe.spatial.is_empty() {
                    recipe.spatial.clone_from(&self.editor.recipe.spatial);
                    anyhow::ensure!(
                        recipe.spatial.iter().all(|field| field
                            .target_region
                            .as_ref()
                            .is_none_or(|id| recipe.regions.iter().any(|region| &region.id == id))),
                        "This replacement removes a region with an Adaptive treatment. Use remove_annotation or clear_adaptive explicitly first"
                    );
                }
                // The wire recipe never carries the dust dots (their own
                // file holds them); `restore_ground_spots` removes them.
                if recipe.ground_spots.is_empty() {
                    recipe
                        .ground_spots
                        .clone_from(&self.editor.recipe.ground_spots);
                }
                // Nor Relief (its own file holds it); `set_relief` sets it.
                recipe.relief = self.editor.recipe.relief;
                recipe.relief_bare = self.editor.recipe.relief_bare;
                // Nor a plate; `set_plate` sets it. Another crop given here is
                // the caller's frame, and one frame is in effect.
                if recipe.crop == self.editor.recipe.crop {
                    recipe.plate = self.editor.recipe.plate;
                }
                // Nor layers: each is a step, and goes and comes back by its switch.
                // Also one that is handed over with them is not taken: with the
                // setting off it would be settings number 2.
                recipe.layers.clone_from(&self.editor.recipe.layers);
                recipe = recipe.numbered();
                // Nor key areas; `set_key_area` sets them.
                recipe.key_areas.clone_from(&self.editor.recipe.key_areas);
                self.editor.replace(recipe)?;
            }
            SetAdjustments {
                adjustments,
                region_id,
            } => {
                anyhow::ensure!(
                    self.agent_photo_is_current(),
                    "The current photograph is still loading"
                );
                let mut recipe = self.editor.recipe.clone();
                if let Some(id) = region_id {
                    let region = recipe
                        .regions
                        .iter_mut()
                        .find(|region| region.id == id)
                        .ok_or_else(|| anyhow::anyhow!("Unknown region"))?;
                    anyhow::ensure!(region.enabled, "Enable the region before adjusting it");
                    region.adjustments = adjustments;
                } else {
                    recipe.global = adjustments;
                }
                self.editor.replace(recipe)?;
            }
            ClearAdaptive { region_id } => {
                anyhow::ensure!(
                    self.agent_photo_is_current(),
                    "The current photograph is still loading"
                );
                if let Some(id) = &region_id {
                    anyhow::ensure!(
                        self.editor
                            .recipe
                            .regions
                            .iter()
                            .any(|region| &region.id == id),
                        "Unknown region"
                    );
                }
                let mut recipe = self.editor.recipe.clone();
                recipe.clear_adaptive_scope(region_id.as_deref());
                self.editor.replace(recipe)?;
            }
            Annotate { annotation } => {
                anyhow::ensure!(
                    self.agent_photo_is_current(),
                    "Open a completed photograph first"
                );
                let mut recipe = self.editor.recipe.clone();
                if let Some(region) = recipe
                    .regions
                    .iter_mut()
                    .find(|region| region.id == annotation.id)
                {
                    region.name = annotation.label;
                    region.note = format!("{:?}: {}", annotation.kind, annotation.note);
                    region.shape = annotation.region;
                } else {
                    recipe.regions.push(strehl_edit::RegionAdjustment {
                        id: annotation.id.clone(),
                        name: annotation.label,
                        note: format!("{:?}: {}", annotation.kind, annotation.note),
                        shape: annotation.region,
                        feather: 0.4,
                        enabled: true,
                        adjustments: Default::default(),
                        source_range: None,
                    });
                }
                self.editor.replace(recipe)?;
                self.editor.selected = Some(annotation.id);
                self.editor.show_regions = true;
            }
            RemoveAnnotation { id } => {
                anyhow::ensure!(
                    self.agent_photo_is_current(),
                    "Open a completed photograph first"
                );
                let mut recipe = self.editor.recipe.clone();
                anyhow::ensure!(recipe.regions.iter().any(|r| r.id == id), "Unknown region");
                recipe.regions.retain(|r| r.id != id);
                recipe.clear_adaptive_scope(Some(&id));
                self.editor.replace(recipe)?;
            }
            InspectSessionDiagnostic {
                map,
                opacity,
                sample_uv,
            } => {
                anyhow::ensure!(
                    self.session_ui
                        .summary
                        .as_ref()
                        .is_some_and(|s| s.completed)
                        && self.result.is_some()
                        && self.image_path == self.result,
                    "Open a completed session photograph first"
                );
                self.process_space
                    .inspect_diagnostic(map.as_deref(), opacity, sample_uv)?;
                self.process_view = true;
            }
            SetView { center, zoom } => {
                anyhow::ensure!(zoom <= 8.0, "The linked photo viewer supports 1..8× zoom");
                self.process_space.set_photo_view(center, zoom);
            }
            StartStack {} => {
                anyhow::ensure!(
                    self.stack_start_blocker().is_none(),
                    "{}",
                    self.stack_start_blocker().unwrap_or("Stack unavailable")
                );
                self.start_render();
                return Ok(json!({"state":"queued","operation":"stack"}));
            }
            QueueStack { id } => {
                let queue_id = self.queue_stack(id)?;
                return Ok(json!({"state":"queued","operation":"queue_stack","queue_id":queue_id}));
            }
            RemoveQueuedStack { queue_id } => {
                anyhow::ensure!(
                    self.activity_hub.queue.remove(queue_id).is_some(),
                    "That stack is not waiting in the queue"
                );
            }
            MoveQueuedStack { queue_id, position } => {
                anyhow::ensure!(
                    self.activity_hub.queue.move_to(queue_id, position),
                    "That stack is not waiting in the queue"
                );
            }
            ResumeQueue {} => self.activity_hub.queue.resume(),
            CancelStack {} => {
                if let Some((_, _, task)) = &self.session_import {
                    task.cancel();
                    return Ok(
                        json!({"state":"cancellation_requested","operation":"completed_session_import"}),
                    );
                }
                let job = self
                    .job
                    .as_ref()
                    .ok_or_else(|| anyhow::anyhow!("No stack is running"))?;
                job.cancel();
                return Ok(json!({"state":"cancellation_requested","operation":"stack"}));
            }
            SaveEditVersion { name } => {
                self.save_edit_version(&name)?;
                return Ok(json!({"state":"queued","operation":"save_edit_version"}));
            }
            RestoreEditVersion { id } => {
                self.restore_edit_version(&id)?;
                return Ok(json!({"state":"queued","operation":"restore_edit_version"}));
            }
            ExportViewBundle {
                grant_id,
                relative_parent,
                folder_name,
            } => {
                let root = self
                    .agent
                    .grants
                    .get(&grant_id)
                    .ok_or_else(|| anyhow::anyhow!("Unknown shared destination folder"))?;
                let parent = crate::agent_interface::resolve_granted_path(root, &relative_parent)?;
                anyhow::ensure!(parent.is_dir(), "Choose an existing destination parent");
                self.start_view_bundle_export(parent.join(folder_name))?;
                return Ok(json!({"state":"queued","operation":"export_view_bundle"}));
            }
            CancelViewBundleExport {} => {
                let task = self
                    .view_bundle_export
                    .as_ref()
                    .ok_or_else(|| anyhow::anyhow!("No bundle export is running"))?;
                task.cancel();
                return Ok(
                    json!({"state":"cancellation_requested","operation":"export_view_bundle"}),
                );
            }
            ExportTickedPresets {} => {
                // The batch's own checks (a photograph still opening, an
                // empty tick list) refuse as the button does.
                let (key, _, _) = self.develop_subject();
                let remembered = self
                    .export_pane
                    .station
                    .library
                    .as_ref()
                    .ok_or_else(|| anyhow::anyhow!("The export presets are still loading"))?
                    .destination(&key)
                    .is_some();
                if !remembered {
                    // As choosing a folder does: the photograph's export folder,
                    // never an arbitrary path.
                    let folder = self.export_destination_for_current().ok_or_else(|| {
                        anyhow::anyhow!("Choose an export folder in Export → Destination")
                    })?;
                    anyhow::ensure!(
                        folder.is_dir(),
                        "Choose an export folder in Export → Destination"
                    );
                    jobs::validate_export_destination(
                        self.stack.as_ref().map(|s| s.directory.as_path()),
                        &folder,
                    )?;
                    if let Some(library) = self.export_pane.station.library.as_mut() {
                        library.remember_destination(&key, &folder)?;
                    }
                    self.save_export_library();
                }
                let names: Vec<String> = self
                    .export_pane
                    .station
                    .library
                    .as_ref()
                    .map(|l| l.ticked().map(|p| p.name.clone()).collect())
                    .unwrap_or_default();
                let library = self.export_pane.station.library.as_ref();
                let ticked = library.into_iter().flat_map(|l| l.ticked());
                let files: Vec<_> = ticked
                    .filter_map(|p| match &p.output {
                        crate::export_presets::PresetOutput::Image(i) => Some(i.settings.light()),
                        crate::export_presets::PresetOutput::Archive => None,
                    })
                    .collect();
                self.start_export_batch(None)?;
                let mut answer =
                    json!({"state":"queued","operation":"export_ticked_presets","presets":names});
                self.say_what_is_left_out(&mut answer, &files);
                return Ok(answer);
            }
            Export {
                file_name,
                format,
                color_space,
                hdr,
                quality,
                speed,
                gain_map,
            } => {
                anyhow::ensure!(
                    self.agent_photo_is_current(),
                    "The current photograph is still loading"
                );
                let destination = self.export_destination_for_current().ok_or_else(|| {
                    anyhow::anyhow!("Choose an export folder in Export → Destination")
                })?;
                anyhow::ensure!(
                    destination.is_dir(),
                    "Choose an export folder in Export → Destination"
                );
                jobs::validate_export_destination(
                    self.stack.as_ref().map(|s| s.directory.as_path()),
                    &destination,
                )?;
                let origin = self
                    .editor
                    .loaded
                    .as_ref()
                    .ok_or_else(|| anyhow::anyhow!("Open a completed photograph first"))?
                    .image
                    .origin;
                let settings = crate::agent_interface::resolve_export_settings(
                    &format,
                    color_space,
                    hdr,
                    quality,
                    speed,
                    Some(origin),
                )
                .and_then(|s| crate::agent_interface::with_gain_map(s, gain_map))
                .map_err(anyhow::Error::msg)?;
                anyhow::ensure!(
                    !settings.gain_map || !self.catalog.gain_map_marks_unreadable(),
                    "{}",
                    crate::gain_map_marks::UNREAD
                );
                let mut resolved = serde_json::to_value(&settings)?;
                if settings.gain_map {
                    // The settings never serialise the choice (rule 56); the reply says it.
                    resolved["gain_map"] = json!(true);
                }
                // A name without an extension gets the format's, as Export's own files do.
                let mut target = destination.join(&file_name);
                if target.extension().is_none() {
                    target.set_extension(match settings.format {
                        strehl_edit::ExportFormat::Avif => "avif",
                        strehl_edit::ExportFormat::Tiff => "tiff",
                        strehl_edit::ExportFormat::Png => "png",
                        strehl_edit::ExportFormat::Jpeg => "jpg",
                    });
                }
                let light = settings.light();
                self.start_tracked_export(target, settings)?;
                let mut answer = json!({"state":"queued","operation":"export","settings":resolved});
                self.say_what_is_left_out(&mut answer, &[light]);
                return Ok(answer);
            }
            // An agent's own last step on the photograph, never a hand's.
            Undo {} if self.editor.history.is_open() && self.editor.history.signer.is_some() => {
                self.editor.history.undo(None);
            }
            Redo {} if self.editor.history.is_open() && self.editor.history.signer.is_some() => {
                self.editor.history.redo();
            }
            SwitchStep { step, on } => {
                let stand = self.editor.history.stand().ok_or_else(|| {
                    anyhow::anyhow!(
                        "No history of this photograph is open. A desktop started with \
                         STREHL_EDIT_HISTORY=on keeps one from the first step on"
                    )
                })?;
                let row = stand
                    .rows
                    .iter()
                    .find(|row| row.n == step)
                    .cloned()
                    .ok_or_else(|| anyhow::anyhow!("There is no step {step} in history.steps"))?;
                anyhow::ensure!(
                    row.on != on,
                    "Step {step} is {} already",
                    if on { "on" } else { "off" }
                );
                self.editor.switch_step(&row);
            }
            Undo {} => {
                self.editor.commit_edit();
                anyhow::ensure!(self.undo_edit(false), "No undo action is available");
            }
            Redo {} => {
                anyhow::ensure!(self.undo_edit(true), "No redo action is available");
            }
            CreateProject { name, parent_id } => {
                let id = self
                    .project_explorer
                    .organize(&mut self.catalog, |catalog| {
                        if let Some(parent) = parent_id {
                            catalog.create_folder(parent, &name)
                        } else {
                            catalog.create_project(&name)
                        }
                    })?;
                self.persist_catalog();
                return Ok(json!({"id":id}));
            }
            RenameNode { id, name } => {
                self.project_explorer
                    .organize(&mut self.catalog, |catalog| catalog.rename(id, &name))?;
                self.persist_catalog();
            }
            CreateSubject { name, parent_id } => {
                let id = self
                    .project_explorer
                    .organize(&mut self.catalog, |catalog| {
                        catalog.create_subject(parent_id, &name)
                    })?;
                self.persist_catalog();
                return Ok(json!({"id":id}));
            }
            MoveNode { id, parent_id } => {
                self.project_explorer
                    .organize(&mut self.catalog, |catalog| {
                        catalog.move_node(id, Some(parent_id))
                    })?;
                self.persist_catalog();
            }
            SetSubjectMeta {
                id,
                notes,
                optics,
                scale,
                hero_run,
            } => {
                let hero = hero_run
                    .map(|choice| {
                        choice
                            .map(|choice| {
                                anyhow::ensure!(
                                    self.catalog.subject_of(choice.stack_id) == Some(id),
                                    "Choose a stack of this subject"
                                );
                                let run = self
                                    .catalog
                                    .revision(choice.stack_id, choice.run_index)
                                    .ok_or_else(|| anyhow::anyhow!("Unknown revision"))?;
                                anyhow::ensure!(
                                    run.status == "Saved",
                                    "Choose a saved render for the subject's picture"
                                );
                                Ok(run.output.clone())
                            })
                            .transpose()
                    })
                    .transpose()?;
                let edit = crate::workspace_history::SubjectEdit {
                    notes,
                    hero,
                    optics,
                    scale,
                };
                self.project_explorer
                    .organize(&mut self.catalog, |catalog| {
                        catalog.set_subject_meta(id, edit)
                    })?;
                self.persist_catalog();
            }
            ImportCompletedSession {
                grant_id,
                relative_path,
                parent_id,
            } => {
                let root = self
                    .agent
                    .grants
                    .get(&grant_id)
                    .ok_or_else(|| anyhow::anyhow!("This folder is not shared"))?;
                let path = crate::agent_interface::resolve_granted_path(root, &relative_path)?;
                self.start_completed_import(path, parent_id)?;
                return Ok(json!({"state":"queued", "operation":"completed_session_import"}));
            }
            ImportStack {
                grant_id,
                relative_path,
                name,
                parent_id,
            } => {
                anyhow::ensure!(
                    self.job.is_none() && self.scan.is_none() && self.replay.is_none(),
                    "Wait for the active operation"
                );
                let root = self
                    .agent
                    .grants
                    .get(&grant_id)
                    .ok_or_else(|| anyhow::anyhow!("This folder is not shared"))?;
                let path = crate::agent_interface::resolve_granted_path(root, &relative_path)?;
                anyhow::ensure!(path.is_dir(), "Choose a capture directory");
                let parent = parent_id
                    .map(Ok)
                    .unwrap_or_else(|| self.catalog.create_project(&name))?;
                anyhow::ensure!(
                    self.catalog.node(parent).is_some_and(|n| n.stack.is_none()),
                    "Choose a project or folder"
                );
                self.capture_parent = Some(parent);
                self.import(path);
            }
            ImportPreset {
                grant_id,
                relative_path,
            } => {
                anyhow::ensure!(
                    self.agent_photo_is_current(),
                    "Open a completed photograph first"
                );
                let root = self
                    .agent
                    .grants
                    .get(&grant_id)
                    .ok_or_else(|| anyhow::anyhow!("This folder is not shared"))?;
                let path = crate::agent_interface::resolve_granted_path(root, &relative_path)?;
                anyhow::ensure!(
                    path.extension()
                        .is_some_and(|s| s.eq_ignore_ascii_case("xmp")),
                    "Choose an XMP preset"
                );
                self.editor.import_preset(path)?;
                return Ok(json!({"state":"queued","operation":"preset_import"}));
            }
            CreateSession {
                name,
                passes,
                mode,
                primary_pass,
                memory_limit_gib,
                precision_weights,
                contribution_maps,
                focus_evidence,
                reproducibility,
                original_cfa_reconstruction,
                anchor_lighting_only,
                parent_id,
            } => {
                anyhow::ensure!(
                    cfg!(feature = "multi-stack"),
                    "Multi-stack sessions are experimental and not included in this build"
                );
                anyhow::ensure!(
                    self.job.is_none()
                        && self.scan.is_none()
                        && self.replay.is_none()
                        && !self.picker_active(),
                    "Wait for the active operation"
                );
                let mut seen = std::collections::HashSet::new();
                let mut manifest_passes = Vec::new();
                for pass in passes {
                    let mut directories = Vec::new();
                    for id in pass.stack_ids {
                        anyhow::ensure!(
                            seen.insert(id),
                            "A source stack may appear only once in this session"
                        );
                        let draft = self
                            .catalog
                            .node(id)
                            .and_then(|node| node.stack.as_ref())
                            .ok_or_else(|| anyhow::anyhow!("Unknown imported source stack {id}"))?;
                        anyhow::ensure!(
                            draft.settings.session.is_none(),
                            "Choose original source stacks instead of nesting an existing session"
                        );
                        directories.push(draft.source.clone());
                    }
                    manifest_passes.push(crate::session_workspace::PassSpec {
                        name: pass.name,
                        directories,
                    });
                }
                if let Some(parent) = parent_id {
                    anyhow::ensure!(
                        self.catalog
                            .node(parent)
                            .is_some_and(|node| node.stack.is_none()),
                        "Choose a project or folder"
                    );
                }
                self.capture_parent = parent_id;
                self.reload_session(
                    crate::session_workspace::SessionDraft {
                        manifest: crate::session_workspace::SessionSpec {
                            passes: manifest_passes,
                            mode,
                            primary_pass,
                            ..Default::default()
                        },
                        memory_limit_gib,
                        precision_weights,
                        contribution_maps,
                        focus_evidence,
                        reproducibility,
                        original_cfa_reconstruction,
                        anchor_lighting_only,
                        sources: Vec::new(),
                    },
                    false,
                );
                self.session_ui.pending_name = Some(name);
                return Ok(json!({"state":"queued","operation":"session_import"}));
            }
            Suggest {
                title,
                rationale,
                region,
            } => {
                self.agent.suggestions.insert(0, (title, rationale, region));
                self.agent.suggestions.truncate(24);
                self.sidebar = Some(workspace::Sidebar::Agent);
            }
            Probe { .. } | Preview { .. } | Metadata { .. } => {
                anyhow::bail!("Diagnostic reads must run through the background read queue")
            }
        }
        Ok(json!({"state":"applied"}))
    }

    fn agent_settings(
        &mut self,
        patch: crate::agent_interface::SettingsPatch,
    ) -> anyhow::Result<()> {
        anyhow::ensure!(
            self.job.is_none(),
            "Wait for the running stack before editing its next recipe"
        );
        let before = history::Recipe::capture(&self.controls);
        let mut settings = self.controls.settings.clone();
        let mut exposure = self.controls.exposure;
        let mut gate = self.controls.gate;
        let mut workers = self.controls.workers;
        for (key, value) in patch {
            let number = value.as_f64().map(|n| n as f32);
            match key.as_str() {
                "exposure_ev" => {
                    exposure = number;
                    if number.is_some() {
                        settings.auto_exposure = false;
                    }
                }
                "pyramid_gate" => gate = number,
                "pyramid_bands" => settings.pyramid_bands = value.as_u64().map(|n| n as usize),
                "pyramid_exponent" => settings.pyramid_exponent = number,
                "pyramid_sharpen" => settings.pyramid_sharpen = number,
                "frame_limit" => settings.frame_limit = value.as_u64().map(|n| n as usize),
                "workers" => workers = value.as_u64().unwrap() as usize,
                "binned" => settings.binned = value.as_bool().unwrap(),
                "correct_lateral_ca" => settings.correct_lateral_ca = value.as_bool().unwrap(),
                "refine_lateral_ca" => settings.refine_lateral_ca = value.as_bool().unwrap(),
                "crop_to_coverage" => settings.crop_to_coverage = value.as_bool().unwrap(),
                "confidence_map" => settings.confidence_map = value.as_bool().unwrap(),
                "guide_align" => settings.guide_align = value.as_bool().unwrap(),
                "rebuild_refused_groups" => {
                    settings.rebuild_refused_groups = value.as_bool().unwrap()
                }
                "auto_exposure" => {
                    settings.auto_exposure = value.as_bool().unwrap();
                    if settings.auto_exposure {
                        exposure = None;
                    }
                }
                "resampler" => {
                    settings.resampler = jobs::Resampler::ALL
                        .into_iter()
                        .find(|r| r.cli_name() == value.as_str().unwrap())
                        .ok_or_else(|| anyhow::anyhow!("Unsupported resampler"))?
                }
                "detail" => {
                    settings.detail = jobs::Detail::ALL
                        .into_iter()
                        .find(|d| d.cli_name() == value.as_str().unwrap())
                        .ok_or_else(|| anyhow::anyhow!("Unsupported detail"))?
                }
                _ => anyhow::bail!("Unknown setting"),
            }
        }
        self.controls.settings = settings;
        self.controls.exposure = exposure;
        self.controls.gate = gate;
        self.controls.workers = workers;
        self.edits.changed_recipe(before, 0.0);
        self.commit_recipe_edit();
        self.save_active_draft();
        Ok(())
    }

    pub(super) fn agent_read_task(
        &self,
        command: AgentCommand,
    ) -> anyhow::Result<Task<AgentReply>> {
        command.validate().map_err(anyhow::Error::msg)?;
        let revision = self.agent.revision;
        match command {
            AgentCommand::Metadata { frame } => self.agent_metadata_read_task(frame),
            AgentCommand::Probe {
                region,
                max_sources,
            } => {
                let archive = self.progress.admission_archive.clone();
                let current = self.agent_photo_is_current();
                let certified = current
                    && crate::process_output_space::OutputSpace::from_progress(
                        &self.progress,
                        self.result_viewer.source_size,
                    )
                    .is_some();
                let image = self
                    .editor
                    .loaded
                    .as_ref()
                    .filter(|_| current)
                    .map(|loaded| Arc::clone(&loaded.preview));
                let recipe = if self.editor.before {
                    Default::default()
                } else {
                    self.editor.recipe.clone()
                };
                let confidence_source = self.agent_confidence_source();
                let repaired = self.progress.source_repair.is_some();
                let baked_repairs = self
                    .editor
                    .loaded
                    .as_ref()
                    .filter(|_| current)
                    .and_then(|loaded| loaded.image.baked_recipe.as_ref())
                    .map(|recipe| {
                        recipe
                            .regions
                            .iter()
                            .filter(|r| r.enabled && r.source_range.is_some())
                            .cloned()
                            .collect::<Vec<_>>()
                    })
                    .unwrap_or_default();
                Ok(jobs::spawn_task("strehl-agent-probe", move |cancelled| {
                    let evidence = probe_region(&archive, &region, max_sources, certified);
                    let pixels = image
                        .as_ref()
                        .map(|image| region_statistics(image, &recipe, &region));
                    let confidence = confidence_source.map_or_else(
                        || json!({"available":false,"reason":"No certified current result"}),
                        |(path, size)| match crate::process_balance::read_evidence(
                            &path, size, &cancelled,
                        ) {
                            Ok(evidence) => evidence.probe(&region),
                            Err(error) => json!({"available":false,"reason":error.to_string()}),
                        },
                    );
                    Ok(AgentReply::success(
                        json!({"revision":revision,"region":region,"evidence":evidence,"pixels":pixels,
                        "confidence":confidence,"confidence_domain":"saved run output after regional reconstruction, before development edits",
                        "admission_domain":if repaired || !baked_repairs.is_empty() {"global merge before regional repair"}else{"global merge"},
                        "baked_source_repairs":baked_repairs,
                        "limitations":["Sparse admitted coefficients are not fractional RGB ownership.","Preview statistics cannot diagnose optical causes alone."]}),
                    ))
                }))
            }
            AgentCommand::Preview {
                target,
                region,
                max_side,
            } => match target {
                PreviewTarget::Final => {
                    anyhow::ensure!(
                        self.agent_photo_is_current(),
                        "The current photograph is loading; read state and retry"
                    );
                    let loaded = self.editor.loaded.as_ref().ok_or_else(|| {
                        anyhow::anyhow!("The editable photograph is loading; read state and retry")
                    })?;
                    let image = Arc::clone(&loaded.image);
                    let before = self.editor.before;
                    let recipe = if before {
                        Default::default()
                    } else {
                        self.editor.recipe.clone()
                    };
                    Ok(jobs::spawn_task("strehl-agent-photo", move |_| {
                        let bounds = region
                            .as_ref()
                            .map(crate::edit_workspace::shape_bounds)
                            .unwrap_or([[0.0, 0.0], [1.0, 1.0]]);
                        let (width, height, rgb) =
                            image.render_region_sdr8(&recipe, bounds[0], bounds[1], max_side)?;
                        // What the layers did to the light goes with the picture, as with an export.
                        let marks = recipe.layer_words(strehl_edit::FileLight::Sdr);
                        let mut said = json!({"domain":"final","region":region,"origin":image.origin,"display":"SDR","before_preview":before});
                        if !marks.is_empty() {
                            said["layers"] = json!(marks);
                        }
                        marked_png_reply(
                            revision,
                            image::RgbImage::from_raw(width, height, rgb)
                                .unwrap()
                                .into(),
                            said,
                            &marks,
                        )
                    }))
                }
                PreviewTarget::Source { frame } => {
                    let path = self
                        .stack
                        .as_ref()
                        .and_then(|s| s.frames.get(frame))
                        .ok_or_else(|| anyhow::anyhow!("Unknown source"))?
                        .path
                        .clone();
                    anyhow::ensure!(
                        region.is_none(),
                        "Camera previews are unregistered; use full source or final-region diagnostics"
                    );
                    Ok(jobs::spawn_task("strehl-agent-source", move |cancelled| {
                        let photo =
                            crate::source_preview::load_draft_source(&path, max_side, &cancelled)?;
                        let rgba = image::RgbaImage::from_raw(
                            photo.size[0] as u32,
                            photo.size[1] as u32,
                            photo.rgba,
                        )
                        .ok_or_else(|| anyhow::anyhow!("Invalid source preview"))?;
                        png_reply(
                            revision,
                            rgba.into(),
                            json!({"domain":"camera","frame":frame,"registered":false}),
                        )
                    }))
                }
                PreviewTarget::Diagnostic { name, level } => {
                    if name == "confidence" {
                        let (path, size) = self.agent_confidence_source().ok_or_else(|| {
                            anyhow::anyhow!("Open a certified completed photograph first")
                        })?;
                        return Ok(jobs::spawn_task(
                            "strehl-agent-confidence",
                            move |cancelled| {
                                let evidence =
                                    crate::process_balance::read_evidence(&path, size, &cancelled)?;
                                let image = evidence.preview(region.as_ref(), max_side);
                                png_reply(
                                    revision,
                                    image.into(),
                                    json!({
                                        "domain":"saved run output after regional reconstruction, before development edits",
                                        "name":"confidence","region":region,"missing":"transparent",
                                        "color_scale":{"blue":0,"sand":1000},
                                        "meaning":"folded observation rank: 0 one-sided, 1000 balanced; ties also read 0; neither end is a quality grade"
                                    }),
                                )
                            },
                        ));
                    }
                    let kind = match name.as_str() {
                        "admission" => DiagnosticKind::GateSupport,
                        "fallback" => DiagnosticKind::Averaging,
                        "detail" => DiagnosticKind::FocusEnergy,
                        _ => anyhow::bail!(
                            "This diagnostic has structured evidence in probe/snapshot but no retained image surface"
                        ),
                    };
                    let packet = self
                        .progress
                        .diagnostic_surfaces
                        .iter()
                        .rev()
                        .find(|s| s.kind == kind && s.level == level)
                        .cloned()
                        .ok_or_else(|| {
                            anyhow::anyhow!("That diagnostic surface was not retained")
                        })?;
                    anyhow::ensure!(
                        region.is_none(),
                        "Diagnostic preview exposes its whole sampled analysis grid"
                    );
                    Ok(jobs::spawn_task("strehl-agent-map", move |_| {
                        let gray = image::GrayImage::from_raw(
                            packet.width as u32,
                            packet.height as u32,
                            packet.pixels.to_vec(),
                        )
                        .ok_or_else(|| anyhow::anyhow!("Invalid diagnostic image"))?;
                        let image = image::DynamicImage::from(gray).resize(
                            max_side,
                            max_side,
                            image::imageops::FilterType::Nearest,
                        );
                        png_reply(
                            revision,
                            image,
                            json!({"domain":"sampled analysis grid","name":name,"level":level,"sequence":packet.sequence}),
                        )
                    }))
                }
            },
            _ => anyhow::bail!("Not a background read"),
        }
    }

    // Geometry alone cannot bind diagnostics to pixels: two different stacks
    // may have identical dimensions while an asynchronous document load changes.
    /// The current photograph's size, or why there is none.
    fn agent_photo_size(&self) -> anyhow::Result<[u32; 2]> {
        anyhow::ensure!(
            self.agent_photo_is_current(),
            "The current photograph is still loading"
        );
        self.editor
            .loaded
            .as_ref()
            .map(|p| [p.image.width, p.image.height])
            .ok_or_else(|| anyhow::anyhow!("Open a completed photograph first"))
    }

    /// The regions in which the black key does something else, whether they
    /// act (a ground or dark key is on), and why none can be set.
    fn key_areas_snapshot(&self) -> Value {
        json!({"areas":self.editor.recipe.key_areas,
            "act":self.editor.recipe.takes_key_areas(),
            "held":self.editor.key_areas_held})
    }

    /// Crop and straighten: the frame in effect, and the outline once the
    /// tool has read it.
    fn plate_snapshot(&self) -> Value {
        let Some(loaded) = &self.editor.loaded else {
            return Value::Null;
        };
        let (w, h) = (loaded.image.width, loaded.image.height);
        let tool = &self.editor.develop.plate;
        let frame = self.editor.recipe.frame().map(|plate| {
            json!({"center":plate.centre_px(w,h),"size":plate.output_size(w,h),
                "turn_deg":plate.picture_turn_deg(),"inside":plate.inside(w,h),
                "own_file":self.editor.recipe.plate.is_some()})
        });
        let outline = match &tool.outline {
            crate::develop_station::plate::OutlineState::Ready(outline) => {
                let at = self
                    .editor
                    .recipe
                    .frame()
                    .unwrap_or_else(strehl_edit::Plate::whole);
                let (center, size) = outline.bounds(&at);
                json!({"axis_deg":outline.axis_deg,"ends":outline.ends,
                    "elongation":outline.elongation,"center":center,"size":size,
                    "doubt":crate::develop_station::plate::doubt(outline)})
            }
            crate::develop_station::plate::OutlineState::Absent(why) => json!({"absent":why}),
            _ => Value::Null,
        };
        json!({"frame":frame,"outline":outline,"fill":tool.settings.fill,
            "aspect":tool.settings.aspect,"held":self.editor.plate_held,
            "note":self.editor.plate_note()})
    }

    fn agent_photo_is_current(&self) -> bool {
        self.editor.loaded.as_ref().is_some_and(|loaded| {
            [loaded.image.width, loaded.image.height] == self.result_viewer.source_size
        }) && self.editor.loading.is_none()
            && self.result.as_ref().is_some_and(|path| {
                self.editor.path.as_ref() == Some(path) && self.image_path.as_ref() == Some(path)
            })
    }

    fn agent_confidence_source(&self) -> Option<(PathBuf, [usize; 2])> {
        if !self.agent_photo_is_current() {
            return None;
        }
        crate::process_output_space::OutputSpace::from_progress(
            &self.progress,
            self.result_viewer.source_size,
        )?;
        let size = self.progress.analysis_size.or(self.progress.plane_size)?;
        Some((
            self.result.as_ref()?.with_file_name("confidence.tiff"),
            size,
        ))
    }
}

impl StrehlApp {
    /// Tell whoever asked for files with HDR which layers that light does not have.
    fn say_what_is_left_out(&self, answer: &mut Value, files: &[strehl_edit::FileLight]) {
        let recipe = &self.editor.recipe;
        let mut words: Vec<String> = Vec::new();
        for light in files {
            for (key, names) in [
                ("layers_left_out", recipe.layers_left_out(*light)),
                ("layers_only_in_sdr", recipe.layers_only_in_sdr(*light)),
            ] {
                if !names.is_empty() {
                    answer[key] = json!(names);
                }
            }
            let more = recipe.left_out_in_words(*light);
            if let Some(more) = more.filter(|w| !words.contains(w)) {
                words.push(more);
            }
        }
        if !words.is_empty() {
            answer["note"] = words.join(" ").into();
        }
    }
}

fn agent_photo_view(active: bool, mapping: Option<(egui::Rect, egui::Rect)>) -> Value {
    let Some((photo, visible)) = mapping.filter(|_| active) else {
        return Value::Null;
    };
    if !photo.is_positive() || !visible.is_positive() || !photo.is_finite() || !visible.is_finite()
    {
        return Value::Null;
    }
    let visible = visible.intersect(photo);
    if !visible.is_positive() {
        return Value::Null;
    }
    let local = |point: egui::Pos2| (point - photo.min) / photo.size();
    let min = local(visible.min);
    let max = local(visible.max);
    json!({"uv":[[min.x,min.y],[max.x,max.y]],
        "meaning":"Visible final-photograph aperture from the last painted process view, in normalized image coordinates."})
}

fn png_reply(
    revision: u64,
    image: image::DynamicImage,
    metadata: Value,
) -> anyhow::Result<AgentReply> {
    marked_png_reply(revision, image, metadata, &[])
}

fn marked_png_reply(
    revision: u64,
    image: image::DynamicImage,
    metadata: Value,
    marks: &[String],
) -> anyhow::Result<AgentReply> {
    let mut bytes = std::io::Cursor::new(Vec::new());
    image.write_to(&mut bytes, image::ImageFormat::Png)?;
    let bytes = strehl_edit::png_with_marks(bytes.into_inner(), marks)?;
    let image = AgentImage::png(&bytes).map_err(anyhow::Error::msg)?;
    Ok(AgentReply::image(
        json!({"revision":revision,"preview":metadata}),
        image,
    ))
}

pub(super) fn region_statistics(
    image: &strehl_edit::LinearImage,
    recipe: &strehl_edit::DevelopmentRecipe,
    region: &Region,
) -> Value {
    let mut count = 0u64;
    let mut sum = 0.0f64;
    let mut maximum = f32::NEG_INFINITY;
    let mut over_white = 0u64;
    let prepared = recipe.prepare();
    for (i, pixel) in image.pixels.as_chunks::<3>().0.iter().enumerate() {
        let uv = [
            ((i % image.width as usize) as f32 + 0.5) / image.width as f32,
            ((i / image.width as usize) as f32 + 0.5) / image.height as f32,
        ];
        if region.weight(uv, 0.0) <= 0.0 {
            continue;
        }
        let rgb = prepared.apply_pixel([pixel[0], pixel[1], pixel[2]], uv);
        let y = 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2];
        count += 1;
        sum += f64::from(y);
        maximum = maximum.max(y);
        over_white += u64::from(y > 1.0);
    }
    let reference = match image.origin {
        strehl_edit::ImageOrigin::SceneLinear => "sensor normalization",
        strehl_edit::ImageOrigin::DisplayReferred => "imported SDR white",
    };
    json!({"sampling":"area-averaged linear preview","samples":count,"mean_luminance":(count>0).then(||sum/count as f64),
        "maximum_luminance":(count>0).then_some(maximum),"above_source_reference":over_white,"origin":image.origin,
        "reference_kind":reference,
        "units":format!("recipe-adjusted linear BT.709 luminance before display baseline; 1 is {reference}, not a quality score")})
}

pub(super) fn probe_region(
    archive: &crate::process_provenance::AdmissionArchive,
    region: &Region,
    max_sources: usize,
    certified: bool,
) -> Value {
    if !certified {
        return json!({"available":false,"reason":"No certified mapping between this photograph and retained source diagnostics"});
    }
    let mut records: BTreeMap<usize, Vec<Value>> = BTreeMap::new();
    for level in archive.levels().take(12) {
        let frames = archive.frames(level).collect::<Vec<_>>();
        let Some(meta) = frames
            .first()
            .and_then(|&frame| archive.metadata(level, frame))
        else {
            continue;
        };
        let Some(geometry) = crate::process_sample_glyphs::SampleGeometry::new(level, meta) else {
            continue;
        };
        let indices = (0..meta.samples[0] * meta.samples[1])
            .filter(|&i| {
                geometry.at(i).is_some_and(|sample| {
                    region.weight([sample.center.x, sample.center.y], 0.0) > 0.0
                })
            })
            .collect::<Vec<_>>();
        if indices.is_empty() {
            continue;
        }
        for frame in frames {
            let Some((_, mut cells)) = archive.cells(level, frame) else {
                continue;
            };
            let mut admitted = 0;
            let mut next = 0;
            for &i in &indices {
                admitted += usize::from(cells.nth(i - next).unwrap_or(false));
                next = i + 1;
            }
            records
                .entry(frame)
                .or_default()
                .push(json!({"level":level,"admitted":admitted,"observed":indices.len()}));
        }
    }
    let mut records = records.into_iter().collect::<Vec<_>>();
    records.sort_by(|a, b| {
        let score = |row: &Vec<Value>| {
            row.first().map_or(0.0, |v| {
                v["admitted"].as_f64().unwrap_or(0.0) / v["observed"].as_f64().unwrap_or(1.0)
            })
        };
        score(&b.1).total_cmp(&score(&a.1)).then(a.0.cmp(&b.0))
    });
    let total = records.len();
    json!({"available":true,"ranking":"admitted fraction at the finest retained scale; not ownership",
        "sources":records.into_iter().take(max_sources).map(|(frame,levels)|json!({"frame":frame,"levels":levels})).collect::<Vec<_>>(),
        "sources_observed":total,"omitted_packets":archive.dropped()})
}

/// Lane ctl: a `capture_hold` button as the holds' rows' own intent.
fn hold_intent(button: crate::agent_interface::HoldButton) -> Result<HoldIntent, String> {
    use crate::agent_interface::HoldButton as B;
    Ok(match button {
        B::Enable { name, enabled } => HoldIntent::Enable(name, enabled),
        B::Earlier { name } => HoldIntent::Earlier(name),
        B::Test { name } => HoldIntent::Test(name),
        B::ReleaseNow { name } => HoldIntent::ReleaseNow(name),
        B::Retry { name } => HoldIntent::Retry(name),
        B::Dismiss { name } => HoldIntent::Dismiss(name),
        B::ReleaseLost { name } => HoldIntent::ReleaseLost(name),
        B::Tick { name, ticked } => HoldIntent::Tick(name, ticked),
        B::Remove { name } => HoldIntent::Remove(name),
        B::UseSettle { name, settle_s } => HoldIntent::UseSettle(name, settle_s),
        B::ReleaseStanding {} => HoldIntent::ReleaseStanding,
        B::Define { hold, previous } => HoldIntent::Define(
            Draft {
                name: hold.name.trim().to_owned(),
                route: hold.route,
                line: hold
                    .line
                    .map(|l| l.trim().to_owned())
                    .filter(|l| !l.is_empty()),
                outlet: hold
                    .outlet
                    .map(|o| o.trim().to_owned())
                    .filter(|o| !o.is_empty()),
                settle_s: hold.settle_s,
                max_minutes: hold.max_minutes,
                shutter_at_least_ms: hold
                    .shutter_at_least_s
                    .map(crate::capture_workspace::holds::shutter_ms)
                    .transpose()?,
                on_fail_continue: hold.on_fail_continue,
                enabled: hold.enabled,
            },
            previous,
        ),
    })
}

#[cfg(test)]
#[path = "app-agent-review-tests.rs"]
mod independent_review_tests;

#[cfg(test)]
#[path = "agent-export-tests.rs"]
mod export_tests;

#[cfg(test)]
#[path = "agent-spatial-tests.rs"]
mod spatial_tests;

#[cfg(test)]
#[path = "app-session-control-tests.rs"]
mod session_control_tests;

#[cfg(test)]
#[path = "app-agent-subject-tests.rs"]
mod subject_command_tests;

#[cfg(test)]
#[path = "app-agent-capture-tests.rs"]
mod capture_command_tests;
