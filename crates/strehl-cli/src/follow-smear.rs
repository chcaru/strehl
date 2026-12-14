//! Lane frame-blur (round 5): "moved while shooting", a report-only verdict
//! on a finished four-shot stack, behind [`ENV`] (default off).
//!
//! Per group, as the capture checker (`strehl follow`) checks each plane on
//! the frames it has already decoded: each member's detail in four
//! directions against the group's sharpest member. A member that lost
//! detail along one direction (a smear during its own exposure) is flagged.
//! Per stack, once it has ended: when at least [`MIN_PLANES`] four-shot
//! planes were judged and at least half of them have a flagged member, or
//! from [`SHORT_MIN_PLANES`] judged and at least one in
//! [`SHORT_MEMBER_SHARE`] of their members flagged, one line
//! ([`stack_words`]). Nothing else: no retake, no frame left out, no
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

/// The switch (round 15: on by default from [`MIN_PLANES`] judged planes).
/// Unset, empty or `auto`: every four-shot group is measured in `strehl
/// follow` and the stack's line is given from [`MIN_PLANES`] judged planes.
/// `on`: the same, and from [`SHORT_MIN_PLANES`] too. `off`: nothing is
/// measured, recorded, read or said (the behaviour before round 15's
/// default). Anything else: a warning, then as `off`.
pub const ENV: &str = "STREHL_FOLLOW_SMEAR";
/// From this many judged four-shot planes the stack speaks when half are
/// flagged.
pub const MIN_PLANES: usize = 16;
/// Round 10 and 11: from this many, and under [`MIN_PLANES`], it speaks when
/// at least one in [`SHORT_MEMBER_SHARE`] of the judged planes' members is
/// flagged.
pub const SHORT_MIN_PLANES: usize = 8;
/// Round 11 and 13: the short band's line, one flagged member in this many
/// (8 of 32 over 8 planes). The stored shaken stacks reach at least 9 over 8
/// planes; the still ones at most 4, or 7 if night 2's N-stack window
/// (not shown shaken) is still: one member of room each side, on one
/// subject. A default-on report would carry no short band.
pub const SHORT_MEMBER_SHARE: usize = 4;
pub const MAX_SCORE: f64 = 0.94;
pub const MAX_ANISOTROPY: f64 = 0.96;
pub const WITNESSES: usize = 16;
pub const MIN_WITNESSES: usize = 4;
pub const WITNESS_FLOOR: f64 = 4.0;
const T: usize = 256;
const AXES: [&str; 4] = ["x", "45", "y", "135"];

/// What the switch selects.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Mode {
    /// Nothing measured, recorded, read or said.
    Off,
    /// The default: the stack's line from [`MIN_PLANES`] judged planes.
    Auto,
    /// Also from [`SHORT_MIN_PLANES`] to one under [`MIN_PLANES`].
    On,
}

impl Mode {
    /// Whether the short band (8 to 15 judged planes) may speak.
    pub fn short_band(self) -> bool {
        self == Mode::On
    }
    /// The value that selects this mode.
    pub fn value(self) -> &'static str {
        match self {
            Mode::Off => "off",
            Mode::Auto => "auto",
            Mode::On => "on",
        }
    }
}

/// Whether the measure runs (strict: an unknown value is an error). The
/// capture checker reads the switch through [`mode_or_warn`] instead.
pub fn enabled() -> Result<bool> {
    match std::env::var(ENV) {
        Err(std::env::VarError::NotPresent) => Ok(true),
        Err(e) => Err(e).context(ENV),
        Ok(v) => Ok(parse(&v)? != Mode::Off),
    }
}

/// Empty or `auto`, `on`, `off`; anything else is an error.
pub fn parse(value: &str) -> Result<Mode> {
    match value.trim() {
        "" | "auto" => Ok(Mode::Auto),
        "on" => Ok(Mode::On),
        "off" => Ok(Mode::Off),
        other => anyhow::bail!("{ENV}: expected auto, on or off, got {other:?}"),
    }
}

