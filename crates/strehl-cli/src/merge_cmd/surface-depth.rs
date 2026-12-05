//! GS1 of the specular-subject plan (`STREHL_FUSION=surface`): the depth map
//! the surface prior needs, with an uncertainty and a ground label.
//!
//! Measured in the depth pre-pass, from the same gathered green luma:
//!
//! 1. **Capped contrast energy.** Per frame, luma capped at [`CAP_TIMES`]
//!    its subject's median (the samples ten read-noise sigmas clear; not
//!    below 2 % of full scale), so a glint cannot be the peak. Per cell, the
//!    energy of the two finest bands over the cell's mean squared plus the
//!    bands' noise energy at that mean (the injected model): a dim leg then
//!    competes with a bright veil, and a plane whose mean a defocused glint
//!    lifts scores lower.
//! 2. **Candidates.** Per cell, the through-focus curve (smoothed 1-2-1),
//!    its local maxima; the best, and a second when it is at least
//!    [`COMPETE`] of the best and [`MIN_SEPARATION`] frames away (two
//!    surfaces, as a leg over a wing case or the wing's two layers).
//!    Confidence: the best over the curve's median, at least [`MIN_CONF`],
//!    and the best's band energy at least [`MIN_SNR`] times the noise's.
//! 3. **Regularised.** Among confident cells with two candidates, iterated
//!    conditional modes ([`SWEEPS`] sweeps): data cost `-ln(peak / best)`
//!    plus [`LAMBDA`] times a truncated-linear difference to the four
//!    neighbours (truncated at [`TRUNCATE`] frames), so a step between two
//!    surfaces stays a step.
//! 4. **Uncertainty.** A competing second surface: half the distance
//!    between the two. A cell without a confident peak takes the nearest
//!    confident cell's depth with [`FILL_U0`] frames plus [`FILL_U_CELL`] per
//!    cell of distance (at most [`FILL_U_MAX`]). A confident single peak: 0.
//! 5. **Ground.** A cell with no confident peak whose darkest state through
//!    focus is under [`GROUND_FRACTION`] of the subject's median is ground:
//!    the nearest subject depth, no extra uncertainty (the prior keeps it to
//!    the planes where the nearest subject is sharp, not a veil plane).
//!
//! The prior ([`strehl_core::pyramid::DepthGuide::multiply`]) then uses
//! `exp(-j^2 / 2 (a^2 + u^2))`: where `u` is large the factor tends to 1
//! and the merge is the election's.
use super::*;

/// The cap, times the frame's subject median.
const CAP_TIMES: f64 = 8.0;
/// The cap is not below this share of full scale.
const CAP_FLOOR: f64 = 0.02;
/// A second peak competes when it is at least this share of the best.
const COMPETE: f64 = 0.5;
/// Two candidates are at least this many frames apart.
const MIN_SEPARATION: usize = 3;
/// A cell is confident when its best peak is at least this times its curve's
/// median.
const MIN_CONF: f64 = 2.0;
/// ... and when the best peak's band energy is at least this times the noise
/// model's band energy at its level (as the in-focus survey's floor).
const MIN_SNR: f64 = 4.0;
const SWEEPS: usize = 5;
const LAMBDA: f64 = 0.5;
const TRUNCATE: f64 = 6.0;
const FILL_U0: f32 = 3.0;
const FILL_U_CELL: f32 = 0.25;
const FILL_U_MAX: f32 = 12.0;
/// Ground: no confident peak and darkest state under this share of the
/// subject's median.
const GROUND_FRACTION: f64 = 0.1;

/// Per cell: candidates (depth, peak) best first, confidence, darkest mean.
type CellCurve = (Vec<(f64, f64)>, f64, f64);

pub(super) struct Accum {
    cw: usize,
    ch: usize,
    frames: usize,
    /// `[frame * cells + cell]`; NaN for a frame not gathered.
    contrast: Vec<f32>,
    mean: Vec<f32>,
    /// Noise energy of the two bands per unit luma variance.
    kappa: f64,
    read_sigma: f64,
    full: f64,
    sigma_at: Box<dyn Fn(f32) -> f32 + Send + Sync>,
}

/// The result: per cell (`cw x ch`), depth in frames, uncertainty in
/// frames, ground label; counts for the log.
pub(super) struct Surface {
    pub depth: Vec<f32>,
    pub uncertainty: Vec<f32>,
    pub ground: Vec<bool>,
    pub confident: usize,
    pub competing: usize,
    pub switched: usize,
    pub filled: usize,
    pub grounds: usize,
}

