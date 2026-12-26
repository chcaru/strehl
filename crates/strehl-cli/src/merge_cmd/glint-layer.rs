//! GS3 of the specular-subject plan (`STREHL_GLINT_LAYER=depth`; on by
//! default for part of 2026-12-07, off again after the independent review
//! found ghosts, reworked by lane gs3b, on by default again since
//! 2026-12-08 with `RESTORE=split`, lane glint-ship): the glints drawn from the frames at
//! their own measured focus, as a layer beside the election, and the
//! election's picture everywhere else.
//!
//! # Why
//!
//! On the green scarab (`stack-1796268703331-23913`) the default render draws
//! compact glints at about twice the area of the single short frame at their
//! own focus, as defocused discs with rims (glints lane,
//! `experiments/night-2026-12-07/glints.md`), and the glint's focus is its
//! surface's within about a plane. The election chooses per coefficient: in
//! the coarser bands a defocused disc of a bright glint carries more energy
//! than the in-focus point, so those bands come from frames far from focus
//! and the collapse puts a disc under the point
//! (`experiments/night-2026-12-07/gs3.md`, the cause measured on the merge's
//! own per-band choices). Depth-guided fusion draws the glints compact but
//! hazes dark legs (GS2), because it changes every pixel's weights.
//!
//! # What this does
//!
//! * **During the fold**, every placed frame `k` is also accumulated into a
//!   layer `G = sum_k w_k x_k / sum_k w_k`, per folded plane, at level 0. The
//!   weight is the frame's measured focus at that place, against its noise:
//!   the depth measurement's finest-band energy (`depth_guide`'s band 0, the
//!   energies the fold already measures for the optical restoration) summed
//!   over each 8 px cell's 3 x 3 neighbourhood, less [`NOISE_MARGIN`] times
//!   the energy the same cells' luma noise would put there (their variance
//!   from the fold's injected model, the variance the election weighs with,
//!   highlight fusion's ratio squared included, times the band's own noise
//!   gain), floored at zero, raised to [`POWER_ENV`] (default [`POWER`]),
//!   capped at [`W_MAX`], and read bilinearly between cell centres. Noise
//!   energy grows with the signal; the excess over it does not, so a bright,
//!   defocused frame no longer outweighs a sharp one (the review's ghosts).
//!   `STREHL_GLINT_LAYER_WEIGHT=energy` is the first build's raw energy over
//!   1024, `snr` the energy over the noise (it draws fused glints as discs:
//!   their ratio-squared variance divides the in-focus frame down).
//! * **At the write**, a soft mask of the glints: a core where the larger
//!   of the election's green and the layer's is at least [`CORE`] times the
//!   local body level (the median of 16 px blocks, the largest over each
//!   block's 3 x 3 neighbourhood, never below half the subject's level),
//!   ramping in from half that, and only where the election's own green
//!   holds at least half the core level (`STREHL_GLINT_LAYER_CORE_TEST`:
//!   a bright layer value cannot qualify itself, the review's second cause).
//!   [`BRIGHT_ENV`] can also ask for a fraction of the white level (off by
//!   default). Where the layer's light around a core exceeds [`CONSERVE`]
//!   times the election's (box means of radius + 2 plane px), the layer
//!   would add light the election does not hold: the core fades out by 1.25
//!   times that. Grown by [`RADIUS`] plane px (the defocused disc the
//!   election draws) and feathered by a box of half that.
//! * The layer's target `t`: the layer at the cores (grown 1 px); in the
//!   grown ring, the picture less the low-pass part of its excess over the
//!   layer (`p - max(0, blur(p - L))`, a Gaussian of [`RING_SIGMA`] master
//!   px): the disc's light goes, the picture's own fine detail stays, and no
//!   light is added.
//! * **Restored as the picture is.** The picture with the target blended in
//!   (`p + m (t - p)`, over the rows the mask touches and a margin) is
//!   developed with the picture: the optical restoration filters it with the
//!   kernels it measured on the election (its measurement does not see it),
//!   and the chroma smoothing smooths it. Then the picture takes it where the
//!   mask is positive: `p + m (b - p)`. Every sample where `m = 0` keeps its
//!   bits. `STREHL_GLINT_LAYER_RESTORE=off` blends after the restoration
//!   instead, unrestored (the first build). `=split` (lane gs3c) cuts each
//!   sample under the mask at [`SPLIT_CAP_ENV`] times its local body level
//!   (GR1's) before the development and adds the excess back unfiltered at
//!   [`blend`]: the body is restored, the peak keeps the layer's size.
//! * **The development is measured without it.** [`blend`] keeps the
//!   picture it replaced, and the write measures the tone's placement, the
//!   gamut knee and the ground key on the picture without the layer
//!   ([`Layered::unlayered`]): compacting the glints would otherwise move
//!   the tone's white (the scarab's by about 0.12 stop) and every pixel of
//!   the delivered photograph with it.
//!
//! The fold's part is an f32 add, multiply, compare or an f64 division
//! rounded once to f32, in a fixed order per pixel, so the layer is the same
//! whatever the thread count, on the CPU fold or the device. Refused (off
//! with a line saying why) without the fold's depth energies, in the
//! lateral-colour preview, and with the temporal consumer.
use super::*;
use std::sync::Mutex;

pub(super) const ENV: &str = "STREHL_GLINT_LAYER";
/// Experiment: the power of the weight (1 to 4).
pub(super) const POWER_ENV: &str = "STREHL_GLINT_LAYER_POWER";
/// Experiment: the core threshold, a multiple of the local body level.
pub(super) const CORE_ENV: &str = "STREHL_GLINT_LAYER_CORE";
/// Experiment: the mask's growth, plane px.
pub(super) const RADIUS_ENV: &str = "STREHL_GLINT_LAYER_RADIUS";
/// Experiment: what the grown ring takes: `lowpass` (default: the picture
/// less the low-pass part of its excess over the layer), `min` (the darker of
/// the layer and the picture, the first build) or `layer`.
pub(super) const RING_ENV: &str = "STREHL_GLINT_LAYER_RING";
/// Experiment: the ring's low-pass sigma, master px.
pub(super) const RING_SIGMA_ENV: &str = "STREHL_GLINT_LAYER_RING_SIGMA";
/// Experiment: the weight: `excess` (default: the energy above its expected
/// noise, from the injected model), `snr` (the energy over that noise) or
/// `energy` (the first build's raw energy).
pub(super) const WEIGHT_ENV: &str = "STREHL_GLINT_LAYER_WEIGHT";
/// Experiment: the core's brightness test, a fraction of the white level
/// (0 switches it off).
pub(super) const BRIGHT_ENV: &str = "STREHL_GLINT_LAYER_BRIGHT";
/// Experiment: the light-conservation bound (0 switches it off).
pub(super) const CONSERVE_ENV: &str = "STREHL_GLINT_LAYER_CONSERVE";
/// Experiment: which green the core test reads: `held` (default: the larger
/// of the election's and the layer's, where the election holds at least
/// half the core's level itself), `election` (the election's alone) or
/// `either` (the larger, unheld: the first build).
pub(super) const CORE_TEST_ENV: &str = "STREHL_GLINT_LAYER_CORE_TEST";
/// `split` (default since 2026-12-08, lane glint-ship) restores each sample
/// under the mask up to [`SPLIT_CAP_ENV`] times the local body level and
/// carries the excess around the development (lane gs3c). Experiment: `on`
/// restores the layer with the picture; `off`
/// blends it after the restoration, unrestored (the first build); `ring`
/// restores it, then its cores take back the values it drew.
pub(super) const RESTORE_ENV: &str = "STREHL_GLINT_LAYER_RESTORE";
/// Experiment: `STREHL_GLINT_LAYER_RESTORE=split`'s cap, a multiple of the
/// local body level (GR1's, `optical_restore::body_blocks`; 1 to 64,
/// default GR1's `BODY_CAP`).
pub(super) const SPLIT_CAP_ENV: &str = "STREHL_GLINT_LAYER_SPLIT_CAP";
/// Experiment: `off` runs the layer's work as lane gs3b built it, the
/// control for the cut (lane glint-ship, `experiments/round-2026-12-08/
/// glint-ship.md`). `on` (default): the same bits, with the work where it
/// is read. On the CPU fold each frame's cell weights are made on the
/// threads that prepare the frame, and the fold thread adds the frame in one
/// pass that skips the samples a zero weight leaves unchanged; after the
/// fold the layer's rows are restored and smoothed on the tiles its mask
/// reads, not across the whole rows window.
pub(super) const CUT_ENV: &str = "STREHL_GLINT_LAYER_CUT";
/// Candidate, off by default (lanes qf-glintsquares, qf-glintring): `measured` keeps the
/// layer's red and blue as measured within the chroma smoothing's reach of a
/// sample `RESTORE=split` cut, in place of green plus their smoothed
/// difference from it. The split cuts green flat at its cap; the smoothed
/// difference rounds that plateau's edge while green keeps it, so red and
/// blue rise just inside the edge: the pale outline round a glint's core.
pub(super) const RIM_ENV: &str = "STREHL_GLINT_LAYER_RIM";
/// Candidate, off by default (lane qf-glintlines): `vouched` leaves the merge where
/// it holds a lit line that one shot shows better than the layer ([`glint_spare`]).
pub(super) const SPARE_ENV: &str = "STREHL_GLINT_LAYER_SPARE";
/// [`RIM_ENV`]: how far from a cut sample red and blue are kept whole, and
/// where the smoothing has taken over again, master px. Short of the
/// smoothing's own reach (3 px) on purpose: outside the cut the restored
/// green dips, and red and blue left standing there draw a purple edge
/// (`experiments/quality-fixes-2026-12-18/qf-glintsquares.md`, the closing round).
const RIM_KEEP: usize = 1;
const RIM_END: usize = 3;

/// Cell side of the energies, plane px (`depth_guide::RECORD_CELL`).
const CELL: usize = 8;
/// The raw energies' scale before the power (`energy` weight; a power of
/// two, exact).
pub(super) const SCALE: f32 = 1.0 / 1024.0;
/// The largest weight (keeps the totals finite at any power).
pub(super) const W_MAX: f32 = 1.0e30;
pub(super) const POWER: u32 = 4;
/// Whether the layer runs when [`ENV`] is unset. Off since the independent
/// review of 2026-12-07 (`experiments/software-round-2026-12-07/review.md`):
/// the first build's noise-driven weight pasted defocused light as blocky
/// ghosts beside silhouettes and over dark wing membrane, and the layer was
/// not restored. On again since 2026-12-08: the rework (lane gs3b) has no
/// ghosts and moves nothing outside its mask; the frame-anchored detail gate
/// (`experiments/round-2026-12-08/rims.md`) passes on four subjects; glints
/// draw at 1.16x their own-focus size against 1.92x off; the cost after the
/// cut is +2.0 to +4.4 % (`experiments/round-2026-12-08/glint-ship.md`).
const DEFAULT_ON: bool = true;
const CORE: f32 = 8.0;
const RADIUS: usize = 4;
/// The core's brightness, a fraction of the white level.
const BRIGHT: f32 = 0.0;
/// The light-conservation bound: the layer's box mean over the election's.
const CONSERVE: f32 = 2.0;
/// The ring's low-pass sigma, master px.
const RING_SIGMA: f32 = 0.6;
/// Side of the body level's blocks, plane px.
const BODY_BLOCK: usize = 16;
/// Rows (master px) the layered picture keeps beyond the mask: the
/// restoration's kernel radius and two of its body blocks, rounded up.
const MARGIN: usize = 128;

