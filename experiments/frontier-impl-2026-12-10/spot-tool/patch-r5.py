"""Round 5 (2026-12-14): a queued Start carries the edits an idle Start carries; the queue's extras file
follows the read-or-wrote rule; dots made on another size are held; a successful save clears the error."""


def patch(p, pairs):
    s = open(p, encoding='utf-8').read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, a)
        s = s.replace(a, b)
    open(p, 'w', encoding='utf-8', newline='\n').write(s)


AQ = 'crates/strehl-ui/src/activity-queue.rs'
patch(AQ, [
('''    /// From the stack's previous render, when known (seconds).
    #[serde(default)]
    pub estimate_seconds: Option<f64>,
}''', '''    /// From the stack's previous render, when known (seconds).
    #[serde(default)]
    pub estimate_seconds: Option<f64>,
    /// The photograph whose edits a queued Start carries, read when its run
    /// begins (lane spot-tool). Kept in the queue's extras file, never in the
    /// activity file an older build reads.
    #[serde(skip)]
    pub photo: Option<PathBuf>,
}'''),
('''    pub paused: bool,
    next_id: u64,
    revision: u64,
}''', '''    pub paused: bool,
    next_id: u64,
    revision: u64,
    /// What this session read or wrote of the queue's extras file.
    extras: std::cell::RefCell<ExtrasBasis>,
}

/// The queue's extras file as this session knows it: a save removes or
/// replaces it only when it holds what was read or written here.
#[derive(Clone, Debug, Default, PartialEq, Eq)]
enum ExtrasBasis {
    #[default]
    Unknown,
    Absent,
    Read(String),
}'''),
('''            planes,
            estimate_seconds,
        });''', '''            planes,
            estimate_seconds,
            photo: None,
        });'''),
('''/// Queued requests' dust dots, beside the activity file (whose strict format
/// an older build reads), each matched by queue id and the stored request.
#[derive(Serialize, Deserialize)]
struct QueuedDots {
    format: u32,
    items: Vec<(u64, String, Vec<strehl_edit::GroundSpot>)>,
}

fn request_hash(request: &FrozenRequest) -> String {
    use sha2::Digest as _;
    let bytes = serde_json::to_vec(request).unwrap_or_default();
    sha2::Sha256::digest(&bytes)
        .iter()
        .map(|b| format!("{b:02x}"))
        .collect()
}''', '''/// Queued requests' extras beside the activity file (whose strict format an
/// older build reads): the photograph a queued Start reads its edits from and
/// the dust dots of its request, each matched by queue id and the stored
/// request, so an id an older build reuses never takes them.
#[derive(Serialize, Deserialize)]
struct QueuedExtras {
    format: u32,
    items: Vec<QueuedExtra>,
}

#[derive(Serialize, Deserialize)]
struct QueuedExtra {
    id: u64,
    request: String,
    #[serde(default)]
    photo: Option<PathBuf>,
    #[serde(default)]
    ground_spots: Vec<strehl_edit::GroundSpot>,
}

fn sha256_hex(bytes: &[u8]) -> String {
    use sha2::Digest as _;
    sha2::Sha256::digest(bytes)
        .iter()
        .map(|b| format!("{b:02x}"))
        .collect()
}

fn request_hash(request: &FrozenRequest) -> String {
    sha256_hex(&serde_json::to_vec(request).unwrap_or_default())
}

impl StackQueue {
    /// The photograph whose edits the queued stack `id` carries.
    pub(crate) fn set_photo(&mut self, id: u64, photo: PathBuf) {
        if let Some(item) = self.items.iter_mut().find(|i| i.id == id) {
            item.photo = Some(photo);
        }
    }
}'''),
('''        Ok(mut stored) => {
            let dots = std::fs::read(strehl_edit::ground_spots_path(path))
                .ok()
                .and_then(|bytes| serde_json::from_slice::<QueuedDots>(&bytes).ok())
                .filter(|dots| dots.format == 1);
            for (id, hash, spots) in dots.map(|d| d.items).unwrap_or_default() {
                if let Some(item) = stored.queue.iter_mut().find(|i| i.id == id)
                    && request_hash(&item.request) == hash
                    && let Some(recipe) = item.request.recipe.as_mut()
                {
                    recipe.ground_spots = spots;
                }
            }''', '''        Ok(mut stored) => {
            let file = std::fs::read(strehl_edit::ground_spots_path(path)).ok();
            let extras = file
                .as_ref()
                .and_then(|bytes| serde_json::from_slice::<QueuedExtras>(bytes).ok())
                .filter(|extras| extras.format == 1);
            // A file this build cannot read is never ours to replace.
            let basis = match (&file, &extras) {
                (None, _) => ExtrasBasis::Absent,
                (Some(bytes), Some(_)) => ExtrasBasis::Read(sha256_hex(bytes)),
                (Some(_), None) => ExtrasBasis::Unknown,
            };
            for extra in extras.map(|e| e.items).unwrap_or_default() {
                if let Some(item) = stored.queue.iter_mut().find(|i| i.id == extra.id)
                    && request_hash(&item.request) == extra.request
                {
                    item.photo = extra.photo;
                    if let Some(recipe) = item.request.recipe.as_mut() {
                        recipe.ground_spots = extra.ground_spots;
                    }
                }
            }'''),
('''                paused: stored.paused,
                next_id,
                revision: 0,
            };''', '''                paused: stored.paused,
                next_id,
                revision: 0,
                extras: std::cell::RefCell::new(basis),
            };'''),
('''    let items: Vec<_> = queue
        .items
        .iter()
        .filter_map(|item| {
            let spots = &item.request.recipe.as_ref()?.ground_spots;
            (!spots.is_empty()).then(|| (item.id, request_hash(&item.request), spots.clone()))
        })
        .collect();
    let dots = strehl_edit::ground_spots_path(path);
    if items.is_empty() {
        let _ = std::fs::remove_file(&dots);
    } else {
        std::fs::write(&dots, serde_json::to_vec(&QueuedDots { format: 1, items })?)?;
    }''', '''    save_extras(path, queue)?;'''),
('''/// Saves when the queue or the history changed since the last save.''',
'''/// The queue's extras file: written, replaced or removed only when the file
/// on disk is the one this session read or wrote (or holds what is written).
fn save_extras(path: &Path, queue: &StackQueue) -> Result<()> {
    let items: Vec<QueuedExtra> = queue
        .items
        .iter()
        .filter_map(|item| {
            let ground_spots = item
                .request
                .recipe
                .as_ref()
                .map(|r| r.ground_spots.clone())
                .unwrap_or_default();
            (item.photo.is_some() || !ground_spots.is_empty()).then(|| QueuedExtra {
                id: item.id,
                request: request_hash(&item.request),
                photo: item.photo.clone(),
                ground_spots,
            })
        })
        .collect();
    let want = if items.is_empty() {
        None
    } else {
        Some(serde_json::to_vec(&QueuedExtras { format: 1, items })?)
    };
    let file = strehl_edit::ground_spots_path(path);
    let current = std::fs::read(&file).ok();
    let mut basis = queue.extras.borrow_mut();
    let ours = match (&*basis, &current) {
        (_, None) => true,
        (ExtrasBasis::Read(hash), Some(bytes)) => *hash == sha256_hex(bytes),
        (_, Some(bytes)) => want.as_ref() == Some(bytes),
    };
    if !ours {
        anyhow::ensure!(
            want.is_none(),
            "The queued edits were not saved: their file on disk is not the one this session read"
        );
        return Ok(());
    }
    match want {
        None => {
            if current.is_some() {
                std::fs::remove_file(&file)?;
            }
            *basis = ExtrasBasis::Absent;
        }
        Some(bytes) => {
            if current.as_ref() != Some(&bytes) {
                std::fs::write(&file, &bytes)?;
            }
            *basis = ExtrasBasis::Read(sha256_hex(&bytes));
        }
    }
    Ok(())
}

/// Saves when the queue or the history changed since the last save.'''),
])

