//! A rule ([`crate::rule`]) at work in a fold: its kernels beside the engine's,
//! its own least and greatest beside the hull, and the arrays that were handed
//! in, sent once. A fold without one makes none of this, records no other
//! dispatch and passes no other number.
use std::borrow::Cow;

use super::{GpuFold, Kernel, Layout, Params, Recorder, WG, context, lost, make_binds, rule};
use strehl_core::pyramid::Combine;

/// Counts of the last clamp lie under this tag of the counts' buffer, those of
/// the planes under the tags before it.
const CLAMPED: u32 = super::FUSION_TAGS as u32 - 1;

/// An array that was handed in.
pub struct Handed {
    /// `[x, y, w, h]` in pixels of the upright picture.
    pub place: [u32; 4],
    /// `w * h` values, row by row.
    pub values: Vec<f32>,
}

/// Where a sample of the fold lies in the upright picture: sample `(i, j)` of a
/// plane is pixel `(x[0] + x[1] i + x[2] j, y[0] + y[1] i + y[2] j)`.
#[derive(Clone, Copy, Debug)]
pub struct Upright {
    pub x: [f32; 3],
    pub y: [f32; 3],
}

/// What a rule did in a fold, in values: one site of one of its planes each.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Did {
    /// Of all planes' values, those kept from setting the least, and the most.
    pub kept_from: [u64; 2],
    /// Of the merged values, those where no plane was admitted for the least,
    /// and for the most: today's bound stood there.
    pub nobody: [u64; 2],
    /// Merged values that are now others than today's clamp would have left.
    pub changed: u64,
    /// The merged values.
    pub of: u64,
    /// The planes shown to the rule.
    pub planes: u64,
}

/// The minutes that a fold by a rule may take where its caller names no others.
pub const MINUTES: f64 = 20.0;

pub(super) struct Rules {
    pipelines: Vec<wgpu::ComputePipeline>,
    fields: wgpu::Buffer,
    /// For each accumulator the least of every plane, then the greatest.
    bounds: wgpu::Buffer,
    /// By accumulator, then by parameter buffer.
    binds: Vec<Vec<wgpu::BindGroup>>,
    upright: Vec<Upright>,
    /// c, d and e of the parameters: where the arrays lie.
    fields_at: [[u32; 4]; 3],
    /// The number of the plane folded next.
    shown: Option<f32>,
    frames: u32,
    /// Seconds for one plane, by the trial.
    each_plane: f64,
    hold: Hold,
    clock: Option<Clock>,
    /// Whether the piece that is sent next is timed by it.
    timing: bool,
    /// While the trial runs: its own kernel, with every branch of the text taken, and in how
    /// many ways.
    trial: Option<(wgpu::ComputePipeline, u32)>,
}

/// The card's own clock at the beginning and the end of one pass.
pub(super) struct Clock {
    set: wgpu::QuerySet,
    resolve: wgpu::Buffer,
    readback: wgpu::Buffer,
    /// Seconds in one of its ticks.
    second: f64,
}

impl Clock {
    fn new(device: &wgpu::Device, queue: &wgpu::Queue) -> Self {
        let buffer = |label, usage| {
            device.create_buffer(&wgpu::BufferDescriptor {
                label: Some(label),
                size: 16,
                usage: usage | wgpu::BufferUsages::COPY_DST,
                mapped_at_creation: false,
            })
        };
        use wgpu::BufferUsages as B;
        Self {
            set: device.create_query_set(&wgpu::QuerySetDescriptor {
                label: Some("rule-clock"),
                ty: wgpu::QueryType::Timestamp,
                count: 2,
            }),
            resolve: buffer("rule-clock", B::QUERY_RESOLVE | B::COPY_SRC),
            readback: buffer("rule-clock-readback", B::MAP_READ),
            second: f64::from(queue.get_timestamp_period()) * 1e-9,
        }
    }
}

/// From how many seconds on a piece of the text is slow, and the most for one plane by the
/// trial. In the fold a plane may take [`Hold::BUSY`] times that: other programs' work counts.
#[derive(Clone, Copy, Debug)]
pub(super) struct Limits {
    pub slow: f64,
    pub plane: f64,
    /// Minutes from the trial on after which no more of the text is run.
    pub minutes: f64,
}

impl Default for Limits {
    fn default() -> Self {
        Self {
            slow: 0.25,
            plane: 4.0,
            minutes: MINUTES,
        }
    }
}

/// How long the caller's text may hold the card.
///
/// Windows resets the graphics driver, and ends every program's work on the card, when
/// one piece of work holds it for two seconds. The steps that `rule` counts are no time:
/// a step that goes through a thread's own memory was seen to take 400 times as long as
/// one that adds two numbers. So the kernel that runs the caller's text is cut into
/// pieces of whole rows. Each is sent by itself and waited for, and a piece is larger
/// than the one before only where that one was quick.
struct Hold {
    /// Samples in the next piece, and at most.
    next: usize,
    most: usize,
    limits: Limits,
    /// The slow pieces up to now without a quick one between, and this plane's seconds.
    slow_ones: u32,
    plane: f64,
    /// When the trial began.
    began: std::time::Instant,
    /// Why no more of the text is run.
    stopped: Option<String>,
}

impl Hold {
    /// Samples of the first piece. At the most work, all of it in a thread's own memory
    /// at the slowest rate seen (4e-10 s a number), it takes 0.1 s.
    const FIRST: usize = 1 << 16;
    /// Samples times steps in one piece at most: 0.8 s at that rate.
    const MOST: u64 = 2_000_000_000;
    const SLOW_ONES: u32 = 3;
    /// A plane of the fold may take so many times what the trial may find: on a card that
    /// others use, their work comes between ours too, and the card's clock runs on.
    const BUSY: f64 = 15.0;

