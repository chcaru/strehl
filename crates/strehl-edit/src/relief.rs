//! Relief (finish.md D4): a local Laplacian step in the finish, optional and
//! off by default (owner, 2026-12-15: "an option in Develop ... it's a
//! tradeoff").
//!
//! What it does. On the log2 luminance of the samples the finish develops
//! (the master after the neighbourhood stage), a local Laplacian filter
//! (Paris, Hasinoff and Kautz 2011, in the sampled form of Aubry et al. 2014)
//! keeps variations under one stop at every scale and compresses larger
//! steps by `beta`; the residual follows the same law about the subject's
//! median level. Its result is a gain per pixel. One exposure factor on that
//! gain then holds the light of the subject's brightest quarter (below), and
//! the gain multiplies the samples before the per-pixel development, in the
//! preview and in every export, SDR and HDR.
//!
//! The reference is lane screen-rest's matched picture (`d4match.py`, built on
//! the research round's `llf.py`), which the owner was shown: sigma 1 stop,
//! alpha 1, beta 0.6, sample levels every stop, levels to the coarsest,
//! the pyramids normalised by the matte, the residual remapped about the
//! matte's median, then the exposure matched. Strength 1.00 is beta 0.6.
//!
//! Two parts, as the specification has it ("run once per (master, beta) ...
//! cached; the preview multiplies by it"):
//!
//! - **The field** ([`ReliefField`]): the local Laplacian's gain, built once
//!   per photograph, neighbourhood stage (heals, backdrop, glints, dots: its
//!   input samples) and strength, on [`pool`], and remembered. Its matte does
//!   not read the look: it is the light the photograph's own placement shows
//!   (the default development) over [`MATTE_LIGHT`]. A look edit never
//!   rebuilds it.
//! - **The look** ([`Relief`]): per recipe, cheap. The gain's ease and the
//!   hold read today's shown light (the SDR view's display-linear luminance,
//!   BT.709, with Relief off), so they follow every edit. The ease is applied
//!   per sample where the sample is developed; the hold is one exposure factor
//!   found on a lattice the field keeps.
//!
//! The ground: a sample today's picture shows at or under [`MATTE_LIGHT`]
//! takes a gain of exactly 1, so every pixel today's picture shows at or near
//! black keeps its value bit for bit, whatever the field holds there.
//!
//! **What is measured on what.** Three numbers are of the whole subject: the
//! median the residual turns about, the field's own coarse levels, and the
//! hold's exposure. Until step P2's part f they were read from the picture with
//! all that lies on it, so one covered crumb moved the light of half of it. With
//! `relief_bare` they are read from the photograph without its covers (heals,
//! cleared dots) and without its regions ([`measured`]), and under a heal the
//! gain is covered as the light is ([`Healed`]). So a cover or a region acts
//! where it lies and nowhere else, and taking it off gives the same bytes as if
//! it had never been. The numbers themselves are not written down: they follow
//! from the photograph, the strength and the look, so they cannot go stale. A
//! layer before the curve is in them still, for it may be the whole light.
//!
//! What is held: the mean shown light over the subject's brightest quarter
//! (lattice points at or over the 75th percentile of today's light among
//! those over [`MATTE_LIGHT`]) equals today's to [`HOLD_TOLERANCE`].
//!
//! Two departures from the reference, both for the picture: the gain eases
//! in over the matte's first [`EDGE_STOPS`] stops of today's light instead of
//! starting at once, and the hold is over the subject's brightest quarter
//! instead of a crop.
use crate::{DevelopmentRecipe, LinearImage, gamut::GamutKnee, image::srgb_decode, recipe::luma};
use anyhow::{Result, bail, ensure};
use rayon::prelude::*;
use serde::Serialize;
use std::sync::{
    Arc, Condvar, Mutex, OnceLock,
    atomic::{AtomicBool, AtomicU32, AtomicU64, Ordering},
};

/// The control's range. 0 is off; 1 is the look the owner was shown.
pub const RELIEF_RANGE: std::ops::RangeInclusive<f32> = 0.0..=RELIEF_MAX;
/// The largest strength the control offers: beta 0.5, where the research
/// round's judgement put the start of a processed look.
pub const RELIEF_MAX: f32 = 1.25;
/// The strength the owner was shown (beta 0.6).
pub const RELIEF_REFERENCE: f32 = 1.0;
/// Detail under this many stops keeps its contrast at every scale.
const SIGMA: f32 = 1.0;
/// Sample levels every this many stops.
const STEP: f32 = 1.0;
/// Display-linear luminance over which today's picture shows a pixel.
pub const MATTE_LIGHT: f32 = 1e-3;
/// The matte's edge: the gain eases in over this many stops of shown light
/// above [`MATTE_LIGHT`], so the faintest tones (a silhouette's soft rim, the
/// velvet between scales) keep their order and no outline is cut at the
/// threshold. The reference's matte was hard (weight 1 at once): it cut a
/// lifted outline round the silhouette and blotches in black velvet. The
/// price: across these two stops the curve is steeper than the gain alone,
/// so the deepest tones' texture and noise rise more than their light.
pub const EDGE_STOPS: f32 = 2.0;
/// The hold's tolerance on the ratio of mean shown light.
pub const HOLD_TOLERANCE: f64 = 1e-3;
/// The share of the subject (by today's light) under the held part: the
/// brightest quarter is held.
pub const HOLD_FROM: f32 = 0.75;
/// About this many lattice points for the pivot and the hold.
const LATTICE_POINTS: f64 = 1.0e6;
/// Fields remembered: the Develop view's photograph and overview, an export
/// at another strength, and spares while the strength is dragged; bounded
/// in bytes too (a full-size field is 4 bytes a pixel).
const REMEMBERED: usize = 8;
const REMEMBERED_BYTES: usize = 640 << 20;

/// The filter's `beta` at a control strength: 1 at 0, 0.6 at 1.
pub fn relief_beta(strength: f32) -> f32 {
    1.0 - 0.4 * strength
}

/// Relief's own file beside a photograph's edits (rule 56): the recipe file
/// is read strictly by every build, so a new field there would make an older
/// build refuse the edits. Unknown fields are kept (`extra`) and written back
/// as they were, so a later build's fields survive this build's saves.
/// Written only while Relief is on.
#[derive(Clone, Debug, PartialEq, Serialize, serde::Deserialize)]
pub struct ReliefFile {
    pub format: u32,
    pub relief: f32,
    /// [`DevelopmentRecipe::relief_bare`]. Absent in every file from before it, and
    /// then not written either: such a photograph loads and renders as it did.
    #[serde(default, skip_serializing_if = "std::ops::Not::not")]
    pub bare: bool,
    /// Fields a later build wrote, kept as they were.
    #[serde(flatten)]
    pub extra: serde_json::Map<String, serde_json::Value>,
}

/// The format [`ReliefFile`] is written in.
pub const RELIEF_FORMAT: u32 = 1;

