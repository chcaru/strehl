//! `STREHL_PLACEMENT_FIELD` (default off; fix round 2026-12-09, placement
//! lane): a local placement correction before the fold.
//!
//! # Why
//!
//! The warp map places each frame by one similarity. Adjacent planes so
//! placed still disagree locally, per 192 px tile, by 0.1-0.5 plane px,
//! vertical about twice horizontal
//! (`experiments/audit-2026-12-08/merge.md`, item 3;
//! `experiments/fixes-2026-12-09/review.md`, row 3: what remains after the
//! best similarity of each pair, so no better global map removes it). Where
//! the fold blends or switches between such planes it keeps less detail and
//! can draw seams along selection boundaries.
//!
//! # What
//!
//! Each placed frame `k` may carry a [`LocalField`] `u_k`: the gather pulls
//! the frame at `t_k(p) + u_k(p)` instead of `t_k(p)`, inside the same single
//! Catmull-Rom resample (no second resampling), on the CPU
//! (`align_cmd::warp_fullres_banded`) and the device (`fold.wgsl`,
//! `field_at`) alike, with the same bits. The field is the in-focus solve's
//! own tile measurements, integrated per tile node over direct pairs of every
//! span (`align_infocus::field`), so it exists only where the stack's map is
//! the in-focus one. The frame's highlight companion and the companion's
//! brightness lookups keep the similarity alone (a known approximation where
//! the companion replaces glints).
//!
//! # Switches
//!
//! - `STREHL_PLACEMENT_FIELD` = `off` (unset) | `on` | `zero` (the placebo: the
//!   field's grid with every value zero, which must render byte-identical to
//!   off) | `reversed` (every value negated: a causal control).
//! - `STREHL_PLACEMENT_FIELD_FILE` = a field file (research): used instead of
//!   the one the solve wrote beside the map.
use super::*;
use std::sync::{Arc, RwLock};
use strehl_core::align::LocalField;

pub(crate) const ENV: &str = "STREHL_PLACEMENT_FIELD";
pub(crate) const FILE_ENV: &str = "STREHL_PLACEMENT_FIELD_FILE";
/// The field file's first line.
pub(crate) const MAGIC: &str = "strehl-placement-field 1";
/// The field estimator's generation, hashed into the solve's cache key when
/// the switch is on. **Bump whenever `align_infocus::field` changes.**
pub(crate) const FIELD_GENERATION: u32 = 1;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) enum Mode {
    Off,
    On,
    Zero,
    Reversed,
}

pub(crate) fn mode() -> Result<Mode> {
    match std::env::var(ENV) {
        Err(std::env::VarError::NotPresent) => Ok(Mode::Off),
        Err(e) => Err(e).context(ENV),
        Ok(v) => match v.trim() {
            "" | "0" | "off" => Ok(Mode::Off),
            "1" | "on" => Ok(Mode::On),
            "zero" => Ok(Mode::Zero),
            "reversed" => Ok(Mode::Reversed),
            other => bail!("{ENV}={other:?} is not off, on, zero or reversed"),
        },
    }
}

/// A stack's fields: one per frame index, `None` where a frame has none.
#[derive(Clone, Debug, PartialEq)]
pub(crate) struct Fields {
    pub frames: Vec<Option<LocalField>>,
}

fn hex32(v: f32) -> String {
    format!("{:08x}", v.to_bits())
}

fn parse32(s: &str) -> Result<f32> {
    Ok(f32::from_bits(u32::from_str_radix(s, 16).with_context(
        || format!("{s:?} is not an f32 bit pattern"),
    )?))
}

impl Fields {
    /// The text form: the magic, `frames N`, then one line per frame with a
    /// field: `k nx ny x0 y0 inv_step` and the values (x, y per node,
    /// row-major), every float as its f32 bit pattern in hex.
    pub(crate) fn to_text(&self) -> String {
        let mut s = format!("{MAGIC}\nframes {}\n", self.frames.len());
        for (k, f) in self.frames.iter().enumerate() {
            let Some(f) = f else { continue };
            s += &format!(
                "{k} {} {} {} {} {}",
                f.nx,
                f.ny,
                hex32(f.x0),
                hex32(f.y0),
                hex32(f.inv_step)
            );
            for v in &f.values {
                s += &format!(" {} {}", hex32(v[0]), hex32(v[1]));
            }
            s.push('\n');
        }
        s
    }