    fn of(work: u64, limits: Limits) -> Self {
        let most = (Self::MOST / work.max(1)).min(1 << 30) as usize;
        Self {
            next: Self::FIRST.min(most),
            most,
            limits,
            slow_ones: 0,
            plane: 0.0,
            began: std::time::Instant::now(),
            stopped: None,
        }
    }

    /// The seconds of a piece that are its own, of the `seconds` that this program waited for
    /// it. By the card's clock, which starts when the piece does: a rule of 0.001 s a plane
    /// waited 0.8 s for 10,317 samples. A card without one, or one that tells more than went by,
    /// is not believed: then all of the wait counts. That the clock waits for the piece, so that no
    /// time is told too short, is what `the_cards_clock_waits_for_the_piece` is for.
    fn own(seconds: f64, card: Option<f64>) -> f64 {
        card.filter(|s| *s > 0.0 && *s <= seconds)
            .unwrap_or(seconds)
    }

    /// So many seconds of the fold went by, with all that is done and waited for in it: planes
    /// that are each let through can be three hours together.
    fn since(&mut self, seconds: f64) {
        if seconds > 60.0 * self.limits.minutes && self.stopped.is_none() {
            self.stopped = Some(format!(
                "the merge by this rule was not done after {} minutes, the most it was given. Give it \
                 more minutes, or work it out in the array that you hand in",
                self.limits.minutes
            ));
        }
    }

    /// A piece of `samples` took `seconds` of its own.
    fn took(&mut self, samples: usize, seconds: f64) {
        self.plane += seconds;
        if seconds >= self.limits.slow {
            self.slow_ones += 1;
            self.next = (samples / 8).max(1);
        } else {
            self.slow_ones = 0;
            if seconds < self.limits.slow / 2.0 {
                self.next = (2 * samples).clamp(self.next, 2 * self.next).min(self.most);
            }
        }
        if self.slow_ones >= Self::SLOW_ONES {
            self.stopped = Some(format!(
                "the rule holds the card too long: {samples} samples took {seconds:.2} s, after two \
                 larger pieces that were slow too. Work it out in the array that you hand in"
            ));
        } else if self.plane > Self::BUSY * self.limits.plane {
            self.stopped = Some(format!(
                "the rule holds the card too long: over {:.0} s for one plane, far more than on its \
                 trial. Others use the card, or a part of the plane is dear that the trial did not \
                 meet: try again later, or work it out in the array that you hand in",
                Self::BUSY * self.limits.plane
            ));
        }
    }
}

/// The trial before the first plane, on a few rows here and there: seconds of `rows` rows,
/// of which a plane has `of`, at three places. Another program's work only adds, so of up
/// to six tries the least counts; a dear place is one of the three, and the greatest
/// counts. It begins with some 1000 samples and takes four times as many only after quick
/// ones, and never more than the `most` samples of a piece ([`Hold`]): a dear place that the
/// smaller tries missed comes all at once here too. Gives the seconds for the whole.
fn tried(
    width: usize,
    of: usize,
    most: usize,
    limits: Limits,
    mut ask: impl FnMut(usize, usize) -> Result<f64, String>,
) -> Result<f64, String> {
    let most = (most / width).clamp(1, of);
    let mut rows = 1024usize.div_ceil(width).min(most);
    loop {
        let mut longest = 0.0f64;
        for place in 0..3 {
            let row = (of - rows) * place / 2;
            let mut least = ask(row, rows)?;
            for _ in 0..5 {
                if (limits.slow / 16.0..limits.slow).contains(&least) {
                    least = least.min(ask(row, rows)?);
                }
            }
            longest = longest.max(least);
            if longest >= limits.slow {
                return Err(format!(
                    "the rule holds the card too long: on a trial {} samples took {longest:.2} s. Work \
                     it out in the array that you hand in",
                    rows * width
                ));
            }
        }
        if rows == most || longest >= limits.slow / 4.0 {
            return Ok(longest * of as f64 / rows as f64);
        }
        rows = (4 * rows).min(most);
    }
}

/// `n` samples from row `row` on of a kernel that runs the caller's text. The numbers of
/// `upright` are halves and the rows whole, so the place told is the same to the bit.
fn piece(whole: &Params, row: usize, n: usize) -> Params {
    let off = row as u32 * whole.b[0];
    let mut p = *whole;
    for at in &mut p.a[..3] {
        *at += off;
    }
    p.a[3] = n as u32;
    p.f[0] += p.f[2] * row as f32;
    p.g[0] += p.g[2] * row as f32;
    p
}

impl Kernel {
    /// Whether it runs the caller's text.
    pub(super) fn runs_a_rule(self) -> bool {
        self == Kernel::RuleHull
    }
}

impl Rules {
    /// The clock, where the piece sent now is timed by it.
    pub(super) fn running(&self) -> Option<&Clock> {
        self.clock.as_ref().filter(|_| self.timing)
    }

    /// The least or the greatest of plane `c` in accumulator `target`.
    fn at(l: &Layout, target: usize, c: usize, greatest: bool) -> u32 {
        let n0 = l.sizes[0].pixels();
        (((2 * target + usize::from(greatest)) * l.planes + c) * n0) as u32
    }

    pub(super) fn binds(&self, target: usize, slot: usize) -> &wgpu::BindGroup {
        &self.binds[target][slot]
    }

    pub(super) fn pipeline(&self, k: Kernel) -> &wgpu::ComputePipeline {
        if let Some((trial, _)) = self.trial.as_ref().filter(|_| k.runs_a_rule()) {
            return trial;
        }
        &self.pipelines[k.index() - Kernel::RuleStart.index()]
    }