/// The switch as the capture checker reads it: a mistyped value must never
/// cost a capture its checks (the checker also drives error correction), so
/// an unknown value turns the smear check off and comes back as words to say
/// once. Unset is the default, [`Mode::Auto`].
pub fn switch(value: Option<&str>) -> (Mode, Option<String>) {
    match value.map(parse) {
        None => (Mode::Auto, None),
        Some(Ok(mode)) => (mode, None),
        Some(Err(_)) => (
            Mode::Off,
            Some(format!(
                "{ENV}={:?} is not auto, on or off: the smear check is off for this capture; every other check runs as usual",
                value.unwrap_or_default()
            )),
        ),
    }
}

/// [`switch`] on this process's environment (a value that is not text counts
/// as unknown).
pub fn mode_or_warn() -> (Mode, Option<String>) {
    match std::env::var(ENV) {
        Err(std::env::VarError::NotPresent) => (Mode::Auto, None),
        Err(std::env::VarError::NotUnicode(_)) => switch(Some("<not text>")),
        Ok(v) => switch(Some(&v)),
    }
}

/// Whether the measure runs, and the warning to say once (see
/// [`mode_or_warn`]).
pub fn enabled_or_warn() -> (bool, Option<String>) {
    let (mode, warning) = mode_or_warn();
    (mode != Mode::Off, warning)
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
    #[cfg(test)]
    #[inline]
    fn at(&self, i: usize, j: usize) -> f32 {
        f32::from(self.data[(self.y0 + 2 * j) * self.stride + self.x0 + 2 * i]) - self.black
    }
}

/// The fixed tables, built once: the window, the FFT's bit reversal and its
/// twiddles stage by stage (contiguous, so the butterflies vectorise), and
/// for each column `kx` of the half spectrum the rows `ky` inside the band
/// with their sector.
struct Tables {
    hann: Vec<f64>,
    /// Index pairs `(i, j)`, `i < j`, swapped by the bit reversal.
    swaps: Vec<(usize, usize)>,
    /// Per stage (half length 1, 2, 4, ...): the twiddles' cosines and sines.
    twiddles: Vec<(Vec<f64>, Vec<f64>)>,
    /// Per column `kx` in `0..=T/2`: `(ky, sector)` in the band.
    band: Vec<Vec<(usize, usize)>>,
    /// The full-plane sector map (as the lane's measure defines it), kept for
    /// the tests' reference.
    #[cfg_attr(not(test), allow(dead_code))]
    sector: Vec<Option<u8>>,
}

/// The sector (0 x, 1 45, 2 y, 3 135) of frequency `(x, y)` on the `T x T`
/// grid, or `None` outside 0.15 to 0.45 cycles per lattice pixel.
fn sector_of(x: usize, y: usize) -> Option<u8> {
    let freq = |i: usize| -> f64 {
        if i < T / 2 {
            i as f64 / T as f64
        } else {
            (i as f64 - T as f64) / T as f64
        }
    };
    let (fx, fy) = (freq(x), freq(y));
    let fr = fx.hypot(fy);
    if !(0.15..0.45).contains(&fr) {
        return None;
    }
    let ang = fy.atan2(fx).to_degrees().rem_euclid(180.0);
    let mut out = None;
    for k in 0..4u8 {
        let c = 45.0 * f64::from(k);
        let d = ((ang - c + 90.0).rem_euclid(180.0) - 90.0).abs();
        if d < 22.5 {
            out = Some(k);
        }
    }
    out
}

fn tables() -> &'static Tables {
    static TABLES: std::sync::OnceLock<Tables> = std::sync::OnceLock::new();
    TABLES.get_or_init(|| {
        let hann: Vec<f64> = (0..T)
            .map(|n| 0.5 - 0.5 * (2.0 * std::f64::consts::PI * n as f64 / (T - 1) as f64).cos())
            .collect();
        let bits = T.trailing_zeros();
        let swaps = (0..T)
            .map(|i| (i, i.reverse_bits() >> (usize::BITS - bits)))
            .filter(|(i, j)| i < j)
            .collect();
        let mut twiddles = Vec::new();
        let mut half = 1;
        while half < T {
            let a = |k: usize| -std::f64::consts::PI * k as f64 / half as f64;
            twiddles.push((
                (0..half).map(|k| a(k).cos()).collect(),
                (0..half).map(|k| a(k).sin()).collect(),
            ));
            half *= 2;
        }
        let sector: Vec<Option<u8>> = (0..T * T).map(|i| sector_of(i % T, i / T)).collect();
        let band = (0..=T / 2)
            .map(|kx| {
                (0..T)
                    .filter_map(|ky| sector[ky * T + kx].map(|s| (ky, s as usize)))
                    .collect()
            })
            .collect();
        Tables {
            hann,
            swaps,
            twiddles,
            band,
            sector,
        }
    })
}

