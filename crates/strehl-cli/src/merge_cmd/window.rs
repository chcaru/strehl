//! One place of a stack kept for the bench, and folded again from what was kept
//! (`strehl stack --keep-window`, `strehl window`). Off unless asked for. The
//! record is `experiments/agent-toolbox-3/window/README.md`.
//!
//! # Keeping
//!
//! During an ordinary whole render, for one rectangle of the merge's grid, every
//! placed plane is copied as the fold is about to take it: its samples, the
//! noise variance of its luma and the noise measured for each size of detail.
//! With them go what a rectangle cannot know by itself: the averaging gate's
//! thresholds, measured on the whole picture, and how the fold was divided into
//! half-stacks and chunks. The rectangle's corner lies on a multiple of
//! [`STEP`], so each level's samples fall where they fall in the whole picture.
//!
//! # Folding again
//!
//! The engine's own [`BandWorker`] folds the kept planes, on the card or on the
//! processor, in the same order and pieces. Switches come from the command line
//! only: a `STREHL_*` name the process was started with is dropped and named.
use super::pits::{plane_in, slices};
use super::*;
use serde_json::{Value, json};
use std::io::Write as _;
use std::sync::Mutex;
use strehl_core::pyramid::{EnsembleThresholds, PITS_ENV, PitRead, Watch, pits_default};
use strehl_core::pyramid::{Extremes, PitMode, SiteNoise};

/// The kept rectangle's corner is a multiple of this, in merge samples: eight
/// sizes are seven halvings.
const STEP: usize = 128;
/// Merge samples kept round the place at least: what a cut edge spoils. At this
/// distance the worst value found was 0.13 DN off; at 192 samples, 9 DN.
const BORDER: usize = 448;
/// Merge samples a side at least, so that the coarsest level has a few.
const LEAST: usize = 900;
/// The form of `window.json` and `planes.bin`.
pub const FORM: u32 = 3;
/// Holds the SHA-256 of `window.json`, the list of planes, noise and thresholds.
const LIST: &str = "window.sha256";

#[path = "window-finish.rs"]
mod finish;
pub(super) use finish::{Finishing, Shot, handed_subject, leave, note_subject, restoration_of};
#[cfg(feature = "gpu")]
#[path = "window-rule.rs"]
mod rule;
#[cfg(feature = "gpu")]
use rule::Ruled;
#[cfg(not(feature = "gpu"))]
enum Ruled {}
#[cfg(not(feature = "gpu"))]
impl Ruled {
    fn read(args: &WindowArgs, _: &Value) -> Result<Option<Self>> {
        ensure!(
            args.rule.is_none(),
            "--rule needs a program built with the graphics card's fold"
        );
        Ok(None)
    }
}

const AGAIN: &str = "Fill the window again: a fill takes the place of a damaged one";
/// Samples of a kept plane that are not whole numbers are listed one by one
/// while they are at most one in this many; past it the plane is kept as f32.
const LISTED: usize = 4;

/// Switches that say where things are or how fast to go. They change no sample.
pub(crate) const QUIET: [&str; 9] = [
    "STREHL_CACHE_DIR",
    "STREHL_WARPMAP",
    "STREHL_DECODE_THREADS",
    "STREHL_READ_AHEAD_MB",
    "STREHL_PYRAMID_WORKERS",
    "STREHL_UI_PROGRESS",
    "STREHL_HIGHLIGHT_REPORT",
    "STREHL_FOLD_TRACE",
    "STREHL_GPU_PROFILE",
];

/// The switches a kept window can be folded under: all that act between the
/// placed planes and the merged ones.
pub(crate) const FOLDABLE: [&str; 19] = [
    "STREHL_BAND_NOISE_SCALE",
    "STREHL_ENERGY_LOO",
    "STREHL_ENSEMBLE_N_REF",
    gatefloor::GATE_FLOOR_ENV,
    strehl_core::pyramid::GREEN_PAIR_ENV,
    strehl_core::pyramid::HULL_ENV,
    "STREHL_NOISE_UNIT_MIN",
    coarse_evidence::ENV,
    strehl_core::pyramid::COARSE_EVIDENCE_CONTRAST_ENV,
    strehl_core::pyramid::COARSE_EVIDENCE_FINEST_ENV,
    strehl_core::pyramid::ENSEMBLE_ENV,
    strehl_core::pyramid::MEAN_COARSE_ENV,
    strehl_core::pyramid::ONE_EXPOSURE_ENV,
    PITS_ENV,
    strehl_core::pyramid::POOLED_EVIDENCE_ENV,
    strehl_core::pyramid::POOLED_EVIDENCE_RATIO_ENV,
    strehl_core::pyramid::SIGNIFICANCE_ENV,
    strehl_core::pyramid::SITE_LIFT_ENV,
    strehl_core::pyramid::SITE_DETAIL_ENV,
];

// ---- keeping ---------------------------------------------------------------

/// What `--keep-window` and `--window-store` asked for.
struct Asked {
    /// `[x, y, w, h]` in pixels of the full-size picture, turned `turn` quarters
    /// to the left from how the master file lies on disk.
    place: [usize; 4],
    turn: usize,
    store: PathBuf,
}

static ASKED: Mutex<Option<Asked>> = Mutex::new(None);

/// The window being filled by the pass that runs now.
struct Fill {
    rect: [usize; 4],
    planes: usize,
    per_chunk: usize,
    part: PathBuf,
    kept: PathBuf,
    out: std::io::BufWriter<std::fs::File>,
    at: u64,
    frames: Vec<Value>,
    head: Value,
}

static FILL: Mutex<Option<Fill>> = Mutex::new(None);

fn locked<T>(m: &'static Mutex<Option<T>>) -> std::sync::MutexGuard<'static, Option<T>> {
    m.lock().unwrap_or_else(|e| e.into_inner())
}

/// `--keep-window X,Y,W,H --window-store DIR`. The command line refuses it where
/// a merge would never come to [`begin`].
pub(crate) fn ask(place: &str, store: PathBuf) -> Result<()> {
    let (place, turn) = numbers(place).context("--keep-window")?;
    *locked(&ASKED) = Some(Asked { place, turn, store });
    Ok(())
}

/// `X,Y,W,H[,TURN]`: a place and its quarter turns.
fn numbers(place: &str) -> Result<([usize; 4], usize)> {
    let numbers: Option<Vec<usize>> = place.split(',').map(|n| n.trim().parse().ok()).collect();
    match numbers.as_deref() {
        Some(&[x, y, w, h]) if w > 0 && h > 0 => Ok(([x, y, w, h], 0)),
        Some(&[x, y, w, h, turn]) if w > 0 && h > 0 && turn < 4 => Ok(([x, y, w, h], turn)),
        _ => bail!("{place:?} is not X,Y,W,H or X,Y,W,H,TURN (0 to 3) in pixels"),
    }
}

/// The place that `text` names, as it lies in the master file.
pub(super) fn place_of(text: &str, g: PlaneGeometry) -> Result<[usize; 4]> {
    let (place, turn) = numbers(text)?;
    lying(place, turn, g)
        .filter(|[x, y, w, h]| x + w <= 2 * g.width && y + h <= 2 * g.height)
        .with_context(|| format!("{place:?} is not inside the picture"))
}

/// A place in the picture turned `turn` quarters to the left, as it lies in the
/// master file; `None` where it reaches outside.
fn lying([x, y, w, h]: [usize; 4], turn: usize, g: PlaneGeometry) -> Option<[usize; 4]> {
    let from = |whole: usize, at: usize, len: usize| (2 * whole).checked_sub(at + len);
    let (across, down) = (g.width, g.height);
    Some(match turn {
        1 => [from(across, y, h)?, x, h, w],
        2 => [from(across, x, w)?, from(down, y, h)?, w, h],
        3 => [y, from(down, x, w)?, h, w],
        _ => [x, y, w, h],
    })
}

/// The rectangle to keep, in merge samples, for a place in master pixels.
fn rect_round(place: [usize; 4], g: PlaneGeometry) -> Result<[usize; 4]> {
    let axis = |at: usize, len: usize, whole: usize| -> Option<(usize, usize)> {
        let end = (at + len).div_ceil(2);
        if end > whole {
            return None;
        }
        let (first, last) = ((at / 2).saturating_sub(BORDER), (end + BORDER).min(whole));
        let start = first / STEP * STEP;
        let last = last.max(start + LEAST).min(whole);
        // At the far side of the picture the least size grows the other way.
        let start = start.min(last.saturating_sub(LEAST) / STEP * STEP);
        Some((start, last - start))
    };
    let [x, y, w, h] = place;
    match (axis(x, w, g.width), axis(y, h, g.height)) {
        (Some((x, w)), Some((y, h))) => Ok([x, y, w, h]),
        _ => bail!(
            "--keep-window {x},{y},{w},{h} is not inside the {}x{} master",
            2 * g.width,
            2 * g.height
        ),
    }
}

/// Ends the filling when the pass ends, however it ends: what was not sealed is
/// not a window, and its files go.
pub(super) struct Filling;

impl Drop for Filling {
    fn drop(&mut self) {
        finish::forget();
        if let Some(fill) = locked(&FILL).take() {
            let part = fill.part.clone();
            drop(fill);
            let _ = std::fs::remove_dir_all(part);
        }
    }
}

/// What a pass hands over before it folds.
pub(super) struct Pass<'a> {
    pub paths: &'a [PathBuf],
    pub files_of: &'a dyn Fn(usize) -> Vec<PathBuf>,
    pub warps: Option<&'a WarpMap>,
    pub fit: Option<&'a align_cmd::CoverFit>,
    pub domain: PyramidDomain,
    pub levels: Levels,
    pub noise: &'a NoiseModel,
    pub cfg: MergeConfig,
    pub per_chunk: usize,
    pub halves: bool,
    /// Why this render's fold cannot be repeated from a window.
    pub refusal: Option<&'static str>,
}

