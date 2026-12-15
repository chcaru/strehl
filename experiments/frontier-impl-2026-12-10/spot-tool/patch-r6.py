"""Round 6 (2026-12-14): the engine gets the recipe only for a repair; the activity file holds no recipe;
held dots can be moved aside."""


def patch(p, pairs):
    s = open(p, encoding='utf-8').read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, a)
        s = s.replace(a, b)
    open(p, 'w', encoding='utf-8', newline='\n').write(s)


JB = 'crates/strehl-ui/src/jobs.rs'
patch(JB, [
('''/// When the engine gets the run's recipe as `--region-recipe`.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) enum RegionRecipeSending {
    Repairs,
    Always,
}

impl RegionRecipeSending {
    pub(crate) fn from_env_value(value: Option<&str>) -> Self {
        let _ = value;
        Self::Always
    }
}

pub(crate) fn render_command_with(
    request: &RenderRequest,
    source: &Path,
    partial: &Path,
    sending: RegionRecipeSending,
) -> Result<Command> {
    let _ = sending;
    render_command(request, source, partial)
}

pub(crate) fn render_command(
    request: &RenderRequest,
    source: &Path,
    partial: &Path,
) -> Result<Command> {''', '''/// The switch that restores the old sending of every recipe (`always`).
pub(crate) const REGION_RECIPE_ENV: &str = "STREHL_REGION_RECIPE";

/// When the engine gets the run's recipe as `--region-recipe` (lane
/// spot-tool, round 6). The engine reads it only for enabled source-range
/// regions (`merge_cmd/region-repair.rs` `Repairs::regions`), and on a
/// pixel-shift stack its presence alone turns colour carry off and, with it,
/// the optical restoration (`colour-carry.rs` and `optical-restore.rs`
/// `activate_if_requested`: "region repair is on"). A development (crop,
/// heals, look, ground key, dots) is applied when the photograph is
/// developed, never at stacking.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) enum RegionRecipeSending {
    /// Only a recipe with an enabled source-range region (the default).
    Repairs,
    /// Any recipe, as before (`STREHL_REGION_RECIPE=always`).
    Always,
}

impl RegionRecipeSending {
    pub(crate) fn from_env_value(value: Option<&str>) -> Self {
        match value.map(str::trim) {
            Some("always") => Self::Always,
            _ => Self::Repairs,
        }
    }

    fn sends(self, recipe: &strehl_edit::DevelopmentRecipe) -> bool {
        self == Self::Always || recipe.has_source_repairs()
    }
}

pub(crate) fn render_command(
    request: &RenderRequest,
    source: &Path,
    partial: &Path,
) -> Result<Command> {
    let sending = RegionRecipeSending::from_env_value(
        std::env::var(REGION_RECIPE_ENV).ok().as_deref(),
    );
    render_command_with(request, source, partial, sending)
}

pub(crate) fn render_command_with(
    request: &RenderRequest,
    source: &Path,
    partial: &Path,
    sending: RegionRecipeSending,
) -> Result<Command> {'''),
('''    // Temporal mode refuses the repair consumer. A development-only recipe
    // stays saved beside the output, without sending an inert repair argument.
    // An enabled source-range repair was explicitly refused above.
    if request.recipe.is_some() && !request.settings.temporal_energy {''',
 '''    // Temporal mode refuses the repair consumer. A development-only recipe
    // stays saved beside the output, without sending an inert repair argument
    // (which would turn colour carry and the restoration off). An enabled
    // source-range repair was explicitly refused above in temporal mode.
    if request.recipe.as_ref().is_some_and(|r| sending.sends(r))
        && !request.settings.temporal_energy
    {'''),
])

AQ = 'crates/strehl-ui/src/activity-queue.rs'
patch(AQ, [
('''    #[serde(default)]
    photo: Option<PathBuf>,
    #[serde(default)]
    ground_spots: Vec<strehl_edit::GroundSpot>,
}''', '''    #[serde(default)]
    photo: Option<PathBuf>,
    /// The request's recipe, kept here rather than in the activity file: an
    /// older build refuses that whole file on a recipe field it does not know.
    /// Kept as raw JSON, so a recipe this build cannot read costs only itself.
    #[serde(default)]
    recipe: Option<serde_json::Value>,
    #[serde(default)]
    ground_spots: Vec<strehl_edit::GroundSpot>,
}'''),
('''fn request_hash(request: &FrozenRequest) -> String {
    sha256_hex(&serde_json::to_vec(request).unwrap_or_default())
}''', '''/// The stored request's identity, recipe left out (it is not stored there).
fn request_hash(request: &FrozenRequest) -> String {
    let stored = FrozenRequest {
        recipe: None,
        ..request.clone()
    };
    sha256_hex(&serde_json::to_vec(&stored).unwrap_or_default())
}'''),
('''                {
                    item.photo = extra.photo;
                    if let Some(recipe) = item.request.recipe.as_mut() {
                        recipe.ground_spots = extra.ground_spots;
                    }
                }''', '''                {
                    item.photo = extra.photo;
                    // A recipe from the activity file is one written before
                    // this round; the extras file's wins, and one this build
                    // cannot read leaves the run to read the photograph's.
                    if let Some(value) = extra.recipe {
                        item.request.recipe =
                            serde_json::from_value::<strehl_edit::DevelopmentRecipe>(value)
                                .ok()
                                .filter(|r| r.validate().is_ok());
                    }
                    if let Some(recipe) = item.request.recipe.as_mut() {
                        recipe.ground_spots = extra.ground_spots;
                    }
                }'''),
('''        queue: queue.items.iter().cloned().collect(),''', '''        // No recipe in this file: it lives in the extras file.
        queue: queue
            .items
            .iter()
            .map(|item| {
                let mut item = item.clone();
                item.request.recipe = None;
                item
            })
            .collect(),'''),
('''            let ground_spots = item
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
            })''', '''            let recipe = item.request.recipe.as_ref()?;
            Some(QueuedExtra {
                id: item.id,
                request: request_hash(&item.request),
                photo: item.photo.clone(),
                recipe: serde_json::to_value(recipe).ok(),
                ground_spots: recipe.ground_spots.clone(),
            })'''),
])