/// An in-place radix-2 FFT of `T` complex values held as two slices.
fn fft(t: &Tables, re: &mut [f64], im: &mut [f64]) {
    for &(i, j) in &t.swaps {
        re.swap(i, j);
        im.swap(i, j);
    }
    for (stage, (cs, sn)) in t.twiddles.iter().enumerate() {
        let half = 1 << stage;
        for (blk_re, blk_im) in re
            .chunks_exact_mut(2 * half)
            .zip(im.chunks_exact_mut(2 * half))
        {
            let (ar, br) = blk_re.split_at_mut(half);
            let (ai, bi) = blk_im.split_at_mut(half);
            for k in 0..half {
                let (c, s) = (cs[k], sn[k]);
                let (xr, xi) = (br[k] * c - bi[k] * s, br[k] * s + bi[k] * c);
                br[k] = ar[k] - xr;
                bi[k] = ai[k] - xi;
                ar[k] += xr;
                ai[k] += xi;
            }
        }
    }
}

/// A thread's working buffers, reused tile after tile.
struct Scratch {
    tile: Vec<f64>,
    row_re: Vec<f64>,
    row_im: Vec<f64>,
    col_re: Vec<f64>,
    col_im: Vec<f64>,
}

thread_local! {
    static SCRATCH: std::cell::RefCell<Scratch> = std::cell::RefCell::new(Scratch {
        tile: vec![0.0; T * T],
        row_re: vec![0.0; T],
        row_im: vec![0.0; T],
        col_re: vec![0.0; (T / 2 + 1) * T],
        col_im: vec![0.0; (T / 2 + 1) * T],
    });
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
///
/// The windowed tile is real, so its spectrum is Hermitian and a sector
/// (an angle modulo 180 degrees and a radius) contains each frequency and
/// its mirror: rows are transformed two at a time as one complex row, only
/// the columns `0..=T/2` are transformed, and only their cells in the band
/// are read (the inner columns counted twice). The sums equal the full
/// transform's to rounding (`the_fast_spectrum_equals_the_plain_one`).
fn sectors(l: &Lattice, (x0, y0): (usize, usize)) -> [f64; 4] {
    let t = tables();
    SCRATCH.with(|cell| {
        let s = &mut *cell.borrow_mut();
        let mut sum = 0.0;
        for y in 0..T {
            let base = (l.y0 + 2 * (y0 + y)) * l.stride + l.x0 + 2 * x0;
            let row = &l.data[base..base + 2 * T - 1];
            let out = &mut s.tile[y * T..(y + 1) * T];
            for (x, o) in out.iter_mut().enumerate() {
                let v = f64::from(f32::from(row[2 * x]) - l.black);
                *o = v;
                sum += v;
            }
        }
        let mean = sum / (T * T) as f64;
        for y in 0..T {
            let hy = t.hann[y];
            for (o, &hx) in s.tile[y * T..(y + 1) * T].iter_mut().zip(&t.hann) {
                *o = (*o - mean) * hy * hx;
            }
        }
        let half = T / 2;
        for y in (0..T).step_by(2) {
            s.row_re.copy_from_slice(&s.tile[y * T..(y + 1) * T]);
            s.row_im.copy_from_slice(&s.tile[(y + 1) * T..(y + 2) * T]);
            fft(t, &mut s.row_re, &mut s.row_im);
            for kx in 0..=half {
                let n = (T - kx) % T;
                let (zr, zi, nr, ni) = (s.row_re[kx], s.row_im[kx], s.row_re[n], s.row_im[n]);
                // row y: (Z[k] + conj Z[-k]) / 2; row y + 1: (Z[k] - conj Z[-k]) / 2i
                s.col_re[kx * T + y] = 0.5 * (zr + nr);
                s.col_im[kx * T + y] = 0.5 * (zi - ni);
                s.col_re[kx * T + y + 1] = 0.5 * (zi + ni);
                s.col_im[kx * T + y + 1] = 0.5 * (nr - zr);
            }
        }
        let mut out = [0.0; 4];
        for kx in 0..=half {
            let cells = &t.band[kx];
            if cells.is_empty() {
                continue;
            }
            let (re, im) = (
                &mut s.col_re[kx * T..(kx + 1) * T],
                &mut s.col_im[kx * T..(kx + 1) * T],
            );
            fft(t, re, im);
            let weight = if kx == 0 || kx == half { 1.0 } else { 2.0 };
            for &(ky, sec) in cells {
                out[sec] += weight * (re[ky] * re[ky] + im[ky] * im[ky]);
            }
        }
        let d = mean.max(1.0).powi(2);
        out.map(|p| p / d)
    })
}

fn clipped(l: &Lattice, (x0, y0): (usize, usize)) -> bool {
    (0..T).any(|y| {
        let base = (l.y0 + 2 * (y0 + y)) * l.stride + l.x0 + 2 * x0;
        l.data[base..base + 2 * T - 1]
            .iter()
            .step_by(2)
            .any(|&v| f32::from(v) - l.black >= l.clip)
    })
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

/// What the stack's line is decided on: the judged four-shot planes, those
/// with a flagged member, and the flagged members over all of them.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Counts {
    pub judged: usize,
    pub flagged: usize,
    pub members: usize,
}

/// The stack's line. From [`MIN_PLANES`] judged on, when at least half of
/// the planes have a flagged member. From [`SHORT_MIN_PLANES`] to one under
/// [`MIN_PLANES`], when at least one in [`SHORT_MEMBER_SHARE`] of the judged
/// planes' members is flagged (round 11, the review's seventh pass: the
/// plane count left no room over 8 planes, 6 against a line at 6; members
/// give 9 against 4). `None` otherwise. The words state what the rule
/// counted (round 12, the review's eighth pass): planes from 16, smeared
/// frames in the short band, so that the number never reads milder than a
/// silence would have hidden. The short band speaks only with the switch
/// `on` ([`stack_words_in`]); this is its rule with the band.
pub fn stack_words(c: Counts) -> Option<String> {
    stack_words_in(c, Mode::On)
}

/// [`stack_words`] under `mode`: nothing when off; from [`MIN_PLANES`] by
/// default; the short band too when on.
pub fn stack_words_in(c: Counts, mode: Mode) -> Option<String> {
    let Counts {
        judged,
        flagged,
        members,
    } = c;
    if mode == Mode::Off {
        return None;
    }
    if judged >= MIN_PLANES {
        (2 * flagged >= judged).then(|| {
            format!(
                "Moved while shooting: {flagged} of {judged} planes have a frame smeared along one direction. Fine detail is likely reduced."
            )
        })
    } else {
        (mode.short_band() && judged >= SHORT_MIN_PLANES && SHORT_MEMBER_SHARE * members >= 4 * judged).then(|| {
            format!(
                "Moved while shooting: {members} of the {} frames in {judged} planes are smeared along one direction. Fine detail is likely reduced.",
                4 * judged
            )
        })
    }
}

/// A stored record's words, from its counts by the current rule and
/// wording (round 12), never its stored `words`. From [`MIN_PLANES`] judged,
/// any record reads as written (the rule and words are unchanged since round
/// 5). Under it, a record with `flagged_members` (round 11 on) is read
/// again; one without (round 10's plane rule) is retired: `None`. With the
/// short band ([`record_words_in`] for a mode).
pub fn record_words(record: &Value) -> Option<String> {
    record_words_in(record, Mode::On)
}

/// [`record_words`] under `mode` (round 15: a short stack's record says
/// nothing unless the switch is `on`).
pub fn record_words_in(record: &Value, mode: Mode) -> Option<String> {
    let judged = usize::try_from(record["judged"].as_u64()?).ok()?;
    let flagged = usize::try_from(record["flagged"].as_u64()?).ok()?;
    let members = if judged >= MIN_PLANES {
        0
    } else {
        usize::try_from(record["flagged_members"].as_u64()?).ok()?
    };
    stack_words_in(
        Counts {
            judged,
            flagged,
            members,
        },
        mode,
    )
}

/// The CLI's words when the stack does not speak, under `mode`.
pub fn silent_words(mode: Mode) -> String {
    if mode.short_band() {
        format!(
            "nothing to report (fewer than {SHORT_MIN_PLANES} judged four-shot planes; under one member in {SHORT_MEMBER_SHARE} smeared below {MIN_PLANES} planes; under half the planes from {MIN_PLANES}; a smear alike in every frame is not seen)"
        )
    } else {
        format!(
            "nothing to report (fewer than {MIN_PLANES} judged four-shot planes, or under half of them with a smeared frame; a smear alike in every frame is not seen; {ENV}=on also judges stacks from {SHORT_MIN_PLANES} planes)"
        )
    }
}

/// Round 15: the second sentence, from the capture's own record of its holds
/// (`events.jsonl`), only where it is true.
/// - A hold applied for the capture that failed, was never settled, or was
///   marked failed: named firmly, "was not held and settled ... and is the
///   likely cause".
/// - A hold held and settled that the host could not confirm (marked for
///   another reason, such as a takeover it could not confirm settled,
///   `over_unsettled`; released by a watchdog at a time it does not know;
///   or its summary's `held: false` with no other cause): "was not confirmed
///   held and settled ... and may be the cause" (the review's eleventh pass:
///   night 4's item 1 was settled before its first frame).
/// - Every hold held and settled, or no hold event at all: nothing. A capture
///   without a hold event cannot tell a rig that defines no hold from one whose
///   hold was switched off or not applicable, or from a run that takes no
///   holds.
pub fn hold_sentence(run: &std::path::Path) -> Option<String> {
    let text = std::fs::read_to_string(run.join("events.jsonl")).ok()?;
    hold_sentence_in(&text)
}

/// [`hold_sentence`] on the journal's text.
pub fn hold_sentence_in(events: &str) -> Option<String> {
    let mut applied: Vec<(String, bool)> = Vec::new();
    let mut settled: std::collections::BTreeSet<String> = Default::default();
    let mut marks: std::collections::BTreeMap<String, Vec<String>> = Default::default();
    let mut summary: Option<Value> = None;
    for e in events
        .lines()
        .filter(|l| l.contains("\"hold"))
        .filter_map(|l| serde_json::from_str::<Value>(l).ok())
    {
        let d = &e["data"];
        match e["event"].as_str() {
            Some("hold_applied") => {
                if let Some(name) = d["name"].as_str() {
                    applied.retain(|(n, _)| n != name);
                    applied.push((name.to_owned(), d["outcome"] == "held"));
                }
            }
            Some("holds_settled") => {
                for n in d["holds"].as_array().into_iter().flatten() {
                    if let Some(n) = n.as_str() {
                        settled.insert(n.to_owned());
                    }
                }
            }
            Some("hold_marked") => {
                if let Some(name) = d["name"].as_str() {
                    marks
                        .entry(name.to_owned())
                        .or_default()
                        .push(d["reason"].as_str().unwrap_or("").to_owned());
                }
            }
            Some("holds") => summary = Some(d.clone()),
            _ => {}
        }
    }
    if applied.is_empty() {
        return None;
    }
    let (mut firm, mut unconfirmed): (Vec<String>, Vec<String>) = (Vec::new(), Vec::new());
    for (name, held) in &applied {
        let s = summary.as_ref().and_then(|s| {
            s["holds"]
                .as_array()
                .and_then(|a| a.iter().find(|h| h["name"] == name.as_str()))
        });
        let reasons = marks.get(name).map(Vec::as_slice).unwrap_or(&[]);
        let was_settled =
            settled.contains(name) && s.is_none_or(|h| h["settled_at_unix_ms"].is_u64());
        let failed = !*held
            || s.is_some_and(|h| h["outcome"] != "held")
            || reasons.iter().any(|r| r == "failed");
        if failed || !was_settled {
            firm.push(name.clone());
        } else if !reasons.is_empty()
            || s.is_some_and(|h| h["ended"] == "watchdog")
            || summary.as_ref().is_some_and(|s| s["held"] == false)
        {
            unconfirmed.push(name.clone());
        }
    }
    let list = |names: &[String]| match names {
        [one] => one.clone(),
        [rest @ .., last] => format!("{} and {last}", rest.join(", ")),
        [] => String::new(),
    };
    let mut out: Vec<String> = Vec::new();
    if !firm.is_empty() {
        let (was, is, it) = if firm.len() == 1 {
            ("was", "is", "it")
        } else {
            ("were", "are", "them")
        };
        out.push(format!(
            "{} {was} not held and settled for this capture and {is} the likely cause: re-shoot with {it} held and settled.",
            list(&firm)
        ));
    }
    if !unconfirmed.is_empty() {
        let (was, it) = if unconfirmed.len() == 1 {
            ("was", "it")
        } else {
            ("were", "them")
        };
        out.push(format!(
            "{} {was} not confirmed held and settled for this capture and may be the cause: re-shoot with {it} held and settled.",
            list(&unconfirmed)
        ));
    }
    (!out.is_empty()).then(|| out.join(" "))
}

/// The line the owner reads: the stack's words and, where it is true, the
/// hold sentence of the capture `run`.
pub fn with_hold_sentence(words: String, run: &std::path::Path) -> String {
    match hold_sentence(run) {
        Some(more) => format!("{words} {more}"),
        None => words,
    }
}

/// The checker's plane lines (the group each plane uses): planes whose
/// four-shot group carries a `smear` verdict, those of them with a flagged
/// member, and their flagged members.
pub fn stack_counts<'a>(lines: impl IntoIterator<Item = &'a Value>) -> Counts {
    let mut c = Counts::default();
    for v in lines {
        if v["members"] != 4 || v["smear"]["flagged"].as_bool().is_none() {
            continue;
        }
        c.judged += 1;
        if v["smear"]["flagged"] == true {
            c.flagged += 1;
        }
        c.members += v["smear"]["members"]
            .as_array()
            .map_or(0, |m| m.iter().filter(|m| m["flagged"] == true).count());
    }
    c
}

