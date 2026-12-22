//! The hot-site map of the stack being rendered, applied to every decode of
//! its frames.
//!
//! Every way this crate decodes a frame passes one place, and every
//! consumer of a render (the group check, the assembly, the restoration's
//! partial reads, the fold) must see the same samples, so the map is
//! installed here for as long as its [`Installed`] guard lives. With no map
//! installed a decode costs one relaxed load more.

use std::collections::{HashMap, HashSet};
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicBool, AtomicU64, Ordering};
use std::sync::{Arc, Mutex, RwLock};

use strehl_core::hot_sites::{HotSites, Samples};

use crate::Frame;

struct Map {
    files: HashSet<PathBuf>,
    sites: Arc<HotSites>,
    /// The active area's first buffer row, for planning partial decodes.
    top: usize,
    /// Each file's factor ([`HotSites::factor`]), from its whole decode.
    factors: Mutex<HashMap<PathBuf, f32>>,
    frames: AtomicU64,
    changed: AtomicU64,
    clipped: AtomicU64,
}

static ON: AtomicBool = AtomicBool::new(false);
static MAP: RwLock<Option<Arc<Map>>> = RwLock::new(None);

/// Keeps the map installed; the map goes with it.
#[must_use = "the map is removed when this is dropped"]
pub struct Installed(Arc<Map>);

/// Repair every later decode of `files` with `sites`. One map at a time.
/// `top` is the active area's first buffer row.
pub fn install(files: HashSet<PathBuf>, sites: Arc<HotSites>, top: usize) -> Installed {
    let map = Arc::new(Map {
        files,
        sites,
        top,
        factors: Default::default(),
        frames: AtomicU64::new(0),
        changed: AtomicU64::new(0),
        clipped: AtomicU64::new(0),
    });
    *MAP.write().unwrap_or_else(|e| e.into_inner()) = Some(map.clone());
    ON.store(true, Ordering::Release);
    Installed(map)
}

impl Installed {
    /// The least and the largest factor of the files decoded so far.
    pub fn factors(&self) -> Option<(f32, f32)> {
        let all = self.0.factors.lock().unwrap_or_else(|e| e.into_inner());
        let low = all.values().copied().reduce(f32::min)?;
        Some((low, all.values().copied().fold(low, f32::max)))
    }

    /// Decodes repaired, samples changed and clipped samples left alone.
    pub fn counts(&self) -> (u64, u64, u64) {
        let n = |a: &AtomicU64| a.load(Ordering::Relaxed);
        (n(&self.0.frames), n(&self.0.changed), n(&self.0.clipped))
    }
}

impl Drop for Installed {
    fn drop(&mut self) {
        let mut map = MAP.write().unwrap_or_else(|e| e.into_inner());
        if map.as_ref().is_some_and(|m| Arc::ptr_eq(m, &self.0)) {
            ON.store(false, Ordering::Release);
            *map = None;
        }
    }
}

/// The installed map, when `path` is one of its frames.
pub(crate) struct ForFile(Arc<Map>);

#[inline]
pub(crate) fn for_file(path: &Path) -> Option<ForFile> {
    if !ON.load(Ordering::Acquire) {
        return None;
    }
    let map = MAP.read().unwrap_or_else(|e| e.into_inner()).clone()?;
    map.files.contains(path).then_some(ForFile(map))
}

impl ForFile {
    /// The rows a partial decode of `rows` must read. `None` when the file
    /// was not decoded whole under this map: its factor is not known, and
    /// the caller decodes it whole.
    pub(crate) fn rows_needed(&self, path: &Path, rows: &[bool]) -> Option<Vec<bool>> {
        let known = self.0.factors.lock().unwrap_or_else(|e| e.into_inner());
        known
            .contains_key(path)
            .then(|| self.0.sites.rows_needed(rows, self.0.top))
    }

