//! `STREHL_HOT_SITES`: hot sensor sites taken out of a stack's own frames.
//!
//! `off` (the default, also unset, empty or `0`): nothing is looked for and
//! no sample changes. `stack`: up to [`SAMPLED_GROUPS`] four-shot groups
//! spread evenly over the stack are decoded once, the sites that stand out
//! in all four shots of most of them while the picture moves across them
//! are the map ([`strehl_core::hot_sites`]), and every later decode of the
//! base groups' files repairs them ([`strehl_raw::hot_sites`]). The
//! alignment is made before that, from the files as they are, so its map
//! and caches do not depend on the switch, and never in the lateral-colour
//! preview, for the same reason. The map is kept in the cache
//! folder under the running binary, the sampled files, their placements and
//! the noise model, so a second render of the capture reads nothing extra.
//!
//! Not repaired, and said so: a stack with no four-shot groups (one shot
//! cannot tell a hot site from a glint), with fewer than [`MIN_GROUPS`],
//! with no alignment, or whose frames differ in exposure time. Highlight
//! groups are never repaired: they are used where the base frames are near
//! clipping, and there a hot site's excess is under 2 % of the level (8 % at one site).

use std::collections::HashSet;
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex};

use anyhow::{Context, Result, bail};
use rayon::prelude::*;
use sha2::Digest;
use strehl_core::align::Cx;
use strehl_core::hot_sites::{
    HotSites, MIN_GROUPS, SAMPLED_GROUPS, StandOut, lamp_colour, recurring, stand_outs,
};
use strehl_core::noise::NoiseModel;
use strehl_core::warpmap::WarpMap;

use crate::pixel_shift_cmd::StackGroups;

pub const ENV: &str = "STREHL_HOT_SITES";

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Mode {
    Off,
    Stack,
}

fn parse(v: &str) -> Result<Mode> {
    match v.trim() {
        "" | "0" | "off" => Ok(Mode::Off),
        "stack" => Ok(Mode::Stack),
        other => bail!("{ENV}={other:?} is not off or stack"),
    }
}

pub fn mode() -> Result<Mode> {
    match std::env::var(ENV) {
        Err(std::env::VarError::NotPresent) => Ok(Mode::Off),
        Err(e) => Err(e).context(ENV),
        Ok(v) => parse(&v),
    }
}

/// A map found in this process, with what it was found from.
struct Found {
    key: String,
    sites: Arc<HotSites>,
    /// The active area's first buffer row.
    top: usize,
}

/// The last map: a render that starts over (a lost graphics device) takes
/// it again.
static FOUND: Mutex<Option<Arc<Found>>> = Mutex::new(None);
/// The installed map's identity, for the keys of what is measured from
/// repaired samples.
static IDENTITY: Mutex<Option<String>> = Mutex::new(None);

/// Whether the switch is on, with a map or without one.
pub(crate) fn requested() -> bool {
    #[cfg(test)]
    if TEST_IDENTITY.with(|t| t.borrow().is_some()) {
        return true;
    }
    matches!(mode(), Ok(Mode::Stack))
}

/// [`key_suffix`] for a key that outlives this process: also the running
/// program, whose code applies the map. `None` when that is not known:
/// what was measured is then not kept. Empty unless a map is installed.
pub(crate) fn kept_key_suffix() -> Option<String> {
    let map = key_suffix();
    if map.is_empty() {
        return Some(map);
    }
    kept_of(map, crate::pixel_shift_cmd::build_identity())
}

fn kept_of(map: String, build: Option<&str>) -> Option<String> {
    Some(format!("{map} build {}", build?))
}

/// What a key of anything measured from decoded samples must also carry
/// within this process: empty unless a map is installed. A key on disk
/// takes [`kept_key_suffix`].
pub(crate) fn key_suffix() -> String {
    #[cfg(test)]
    if let Some(id) = TEST_IDENTITY.with(|t| t.borrow().clone()) {
        return format!(" hot sites {id}");
    }
    match &*IDENTITY.lock().unwrap_or_else(|e| e.into_inner()) {
        Some(id) => format!(" hot sites {id}"),
        None => String::new(),
    }
}

#[cfg(test)]
thread_local! {
    /// A test's own map identity: the process's would change the keys of
    /// the tests running beside it.
    static TEST_IDENTITY: std::cell::RefCell<Option<String>> = const { std::cell::RefCell::new(None) };
}