impl ReliefFile {
    pub fn new(relief: f32) -> Self {
        Self {
            format: RELIEF_FORMAT,
            relief,
            bare: false,
            extra: serde_json::Map::new(),
        }
    }

    /// What a recipe says of Relief.
    pub fn of(recipe: &DevelopmentRecipe) -> Self {
        let mut file = Self::new(recipe.relief);
        file.bare = recipe.relief_bare && recipe.relief > 0.0;
        file
    }

    /// Put it into a recipe.
    pub fn give(&self, recipe: &mut DevelopmentRecipe) {
        recipe.relief = self.relief;
        recipe.relief_bare = self.bare && self.relief > 0.0;
    }

    pub fn validate(&self) -> Result<()> {
        ensure!(
            self.format == RELIEF_FORMAT,
            "Relief in format {} is newer than this build",
            self.format
        );
        crate::recipe::bounded(
            self.relief,
            *RELIEF_RANGE.start(),
            *RELIEF_RANGE.end(),
            "relief",
        )
    }
}

/// Relief's file beside `recipe_file`: `<name>.strehl-relief.json` beside
/// `<name>.strehl-edits.json`, else `<recipe>.relief` (beside a saved
/// version's payload or a recovery record, which are scanned for `*.json`).
pub fn relief_path(recipe_file: &std::path::Path) -> std::path::PathBuf {
    let name = recipe_file
        .file_name()
        .map(|n| n.to_string_lossy().into_owned())
        .unwrap_or_default();
    match name.strip_suffix(".strehl-edits.json") {
        Some(stem) => recipe_file.with_file_name(format!("{stem}.strehl-relief.json")),
        None => recipe_file.with_extension("relief"),
    }
}

/// What one field and one look hold, for reports and tests.
#[derive(Clone, Copy, Debug, PartialEq, Serialize)]
pub struct ReliefReport {
    pub strength: f32,
    pub beta: f32,
    /// The field matte's median log2 norm (lattice).
    pub pivot_log2: f32,
    /// The exposure factor that holds the brightest quarter's light.
    pub exposure: f32,
    /// Pixels today's look shows over [`MATTE_LIGHT`] (the gain acts there);
    /// 0 where only the field was built.
    pub subject_pixels: u64,
    /// Pixels in the field's own matte (the placement's light).
    pub field_matte_pixels: u64,
    /// Pyramid levels and sample levels.
    pub levels: u32,
    pub samples: u32,
    /// Mean shown light over the held lattice points: today, and with Relief.
    pub held_light_today: f64,
    pub held_light_relief: f64,
    pub held_points: u64,
    pub hold_iterations: u32,
}

/// One lattice point the hold reads: its index, its staged sample and the
/// field's gain there.
#[derive(Clone, Copy)]
struct LatticePoint {
    i: u32,
    raw: [f32; 3],
    gain: f32,
}

/// The local Laplacian's gain of one photograph (one neighbourhood stage,
/// one strength), before the ease and the hold. Defined everywhere: outside
/// its matte it is the gain of the subject's smooth extension there.
pub(crate) struct ReliefField {
    pub width: u32,
    pub height: u32,
    pub gain: Vec<f32>,
    lattice: Vec<LatticePoint>,
    pub report: ReliefReport,
}

impl ReliefField {
    /// The gain at a pixel, the edges repeated.
    fn at(&self, x: i64, y: i64) -> f32 {
        let x = x.clamp(0, i64::from(self.width) - 1) as usize;
        let y = y.clamp(0, i64::from(self.height) - 1) as usize;
        self.gain[y * self.width as usize + x]
    }

    fn bytes(&self) -> usize {
        self.gain.len() * 4 + self.lattice.len() * std::mem::size_of::<LatticePoint>()
    }
}

/// The gain at exposure `k`, eased in by the weight `r`.
#[inline]
fn eased(g: f32, k: f32, r: f32) -> f32 {
    if r >= 1.0 { g * k } else { (g * k).powf(r) }
}

/// Relief under one recipe: the field and the hold's exposure factor.
pub(crate) struct Relief<'a> {
    pub field: Arc<ReliefField>,
    pub exposure: f32,
    pub report: ReliefReport,
    /// Inside the areas that keep the subject from the key; `None` without
    /// one in effect, and nothing of it is built.
    kept: Option<Kept<'a>>,
    /// The heals over `field`, where that was measured without them.
    healed: Healed,
}

/// Relief inside `Keep` areas (lane qf-keyarea). `field` read the keyed
/// picture: it takes what the key ate for black, lifts it too far and prints
/// the key's patches on it. What an area gives back is the picture without
/// the key, so its gain is that picture's, blended in by the area's share.
struct Kept<'a> {
    areas: crate::key_areas::KeyAreas<'a>,
    field: Arc<ReliefField>,
    /// That picture's exposure factor over the keyed one's.
    exposure: f32,
    healed: Healed,
}

/// The heals of a recipe, over a gain that was measured without them: the gain
/// under one comes from where its light comes from, matched to its surroundings
/// on the same ring. The gain of what lies under the cover would show its shape.
struct Healed(Vec<crate::neighbourhood::PreparedHeal>);

impl Healed {
    fn over(field: &ReliefField, recipe: &DevelopmentRecipe) -> Self {
        let on = recipe.heals.iter().filter(|h| h.enabled);
        let at = |x: i64, y: i64| [field.at(x, y); 3];
        Self(match recipe.relief_bare {
            true => on
                .map(|h| crate::neighbourhood::prepare_heal([field.width, field.height], h, at))
                .collect(),
            false => Vec::new(),
        })
    }

    /// The gains of `n` pixels of row `y` from column `x0`. `buffer` is used only
    /// where a heal lies.
    fn row<'b>(
        &self,
        field: &'b ReliefField,
        x0: u32,
        y: u32,
        n: usize,
        buffer: &'b mut Vec<f32>,
    ) -> &'b [f32] {
        let at = y as usize * field.width as usize + x0 as usize;
        let gains = &field.gain[at..at + n];
        let (left, row) = (i64::from(x0), i64::from(y));
        let right = left + n as i64 - 1;
        let here = |h: &crate::neighbourhood::PreparedHeal| {
            let all = h.columns(row);
            (*all.start()).max(left)..=(*all.end()).min(right)
        };
        if self.0.iter().all(|h| here(h).is_empty()) {
            return gains;
        }
        buffer.clear();
        buffer.extend_from_slice(gains);
        for heal in &self.0 {
            for x in here(heal) {
                if let Some(w) = heal.weight(x, row) {
                    let source = field.at(x + heal.offset[0], row + heal.offset[1]);
                    let g = &mut buffer[(x - left) as usize];
                    *g += (source * heal.gain[0] - *g) * w;
                }
            }
        }
        buffer
    }
}

