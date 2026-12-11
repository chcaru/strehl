//! Frontier plan P4 steps 3 to 5 in the stack
//! (`STREHL_PIXEL_SHIFT_ASSEMBLY=exact`): a four-shot group assembled from
//! where its shots landed ([`strehl_core::exact_assembly`]), on the decoder
//! thread that decoded it, and parked as the virtual group N11 parks
//! ([`crate::measured_assembly::OUTPUT_OFFSETS`]), so the GPU fold and the
//! CPU fold read the same samples.
//!
//! Which groups. Every four-shot group whose members the measurement placed
//! (the witness's, or the group's own windows under
//! `STREHL_PIXEL_SHIFT_OFFSETS=windows`), whatever the gate said of a slip
//! or of a misregistration, both of which the kernel takes as positions.
//! The gate's refusal and the first-order correction are not used. Each of
//! these sends a group back to what `refused` does with it today (a group
//! the gate passed is assembled at its integer offsets with its residuals
//! compensated, a refused one is rebuilt by N11), and the group's record and
//! line say which and why:
//!
//! - **At its places**: every member within
//!   [`ea::NOMINAL_TOLERANCE`] of a whole photosite and the gate passed it
//!   (there the kernel and the nominal assembly agree within a tenth of the
//!   sensor noise; the default assembly is kept).
//! - **A failed measurement**: a member not placed (structure, a residual
//!   not finite, a shift over `MAX_SHIFT`), offsets unmeasurable, or a gate
//!   reason this assembly does not answer (the witness's local test, levels
//!   that disagree, another).
//! - **A position not known well enough**: its standard error over
//!   [`POSITION_ERROR`]. From the windows (spread over the root of their
//!   count, times 1.2533 for a median) when they placed the group, else
//!   from N11's twelve tile fits about the placement used (rms over the
//!   root of their count); none at all (fewer than [`MIN_TILES`] tiles and
//!   no windows) also falls back. Derived from the measurement's own error,
//!   as the brief asks: the round's spread gate of 0.05 photosite on the
//!   windows' scatter refused all thirty groups of `stillD`.
//! - **Members nearly coincident**: a colour whose noise gain no step of the
//!   regulariser's ladder brings under four times the nominal's
//!   ([`ea::GroupKernels::singular`]). Short of that the prior fills the
//!   missing parity and the record says so (`filled`).
//! - **Motion that is not one shift**: the leave-one-member-out guard
//!   ([`ea::guard`]) finds a member over [`ea::GUARD_CHI`] times its
//!   predicted noise in more than [`GUARD_SHARE`] of the judged tiles.
//!
//! A member more than half a photosite off its place is not a fallback: its
//! position is used as measured, its samples on the lattice they are on.
//!
//! The plane's noise (step 4): the green design's noise gain over the same
//! design's at the nominal places scales the injected model for this frame
//! (`measured_assembly::record_scale`, as N11's rebuilt planes do), so a
//! plane is gated at its own noise.
//!
//! P6's `assemble` value of `STREHL_FILLED_SITES` (not built here): a site
//! the map marks as filled by the camera is not a measurement. Its place is
//! [`Plan::build`]: drop those members' taps from the designs that read them
//! (a design over the remaining samples, `ea::design_at` with a member and
//! site filter) the way a clipped sample is handled per site in
//! `ea::assemble_band`.
use super::*;
use crate::measured_assembly::{FieldFit, MemberFit, OUTPUT_OFFSETS};
use strehl_core::clip::CONTAINER_MAX_DN;
use strehl_core::exact_assembly as ea;
use strehl_core::pixel_shift::cfa_colour;

/// The largest standard error of a member's position the assembly takes,
/// photosites. 0.05 photosite rms of planted position error costs 3 to 5 %
/// of a noise power at 0.25-0.35 cycles a photosite and stays far under the
/// nominal assembly's excess (lane p4-proto, `placebo.py` case `poserr`).
pub const POSITION_ERROR: f64 = 0.05;

/// Fewest tile fits a position's error is read from without windows.
pub const MIN_TILES: usize = 3;

/// Side of the guard's tiles, photosites.
pub const GUARD_TILE: usize = 128;

/// The share of judged tiles that may disagree before the group falls back.
pub const GUARD_SHARE: f64 = 0.02;

/// A group kept between [`StackGroups::prepare_with`] and
/// [`StackGroups::assemble_measured`] for this assembly.
pub(crate) struct Kept {
    pub members: [strehl_raw::Frame; 3],
    pub m: std::sync::Arc<GroupMeasurement>,
    /// The gate's reason (none: it passed).
    pub reason: Option<String>,
    pub windows: Option<std::sync::Arc<WindowRemeasure>>,
}