/// The stack's line from the checker's plane lines.
pub fn stack_line<'a>(lines: impl IntoIterator<Item = &'a Value>) -> Option<String> {
    stack_words(stack_counts(lines))
}

/// [`stack_line`] under `mode`.
pub fn stack_line_in<'a>(lines: impl IntoIterator<Item = &'a Value>, mode: Mode) -> Option<String> {
    stack_words_in(stack_counts(lines), mode)
}

/// The key of the verdict's line in the checker's journal.
pub const STACK_KEY: &str = "stack_smear";

/// Whether a checker line is for a group the capture never completed (the
/// checker's `incomplete` line): a plane's complete group is the one the
/// stack uses whenever it has one (`pixel_shift_cmd::tier_groups`).
fn complete_line(v: &Value) -> bool {
    v["verdict"] != "incomplete"
}

/// The verdict as the checker keeps it, once, at the end of a session with
/// the switch on, in the capture's check record (its plane journal in the
/// engine cache): the counts, the words or `null` when it does not speak,
/// and what it covered: each plane's group as the stack uses it, and whether
/// that group was complete (round 10). A line without `plane` or
/// `group_id`, so readers that do not know it pass over it. It stands only
/// for the journal it summarised ([`RecordTracker`]) and the capture as it
/// is ([`stands_for_capture`]).
pub fn stack_record<'a>(lines: impl IntoIterator<Item = &'a Value>) -> Value {
    let lines: Vec<&Value> = lines.into_iter().collect();
    let c = stack_counts(lines.iter().copied());
    let planes: Vec<Value> = lines
        .iter()
        .filter_map(|v| {
            Some(json!([
                v["plane"].as_u64()?,
                v["group_id"].as_str().unwrap_or(""),
                complete_line(v)
            ]))
        })
        .collect();
    json!({STACK_KEY: {
        "judged": c.judged,
        "flagged": c.flagged,
        "flagged_members": c.members,
        "min_planes": MIN_PLANES,
        "short_min_planes": SHORT_MIN_PLANES,
        "short_member_share": SHORT_MEMBER_SHARE,
        "words": stack_words(c),
        "planes": planes,
    }})
}