/// Start filling, when a window was asked for and this pass writes the picture.
pub(super) fn begin(pass: &Pass) -> Result<Option<Filling>> {
    if ca_refine::preview_active() {
        return Ok(None);
    }
    let guard = locked(&ASKED);
    let Some(asked) = guard.as_ref() else {
        return Ok(None);
    };
    if let Some(why) = pass.refusal {
        bail!("--keep-window is not possible here: {why}");
    }
    let g = pass.domain.analysis();
    let place = lying(asked.place, asked.turn, g)
        .with_context(|| format!("--keep-window: {:?} is not inside the picture", asked.place))?;
    let rect = rect_round(place, g)?;
    let build = crate::pixel_shift_cmd::build_identity()
        .context("--keep-window: the running program cannot be read, so nothing could be kept")?;
    let planes = colour_carry::band_planes();
    let switches: Value = strehl_switches()
        .into_iter()
        .map(|(n, v)| (n, Value::from(v)))
        .collect::<serde_json::Map<_, _>>()
        .into();
    let files: Vec<Value> = (0..pass.paths.len())
        .map(|i| {
            (pass.files_of)(i)
                .iter()
                .map(|p| file_identity(p))
                .collect::<Result<Vec<_>>>()
                .map(Value::from)
        })
        .collect::<Result<_>>()?;
    let map = pass.warps.map(WarpMap::to_text);
    let cfg = pass.cfg;
    let mut head = json!({
        "form": FORM,
        "build": build,
        "stack": files,
        "map_sha256": map.as_ref().map(|t| sha256(t.as_bytes())),
        "cover": format!("{:?}", pass.fit),
        "rect": rect,
        "grid": [g.width, g.height],
        "domain": format!("{:?}", pass.domain),
        "planes": planes,
        "sites": sites(planes),
        "black": pass.levels.black,
        "white": pass.levels.white,
        "per_chunk": pass.per_chunk,
        "halves": pass.halves,
        "merge": {
            "bands": cfg.bands,
            "gate": cfg.gate,
            "exponent": cfg.exponent,
            "sharpen": cfg.sharpen_per_octave,
            "select": format!("{:?}", cfg.select),
            "base": format!("{:?}", cfg.base),
        },
        "switches": switches,
    });
    // The key: everything above, but for switches that change no sample.
    let mut keyed = head.clone();
    if let Some(on) = keyed["switches"].as_object_mut() {
        on.retain(|name, _| !QUIET.contains(&name.as_str()));
    }
    let key = sha256(keyed.to_string().as_bytes());
    head["key"] = json!(key);
    head["place"] = json!(place);
    // The camera's noise by colour, for the range rule of the second read. Outside
    // the key: the shots named in it settle it.
    head["noise"] = json!(SiteNoise::of(pass.noise).0);
    head["recipe"] = json!(merge_switches(&head, &FOLDABLE));
    let kept = asked.store.join(&key[..24]);
    if kept.exists() {
        let Err(why) = check(&kept) else {
            eprintln!("kept window     : {} (kept already)", kept.display());
            finish::filled(&kept, &key);
            return Ok(Some(Filling));
        };
        // Not on the line that names the folder: a script reads that one.
        eprintln!("NOTE            : the kept window is damaged and is filled again: {why:#}");
    }
    let part = asked
        .store
        .join(format!("{}.part-{}", &key[..24], std::process::id()));
    std::fs::create_dir_all(&part).with_context(|| format!("creating {}", part.display()))?;
    if let Some(text) = map {
        std::fs::write(part.join("map.txt"), text)?;
    }
    let out = std::fs::File::create(part.join("planes.bin"))?;
    *locked(&FILL) = Some(Fill {
        rect,
        planes,
        per_chunk: pass.per_chunk,
        part,
        kept,
        out: std::io::BufWriter::with_capacity(4 << 20, out),
        at: 0,
        frames: Vec::new(),
        head,
    });
    Ok(Some(Filling))
}

/// The rectangle being filled, in merge samples.
pub(super) fn rect() -> Option<[usize; 4]> {
    locked(&FILL).as_ref().map(|f| f.rect)
}

/// Keep a plane prepared on the host, just folded.
pub(super) fn keep_host(
    index: usize,
    planes: &[Vec<f32>],
    var: &[f32],
    width: usize,
    beta: &[f32],
) -> Result<()> {
    let Some(rect) = rect() else {
        return Ok(());
    };
    keep(index, &cut(planes, var, width, rect), beta)
}

/// A frame's planes and variance inside `rect`.
fn cut(planes: &[Vec<f32>], var: &[f32], width: usize, rect: [usize; 4]) -> Vec<Vec<f32>> {
    let all: Vec<&[f32]> = planes.iter().map(Vec::as_slice).chain([var]).collect();
    all.par_iter().map(|p| crop(p, width, rect)).collect()
}

/// Keep a plane's rectangle: its samples, then its luma noise variance.
pub(super) fn keep(index: usize, cut: &[Vec<f32>], beta: &[f32]) -> Result<()> {
    match locked(&FILL).as_mut() {
        Some(fill) => fill.add(index, cut, beta),
        None => Ok(()),
    }
}

/// The whole fold is done: write what the window cannot know by itself, and the
/// whole render's merged planes there, and give the folder its name.
pub(super) fn seal(
    gate: impl FnOnce() -> Vec<EnsembleThresholds>,
    planes: &[Vec<f32>],
    width: usize,
) -> Result<()> {
    match locked(&FILL).take() {
        Some(fill) => {
            let kept = fill.kept.clone();
            let key = fill.head["key"].as_str().unwrap_or_default().to_owned();
            fill.seal(&gate(), planes, width)?;
            finish::filled(&kept, &key);
            Ok(())
        }
        None => Ok(()),
    }
}

impl Fill {
    fn add(&mut self, index: usize, cut: &[Vec<f32>], beta: &[f32]) -> Result<()> {
        ensure!(
            cut.len() == self.planes + 1,
            "the kept window has the wrong number of planes"
        );
        let packed: Vec<(usize, Vec<u8>, String)> = cut
            .par_iter()
            .map(|p| {
                let (listed, bytes) = pack(p);
                let sha = sha256(&bytes);
                (listed, bytes, sha)
            })
            .collect();
        let mut blocks = Vec::with_capacity(packed.len());
        for (listed, bytes, sha) in &packed {
            self.out.write_all(bytes)?;
            blocks.push(json!([self.at, listed, sha]));
            self.at += bytes.len() as u64;
        }
        self.frames.push(json!({
            "plane": index,
            "chunk": index / self.per_chunk,
            "beta": beta,
            "blocks": blocks,
        }));
        Ok(())
    }