/// P4 steps 3-5: what the exact assembly did with a group (the record's
/// `exact` field).
#[derive(Clone, Debug, Default)]
pub struct ExactRecord {
    /// Assembled by the kernel.
    pub used: bool,
    /// Why not (the group then went the way `refused` sends it).
    pub fallback: Option<String>,
    /// Members 1-4's positions the kernel was designed for (member 1 at
    /// zero), photosites `[x, y]`; their exposure gains.
    pub positions: [[f64; 2]; 4],
    pub gains: [f64; 4],
    /// Members 2-4: the standard error of each position, photosites, and
    /// where it was read (`windows`, `tiles`).
    pub position_error: [Option<f64>; 3],
    pub error_from: &'static str,
    /// Members 2-4: the largest move of a member's position across the frame
    /// by its measured field (0 where one position holds), photosites.
    pub field_px: [f64; 3],
    /// Kernel sets designed (one, or one a block where a member's position
    /// varies across the frame).
    pub designs: usize,
    /// Red, green, blue: the regulariser, the noise over the nominal places'
    /// (the plane's factor, step 4), the worst parity's gain over the
    /// nominal mean, the taps of the largest kernel.
    pub s2: [f64; 3],
    pub noise_factor: [f64; 3],
    pub worst_gain: [f64; 3],
    pub taps: [usize; 3],
    /// A colour's regulariser was raised: the prior filled a lost parity.
    pub filled: bool,
    /// The guard: tiles judged, tiles that disagree, and per member the
    /// disagreeing tiles where it read the most.
    pub guard: Option<ea::GuardSummary>,
    /// Site-colours estimated from their nearest samples (their support
    /// read a clipped sample) and those written pinned.
    pub nearest_sites: u64,
    pub pinned_sites: u64,
}

impl ExactRecord {
    pub(crate) fn json(&self) -> Value {
        let finite = |v: f64| v.is_finite().then_some(v);
        json!({
            "used": self.used,
            "fallback": self.fallback,
            "positions": self.positions.map(|p| p.map(finite)),
            "gains": self.gains.map(finite),
            "position_error": self.position_error.map(|e| e.and_then(finite)),
            "error_from": self.error_from,
            "field_px": self.field_px.map(finite),
            "designs": self.designs,
            "s2": self.s2.map(finite),
            "noise_factor": self.noise_factor.map(finite),
            "worst_gain": self.worst_gain.map(finite),
            "taps": self.taps,
            "filled": self.filled,
            "guard": self.guard.map(|g| json!({
                "tiles": g.tiles,
                "disagree": g.disagree,
                "culprit": g.culprit,
            })),
            "nearest_sites": self.nearest_sites,
            "pinned_sites": self.pinned_sites,
        })
    }
}

/// Why a measured group is not taken by this assembly at all (before its
/// positions are read): `None` when it is.
pub(crate) fn not_taken(m: &GroupMeasurement, reason: Option<&str>) -> Option<String> {
    let fits = crate::measured_assembly::fits_of_check(&m.check);
    if !fits.iter().all(crate::measured_assembly::placeable) {
        return Some("a member not placed by the measurement".into());
    }
    if let Some(r) = reason {
        let k = report::kind(r);
        let answered = matches!(
            k,
            "offsets do not cover the four CFA parities"
                | "witness pairs misregistered"
                | "shifted photosites leave the sensor"
        );
        if !answered {
            return Some(format!("the gate's reason is not one of positions: {r}"));
        }
    } else if positions_of(&fits)
        .iter()
        .skip(1)
        .all(|p| (p[0] - p[0].round()).hypot(p[1] - p[1].round()) <= ea::NOMINAL_TOLERANCE)
        && m.check.parities
    {
        return Some(format!(
            "at its places (every member within {} photosite)",
            ea::NOMINAL_TOLERANCE
        ));
    }
    None
}

/// What the exact assembly would do with a group measured as `m` and
/// judged `reason` (the gate's), without assembling it: the record a
/// render would write (probes and reports; the stack decides the same way,
/// [`StackGroups::prepare_with`] and [`StackGroups::assemble_measured`]).
pub fn decide_exact(
    first: &strehl_raw::Frame,
    members: &[strehl_raw::Frame; 3],
    m: &GroupMeasurement,
    reason: Option<&str>,
    windows: Option<&WindowRemeasure>,
    noise: &strehl_core::noise::NoiseModel,
) -> ExactRecord {
    if let Some(why) = not_taken(m, reason) {
        return ExactRecord {
            fallback: Some(why),
            ..Default::default()
        };
    }
    Plan::build(first, members, m, windows, noise).record
}

/// Members 1-4's positions from members 2-4's fits.
fn positions_of(fits: &[MemberFit]) -> [[f64; 2]; 4] {
    let mut p = [[0.0; 2]; 4];
    for (k, f) in fits.iter().enumerate().take(3) {
        p[k + 1] = [
            f.offset.0 as f64 + f.residual[0],
            f.offset.1 as f64 + f.residual[1],
        ];
    }
    p
}

/// What the assembly will do with a group, decided once a process (it is
/// a pure function of the four files, the measurement and the model).
pub(crate) struct Plan {
    pub record: ExactRecord,
    /// The kernels, when the group is assembled.
    pub grid: Option<ea::KernelGrid>,
}

/// Plans by the group's files.
type Plans = std::sync::Mutex<HashMap<Vec<PathBuf>, std::sync::Arc<Plan>>>;
fn plans() -> &'static Plans {
    static P: std::sync::OnceLock<Plans> = std::sync::OnceLock::new();
    P.get_or_init(Default::default)
}

/// Groups assembled at once in the process: each holds four output buffers
/// beside its four members.
const SLOTS: usize = 2;

struct Slot;

fn slot_state() -> &'static (std::sync::Mutex<usize>, std::sync::Condvar) {
    static S: std::sync::OnceLock<(std::sync::Mutex<usize>, std::sync::Condvar)> =
        std::sync::OnceLock::new();
    S.get_or_init(|| (std::sync::Mutex::new(0), std::sync::Condvar::new()))
}

impl Slot {
    fn take() -> Self {
        let (m, cv) = slot_state();
        let mut n = m.lock().unwrap();
        while *n >= SLOTS {
            n = cv.wait(n).unwrap();
        }
        *n += 1;
        Self
    }
}

