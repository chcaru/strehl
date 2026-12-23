//! `STREHL_SITE_HITS` (frontier plan P2, part 1): single-frame photosite
//! hits rejected before the fold.
//!
//! `off` (default, also unset, empty or `0`): nothing changes. `reject`: each
//! four-shot group that passes the gate, and each refused group kept for the
//! rebuild from measured positions (N11, the default `refused` assembly), has
//! its four members tested on the decoder thread, after the group's check and
//! before anything gathers or rebuilds it ([`strehl_core::site_hits::reject`]):
//! a photosite far above its same-colour neighbours in one member, with the
//! other three members quiet at the same scene point, takes its neighbours'
//! median. A rebuilt group's members are placed at their measured positions
//! rounded to a photosite, and only when all three were measured. The group's
//! check, and so the gate's verdict and the group journal, read the members
//! as decoded: the switch changes no verdict.
//!
//! Not tested (counted in the closing line): a one-shot capture, a plane
//! folded as one shot, a group of `STREHL_PIXEL_SHIFT_ASSEMBLY=exact` or
//! `STREHL_DEMOTED_MEMBERS`, a rebuilt group with a member not measured, and
//! highlight companions. Under the switch a row-range decode (the restoration's
//! references) decodes the whole frame, so every reader of a frame sees the
//! same repaired samples.
//!
//! The noise model is the stack's injected one ([`install`]), with plan P6's
//! filled-sites map when `STREHL_FILLED_SITES=noise` attached it.

use std::collections::BTreeMap;
use std::path::{Path, PathBuf};
use std::sync::{Mutex, OnceLock};

use anyhow::{Context, Result, bail};
use strehl_core::noise::NoiseModel;
use strehl_core::site_hits::{EXCESS_BINS, Hit, Layout, Params, Tally};

pub const ENV: &str = "STREHL_SITE_HITS";

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Mode {
    Off,
    Reject,
}

fn parse(v: &str) -> Result<Mode> {
    match v.trim() {
        "" | "0" | "off" => Ok(Mode::Off),
        "reject" => Ok(Mode::Reject),
        other => bail!("{ENV}={other:?} is not off or reject"),
    }
}

/// The switch, parsed once per process.
pub fn mode() -> Result<Mode> {
    static MODE: OnceLock<std::result::Result<Mode, String>> = OnceLock::new();
    MODE.get_or_init(|| {
        match std::env::var(ENV) {
            Err(std::env::VarError::NotPresent) => Ok(Mode::Off),
            Err(e) => Err(e).context(ENV),
            Ok(v) => parse(&v),
        }
        .map_err(|e| format!("{e:#}"))
    })
    .clone()
    .map_err(anyhow::Error::msg)
}

/// Whether the switch asks for the test.
pub fn active() -> Result<bool> {
    #[cfg(test)]
    if TEST_NOISE.with(|t| t.borrow().is_some()) {
        return Ok(true);
    }
    Ok(mode()? == Mode::Reject)
}

/// What a kept key of anything measured from a group after its repair must
/// also carry: empty unless the switch is on, so that no other key changes.
/// `None` with the switch on and the program or the noise model not known:
/// what was measured is then not kept.
pub(crate) fn key_suffix() -> Option<String> {
    if !matches!(active(), Ok(true)) {
        return Some(String::new());
    }
    let noise = state().noise.clone();
    #[cfg(test)]
    let noise = TEST_NOISE.with(|t| t.borrow().clone()).or(noise);
    suffix_of(crate::pixel_shift_cmd::build_identity(), noise.as_ref())
}

/// The test's constants, the running program and the noise model of the
/// test: each decides which samples are repaired, and to what.
fn suffix_of(build: Option<&str>, noise: Option<&NoiseModel>) -> Option<String> {
    use sha2::Digest;
    let noise: String = sha2::Sha256::digest(format!("{:?}", noise?).as_bytes())
        .iter()
        .map(|b| format!("{b:02x}"))
        .collect();
    Some(format!(
        " site hits {:?} noise {noise} build {}",
        Params::default(),
        build?
    ))
}

#[cfg(test)]
thread_local! {
    /// The switch is read once a process: a test turns it on for its own
    /// thread, with the noise model a render would have installed.
    static TEST_NOISE: std::cell::RefCell<Option<NoiseModel>> =
        const { std::cell::RefCell::new(None) };
}

/// Run `f` on this thread as under `reject` with `noise` installed.
#[cfg(test)]
pub(crate) fn with_reject<R>(noise: NoiseModel, f: impl FnOnce() -> R) -> R {
    struct Restore(Option<NoiseModel>);
    impl Drop for Restore {
        fn drop(&mut self) {
            TEST_NOISE.with(|t| *t.borrow_mut() = self.0.take());
        }
    }
    let _restore = Restore(TEST_NOISE.with(|t| t.borrow_mut().replace(noise)));
    f()
}