impl Accum {
    pub(super) fn new(
        cw: usize,
        ch: usize,
        frames: usize,
        noise: &NoiseModel,
        levels: Levels,
        w: usize,
        h: usize,
    ) -> Self {
        // The bands' noise energy per unit variance, from an impulse.
        let (iw, ih) = (33usize, 33usize);
        let mut imp = vec![0f32; iw * ih];
        imp[16 * iw + 16] = 1.0;
        let [d0, d1, _] = super::two_band_images(&imp, iw, ih);
        let kappa = d0.iter().chain(&d1).map(|v| f64::from(*v).powi(2)).sum();
        let _ = (w, h);
        let n = noise.clone();
        Self {
            cw,
            ch,
            frames,
            contrast: vec![f32::NAN; frames * cw * ch],
            mean: vec![f32::NAN; frames * cw * ch],
            kappa,
            read_sigma: f64::from(noise.green_luma_sigma(0.0)),
            full: f64::from(levels.range()).max(1.0),
            sigma_at: Box::new(move |v| n.green_luma_sigma(v)),
        }
    }

    /// Frame `i`'s gathered green luma (`w x h`, DN over black).
    pub(super) fn add(&mut self, i: usize, luma: &[f32], w: usize, h: usize) {
        let floor = 10.0 * self.read_sigma;
        let mut subject: Vec<f32> = luma
            .iter()
            .step_by(7)
            .copied()
            .filter(|v| f64::from(*v) > floor)
            .collect();
        let median = if subject.is_empty() {
            0.0
        } else {
            let k = subject.len() / 2;
            f64::from(*subject.select_nth_unstable_by(k, f32::total_cmp).1)
        };
        let cap = (CAP_TIMES * median)
            .max(CAP_FLOOR * self.full)
            .min(self.full) as f32;
        let capped: Vec<f32> = luma.par_iter().map(|v| v.clamp(0.0, cap)).collect();
        let [d0, d1, _] = super::two_band_images(&capped, w, h);
        let e0 = super::cell_energy_of(&d0, w, h);
        let e1 = super::cell_energy_of(&d1, w, h);
        let cells = self.cw * self.ch;
        let (cw, kappa) = (self.cw, self.kappa);
        let sigma_at = &self.sigma_at;
        let out: Vec<(f32, f32)> = (0..cells)
            .into_par_iter()
            .map(|c| {
                let (cy, cx) = (c / cw, c % cw);
                let mut s = 0f64;
                for y in cy * CELL..(cy + 1) * CELL {
                    let o = y * w + cx * CELL;
                    s += capped[o..o + CELL]
                        .iter()
                        .map(|v| f64::from(*v))
                        .sum::<f64>();
                }
                let m = s / (CELL * CELL) as f64;
                let sig = f64::from(sigma_at(m as f32));
                let e = f64::from(e0[c]) + f64::from(e1[c]);
                (
                    (e / (m * m + kappa * sig * sig).max(1e-12)) as f32,
                    m as f32,
                )
            })
            .collect();
        for (c, (k, m)) in out.into_iter().enumerate() {
            self.contrast[i * cells + c] = k;
            self.mean[i * cells + c] = m;
        }
    }