/// What a record covered: each plane's group and whether it was complete
/// (a round 8 record names no completeness: taken as complete).
pub type Covered = std::collections::BTreeMap<u64, (String, bool)>;

/// The planes a record (the object under [`STACK_KEY`]) covered; `None`
/// when it lists none (round 7's records), which never stands.
pub fn covered(record: &Value) -> Option<Covered> {
    record["planes"].as_array().map(|a| {
        a.iter()
            .filter_map(|e| {
                Some((
                    e[0].as_u64()?,
                    (e[1].as_str()?.to_owned(), e[2].as_bool().unwrap_or(true)),
                ))
            })
            .collect()
    })
}

/// Which recorded verdict, if any, still stands for a journal read line by
/// line. A record stands only while the journal is as it summarised it: no
/// line naming a plane after it (a retake, a plane added by extending or
/// resuming the capture, a later session with the switch off), and every
/// plane's group the one it counted, chosen as the stack chooses it: the
/// last complete group, else the last group (round 10: an `incomplete` line
/// after a plane's complete group does not displace it). A session that
/// does not write a record therefore retires the older one by the lines it
/// adds; one that adds none leaves the journal, and so the record, as they
/// were. Of several records, the last that stands wins.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct RecordTracker {
    /// Each plane's base group as the stack uses it, from the journal so
    /// far, and whether it was complete.
    finals: Covered,
    /// Lines naming a plane read so far.
    plane_lines: usize,
    /// Each record read: the record, the plane lines before it, and whether
    /// it covered exactly the final groups at that point.
    records: Vec<(Value, usize, bool)>,
}

