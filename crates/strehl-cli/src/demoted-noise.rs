//! Survey Q26 follow-up (`STREHL_DEMOTED_NOISE`, default off): each plane of
//! a four-shot stack gated at its own noise.
//!
//! The fold gates every plane against one injected model, the single
//! exposure's (`luma_variance`, and the band floor the probe measures by
//! pushing white noise through a single-exposure gather). An assembled
//! four-shot plane's green is the mean of two members' greens
//! (`strehl_core::pixel_shift::assemble`), so its green luma carries half a
//! single exposure's variance; a demoted plane (member 1 demosaiced), a
//! single-shot plane and an incomplete group's member carry all of it. In a
//! stack of assembled planes the few single-exposure planes then read twice
//! as noisy in their own noise units, clear the gate and the ensemble gate's
//! dominance test on plain ground, and win the selection there
//! (`experiments/q26-demoted-noise-2026-11-28`).
//!
//! The switch scales the one injected model per frame
//! ([`NoiseModel::with_variance_scale`]); nothing estimates noise here.
//!
//! - `off` (unset, empty, `0`): the stack's model for every frame, unchanged.
//! - `model`: every frame at its real noise: an assembled plane at
//!   [`ASSEMBLED_VARIANCE`] of the model, a single exposure at the model, a
//!   demoted plane whose members `STREHL_DEMOTED_MEMBERS=fold` folded in at
//!   one over its samples per site (ARGUED: members' Malvar estimates taken
//!   as independent samples).
//! - `relative`: the same ratios with the assembled planes left at the model
//!   (so every assembled plane's weights are the default's): a single
//!   exposure at `1 / ASSEMBLED_VARIANCE` of it.
//! - `placebo:I,J,...`: the `relative` inflation applied instead to the
//!   listed frames, whatever they are; every other frame at the model.
//!
//! Only a render that assembles four-shot groups (`STREHL_PIXEL_SHIFT=remosaic`
//! or `remosaic-ungated`) has planes of two kinds; on any other the switch
//! changes nothing.

use std::collections::{BTreeSet, HashMap};
use std::sync::{Mutex, OnceLock};

use anyhow::{Context, Result};
use strehl_core::noise::NoiseModel;

pub const ENV: &str = "STREHL_DEMOTED_NOISE";

/// An assembled plane's green luma variance over a single exposure's: each
/// green site is the mean of two members' independent samples (DERIVED from
/// `pixel_shift::assemble`; the warp's transfer is the probe's in both).
pub const ASSEMBLED_VARIANCE: f32 = 0.5;

#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Mode {
    Off,
    Model,
    Relative,
    Placebo(BTreeSet<usize>),
}

impl Mode {
    /// Unset, empty, `0` or `off`: [`Mode::Off`]; `model`; `relative`;
    /// `placebo:` and a comma-separated, non-empty list of frame indices.
    pub fn parse(value: Option<&str>) -> Result<Self> {
        match value.map(str::trim) {
            None | Some("") | Some("0") | Some("off") => Ok(Self::Off),
            Some("model") => Ok(Self::Model),
            Some("relative") => Ok(Self::Relative),
            Some(v) if v.starts_with("placebo:") => {
                let list = &v["placebo:".len()..];
                let frames = list
                    .split(',')
                    .map(str::trim)
                    .filter(|s| !s.is_empty())
                    .map(|s| {
                        s.parse::<usize>()
                            .with_context(|| format!("{ENV}: {s:?} is not a frame index"))
                    })
                    .collect::<Result<BTreeSet<_>>>()?;
                anyhow::ensure!(
                    !frames.is_empty(),
                    "{ENV}=placebo: needs at least one frame"
                );
                Ok(Self::Placebo(frames))
            }
            Some(other) => anyhow::bail!(
                "{ENV}: expected off, model, relative or placebo:I,J,..., got {other:?}"
            ),
        }
    }

    pub fn from_env() -> Result<Self> {
        match std::env::var(ENV) {
            Err(std::env::VarError::NotPresent) => Ok(Self::Off),
            Err(e) => Err(e).context(ENV),
            Ok(v) => Self::parse(Some(&v)),
        }
    }
}

/// The process's mode, read once. A malformed value is an error at the
/// banner ([`banner`]); frames then see [`Mode::Off`] (the render has
/// already failed by then).
fn mode() -> &'static Mode {
    static MODE: OnceLock<Mode> = OnceLock::new();
    MODE.get_or_init(|| Mode::from_env().unwrap_or(Mode::Off))
}

/// What a frame is, for its noise.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Kind {
    /// A four-shot group assembled from measured channels at the gather.
    Assembled,
    /// One exposure: a demoted group's member 1, a single-shot plane, an
    /// incomplete group's member, or any frame of an ordinary stack.
    Single,
    /// A demoted group's member 1 with its members folded in
    /// (`STREHL_DEMOTED_MEMBERS=fold`) at this many samples per site.
    Folded(f32),
}

