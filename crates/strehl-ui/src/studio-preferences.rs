//! Preferences (implementation plan 7.1): theme, surround and reduced motion,
//! plus the shell's own memory (inspector width, last station).
//!
//! They are kept in `studio.json` beside the projects catalog, not in the
//! catalog itself: the catalog's format is being migrated (plan 6.7) and
//! these are display choices, not project data. A missing or unreadable
//! file means the defaults.
use crate::develop_station::plate::PlateSettings;
use crate::studio_theme::{Surround, ThemeName};
use serde::{Deserialize, Serialize};
use std::path::{Path, PathBuf};

pub(crate) const INSPECTOR_DEFAULT: f32 = 348.0;
pub(crate) const INSPECTOR_MIN: f32 = 300.0;
pub(crate) const INSPECTOR_MAX: f32 = 440.0;
const MAX_BYTES: u64 = 64 * 1024;

/// The longest artist and copyright Strehl writes (`strehl_edit`'s limits).
pub(crate) const MAX_ARTIST_BYTES: usize = 256;
pub(crate) const MAX_COPYRIGHT_BYTES: usize = 512;

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub(crate) struct StudioPrefs {
    pub theme: ThemeName,
    pub surround: Surround,
    pub reduced_motion: bool,
    pub inspector_width: f32,
    /// The last station, 1 to 5; 0 when none was recorded.
    pub station: u8,
    /// Quiet mode: hold stacks, repairs and compaction while a full-screen
    /// program is in front (plan 6.6). On unless switched off.
    pub quiet: bool,
    /// The owner's standing text for exports: written when a preset's
    /// "Copyright and description" is on. Export presets never carry it
    /// (`export-presets.rs`); empty writes nothing.
    #[serde(skip_serializing_if = "String::is_empty")]
    pub artist: String,
    #[serde(skip_serializing_if = "String::is_empty")]
    pub copyright: String,
    /// Where the window was when Strehl last closed (U55: every launch
    /// opened at 1440 x 940 wherever the system put it).
    #[serde(skip_serializing_if = "Option::is_none")]
    pub window: Option<WindowPlace>,
    /// Crop and straighten's choices, offered for the next photograph.
    #[serde(skip_serializing_if = "PlateSettings::is_default")]
    pub plate: PlateSettings,
}

/// The smallest window the shell lays out.
pub(crate) const WINDOW_MIN: [f32; 2] = [1060.0, 720.0];
pub(crate) const WINDOW_DEFAULT: [f32; 2] = [1440.0, 940.0];

/// The window's last normal (not maximised) place in points, whether it
/// was maximised, and the display scale it was measured at.
#[derive(Clone, Copy, Debug, PartialEq, Serialize, Deserialize)]
pub(crate) struct WindowPlace {
    pub x: f32,
    pub y: f32,
    pub width: f32,
    pub height: f32,
    #[serde(default)]
    pub maximized: bool,
    #[serde(default = "unit_scale")]
    pub scale: f32,
}
fn unit_scale() -> f32 {
    1.0
}
impl WindowPlace {
    fn sanitized(self) -> Option<Self> {
        let finite = [self.x, self.y, self.width, self.height, self.scale]
            .iter()
            .all(|v| v.is_finite());
        (finite
            && self.x.abs() < 65_536.0
            && self.y.abs() < 65_536.0
            && self.scale > 0.25
            && self.scale <= 8.0)
            .then(|| Self {
                width: self.width.clamp(WINDOW_MIN[0], 16_384.0),
                height: self.height.clamp(WINDOW_MIN[1], 16_384.0),
                ..self
            })
    }
    /// The strip along the window's top, in physical pixels: what has to be
    /// on a screen for the owner to drag the window back.
    pub(crate) fn title_strip(&self) -> [i32; 4] {
        let s = self.scale;
        [
            (self.x * s) as i32,
            (self.y * s) as i32,
            ((self.x + self.width) * s) as i32,
            ((self.y + 40.0) * s) as i32,
        ]
    }
}