/// Which green the core test reads ([`CORE_TEST_ENV`]).
#[derive(Clone, Copy, Debug, PartialEq)]
pub(super) enum CoreTest {
    Held,
    Election,
    Either,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub(super) enum Ring {
    LowPass,
    Min,
    Layer,
}

#[derive(Clone, Copy, Debug)]
pub(super) struct Settings {
    pub power: u32,
    pub core: f32,
    pub radius: usize,
    pub ring: Ring,
    pub ring_sigma: f32,
    /// The weight's form (`weight_mode`'s numbers: 0 energy, 1 snr, 2 excess).
    pub weight: u32,
    /// The core's brightness test, a fraction of white (0: none).
    pub bright: f32,
    /// The light-conservation bound (0: none).
    pub conserve: f32,
    /// Which green the core test reads.
    pub test: CoreTest,
    /// The layer is restored with the picture.
    pub restore: bool,
    /// Restored, but its cores (the samples the layer draws whole) keep the
    /// values the layer drew: `STREHL_GLINT_LAYER_RESTORE=ring`.
    pub carry_cores: bool,
    /// `STREHL_GLINT_LAYER_RESTORE=split`: the cap, a multiple of the local
    /// body level (0: no split).
    pub split: f32,
    /// The work where it is read ([`CUT_ENV`]; the same bits either way).
    pub cut: bool,
    /// Red and blue as measured near a cut sample ([`RIM_ENV`]).
    pub rim: bool,
    /// Lit lines are spared ([`SPARE_ENV`]).
    pub lines: bool,
    /// [`ENV`] was set (not the default): a render that cannot carry the
    /// layer says so.
    pub asked: bool,
}

fn parse_env<T: std::str::FromStr>(name: &str) -> Result<Option<T>> {
    match std::env::var(name) {
        Err(std::env::VarError::NotPresent) => Ok(None),
        Err(e) => Err(e).context(name.to_string()),
        Ok(v) if v.trim().is_empty() => Ok(None),
        Ok(v) => v
            .trim()
            .parse::<T>()
            .map(Some)
            .map_err(|_| anyhow::anyhow!("{name}={v:?} is not a number")),
    }
}

/// A two-way word switch: `None` unset or empty.
fn word_env(name: &str) -> Result<Option<String>> {
    match std::env::var(name) {
        Err(std::env::VarError::NotPresent) => Ok(None),
        Err(e) => Err(e).context(name.to_string()),
        Ok(v) if v.trim().is_empty() => Ok(None),
        Ok(v) => Ok(Some(v.trim().to_string())),
    }
}

/// Whether lit lines are to be spared ([`SPARE_ENV`]).
fn spare() -> Result<bool> {
    match word_env(SPARE_ENV)?.as_deref() {
        None | Some("off") => Ok(false),
        Some("vouched") => Ok(true),
        Some(other) => anyhow::bail!("{SPARE_ENV}={other:?} is not off or vouched"),
    }
}

/// The layer's settings when [`ENV`] (or the default) asks for it; `None`
/// when off.
pub(super) fn settings() -> Result<Option<Settings>> {
    let (on, asked) = match std::env::var(ENV) {
        Err(std::env::VarError::NotPresent) => (DEFAULT_ON, false),
        Err(e) => return Err(e).context(ENV),
        Ok(v) => match v.trim() {
            "" => (DEFAULT_ON, false),
            "0" | "off" => (false, true),
            "1" | "on" | "depth" => (true, true),
            other => anyhow::bail!("{ENV}={other:?} is not off or depth"),
        },
    };
    if !on {
        return Ok(None);
    }
    let power = parse_env::<u32>(POWER_ENV)?.unwrap_or(POWER);
    ensure!((1..=4).contains(&power), "{POWER_ENV} must be 1 to 4");
    let core = parse_env::<f32>(CORE_ENV)?.unwrap_or(CORE);
    ensure!(
        core.is_finite() && (2.0..=64.0).contains(&core),
        "{CORE_ENV} must be 2 to 64"
    );
    let radius = parse_env::<usize>(RADIUS_ENV)?.unwrap_or(RADIUS);
    ensure!(radius <= 16, "{RADIUS_ENV} must be 0 to 16");
    let ring = match word_env(RING_ENV)?.as_deref() {
        None | Some("lowpass") => Ring::LowPass,
        Some("min") => Ring::Min,
        Some("layer") => Ring::Layer,
        Some(other) => anyhow::bail!("{RING_ENV}={other:?} is not lowpass, min or layer"),
    };
    let ring_sigma = parse_env::<f32>(RING_SIGMA_ENV)?.unwrap_or(RING_SIGMA);
    ensure!(
        ring_sigma.is_finite() && (0.5..=8.0).contains(&ring_sigma),
        "{RING_SIGMA_ENV} must be 0.5 to 8"
    );
    let weight = match word_env(WEIGHT_ENV)?.as_deref() {
        None | Some("excess") => WEIGHT_EXCESS,
        Some("snr") => WEIGHT_SNR,
        Some("energy") => WEIGHT_ENERGY,
        Some(other) => anyhow::bail!("{WEIGHT_ENV}={other:?} is not excess, snr or energy"),
    };
    let bright = parse_env::<f32>(BRIGHT_ENV)?.unwrap_or(BRIGHT);
    ensure!(
        bright.is_finite() && (0.0..=4.0).contains(&bright),
        "{BRIGHT_ENV} must be 0 to 4"
    );
    let conserve = parse_env::<f32>(CONSERVE_ENV)?.unwrap_or(CONSERVE);
    ensure!(
        conserve == 0.0 || (conserve.is_finite() && (1.0..=8.0).contains(&conserve)),
        "{CONSERVE_ENV} must be 0 or 1 to 8"
    );
    let test = match word_env(CORE_TEST_ENV)?.as_deref() {
        None | Some("held") => CoreTest::Held,
        Some("election") => CoreTest::Election,
        Some("either") => CoreTest::Either,
        Some(other) => anyhow::bail!("{CORE_TEST_ENV}={other:?} is not held, election or either"),
    };
    let (restore, carry_cores, split) = match word_env(RESTORE_ENV)?.as_deref() {
        Some("on") => (true, false, false),
        Some("ring") => (true, true, false),
        None | Some("split") => (true, false, true),
        Some("off") => (false, false, false),
        Some(other) => anyhow::bail!("{RESTORE_ENV}={other:?} is not on, ring, split or off"),
    };
    let cut = match word_env(CUT_ENV)?.as_deref() {
        None | Some("on") => true,
        Some("off") => false,
        Some(other) => anyhow::bail!("{CUT_ENV}={other:?} is not on or off"),
    };
    let rim = match word_env(RIM_ENV)?.as_deref() {
        None | Some("off") => false,
        Some("measured") => true,
        Some(other) => anyhow::bail!("{RIM_ENV}={other:?} is not off or measured"),
    };
    let lines = spare()?;
    let split = if split {
        let k = parse_env::<f32>(SPLIT_CAP_ENV)?.unwrap_or(optical_restore::BODY_CAP);
        ensure!(
            k.is_finite() && (1.0..=64.0).contains(&k),
            "{SPLIT_CAP_ENV} must be 1 to 64"
        );
        k
    } else {
        0.0
    };
    Ok(Some(Settings {
        power,
        core,
        radius,
        ring,
        ring_sigma,
        weight,
        bright,
        conserve,
        test,
        restore,
        carry_cores,
        split,
        cut,
        rim,
        lines,
        asked,
    }))
}

struct Layer {
    w: usize,
    h: usize,
    settings: Settings,
    /// `sum_k w_k x_k` per plane; empty until a frame is added on the host,
    /// or filled from the device's totals.
    num: Vec<Vec<f32>>,
    /// `sum_k w_k`.
    den: Vec<f32>,
    planes: usize,
    frames: usize,
    /// The weight image of the frame being added (reused).
    weights: Vec<f32>,
    /// Whether the device accumulates (its totals arrive at the end).
    device: bool,
    /// The lines the frames showed; empty unless asked ([`SPARE_ENV`]).
    seen: glint_spare::Seen,
}

static LAYER: Mutex<Option<Layer>> = Mutex::new(None);

fn layer() -> std::sync::MutexGuard<'static, Option<Layer>> {
    LAYER.lock().unwrap_or_else(|e| e.into_inner())
}

/// Clears the layer when the render ends, however it ends.
pub(super) struct Guard;

impl Drop for Guard {
    fn drop(&mut self) {
        *layer() = None;
        *params() = None;
    }
}

/// What a frame's preparation needs to make its weights ([`frame_cells`]),
/// apart from [`LAYER`], which the fold thread holds while it adds.
#[derive(Clone, Copy)]
struct Params {
    w: usize,
    h: usize,
    planes: usize,
    power: u32,
    weight: u32,
    /// The device accumulates: no host weights.
    device: bool,
    lines: bool,
}

static PARAMS: Mutex<Option<Params>> = Mutex::new(None);

fn params() -> std::sync::MutexGuard<'static, Option<Params>> {
    PARAMS.lock().unwrap_or_else(|e| e.into_inner())
}

/// Start the layer for a fold of `planes` planes of `w x h`, when asked for
/// and the fold measures its depth energies ([`depth_guide::tap_active`]).
pub(super) fn begin(w: usize, h: usize, planes: usize, temporal: bool) -> Result<Option<Guard>> {
    reset();
    let Some(settings) = settings()? else {
        if spare()? {
            eprintln!("{}", glint_spare::nothing("the glint layer is off"));
        }
        return Ok(None);
    };
    if ca_refine::preview_active() {
        return Ok(None);
    }
    let why = if temporal {
        Some("the temporal consumer folds its own way")
    } else if !depth_guide::tap_active() {
        Some("it needs the depth energies the fold measures for the optical restoration")
    } else if w / CELL < 2 || h / CELL < 2 {
        Some("the frame is too small")
    } else {
        None
    };
    if let Some(why) = why {
        // On by default, a render without the fold's depth energies (every
        // stack the optical restoration does not run on) carries no glint
        // layer and says nothing; asked for, it says why not.
        if settings.asked || depth_guide::tap_active() {
            eprintln!("glint layer     : off -- {why} ({ENV})");
        }
        if settings.lines {
            eprintln!(
                "{}",
                glint_spare::nothing(&format!("there is no glint layer: {why}"))
            );
        }
        return Ok(None);
    }
    eprintln!(
        "glint layer     : on ({ENV}{}): weight = (3 x 3 cells' finest-band {})^{}, core {} x the \
         body level{}{}, grown {} plane px, the ring {}, {}",
        if settings.asked {
            "=depth"
        } else {
            ", default; =off disables it"
        },
        match settings.weight {
            WEIGHT_EXCESS => "energy above 1.25 x its expected noise (the injected model), / 1024",
            WEIGHT_SNR => "energy / its injected noise variance",
            _ => "energy / 1024",
        },
        settings.power,
        settings.core,
        match settings.test {
            CoreTest::Held => {
                " (the election's or the layer's green, the election holding at least half)"
            }
            CoreTest::Election => " (the election's green)",
            CoreTest::Either => " (the election's or the layer's green)",
        },
        if settings.bright > 0.0 {
            format!(" and at least {} of white", settings.bright)
        } else {
            String::new()
        },
        settings.radius,
        match settings.ring {
            Ring::LowPass => format!(
                "the picture less its low-pass excess over the layer (sigma {} px)",
                settings.ring_sigma
            ),
            Ring::Min => "only darkening".to_string(),
            Ring::Layer => "the layer".to_string(),
        },
        if settings.carry_cores {
            "restored with the picture outside its cores"
        } else if settings.split > 0.0 {
            "restored with the picture up to a cap, the excess carried (RESTORE=split)"
        } else if settings.restore {
            "restored with the picture"
        } else {
            "blended after the restoration, unrestored"
        }
    );
    if settings.lines {
        eprintln!(
            "glint layer     : a lit line that one shot vouches for is spared ({SPARE_ENV}=vouched)"
        );
    }
    *params() = settings.cut.then_some(Params {
        w,
        h,
        planes,
        power: settings.power,
        weight: settings.weight,
        device: false,
        lines: settings.lines,
    });
    *layer() = Some(Layer {
        w,
        h,
        settings,
        num: Vec::new(),
        den: Vec::new(),
        planes,
        frames: 0,
        weights: Vec::new(),
        device: false,
        seen: glint_spare::Seen::default(),
    });
    Ok(Some(Guard))
}

/// Whether a layer is being accumulated.
pub(super) fn active() -> bool {
    layer().is_some()
}

/// The layer's power, when active (the device's kernels take it).
pub(super) fn power() -> Option<u32> {
    layer().as_ref().map(|l| l.settings.power)
}

/// The layer's weight form, when active (the device's kernels take it).
pub(super) fn weight_mode() -> Option<u32> {
    layer().as_ref().map(|l| l.settings.weight)
}

/// What the device keeps of the lines, when asked for (`GpuFold::enable_glint`).
pub(super) fn lines() -> Option<[f32; 2]> {
    let on = layer().as_ref().is_some_and(|l| l.settings.lines);
    on.then_some([glint_spare::FLOOR, glint_spare::SHARE])
}

/// The weight's form: the raw energy.
pub(super) const WEIGHT_ENERGY: u32 = 0;
/// The energy over the cells' noise variance.
pub(super) const WEIGHT_SNR: u32 = 1;
/// The energy less [`noise_factor`] times the cells' noise variance.
pub(super) const WEIGHT_EXCESS: u32 = 2;
/// The margin over the expected noise energy that `excess` subtracts: about
/// four standard errors of a noise-only energy over the 3 x 3 cells' 576
/// samples (relative standard error sqrt(2 / 576) = 0.06).
const NOISE_MARGIN: f64 = 1.25;

/// What `excess` subtracts per unit of the cells' mean luma variance:
/// the expected band-0 energy of white noise of unit variance (luma minus
/// its blur with `depth_guide`'s first sigma, the same taps: `1 - 2 k0^2 +
/// (sum k^2)^2` for the separable kernel `k`), times [`NOISE_MARGIN`]. The
/// gather correlates the noise, which only lowers the true value: the
/// subtraction errs towards removing noise.
pub(super) fn noise_factor() -> f32 {
    let (r, k) = axial_colour::gaussian_taps(depth_guide::record_sigmas()[0]);
    let k0 = f64::from(k[r]);
    let s2: f64 = k.iter().map(|v| f64::from(*v) * f64::from(*v)).sum();
    ((1.0 - 2.0 * k0 * k0 + s2 * s2) * NOISE_MARGIN) as f32
}

/// The mean of the luma noise variance `var` (`w` wide) over each
/// [`CELL`] cell of a `cw x ch` grid, summed row-major in f32 and times
/// 1/64 (`gl_var` on the device).
pub(super) fn var_cells(var: &[f32], w: usize, cw: usize, ch: usize) -> Vec<f32> {
    const INV: f32 = 1.0 / (CELL * CELL) as f32;
    (0..cw * ch)
        .into_par_iter()
        .map(|c| {
            let (cy, cx) = (c / cw, c % cw);
            let mut s = 0f32;
            for y in cy * CELL..(cy + 1) * CELL {
                let o = y * w + cx * CELL;
                for v in &var[o..o + CELL] {
                    s += *v;
                }
            }
            s * INV
        })
        .collect()
}

/// One frame's cell weights from its band-0 cell energies (`cw x ch`):
/// the 3 x 3 neighbourhood's sum (edge clamped, row-major from the top
/// left); by `mode` ([`WEIGHT_ENERGY`], [`WEIGHT_SNR`], [`WEIGHT_EXCESS`]):
/// times [`SCALE`]; divided by the cells' noise variances `vc` summed the
/// same way (in f64, rounded once); or less `kv` times that sum, at least
/// zero, times [`SCALE`]. Then to the `power`, at most [`W_MAX`].
pub(super) fn cell_weights(
    e0: &[f32],
    vc: Option<&[f32]>,
    cw: usize,
    ch: usize,
    power: u32,
    mode: u32,
    kv: f32,
) -> Vec<f32> {
    (0..cw * ch)
        .map(|c| {
            let (cy, cx) = (c / cw, c % cw);
            let (cy, cx) = (cy as isize, cx as isize);
            let mut s = 0f32;
            let mut v = 0f32;
            for dy in -1..=1isize {
                let y = (cy + dy).clamp(0, ch as isize - 1) as usize;
                for dx in -1..=1isize {
                    let x = (cx + dx).clamp(0, cw as isize - 1) as usize;
                    s += e0[y * cw + x];
                    if let Some(vc) = vc {
                        v += vc[y * cw + x];
                    }
                }
            }
            let z = match (mode, vc) {
                (WEIGHT_SNR, Some(_)) if v > 0.0 => (f64::from(s) / f64::from(v)) as f32,
                (WEIGHT_SNR, _) => 0.0,
                (WEIGHT_EXCESS, Some(_)) => (s - kv * v).max(0.0) * SCALE,
                _ => s * SCALE,
            };
            let mut w = z;
            for _ in 1..power {
                w *= z;
            }
            w.min(W_MAX)
        })
        .collect()
}

/// A cell-centre coordinate's lower cell and fraction: `(p - 3.5) / 8`,
/// clamped to the grid (exact in f32 for any plane size).
#[inline]
fn at_axis(p: usize, n: usize) -> (usize, usize, f32) {
    let f = ((p as f32 - 3.5) * 0.125).clamp(0.0, (n - 1) as f32);
    let i0 = f as usize;
    (i0, (i0 + 1).min(n - 1), f - i0 as f32)
}

/// The weight at pixel `(x, y)`: bilinear between cell centres.
#[inline]
pub(super) fn weight_at(cells: &[f32], cw: usize, ch: usize, x: usize, y: usize) -> f32 {
    let (x0, x1, tx) = at_axis(x, cw);
    let (y0, y1, ty) = at_axis(y, ch);
    let a = cells[y0 * cw + x0];
    let b = cells[y0 * cw + x1];
    let c = cells[y1 * cw + x0];
    let d = cells[y1 * cw + x1];
    let top = a + (b - a) * tx;
    let bottom = c + (d - c) * tx;
    top + (bottom - top) * ty
}