    fn seal(self, gate: &[EnsembleThresholds], planes: &[Vec<f32>], width: usize) -> Result<()> {
        let Self {
            rect,
            part,
            kept,
            mut out,
            at,
            frames,
            mut head,
            ..
        } = self;
        out.flush()?;
        drop(out);
        let whole: Vec<f32> = planes.iter().flat_map(|p| crop(p, width, rect)).collect();
        let whole = bytes(&whole, f32::to_le_bytes);
        head["whole_sha256"] = json!(sha256(&whole));
        std::fs::write(part.join("whole.f32"), whole)?;
        let n = frames.len();
        head["frames"] = frames.into();
        head["thresholds"] = gate.iter().map(threshold_json).collect();
        let list = serde_json::to_vec(&head)?;
        std::fs::write(part.join(LIST), sha256(&list))?;
        std::fs::write(part.join("window.json"), list)?;
        // On the disk itself before it has its name: a power cut leaves no window.
        for file in std::fs::read_dir(&part)? {
            let file = std::fs::File::options().write(true).open(file?.path())?;
            file.sync_all()?;
        }
        // What lies there is damaged (`begin`), or another render has kept the same
        // samples since. It goes once this one is whole.
        let old = kept.with_extension(format!("old-{}", std::process::id()));
        let there = kept.exists();
        if there {
            std::fs::rename(&kept, &old).with_context(|| format!("moving {}", kept.display()))?;
        }
        std::fs::rename(&part, &kept).with_context(|| format!("naming {}", kept.display()))?;
        if there && let Err(why) = std::fs::remove_dir_all(&old) {
            eprintln!("NOTE            : {} is left over: {why}", old.display());
        }
        let [x, y, w, h] = rect;
        eprintln!(
            "kept window     : {} ({n} planes, {w}x{h} at {x},{y} of the merge, {:.2} GB)",
            kept.display(),
            at as f64 / 1e9
        );
        Ok(())
    }
}

// ---- the form on disk ------------------------------------------------------

fn sha256(bytes: &[u8]) -> String {
    use sha2::Digest;
    let digest = sha2::Sha256::digest(bytes);
    digest.iter().map(|b| format!("{b:02x}")).collect()
}

/// A file as the key names it: an archive by its content's hash, any other by
/// its size and time.
fn file_identity(p: &Path) -> Result<String> {
    if let Some(sha) = strehl_raw::archive_sha256(p) {
        return Ok(sha);
    }
    let m = std::fs::metadata(p).with_context(|| format!("reading {}", p.display()))?;
    Ok(format!("{} {:?}", m.len(), m.modified()?))
}

/// Every `STREHL_*` name set in this process, sorted.
fn strehl_switches() -> Vec<(String, String)> {
    let mut all: Vec<(String, String)> = std::env::vars_os()
        .filter_map(|(n, v)| Some((n.into_string().ok()?, v.to_string_lossy().into_owned())))
        .filter(|(n, _)| n.starts_with("STREHL_"))
        .collect();
    all.sort();
    all
}

/// `[dx, dy, channel]` of each merged plane in the master's 2 x 2 quad.
fn sites(planes: usize) -> Vec<[usize; 3]> {
    let native = [[0, 0, 0], [1, 0, 1], [0, 1, 1], [1, 1, 2]];
    let carried = align_cmd::CARRIED_SITES.map(|(dx, dy, c)| [dx, dy, c]);
    native.into_iter().chain(carried).take(planes).collect()
}

/// The little-endian bytes of `v`.
fn bytes<T: Copy, const N: usize>(v: &[T], le: fn(T) -> [u8; N]) -> Vec<u8> {
    let mut out = Vec::with_capacity(N * v.len());
    for x in v {
        out.extend_from_slice(&le(*x));
    }
    out
}

fn crop(p: &[f32], width: usize, [x, y, w, h]: [usize; 4]) -> Vec<f32> {
    (y..y + h)
        .flat_map(|r| p[r * width + x..r * width + x + w].iter().copied())
        .collect()
}

/// A plane's bytes, without loss: u16 for every sample, then the place (u32) and
/// the value (f32) of each one a u16 cannot hold; or f32 throughout, which
/// "listed" says as the number of samples and one more.
fn pack(p: &[f32]) -> (usize, Vec<u8>) {
    let whole: Vec<u16> = p.iter().map(|v| *v as u16).collect();
    let odd: Vec<u32> = (0..p.len())
        .filter(|&i| f32::from(whole[i]).to_bits() != p[i].to_bits())
        .map(|i| i as u32)
        .collect();
    if odd.len() * LISTED > p.len() {
        return (p.len() + 1, bytes(p, f32::to_le_bytes));
    }
    let values: Vec<f32> = odd.iter().map(|&i| p[i as usize]).collect();
    let mut all = bytes(&whole, u16::to_le_bytes);
    all.extend(bytes(&odd, u32::to_le_bytes));
    all.extend(bytes(&values, f32::to_le_bytes));
    (odd.len(), all)
}

/// The bytes [`pack`] made of `n` samples with `listed` of them apart.
fn packed_len(n: usize, listed: usize) -> usize {
    if listed > n {
        4 * n
    } else {
        2 * n + 8 * listed
    }
}

fn unpack(bytes: &[u8], n: usize, listed: usize) -> Vec<f32> {
    let f32s = |b: &[u8]| -> Vec<f32> {
        let four = b.as_chunks::<4>().0;
        four.iter().map(|c| f32::from_le_bytes(*c)).collect()
    };
    if listed > n {
        return f32s(bytes);
    }
    let (whole, apart) = bytes.split_at(2 * n);
    let (places, values) = apart.split_at(4 * listed);
    let pairs = whole.as_chunks::<2>().0.iter();
    let mut p: Vec<f32> = pairs.map(|c| f32::from(u16::from_le_bytes(*c))).collect();
    for (at, v) in places.as_chunks::<4>().0.iter().zip(f32s(values)) {
        p[u32::from_le_bytes(*at) as usize] = v;
    }
    p
}

fn threshold_json(t: &EnsembleThresholds) -> Value {
    json!({
        "measured": t.measured,
        "dominance": [t.dominance.0, t.dominance.1],
        "coherence": [t.coherence.0, t.coherence.1],
        "wide": [t.wide.0, t.wide.1],
    })
}

fn threshold_from(v: &Value) -> Option<EnsembleThresholds> {
    let pair = |name: &str| {
        let one = |i: usize| v[name][i].as_f64().map(|x| x as f32);
        Some((one(0)?, one(1)?))
    };
    Some(EnsembleThresholds {
        measured: v["measured"].as_bool()?,
        dominance: pair("dominance")?,
        coherence: pair("coherence")?,
        wide: pair("wide")?,
    })
}

// ---- folding again ---------------------------------------------------------

/// Where a kept window is folded.
#[derive(Clone, Copy, PartialEq, Eq, clap::ValueEnum)]
enum On {
    Card,
    Processor,
    Both,
}

/// One stage of the merge taken out, by a switch the engine has.
#[derive(Clone, Copy, PartialEq, Eq, clap::ValueEnum)]
enum Stage {
    /// The averaging gate, which judges each place by all planes at once.
    Gate,
    /// The clamp to the range of the planes.
    Clamp,
    /// The lift of each colour's four sites before the pyramid.
    Lift,
    /// Evidence pooled from the finer sizes: each size then chooses alone.
    Pooled,
    /// The haze rule, relative evidence across planes.
    Haze,
    /// The noise measured for each plane: white noise stands in for it.
    Noise,
}

impl Stage {
    fn off(self) -> (&'static str, &'static str) {
        use strehl_core::pyramid as p;
        match self {
            Self::Gate => (p::ENSEMBLE_ENV, "off"),
            Self::Clamp => (p::HULL_ENV, "unclamped"),
            Self::Lift => (p::SITE_LIFT_ENV, "off"),
            Self::Pooled => (p::POOLED_EVIDENCE_ENV, "off"),
            Self::Haze => (coarse_evidence::ENV, "off"),
            Self::Noise => (gatefloor::GATE_FLOOR_ENV, "white"),
        }
    }
}

/// One of the things a window carries over, left out on purpose: the check that
/// a comparison with the whole render notices.
#[derive(Clone, Copy, PartialEq, Eq, clap::ValueEnum)]
enum LeaveOut {
    /// The gate's thresholds of the whole picture.
    Gate,
    /// Each plane's own noise.
    Noise,
    /// The corner on a multiple of [`STEP`]: two samples are cut off.
    Corner,
    /// Two of the eight sizes.
    Sizes,
    /// The half-stacks and chunks: all planes in one piece.
    Pieces,
}

/// The second read of `STREHL_PYRAMID_PITS`.
#[derive(Clone, Copy, PartialEq, Eq, clap::ValueEnum)]
enum Pits {
    #[value(skip)]
    AsAsked,
    /// Its sums in 64 bits. A plane's factor stays in 32, as the form has it, so
    /// this says nothing of a factor too small for them.
    #[value(name = "sums-64")]
    Sums64,
    /// Each plane let in by the evidence and the light of the plane
    /// [`PLACEBO_ON`] on: it must mend nothing.
    Placebo,
    /// 1.8 + 0.4 v in place of the camera's noise model, as the reference arrays
    /// of the form were made ([`SiteNoise::BY_HAND`]).
    HandNoise,
    /// Every plane let in with a factor of 1: it must give today's levels back.
    Neutral,
    /// The smooth part of the 2 px differences taken out once and not twice.
    Once,
}