/// Run `f` as if the map `id` were in force on this thread.
#[cfg(test)]
pub(crate) fn with_identity<R>(id: &str, f: impl FnOnce() -> R) -> R {
    struct Restore(Option<String>);
    impl Drop for Restore {
        fn drop(&mut self) {
            TEST_IDENTITY.with(|t| *t.borrow_mut() = self.0.take());
        }
    }
    let _restore = Restore(TEST_IDENTITY.with(|t| t.borrow_mut().replace(id.into())));
    f()
}

/// Keeps the map in force for one render pass.
pub(crate) struct Active {
    installed: strehl_raw::hot_sites::Installed,
    sites: Arc<HotSites>,
}

impl Drop for Active {
    fn drop(&mut self) {
        *IDENTITY.lock().unwrap_or_else(|e| e.into_inner()) = None;
    }
}

impl Active {
    /// What was done, for the log.
    pub(crate) fn summary(&self) -> String {
        let (frames, changed, clipped) = self.installed.counts();
        let (low, high) = self.installed.factors().unwrap_or((1.0, 1.0));
        format!(
            "hot sites       : {changed} samples repaired in {frames} decodes, {clipped} clipped \
             samples left as they were; the frames' excess {low:.2} to {high:.2} of the map's"
        )
    }

    /// The map as text beside the render's output.
    pub(crate) fn write(&self, out: &Path) -> Result<PathBuf> {
        let mut name = out.as_os_str().to_owned();
        name.push(".hot-sites.txt");
        let path = PathBuf::from(name);
        std::fs::write(&path, self.sites.to_text())
            .with_context(|| format!("writing {}", path.display()))?;
        Ok(path)
    }
}

/// Find (or take again) this stack's map and install it. `None` when the
/// switch is off or the stack gives no map; the latter is said.
pub(crate) fn install_if_requested(
    groups: Option<&StackGroups>,
    paths: &[PathBuf],
    warps: Option<&WarpMap>,
    noise: &NoiseModel,
) -> Result<Option<Active>> {
    match mode()? {
        Mode::Off => Ok(None),
        Mode::Stack => install(groups, paths, warps, noise),
    }
}

/// [`install_if_requested`] with the switch on.
fn install(
    groups: Option<&StackGroups>,
    paths: &[PathBuf],
    warps: Option<&WarpMap>,
    noise: &NoiseModel,
) -> Result<Option<Active>> {
    let not = |why: &str| {
        eprintln!("hot sites       : NOT APPLIED -- {why}");
        Ok(None)
    };
    let Some(groups) = groups else {
        return not("the stack has no four-shot groups to tell a hot site from a glint");
    };
    let Some(warps) = warps else {
        return not("the stack has no alignment to show the picture moving over the sensor");
    };
    let whole: Vec<usize> = (0..paths.len())
        .filter(|i| groups.members_of(&paths[*i]).is_some() && warps.placement(*i).is_ok())
        .collect();
    if whole.len() < MIN_GROUPS {
        return not(&format!(
            "{} placed four-shot groups, at least {MIN_GROUPS} are needed",
            whole.len()
        ));
    }
    if !one_exposure(paths) {
        return not("the frames differ in exposure time");
    }
    let sampled = spread(&whole, SAMPLED_GROUPS);
    let key = key_of(groups, paths, &sampled, warps, noise);
    let known = FOUND.lock().unwrap_or_else(|e| e.into_inner()).clone();
    let found = match known.filter(|f| f.key == key && !key.is_empty()) {
        Some(f) => f,
        None => {
            let store = store_path(&key);
            let f = Arc::new(match store.as_deref().and_then(|p| read(p, &key, noise)) {
                Some(f) => f,
                None => {
                    let f = find(groups, paths, &sampled, warps, noise, key)?;
                    if let Some(p) = &store {
                        keep(p, &f);
                    }
                    f
                }
            });
            *FOUND.lock().unwrap_or_else(|e| e.into_inner()) = Some(f.clone());
            f
        }
    };
    if found.sites.sites().is_empty() {
        return Ok(None);
    }
    let files: HashSet<PathBuf> = paths
        .iter()
        .flat_map(|p| {
            let members = groups.members_of(p).into_iter().flatten();
            let extra = groups.extra_members_of(p).into_iter().flatten();
            std::iter::once(p).chain(members).chain(extra).cloned()
        })
        .collect();
    let id = hex(&sha2::Sha256::digest(found.sites.to_text().as_bytes()));
    *IDENTITY.lock().unwrap_or_else(|e| e.into_inner()) = Some(id);
    Ok(Some(Active {
        installed: strehl_raw::hot_sites::install(files, found.sites.clone(), found.top),
        sites: found.sites.clone(),
    }))
}