/// The recipe that Relief's numbers are measured under: where they are the
/// subject's own, without its covers and without its regions.
fn measured(recipe: &DevelopmentRecipe) -> std::borrow::Cow<'_, DevelopmentRecipe> {
    use std::borrow::Cow;
    if !recipe.relief_bare {
        return Cow::Borrowed(recipe);
    }
    let mut bare = recipe.clone();
    bare.heals.clear();
    bare.ground_spots.clear();
    bare.key_areas.clear();
    bare.regions.clear();
    bare.layers_order.clear();
    bare.spatial.retain(|s| s.target_region.is_none());
    Cow::Owned(bare)
}

/// The recipe with the key off, for [`Kept`]: nothing of the areas is in it,
/// so no choice and no moved area builds a field.
fn key_off(recipe: &DevelopmentRecipe) -> DevelopmentRecipe {
    DevelopmentRecipe {
        backdrop: None,
        key_areas: Vec::new(),
        ..recipe.clone()
    }
}

impl Relief<'_> {
    /// The field's gains of `n` pixels of row `y` from column `x0`, for
    /// [`Self::gain`]. `buffer` is used only where an area keeps some.
    pub(crate) fn row<'b>(
        &'b self,
        x0: u32,
        y: u32,
        n: usize,
        buffer: &'b mut Vec<f32>,
    ) -> &'b [f32] {
        let Some(kept) = &self.kept else {
            return self.healed.row(&self.field, x0, y, n, buffer);
        };
        let (mut own, mut inner) = (Vec::new(), Vec::new());
        let keyed = self.healed.row(&self.field, x0, y, n, &mut own);
        // How much of the key's own gain each pixel keeps.
        buffer.clear();
        buffer.resize(n, 1.0);
        kept.areas.row(i64::from(x0), i64::from(y), buffer);
        for ((share, &g), &inside) in
            buffer
                .iter_mut()
                .zip(keyed)
                .zip(kept.healed.row(&kept.field, x0, y, n, &mut inner))
        {
            *share = if *share >= 1.0 {
                g
            } else {
                let inside = inside * kept.exposure;
                if *share <= 0.0 {
                    inside
                } else {
                    // Even in stops across the area's edge.
                    g * (inside / g).powf(1.0 - *share)
                }
            };
        }
        buffer
    }

    /// The gain for a sample of field gain `g` whose shown light today is
    /// `light`: exactly 1 at or under [`MATTE_LIGHT`].
    #[inline]
    pub(crate) fn gain(&self, g: f32, light: f32) -> f32 {
        if light <= MATTE_LIGHT {
            1.0
        } else {
            eased(g, self.exposure, edge_weight(light))
        }
    }

    /// Multiply the staged samples of the whole photograph (`staged`, the
    /// same size as the field) in place. `image` gives the development
    /// (baseline) and `knee` is the photograph's own.
    pub(crate) fn apply(
        &self,
        image: &LinearImage,
        staged: &mut LinearImage,
        recipe: &DevelopmentRecipe,
        knee: &GamutKnee,
    ) -> u64 {
        let pixel_recipe = recipe.without_neighbourhood();
        let prepared = pixel_recipe.prepare();
        let (w, h) = (staged.width as f32, staged.height as f32);
        let width = staged.width as usize;
        staged
            .pixels
            .par_chunks_mut(3 * width)
            .enumerate()
            .map_init(Vec::new, |buffer, (y, row)| {
                let gains = self.row(0, y as u32, width, buffer);
                let mut lit = 0;
                for (x, (p, &g)) in row.as_chunks_mut::<3>().0.iter_mut().zip(gains).enumerate() {
                    let raw = [p[0], p[1], p[2]];
                    let uv = [(x as f32 + 0.5) / w, (y as f32 + 0.5) / h];
                    let light = shown_light(image, raw, uv, &prepared, knee);
                    let g = self.gain(g, light);
                    if g != 1.0 {
                        for v in p {
                            *v *= g;
                        }
                    }
                    lit += u64::from(light > MATTE_LIGHT);
                }
                lit
            })
            .sum()
    }
}

/// Relief's own threads: every processor but two, so the display, its
/// presenter and the UI keep theirs while a field builds.
pub(crate) fn pool() -> &'static rayon::ThreadPool {
    static POOL: OnceLock<rayon::ThreadPool> = OnceLock::new();
    POOL.get_or_init(|| {
        let n = std::thread::available_parallelism().map_or(2, |n| n.get());
        rayon::ThreadPoolBuilder::new()
            .num_threads(n.saturating_sub(2).max(1))
            .thread_name(|i| format!("strehl-relief-{i}"))
            .build()
            .expect("Relief's threads")
    })
}

/// Fields built since start, for the "off enters nothing" test.
static BUILDS: AtomicU64 = AtomicU64::new(0);

#[doc(hidden)]
pub fn relief_builds() -> u64 {
    BUILDS.load(Ordering::Relaxed)
}

/// The hold's share for evidence tools only (a review's comparison with the
/// first round's brighter half); the product holds [`HOLD_FROM`].
static HOLD_SHARE: AtomicU32 = AtomicU32::new(0);

#[doc(hidden)]
pub fn relief_set_hold_from_for_evidence(share: f32) {
    HOLD_SHARE.store(share.to_bits(), Ordering::Relaxed);
}

fn hold_from() -> f32 {
    match HOLD_SHARE.load(Ordering::Relaxed) {
        0 => HOLD_FROM,
        bits => f32::from_bits(bits),
    }
}

enum SlotState {
    Empty,
    Building,
    Ready(Arc<ReliefField>),
}

struct Slot {
    state: Mutex<SlotState>,
    done: Condvar,
}

type Fields = Vec<(u64, Arc<Slot>)>;
static FIELDS: Mutex<Fields> = Mutex::new(Vec::new());
/// The fields the editor wants now, per photograph (image key, field keys;
/// the second one with the key off, while an area keeps something from it):
/// a build a newer edit of Relief has superseded stops when its caller has
/// stopped waiting for it.
static WANTED: Mutex<Vec<(u64, [u64; 2])>> = Mutex::new(Vec::new());
/// Holds remembered: (field key, look key) -> exposure and report.
type Looks = Vec<(u64, u64, f32, ReliefReport)>;
static LOOKS: Mutex<Looks> = Mutex::new(Vec::new());
const LOOKS_REMEMBERED: usize = 32;

fn mix(h: &mut u64, bytes: &[u8]) {
    for b in bytes {
        *h ^= u64::from(*b);
        *h = h.wrapping_mul(0x0100_0000_01b3);
    }
}