/// Fold a frame's gathered level-0 planes into the layer, with its luma
/// noise variance `var` (the fold's, from the injected model) and its band-0
/// cell energies `e0` (the depth measurement's). A no-op when off.
pub(super) fn add(planes: &[&[f32]], var: &[f32], e0: &[f32]) {
    let mut guard = layer();
    let Some(l) = guard.as_mut() else { return };
    let (w, h) = (l.w, l.h);
    let (cw, ch) = (w / CELL, h / CELL);
    if e0.len() != cw * ch || planes.len() != l.planes || l.device || var.len() != w * h {
        return;
    }
    let mode = l.settings.weight;
    let vc = (mode != WEIGHT_ENERGY).then(|| var_cells(var, w, cw, ch));
    let cells = cell_weights(
        e0,
        vc.as_deref(),
        cw,
        ch,
        l.settings.power,
        mode,
        noise_factor(),
    );
    if l.num.is_empty() {
        l.num = (0..l.planes).map(|_| vec![0f32; w * h]).collect();
        l.den = vec![0f32; w * h];
        l.weights = vec![0f32; w * h];
    }
    l.weights
        .par_chunks_mut(w)
        .enumerate()
        .for_each(|(y, row)| {
            for (x, v) in row.iter_mut().enumerate() {
                *v = weight_at(&cells, cw, ch, x, y);
            }
        });
    let weights = &l.weights;
    l.den
        .par_iter_mut()
        .zip(weights.par_iter())
        .for_each(|(d, wt)| *d += *wt);
    for (num, plane) in l.num.iter_mut().zip(planes) {
        num.par_iter_mut()
            .zip(weights.par_iter())
            .zip(plane.par_iter())
            .for_each(|((n, wt), x)| *n += *wt * *x);
    }
    if l.settings.lines {
        let luma: Vec<f32> = planes[1]
            .par_iter()
            .zip(planes[2])
            .map(|(a, b)| 0.5 * (a + b))
            .collect();
        let s = glint_spare::Shown::new(glint_spare::strength(&luma, var, w, h), w, h);
        l.seen.add(&s, planes);
    }
    l.frames += 1;
}

/// One frame's weights for the layer, made where the frame is prepared
/// ([`frame_cells`]): the work that is the frame's alone, off the thread
/// that feeds the fold (rule 51).
pub(super) struct FrameCells {
    /// [`cell_weights`] of the frame's band-0 energies and noise variance.
    cells: Vec<f32>,
    /// Per cell: its 3 x 3 neighbourhood's weights are all zero, so every
    /// sample whose weight reads it is weighted exactly 0, and every plane
    /// sample in it is finite, so `0 x` adds nothing: [`add_cells`] skips
    /// such a sample, with the same bits as adding it (a sum that starts at
    /// +0 and adds products never holds -0, and `n + (+-0) = n`).
    skip: Vec<bool>,
    /// What the frame shows of thin lit things, when lines are spared.
    lines: Option<glint_spare::Shown>,
}

/// Whether frames' preparations make their [`FrameCells`] (reads only
/// [`PARAMS`], never the [`LAYER`] the fold thread holds while it adds).
pub(super) fn cells_on_host() -> bool {
    params().is_some_and(|p| !p.device)
}

/// Frame `index`'s [`FrameCells`] from its prepared planes and luma noise
/// variance (`var`, the fold's), when the layer is accumulated on the host
/// with the work cut ([`CUT_ENV`]) and the depth measurement has recorded
/// the frame's energies; else `None` (the fold thread then does what
/// [`add`] does).
pub(super) fn frame_cells(index: usize, planes: &[Vec<f32>], var: &[f32]) -> Option<FrameCells> {
    let p = (*params())?;
    if p.device {
        return None;
    }
    let (w, h) = (p.w, p.h);
    let (cw, ch) = (w / CELL, h / CELL);
    if planes.len() != p.planes || var.len() != w * h || planes.iter().any(|q| q.len() != w * h) {
        return None;
    }
    let e0 = depth_guide::tap_band0(index)?;
    if e0.len() != cw * ch {
        return None;
    }
    let vc = (p.weight != WEIGHT_ENERGY).then(|| var_cells(var, w, cw, ch));
    let cells = cell_weights(
        &e0,
        vc.as_deref(),
        cw,
        ch,
        p.power,
        p.weight,
        noise_factor(),
    );
    let skip = skip_cells(&cells, planes, w, cw, ch);
    let lines = p
        .lines
        .then(|| glint_spare::Shown::of_frame(planes, var, w, h));
    Some(FrameCells { cells, skip, lines })
}

/// [`FrameCells::skip`] of the cell weights `cells` (`cw x ch`) and the
/// frame's planes (`w` wide).
fn skip_cells(cells: &[f32], planes: &[Vec<f32>], w: usize, cw: usize, ch: usize) -> Vec<bool> {
    (0..cw * ch)
        .into_par_iter()
        .map(|c| {
            let (cy, cx) = (c / cw, c % cw);
            let zero = (cy.saturating_sub(1)..(cy + 2).min(ch)).all(|y| {
                (cx.saturating_sub(1)..(cx + 2).min(cw)).all(|x| cells[y * cw + x] == 0.0)
            });
            zero && planes.iter().all(|q| {
                (cy * CELL..(cy + 1) * CELL).all(|y| {
                    q[y * w + cx * CELL..y * w + (cx + 1) * CELL]
                        .iter()
                        .all(|v| v.is_finite())
                })
            })
        })
        .collect()
}

/// [`add`] of a frame whose weights [`frame_cells`] made: the same f32
/// operations on every sample it adds, in one pass over the rows that
/// weighs each sample once and adds it to the denominator and every plane's
/// numerator, skipping the runs of samples [`FrameCells::skip`] marks.
pub(super) fn add_cells(planes: &[&[f32]], f: &FrameCells) {
    let mut guard = layer();
    let Some(l) = guard.as_mut() else { return };
    let (w, h) = (l.w, l.h);
    let (cw, ch) = (w / CELL, h / CELL);
    if f.cells.len() != cw * ch
        || f.skip.len() != cw * ch
        || planes.len() != l.planes
        || l.device
        || planes.iter().any(|q| q.len() != w * h)
    {
        return;
    }
    if l.num.is_empty() {
        l.num = (0..l.planes).map(|_| vec![0f32; w * h]).collect();
        l.den = vec![0f32; w * h];
    }
    let (num, den) = (&mut l.num, &mut l.den);
    // Each row's slice of every numerator, for one task per row.
    let mut rows: Vec<Vec<&mut [f32]>> = (0..h).map(|_| Vec::with_capacity(planes.len())).collect();
    for plane in num.iter_mut() {
        for (row, chunk) in rows.iter_mut().zip(plane.chunks_mut(w)) {
            row.push(chunk);
        }
    }
    let cells = &f.cells;
    rows.into_par_iter()
        .zip(den.par_chunks_mut(w))
        .enumerate()
        .for_each_init(
            || vec![0f32; w],
            |wt, (y, (mut nums, d))| {
                for (x, v) in wt.iter_mut().enumerate() {
                    *v = weight_at(cells, cw, ch, x, y);
                }
                // Runs of samples not skipped: skipped only inside the cell
                // grid, by whole cells.
                let skip_row =
                    (y < ch * CELL).then(|| &f.skip[(y / CELL) * cw..(y / CELL + 1) * cw]);
                let mut x = 0;
                while x < w {
                    let skipped = |x: usize| x < cw * CELL && skip_row.is_some_and(|r| r[x / CELL]);
                    if skipped(x) {
                        x = (x / CELL + 1) * CELL;
                        continue;
                    }
                    let mut end = x + 1;
                    while end < w && !skipped(end) {
                        end += 1;
                    }
                    let run = x..end;
                    for (a, b) in d[run.clone()].iter_mut().zip(&wt[run.clone()]) {
                        *a += *b;
                    }
                    for (n, q) in nums.iter_mut().zip(planes) {
                        let src = &q[y * w + run.start..y * w + run.end];
                        for ((a, b), v) in n[run.clone()].iter_mut().zip(&wt[run.clone()]).zip(src)
                        {
                            *a += *b * *v;
                        }
                    }
                    x = end;
                }
            },
        );
    if let Some(s) = &f.lines {
        l.seen.add(s, planes);
    }
    l.frames += 1;
}

/// The device accumulates the layer ([`set_totals`] then brings the
/// totals): host adds are refused from now on.
pub(super) fn on_device() {
    if let Some(l) = layer().as_mut() {
        l.device = true;
    }
    if let Some(p) = params().as_mut() {
        p.device = true;
    }
}

/// The device's totals: `planes` numerators then the denominator.
pub(super) fn set_totals(num: Vec<Vec<f32>>, den: Vec<f32>, frames: usize) {
    if let Some(l) = layer().as_mut() {
        l.num = num;
        l.den = den;
        l.frames = frames;
    }
}

/// The device's lines ([`SPARE_ENV`]).
pub(super) fn set_lines([best, light, near, r, g, b]: [Vec<f32>; 6]) {
    if let Some(l) = layer().as_mut() {
        l.seen = glint_spare::Seen {
            best,
            light,
            near,
            colour: [r, g, b],
        };
    }
}

/// The local body level of the luma `y` (`w x h`): per [`BODY_BLOCK`] block
/// its median, the largest over each block's 3 x 3 neighbourhood, read
/// bilinearly between block centres; never below half the subject's level, which
/// is measured here on the whole picture or, for a kept window, `handed` over.
fn body_level(y: &[f32], w: usize, h: usize, handed: Option<f32>) -> (Vec<f32>, f32) {
    let (bw, bh) = (w.div_ceil(BODY_BLOCK), h.div_ceil(BODY_BLOCK));
    let med: Vec<f32> = (0..bw * bh)
        .into_par_iter()
        .map(|b| {
            let (bx, by) = (b % bw * BODY_BLOCK, b / bw * BODY_BLOCK);
            let mut v: Vec<f32> = (by..(by + BODY_BLOCK).min(h))
                .flat_map(|yy| {
                    y[yy * w + bx..yy * w + (bx + BODY_BLOCK).min(w)]
                        .iter()
                        .copied()
                })
                .filter(|v| v.is_finite())
                .collect();
            if v.is_empty() {
                return 0.0;
            }
            let k = v.len() / 2;
            *v.select_nth_unstable_by(k, f32::total_cmp).1
        })
        .collect();
    // The subject's level: the median of the brighter 40 % of blocks.
    let mut sorted = med.clone();
    sorted.sort_by(f32::total_cmp);
    let upper = &sorted[sorted.len() * 6 / 10..];
    let subject = handed
        .unwrap_or_else(|| upper.get(upper.len() / 2).copied().unwrap_or(0.0))
        .max(0.0);
    let floor = 0.5 * subject;
    let grown: Vec<f32> = (0..bw * bh)
        .map(|b| {
            let (bx, by) = ((b % bw) as isize, (b / bw) as isize);
            let mut m = f32::NEG_INFINITY;
            for dy in -1..=1 {
                for dx in -1..=1 {
                    let (x, yy) = (bx + dx, by + dy);
                    if x >= 0 && yy >= 0 && x < bw as isize && yy < bh as isize {
                        m = m.max(med[yy as usize * bw + x as usize]);
                    }
                }
            }
            m.max(floor)
        })
        .collect();
    let half = BODY_BLOCK as f32 / 2.0;
    let mut out = vec![0f32; w * h];
    out.par_chunks_mut(w).enumerate().for_each(|(yy, row)| {
        let fy = ((yy as f32 + 0.5 - half) / BODY_BLOCK as f32).clamp(0.0, (bh - 1) as f32);
        let y0 = fy as usize;
        let y1 = (y0 + 1).min(bh - 1);
        let ty = fy - y0 as f32;
        for (x, v) in row.iter_mut().enumerate() {
            let fx = ((x as f32 + 0.5 - half) / BODY_BLOCK as f32).clamp(0.0, (bw - 1) as f32);
            let x0 = fx as usize;
            let x1 = (x0 + 1).min(bw - 1);
            let tx = fx - x0 as f32;
            let g = &grown;
            let top = g[y0 * bw + x0] + (g[y0 * bw + x1] - g[y0 * bw + x0]) * tx;
            let bottom = g[y1 * bw + x0] + (g[y1 * bw + x1] - g[y1 * bw + x0]) * tx;
            *v = top + (bottom - top) * ty;
        }
    });
    (out, subject)
}

/// Separable square max filter of radius `r`.
pub(super) fn max_filter(v: &[f32], w: usize, h: usize, r: usize) -> Vec<f32> {
    if r == 0 {
        return v.to_vec();
    }
    let mut tmp = vec![0f32; w * h];
    tmp.par_chunks_mut(w).enumerate().for_each(|(y, row)| {
        let src = &v[y * w..(y + 1) * w];
        for (x, o) in row.iter_mut().enumerate() {
            let (a, b) = (x.saturating_sub(r), (x + r).min(w - 1));
            *o = src[a..=b].iter().copied().fold(0f32, f32::max);
        }
    });
    let mut out = vec![0f32; w * h];
    out.par_chunks_mut(w).enumerate().for_each(|(y, row)| {
        let (a, b) = (y.saturating_sub(r), (y + r).min(h - 1));
        for (x, o) in row.iter_mut().enumerate() {
            let mut m = 0f32;
            for yy in a..=b {
                m = m.max(tmp[yy * w + x]);
            }
            *o = m;
        }
    });
    out
}

/// Separable box mean of radius `r` (edge-normalised); exact zeros stay zero.
pub(super) fn box_filter(v: &[f32], w: usize, h: usize, r: usize) -> Vec<f32> {
    if r == 0 {
        return v.to_vec();
    }
    let mut tmp = vec![0f32; w * h];
    tmp.par_chunks_mut(w).enumerate().for_each(|(y, row)| {
        let src = &v[y * w..(y + 1) * w];
        for (x, o) in row.iter_mut().enumerate() {
            let (a, b) = (x.saturating_sub(r), (x + r).min(w - 1));
            let s: f32 = src[a..=b].iter().sum();
            *o = s / (b - a + 1) as f32;
        }
    });
    let mut out = vec![0f32; w * h];
    out.par_chunks_mut(w).enumerate().for_each(|(y, row)| {
        let (a, b) = (y.saturating_sub(r), (y + r).min(h - 1));
        for (x, o) in row.iter_mut().enumerate() {
            let mut s = 0f32;
            for yy in a..=b {
                s += tmp[yy * w + x];
            }
            *o = s / (b - a + 1) as f32;
        }
    });
    out
}

/// Experiment hook: `STREHL_GLINT_LAYER_DUMP=<prefix>` writes the mask, the
/// layer's green, the core weight, the election's green and the body level
/// as raw f32 (`<prefix>-mask.f32`, `<prefix>-g.f32`, `<prefix>-core.f32`,
/// `<prefix>-e.f32`, `<prefix>-body.f32`; plane grid) with `<prefix>.json`.
pub(super) const DUMP_ENV: &str = "STREHL_GLINT_LAYER_DUMP";

