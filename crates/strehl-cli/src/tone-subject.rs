//! White placement from the subject (plan S4 and X6, ledger row
//! `shd-d-detail-2026-11-24`).
//!
//! The writer's tone ([`super::Tone`]) puts the frame's 99.9th percentile of
//! luminance at 0.90. On a subject with glints that percentile is the glints:
//! they set white and the body renders dark (the A7CR scarab). When the
//! capture records its subject (`manifest.json` `plan.subject`, rings
//! normalised to the sensor's active area), or one is given (`stack
//! --subject <json>`, [`ENV`]), white is placed on the subject's diffuse level
//! instead:
//!
//! * the samples: each output quad's native-site triple (as the frame's tone
//!   measures it), developed through the colour matrix, its brightest colour;
//!   the quads whose centre lies inside the outline;
//! * highlights set aside, two kinds:
//!   - pinned: a quad with any camera colour at or above [`PIN_NEAR`] of the
//!     sensor's saturation ceiling ([`strehl_core::color::Render::ceiling`]),
//!     and every quad within [`PIN_REACH`] of one (the merge blends a
//!     blown reflection's edge with unpinned samples, below the ceiling). A
//!     clipped sample is not a measurement of anything, least of all the
//!     body; on the A7CR scarab its broad sheen is pinned over 0.28 % of the
//!     subject and set white on its own;
//!     In a render with highlight fusion the ceiling is the base
//!     exposure's ([`near_pin`]), unless the base pins more than
//!     [`PIN_SHARE_LIMIT`] of the subject: then the next exposure the fusion
//!     stacked, and so on ([`Pins`]);
//!   - compact glints: a sample brighter than [`HIGHLIGHT_RATIO`] times its
//!     neighbourhood's diffuse level, the largest [`BLOCK_PCT`]th percentile
//!     of the blocks of [`BLOCK`] quads around it (3 x 3 blocks). Glints are
//!     a few photosites across, far less than a quarter of a block, so they
//!     cannot raise a block's level;
//! * the diffuse top, the [`SUBJECT_PCT`]th percentile of what remains, is
//!   placed at [`SUBJECT_WHITE_TARGET`], and a shoulder from
//!   [`SHOULDER_KNEE`] ([`strehl_edit::highlight_shoulder`]) rolls the glints
//!   off below one instead of clipping them.
//!
//! The black point is the frame's, as before. Without a subject nothing here
//! runs and the render is byte for byte what it was.
//!
//! **Body placement** (survey Q47, [`BODY_ENV`], default off). On the
//! dragonfly wing of 2026-11-28 the rule above placed the subject's median at
//! 0.002 and the photograph read as glare on black, while the linear master
//! lifted 24 times showed every cell. With `STREHL_TONE_BODY=on` the body is
//! measured as well: the median of the brightest colour of the samples kept
//! after the highlight set-aside (the same samples the diffuse top is the
//! 99.9th percentile of). When it lies [`BODY_TRIGGER_STOPS`] or more under
//! the diffuse top (both measured from the effective black), white is
//! re-placed so the body lands at [`BODY_TARGET`], and everything above it is
//! compressed by one global curve ([`super::BodyCurve`]) solved so the diffuse
//! top still lands at [`SUBJECT_WHITE_TARGET`]; the shoulder from
//! [`SHOULDER_KNEE`] then rolls the glints off as before. Under the trigger
//! the tone is the rule above, unchanged. The toe and the display contrast
//! are untouched. The black moves only to the background
//! ([`measure_ground`]): lifting the body lifted the ground's flare and its
//! light gradient to a banded grey (the owner's look, 2026-11-28), so the
//! black is placed just over the ground's level and the ground develops
//! black.
use anyhow::{Context, Result, ensure};
use rayon::prelude::*;
use std::cell::RefCell;
use std::path::Path;

use super::Tone;

/// `stack --subject <json>` publishes its file here; `off` keeps a capture's
/// recorded subject out of the tone.
pub(crate) const ENV: &str = "STREHL_SUBJECT";
/// Where the subject's diffuse top lands, placed linear (plan X2's body rule
/// places the same statistic at 0.8 for exposure; 0.85 leaves the shoulder
/// a little more room than the frame rule's 0.90).
pub(crate) const SUBJECT_WHITE_TARGET: f32 = 0.85;
/// Where the highlight shoulder begins, placed linear: just below the diffuse
/// top, so the diffuse range is placed exactly as the frame rule places
/// tones and only the top few hundredths ease into the roll-off.
pub(crate) const SHOULDER_KNEE: f32 = 0.80;
/// The diffuse top's percentile of the subject's brightest colour.
pub(crate) const SUBJECT_PCT: f64 = 99.9;
/// A sample above this multiple of its neighbourhood's diffuse level is a
/// highlight (specular), not body.
pub(crate) const HIGHLIGHT_RATIO: f32 = 2.0;
/// Side of a neighbourhood block, quads (32 photosites).
pub(crate) const BLOCK: usize = 16;
/// A block's diffuse level: this percentile of its subject samples' brightest
/// colour.
pub(crate) const BLOCK_PCT: f64 = 75.0;
/// A camera colour at or above this fraction of its saturation ceiling marks
/// its quad pinned.
pub(crate) const PIN_NEAR: f32 = 0.95;
/// Quads within this many of a pinned one are set aside with it (8
/// photosites, about the restoration's own highlight guard).
pub(crate) const PIN_REACH: usize = 4;
/// Fewer subject quads than this and the frame rule stands.
const MIN_QUADS: usize = 4096;
/// Fix round 2 of 2026-12-09 (highlights lane): when more than this share of
/// the subject's quads lie at or over [`PIN_NEAR`] of the base exposure's
/// ceiling (the quads themselves, not grown by [`PIN_REACH`]), the base is not
/// the body's exposure, and pinned is judged at the next ceiling of the fused
/// data ([`Pins`]). MEASURED on the stacks in hand (highlights.md): glints and
/// sheen put 0 % (M1), 0.23 % (E1 with 1/10 s as base), 0.47 % (the green
/// scarab's ladder) and 0.99 % (the butterfly, 9.95 % once grown by the
/// reach) there; E1's 0.4 s base, clipping part of the body, 5.63 %.
pub(crate) const PIN_SHARE_LIMIT: f64 = 0.025;
/// `STREHL_TONE_PIN`: `step` steps the pinned test past a base that pins
/// more than [`PIN_SHARE_LIMIT`] of the subject; `base` (the default) judges
/// pinned at the base exposure's ceiling whatever it pins. `step` is off by
/// default since the root's reading of the review (fix round 2,
/// experiments/fixes2-2026-12-09/review.md): a correctly exposed body with a
/// broad sheen over more than the limit moves white +3.06 stops under `step`
/// (planted), and with the outline fix it no longer changes E1. A test of
/// whether the pinned quads are body is owed before it is a candidate.
pub(crate) const PIN_ENV: &str = "STREHL_TONE_PIN";

/// The fused data's ceilings over the base's (`highlight_fusion::fused_ceilings`),
/// published by the render before it develops ([`set_fused_ceilings`]).
static FUSED_CEILINGS: std::sync::Mutex<Vec<f32>> = std::sync::Mutex::new(Vec::new());

/// Publish the fused data's ceilings over the base exposure's, ascending
/// from 1, for the next develop's [`Pins`].
pub(crate) fn set_fused_ceilings(steps: Vec<f32>) {
    *FUSED_CEILINGS.lock().unwrap_or_else(|e| e.into_inner()) = steps;
}

/// The ceilings a quad may be pinned at ([`near_pin`]'s first): the base
/// exposure's, then, in a fused render, each further exposure's the fusion
/// stacked ([`set_fused_ceilings`]), when their last is the render's own
/// fused headroom.
pub(crate) struct Pins {
    ceiling: Option<[f32; 3]>,
    steps: Vec<f32>,
}

impl Pins {
    /// At most this many ceilings (a `u8` of bits).
    const MAX: usize = 8;

    pub(crate) fn new(render: Option<&strehl_core::color::Render>) -> Result<Self> {
        let stepped = match std::env::var(PIN_ENV) {
            Err(std::env::VarError::NotPresent) => false,
            Err(e) => return Err(e).context(PIN_ENV),
            Ok(v) => match v.trim() {
                "step" => true,
                "" | "base" => false,
                other => anyhow::bail!("{PIN_ENV}={other:?} is not step or base"),
            },
        };
        let mut steps = vec![1.0f32];
        if stepped
            && let Some(r) = render
            && let Some(base) = r.unfused_ceiling()
        {
            let published = FUSED_CEILINGS
                .lock()
                .unwrap_or_else(|e| e.into_inner())
                .clone();
            let headroom = r.ceiling()[1] / base[1];
            if published.first() == Some(&1.0)
                && published
                    .last()
                    .is_some_and(|k| (k / headroom - 1.0).abs() < 1e-3)
            {
                steps = published;
                steps.truncate(Self::MAX);
            }
        }
        Ok(Self {
            ceiling: render.map(|r| r.unfused_ceiling().unwrap_or_else(|| r.ceiling())),
            steps,
        })
    }