impl Pits {
    fn mode(self) -> PitMode {
        match self {
            Self::Sums64 => PitMode::Wide,
            Self::Neutral => PitMode::Neutral,
            Self::Once => PitMode::Once,
            _ => PitMode::Form,
        }
    }

    /// The hidden check that a fold ran in place of the form, by its word.
    fn check(self) -> Option<String> {
        let word = clap::ValueEnum::to_possible_value(&self)?;
        Some(word.get_name().to_owned())
    }
}

/// The step of the placebo that the review of the form ran in its replay.
const PLACEBO_ON: usize = 24;

/// Merge one place of a stack again, from a window `strehl stack --keep-window`
/// kept. A bench instrument for finding faults in the merge: no promise is made
/// about its speed, and nothing in the desktop uses it.
#[derive(clap::Args)]
pub(crate) struct WindowArgs {
    /// The kept window's folder, as `stack --keep-window` printed it.
    kept: PathBuf,
    /// A switch to fold under. A `STREHL_*` name the process was started with is
    /// dropped and named; one that acts before or after the merge is refused.
    #[arg(long = "set", value_name = "NAME=VALUE")]
    set: Vec<String>,
    /// Begin from the merge's switches of the render that filled the window.
    /// Without it, from the engine's defaults.
    #[arg(long)]
    as_filled: bool,
    /// Take one stage of the merge out.
    #[arg(long, value_enum)]
    without: Option<Stage>,
    #[arg(long = "on", value_enum, default_value_t = On::Card)]
    on: On,
    /// On the processor, also write which plane won at each size and its share.
    #[arg(long)]
    winner: bool,
    /// Fold a window another build of the program filled, for a look: that build,
    /// by the first 8 or more figures of its hash. The result is marked.
    #[arg(long, value_name = "BUILD")]
    filled_by: Option<String>,
    /// Check only: leave out one thing the window carries over.
    #[arg(long, value_enum, hide = true)]
    leave_out: Option<LeaveOut>,
    /// Check only: do the second read of STREHL_PYRAMID_PITS otherwise.
    #[arg(long, value_enum, hide = true)]
    pits_check: Option<Pits>,
    /// For the second read or the finish of a window that an older build filled, whose
    /// list does not hold the noise of its camera: whose it is, and at which ISO.
    #[arg(long, value_name = "MODEL:ISO", hide = true)]
    camera: Option<String>,
    /// Carry the window on to the finished picture: the glint layer, the restoration
    /// and the linear master, by the whole render's own steps. `--set` then also takes
    /// their switches; one that is not set stands as the window's render had it.
    #[arg(long)]
    finish: bool,
    /// The numbers of the whole picture that finishing needs, from this file and not
    /// from the window's own `finish.json`.
    #[arg(long, value_name = "FILE", requires = "finish")]
    measured: Option<PathBuf>,
    /// Measure the restoration and the subject's level on this window alone, and write
    /// them as `finish.json` into the result's folder. Not what a whole render measures.
    #[arg(long, requires = "finish")]
    alone: bool,
    /// Finish this array, in the order of `light-*.f32`, in place of a fold.
    #[arg(long, value_name = "FILE", requires = "finish")]
    light: Option<PathBuf>,
    /// Fold by a rule: a file with a few lines of WGSL, `fn bounds(h: Here) -> vec2f`,
    /// that says for each plane and pixel whether it may set the lowest value the merge
    /// may take there, and the highest (1 yes, 0 no). `h` has plane, x, y in the upright
    /// picture and size. On the card only, for one photograph; the result is marked.
    #[arg(long, value_name = "FILE")]
    rule: Option<PathBuf>,
    /// An array that the rule reads, by `field(NAME, h)` with its name in capitals:
    /// 32-bit floats, row by row upright, one for each pixel that was kept, or that
    /// `--field-place` names. Outside it the value at its edge holds.
    #[arg(long = "field", value_name = "NAME=FILE", requires = "rule")]
    field: Vec<String>,
    /// Where arrays lie that do not cover all that was kept, in the upright picture.
    #[arg(long, value_name = "X,Y,W,H", requires = "rule")]
    field_place: Option<String>,
    /// Show the rule each plane under the number of the kept plane so many on: what
    /// it then still does, it does not owe to the right planes.
    #[arg(long, value_name = "PLANES", requires = "rule")]
    placebo: Option<usize>,
    /// The most minutes that the merge by the rule may take, from its trial on: 20 unless
    /// another number is given, 180 at most. Then it ends and leaves nothing.
    #[arg(long, value_name = "MINUTES", requires = "rule")]
    rule_minutes: Option<f64>,
    /// Quarter turns to the left that stand the picture upright, for the rule's x and y.
    /// Without it, x and y are the file's own.
    #[arg(long, value_name = "TURNS", requires = "rule")]
    turn: Option<usize>,
    /// The folder the result is written to.
    #[arg(long)]
    out: PathBuf,
}

/// `STREHL_*` names this fold keeps from the process: none that acts on samples.
const INHERITED: &str = "STREHL_CACHE_DIR";

type Recipe = std::collections::BTreeMap<String, String>;

/// Of the switches a window was filled under, those named in `of`.
fn merge_switches(head: &Value, of: &[&str]) -> Recipe {
    let filled = head["switches"].as_object().into_iter().flatten();
    filled
        .filter(|(n, _)| of.contains(&n.as_str()))
        .map(|(n, v)| (n.clone(), v.as_str().unwrap_or_default().to_owned()))
        .collect()
}

/// The switches in force and the ones dropped, for the result's record.
static RECIPE: Mutex<Option<Value>> = Mutex::new(None);

/// Make the environment the recipe, before anything reads it.
///
/// # Safety
/// Call once at the start of the process, before any other thread exists.
pub(crate) unsafe fn set_recipe(args: &WindowArgs) -> Result<()> {
    let head = read_head(&args.kept)?;
    let mut recipe = Recipe::new();
    let after: &[&str] = if args.finish { &finish::AFTER } else { &[] };
    if args.as_filled {
        recipe = merge_switches(&head, &FOLDABLE);
    }
    // What acts after the merge stands as the render had it, unless it is set here.
    if args.finish {
        recipe.extend(merge_switches(&head, after));
        if args.alone {
            recipe.extend(merge_switches(&head, &finish::MEASURES));
        }
        // Filled under it, the window's own record holds the restoration that was taken.
        recipe.remove(restore_from::ENV);
    }
    for pair in &args.set {
        let (name, value) = pair
            .split_once('=')
            .with_context(|| format!("--set {pair:?} is not NAME=VALUE"))?;
        let measures = args.alone && finish::MEASURES.contains(&name);
        ensure!(
            FOLDABLE.contains(&name) || after.contains(&name) || measures,
            "--set {name}: a kept window cannot be folded under it. {}{}\n  it takes: {}",
            why_not(name),
            if args.rule.is_some() && finish::AFTER.contains(&name) {
                " Not beside --rule: fold by the rule first, without this switch, and finish what \
                 came of it under the switch with --light, finish(w, ..., light=a) in the toolbox."
            } else {
                ""
            },
            [&FOLDABLE, after].concat().join(", ")
        );
        ensure!(
            args.light.is_none() || !FOLDABLE.contains(&name),
            "--set {name}: --light brings the merged planes, so nothing is folded under it"
        );
        recipe.insert(name.to_owned(), value.to_owned());
    }
    if let Some(stage) = args.without {
        let (name, off) = stage.off();
        if stage == Stage::Haze {
            recipe.remove(strehl_core::pyramid::COARSE_EVIDENCE_CONTRAST_ENV);
            recipe.remove(strehl_core::pyramid::COARSE_EVIDENCE_FINEST_ENV);
        }
        recipe.insert(name.to_owned(), off.to_owned());
    }
    if args.finish && args.on == On::Processor {
        recipe.insert(optical_restore::RESTORE_DEVICE_ENV.into(), "off".into());
    }
    let mut dropped = Vec::new();
    for (name, _) in strehl_switches() {
        if name != INHERITED {
            // SAFETY: the caller's promise: no other thread exists yet.
            unsafe { std::env::remove_var(&name) };
            dropped.push(name);
        }
    }
    for (name, value) in &recipe {
        // SAFETY: as above.
        unsafe { std::env::set_var(name, value) };
    }
    if !dropped.is_empty() {
        eprintln!(
            "switches dropped: {} (set in this process; only --set counts here)",
            dropped.join(" ")
        );
    }
    *locked(&RECIPE) = Some(json!({"in_force": recipe, "dropped": dropped}));
    Ok(())
}

