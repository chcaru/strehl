//! F2's first stage, F-A (`docs/proposals/2026-12-image-quality-frontier/fold.md`, F2 items 1, 3, 5, 6, 7):
//! the energy-read matched estimate of the lifted planes' fine levels, with the noise-limit gate (rule 0) and
//! the width check (rule 3). `STREHL_FUSION=matched`; off by default, and off allocates and runs nothing.
//!
//! Per frame, on each of the finest `levels` pyramid levels (default 2), the three green lifted slots weigh
//! themselves (the band weighs itself, `q = 1/2`): `e = pool(LH^2 + HL^2 + HH^2)` over about a hundred
//! samples, `u` its expectation under the injected noise model: `1.5 g_k var` (each detail of a quad of four
//! sites carries half the variance of the luma's two-site mean, three details) with `g_k` the band gain of
//! unit white noise on the merge's own pyramid ([`white_band_gains`]; not the luma's `beta`); `s = (e - u)
//! / u` where `e > admit u` (`STREHL_FUSION_ADMIT`, default 1.5), else 0; `w = s^q`. Running sums `N_c += w
//! L_c` for the nine lifted slots, `S2 += w^2`, `S4 += w^4`, `W = max w`. At the finish, per coefficient,
//! `P = W^2` (the peak signal energy over the noise, read at the peak plane), the estimate `M = sqrt(P) N /
//! S2` and `n_eff = S2^2 / S4`. (The specification's `P = sqrt(2) S4 / S2` is exact for a Gaussian profile
//! sampled densely and reads 1.41 times high where one plane holds the detail.)
//!
//! Which source (rule 0 before rule 3; rule 1, the glint mask, is not built): the estimate's share `m` is 1
//! where `P` is at most `lo`, 0 where at least `hi`, linear in `ln P` between (`STREHL_FUSION_GATE_P`,
//! default `30,120`; `STREHL_FUSION_GATE=off` sets `m = 1`, the must-fail arm on bright texture); 0 where
//! `n_eff` is over 1.3 times the level's median or under 2 (one plane: nothing to average)
//! (`STREHL_FUSION_CHECK=off` drops both) or nothing was admitted. The lifted slot's coefficient is `m g M + (1 - m) E`, `E` the election's resolved value and `g`
//! the level gain (item 6): the projection of `E` on `M` over the coefficients with `P` at least `lo` that
//! pass the check, held to 0.7..1.5 (`STREHL_FUSION_GAIN=off`: 1). `LL`, the coarser levels, the base, the
//! ensemble gate and the hull are the election's.
//!
//! CPU fold only: a merge with this arm refuses the device fold. Planes of unequal noise (item 2's `v_k`) are
//! not weighted.

use rayon::prelude::*;

use super::lifted_arm::{LIFTED_GAIN_RANGE, LIFTED_SLOTS};
use super::{LevelSize, Pyramid, SITE_LIFT_SLOTS, Workspace, level_sizes, site_lift_forward};

pub const FUSION_ENV: &str = "STREHL_FUSION";
pub const GATE_ENV: &str = "STREHL_FUSION_GATE";
pub const GATE_P_ENV: &str = "STREHL_FUSION_GATE_P";
pub const LEVELS_ENV: &str = "STREHL_FUSION_LEVELS";
pub const POOL_ENV: &str = "STREHL_FUSION_POOL";
pub const CHECK_ENV: &str = "STREHL_FUSION_CHECK";
pub const GAIN_ENV: &str = "STREHL_FUSION_GAIN";
pub const Q_ENV: &str = "STREHL_FUSION_Q";
pub const BANDS_ENV: &str = "STREHL_FUSION_BANDS";
/// The admission of a frame's pooled energy, in units of its expected noise energy.
pub const ADMIT_ENV: &str = "STREHL_FUSION_ADMIT";

/// The green lifted slots, which weigh every lifted slot.
const GREEN: [usize; 3] = [
    SITE_LIFT_SLOTS[1][1],
    SITE_LIFT_SLOTS[1][2],
    SITE_LIFT_SLOTS[1][3],
];
/// A detail's noise variance over the luma variance the fold is given (a quad's detail carries a quarter
/// of a site's variance, the luma of two sites a half), times three details.
#[allow(dead_code)]
const NOISE_UNITS: f32 = 1.5;