    pub(crate) fn parse(text: &str) -> Result<Self> {
        let mut lines = text.lines();
        ensure!(lines.next() == Some(MAGIC), "not a {MAGIC} file");
        let n: usize = lines
            .next()
            .and_then(|l| l.strip_prefix("frames "))
            .context("missing `frames N`")?
            .trim()
            .parse()?;
        let mut frames = vec![None; n];
        for line in lines.filter(|l| !l.trim().is_empty()) {
            let t: Vec<&str> = line.split_whitespace().collect();
            ensure!(t.len() >= 6, "short field line");
            let k: usize = t[0].parse()?;
            let (nx, ny): (usize, usize) = (t[1].parse()?, t[2].parse()?);
            ensure!(
                k < n && nx >= 2 && ny >= 2 && t.len() == 6 + 2 * nx * ny,
                "field line for frame {k} is malformed"
            );
            let values = t[6..]
                .chunks(2)
                .map(|c| Ok([parse32(c[0])?, parse32(c[1])?]))
                .collect::<Result<Vec<_>>>()?;
            ensure!(
                values.iter().flatten().all(|v| v.is_finite()),
                "field for frame {k} is not finite"
            );
            let f = LocalField {
                nx,
                ny,
                x0: parse32(t[3])?,
                y0: parse32(t[4])?,
                inv_step: parse32(t[5])?,
                values,
            };
            ensure!(
                f.x0.is_finite() && f.y0.is_finite() && f.inv_step.is_finite() && f.inv_step > 0.0,
                "field grid for frame {k} is malformed"
            );
            frames[k] = Some(f);
        }
        Ok(Self { frames })
    }

    pub(crate) fn load(path: &Path) -> Result<Self> {
        let text =
            std::fs::read_to_string(path).with_context(|| format!("reading {}", path.display()))?;
        Self::parse(&text).with_context(|| path.display().to_string())
    }

    /// Write-then-rename beside `path`.
    pub(crate) fn save(&self, path: &Path) -> Result<()> {
        let tmp = path.with_extension("field.tmp");
        std::fs::write(&tmp, self.to_text())
            .with_context(|| format!("writing {}", tmp.display()))?;
        std::fs::rename(&tmp, path).with_context(|| format!("renaming to {}", path.display()))
    }
}

/// Where the solve keeps a map's field: beside the map.
pub(crate) fn path_beside(map: &Path) -> PathBuf {
    let name = map
        .file_name()
        .map(|n| n.to_string_lossy().into_owned())
        .unwrap_or_default();
    let stem = name.strip_suffix(".warpmap.txt").unwrap_or(&name);
    map.with_file_name(format!("{stem}.field.txt"))
}

static INSTALLED: RwLock<Option<Vec<Option<Arc<LocalField>>>>> = RwLock::new(None);

/// The sidecar the render's map was read from or written to (set by the
/// alignment), where the solve keeps the field beside it.
static MAP_PATH: RwLock<Option<PathBuf>> = RwLock::new(None);

pub(crate) fn set_map_path(path: &Path) {
    *MAP_PATH.write().unwrap_or_else(|e| e.into_inner()) = Some(path.to_path_buf());
}

/// Frame `index`'s field while a render runs with the switch on.
pub(crate) fn for_frame(index: usize) -> Option<Arc<LocalField>> {
    let guard = INSTALLED.read().unwrap_or_else(|e| e.into_inner());
    guard.as_ref()?.get(index)?.clone()
}

/// The largest displacement component of any installed field, plane px.
pub(crate) fn reach() -> f64 {
    let guard = INSTALLED.read().unwrap_or_else(|e| e.into_inner());
    guard.as_ref().map_or(0.0, |v| {
        v.iter().flatten().fold(0f64, |m, f| m.max(f.reach()))
    })
}

/// Full-resolution rows (or columns) a field can move a pull, rounded up.
pub(crate) fn reach_photosites() -> usize {
    (2.0 * reach()).ceil() as usize
}

/// Clears the fields when the render ends, however it ends.
pub(crate) struct Installed;

impl Drop for Installed {
    fn drop(&mut self) {
        *INSTALLED.write().unwrap_or_else(|e| e.into_inner()) = None;
    }
}