    /// For tests: these ceilings over `ceiling`.
    #[cfg(test)]
    fn with(ceiling: [f32; 3], steps: &[f32]) -> Self {
        Self {
            ceiling: Some(ceiling),
            steps: steps.to_vec(),
        }
    }

    /// Bit `j` set: the camera triple `v` is pinned at the `j`th ceiling.
    /// Bit 0 is [`near_pin`] exactly (its ceiling times 1).
    pub(crate) fn bits(&self, v: [f32; 3]) -> u8 {
        let Some(c) = self.ceiling else {
            return 0;
        };
        let mut bits = 0u8;
        for (j, s) in self.steps.iter().enumerate() {
            if (0..3).any(|i| c[i].is_finite() && v[i] >= PIN_NEAR * (c[i] * s)) {
                bits |= 1 << j;
            } else {
                break;
            }
        }
        bits
    }

    pub(crate) fn levels(&self) -> usize {
        self.steps.len()
    }

    fn step(&self, j: usize) -> f32 {
        self.steps[j]
    }
}

/// The body placement's switch (survey Q47): unset, empty or `off` -> none
/// (the render is byte for byte what it was); `on` -> the global curve.
/// Anything else is an error. It needs a subject: without one it does
/// nothing.
pub(crate) const BODY_ENV: &str = "STREHL_TONE_BODY";
/// The body is placed when it lies this many stops or more under the
/// diffuse top.
pub(crate) const BODY_TRIGGER_STOPS: f32 = 5.0;
/// Where the body lands, placed linear: four stops under the diffuse top's
/// [`SUBJECT_WHITE_TARGET`] (0.0531). The view of the 2026-11-28 wing that
/// showed every cell (the linear master times 24, survey section 3.6) put
/// the subject median at 0.053. A body just over the trigger is lifted one
/// stop, so the placement jumps by one stop at the trigger.
pub(crate) const BODY_TARGET: f32 = SUBJECT_WHITE_TARGET / 16.0;

/// The body placement [`BODY_ENV`] asks for.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) enum BodyMode {
    Off,
    Global,
}

/// [`BODY_ENV`] parsed.
pub(crate) fn body_mode_from_env() -> Result<BodyMode> {
    match std::env::var(BODY_ENV) {
        Err(std::env::VarError::NotPresent) => Ok(BodyMode::Off),
        Err(e) => Err(e).context(BODY_ENV),
        Ok(v) => body_mode(&v),
    }
}

fn body_mode(v: &str) -> Result<BodyMode> {
    match v.trim() {
        "" | "off" => Ok(BodyMode::Off),
        "on" => Ok(BodyMode::Global),
        other => anyhow::bail!("{BODY_ENV}={other}: expected `on` or `off`"),
    }
}

/// How many stops the body lies under the diffuse top, both measured from
/// the tone's effective black. `None` when either is at or under the black.
pub(crate) fn stops_under(tone: &Tone, top: f32, body: f32) -> Option<f32> {
    let (t, b) = (top - tone.black, body - tone.black);
    (t > 0.0 && b > 0.0 && t.is_finite() && b.is_finite()).then(|| (t / b).log2())
}

/// The curve's `b` for a diffuse top `u` (natural-log units) over the knee
/// to land `v` over it: the root of `ln(1 + b u) / b = v`. The left side
/// falls strictly from `u` (as `b -> 0`) toward zero, so for `0 < v < u` the
/// root is unique; bisection on `ln b`. `None` outside that range.
pub(crate) fn solve_b(u: f64, v: f64) -> Option<f64> {
    if !(u.is_finite() && v > 0.0 && v < u) {
        return None;
    }
    let h = |b: f64| (b * u).ln_1p() / b;
    let (mut lo, mut hi) = ((1e-9f64).ln(), (1e9f64).ln());
    if h(lo.exp()) < v || h(hi.exp()) > v {
        return None;
    }
    for _ in 0..200 {
        let mid = 0.5 * (lo + hi);
        if h(mid.exp()) > v {
            lo = mid;
        } else {
            hi = mid;
        }
    }
    Some((0.5 * (lo + hi)).exp())
}

/// `tone` (the subject tone, [`placed_tone`]) with the body placed: when
/// the body lies [`BODY_TRIGGER_STOPS`] or more under the diffuse top `top`,
/// white re-placed so `body` lands at [`BODY_TARGET`], and the compression
/// above it solved so `top` lands at [`SUBJECT_WHITE_TARGET`]. `None` (the
/// tone unchanged) under the trigger, or when either level is at or under
/// the black.
#[cfg(test)]
pub(crate) fn body_tone(tone: Tone, top: f32, body: f32) -> Option<Tone> {
    body_tone_on(tone, top, body, None)
}

/// [`body_tone`] with the black on the ground: when `ground` (the
/// background's level, [`measure_ground`]) lies over the tone's black,
/// black moves to it and the body and the top are placed from there, so the
/// background develops to black instead of being lifted with the body. The
/// trigger is judged from the subject tone's black, as without a ground.
pub(crate) fn body_tone_on(tone: Tone, top: f32, body: f32, ground: Option<f32>) -> Option<Tone> {
    let stops = stops_under(&tone, top, body)?;
    if stops < BODY_TRIGGER_STOPS {
        return None;
    }
    // On the ground, the black sits GROUND_TOE_MARGIN toe widths over the
    // ground's level, so that level develops under the toe (8-bit 0 in
    // every channel) rather than at its knee (8-bit 3): black = g + m t
    // (white - black), with white - black = (body - black) / BODY_TARGET,
    // solved.
    let mt = GROUND_TOE_MARGIN * super::TONE_TOE / BODY_TARGET;
    let black = ground
        .filter(|g| g.is_finite() && *g > tone.black)
        .map(|g| (g + mt * body) / (1.0 + mt))
        .filter(|b| *b < body)
        .unwrap_or(tone.black);
    let white = black + (body - black) / BODY_TARGET;
    // The top, placed under the new white, over the knee (ln), from the
    // black the photograph uses.
    let u = f64::from((top - black) / (body - black)).ln();
    let v = f64::from(SUBJECT_WHITE_TARGET / BODY_TARGET).ln();
    let b = solve_b(u, v)? as f32;
    Some(Tone {
        black,
        white,
        body: Some(super::BodyCurve {
            knee: BODY_TARGET,
            b,
            base_white: tone.white,
            base_black: tone.black,
        }),
        ..tone
    })
}

/// The background's luminance percentile the ground black is placed at
/// ([`measure_ground`]): high, so the ground's noise and its light gradient
/// go under the black too.
pub(crate) const GROUND_PCT: f64 = 99.5;
/// The ground black sits this many toe widths ([`super::TONE_TOE`], in the
/// placed range) over the ground's level ([`body_tone_on`]). At 2 the
/// ground's blue still rounded to 8-bit 1 over 70 to 82 % of the background
/// (MEASURED on the 2026-11-26 and 2026-11-28 wings); the owner asked for
/// the background pure black.
pub(crate) const GROUND_TOE_MARGIN: f32 = 3.0;
/// Side of a ground block, quads.
pub(crate) const GROUND_BLOCK: usize = 16;
/// A ground block's median luminance is at most this multiple of the
/// frame's 5th percentile of block medians (the background is the frame's
/// darkest population; its light gradient spans less than this).
const GROUND_DARK: f32 = 2.0;
/// A ground block is flat: its 95th percentile of luminance is at most this
/// multiple of its median (noise only, no edge or vein).
const GROUND_FLAT: f32 = 1.5;
/// The background is one connected region of ground blocks covering at
/// least this share of the frame. Dark flat patches inside a subject (the
/// ground seen through a wing's cells) are small and scattered; they are
/// not measured.
const GROUND_MIN_SHARE: f64 = 0.02;
/// The ground black is used only this many stops or more under the body.
pub(crate) const GROUND_UNDER_BODY_STOPS: f32 = 1.0;

/// What [`measure_ground`] found.
#[derive(Clone, Debug, PartialEq)]
pub(crate) struct Ground {
    /// The region's [`GROUND_PCT`]th percentile of luminance, linear.
    pub level: f32,
    /// Its median luminance, linear.
    pub median: f32,
    /// The region's share of the frame.
    pub share: f64,
}

/// The background: the largest 4-connected region of dark, flat blocks
/// ([`GROUND_DARK`], [`GROUND_FLAT`]) over the whole frame, independent of
/// the subject's outline (a stale outline holds ground and subject in some
/// mix). `lum(x, y)` is quad `(x, y)`'s developed linear luminance. `Err`
/// says why there is none.
pub(crate) fn measure_ground(
    qw: usize,
    qh: usize,
    lum: impl Fn(usize, usize) -> f32 + Sync,
) -> std::result::Result<Ground, String> {
    measure_ground_region(qw, qh, lum).map(|(g, _)| g)
}

