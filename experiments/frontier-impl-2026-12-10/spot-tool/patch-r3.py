"""Round 3: an unread dots file is kept as it was; the tool clears nothing while it is unread."""


def patch(p, pairs):
    s = open(p, encoding='utf-8').read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, a)
        s = s.replace(a, b)
    open(p, 'w', encoding='utf-8', newline='\n').write(s)


ED = 'crates/strehl-ui/src/edit-workspace.rs'
patch(ED, [
# the warning, said plainly, in one constant the publisher can recognise
('''                    Err(_) => warnings.push(
                        "The cleared dust dots could not be read; the photograph opens without them."
                            .into(),
                    ),''', '''                    Err(_) => warnings.push(UNREAD_SPOTS_WARNING.into()),'''),
('''/// The tool's words while the photograph's dots file cannot be read.''',
 '''/// The load warning when the photograph's dots file cannot be read.
pub(crate) const UNREAD_SPOTS_WARNING: &str = "The cleared dust dots could not be read (a damaged file, or \\
     one from a newer build). The photograph opens with its other edits and without the dots; their \\
     file is kept as it was, and no dot can be cleared here until a build that reads it opens it.";

/// The tool's words while the photograph's dots file cannot be read.'''),
('''                    self.warnings = loaded.warnings.clone();
                    self.loaded = Some(loaded);''', '''                    self.warnings = loaded.warnings.clone();
                    self.spots_unread = loaded.warnings.iter().any(|w| w == UNREAD_SPOTS_WARNING);
                    self.loaded = Some(loaded);'''),
# the file is never removed or replaced while unread
('''    let path = strehl_edit::ground_spots_path(recipe_file);
    if spots.is_empty() {
        return match std::fs::remove_file(&path) {''', '''    let path = strehl_edit::ground_spots_path(recipe_file);
    if path.exists() && load_ground_spots(recipe_file).is_err() {
        // A file this build cannot read is kept as it was, for the build
        // that can; dots are never written over it.
        anyhow::ensure!(spots.is_empty(), "{UNREAD_SPOTS_STATUS}");
        return Ok(());
    }
    if spots.is_empty() {
        return match std::fs::remove_file(&path) {'''),
# the tool refuses while unread
('''        let Some(loaded) = &self.loaded else {
            anyhow::bail!("Open a completed photograph first");
        };
        if let Some(index) = self.recipe.ground_spot_at(at, f64::from(reach_px)) {''', '''        let Some(loaded) = &self.loaded else {
            anyhow::bail!("Open a completed photograph first");
        };
        if self.spots_unread {
            return Ok(UNREAD_SPOTS_STATUS.into());
        }
        if let Some(index) = self.recipe.ground_spot_at(at, f64::from(reach_px)) {'''),
('''            I::RestoreAllGround => {
                let mut next = self.recipe.clone();''', '''            I::RestoreAllGround if self.spots_unread => {
                self.spot_status = Some(UNREAD_SPOTS_STATUS.into());
            }
            I::RestoreAllGround => {
                let mut next = self.recipe.clone();'''),
])
print('ok')