    /// Nobody admitted yet in accumulator `target`.
    pub(super) fn start(&self, rec: &mut Recorder, l: &Layout, target: usize) {
        let n0 = l.sizes[0].pixels();
        for c in 0..l.planes {
            let p = Params {
                a: [
                    Self::at(l, target, c, false),
                    Self::at(l, target, c, true),
                    n0 as u32,
                    0,
                ],
                f: [f32::INFINITY, f32::NEG_INFINITY, 0.0, 0.0],
                ..Default::default()
            };
            rec.push(Kernel::RuleStart, p, n0);
        }
    }

    /// The planes as supplied, asked for the bounds they may set.
    pub(super) fn hull(&self, rec: &mut Recorder, l: &Layout, target: usize) {
        let n0 = l.sizes[0].pixels();
        let number = self.shown.expect("a rule is told which plane it is shown");
        let [c_, d, e] = self.fields_at;
        for (c, up) in self.upright.iter().enumerate() {
            let p = Params {
                a: [
                    l.plane_lv[c][0],
                    Self::at(l, target, c, false),
                    Self::at(l, target, c, true),
                    n0 as u32,
                ],
                b: [
                    l.sizes[0].width as u32,
                    8 * self.frames,
                    self.trial.as_ref().map_or(0, |t| t.1),
                    0,
                ],
                c: c_,
                d,
                e,
                f: [up.x[0], up.x[1], up.x[2], number],
                g: [up.y[0], up.y[1], up.y[2], 0.0],
            };
            rec.push(Kernel::RuleHull, p, n0);
        }
    }

    /// The second accumulator's bounds into the first's.
    pub(super) fn join(&self, rec: &mut Recorder, l: &Layout) {
        // As the hull's own totals are joined, or this would be another rule.
        let ops = super::BandMerge::EXTERNAL_ABSORB;
        assert!(ops.lo == Combine::Min && ops.hi == Combine::Max);
        let n0 = l.sizes[0].pixels();
        for c in 0..l.planes {
            let p = Params {
                a: [
                    Self::at(l, 0, c, false),
                    Self::at(l, 0, c, true),
                    Self::at(l, 1, c, false),
                    Self::at(l, 1, c, true),
                ],
                b: [n0 as u32, 0, 0, 0],
                ..Default::default()
            };
            rec.push(Kernel::RuleJoin, p, n0);
        }
    }

    /// Plane `c` clamped to what the rule admitted, in place of `clamp_hull`.
    pub(super) fn clamp(&self, rec: &mut Recorder, l: &Layout, target: usize, c: usize) {
        let n0 = l.sizes[0].pixels();
        let p = Params {
            a: [l.plane_lv[c][0], l.lo[c], l.hi[c], n0 as u32],
            b: [
                Self::at(l, target, c, false),
                Self::at(l, target, c, true),
                8 * CLAMPED,
                0,
            ],
            ..Default::default()
        };
        rec.push(Kernel::RuleClamp, p, n0);
    }
}

impl GpuFold {
    /// The device memory that [`Self::add_rule`] would take, in bytes.
    pub fn rule_bytes(&self, arrays: &[Handed]) -> u64 {
        let l = &self.layout;
        let bounds = 2 * self.acc.len() * l.planes * l.sizes[0].pixels();
        let each = arrays.iter().map(|a| a.values.len()).max().unwrap_or(0);
        4 * (bounds + arrays.len() * each) as u64
    }