/// A photograph's identity for Relief's caches, never its address alone.
/// A loaded master ([`crate::load_tiff`]) gets a number of its own, unique
/// in this process, registered under its buffer when it is loaded (only the
/// 256 samples below are read, so the load costs nothing measurable whether
/// or not Relief is ever used); a new load at the same address replaces the
/// entry. A preview inherits its photograph's. A registration is found only
/// by the buffer's address and length and 256 samples spread over the whole
/// buffer, so a buffer replaced at that address without the loader (a render
/// made in memory) whose samples differ is not taken for the loaded one. An
/// image nobody registered (tests, images built in memory) is identified by
/// a hash of its whole content, computed at every call, so it cannot be
/// served a stale field. The limit: a buffer rewritten in place without the
/// loader, and only away from those 256 samples, would keep its old number;
/// no product path does that (the editor's masters come from `load_tiff`
/// and are shared read-only).
pub(crate) fn identity(image: &LinearImage) -> u64 {
    let (address, len, print) = (
        image.pixels.as_ptr() as usize,
        image.pixels.len(),
        spread(image),
    );
    if let Some(&(.., id)) = IDENTITIES
        .lock()
        .unwrap_or_else(|e| e.into_inner())
        .iter()
        .find(|(a, l, p, _)| *a == address && *l == len && *p == print)
    {
        return id;
    }
    content_hash(image)
}

/// Registered identities: (address, length, fingerprint, identity).
type Identities = Vec<(usize, usize, u64, u64)>;
static IDENTITIES: Mutex<Identities> = Mutex::new(Vec::new());
const IDENTITIES_REMEMBERED: usize = 256;

/// Loads numbered since start; 0 is never given.
static LOADS: AtomicU64 = AtomicU64::new(1);

/// Register a just-loaded master under a number of its own.
pub(crate) fn register_load(image: &LinearImage) {
    let mut h: u64 = 0x6c6f_6164_6564_0000;
    mix(&mut h, &LOADS.fetch_add(1, Ordering::Relaxed).to_le_bytes());
    register_identity(image, h);
}

/// Register `image`'s identity under its buffer.
fn register_identity(image: &LinearImage, id: u64) {
    let (address, len, print) = (
        image.pixels.as_ptr() as usize,
        image.pixels.len(),
        spread(image),
    );
    let mut ids = IDENTITIES.lock().unwrap_or_else(|e| e.into_inner());
    ids.retain(|(a, l, ..)| !(*a == address && *l == len));
    if ids.len() >= IDENTITIES_REMEMBERED {
        ids.remove(0);
    }
    ids.push((address, len, print, id));
}

/// A preview's identity: its photograph's and the reduction.
pub(crate) fn register_preview(parent: &LinearImage, preview: &LinearImage, max_edge: u32) {
    let mut h = identity(parent);
    mix(&mut h, b"preview");
    mix(&mut h, &max_edge.to_le_bytes());
    mix(&mut h, &preview.width.to_le_bytes());
    mix(&mut h, &preview.height.to_le_bytes());
    register_identity(preview, h);
}

/// 256 samples spread over the whole buffer, and its size.
fn spread(image: &LinearImage) -> u64 {
    let mut h: u64 = 0xcbf2_9ce4_8422_2325;
    let n = image.pixels.len();
    mix(&mut h, &(n as u64).to_le_bytes());
    mix(&mut h, &image.width.to_le_bytes());
    if n > 0 {
        for k in 0..256usize {
            let i = ((k as u128 * n as u128) / 256) as usize + k % 3;
            mix(&mut h, &image.pixels[i.min(n - 1)].to_bits().to_le_bytes());
        }
    }
    h
}

/// A hash of every sample (in chunks, in parallel, combined in order) and
/// of the size, origin and baseline.
#[doc(hidden)]
pub fn relief_content_hash(image: &LinearImage) -> u64 {
    content_hash(image)
}

fn content_hash(image: &LinearImage) -> u64 {
    const CHUNK: usize = 1 << 16;
    let chunks: Vec<u64> = image
        .pixels
        .par_chunks(CHUNK)
        .map(|chunk| {
            let mut h: u64 = 0x9E37_79B9_7F4A_7C15;
            for v in chunk {
                h = (h ^ u64::from(v.to_bits()))
                    .wrapping_mul(0xFF51_AFD7_ED55_8CCD)
                    .rotate_left(29);
            }
            h
        })
        .collect();
    let mut h: u64 = 0xcbf2_9ce4_8422_2325;
    mix(&mut h, &image.width.to_le_bytes());
    mix(&mut h, &image.height.to_le_bytes());
    mix(&mut h, &[image.origin as u8]);
    mix(
        &mut h,
        &serde_json::to_vec(&image.baseline).unwrap_or_default(),
    );
    for c in chunks {
        mix(&mut h, &c.to_le_bytes());
    }
    h
}

/// The field's key: the photograph, its neighbourhood stage (the field's
/// input samples) and the strength. Nothing of the look, and not the key
/// areas, which `build` leaves out of those samples.
fn field_key(image: &LinearImage, recipe: &DevelopmentRecipe) -> (u64, u64) {
    let image_key = identity(image);
    let mut h = image_key;
    mix(
        &mut h,
        &serde_json::to_vec(&recipe.heals).unwrap_or_default(),
    );
    mix(
        &mut h,
        &serde_json::to_vec(&recipe.backdrop).unwrap_or_default(),
    );
    mix(&mut h, &recipe.glints().to_bits().to_le_bytes());
    mix(
        &mut h,
        &serde_json::to_vec(&recipe.ground_spots).unwrap_or_default(),
    );
    mix(&mut h, &recipe.relief.to_bits().to_le_bytes());
    // One after the curve lies over what the field is of, and is not in it.
    let before = |l: &&crate::Layer| l.curve == crate::LayerPlace::Before;
    for layer in recipe.layers.iter().filter(before) {
        // One whose pixels are gone is not drawn, so it is another picture.
        let drawn = layer.here().is_some();
        let same = serde_json::to_vec(&(layer, drawn)).unwrap_or_default();
        mix(&mut h, &same);
    }
    (image_key, h)
}

/// The look's key for the hold: the recipe's development.
fn look_key(recipe: &DevelopmentRecipe) -> u64 {
    let mut h: u64 = 0xcbf2_9ce4_8422_2325;
    mix(&mut h, &serde_json::to_vec(recipe).unwrap_or_default());
    mix(&mut h, &hold_from().to_bits().to_le_bytes());
    h
}

/// The editor's Relief for `image` now (the Develop view's photograph). A
/// field build for this photograph at another strength or stage stops at its
/// next step once its caller has stopped waiting. Cheap: no pixel work.
pub fn relief_want(image: &LinearImage, recipe: &DevelopmentRecipe) {
    // Off wants no field (key 0): any build for this photograph may stop.
    let (image_key, keys) = if recipe.relief <= 0.0 {
        (identity(image), [0; 2])
    } else {
        let (image_key, key) = field_key(image, &measured(recipe));
        let second = if recipe.keeps_from_key() {
            field_key(image, &measured(&key_off(recipe))).1
        } else {
            key
        };
        (image_key, [key, second])
    };
    let mut wanted = WANTED.lock().unwrap_or_else(|e| e.into_inner());
    wanted.retain(|(k, _)| *k != image_key);
    if wanted.len() >= 16 {
        wanted.remove(0);
    }
    wanted.push((image_key, keys));
}