/// [`measure_ground`] and its region: one flag per [`GROUND_BLOCK`]-quad
/// block, `qw / GROUND_BLOCK` blocks a row (the ground key, plan GT1,
/// measures its threshold there).
pub(crate) fn measure_ground_region(
    qw: usize,
    qh: usize,
    lum: impl Fn(usize, usize) -> f32 + Sync,
) -> std::result::Result<(Ground, Vec<bool>), String> {
    measure_ground_region_by(
        qw,
        qh,
        lum,
        strehl_edit::finish_switches::ground_region_robust(),
    )
}

/// [`measure_ground_region`] under an explicit rule: `robust` the
/// fix-finish-2026-12-09 region (on by default since 2026-12-09), else the
/// first rule (the largest connected dark flat region over a p5 floor).
fn measure_ground_region_by(
    qw: usize,
    qh: usize,
    lum: impl Fn(usize, usize) -> f32 + Sync,
    robust: bool,
) -> std::result::Result<(Ground, Vec<bool>), String> {
    let (bw, bh) = (qw / GROUND_BLOCK, qh / GROUND_BLOCK);
    if bw * bh < 64 {
        return Err("the frame is too small for ground blocks".into());
    }
    // Each block's median and 95th percentile.
    let stats: Vec<(f32, f32)> = (0..bw * bh)
        .into_par_iter()
        .map(|b| {
            let (bx, by) = (b % bw, b / bw);
            let mut v: Vec<f32> = Vec::with_capacity(GROUND_BLOCK * GROUND_BLOCK);
            for y in by * GROUND_BLOCK..(by + 1) * GROUND_BLOCK {
                for x in bx * GROUND_BLOCK..(bx + 1) * GROUND_BLOCK {
                    let l = lum(x, y);
                    if l.is_finite() {
                        v.push(l);
                    }
                }
            }
            if v.len() * 2 < GROUND_BLOCK * GROUND_BLOCK {
                return (f32::NAN, f32::NAN);
            }
            let m = percentile(&mut v, 50.0);
            (m, percentile(&mut v, 95.0))
        })
        .collect();
    let mut medians: Vec<f32> = stats
        .iter()
        .map(|s| s.0)
        .filter(|m| m.is_finite())
        .collect();
    if medians.len() < 64 {
        return Err("too few measurable blocks".into());
    }
    if robust {
        // fix-finish-2026-12-09: a floor over an under-black rim and a
        // ground in pockets (strehl_edit::robust_region).
        let (region, share) =
            strehl_edit::robust_region(&stats, bw, bh, GROUND_DARK, GROUND_FLAT, GROUND_MIN_SHARE)?;
        let mut v: Vec<f32> = (0..bw * bh)
            .into_par_iter()
            .filter(|&b| region[b])
            .flat_map_iter(|b| {
                let (bx, by) = (b % bw, b / bw);
                let lum = &lum;
                (by * GROUND_BLOCK..(by + 1) * GROUND_BLOCK).flat_map(move |y| {
                    (bx * GROUND_BLOCK..(bx + 1) * GROUND_BLOCK).map(move |x| lum(x, y))
                })
            })
            .filter(|l| l.is_finite())
            .collect();
        let level = percentile(&mut v, GROUND_PCT);
        let median = percentile(&mut v, 50.0);
        return Ok((
            Ground {
                level,
                median,
                share,
            },
            region,
        ));
    }
    let floor = percentile(&mut medians, 5.0);
    if floor <= 0.0 {
        return Err(format!(
            "the darkest blocks are at or under zero ({floor:.6})"
        ));
    }
    let candidate: Vec<bool> = stats
        .iter()
        .map(|&(m, p95)| m.is_finite() && m <= GROUND_DARK * floor && p95 <= GROUND_FLAT * m)
        .collect();
    // The largest 4-connected region of candidates.
    let mut label = vec![u32::MAX; bw * bh];
    let (mut best, mut best_len) = (u32::MAX, 0usize);
    let mut stack = Vec::new();
    let mut next = 0u32;
    for start in 0..bw * bh {
        if !candidate[start] || label[start] != u32::MAX {
            continue;
        }
        let mut len = 0usize;
        label[start] = next;
        stack.push(start);
        while let Some(i) = stack.pop() {
            len += 1;
            let (x, y) = (i % bw, i / bw);
            let mut visit = |j: usize| {
                if candidate[j] && label[j] == u32::MAX {
                    label[j] = next;
                    stack.push(j);
                }
            };
            if x > 0 {
                visit(i - 1);
            }
            if x + 1 < bw {
                visit(i + 1);
            }
            if y > 0 {
                visit(i - bw);
            }
            if y + 1 < bh {
                visit(i + bw);
            }
        }
        if len > best_len {
            (best, best_len) = (next, len);
        }
        next += 1;
    }
    let share = best_len as f64 / (bw * bh) as f64;
    if share < GROUND_MIN_SHARE {
        return Err(format!(
            "no background region: the largest dark flat region is {:.2} % of the frame (needs {:.0} %)",
            100.0 * share,
            100.0 * GROUND_MIN_SHARE
        ));
    }
    let mut v: Vec<f32> = (0..bw * bh)
        .into_par_iter()
        .filter(|&b| label[b] == best)
        .flat_map_iter(|b| {
            let (bx, by) = (b % bw, b / bw);
            let lum = &lum;
            (by * GROUND_BLOCK..(by + 1) * GROUND_BLOCK).flat_map(move |y| {
                (bx * GROUND_BLOCK..(bx + 1) * GROUND_BLOCK).map(move |x| lum(x, y))
            })
        })
        .filter(|l| l.is_finite())
        .collect();
    let level = percentile(&mut v, GROUND_PCT);
    let median = percentile(&mut v, 50.0);
    Ok((
        Ground {
            level,
            median,
            share,
        },
        label.iter().map(|&l| l == best).collect(),
    ))
}

/// Whether a camera-RGB triple (white-balanced, normalised, before the
/// matrix) has a colour at or near the sensor's saturation ceiling. In a
/// render with highlight fusion the ceiling is the base exposure's, not the
/// fused data's: a site the fusion replaced holds a real value above it,
/// and is set aside exactly where the base exposure would have pinned it.
/// Without this a fused render's tone found no highlight pinned, took the
/// glints as the diffuse top and placed white 3.6 stops too high (MEASURED
/// on the dragonfly of 2026-11-26, capture calibration spec 5.7 point 5).
/// Sites the fusion only blends (from 0.75 to 0.90 of the pin) hold values
/// the base exposure measured itself and are judged as in an unfused
/// render; setting them aside too placed white 16 % under the unfused
/// render's on the dragonfly.
pub(crate) fn near_pin(v: [f32; 3], render: Option<&strehl_core::color::Render>) -> bool {
    render.is_some_and(|r| {
        let c = r.unfused_ceiling().unwrap_or_else(|| r.ceiling());
        (0..3).any(|i| c[i].is_finite() && v[i] >= PIN_NEAR * c[i])
    })
}

/// `mask` dilated by `r` (square), on a `w x h` grid.
fn dilate(mask: &[bool], w: usize, h: usize, r: usize) -> Vec<bool> {
    if r == 0 {
        return mask.to_vec();
    }
    let rows: Vec<bool> = (0..h)
        .into_par_iter()
        .flat_map_iter(|y| {
            let row = &mask[y * w..(y + 1) * w];
            (0..w).map(move |x| row[x.saturating_sub(r)..(x + r + 1).min(w)].contains(&true))
        })
        .collect();
    (0..w * h)
        .into_par_iter()
        .map(|i| {
            let (x, y) = (i % w, i / w);
            (y.saturating_sub(r)..(y + r + 1).min(h)).any(|yy| rows[yy * w + x])
        })
        .collect()
}

#[derive(Clone, Debug)]
pub(crate) struct Subject {
    pub rings: Vec<Vec<[f32; 2]>>,
    /// Where it came from, for the log.
    pub source: String,
    /// The output's rectangle in the active area, normalised (x, y, width,
    /// height); the whole area unless the render crops.
    pub crop: [f64; 4],
    /// The body placement ([`BODY_ENV`]).
    pub body: BodyMode,
}

thread_local! {
    static SUBJECT: RefCell<Option<Subject>> = const { RefCell::new(None) };
}

/// Clears the subject when the render ends.
pub(crate) struct Active;

impl Drop for Active {
    fn drop(&mut self) {
        SUBJECT.with(|s| *s.borrow_mut() = None);
    }
}

/// The subject's rings from a JSON document: `strehl subject --json` output
/// or a `Subject` (`rings` at the top), or a capture manifest
/// (`plan.subject.rings`). `None` when it records none.
pub(crate) fn rings_from_json(v: &serde_json::Value) -> Result<Option<Vec<Vec<[f32; 2]>>>> {
    let rings = match v.get("rings") {
        Some(r) => r,
        None => match v.get("plan").and_then(|p| p.get("subject")) {
            Some(s) if !s.is_null() => s.get("rings").context("plan.subject has no rings")?,
            _ => return Ok(None),
        },
    };
    let rings: Vec<Vec<[f32; 2]>> =
        serde_json::from_value(rings.clone()).context("the subject's rings")?;
    if rings.is_empty() {
        return Ok(None);
    }
    ensure!(
        rings.len() <= 64,
        "a subject has at most 64 rings, not {}",
        rings.len()
    );
    for ring in &rings {
        ensure!(
            (3..=256).contains(&ring.len()),
            "a subject's ring has 3 to 256 points, not {}",
            ring.len()
        );
        ensure!(
            ring.iter()
                .flatten()
                .all(|v| v.is_finite() && (-0.001..=1.001).contains(v)),
            "a subject's points lie within the frame (0..1)"
        );
    }
    Ok(Some(rings))
}