    /// Fold by `rule` from now on, before any plane is in and after
    /// [`Self::add_second_accumulator`]. `arrays` are in the order of
    /// [`rule::Rule::arrays`], over at most two places; `upright` names the
    /// samples of each plane of the fold.
    pub fn add_rule(
        &mut self,
        rule: &rule::Rule,
        arrays: &[Handed],
        upright: Vec<Upright>,
    ) -> Result<(), String> {
        if self.folded_frames > 0 || self.rules.is_some() {
            return Err("a rule stands from the first plane on, and there is one".into());
        }
        if !self.hull {
            return Err(
                "this merge has no last clamp, so a rule cannot say who sets its bounds".into(),
            );
        }
        if upright.len() != self.layout.planes || arrays.len() != rule.arrays.len() {
            return Err("the rule's planes or arrays are not those of this fold".into());
        }
        let mut places: Vec<[u32; 4]> = arrays.iter().map(|a| a.place).collect();
        places.sort_unstable();
        places.dedup();
        if places.len() > 2 {
            return Err("the arrays lie over more than two places".into());
        }
        let place = |i: usize| places.get(i).copied().unwrap_or([0, 0, 1, 1]);
        for (name, a) in rule.arrays.iter().zip(arrays) {
            let [_, _, w, h] = a.place;
            if a.values.is_empty() || a.values.len() as u64 != u64::from(w) * u64::from(h) {
                return Err(format!("the array {name:?} is not as large as its place"));
            }
            if !a.values.iter().all(|v| v.is_finite()) {
                return Err(format!(
                    "the array {name:?} holds what is no number, or an infinite one"
                ));
            }
        }
        let each = arrays.iter().map(|a| a.values.len()).max().unwrap_or(0);
        let far = arrays.iter().enumerate().fold(0u32, |far, (i, a)| {
            far | (u32::from(places.len() > 1 && a.place == places[1]) << i)
        });
        let fields_at = [
            place(0),
            place(1),
            [0, each as u32, far, arrays.len() as u32],
        ];
        let l = &self.layout;
        let bounds = 2 * self.acc.len() * l.planes * l.sizes[0].pixels() * 4;
        let fields = (arrays.len() * each * 4).max(16);
        for (what, bytes) in [("bounds", bounds), ("arrays", fields)] {
            if bytes as u64 > self.binding {
                return Err(format!(
                    "the rule's {what} need {bytes} bytes, above this device's {} byte binding limit",
                    self.binding
                ));
            }
        }
        let shared = context::shared()?;
        let scope = self.device.push_error_scope(wgpu::ErrorFilter::OutOfMemory);
        let wrong = self.device.push_error_scope(wgpu::ErrorFilter::Validation);
        let buffer = |label, bytes: usize| {
            self.device.create_buffer(&wgpu::BufferDescriptor {
                label: Some(label),
                size: bytes as u64,
                usage: wgpu::BufferUsages::STORAGE | wgpu::BufferUsages::COPY_DST,
                mapped_at_creation: false,
            })
        };
        let bounds = buffer("rule-bounds", bounds);
        let fields = buffer("rule-arrays", fields);
        for (i, a) in arrays.iter().enumerate() {
            let at = (i * each * 4) as u64;
            self.queue
                .write_buffer(&fields, at, bytemuck::cast_slice(&a.values));
        }
        let layout = self
            .device
            .create_pipeline_layout(&wgpu::PipelineLayoutDescriptor {
                label: Some("rule-pipeline-layout"),
                bind_group_layouts: &[Some(&shared.bgl)],
                immediate_size: 0,
            });
        // SAFETY: the words are naga's own output for a text that it validated
        // and that `rule` walked: no loop, no buffer but through `field`, which
        // clamps its index, and every other index checked
        // (`strict::compile_restricted`). Altered only by decorations, and for the trial by
        // the side that is taken at each branch (`rule-trial.rs`), which was validated again.
        let module = |words| unsafe {
            self.device
                .create_shader_module_passthrough(wgpu::ShaderModuleDescriptorPassthrough {
                    label: Some("strehl-rule"),
                    spirv: Some(Cow::Borrowed(words)),
                    entry_points: Cow::Owned(
                        rule::ENTRY_POINTS
                            .iter()
                            .map(|name| wgpu::PassthroughShaderEntryPoint {
                                name: Cow::Borrowed(*name),
                                workgroup_size: (WG, 1, 1),
                            })
                            .collect(),
                    ),
                    ..Default::default()
                })
        };
        // No pipeline cache: what is kept on disk is the engine's alone.
        let pipeline = |module: &wgpu::ShaderModule, name: &str| {
            self.device
                .create_compute_pipeline(&wgpu::ComputePipelineDescriptor {
                    label: Some(name),
                    layout: Some(&layout),
                    module,
                    entry_point: Some(name),
                    compilation_options: Default::default(),
                    cache: None,
                })
        };
        let words = module(&rule.words);
        let pipelines = (rule::ENTRY_POINTS.iter())
            .map(|name| pipeline(&words, name))
            .collect();
        let asks = rule::ENTRY_POINTS[Kernel::RuleHull.index() - Kernel::RuleStart.index()];
        let trial = (rule.trial.as_ref()).map(|(words, n)| (pipeline(&module(words), asks), *n));
        for (scope, what) in [
            (wrong, "was refused by the card"),
            (scope, "does not fit the card"),
        ] {
            if let Some(e) = pollster::block_on(scope.pop()) {
                return Err(format!("the rule {what}: {e}"));
            }
        }
        lost::check("the rule's kernels")?;
        self.rules = Some(Rules {
            pipelines,
            fields,
            bounds,
            binds: Vec::new(),
            upright,
            fields_at,
            shown: None,
            frames: 0,
            each_plane: 0.0,
            hold: Hold::of(rule.work, self.rule_limits),
            // Where every pass is timed already ([`super::PROFILE_ENV`]), it is not asked twice.
            clock: (shared.timed && self.profile.is_none())
                .then(|| Clock::new(&self.device, &self.queue)),
            timing: false,
            trial,
        });
        self.rebind();
        // The trial writes only what the first plane finds emptied or writes anew itself.
        self.pending_reset.fill(true);
        if let Err(why) = self.try_the_rule() {
            self.rules = None;
            return Err(why);
        }
        Ok(())
    }

    /// The caller's text on a few rows of every kernel that runs it, before any plane is
    /// in: refused where a whole plane would take too long at that rate.
    fn try_the_rule(&mut self) -> Result<(), String> {
        let mut rec = Recorder { calls: Vec::new() };
        let rules = self.rules.as_mut().ok_or("a rule")?;
        // Counted under a tag that no plane has.
        (rules.shown, rules.frames) = (Some(0.0), CLAMPED - 1);
        let rules = self.rules.as_ref().ok_or("a rule")?;
        rules.hull(&mut rec, &self.layout, 0);
        let mut plane = 0.0;
        let limits = self.rule_limits;
        let most = rules.hold.most;
        // Every plane of sites is asked the same: one stands for all.
        let alike = |a: &(Kernel, Params, u32), b: &(Kernel, Params, u32)| a.0 == b.0 && a.2 == b.2;
        let mut done: Vec<((Kernel, Params, u32), f64)> = Vec::new();
        for call in rec.calls {
            let seconds = match done.iter().find(|d| alike(&d.0, &call)) {
                Some(d) => d.1,
                None => {
                    let (k, whole, n) = call;
                    let width = whole.b[0] as usize;
                    tried(width, n as usize / width, most, limits, |row, rows| {
                        let n = rows * width;
                        self.timed((k, piece(&whole, row, n), n as u32))
                    })?
                }
            };
            done.push((call, seconds));
            plane += seconds;
        }
        if plane > limits.plane {
            return Err(format!(
                "the rule holds the card too long: at the rate of a trial about {plane:.1} s for each \
                 plane, and {} s are the most. Work it out in the array that you hand in",
                limits.plane
            ));
        }
        let rules = self.rules.as_mut().ok_or("a rule")?;
        (rules.shown, rules.frames, rules.trial) = (None, 0, None);
        rules.each_plane = plane;
        Ok(())
    }