fn superseded(image_key: u64, key: u64) -> bool {
    WANTED
        .lock()
        .unwrap_or_else(|e| e.into_inner())
        .iter()
        .any(|(i, k)| *i == image_key && !k.contains(&key))
}

/// The slot for `key`, made the newest; old ones are forgotten by count and
/// bytes, never one being built and never an empty one a caller still holds
/// (hunt log Q65: between this call and its caller's mark as building, an
/// empty slot forgotten here would let a second caller build the same field
/// beside it). An empty slot only the cache holds (its build failed or was
/// stopped) may go: every new holder is made here, under the cache's lock.
fn slot(key: u64) -> Arc<Slot> {
    let mut fields = FIELDS.lock().unwrap_or_else(|e| e.into_inner());
    // Tests only: a field a test holds pinned comes back if the tests
    // running beside it have made it be forgotten (hunt log Q58).
    #[cfg(test)]
    tests::keep_pinned(&mut fields, key);
    if let Some(i) = fields.iter().position(|(k, _)| *k == key) {
        let entry = fields.remove(i);
        let slot = entry.1.clone();
        fields.push(entry);
        return slot;
    }
    let slot = Arc::new(Slot {
        state: Mutex::new(SlotState::Empty),
        done: Condvar::new(),
    });
    fields.push((key, slot.clone()));
    loop {
        let bytes: Vec<usize> = fields
            .iter()
            .map(
                |(_, s)| match &*s.state.lock().unwrap_or_else(|e| e.into_inner()) {
                    SlotState::Ready(f) => f.bytes(),
                    _ => 0,
                },
            )
            .collect();
        let total: usize = bytes.iter().sum();
        if fields.len() <= REMEMBERED && total <= REMEMBERED_BYTES {
            break;
        }
        // The oldest that is ready, or empty and held by nobody else, and
        // not the new one.
        let Some(i) = (0..fields.len() - 1).find(|&i| {
            let held = Arc::strong_count(&fields[i].1) > 1;
            match *fields[i].1.state.lock().unwrap_or_else(|e| e.into_inner()) {
                SlotState::Ready(_) => true,
                SlotState::Empty => !held,
                SlotState::Building => false,
            }
        }) else {
            break;
        };
        fields.remove(i);
    }
    slot
}

/// The field for `image` under `recipe`'s neighbourhood stage and strength,
/// or `None` when Relief is off (no work at all). `staged` may give the
/// samples after the neighbourhood stage when the caller has them.
///
/// One caller builds, on [`pool`]; others wait for it and stop waiting when
/// their `cancel` is set. The builder finishes even when its own caller
/// stops waiting (a pan at 100 % must not throw a field away), unless the
/// editor has since asked for another field of this photograph.
pub(crate) fn field(
    image: &LinearImage,
    recipe: &DevelopmentRecipe,
    staged: Option<&LinearImage>,
    cancel: &AtomicBool,
) -> Result<Option<Arc<ReliefField>>> {
    if recipe.relief <= 0.0 {
        return Ok(None);
    }
    let (image_key, key) = field_key(image, recipe);
    let slot = slot(key);
    {
        let mut state = slot.state.lock().unwrap_or_else(|e| e.into_inner());
        loop {
            match &*state {
                SlotState::Ready(f) => return Ok(Some(f.clone())),
                SlotState::Building => {
                    ensure!(!cancel.load(Ordering::Relaxed), "Relief cancelled");
                    state = slot
                        .done
                        .wait_timeout(state, std::time::Duration::from_millis(20))
                        .unwrap_or_else(|e| e.into_inner())
                        .0;
                }
                SlotState::Empty => {
                    *state = SlotState::Building;
                    break;
                }
            }
        }
    }
    // A builder that unwinds leaves the slot empty for the next caller.
    struct Reset<'a>(&'a Slot, bool);
    impl Drop for Reset<'_> {
        fn drop(&mut self) {
            if self.1 {
                *self.0.state.lock().unwrap_or_else(|e| e.into_inner()) = SlotState::Empty;
                self.0.done.notify_all();
            }
        }
    }
    let mut reset = Reset(&slot, true);
    let stop = || cancel.load(Ordering::Relaxed) && superseded(image_key, key);
    let built = pool().install(|| build(image, recipe, staged, &stop));
    reset.1 = false;
    let mut state = slot.state.lock().unwrap_or_else(|e| e.into_inner());
    let out = match built {
        Ok(f) => {
            let f = Arc::new(f);
            *state = SlotState::Ready(f.clone());
            Ok(Some(f))
        }
        Err(e) => {
            *state = SlotState::Empty;
            Err(e)
        }
    };
    slot.done.notify_all();
    out
}

/// Relief for `image` under `recipe`: the field and the hold, or `None` when
/// it is off; and both again with the key off, while an area keeps something
/// from the key.
pub(crate) fn relief<'a>(
    image: &LinearImage,
    recipe: &'a DevelopmentRecipe,
    staged: Option<&LinearImage>,
    cancel: &AtomicBool,
) -> Result<Option<Relief<'a>>> {
    let Some((field, exposure, report)) = held(image, recipe, staged, cancel)? else {
        return Ok(None);
    };
    let kept = match crate::key_areas::KeyAreas::kept(recipe, [image.width, image.height]) {
        None => None,
        Some(areas) => {
            let off = key_off(recipe);
            held(image, &off, None, cancel)?.map(|(field, own, _)| Kept {
                areas,
                healed: Healed::over(&field, &off),
                field,
                exposure: own / exposure,
            })
        }
    };
    Ok(Some(Relief {
        healed: Healed::over(&field, recipe),
        field,
        exposure,
        report,
        kept,
    }))
}

type Held = (Arc<ReliefField>, f32, ReliefReport);

/// The field and the hold for one recipe. The hold is remembered per field
/// and look.
fn held(
    image: &LinearImage,
    recipe: &DevelopmentRecipe,
    staged: Option<&LinearImage>,
    cancel: &AtomicBool,
) -> Result<Option<Held>> {
    // What the caller staged has the covers in it.
    let covers = recipe.heals.iter().any(|h| h.enabled)
        || !recipe.ground_spots.is_empty()
        || !recipe.key_areas.is_empty();
    let staged = staged.filter(|_| !recipe.relief_bare || !covers);
    let recipe = &*measured(recipe);
    let Some(field) = field(image, recipe, staged, cancel)? else {
        return Ok(None);
    };
    let (_, fkey) = field_key(image, recipe);
    let lkey = look_key(recipe);
    let remembered = LOOKS
        .lock()
        .unwrap_or_else(|e| e.into_inner())
        .iter()
        .find(|(f, l, _, _)| *f == fkey && *l == lkey)
        .map(|(_, _, k, r)| (*k, *r));
    let (exposure, report) = match remembered {
        Some(found) => found,
        None => {
            let found = pool().install(|| hold(image, recipe, &field, cancel))?;
            let mut looks = LOOKS.lock().unwrap_or_else(|e| e.into_inner());
            if looks.len() >= LOOKS_REMEMBERED {
                looks.remove(0);
            }
            looks.push((fkey, lkey, found.0, found.1));
            found
        }
    };
    Ok(Some((field, exposure, report)))
}