/// Why a switch is not one a kept window takes.
fn why_not(name: &str) -> &'static str {
    match name {
        strehl_core::pyramid::ENSEMBLE_Q_ENV => {
            "The gate's thresholds were measured on the whole picture and are kept as numbers; \
             fill a window under this switch instead."
        }
        gatefloor::GATE_FLOOR_SCALE_ENV => {
            "It is already in each plane's kept noise; fill a window under this switch instead."
        }
        strehl_core::pyramid::WEIGHT_DUMP_ENV => "Use --winner.",
        strehl_core::pyramid::WEIGHT_MATH_ENV => {
            "The platform's own arithmetic is a check of the fold, not a stage of it."
        }
        n if finish::AFTER.contains(&n) => "It acts after the merge: add --finish.",
        n if finish::MEASURES.contains(&n) => {
            "It acts in the restoration's measurement: add --finish --alone."
        }
        n if !n.starts_with("STREHL_") => "It is not a STREHL_* switch.",
        _ => {
            "It is unknown here, or acts before the merge (placing, decoding, the short \
             exposures) or after it (tone; and, without --finish, the glint layer and the \
             restoration); render the whole picture for it."
        }
    }
}

fn read_head(kept: &Path) -> Result<Value> {
    let path = kept.join("window.json");
    let text =
        std::fs::read(&path).with_context(|| format!("{} is not a kept window", kept.display()))?;
    let head: Option<Value> = serde_json::from_slice(&text).ok();
    ensure!(
        head.as_ref().is_none_or(|h| h["form"] == json!(FORM)),
        "{} is of another form; fill it again",
        path.display()
    );
    let kept_as = std::fs::read_to_string(kept.join(LIST)).unwrap_or_default();
    head.filter(|_| kept_as.trim() == sha256(&text))
        .with_context(|| {
            format!(
                "{} is not as it was kept (it lists the planes, their noise and the \
                 thresholds). {AGAIN}",
                path.display()
            )
        })
}

/// Where each block of a plane's samples begins, how many samples are listed
/// apart, and its SHA-256.
type Blocks = Vec<(u64, usize, String)>;

fn blocks_of(frame: &Value) -> Option<Blocks> {
    let one = |b: &Value| {
        let listed = b[1].as_u64()? as usize;
        Some((b[0].as_u64()?, listed, b[2].as_str()?.to_owned()))
    };
    frame["blocks"].as_array()?.iter().map(one).collect()
}

/// `planes.bin` of a window of `n` samples a plane, as long as its list says.
fn open_planes(dir: &Path, planes: &[(usize, Blocks)], n: usize) -> Result<std::fs::File> {
    let file = std::fs::File::open(dir.join("planes.bin"))
        .with_context(|| format!("planes.bin of {}", dir.display()))?;
    let long = file.metadata()?.len();
    let end = |blocks: &Blocks| blocks.last().map_or(0, |b| b.0 + packed_len(n, b.1) as u64);
    let whole = planes.iter().map(|p| end(&p.1)).max().unwrap_or(0);
    let lost: Vec<usize> = planes
        .iter()
        .filter(|p| end(&p.1) > long)
        .map(|p| p.0)
        .collect();
    ensure!(
        long == whole,
        "planes.bin holds {long} bytes and should hold {whole}: {} of {} planes are cut off{}. \
         {AGAIN}",
        lost.len(),
        planes.len(),
        lost.first()
            .map_or(String::new(), |p| format!(", from plane {p} on"))
    );
    Ok(file)
}

/// The bytes of one plane, its blocks one after another, each as it was kept.
fn read_blocks(
    file: &mut std::fs::File,
    plane: usize,
    blocks: &Blocks,
    n: usize,
) -> Result<Vec<u8>> {
    use std::io::{Read as _, Seek as _};
    let first = blocks.first().map_or(0, |b| b.0);
    let mut bytes = vec![0u8; blocks.iter().map(|b| packed_len(n, b.1)).sum()];
    file.seek(std::io::SeekFrom::Start(first))?;
    file.read_exact(&mut bytes)?;
    let sound = blocks.par_iter().all(|(at, listed, sha)| {
        let from = (at - first) as usize;
        sha256(&bytes[from..from + packed_len(n, *listed)]) == *sha
    });
    ensure!(
        sound,
        "plane {plane} is not as it was kept: planes.bin has changed on disk. {AGAIN}"
    );
    Ok(bytes)
}

/// Whether everything in a window's folder is as it was kept.
fn check(dir: &Path) -> Result<()> {
    let head = read_head(dir)?;
    let side = |i: usize| head["rect"][i].as_u64().unwrap_or(0) as usize;
    let n = side(2) * side(3);
    let frames = head["frames"].as_array().into_iter().flatten();
    let planes: Option<Vec<(usize, Blocks)>> = frames
        .map(|f| Some((f["plane"].as_u64()? as usize, blocks_of(f)?)))
        .collect();
    let planes = planes.context("window.json lacks something")?;
    let mut file = open_planes(dir, &planes, n)?;
    for (plane, blocks) in &planes {
        read_blocks(&mut file, *plane, blocks, n)?;
    }
    let whole = std::fs::read(dir.join("whole.f32")).context("whole.f32")?;
    ensure!(
        head["whole_sha256"] == json!(sha256(&whole)),
        "whole.f32 is not as it was kept"
    );
    Ok(())
}

/// One kept plane.
struct Plane {
    index: usize,
    chunk: usize,
    beta: Vec<f32>,
    blocks: Blocks,
}

/// A kept window, opened for folding.
struct Kept {
    file: std::fs::File,
    /// The kept rectangle's size, and the part of it folded: `[x, y, w, h]`.
    size: (usize, usize),
    part: [usize; 4],
    planes: usize,
    frames: Vec<Plane>,
    cfg: MergeConfig,
    halves: bool,
    thresholds: Vec<EnsembleThresholds>,
    /// The noise of the camera by colour, if the window's list or the caller has it.
    noise: Option<SiteNoise>,
    /// The camera and ISO that the caller named for it (`--camera`), and its model.
    camera: Option<String>,
    model: Option<NoiseModel>,
    /// The fold also finishes its half-stacks (`--finish --alone`).
    want_halves: bool,
}

/// The noise in a window's list, by colour.
fn noise_in(head: &Value) -> Option<SiteNoise> {
    let lines: [[f32; 2]; 3] = serde_json::from_value(head["noise"].clone()).ok()?;
    Some(SiteNoise(lines))
}

/// The engine's own model of `MODEL:ISO`, for a window with these levels.
fn noise_of(camera: &str, head: &Value) -> Result<NoiseModel> {
    let of = |name: &str| head[name].as_f64().map(|v| v as f32);
    let (model, iso) = camera
        .rsplit_once(':')
        .and_then(|(m, iso)| Some((m, iso.parse::<f32>().ok()?)))
        .with_context(|| format!("--camera {camera:?} is not MODEL:ISO"))?;
    let levels = of("black").zip(of("white"));
    let (black, white) = levels.context("window.json lacks its levels")?;
    let levels = Levels { black, white };
    let model = strehl_core::profile::noise_model_for(model, Some(iso), levels);
    ensure!(
        model.provenance == strehl_core::noise::Provenance::Profile,
        "--camera {camera}: the engine has no noise profile of that camera"
    );
    Ok(model)
}