/// The finished layer, from [`prepare`] to [`layered`].
struct Ready {
    w: usize,
    h: usize,
    /// The layer's value per folded plane (raw units, as the merged planes).
    g: Vec<Vec<f32>>,
    /// `sum_k w_k`: where it is zero no weight arrived.
    den: Vec<f32>,
    frames: usize,
    settings: Settings,
    /// The lines the frames showed ([`SPARE_ENV`]).
    seen: glint_spare::Seen,
}

static READY: Mutex<Option<Ready>> = Mutex::new(None);

fn ready() -> std::sync::MutexGuard<'static, Option<Ready>> {
    READY.lock().unwrap_or_else(|e| e.into_inner())
}

/// Forget any finished layer (a render that starts, with or without it).
pub(super) fn reset() {
    *ready() = None;
}

/// Finish the layer from the totals (`w x h` planes, as the fold's). The
/// election's planes are not changed: the mask is measured at the write
/// ([`layered`]). A no-op when off.
pub(super) fn prepare(planes: &[Vec<f32>], w: usize, h: usize) -> Result<()> {
    let Some(l) = layer().take() else {
        return Ok(());
    };
    ensure!(
        l.w == w && l.h == h && planes.len() == l.planes,
        "glint layer: {} planes of {} x {} for {} of {w} x {h}",
        l.planes,
        l.w,
        l.h,
        planes.len()
    );
    if l.frames == 0 || l.num.is_empty() {
        eprintln!("glint layer     : no frame was added; the picture is the election's");
        return Ok(());
    }
    let t = Instant::now();
    // The layer's value per plane, where any weight arrived.
    let g: Vec<Vec<f32>> = l
        .num
        .par_iter()
        .map(|num| {
            num.iter()
                .zip(&l.den)
                .map(|(a, d)| if *d > 0.0 { *a / *d } else { 0.0 })
                .collect()
        })
        .collect();
    *ready() = Some(Ready {
        w,
        h,
        g,
        den: l.den,
        frames: l.frames,
        settings: l.settings,
        seen: l.seen,
    });
    trace("the layer from its totals", t);
    Ok(())
}

/// Whether a finished layer waits for the write, and whether it is to be
/// restored with the picture (`Some(true)`: [`layered`] before the
/// restoration).
pub(super) fn pending() -> Option<bool> {
    ready().as_ref().map(|r| r.settings.restore)
}

/// The picture with the layer's target blended in, over the rows the mask
/// touches and [`MARGIN`] more: from [`layered`], developed with the picture
/// (restored, chroma smoothed), then taken by [`blend`].
pub(super) struct Layered {
    /// First row (master px) of [`Self::img`]; a multiple of 64.
    pub y0: usize,
    /// Interleaved RGB rows `y0..y0 + rows`, the picture's width.
    pub img: Vec<f32>,
    /// The mask, plane grid.
    mask: Vec<f32>,
    gw: usize,
    /// Developed with the picture (restored): [`blend`] mixes by the mask
    /// again; else `img` is the final value under the mask.
    restored: bool,
    /// [`blend`] has run: `img` holds the picture as it was before it, where
    /// the mask is positive.
    blended: bool,
    /// The cores' samples as the layer drew them (`(index into img, value)`),
    /// for [`carry_cores`]; empty unless asked.
    cores: Vec<(usize, f32)>,
    /// `STREHL_GLINT_LAYER_RESTORE=split`: the excess over the cap taken out
    /// of [`Self::img`] before the development (`(index into img, excess)`),
    /// added back unfiltered by [`blend`]; empty unless asked.
    excess: Vec<(usize, f32)>,
    /// [`RIM_ENV`]: [`smooth_chroma`] keeps red and blue near [`Self::excess`].
    rim: bool,
    /// With the work cut ([`CUT_ENV`]): the [`optical_restore::EXTRA_TILE`]
    /// tiles of [`Self::img`] that hold a masked sample (`read`: all that
    /// [`blend`] and [`Layered::unlayered`] read), and those within the
    /// chroma smoothing's reach of one (`developed`: what the smoothing of
    /// `read` reads, so what the restoration must give).
    tiles: Option<Tiles>,
}

struct Tiles {
    read: Vec<bool>,
    developed: Vec<bool>,
}

impl Layered {
    pub fn rows(&self, mw: usize) -> usize {
        self.img.len() / (3 * mw)
    }

    /// The rows for the optical restoration, with the tiles it must give.
    pub fn extra(&mut self) -> optical_restore::Extra<'_> {
        optical_restore::Extra {
            img: &mut self.img,
            y0: self.y0,
            wanted: self.tiles.as_ref().map(|t| t.developed.as_slice()),
        }
    }

    /// The picture without the layer at pixel `i` (row-major, width `mw`),
    /// from the blended picture `rgb` and what [`blend`] kept: the samples
    /// the development is measured on, so that the layer moves no global
    /// statistic (the tone's white, the gamut knee, the ground key).
    pub fn unlayered(&self, rgb: &[f32], mw: usize, i: usize) -> [f32; 3] {
        let (y, x) = (i / mw, i % mw);
        let from = if self.blended
            && y >= self.y0
            && y < self.y0 + self.rows(mw)
            && self.mask[(y / 2) * self.gw + x / 2] > 0.0
        {
            &self.img[3 * ((y - self.y0) * mw + x)..]
        } else {
            &rgb[3 * i..]
        };
        [from[0], from[1], from[2]]
    }
}

/// The finished layer's mask and target on the interleaved picture `rgb`
/// (`2 gw x 2 gh x 3`, [`colour_carry::interleave`]'s layout): the
/// election's merged planes `raw` (raw units, 0 at black) give the cores,
/// `white` is the white level in those units, and `norm` puts a folded
/// plane's raw value on the picture's scale, as the picture's own planes
/// were. `before`: made before the restoration, to be developed with the
/// picture. `None` when there is no layer or its mask is empty.
pub(super) fn layered(
    rgb: &[f32],
    gw: usize,
    gh: usize,
    raw: &[Vec<f32>],
    white: f32,
    norm: impl Fn(usize, f32) -> f32 + Sync,
    before: bool,
) -> Result<Option<Layered>> {
    let Some(r) = ready().take() else {
        return Ok(None);
    };
    let t0 = Instant::now();
    let mut phase = tracer();
    let s = r.settings;
    let n = gw * gh;
    ensure!(
        r.w == gw
            && r.h == gh
            && rgb.len() == 4 * n * 3
            && r.g.len() == colour_carry::PLANES
            && raw.len() == colour_carry::PLANES
            && raw.iter().all(|p| p.len() == n),
        "glint layer: a layer of {} x {} for a picture of {gw} x {gh}",
        r.w,
        r.h
    );
    let g = &r.g;
    let ye: Vec<f32> = (0..n)
        .into_par_iter()
        .map(|i| 0.5 * (raw[1][i] + raw[2][i]))
        .collect();
    let yg: Vec<f32> = (0..n)
        .into_par_iter()
        .map(|i| 0.5 * (g[1][i] + g[2][i]))
        .collect();
    let (body, subject) = body_level(&ye, gw, gh, window::handed_subject());
    window::note_subject(subject);
    let lo = 0.5 * s.core;
    let bright = s.bright * white;
    let ramp_at = |i: usize, lead: f32| ((lead / body[i] - lo) / (s.core - lo)).clamp(0.0, 1.0);
    let mut core: Vec<f32> = (0..n)
        .into_par_iter()
        .map(|i| {
            if r.den[i] <= 0.0 || body[i] <= 0.0 {
                return 0.0;
            }
            let k = match s.test {
                CoreTest::Election => ramp_at(i, ye[i]),
                CoreTest::Either => ramp_at(i, ye[i].max(yg[i])),
                // The layer may draw the glint brighter (compact) than
                // the election, but only where the election holds the
                // light: at least half the core's level, ramping in from
                // a quarter.
                CoreTest::Held => {
                    let hold =
                        ((ye[i] / body[i] - 0.25 * s.core) / (0.25 * s.core)).clamp(0.0, 1.0);
                    ramp_at(i, ye[i].max(yg[i])) * hold
                }
            };
            if bright > 0.0 {
                k * ((ye[i] - 0.5 * bright) / (0.5 * bright)).clamp(0.0, 1.0)
            } else {
                k
            }
        })
        .collect();
    let candidates = core.iter().filter(|v| **v > 0.0).count();
    // Light conservation: around a core the layer may rearrange the
    // election's light, not add to it.
    let mut refused = 0usize;
    if s.conserve > 0.0 {
        let rr = s.radius + 2;
        let bg = box_filter(&yg, gw, gh, rr);
        let be = box_filter(&ye, gw, gh, rr);
        let (c, top) = (s.conserve, 1.25 * s.conserve);
        core.par_iter_mut().enumerate().for_each(|(i, k)| {
            if *k <= 0.0 {
                return;
            }
            let q = if be[i] > 0.0 {
                bg[i] / be[i]
            } else {
                f32::INFINITY
            };
            *k *= ((top - q) / (top - c)).clamp(0.0, 1.0);
        });
        refused = core.iter().filter(|v| **v <= 0.0).count() - (n - candidates);
    }
    // What the merge holds as one shot shows it, and the layer does not, is no glint
    // of the layer's: nothing grows from it, and nothing is drawn over it.
    let witness = r.seen.near.len() == n && r.seen.near.iter().any(|v| *v > 0.0);
    if s.lines && !witness {
        // Asked for, and the picture would be the plain layer's without a word.
        let why = format!(
            "none of the {} shots left a word on what it shows",
            r.frames
        );
        eprintln!("{}", glint_spare::nothing(&why));
    }
    let spared = (s.lines && witness).then(|| {
        let (merge, drawn) = (glint_spare::colours(raw), glint_spare::colours(&r.g));
        glint_spare::guard(&r.seen, &merge, &drawn, gw, gh)
    });
    if let Some(spared) = &spared {
        core.par_iter_mut()
            .zip(spared)
            .for_each(|(k, g)| *k *= 1.0 - *g);
    }
    let cores = core.iter().filter(|v| **v >= 1.0).count();
    let grown = max_filter(&core, gw, gh, s.radius);
    let mut mask = box_filter(&grown, gw, gh, s.radius / 2);
    // No weight arrived: nothing to blend.
    mask.par_iter_mut()
        .zip(r.den.par_iter())
        .for_each(|(m, d)| {
            if *d <= 0.0 {
                *m = 0.0;
            }
        });
    if let Some(spared) = &spared {
        let (mut under, mut kept) = (0f64, 0f64);
        for (m, g) in mask.iter_mut().zip(spared) {
            under += f64::from(*m);
            kept += f64::from(*m * *g);
            *m *= 1.0 - *g;
        }
        eprintln!(
            "glint layer     : what one shot vouches for is spared: no glint grows from it, and \
             {:.2} % of what the others would draw is left ({SPARE_ENV})",
            100.0 * kept / under.max(1.0)
        );
        phase("spared");
    }
    let touched = mask.iter().filter(|m| **m > 0.0).count();
    let kcore = max_filter(&core, gw, gh, 1);
    phase("mask (body level, cores, conservation, growth)");
    if let Ok(prefix) = std::env::var(DUMP_ENV)
        && !prefix.trim().is_empty()
    {
        let bytes = |v: &[f32]| v.iter().flat_map(|x| x.to_le_bytes()).collect::<Vec<u8>>();
        std::fs::write(format!("{prefix}-mask.f32"), bytes(&mask))?;
        std::fs::write(format!("{prefix}-g.f32"), bytes(&yg))?;
        std::fs::write(format!("{prefix}-core.f32"), bytes(&core))?;
        std::fs::write(format!("{prefix}-e.f32"), bytes(&ye))?;
        std::fs::write(format!("{prefix}-body.f32"), bytes(&body))?;
        std::fs::write(
            format!("{prefix}.json"),
            format!(
                "{{\"w\":{gw},\"h\":{gh},\"subject\":{subject},\"white\":{white},\"frames\":{}}}",
                r.frames
            ),
        )?;
    }
    let rows_hit: Vec<usize> = (0..gh)
        .into_par_iter()
        .filter(|py| mask[py * gw..(py + 1) * gw].iter().any(|m| *m > 0.0))
        .collect();
    // Made before the restoration, to be developed with the picture.
    let restored = before;
    let mw = 2 * gw;
    let mh = 2 * gh;
    let (y0, y1) = match (rows_hit.first(), rows_hit.last()) {
        (Some(a), Some(b)) => (
            (2 * a).saturating_sub(MARGIN) / 64 * 64,
            (2 * b + 2 + MARGIN).min(mh),
        ),
        _ => (0, 0),
    };
    eprintln!(
        "glint layer     : {} frames; {cores} core samples ({candidates} candidates at least {} x \
         the body level{}; {refused} refused by light conservation{}), {:.2} % of the picture to \
         be blended ({touched} samples, rows {y0}..{y1}), subject level {subject:.1}; {:.1} s",
        r.frames,
        s.core,
        if bright > 0.0 {
            format!(" and {bright:.0} raw")
        } else {
            String::new()
        },
        if s.conserve > 0.0 {
            format!(" at {} x", s.conserve)
        } else {
            " off".to_string()
        },
        100.0 * touched as f64 / n as f64,
        t0.elapsed().as_secs_f64()
    );
    if touched == 0 {
        return Ok(None);
    }
    let table: [[usize; 3]; 4] = std::array::from_fn(|site| {
        let (dx, dy) = BAND_PLANE_OFFSETS[site];
        std::array::from_fn(|c| colour_carry::plane_of(dx, dy, c))
    });
    let site_of = |x: usize, y: usize| {
        BAND_PLANE_OFFSETS
            .iter()
            .position(|&o| o == (x % 2, y % 2))
            .expect("quad site")
    };
    let rows = y1 - y0;
    // With the work cut: the tiles of the rows that are read, and those the
    // development of them reads (the chroma smoothing's radius further).
    let tiles = s.cut.then(|| Tiles {
        read: mask_tiles(&mask, gw, gh, y0, rows, 0),
        developed: mask_tiles(
            &mask,
            gw,
            gh,
            y0,
            rows,
            axial_colour::gaussian_taps(colour_carry::CHROMA_SIGMA).0,
        ),
    });
    let tw = mw.div_ceil(optical_restore::EXTRA_TILE);
    let read_near = tiles.as_ref().map(|t| {
        optical_restore::grow_tiles(&t.read, tw, rows.div_ceil(optical_restore::EXTRA_TILE), 1)
    });
    phase("rows and tiles");
    let mut img = rgb[y0 * mw * 3..y1 * mw * 3].to_vec();
    // The layer on the picture's scale, per sample of the window.
    let lval = |x: usize, y: usize, c: usize| {
        let i = (y / 2) * gw + x / 2;
        let plane = table[site_of(x, y)][c];
        norm(plane, g[plane][i])
    };
    // The ring's low-pass excess of the picture over the layer, per channel;
    // with the work cut, on the tiles read (and the difference on those
    // grown by one, all the blur reads: the same bits there).
    const T: usize = optical_restore::EXTRA_TILE;
    // With the work cut, `near_mask` once per quad (the quads within two of a
    // masked one: the same test), not per sample and channel.
    let near_q: Option<Vec<f32>> = (s.ring == Ring::LowPass && s.cut).then(|| {
        let hit: Vec<f32> = mask
            .par_iter()
            .map(|m| f32::from(u8::from(*m > 0.0)))
            .collect();
        max_filter(&hit, gw, gh, 2)
    });
    let excess: Option<[Vec<f32>; 3]> = (s.ring == Ring::LowPass).then(|| {
        std::array::from_fn(|c| {
            let d_at = |x: usize, yy: usize| {
                let y = y0 + yy;
                let near = match &near_q {
                    Some(q) => q[(y / 2) * gw + x / 2] > 0.0,
                    None => mask[(y / 2) * gw + x / 2] > 0.0 || near_mask(&mask, gw, gh, x, y, 4),
                };
                if near {
                    img[(yy * mw + x) * 3 + c] - lval(x, y, c)
                } else {
                    0.0
                }
            };
            match (&tiles, &read_near) {
                (Some(t), Some(near)) => {
                    // Only the tiles the blur reads (zeroed elsewhere, as
                    // the difference is there: no sample within reach of
                    // the mask).
                    let mut d = vec![0f32; rows * mw];
                    d.par_chunks_mut(mw).enumerate().for_each(|(yy, row)| {
                        let ty = yy / T;
                        for tx in (0..tw).filter(|tx| near[ty * tw + tx]) {
                            let x1 = ((tx + 1) * T).min(mw);
                            for (x, v) in row.iter_mut().enumerate().take(x1).skip(tx * T) {
                                *v = d_at(x, yy);
                            }
                        }
                    });
                    axial_colour::blur_where(&d, mw, rows, f64::from(s.ring_sigma), &t.read, T)
                }
                _ => {
                    let d: Vec<f32> = (0..rows * mw)
                        .into_par_iter()
                        .map(|k| d_at(k % mw, k / mw))
                        .collect();
                    axial_colour::blur(&d, mw, rows, f64::from(s.ring_sigma))
                }
            }
        })
    });
    phase("the ring's low-pass excess");
    img.par_chunks_mut(mw * 3)
        .enumerate()
        .for_each(|(yy, row)| {
            let y = y0 + yy;
            for x in 0..mw {
                let i = (y / 2) * gw + x / 2;
                let m = mask[i];
                if m <= 0.0 {
                    continue;
                }
                let k = kcore[i];
                for c in 0..3 {
                    let gv = lval(x, y, c);
                    let p = &mut row[3 * x + c];
                    let t = if k >= 1.0 {
                        gv
                    } else {
                        match s.ring {
                            Ring::Layer => gv,
                            // In the ring the layer may only take light away
                            // (the election's disc), never add it.
                            Ring::Min => k * gv + (1.0 - k) * gv.min(*p),
                            Ring::LowPass => {
                                let e = excess.as_ref().expect("low-pass excess")[c][yy * mw + x];
                                k * gv + (1.0 - k) * (*p - e.max(0.0))
                            }
                        }
                    };
                    *p += m * (t - *p);
                }
            }
        });
    phase("the target blended in");
    // `STREHL_GLINT_LAYER_RESTORE=ring`: the cores as drawn, put back after
    // the restoration (carry_cores).
    let cores: Vec<(usize, f32)> = if before && s.carry_cores {
        (0..rows * mw)
            .filter(|k| {
                let (x, y) = (k % mw, y0 + k / mw);
                kcore[(y / 2) * gw + x / 2] >= 1.0
            })
            .flat_map(|k| (0..3).map(move |c| 3 * k + c))
            .map(|j| (j, img[j]))
            .collect()
    } else {
        Vec::new()
    };
    // `STREHL_GLINT_LAYER_RESTORE=split`: under the mask, each channel's
    // sample above `split` times its local body level (GR1's, measured on
    // these rows, never below the restoration's root offset) is cut to that
    // cap; the excess waits for blend, unfiltered.
    let excess: Vec<(usize, f32)> = if before && s.split > 0.0 {
        let t1 = Instant::now();
        let floor: [f32; 3] =
            std::array::from_fn(|c| norm(table[0][c], optical_restore::ROOT_OFFSET_DN));
        let e = split_peaks(
            &mut img,
            mw,
            y0,
            &mask,
            gw,
            s.split,
            floor,
            read_near.as_deref(),
        );
        eprintln!(
            "glint layer     : split at {} x the local body level (RESTORE=split): {} samples \
             carried around the development{}; {:.1} s",
            s.split,
            e.len(),
            if s.rim {
                ", red and blue as measured near them (STREHL_GLINT_LAYER_RIM)"
            } else {
                ""
            },
            t1.elapsed().as_secs_f64()
        );
        e
    } else {
        Vec::new()
    };
    Ok(Some(Layered {
        y0,
        img,
        mask,
        gw,
        restored,
        blended: false,
        cores,
        excess,
        rim: s.rim,
        tiles,
    }))
}