/// [`with_reject`] with the synthetic groups' noise model.
#[cfg(test)]
pub(crate) fn with_reject_keys<R>(f: impl FnOnce() -> R) -> R {
    with_reject(crate::pixel_shift_cmd::tests::synthetic_noise(), f)
}

/// The largest repairs of the plane folded as `path`, as the test saw them.
#[cfg(test)]
pub(crate) fn largest_of(path: &Path) -> Vec<Hit> {
    let s = state();
    let plane = s.planes.get(path);
    plane.map_or_else(Vec::new, |(_, p)| {
        p.largest.iter().map(|(_, h)| *h).collect()
    })
}

/// What one plane's test did, kept for the closing line.
#[derive(Clone, Debug, Default)]
struct Plane {
    tally: Tally,
    /// The largest hits, at most three.
    largest: Vec<(PathBuf, Hit)>,
}

#[derive(Default)]
struct State {
    noise: Option<NoiseModel>,
    /// By the path the stack folds the plane as: a plane decoded twice (the
    /// preview, the depth pass, the fold) counts once.
    planes: BTreeMap<PathBuf, (usize, Plane)>,
    untested: BTreeMap<PathBuf, (usize, &'static str)>,
}

fn state() -> std::sync::MutexGuard<'static, State> {
    static STATE: OnceLock<Mutex<State>> = OnceLock::new();
    STATE
        .get_or_init(Default::default)
        .lock()
        .unwrap_or_else(|e| e.into_inner())
}

/// The stack's injected noise model, for every test of this process. Clears
/// the closing line's counts (one render per call).
pub fn install(noise: &NoiseModel) -> Result<()> {
    if !active()? {
        return Ok(());
    }
    let mut s = state();
    s.noise = Some(noise.clone());
    s.planes.clear();
    s.untested.clear();
    eprintln!(
        "site hits       : reject -- k {} sigma of the injected model over the largest same-colour \
         neighbour and over {} electrons (scan floor {:.1} DN), the group's other members quiet \
         within +-{} sites at under {} of the excess, the light round it under {} of it ({ENV})",
        Params::default().k,
        Params::default().floor_e,
        strehl_core::site_hits::floor_dn(noise, &Params::default()),
        Params::default().radius,
        Params::default().witness_alone,
        Params::default().dim
    );
    Ok(())
}

fn layout(f: &strehl_raw::Frame) -> Layout {
    Layout {
        stride: f.stride,
        buffer_height: f.buffer_height,
        active: [f.active.x, f.active.y, f.active.width, f.active.height],
        black: f.levels.black,
        white: f.levels.white,
    }
}

/// Test and repair frame `index`'s group (`first` is member 1, the frame the
/// stack folds), in place. `fallback` is the model to use when [`install`]
/// was not called (a stage outside the render). `parallel` scans on the
/// shared pool. The first time a plane is seen its hits are printed, every one, the
/// largest first: they are few, and a picture's record must say what changed.
#[allow(clippy::too_many_arguments)]
pub fn repair(
    index: usize,
    first: &mut strehl_raw::Frame,
    members: &mut [strehl_raw::Frame; 3],
    offsets: &[(isize, isize); 4],
    gains: &[f64; 4],
    fallback: Option<&NoiseModel>,
    parallel: bool,
) -> Result<()> {
    let noise = match state().noise.clone().or_else(|| fallback.cloned()) {
        Some(n) => n,
        None => bail!("{ENV}: no noise model for frame {index}"),
    };
    let layouts = [
        layout(first),
        layout(&members[0]),
        layout(&members[1]),
        layout(&members[2]),
    ];
    let paths = [
        first.path.clone(),
        members[0].path.clone(),
        members[1].path.clone(),
        members[2].path.clone(),
    ];
    let [m1, m2, m3] = members;
    let mut data: [&mut [u16]; 4] = [
        first.data.as_mut_slice(),
        m1.data.as_mut_slice(),
        m2.data.as_mut_slice(),
        m3.data.as_mut_slice(),
    ];
    let out = strehl_core::site_hits::reject(
        &mut data,
        &layouts,
        offsets,
        gains,
        &noise,
        Params::default(),
        parallel,
    );
    let mut largest: Vec<(PathBuf, Hit)> = out
        .hits
        .iter()
        .map(|h| (paths[h.member].clone(), *h))
        .collect();
    largest.sort_by(|a, b| b.1.excess.total_cmp(&a.1.excess));
    let mut s = state();
    if s.planes.contains_key(&paths[0]) {
        return Ok(());
    }
    if out.tally.total() > 0 {
        let list: Vec<String> = largest
            .iter()
            .map(|(p, h)| {
                format!(
                    "{} ({}, {}) {} -> {} (+{:.0} DN{})",
                    p.file_name()
                        .map_or_else(String::new, |n| n.to_string_lossy().into_owned()),
                    h.x,
                    h.y,
                    h.value,
                    h.repaired,
                    h.excess,
                    if h.second { ", second look" } else { "" }
                )
            })
            .collect();
        eprintln!(
            "site hits       : plane {index}: {} repaired (members {:?}; by excess {}); {}",
            out.tally.total(),
            out.tally.hits,
            bins(&out.tally),
            list.join(", ")
        );
    }
    s.planes.insert(
        paths[0].clone(),
        (
            index,
            Plane {
                tally: out.tally,
                largest: largest.into_iter().take(3).collect(),
            },
        ),
    );
    Ok(())
}