/// A frame's variance relative to the stack's model under `mode`, or `None`
/// for the model itself. `assembling`: the render assembles four-shot groups.
pub fn scale_for(mode: &Mode, assembling: bool, index: usize, kind: Kind) -> Option<f32> {
    if !assembling {
        return None;
    }
    let real = match kind {
        Kind::Assembled => ASSEMBLED_VARIANCE,
        Kind::Single => 1.0,
        Kind::Folded(n) if n.is_finite() && n >= 1.0 => 1.0 / n,
        Kind::Folded(_) => 1.0,
    };
    let s = match mode {
        Mode::Off => return None,
        Mode::Model => real,
        Mode::Relative => real / ASSEMBLED_VARIANCE,
        Mode::Placebo(frames) if frames.contains(&index) => 1.0 / ASSEMBLED_VARIANCE,
        Mode::Placebo(_) => return None,
    };
    (s != 1.0).then_some(s)
}

/// Samples per site of each demoted frame whose members were folded in,
/// recorded by the fold of its members (`StackGroups::fold_demoted`).
fn folded() -> &'static Mutex<HashMap<usize, f32>> {
    static FOLDED: OnceLock<Mutex<HashMap<usize, f32>>> = OnceLock::new();
    FOLDED.get_or_init(Default::default)
}

/// `STREHL_DEMOTED_MEMBERS=fold` folded frame `index`'s members in at
/// `samples` samples per site.
pub fn record_folded(index: usize, samples: f32) {
    folded().lock().unwrap().insert(index, samples);
}

/// The model frame `index` is gated with, if not the stack's: `assembled` is
/// whether its gather assembled a four-shot group.
pub fn frame_model(
    noise: &NoiseModel,
    index: usize,
    assembled: bool,
    colour_scales: Option<[f32; 3]>,
) -> Option<NoiseModel> {
    // P4's exact assembly: each colour at its own kernel's noise (red,
    // green and blue differ: one `stillD` group read 1.56 / 1.27 / 1.56).
    // They come with the frame's group (`MeasuredGroup::noise_scales`), so
    // they are this run's. `None` in every other mode, so nothing below
    // changes there.
    if let Some(c) = colour_scales {
        let k = if *mode() == Mode::Model {
            ASSEMBLED_VARIANCE
        } else {
            1.0
        };
        let c = c.map(|v| v * k);
        if c.iter().all(|v| v.is_finite() && *v > 0.0) && c.iter().any(|v| *v != 1.0) {
            return Some(noise.with_plane_variance_scales(|p| match p {
                strehl_core::CfaPlane::R => c[0],
                strehl_core::CfaPlane::B => c[2],
                _ => c[1],
            }));
        }
        return None;
    }
    // Survey N11: a plane assembled from measured positions is gated at the
    // noise its stencils give it, relative to an assembled plane (`model`
    // puts assembled planes at ASSEMBLED_VARIANCE of the model). `None` under
    // `STREHL_PIXEL_SHIFT_ASSEMBLY=gated` and for every frame not so assembled.
    if let Some(s) = crate::measured_assembly::recorded_scale(index) {
        let s = if *mode() == Mode::Model {
            s * ASSEMBLED_VARIANCE
        } else {
            s
        };
        return (s.is_finite() && s > 0.0 && s != 1.0).then(|| noise.with_variance_scale(s));
    }
    let mode = mode();
    if *mode == Mode::Off {
        return None;
    }
    let kind = if assembled {
        Kind::Assembled
    } else {
        match folded().lock().unwrap().get(&index) {
            Some(&n) => Kind::Folded(n),
            None => Kind::Single,
        }
    };
    let s = scale_for(
        mode,
        crate::pixel_shift_cmd::assembly_requested(),
        index,
        kind,
    )?;
    Some(noise.with_variance_scale(s))
}