/// The noise energy of the three lifted details at each of the finest `levels` levels, per unit variance of
/// the photosite noise, as the fold sees it: unit white noise on a 512 x 512 photosite grid, pulled by the
/// gather's Catmull-Rom kernel at the sub-pixel phases 0, 1/4, 1/2 and 3/4 (both axes; the gather resamples
/// the noise with the scene), cut into the four sites, lifted (with the prediction) and decomposed on the
/// merge's own pyramid; mean square inside a margin, summed over the three details, averaged over phases.
/// `u = units * 2 var` (the luma's variance is half a photosite's). MEASURED on the repaired plant: the
/// white-noise unit read `e / u` 0.73 at level 1 where the scene's signal is present, the gather's smoothing.
fn detail_noise_units(levels: usize) -> Vec<f32> {
    let n = 512usize;
    let w = n / 2;
    let sizes = level_sizes(w, w, levels + 1);
    let nl = levels.min(sizes.len() - 1);
    let mut s = 0x9e37_79b9_7f4a_7c15u64;
    let mut uniform = || {
        s ^= s << 13;
        s ^= s >> 7;
        s ^= s << 17;
        ((s >> 11) as f64 + 0.5) / (1u64 << 53) as f64
    };
    let src: Vec<f32> = (0..n * n)
        .map(|_| {
            ((-2.0 * uniform().ln()).sqrt() * (std::f64::consts::TAU * uniform()).cos()) as f32
        })
        .collect();
    let cr = |t: f32| {
        let (t2, t3) = (t * t, t * t * t);
        [
            -0.5 * t3 + t2 - 0.5 * t,
            1.5 * t3 - 2.5 * t2 + 1.0,
            -1.5 * t3 + 2.0 * t2 + 0.5 * t,
            0.5 * t3 - 0.5 * t2,
        ]
    };
    let mut acc = vec![0f64; nl];
    let phases = [0.0f32, 0.25, 0.5, 0.75];
    for &t in &phases {
        let k = cr(t);
        let mut rows = vec![0f32; n * n];
        for y in 0..n {
            for x in 0..n {
                rows[y * n + x] = (0..4)
                    .map(|j| k[j] * src[y * n + (x + n + j - 1) % n])
                    .sum();
            }
        }
        let mut img = vec![0f32; n * n];
        for y in 0..n {
            for x in 0..n {
                img[y * n + x] = (0..4)
                    .map(|j| k[j] * rows[((y + n + j - 1) % n) * n + x])
                    .sum();
            }
        }
        let site = |dx: usize, dy: usize| -> Vec<f32> {
            (0..w * w)
                .map(|q| img[(2 * (q / w) + dy) * n + 2 * (q % w) + dx])
                .collect()
        };
        let src4 = [site(0, 0), site(1, 0), site(0, 1), site(1, 1)];
        let mut dst = [
            vec![0f32; w * w],
            vec![0f32; w * w],
            vec![0f32; w * w],
            vec![0f32; w * w],
        ];
        {
            let [a, b, c, d] = &mut dst;
            site_lift_forward(
                [&src4[0], &src4[1], &src4[2], &src4[3]],
                [
                    a.as_mut_slice(),
                    b.as_mut_slice(),
                    c.as_mut_slice(),
                    d.as_mut_slice(),
                ],
                w,
                w,
            );
        }
        for detail in &dst[1..] {
            let mut pyr = Pyramid::zeros(&sizes);
            pyr.build(detail, &mut Workspace::new(&sizes));
            for (k, a) in acc.iter_mut().enumerate() {
                let (lw, lh) = (sizes[k].width, sizes[k].height);
                let m = 16 >> k;
                let lv = pyr.level(k);
                let (mut e, mut c) = (0f64, 0usize);
                for y in m..lh - m {
                    for x in m..lw - m {
                        e += f64::from(lv[y * lw + x]).powi(2);
                        c += 1;
                    }
                }
                *a += e / c as f64 / phases.len() as f64;
            }
        }
    }
    acc.into_iter().map(|v| v as f32).collect()
}

