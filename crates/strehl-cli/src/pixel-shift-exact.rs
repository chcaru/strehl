//! Frontier plan P4 steps 3 to 5 in the stack
//! (`STREHL_PIXEL_SHIFT_ASSEMBLY=exact`): a four-shot group assembled from
//! where its shots landed ([`strehl_core::exact_assembly`]), on the decoder
//! thread that decoded it, and parked as the virtual group N11 parks
//! ([`crate::measured_assembly::OUTPUT_OFFSETS`]), so the GPU fold and the
//! CPU fold read the same samples.
//!
//! Which groups. Every four-shot group, whatever the gate said of a slip,
//! a misregistration, photosites leaving the buffer, an unmeasurable fit or
//! the witness's local test: the root's ruling of 2026-12-10 is that under
//! `exact` every member position comes from the reworked measurement
//! (`strehl_core::pixel_shift_windows`, the group's own windows: green-only
//! luma iterated to a vanishing remainder, an honest `sigma`), never from
//! the witness's reading, which reads pair shifts 1.28 to 1.32 times too
//! high (lane p4a's rework). So the measurement runs for every group under
//! `exact` (it is reused where `STREHL_PIXEL_SHIFT_OFFSETS=windows` already
//! ran it), on the decoder thread, once a process; the record counts it
//! (`windows_measured`). The gate's refusal and the first-order correction
//! are not used. Each of these sends a group back to what `refused` does
//! with it today (a group the gate passed is assembled at its integer
//! offsets with its residuals compensated, a refused one is rebuilt by
//! N11), and the group's record and line say which and why:
//!
//! - **A gate reason that is not about positions**: the members disagree in
//!   level, a comparison arm, another. (The witness's local test is not
//!   one of these: it reads at the witness's inflated scale, and the guard
//!   below measures the same motion from honest positions. A design choice
//!   for the root to see.)
//! - **A failed measurement**: a member the windows do not place (too few
//!   windows, a spread or an uncertainty over the measurement's own
//!   limits), with the measurement's reason.
//! - **At its places**: every member within [`ea::NOMINAL_TOLERANCE`] of a
//!   whole photosite and the gate passed it (there the kernel and the
//!   nominal assembly agree within a tenth of the sensor noise; the default
//!   assembly is kept).
//! - **A position not known well enough at a place**: the error a member's
//!   position carries at a place across the field over [`POSITION_ERROR`].
//!   It is not the error of the mean position: it is the windows'
//!   scatter about the placement used (one position, or an affine field
//!   across the windows where that explains the scatter by
//!   [`FIELD_GAIN`]), less what the windows' own standard errors explain,
//!   combined with the measurement's `sigma` ([`PlaceFit`]).
//! - **Members nearly coincident**: a colour whose noise gain no step of the
//!   regulariser's ladder brings under four times the nominal's
//!   ([`ea::GroupKernels::singular`]). Short of that the prior fills the
//!   missing parity and the record says so (`filled`).
//! - **Motion that is not one shift**: the leave-one-member-out guard
//!   ([`ea::guard`]). Judged on the tiles that could show a misplacement
//!   (detail enough that 0.2 photosite would add half a noise unit,
//!   [`ea::GUARD_DETAIL`]): a cluster of at least [`ea::GUARD_CLUSTER`]
//!   touching tiles where a member reads over [`ea::GUARD_CHI_DETAIL`] times
//!   its predicted noise falls the group back however small a share of the
//!   frame it is, as does more than [`GUARD_SHARE`] of those tiles
//!   scattered; single scattered tiles do not
//!   ([`ea::GuardSummary::falls_back`]).
//!
//! A member more than half a photosite off its place is not a fallback: its
//! position is used as measured, its samples on the lattice they are on.
//!
//! The plane's noise (step 4): each colour's design noise gain over the same
//! design's at the nominal places scales that colour's planes of the
//! injected model for this frame (`measured_assembly::record_colour_scales`,
//! read by `demoted_noise::frame_model`), so a plane is gated at its own
//! noise, red and blue included.
//!
//! P6's `assemble` value of `STREHL_FILLED_SITES` (not built here): a site
//! the map marks as filled by the camera is not a measurement. Its place is
//! [`Plan::build`] and `ea::design_at`, whose sample filter must then take
//! the sample's absolute row (filled blue rows are whole sensor rows at
//! irregular gaps): re-design without those taps, a small table keyed by
//! the filled rows' pattern near each output row. Not the clipped path's
//! drop to the nearest samples, which would cost most blue sites their
//! exact assembly (the review of this lane).
use super::*;
use crate::measured_assembly::OUTPUT_OFFSETS;
use strehl_core::clip::CONTAINER_MAX_DN;
use strehl_core::exact_assembly as ea;
use strehl_core::pixel_shift::cfa_colour;

/// The largest error a member's position may carry at a place across the
/// field, photosites. 0.05 photosite rms of planted position error costs 3
/// to 5 % of a noise power at 0.25-0.35 cycles a photosite and stays far
/// under the nominal assembly's excess (lane p4-proto, `placebo.py` case
/// `poserr`).
pub const POSITION_ERROR: f64 = 0.05;

/// An affine field across the windows replaces one position when it lowers
/// the windows' excess scatter by at least this much, photosites.
pub const FIELD_GAIN: f64 = 0.01;