/// Install the fields when the switch asks (the solve's field lies beside
/// the render's map, [`set_map_path`]).
pub(crate) fn install_if_requested(frames: usize, aligned: bool) -> Result<Option<Installed>> {
    let m = mode()?;
    if m == Mode::Off {
        return Ok(None);
    }
    let map_path = MAP_PATH
        .read()
        .unwrap_or_else(|e| e.into_inner())
        .clone()
        .filter(|_| aligned);
    let map_path = map_path.as_deref();
    let path = match std::env::var_os(FILE_ENV).filter(|v| !v.is_empty()) {
        Some(p) => PathBuf::from(p),
        None => match map_path {
            Some(p) => path_beside(p),
            None => {
                eprintln!(
                    "placement field: NOT APPLIED -- {ENV} set, but the render has no warp map"
                );
                return Ok(None);
            }
        },
    };
    if !path.exists() {
        eprintln!(
            "placement field: NOT APPLIED -- {ENV} set, but there is no field at {} (the field is measured by the in-focus solve, STREHL_ALIGN_TILES=infocus)",
            path.display()
        );
        return Ok(None);
    }
    let fields = Fields::load(&path)?;
    ensure!(
        fields.frames.len() == frames,
        "{}: the field has {} frames, the render {frames}",
        path.display(),
        fields.frames.len()
    );
    let installed: Vec<Option<Arc<LocalField>>> = fields
        .frames
        .into_iter()
        .map(|f| {
            f.map(|f| {
                Arc::new(match m {
                    Mode::Zero => f.zeroed(),
                    Mode::Reversed => LocalField {
                        values: f.values.iter().map(|v| [-v[0], -v[1]]).collect(),
                        ..f
                    },
                    _ => f,
                })
            })
        })
        .collect();
    let with = installed.iter().flatten().count();
    let (mut sx, mut sy, mut nv, mut worst) = (0f64, 0f64, 0usize, 0f64);
    for f in installed.iter().flatten() {
        for v in &f.values {
            sx += f64::from(v[0]).powi(2);
            sy += f64::from(v[1]).powi(2);
            worst = worst.max(f64::from(v[0]).hypot(f64::from(v[1])));
            nv += 1;
        }
    }
    let nv = nv.max(1) as f64;
    eprintln!(
        "placement field: {} ({ENV}={}) from {}: {with} of {frames} frames, node rms x {:.3} y {:.3}, largest {:.3} plane px",
        match m {
            Mode::On => "ON",
            Mode::Zero => "PLACEBO, every value zero",
            Mode::Reversed => "REVERSED (control)",
            Mode::Off => unreachable!(),
        },
        match m {
            Mode::On => "on",
            Mode::Zero => "zero",
            Mode::Reversed => "reversed",
            Mode::Off => "off",
        },
        path.display(),
        (sx / nv).sqrt(),
        (sy / nv).sqrt(),
        worst
    );
    *INSTALLED.write().unwrap_or_else(|e| e.into_inner()) = Some(installed);
    Ok(Some(Installed))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn field(seed: f32) -> LocalField {
        LocalField {
            nx: 3,
            ny: 2,
            x0: -100.0,
            y0: -50.0,
            inv_step: 0.01,
            values: (0..6)
                .map(|i| [seed + i as f32 * 0.1, -seed * i as f32])
                .collect(),
        }
    }

    #[test]
    fn text_round_trips_to_the_bit() {
        let f = Fields {
            frames: vec![Some(field(0.3)), None, Some(field(-1.7e-3))],
        };
        assert_eq!(Fields::parse(&f.to_text()).unwrap(), f);
    }

    #[test]
    fn malformed_files_are_refused() {
        let good = Fields {
            frames: vec![Some(field(0.3))],
        }
        .to_text();
        assert!(Fields::parse(&good.replace(MAGIC, "strehl-placement-field 2")).is_err());
        let short: String = good.rsplitn(2, ' ').nth(1).unwrap().to_string() + "\n";
        assert!(Fields::parse(&short).is_err());
    }

    #[test]
    fn the_field_is_bilinear_and_held_beyond_its_nodes() {
        let f = field(0.3);
        // a node
        assert_eq!(f.at(-100.0, -50.0), (0.3, -0.0));
        // half way between nodes 0 and 1 of the first row
        let (x, _) = f.at(-50.0, -50.0);
        assert!((x - 0.35).abs() < 1e-6);
        // beyond the last node: held at it
        assert_eq!(f.at(1e4, 1e4), f.at(100.0, 50.0));
        assert_eq!(f.at(-1e4, -1e4), f.at(-100.0, -50.0));
        assert_eq!(f.zeroed().at(12.0, 7.0), (0.0, 0.0));
    }

    #[test]
    fn the_file_sits_beside_its_map() {
        assert_eq!(
            path_beside(Path::new("C:/c/stack-1-abc.warpmap.txt")),
            Path::new("C:/c/stack-1-abc.field.txt")
        );
    }
}