impl Drop for Slot {
    fn drop(&mut self) {
        let (m, cv) = slot_state();
        *m.lock().unwrap() -= 1;
        cv.notify_one();
    }
}

fn view(f: &strehl_raw::Frame) -> MemberView<'_> {
    MemberView {
        data: &f.data,
        stride: f.stride,
        buffer_height: f.buffer_height,
        active: [f.active.x, f.active.y, f.active.width, f.active.height],
        black: f.levels.black,
        white: f.levels.white,
    }
}

/// The black-subtracted level at which a sample is pinned at the raw
/// container's maximum (highlight fusion's and N11's test): it no longer
/// follows the scene. A bright sample under the pin is data.
fn clip_of(first: &strehl_raw::Frame) -> f32 {
    f32::from(CONTAINER_MAX_DN - 2) - first.levels.black
}

impl Plan {
    /// Decide and design (see the module).
    pub(crate) fn build(
        first: &strehl_raw::Frame,
        members: &[strehl_raw::Frame; 3],
        m: &GroupMeasurement,
        windows: Option<&WindowRemeasure>,
        noise: &strehl_core::noise::NoiseModel,
    ) -> Self {
        let fits = crate::measured_assembly::fits_of_check(&m.check);
        let pos = positions_of(&fits);
        let gains = m.check.gains;
        let mut record = ExactRecord {
            positions: pos,
            gains,
            ..Default::default()
        };
        let fail = |mut record: ExactRecord, why: String| {
            record.fallback = Some(why);
            Self { record, grid: None }
        };
        let same = members.iter().all(|f| {
            f.stride == first.stride
                && f.buffer_height == first.buffer_height
                && f.active == first.active
                && f.levels == first.levels
        });
        let l = crate::measured_assembly::Layout::of(first);
        if !same || !crate::measured_assembly::fits_buffer(&l) {
            return fail(record, "members of other geometry or levels".into());
        }
        // Each member's field over the frame and how well the tiles agree.
        let ffits: Vec<FieldFit> = crate::measured_assembly::field_fits(first, members, &fits);
        let used_windows = windows.filter(|w| w.used);
        for (k, f) in ffits.iter().enumerate().take(3) {
            let (e, from) = match used_windows {
                Some(w) => {
                    let p = &w.placement.members[k];
                    let n = w.placement.windows.len().max(1) as f64;
                    (
                        Some(1.2533 * p.spread[0].max(p.spread[1]) / n.sqrt()),
                        "windows",
                    )
                }
                None => (
                    (f.tiles >= MIN_TILES && f.rms.is_finite())
                        .then(|| f.rms / (f.tiles as f64).sqrt()),
                    "tiles",
                ),
            };
            record.position_error[k] = e;
            record.error_from = from;
        }
        for (k, f) in ffits.iter().enumerate() {
            record.field_px[k] = f.field.map_or(0.0, |fl| {
                let (w, h) = (first.active.width as f64, first.active.height as f64);
                [(0.0, 0.0), (w, 0.0), (0.0, h), (w, h)]
                    .iter()
                    .map(|&(x, y)| {
                        let d = field_at(&fl, x, y);
                        d[0].hypot(d[1])
                    })
                    .fold(0.0, f64::max)
            });
        }
        if let Some(k) =
            (0..3).find(|&k| !record.position_error[k].is_some_and(|e| e <= POSITION_ERROR))
        {
            let why = match record.position_error[k] {
                Some(e) => format!(
                    "member {} position known to {e:.3} photosite ({}), over {POSITION_ERROR}",
                    k + 2,
                    record.error_from
                ),
                None => format!(
                    "member {} position error not measurable (fewer than {MIN_TILES} tiles)",
                    k + 2
                ),
            };
            return fail(record, why);
        }
        // The kernels: one set, or one a block where a field moves a member.
        let settings = ea::SETTINGS;
        let fields: Vec<Option<crate::measured_assembly::Field>> =
            ffits.iter().map(|f| f.field).collect();
        let grid = if fields.iter().all(Option::is_none) {
            ea::KernelGrid::uniform(ea::design_group(&pos, &gains, &settings))
        } else {
            let at = |x: f64, y: f64| -> [[f64; 2]; 4] {
                let mut p = pos;
                for (k, f) in fields.iter().enumerate() {
                    if let Some(f) = f {
                        let d = field_at(f, x, y);
                        p[k + 1][0] += d[0];
                        p[k + 1][1] += d[1];
                    }
                }
                p
            };
            ea::KernelGrid::by_blocks(
                first.active.width,
                first.active.height,
                &at,
                &gains,
                &settings,
            )
        };
        record.designs = grid.sets.len();
        for c in 0..3 {
            let worst = grid
                .sets
                .iter()
                .max_by(|a, b| a.colour[c].gain.total_cmp(&b.colour[c].gain))
                .expect("a set");
            let ck = &worst.colour[c];
            record.s2[c] = grid.sets.iter().map(|s| s.colour[c].s2).fold(0.0, f64::max);
            record.noise_factor[c] = worst.noise_factor(c);
            record.worst_gain[c] = ck.worst_gain / ck.nominal_gain;
            record.taps[c] = ck.parity.iter().map(|d| d.taps.len()).max().unwrap_or(0);
        }
        record.filled = grid.sets.iter().any(|s| s.raised(&settings));
        if grid.sets.iter().any(ea::GroupKernels::singular) {
            return fail(
                record,
                "members nearly coincident (no regulariser brings the noise gain under four times the nominal's)"
                    .into(),
            );
        }
        // The guard.
        let views = [
            view(first),
            view(&members[0]),
            view(&members[1]),
            view(&members[2]),
        ];
        let mv = ea::Members {
            views: &views,
            clip: clip_of(first),
        };
        let g = ea::guard(&mv, &grid, noise, GUARD_TILE);
        let s = g.summary(ea::GUARD_MIN_SAMPLES);
        record.guard = Some(s);
        if s.tiles > 0 && s.disagree as f64 > GUARD_SHARE * s.tiles as f64 {
            let culprit = (0..4).max_by_key(|&k| s.culprit[k]).unwrap_or(0);
            return fail(
                record,
                format!(
                    "members disagree after assembly in {} of {} tiles (member {} most): motion that is not one shift",
                    s.disagree,
                    s.tiles,
                    culprit + 1
                ),
            );
        }
        record.used = true;
        Self {
            record,
            grid: Some(grid),
        }
    }
}