/// The mean square of each of the finest `levels` Laplacian levels of unit white noise: the band gain of a
/// lifted plane's noise, measured once on the merge's own pyramid (512 x 512, a fixed seed, 24 px margin).
/// The election's `beta` is the luma's and is not used here: on lifted planes it read the noise 2.6 times
/// high at level 1 (MEASURED on the plant's flat field: mean `e / u` 1.02 at level 0, 0.38 at level 1).
#[allow(dead_code)]
fn white_band_gains(levels: usize) -> Vec<f32> {
    let n = 512usize;
    let sizes = level_sizes(n, n, levels + 1);
    let mut s = 0x9e37_79b9_7f4a_7c15u64;
    let mut uniform = || {
        s ^= s << 13;
        s ^= s >> 7;
        s ^= s << 17;
        ((s >> 11) as f64 + 0.5) / (1u64 << 53) as f64
    };
    let src: Vec<f32> = (0..n * n)
        .map(|_| {
            ((-2.0 * uniform().ln()).sqrt() * (std::f64::consts::TAU * uniform()).cos()) as f32
        })
        .collect();
    let mut pyr = Pyramid::zeros(&sizes);
    pyr.build(&src, &mut Workspace::new(&sizes));
    (0..levels.min(sizes.len() - 1))
        .map(|k| {
            let (w, h) = (sizes[k].width, sizes[k].height);
            let m = 24 >> k;
            let lv = pyr.level(k);
            let (mut acc, mut cnt) = (0f64, 0usize);
            for y in m..h - m {
                for x in m..w - m {
                    acc += f64::from(lv[y * w + x]).powi(2);
                    cnt += 1;
                }
            }
            (acc / cnt as f64) as f32
        })
        .collect()
}
/// The width check's limit on `n_eff` over the level's median.
const CHECK_RATIO: f32 = 1.3;
/// Below this `n_eff` (about 1.4 planes' worth) the weights hold one plane: nothing to average, and
/// `sqrt(2) S4 / S2` reads `P` high. The width check hands it to the election.
const MIN_NEFF: f32 = 2.0;

#[derive(Debug, Clone, Copy, PartialEq)]
pub struct MatchedFine {
    pub q: f32,
    pub levels: usize,
    pub gain: bool,
    pub gate: bool,
    pub gate_p: (f32, f32),
    pub check: bool,
    /// 2: a box of radius 4 (81 samples), 1: radius 2 (25), 0: the 5-tap binomial (the control).
    pub pool: usize,
    /// `STREHL_FUSION_BANDS=all`: every slot of the fine levels, `LL` included (fold.md's A9 scope),
    /// not only the lifted ones.
    pub all_slots: bool,
    /// A frame's weight is zero unless its pooled energy exceeds `admit` times the noise expectation.
    pub admit: f32,
}

impl Default for MatchedFine {
    fn default() -> Self {
        Self {
            q: 0.5,
            levels: 2,
            gain: true,
            gate: true,
            gate_p: (30.0, 120.0),
            check: true,
            pool: 2,
            all_slots: false,
            admit: 1.5,
        }
    }
}

/// The switches, read once; panics on a value it cannot read.
#[must_use]
pub fn matched_fine_default() -> Option<MatchedFine> {
    static CACHED: std::sync::OnceLock<Option<MatchedFine>> = std::sync::OnceLock::new();
    *CACHED.get_or_init(|| {
        matched_fine_from(&|n: &str| std::env::var(n).ok()).unwrap_or_else(|e| panic!("{e}"))
    })
}