/// Fewest used windows a member's field is fitted from.
pub const FIELD_WINDOWS: usize = 6;

/// Side of the guard's tiles, photosites.
pub const GUARD_TILE: usize = 128;

/// The share of judged tiles that may disagree before the group falls back
/// (the core's rule, [`ea::GuardSummary::falls_back`]).
pub const GUARD_SHARE: f64 = ea::GUARD_SHARE;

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
    /// Members 2-4: the error each position carries at a place across the
    /// field (scatter about the placement used, combined with `sigma`),
    /// photosites, and where it was read (`windows`).
    pub position_error: [Option<f64>; 3],
    pub error_from: &'static str,
    /// Members 2-4: the measurement's `sigma` (the larger axis) and the
    /// windows' scatter about the placement used, less their own errors.
    pub position_sigma: [Option<f64>; 3],
    pub position_scatter: [Option<f64>; 3],
    /// Whether this assembly ran the windows measurement for the group
    /// (false: `STREHL_PIXEL_SHIFT_OFFSETS=windows` had run it).
    pub windows_measured: bool,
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
    /// The guard's tiles (probes; not written to the record).
    pub guard_map: Option<std::sync::Arc<ea::Guard>>,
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
            "position_sigma": self.position_sigma.map(|e| e.and_then(finite)),
            "position_scatter": self.position_scatter.map(|e| e.and_then(finite)),
            "windows_measured": self.windows_measured,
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
                "measurable": g.measurable,
                "disagree_measurable": g.disagree_measurable,
                "largest_cluster": g.largest_cluster,
                "judged": g.judged(),
            })),
            "nearest_sites": self.nearest_sites,
            "pinned_sites": self.pinned_sites,
        })
    }
}

/// Why a measured group is not taken by this assembly at all (before its
/// members are measured from their windows): a gate reason that positions
/// do not answer. `None` when it is taken.
pub(crate) fn not_taken(reason: Option<&str>) -> Option<String> {
    let r = reason?;
    let answered = matches!(
        report::kind(r),
        "offsets do not cover the four CFA parities"
            | "witness pairs misregistered"
            | "witness tiles disagree locally"
            | "offsets unmeasurable"
            | "shifted photosites leave the sensor"
    );
    (!answered).then(|| format!("the gate's reason is not one of positions: {r}"))
}

/// What the exact assembly would do with a group the gate judged `reason`,
/// without assembling it: the record a render would write (probes and
/// reports; the stack decides the same way, [`StackGroups::prepare_with`]
/// and [`StackGroups::assemble_measured`]). `windows`: a windows
/// measurement already made for the group, reused.
pub fn decide_exact(
    first: &strehl_raw::Frame,
    members: &[strehl_raw::Frame; 3],
    reason: Option<&str>,
    windows: Option<&WindowRemeasure>,
    noise: &strehl_core::noise::NoiseModel,
) -> ExactRecord {
    if let Some(why) = not_taken(reason) {
        return ExactRecord {
            fallback: Some(why),
            ..Default::default()
        };
    }
    Plan::build(first, members, reason, windows, noise).record
}

/// One member's placement across the field from its windows' fits.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct PlaceFit {
    /// The position at `centre` and, when kept, its gradient across the
    /// field (`d position / d (x, y)`, one row per axis), valid over the
    /// windows' centres' box `lo..hi` (held constant past it).
    pub position: [f64; 2],
    pub centre: [f64; 2],
    pub gradient: Option<[[f64; 2]; 2]>,
    pub lo: [f64; 2],
    pub hi: [f64; 2],
    /// The windows' rms scatter about the placement, less the mean of their
    /// own squared standard errors (not below zero), photosites.
    pub scatter: f64,
    /// The measurement's `sigma`, the larger axis.
    pub sigma: f64,
    /// The error at a place: `hypot(scatter, sigma)`.
    pub error: f64,
    pub windows: usize,
}

impl PlaceFit {
    /// The position at active `(x, y)`.
    pub fn at(&self, x: f64, y: f64) -> [f64; 2] {
        match self.gradient {
            None => self.position,
            Some(a) => {
                let dx = x.clamp(self.lo[0], self.hi[0]) - self.centre[0];
                let dy = y.clamp(self.lo[1], self.hi[1]) - self.centre[1];
                [
                    self.position[0] + a[0][0] * dx + a[0][1] * dy,
                    self.position[1] + a[1][0] * dx + a[1][1] * dy,
                ]
            }
        }
    }

    /// The largest move of the position across the field from its value at
    /// the windows' centre.
    pub fn field_px(&self) -> f64 {
        if self.gradient.is_none() {
            return 0.0;
        }
        let c = self.at(self.centre[0], self.centre[1]);
        [
            (self.lo[0], self.lo[1]),
            (self.hi[0], self.lo[1]),
            (self.lo[0], self.hi[1]),
            (self.hi[0], self.hi[1]),
        ]
        .iter()
        .map(|&(x, y)| {
            let p = self.at(x, y);
            (p[0] - c[0]).hypot(p[1] - c[1])
        })
        .fold(0.0, f64::max)
    }
}