/// The saved place to open the window at, if its title strip is still on
/// a connected display (a monitor unplugged since must not strand it).
pub(crate) fn startup_window(catalog: Option<&Path>) -> Option<WindowPlace> {
    let place = load(catalog.map(path_beside).as_deref()).window?;
    on_a_display(place.title_strip()).then_some(place)
}

#[cfg(windows)]
fn on_a_display([left, top, right, bottom]: [i32; 4]) -> bool {
    use windows_sys::Win32::{
        Foundation::RECT,
        Graphics::Gdi::{MONITOR_DEFAULTTONULL, MonitorFromRect},
    };
    let rect = RECT {
        left,
        top,
        right,
        bottom,
    };
    // SAFETY: `rect` is a valid RECT for the duration of the call, and
    // MonitorFromRect only reads it; a null handle means no display.
    let monitor = unsafe { MonitorFromRect(&rect, MONITOR_DEFAULTTONULL) };
    monitor as usize != 0
}

#[cfg(not(windows))]
fn on_a_display(_: [i32; 4]) -> bool {
    // No display query here: the system places the window.
    false
}
impl Default for StudioPrefs {
    fn default() -> Self {
        Self {
            theme: ThemeName::Graphite,
            surround: Surround::Theme,
            reduced_motion: false,
            inspector_width: INSPECTOR_DEFAULT,
            station: 0,
            quiet: true,
            artist: String::new(),
            copyright: String::new(),
            window: None,
            plate: PlateSettings::default(),
        }
    }
}
impl StudioPrefs {
    pub(crate) fn sanitized(mut self) -> Self {
        self.inspector_width = if self.inspector_width.is_finite() {
            self.inspector_width.clamp(INSPECTOR_MIN, INSPECTOR_MAX)
        } else {
            INSPECTOR_DEFAULT
        };
        if self.station > 5 {
            self.station = 0;
        }
        self.artist = export_line(&self.artist, MAX_ARTIST_BYTES);
        self.copyright = export_line(&self.copyright, MAX_COPYRIGHT_BYTES);
        self.window = self.window.and_then(WindowPlace::sanitized);
        self.plate = self.plate.sanitized();
        self
    }
}

/// One line of export text as Strehl writes it: trimmed, without control
/// characters, at most `max` UTF-8 bytes (cut at a character boundary).
pub(crate) fn export_line(text: &str, max: usize) -> String {
    let mut out: String = text.chars().filter(|c| !c.is_control()).collect();
    out = out.trim().to_owned();
    if out.len() > max {
        let mut end = max;
        while !out.is_char_boundary(end) {
            end -= 1;
        }
        out.truncate(end);
        out = out.trim_end().to_owned();
    }
    out
}

/// `studio.json` beside a catalog file.
pub(crate) fn path_beside(catalog: &Path) -> PathBuf {
    catalog.with_file_name("studio.json")
}

pub(crate) fn load(path: Option<&Path>) -> StudioPrefs {
    path.filter(|p| std::fs::metadata(p).is_ok_and(|m| m.len() <= MAX_BYTES))
        .and_then(|p| std::fs::read(p).ok())
        .and_then(|bytes| serde_json::from_slice::<StudioPrefs>(&bytes).ok())
        .unwrap_or_default()
        .sanitized()
}