impl Kept {
    fn open(dir: &Path, head: &Value, leave_out: Option<LeaveOut>) -> Result<Self> {
        let short = || format!("{}: window.json lacks something", dir.display());
        let int = |v: &Value| v.as_u64().map(|v| v as usize);
        let (w, h) = (int(&head["rect"][2]), int(&head["rect"][3]));
        let size = (w.with_context(short)?, h.with_context(short)?);
        let cut = if leave_out == Some(LeaveOut::Corner) {
            2
        } else {
            0
        };
        let one = leave_out == Some(LeaveOut::Pieces);
        // White noise stands in for each plane's own when the recipe says so.
        let own_noise = gatefloor::enabled() && leave_out != Some(LeaveOut::Noise);
        let frame = |f: &Value| -> Option<Plane> {
            Some(Plane {
                index: int(&f["plane"])?,
                chunk: if one { 0 } else { int(&f["chunk"])? },
                beta: match own_noise {
                    true => {
                        let beta = f["beta"].as_array()?.iter();
                        beta.map(|b| b.as_f64().map(|b| b as f32))
                            .collect::<Option<_>>()?
                    }
                    false => Vec::new(),
                },
                blocks: blocks_of(f)?,
            })
        };
        let list = |name: &str| head[name].as_array().with_context(short);
        let frames: Option<Vec<Plane>> = list("frames")?.iter().map(frame).collect();
        let frames = frames.with_context(short)?;
        let on_disk: Vec<_> = frames.iter().map(|f| (f.index, f.blocks.clone())).collect();
        let thresholds: Option<Vec<_>> = list("thresholds")?.iter().map(threshold_from).collect();
        // A whole render under white noise measures no thresholds either.
        let white = !gatefloor::enabled()
            && !head["switches"][gatefloor::GATE_FLOOR_ENV]
                .as_str()
                .is_some_and(|v| v.eq_ignore_ascii_case("white"));
        let filled = &head["merge"];
        let number = |name: &str| filled[name].as_f64().map(|v| v as f32).with_context(short);
        let mut cfg = MergeConfig {
            bands: int(&filled["bands"]).with_context(short)?,
            gate: number("gate")?,
            exponent: number("exponent")?,
            sharpen_per_octave: number("sharpen")?,
            relative_evidence: strehl_core::pyramid::coarse_evidence_default(),
            ..MergeConfig::default()
        };
        ensure!(
            filled["select"] == json!(format!("{:?}", cfg.select))
                && filled["base"] == json!(format!("{:?}", cfg.base)),
            "this window was filled with --pyramid-select or --pyramid-base, which are not \
             repeated here"
        );
        if leave_out == Some(LeaveOut::Sizes) {
            cfg.bands = cfg.bands.saturating_sub(2).max(1);
        }
        Ok(Self {
            file: open_planes(dir, &on_disk, size.0 * size.1)?,
            size,
            part: [cut, cut, size.0 - cut, size.1 - cut],
            planes: int(&head["planes"]).with_context(short)?,
            noise: noise_in(head),
            camera: None,
            model: None,
            want_halves: false,
            frames,
            cfg,
            halves: head["halves"].as_bool().with_context(short)? && !one,
            thresholds: if leave_out == Some(LeaveOut::Gate) || white {
                Vec::new()
            } else {
                thresholds.with_context(short)?
            },
        })
    }

    /// Read plane `f` into the buffers the fold takes it from.
    fn read(&mut self, f: usize, prep: &mut FramePrep) -> Result<()> {
        let n = self.size.0 * self.size.1;
        let Plane { index, blocks, .. } = &self.frames[f];
        ensure!(
            blocks.len() == self.planes + 1,
            "a kept plane lacks samples"
        );
        let bytes = read_blocks(&mut self.file, *index, blocks, n)?;
        let first = blocks[0].0;
        let (width, part) = (self.size.0, self.part);
        let to = prep.planes.iter_mut().chain([&mut prep.var]);
        blocks
            .iter()
            .zip(to)
            .collect::<Vec<_>>()
            .into_par_iter()
            .for_each(|((at, listed, _), to)| {
                let from = (at - first) as usize;
                let p = unpack(&bytes[from..from + packed_len(n, *listed)], n, *listed);
                *to = crop(&p, width, part);
            });
        let (g1, g2) = (&prep.planes[1], &prep.planes[2]);
        prep.luma
            .par_iter_mut()
            .zip(g1.par_iter().zip(g2))
            .for_each(|(l, (a, b))| *l = 0.5 * (a + b));
        prep.beta.clone_from(&self.frames[f].beta);
        Ok(())
    }

    fn geometry(&self) -> PlaneGeometry {
        PlaneGeometry {
            width: self.part[2],
            height: self.part[3],
        }
    }

    fn prep(&self) -> FramePrep {
        let px = self.part[2] * self.part[3];
        FramePrep {
            warp: WarpScratch::default(),
            planes: vec![Vec::new(); self.planes],
            luma: vec![0.0; px],
            var: Vec::new(),
            floor: None,
            beta: Vec::new(),
            accepted: true,
            glint: None,
        }
    }

    /// The fold of the whole render, over the kept planes: the same worker, the
    /// same pieces in the same order, the same finish but for the thresholds,
    /// which are the whole render's.
    ///
    /// With `by_rule`, a rule of the caller's has its say in the merge on the card.
    fn fold(
        &mut self,
        card: bool,
        winner: bool,
        pits: Option<Pits>,
        by_rule: Option<&Ruled>,
    ) -> Result<Folded> {
        let g = self.geometry();
        let domain = PyramidDomain::whole(g);
        let planes = colour_carry::band_planes();
        let cfg = self.cfg;
        let new = || BandMerge::new(g.width, g.height, planes, cfg);
        let mut worker = BandWorker::new(domain, self.cfg);
        worker.alt = self.halves.then(new);
        let chunks = 1 + self.frames.last().map_or(0, |f| f.chunk);
        if card {
            #[cfg(feature = "gpu")]
            strehl_gpu::set_pipeline_cache_dir(align_cmd::cache_root().join("gpu"));
            let line = worker
                .try_gpu(Some("the kept planes are already placed"))
                .map_err(|why| anyhow::anyhow!("the card cannot fold this window: {why}"))?;
            let line = match by_rule {
                // Said of the engine's own fold, and no processor runs a rule.
                Some(_) => line.replace("; bit-identical to the CPU fold", ""),
                None => line,
            };
            eprintln!("gpu fold        : {line}");
            #[cfg(feature = "gpu")]
            if let Some(gpu) = worker.gpu.as_mut().filter(|_| chunks > 1) {
                gpu.add_second_accumulator().map_err(anyhow::Error::msg)?;
            }
            #[cfg(feature = "gpu")]
            if let (Some(rule), Some(gpu)) = (by_rule, worker.gpu.as_mut()) {
                rule.enter(gpu)?;
            }
            worker.device_finish = Some(false);
        }
        // Under the haze rule a weight is known only once all planes are in, so
        // its winners are noted in a second fold, below.
        let ruled = self.cfg.relative_evidence.is_some();
        let mut watch = (winner && !ruled).then(|| Box::new(Watch::new(&worker.merge)));
        let mut prep = self.prep();
        let (mut merged, mut merged_alt) = (None, None);
        let model = match pits {
            Some(Pits::HandNoise) => Some(SiteNoise::BY_HAND),
            Some(_) => Some(self.noise.context("a window without its camera's noise")?),
            None => None,
        };
        // On the card the second read gathers them itself.
        let of_host = model.filter(|_| !card);
        let mut noise = of_host.map(|model| Extremes::new(g.pixels(), model));
        let started = Instant::now();
        let mut reading = 0.0;
        for f in 0..self.frames.len() {
            let t = Instant::now();
            self.read(f, &mut prep)?;
            reading += t.elapsed().as_secs_f64();
            if let Some(noise) = noise.as_mut() {
                noise.see(&prep.luma, &prep.var);
            }
            let Plane { index, chunk, .. } = self.frames[f];
            if let Some(w) = watch.as_mut() {
                w.next_plane(index);
            }
            #[cfg(feature = "gpu")]
            if let (Some(rule), Some(gpu)) = (by_rule, worker.gpu.as_mut()) {
                gpu.show_plane(rule.shown(f, &self.frames))
                    .map_err(anyhow::Error::msg)?;
            }
            worker.swap_half();
            worker.merge.watch(watch.take());
            worker.add_prepared_main(&prep, index, None);
            watch = worker.merge.watch(None);
            worker.swap_half();
            worker.next_half();
            if self
                .frames
                .get(f + 1)
                .is_none_or(|next| next.chunk != chunk)
            {
                worker.finish_chunk(&mut merged, &mut merged_alt)?;
                worker.reset_chunk();
            }
        }
        let mut device = take_finish_device(&mut worker);
        let mut merge = merged.context("this window keeps no planes")?;
        let mut halves = None;
        if let Some(mut odd) = merged_alt {
            match device.as_mut() {
                Some(dev) => {
                    let plans = self
                        .want_halves
                        .then(|| (merge.finish_plan(), odd.finish_plan()));
                    device_share_evidence(dev)?;
                    if let Some((a, b)) = &plans {
                        halves = Some([device_finish(dev, 0, a)?, device_finish(dev, 1, b)?]);
                    }
                    device_absorb(dev)?;
                    merge.absorb_device_finish(&odd);
                }
                None => {
                    merge.share_relative_evidence(&mut odd);
                    if self.want_halves {
                        let mut ws = Workspace::new(merge.sizes());
                        halves = Some([merge.finish(&mut ws), odd.finish(&mut ws)]);
                    }
                    merge.absorb(&odd);
                }
            }
        }
        merge.carry_thresholds(self.thresholds.clone());
        let plan = merge.finish_plan();
        let sizes = merge.sizes().to_vec();
        let mut mended = None;
        let light = match (device.as_mut(), pits) {
            (Some(dev), Some(pits)) if let Some(model) = model => {
                let first = (&mut merge, &plan);
                let (light, told) = self.read_again_on(dev, first, &mut prep, pits, model)?;
                mended = Some(told);
                light
            }
            (Some(dev), _) => device_finish(dev, 0, &plan)?,
            (None, Some(pits)) if let Some(noise) = noise => {
                // The first read's sums go before the second's are made.
                drop(worker);
                let nothing = BandMerge::new(1, 1, planes, MergeConfig::default());
                let first = std::mem::replace(&mut merge, nothing);
                let (light, told) = self.read_again(first, &plan, &mut prep, pits, noise)?;
                mended = Some(told);
                light
            }
            (None, _) => merge.finish(&mut Workspace::new(merge.sizes())),
        };
        #[cfg(feature = "gpu")]
        let did = match (by_rule, device.as_mut()) {
            (Some(rule), Some(gpu)) => {
                let told = gpu.rule_did().map_err(anyhow::Error::msg)?;
                Some(rule.mark(&told.context("a fold that forgot its rule")?))
            }
            _ => None,
        };
        #[cfg(not(feature = "gpu"))]
        let did = None;
        let seconds = started.elapsed().as_secs_f64();
        if winner && ruled {
            watch = Some(Box::new(Watch::new(&merge)));
            let mut again = new();
            let mut fws = FrameWorkspace::new(again.sizes(), planes);
            for f in 0..self.frames.len() {
                self.read(f, &mut prep)?;
                if let Some(w) = watch.as_mut() {
                    w.next_plane(self.frames[f].index);
                }
                again.watch(watch.take());
                fws.next_frame();
                let refs: Vec<&[f32]> = prep.planes.iter().map(Vec::as_slice).collect();
                let beta = (!prep.beta.is_empty()).then_some(prep.beta.as_slice());
                again.add_frame_with_gain(&refs, &prep.luma, &prep.var, beta, &mut fws);
                watch = again.watch(None);
            }
        }
        Ok(Folded {
            light,
            blends: plan.blends,
            sizes,
            watch,
            mended,
            halves,
            did,
            seconds,
            reading,
        })
    }