/// Member `k`'s (0 for member 2) [`PlaceFit`] from a placement's windows.
pub fn place_fit(p: &strehl_core::pixel_shift_windows::Placement, k: usize) -> PlaceFit {
    let mp = &p.members[k];
    let half = (strehl_core::pixel_shift_windows::WINDOW) as f64; // half a window, photosites
    let pts: Vec<([f64; 2], [f64; 2], f64)> = p
        .windows
        .iter()
        .zip(&p.fits)
        .filter_map(|(tl, f)| {
            let f = f[k]?;
            (f.used && f.position.iter().chain(&f.se).all(|v| v.is_finite())).then(|| {
                (
                    [tl[0] as f64 + half, tl[1] as f64 + half],
                    f.position,
                    f.se[0] * f.se[0] + f.se[1] * f.se[1],
                )
            })
        })
        .collect();
    let n = pts.len();
    let sigma = mp.sigma[0].max(mp.sigma[1]);
    let mut out = PlaceFit {
        position: mp.position,
        centre: mp.position,
        sigma,
        windows: n,
        ..Default::default()
    };
    if n == 0 {
        out.scatter = f64::NAN;
        out.error = f64::NAN;
        return out;
    }
    let se2 = pts.iter().map(|q| q.2).sum::<f64>() / n as f64;
    let c = [
        pts.iter().map(|q| q.0[0]).sum::<f64>() / n as f64,
        pts.iter().map(|q| q.0[1]).sum::<f64>() / n as f64,
    ];
    out.centre = c;
    out.lo = [
        pts.iter().map(|q| q.0[0]).fold(f64::INFINITY, f64::min),
        pts.iter().map(|q| q.0[1]).fold(f64::INFINITY, f64::min),
    ];
    out.hi = [
        pts.iter().map(|q| q.0[0]).fold(f64::NEG_INFINITY, f64::max),
        pts.iter().map(|q| q.0[1]).fold(f64::NEG_INFINITY, f64::max),
    ];
    let flat: f64 = pts
        .iter()
        .map(|q| (q.1[0] - mp.position[0]).powi(2) + (q.1[1] - mp.position[1]).powi(2))
        .sum::<f64>()
        / n as f64;
    let flat = (flat - se2).max(0.0).sqrt();
    out.scatter = flat;
    // An affine field over the windows, when it explains the scatter.
    if n >= FIELD_WINDOWS {
        let mut m = [[0f64; 3]; 3];
        let mut r = [[0f64; 3]; 2];
        for q in &pts {
            let phi = [1.0, q.0[0] - c[0], q.0[1] - c[1]];
            for a in 0..3 {
                for b in 0..3 {
                    m[a][b] += phi[a] * phi[b];
                }
                r[0][a] += phi[a] * q.1[0];
                r[1][a] += phi[a] * q.1[1];
            }
        }
        if let Some(inv) = invert3(&m) {
            let sol = |rr: &[f64; 3]| -> [f64; 3] {
                std::array::from_fn(|a| (0..3).map(|b| inv[a][b] * rr[b]).sum())
            };
            let (sx, sy) = (sol(&r[0]), sol(&r[1]));
            let res: f64 = pts
                .iter()
                .map(|q| {
                    let (dx, dy) = (q.0[0] - c[0], q.0[1] - c[1]);
                    (q.1[0] - (sx[0] + sx[1] * dx + sx[2] * dy)).powi(2)
                        + (q.1[1] - (sy[0] + sy[1] * dx + sy[2] * dy)).powi(2)
                })
                .sum::<f64>()
                / (n - 3) as f64;
            let aff = (res - se2).max(0.0).sqrt();
            if flat - aff >= FIELD_GAIN {
                out.position = [sx[0], sy[0]];
                out.gradient = Some([[sx[1], sx[2]], [sy[1], sy[2]]]);
                out.scatter = aff;
            }
        }
    }
    out.error = out.scatter.hypot(sigma);
    out
}

/// The inverse of a 3 x 3 matrix, `None` when singular.
fn invert3(m: &[[f64; 3]; 3]) -> Option<[[f64; 3]; 3]> {
    let det = m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1])
        - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0])
        + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0]);
    let scale = m.iter().flatten().fold(0f64, |a, v| a.max(v.abs()));
    if !(det.abs() > 1e-12 * scale.powi(3)) {
        return None;
    }
    let c = |a: usize, b: usize| {
        let (r0, r1) = ((a + 1) % 3, (a + 2) % 3);
        let (c0, c1) = ((b + 1) % 3, (b + 2) % 3);
        m[r0][c0] * m[r1][c1] - m[r0][c1] * m[r1][c0]
    };
    Some(std::array::from_fn(|i| {
        std::array::from_fn(|j| c(j, i) / det)
    }))
}

/// What the assembly will do with a group, decided once a process (it is
/// a pure function of the four files, the measurement and the model).
pub(crate) struct Plan {
    pub record: ExactRecord,
    /// The kernels, when the group is assembled.
    pub grid: Option<ea::KernelGrid>,
}