/// Where this map is kept: under the running binary's hash and the key.
/// `None` when a sampled file is not an archive (the key names none then).
fn store_path(key: &str) -> Option<PathBuf> {
    if key.is_empty() {
        return None;
    }
    let build = crate::pixel_shift_cmd::build_identity()?;
    let name = hex(&sha2::Sha256::digest(format!("{build}\n{key}").as_bytes()));
    let dir = crate::align_cmd::cache_root().join("hot-sites");
    Some(dir.join(format!("{name}.txt")))
}

/// A kept map; anything unreadable is found again.
fn read(path: &Path, key: &str, noise: &NoiseModel) -> Option<Found> {
    let text = std::fs::read_to_string(path).ok()?;
    let (head, map) = text.split_once('\n')?;
    let (top, sum) = head.strip_prefix("top ")?.split_once(' ')?;
    if hex(&sha2::Sha256::digest(map.as_bytes())) != sum {
        return None;
    }
    let sites = HotSites::from_text(map, noise.clone())?;
    eprintln!(
        "hot sites       : {} kept from an earlier render of this capture; no frame read for them",
        sites.sites().len()
    );
    Some(Found {
        key: key.to_owned(),
        sites: Arc::new(sites),
        top: top.parse().ok()?,
    })
}

/// Keep a map. A failure costs the next render the search, so it is said
/// and is not an error.
fn keep(path: &Path, found: &Found) {
    let map = found.sites.to_text();
    let sum = hex(&sha2::Sha256::digest(map.as_bytes()));
    let temp = path.with_extension(format!("{}.tmp", std::process::id()));
    let write = || -> std::io::Result<()> {
        if let Some(dir) = path.parent() {
            std::fs::create_dir_all(dir)?;
        }
        std::fs::write(&temp, format!("top {} {sum}\n{map}", found.top))?;
        std::fs::rename(&temp, path)
    };
    if let Err(e) = write() {
        eprintln!("hot sites       : the map was not kept ({e})");
    }
}

fn hex(bytes: &[u8]) -> String {
    bytes.iter().map(|b| format!("{b:02x}")).collect()
}

/// `n` of `all`, evenly spread, first and last included.
fn spread(all: &[usize], n: usize) -> Vec<usize> {
    if all.len() <= n {
        return all.to_vec();
    }
    (0..n)
        .map(|i| all[(i * (all.len() - 1) + (n - 1) / 2) / (n - 1)])
        .collect()
}

/// Whether every plane's first shot carries the same exposure time (one
/// that carries none does not count against it).
fn one_exposure(paths: &[PathBuf]) -> bool {
    let times: Vec<f32> = paths
        .iter()
        .filter_map(|p| strehl_raw::identity_cached(p).exposure_time_s)
        .collect();
    let low = times.iter().copied().fold(f32::MAX, f32::min);
    let high = times.iter().copied().fold(0.0, f32::max);
    times.is_empty() || high <= low * 1.01
}

fn four<'a>(groups: &'a StackGroups, path: &'a Path) -> Option<[&'a Path; 4]> {
    let [b, c, d] = groups.members_of(path)?;
    Some([path, b, c, d])
}

/// What the map is found from: the sampled files' archive hashes, their
/// placements and the noise model. Empty when a file is not an archive.
fn key_of(
    groups: &StackGroups,
    paths: &[PathBuf],
    sampled: &[usize],
    warps: &WarpMap,
    noise: &NoiseModel,
) -> String {
    let mut key = format!("{noise:?}\n");
    for i in sampled {
        let shas = four(groups, &paths[*i]).and_then(|f| {
            f.map(strehl_raw::archive_sha256)
                .into_iter()
                .collect::<Option<Vec<_>>>()
        });
        let Some(shas) = shas else {
            return String::new();
        };
        key += &format!("{i} {shas:?} {:?}\n", warps.placement(*i).ok());
    }
    key
}

