//! P1 of the frontier plan (`docs/proposals/2026-12-image-quality-frontier/before-the-fold.md`): one level per
//! plane, measured from block means and divided out at the gather.
//!
//! `STREHL_PLANE_LEVEL`: `off` (default, unset) | `wander` | `flat` | `placebo`. With it on, before the fold
//! every stacked frame (a four-shot group's member 1) is decoded once more and reduced to green block means
//! over 128 x 128 photosites of the active area, with a clipped flag per block (a green sample within 2 codes
//! of the container top). The series `r_k` is the median, over blocks valid in both, of `L_k / L_(k-1)`
//! (valid: unclipped and above 30 DN in both); fewer than 200 valid blocks leave the step unmeasured (`r = 1`,
//! counted). `ln g_k = sum ln r`; `T` a robust local line through `ln g` (Gaussian weights, sigma 8 planes,
//! three reweightings at 2.5 robust sd); `wander`: `c_k = exp(ln g_k - T_k)`; `flat`: `c_k = g_k`; both
//! renormalised to a median of 1, and a plane with `|ln c| > 0.2` is left at 1 and counted. `placebo`:
//! `1 / c_k` of `wander` (must be worse).
//!
//! `STREHL_PLANE_LEVEL_PLANT=<file>` (control A1, with or without the level switch): lines `<plane index from
//! 0> <p>` multiply that plane's samples by `p` and its measured level with it, so `wander` sees the plant.
//!
//! Application: a four-shot group's member inverse gains, `1 / (gain_j c_k / p_k)`, in the CPU assembly
//! (`align_cmd` `measured_rows`) and the device's `RawGroup::inv` (`merge_cmd`), both through `divisor`
//! keyed by the group's member-1 path, as the photometric lane's diagnostic patch did. Groups rebuilt from
//! measured positions pass through the same inverse gains. The highlight companion is looked up by its own
//! path on both folds (the levels are keyed by the stacked frames, so it stays at 1): its ratio against the
//! base is fitted per plane from the data, so it follows the base's level. The diagnostic patch divided the
//! companion by the base's factor on the device only; here the two folds agree.
//! Not done (the specification's step 6): single frames and groups demoted to one shot (no inverse gains to
//! carry it: they stay at 1), the noise model's gain and read terms per frame, the per-frame ceilings and
//! the journal; the level pass is not cached. Unset, nothing here runs and every inverse gain has its bits.
use std::collections::HashMap;
use std::path::{Path, PathBuf};
use std::sync::OnceLock;

use anyhow::{Context, Result, bail};
use rayon::prelude::*;

pub const ENV: &str = "STREHL_PLANE_LEVEL";
pub const PLANT_ENV: &str = "STREHL_PLANE_LEVEL_PLANT";

#[derive(Debug, Clone, Copy, PartialEq)]
enum Mode {
    Off,
    Wander,
    Flat,
    Placebo,
}

fn mode() -> Result<Mode> {
    match std::env::var(ENV).ok().as_deref().map(str::trim) {
        None | Some("" | "off") => Ok(Mode::Off),
        Some("wander") => Ok(Mode::Wander),
        Some("flat") => Ok(Mode::Flat),
        Some("placebo") => Ok(Mode::Placebo),
        Some(other) => bail!("{ENV}={other:?} is not off, wander, flat or placebo"),
    }
}

/// The divisor of a plane's samples, `c_k / p_k`, by the stacked frame's path.
static TABLE: OnceLock<HashMap<PathBuf, f64>> = OnceLock::new();

/// The divisor of the samples of the group whose member 1 is `path`: 1 unless a level was prepared for it.
pub(crate) fn divisor(path: &Path) -> f64 {
    TABLE
        .get()
        .and_then(|t| t.get(path))
        .copied()
        .unwrap_or(1.0)
}

const BLOCK: usize = 128;
const MIN_DN: f64 = 30.0;
const MIN_BLOCKS: usize = 200;

