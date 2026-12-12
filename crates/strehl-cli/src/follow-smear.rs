//! Lane frame-blur (round 5): "moved while shooting", a report-only verdict
//! on a finished four-shot stack, behind [`ENV`] (default off).
//!
//! Per group, as the capture checker (`strehl follow`) checks each plane on
//! the frames it has already decoded: each member's detail in four
//! directions against the group's sharpest member. A member that lost
//! detail along one direction (a smear during its own exposure) is flagged.
//! Per stack, once it has ended: when at least [`MIN_PLANES`] four-shot
//! planes were judged and at least half of them have a flagged member, one
//! line ([`stack_words`]). Nothing else: no retake, no frame left out, no
//! change to any render.
//!
//! # The measure (the lane's rule 2, `experiments/frontier-impl-2026-12-10/
//! frame-blur.md`)
//!
//! - One green lattice of each member (the first green site of the 2x2
//!   pattern, black subtracted): a half-resolution plane.
//! - A grid of 256 px tiles on it (from 256 to the far edge less 512, in
//!   256 steps). Per tile, the Hann-windowed power spectrum over the tile's
//!   mean squared, summed over 0.15 to 0.45 cycles per lattice pixel in four
//!   45-degree sectors centred on 0, 45, 90 and 135 degrees (detail varying
//!   along x, the diagonals and y).
//! - Witness tiles, ranked on member 1 alone (the lane's cheap variant: the
//!   same verdict on 1 928 members as ranking on all four): no clipped site
//!   in any member, at least [`WITNESS_FLOOR`] times member 1's
//!   20th-percentile tile, the [`WITNESSES`] strongest; fewer than
//!   [`MIN_WITNESSES`]: no verdict.
//! - Per member and sector, the median over witness tiles of its power over
//!   the group's largest. Score `sqrt(min q)`, anisotropy
//!   `sqrt(min q / max q)`. Flagged when the score is under [`MAX_SCORE`] and
//!   the anisotropy under [`MAX_ANISOTROPY`].
//!
//! # What it can and cannot say (MEASURED in the lane's rounds 1 to 4 and
//! the review)
//!
//! On the beetle's three shaken stacks 0.79 to 1.00 of the groups have a
//! flagged member; on every other stack measured, at most 0.17. A stack
//! shaken alike in every frame (a steady vibration, a running furnace on
//! another subject) raises no flag: a silent stack is never called still.
//! The cause is not known and is not named.
use anyhow::{Context, Result};
use rayon::prelude::*;
use serde_json::{Value, json};

/// The switch: `on` computes the per-group measure in `strehl follow` and
/// prints the stack's line; unset, empty or `off` does nothing.
pub const ENV: &str = "STREHL_FOLLOW_SMEAR";
/// The stack must have this many judged four-shot planes before it speaks.
pub const MIN_PLANES: usize = 16;
pub const MAX_SCORE: f64 = 0.94;
pub const MAX_ANISOTROPY: f64 = 0.96;
pub const WITNESSES: usize = 16;
pub const MIN_WITNESSES: usize = 4;
pub const WITNESS_FLOOR: f64 = 4.0;
const T: usize = 256;
const AXES: [&str; 4] = ["x", "45", "y", "135"];

/// Whether the switch is on.
pub fn enabled() -> Result<bool> {
    match std::env::var(ENV) {
        Err(std::env::VarError::NotPresent) => Ok(false),
        Err(e) => Err(e).context(ENV),
        Ok(v) => parse(&v),
    }
}

/// `on`; unset (see [`enabled`]), empty or `off`; anything else is an error.
pub fn parse(value: &str) -> Result<bool> {
    match value.trim() {
        "" | "off" => Ok(false),
        "on" => Ok(true),
        other => anyhow::bail!("{ENV}: expected on or off, got {other:?}"),
    }
}

/// One member's result.
#[derive(Clone, Debug, PartialEq)]
pub struct MemberSmear {
    pub score: f64,
    pub anisotropy: f64,
    /// The sector that lost most: 0 x, 1 45, 2 y, 3 135.
    pub axis: usize,
    pub flagged: bool,
}