AA = 'crates/strehl-ui/src/app-activities.rs'
patch(AA, [
('''        self.save_active_draft();
        self.status = match self.active_stack.map(|id| self.queue_stack(id)) {''',
 '''        self.save_active_draft();
        // The photograph an idle Start would carry the edits of; they are
        // read again when the queued run begins.
        let photo = self.start_edits().map(|(photo, _)| photo);
        self.status = match self
            .active_stack
            .map(|id| self.queue_stack_with(id, photo.clone()))
        {'''),
('''    /// Queue a catalog stack with its saved recipe (`StackDraft`), without
    /// opening it. Returns the queue id.
    pub(super) fn queue_stack(
        &mut self,
        id: crate::workspace_history::NodeId,
    ) -> anyhow::Result<u64> {''', '''    /// Queue a catalog stack with its saved recipe (`StackDraft`), without
    /// opening it. Returns the queue id.
    pub(super) fn queue_stack(
        &mut self,
        id: crate::workspace_history::NodeId,
    ) -> anyhow::Result<u64> {
        self.queue_stack_with(id, None)
    }

    /// `queue_stack`, carrying the edits of `photo` (a queued Start): frozen
    /// now, and read again from the photograph when the run begins.
    pub(super) fn queue_stack_with(
        &mut self,
        id: crate::workspace_history::NodeId,
        photo: Option<PathBuf>,
    ) -> anyhow::Result<u64> {'''),
('''            settings: draft.settings.clone(),
            retain_master: true,
            recipe: None,
        };''', '''            settings: draft.settings.clone(),
            retain_master: true,
            recipe: photo.as_ref().and_then(|photo| self.edits_of(photo)),
        };'''),
('''        self.activity_hub.queue.enqueue(
            QueueEntry {
                stack: id,
                title,
                planes,
                estimate_seconds: estimate,
            },
            &request,
            run,
            crate::workspace_history::timestamp(),
        )
    }''', '''        let queued = self.activity_hub.queue.enqueue(
            QueueEntry {
                stack: id,
                title,
                planes,
                estimate_seconds: estimate,
            },
            &request,
            run,
            crate::workspace_history::timestamp(),
        )?;
        if let Some(photo) = photo {
            self.activity_hub.queue.set_photo(queued, photo);
        }
        Ok(queued)
    }

    /// The photograph and edits an idle Start carries: the open photograph's
    /// current edits when it is the stack's result (`start_render`).
    pub(super) fn start_edits(&self) -> Option<(PathBuf, strehl_edit::DevelopmentRecipe)> {
        (self.controls.settings.session.is_none()
            && self.editor.loaded.is_some()
            && self.editor.path == self.result)
            .then(|| self.result.clone())
            .flatten()
            .map(|photo| (photo, self.editor.recipe.clone()))
    }

    /// The current edits of `photo`: the editor's when it holds it (unsaved
    /// edits included, as an idle Start reads them), else the edits and dots
    /// saved beside it.
    fn edits_of(&self, photo: &Path) -> Option<strehl_edit::DevelopmentRecipe> {
        if self.editor.loaded.is_some() && self.editor.path.as_deref() == Some(photo) {
            return Some(self.editor.recipe.clone());
        }
        crate::edit_workspace::read_saved_edits(photo)
    }'''),
('''        let mut run = item.run;
        run.created = crate::workspace_history::timestamp();
        let request: RenderRequest = item.request.into();''', '''        let mut run = item.run;
        run.created = crate::workspace_history::timestamp();
        let photo = item.photo.clone();
        let mut request: RenderRequest = item.request.into();
        // A queued Start reads its photograph's edits now, as an idle Start
        // does at its press; the edits frozen at the queueing stand in only
        // when the photograph's cannot be read.
        if let Some(recipe) = photo.and_then(|photo| self.edits_of(&photo)) {
            request.recipe = Some(recipe);
        }'''),
])