/// Green block means (NaN where clipped or empty) of one frame.
fn block_means(path: &Path) -> Result<Vec<f64>> {
    let f =
        strehl_raw::decode(path).with_context(|| format!("{ENV}: decoding {}", path.display()))?;
    let (w, h) = (f.active.width, f.active.height);
    let (bx, by) = (w / BLOCK, h / BLOCK);
    let black = f64::from(f.levels.black);
    let top = strehl_core::clip::CONTAINER_MAX_DN - 2;
    let mut out = vec![f64::NAN; bx * by];
    out.par_chunks_mut(bx).enumerate().for_each(|(j, row)| {
        for (i, o) in row.iter_mut().enumerate() {
            let (mut s, mut n, mut clipped) = (0f64, 0usize, false);
            for y in j * BLOCK..(j + 1) * BLOCK {
                let base = (f.active.y + y) * f.stride + f.active.x;
                for x in i * BLOCK..(i + 1) * BLOCK {
                    if (x + y) % 2 == 1 {
                        let v = f.data[base + x];
                        clipped |= v >= top;
                        s += f64::from(v) - black;
                        n += 1;
                    }
                }
            }
            if !clipped && n > 0 {
                *o = s / n as f64;
            }
        }
    });
    Ok(out)
}

fn median(mut v: Vec<f64>) -> f64 {
    v.sort_by(f64::total_cmp);
    let n = v.len();
    if n == 0 {
        return f64::NAN;
    }
    if n % 2 == 1 {
        v[n / 2]
    } else {
        0.5 * (v[n / 2 - 1] + v[n / 2])
    }
}

/// Robust local line through `y` (Gaussian weights, sigma 8, three reweightings at 2.5 robust sd), evaluated
/// at every index.
fn trend(y: &[f64]) -> Vec<f64> {
    let n = y.len();
    let mut rw = vec![1.0; n];
    let mut t = vec![0.0; n];
    for _ in 0..4 {
        #[allow(clippy::needless_range_loop)]
        for i in 0..n {
            let (mut sw, mut sx, mut sy, mut sxx, mut sxy) = (0.0, 0.0, 0.0, 0.0, 0.0);
            for k in 0..n {
                let x = k as f64 - i as f64;
                let w = (-0.5 * (x / 8.0).powi(2)).exp() * rw[k];
                sw += w;
                sx += w * x;
                sy += w * y[k];
                sxx += w * x * x;
                sxy += w * x * y[k];
            }
            let det = sw * sxx - sx * sx;
            t[i] = if det.abs() > 1e-12 {
                (sy * sxx - sx * sxy) / det
            } else {
                sy / sw
            };
        }
        let res: Vec<f64> = y.iter().zip(&t).map(|(a, b)| a - b).collect();
        let m = median(res.clone());
        let s = 1.4826 * median(res.iter().map(|r| (r - m).abs()).collect()) + 1e-12;
        for (w, r) in rw.iter_mut().zip(&res) {
            *w = 1.0 / (r.abs() / (2.5 * s)).max(1.0).powi(2);
        }
    }
    t
}

fn plant(n: usize) -> Result<Vec<f64>> {
    let mut p = vec![1.0; n];
    if let Ok(file) = std::env::var(PLANT_ENV) {
        let text =
            std::fs::read_to_string(&file).with_context(|| format!("{PLANT_ENV}: {file}"))?;
        for line in text.lines().filter(|l| !l.trim().is_empty()) {
            let mut it = line.split_whitespace();
            let (Some(k), Some(v)) = (it.next(), it.next()) else {
                bail!("{PLANT_ENV}: bad line {line:?}");
            };
            let k: usize = k
                .parse()
                .with_context(|| format!("{PLANT_ENV}: plane index {k:?}"))?;
            let v: f64 = v
                .parse()
                .with_context(|| format!("{PLANT_ENV}: factor {v:?}"))?;
            anyhow::ensure!(
                k < n && v.is_finite() && v > 0.0,
                "{PLANT_ENV}: bad line {line:?}"
            );
            p[k] = v;
        }
    }
    Ok(p)
}