/// The final gain over the photograph and its report, for evidence tools.
#[doc(hidden)]
pub fn relief_gain(
    image: &LinearImage,
    recipe: &DevelopmentRecipe,
) -> Result<Option<(ReliefReport, Vec<f32>)>> {
    let cancel = AtomicBool::new(false);
    let staged = image.with_neighbourhood(recipe);
    let Some(relief) = relief(image, recipe, staged.as_ref(), &cancel)? else {
        return Ok(None);
    };
    let src = staged.as_ref().unwrap_or(image);
    let pixel_recipe = recipe.without_neighbourhood();
    let prepared = pixel_recipe.prepare();
    let knee = image.srgb_knee();
    let width = image.width as usize;
    let mut gain = vec![0.0f32; relief.field.gain.len()];
    let subject: u64 = gain
        .par_chunks_mut(width)
        .enumerate()
        .map_init(Vec::new, |buffer, (y, row)| {
            let gains = relief.row(0, y as u32, width, buffer);
            let mut lit = 0;
            for (x, (o, &g)) in row.iter_mut().zip(gains).enumerate() {
                let (raw, uv) = src.raw_uv(y * width + x);
                let light = shown_light(image, raw, uv, &prepared, &knee);
                *o = relief.gain(g, light);
                lit += u64::from(light > MATTE_LIGHT);
            }
            lit
        })
        .sum();
    let mut report = relief.report;
    report.subject_pixels = subject;
    Ok(Some((report, gain)))
}

/// The operator alone on a log2 luminance plane and its matte, for checks
/// against the research round's `llf.py`.
#[doc(hidden)]
pub fn relief_llf(
    width: usize,
    height: usize,
    l: Vec<f32>,
    matte: &[bool],
    beta: f32,
    pivot: f32,
) -> Result<Vec<f32>> {
    ensure!(l.len() == width * height && matte.len() == l.len());
    let mut report = empty_report(0.0, beta);
    Ok(llf(
        &Plane::new(width, height, l),
        matte,
        beta,
        pivot,
        &|| false,
        &mut report,
    )?
    .0
    .data)
}

fn empty_report(strength: f32, beta: f32) -> ReliefReport {
    ReliefReport {
        strength,
        beta,
        pivot_log2: 0.0,
        exposure: 1.0,
        subject_pixels: 0,
        field_matte_pixels: 0,
        levels: 0,
        samples: 0,
        held_light_today: 0.0,
        held_light_relief: 0.0,
        held_points: 0,
        hold_iterations: 0,
    }
}

/// The norm the placement uses: luminance, floored at blue's weight times
/// the largest channel.
#[inline]
pub(crate) fn norm(v: [f32; 3]) -> f32 {
    luma(v).max(0.0722 * v[0].max(v[1]).max(v[2]))
}

/// The light the SDR view shows for a sample: display-linear BT.709
/// luminance after the whole finish. `image` gives the baseline.
#[inline]
pub(crate) fn shown_light<R: crate::recipe::PixelRecipe + ?Sized>(
    image: &LinearImage,
    raw: [f32; 3],
    uv: [f32; 2],
    recipe: &R,
    knee: &GamutKnee,
) -> f32 {
    displayed_light(image.display_sample(raw, uv, recipe, knee))
}

/// The light of an SDR display value (sRGB coded).
#[inline]
pub(crate) fn displayed_light(display: [f32; 3]) -> f32 {
    luma(display.map(srgb_decode))
}

/// The gain's weight at today's shown light: 0 at or under the matte's
/// light, rising smoothly to 1 [`EDGE_STOPS`] above it.
#[inline]
fn edge_weight(light: f32) -> f32 {
    if light <= MATTE_LIGHT {
        return 0.0;
    }
    let t = ((light / MATTE_LIGHT).log2() / EDGE_STOPS).clamp(0.0, 1.0);
    // Never 0 inside the matte: the smallest weight a matte pixel takes.
    (t * t * (3.0 - 2.0 * t)).max(f32::MIN_POSITIVE)
}

fn stopped(stop: &dyn Fn() -> bool) -> Result<()> {
    if stop() {
        bail!("Relief cancelled: superseded");
    }
    Ok(())
}

fn lattice_step(w: usize, h: usize) -> usize {
    ((w as f64 * h as f64 / LATTICE_POINTS).sqrt().ceil() as usize).max(1)
}

/// The field: the local Laplacian on the staged samples' log norm, its matte
/// the light the photograph's own placement shows. No part of the look.
fn build(
    image: &LinearImage,
    recipe: &DevelopmentRecipe,
    staged: Option<&LinearImage>,
    stop: &dyn Fn() -> bool,
) -> Result<ReliefField> {
    BUILDS.fetch_add(1, Ordering::Relaxed);
    let strength = recipe.relief;
    crate::recipe::bounded(
        strength,
        *RELIEF_RANGE.start(),
        *RELIEF_RANGE.end(),
        "relief",
    )?;
    let beta = relief_beta(strength);
    // Key areas (lane qf-keyarea) are not in the field's picture: the field
    // reaches far, so an area in it would move the picture outside the area.
    // Inside, `Kept` has a field of its own.
    let plain;
    let (recipe, staged) = if recipe.key_areas.is_empty() {
        (recipe, staged)
    } else {
        plain = DevelopmentRecipe {
            key_areas: Vec::new(),
            ..recipe.clone()
        };
        (&plain, None)
    };
    let own;
    let src = match staged {
        Some(s) => s,
        None => match image.with_neighbourhood(recipe) {
            Some(s) => {
                own = s;
                &own
            }
            None => image,
        },
    };
    stopped(stop)?;
    // The placement's development: the matte reads no edit.
    let placement = DevelopmentRecipe::default();
    let prepared = placement.prepare();
    let knee = image.srgb_knee();
    let (w, h) = (image.width as usize, image.height as usize);
    let mut l = vec![0.0f32; w * h];
    let mut matte = vec![false; w * h];
    l.par_chunks_mut(w)
        .zip(matte.par_chunks_mut(w))
        .enumerate()
        .for_each(|(y, (lrow, mrow))| {
            for x in 0..w {
                let (raw, uv) = src.raw_uv(y * w + x);
                let n = norm(raw);
                lrow[x] = n.max(1e-9).log2();
                mrow[x] = n > 0.0 && shown_light(image, raw, uv, &prepared, &knee) > MATTE_LIGHT;
            }
        });
    stopped(stop)?;
    let step = lattice_step(w, h);
    let mut report = empty_report(strength, beta);
    report.field_matte_pixels = matte.par_iter().filter(|m| **m).count() as u64;
    let points: Vec<usize> = (0..h)
        .step_by(step)
        .flat_map(|y| (0..w).step_by(step).map(move |x| y * w + x))
        .collect();
    let mut pivots: Vec<f32> = points
        .iter()
        .filter(|&&i| matte[i])
        .map(|&i| l[i])
        .collect();
    if pivots.is_empty() {
        return Ok(ReliefField {
            width: image.width,
            height: image.height,
            gain: vec![1.0; w * h],
            lattice: Vec::new(),
            report,
        });
    }
    let mid = pivots.len() / 2;
    let pivot = *pivots.select_nth_unstable_by(mid, f32::total_cmp).1;
    report.pivot_log2 = pivot;
    drop(pivots);
    let (filtered, filled) = llf(&Plane::new(w, h, l), &matte, beta, pivot, stop, &mut report)?;
    drop(matte);
    // The gain against the input the operator saw: the sample's own level in
    // the matte, the subject's smooth extension outside it.
    let gain: Vec<f32> = filtered
        .data
        .par_iter()
        .zip(filled.data.par_iter())
        .map(|(o, l)| (o - l).exp2())
        .collect();
    drop(filtered);
    drop(filled);
    let lattice = points
        .into_iter()
        .filter_map(|i| {
            let (raw, _) = src.raw_uv(i);
            (norm(raw) > 0.0).then_some(LatticePoint {
                i: i as u32,
                raw,
                gain: gain[i],
            })
        })
        .collect();
    Ok(ReliefField {
        width: image.width,
        height: image.height,
        gain,
        lattice,
        report,
    })
}