/// `STREHL_FOLD_TRACE=1`: the time of one of the layer's steps after the
/// fold, since `t`.
pub(super) fn trace(what: &str, t: Instant) {
    if super::fold_trace::requested().unwrap_or(false) {
        eprintln!(
            "glint trace     : {what} {:.0} ms",
            t.elapsed().as_secs_f64() * 1e3
        );
    }
}

/// `STREHL_FOLD_TRACE=1`: a closure that prints each named phase's time
/// since the last (the glint layer's work after the fold).
fn tracer() -> impl FnMut(&str) {
    let on = super::fold_trace::requested().unwrap_or(false);
    let mut last = Instant::now();
    move |what: &str| {
        if on {
            eprintln!(
                "glint trace     : {what} {:.0} ms",
                last.elapsed().as_secs_f64() * 1e3
            );
        }
        last = Instant::now();
    }
}

/// The [`optical_restore::EXTRA_TILE`] tiles of the picture's rows
/// `y0..y0 + rows` (`2 gw` wide) holding a master sample within `pad` px of
/// one under the mask (plane grid, `gw x gh`).
fn mask_tiles(mask: &[f32], gw: usize, gh: usize, y0: usize, rows: usize, pad: usize) -> Vec<bool> {
    const T: usize = optical_restore::EXTRA_TILE;
    let (mw, mh) = (2 * gw, 2 * gh);
    let (tw, th) = (mw.div_ceil(T), rows.div_ceil(T));
    (0..tw * th)
        .into_par_iter()
        .map(|i| {
            let (tx, ty) = (i % tw, i / tw);
            let (xa, xb) = ((tx * T).saturating_sub(pad), ((tx + 1) * T + pad).min(mw));
            let (ya, yb) = (
                (y0 + ty * T).saturating_sub(pad),
                (y0 + ((ty + 1) * T).min(rows) + pad).min(mh),
            );
            (ya / 2..yb.div_ceil(2))
                .any(|qy| (xa / 2..xb.div_ceil(2)).any(|qx| mask[qy * gw + qx] > 0.0))
        })
        .collect()
}

/// `STREHL_GLINT_LAYER_RESTORE=split`: in the interleaved rows `img`
/// (`mw` wide, first row `y0` of the picture), every sample under `mask`
/// (plane grid, `gw` wide) above `k` times its channel's local body level
/// (`optical_restore::body_blocks` on these rows, at least `floor[c]`) is
/// set to that cap. Returns the excess taken, `(index into img, excess)`.
/// `near`: with the work cut, the [`optical_restore::EXTRA_TILE`] tiles
/// within one of a masked sample; the body level's medians are taken there
/// only (a sample's level reads the blocks within two of its own, less than
/// a tile: the same bits).
#[allow(clippy::too_many_arguments)]
fn split_peaks(
    img: &mut [f32],
    mw: usize,
    y0: usize,
    mask: &[f32],
    gw: usize,
    k: f32,
    floor: [f32; 3],
    near: Option<&[bool]>,
) -> Vec<(usize, f32)> {
    const T: usize = optical_restore::EXTRA_TILE;
    let rows = img.len() / (3 * mw);
    let tw = mw.div_ceil(T);
    let mut out = Vec::new();
    for (c, &floor) in floor.iter().enumerate() {
        let (g, bw, bh) = match near {
            // Two blocks to a tile side (`EXTRA_TILE`).
            Some(near) => optical_restore::body_blocks_where(img, mw, rows, c, |bx, by| {
                near[(by / 2) * tw + bx / 2]
            }),
            None => {
                let x: Vec<f32> = img.par_chunks_exact(3).map(|p| p[c]).collect();
                optical_restore::body_blocks(&x, mw, rows)
            }
        };
        let src: &[f32] = img;
        let taken: Vec<(usize, f32, f32)> = (0..rows * mw)
            .into_par_iter()
            .filter_map(|i| {
                let (xx, yy) = (i % mw, i / mw);
                // (`near` holds every masked sample's tile.)
                if near.is_some_and(|t| !t[(yy / T) * tw + xx / T])
                    || mask[((y0 + yy) / 2) * gw + xx / 2] <= 0.0
                {
                    return None;
                }
                let x = src[3 * i + c];
                let cap = k * optical_restore::body_at(&g, bw, bh, xx, yy).max(floor);
                (x > cap).then(|| (3 * i + c, cap, x - cap))
            })
            .collect();
        for &(j, cap, e) in &taken {
            img[j] = cap;
            out.push((j, e));
        }
    }
    out
}

/// `STREHL_GLINT_LAYER_RESTORE=ring`: after the restoration, the layer's
/// cores take back the values it drew, so the restoration's filters do not
/// widen the glints it compacted; the ring stays restored. A no-op otherwise.
pub(super) fn carry_cores(l: &mut Layered) {
    for &(j, v) in &l.cores {
        l.img[j] = v;
    }
}

/// The colour carry's chroma smoothing of the layer's rows (`mw` wide), as
/// the picture's: on the tiles read when the work is cut (the same bits
/// there), else on every sample.
pub(super) fn smooth_chroma(l: &mut Layered, mw: usize) {
    smooth_chroma_but(l, mw, RIM_KEEP, RIM_END);
}

/// [`smooth_chroma`] with [`RIM_ENV`]'s zone given.
fn smooth_chroma_but(l: &mut Layered, mw: usize, keep: usize, end: usize) {
    let rows = l.rows(mw);
    let kept = if l.rim {
        near_cut(&l.img, mw, &l.excess, keep, end)
    } else {
        Vec::new()
    };
    match &l.tiles {
        Some(t) => colour_carry::smooth_chroma_where(
            &mut l.img,
            mw,
            rows,
            &t.read,
            optical_restore::EXTRA_TILE,
        ),
        None => colour_carry::smooth_chroma(&mut l.img, mw, rows),
    }
    for (i, k, red, blue) in kept {
        let p = &mut l.img[3 * i..3 * i + 3];
        p[0] += k * (red - p[0]);
        p[2] += k * (blue - p[2]);
    }
}

/// The pixels of the interleaved rows `img` (`mw` wide) nearer than `end`
/// px to a sample in `excess` (indices into `img`), in order: `(pixel, how
/// much of the measured colour it keeps, its red, its blue)`. The share is 1
/// to `keep` px and falls linearly to 0 at `end`, so no edge is drawn where
/// the smoothing takes over.
fn near_cut(
    img: &[f32],
    mw: usize,
    excess: &[(usize, f32)],
    keep: usize,
    end: usize,
) -> Vec<(usize, f32, f32, f32)> {
    let rows = img.len() / (3 * mw);
    let mut cut = vec![false; rows * mw];
    let mut touched = vec![false; rows];
    for &(j, _) in excess {
        cut[j / 3] = true;
        touched[j / 3 / mw] = true;
    }
    let r = end;
    let far = r * r;
    // The squared distance along the row to its nearest cut sample, a byte
    // each: the layer can span the whole picture.
    let far8 = u8::try_from(far).expect("a zone under 16 px");
    let mut along = vec![far8; rows * mw];
    along
        .par_chunks_mut(mw)
        .zip(cut.par_chunks(mw))
        .zip(touched.par_iter())
        .filter(|(_, t)| **t)
        .for_each(|((a, c), _)| {
            for x in (0..mw).filter(|x| c[*x]) {
                for (xx, v) in a
                    .iter_mut()
                    .enumerate()
                    .take((x + r).min(mw))
                    .skip((x + 1).saturating_sub(r))
                {
                    *v = (*v).min(xx.abs_diff(x).pow(2) as u8);
                }
            }
        });
    (0..rows)
        .into_par_iter()
        .flat_map_iter(|y| {
            let near: Vec<usize> = ((y + 1).saturating_sub(r)..(y + r).min(rows))
                .filter(|yy| touched[*yy])
                .collect();
            let along = &along;
            (0..if near.is_empty() { 0 } else { mw }).filter_map(move |x| {
                let d2 = near
                    .iter()
                    .map(|yy| usize::from(along[yy * mw + x]) + yy.abs_diff(y).pow(2))
                    .min()?;
                (d2 < far).then(|| {
                    let d = (d2 as f32).sqrt();
                    let k = ((r as f32 - d) / (r - keep) as f32).min(1.0);
                    let i = y * mw + x;
                    (i, k, img[3 * i], img[3 * i + 2])
                })
            })
        })
        .collect()
}

/// Whether any quad within `r` master px of `(x, y)` is under the mask
/// (the ring's low-pass reads that far).
#[inline]
fn near_mask(mask: &[f32], gw: usize, gh: usize, x: usize, y: usize, r: usize) -> bool {
    let (qx, qy) = (x / 2, y / 2);
    let q = r.div_ceil(2);
    for yy in qy.saturating_sub(q)..(qy + q + 1).min(gh) {
        for xx in qx.saturating_sub(q)..(qx + q + 1).min(gw) {
            if mask[yy * gw + xx] > 0.0 {
                return true;
            }
        }
    }
    false
}

/// Take the layered picture into `rgb` (`mw` wide) where the mask is
/// positive: `p + m (b - p)` when it was developed with the picture, else
/// `b` (already `p + m (t - p)`). Every other sample keeps its bits.
pub(super) fn blend(rgb: &mut [f32], mw: usize, l: &mut Layered) {
    assert!(!l.blended, "the glint layer is blended once");
    // `RESTORE=split`: the peaks' excess, unfiltered, on the developed body.
    for &(j, e) in &l.excess {
        l.img[j] += e;
    }
    l.excess = Vec::new();
    let rows = l.rows(mw);
    let gw = l.gw;
    let (mask, restored, y0) = (&l.mask, l.restored, l.y0);
    rgb[y0 * mw * 3..(y0 + rows) * mw * 3]
        .par_chunks_mut(mw * 3)
        .zip(l.img.par_chunks_mut(mw * 3))
        .enumerate()
        .for_each(|(yy, (row, b))| {
            let y = y0 + yy;
            for x in 0..mw {
                let m = mask[(y / 2) * gw + x / 2];
                if m <= 0.0 {
                    continue;
                }
                for c in 0..3 {
                    let p = &mut row[3 * x + c];
                    let was = *p;
                    if restored {
                        *p += m * (b[3 * x + c] - *p);
                    } else {
                        *p = b[3 * x + c];
                    }
                    // Keep the picture as it was, for Layered::unlayered.
                    b[3 * x + c] = was;
                }
            }
        });
    l.blended = true;
}