    pub(super) fn finish(self) -> Surface {
        let (cw, ch, frames) = (self.cw, self.ch, self.frames);
        let cells = cw * ch;
        let contrast = &self.contrast;
        let mean = &self.mean;
        let (kappa, sigma_at) = (self.kappa, &self.sigma_at);
        // Per cell: candidates (depth, peak) best first, confidence, darkest.
        let per: Vec<CellCurve> = (0..cells)
            .into_par_iter()
            .map(|c| {
                let raw: Vec<Option<f64>> = (0..frames)
                    .map(|k| {
                        let v = contrast[k * cells + c];
                        v.is_finite().then_some(f64::from(v))
                    })
                    .collect();
                let fill = |k: usize| -> f64 {
                    raw[k].unwrap_or_else(|| {
                        (1..frames)
                            .find_map(|d| {
                                raw.get(k.wrapping_sub(d))
                                    .copied()
                                    .flatten()
                                    .or_else(|| raw.get(k + d).copied().flatten())
                            })
                            .unwrap_or(0.0)
                    })
                };
                let filled: Vec<f64> = (0..frames).map(fill).collect();
                let curve: Vec<f64> = (0..frames)
                    .map(|k| {
                        let a = filled[k.saturating_sub(1)];
                        let b = filled[(k + 1).min(frames - 1)];
                        0.25 * a + 0.5 * filled[k] + 0.25 * b
                    })
                    .collect();
                let darkest = (0..frames)
                    .filter_map(|k| {
                        let m = mean[k * cells + c];
                        m.is_finite().then_some(f64::from(m))
                    })
                    .fold(f64::INFINITY, f64::min);
                let mut sorted = curve.clone();
                sorted.sort_by(f64::total_cmp);
                let med = sorted[frames / 2].max(1e-12);
                let mut maxima: Vec<(usize, f64)> = (0..frames)
                    .filter(|&k| {
                        (k == 0 || curve[k] >= curve[k - 1])
                            && (k + 1 == frames || curve[k] > curve[k + 1])
                    })
                    .map(|k| (k, curve[k]))
                    .collect();
                maxima.sort_by(|a, b| b.1.total_cmp(&a.1));
                let refine = |k: usize| -> f64 {
                    if k == 0 || k + 1 == frames {
                        return k as f64;
                    }
                    let (a, b, c) = (curve[k - 1], curve[k], curve[k + 1]);
                    let den = a - 2.0 * b + c;
                    if den < 0.0 {
                        k as f64 + (0.5 * (a - c) / den).clamp(-0.5, 0.5)
                    } else {
                        k as f64
                    }
                };
                let mut cands = Vec::new();
                if let Some(&(k1, p1)) = maxima.first() {
                    cands.push((refine(k1), p1));
                    if let Some(&(k2, p2)) = maxima
                        .iter()
                        .skip(1)
                        .find(|(k, p)| k.abs_diff(k1) >= MIN_SEPARATION && *p >= COMPETE * p1)
                    {
                        cands.push((refine(k2), p2));
                    }
                }
                // A peak the noise could make is no peak: its frame's band
                // energy must clear the model's noise energy at its level.
                let signal = cands.first().is_some_and(|&(d, _)| {
                    let k = (d.round() as usize).min(frames - 1);
                    let (q, m) = (contrast[k * cells + c], mean[k * cells + c]);
                    if !(q.is_finite() && m.is_finite()) {
                        return false;
                    }
                    let (q, m) = (f64::from(q), f64::from(m));
                    let noise = kappa * f64::from(sigma_at(m as f32)).powi(2);
                    q * (m * m + noise) >= MIN_SNR * noise
                });
                let conf = if signal {
                    cands.first().map_or(0.0, |c| c.1 / med)
                } else {
                    0.0
                };
                (cands, conf, darkest)
            })
            .collect();
        let confident: Vec<bool> = per.iter().map(|p| p.1 >= MIN_CONF).collect();
        // The subject's level: the median darkest state of the confident
        // cells, which are subject by construction (the frames' own medians
        // over the read-noise floor count the ground's flare too, and the
        // upper quartile of all cells labelled 0.1 % of the green scarab's
        // ground).
        let mut darkest: Vec<f64> = per
            .iter()
            .zip(&confident)
            .filter(|(p, c)| **c && p.2.is_finite())
            .map(|(p, _)| p.2)
            .collect();
        darkest.sort_by(f64::total_cmp);
        let subject = darkest.get(darkest.len() / 2).copied().unwrap_or(0.0);
        // Labels: 0 the best, 1 the competing second.
        let mut label = vec![0u8; cells];
        let depth_of = |c: usize, l: u8| per[c].0[l as usize].0;
        for _ in 0..SWEEPS {
            let mut changed = 0usize;
            for c in 0..cells {
                if !confident[c] || per[c].0.len() < 2 {
                    continue;
                }
                let (cx, cy) = ((c % cw) as isize, (c / cw) as isize);
                let best = per[c].0[0].1;
                let cost = |l: u8| -> f64 {
                    let d = depth_of(c, l);
                    let mut s = -(per[c].0[l as usize].1 / best).ln();
                    for (dx, dy) in [(-1isize, 0isize), (1, 0), (0, -1), (0, 1)] {
                        let (x, y) = (cx + dx, cy + dy);
                        if x < 0 || y < 0 || x >= cw as isize || y >= ch as isize {
                            continue;
                        }
                        let n = y as usize * cw + x as usize;
                        if !confident[n] {
                            continue;
                        }
                        let dn = depth_of(n, label[n]);
                        s += LAMBDA * (d - dn).abs().min(TRUNCATE) / TRUNCATE;
                    }
                    s
                };
                let want = if cost(1) < cost(0) { 1 } else { 0 };
                if want != label[c] {
                    label[c] = want;
                    changed += 1;
                }
            }
            if changed == 0 {
                break;
            }
        }
        let switched = label.iter().filter(|l| **l == 1).count();
        // Nearest confident cell (4-neighbour breadth first) and distance.
        let mut nearest = vec![usize::MAX; cells];
        let mut dist = vec![u32::MAX; cells];
        let mut queue = std::collections::VecDeque::new();
        for c in 0..cells {
            if confident[c] {
                nearest[c] = c;
                dist[c] = 0;
                queue.push_back(c);
            }
        }
        while let Some(c) = queue.pop_front() {
            let (cx, cy) = (c % cw, c / cw);
            let mut push = |n: usize| {
                if dist[n] == u32::MAX {
                    dist[n] = dist[c] + 1;
                    nearest[n] = nearest[c];
                    queue.push_back(n);
                }
            };
            if cx > 0 {
                push(c - 1);
            }
            if cx + 1 < cw {
                push(c + 1);
            }
            if cy > 0 {
                push(c - cw);
            }
            if cy + 1 < ch {
                push(c + cw);
            }
        }
        let centre = (frames as f32 - 1.0) / 2.0;
        let mut depth = vec![centre; cells];
        let mut uncertainty = vec![FILL_U_MAX; cells];
        let mut ground = vec![false; cells];
        let (mut n_conf, mut n_comp, mut n_fill, mut n_ground) = (0, 0, 0, 0);
        for c in 0..cells {
            if confident[c] {
                n_conf += 1;
                depth[c] = depth_of(c, label[c]) as f32;
                if per[c].0.len() >= 2 {
                    n_comp += 1;
                    uncertainty[c] = (0.5 * (per[c].0[0].0 - per[c].0[1].0).abs()) as f32;
                } else {
                    uncertainty[c] = 0.0;
                }
                continue;
            }
            let src = nearest[c];
            if src != usize::MAX {
                depth[c] = depth_of(src, label[src]) as f32;
            }
            if per[c].2 < GROUND_FRACTION * subject {
                ground[c] = true;
                n_ground += 1;
                uncertainty[c] = 0.0;
            } else {
                n_fill += 1;
                uncertainty[c] = if src == usize::MAX {
                    FILL_U_MAX
                } else {
                    (FILL_U0 + FILL_U_CELL * dist[c] as f32).min(FILL_U_MAX)
                };
            }
        }
        Surface {
            depth,
            uncertainty,
            ground,
            confident: n_conf,
            competing: n_comp,
            switched,
            filled: n_fill,
            grounds: n_ground,
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn model() -> NoiseModel {
        profile::noise_model_for(
            "ILCE-7CR",
            Some(100.0),
            Levels {
                black: 512.0,
                white: 15360.0,
            },
        )
    }

    /// A textured patch in focus at frame 6 on the left and at frame 14 on
    /// the right, a bright defocused veil lifting the right half's mean at
    /// frame 3, and a dark ground below: depths found, the veil not chosen,
    /// the ground labelled, a texture-free subject cell filled with an
    /// uncertainty.
    #[test]
    fn the_surface_map_finds_both_surfaces_and_labels_the_ground() {
        let (w, h) = (128usize, 96usize);
        let (cw, ch) = (w / CELL, h / CELL);
        let frames = 20;
        let mut acc = Accum::new(
            cw,
            ch,
            frames,
            &model(),
            Levels {
                black: 512.0,
                white: 15360.0,
            },
            w,
            h,
        );
        let tex = |x: usize, y: usize| ((x as f32 * 1.7).sin() * (y as f32 * 1.3).cos()) * 300.0;
        for k in 0..frames {
            let luma: Vec<f32> = (0..w * h)
                .map(|i| {
                    let (x, y) = (i % w, i / w);
                    if y >= 64 {
                        return 20.0; // ground
                    }
                    let focus = if x < 64 { 6.0 } else { 14.0 };
                    let t = (-((k as f32 - focus).powi(2)) / (2.0 * 2.0 * 2.0)).exp();
                    let mut v = 2000.0 + t * tex(x, y);
                    if x >= 64 && k == 3 {
                        v += 6000.0 + 2000.0 * ((x as f32) * 0.2).sin(); // veil: bright, soft
                    }
                    if (16..56).contains(&x) && (8..56).contains(&y) {
                        v = 2000.0; // smooth subject: no texture
                    }
                    v
                })
                .collect();
            acc.add(k, &luma, w, h);
        }
        let s = acc.finish();
        let at = |x: usize, y: usize| (y / CELL) * cw + x / CELL;
        assert!(
            (s.depth[at(4, 4)] - 6.0).abs() < 0.6,
            "left {}",
            s.depth[at(4, 4)]
        );
        assert!(
            (s.depth[at(100, 10)] - 14.0).abs() < 0.6,
            "right {}",
            s.depth[at(100, 10)]
        );
        assert!(s.ground[at(60, 80)], "ground");
        assert!(!s.ground[at(36, 32)], "smooth subject is not ground");
        assert!(
            s.uncertainty[at(36, 32)] >= FILL_U0,
            "filled cell's uncertainty {}",
            s.uncertainty[at(36, 32)]
        );
        assert_eq!(s.uncertainty[at(100, 10)], 0.0);
    }
}