/// The hold for one look: the exposure factor on the field's gain that keeps
/// the mean shown light of the subject's brightest quarter, found by a secant
/// in log space on the field's lattice.
fn hold(
    image: &LinearImage,
    recipe: &DevelopmentRecipe,
    field: &ReliefField,
    cancel: &AtomicBool,
) -> Result<(f32, ReliefReport)> {
    let pixel_recipe = recipe.without_neighbourhood();
    let prepared = pixel_recipe.prepare();
    let knee = image.srgb_knee();
    let mut report = field.report;
    let (w, h) = (field.width as usize, field.height as usize);
    let uv = |i: u32| {
        let i = i as usize;
        [
            ((i % w) as f32 + 0.5) / w as f32,
            ((i / w) as f32 + 0.5) / h as f32,
        ]
    };
    let lights: Vec<f32> = field
        .lattice
        .par_iter()
        .map(|p| shown_light(image, p.raw, uv(p.i), &prepared, &knee))
        .collect();
    let mut subject: Vec<f32> = lights
        .iter()
        .copied()
        .filter(|l| *l > MATTE_LIGHT)
        .collect();
    if subject.is_empty() {
        return Ok((1.0, report));
    }
    let at = ((subject.len() as f64 * f64::from(hold_from())) as usize).min(subject.len() - 1);
    let from = *subject.select_nth_unstable_by(at, f32::total_cmp).1;
    drop(subject);
    let held: Vec<(LatticePoint, f32)> = field
        .lattice
        .iter()
        .zip(&lights)
        .filter(|(_, l)| **l > MATTE_LIGHT && **l >= from)
        .map(|(p, l)| (*p, *l))
        .collect();
    report.held_points = held.len() as u64;
    let target = held.par_iter().map(|(_, l)| f64::from(*l)).sum::<f64>() / held.len() as f64;
    let mean_light = |k: f32| -> f64 {
        held.par_iter()
            .map(|(p, l)| {
                let g = eased(p.gain, k, edge_weight(*l));
                f64::from(shown_light(
                    image,
                    p.raw.map(|v| v * g),
                    uv(p.i),
                    &prepared,
                    &knee,
                ))
            })
            .sum::<f64>()
            / held.len() as f64
    };
    report.held_light_today = target;
    let mut k = 1.0f64;
    let mut light = mean_light(1.0);
    if target > 0.0 && light > 0.0 {
        let (mut lk_prev, mut r_prev) = (0.0f64, (light / target).ln());
        let mut lk = (target / light).ln();
        for iteration in 1..=12 {
            ensure!(!cancel.load(Ordering::Relaxed), "Relief cancelled");
            light = mean_light(lk.exp() as f32);
            report.hold_iterations = iteration;
            let r = (light / target).ln();
            if r.abs() < HOLD_TOLERANCE || (r - r_prev).abs() < 1e-12 {
                k = lk.exp();
                break;
            }
            let next = lk - r * (lk - lk_prev) / (r - r_prev);
            (lk_prev, r_prev, lk) = (lk, r, next.clamp(-8.0, 8.0));
            k = lk.exp();
        }
    }
    report.exposure = k as f32;
    report.held_light_relief = light;
    Ok((k as f32, report))
}

/// A single-channel image, row major.
#[derive(Clone, Debug)]
pub(crate) struct Plane {
    pub w: usize,
    pub h: usize,
    pub data: Vec<f32>,
}

impl Plane {
    pub(crate) fn new(w: usize, h: usize, data: Vec<f32>) -> Self {
        debug_assert_eq!(data.len(), w * h);
        Self { w, h, data }
    }
}

const K: [f32; 5] = [1.0 / 16.0, 4.0 / 16.0, 6.0 / 16.0, 4.0 / 16.0, 1.0 / 16.0];

#[inline]
fn clamp_index(i: isize, n: usize) -> usize {
    i.clamp(0, n as isize - 1) as usize
}

/// The 5-tap binomial blur with edges repeated, kept at even rows and
/// columns.
fn down(a: &Plane) -> Plane {
    let (w2, h2) = (a.w.div_ceil(2), a.h.div_ceil(2));
    let mut tmp = vec![0.0f32; h2 * a.w];
    tmp.par_chunks_mut(a.w).enumerate().for_each(|(i, row)| {
        for (u, k) in K.iter().enumerate() {
            let s = clamp_index(2 * i as isize + u as isize - 2, a.h);
            let src = &a.data[s * a.w..(s + 1) * a.w];
            for (o, v) in row.iter_mut().zip(src) {
                *o += k * v;
            }
        }
    });
    let mut out = vec![0.0f32; h2 * w2];
    out.par_chunks_mut(w2).enumerate().for_each(|(i, row)| {
        let src = &tmp[i * a.w..(i + 1) * a.w];
        for (j, o) in row.iter_mut().enumerate() {
            let mut acc = 0.0f32;
            for (v, k) in K.iter().enumerate() {
                acc += k * src[clamp_index(2 * j as isize + v as isize - 2, a.w)];
            }
            *o = acc;
        }
    });
    Plane::new(w2, h2, out)
}