/// Set this render's subject: [`ENV`] (a file, or `off`), else the capture
/// folder's `manifest.json` `plan.subject`. Says which on stderr. `None` when
/// there is none: the tone is the frame rule's, unchanged.
pub(crate) fn activate(dir: &Path) -> Result<Option<Active>> {
    let body = body_mode_from_env()?;
    let active = activate_subject(dir, body)?;
    if body != BodyMode::Off && active.is_none() {
        eprintln!(
            "tone body       : {BODY_ENV} is set but this render has no subject to measure; the tone is unchanged"
        );
    }
    Ok(active)
}

fn activate_subject(dir: &Path, body: BodyMode) -> Result<Option<Active>> {
    let given = match std::env::var(ENV) {
        Err(std::env::VarError::NotPresent) => None,
        Err(e) => return Err(e).context(ENV),
        Ok(v) if v.trim().is_empty() => None,
        Ok(v) => Some(v),
    };
    let (value, source) = match given.as_deref() {
        Some("off") => {
            eprintln!(
                "tone subject    : off ({ENV}=off / --subject off); white from the frame's 99.9th percentile"
            );
            return Ok(None);
        }
        Some(path) => {
            let text = std::fs::read_to_string(path)
                .with_context(|| format!("reading the subject {path}"))?;
            let v: serde_json::Value = serde_json::from_str(&text)
                .with_context(|| format!("parsing the subject {path}"))?;
            (v, format!("given ({path})"))
        }
        None => {
            let manifest = dir.join("manifest.json");
            let Ok(text) = std::fs::read_to_string(&manifest) else {
                return Ok(None);
            };
            let Ok(v) = serde_json::from_str::<serde_json::Value>(&text) else {
                return Ok(None);
            };
            // Fix round 2 of 2026-12-09: an outline left in the plan from
            // another framing is not this capture's subject (read here, not
            // through `subject_use`, for the examples that include this
            // file by path).
            let positions: Vec<f64> = v["focus_positions"]
                .as_array()
                .map(|a| a.iter().filter_map(serde_json::Value::as_f64).collect())
                .unwrap_or_default();
            if let Err(why) = strehl_core::subject::outline_fits_capture(
                v["plan"]["subject"]["reference_focus"].as_f64(),
                &positions,
                v["plan"]["start"].as_f64(),
                v["plan"]["end"].as_f64(),
            ) {
                eprintln!(
                    "tone subject    : the manifest's outline is not this capture's ({why}); white from the frame"
                );
                return Ok(None);
            }
            (v, "the capture's manifest (plan.subject)".to_string())
        }
    };
    let rings = match rings_from_json(&value) {
        Ok(Some(r)) => r,
        Ok(None) if given.is_some() => anyhow::bail!("{source} records no subject rings"),
        Ok(None) => return Ok(None),
        Err(e) if given.is_some() => return Err(e),
        Err(e) => {
            eprintln!(
                "tone subject    : the manifest's subject is unusable ({e:#}); white from the frame"
            );
            return Ok(None);
        }
    };
    eprintln!(
        "tone subject    : {} ring(s) from {source}; white will be placed on the subject's diffuse level",
        rings.len()
    );
    SUBJECT.with(|s| {
        *s.borrow_mut() = Some(Subject {
            rings,
            source,
            crop: [0.0, 0.0, 1.0, 1.0],
            body,
        })
    });
    Ok(Some(Active))
}

/// The output covers `rect` (x, y, width, height) of a `full` plane: map the
/// active-area outline into it. Nothing without a subject.
pub(crate) fn set_crop(full: (usize, usize), rect: (usize, usize, usize, usize)) {
    SUBJECT.with(|s| {
        if let Some(s) = s.borrow_mut().as_mut() {
            let (fw, fh) = (full.0.max(1) as f64, full.1.max(1) as f64);
            s.crop = [
                rect.0 as f64 / fw,
                rect.1 as f64 / fh,
                rect.2 as f64 / fw,
                rect.3 as f64 / fh,
            ];
        }
    });
}

/// Whether this render has a subject for its tone.
pub(crate) fn active() -> bool {
    SUBJECT.with(|s| s.borrow().is_some())
}

fn percentile(v: &mut [f32], pct: f64) -> f32 {
    let i = (((pct / 100.0) * (v.len() - 1) as f64).round() as usize).min(v.len() - 1);
    *v.select_nth_unstable_by(i, f32::total_cmp).1
}

/// What [`measure`] found.
#[derive(Clone, Debug, PartialEq)]
pub(crate) struct Diffuse {
    /// Subject quads, and their share of the frame.
    pub quads: usize,
    pub share: f64,
    /// Subject quads set aside as highlights, all told and as pinned (or
    /// next to a pinned quad).
    pub highlights: usize,
    pub pinned: usize,
    /// The ceiling pinned was judged at ([`Pins`]; 0: the base's), and the
    /// subject quads at or over [`PIN_NEAR`] of each ceiling (not grown).
    pub pin_level: usize,
    pub clipped: Vec<usize>,
    /// The diffuse top: the kept samples' [`SUBJECT_PCT`]th percentile of the
    /// brightest colour, developed linear.
    pub top: f32,
    /// The subject's median luminance (BT.709), developed linear.
    pub median_luminance: f32,
    /// The body: the kept samples' median brightest colour, developed
    /// linear; measured only for the body placement ([`BODY_ENV`]).
    pub body: Option<f32>,
}

/// Measure the subject's diffuse top on a `qw x qh` quad grid; `quad(x, y)`
/// is the quad's developed linear triple and whether it is pinned
/// ([`near_pin`]); `inside` the subject's quads.
#[cfg(test)]
pub(crate) fn measure(
    qw: usize,
    qh: usize,
    inside: &[bool],
    quad: impl Fn(usize, usize) -> ([f32; 3], bool) + Sync,
) -> Option<Diffuse> {
    measure_with(
        qw,
        qh,
        inside,
        |x, y| {
            let (v, p) = quad(x, y);
            (v, u8::from(p))
        },
        false,
        1,
    )
}

/// [`measure`], and the body ([`Diffuse::body`]) when `body`. `quad` gives
/// each quad's pinned bits ([`Pins::bits`]) over `levels` ceilings: pinned is
/// judged at the first at or over which at most [`PIN_SHARE_LIMIT`] of the
/// subject's quads lie, else the last.
pub(crate) fn measure_with(
    qw: usize,
    qh: usize,
    inside: &[bool],
    quad: impl Fn(usize, usize) -> ([f32; 3], u8) + Sync,
    body: bool,
    levels: usize,
) -> Option<Diffuse> {
    assert_eq!(inside.len(), qw * qh);
    let quads = inside.iter().filter(|v| **v).count();
    if quads < MIN_QUADS {
        return None;
    }
    // Brightest colour and luminance of every subject quad (NaN outside),
    // and the pinned quads anywhere within reach of the subject.
    let near: Vec<bool> = dilate(inside, qw, qh, PIN_REACH);
    let ((bright, lum), pin_bits): ((Vec<f32>, Vec<f32>), Vec<u8>) = (0..qw * qh)
        .into_par_iter()
        .map(|i| {
            if !near[i] {
                return ((f32::NAN, f32::NAN), 0);
            }
            let (v, pin) = quad(i % qw, i / qw);
            if !inside[i] {
                return ((f32::NAN, f32::NAN), pin);
            }
            (
                (
                    v[0].max(v[1]).max(v[2]),
                    0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2],
                ),
                pin,
            )
        })
        .unzip();
    let clipped: Vec<usize> = (0..levels.max(1))
        .map(|j| {
            (0..qw * qh)
                .filter(|&i| inside[i] && pin_bits[i] >> j & 1 == 1)
                .count()
        })
        .collect();
    let pin_level = clipped
        .iter()
        .position(|&n| n as f64 <= PIN_SHARE_LIMIT * quads as f64)
        .unwrap_or(clipped.len() - 1);
    let at: Vec<bool> = pin_bits.iter().map(|b| b >> pin_level & 1 == 1).collect();
    let pinned = dilate(&at, qw, qh, PIN_REACH);
    // Each block's diffuse level.
    let (bw, bh) = (qw.div_ceil(BLOCK), qh.div_ceil(BLOCK));
    let level: Vec<f32> = (0..bw * bh)
        .into_par_iter()
        .map(|b| {
            let (bx, by) = (b % bw, b / bw);
            let mut v: Vec<f32> = Vec::with_capacity(BLOCK * BLOCK);
            for y in by * BLOCK..((by + 1) * BLOCK).min(qh) {
                for x in bx * BLOCK..((bx + 1) * BLOCK).min(qw) {
                    let m = bright[y * qw + x];
                    if !m.is_nan() {
                        v.push(m);
                    }
                }
            }
            if v.len() * 4 < BLOCK * BLOCK {
                f32::NAN
            } else {
                percentile(&mut v, BLOCK_PCT)
            }
        })
        .collect();
    // The largest level in the 3 x 3 blocks around each block.
    let local: Vec<f32> = (0..bw * bh)
        .into_par_iter()
        .map(|b| {
            let (bx, by) = (b % bw, b / bw);
            let mut best = f32::NAN;
            for y in by.saturating_sub(1)..(by + 2).min(bh) {
                for x in bx.saturating_sub(1)..(bx + 2).min(bw) {
                    let l = level[y * bw + x];
                    if !l.is_nan() && (best.is_nan() || l > best) {
                        best = l;
                    }
                }
            }
            best
        })
        .collect();
    let mut kept: Vec<f32> = Vec::with_capacity(quads);
    let (mut highlights, mut pinned_count) = (0usize, 0usize);
    for (i, &m) in bright.iter().enumerate() {
        if m.is_nan() {
            continue;
        }
        let l = local[(i / qw / BLOCK) * bw + (i % qw) / BLOCK];
        if pinned[i] {
            highlights += 1;
            pinned_count += 1;
        } else if !l.is_nan() && m > HIGHLIGHT_RATIO * l.max(0.0) {
            highlights += 1;
        } else {
            kept.push(m);
        }
    }
    if kept.len() < MIN_QUADS {
        return None;
    }
    let top = percentile(&mut kept, SUBJECT_PCT);
    // After the top's selection `kept` is only partitioned, and a second
    // order statistic over it is still exact.
    let body = body.then(|| percentile(&mut kept, 50.0));
    let mut l: Vec<f32> = lum.into_iter().filter(|v| !v.is_nan()).collect();
    let median_luminance = percentile(&mut l, 50.0);
    Some(Diffuse {
        quads,
        share: quads as f64 / (qw * qh) as f64,
        highlights,
        pinned: pinned_count,
        pin_level,
        clipped,
        top,
        median_luminance,
        body,
    })
}

