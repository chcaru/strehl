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
}

impl Rules {
    /// The least or the greatest of plane `c` in accumulator `target`.
    fn at(l: &Layout, target: usize, c: usize, greatest: bool) -> u32 {
        let n0 = l.sizes[0].pixels();
        (((2 * target + usize::from(greatest)) * l.planes + c) * n0) as u32
    }

    pub(super) fn binds(&self, target: usize, slot: usize) -> &wgpu::BindGroup {
        &self.binds[target][slot]
    }

    pub(super) fn pipeline(&self, k: Kernel) -> &wgpu::ComputePipeline {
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
                b: [l.sizes[0].width as u32, 8 * self.frames, 0, 0],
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
        // (`strict::compile_restricted`). Altered only by decorations.
        let module = unsafe {
            self.device
                .create_shader_module_passthrough(wgpu::ShaderModuleDescriptorPassthrough {
                    label: Some("strehl-rule"),
                    spirv: Some(Cow::Borrowed(&rule.words)),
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
        let pipelines = rule::ENTRY_POINTS
            .iter()
            .map(|name| {
                self.device
                    .create_compute_pipeline(&wgpu::ComputePipelineDescriptor {
                        label: Some(name),
                        layout: Some(&layout),
                        module: &module,
                        entry_point: Some(name),
                        compilation_options: Default::default(),
                        cache: None,
                    })
            })
            .collect();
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
        });
        self.rebind();
        self.pending_reset.fill(true);
        Ok(())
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
        let Some(rules) = &mut self.rules else {
            return Ok(());
        };
        if rules.shown.is_some() {
            rules.frames += 1;
        }
        if rules.frames >= CLAMPED {
            return Err(format!("a rule is counted over {CLAMPED} planes at most"));
        }
        rules.shown = Some(number as f32);
        Ok(())
    }

    /// What the rule did in this fold, after its finish. Waits for the device.
    pub fn rule_did(&mut self) -> Result<Option<Did>, String> {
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