/// The taps of the zero-stuffed 5-tap upsampling onto `n` samples, each
/// normalised by the same filter on the stuffing mask: (source, weight).
fn up_taps(n: usize) -> Vec<[(usize, f32); 3]> {
    (0..n)
        .map(|y| {
            let mut taps = [(0usize, 0.0f32); 3];
            let mut count = 0;
            let mut sum = 0.0f32;
            for (u, k) in K.iter().enumerate() {
                let s = clamp_index(y as isize + u as isize - 2, n);
                if s.is_multiple_of(2) {
                    let src = s / 2;
                    if let Some(t) = taps[..count].iter_mut().find(|t| t.0 == src) {
                        t.1 += k;
                    } else {
                        taps[count] = (src, *k);
                        count += 1;
                    }
                    sum += k;
                }
            }
            for t in &mut taps[..count] {
                t.1 /= sum;
            }
            taps
        })
        .collect()
}

/// Upsample `a` onto `w` x `h` (zero stuffing, the 5-tap blur, normalised).
fn up(a: &Plane, w: usize, h: usize) -> Plane {
    let tx = up_taps(w);
    let ty = up_taps(h);
    let mut tmp = vec![0.0f32; a.h * w];
    tmp.par_chunks_mut(w).enumerate().for_each(|(i, row)| {
        let src = &a.data[i * a.w..(i + 1) * a.w];
        for (o, taps) in row.iter_mut().zip(&tx) {
            let mut acc = 0.0f32;
            for &(s, k) in taps {
                if k != 0.0 {
                    acc += k * src[s];
                }
            }
            *o = acc;
        }
    });
    let mut out = vec![0.0f32; h * w];
    out.par_chunks_mut(w).enumerate().for_each(|(y, row)| {
        for &(s, k) in &ty[y] {
            if k != 0.0 {
                let src = &tmp[s * w..(s + 1) * w];
                for (o, v) in row.iter_mut().zip(src) {
                    *o += k * v;
                }
            }
        }
    });
    Plane::new(w, h, out)
}

#[inline]
fn remap(l: f32, g: f32, beta: f32) -> f32 {
    let d = l - g;
    let a = d.abs();
    if a <= SIGMA {
        g + d
    } else {
        g + d.signum() * (SIGMA + beta * (a - SIGMA))
    }
}

/// The pyramid depth the reference uses: to the coarsest level.
pub(crate) fn pyramid_levels(w: usize, h: usize) -> usize {
    let m = w.min(h).max(1) as f64;
    ((m.log2().floor() as i64) - 1).max(2) as usize
}

/// The matte's smooth extension: the ground takes the subject's levels from
/// coarser normalised levels, so no level sees the ground.
fn fill_ground(l: &Plane, matte: &[bool], levels: usize, stop: &dyn Fn() -> bool) -> Result<Plane> {
    let mut g = vec![l.clone()];
    let mut ws = vec![Plane::new(
        l.w,
        l.h,
        matte.iter().map(|&m| if m { 1.0 } else { 0.0 }).collect(),
    )];
    for _ in 0..levels + 1 {
        stopped(stop)?;
        let (a, w) = (g.last().unwrap(), ws.last().unwrap());
        let weighted = Plane::new(
            a.w,
            a.h,
            a.data.par_iter().zip(&w.data).map(|(v, w)| v * w).collect(),
        );
        let num = down(&weighted);
        let den = down(w);
        let level = Plane::new(
            num.w,
            num.h,
            num.data
                .par_iter()
                .zip(&den.data)
                .map(|(n, d)| if *d > 1e-6 { n / d.max(1e-6) } else { 0.0 })
                .collect(),
        );
        g.push(level);
        ws.push(den);
    }
    let mut ext = g.pop().unwrap();
    for i in (0..g.len()).rev() {
        let upv = up(&ext, g[i].w, g[i].h);
        let data = if i > 0 {
            g[i].data
                .par_iter()
                .zip(&ws[i].data)
                .zip(&upv.data)
                .map(|((v, w), u)| if *w > 0.05 { *v } else { *u })
                .collect()
        } else {
            l.data
                .par_iter()
                .zip(matte)
                .zip(&upv.data)
                .map(|((v, m), u)| if *m { *v } else { *u })
                .collect()
        };
        ext = Plane::new(g[i].w, g[i].h, data);
    }
    Ok(ext)
}

/// The local Laplacian filter on log2 luminance `l` with the subject
/// `matte`: sigma 1 stop, alpha 1, `beta`, sample levels every stop, the
/// residual remapped about `pivot`. Returns the filtered log2 luminance and
/// the input it filtered (`l` in the matte, its smooth extension outside).
pub(crate) fn llf(
    l: &Plane,
    matte: &[bool],
    beta: f32,
    pivot: f32,
    stop: &dyn Fn() -> bool,
    report: &mut ReliefReport,
) -> Result<(Plane, Plane)> {
    let levels = pyramid_levels(l.w, l.h);
    let l_in = fill_ground(l, matte, levels, stop)?;
    let mut big_g = vec![l_in.clone()];
    for _ in 1..levels {
        let next = down(big_g.last().unwrap());
        big_g.push(next);
    }
    let (lo, hi) = l_in
        .data
        .par_iter()
        .fold(
            || (f32::INFINITY, f32::NEG_INFINITY),
            |(a, b), &v| (a.min(v), b.max(v)),
        )
        .reduce(
            || (f32::INFINITY, f32::NEG_INFINITY),
            |(a, b), (c, d)| (a.min(c), b.max(d)),
        );
    let count = ((hi + STEP - lo) / STEP).ceil().max(1.0) as usize;
    report.levels = levels as u32;
    report.samples = count as u32;
    let mut out: Vec<Plane> = big_g
        .iter()
        .map(|p| Plane::new(p.w, p.h, vec![0.0; p.w * p.h]))
        .collect();
    for j in 0..count {
        stopped(stop)?;
        let gj = lo + j as f32 * STEP;
        let remapped = Plane::new(
            l_in.w,
            l_in.h,
            l_in.data.par_iter().map(|&v| remap(v, gj, beta)).collect(),
        );
        let mut g = remapped;
        for i in 0..levels - 1 {
            let coarser = down(&g);
            let upv = up(&coarser, g.w, g.h);
            out[i]
                .data
                .par_iter_mut()
                .zip(&big_g[i].data)
                .zip(&g.data)
                .zip(&upv.data)
                .for_each(|(((o, gg), v), u)| {
                    let wgt = (1.0 - (gg - gj).abs() / STEP).clamp(0.0, 1.0);
                    if wgt > 0.0 {
                        *o += wgt * (v - u);
                    }
                });
            g = coarser;
        }
    }
    let last = levels - 1;
    out[last].data = big_g[last]
        .data
        .iter()
        .map(|&v| remap(v, pivot, beta))
        .collect();
    drop(big_g);
    let mut img = out.pop().unwrap();
    while let Some(level) = out.pop() {
        let mut upv = up(&img, level.w, level.h);
        upv.data
            .par_iter_mut()
            .zip(&level.data)
            .for_each(|(u, v)| *u += v);
        img = upv;
    }
    Ok((img, l_in))
}

#[cfg(test)]
#[path = "relief-tests.rs"]
mod tests;