pub(super) fn matched_fine_from(
    var: &dyn Fn(&str) -> Option<String>,
) -> Result<Option<MatchedFine>, String> {
    match var(FUSION_ENV).as_deref().map(str::trim) {
        Some("matched") => {}
        _ => return Ok(None),
    }
    let mut c = MatchedFine::default();
    let onoff = |name: &str, d: bool| -> Result<bool, String> {
        match var(name).as_deref().map(str::trim) {
            None | Some("") => Ok(d),
            Some("on") => Ok(true),
            Some("off") => Ok(false),
            Some(o) => Err(format!("{name}={o:?} is not on or off")),
        }
    };
    c.gate = onoff(GATE_ENV, true)?;
    c.check = onoff(CHECK_ENV, true)?;
    c.gain = match var(GAIN_ENV).as_deref().map(str::trim) {
        None | Some("" | "level") => true,
        Some("off") => false,
        Some(o) => return Err(format!("{GAIN_ENV}={o:?} is not level or off")),
    };
    if let Some(v) = var(GATE_P_ENV) {
        let p: Vec<f32> = v.split(',').filter_map(|s| s.trim().parse().ok()).collect();
        if p.len() != 2 || !(p[0] > 0.0 && p[1] > p[0]) {
            return Err(format!(
                "{GATE_P_ENV}={v:?} is not two numbers lo,hi with 0 < lo < hi"
            ));
        }
        c.gate_p = (p[0], p[1]);
    }
    c.levels = match var(LEVELS_ENV).as_deref().map(str::trim) {
        None | Some("" | "2") => 2,
        Some("1") => 1,
        Some("3") => 3,
        Some(o) => return Err(format!("{LEVELS_ENV}={o:?} is not 1, 2 or 3")),
    };
    c.pool = match var(POOL_ENV).as_deref().map(str::trim) {
        None | Some("" | "2") => 2,
        Some("1") => 1,
        Some("0") => 0,
        Some(o) => return Err(format!("{POOL_ENV}={o:?} is not 0, 1 or 2")),
    };
    c.admit = match var(ADMIT_ENV).as_deref().map(str::trim) {
        None | Some("") => 1.5,
        Some(o) => match o.parse::<f32>() {
            Ok(v) if v.is_finite() && v >= 1.0 => v,
            _ => return Err(format!("{ADMIT_ENV}={o:?} is not a number of at least 1")),
        },
    };
    c.q = match var(Q_ENV).as_deref().map(str::trim) {
        None | Some("" | "auto") => 0.5,
        Some(o) => match o.parse::<f32>() {
            Ok(v) if v.is_finite() && v > 0.0 && v <= 8.0 => v,
            _ => return Err(format!("{Q_ENV}={o:?} is not auto nor a number in (0, 8]")),
        },
    };
    match var(BANDS_ENV).as_deref().map(str::trim) {
        None | Some("" | "fine") => {}
        Some("all") => c.all_slots = true,
        Some(o) => return Err(format!("{BANDS_ENV}={o:?}: only fine (stage 1) is built")),
    }
    Ok(Some(c))
}

/// What one resolve did, for the log.
pub(super) struct Resolved {
    pub gain: f64,
    pub fitted: usize,
    pub admitted: usize,
    pub estimate_any: usize,
    pub estimate_full: usize,
    pub mean_share: f64,
    pub median_neff: f32,
    /// The mean, over the frames and coefficients folded, of the pooled energy over its noise
    /// expectation (the noise unit's control: about 1 where there is no signal).
    pub mean_e_over_u: f64,
}

#[derive(Debug, Clone)]
pub(super) struct MatchedSums {
    pub cfg: MatchedFine,
    num: Vec<Vec<f32>>,
    s2: Vec<Vec<f32>>,
    s4: Vec<Vec<f32>>,
    /// Per level: the largest weight over frames, `sqrt(P)` read at the peak.
    wmax: Vec<Vec<f32>>,
    e: Vec<f32>,
    /// [`white_band_gains`] for the levels folded.
    band: Vec<f32>,
    /// Per level: the sum of `e / u` over frames and coefficients, and their count.
    eu: Vec<(f64, u64)>,
    w: Vec<f32>,
    scratch: Vec<f32>,
    /// Planted-truth hooks (the plant only; `None` and 1 in the engine): this frame's variance scale against
    /// the nominal noise, and the true depth.
    truth_v: f32,
    truth_depth: Option<TruthDepth>,
    /// `STREHL_FUSION_EU_DUMP` (diagnostic): this merge's number and its frames so far.
    id: usize,
    frames: usize,
}

/// The true depth of a planted stack: plane index at every photosite of an `n x n` grid, the frame's own
/// focus position, and the coherent width (planes) of each lifted level.
#[derive(Debug, Clone)]
pub(super) struct TruthDepth {
    pub map: Vec<f32>,
    pub n: usize,
    pub focus: f32,
    pub widths: Vec<f32>,
}

/// `STREHL_FUSION_EU_DUMP=<file>`: per merge, frame and level, the distribution of the pooled energy over
/// its noise unit (`e / u`): mean, 10th, 50th and 90th percentiles over every 7th coefficient, and the median
/// over the darkest tenth (by the modelled variance). Diagnostic only; nothing here reaches a pixel.
pub const EU_DUMP_ENV: &str = "STREHL_FUSION_EU_DUMP";

fn eu_dump() -> Option<&'static std::sync::Mutex<std::fs::File>> {
    static FILE: std::sync::OnceLock<Option<std::sync::Mutex<std::fs::File>>> =
        std::sync::OnceLock::new();
    FILE.get_or_init(|| {
        std::env::var(EU_DUMP_ENV).ok().map(|p| {
            std::sync::Mutex::new(
                std::fs::OpenOptions::new()
                    .create(true)
                    .append(true)
                    .open(&p)
                    .unwrap_or_else(|e| panic!("{EU_DUMP_ENV}: {p}: {e}")),
            )
        })
    })
    .as_ref()
}