/// Frame `index` (at `path`) is folded without a test, and why.
pub fn untested(index: usize, path: &Path, why: &'static str) {
    state()
        .untested
        .entry(path.to_path_buf())
        .or_insert((index, why));
}

fn bins(t: &Tally) -> String {
    let mut parts = Vec::new();
    let mut lo = 0.0;
    for (k, n) in t.by_excess.iter().enumerate() {
        let name = match EXCESS_BINS.get(k) {
            Some(hi) => format!("{lo:.0}-{hi:.0}"),
            None => format!(">={lo:.0}"),
        };
        parts.push(format!("{name}: {n}"));
        if let Some(hi) = EXCESS_BINS.get(k) {
            lo = *hi;
        }
    }
    parts.join(", ")
}

/// The closing line: planes tested and not, hits per frame, by excess.
pub fn report_line() -> Option<String> {
    if !matches!(mode(), Ok(Mode::Reject)) {
        return None;
    }
    let s = state();
    let mut total = Tally::default();
    for (_, p) in s.planes.values() {
        total.absorb(&p.tally);
    }
    let frames = s.planes.len() * 4;
    let mut why: BTreeMap<&str, usize> = BTreeMap::new();
    for (_, w) in s.untested.values() {
        *why.entry(*w).or_default() += 1;
    }
    let largest = s
        .planes
        .values()
        .flat_map(|(i, p)| p.largest.iter().map(move |(f, h)| (*i, f, h)))
        .max_by(|a, b| a.2.excess.total_cmp(&b.2.excess));
    Some(format!(
        "site hits       : {} planes tested ({} frames): {} repaired, {:.2} a frame (by excess {}; second \
         look {}); {} candidates, {} seen by a witness, {} with a witness off the sensor, {} beside a \
         clipped sample, {} on a lit background; untested planes: {}{}",
        s.planes.len(),
        frames,
        total.total(),
        total.total() as f64 / frames.max(1) as f64,
        bins(&total),
        total.second,
        total.candidates,
        total.witnessed,
        total.unwitnessable,
        total.near_clipping,
        total.on_light,
        if why.is_empty() {
            "none".to_string()
        } else {
            why.iter()
                .map(|(w, n)| format!("{n} {w}"))
                .collect::<Vec<_>>()
                .join(", ")
        },
        largest.map_or_else(String::new, |(i, f, h)| format!(
            "; largest plane {i} {} ({}, {}) +{:.0} DN",
            f.file_name()
                .map_or_else(String::new, |n| n.to_string_lossy().into_owned()),
            h.x,
            h.y,
            h.excess
        ))
    ))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_switch_parses_and_refuses_a_typo() {
        assert_eq!(parse("").unwrap(), Mode::Off);
        assert_eq!(parse("0").unwrap(), Mode::Off);
        assert_eq!(parse(" off ").unwrap(), Mode::Off);
        assert_eq!(parse("reject").unwrap(), Mode::Reject);
        assert!(parse("on").is_err());
        assert!(parse("1").is_err());
    }

    /// A kept key names the program and the noise model of the test, and
    /// there is none when either is not known. Off, it adds nothing.
    #[test]
    fn a_kept_key_names_the_program_and_the_noise_model() {
        assert_eq!(key_suffix().as_deref(), Some(""));
        let noise = crate::pixel_shift_cmd::tests::synthetic_noise();
        let other = NoiseModel::new(
            [strehl_core::noise::PlaneNoise {
                gain_dn_per_e: 0.5,
                ..*noise.plane(strehl_core::CfaPlane::ALL[0])
            }; 4],
            100.0,
            strehl_core::noise::Provenance::Fallback,
        );
        let key = suffix_of(Some("one"), Some(&noise)).unwrap();
        assert_eq!(suffix_of(Some("one"), Some(&noise)).unwrap(), key);
        assert_ne!(suffix_of(Some("two"), Some(&noise)).unwrap(), key);
        assert_ne!(suffix_of(Some("one"), Some(&other)).unwrap(), key);
        assert_eq!(suffix_of(None, Some(&noise)), None);
        assert_eq!(suffix_of(Some("one"), None), None);
        let build = crate::pixel_shift_cmd::build_identity().unwrap();
        let on = with_reject(noise.clone(), key_suffix).unwrap();
        assert_eq!(Some(on), suffix_of(Some(build), Some(&noise)));
    }

    #[test]
    fn bins_name_every_excess_range() {
        let t = Tally {
            by_excess: [1, 2, 3, 4, 5],
            ..Tally::default()
        };
        assert_eq!(
            bins(&t),
            "0-32: 1, 32-128: 2, 128-512: 3, 512-2048: 4, >=2048: 5"
        );
    }
}