impl RecordTracker {
    /// Takes the journal's next line; `true` when it was a record line.
    pub fn take(&mut self, v: &Value) -> bool {
        if let Some(r) = v.get(STACK_KEY) {
            let matches = covered(r).is_some_and(|c| {
                c.len() == self.finals.len()
                    && c.iter()
                        .all(|(p, (g, _))| self.finals.get(p).is_some_and(|(f, _)| f == g))
            });
            self.records.push((r.clone(), self.plane_lines, matches));
            return true;
        }
        if let Some(plane) = v["plane"].as_u64() {
            self.plane_lines += 1;
            if v["tier"].as_str().is_none_or(|t| t == "base") {
                let complete = complete_line(v);
                let keep = self.finals.get(&plane).is_some_and(|(_, c)| *c) && !complete;
                if !keep {
                    self.finals.insert(
                        plane,
                        (v["group_id"].as_str().unwrap_or("").to_owned(), complete),
                    );
                }
            }
        }
        false
    }
    /// The last record that stands for the journal as read, if any.
    pub fn standing(&self) -> Option<&Value> {
        self.records
            .iter()
            .rev()
            .find(|(_, at, matches)| *matches && *at == self.plane_lines)
            .map(|(r, _, _)| r)
    }
    /// `Some(words)` from the last record that stands (`Some(None)`: it
    /// judged and did not speak); `None` when none stands.
    pub fn words(&self) -> Option<Option<String>> {
        self.standing().map(record_words)
    }
}