    /// Seconds that the rule will take on each plane, by its trial; other programs on the
    /// card come on top.
    pub fn rule_seconds_a_plane(&self) -> f64 {
        self.rules.as_ref().map_or(0.0, |r| r.each_plane)
    }

    /// The rule's bind groups: the engine's, but for its bounds in the place of
    /// the channel planes and its arrays in that of the companions.
    pub(super) fn rebind_rules(&mut self) {
        let Some(rules) = &self.rules else { return };
        let binds = self
            .acc
            .iter()
            .zip(&self.relative)
            .map(|(acc, relative)| {
                make_binds(
                    &self.device,
                    &self.bgl,
                    &self.params,
                    [
                        &self.work,
                        &acc[0],
                        &self.consts,
                        &self.raw,
                        &self.xf,
                        &self.red,
                        &acc[1],
                        &rules.bounds,
                        &rules.fields,
                        &self.stats,
                        &self.glint,
                        relative,
                    ],
                )
            })
            .collect();
        if let Some(rules) = &mut self.rules {
            rules.binds = binds;
        }
    }

    /// The number under which the rule is shown the plane folded next. Nothing
    /// in a fold without a rule.
    pub fn show_plane(&mut self, number: usize) -> Result<(), String> {
        if let Some(rules) = &mut self.rules {
            rules.hold.since(rules.hold.began.elapsed().as_secs_f64());
        }
        self.rule_stopped()?;
        let Some(rules) = &mut self.rules else {
            return Ok(());
        };
        rules.hold.plane = 0.0;
        if rules.shown.is_some() {
            rules.frames += 1;
        }
        if rules.frames >= CLAMPED - 1 {
            return Err(format!(
                "a rule is counted over {} planes at most",
                CLAMPED - 1
            ));
        }
        rules.shown = Some(number as f32);
        Ok(())
    }

    /// Why the caller's text is no longer run: it held the card too long, or the card
    /// is lost. The fold is of no use then.
    pub(super) fn rule_stopped(&self) -> Result<(), String> {
        let stopped = self.rules.as_ref().and_then(|r| r.hold.stopped.clone());
        stopped.map_or(Ok(()), Err)
    }

    /// The minutes that the fold may take, from the trial of [`Self::add_rule`] on, in the
    /// place of [`MINUTES`].
    pub fn end_a_rule_after(&mut self, minutes: f64) {
        self.rule_limits.minutes = minutes;
        if let Some(rules) = &mut self.rules {
            rules.hold.limits = self.rule_limits;
        }
    }

    /// From how many seconds on a piece of a rule's work is slow, and the most for a plane,
    /// for a test of what happens then: before [`Self::add_rule`] for its trial, after it
    /// for the fold.
    #[doc(hidden)]
    pub fn limit_a_rule(&mut self, slow: f64, plane: f64) {
        (self.rule_limits.slow, self.rule_limits.plane) = (slow, plane);
        if let Some(rules) = &mut self.rules {
            rules.hold.limits = self.rule_limits;
        }
    }

    /// Whether the card's own clock times it, and not this program's.
    pub fn rule_by_the_cards_clock(&self) -> bool {
        self.rules.as_ref().is_some_and(|r| r.clock.is_some())
    }

    /// Seconds that the caller's text took on the plane folded last.
    #[doc(hidden)]
    pub fn rule_seconds(&self) -> f64 {
        self.rules.as_ref().map_or(0.0, |r| r.hold.plane)
    }

    /// `submit_with` for a frame that a rule is asked about: the caller's text in pieces
    /// ([`Hold`]), and between them the engine's own work as it always is.
    pub(super) fn submit_a_rule(
        &mut self,
        rec: Recorder,
        after: impl FnOnce(&mut wgpu::CommandEncoder, &Self),
    ) -> wgpu::SubmissionIndex {
        let mut ours = Vec::new();
        for (k, p, n) in rec.calls {
            if !k.runs_a_rule() {
                ours.push((k, p, n));
                continue;
            }
            let calls = std::mem::take(&mut ours);
            let before = self.submit_part(Recorder { calls }, false, |_, _| {});
            if let Err(e) = self.ask(k, &p, n as usize, before)
                && let Some(rules) = &mut self.rules
            {
                rules.hold.stopped.get_or_insert(e);
            }
        }
        self.submit_part(Recorder { calls: ours }, true, after)
    }

    /// Each call in a pass of its own, and the clock read where the first and the second begin.
    ///
    /// The end of the first pass is no end: read there, the clock told of 0.001 ms for a piece of
    /// 14 ms, and behind a second dispatch in the same pass it told no more. The next pass waits
    /// for the buffers of the first before it begins.
    pub(super) fn record_by_the_clock(
        &self,
        clock: &Clock,
        encoder: &mut wgpu::CommandEncoder,
        rec: &Recorder,
        slot: usize,
    ) {
        for (i, (k, _, n)) in rec.calls.iter().enumerate() {
            let mut pass = encoder.begin_compute_pass(&wgpu::ComputePassDescriptor {
                label: Some("rule-timed"),
                timestamp_writes: Some(wgpu::ComputePassTimestampWrites {
                    query_set: &clock.set,
                    beginning_of_pass_write_index: Some(i as u32),
                    end_of_pass_write_index: None,
                }),
            });
            let (pipeline, bind) = self.kernel(*k, slot);
            pass.set_pipeline(pipeline);
            pass.set_bind_group(0, bind, &[(i as u64 * self.param_stride) as u32]);
            // A piece has 2^30 samples at most, and one row of groups 2^24.
            let groups = n.div_ceil(WG);
            let rows = groups.div_ceil(65535);
            pass.dispatch_workgroups(if rows == 1 { groups } else { 65535 }, rows, 1);
        }
    }