    /// The kept planes once more, for the merge of `STREHL_PYRAMID_PITS`: `merge`
    /// holds them all from the first read.
    fn read_again(
        &mut self,
        merge: BandMerge,
        plan: &strehl_core::pyramid::FinishPlan,
        prep: &mut FramePrep,
        pits: Pits,
        noise: Extremes,
    ) -> Result<(Vec<Vec<f32>>, Mended)> {
        let started = Instant::now();
        let mut again = PitRead::new(merge, plan, pits.mode(), noise);
        let mut judge = (pits == Pits::Placebo).then(|| self.prep());
        for f in 0..self.frames.len() {
            self.read(f, prep)?;
            if let Some(other) = judge.as_mut() {
                self.read((f + PLACEBO_ON) % self.frames.len(), other)?;
            }
            let planes = slices(&prep.planes);
            match &judge {
                Some(other) => again.add_judged_by(
                    plane_in(prep, &planes),
                    plane_in(other, &slices(&other.planes)),
                ),
                None => again.add(plane_in(prep, &planes)),
            }
        }
        Ok(self.told(again, pits, started))
    }

    /// [`Self::read_again`] on the card that folded the first read and holds it in its
    /// first accumulator.
    fn read_again_on(
        &mut self,
        device: &mut FinishDevice,
        (merge, plan): (&mut BandMerge, &strehl_core::pyramid::FinishPlan),
        prep: &mut FramePrep,
        pits: Pits,
        noise: SiteNoise,
    ) -> Result<(Vec<Vec<f32>>, Mended)> {
        let started = Instant::now();
        let mut again = super::pits::OnCard::begin(device, merge, plan, pits.mode(), noise)?;
        for f in 0..self.frames.len() {
            self.read(f, prep)?;
            again.add(prep);
        }
        Ok(self.told(again.end()?, pits, started))
    }

    /// The second read, finished, and what it says of itself.
    fn told(&self, again: PitRead, pits: Pits, started: Instant) -> (Vec<Vec<f32>>, Mended) {
        let (held, plain) = (again.held_bytes(), again.plain());
        let from_today = again.from_today();
        let done = again.finish();
        let told = Mended {
            from_today,
            plain,
            check: pits.check(),
            camera: self.camera.clone().filter(|_| pits != Pits::HandNoise),
            written: done.written_by_clamp(),
            mask: done.mask,
            by_clamp: done.by_clamp,
            held,
            seconds: started.elapsed().as_secs_f64(),
        };
        (done.light, told)
    }
}

/// What the second read says of itself.
struct Mended {
    /// By fine size, how far the new level lies from today's at most, in DN.
    from_today: [f32; 4],
    /// The share of darkest and brightest planes that have the model's own noise,
    /// and the least that one has over it.
    plain: (f64, f32),
    /// The hidden check it is, or `None` for the form itself.
    check: Option<String>,
    /// The camera and ISO whose noise it took from `--camera`; `None` where the
    /// window's own list has the noise, or the hidden check another one.
    camera: Option<String>,
    /// Of the px where it acts, the share that the last clamp wrote, and today's.
    written: [f64; 2],
    /// Where its fine sizes stand in the picture, 0 to 1.
    mask: Vec<f32>,
    /// By site, which greens those are ([`strehl_core::pyramid::Mended::by_clamp`]).
    by_clamp: Vec<u8>,
    /// Bytes it held beside the scratch of one plane.
    held: usize,
    seconds: f64,
}

struct Folded {
    light: Vec<Vec<f32>>,
    /// Per level, 1 where the merge chooses and 0 where it averages; `None`
    /// where the gate does not judge.
    blends: Vec<Option<Vec<f32>>>,
    sizes: Vec<LevelSize>,
    watch: Option<Box<Watch>>,
    mended: Option<Mended>,
    /// The two half-stacks, finished by themselves, when they are wanted.
    halves: Option<[Vec<Vec<f32>>; 2]>,
    /// The mark of a rule: its text, what was handed in and what it did.
    did: Option<Value>,
    /// The fold with its reading, and the reading alone.
    seconds: f64,
    reading: f64,
}

impl Folded {
    fn write(&self, dir: &Path, name: &str) -> Result<Value> {
        let write = |file: String, bytes: &[u8]| -> Result<()> {
            std::fs::write(dir.join(&file), bytes).with_context(|| format!("writing {file}"))
        };
        write(format!("light-{name}.f32"), &{
            let each = self.light.iter();
            each.flat_map(|p| bytes(p, f32::to_le_bytes))
                .collect::<Vec<u8>>()
        })?;
        for (k, blend) in self.blends.iter().enumerate() {
            if let Some(b) = blend {
                write(
                    format!("chosen-{name}-{k}.f32"),
                    &bytes(b, f32::to_le_bytes),
                )?;
            }
        }
        if let Some(watch) = &self.watch {
            for (k, (won, share)) in watch.winner().iter().zip(watch.share()).enumerate() {
                write(format!("winner-{k}.i32"), &bytes(won, i32::to_le_bytes))?;
                write(format!("share-{k}.f32"), &bytes(&share, f32::to_le_bytes))?;
            }
        }
        let mut said = json!({
            "seconds": self.seconds,
            "seconds_reading": self.reading,
            "judged": self.blends.iter().map(Option::is_some).collect::<Vec<_>>(),
            "winner": self.watch.is_some(),
        });
        if let Some(Mended {
            from_today,
            plain,
            check,
            camera,
            written,
            mask,
            by_clamp,
            held,
            seconds,
        }) = &self.mended
        {
            write(format!("pits-{name}.f32"), &bytes(mask, f32::to_le_bytes))?;
            write(format!("by-clamp-{name}.u8"), by_clamp)?;
            let share = |from: f32| {
                let over = mask.iter().filter(|m| **m > 0.0 && **m >= from).count();
                over as f64 / mask.len() as f64
            };
            said["pits"] = json!({
                "check": check,
                "camera": camera,
                "levels_from_today_dn": from_today,
                "noise_as_the_model": plain.0,
                "noise_over_the_model_least": plain.1,
                "acts": share(0.0),
                "acts_wholly": share(0.99),
                "written_by_clamp": written[0],
                "written_by_clamp_today": written[1],
                "held_bytes": held,
                "seconds_second_read": seconds,
            });
        }
        Ok(said)
    }
}

