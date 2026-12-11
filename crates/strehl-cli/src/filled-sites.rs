//! `STREHL_FILLED_SITES` (frontier plan P6): the sites the camera fills in.
//!
//! `off` (default, also unset or empty): nothing changes; the noise model
//! carries no map. `noise`: the stack's injected noise model carries the
//! body's filled-sites map from its data profile
//! ([`strehl_core::profile::filled_sites_map`]), and the consumers that read a
//! blue photosite's noise at a known site use it
//! ([`strehl_core::noise::NoiseModel::variance_at`] and
//! [`strehl_core::noise::NoiseModel::mean_variance_scale`]). `assemble`
//! (P6 step 4, leaving a filled sample out of the exact four-shot assembly)
//! is **refused** with an error: it needs P4's exact assembly and is not
//! built, and a value that parses and does nothing would look like one that
//! works.
//!
//! A body with no map, or a frame whose active area is not the one the map
//! was measured on, renders as under `off`, and says so.

use std::collections::HashMap;
use std::sync::{Mutex, OnceLock};

use anyhow::{Context, Result, bail};
use strehl_core::noise::NoiseModel;

pub const ENV: &str = "STREHL_FILLED_SITES";

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Mode {
    Off,
    Noise,
}

/// The switch, parsed once per process. Unset, empty, `0` or `off` is
/// [`Mode::Off`].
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

/// The body's parsed map, once per process and body.
fn map_for(
    camera: &str,
) -> Option<std::result::Result<strehl_core::filled_sites::FilledSitesMap, String>> {
    type Maps = HashMap<
        String,
        Option<std::result::Result<strehl_core::filled_sites::FilledSitesMap, String>>,
    >;
    static MAPS: OnceLock<Mutex<Maps>> = OnceLock::new();
    let mut maps = MAPS
        .get_or_init(Default::default)
        .lock()
        .unwrap_or_else(|e| e.into_inner());
    maps.entry(camera.to_string())
        .or_insert_with(|| {
            strehl_core::profile::filled_sites_map(camera).map(|r| r.map_err(|e| e.to_string()))
        })
        .clone()
}

fn parse(v: &str) -> Result<Mode> {
    match v.trim() {
        "" | "0" | "off" => Ok(Mode::Off),
        "noise" => Ok(Mode::Noise),
        "assemble" => bail!(
            "{ENV}=assemble is not built: it needs the exact four-shot assembly (plan P4). Use off or noise"
        ),
        other => bail!("{ENV}={other:?} is not off or noise"),
    }
}

/// The stack's noise model with the body's filled-sites map attached when
/// the switch asks for it. Under [`Mode::Off`] the model is returned
/// untouched. `active` is the frame's active area in the decoder's buffer.
pub fn attach(noise: NoiseModel, camera: &str, active: strehl_raw::Region) -> Result<NoiseModel> {
    attach_with(mode()?, noise, camera, active, true)
}

/// [`attach`] for a stage that builds its own model from the same frames
/// (once per run is enough for the banner).
pub fn attach_quiet(
    noise: NoiseModel,
    camera: &str,
    active: strehl_raw::Region,
) -> Result<NoiseModel> {
    attach_with(mode()?, noise, camera, active, false)
}

fn attach_with(
    mode: Mode,
    noise: NoiseModel,
    camera: &str,
    active: strehl_raw::Region,
    say: bool,
) -> Result<NoiseModel> {
    if mode == Mode::Off {
        return Ok(noise);
    }
    let area = [active.x, active.y, active.width, active.height];
    match map_for(camera) {
        None => {
            if say {
                eprintln!(
                    "filled sites    : {ENV}=noise, but {camera} has no map; model unchanged"
                );
            }
            Ok(noise)
        }
        Some(Err(e)) => {
            Err(anyhow::Error::msg(e)).with_context(|| format!("{camera}'s data profile"))
        }
        // The factors at the frames' ISO (the profile's `by_iso`; the review
        // of lane p6: lower from ISO 400).
        Some(Ok(map)) => match map.for_active_at(area, noise.iso) {
            Ok(sites) => {
                if say {
                    eprintln!(
                        "filled sites    : noise -- {} {:?} rows of {camera} (sensor rows {}..{} classed); photon variance x{}, read variance x{}",
                        sites.rows(),
                        sites.plane(),
                        map.measured_rows[0],
                        map.measured_rows[1],
                        sites.variance_factor(),
                        sites.read_variance_factor()
                    );
                }
                Ok(noise.with_filled_sites(sites))
            }
            Err(e) => {
                if say {
                    eprintln!("filled sites    : NOT APPLIED -- {e}");
                }
                Ok(noise)
            }
        },
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use strehl_core::noise::Levels;

    fn levels() -> Levels {
        Levels {
            black: 512.0,
            white: 15360.0,
        }
    }

    const A7CR_ACTIVE: strehl_raw::Region = strehl_raw::Region {
        x: 32,
        y: 20,
        width: 9504,
        height: 6336,
    };

    #[test]
    fn the_switch_parses_and_refuses_what_is_not_built() {
        assert_eq!(parse("").unwrap(), Mode::Off);
        assert_eq!(parse("off").unwrap(), Mode::Off);
        assert_eq!(parse(" noise ").unwrap(), Mode::Noise);
        assert!(
            parse("assemble")
                .unwrap_err()
                .to_string()
                .contains("not built")
        );
        assert!(parse("on").is_err());
    }

    #[test]
    fn off_leaves_the_model_alone_and_noise_attaches_the_body_map() {
        let base = strehl_core::profile::noise_model_for("ILCE-7CR", Some(100.0), levels());
        let off = attach_with(Mode::Off, base.clone(), "ILCE-7CR", A7CR_ACTIVE, false).unwrap();
        assert!(off.filled_sites().is_none());
        let on = attach_with(Mode::Noise, base.clone(), "ILCE-7CR", A7CR_ACTIVE, false).unwrap();
        assert_eq!(on.filled_sites().map(|s| s.rows()), Some(520));
        // another geometry or a body with no map: unchanged
        let moved = strehl_raw::Region {
            y: 22,
            ..A7CR_ACTIVE
        };
        let other = attach_with(Mode::Noise, base.clone(), "ILCE-7CR", moved, false).unwrap();
        assert!(other.filled_sites().is_none());
        let a7c2 = strehl_core::profile::noise_model_for("ILCE-7CM2", Some(100.0), levels());
        let none = attach_with(Mode::Noise, a7c2, "ILCE-7CM2", A7CR_ACTIVE, false).unwrap();
        assert!(none.filled_sites().is_none());
    }

    /// Integration (round 2): the map attached to a model carries the
    /// variance factors of the model's ISO (the profile's `by_iso`).
    #[test]
    fn the_attached_map_has_the_factors_of_the_frames_iso() {
        let at = |iso: f32| {
            let base = strehl_core::profile::noise_model_for("ILCE-7CR", Some(iso), levels());
            let on = attach_with(Mode::Noise, base, "ILCE-7CR", A7CR_ACTIVE, false).unwrap();
            let s = on.filled_sites().unwrap().clone();
            (s.variance_factor(), s.read_variance_factor())
        };
        assert_eq!(at(100.0), (0.59, 0.79));
        assert_eq!(at(1600.0), (0.537, 0.537));
    }
}