/// One group's result.
#[derive(Clone, Debug, PartialEq)]
pub struct GroupSmear {
    pub members: Vec<MemberSmear>,
    pub tiles: usize,
}

impl GroupSmear {
    pub fn flagged(&self) -> bool {
        self.members.iter().any(|m| m.flagged)
    }
    /// The plane line's `smear` field.
    pub fn to_json(&self) -> Value {
        json!({
            "flagged": self.flagged(),
            "tiles": self.tiles,
            "members": self.members.iter().map(|m| json!({
                "score": (m.score * 1e4).round() / 1e4,
                "anisotropy": (m.anisotropy * 1e4).round() / 1e4,
                "axis": AXES[m.axis],
                "flagged": m.flagged,
            })).collect::<Vec<_>>(),
        })
    }
}

/// A member's green lattice, read in place from its mosaic (no copy): `w x
/// h` sites, black subtracted, and the level at which a site counts as
/// clipped.
pub struct Lattice<'a> {
    data: &'a [u16],
    stride: usize,
    x0: usize,
    y0: usize,
    pub w: usize,
    pub h: usize,
    black: f32,
    pub clip: f32,
}

impl<'a> Lattice<'a> {
    /// The first green site of the 2x2 pattern at the active area's origin
    /// (`pixel_shift::cfa_colour`: red at even/even, so green at odd x, even
    /// y), as the lane's measure reads it.
    pub fn of(f: &'a strehl_raw::Frame) -> Self {
        Self::of_mosaic(
            &f.data,
            f.stride,
            [f.active.x, f.active.y, f.active.width, f.active.height],
            f.levels.black,
            f.levels.white,
        )
    }
    /// The same on a bare mosaic: `active` = `[x, y, width, height]`.
    pub fn of_mosaic(
        data: &'a [u16],
        stride: usize,
        active: [usize; 4],
        black: f32,
        white: f32,
    ) -> Self {
        Self {
            data,
            stride,
            x0: active[0] + 1,
            y0: active[1],
            w: active[2] / 2,
            h: active[3] / 2,
            black,
            clip: 0.98 * (white - black),
        }
    }
    #[inline]
    fn at(&self, i: usize, j: usize) -> f32 {
        f32::from(self.data[(self.y0 + 2 * j) * self.stride + self.x0 + 2 * i]) - self.black
    }
}

/// A radix-2 FFT of length [`T`].
struct Fft {
    rev: Vec<usize>,
    cos: Vec<f64>,
    sin: Vec<f64>,
}

impl Fft {
    fn new() -> Self {
        let bits = T.trailing_zeros();
        let rev = (0..T)
            .map(|i| i.reverse_bits() >> (usize::BITS - bits))
            .collect();
        let cos = (0..T / 2)
            .map(|k| (-2.0 * std::f64::consts::PI * k as f64 / T as f64).cos())
            .collect();
        let sin = (0..T / 2)
            .map(|k| (-2.0 * std::f64::consts::PI * k as f64 / T as f64).sin())
            .collect();
        Self { rev, cos, sin }
    }
    /// In place over `T` values at `stride` apart from `off`.
    fn run(&self, re: &mut [f64], im: &mut [f64], off: usize, stride: usize) {
        for i in 0..T {
            let j = self.rev[i];
            if i < j {
                re.swap(off + i * stride, off + j * stride);
                im.swap(off + i * stride, off + j * stride);
            }
        }
        let mut len = 2;
        while len <= T {
            let step = T / len;
            for start in (0..T).step_by(len) {
                for k in 0..len / 2 {
                    let (c, s) = (self.cos[k * step], self.sin[k * step]);
                    let a = off + (start + k) * stride;
                    let b = off + (start + k + len / 2) * stride;
                    let (xr, xi) = (re[b] * c - im[b] * s, re[b] * s + im[b] * c);
                    re[b] = re[a] - xr;
                    im[b] = im[a] - xi;
                    re[a] += xr;
                    im[a] += xi;
                }
            }
            len *= 2;
        }
    }
}