/// One group's places that stand out, judged by the lamp's colour from its
/// first frame, and whether that frame carries a white balance.
fn search(frames: &[strehl_raw::Frame], noise: &NoiseModel) -> (Vec<StandOut>, bool) {
    let views = [0, 1, 2, 3].map(|k| frames[k].hot_site_samples());
    let white = frames[0].wb_gains();
    let list = stand_outs(&views, noise, lamp_colour(white));
    (list, white.is_some())
}

fn find(
    groups: &StackGroups,
    paths: &[PathBuf],
    sampled: &[usize],
    warps: &WarpMap,
    noise: &NoiseModel,
    key: String,
) -> Result<Found> {
    let t = std::time::Instant::now();
    let mut lists = Vec::with_capacity(sampled.len());
    let mut shape = None;
    let mut no_white = false;
    for i in sampled {
        let files = four(groups, &paths[*i]).context("a sampled group lost its members")?;
        let frames: Vec<strehl_raw::Frame> = files
            .par_iter()
            .map(|p| strehl_raw::decode(p).with_context(|| p.display().to_string()))
            .collect::<Result<_>>()?;
        let a = frames[0].active;
        if frames.iter().any(|f| f.active != a) || shape.is_some_and(|s| s != a) {
            bail!(
                "hot sites: the frames of {} differ in size",
                files[0].display()
            );
        }
        shape = Some(a);
        let (list, white) = search(&frames, noise);
        no_white |= !white;
        lists.push(list);
    }
    if no_white {
        eprintln!(
            "hot sites       : no white balance in the frames; the lamp is taken for one that red, \
             green and blue photosites answer to alike"
        );
    }
    let a = shape.context("no group was sampled")?;
    // Where the picture lies on a site, from the placement of each sampled
    // plane; in CFA-plane px about the centre, as the alignment holds it.
    let back: Vec<_> = sampled
        .iter()
        .map(|i| {
            let t = warps.placement(*i)?;
            t.invert().context("a placement cannot be inverted")
        })
        .collect::<Result<_>>()?;
    let (cx, cy) = (a.width as f64 / 2.0 - 0.5, a.height as f64 / 2.0 - 0.5);
    let travel = |x: u32, y: u32, at: &[usize]| {
        let p = Cx::new((f64::from(x) - cx) / 2.0, (f64::from(y) - cy) / 2.0);
        let places: Vec<Cx> = at.iter().map(|g| back[*g].apply(p)).collect();
        let span = |f: fn(&Cx) -> f64| {
            let v = places.iter().map(f);
            v.clone().fold(f64::MIN, f64::max) - v.fold(f64::MAX, f64::min)
        };
        (2.0 * span(|c| c.re).hypot(span(|c| c.im))) as f32
    };
    let (sites, left) = recurring(&lists, travel);
    let over = |dn: f32| {
        sites
            .iter()
            .filter(|s| (s.low + s.high) / 2.0 >= dn)
            .count()
    };
    eprintln!(
        "hot sites       : {} found in {} four-shot groups in {:.1} s ({} at 20 DN or more, {} at \
         80 or more); left alone: {} that recur where the picture does not move and are not isolated, \
         {} that the photosites beside them see too, {} whose neighbours are clipped",
        sites.len(),
        sampled.len(),
        t.elapsed().as_secs_f64(),
        over(20.0),
        over(80.0),
        left.still,
        left.light,
        left.unread,
    );
    Ok(Found {
        key,
        sites: Arc::new(HotSites::new(a.width, a.height, sites, noise.clone())),
        top: a.y,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    const LEVELS: strehl_core::noise::Levels = strehl_core::noise::Levels {
        black: 512.0,
        white: 15360.0,
    };

    fn noise() -> NoiseModel {
        let plane = strehl_core::noise::PlaneNoise {
            gain_dn_per_e: 0.404,
            read_noise_e: 3.3,
            levels: LEVELS,
        };
        NoiseModel::new([plane; 4], 100.0, strehl_core::noise::Provenance::Fallback)
    }

    /// A frame of 900 DN on green photosites and 100 on the others, with 800
    /// DN more on red site (10, 10) and blue site (21, 11) and 400 more on the
    /// four greens that touch each. `wb` is what the file says of the light.
    fn frame(wb: [f32; 4]) -> strehl_raw::Frame {
        let (w, h) = (32, 24);
        let near = |x: usize, y: usize| match x.abs_diff(10) + y.abs_diff(10) {
            0 => 800,
            1 => 400,
            _ => match x.abs_diff(21) + y.abs_diff(11) {
                0 => 800,
                1 => 400,
                _ => 0,
            },
        };
        let at = |i: usize| {
            let (x, y) = (i % w, i / w);
            let ground = if (x + y) % 2 == 1 { 900 } else { 100 };
            512 + ground + near(x, y)
        };
        strehl_raw::Frame {
            data: (0..w * h).map(at).collect(),
            stride: w,
            buffer_height: h,
            active: strehl_raw::Region {
                x: 0,
                y: 0,
                width: w,
                height: h,
            },
            levels: LEVELS,
            iso: None,
            wb_coeffs: wb,
            xyz_to_cam_rgbe: [[0.0; 3]; 4],
            color_matrices: Vec::new(),
            camera: "synthetic".into(),
            path: PathBuf::from("synthetic"),
        }
    }

    /// The frame's own white balance decides what the light beside a site is
    /// worth there: half as much on red and a quarter on blue as with none.
    #[test]
    fn the_frame_s_white_balance_reaches_the_search() {
        let light = |wb: [f32; 4]| {
            let (list, white) = search(&[0; 4].map(|_| frame(wb)), &noise());
            let at = |x, y| {
                let s = list.iter().find(|s| (s.x, s.y) == (x, y)).unwrap();
                s.light.unwrap()
            };
            (at(10, 10), at(21, 11), white)
        };
        let close = |a: f32, b: f32| (a - b).abs() < 1e-3;
        // Gains 2 for red and 4 for blue; the fourth is not a number on this camera.
        let (red, blue, white) = light([2048.0, 1024.0, 4096.0, f32::NAN]);
        assert!(
            white && close(red, 0.25) && close(blue, 0.125),
            "{red} {blue}"
        );
        // None in the file: all alike, and the caller is told.
        let (red, blue, white) = light([f32::NAN; 4]);
        assert!(
            !white && close(red, 0.5) && close(blue, 0.5),
            "{red} {blue}"
        );
    }

    #[test]
    fn the_switch_is_off_unless_named_and_a_typo_is_refused() {
        for v in ["", " ", "0", "off"] {
            assert_eq!(parse(v).unwrap(), Mode::Off);
        }
        assert_eq!(parse("stack").unwrap(), Mode::Stack);
        for v in ["on", "1", "Stack", "stak"] {
            assert!(parse(v).is_err(), "{v}");
        }
    }

    /// The search and both of its tests need groups of four shots: without
    /// them nothing is mapped and no decode changes.
    #[test]
    fn a_stack_of_single_shots_gets_no_map() {
        let noise = noise();
        let paths: Vec<PathBuf> = (0..9).map(|i| format!("{i}.ARW").into()).collect();
        assert!(install(None, &paths, None, &noise).unwrap().is_none());
        assert_eq!(key_suffix(), "");
    }

    #[test]
    fn samples_are_spread_over_the_whole_stack() {
        let all: Vec<usize> = (0..107).collect();
        let s = spread(&all, 8);
        assert_eq!((s.len(), s[0], s[7]), (8, 0, 106));
        assert!(s.windows(2).all(|w| (15..=16).contains(&(w[1] - w[0]))));
        assert_eq!(spread(&all[..5], 8), [0, 1, 2, 3, 4]);
    }

    #[test]
    fn nothing_is_added_to_a_key_without_a_map() {
        assert_eq!(key_suffix(), "");
        assert_eq!(kept_key_suffix().as_deref(), Some(""));
        assert!(!requested());
    }

    /// With a map, a kept key names the map and the program that applies it,
    /// and there is none when the program is not known.
    #[test]
    fn a_kept_key_names_the_map_and_the_program() {
        let build = crate::pixel_shift_cmd::build_identity().unwrap();
        let kept = with_identity("one", kept_key_suffix).unwrap();
        assert_eq!(kept, format!(" hot sites one build {build}"));
        assert_ne!(
            kept_of(" m".into(), Some("a")),
            kept_of(" m".into(), Some("b"))
        );
        assert_eq!(kept_of(" m".into(), None), None);
    }
}
