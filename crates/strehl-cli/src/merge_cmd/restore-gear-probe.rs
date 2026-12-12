//! Lane restore-gear (2026-12-11), experiment hooks only. None is a product
//! switch; unset, each is skipped and the render's bytes are unchanged.
//!
//! * [`PROBE_ENV`] `=<path>`: write the restoration's measurement as JSON:
//!   every usable tile's own radial spectra (the halves' and the reference's
//!   signal and noise, per channel R, G, B), its share of confident cells and
//!   the spread of its cells' focus, the capture's gear, and, when the
//!   restoration designs, what it designed. The sum of tiles' spectra is
//!   linear (`SpectrumSum::radial` of a sum is the mean of the tiles'
//!   `radial_terms`), so any subset of tiles can be re-measured offline with
//!   the engine's own functions (`strehl-core/examples/restore-gear-probe.rs`).
//!   Written before the tile limit is tested, so a short stack still records.
//! * [`MIN_TILES_ENV`] `=1..8`: the least number of usable tiles `restore`
//!   accepts (the shipped limit is 8). Only `restore`'s own test; the
//!   near-clip level's `step` search keeps 8.
//! * [`BLEND_PIN_ENV`] `=r,g,b` (three constants) or `=<path>` (JSON
//!   `{"transfer": [[72 bins], [72], [72]]}`): the blend transfer the model
//!   uses, in place of the one measured on the tiles. Used as given: not
//!   clipped to 0.3-1.15, so a deliberately wrong pin can be planted.
use super::*;

pub(super) const PROBE_ENV: &str = "STREHL_RESTORE_GEAR_PROBE";
pub(super) const MIN_TILES_ENV: &str = "STREHL_RESTORE_MIN_TILES";
pub(super) const BLEND_PIN_ENV: &str = "STREHL_RESTORE_BLEND_PIN";

/// The probe's path, when asked for.
pub(super) fn probe_path() -> Option<PathBuf> {
    std::env::var_os(PROBE_ENV).map(PathBuf::from)
}

/// `restore`'s least number of usable tiles ([`MIN_TILES_ENV`]).
pub(super) fn min_tiles() -> Result<usize> {
    match std::env::var(MIN_TILES_ENV) {
        Err(std::env::VarError::NotPresent) => Ok(MIN_TILES),
        Err(e) => Err(e).context(MIN_TILES_ENV),
        Ok(v) => parse_min_tiles(&v),
    }
}

fn parse_min_tiles(v: &str) -> Result<usize> {
    let n: usize = v
        .trim()
        .parse()
        .with_context(|| format!("{MIN_TILES_ENV}={v:?} is not a whole number"))?;
    ensure!(
        (1..=MIN_TILES).contains(&n),
        "{MIN_TILES_ENV} must lie in 1-{MIN_TILES}, not {n}"
    );
    Ok(n)
}

/// The pinned blend transfer per channel ([`BLEND_PIN_ENV`]), `bins` long.
pub(super) fn blend_pin(bins: usize) -> Result<Option<[Vec<f64>; 3]>> {
    match std::env::var(BLEND_PIN_ENV) {
        Err(std::env::VarError::NotPresent) => Ok(None),
        Err(e) => Err(e).context(BLEND_PIN_ENV),
        Ok(v) => parse_blend_pin(&v, bins).map(Some),
    }
}

fn parse_blend_pin(v: &str, bins: usize) -> Result<[Vec<f64>; 3]> {
    let parts: Vec<&str> = v.split(',').map(str::trim).collect();
    if parts.len() == 3
        && let (Ok(r), Ok(g), Ok(b)) = (
            parts[0].parse::<f64>(),
            parts[1].parse::<f64>(),
            parts[2].parse::<f64>(),
        )
    {
        let all = [r, g, b];
        ensure!(
            all.iter().all(|x| x.is_finite() && *x > 0.0 && *x <= 4.0),
            "{BLEND_PIN_ENV}: each constant must lie in (0, 4]"
        );
        return Ok(all.map(|x| vec![x; bins]));
    }
    let text =
        std::fs::read_to_string(v).with_context(|| format!("{BLEND_PIN_ENV}: reading {v}"))?;
    let json: serde_json::Value =
        serde_json::from_str(&text).with_context(|| format!("{BLEND_PIN_ENV}: parsing {v}"))?;
    let rows = json
        .get("transfer")
        .and_then(serde_json::Value::as_array)
        .with_context(|| format!("{BLEND_PIN_ENV}: {v} has no \"transfer\" array"))?;
    ensure!(
        rows.len() == 3,
        "{BLEND_PIN_ENV}: \"transfer\" needs three channels"
    );
    let mut out: [Vec<f64>; 3] = Default::default();
    for (c, row) in rows.iter().enumerate() {
        let vals: Vec<f64> = row
            .as_array()
            .context("a channel's transfer is not an array")?
            .iter()
            .map(|x| x.as_f64().context("a transfer value is not a number"))
            .collect::<Result<_>>()?;
        ensure!(
            vals.len() == bins && vals.iter().all(|x| x.is_finite() && *x > 0.0),
            "{BLEND_PIN_ENV}: channel {c} needs {bins} positive values"
        );
        out[c] = vals;
    }
    Ok(out)
}