impl MatchedSums {
    /// The plant's hooks: this frame's variance scale (1 for the nominal noise).
    #[cfg_attr(not(test), allow(dead_code))]
    pub fn set_truth_variance(&mut self, v: f32) {
        self.truth_v = v;
    }

    /// The plant's hooks: the true depth, and the next frame's focus position.
    #[cfg_attr(not(test), allow(dead_code))]
    pub fn set_truth_depth(&mut self, d: Option<TruthDepth>) {
        self.truth_depth = d;
    }

    #[cfg_attr(not(test), allow(dead_code))]
    pub fn set_truth_focus(&mut self, k: f32) {
        if let Some(d) = self.truth_depth.as_mut() {
            d.focus = k;
        }
    }

    pub fn new(cfg: MatchedFine, sizes: &[LevelSize]) -> Self {
        let levels = cfg.levels.min(sizes.len().saturating_sub(1));
        let cfg = MatchedFine { levels, ..cfg };
        let per = |k: usize| vec![0.0f32; sizes[k].pixels()];
        let n0 = sizes[0].pixels();
        Self {
            cfg,
            num: (0..levels)
                .flat_map(|k| (0..Self::slot_list(cfg.all_slots).len()).map(move |_| k))
                .map(per)
                .collect(),
            s2: (0..levels).map(per).collect(),
            s4: (0..levels).map(per).collect(),
            wmax: (0..levels).map(per).collect(),
            e: vec![0.0; n0],
            band: detail_noise_units(levels),
            eu: vec![(0.0, 0); levels],
            w: vec![0.0; n0],
            scratch: vec![0.0; n0 + sizes[0].width],
            truth_v: 1.0,
            truth_depth: None,
            id: {
                static NEXT: std::sync::atomic::AtomicUsize =
                    std::sync::atomic::AtomicUsize::new(0);
                NEXT.fetch_add(1, std::sync::atomic::Ordering::Relaxed)
            },
            frames: 0,
        }
    }