/// The subject's quads on a `qw x qh` quad grid covering the crop.
fn raster(s: &Subject, qw: usize, qh: usize) -> Vec<bool> {
    let [x0, y0, w, h] = s.crop;
    let rings: Vec<Vec<[f32; 2]>> = s
        .rings
        .iter()
        .map(|r| {
            r.iter()
                .map(|p| {
                    [
                        ((f64::from(p[0]) - x0) / w) as f32,
                        ((f64::from(p[1]) - y0) / h) as f32,
                    ]
                })
                .collect()
        })
        .collect();
    strehl_core::subject::rasterize(&rings, qw, qh, [1.0 / qw as f64, 1.0 / qh as f64])
}

/// `tone` with white on the subject's diffuse level and the shoulder, when
/// this render has a subject; else `tone` unchanged. `quad(x, y)` is the
/// developed linear triple of quad `(x, y)` of the `qw x qh` grid the tone
/// was measured on, and its pinned bits over `pins` ([`Pins::bits`]).
pub(crate) fn place(
    tone: Tone,
    qw: usize,
    qh: usize,
    pins: &Pins,
    quad: impl Fn(usize, usize) -> ([f32; 3], u8) + Sync,
) -> Tone {
    let Some(subject) = SUBJECT.with(|s| s.borrow().clone()) else {
        return tone;
    };
    let inside = raster(&subject, qw, qh);
    let wants_body = subject.body != BodyMode::Off;
    let Some(d) = measure_with(qw, qh, &inside, &quad, wants_body, pins.levels()) else {
        eprintln!(
            "tone subject    : too few subject samples inside the outline from {}; white from the frame's 99.9th percentile",
            subject.source
        );
        return tone;
    };
    let placed = placed_tone(tone, d.top);
    let at = |t: &Tone, l: f32| (l - t.black) / (t.white - t.black);
    if pins.levels() > 1 {
        let share = |n: &usize| format!("{:.3} %", 100.0 * *n as f64 / d.quads as f64);
        eprintln!(
            "tone subject    : the subject's quads at {PIN_NEAR} of the fused data's ceilings \
             (x{}): {}; pinned judged at x{:.2}, the first at which at most {:.1} % lie \
             (unset {PIN_ENV} keeps the base's)",
            pins.steps
                .iter()
                .map(|k| format!("{k:.2}"))
                .collect::<Vec<_>>()
                .join(", x"),
            d.clipped.iter().map(share).collect::<Vec<_>>().join(", "),
            pins.step(d.pin_level),
            100.0 * PIN_SHARE_LIMIT,
        );
    }
    eprintln!(
        "tone subject    : subject {:.1} % of the frame ({} quads, from {}); {:.3} % of it set aside as \
         highlights ({:.3} % pinned: a colour at {PIN_NEAR} of saturation or within {PIN_REACH} quads \
         of one; the rest brighter than {HIGHLIGHT_RATIO} x the local diffuse level, the \
         {BLOCK_PCT}th percentile of {BLOCK}-quad blocks, 3 x 3 around); diffuse top \
         (p{SUBJECT_PCT} of the brightest colour) {:.5} -> {SUBJECT_WHITE_TARGET}; white {:.5} -> \
         {:.5} ({:+.2} stops); subject median luminance {:.5}, placed {:.3} -> {:.3}; shoulder from \
         {SHOULDER_KNEE}",
        100.0 * d.share,
        d.quads,
        subject.source,
        100.0 * d.highlights as f64 / d.quads as f64,
        100.0 * d.pinned as f64 / d.quads as f64,
        d.top,
        tone.white,
        placed.white,
        -((placed.white - placed.black) / (tone.white - tone.black)).log2(),
        d.median_luminance,
        at(&tone, d.median_luminance),
        at(&placed, d.median_luminance),
    );
    match d.body {
        Some(body) if wants_body => {
            let ground = || {
                measure_ground(qw, qh, |x, y| {
                    let v = quad(x, y).0;
                    0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]
                })
            };
            place_body(placed, d.top, body, ground)
        }
        _ => placed,
    }
}

/// The ground black [`body_tone_on`] uses, said on stderr: the ground's
/// level when there is a background at least [`GROUND_UNDER_BODY_STOPS`]
/// under the body.
fn ground_black(ground: &std::result::Result<Ground, String>, body: f32) -> Option<f32> {
    match ground {
        Err(why) => {
            eprintln!("tone ground     : not used: {why}; black stays the frame's");
            None
        }
        Ok(g) if g.level <= 0.0 || body / g.level < GROUND_UNDER_BODY_STOPS.exp2() => {
            eprintln!(
                "tone ground     : not used: the background's p{GROUND_PCT} {:.5} is under {GROUND_UNDER_BODY_STOPS} \
                 stop(s) below the body {body:.5}; black stays the frame's",
                g.level
            );
            None
        }
        Ok(g) => {
            eprintln!(
                "tone ground     : background {:.1} % of the frame (the largest region of dark flat \
                 {GROUND_BLOCK}-quad blocks), median luminance {:.5}, p{GROUND_PCT} {:.5} ({:.2} stops \
                 under the body): black placed {GROUND_TOE_MARGIN} toe widths over it, so the \
                 background develops black",
                100.0 * g.share,
                g.median,
                g.level,
                (body / g.level).log2()
            );
            Some(g.level)
        }
    }
}

/// [`body_tone_on`] on the subject tone, said on stderr either way.
fn place_body(
    placed: Tone,
    top: f32,
    body: f32,
    ground: impl FnOnce() -> std::result::Result<Ground, String>,
) -> Tone {
    let at = |t: &Tone, l: f32| (l - t.black) / (t.white - t.black);
    let stops = stops_under(&placed, top, body);
    let head = format!(
        "tone body       : body (median brightest colour of the kept subject samples) {body:.5} \
         linear, placed {:.4} under the subject tone; diffuse top {top:.5}; {}",
        at(&placed, body),
        match stops {
            Some(s) => format!("{s:.2} stops under the top (trigger {BODY_TRIGGER_STOPS})"),
            None => "at or under the black point".to_string(),
        }
    );
    if stops.is_none_or(|s| s < BODY_TRIGGER_STOPS) {
        eprintln!("{head}; not placed: the tone is the subject tone, unchanged");
        return placed;
    }
    let Some(t) = body_tone_on(placed, top, body, ground_black(&ground(), body)) else {
        eprintln!("{head}; not placed: the tone is the subject tone, unchanged");
        return placed;
    };
    let c = t.body.expect("body_tone sets the curve");
    let p_top = at(&t, top);
    eprintln!(
        "{head}; white {:.5} -> {:.5} ({:+.2} stops); body -> {:.4}; top {p_top:.3} -> {:.4} by \
         the curve (b {:.5}; log-slope there {:.3}), {:.4} after the shoulder from {SHOULDER_KNEE}",
        placed.white,
        t.white,
        -((t.white - t.black) / (placed.white - placed.black)).log2(),
        at(&t, body),
        c.map(p_top),
        c.b,
        1.0 / (1.0 + c.b * (p_top / c.knee).ln()),
        strehl_edit::highlight_shoulder([c.map(p_top); 3], SHOULDER_KNEE)[0],
    );
    t
}