/// The record that stands for a journal's text, if any (not yet checked
/// against the capture).
pub fn standing_in(journal: &str) -> Option<Value> {
    let mut t = RecordTracker::default();
    for v in journal
        .lines()
        .filter_map(|l| serde_json::from_str::<Value>(l).ok())
    {
        t.take(&v);
    }
    t.standing().cloned()
}

/// The words of the verdict a journal's text records, if one stands and it
/// spoke (the journal alone; [`recorded_words`] also checks the capture).
pub fn recorded_words_in(journal: &str) -> Option<String> {
    standing_in(journal).and_then(|r| record_words(&r))
}

/// Each base plane of the capture `run` as it is now, with the group the
/// stack uses and whether that group is complete (`None`: no capture
/// journal to read).
pub fn capture_planes(run: &std::path::Path) -> Option<Covered> {
    let all = crate::pixel_shift_cmd::all_groups(run).ok()?;
    Some(
        crate::pixel_shift_cmd::plane_groups(all)
            .into_iter()
            .map(|g| (g.plane, (g.key(), g.complete)))
            .collect(),
    )
}

/// Round 10: whether a record still describes the capture as it is now:
/// the same planes, each with the group it counted, and every group that
/// was complete still complete. A plane deleted from the capture (its
/// files gone, or its records), a retake or an added plane retires it.
pub fn stands_for_capture(record: &Value, now: &Covered) -> bool {
    covered(record).is_some_and(|c| {
        c.len() == now.len()
            && c.iter().all(|(p, (g, complete))| {
                now.get(p)
                    .is_some_and(|(n, now_complete)| n == g && (*now_complete || !complete))
            })
    })
}