    /// Sends one piece by itself and waits for it: its own seconds ([`Hold::own`]).
    fn timed(&mut self, call: (Kernel, Params, u32)) -> Result<f64, String> {
        let timing = |fold: &mut Self, on: bool| {
            if let Some(rules) = &mut fold.rules {
                rules.timing = on;
            }
        };
        timing(self, true);
        // The rule's start over nothing, for the clock to be read before it.
        let nothing = (Kernel::RuleStart, Params::default(), 1);
        let calls = Recorder {
            calls: vec![call, nothing],
        };
        let began = std::time::Instant::now();
        let index = self.submit_part(calls, false, |encoder, fold| {
            if let Some(clock) = fold.rules.as_ref().and_then(|r| r.running()) {
                encoder.resolve_query_set(&clock.set, 0..2, &clock.resolve, 0);
                encoder.copy_buffer_to_buffer(&clock.resolve, 0, &clock.readback, 0, 16);
            }
        });
        let clock = self.rules.as_ref().and_then(|r| r.running());
        if let Some(clock) = clock {
            clock.readback.map_async(wgpu::MapMode::Read, .., |_| ());
        }
        lost::wait(&self.device, Some(index), "a rule")?;
        let seconds = began.elapsed().as_secs_f64();
        let card = clock.and_then(|clock| {
            let stamps = clock.readback.get_mapped_range(..).ok()?;
            let stamps: &[u64] = bytemuck::cast_slice(&stamps[..]);
            let ticks = stamps[1].checked_sub(stamps[0])?;
            Some(ticks as f64 * clock.second)
        });
        if let Some(clock) = clock {
            clock.readback.unmap();
        }
        timing(self, false);
        Ok(Hold::own(seconds, card))
    }

    /// One kernel of the caller's text over `n` samples, once `before` is done.
    fn ask(
        &mut self,
        k: Kernel,
        whole: &Params,
        n: usize,
        before: wgpu::SubmissionIndex,
    ) -> Result<(), String> {
        self.rule_stopped()?;
        lost::wait(&self.device, Some(before), "the fold before a rule")?;
        let width = whole.b[0] as usize;
        let mut row = 0;
        while row * width < n {
            let next = self.rules.as_ref().ok_or("a rule")?.hold.next;
            let samples = (next / width).max(1) * width;
            let samples = samples.min(n - row * width);
            let seconds = self.timed((k, piece(whole, row, samples), samples as u32))?;
            let hold = &mut self.rules.as_mut().ok_or("a rule")?.hold;
            hold.took(samples, seconds);
            hold.since(hold.began.elapsed().as_secs_f64());
            self.rule_stopped()?;
            row += samples.div_ceil(width);
        }
        Ok(())
    }