/// The banner line, `None` with the switch off; an error for a malformed
/// value.
pub fn banner() -> Result<Option<String>> {
    let mode = Mode::from_env()?;
    let assembling = crate::pixel_shift_cmd::assembly_requested();
    let what = match &mode {
        Mode::Off => return Ok(None),
        Mode::Model => format!(
            "MODEL -- each plane gated at its own noise: assembled four-shot planes at {ASSEMBLED_VARIANCE} of the model's variance, single exposures at the model, demoted planes with folded members at 1 / samples per site"
        ),
        Mode::Relative => format!(
            "RELATIVE -- single-exposure planes gated at {} x the model's variance, assembled planes at the model",
            1.0 / ASSEMBLED_VARIANCE
        ),
        Mode::Placebo(frames) => format!(
            "PLACEBO -- frames {:?} gated at {} x the model's variance, every other plane at the model",
            frames,
            1.0 / ASSEMBLED_VARIANCE
        ),
    };
    Ok(Some(format!(
        "demoted noise   : {what} ({ENV}){}",
        if assembling {
            ""
        } else {
            "; this render assembles no four-shot group, so nothing changes"
        }
    )))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_switch_parses_and_defaults_off() {
        for off in [None, Some(""), Some(" "), Some("0"), Some("off")] {
            assert_eq!(Mode::parse(off).unwrap(), Mode::Off, "{off:?}");
        }
        assert_eq!(Mode::parse(Some("model")).unwrap(), Mode::Model);
        assert_eq!(Mode::parse(Some(" relative ")).unwrap(), Mode::Relative);
        assert_eq!(
            Mode::parse(Some("placebo:12, 3,40")).unwrap(),
            Mode::Placebo([3, 12, 40].into_iter().collect())
        );
        // The failing inputs: a typo, an empty or malformed list.
        for bad in [
            "on",
            "Model",
            "placebo:",
            "placebo:3,x",
            "placebo:-1",
            "placebo",
        ] {
            assert!(Mode::parse(Some(bad)).is_err(), "{bad} was accepted");
        }
    }

    #[test]
    fn off_and_ordinary_stacks_change_nothing() {
        for kind in [Kind::Assembled, Kind::Single, Kind::Folded(3.98)] {
            assert_eq!(scale_for(&Mode::Off, true, 7, kind), None);
            for mode in [
                Mode::Model,
                Mode::Relative,
                Mode::Placebo([7].into_iter().collect()),
            ] {
                assert_eq!(scale_for(&mode, false, 7, kind), None, "{mode:?} {kind:?}");
            }
        }
    }

    #[test]
    fn each_plane_gets_its_real_noise() {
        let m = Mode::Model;
        assert_eq!(scale_for(&m, true, 0, Kind::Assembled), Some(0.5));
        assert_eq!(scale_for(&m, true, 0, Kind::Single), None);
        assert_eq!(scale_for(&m, true, 0, Kind::Folded(4.0)), Some(0.25));
        // A fold that placed nothing is one exposure.
        assert_eq!(scale_for(&m, true, 0, Kind::Folded(1.0)), None);
        assert_eq!(scale_for(&m, true, 0, Kind::Folded(f32::NAN)), None);
        let r = Mode::Relative;
        assert_eq!(scale_for(&r, true, 0, Kind::Assembled), None);
        assert_eq!(scale_for(&r, true, 0, Kind::Single), Some(2.0));
        assert_eq!(scale_for(&r, true, 0, Kind::Folded(4.0)), Some(0.5));
        // The two modes differ by one factor on every kind: the same ratios.
        for kind in [Kind::Assembled, Kind::Single, Kind::Folded(3.98)] {
            let a = scale_for(&m, true, 0, kind).unwrap_or(1.0);
            let b = scale_for(&r, true, 0, kind).unwrap_or(1.0);
            assert!((b / a - 2.0).abs() < 1e-6, "{kind:?}: {a} {b}");
        }
    }

    #[test]
    fn the_placebo_inflates_only_its_frames() {
        let p = Mode::Placebo([5, 9].into_iter().collect());
        assert_eq!(scale_for(&p, true, 5, Kind::Assembled), Some(2.0));
        assert_eq!(scale_for(&p, true, 9, Kind::Single), Some(2.0));
        assert_eq!(scale_for(&p, true, 6, Kind::Single), None);
        assert_eq!(scale_for(&p, true, 6, Kind::Assembled), None);
    }

    #[test]
    fn the_scale_reaches_the_variance_the_fold_reads() {
        // The fold's per-pixel variance is `luma_variance` of the frame's
        // model: an assembled plane's must halve, a single exposure's not
        // move. The failing input: a model left unscaled reads ratio 1.
        let noise = crate::pixel_shift_cmd::tests::synthetic_noise();
        let luma = [0.0f32, 40.0, 900.0, 6000.0];
        let mut base = [0.0f32; 4];
        strehl_core::pyramid::luma_variance(&luma, &noise, &mut base);
        let s = scale_for(&Mode::Model, true, 0, Kind::Assembled).unwrap();
        let assembled = noise.with_variance_scale(s);
        let mut var = [0.0f32; 4];
        strehl_core::pyramid::luma_variance(&luma, &assembled, &mut var);
        for (v, b) in var.iter().zip(&base) {
            assert!((v / b - 0.5).abs() < 1e-5, "{v} {b}");
        }
        let mut same = [0.0f32; 4];
        strehl_core::pyramid::luma_variance(&luma, &noise, &mut same);
        assert!(
            same.iter()
                .zip(&base)
                .all(|(a, b)| (a / b - 0.5).abs() > 0.4),
            "an unscaled model must fail the check above"
        );
    }
}