/// The environment variable naming the desktop's library copy of capture
/// verdicts (`capture-checks.json` beside its catalog; round 10): an object
/// keyed by a capture folder's name, each value a record as
/// [`stack_record`] writes it under [`STACK_KEY`]. Read by the render when
/// the engine cache holds no standing record (a cleared cache, a capture
/// copied or moved), never written by the engine.
pub const LIBRARY_ENV: &str = "STREHL_CAPTURE_CHECKS";

/// The library copy's record for the capture `run`, from the file at
/// `library`, if it holds one.
pub fn library_record(library: &std::path::Path, run: &std::path::Path) -> Option<Value> {
    let name = run.file_name()?.to_str()?;
    let text = std::fs::read_to_string(library).ok()?;
    let all: Value = serde_json::from_str(&text).ok()?;
    let r = all.get(name)?;
    r.is_object().then(|| r.clone())
}

/// The record that stands for the capture `run`: the checker's own in the
/// engine cache `cache_root` when it stands for its journal, else the
/// library copy named by `library`; either only while it describes the
/// capture as it is now ([`stands_for_capture`]). One rule for every reader:
/// the render's line, and the desktop's Checks summary and library copy.
pub fn standing_record(
    cache_root: &std::path::Path,
    run: &std::path::Path,
    library: Option<&std::path::Path>,
) -> Option<Value> {
    let from_journal = crate::follow_cmd::journal_in(cache_root, run)
        .ok()
        .and_then(|j| std::fs::read_to_string(j).ok())
        .and_then(|t| standing_in(&t));
    let candidates = from_journal
        .into_iter()
        .chain(library.and_then(|l| library_record(l, run)));
    let mut now: Option<Option<Covered>> = None;
    for r in candidates {
        let now = now.get_or_insert_with(|| capture_planes(run));
        if now.as_ref().is_some_and(|n| stands_for_capture(&r, n)) {
            return Some(r);
        }
    }
    None
}

/// The words the capture checker recorded for the capture `run` under the
/// engine cache `cache_root` (or the desktop's library copy named by
/// [`LIBRARY_ENV`]), if a record stands for the capture and it spoke. Read,
/// never recomputed; `None` when no record stands (a capture before this
/// change, checked with the switch off, or changed since its record) or it
/// did not speak.
///
/// Round 11 and 15: with the switch `off` (or an unknown value) nothing is
/// read and nothing said; stored records stay on disk untouched and are read
/// again when it is not off and they still stand for the capture. Unset is
/// the default (`auto`): records are read, a short stack's says nothing.
pub fn recorded_words(cache_root: &std::path::Path, run: &std::path::Path) -> Option<String> {
    let library = std::env::var_os(LIBRARY_ENV).map(std::path::PathBuf::from);
    recorded_words_in_mode(mode_or_warn().0, cache_root, run, library.as_deref())
}

/// [`recorded_words`] under `mode` and with the library copy `library`: with
/// the switch off nothing is read; otherwise the standing record's words
/// under `mode`, with the capture's hold sentence where it is true.
pub fn recorded_words_in_mode(
    mode: Mode,
    cache_root: &std::path::Path,
    run: &std::path::Path,
    library: Option<&std::path::Path>,
) -> Option<String> {
    if mode == Mode::Off {
        return None;
    }
    standing_record(cache_root, run, library)
        .and_then(|r| record_words_in(&r, mode))
        .map(|w| with_hold_sentence(w, run))
}

#[cfg(test)]
#[path = "follow-smear-tests.rs"]
mod tests;