/// A field's displacement at active `(x, y)` (its affine part about its
/// centre, its offset and its row term).
fn field_at(f: &crate::measured_assembly::Field, x: f64, y: f64) -> [f64; 2] {
    let (dx, dy) = (x - f.centre[0], y - f.centre[1]);
    let r = f.rows.map_or([0.0, 0.0], |r| r.at(y));
    [
        f.offset[0] + f.a[0][0] * dx + f.a[0][1] * dy + r[0],
        f.offset[1] + f.a[1][0] * dx + f.a[1][1] * dy + r[1],
    ]
}

/// Rows a band of the assembly computes at once.
const BAND: usize = 32;
/// Bands computed side by side before they are written.
const BATCH: usize = 64;

/// Assemble the group into the virtual group in place: `first` becomes
/// virtual member 1 and `members` 2-4 ([`OUTPUT_OFFSETS`]); returns the
/// sites estimated from their nearest samples and those pinned.
pub(crate) fn assemble(
    first: &mut strehl_raw::Frame,
    members: &mut [strehl_raw::Frame; 3],
    grid: &ea::KernelGrid,
) -> (u64, u64) {
    let _slot = Slot::take();
    let l = crate::measured_assembly::Layout::of(first);
    let (w, h) = (l.w, l.h);
    let clip = clip_of(first);
    let black = l.black;
    let top = f32::from(CONTAINER_MAX_DN - 3);
    // Which value each virtual member takes at a site of parity (px, py):
    // red, blue, or the first or second half of green.
    let which: [[[u8; 4]; 2]; 2] = std::array::from_fn(|py| {
        std::array::from_fn(|px| {
            let mut first_green = true;
            std::array::from_fn(|j| {
                let (ox, oy) = OUTPUT_OFFSETS[j];
                match cfa_colour(px as isize + ox, py as isize + oy) {
                    0 => 0,
                    2 => 2,
                    _ => {
                        let v = if first_green { 1 } else { 3 };
                        first_green = false;
                        v
                    }
                }
            })
        })
    });
    let mut out: Vec<Vec<u16>> = std::iter::once(&*first)
        .chain(members.iter())
        .map(|f| f.data.clone())
        .collect();
    let (mut nearest, mut pinned) = (0u64, 0u64);
    {
        let views = [
            view(first),
            view(&members[0]),
            view(&members[1]),
            view(&members[2]),
        ];
        let mv = ea::Members {
            views: &views,
            clip,
        };
        let bands = h.div_ceil(BAND);
        for batch in (0..bands).step_by(BATCH) {
            let done: Vec<(usize, [Vec<u16>; 4], ea::BandStats)> = (batch
                ..(batch + BATCH).min(bands))
                .into_par_iter()
                .map(|b| {
                    let y0 = b * BAND;
                    let rows = BAND.min(h - y0);
                    let ([r, g, bl], st) = ea::assemble_band(&mv, grid, y0, rows);
                    let mut vals: [Vec<u16>; 4] = std::array::from_fn(|_| vec![0u16; rows * w]);
                    for yy in 0..rows {
                        let py = (y0 + yy) % 2;
                        for x in 0..w {
                            let i = yy * w + x;
                            let enc = |v: f32| -> u16 {
                                if v.is_nan() {
                                    CONTAINER_MAX_DN
                                } else {
                                    (black + v).round().clamp(0.0, top) as u16
                                }
                            };
                            let (er, eb) = (enc(r[i]), enc(bl[i]));
                            // Green over its two virtual samples, keeping
                            // half a DN in their mean.
                            let (ga, gb) = if g[i].is_nan() {
                                (CONTAINER_MAX_DN, CONTAINER_MAX_DN)
                            } else {
                                let twice =
                                    (2.0 * (black + g[i])).round().clamp(0.0, 2.0 * top) as u32;
                                ((twice / 2) as u16, (twice - twice / 2) as u16)
                            };
                            for (j, v) in vals.iter_mut().enumerate() {
                                v[i] = match which[py][x % 2][j] {
                                    0 => er,
                                    2 => eb,
                                    1 => ga,
                                    _ => gb,
                                };
                            }
                        }
                    }
                    (y0, vals, st)
                })
                .collect();
            for (y0, vals, st) in done {
                nearest += st.nearest;
                pinned += st.pinned;
                let rows = vals[0].len() / w;
                for (j, (ox, oy)) in OUTPUT_OFFSETS.iter().enumerate() {
                    for yy in 0..rows {
                        let by = (l.ay as isize + (y0 + yy) as isize + oy) as usize;
                        let bx = (l.ax as isize + ox) as usize;
                        out[j][by * l.stride + bx..by * l.stride + bx + w]
                            .copy_from_slice(&vals[j][yy * w..(yy + 1) * w]);
                    }
                }
            }
        }
    }
    let mut out = out.into_iter();
    first.data = out.next().expect("four buffers");
    for (m, d) in members.iter_mut().zip(out) {
        m.data = d;
    }
    (nearest, pinned)
}