/// The fixed tables: the window and each frequency's sector (or none).
struct Tables {
    fft: Fft,
    hann: Vec<f64>,
    sector: Vec<Option<u8>>,
}

fn tables() -> &'static Tables {
    static TABLES: std::sync::OnceLock<Tables> = std::sync::OnceLock::new();
    TABLES.get_or_init(|| {
        let hann: Vec<f64> = (0..T)
            .map(|n| 0.5 - 0.5 * (2.0 * std::f64::consts::PI * n as f64 / (T - 1) as f64).cos())
            .collect();
        let freq = |i: usize| -> f64 {
            if i < T / 2 {
                i as f64 / T as f64
            } else {
                (i as f64 - T as f64) / T as f64
            }
        };
        let mut sector = vec![None; T * T];
        for y in 0..T {
            for x in 0..T {
                let (fx, fy) = (freq(x), freq(y));
                let fr = fx.hypot(fy);
                if !(0.15..0.45).contains(&fr) {
                    continue;
                }
                let ang = fy.atan2(fx).to_degrees().rem_euclid(180.0);
                for k in 0..4u8 {
                    let c = 45.0 * f64::from(k);
                    let d = ((ang - c + 90.0).rem_euclid(180.0) - 90.0).abs();
                    if d < 22.5 {
                        sector[y * T + x] = Some(k);
                    }
                }
            }
        }
        Tables {
            fft: Fft::new(),
            hann,
            sector,
        }
    })
}

/// The tile origins of the lane's grid on a `w x h` lattice.
fn grid(w: usize, h: usize) -> Vec<(usize, usize)> {
    let mut out = Vec::new();
    let mut y = T;
    while y + 2 * T < h {
        let mut x = T;
        while x + 2 * T < w {
            out.push((x, y));
            x += T;
        }
        y += T;
    }
    out
}

/// A tile's power in the four sectors over its mean squared.
fn sectors(l: &Lattice, (x0, y0): (usize, usize)) -> [f64; 4] {
    let t = tables();
    let mut re = vec![0.0f64; T * T];
    let mut im = vec![0.0f64; T * T];
    let mut sum = 0.0;
    for y in 0..T {
        for x in 0..T {
            let v = f64::from(l.at(x0 + x, y0 + y));
            re[y * T + x] = v;
            sum += v;
        }
    }
    let mean = sum / (T * T) as f64;
    for y in 0..T {
        for x in 0..T {
            re[y * T + x] = (re[y * T + x] - mean) * t.hann[y] * t.hann[x];
        }
    }
    for y in 0..T {
        t.fft.run(&mut re, &mut im, y * T, 1);
    }
    for x in 0..T {
        t.fft.run(&mut re, &mut im, x, T);
    }
    let mut out = [0.0; 4];
    for (i, s) in t.sector.iter().enumerate() {
        if let Some(k) = s {
            out[*k as usize] += re[i] * re[i] + im[i] * im[i];
        }
    }
    let d = mean.max(1.0).powi(2);
    out.map(|p| p / d)
}

fn clipped(l: &Lattice, (x0, y0): (usize, usize)) -> bool {
    (0..T).any(|y| (0..T).any(|x| l.at(x0 + x, y0 + y) >= l.clip))
}

/// numpy's median.
fn median(v: &mut [f64]) -> f64 {
    v.sort_by(f64::total_cmp);
    let n = v.len();
    if n % 2 == 1 {
        v[n / 2]
    } else {
        0.5 * (v[n / 2 - 1] + v[n / 2])
    }
}

/// numpy's percentile (linear).
fn percentile(v: &[f64], p: f64) -> f64 {
    let mut s = v.to_vec();
    s.sort_by(f64::total_cmp);
    let pos = p / 100.0 * (s.len() - 1) as f64;
    let (i, f) = (pos.floor() as usize, pos - pos.floor());
    if i + 1 < s.len() {
        s[i] + f * (s[i + 1] - s[i])
    } else {
        s[i]
    }
}