#[cfg(test)]
pub(super) mod tests {
    use super::*;

    /// The layer is one for the whole process, and every render in it reads it. So a
    /// test that sets it runs in a process of its own. True there; elsewhere it runs
    /// the test `name` (its path under `merge_cmd`) in such a process and fails with it.
    pub(in crate::merge_cmd) fn alone(name: &str) -> bool {
        crate::test_alone::alone(&format!("merge_cmd::{name}"))
    }

    /// [`alone`], with what the process said; nothing in that process itself.
    pub(in crate::merge_cmd) fn said_alone(name: &str) -> Option<String> {
        const ALONE: &str = "GLINT_TEST_ALONE";
        if std::env::var_os(ALONE).is_some_and(|v| v == name) {
            return None;
        }
        let out = std::process::Command::new(std::env::current_exe().unwrap())
            .args(["--exact", &format!("merge_cmd::{name}")])
            .args(["--include-ignored", "--nocapture"])
            .env(ALONE, name)
            .output()
            .expect("the child runs");
        let said = String::from_utf8_lossy(&out.stdout);
        let why = String::from_utf8_lossy(&out.stderr);
        println!("{said}{why}");
        assert!(
            out.status.success() && said.contains("1 passed; 0 failed"),
            "{name} failed in its own process"
        );
        Some(format!("{said}{why}"))
    }

    /// Forget what the shots left of the lines, as a render that kept nothing.
    pub(in crate::merge_cmd) fn forget_lines() {
        layer().as_mut().expect("a layer").seen = glint_spare::Seen::default();
    }

    /// A layer of today's settings that takes `w` by `h` frames ([`add`]).
    pub(in crate::merge_cmd) fn start(w: usize, h: usize, lines: bool, ring: Ring, radius: usize) {
        *layer() = Some(Layer {
            w,
            h,
            settings: Settings {
                radius,
                lines,
                conserve: CONSERVE,
                test: CoreTest::Held,
                ..settings_for(ring, false)
            },
            num: Vec::new(),
            den: Vec::new(),
            planes: colour_carry::PLANES,
            frames: 0,
            weights: Vec::new(),
            device: false,
            seen: glint_spare::Seen::default(),
        });
    }

    fn settings_for(ring: Ring, restore: bool) -> Settings {
        Settings {
            power: 4,
            core: CORE,
            radius: 0,
            ring,
            ring_sigma: RING_SIGMA,
            weight: WEIGHT_EXCESS,
            bright: 0.0,
            conserve: 0.0,
            test: CoreTest::Election,
            restore,
            carry_cores: false,
            split: 0.0,
            cut: true,
            rim: false,
            lines: false,
            asked: true,
        }
    }

    #[test]
    fn cell_weights_sum_the_neighbourhood_then_take_the_power() {
        // 3 x 2 cells; the centre-top cell's clamped 3 x 3 sum.
        let e = [1.0f32, 2.0, 3.0, 4.0, 5.0, 6.0];
        let w1 = cell_weights(&e, None, 3, 2, 1, WEIGHT_ENERGY, 0.0);
        // cell (0, 1): rows 0, 0, 1 (clamped) x columns 0, 1, 2
        let s = 2.0 * (1.0 + 2.0 + 3.0) + (4.0 + 5.0 + 6.0);
        assert_eq!(w1[1], s * SCALE);
        let w2 = cell_weights(&e, None, 3, 2, 2, WEIGHT_ENERGY, 0.0);
        assert_eq!(w2[1], (s * SCALE) * (s * SCALE));
        // the cap
        let big = [1.0e20f32; 6];
        assert!(
            cell_weights(&big, None, 3, 2, 4, WEIGHT_ENERGY, 0.0)
                .iter()
                .all(|v| *v == W_MAX)
        );
    }

    #[test]
    fn the_noise_normalised_weight_does_not_grow_with_brightness() {
        // Pure noise: energy proportional to the variance, at any level. A
        // frame 100 times brighter (variance 100 times) weighs the same.
        let (cw, ch) = (3, 3);
        let dim_e = vec![0.76f32; cw * ch];
        let dim_v = vec![1.0f32; cw * ch];
        let bright_e = vec![76.0f32; cw * ch];
        let bright_v = vec![100.0f32; cw * ch];
        let a = cell_weights(&dim_e, Some(&dim_v), cw, ch, 4, WEIGHT_SNR, 0.0);
        let b = cell_weights(&bright_e, Some(&bright_v), cw, ch, 4, WEIGHT_SNR, 0.0);
        for (x, y) in a.iter().zip(&b) {
            assert!((x / y - 1.0).abs() < 1e-5, "{x} {y}");
        }
        // The raw energy weight would prefer the bright frame by 100^4.
        let ra = cell_weights(&dim_e, None, cw, ch, 4, WEIGHT_ENERGY, 0.0);
        let rb = cell_weights(&bright_e, None, cw, ch, 4, WEIGHT_ENERGY, 0.0);
        assert!(rb[4] > 1e7 * ra[4]);
        // A sharp frame (energy well above its noise) outweighs both.
        let sharp_e = vec![20.0f32; cw * ch];
        let s = cell_weights(&sharp_e, Some(&dim_v), cw, ch, 4, WEIGHT_SNR, 0.0);
        assert!(s[4] > 1e5 * b[4]);
        // No variance: no weight.
        assert_eq!(
            cell_weights(&dim_e, Some(&[0.0; 9]), cw, ch, 4, WEIGHT_SNR, 0.0)[4],
            0.0
        );
    }

    #[test]
    fn the_excess_weight_ignores_noise_and_keeps_signal() {
        // Noise alone (energy at its expectation, any brightness): no
        // weight. A sharp frame's energy above it: weight, whatever its noise.
        let kv = noise_factor();
        let k0 = kv / 1.25;
        assert!((0.70..0.80).contains(&k0), "{k0}");
        let (cw, ch) = (3, 3);
        for level in [1.0f32, 100.0, 6400.0] {
            let e = vec![k0 * level; cw * ch];
            let v = vec![level; cw * ch];
            let w = cell_weights(&e, Some(&v), cw, ch, 4, WEIGHT_EXCESS, kv);
            assert!(w.iter().all(|x| *x == 0.0), "{level}");
        }
        // The fused, in-focus frame (noise 6400 x) with a sharp glint beats
        // a defocused frame with a little structure at the long frame's noise.
        let fused = cell_weights(
            &[k0 * 6400.0 + 5.0e5; 9],
            Some(&[6400.0; 9]),
            cw,
            ch,
            4,
            WEIGHT_EXCESS,
            kv,
        );
        let soft = cell_weights(
            &[k0 * 100.0 + 50.0; 9],
            Some(&[100.0; 9]),
            cw,
            ch,
            4,
            WEIGHT_EXCESS,
            kv,
        );
        assert!(fused[4] > 1e6 * soft[4], "{} {}", fused[4], soft[4]);
    }

    /// Lane glint-ship: a frame added through its prepared weights
    /// (`add_cells`, runs of zero weight skipped) leaves the layer's totals
    /// bit-identical to `add`'s, NaN samples (a gather's uncovered edge)
    /// included, over three frames; the plane is not a whole number of cells.
    #[test]
    fn adding_prepared_weights_equals_adding_the_frame() {
        if !alone("glint_layer::tests::adding_prepared_weights_equals_adding_the_frame") {
            return;
        }
        let (w, h, planes) = (8 * 9 + 5, 8 * 7 + 3, 3);
        let (cw, ch) = (w / CELL, h / CELL);
        let kv = noise_factor();
        // Per frame: its planes, noise variance and cell energies.
        type Frame = (Vec<Vec<f32>>, Vec<f32>, Vec<f32>);
        let frames: Vec<Frame> = (0..3usize)
            .map(|f| {
                let p: Vec<Vec<f32>> = (0..planes)
                    .map(|q| {
                        (0..w * h)
                            .map(|i| {
                                if f == 1 && q == 2 && (i == 3 * w + 70 || i == 40 * w + 9) {
                                    f32::NAN
                                } else {
                                    ((i * 7 + q * 13 + f * 31) % 97) as f32 * 0.5 - 4.0
                                }
                            })
                            .collect()
                    })
                    .collect();
                let var = vec![1.0f32; w * h];
                // Energy above the noise in a band of cells that moves with
                // the frame; noise alone (weight 0) elsewhere.
                let e0: Vec<f32> = (0..cw * ch)
                    .map(|c| {
                        let x = c % cw;
                        if x.abs_diff(2 + 3 * f) <= 1 {
                            50.0 + c as f32
                        } else {
                            kv * 0.5
                        }
                    })
                    .collect();
                (p, var, e0)
            })
            .collect();
        let totals = |prepared: bool| {
            let s = settings_for(Ring::Min, true);
            *layer() = Some(Layer {
                w,
                h,
                settings: s,
                num: Vec::new(),
                den: Vec::new(),
                planes,
                frames: 0,
                weights: Vec::new(),
                device: false,
                seen: glint_spare::Seen::default(),
            });
            let mut skipped = 0;
            for (p, var, e0) in &frames {
                let refs: Vec<&[f32]> = p.iter().map(|v| v.as_slice()).collect();
                if prepared {
                    let vc = var_cells(var, w, cw, ch);
                    let cells = cell_weights(e0, Some(&vc), cw, ch, 4, WEIGHT_EXCESS, kv);
                    let skip = skip_cells(&cells, p, w, cw, ch);
                    skipped += skip.iter().filter(|s| **s).count();
                    add_cells(
                        &refs,
                        &FrameCells {
                            cells,
                            skip,
                            lines: None,
                        },
                    );
                } else {
                    add(&refs, var, e0);
                }
            }
            let l = layer().take().expect("the layer");
            (l.num, l.den, l.frames, skipped)
        };
        let (n0, d0, f0, _) = totals(false);
        let (n1, d1, f1, skipped) = totals(true);
        assert_eq!((f0, f1), (3, 3));
        assert!(skipped > 0, "some cells are skipped");
        let bits = |v: &[f32]| v.iter().map(|x| x.to_bits()).collect::<Vec<_>>();
        assert_eq!(bits(&d0), bits(&d1));
        assert!(
            n0[2].iter().any(|v| v.is_nan()),
            "the NaN reaches the totals"
        );
        for (a, b) in n0.iter().zip(&n1) {
            assert_eq!(bits(a), bits(b));
        }
    }

    #[test]
    fn var_cells_average_each_cell_in_order() {
        let (w, h) = (16, 8);
        let var: Vec<f32> = (0..w * h).map(|i| (i % w) as f32).collect();
        let v = var_cells(&var, w, 2, 1);
        assert_eq!(v, vec![3.5, 11.5]);
    }

    #[test]
    fn weight_at_cell_centres_is_the_cell_and_between_is_linear() {
        let cells = [1.0f32, 3.0, 5.0, 7.0];
        let (cw, ch) = (2, 2);
        // centres at 3.5 and 11.5: pixels 3/4 straddle the first centre
        assert_eq!(weight_at(&cells, cw, ch, 0, 0), 1.0);
        assert_eq!(weight_at(&cells, cw, ch, 15, 15), 7.0);
        // halfway between the two top cells (x 7.5) on the top row
        let a = weight_at(&cells, cw, ch, 7, 0);
        let b = weight_at(&cells, cw, ch, 8, 0);
        assert!(a > 1.0 && a < 2.0 && b > 2.0 && b < 3.0, "{a} {b}");
    }

    #[test]
    fn filters_keep_exact_zeros_and_grow_by_the_radius() {
        let (w, h) = (9, 7);
        let mut v = vec![0f32; w * h];
        v[3 * w + 4] = 1.0;
        let g = max_filter(&v, w, h, 2);
        for y in 0..h {
            for x in 0..w {
                let inside = x.abs_diff(4) <= 2 && y.abs_diff(3) <= 2;
                assert_eq!(g[y * w + x], if inside { 1.0 } else { 0.0 }, "{x} {y}");
            }
        }
        let b = box_filter(&g, w, h, 1);
        assert_eq!(b[0], 0.0);
        assert_eq!(b[3 * w + 4], 1.0);
    }

    /// A 24 x 24 quad layer whose glint (quad 12, 12) the election holds
    /// too, at `ye` there and `body` elsewhere; the layer is `lg` everywhere
    /// but the glint, where it is `lg_core`.
    fn ready_with(
        s: Settings,
        body: f32,
        ye: f32,
        lg: f32,
        lg_core: f32,
    ) -> (usize, Vec<Vec<f32>>) {
        let gw = 24;
        let n = gw * gw;
        let at = 12 * gw + 12;
        let raw: Vec<Vec<f32>> = (0..colour_carry::PLANES)
            .map(|_| {
                let mut v = vec![body; n];
                v[at] = ye;
                v
            })
            .collect();
        let g: Vec<Vec<f32>> = (0..colour_carry::PLANES)
            .map(|_| {
                let mut v = vec![lg; n];
                v[at] = lg_core;
                v
            })
            .collect();
        *ready() = Some(Ready {
            w: gw,
            h: gw,
            g,
            den: vec![1.0; n],
            frames: 1,
            settings: s,
            seen: glint_spare::Seen::default(),
        });
        (gw, raw)
    }

    #[test]
    fn the_layer_changes_only_samples_under_the_mask() {
        if !alone("glint_layer::tests::the_layer_changes_only_samples_under_the_mask") {
            return;
        }
        for restore in [false, true] {
            let mut s = settings_for(Ring::Min, restore);
            s.radius = 2;
            let (gw, raw) = ready_with(s, 1.0, 100.0, 0.5, 60.0);
            let base: Vec<f32> = (0..4 * gw * gw * 3).map(|i| 1.0 + (i % 7) as f32).collect();
            let mut rgb = base.clone();
            let mut l = layered(&rgb, gw, gw, &raw, 1.0, |_, v| v, restore)
                .unwrap()
                .expect("a mask");
            blend(&mut rgb, 2 * gw, &mut l);
            let mw = 2 * gw;
            let mut changed = 0;
            for y in 0..2 * gw {
                for x in 0..mw {
                    // what the development is measured on: the picture as it was
                    let was = l.unlayered(&rgb, mw, y * mw + x);
                    for (c, v) in was.iter().enumerate() {
                        let k = (y * mw + x) * 3 + c;
                        assert_eq!(v.to_bits(), base[k].to_bits(), "{x} {y}");
                    }
                    let m = l.mask[(y / 2) * gw + x / 2];
                    for c in 0..3 {
                        let k = (y * mw + x) * 3 + c;
                        if m <= 0.0 {
                            assert_eq!(rgb[k].to_bits(), base[k].to_bits(), "{x} {y}");
                        } else if rgb[k] != base[k] {
                            changed += 1;
                        }
                    }
                }
            }
            assert!(changed > 0);
            // taken: a second call is a no-op
            assert!(
                layered(&rgb, gw, gw, &raw, 1.0, |_, v| v, restore)
                    .unwrap()
                    .is_none()
            );
        }
    }

