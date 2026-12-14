"""Round 2 (2026-12-13): ground spots leave the recipe file for a file of their own."""


def patch(p, pairs):
    s = open(p, encoding='utf-8').read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, a)
        s = s.replace(a, b)
    open(p, 'w', encoding='utf-8', newline='\n').write(s)


patch('crates/strehl-edit/src/recipe.rs', [
('''    /// Dust dots cleared to the ground key's black by hand (lane spot-tool).
    /// They act only with the measured ground key on. Omitted when empty.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub ground_spots: Vec<crate::GroundSpot>,''',
'''    /// Dust dots cleared to the ground key's black by hand (lane spot-tool).
    /// They act only with the measured ground key on. Never written with the
    /// recipe: an older build refuses a recipe with a field it does not know
    /// and falls back to the baked recipe, so the dots live in a file of
    /// their own beside every recipe file ([`crate::GroundSpotsFile`]). Read
    /// here only from recipes saved by the lane's first build.
    #[serde(default, skip_serializing)]
    pub ground_spots: Vec<crate::GroundSpot>,'''),
('''            || !self.layers_order.is_empty()
            || !self.ground_spots.is_empty()
            || self''', '''            || !self.layers_order.is_empty()
            || self'''),
])

patch('crates/strehl-edit/src/lib.rs', [
('''    GROUND_SPOT_LIMIT_FRACTION, GroundSpot, MAX_GROUND_SPOTS, SpotFinding, find_ground_spot,
    ground_spot_limit_px,''', '''    GROUND_SPOT_LIMIT_FRACTION, GROUND_SPOTS_FORMAT, GroundSpot, GroundSpotsFile, MAX_GROUND_SPOTS,
    SpotFinding, find_ground_spot, ground_spot_limit_px, ground_spots_path,'''),
])

patch('crates/strehl-edit/src/ground-spots.rs', [
('''/// The lit area's limit in pixels on a photograph with this long edge.''',
'''/// The dots' own file: `format` and the list. It carries no field an older
/// build must understand, and unknown fields are ignored, so a later field
/// added here cannot make an older build refuse it.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct GroundSpotsFile {
    pub format: u32,
    pub ground_spots: Vec<GroundSpot>,
}

/// The format [`GroundSpotsFile`] is written in.
pub const GROUND_SPOTS_FORMAT: u32 = 1;

impl GroundSpotsFile {
    pub fn new(ground_spots: Vec<GroundSpot>) -> Self {
        Self {
            format: GROUND_SPOTS_FORMAT,
            ground_spots,
        }
    }

    pub fn validate(&self) -> Result<()> {
        ensure!(
            self.format == GROUND_SPOTS_FORMAT,
            "ground spots in format {} are newer than this build",
            self.format
        );
        ensure!(
            self.ground_spots.len() <= MAX_GROUND_SPOTS,
            "at most {MAX_GROUND_SPOTS} ground spots are supported"
        );
        for spot in &self.ground_spots {
            spot.validate()?;
        }
        Ok(())
    }
}

/// The dots' file beside a recipe file: `X.strehl-edits.json` has
/// `X.strehl-ground-spots.json`; any other file (a saved version, a recovery
/// record) has its extension replaced by `ground-spots`, so a folder another
/// build scans for `*.json` records never meets it.
pub fn ground_spots_path(recipe_file: &std::path::Path) -> std::path::PathBuf {
    let name = recipe_file
        .file_name()
        .map(|n| n.to_string_lossy().into_owned())
        .unwrap_or_default();
    match name.strip_suffix(".strehl-edits.json") {
        Some(stem) => recipe_file.with_file_name(format!("{stem}.strehl-ground-spots.json")),
        None => recipe_file.with_extension("ground-spots"),
    }
}

/// The lit area's limit in pixels on a photograph with this long edge.'''),
])
print('ok')