    pub(crate) fn repair(&self, frame: &mut Frame, held: Option<&mut Vec<bool>>) {
        let a = frame.active;
        if !self.0.sites.fits(a.width, a.height) {
            return;
        }
        let (stride, levels) = (frame.stride, frame.levels);
        let known = |f: Option<f32>| {
            let mut all = self.0.factors.lock().unwrap_or_else(|e| e.into_inner());
            match f {
                Some(f) => *all.entry(frame.path.clone()).or_insert(f),
                None => all.get(&frame.path).copied().unwrap_or(1.0),
            }
        };
        let factor = match held {
            None => known(Some(
                self.0
                    .sites
                    .factor(&samples(&frame.data, stride, a, levels.black), levels.white),
            )),
            Some(_) => known(None),
        };
        let done = self.0.sites.repair(
            &mut frame.data,
            |data| samples(data, stride, a, levels.black),
            levels.white,
            factor,
            held,
        );
        let add = |a: &AtomicU64, n: usize| a.fetch_add(n as u64, Ordering::Relaxed);
        add(&self.0.frames, 1);
        add(&self.0.changed, done.changed);
        add(&self.0.clipped, done.clipped);
    }
}

fn samples(data: &[u16], stride: usize, a: crate::Region, black: f32) -> Samples<'_> {
    Samples {
        data,
        stride,
        x: a.x,
        y: a.y,
        width: a.width,
        height: a.height,
        black,
    }
}

impl Frame {
    /// The frame's samples, as the hot-site finder reads them.
    pub fn hot_site_samples(&self) -> Samples<'_> {
        samples(&self.data, self.stride, self.active, self.levels.black)
    }
}

#[cfg(test)]
mod tests {
    use strehl_core::hot_sites::Site;
    use strehl_core::noise::{Levels, NoiseModel, PlaneNoise, Provenance};

    use super::*;

    const W: usize = 24;
    const LEVELS: Levels = Levels {
        black: 512.0,
        white: 15360.0,
    };

    fn sites() -> Arc<HotSites> {
        let plane = PlaneNoise {
            gain_dn_per_e: 0.404,
            read_noise_e: 3.3,
            levels: LEVELS,
        };
        let site = Site {
            x: 9,
            y: 7,
            low: 90.0,
            high: 130.0,
            seen: 8,
        };
        let noise = NoiseModel::new([plane; 4], 100.0, Provenance::Fallback);
        Arc::new(HotSites::new(W - 4, W - 6, vec![site], noise))
    }

    /// A flat frame whose active area starts at (2, 4), hot at its (9, 7).
    fn frame(name: &str) -> Frame {
        let mut data = vec![515u16; W * W];
        data[(4 + 7) * W + 2 + 9] = 625;
        Frame {
            data,
            stride: W,
            buffer_height: W,
            active: crate::Region {
                x: 2,
                y: 4,
                width: W - 4,
                height: W - 6,
            },
            levels: LEVELS,
            iso: Some(100.0),
            wb_coeffs: [1.0; 4],
            xyz_to_cam_rgbe: [[0.0; 3]; 4],
            color_matrices: Vec::new(),
            camera: "test".into(),
            path: PathBuf::from(name),
        }
    }

    /// One test, because the installed map is the process's.
    #[test]
    fn a_map_reaches_its_own_files_while_it_is_installed_and_no_others() {
        let (own, other) = (Path::new("own.ARW"), Path::new("other.ARW"));
        assert!(for_file(own).is_none());
        let on = install(HashSet::from([own.to_path_buf()]), sites(), 4);
        assert!(for_file(other).is_none());
        let map = for_file(own).unwrap();
        // Not decoded whole yet: a partial decode is refused.
        assert!(map.rows_needed(own, &[true; W]).is_none());
        let mut f = frame("own.ARW");
        map.repair(&mut f, None);
        assert_eq!(f.data, vec![515u16; W * W]);
        assert_eq!(on.counts(), (1, 1, 0));
        let mut rows = vec![false; W];
        rows[11] = true;
        let wide = map.rows_needed(own, &rows).unwrap();
        let wide: Vec<usize> = (0..W).filter(|y| wide[*y]).collect();
        assert_eq!(wide, [9, 10, 11, 12, 13]);
        // A frame of another size is left as it is.
        let mut small = frame("own.ARW");
        small.active.width -= 2;
        let before = small.data.clone();
        map.repair(&mut small, None);
        assert_eq!(small.data, before);
        drop(on);
        assert!(for_file(own).is_none());
    }
}