/// The group's measure; `None` without enough witness tiles or with
/// lattices of different sizes.
pub fn measure_lattices(m: &[Lattice<'_>]) -> Option<GroupSmear> {
    let first = m.first()?;
    if m.len() < 2 || m.iter().any(|l| l.w != first.w || l.h != first.h) {
        return None;
    }
    let g = grid(first.w, first.h);
    if g.is_empty() {
        return None;
    }
    let p1: Vec<[f64; 4]> = g.par_iter().map(|&o| sectors(first, o)).collect();
    let total: Vec<f64> = p1.iter().map(|p| p.iter().sum()).collect();
    let floor = percentile(&total, 20.0);
    let mut order: Vec<usize> = (0..g.len())
        .filter(|&i| total[i] >= WITNESS_FLOOR * floor)
        .collect();
    order.sort_by(|&a, &b| total[b].total_cmp(&total[a]));
    let mut witness = Vec::new();
    for i in order {
        if witness.len() == WITNESSES {
            break;
        }
        if !m.iter().any(|l| clipped(l, g[i])) {
            witness.push(i);
        }
    }
    if witness.len() < MIN_WITNESSES {
        return None;
    }
    // members x witnesses x sectors
    let p: Vec<Vec<[f64; 4]>> = m
        .iter()
        .enumerate()
        .map(|(k, l)| {
            witness
                .par_iter()
                .map(|&i| if k == 0 { p1[i] } else { sectors(l, g[i]) })
                .collect()
        })
        .collect();
    let members = (0..m.len())
        .map(|k| {
            let q: Vec<f64> = (0..4)
                .map(|s| {
                    let mut r: Vec<f64> = (0..witness.len())
                        .map(|t| {
                            let max = (0..m.len()).map(|j| p[j][t][s]).fold(f64::MIN, f64::max);
                            p[k][t][s] / max.max(1e-30)
                        })
                        .collect();
                    median(&mut r)
                })
                .collect();
            let (mut lo, mut hi, mut axis) = (f64::MAX, f64::MIN, 0);
            for (s, &v) in q.iter().enumerate() {
                if v < lo {
                    lo = v;
                    axis = s;
                }
                hi = hi.max(v);
            }
            let score = lo.max(0.0).sqrt();
            let anisotropy = (lo / hi.max(1e-30)).max(0.0).sqrt();
            MemberSmear {
                score,
                anisotropy,
                axis,
                flagged: score < MAX_SCORE && anisotropy < MAX_ANISOTROPY,
            }
        })
        .collect();
    Some(GroupSmear {
        members,
        tiles: witness.len(),
    })
}

/// The group's measure on its decoded members.
pub fn measure(frames: &[&strehl_raw::Frame]) -> Option<GroupSmear> {
    let lattices: Vec<Lattice> = frames.iter().map(|f| Lattice::of(f)).collect();
    measure_lattices(&lattices)
}

/// The stack's line from its judged planes: `None` below [`MIN_PLANES`] or
/// when fewer than half have a flagged member.
pub fn stack_words(judged: usize, flagged: usize) -> Option<String> {
    (judged >= MIN_PLANES && 2 * flagged >= judged).then(|| {
        format!(
            "Moved while shooting: {flagged} of {judged} planes have a frame smeared along one direction. Fine detail is likely reduced."
        )
    })
}

/// The stack's line from the checker's plane lines (the group each plane
/// uses): planes whose four-shot group carries a `smear` verdict count as
/// judged, those with a flagged member as flagged.
pub fn stack_line<'a>(lines: impl IntoIterator<Item = &'a Value>) -> Option<String> {
    let (mut judged, mut flagged) = (0, 0);
    for v in lines {
        if v["members"] != 4 || v["smear"]["flagged"].as_bool().is_none() {
            continue;
        }
        judged += 1;
        if v["smear"]["flagged"] == true {
            flagged += 1;
        }
    }
    stack_words(judged, flagged)
}

#[cfg(test)]
#[path = "follow-smear-tests.rs"]
mod tests;
