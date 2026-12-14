"""Round 2 (2026-12-13): the desktop keeps ground spots in their own file beside every recipe file."""


def patch(p, pairs):
    s = open(p, encoding='utf-8').read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, a)
        s = s.replace(a, b)
    open(p, 'w', encoding='utf-8', newline='\n').write(s)


ED = 'crates/strehl-ui/src/edit-workspace.rs'
patch(ED, [
('''fn save_recipe(path: &Path, recipe: &DevelopmentRecipe) -> anyhow::Result<()> {
    write_json_atomic(path, &recipe_bytes(recipe)?)
}''', '''/// The recipe file, and beside it the ground spots' own file (written first;
/// removed when there are none). The recipe file never holds the dots, so it
/// is the bytes an older build writes and reads.
fn save_recipe(path: &Path, recipe: &DevelopmentRecipe) -> anyhow::Result<()> {
    let bytes = recipe_bytes(recipe)?;
    save_ground_spots(path, &recipe.ground_spots)?;
    write_json_atomic(path, &bytes)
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
}'''),
('''            Ok(LoadedPhoto {
                coverage,
                image,''', '''            // The dots live in their own file; a recipe saved by the lane's
            // first build may still hold them inline, and those win.
            let mut recipe = recipe;
            if recipe.ground_spots.is_empty() {
                match load_ground_spots(&sidecar) {
                    Ok(spots) => recipe.ground_spots = spots,
                    Err(_) => warnings.push(
                        "The cleared dust dots could not be read; the photograph opens without them."
                            .into(),
                    ),
                }
            }
            Ok(LoadedPhoto {
                coverage,
                image,'''),
])

RC = 'crates/strehl-ui/src/edit-recovery.rs'
patch(RC, [
('''        if let Some(file) = self.recovery_files.remove(path) {
            // A failed cleanup cannot lose edits: the sidecar has already been
            // saved and startup offers any leftover record explicitly.
            let _ = std::fs::remove_file(file);
        }''', '''        if let Some(file) = self.recovery_files.remove(path) {
            // A failed cleanup cannot lose edits: the sidecar has already been
            // saved and startup offers any leftover record explicitly.
            let _ = std::fs::remove_file(strehl_edit::ground_spots_path(&file));
            let _ = std::fs::remove_file(file);
        }'''),
('''            let record = Record {
                version: 1,
                photograph,
                recipe,
            };''', '''            // The dots beside the record, never in it: an older build reads
            // these records too.
            save_ground_spots(&file, &recipe.ground_spots)
                .context("Saving recovered dust dots")?;
            let record = Record {
                version: 1,
                photograph,
                recipe,
            };'''),
('''                let record: Record = serde_json::from_slice(&bytes)?;''', '''                let mut record: Record = serde_json::from_slice(&bytes)?;
                if record.recipe.ground_spots.is_empty() {
                    record.recipe.ground_spots = load_ground_spots(&entry.path())?;
                }'''),
])

PH = 'crates/strehl-ui/src/photo-history.rs'
patch(PH, [
('''    fs::create_dir_all(root)?;
    let destination = payload_path(root, &version.id)?;
    let temporary = root.join(format!("{}.pending", version.id));''', '''    fs::create_dir_all(root)?;
    let destination = payload_path(root, &version.id)?;
    // The dots beside the payload, before it is published; never in it, so
    // an older build still reads this version.
    crate::edit_workspace::write_new_ground_spots(&destination, &recipe.ground_spots)?;
    let temporary = root.join(format!("{}.pending", version.id));'''),
('''    saved.recipe.validate()?;
    Ok(saved.recipe)''', '''    saved.recipe.validate()?;
    let mut recipe = saved.recipe;
    if recipe.ground_spots.is_empty() {
        recipe.ground_spots =
            crate::edit_workspace::load_ground_spots(&payload_path(root, &record.id)?)?;
    }
    Ok(recipe)'''),
])

JB = 'crates/strehl-ui/src/jobs.rs'
patch(JB, [
('''                file.write_all(&bytes)?;
                file.sync_all()?;
            }
        }''', '''                file.write_all(&bytes)?;
                file.sync_all()?;
            }
            // The new run's photograph keeps its cleared dust dots.
            crate::edit_workspace::write_new_ground_spots(
                &directory.join("result.strehl-edits.json"),
                &recipe.ground_spots,
            )?;
        }'''),
])

AD = 'crates/strehl-ui/src/app-develop.rs'
patch(AD, [
('''                    std::io::Write::write_all(&mut file, &bytes)?;
                    file.sync_all()?;
                }
                Ok(output)''', '''                    std::io::Write::write_all(&mut file, &bytes)?;
                    file.sync_all()?;
                    crate::edit_workspace::write_new_ground_spots(&sidecar, &recipe.ground_spots)?;
                }
                Ok(output)'''),
('''        let recipe_json = serde_json::to_vec_pretty(&recipe)?;''', '''        let recipe_json = serde_json::to_vec_pretty(&recipe)?;
        let ground_spots = recipe.ground_spots.clone();'''),
('''            let context = BatchContext {
                job,
                recipe_json,''', '''            let context = BatchContext {
                job,
                recipe_json,
                ground_spots,'''),
])

EX = 'crates/strehl-ui/src/export-station.rs'
patch(EX, [
('''    pub recipe_json: Vec<u8>,
    pub um_per_px: Option<f64>,''', '''    pub recipe_json: Vec<u8>,
    /// Written beside an archive's recipe in their own file (lane spot-tool).
    pub ground_spots: Vec<strehl_edit::GroundSpot>,
    pub um_per_px: Option<f64>,'''),
('''                    out.write_all(&context.recipe_json)?;
                    out.sync_all()?;
                    Ok(None)''', '''                    out.write_all(&context.recipe_json)?;
                    out.sync_all()?;
                    crate::edit_workspace::write_new_ground_spots(recipe, &context.ground_spots)?;
                    Ok(None)'''),
])

AG = 'crates/strehl-ui/src/app-agent.rs'
patch(AG, [
('''"development":self.editor.recipe,''', '''"development":self.editor.recipe,"ground_spots":self.editor.recipe.ground_spots.len(),'''),
('''                self.editor.replace(recipe)?;
            }
            SetAdjustments {''', '''                // The wire recipe never carries the dust dots (their own
                // file holds them); `restore_ground_spots` removes them.
                if recipe.ground_spots.is_empty() {
                    recipe.ground_spots.clone_from(&self.editor.recipe.ground_spots);
                }
                self.editor.replace(recipe)?;
            }
            SetAdjustments {'''),
])
print('ok')