    /// What the rule did in this fold, after its finish. Waits for the device.
    pub fn rule_did(&mut self) -> Result<Option<Did>, String> {
        self.rule_stopped()?;
        let Some(rules) = &self.rules else {
            return Ok(None);
        };
        let planes = rules.shown.map_or(0, |_| rules.frames + 1);
        let tags: Vec<u32> = (0..planes).chain([CLAMPED]).collect();
        let counts = self.fusion_counts(&tags)?;
        let (last, each) = counts.split_last().ok_or("a rule without counts")?;
        Ok(Some(Did {
            kept_from: [0, 1].map(|k| each.iter().map(|c| c[k]).sum()),
            nobody: [last[0], last[1]],
            changed: last[2],
            of: (self.layout.planes * self.layout.sizes[0].pixels()) as u64,
            planes: u64::from(planes),
        }))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// The time that `samples` samples of `work` steps take at `rate` seconds a step.
    fn pieces(work: u64, rate: f64, samples: usize) -> (Vec<(usize, f64)>, Option<String>) {
        let mut hold = Hold::of(work, Limits::default());
        let (mut left, mut all) = (samples, Vec::new());
        while left > 0 && hold.stopped.is_none() {
            let n = hold.next.min(left);
            let took = n as f64 * work as f64 * rate;
            hold.took(n, took);
            all.push((n, took));
            left -= n;
        }
        (all, hold.stopped)
    }

    #[test]
    fn no_piece_holds_the_card_for_long_at_any_rate() {
        // A plane of twelve sites of 1296 x 1296, from an addition's rate on this card to
        // 100 times the slowest seen.
        let samples = 12 * 1296 * 1296;
        let mut stopped = 0;
        for work in [1, 40, 700, rule::MOST_WORK] {
            for rate in [1e-12, 1e-11, 1e-10, 4e-10, 4e-9, 4e-8] {
                let (all, why) = pieces(work, rate, samples);
                let first = Hold::FIRST as f64 * work as f64 * rate;
                let longest = all.iter().map(|p| p.1).fold(0.0, f64::max);
                // Only a first piece can be slow by itself; every other follows a quick one.
                assert!(
                    longest <= first.max(Limits::default().slow),
                    "{work} {rate}: {longest}"
                );
                if rate <= 4e-10 {
                    assert!(longest < 0.26, "{work} {rate}: {longest}");
                }
                stopped += usize::from(why.is_some());
                // No plane that takes longer than the most is let through.
                let plane = samples as f64 * work as f64 * rate;
                assert!(why.is_some() || plane <= Hold::BUSY * Limits::default().plane);
                assert_eq!(
                    why.is_none(),
                    all.iter().map(|p| p.0).sum::<usize>() == samples
                );
                // A rule at an addition's rate is soon asked in few pieces.
                assert!(rate > 1e-12 || all.len() < 60, "{work}: {}", all.len());
            }
        }
        assert!(stopped > 2, "{stopped}");
    }

    /// A trial of a plane of 1296 x 1296 samples at a second for each `rate` samples; a dear
    /// place costs `more` times that from row 500 on. The seconds told, and all it took.
    fn trial(rate: f64, more: f64, busy: impl Fn(usize) -> f64) -> (Result<f64, String>, f64) {
        let (mut all, mut n) = (0.0, 0);
        let said = tried(1296, 1296, 1 << 30, Limits::default(), |row, rows| {
            let dear = (row + rows).saturating_sub(row.max(500)) as f64;
            let took = 1296.0 / rate * (rows as f64 - dear + more * dear) + busy(n);
            n += 1;
            all += took;
            Ok(took)
        });
        (said, all)
    }

    #[test]
    fn a_trial_tells_a_dear_rule_from_a_busy_card() {
        let samples = 1296.0 * 1296.0;
        let quiet = |_| 0.0;
        let (said, _) = trial(1e10, 1.0, quiet);
        assert!((said.unwrap() / (samples / 1e10) - 1.0).abs() < 1e-6);
        // Other work of 0.1 s before five tries of six, and a wait of 1 ms at each.
        let (said, _) = trial(1e10, 1.0, |n| if n % 6 == 5 { 0.001 } else { 0.1 });
        assert!(said.unwrap() < 0.01);
        // The rate of the review's rule, 5000 numbers a sample at 4e-10 s: 3 s for one
        // plane of sites, 40 for twelve. A place that is dear only in the lower half: seen.
        for (more, least) in [(1.0, 3.0), (50.0, 100.0)] {
            let (said, all) = trial(5e5, more, quiet);
            assert!(said.is_err() || said.unwrap() > least);
            assert!(all < 5.0, "{all}");
        }
        // Slower still: it ends with the first few rows.
        assert!(trial(1e3, 1.0, quiet).0.unwrap_err().contains("on a trial"));
    }

    /// No try is larger than a piece may be, on the grid of a whole frame: not where every
    /// row is quick, and not where a band that the first tries miss is dear.
    #[test]
    fn no_try_holds_the_card_longer_than_a_piece_may() {
        let (width, rows) = (4752, 3168);
        // Numbers a second, at the slowest rate seen; and the share of the rows that is dear.
        for (work, dear) in [(1, 0), (120, 30), (rule::MOST_WORK, 30)] {
            let most = Hold::of(work, Limits::default()).most;
            let (mut largest, mut longest) = (0, 0.0f64);
            let said = tried(width, rows, most, Limits::default(), |row, n| {
                // Away from the top, the middle and the foot.
                let band = (row..row + n)
                    .filter(|r| (rows / 8..rows / 8 + rows * dear / 100).contains(r))
                    .count();
                let took = (width * band) as f64 * work as f64 * 4e-10;
                (largest, longest) = (largest.max(n * width), longest.max(took));
                Ok(took)
            });
            assert!(largest <= most.max(width), "{largest} of {most}");
            assert!(largest as u64 * work <= Hold::MOST, "{largest} {work}");
            assert!(longest <= 0.81, "{longest}");
            assert!(dear > 0 || (largest == width * rows && said == Ok(0.0)));
        }
    }

    #[test]
    fn three_slow_pieces_stop_a_rule_and_one_does_not() {
        let mut hold = Hold::of(rule::MOST_WORK, Limits::default());
        hold.took(1 << 16, 0.3);
        assert_eq!(hold.next, 1 << 13);
        // Another program had the card for a while.
        hold.took(1 << 13, 0.01);
        hold.took(1 << 13, 0.3);
        hold.took(1 << 10, 0.3);
        assert!(hold.stopped.is_none());
        hold.took(1 << 7, 0.3);
        assert!(hold.stopped.unwrap().contains("holds the card too long"));
    }

    #[test]
    fn a_wait_for_others_is_not_the_rules_own() {
        // The one that was stopped falsely: 10,317 samples, 0.81 s, behind two others.
        assert_eq!(Hold::own(0.81, Some(0.0002)), 0.0002);
        // A dear one stays dear, behind others or not.
        assert_eq!(Hold::own(1.6, Some(0.8)), 0.8);
        // No clock, one that stood still, one that tells more than went by: all of it counts.
        for card in [None, Some(0.0), Some(0.9)] {
            assert_eq!(Hold::own(0.81, card), 0.81);
        }
    }

    /// Every piece waits 0.1 s for others' work, at each of nine kernels of a plane.
    #[test]
    fn a_busy_card_does_not_stop_a_cheap_rule() {
        let mut hold = Hold::of(20, Limits::default());
        for _ in 0..9 {
            let mut left = 3 * 1296 * 1296;
            while left > 0 {
                let n = hold.next.min(left);
                hold.took(n, 0.1 + n as f64 * 20.0 * 1e-12);
                left -= n;
            }
        }
        assert!(hold.stopped.is_none(), "{:?}", hold.stopped);
        assert!(hold.plane > Limits::default().plane / 4.0, "{}", hold.plane);
        // One that is dear where the trial did not look comes to its end all the same.
        while hold.stopped.is_none() {
            hold.took(1 << 10, 0.2);
        }
        assert!(hold.plane < 61.0, "{}", hold.plane);
    }

    /// The seconds of a plane and those that were booked, where before each piece another
    /// program's of `wait()` seconds has to end.
    fn behind_others(work: u64, rate: f64, mut wait: impl FnMut() -> f64) -> (f64, f64, bool) {
        let mut hold = Hold::of(work, Limits::default());
        let (mut left, mut own) = (12 * 1296 * 1296, 0.0);
        while left > 0 && hold.stopped.is_none() {
            let n = hold.next.min(left);
            let took = n as f64 * work as f64 * rate;
            own += took;
            // The card's clock starts when the piece does, behind the others'.
            hold.took(n, Hold::own(took + wait(), Some(took)));
            left -= n;
        }
        (own, hold.plane, hold.stopped.is_some())
    }

    /// The card's clock tells of a piece all the time that it takes. No text that the door lets
    /// in is long enough to see that, so this one has a loop and goes round the door: some 5 ms
    /// for a piece of 65,536 samples, four of them a plane.
    #[test]
    #[ignore = "needs a Vulkan GPU with f64"]
    fn the_cards_clock_waits_for_the_piece() {
        use strehl_core::pyramid::{BandMerge, MergeConfig};
        crate::time_rules();
        let long = |steps: u32| {
            let text = format!(
                "fn bounds(h: Here) -> vec2f {{ var a = h.x; for (var i = 0u; i < {steps}u; i++) \
                 {{ a = sin(a) + 0.5; }} return vec2f(a); }}"
            );
            let whole = format!("{text}\n{}", rule::engine_text());
            let module = naga::front::wgsl::parse_str(&whole).unwrap();
            let words = crate::strict::compile_restricted(&module).unwrap().0;
            rule::Rule {
                text,
                functions: vec!["bounds"],
                arrays: Vec::new(),
                reads_plane: false,
                // As much as makes a piece of no more than the first one's samples.
                work: Hold::MOST / Hold::FIRST as u64,
                words,
                trial: None,
            }
        };
        let n = 256;
        let mut merge = BandMerge::new(n, n, 4, MergeConfig::default());
        let mut gpu = GpuFold::new(&merge).unwrap();
        let place = Upright {
            x: [0.0, 1.0, 0.0],
            y: [0.0, 0.0, 1.0],
        };
        gpu.add_rule(&long(400_000), &[], vec![place; 4]).unwrap();
        assert!(gpu.rule_by_the_cards_clock());
        let plane = vec![9.0f32; n * n];
        let refs = vec![&plane[..]; 4];
        let mut best = (0.0, f64::INFINITY);
        for f in 0..5 {
            gpu.show_plane(f).unwrap();
            let began = std::time::Instant::now();
            gpu.add_frame(&mut merge, &refs, &plane, Some(&[0.41]));
            let wall = began.elapsed().as_secs_f64();
            if wall < best.1 {
                best = (gpu.rule_seconds(), wall);
            }
        }
        println!("{:.4} s by the card, {:.4} s went by", best.0, best.1);
        assert!(best.1 > 0.008, "too quick to tell");
        assert!(best.0 > 0.6 * best.1 && best.0 <= best.1);
    }

    /// The review's numbers: at the slowest rate seen a rule of 32 s a plane was booked at 13 to
    /// 26 s behind others' pieces of up to a second.
    #[test]
    fn a_rules_own_time_is_never_booked_as_waiting() {
        let mut n = 0u32;
        let mut wait = || {
            n = n.wrapping_mul(1_664_525).wrapping_add(1_013_904_223);
            f64::from(n >> 8) / f64::from(1u32 << 24)
        };
        for rate in [1.5e-12, 1e-10, 4e-10] {
            let (own, booked, stopped) = behind_others(rule::MOST_WORK, rate, &mut wait);
            println!("{own:.2} s of its own, booked {booked:.2}, stopped {stopped}");
            assert!(booked > 0.99 * own, "{booked} of {own}");
        }
    }

    /// 182 planes of 59 s each: none is over the most for a plane, and all are three hours.
    #[test]
    fn a_fold_by_a_rule_ends_for_time() {
        let mut hold = Hold::of(rule::MOST_WORK, Limits::default());
        let mut all = 0.0;
        for _ in 0..182 {
            hold.plane = 0.0;
            for _ in 0..295 {
                all += 0.2;
                hold.took(1 << 10, 0.2);
                hold.since(all);
            }
            if hold.stopped.is_some() {
                break;
            }
        }
        assert!(hold.stopped.is_some(), "{:.0} minutes", all / 60.0);
        // In the plane in which its minutes are over, and not before.
        assert!((0.0..1.0).contains(&(all / 60.0 - MINUTES)), "{all}");
        let mut hold = Hold::of(1, Limits::default());
        hold.limits.minutes = 30.0;
        hold.since(1799.0);
        assert!(hold.stopped.is_none());
        hold.since(1801.0);
        assert!(hold.stopped.unwrap().contains("after 30 minutes"));
    }

    #[test]
    fn pieces_tell_every_sample_its_place_once() {
        let (width, rows) = (37usize, 90usize);
        let whole = Params {
            a: [100, 9000, 40_000, (width * rows) as u32],
            b: [width as u32, 16, 0, 0],
            f: [256.5, -8.0, 16.0, 48.0],
            g: [799.5, 16.0, -8.0, 16.0],
            ..Default::default()
        };
        let mut seen = 0;
        for (row, n) in [(0, 40 * width), (40, 1), (41, 49 * width)] {
            let p = piece(&whole, row, if n == 1 { width } else { n });
            for i in 0..p.a[3] as usize {
                let at = row * width + i;
                let place = |v: &[f32; 4], i: usize| {
                    v[0] + v[1] * (i % width) as f32 + v[2] * (i / width) as f32
                };
                assert_eq!(place(&p.f, i), place(&whole.f, at));
                assert_eq!(place(&p.g, i), place(&whole.g, at));
                for (a, b) in p.a[..3].iter().zip(&whole.a) {
                    assert_eq!(*a as usize + i, *b as usize + at);
                }
                seen += 1;
            }
            assert_eq!(
                (p.f[3], p.g[3], p.b[0], p.b[1]),
                (48.0, 16.0, width as u32, 16)
            );
        }
        assert_eq!(seen, width * rows);
    }
}