AP = 'crates/strehl-ui/src/app.rs'
patch(AP, [
('''            recipe: (self.controls.settings.session.is_none()
                && self.editor.loaded.is_some()
                && self.editor.path == self.result)
                .then(|| self.editor.recipe.clone()),
        };
        self.launch_render(request);''', '''            recipe: self.start_edits().map(|(_, recipe)| recipe),
        };
        self.launch_render(request);'''),
])

ED = 'crates/strehl-ui/src/edit-workspace.rs'
patch(ED, [
('''            let spots = open_ground_spots(&sidecar, edits_read, &mut recipe, &mut warnings);''',
 '''            let spots = open_ground_spots(
                &sidecar,
                edits_read,
                [image.width, image.height],
                &mut recipe,
                &mut warnings,
            );'''),
('''fn open_ground_spots(
    edits: &Path,
    edits_read: bool,
    recipe: &mut DevelopmentRecipe,
    warnings: &mut Vec<String>,
) -> SpotsLoad {''', '''fn open_ground_spots(
    edits: &Path,
    edits_read: bool,
    frame: [u32; 2],
    recipe: &mut DevelopmentRecipe,
    warnings: &mut Vec<String>,
) -> SpotsLoad {'''),
('''        Ok(_) if !edits_read => {
            recipe.ground_spots.clear();
            warnings.push(ORPHAN_SPOTS_WARNING.into());
            held(ORPHAN_SPOTS_STATUS)
        }''', '''        Ok(_) if !edits_read => {
            recipe.ground_spots.clear();
            warnings.push(ORPHAN_SPOTS_WARNING.into());
            held(ORPHAN_SPOTS_STATUS)
        }
        Ok((spots, _)) if spots.iter().any(|s| s.frame != frame) => {
            recipe.ground_spots.clear();
            warnings.push(SIZE_SPOTS_WARNING.into());
            held(SIZE_SPOTS_STATUS)
        }'''),
('''/// The tool's words while the photograph's dots have no edits file.''',
 '''/// The load warning when the dots were made on a picture of another size.
pub(crate) const SIZE_SPOTS_WARNING: &str = "Cleared dust dots were found beside this photograph that \\
     were made on a picture of another size. They are kept on disk as they are and not applied, and \\
     no dot can be cleared here.";

/// The tool's words while the dots were made on a picture of another size.
pub(crate) const SIZE_SPOTS_STATUS: &str = "this photograph's dots were made on a picture of another \\
     size: they are kept and not applied, so clearing is off";

/// A photograph's saved edits with their dots, read without opening it (a
/// queued Start whose photograph is not open). `None` when the edits file is
/// missing or unreadable; dots that would be held at opening are left out.
pub(crate) fn read_saved_edits(photo: &Path) -> Option<DevelopmentRecipe> {
    let edits = recipe_path(photo);
    let mut recipe: DevelopmentRecipe =
        serde_json::from_slice(&read_bounded(&edits, 2 * 1024 * 1024).ok()?).ok()?;
    recipe.validate().ok()?;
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
    Some(recipe)
}

/// The tool's words while the photograph's dots have no edits file.'''),
('''                Ok(revision) => {
                    self.saved_revision = Some(revision);
                    if revision == self.revision''', '''                Ok(revision) => {
                    self.saved_revision = Some(revision);
                    self.clear_save_error();
                    if revision == self.revision'''),
('''            save_recipe_for(&self.spot_bases, &recipe_path(&path), &self.recipe)?;
            self.saved_revision = Some(self.revision);''', '''            save_recipe_for(&self.spot_bases, &recipe_path(&path), &self.recipe)?;
            self.saved_revision = Some(self.revision);
            self.clear_save_error();'''),
('''    /// Start measuring the ground key of the open photograph on a worker.''',
 '''    /// A save succeeded: the line a refused or failed save left goes.
    fn clear_save_error(&mut self) {
        if self
            .error
            .as_deref()
            .is_some_and(|e| e.starts_with("Saving edits"))
        {
            self.error = None;
        }
    }

    /// Start measuring the ground key of the open photograph on a worker.'''),
])
print('ok')