/// Measure and install the levels for the stacked frames `paths` (member 1 of each group, in stack order).
/// Does nothing when neither switch is set, or when a table is already installed (a process folds one
/// stack). Call before the fold.
pub(crate) fn prepare(paths: &[PathBuf]) -> Result<()> {
    let mode = mode()?;
    let planted = std::env::var_os(PLANT_ENV).is_some();
    if (mode == Mode::Off && !planted) || TABLE.get().is_some() {
        return Ok(());
    }
    let n = paths.len();
    let p = plant(n)?;
    let t0 = std::time::Instant::now();
    let mut c = vec![1.0f64; n];
    let mut line = String::new();
    if mode != Mode::Off && n >= 2 {
        let means: Vec<Vec<f64>> = paths
            .par_iter()
            .map(|q| block_means(q))
            .collect::<Result<_>>()?;
        let mut lng = vec![0.0f64; n];
        let mut unmeasured = 0;
        let mut steps = Vec::new();
        for k in 1..n {
            let ratios: Vec<f64> = means[k]
                .iter()
                .zip(&means[k - 1])
                .filter(|(a, b)| a.is_finite() && b.is_finite() && **a > MIN_DN && **b > MIN_DN)
                .map(|(a, b)| (a * p[k]) / (b * p[k - 1]))
                .collect();
            let r = if ratios.len() >= MIN_BLOCKS {
                median(ratios)
            } else {
                f64::NAN
            };
            let lr = if r.is_finite() && r > 0.0 {
                r.ln()
            } else {
                unmeasured += 1;
                0.0
            };
            steps.push(lr);
            lng[k] = lng[k - 1] + lr;
        }
        let tr = trend(&lng);
        let raw: Vec<f64> = match mode {
            Mode::Flat => lng.clone(),
            _ => lng.iter().zip(&tr).map(|(a, b)| a - b).collect(),
        };
        let mid = median(raw.clone());
        let mut refused = 0;
        for (ck, r) in c.iter_mut().zip(&raw) {
            let l = r - mid;
            *ck = if l.abs() > 0.2 {
                refused += 1;
                1.0
            } else {
                l.exp()
            };
        }
        let wander = lng
            .iter()
            .zip(&tr)
            .map(|(a, b)| (a - b).powi(2))
            .sum::<f64>()
            / n as f64;
        let largest = steps.iter().fold(0f64, |m, s| m.max(s.abs()));
        if mode == Mode::Placebo {
            c.iter_mut().for_each(|v| *v = 1.0 / *v);
        }
        line = format!(
            "wander {:.3} % rms about the trend, largest step {:.3} %, {unmeasured} step(s) unmeasured, {refused} plane(s) left at 1; ",
            100.0 * wander.sqrt(),
            100.0 * largest.exp_m1().abs()
        );
    }
    let mut table = HashMap::new();
    let (mut lo, mut hi) = (f64::INFINITY, 0f64);
    for (k, path) in paths.iter().enumerate() {
        let m = c[k] / p[k];
        lo = lo.min(m);
        hi = hi.max(m);
        table.insert(path.clone(), m);
    }
    TABLE
        .set(table)
        .map_err(|_| anyhow::anyhow!("{ENV}: the levels were prepared twice"))?;
    eprintln!(
        "plane level     : {ENV}={mode:?}{}: {line}sample divisors {lo:.5}..{hi:.5} over {n} planes ({:.1} s)",
        if planted {
            " with a planted series"
        } else {
            ""
        },
        t0.elapsed().as_secs_f64()
    );
    if std::env::var_os("STREHL_PLANE_LEVEL_DUMP").is_some() {
        let dump: Vec<String> = (0..n)
            .map(|k| {
                format!(
                    "{k} {} plant {:.6} level {:.6}",
                    paths[k].display(),
                    p[k],
                    c[k]
                )
            })
            .collect();
        eprintln!("plane level     : series\n{}", dump.join("\n"));
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_trend_follows_a_line_and_ignores_one_outlier() {
        let mut y: Vec<f64> = (0..40).map(|k| 0.001 * k as f64).collect();
        y[20] += 0.05;
        let t = trend(&y);
        for (k, v) in t.iter().enumerate() {
            assert!((v - 0.001 * k as f64).abs() < 2e-3, "plane {k}: {v}");
        }
    }

    #[test]
    fn an_unprepared_divisor_is_one() {
        assert_eq!(
            divisor(Path::new("nowhere.ARW")).to_bits(),
            1.0f64.to_bits()
        );
    }
}