/// What the planner knew of a tile, for the probe: its share of confident
/// cells and its confident cells' focus (frames) at the 10th, 50th and 90th
/// percentile.
#[derive(Clone, Copy, Debug)]
pub(super) struct Meta {
    pub share: f64,
    pub focus: [f32; 3],
}

/// [`Meta`] from the planner's sorted confident depths `d` of a tile.
pub(super) fn meta(good: usize, cells: usize, d: &[f32]) -> Meta {
    let at = |q: f64| d[((d.len() - 1) as f64 * q).round() as usize];
    Meta {
        share: good as f64 / cells as f64,
        focus: [at(0.1), at(0.5), at(0.9)],
    }
}

fn spectrum_json(s: &core::Spectrum) -> serde_json::Value {
    serde_json::json!({ "signal": s.signal, "noise": s.noise })
}

/// One usable tile's record.
pub(super) fn tile_json(
    t: &Tile,
    meta: Option<&Meta>,
    own: &[core::Spectrum],
    reference: &[core::Spectrum],
) -> serde_json::Value {
    serde_json::json!({
        "x0": t.x0, "y0": t.y0, "frames": t.frames,
        "share": meta.map(|m| m.share),
        "focus_p10_p50_p90": meta.map(|m| m.focus),
        "own": own.iter().map(spectrum_json).collect::<Vec<_>>(),
        "reference": reference.iter().map(spectrum_json).collect::<Vec<_>>(),
    })
}

/// The capture's gear as the store keys it.
pub(super) fn source_json(source: Option<&Source>) -> serde_json::Value {
    match source {
        None => serde_json::Value::Null,
        Some(s) => serde_json::json!({
            "capture": s.name, "camera": s.camera, "lens_type3": s.lens_type3,
            "lens_model": s.lens_model, "f_number": s.f_number, "focus": s.focus,
        }),
    }
}

/// Write the probe's JSON.
pub(super) fn write(path: &Path, value: &serde_json::Value) -> Result<()> {
    std::fs::write(path, serde_json::to_string(value)?)
        .with_context(|| format!("{PROBE_ENV}: writing {}", path.display()))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_tile_limit_knob_takes_one_to_eight_only() {
        assert_eq!(parse_min_tiles("1").unwrap(), 1);
        assert_eq!(parse_min_tiles(" 8 ").unwrap(), 8);
        assert!(parse_min_tiles("0").is_err());
        assert!(parse_min_tiles("9").is_err());
        assert!(parse_min_tiles("x").is_err());
    }

    #[test]
    fn a_blend_pin_reads_constants_or_a_file() {
        let p = parse_blend_pin("0.5, 1.0,2", 4).unwrap();
        assert_eq!(p[0], vec![0.5; 4]);
        assert_eq!(p[2], vec![2.0; 4]);
        assert!(parse_blend_pin("0,1,1", 4).is_err());
        let dir = std::env::temp_dir().join(format!("strehl-blend-pin-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let f = dir.join("pin.json");
        std::fs::write(&f, r#"{"transfer": [[1,1],[0.5,0.5],[2,2]]}"#).unwrap();
        let p = parse_blend_pin(f.to_str().unwrap(), 2).unwrap();
        assert_eq!(p[1], vec![0.5, 0.5]);
        assert!(parse_blend_pin(f.to_str().unwrap(), 3).is_err());
        std::fs::remove_dir_all(&dir).unwrap();
    }

    #[test]
    fn the_meta_takes_percentiles_of_the_sorted_depths() {
        let d: Vec<f32> = (0..11).map(|i| i as f32).collect();
        let m = meta(11, 22, &d);
        assert_eq!(m.share, 0.5);
        assert_eq!(m.focus, [1.0, 5.0, 9.0]);
    }
}
