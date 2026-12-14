"""Round 4 (2026-12-14): the review's three open defects.

(3) A save never deletes or replaces a dots file it did not read: each photograph's dots file has a basis
(absent, read with this hash, held, unknown) and a save checks the file on disk against it.
(2) Dots whose edits file is missing or unreadable are held: kept on disk, shown, not applied.
(1) The activity file's queued requests keep their dots in a file of their own, matched by queue id and a
hash of the stored request.
"""
import re


def patch(p, pairs):
    s = open(p, encoding='utf-8').read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, a)
        s = s.replace(a, b)
    open(p, 'w', encoding='utf-8', newline='\n').write(s)


ED = 'crates/strehl-ui/src/edit-workspace.rs'
patch(ED, [
('''    pub source: PathBuf,
    pub warnings: Vec<String>,
}''', '''    pub source: PathBuf,
    pub warnings: Vec<String>,
    /// What the opening found of the dots file (lane spot-tool).
    pub spots: SpotsLoad,
}

/// What this session knows of a photograph's dots file (lane spot-tool). A
/// save deletes or replaces the file only when it is the one this session
/// read or wrote.
#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub(crate) enum SpotsBasis {
    /// Nothing known: an existing file is kept unless it holds what is written.
    #[default]
    Unknown,
    /// There was no dots file.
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
}

/// Each edits file's dots basis, shared with the save worker.
pub(crate) type SpotBases =
    Arc<std::sync::Mutex<BTreeMap<PathBuf, SpotsBasis>>>;'''),
('''    /// The photograph's dots file exists but this build cannot read it: it is
    /// kept as it was, and the tool clears nothing (lane spot-tool).
    pub(crate) spots_unread: bool,''', '''    /// The photograph's dots file is held (unreadable, or its edits file is
    /// missing): kept as it was, and the tool clears nothing; its words.
    pub(crate) spots_held: Option<String>,
    /// Each edits file's dots basis (kept across photographs, like recoveries).
    pub(crate) spot_bases: SpotBases,'''),
('''        let ground_largest_only = self.ground_largest_only;
        *self = Self {
            ground_largest_only,''', '''        let ground_largest_only = self.ground_largest_only;
        let spot_bases = Arc::clone(&self.spot_bases);
        *self = Self {
            ground_largest_only,
            spot_bases,'''),
('''            save_recipe(&recipe_path(&path), &self.recipe)?;
            self.saved_revision = Some(self.revision);''', '''            save_recipe_for(&self.spot_bases, &recipe_path(&path), &self.recipe)?;
            self.saved_revision = Some(self.revision);'''),
('''            match save_recipe(&recipe_path(&path), &self.recoveries[&path]) {''',
 '''            match save_recipe_for(&self.spot_bases, &recipe_path(&path), &self.recoveries[&path]) {'''),
('''            let recipe = self.recipe.clone();
            let revision = self.revision;
            self.saving = Some(spawn_task("strehl-edit-save", move |_| {
                save_recipe(&path, &recipe)?;''', '''            let recipe = self.recipe.clone();
            let revision = self.revision;
            let bases = Arc::clone(&self.spot_bases);
            self.saving = Some(spawn_task("strehl-edit-save", move |_| {
                save_recipe_for(&bases, &path, &recipe)?;'''),
# loader: know whether the edits were read
('''            let mut warnings = Vec::new();
            let recipe = match read_bounded(&sidecar, 2 * 1024 * 1024) {
                Ok(bytes) => {
                    match serde_json::from_slice::<DevelopmentRecipe>(&bytes) {
                        Ok(recipe) if recipe.validate().is_ok() => {
                            seed_ground_key(&image, recipe, robust)
                        }''', '''            let mut warnings = Vec::new();
            let mut edits_read = false;
            let recipe = match read_bounded(&sidecar, 2 * 1024 * 1024) {
                Ok(bytes) => {
                    match serde_json::from_slice::<DevelopmentRecipe>(&bytes) {
                        Ok(recipe) if recipe.validate().is_ok() => {
                            edits_read = true;
                            seed_ground_key(&image, recipe, robust)
                        }'''),
('''            // The dots live in their own file; a recipe saved by the lane's
            // first build may still hold them inline, and those win.
            let mut recipe = recipe;
            if recipe.ground_spots.is_empty() {
                match load_ground_spots(&sidecar) {
                    Ok(spots) => recipe.ground_spots = spots,
                    Err(_) => warnings.push(UNREAD_SPOTS_WARNING.into()),
                }
            }
            Ok(LoadedPhoto {
                coverage,
                image,
                preview,
                recipe,
                source,
                warnings,
            })''', '''            let mut recipe = recipe;
            let spots = open_ground_spots(&sidecar, edits_read, &mut recipe, &mut warnings);
            Ok(LoadedPhoto {
                coverage,
                image,
                preview,
                recipe,
                source,
                warnings,
                spots,
            })'''),
('''                    self.spots_unread = loaded.warnings.iter().any(|w| w == UNREAD_SPOTS_WARNING);''',
 '''                    self.spots_held = loaded.spots.held.clone();
                    if let Some(path) = &self.path {
                        self.spot_bases
                            .lock()
                            .unwrap_or_else(std::sync::PoisonError::into_inner)
                            .insert(recipe_path(path), loaded.spots.basis.clone());
                    }'''),
('''        if self.spots_unread {
            return Ok(UNREAD_SPOTS_STATUS.into());
        }''', '''        if let Some(held) = &self.spots_held {
            return Ok(held.clone());
        }'''),
('''            I::RestoreAllGround if self.spots_unread => {
                self.spot_status = Some(UNREAD_SPOTS_STATUS.into());
            }''', '''            I::RestoreAllGround if self.spots_held.is_some() => {
                self.spot_status = self.spots_held.clone();
            }'''),
('''/// The recipe file, and beside it the ground spots' own file (written first;
/// removed when there are none). The recipe file never holds the dots, so it
/// is the bytes an older build writes and reads.
fn save_recipe(path: &Path, recipe: &DevelopmentRecipe) -> anyhow::Result<()> {
    let bytes = recipe_bytes(recipe)?;
    save_ground_spots(path, &recipe.ground_spots)?;
    write_json_atomic(path, &bytes)
}''', '''/// The load warning when the photograph's dots file has no readable edits.
pub(crate) const ORPHAN_SPOTS_WARNING: &str = "Cleared dust dots were found beside this photograph \\
     without its edits file (removed, or unreadable). They are kept on disk as they are and not \\
     applied, and no dot can be cleared here; put the edits file back to use them.";

/// The tool's words while the photograph's dots have no edits file.
pub(crate) const ORPHAN_SPOTS_STATUS: &str =
    "this photograph's dots have no edits file: they are kept and not applied, so clearing is off";

/// The dots file at opening: applied with readable edits; held (kept, not
/// applied) when it cannot be read or its edits file is missing or unreadable.
fn open_ground_spots(
    edits: &Path,
    edits_read: bool,
    recipe: &mut DevelopmentRecipe,
    warnings: &mut Vec<String>,
) -> SpotsLoad {
    let path = strehl_edit::ground_spots_path(edits);
    let held = |status: &str| SpotsLoad {
        basis: SpotsBasis::Held,
        held: Some(status.into()),
    };
    if !path.exists() {
        // A recipe saved by the lane's first build may hold its dots inline.
        return SpotsLoad {
            basis: SpotsBasis::Absent,
            held: None,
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
            held(UNREAD_SPOTS_STATUS)
        }
        Ok(_) if !edits_read => {
            recipe.ground_spots.clear();
            warnings.push(ORPHAN_SPOTS_WARNING.into());
            held(ORPHAN_SPOTS_STATUS)
        }
        Ok((spots, hash)) => {
            recipe.ground_spots = spots;
            SpotsLoad {
                basis: SpotsBasis::Read(hash),
                held: None,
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
/// file here: an existing one is kept unless it holds what is written.
fn save_recipe(path: &Path, recipe: &DevelopmentRecipe) -> anyhow::Result<()> {
    save_recipe_checked(path, recipe, &mut SpotsBasis::Unknown)
}

/// `save_recipe` against the edits file's basis in `bases`.
fn save_recipe_for(
    bases: &SpotBases,
    path: &Path,
    recipe: &DevelopmentRecipe,
) -> anyhow::Result<()> {
    let mut bases = bases
        .lock()
        .unwrap_or_else(std::sync::PoisonError::into_inner);
    save_recipe_checked(path, recipe, bases.entry(path.to_path_buf()).or_default())
}

fn save_recipe_checked(
    path: &Path,
    recipe: &DevelopmentRecipe,
    basis: &mut SpotsBasis,
) -> anyhow::Result<()> {
    let bytes = recipe_bytes(recipe)?;
    save_ground_spots_checked(path, &recipe.ground_spots, basis)?;
    write_json_atomic(path, &bytes)
}

/// Write, replace or remove the dots file beside `recipe_file` only when it
/// is the file `basis` knows (or holds what is written); a file this session
/// did not read is never deleted, and dots are never written over it.
fn save_ground_spots_checked(
    recipe_file: &Path,
    spots: &[strehl_edit::GroundSpot],
    basis: &mut SpotsBasis,
) -> anyhow::Result<()> {
    let path = strehl_edit::ground_spots_path(recipe_file);
    let current = match read_bounded(&path, 2 * 1024 * 1024) {
        Ok(bytes) => Some(Some(bytes)),
        Err(_) if !path.exists() => None,
        // There, but not readable here: never ours.
        Err(_) => Some(None),
    };
    let want = if spots.is_empty() {
        None
    } else {
        Some(ground_spots_bytes(spots)?)
    };
    let ours = match (&*basis, &current) {
        (SpotsBasis::Held, _) => false,
        (_, None) => true,
        (_, Some(None)) => false,
        (SpotsBasis::Read(hash), Some(Some(bytes))) => {
            *hash == sha256_hex(bytes) || want.as_ref() == Some(bytes)
        }
        (_, Some(Some(bytes))) => want.as_ref() == Some(bytes),
    };
    if !ours {
        anyhow::ensure!(
            spots.is_empty(),
            "The dust dots were not saved: their file on disk is not the one this photograph opened \\
             with, and it is kept as it is"
        );
        return Ok(());
    }
    match want {
        None => {
            if current.is_some() {
                std::fs::remove_file(&path)?;
            }
            *basis = SpotsBasis::Absent;
        }
        Some(bytes) => {
            if current != Some(Some(bytes.clone())) {
                write_json_atomic(&path, &bytes)?;
            }
            *basis = SpotsBasis::Read(sha256_hex(&bytes));
        }
    }
    Ok(())
}'''),
])

# Every LoadedPhoto literal gains `spots: Default::default()`.
import glob
for p in sorted(glob.glob('crates/strehl-ui/src/*.rs')):
    s = open(p, encoding='utf-8').read()
    out, i, changed = [], 0, False
    for m in re.finditer(r'LoadedPhoto \{', s):
        start = m.end()
        if s[m.start() - 7:m.start()] == 'struct ' or p.endswith('edit-workspace.rs') and 'spots,\n            })' in s[start:start + 400]:
            continue
        depth, j = 1, start
        while depth:
            if s[j] == '{':
                depth += 1
            elif s[j] == '}':
                depth -= 1
            j += 1
        body = s[start:j - 1]
        if 'spots' in body:
            continue
        indent = re.search(r'\n([ \t]*)\S[^\n]*\n[ \t]*$', s[start:j])
        close_line = s.rfind('\n', 0, j - 1)
        field_indent = (indent.group(1) if indent else '    ')
        out.append(s[i:close_line])
        out.append('\n' + field_indent + 'spots: Default::default(),')
        i = close_line
        changed = True
    if changed:
        out.append(s[i:])
        open(p, 'w', encoding='utf-8', newline='\n').write(''.join(out))
        print('literals', p)
print('ok')