/// The kind of a fallback reason, as the four-shot line counts it.
pub(crate) fn fallback_kind(why: &str) -> &'static str {
    if why.starts_with("at its places") {
        "at their places"
    } else if why.starts_with("a member not placed") {
        "a member not placed"
    } else if why.starts_with("the gate's reason") {
        "refused for other than positions"
    } else if why.contains("position known to") {
        "a position not known well enough"
    } else if why.contains("position error not measurable") {
        "a position error not measurable"
    } else if why.starts_with("members nearly coincident") {
        "members nearly coincident"
    } else if why.starts_with("members disagree after assembly") {
        "members disagree after assembly"
    } else {
        "other"
    }
}

impl StackGroups {
    /// P4: the record of a group the exact assembly does not take.
    pub(crate) fn record_not_exact(&self, index: usize, path: &Path, why: String) {
        self.record(index, path, |r| {
            r.exact = Some(ExactRecord {
                fallback: Some(why),
                ..Default::default()
            });
        });
    }

    /// P4: keep frame `index`'s decoded members for the exact assembly.
    pub(crate) fn keep_for_exact(&self, index: usize, kept: Kept) {
        self.exact_members.lock().unwrap().insert(index, kept);
    }

    /// P4: the exact assembly of frame `index`, kept by
    /// [`Self::prepare_with`]; or what `refused` does with the group when it
    /// cannot be taken.
    pub(crate) fn assemble_exact(
        &self,
        index: usize,
        frame: &mut strehl_raw::Frame,
        kept: Kept,
    ) -> Result<()> {
        let Kept {
            mut members,
            m,
            reason,
            windows,
        } = kept;
        let noise = self
            .noise
            .get()
            .context("a group was kept for the exact assembly before the noise model")?;
        let key: Vec<PathBuf> = std::iter::once(frame.path.clone())
            .chain(members.iter().map(|f| f.path.clone()))
            .collect();
        let known = plans().lock().unwrap().get(&key).cloned();
        let plan = match known {
            Some(p) => p,
            None => {
                let p = std::sync::Arc::new(Plan::build(
                    frame,
                    &members,
                    &m,
                    windows.as_deref(),
                    noise,
                ));
                plans()
                    .lock()
                    .unwrap()
                    .insert(key, std::sync::Arc::clone(&p));
                p
            }
        };
        let report = first_assembly_report(&frame.path);
        let Some(grid) = plan.grid.as_ref() else {
            let why = plan.record.fallback.clone().unwrap_or_default();
            self.record(index, &frame.path, |r| r.exact = Some(plan.record.clone()));
            if report {
                eprintln!(
                    "pixel shift     : frame {index} NOT assembled exactly ({}=exact): {why}; {}",
                    crate::measured_assembly::ENV,
                    if reason.is_some() {
                        "rebuilt from measured positions as refused groups are"
                    } else {
                        "assembled at its offsets as passing groups are"
                    }
                );
            }
            return self.fallback(index, frame, members, &m, reason);
        };
        let (nearest, pinned) = assemble(frame, &mut members, grid);
        let mut rec = plan.record.clone();
        rec.nearest_sites = nearest;
        rec.pinned_sites = pinned;
        let scale = rec.noise_factor[1] as f32;
        crate::measured_assembly::record_scale(index, scale);
        if report {
            eprintln!("{}", line(index, &rec));
        }
        self.record(index, &frame.path, |r| {
            r.verdict = Verdict::Assembled;
            r.compensated = false;
            r.members_used = 4;
            r.variance_scale = Some(scale);
            r.exact = Some(rec);
        });
        self.parked.lock().unwrap().insert(
            index,
            crate::align_cmd::MeasuredGroup {
                members,
                offsets: OUTPUT_OFFSETS,
                gains: [1.0; 4],
                residuals: None,
                keep: false,
            },
        );
        Ok(())
    }

    /// What `refused` does with a group: a passing one parked for the
    /// default assembly, a refused one rebuilt by N11.
    fn fallback(
        &self,
        index: usize,
        frame: &mut strehl_raw::Frame,
        members: [strehl_raw::Frame; 3],
        m: &GroupMeasurement,
        reason: Option<String>,
    ) -> Result<()> {
        let c = &m.check;
        match reason {
            None => {
                self.record(index, &frame.path, |r| {
                    r.verdict = Verdict::Assembled;
                    r.compensated = self.residual.sign().is_some();
                    r.members_used = 4;
                });
                self.parked.lock().unwrap().insert(
                    index,
                    crate::align_cmd::MeasuredGroup {
                        members,
                        offsets: c.offsets,
                        gains: c.gains,
                        residuals: self.residual.sign().map(|s| (c.residual, s)),
                        keep: false,
                    },
                );
                Ok(())
            }
            Some(reason) => {
                self.demoted.lock().unwrap().push((index, reason));
                self.assemble_n11(
                    index,
                    frame,
                    members.into(),
                    crate::measured_assembly::fits_of_check(c),
                    "refused by the gate",
                )
            }
        }
    }
}