/// Whether another build filled this window (rule 52). It is folded then only
/// when `named` says which: for a look, never as a cache hit.
fn another_build(head: &Value, running: Option<&str>, named: Option<&str>) -> Result<bool> {
    let filled = head["build"].as_str().unwrap_or("not named");
    ensure!(
        named.is_none_or(|n| n.len() >= 8 && filled.starts_with(n)),
        "--filled-by does not name the build that filled this window, {filled}"
    );
    let another = running != Some(filled);
    ensure!(
        !another || named.is_some(),
        "another build of the program filled this window: {filled}. Fill it again with this one, \
         or fold it for a look with --filled-by {}",
        filled.get(..12).unwrap_or(filled)
    );
    Ok(another)
}

/// Why this window cannot be read twice as `STREHL_PYRAMID_PITS` asks: nothing is
/// ignored in silence.
fn pits_preflight(args: &WindowArgs, cfg: MergeConfig, planes: usize) -> Result<()> {
    let of_host = matches!(args.pits_check, Some(Pits::Sums64 | Pits::Placebo));
    let why = if args.on != On::Processor && of_host {
        Some("only the processor has this check: add --on processor")
    } else if args.winner {
        Some("--winner tells of the first read, and the picture would be the second's")
    } else {
        use strehl_core::pyramid::{site_detail_whole_default, site_lift_default};
        PitRead::refusal(
            cfg,
            planes,
            site_lift_default() && !site_detail_whole_default(),
        )
    };
    match why {
        Some(why) => bail!("{PITS_ENV}=two-reads is not possible here: {why}"),
        None => Ok(()),
    }
}

/// `strehl window`.
pub(crate) fn run_window(args: &WindowArgs) -> Result<()> {
    let head = read_head(&args.kept)?;
    let build = crate::pixel_shift_cmd::build_identity();
    let another = another_build(&head, build, args.filled_by.as_deref())?;
    if another {
        eprintln!(
            "FOR A LOOK ONLY : another build of the program filled this window, {}",
            head["build"].as_str().unwrap_or_default()
        );
    }
    ensure!(
        !(args.winner && args.on == On::Card),
        "--winner is written on the processor: use --on processor or --on both"
    );
    let ruled = Ruled::read(args, &head)?;
    let mut kept = Kept::open(&args.kept, &head, args.leave_out)?;
    let finish = match args.finish {
        true => Some(finish::Asked::read(args, &head)?),
        false => None,
    };
    let pits = pits_default().then(|| args.pits_check.unwrap_or(Pits::AsAsked));
    let one_exposure = strehl_core::pyramid::one_exposure_default();
    if let Some(camera) = args
        .camera
        .as_ref()
        .filter(|_| pits.is_some() || one_exposure.is_some() || args.finish)
    {
        ensure!(
            kept.noise.is_none(),
            "--camera: this window names its camera's noise itself"
        );
        let model = noise_of(camera, &head)?;
        kept.noise = Some(SiteNoise::of(&model));
        kept.model = Some(model);
        kept.camera = Some(camera.clone());
    }
    let edge = head["switches"][crate::highlight_fusion::edge::EDGE_ENV].as_str();
    let rule = one_exposure.is_some() || args.light.is_some();
    if let Some(said) = one_exposure::without_the_rule(edge, rule) {
        eprintln!("{said}");
    }
    if let Some(form) = one_exposure {
        let noise = kept.noise.with_context(|| {
            format!(
                "{} is not possible here: an older build filled this window, and its list does \
                 not hold the noise of its camera. Name the camera and its ISO, as in --camera \
                 ILCE-7CR:100",
                strehl_core::pyramid::ONE_EXPOSURE_ENV
            )
        })?;
        kept.cfg.one_exposure = Some(strehl_core::pyramid::OneExposure::of(&noise).with(form));
    }
    kept.want_halves = finish.as_ref().is_some_and(finish::Asked::alone);
    if pits.is_some() {
        pits_preflight(args, kept.cfg, kept.planes)?;
        ensure!(
            kept.noise.is_some() || pits == Some(Pits::HandNoise),
            "{PITS_ENV}=two-reads is not possible here: an older build filled this window, and its \
             list does not hold the noise of its camera. Fill it again, or name the camera and its \
             ISO, as in --camera ILCE-7CR:100"
        );
    }
    ensure!(
        args.pits_check.is_none() || pits.is_some(),
        "--pits-check needs --set {PITS_ENV}=two-reads"
    );
    let _carry = colour_carry::for_kept(kept.planes)?;
    std::fs::create_dir_all(&args.out)?;
    let mut doc = json!({
        "kept": args.kept,
        "key": head["key"],
        "same_build": !another,
        "build": build,
        "filled_by": head["build"],
        "recipe": locked(&RECIPE).take(),
        "at": [
            head["rect"][0].as_u64().unwrap_or(0) + kept.part[0] as u64,
            head["rect"][1].as_u64().unwrap_or(0) + kept.part[1] as u64,
        ],
        "size": [kept.part[2], kept.part[3]],
        "planes": kept.planes,
        "sites": head["sites"],
        "frames": kept.frames.len(),
        "carried_thresholds": !kept.thresholds.is_empty(),
    });
    let number = |name: &str| head[name].as_f64().map(|v| v as f32);
    let levels = number("black").zip(number("white"));
    let levels = levels.map(|(black, white)| Levels { black, white });
    if let Some((file, asked)) = args.light.as_ref().zip(finish.as_ref()) {
        let levels = levels.context("window.json lacks its levels")?;
        let light = finish::light_of(file, &kept)?;
        // Marked: nobody here knows how this light was made.
        doc["handed_in"] = json!({"file": file, "sha256": sha256(&std::fs::read(file)?)});
        doc["finished"] = kept.finish(asked, &light, None, levels, &args.out, "handed-in")?;
        std::fs::write(args.out.join("fold.json"), serde_json::to_vec_pretty(&doc)?)?;
        eprintln!(
            "HANDED IN       : {} was finished, and nothing folded",
            file.display()
        );
        return Ok(());
    }
    let mut both = Vec::new();
    for (name, card) in [("card", true), ("processor", false)] {
        if args.on != On::Both && (args.on == On::Card) != card {
            continue;
        }
        let mut folded = kept.fold(card, args.winner && !card, pits, ruled.as_ref())?;
        eprintln!(
            "folded          : {} planes on the {name} in {:.1} s, {:.1} s of it reading",
            kept.frames.len(),
            folded.seconds,
            folded.reading
        );
        doc[name] = folded.write(&args.out, name)?;
        if let Some(rule) = folded.did.take() {
            doc["rule"] = rule;
        }
        if let Some(asked) = &finish {
            let levels = levels.context("window.json lacks its levels")?;
            let halves = folded.halves.take();
            doc[name]["finished"] =
                kept.finish(asked, &folded.light, halves, levels, &args.out, name)?;
        }
        doc["levels"] = folded
            .sizes
            .iter()
            .map(|s| json!([s.width, s.height]))
            .collect();
        both.push(folded);
    }
    if let [card, processor] = both.as_slice() {
        let mut differ = 0usize;
        let mut first = None;
        let mut most = 0.0f32;
        for (c, (a, b)) in card.light.iter().zip(&processor.light).enumerate() {
            for (i, (a, b)) in a.iter().zip(b).enumerate() {
                if a.to_bits() != b.to_bits() {
                    differ += 1;
                    most = most.max((a - b).abs());
                    first.get_or_insert([c, i % kept.part[2], i / kept.part[2]]);
                }
            }
        }
        let of = card.light.iter().map(Vec::len).sum::<usize>();
        eprintln!("card, processor : {differ} of {of} values differ, by {most} DN at most");
        doc["differ"] = json!({"values": differ, "of": of, "most_dn": most, "first": first});
        if let (Some(a), Some(b)) = (&card.mended, &processor.mended) {
            let values = a.mask.iter().zip(&b.mask);
            let mask = values.filter(|(a, b)| a.to_bits() != b.to_bits()).count();
            let bits = a.by_clamp.iter().zip(&b.by_clamp);
            let by_clamp = bits.filter(|(a, b)| a != b).count();
            let told = a.from_today == b.from_today && a.plain == b.plain && a.written == b.written;
            eprintln!(
                "card, processor : of the second read's {} sites {mask} differ in the mask and \
                 {by_clamp} in the clamp's notes; what it says of itself is {}",
                a.mask.len(),
                if told { "the same" } else { "OTHERWISE" }
            );
            doc["differ"]["pits"] = json!({"mask": mask, "by_clamp": by_clamp, "told": told});
        }
    }
    std::fs::write(args.out.join("fold.json"), serde_json::to_vec_pretty(&doc)?)?;
    if let Some(check) = pits.and_then(Pits::check) {
        eprintln!("A CHECK         : --pits-check {check}. This light is not the form's");
    }
    Ok(())
}

#[cfg(test)]
#[path = "window-tests.rs"]
mod tests;