/// `tone` with the diffuse top `top` placed at [`SUBJECT_WHITE_TARGET`] (from
/// the same effective black, as the frame rule does) and the shoulder on.
pub(crate) fn placed_tone(tone: Tone, top: f32) -> Tone {
    Tone {
        white: tone.black + (top - tone.black).max(1e-4) / SUBJECT_WHITE_TARGET,
        shoulder: Some(SHOULDER_KNEE),
        ..tone
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// A body of level 0.2 with texture to 0.3 and sparse glints at 20 x:
    /// the glints are set aside and the diffuse top is the body's.
    #[test]
    fn glints_are_set_aside_and_the_body_sets_white() {
        let (qw, qh) = (400usize, 300usize);
        let inside: Vec<bool> = (0..qw * qh)
            .map(|i| {
                let (x, y) = ((i % qw) as f64, (i / qw) as f64);
                ((x - 200.0) / 150.0).powi(2) + ((y - 150.0) / 110.0).powi(2) < 1.0
            })
            .collect();
        let body = |x: usize, y: usize| -> [f32; 3] {
            if (x * 7 + y * 13).is_multiple_of(997) {
                return [6.0, 5.0, 4.0];
            }
            let t = 0.2 + 0.1 * (((x * 31 + y * 17) % 100) as f32 / 100.0);
            [t * 0.8, t, t * 0.6]
        };
        let d = measure(qw, qh, &inside, |x, y| (body(x, y), false)).expect("a subject");
        assert!(d.highlights > 0 && d.pinned == 0);
        assert!(d.top <= 0.3 && d.top > 0.29, "{}", d.top);
        // Without the outline's set-aside the glints would set it.
        let mut all: Vec<f32> = (0..qw * qh)
            .filter(|&i| inside[i])
            .map(|i| {
                let v = body(i % qw, i / qw);
                v[0].max(v[1]).max(v[2])
            })
            .collect();
        assert!(percentile(&mut all, SUBJECT_PCT) > 1.0);
        // A broad pinned sheen (a band 30 quads tall, 2 % of the subject or
        // more) is too large for the local rule; pinned, it is set aside
        // with a rim of PIN_REACH quads (its blended edge, below the pin).
        let sheen = |y: usize| (140..170).contains(&y);
        let rim = |y: usize| (140 - PIN_REACH..170 + PIN_REACH).contains(&y);
        let with_sheen = |x: usize, y: usize| -> ([f32; 3], bool) {
            if sheen(y) {
                ([1.0; 3], true)
            } else if rim(y) {
                ([0.7; 3], false)
            } else {
                (body(x, y), false)
            }
        };
        let s = measure(qw, qh, &inside, with_sheen).expect("a subject");
        assert!(s.top <= 0.3, "{}", s.top);
        assert!(s.pinned > 0);
        // Unmarked, the same sheen sets the diffuse top.
        let unmarked = measure(qw, qh, &inside, |x, y| (with_sheen(x, y).0, false)).unwrap();
        assert!(unmarked.top >= 0.7, "{}", unmarked.top);
        let base = Tone {
            black: 0.001,
            white: 6.0,
            contrast: 0.55,
            shoulder: None,
            body: None,
        };
        let t = placed_tone(base, d.top);
        assert!(((d.top - t.black) / (t.white - t.black) - SUBJECT_WHITE_TARGET).abs() < 1e-6);
        assert_eq!(t.shoulder, Some(SHOULDER_KNEE));
    }

    /// The frame tone of the 2026-11-28 wing, about (black 0.0004, white
    /// 2.60), and a subject tone placed on a diffuse top of 0.78.
    fn wing_tone() -> (Tone, f32) {
        let frame = Tone {
            black: 0.0004,
            white: 2.60,
            contrast: 0.55,
            shoulder: None,
            body: None,
        };
        (placed_tone(frame, 0.78), 0.78)
    }

    /// The curve: identity at and below the knee, slope one there, the
    /// diffuse top on SUBJECT_WHITE_TARGET, strictly increasing, the
    /// log-slope falling, chromaticity kept.
    #[test]
    fn the_body_curve_keeps_its_fixed_points_and_rises() {
        let (placed, top) = wing_tone();
        let body = 0.003f32;
        let t = body_tone(placed, top, body).expect("8.2 stops under: placed");
        let c = t.body.expect("a curve");
        assert_eq!(c.knee, BODY_TARGET);
        assert_eq!(c.base_white, placed.white);
        let at = |l: f32| (l - t.black) / (t.white - t.black);
        // The body lands on the knee, the curve's fixed point.
        assert!((at(body) - BODY_TARGET).abs() < 1e-6, "{}", at(body));
        assert_eq!(c.map(BODY_TARGET), BODY_TARGET);
        // Below the knee: the identity, exactly.
        for m in [-0.1f32, 0.0, 1e-4, 0.01, 0.05, BODY_TARGET] {
            assert_eq!(c.map(m).to_bits(), m.to_bits(), "{m}");
            assert_eq!(c.apply([m, m * 0.5, m * 0.25]), [m, m * 0.5, m * 0.25]);
        }
        // The diffuse top lands where the subject tone put it.
        let p_top = at(top);
        assert!(p_top > 1.0, "{p_top}");
        assert!(
            (c.map(p_top) - SUBJECT_WHITE_TARGET).abs() < 1e-4,
            "{}",
            c.map(p_top)
        );
        // ... and below white after the shoulder.
        assert!(strehl_edit::highlight_shoulder([c.map(p_top); 3], SHOULDER_KNEE)[0] < 1.0);
        // Slope one at the knee (continuous in value and slope).
        let h = 1e-4 * BODY_TARGET;
        let slope = (c.map(BODY_TARGET + h) - BODY_TARGET) / h;
        assert!((slope - 1.0).abs() < 2e-3, "{slope}");
        // Strictly increasing, log-slope falling, from the knee to 100 x the top.
        let (mut m, mut last, mut last_slope) = (BODY_TARGET * 1.01, BODY_TARGET, f32::INFINITY);
        while m < 100.0 * p_top {
            let v = c.map(m);
            assert!(v > last, "not increasing at {m}: {v} after {last}");
            let s = (c.map(m * 1.01) / v).ln() / 1.01f32.ln();
            assert!(
                s > 0.0 && s <= last_slope + 1e-3,
                "log-slope at {m}: {s} after {last_slope}"
            );
            (last, last_slope) = (v, s);
            m *= 1.01;
        }
        // Chromaticity kept above the knee.
        let v = c.apply([2.0, 4.0, 1.0]);
        assert!((v[0] / v[1] - 0.5).abs() < 1e-6 && (v[2] / v[1] - 0.25).abs() < 1e-6);
        assert!((v[1] - c.map(4.0)).abs() < 1e-6);
    }

    /// The trigger: five stops or more under the top places the body; just
    /// under five, or a body at the black point, leaves the subject tone
    /// exactly as it was.
    #[test]
    fn the_body_is_placed_from_five_stops_under_and_not_before() {
        let (placed, top) = wing_tone();
        let body_at = |stops: f32| placed.black + (top - placed.black) / stops.exp2();
        let five = body_tone(placed, top, body_at(5.0)).expect("five stops: placed");
        assert!(five.white < placed.white);
        // At the trigger the body is lifted one stop (5 under -> 4 under).
        let lift = ((placed.white - placed.black) / (five.white - five.black)).log2();
        assert!((lift - 1.0).abs() < 1e-3, "{lift}");
        assert!(body_tone(placed, top, body_at(5.05)).is_some());
        // The failing input: 4.9 stops under.
        assert_eq!(body_tone(placed, top, body_at(4.9)), None);
        // ... and the ground is not even measured.
        assert_eq!(
            place_body(placed, top, body_at(4.9), || panic!(
                "the ground measured under the trigger"
            )),
            placed
        );
        assert_eq!(body_tone(placed, top, body_at(1.0)), None);
        // A body at or under the black point is not placed (it is not a body).
        assert_eq!(body_tone(placed, top, placed.black), None);
        assert_eq!(body_tone(placed, top, 0.0), None);
        assert_eq!(
            stops_under(&placed, top, body_at(6.0)).map(|s| (s * 100.0).round()),
            Some(600.0)
        );
    }

    /// The root of ln(1 + b u) / b = v, and the refusals outside 0 < v < u.
    #[test]
    fn the_compression_is_solved() {
        for (u, v) in [(6.0f64, 2.77), (3.5, 2.77), (20.0, 0.5), (2.78, 2.77)] {
            let b = solve_b(u, v).expect("a root");
            assert!(((b * u).ln_1p() / b - v).abs() < 1e-9, "{u} {v} {b}");
        }
        assert_eq!(solve_b(2.0, 2.0), None);
        assert_eq!(solve_b(2.0, 3.0), None);
        assert_eq!(solve_b(2.0, 0.0), None);
        assert_eq!(solve_b(f64::NAN, 1.0), None);
    }

    /// Through the development: a neutral body sample lands on the target
    /// and the diffuse top on the shoulder of SUBJECT_WHITE_TARGET, as
    /// displayed; without the curve the same tone develops as before.
    #[test]
    fn the_body_placement_reaches_the_pixels() {
        let (placed, top) = wing_tone();
        let body = 0.003f32;
        let t = body_tone(placed, top, body).unwrap();
        let dev = |tone: Tone| super::super::Develop {
            gamut_knee: None,
            matrix: None,
            srgb: true,
            tone: Some(tone),
            wants_tone: true,
            exposure_gain: 1.0,
        };
        let shown = |lin: f32, contrast: f32| {
            super::super::s_curve(strehl_core::color::srgb_encode(lin), contrast) * u16::MAX as f32
        };
        let got = super::super::develop_pixel([body; 3], &dev(t))[1] as f32;
        let want = shown(BODY_TARGET, t.contrast);
        assert!((got - want).abs() < 0.01 * want, "body {got} want {want}");
        let got = super::super::develop_pixel([top; 3], &dev(t))[1] as f32;
        let k = strehl_edit::highlight_shoulder([SUBJECT_WHITE_TARGET; 3], SHOULDER_KNEE)[0];
        let want = shown(k, t.contrast);
        assert!((got - want).abs() < 0.002 * want, "top {got} want {want}");
        // The subject tone without the curve: the top at the same place, the
        // body where it was (far under the target).
        let got = super::super::develop_pixel([top; 3], &dev(placed))[1] as f32;
        assert!(
            (got - want).abs() < 0.002 * want,
            "unplaced top {got} want {want}"
        );
        let under = super::super::develop_pixel([body; 3], &dev(placed))[1] as f32;
        assert!(under < 0.5 * shown(BODY_TARGET, t.contrast), "{under}");
    }

    /// A deterministic jitter in [-1, 1) for synthetic frames.
    fn jitter(x: usize, y: usize) -> f32 {
        let h = (x as u64).wrapping_mul(0x9E37_79B9_7F4A_7C15)
            ^ (y as u64).wrapping_mul(0xC2B2_AE3D_27D4_EB4F);
        let h = (h ^ (h >> 29)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        ((h >> 40) as f32 / (1u64 << 24) as f32) * 2.0 - 1.0
    }

    /// A wing over black ground, as on 2026-11-28: a background band (the
    /// top third) at about 0.0009 with an 18 % light gradient across it, and
    /// a textured subject holding isolated flat cells at the ground's own
    /// level (the ground seen through the membrane). `band` false: subject
    /// everywhere, no background.
    fn ground_frame(band: bool) -> impl Fn(usize, usize) -> f32 + Sync {
        move |x, y| {
            if band && y < 80 {
                return 0.0009 * (1.0 + 0.18 * x as f32 / 320.0) * (1.0 + 0.08 * jitter(x, y));
            }
            let (bx, by) = (x / 16, y / 16);
            if by >= 6 && by % 2 == 0 && bx % 2 == 0 {
                // A cell: flat, at the ground's level, touching nothing.
                return 0.0009 * (1.0 + 0.08 * jitter(x, y));
            }
            // Membrane with a vein every 8th column.
            if x % 8 == 0 {
                0.02
            } else {
                0.004 * (1.0 + 0.3 * jitter(x, y))
            }
        }
    }

    /// The first rule's ground (`STREHL_GROUND_REGION=off`).
    fn first_rule(
        qw: usize,
        qh: usize,
        lum: impl Fn(usize, usize) -> f32 + Sync,
    ) -> std::result::Result<Ground, String> {
        measure_ground_region_by(qw, qh, lum, false).map(|(g, _)| g)
    }

    /// The background is the large connected dark flat region: the band, at
    /// its p99.5 with the gradient under it, not the cells. Without a
    /// background (the failing input) nothing is found. The first rule,
    /// pinned: the default since 2026-12-09 is the robust region
    /// ([`the_robust_region_also_takes_isolated_cells_at_the_grounds_level`]).
    #[test]
    fn the_ground_is_the_background_and_not_the_cells() {
        let lum = ground_frame(true);
        let g = first_rule(320, 240, &lum).expect("a background");
        // The band is 5 of 15 block rows; the cells are not joined to it.
        assert!((g.share - 100.0 / 300.0).abs() < 1e-9, "{}", g.share);
        let mut band: Vec<f32> = (0..80)
            .flat_map(|y| (0..320).map(move |x| (x, y)))
            .map(|(x, y)| lum(x, y))
            .collect();
        let want = percentile(&mut band, GROUND_PCT);
        assert_eq!(g.level, want);
        // Over the brightest end of the gradient's median, under the cells' membrane.
        assert!(
            g.level > 0.0009 * 1.18 && g.level < 0.004 * 0.5,
            "{}",
            g.level
        );
        // Cells only: the largest dark flat region is one block.
        let why = first_rule(320, 240, ground_frame(false)).expect_err("no background");
        assert!(why.contains("no background region"), "{why}");
        // A frame too small for blocks.
        assert!(first_rule(64, 64, &lum).is_err());
    }

    /// The robust region (the default since 2026-12-09) is the union of
    /// ground pockets, so isolated cells as dark and flat as the ground join
    /// it: here the 50 single-block cells with the 100-block band, half the
    /// frame. This is the review lane's phase-2 caveat (faint subject light
    /// beside keyed ground goes to black; experiments/fixes-2026-12-09,
    /// review.md), recorded rather than hidden; a later change may keep the
    /// key off pockets not connected to the measured region.
    #[test]
    fn the_robust_region_also_takes_isolated_cells_at_the_grounds_level() {
        let lum = ground_frame(true);
        let (g, region) = measure_ground_region_by(320, 240, &lum, true).expect("a background");
        assert!((g.share - 150.0 / 300.0).abs() < 1e-9, "{}", g.share);
        assert_eq!(region.iter().filter(|&&r| r).count(), 150);
        // Cells only: the robust rule needs one pocket of at least 4 %.
        assert!(measure_ground_region_by(320, 240, ground_frame(false), true).is_err());
    }

    /// With a ground the black moves over it: the background develops to
    /// 8-bit 0 (its p99.5 to 1 at most), the body still lands on the target
    /// and the top on SUBJECT_WHITE_TARGET; the master keeps the subject
    /// tone's black and white. A ground at or over the body is ignored.
    #[test]
    fn the_ground_black_develops_the_background_black() {
        let (placed, top) = wing_tone();
        let (body, g) = (0.003f32, 0.0012f32);
        let t = body_tone_on(placed, top, body, Some(g)).expect("placed");
        let c = t.body.expect("a curve");
        assert!(t.black > g && t.black < body, "{}", t.black);
        assert_eq!((c.base_black, c.base_white), (placed.black, placed.white));
        let at = |l: f32| (l - t.black) / (t.white - t.black);
        assert!((at(body) - BODY_TARGET).abs() < 1e-6, "{}", at(body));
        assert!((c.map(at(top)) - SUBJECT_WHITE_TARGET).abs() < 1e-4);
        // The ground's level sits GROUND_TOE_MARGIN toe widths under black.
        assert!(
            (at(g) + GROUND_TOE_MARGIN * super::super::TONE_TOE).abs() < 1e-6,
            "{}",
            at(g)
        );
        let dev = super::super::Develop {
            gamut_knee: None,
            matrix: None,
            srgb: true,
            tone: Some(t),
            wants_tone: true,
            exposure_gain: 1.0,
        };
        let eight = |l: f32| (super::super::develop_pixel([l; 3], &dev)[1] as f32 / 257.0).round();
        assert!(eight(g) <= 1.0, "ground p99.5 at 8-bit {}", eight(g));
        assert_eq!(eight(0.0009), 0.0, "ground median");
        assert_eq!(eight(0.0009 * 1.18), 0.0, "the gradient's bright end");
        // Without the ground the same median shows grey.
        let lifted = super::super::Develop {
            tone: body_tone(placed, top, body),
            ..dev
        };
        assert!(super::super::develop_pixel([0.0009; 3], &lifted)[1] as f32 / 257.0 >= 5.0);
        // A ground at or over the body, or under the tone's black, is not used.
        assert_eq!(
            body_tone_on(placed, top, body, Some(body)),
            body_tone(placed, top, body)
        );
        assert_eq!(
            body_tone_on(placed, top, body, Some(placed.black * 0.5)),
            body_tone(placed, top, body)
        );
        assert_eq!(
            body_tone_on(placed, top, body, Some(f32::NAN)),
            body_tone(placed, top, body)
        );
    }

    /// Fix round 2 (E1): the same scene under a base four times longer that
    /// pins over half the body, fused from a 4x and a 64x rung, sets the
    /// same diffuse top (in scene terms) as under the shorter base with a
    /// 16x rung: the pinned test steps to the rung that holds the body.
    /// Control: judged at the longer base's ceiling alone (before the fix),
    /// the top falls (white moves up, the picture renders brighter).
    #[test]
    fn a_base_that_clips_the_body_is_judged_at_the_next_ceiling() {
        let (qw, qh) = (400usize, 300usize);
        let inside: Vec<bool> = (0..qw * qh)
            .map(|i| {
                let (x, y) = ((i % qw) as f64, (i / qw) as f64);
                ((x - 200.0) / 150.0).powi(2) + ((y - 150.0) / 110.0).powi(2) < 1.0
            })
            .collect();
        // Scene radiance in the short base's units (its pin at 1): a body
        // rising from 0.05 to 0.62 left to right with a fine texture, and
        // sparse glints at 6.
        let scene = |x: usize, y: usize| -> [f32; 3] {
            if (x * 7 + y * 13).is_multiple_of(997) {
                return [6.0, 5.0, 4.0];
            }
            let t = 0.05
                + 0.55 * (x as f32 / qw as f32)
                + 0.02 * (((x * 31 + y * 17) % 100) as f32 / 100.0);
            [t * 0.8, t, t * 0.6]
        };
        let ceiling = [1.0f32; 3];
        let run = |gain: f32, pins: &Pins| {
            measure_with(
                qw,
                qh,
                &inside,
                |x, y| {
                    let v = scene(x, y).map(|c| c * gain);
                    (v, pins.bits(v))
                },
                false,
                pins.levels(),
            )
            .unwrap()
        };
        let a = run(1.0, &Pins::with(ceiling, &[1.0, 16.0]));
        let b = run(4.0, &Pins::with(ceiling, &[1.0, 4.0, 64.0]));
        let b_base = run(4.0, &Pins::with(ceiling, &[1.0]));
        assert_eq!(a.pin_level, 0);
        assert!(a.clipped[0] > 0 && a.clipped[0] * 50 < a.quads, "{a:?}");
        assert!(a.pinned > a.clipped[0] && a.highlights >= a.pinned, "{a:?}");
        assert!(b.clipped[0] as f64 > 0.4 * b.quads as f64, "{b:?}");
        assert_eq!(b.pin_level, 1, "{b:?}");
        assert_eq!((b.pinned, b.highlights), (a.pinned, a.highlights));
        assert_eq!(b.top, 4.0 * a.top, "{} {}", b.top, a.top);
        // Before the fix: over half the body set aside, a lower top.
        assert_eq!(b_base.pin_level, 0);
        assert!(
            b_base.clipped[0] == b.clipped[0] && b_base.top < 0.5 * b.top,
            "{b_base:?}"
        );
        // A base that pins under the limit stays the judge, bit for bit.
        let a1 = run(1.0, &Pins::with(ceiling, &[1.0]));
        assert_eq!(
            a1,
            Diffuse {
                clipped: vec![a.clipped[0]],
                ..a
            }
        );
    }

    /// The pinned bits step with the ceilings and stop at the first unpinned.
    #[test]
    fn the_pinned_bits_count_the_ceilings_a_triple_reaches() {
        let pins = Pins::with([1.0, 2.0, f32::INFINITY], &[1.0, 4.0, 64.0]);
        assert_eq!(pins.bits([0.94, 1.0, 1e9]), 0);
        assert_eq!(pins.bits([0.95, 0.0, 0.0]), 0b001);
        assert_eq!(pins.bits([0.0, 1.95, 0.0]), 0b001);
        assert_eq!(pins.bits([3.85, 0.0, 0.0]), 0b011);
        assert_eq!(pins.bits([61.0, 0.0, 0.0]), 0b111);
        let none = Pins {
            ceiling: None,
            steps: vec![1.0],
        };
        assert_eq!(none.bits([1e9; 3]), 0);
    }

    /// The switch's values; the body is measured only when asked, and is the
    /// kept samples' median (glints set aside).
    #[test]
    fn the_switch_parses_and_the_body_is_measured_only_when_asked() {
        assert_eq!(body_mode("").unwrap(), BodyMode::Off);
        assert_eq!(body_mode("off").unwrap(), BodyMode::Off);
        assert_eq!(body_mode(" on ").unwrap(), BodyMode::Global);
        assert!(body_mode("local").is_err() && body_mode("1").is_err());
        let (qw, qh) = (200usize, 200usize);
        let inside = vec![true; qw * qh];
        // Half the samples at 0.01, half at 0.03, one in 50 a glint at 9.
        let quad = |x: usize, y: usize| -> ([f32; 3], bool) {
            if (x + 3 * y).is_multiple_of(50) {
                ([9.0; 3], false)
            } else if x < qw / 2 {
                ([0.01; 3], false)
            } else {
                ([0.03; 3], false)
            }
        };
        let off = measure(qw, qh, &inside, quad).unwrap();
        assert_eq!(off.body, None);
        let on = measure_with(
            qw,
            qh,
            &inside,
            |x, y| {
                let (v, p) = quad(x, y);
                (v, u8::from(p))
            },
            true,
            1,
        )
        .unwrap();
        assert_eq!(
            Diffuse {
                body: None,
                ..on.clone()
            },
            off
        );
        let b = on.body.unwrap();
        assert!(b == 0.01 || b == 0.03, "{b}");
        assert!(on.top <= 0.03);
    }

    /// Too small an outline leaves the frame rule.
    #[test]
    fn a_tiny_subject_is_refused() {
        let inside = vec![false; 100 * 100];
        assert!(measure(100, 100, &inside, |_, _| ([0.5; 3], false)).is_none());
    }

    /// Fix round 2 of 2026-12-09 (planted M1): the tone does not take the
    /// butterfly's outline (drawn at 22642) for a capture whose planes run
    /// 62505 to 62895; it takes the same outline with its own planes.
    #[test]
    fn the_tone_refuses_an_outline_from_another_framing() {
        if std::env::var_os(ENV).is_some() {
            return; // a given subject decides; nothing to test here
        }
        let d =
            std::env::temp_dir().join(format!("strehl-tone-stale-outline-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&d);
        std::fs::create_dir_all(&d).unwrap();
        let ring = serde_json::json!([[[0.1, 0.1], [0.9, 0.1], [0.5, 0.9]]]);
        let write = |positions: serde_json::Value| {
            let m = serde_json::json!({"plan":{"start":62505,"end":62895,"step":13,
                "subject":{"rings":ring,"reference_focus":22642,"rate_ppm":-12.0}},
                "focus_positions":positions});
            std::fs::write(d.join("manifest.json"), m.to_string()).unwrap();
        };
        write(serde_json::json!([62505, 62700, 62895]));
        let stale = activate_subject(&d, BodyMode::Off).unwrap();
        assert!(stale.is_none(), "the tone read M1's stale outline");
        assert!(!active());
        write(serde_json::json!([22265, 22642, 23045]));
        let own = activate_subject(&d, BodyMode::Off).unwrap();
        assert!(own.is_some() && active());
        drop(own);
        assert!(!active());
        let _ = std::fs::remove_dir_all(&d);
    }

    /// The JSON forms: `strehl subject --json` / a Subject, and a manifest.
    #[test]
    fn rings_are_read_from_either_form() {
        let ring = serde_json::json!([[[0.1, 0.1], [0.9, 0.1], [0.5, 0.9]]]);
        let direct = serde_json::json!({"rings": ring, "cell_px": 8});
        let manifest = serde_json::json!({"plan": {"start": 1, "subject": {"rings": ring}}});
        let none = serde_json::json!({"plan": {"start": 1}});
        assert_eq!(rings_from_json(&direct).unwrap().unwrap().len(), 1);
        assert_eq!(rings_from_json(&manifest).unwrap().unwrap()[0].len(), 3);
        assert!(rings_from_json(&none).unwrap().is_none());
        let bad = serde_json::json!({"rings": [[[0.1, 0.1], [2.0, 0.1], [0.5, 0.9]]]});
        assert!(rings_from_json(&bad).is_err());
    }

    /// The shoulder: identity to the knee, continuous and below one above it,
    /// chromaticity kept.
    #[test]
    fn the_shoulder_rolls_off_without_clipping() {
        let k = SHOULDER_KNEE;
        assert_eq!(
            strehl_edit::highlight_shoulder([0.5, 0.79, 0.2], k),
            [0.5, 0.79, 0.2]
        );
        let just = strehl_edit::highlight_shoulder([0.0, k + 1e-4, 0.0], k)[1];
        assert!((just - (k + 1e-4)).abs() < 1e-5);
        let mut last = 0.0;
        for m in [0.85f32, 1.0, 1.5, 2.0] {
            let v = strehl_edit::highlight_shoulder([m * 0.5, m, m * 0.25], k);
            assert!(v[1] < 1.0 && v[1] > last, "{m}: {v:?}");
            assert!((v[0] / v[1] - 0.5).abs() < 1e-6 && (v[2] / v[1] - 0.25).abs() < 1e-6);
            last = v[1];
        }
        assert!(strehl_edit::highlight_shoulder([30.0; 3], k)[0] <= 1.0);
    }
}