ED = 'crates/strehl-ui/src/edit-workspace.rs'
patch(ED, [
('''    pub basis: SpotsBasis,
    pub held: Option<String>,
}''', '''    pub basis: SpotsBasis,
    pub held: Option<String>,
    /// Held dots that can be moved aside (orphans, another size): how many.
    pub held_count: Option<usize>,
}'''),
('''    let held = |status: &str| SpotsLoad {
        basis: SpotsBasis::Held,
        held: Some(status.into()),
    };
    if !path.exists() {
        // A recipe saved by the lane's first build may hold its dots inline.
        return SpotsLoad {
            basis: SpotsBasis::Absent,
            held: None,
        };
    }''', '''    let held = |status: &str, count: Option<usize>| SpotsLoad {
        basis: SpotsBasis::Held,
        held: Some(status.into()),
        held_count: count,
    };
    if !path.exists() {
        // A recipe saved by the lane's first build may hold its dots inline.
        return SpotsLoad {
            basis: SpotsBasis::Absent,
            held: None,
            held_count: None,
        };
    }'''),
('''            held(UNREAD_SPOTS_STATUS)''', '''            held(UNREAD_SPOTS_STATUS, None)'''),
('''        Ok(_) if !edits_read => {
            recipe.ground_spots.clear();
            warnings.push(ORPHAN_SPOTS_WARNING.into());
            held(ORPHAN_SPOTS_STATUS)
        }
        Ok((spots, _)) if spots.iter().any(|s| s.frame != frame) => {
            recipe.ground_spots.clear();
            warnings.push(SIZE_SPOTS_WARNING.into());
            held(SIZE_SPOTS_STATUS)
        }
        Ok((spots, hash)) => {
            recipe.ground_spots = spots;
            SpotsLoad {
                basis: SpotsBasis::Read(hash),
                held: None,
            }
        }''', '''        Ok((spots, _)) if !edits_read => {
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
                held: None,
                held_count: None,
            }
        }'''),
('''    /// The photograph's dots file is held (unreadable, or its edits file is
    /// missing): kept as it was, and the tool clears nothing; its words.
    pub(crate) spots_held: Option<String>,''', '''    /// The photograph's dots file is held (unreadable, or its edits file is
    /// missing): kept as it was, and the tool clears nothing; its words.
    pub(crate) spots_held: Option<String>,
    /// How many held dots can be moved aside (orphans, another size).
    held_count: Option<usize>,
    /// "Discard these dots" was pressed once and waits for its answer.
    pub(crate) discard_asking: bool,'''),
('''                    self.spots_held = loaded.spots.held.clone();''', '''                    self.spots_held = loaded.spots.held.clone();
                    self.held_count = loaded.spots.held_count;'''),
('''    pub(crate) fn held_spot_count(&self) -> Option<usize> {
        None
    }

    pub(crate) fn discard_held_spots(&mut self) -> anyhow::Result<PathBuf> {
        anyhow::bail!("not built")
    }''', '''    /// Held dots that "Discard these dots" can move aside: how many.
    pub(crate) fn held_spot_count(&self) -> Option<usize> {
        self.held_count
            .filter(|_| self.spots_held.is_some() && self.loaded.is_some())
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
            .insert(edits, SpotsBasis::Absent);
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
    }'''),
])

SD = 'crates/strehl-ui/src/app-station-develop.rs'
patch(SD, [
('''        for warning in &self.editor.warnings {
            ui.label(egui::RichText::new(warning).size(12.0).color(t.ink3));
        }
        if self.editor.has_recovery() {''', '''        for warning in &self.editor.warnings {
            ui.label(egui::RichText::new(warning).size(12.0).color(t.ink3));
        }
        // Held dots (no edits, or another size): move their file aside, once
        // asked, never deleted (lane spot-tool).
        if let Some(count) = self.editor.held_spot_count() {
            let pal = self.edit_pane.develop.palette;
            let dots = if count == 1 { "dot" } else { "dots" };
            if self.editor.discard_asking {
                let text = format!(
                    "Discard {count} held dust {dots}? Their file is moved aside under a dated name in \\
                     the same folder; it is not deleted."
                );
                match style::notice_line(ui, &pal, style::Mark::Warn, &text, &["Move aside", "Keep"]) {
                    Some(0) => {
                        if let Err(error) = self.editor.discard_held_spots() {
                            self.edit_pane.develop.notice = Some(error.to_string());
                        }
                    }
                    Some(_) => self.editor.discard_asking = false,
                    None => {}
                }
            } else if style::notice_line(
                ui,
                &pal,
                style::Mark::Warn,
                &format!("{count} held dust {dots} are not applied here"),
                &["Discard these dots"],
            )
            .is_some()
            {
                self.editor.discard_asking = true;
            }
        }
        if self.editor.has_recovery() {'''),
])
print('ok')