/// The line a render prints for a group assembled exactly.
pub(crate) fn line(index: usize, r: &ExactRecord) -> String {
    let members: Vec<String> = (1..4)
        .map(|k| {
            format!(
                "m{} ({:+.3}, {:+.3}) +- {}{}",
                k + 1,
                r.positions[k][0],
                r.positions[k][1],
                r.position_error[k - 1].map_or("?".into(), |e| format!("{e:.3}")),
                if r.field_px[k - 1] > 0.0 {
                    format!(" field {:.3}", r.field_px[k - 1])
                } else {
                    String::new()
                }
            )
        })
        .collect();
    format!(
        "pixel shift     : frame {index} assembled EXACTLY from where its shots landed ({}=exact): {}; noise {:.3} / {:.3} / {:.3} of the nominal places (red / green / blue){}; {} design(s); guard {} of {} tiles; {} site-colours from their nearest samples (clipped support), {} pinned",
        crate::measured_assembly::ENV,
        members.join(", "),
        r.noise_factor[0],
        r.noise_factor[1],
        r.noise_factor[2],
        if r.filled {
            format!(
                "; a lost parity FILLED by the prior (s2 {:.2} / {:.2} / {:.2})",
                r.s2[0], r.s2[1], r.s2[2]
            )
        } else {
            String::new()
        },
        r.designs,
        r.guard.map_or(0, |g| g.disagree),
        r.guard.map_or(0, |g| g.tiles),
        r.nearest_sites,
        r.pinned_sites,
    )
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::measured_assembly::Mode;

    #[test]
    fn the_switch_takes_exact_and_falls_back_as_refused() {
        assert_eq!(Mode::parse(Some("exact")).unwrap(), Mode::Exact);
        assert_eq!(Mode::Exact.name(), "exact");
        assert!(Mode::Exact.active() && Mode::Exact.exact());
        assert!(Mode::Exact.rebuilds_refused() && !Mode::Exact.takes_passing());
        // The default stays `refused`, and no other value is exact.
        assert_eq!(Mode::parse(None).unwrap(), Mode::Refused);
        for v in [
            "refused",
            "gated",
            "measured",
            "negate",
            "measured-unscaled",
        ] {
            assert!(!Mode::parse(Some(v)).unwrap().exact(), "{v}");
        }
        let e = Mode::parse(Some("Exact")).unwrap_err().to_string();
        assert!(e.contains("exact"), "{e}");
    }

    /// A band-limited scene of a few cosines, by colour.
    fn scene(c: usize, x: f64, y: f64) -> f64 {
        let t = std::f64::consts::TAU;
        let v = 2000.0
            + 400.0 * (t * (0.013 * x + 0.007 * y)).cos()
            + 600.0 * (t * (0.11 * x - 0.06 * y) + 0.4).cos()
            + 120.0 * (t * (-0.05 * x + 0.21 * y) + 1.1).cos()
            + 60.0 * (t * (0.27 * x + 0.12 * y) + 2.0).cos();
        [1.0, 1.4, 0.8][c] * v
    }

    /// Four members of `scene`, member `k` at `pos[k]` (its photosite `q`
    /// sees member 1's `q - pos`), exposure `gains[k]`, a little
    /// deterministic noise; `moved`: member 3 displaced by a further
    /// `(dx, dy)` in the frame's top third.
    fn frames(
        pos: [[f64; 2]; 4],
        gains: [f64; 4],
        moved: Option<[f64; 2]>,
    ) -> [strehl_raw::Frame; 4] {
        let (aw, ah) = (768usize, 640usize);
        let (ox, oy) = (8usize, 6usize);
        let (stride, bh) = (aw + 2 * ox, ah + 2 * oy);
        std::array::from_fn(|k| {
            let mut data = vec![0u16; stride * bh];
            for by in 0..bh {
                for bx in 0..stride {
                    let (ax, ay) = (bx as f64 - ox as f64, by as f64 - oy as f64);
                    let c = pixel_shift::cfa_colour(ax as isize, ay as isize);
                    let mut p = pos[k];
                    if let (2, Some(d)) = (k, moved)
                        && ay < ah as f64 / 3.0
                    {
                        p[0] += d[0];
                        p[1] += d[1];
                    }
                    let n = ((bx * 31 + by * 17 + k * 7) % 11) as f64 - 5.0;
                    let v = 512.0 + gains[k] * scene(c, ax - p[0], ay - p[1]) + n;
                    data[by * stride + bx] = v.round() as u16;
                }
            }
            strehl_raw::Frame {
                data,
                stride,
                buffer_height: bh,
                active: strehl_raw::Region {
                    x: ox,
                    y: oy,
                    width: aw,
                    height: ah,
                },
                levels: strehl_core::noise::Levels {
                    black: 512.0,
                    white: 15360.0,
                },
                iso: Some(100.0),
                wb_coeffs: [2.0, 1.0, 1.5, f32::NAN],
                xyz_to_cam_rgbe: [[0.0; 3]; 4],
                color_matrices: Vec::new(),
                camera: "synthetic".into(),
                path: PathBuf::from(format!("exact-{k}")),
            }
        })
    }

    /// The measurement a check would make of members at `pos` (structure
    /// 1, no witness).
    fn measurement(pos: [[f64; 2]; 4], gains: [f64; 4]) -> GroupMeasurement {
        let mut c = GroupCheck {
            offsets: [(0, 0); 4],
            precision: [1.0; 4],
            residual: [[0.0; 2]; 4],
            gains,
            parities: false,
        };
        for (k, p) in pos.iter().enumerate().skip(1) {
            let o = (p[0].round() as isize, p[1].round() as isize);
            c.offsets[k] = o;
            c.residual[k] = [p[0] - o.0 as f64, p[1] - o.1 as f64];
        }
        c.parities = pixel_shift::covers_all_parities(&c.offsets);
        GroupMeasurement {
            check: c,
            witness: None,
            margins: [8; 4],
            levels_agree: true,
        }
    }

    fn stack(tag: &str, first: &strehl_raw::Frame) -> StackGroups {
        let others = [2, 3, 4].map(|k| PathBuf::from(format!("exact-{tag}-{k}")));
        let groups = StackGroups {
            noise: Default::default(),
            planes: vec![first.path.clone()],
            members: HashMap::from([(first.path.clone(), others)]),
            parked: Default::default(),
            demoted: Default::default(),
            recorded: (1, 0, 0),
            mode: GroupMode::Remosaic,
            residual: ResidualMode::Compensate,
            journal: None,
            companion_line: None,
            fold_demoted: crate::demoted_members::Mode::Off,
            demoted_members: Default::default(),
            assembly: Mode::Exact,
            extra: HashMap::new(),
            measured_members: Default::default(),
            exact_members: Default::default(),
            offsets: OffsetsMode::Witness,
            records: Default::default(),
            info: HashMap::new(),
        };
        let _ = groups.noise.set(super::super::tests::synthetic_noise());
        groups
    }

    /// The tag's frames, renamed so each test's plan is its own.
    fn run(
        tag: &str,
        pos: [[f64; 2]; 4],
        gains: [f64; 4],
        moved: Option<[f64; 2]>,
        reason: Option<&str>,
    ) -> (StackGroups, [strehl_raw::Frame; 4], strehl_raw::Frame) {
        let mut fr = frames(pos, gains, moved);
        for (k, f) in fr.iter_mut().enumerate() {
            f.path = PathBuf::from(format!("exact-{tag}-{}", k + 1));
        }
        let groups = stack(tag, &fr[0]);
        let [f0, f1, f2, f3] = fr.clone();
        groups.keep_for_exact(
            0,
            Kept {
                members: [f1, f2, f3],
                m: std::sync::Arc::new(measurement(pos, gains)),
                reason: reason.map(str::to_owned),
                windows: None,
            },
        );
        let mut frame = f0;
        groups.assemble_measured(0, &mut frame, true).unwrap();
        (groups, fr, frame)
    }

    /// Displaced members, every one off its place by a fraction: the group
    /// is assembled exactly, the virtual group parked for the gather reads
    /// back (by the default assembly, at the canonical offsets) the
    /// kernel's estimate at every site within half a DN, and the record and
    /// the plane's noise scale say so.
    #[test]
    fn a_displaced_group_is_assembled_exactly_into_the_virtual_group() {
        let pos = [[0.0, 0.0], [0.93, 0.21], [1.27, 1.12], [-0.11, 0.86]];
        let gains = [1.0, 0.997, 1.004, 1.002];
        let (groups, fr, frame) = run("displaced", pos, gains, None, None);
        let r = &groups.records()[0];
        let e = r.exact.as_ref().expect("an exact record");
        assert!(e.used, "{:?}", e.fallback);
        assert_eq!(r.verdict, Verdict::Assembled);
        assert_eq!(e.error_from, "tiles");
        assert!(
            e.position_error.iter().all(|v| v.is_some_and(|v| v < 0.02)),
            "{e:?}"
        );
        let g = groups.take(0).expect("parked");
        assert_eq!(g.offsets, OUTPUT_OFFSETS);
        assert_eq!(g.gains, [1.0; 4]);
        assert!(g.residuals.is_none());
        assert!(
            crate::measured_assembly::recorded_scale(0).is_none() || r.variance_scale.is_some()
        );
        // The kernel applied directly to the original members.
        let grid = ea::KernelGrid::uniform(ea::design_group(&pos, &gains, &ea::SETTINGS));
        let views = [view(&fr[0]), view(&fr[1]), view(&fr[2]), view(&fr[3])];
        let mv = ea::Members {
            views: &views,
            clip: clip_of(&fr[0]),
        };
        let (want, _) = ea::assemble_band(&mv, &grid, 0, fr[0].active.height);
        let vv = [
            view(&frame),
            view(&g.members[0]),
            view(&g.members[1]),
            view(&g.members[2]),
        ];
        let got = pixel_shift::assemble(&vv, &OUTPUT_OFFSETS, &[1.0; 4], [1.0; 3]);
        let mut worst = 0f32;
        for c in 0..3 {
            for (a, b) in got[c].iter().zip(&want[c]) {
                worst = worst.max((a - b).abs());
            }
        }
        assert!(
            worst <= 0.5 + 1e-3,
            "virtual group off the kernel by {worst}"
        );
        // And the kernel's estimate is the scene.
        let w = fr[0].active.width;
        let mut err = 0f64;
        for y in 32..fr[0].active.height - 32 {
            for x in 32..w - 32 {
                err = err.max((f64::from(got[1][y * w + x]) - scene(1, x as f64, y as f64)).abs());
            }
        }
        assert!(err < 8.0, "green off the scene by {err}");
    }

    /// A slip the gate refuses (a member a whole photosite past its place,
    /// on another member's lattice) is taken: its position is used as it
    /// is.
    #[test]
    fn a_slipped_member_is_assembled_on_its_own_lattice() {
        let pos = [[0.0, 0.0], [0.93, 0.21], [2.08, 1.12], [-0.11, 0.86]];
        let m = measurement(pos, [1.0; 4]);
        assert!(!m.check.parities);
        let reason = "offsets [(1, 0), (2, 1), (0, 1)] do not cover the four CFA parities: a shot slipped by a whole photosite";
        assert!(not_taken(&m, Some(reason)).is_none());
        let (groups, _, _) = run("slip", pos, [1.0; 4], None, Some(reason));
        let e = groups.records()[0].exact.clone().unwrap();
        assert!(e.used, "{:?}", e.fallback);
        assert_eq!(groups.take(0).unwrap().offsets, OUTPUT_OFFSETS);
        assert!(groups.demoted().is_empty());
    }

    /// Motion that is not one shift (member 3 moved a further 0.8
    /// photosite in the frame's top third): the guard sends the group back
    /// to today's path: a passing one parked at its offsets with its
    /// residuals, a refused one rebuilt by N11.
    #[test]
    fn motion_in_part_of_a_group_falls_back_to_todays_path() {
        let pos = [[0.0, 0.0], [0.93, 0.21], [1.27, 1.12], [-0.11, 0.86]];
        let (groups, _, _) = run("moved", pos, [1.0; 4], Some([0.0, 0.8]), None);
        let e = groups.records()[0].exact.clone().unwrap();
        assert!(!e.used, "{:?}", e.guard);
        let why = e.fallback.unwrap();
        assert_eq!(
            fallback_kind(&why),
            "members disagree after assembly",
            "{why}"
        );
        let s = e.guard.unwrap();
        assert_eq!(
            s.culprit.iter().enumerate().max_by_key(|c| c.1).unwrap().0,
            2,
            "{s:?}"
        );
        let g = groups.take(0).expect("parked at its offsets");
        assert_eq!(g.offsets, measurement(pos, [1.0; 4]).check.offsets);
        assert!(g.residuals.is_some());
        // Refused by the gate: rebuilt by N11 instead, and demoted.
        let reason = "witness pairs misregistered by 0.300 photosite after residual compensation";
        let (groups, _, _) = run(
            "moved-refused",
            pos,
            [1.0; 4],
            Some([0.0, 0.8]),
            Some(reason),
        );
        assert_eq!(groups.records()[0].verdict, Verdict::Rebuilt);
        assert_eq!(groups.demoted().len(), 1);
        assert_eq!(groups.take(0).unwrap().offsets, OUTPUT_OFFSETS);
    }

    /// The groups the assembly does not take, and why.
    #[test]
    fn groups_it_does_not_take_go_as_refused_sends_them() {
        let near = [[0.0, 0.0], [1.004, 0.0], [1.0, 0.997], [0.0, 1.006]];
        let m = measurement(near, [1.0; 4]);
        let why = not_taken(&m, None).unwrap();
        assert_eq!(fallback_kind(&why), "at their places");
        // The same group refused for a misregistration is taken.
        assert!(not_taken(&m, Some("witness pairs misregistered by 0.2 photosite")).is_none());
        let off = [[0.0, 0.0], [1.02, 0.0], [1.0, 1.0], [0.0, 1.0]];
        assert!(not_taken(&measurement(off, [1.0; 4]), None).is_none());
        for r in [
            "witness tiles disagree locally by 1.20 px at p99 (limit 0.50): motion, a focus slip or a wrong member",
            "offsets unmeasurable (too little scene structure)",
            "members disagree in black or white level",
        ] {
            let why = not_taken(&measurement(off, [1.0; 4]), Some(r)).unwrap();
            assert_eq!(
                fallback_kind(&why),
                "refused for other than positions",
                "{r}"
            );
        }
        let mut unplaced = measurement(off, [1.0; 4]);
        unplaced.check.precision[2] = 0.3;
        assert_eq!(
            fallback_kind(&not_taken(&unplaced, None).unwrap()),
            "a member not placed"
        );
    }

    /// A position known only roughly (the windows' spread large) falls
    /// back, by its standard error.
    #[test]
    fn a_position_not_known_well_enough_falls_back() {
        let pos = [[0.0, 0.0], [0.93, 0.21], [1.27, 1.12], [-0.11, 0.86]];
        let fr = frames(pos, [1.0; 4], None);
        let m = measurement(pos, [1.0; 4]);
        let member = |spread: f64| strehl_core::pixel_shift_windows::MemberPosition {
            position: [0.0; 2],
            spread: [spread, 0.01],
            binned: [0.0; 2],
            gain: 1.0,
            accepted: true,
            reason: None,
        };
        let w = |spread: f64| WindowRemeasure {
            placement: strehl_core::pixel_shift_windows::Placement {
                members: [member(0.02), member(spread), member(0.02)],
                windows: vec![[0, 0]; 10],
                level_dn: 300.0,
            },
            witness_reason: String::new(),
            used: true,
        };
        let noise = super::super::tests::synthetic_noise();
        let members = [fr[1].clone(), fr[2].clone(), fr[3].clone()];
        let ok = Plan::build(&fr[0], &members, &m, Some(&w(0.1)), &noise);
        assert!(ok.record.used, "{:?}", ok.record.fallback);
        assert_eq!(ok.record.error_from, "windows");
        // 1.2533 x 0.2 / sqrt(10) = 0.079 > 0.05.
        let bad = Plan::build(&fr[0], &members, &m, Some(&w(0.2)), &noise);
        let why = bad.record.fallback.unwrap();
        assert_eq!(
            fallback_kind(&why),
            "a position not known well enough",
            "{why}"
        );
        assert!(why.contains("member 3"), "{why}");
    }
}