    /// The slots this arm folds: the nine lifted ones, or all twelve.
    pub fn slot_list(all: bool) -> &'static [usize] {
        const ALL: [usize; 12] = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11];
        if all { &ALL } else { &LIFTED_SLOTS }
    }

    /// Whether the arm folds slot `c`.
    pub fn folds_slot(&self, c: usize) -> bool {
        Self::slot_list(self.cfg.all_slots).contains(&c)
    }

    pub fn acts_on(&self, k: usize) -> bool {
        k < self.cfg.levels
    }

    /// Fold level `k` of one frame: its weights from its own green lifted planes, then the sums.
    pub fn accumulate(&mut self, k: usize, sz: LevelSize, pyramids: &[Pyramid], vv: &[f32]) {
        let px = sz.pixels();
        let e = &mut self.e[..px];
        let [a, b, c] = GREEN.map(|s| pyramids[s].level(k));
        e.par_iter_mut()
            .enumerate()
            .for_each(|(i, e)| *e = a[i] * a[i] + b[i] * b[i] + c[i] * c[i]);
        match self.cfg.pool {
            0 => super::smooth5(e, sz, &mut self.scratch),
            1 => super::box_smooth(e, sz, 2),
            _ => super::box_smooth(e, sz, 4),
        }
        // No floor but zero's: the election's unit floor (1 DN^2 of energy) would read a quiet
        // plane's `P` low and open the gate.
        let unit_min = 1e-12f32;
        let beta = self.band[k];
        let q = self.cfg.q;
        let admit = self.cfg.admit;
        let vs = self.truth_v;
        let eu: f64 = self.e[..px]
            .par_iter()
            .zip(vv[..px].par_iter())
            .map(|(&e, &v)| f64::from(e / (2.0 * beta * v.max(0.0) * vs).max(unit_min)))
            .sum();
        self.eu[k].0 += eu;
        self.eu[k].1 += px as u64;
        if k == 0 {
            self.frames += 1;
        }
        if let Some(f) = eu_dump() {
            let mut sample: Vec<(f32, f32)> = (0..px)
                .step_by(7)
                .map(|i| {
                    (
                        self.e[i] / (2.0 * beta * vv[i].max(0.0) * vs).max(unit_min),
                        vv[i],
                    )
                })
                .collect();
            let n = sample.len();
            let mut r: Vec<f32> = sample.iter().map(|x| x.0).collect();
            r.sort_by(f32::total_cmp);
            let pct = |q: f64| r[((n as f64 - 1.0) * q) as usize];
            sample.sort_by(|a, b| a.1.total_cmp(&b.1));
            let mut dark: Vec<f32> = sample[..(n / 10).max(1)].iter().map(|x| x.0).collect();
            dark.sort_by(f32::total_cmp);
            use std::io::Write as _;
            let _ = writeln!(
                f.lock().unwrap(),
                "merge {} frame {} level {} mean {:.4} p10 {:.4} p50 {:.4} p90 {:.4} dark_p50 {:.4}",
                self.id,
                self.frames - 1,
                k,
                eu / px as f64,
                pct(0.1),
                pct(0.5),
                pct(0.9),
                dark[dark.len() / 2]
            );
        }
        let w_level = sz.width;
        let shift = k;
        let depth = self.truth_depth.clone();
        let e = &self.e[..px];
        // `w` is the weight in the sums of squares; the numerator's weight is `w / sqrt(v)` (energy) or
        // `t / v` (true depth): the best linear estimate with planes of unequal noise (fold.md F2 item 2).
        self.w[..px]
            .par_iter_mut()
            .enumerate()
            .zip(e.par_iter())
            .zip(vv[..px].par_iter())
            .for_each(|(((i, w), &e), &v)| {
                if let Some(d) = &depth {
                    let (x, y) = (i % w_level, i / w_level);
                    let (px_, py_) = ((2 * x) << shift, (2 * y) << shift);
                    let z = d.map[py_.min(d.n - 1) * d.n + px_.min(d.n - 1)];
                    let s = d.widths[k];
                    let dz = d.focus - z;
                    *w = (-dz * dz / (2.0 * s * s)).exp();
                } else {
                    let u = (2.0 * beta * v.max(0.0) * vs).max(unit_min);
                    *w = if e > admit * u {
                        ((e - u) / u).powf(q)
                    } else {
                        0.0
                    };
                }
            });
        let w = &self.w[..px];
        let known = depth.is_some();
        // Energy weights: w = sqrt(P) h / sqrt(v); depth weights: w = t.
        let (sq, nw) = if known {
            (1.0 / vs, 1.0 / vs)
        } else {
            (1.0, 1.0 / vs.sqrt())
        };
        self.s2[k]
            .par_iter_mut()
            .zip(w)
            .for_each(|(s, w)| *s += (w * w) * sq);
        self.wmax[k]
            .par_iter_mut()
            .zip(w)
            .for_each(|(m, w)| *m = m.max(*w * vs.sqrt()));
        self.s4[k]
            .par_iter_mut()
            .zip(w)
            .for_each(|(s, w)| *s += (w * w) * (w * w));
        let slots = Self::slot_list(self.cfg.all_slots);
        let first = k * slots.len();
        self.num[first..first + slots.len()]
            .par_iter_mut()
            .zip(slots.par_iter())
            .for_each(|(num, &slot)| {
                let lv = pyramids[slot].level(k);
                num[..px]
                    .par_iter_mut()
                    .zip(w.par_iter())
                    .zip(lv.par_iter())
                    .for_each(|((n, w), l)| *n += (w * nw) * l);
            });
    }

    pub fn absorb(&mut self, other: &MatchedSums) {
        assert_eq!(self.cfg, other.cfg, "cannot absorb a different matched arm");
        let add =
            |dst: &mut [f32], src: &[f32]| dst.par_iter_mut().zip(src).for_each(|(a, b)| *a += b);
        for (d, s) in self.num.iter_mut().zip(&other.num) {
            add(d, s);
        }
        for (d, s) in self.s2.iter_mut().zip(&other.s2) {
            add(d, s);
        }
        for (d, s) in self.s4.iter_mut().zip(&other.s4) {
            add(d, s);
        }
        for (d, s) in self.wmax.iter_mut().zip(&other.wmax) {
            d.par_iter_mut().zip(s).for_each(|(a, b)| *a = a.max(*b));
        }
        for (d, s) in self.eu.iter_mut().zip(&other.eu) {
            d.0 += s.0;
            d.1 += s.1;
        }
    }

    /// The estimate's share at each coefficient of level `k`, `P`, and whether the width check passed.
    fn share(&self, k: usize, median_neff: f32) -> Vec<(f32, f32, bool)> {
        let (s2, s4) = (&self.s2[k], &self.s4[k]);
        let (lo, hi) = self.cfg.gate_p;
        let (llo, lhi) = (lo.ln(), hi.ln());
        (0..s2.len())
            .into_par_iter()
            .map(|i| {
                if !(s2[i] > 0.0 && s4[i] > 0.0) {
                    return (0.0, 0.0, false);
                }
                // `P` read at the peak (the largest weight squared), not from the Gaussian moment
                // `sqrt(2) S4 / S2`, which reads it 1.41 times high where one plane holds the detail.
                let p = self.wmax[k][i] * self.wmax[k][i];
                let neff = s2[i] * s2[i] / s4[i];
                if self.cfg.check && (neff > CHECK_RATIO * median_neff || neff < MIN_NEFF) {
                    return (0.0, p, false);
                }
                let m = if !self.cfg.gate || p <= lo {
                    1.0
                } else if p >= hi {
                    0.0
                } else {
                    (lhi - p.ln()) / (lhi - llo)
                };
                (m, p, true)
            })
            .collect()
    }

    fn median_neff(&self, k: usize) -> f32 {
        let (s2, s4) = (&self.s2[k], &self.s4[k]);
        let mut v: Vec<f32> = (0..s2.len())
            .step_by(7)
            .filter(|&i| s2[i] > 0.0 && s4[i] > 0.0)
            .map(|i| s2[i] * s2[i] / s4[i])
            .collect();
        if v.is_empty() {
            return f32::INFINITY;
        }
        let mid = v.len() / 2;
        *v.select_nth_unstable_by(mid, f32::total_cmp).1
    }

    /// Replace level `k` of lifted slot `slot` (`out`: the election's resolved coefficients) by
    /// `m g M + (1 - m) out`.
    pub fn resolve(&self, k: usize, slot: usize, out: &mut [f32]) -> Resolved {
        let j = Self::slot_list(self.cfg.all_slots)
            .iter()
            .position(|&s| s == slot)
            .expect("a lifted slot");
        let (num, s2) = (
            &self.num[k * Self::slot_list(self.cfg.all_slots).len() + j],
            &self.s2[k],
        );
        let median_neff = self.median_neff(k);
        let share = self.share(k, median_neff);
        let est: Vec<f32> = (0..out.len())
            .into_par_iter()
            .map(|i| {
                let p = share[i].1;
                if s2[i] <= 0.0 {
                    0.0
                } else if self.truth_depth.is_some() {
                    num[i] / s2[i]
                } else {
                    p.sqrt() * num[i] / s2[i]
                }
            })
            .collect();
        let lo = self.cfg.gate_p.0;
        let (xy, yy, n) = (0..out.len())
            .into_par_iter()
            .filter(|&i| s2[i] > 0.0 && share[i].2 && share[i].1 >= lo)
            .map(|i| {
                (
                    f64::from(out[i]) * f64::from(est[i]),
                    f64::from(est[i]).powi(2),
                    1usize,
                )
            })
            .reduce(|| (0.0, 0.0, 0), |a, b| (a.0 + b.0, a.1 + b.1, a.2 + b.2));
        let gain = if self.cfg.gain && yy > 0.0 && n >= 1000 {
            (xy / yy).clamp(LIFTED_GAIN_RANGE.0, LIFTED_GAIN_RANGE.1)
        } else {
            1.0
        };
        let g = gain as f32;
        out.par_iter_mut().enumerate().for_each(|(i, o)| {
            let m = share[i].0;
            if m > 0.0 {
                *o = m * (g * est[i]) + (1.0 - m) * *o;
            }
        });
        let admitted = s2.iter().filter(|v| **v > 0.0).count();
        let estimate_any = share.iter().filter(|s| s.0 > 0.0).count();
        let estimate_full = share.iter().filter(|s| s.0 >= 1.0).count();
        let mean_share = share.iter().map(|s| f64::from(s.0)).sum::<f64>() / admitted.max(1) as f64;
        Resolved {
            gain,
            fitted: n,
            admitted,
            estimate_any,
            estimate_full,
            mean_share,
            median_neff,
            mean_e_over_u: self.eu[k].0 / self.eu[k].1.max(1) as f64,
        }
    }
}