/// Write atomically: a partial file can never replace a good one.
pub(crate) fn save(path: &Path, prefs: &StudioPrefs) -> anyhow::Result<()> {
    let bytes = serde_json::to_vec_pretty(&prefs.clone().sanitized())?;
    let temporary = path.with_extension("json.tmp");
    std::fs::write(&temporary, bytes)?;
    std::fs::rename(&temporary, path)?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn preferences_round_trip_and_bad_values_fall_back() {
        let directory = tempfile::tempdir().unwrap();
        let path = path_beside(&directory.path().join("projects.json"));
        assert_eq!(path.file_name().unwrap(), "studio.json");
        assert_eq!(load(Some(&path)), StudioPrefs::default(), "missing file");
        let prefs = StudioPrefs {
            theme: ThemeName::Lightbox,
            surround: Surround::Grey,
            reduced_motion: true,
            inspector_width: 412.0,
            station: 3,
            quiet: false,
            artist: "Chris Caruso".into(),
            copyright: "© 2026 Chris Caruso".into(),
            window: Some(WindowPlace {
                x: -1900.0,
                y: 40.0,
                width: 1600.0,
                height: 1000.0,
                maximized: true,
                scale: 1.5,
            }),
            plate: PlateSettings {
                fill: 0.9,
                aspect: crate::develop_station::plate::AspectLock::FourFive,
                suggestions: false,
            },
        };
        save(&path, &prefs).unwrap();
        assert_eq!(load(Some(&path)), prefs);
        assert!(!path.with_extension("json.tmp").exists());
        // The export text is cleaned as it is read: trimmed, no controls,
        // within strehl_edit's limits, and an earlier file without it reads.
        std::fs::write(
            &path,
            format!(
                r#"{{"artist":"  Chris\tCaruso \n","copyright":"{}"}}"#,
                "©".repeat(300)
            ),
        )
        .unwrap();
        let loaded = load(Some(&path));
        assert_eq!(loaded.artist, "ChrisCaruso");
        assert!(loaded.copyright.len() <= MAX_COPYRIGHT_BYTES);
        assert!(loaded.copyright.chars().all(|c| c == '©'));
        std::fs::write(&path, br#"{"theme":"lightbox"}"#).unwrap();
        assert_eq!(load(Some(&path)).artist, "");
        let saved = serde_json::to_string(&StudioPrefs::default()).unwrap();
        assert!(!saved.contains("artist"), "empty text is not written");
        std::fs::write(
            &path,
            br#"{"theme":"lightbox","inspector_width":9000,"station":9,"future":1}"#,
        )
        .unwrap();
        let loaded = load(Some(&path));
        assert_eq!(loaded.theme, ThemeName::Lightbox);
        assert_eq!(loaded.inspector_width, INSPECTOR_MAX);
        assert_eq!(loaded.station, 0);
        assert!(loaded.quiet, "Quiet is on unless switched off");
        std::fs::write(&path, b"not json").unwrap();
        assert_eq!(load(Some(&path)), StudioPrefs::default());
        assert_eq!(load(None), StudioPrefs::default());
    }

    /// U55: a saved window place is kept within the shell's limits, a
    /// broken one is dropped, and a place on no display is not restored.
    #[test]
    fn the_window_place_is_sanitized_and_checked_against_the_displays() {
        let directory = tempfile::tempdir().unwrap();
        let catalog = directory.path().join("projects.json");
        let path = path_beside(&catalog);
        std::fs::write(
            &path,
            br#"{"window":{"x":100,"y":50,"width":200,"height":99999}}"#,
        )
        .unwrap();
        let place = load(Some(&path)).window.unwrap();
        assert_eq!([place.width, place.height], [WINDOW_MIN[0], 16_384.0]);
        assert_eq!(place.scale, 1.0, "an older file without a scale");
        assert!(!place.maximized);
        assert_eq!(place.title_strip(), [100, 50, 1160, 90]);
        for broken in [
            r#"{"window":{"x":1e9,"y":0,"width":1440,"height":940}}"#,
            r#"{"window":{"x":0,"y":0,"width":1440,"height":940,"scale":0}}"#,
        ] {
            std::fs::write(&path, broken).unwrap();
            assert_eq!(load(Some(&path)).window, None, "{broken}");
        }
        // Far beyond any display: kept in the file, not used to open.
        std::fs::write(
            &path,
            br#"{"window":{"x":60000,"y":60000,"width":1440,"height":940}}"#,
        )
        .unwrap();
        assert!(load(Some(&path)).window.is_some());
        assert_eq!(startup_window(Some(&catalog)), None);
        assert_eq!(startup_window(None), None);
    }
}