    const RIM_SIDE: usize = 64;

    /// The layer's rows before their smoothing: a round green glint (red weak
    /// under it) on a flat body, split at 4 x the body in green only, so cut
    /// to 4.35 px from the centre. `dip`: green sinks to nothing in a ring
    /// so far outside the cut, px, as the restoration rings. `noise`: one
    /// frame's, from the A7CR's injected model at ISO 100.
    fn planted_rim(dip: Option<f32>, noise: bool) -> Layered {
        let n = RIM_SIDE;
        let levels = strehl_core::noise::Levels {
            black: 512.0,
            white: 15360.0,
        };
        let model = strehl_core::profile::noise_model_for("ILCE-7CR", Some(100.0), levels);
        let mut state = 1u64;
        let mut uniform = || {
            state = state
                .wrapping_mul(6_364_136_223_846_793_005)
                .wrapping_add(1_442_695_040_888_963_407);
            (state >> 40) as f32 / (1u64 << 24) as f32
        };
        let mut img = vec![0f32; n * n * 3];
        let mut excess = Vec::new();
        for y in 0..n {
            for x in 0..n {
                let d = (x as f32 - 32.0).hypot(y as f32 - 32.0);
                let g = (-d * d / 8.0).exp();
                let i = 3 * (y * n + x);
                img[i] = 0.10 + 0.6 * g;
                img[i + 1] = 0.25 + 8.0 * g;
                img[i + 2] = 0.22 + 0.5 * g;
                if let Some(out) = dip {
                    img[i + 1] -= 0.25 * (-(d - 4.35 - out).powi(2)).exp();
                }
                if noise {
                    use strehl_core::CfaPlane;
                    for (c, p) in [CfaPlane::R, CfaPlane::G1, CfaPlane::B]
                        .into_iter()
                        .enumerate()
                    {
                        let v = &mut img[i + c];
                        let sigma = model.plane(p).sigma(*v * levels.range()) / levels.range();
                        *v += sigma * ((0..12).map(|_| uniform()).sum::<f32>() - 6.0);
                    }
                }
                if img[i + 1] > 1.0 {
                    excess.push((i + 1, img[i + 1] - 1.0));
                    img[i + 1] = 1.0;
                }
            }
        }
        Layered {
            y0: 0,
            img,
            mask: vec![1.0; n * n / 4],
            gw: n / 2,
            restored: true,
            blended: false,
            cores: Vec::new(),
            excess,
            rim: false,
            tiles: None,
        }
    }

    /// [`planted_rim`] smoothed: everywhere (`None`), or but for a zone.
    fn smoothed_rim(dip: Option<f32>, noise: bool, zone: Option<(usize, usize)>) -> Vec<f32> {
        let mut l = planted_rim(dip, noise);
        l.rim = zone.is_some();
        let (keep, end) = zone.unwrap_or((RIM_KEEP, RIM_END));
        smooth_chroma_but(&mut l, RIM_SIDE, keep, end);
        l.img
    }

    /// The distance of each pixel of [`planted_rim`] from the glint's centre.
    fn from_centre() -> impl Iterator<Item = (usize, f32)> {
        (0..RIM_SIDE * RIM_SIDE).map(|i| {
            let (x, y) = ((i % RIM_SIDE) as f32, (i / RIM_SIDE) as f32);
            (3 * i, (x - 32.0).hypot(y - 32.0))
        })
    }

    #[test]
    fn red_and_blue_as_measured_near_the_cut_draw_no_outline() {
        // The defect: red smoothed against the cut green stands up in a ring
        // just inside the plateau's edge, higher than nearer the centre.
        let red = |v: &[f32], d: usize| v[3 * (32 * RIM_SIDE + 32 + d)];
        let measured = planted_rim(None, false).img;
        let was = smoothed_rim(None, false, None);
        assert!(
            red(&was, 4) > 1.5 * red(&measured, 4) && red(&was, 4) > red(&was, 3),
            "the outline: {} {} {}",
            red(&was, 3),
            red(&was, 4),
            red(&measured, 4)
        );
        let now = smoothed_rim(None, false, Some((RIM_KEEP, RIM_END)));
        for d in 0..5 {
            assert_eq!(red(&now, d).to_bits(), red(&measured, d).to_bits(), "{d}");
        }
        for d in 5..12 {
            // Outside the kept pixel the smoothing still takes some red away.
            let off = red(&now, d) - red(&measured, d);
            assert!((-0.08..0.02).contains(&off), "{d}: {off}");
        }
        // Green, and every sample out of the zone's reach, keep their bits.
        for (i, d) in from_centre() {
            for c in 0..3 {
                if c == 1 || d > 4.35 + RIM_END as f32 {
                    assert_eq!(now[i + c].to_bits(), was[i + c].to_bits(), "{d} {c}");
                }
            }
        }
    }

    /// The review's failing input: the first build's zone (3 and 6 px) left
    /// red and blue standing where the restored green dips outside the cut.
    #[test]
    fn the_kept_zone_draws_no_purple_edge_in_the_dip_outside_the_cut() {
        for out in [2.0, 2.5, 3.0, 3.5, 4.0] {
            let purple = |zone| {
                let v = smoothed_rim(Some(out), true, zone);
                from_centre()
                    .filter(|(i, _)| v[*i].min(v[i + 2]) > 1.2 * v[i + 1].max(0.0) + 0.01)
                    .count()
            };
            let (smoothed, wide, now) = (
                purple(None),
                purple(Some((3, 6))),
                purple(Some((RIM_KEEP, RIM_END))),
            );
            assert!(
                wide >= smoothed + 15,
                "{out}: {smoothed} {wide}: the defect"
            );
            assert!(now <= smoothed + 2, "{out}: {smoothed} {wide} {now}");
        }
    }

    /// The other half: what is kept is unsmoothed, so its noise is kept too.
    /// The noise the injected model puts in red less green, over the skirt
    /// 1 to 6 px outside the cut, against the noise after the smoothing.
    #[test]
    fn the_kept_zone_leaves_most_of_the_skirt_as_quiet_as_the_smoothing() {
        let noise = |zone| {
            let (a, b) = (
                smoothed_rim(None, true, zone),
                smoothed_rim(None, false, zone),
            );
            let of = |v: &[f32], i: usize| v[i] - v[i + 1];
            let e: Vec<f32> = from_centre()
                .filter(|(_, d)| (5.35..10.35).contains(d))
                .map(|(i, _)| (of(&a, i) - of(&b, i)).powi(2))
                .collect();
            (e.iter().sum::<f32>() / e.len() as f32).sqrt()
        };
        let smoothed = noise(None);
        let wide = noise(Some((3, 6))) / smoothed;
        let now = noise(Some((RIM_KEEP, RIM_END))) / smoothed;
        assert!(wide > 2.0, "{wide} {now}: the defect");
        assert!(now < 1.6, "{wide} {now}");
    }

    #[test]
    fn the_split_cuts_the_peaks_under_the_mask_and_adds_the_excess_back() {
        if !alone(
            "glint_layer::tests::the_split_cuts_the_peaks_under_the_mask_and_adds_the_excess_back",
        ) {
            return;
        }
        // Raw units / 100 on the picture's scale: the root offset floor is
        // 0.25, the body (0.01) is under it, so the cap at 2 x is 0.5; the
        // layer's core (0.6) carries 0.1 of excess, nothing else is cut.
        let norm = |_: usize, v: f32| v / 100.0;
        let run = |split: f32| {
            let mut s = settings_for(Ring::Min, true);
            s.radius = 2;
            s.split = split;
            let (gw, raw) = ready_with(s, 1.0, 100.0, 0.5, 60.0);
            let base = vec![0.01f32; 4 * gw * gw * 3];
            let mut rgb = base.clone();
            let mut l = layered(&rgb, gw, gw, &raw, 1.0, norm, true)
                .unwrap()
                .expect("a mask");
            let (cut, excess) = (l.img.clone(), l.excess.clone());
            blend(&mut rgb, 2 * gw, &mut l);
            (gw, base, rgb, cut, excess, l.mask.clone())
        };
        let (gw, base, plain, _, none, _) = run(0.0);
        assert!(none.is_empty());
        let (_, _, split, cut, excess, mask) = run(2.0);
        // the core's 4 samples x 3 channels
        assert_eq!(excess.len(), 12, "{excess:?}");
        for &(j, e) in &excess {
            assert_eq!(cut[j], 0.5);
            assert!((e - 0.1).abs() < 1e-6, "{e}");
            let (x, y) = ((j / 3) % (2 * gw), (j / 3) / (2 * gw));
            assert!(mask[(y / 2) * gw + x / 2] > 0.0);
        }
        assert!(cut.iter().all(|v| *v <= 0.5));
        // Undeveloped, the split adds back to the unsplit layer; outside the
        // mask nothing moves.
        for (k, (a, b)) in split.iter().zip(&plain).enumerate() {
            assert!((a - b).abs() <= 1e-6 * b.abs().max(1.0), "{k}: {a} {b}");
            let (x, y) = ((k / 3) % (2 * gw), (k / 3) / (2 * gw));
            if mask[(y / 2) * gw + x / 2] <= 0.0 {
                assert_eq!(a.to_bits(), base[k].to_bits());
            }
        }
    }

    #[test]
    fn the_core_needs_the_elections_own_light() {
        if !alone("glint_layer::tests::the_core_needs_the_elections_own_light") {
            return;
        }
        // The layer is bright where the election is dark: the first build's
        // `either` test takes it, the election's does not.
        let mut s = settings_for(Ring::Min, false);
        s.test = CoreTest::Either;
        let (gw, raw) = ready_with(s, 1.0, 1.0, 0.5, 60.0);
        let rgb = vec![1.0f32; 4 * gw * gw * 3];
        assert!(
            layered(&rgb, gw, gw, &raw, 1.0, |_, v| v, false)
                .unwrap()
                .is_some()
        );
        let s = settings_for(Ring::Min, false);
        let (gw, raw) = ready_with(s, 1.0, 1.0, 0.5, 60.0);
        assert!(
            layered(&rgb, gw, gw, &raw, 1.0, |_, v| v, false)
                .unwrap()
                .is_none()
        );
    }

    #[test]
    fn light_conservation_refuses_a_layer_brighter_than_the_election() {
        if !alone(
            "glint_layer::tests::light_conservation_refuses_a_layer_brighter_than_the_election",
        ) {
            return;
        }
        let rgb = vec![1.0f32; 4 * 24 * 24 * 3];
        // The election holds a glint (100); the layer pastes ten times more
        // light over the whole neighbourhood.
        let mut s = settings_for(Ring::Min, false);
        s.conserve = CONSERVE;
        let (gw, raw) = ready_with(s, 1.0, 100.0, 10.0, 100.0);
        assert!(
            layered(&rgb, gw, gw, &raw, 1.0, |_, v| v, false)
                .unwrap()
                .is_none()
        );
        // The same light, compacted (darker around the core): kept.
        let (gw, raw) = ready_with(s, 1.0, 100.0, 0.9, 110.0);
        assert!(
            layered(&rgb, gw, gw, &raw, 1.0, |_, v| v, false)
                .unwrap()
                .is_some()
        );
    }

    #[test]
    fn the_brightness_test_keeps_sheen_out() {
        if !alone("glint_layer::tests::the_brightness_test_keeps_sheen_out") {
            return;
        }
        let rgb = vec![1.0f32; 4 * 24 * 24 * 3];
        // 20 x the body but a fifth of white: sheen, not a glint.
        let mut s = settings_for(Ring::Min, false);
        // The default BRIGHT is 0 (no test); exercise the switch at 0.8 of white.
        s.bright = 0.8;
        let (gw, raw) = ready_with(s, 1.0, 20.0, 0.5, 20.0);
        assert!(
            layered(&rgb, gw, gw, &raw, 100.0, |_, v| v, false)
                .unwrap()
                .is_none()
        );
        let (gw, raw) = ready_with(s, 1.0, 20.0, 0.5, 20.0);
        assert!(
            layered(&rgb, gw, gw, &raw, 20.0, |_, v| v, false)
                .unwrap()
                .is_some()
        );
    }

    #[test]
    fn the_rings_only_take_light_away() {
        if !alone("glint_layer::tests::the_rings_only_take_light_away") {
            return;
        }
        for ring in [Ring::Min, Ring::LowPass] {
            let mut s = settings_for(ring, false);
            s.radius = 3;
            let (gw, raw) = ready_with(s, 1.0, 100.0, 0.25, 100.0);
            let mw = 2 * gw;
            let base: Vec<f32> = (0..mw * mw * 3)
                .map(|i| if i % 2 == 0 { 0.5 } else { 2.0 })
                .collect();
            let mut rgb = base.clone();
            let mut l = layered(&rgb, gw, gw, &raw, 1.0, |_, v| v, false)
                .unwrap()
                .expect("a mask");
            blend(&mut rgb, mw, &mut l);
            for y in 0..mw {
                for x in 0..mw {
                    let i = (y / 2) * gw + x / 2;
                    // outside the core (grown 1 px)
                    if (y / 2).abs_diff(12) <= 1 && (x / 2).abs_diff(12) <= 1 {
                        continue;
                    }
                    for c in 0..3 {
                        let k = (y * mw + x) * 3 + c;
                        assert!(rgb[k] <= base[k], "{ring:?} {x} {y} {i}");
                    }
                }
            }
        }
    }