/// Plans by the group's files, for one run ([`StackGroups::exact_plans`]):
/// built by that run, dropped with it.
pub(crate) type Plans = std::sync::Mutex<HashMap<Vec<PathBuf>, std::sync::Arc<Plan>>>;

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
    /// A thread of a shared pool goes on at once, over the number if need
    /// be: `AssemblySlot::take` in `measured-assembly.rs` says why.
    fn take() -> Self {
        let may_wait = crate::highlight_fusion::thread_may_wait();
        let (m, cv) = slot_state();
        let mut n = m.lock().unwrap();
        while may_wait && *n >= SLOTS {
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
    /// Decide and design (see the module) under the engine's settings.
    pub(crate) fn build(
        first: &strehl_raw::Frame,
        members: &[strehl_raw::Frame; 3],
        reason: Option<&str>,
        windows: Option<&WindowRemeasure>,
        noise: &strehl_core::noise::NoiseModel,
    ) -> Self {
        Self::build_with(first, members, reason, windows, noise, &ea::SETTINGS)
    }

    /// [`Self::build`] under `settings` (the tests reach a design's
    /// fallbacks through it).
    pub(crate) fn build_with(
        first: &strehl_raw::Frame,
        members: &[strehl_raw::Frame; 3],
        reason: Option<&str>,
        windows: Option<&WindowRemeasure>,
        noise: &strehl_core::noise::NoiseModel,
        settings: &ea::Settings,
    ) -> Self {
        let mut record = ExactRecord {
            error_from: "windows",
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
        let views = [
            view(first),
            view(&members[0]),
            view(&members[1]),
            view(&members[2]),
        ];
        // The positions: the reworked measurement, never the witness's.
        let placement = match windows {
            Some(w) => w.placement.clone(),
            None => {
                record.windows_measured = true;
                strehl_core::pixel_shift_windows::measure(&views, &window_settings(noise))
            }
        };
        let mut pos = [[0.0; 2]; 4];
        let mut gains = [1.0; 4];
        for (k, mp) in placement.members.iter().enumerate() {
            pos[k + 1] = mp.position;
            gains[k + 1] = mp.gain;
        }
        record.positions = pos;
        record.gains = gains;
        if let Some((k, mp)) = placement
            .members
            .iter()
            .enumerate()
            .find(|(_, mp)| !mp.accepted)
        {
            return fail(
                record,
                format!(
                    "member {} not placed by its windows: {}",
                    k + 2,
                    mp.reason.unwrap_or("not accepted")
                ),
            );
        }
        if !gains.iter().all(|g| g.is_finite() && *g > 0.0) {
            return fail(record, "a member not placed by its windows: gain".into());
        }
        // The error each position carries at a place across the field.
        let fits: [PlaceFit; 3] = std::array::from_fn(|k| place_fit(&placement, k));
        for (k, f) in fits.iter().enumerate() {
            record.position_error[k] = Some(f.error);
            record.position_sigma[k] = Some(f.sigma);
            record.position_scatter[k] = Some(f.scatter);
            record.field_px[k] = f.field_px();
        }
        // At its places, and the gate passed it: the default assembly.
        let rounded: Vec<(isize, isize)> = pos
            .iter()
            .map(|p| (p[0].round() as isize, p[1].round() as isize))
            .collect();
        if reason.is_none()
            && pixel_shift::covers_all_parities(&rounded)
            && pos
                .iter()
                .all(|p| (p[0] - p[0].round()).hypot(p[1] - p[1].round()) <= ea::NOMINAL_TOLERANCE)
        {
            return fail(
                record,
                format!(
                    "at its places (every member within {} photosite)",
                    ea::NOMINAL_TOLERANCE
                ),
            );
        }
        if let Some(k) = (0..3).find(|&k| !(fits[k].error <= POSITION_ERROR)) {
            return fail(
                record,
                format!(
                    "member {} position known to {:.3} photosite at a place (scatter {:.3}, sigma {:.4}, {} windows), over {POSITION_ERROR}",
                    k + 2,
                    fits[k].error,
                    fits[k].scatter,
                    fits[k].sigma,
                    fits[k].windows
                ),
            );
        }
        // The kernels: one set, or one a block where a field moves a member.
        let grid = if fits.iter().all(|f| f.gradient.is_none()) {
            ea::KernelGrid::uniform(ea::design_group(&pos, &gains, settings))
        } else {
            let at = |x: f64, y: f64| -> [[f64; 2]; 4] {
                let mut p = pos;
                for (k, f) in fits.iter().enumerate() {
                    p[k + 1] = f.at(x, y);
                }
                p
            };
            ea::KernelGrid::by_blocks(
                first.active.width,
                first.active.height,
                &at,
                &gains,
                settings,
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
        record.filled = grid.sets.iter().any(|s| s.raised(settings));
        if grid.sets.iter().any(ea::GroupKernels::singular) {
            return fail(
                record,
                "members nearly coincident (no regulariser brings the noise gain under four times the nominal's)"
                    .into(),
            );
        }
        // The guard.
        let mv = ea::Members {
            views: &views,
            clip: clip_of(first),
        };
        let g = ea::guard(&mv, &grid, noise, GUARD_TILE);
        let s = g.summary(ea::GUARD_MIN_SAMPLES);
        record.guard = Some(s);
        record.guard_map = Some(std::sync::Arc::new(g));
        if s.falls_back() {
            let culprit = (0..4).max_by_key(|&k| s.culprit[k]).unwrap_or(0);
            return fail(
                record,
                format!(
                    "members disagree after assembly in {} of {} tiles with detail, a cluster of {} (member {} most): motion that is not one shift",
                    s.disagree_measurable,
                    s.measurable,
                    s.largest_cluster,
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
    } else if why.starts_with("a member not placed") || why.contains("not placed by its windows") {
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
        let known = self.exact_plans.lock().unwrap().get(&key).cloned();
        let plan = match known {
            Some(p) => p,
            None => {
                let p = std::sync::Arc::new(Plan::build(
                    frame,
                    &members,
                    reason.as_deref(),
                    windows.as_deref(),
                    noise,
                ));
                self.exact_plans
                    .lock()
                    .unwrap()
                    .insert(key, std::sync::Arc::clone(&p));
                p
            }
        };
        let report = self.said.assembly(&frame.path);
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
        // The plane's colours' noise travels with its group to the fold
        // (not in state that outlives this run).
        let noise_scales = (self.assembly != crate::measured_assembly::Mode::ExactUnscaled)
            .then(|| rec.noise_factor.map(|v| v as f32));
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
                noise_scales,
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
                        noise_scales: None,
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
                    false,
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
        "pixel shift     : frame {index} assembled EXACTLY from where its shots landed ({}=exact): {}; noise {:.3} / {:.3} / {:.3} of the nominal places (red / green / blue){}; {} design(s); {}; {} site-colours from their nearest samples (clipped support), {} pinned",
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
        guard_words(r.guard.as_ref()),
        r.nearest_sites,
        r.pinned_sites,
    )
}

/// The guard's verdict in words, counted on the tiles that can show a
/// misplacement (not on every tile of the frame, most of them ground).
fn guard_words(g: Option<&ea::GuardSummary>) -> String {
    match g {
        None => "guard not run".into(),
        Some(g) if !g.judged() => {
            "guard COULD NOT JUDGE movement (no tile with detail enough to show a misplacement)"
                .into()
        }
        Some(g) => format!(
            "guard: {} of {} tiles with detail disagree, largest cluster {}{}",
            g.disagree_measurable,
            g.measurable,
            g.largest_cluster,
            if g.too_small_for_a_cluster() {
                " (too few tiles for a cluster: judged tile by tile)"
            } else {
                ""
            }
        ),
    }
}

#[cfg(test)]
mod tests {
    #[test]
    fn a_pools_thread_never_waits_for_a_slot() {
        crate::measured_assembly::slot_tests::hold(super::Slot::take, super::SLOTS);
    }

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
        let (aw, ah) = (2560usize, 2048usize);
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
            exact_plans: Default::default(),
            n11_scales: Default::default(),
            said: Default::default(),
            offsets: OffsetsMode::Witness,
            records: Default::default(),
            info: HashMap::new(),
        };
        let _ = groups.noise.set(super::super::tests::synthetic_noise());
        groups
    }

    /// The tag's frames, renamed so each test's plan is its own, kept for
    /// the exact assembly as frame `index` and assembled.
    fn run_at(
        tag: &str,
        index: usize,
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
            index,
            Kept {
                members: [f1, f2, f3],
                m: std::sync::Arc::new(measurement(pos, gains)),
                reason: reason.map(str::to_owned),
                windows: None,
            },
        );
        let mut frame = f0;
        groups.assemble_measured(index, &mut frame, true).unwrap();
        (groups, fr, frame)
    }

    fn run(
        tag: &str,
        pos: [[f64; 2]; 4],
        gains: [f64; 4],
        moved: Option<[f64; 2]>,
        reason: Option<&str>,
    ) -> (StackGroups, [strehl_raw::Frame; 4], strehl_raw::Frame) {
        run_at(tag, 0, pos, gains, moved, reason)
    }

    /// Displaced members, every one off its place by a fraction: the group
    /// is measured from its own windows (the witness's numbers given to it
    /// are not read), assembled exactly, and the virtual group parked for
    /// the gather reads back (by the default assembly, at the canonical
    /// offsets) the kernel's estimate at every site within half a DN.
    #[test]
    fn a_displaced_group_is_assembled_exactly_into_the_virtual_group() {
        let pos = [[0.0, 0.0], [0.93, 0.21], [1.27, 1.12], [-0.11, 0.86]];
        let gains = [1.0, 0.997, 1.004, 1.002];
        let mut fr = frames(pos, gains, None);
        for (k, f) in fr.iter_mut().enumerate() {
            f.path = PathBuf::from(format!("exact-displaced-{}", k + 1));
        }
        let groups = stack("displaced", &fr[0]);
        let [f0, f1, f2, f3] = fr.clone();
        // The witness reads 1.3 times the truth: given so, it must not matter.
        let mut told = pos;
        for p in told.iter_mut().skip(1) {
            p[0] *= 1.3;
            p[1] *= 1.3;
        }
        groups.keep_for_exact(
            0,
            Kept {
                members: [f1, f2, f3],
                m: std::sync::Arc::new(measurement(told, gains)),
                reason: None,
                windows: None,
            },
        );
        let mut frame = f0;
        groups.assemble_measured(0, &mut frame, true).unwrap();
        let r = &groups.records()[0];
        let e = r.exact.as_ref().expect("an exact record");
        assert!(e.used, "{:?}", e.fallback);
        assert!(e.windows_measured);
        assert_eq!(r.verdict, Verdict::Assembled);
        assert_eq!(e.error_from, "windows");
        for (got, want) in e.positions.iter().zip(&pos).skip(1) {
            for (g, w) in got.iter().zip(want) {
                assert!((g - w).abs() < 0.02, "{e:?}");
            }
        }
        assert!(
            e.position_error.iter().all(|v| v.is_some_and(|v| v < 0.03)),
            "{e:?}"
        );
        let g = groups.take(0).expect("parked");
        assert_eq!(g.offsets, OUTPUT_OFFSETS);
        assert_eq!(g.gains, [1.0; 4]);
        assert!(g.residuals.is_none());
        // The kernel applied directly to the original members, at the
        // positions and gains the record carries.
        let grid = ea::KernelGrid::uniform(ea::design_group(&e.positions, &e.gains, &ea::SETTINGS));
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
        assert!(not_taken(Some(reason)).is_none());
        let (groups, _, _) = run("slip", pos, [1.0; 4], None, Some(reason));
        let e = groups.records()[0].exact.clone().unwrap();
        assert!(e.used, "{:?}", e.fallback);
        assert_eq!(groups.take(0).unwrap().offsets, OUTPUT_OFFSETS);
        assert!(groups.demoted().is_empty());
    }

    /// Motion that is not one shift (member 3 moved a further 0.8
    /// photosite in the frame's top third): the group goes back to today's
    /// path (its windows disagree, or the guard finds it): a passing one
    /// parked at its offsets with its residuals, a refused one rebuilt by
    /// N11.
    #[test]
    fn motion_in_part_of_a_group_falls_back_to_todays_path() {
        let pos = [[0.0, 0.0], [0.93, 0.21], [1.27, 1.12], [-0.11, 0.86]];
        let (groups, _, _) = run("moved", pos, [1.0; 4], Some([0.0, 0.8]), None);
        let e = groups.records()[0].exact.clone().unwrap();
        assert!(!e.used, "{:?}", e.guard);
        let why = e.fallback.unwrap();
        assert!(
            matches!(
                fallback_kind(&why),
                "members disagree after assembly"
                    | "a position not known well enough"
                    | "a member not placed"
            ),
            "{why}"
        );
        assert!(
            why.contains("member 3") || why.contains("(member 3 most)"),
            "{why}"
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

    /// The groups it does not take, and why.
    #[test]
    fn groups_it_does_not_take_go_as_refused_sends_them() {
        // Positions answer these gate reasons; the others go as `refused`
        // sends them.
        for r in [
            "witness pairs misregistered by 0.2 photosite",
            "witness tiles disagree locally by 1.20 px at p99 (limit 0.50): motion, a focus slip or a wrong member",
            "offsets unmeasurable (too little scene structure)",
            "shifted photosites leave the sensor buffer",
        ] {
            assert!(not_taken(Some(r)).is_none(), "{r}");
        }
        assert!(not_taken(None).is_none());
        for r in [
            "members disagree in black or white level",
            "member1 comparison arm",
        ] {
            let why = not_taken(Some(r)).unwrap();
            assert_eq!(
                fallback_kind(&why),
                "refused for other than positions",
                "{r}"
            );
        }
        // At its places by its own windows, and the gate passed it.
        let near = [[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]];
        let (groups, _, _) = run("near", near, [1.0; 4], None, None);
        let e = groups.records()[0].exact.clone().unwrap();
        assert_eq!(
            fallback_kind(e.fallback.as_deref().unwrap()),
            "at their places",
            "{e:?}"
        );
        assert!(groups.take(0).unwrap().residuals.is_some());
    }

    /// A fake placement: members at `pos`, ten windows on a grid whose fits
    /// carry `scatter` (alternating sign) and a gradient `grad` across x.
    fn placement(
        pos: [[f64; 2]; 4],
        scatter: f64,
        grad: f64,
        sigma: f64,
    ) -> strehl_core::pixel_shift_windows::Placement {
        use strehl_core::pixel_shift_windows::{MemberPosition, Placement, WindowFit};
        let windows: Vec<[usize; 2]> = (0..10)
            .map(|i| [128 + 600 * (i % 5), 128 + 1500 * (i / 5)])
            .collect();
        let fits = windows
            .iter()
            .enumerate()
            .map(|(i, w)| {
                std::array::from_fn(|k| {
                    let s = if i % 2 == 0 { scatter } else { -scatter };
                    let dx = w[0] as f64 + 256.0 - 1528.0;
                    Some(WindowFit {
                        position: [pos[k + 1][0] + s + grad * dx, pos[k + 1][1] - s],
                        se: [0.002, 0.002],
                        steps: 3,
                        used: true,
                    })
                })
            })
            .collect();
        Placement {
            members: std::array::from_fn(|k| MemberPosition {
                position: pos[k + 1],
                spread: [scatter, scatter],
                binned: pos[k + 1],
                gain: 1.0,
                accepted: true,
                reason: None,
                sigma: [sigma, sigma],
                windows_used: 10,
            }),
            windows,
            level_dn: 2000.0,
            fits,
        }
    }

    /// The position error is the error at a place across the field: the
    /// windows' scatter about the placement used (not the error of their
    /// mean), with the measurement's sigma; a gradient the windows show is
    /// a field, not an error.
    #[test]
    fn the_position_gate_reads_the_error_at_each_place() {
        let pos = [[0.0, 0.0], [0.93, 0.21], [1.27, 1.12], [-0.11, 0.86]];
        // 0.03 photosite of scatter each way: 0.042 rms; ten windows would
        // make the mean's error 0.013, under any gate.
        let f = place_fit(&placement(pos, 0.03, 0.0, 0.004), 0);
        assert!(f.gradient.is_none());
        assert!(
            (f.scatter - (0.03f64.hypot(0.03).powi(2) - 8e-6).sqrt()).abs() < 1e-9,
            "{f:?}"
        );
        assert!((f.error - f.scatter.hypot(0.004)).abs() < 1e-12);
        // Over the gate at 0.04 photosite each way (0.057 rms).
        let bad = place_fit(&placement(pos, 0.04, 0.0, 0.004), 1);
        assert!(bad.error > POSITION_ERROR, "{bad:?}");
        // A gradient of 0.1 photosite across 2400 photosites is a field.
        let g = place_fit(&placement(pos, 0.0, 0.1 / 2400.0, 0.004), 2);
        assert!(g.gradient.is_some() && g.scatter < 0.002, "{g:?}");
        assert!((g.field_px() - 0.05).abs() < 0.01, "{}", g.field_px());
        // Through the plan: the windows' placement given, the gate refuses
        // the scattered member and takes the field.
        let fr = frames(pos, [1.0; 4], None);
        let noise = super::super::tests::synthetic_noise();
        let members = [fr[1].clone(), fr[2].clone(), fr[3].clone()];
        let w = |p| WindowRemeasure {
            placement: p,
            witness_reason: String::new(),
            used: true,
            replacement: None,
        };
        let bad = Plan::build(
            &fr[0],
            &members,
            None,
            Some(&w(placement(pos, 0.04, 0.0, 0.004))),
            &noise,
        );
        let why = bad.record.fallback.unwrap();
        assert_eq!(
            fallback_kind(&why),
            "a position not known well enough",
            "{why}"
        );
        assert!(!bad.record.windows_measured);
        let field = Plan::build(
            &fr[0],
            &members,
            None,
            Some(&w(placement(pos, 0.0, 0.1 / 2400.0, 0.004))),
            &noise,
        );
        assert!(field.record.used, "{:?}", field.record.fallback);
        assert!(field.record.designs > 1 && field.record.field_px.iter().all(|v| *v > 0.03));
    }

    /// Two members nearly coincident, through the stack: a red parity lost
    /// within 0.02 photosite is filled by the prior (s2 raised), the group
    /// assembled, and each colour's noise reaches the injected model of its
    /// frame for the fold; with a ladder that cannot reach the limit the
    /// same group goes back to today's path.
    #[test]
    fn nearly_coincident_members_through_the_stack() {
        let pos = [[0.0, 0.0], [0.02, 0.0], [1.0, 1.0], [0.0, 1.0]];
        let index = 77;
        let (groups, fr, _) = run_at("coincident", index, pos, [1.0; 4], None, None);
        let e = groups.records()[0].exact.clone().unwrap();
        assert!(e.used, "{:?}", e.fallback);
        assert!(e.filled, "{e:?}");
        let noise = super::super::tests::synthetic_noise();
        // The scales travel with the parked group to the fold.
        let parked = groups.take(index).and_then(|g| g.noise_scales);
        assert_eq!(parked, Some(e.noise_factor.map(|v| v as f32)));
        let scales = parked.expect("scales");
        let model =
            crate::demoted_noise::frame_model(&noise, index, true, parked).expect("a frame model");
        for (p, c) in [
            (strehl_core::CfaPlane::R, 0),
            (strehl_core::CfaPlane::G1, 1),
            (strehl_core::CfaPlane::B, 2),
        ] {
            let r = model.variance(p, 1000.0) / noise.variance(p, 1000.0);
            assert!(
                (r - scales[c]).abs() < 1e-4,
                "{p:?}: {r} against {}",
                scales[c]
            );
        }
        // A ladder that cannot reach the limit: back to today's path.
        let strict = ea::Settings {
            gain_limit: 1.2,
            s2_ladder: [0.031, 0.032, 0.033],
            ..ea::SETTINGS
        };
        let members = [fr[1].clone(), fr[2].clone(), fr[3].clone()];
        let p = Plan::build_with(&fr[0], &members, None, None, &noise, &strict);
        let why = p.record.fallback.unwrap();
        assert_eq!(fallback_kind(&why), "members nearly coincident", "{why}");
    }

    /// The noise model the fold gates frame `index` of a run with, as the
    /// fold builds it.
    fn fold_model(
        groups: &StackGroups,
        index: usize,
        noise: &strehl_core::noise::NoiseModel,
    ) -> Option<strehl_core::noise::NoiseModel> {
        let parked = groups.take(index);
        let scales = parked.as_ref().and_then(|g| g.noise_scales);
        crate::demoted_noise::frame_model(noise, index, true, scales)
    }

    /// State that outlived a run: two runs in one process (as two renders,
    /// or the tests of this file), stack A assembling its frame 5 exactly
    /// with its colours' noise factors, then stack B whose frame 5 is a
    /// group at its places (today's assembly, the stack's model). B's fold
    /// must gate its frame 5 at the stack's model, not at A's factors.
    #[test]
    fn a_run_does_not_take_another_runs_noise_scales() {
        let noise = super::super::tests::synthetic_noise();
        // Stack A: a group near a lost red parity (green's factor 1.25).
        let pos = [[0.0, 0.0], [0.02, 0.0], [1.0, 1.0], [0.0, 1.0]];
        let (a, _, _) = run_at("leak-a", 5, pos, [1.0; 4], None, None);
        let e = a.records()[0].exact.clone().unwrap();
        assert!(e.used && e.noise_factor[1] > 1.2, "{e:?}");
        assert!(fold_model(&a, 5, &noise).is_some());
        // Stack B, the same frame index: a group at its places.
        let near = [[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]];
        let (b, _, _) = run_at("leak-b", 5, near, [1.0; 4], None, None);
        let e = b.records()[0].exact.clone().unwrap();
        assert!(!e.used, "{e:?}");
        let model = fold_model(&b, 5, &noise);
        assert!(
            model.is_none(),
            "stack B's frame 5 gated at stack A's noise: green {:.3} of the model",
            model.map_or(1.0, |m| m.variance(strehl_core::CfaPlane::G1, 1000.0)
                / noise.variance(strehl_core::CfaPlane::G1, 1000.0))
        );
    }

    /// State that outlived a run, the offsets lane's: a group a run under
    /// `STREHL_PIXEL_SHIFT_OFFSETS=windows` measured from its windows used
    /// to replace the witness's measurement in the process's cache, so a
    /// later run under `witness` judged the group by the windows. The
    /// replacement now stays beside the windows, read by `windows` runs only.
    #[test]
    fn a_witness_run_reads_the_witness_after_a_windows_run() {
        let fr = frames(
            [[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]],
            [1.0; 4],
            None,
        );
        let mut first = fr[0].clone();
        first.path = PathBuf::from("exact-offsets-run-1");
        let witness = measurement([[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]], [1.0; 4]);
        let replaced = measurement([[0.0, 0.0], [1.3, 0.0], [1.0, 1.0], [0.0, 1.0]], [1.0; 4]);
        let mut groups = stack("offsets-run", &first);
        let noise = groups.noise.get().unwrap().clone();
        let others = groups.members[&first.path].clone();
        let key = MeasurementKey {
            members: [
                first.path.clone(),
                others[0].clone(),
                others[1].clone(),
                others[2].clone(),
            ],
            noise: model_key(&noise),
        };
        measured_groups()
            .lock()
            .unwrap()
            .insert(key.clone(), std::sync::Arc::new(witness));
        let placement = strehl_core::pixel_shift_windows::Placement {
            members: std::array::from_fn(|_| strehl_core::pixel_shift_windows::MemberPosition {
                position: [0.0; 2],
                spread: [0.0; 2],
                binned: [0.0; 2],
                gain: 1.0,
                accepted: true,
                reason: None,
                sigma: [0.001; 2],
                windows_used: 10,
            }),
            windows: Vec::new(),
            level_dn: 100.0,
            fits: Vec::new(),
        };
        offsets::windowed().lock().unwrap().insert(
            key.clone(),
            std::sync::Arc::new(WindowRemeasure {
                placement,
                witness_reason: String::new(),
                used: true,
                replacement: Some(std::sync::Arc::new(replaced)),
            }),
        );
        groups.offsets = OffsetsMode::Windows;
        let r = groups.measurement(&key).unwrap().check.residual[1][0];
        assert!((r - 0.3).abs() < 1e-9, "{r}");
        groups.offsets = OffsetsMode::Witness;
        assert_eq!(groups.measurement(&key).unwrap().check.residual[1][0], 0.0);
    }

    /// State that outlived a run, N11's (older than this lane, in the
    /// default `refused` mode): stack A rebuilds its refused frame 9 from
    /// measured positions (N11) and its plane's variance scale was kept in a
    /// process-wide map by frame index; stack B, in the same process, folds
    /// its frame 9 as an ordinary assembled group, which must be gated at the
    /// stack's model.
    #[test]
    fn a_run_does_not_take_another_runs_rebuild_scale() {
        let noise = super::super::tests::synthetic_noise();
        let pos = [[0.0, 0.0], [0.93, 0.21], [1.27, 1.12], [-0.11, 0.86]];
        let reason = "witness pairs misregistered by 0.300 photosite after residual compensation";
        let (a, _, _) = run_at(
            "n11-leak-a",
            9,
            pos,
            [1.0; 4],
            Some([0.0, 0.8]),
            Some(reason),
        );
        let r = a.records()[0].clone();
        assert_eq!(r.verdict, Verdict::Rebuilt);
        let s = r.variance_scale.expect("a rebuilt plane's scale");
        assert!((s - 1.0).abs() > 1e-3, "{s}");
        assert!(fold_model(&a, 9, &noise).is_some());
        let near = [[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]];
        let (b, _, _) = run_at("n11-leak-b", 9, near, [1.0; 4], None, None);
        assert_eq!(b.records()[0].verdict, Verdict::Assembled);
        let model = fold_model(&b, 9, &noise);
        assert!(
            model.is_none(),
            "stack B's frame 9 gated at stack A's rebuilt plane's noise: green {:.3} of the model",
            model.map_or(1.0, |m| m.variance(strehl_core::CfaPlane::G1, 1000.0)
                / noise.variance(strehl_core::CfaPlane::G1, 1000.0))
        );
    }
}