    /// `STREHL_GLINT_LAYER_RING=layer`: at every sample under the mask the
    /// picture moves to the layer's own value by the mask's share, and beyond
    /// the mask every sample keeps its bits. The mask is written out here by
    /// hand, so that a mask of another width or at another place fails too.
    #[test]
    fn the_layer_ring_is_the_layer_to_the_masks_end_and_nothing_beyond() {
        if !alone(
            "glint_layer::tests::the_layer_ring_is_the_layer_to_the_masks_end_and_nothing_beyond",
        ) {
            return;
        }
        // One core quad at (12, 12), grown 4 quads each way, feathered by a
        // box of 5: whole to 2 quads, four steps down, nothing from 7 on.
        const SHARE: [f32; 7] = [1.0, 1.0, 1.0, 0.8, 0.6, 0.4, 0.2];
        // The layer differs at every quad of every plane.
        let layer_at = |p: usize, i: usize| 20.0 + (3 * p) as f32 + i as f32 / 8.0;
        for (restore, split, cut) in [
            (false, 0.0, true),
            (true, 0.0, true),
            (true, 0.0, false),
            (true, 1.5, true),
        ] {
            let s = Settings {
                radius: 4,
                split,
                cut,
                ..settings_for(Ring::Layer, restore)
            };
            let (gw, raw) = ready_with(s, 1.0, 100.0, 0.0, 0.0);
            for (p, g) in ready().as_mut().expect("set").g.iter_mut().enumerate() {
                for (i, v) in g.iter_mut().enumerate() {
                    *v = layer_at(p, i);
                }
            }
            let mw = 2 * gw;
            let base: Vec<f32> = (0..mw * mw * 3).map(|i| 1.0 + (i % 7) as f32).collect();
            let mut rgb = base.clone();
            let mut l = layered(&rgb, gw, gw, &raw, 1.0, |_, v| v, restore)
                .unwrap()
                .expect("a mask");
            assert_eq!((l.y0, l.rows(mw)), (0, mw));
            assert_eq!(!l.excess.is_empty(), split > 0.0, "the split cuts");
            // What the layer drew, with what the split set aside.
            let mut drawn = l.img.clone();
            for &(j, e) in &l.excess {
                drawn[j] += e;
            }
            blend(&mut rgb, mw, &mut l);
            let (mut under, mut beyond) = (0, 0);
            for k in 0..mw * mw * 3 {
                let (x, y, c) = ((k / 3) % mw, k / 3 / mw, k % 3);
                let (qx, qy) = (x / 2, y / 2);
                let was = base[k];
                let (Some(a), Some(b)) = (SHARE.get(qx.abs_diff(12)), SHARE.get(qy.abs_diff(12)))
                else {
                    assert_eq!(drawn[k].to_bits(), was.to_bits(), "drawn {x} {y} {c}");
                    assert_eq!(rgb[k].to_bits(), was.to_bits(), "{x} {y} {c}");
                    beyond += 1;
                    continue;
                };
                let m = a * b;
                let to = layer_at(colour_carry::plane_of(x % 2, y % 2, c), qy * gw + qx);
                let want = was + m * (to - was);
                let near = |v: f32, want: f32| (v - want).abs() <= 1e-5 * want.abs().max(1.0);
                assert!(
                    near(drawn[k], want),
                    "drawn {x} {y} {c}: {} {want}",
                    drawn[k]
                );
                // Developed with the picture, the blend mixes by the mask again.
                let want = if restore {
                    was + m * (want - was)
                } else {
                    want
                };
                assert!(near(rgb[k], want), "{x} {y} {c}: {} {want}", rgb[k]);
                under += 1;
            }
            assert_eq!((under, beyond), (13 * 13 * 12, (24 * 24 - 13 * 13) * 12));
        }
    }

    /// What a process of its own says of the switch `name` set to `value`.
    fn read_switch(name: &str, value: Option<&str>, what: &str) -> String {
        let child = "merge_cmd::glint_layer::tests::ring_switch_child";
        let mut cmd = std::process::Command::new(std::env::current_exe().unwrap());
        cmd.args(["--exact", child, "--ignored", "--nocapture"]);
        for (key, _) in std::env::vars_os() {
            if key.to_string_lossy().starts_with("STREHL_") {
                cmd.env_remove(key);
            }
        }
        if let Some(v) = value {
            cmd.env(name, v);
        }
        let out = cmd.output().expect("the child runs");
        let said = String::from_utf8_lossy(&out.stdout).into_owned();
        assert!(
            out.status.success() && said.contains("1 passed; 0 failed"),
            "{value:?}: {said}"
        );
        said.lines()
            .find_map(|l| {
                l.split_once(&format!("{what} READ AS "))
                    .map(|(_, r)| r.to_string())
            })
            .unwrap_or_else(|| panic!("{value:?}: {said}"))
    }

    /// What [`settings`] makes of [`RING_ENV`]: unset, empty, each word, and
    /// a word it does not know. The variable is the whole process's, so each
    /// value is read in a process of its own.
    #[test]
    fn the_ring_switch_reads_unset_and_every_word_as_documented() {
        for (value, want) in [
            (None, "LowPass"),
            (Some(""), "LowPass"),
            (Some("lowpass"), "LowPass"),
            (Some("layer"), "Layer"),
            (Some("min"), "Min"),
            (Some("full"), "refused"),
        ] {
            assert_eq!(
                read_switch(RING_ENV, value, "RING"),
                want,
                "{RING_ENV}={value:?}"
            );
        }
    }

    /// What [`settings`] makes of [`SPARE_ENV`], read as the ring's is.
    #[test]
    fn the_lines_switch_reads_unset_and_every_word_as_documented() {
        for (value, want) in [
            (None, "false"),
            (Some(""), "false"),
            (Some("off"), "false"),
            (Some("vouched"), "true"),
            (Some("on"), "refused"),
        ] {
            assert_eq!(read_switch(SPARE_ENV, value, "LINES"), want, "{value:?}");
        }
    }

    #[test]
    #[ignore = "run in a process of its own by the test of the ring's switch"]
    fn ring_switch_child() {
        // On a line of its own: the harness prints the test's name first.
        match settings() {
            Ok(Some(s)) => println!("\nRING READ AS {:?}\nLINES READ AS {}", s.ring, s.lines),
            Ok(None) => println!("\nRING READ AS off"),
            Err(_) => println!("\nRING READ AS refused\nLINES READ AS refused"),
        }
    }

    /// Ledger rule 50 for the layer and [`RIM_ENV`]: the same raw frames
    /// through the device's accumulation (`GpuFold::enable_glint`) and the
    /// host's ([`add_cells`]) give the same totals, and the picture made from
    /// each, split, smoothed with the measured rim and blended, the same bits.
    #[cfg(feature = "gpu")]
    #[test]
    #[ignore = "needs a Vulkan GPU with f64"]
    fn the_measured_rim_is_the_same_on_either_fold() {
        use strehl_core::pyramid::{BandMerge, MergeConfig, luma_variance};
        use strehl_gpu::{GpuFold, GreenNoise, RawFrame, SitePull};
        if !alone("glint_layer::tests::the_measured_rim_is_the_same_on_either_fold") {
            return;
        }
        const P: usize = colour_carry::PLANES;
        let (fw, fh) = (128usize, 112usize);
        let (w, h, side) = (88usize, 64usize, 64usize);
        let levels = strehl_core::noise::Levels {
            black: 512.0,
            white: 15360.0,
        };
        let noise = strehl_core::profile::noise_model_for("ILCE-7CR", Some(100.0), levels);
        let (g1, g2) = (noise.plane(CfaPlane::G1), noise.plane(CfaPlane::G2));
        let green = GreenNoise {
            gain: [g1.gain_dn_per_e, g2.gain_dn_per_e],
            read_dn: [
                g1.read_noise_e * g1.gain_dn_per_e,
                g2.read_noise_e * g2.gain_dn_per_e,
            ],
        };
        let mut merge = BandMerge::new(
            w,
            h,
            P,
            MergeConfig {
                bands: 4,
                ..Default::default()
            },
        );
        let mut gpu = GpuFold::with_preparation(&merge, (fw, fh), [20, 24, w, h]).expect("GPU");
        let [s1, s2] = depth_guide::record_sigmas();
        let (t1, t2) = (
            axial_colour::gaussian_taps(s1),
            axial_colour::gaussian_taps(s2),
        );
        gpu.enable_depth([(t1.0, &t1.1), (t2.0, &t2.1)], CELL, true)
            .expect("the depth energies");
        let (power, mode, kv) = (POWER, WEIGHT_EXCESS, noise_factor());
        gpu.enable_glint(
            power,
            SCALE,
            W_MAX,
            mode,
            kv,
            Some([glint_spare::FLOOR, glint_spare::SHARE]),
        )
        .expect("the glint layer");

        let settings = |ring, rim| Settings {
            radius: RADIUS,
            split: optical_restore::BODY_CAP,
            rim,
            ..settings_for(ring, true)
        };
        *layer() = Some(Layer {
            w,
            h,
            settings: settings(Ring::Layer, true),
            num: Vec::new(),
            den: Vec::new(),
            planes: P,
            frames: 0,
            weights: Vec::new(),
            device: false,
            seen: glint_spare::Seen::default(),
        });
        // Five frames of round glints, each glint sharp in its own frame and
        // a wide disc in the others, on a body with grain on one side only.
        let glints = [(70.0, 80.0), (110.0, 120.0), (160.0, 90.0), (180.0, 140.0)];
        let ident = SitePull {
            a: [1.0, 0.0],
            b: [0.0, 0.0],
        };
        let mut election = vec![vec![0f32; w * h]; P];
        let mut state = 7u64;
        let frames = 5usize;
        for f in 0..frames {
            let data: Vec<u16> = (0..4 * fw * fh)
                .map(|i| {
                    let (x, y) = (i % (2 * fw), i / (2 * fw));
                    let grain = if x > 150 { 40.0 } else { 0.0 };
                    let mut v = 90.0 + grain * ((x * 5 + y * 3 + f) % 11) as f64 / 11.0;
                    for (k, (gx, gy)) in glints.iter().enumerate() {
                        let s = 1.6 + 2.2 * k.abs_diff(f) as f64;
                        let d2 = (x as f64 - gx).powi(2) + (y as f64 - gy).powi(2);
                        v += 36_000.0 / (s * s) * (-d2 / (2.0 * s * s)).exp();
                    }
                    // Red is weak under the glints, as on a green beetle.
                    if x % 2 == 0 && y % 2 == 0 {
                        v *= 0.3;
                    }
                    state = state
                        .wrapping_mul(6_364_136_223_846_793_005)
                        .wrapping_add(1_442_695_040_888_963_407);
                    (512.0 + v + (state >> 62) as f64).min(15_872.0) as u16
                })
                .collect();
            let staged = gpu
                .stage(&RawFrame {
                    data: &data,
                    stride: 2 * fw,
                    active: [0, 0],
                    black: levels.black,
                    gain: [2.1, 1.0, 1.6],
                    pulls: Some([ident; 4]),
                    carried: Some([ident; 8]),
                    group: None,
                })
                .expect("staged");
            let windows = [(0u32, 0u32), ((w - side) as u32, 0)];
            let pending = gpu
                .add_staged_keeping_luma_cropped(
                    &mut merge,
                    &staged,
                    green,
                    None,
                    None,
                    &windows,
                    side as u32,
                )
                .expect("folded");
            let back = gpu.luma_collect(pending).expect("read back");
            // The host's turn: from the frame's gathered planes alone, its
            // own luma, energies, variance, weights and sums.
            let crops = &back[2 * (w / CELL) * (h / CELL) + w * h..];
            let planes: Vec<Vec<f32>> = (0..P)
                .map(|p| {
                    let mut v = vec![f32::NAN; w * h];
                    for (k, (x0, _)) in windows.iter().enumerate() {
                        for y in 0..side {
                            let at = ((k * P + p) * side + y) * side;
                            let to = y * w + *x0 as usize;
                            v[to..to + side].copy_from_slice(&crops[at..at + side]);
                        }
                    }
                    v
                })
                .collect();
            let luma: Vec<f32> = planes[1]
                .iter()
                .zip(&planes[2])
                .map(|(a, b)| 0.5 * (a + b))
                .collect();
            let mut var = vec![0f32; w * h];
            luma_variance(&luma, &noise, &mut var);
            let [e0, _] = depth_guide::energies(&luma, w, h);
            let (cw, ch) = (w / CELL, h / CELL);
            let vc = var_cells(&var, w, cw, ch);
            let cells = cell_weights(&e0, Some(&vc), cw, ch, power, mode, kv);
            let skip = skip_cells(&cells, &planes, w, cw, ch);
            let refs: Vec<&[f32]> = planes.iter().map(Vec::as_slice).collect();
            let lines = Some(glint_spare::Shown::of_frame(&planes, &var, w, h));
            add_cells(&refs, &FrameCells { cells, skip, lines });
            for (e, p) in election.iter_mut().zip(&planes) {
                for (a, b) in e.iter_mut().zip(p) {
                    *a += *b / frames as f32;
                }
            }
        }
        let host = layer().take().expect("the layer");
        let (num, den, n) = gpu.glint_totals().expect("the device's totals");
        assert_eq!((host.frames, n), (frames, frames));
        let bits = |v: &[f32]| v.iter().map(|x| x.to_bits()).collect::<Vec<_>>();
        assert!(
            den.iter().any(|v| *v > 0.0) && den.contains(&0.0),
            "some samples are weighed and some are not"
        );

        // The picture from either fold's totals, as the write makes it.
        let range = levels.range();
        let gains = [2.1f32, 1.0, 1.6];
        let norm = |p: usize, v: f32| v.max(0.0) * gains[colour_carry::plane_channel(p)] / range;
        let scaled: Vec<Vec<f32>> = election
            .iter()
            .enumerate()
            .map(|(p, v)| v.iter().map(|x| norm(p, *x)).collect())
            .collect();
        let base = colour_carry::interleave(&scaled, w, h);
        let picture = |num: &[Vec<f32>], den: &[f32], ring, rim| {
            *layer() = Some(Layer {
                w,
                h,
                settings: settings(ring, rim),
                num: num.to_vec(),
                den: den.to_vec(),
                planes: P,
                frames,
                weights: Vec::new(),
                device: true,
                seen: glint_spare::Seen::default(),
            });
            prepare(&election, w, h).unwrap();
            let mut rgb = base.clone();
            let mut l = layered(&rgb, w, h, &election, range, norm, true)
                .unwrap()
                .expect("a mask");
            assert!(!l.excess.is_empty(), "the split cuts a peak");
            smooth_chroma(&mut l, 2 * w);
            blend(&mut rgb, 2 * w, &mut l);
            rgb
        };
        for ring in [Ring::LowPass, Ring::Layer] {
            let on_host = picture(&host.num, &host.den, ring, true);
            let on_device = picture(&num, &den, ring, true);
            let off = picture(&num, &den, ring, false);
            let differ = |a: &[f32], b: &[f32]| {
                a.iter()
                    .zip(b)
                    .filter(|(x, y)| x.to_bits() != y.to_bits())
                    .count()
            };
            assert_eq!(differ(&on_host, &on_device), 0, "the picture, {ring:?}");
            assert!(differ(&on_device, &off) > 100, "the rim is reached");
        }
        assert_eq!(bits(&host.den), bits(&den), "the weights' sum");
        let [best, light, near, r, g, b] = gpu.glint_lines().expect("the device's lines");
        assert!(best.iter().any(|v| *v > 0.0) && best.contains(&0.0));
        assert_eq!(bits(&host.seen.best), bits(&best), "the lines");
        assert_eq!(bits(&host.seen.light), bits(&light), "their light");
        assert_eq!(bits(&host.seen.near), bits(&near), "the lines near");
        for (a, (b, what)) in host
            .seen
            .colour
            .iter()
            .zip([(r, "red"), (g, "green"), (b, "blue")])
        {
            assert_eq!(bits(a), bits(&b), "{what}");
        }
        for (p, (a, b)) in host.num.iter().zip(&num).enumerate() {
            assert_eq!(bits(a), bits(b), "plane {p}");
        }
    }
}
