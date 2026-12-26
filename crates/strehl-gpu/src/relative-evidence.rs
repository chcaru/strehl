//! The rule of relative evidence across planes on the device
//! ([`strehl_core::evidence_slots`]): where its sums lie, and the steps the fold
//! takes with them. The kernels are `rel_*` in `fold.wgsl`.
//!
//! Each accumulator has a buffer of its own for them, because they do not fit
//! beside its totals in two bindings. Without the rule that buffer is a stand-in
//! of one word and no kernel here runs.
use super::*;
use strehl_core::evidence_slots as slots;
use strehl_core::pyramid::{RelativeEvidence, WEIGHT_LN_MIN};

// What `fold.wgsl` writes out.
const _: () = assert!(
    slots::NODES_PER_OCTAVE == 2
        && slots::LIVE == 6
        && slots::TAIL == 6
        && slots::SLOTS == 7
        && slots::LEAST_EVIDENCE == 0.0625
        && slots::TAIL_RATIO == 0.0625
        && slots::LEAST_LIGHT == 1.0
);

/// The rule and its regions.
pub(super) struct Relative {
    on: RelativeEvidence,
    /// The noise floor in the evidence's unit: the fold's gate.
    floor: f32,
    /// The finest level it acts on, and each level's region from there on: the
    /// greatest evidence of every place, then the sums ([`Self::floats`]).
    finest: usize,
    at: Vec<u32>,
    /// f32 of all regions.
    len: u64,
    /// In the work arena: the plane's finest evidence brought down to the level
    /// in hand, and to the next.
    chain: [u32; 2],
    /// Also there: the plane's light at each level the rule acts on, for the
    /// contrast floor; empty without one.
    light: Vec<u32>,
}

impl Relative {
    pub(super) fn at(&self, k: usize) -> Option<u32> {
        self.at.get(k.checked_sub(self.finest)?).copied()
    }

    fn levels(&self) -> std::ops::Range<usize> {
        self.finest..self.finest + self.at.len()
    }

    /// f32 a place takes: its greatest evidence and its sums.
    fn floats(planes: usize) -> usize {
        1 + slots::SLOTS * (1 + planes)
    }

    fn evidence(&self, k: usize) -> u32 {
        self.chain[(k - self.finest) % 2]
    }
}

impl Layout {
    /// Room for the rule, behind everything else.
    pub(super) fn add_relative(&mut self, on: RelativeEvidence, floor: f32) {
        let levels = on.levels(self.sizes.len() - 1);
        let finest = *levels.start();
        let lit = levels.clone().filter(|_| on.contrast.is_some());
        let mut len = 0u64;
        let at = levels
            .map(|k| {
                let at = len as u32;
                len += (self.sizes[k].pixels() * Relative::floats(self.planes)) as u64;
                at
            })
            .collect();
        let chain = [finest, finest + 1].map(|k| {
            let at = self.work_len as u32;
            self.work_len += self.sizes.get(k).map_or(0, |s| s.pixels() as u64);
            at
        });
        let light = lit
            .map(|k| {
                let at = self.work_len as u32;
                self.work_len += self.sizes[k].pixels() as u64;
                at
            })
            .collect();
        self.relative = Some(Relative {
            on,
            floor,
            finest,
            at,
            len,
            chain,
            light,
        });
    }

    /// f32 the rule keeps for each accumulator.
    pub(super) fn relative_len(&self) -> u64 {
        self.relative.as_ref().map_or(0, |r| r.len)
    }
}

/// One accumulator's buffer for the rule.
pub(super) fn relative_buffer(device: &wgpu::Device, layout: &Layout) -> wgpu::Buffer {
    device.create_buffer(&wgpu::BufferDescriptor {
        label: Some("fold-relative-evidence"),
        size: (layout.relative_len() * 4).max(16),
        usage: wgpu::BufferUsages::STORAGE
            | wgpu::BufferUsages::COPY_DST
            | wgpu::BufferUsages::COPY_SRC,
        mapped_at_creation: false,
    })
}

impl Recorder {
    /// The plane's evidence, reduced to level 1 at `level1`, to the finest level
    /// of the rule.
    pub(super) fn relative_start(&mut self, l: &Layout, level1: u32) {
        let Some(r) = &l.relative else {
            return;
        };
        if r.finest == 1 {
            // A copy: the level's own goes on without it.
            self.relative_copy(level1, l.sizes[1], r.evidence(1));
        } else {
            debug_assert_eq!(r.finest, 2);
            self.reduce(l.scratch, level1, l.sizes[1], r.evidence(r.finest));
        }
    }

    /// A level of the work arena once more, at `to`.
    fn relative_copy(&mut self, from: u32, s: LevelSize, to: u32) {
        self.push(
            Kernel::Pack,
            Params {
                a: [from, s.width as u32, 0, s.width as u32],
                b: [0, s.height as u32, to, 0],
                ..Default::default()
            },
            s.pixels(),
        );
    }

    /// The plane's light for the contrast floor, from the luma pyramid while its
    /// levels are still Gaussian: the differences are taken over them.
    pub(super) fn relative_light(&mut self, l: &Layout) {
        let Some(r) = &l.relative else {
            return;
        };
        self.relative_light_to(l, r.finest + r.light.len() - 1);
    }

    /// [`Self::relative_light`] up to level `last` only.
    pub(super) fn relative_light_to(&mut self, l: &Layout, last: usize) {
        let Some(r) = &l.relative else {
            return;
        };
        for (k, &to) in (r.finest..=last).zip(&r.light) {
            self.relative_copy(l.luma_lv[k], l.sizes[k], to);
        }
    }

    /// For the second read: what the rule holds of the plane at level `k`, over the
    /// greatest, into `key`, and the share of its weight that the rule leaves it into
    /// `share`; none of a place that is `u32::MAX`. Then its evidence at the next level
    /// up to `last`. Nothing under the rule's finest level.
    pub(super) fn relative_held(
        &mut self,
        l: &Layout,
        k: usize,
        beta: f32,
        [key, share]: [u32; 2],
        last: usize,
    ) {
        let Some((r, at)) = l.relative.as_ref().and_then(|r| Some((r, r.at(k)?))) else {
            return;
        };
        let contrast = r.on.contrast.expect("the second read asks for the floor");
        let [least, full] = contrast.numbers();
        let unit_min = strehl_core::pyramid::noise_unit_min();
        let n = l.sizes[k].pixels();
        self.push(
            Kernel::PitKey,
            Params {
                a: [r.evidence(k), r.light[k - r.finest], l.var_lv[k], n as u32],
                b: [at, key, share, 0],
                c: [r.floor.to_bits(), WEIGHT_LN_MIN.to_bits(), 0, 0],
                f: [beta, unit_min, least, full],
                g: r.on.rule.numbers(),
                ..Default::default()
            },
            n,
        );
        if k < last {
            self.reduce(l.scratch, r.evidence(k), l.sizes[k], r.evidence(k + 1));
        }
    }

    /// The plane's weight and coefficients at level `k` once more, apart by
    /// evidence; then its evidence at the next level. `beta` is the finest
    /// level's band gain, where the evidence comes from.
    pub(super) fn relative_add(&mut self, l: &Layout, weight: u32, k: usize, beta: f32) {
        let Some((r, at)) = l.relative.as_ref().and_then(|r| Some((r, r.at(k)?))) else {
            return;
        };
        let n = l.sizes[k].pixels();
        let first = l.plane_lv[0][k];
        let stride = l.plane_lv.get(1).map_or(0, |p| p[k] - first);
        let (own, floor) = match r.on.contrast {
            Some(contrast) => {
                let [least, full] = contrast.numbers();
                let unit_min = strehl_core::pyramid::noise_unit_min();
                (
                    [r.light[k - r.finest], l.var_lv[k], 0, 0],
                    [beta, unit_min, least, full],
                )
            }
            None => ([0; 4], [0.0; 4]),
        };
        self.push(
            Kernel::RelAdd,
            Params {
                a: [weight, r.evidence(k), n as u32, l.planes as u32],
                b: [at, first, stride, 0],
                c: own,
                f: floor,
                ..Default::default()
            },
            n,
        );
        if r.at(k + 1).is_some() {
            self.reduce(l.scratch, r.evidence(k), l.sizes[k], r.evidence(k + 1));
        }
    }

    /// `Kernel::Resolve` of plane `c` at level `k` under the rule; `false` where
    /// the level keeps today's sums. `b` is [`Kernel::Resolve`]'s.
    pub(super) fn relative_resolve(
        &mut self,
        l: &Layout,
        k: usize,
        c: usize,
        b: [u32; 3],
        inv_n: f32,
    ) -> bool {
        let Some((r, at)) = l.relative.as_ref().and_then(|r| Some((r, r.at(k)?))) else {
            return false;
        };
        let n = l.sizes[k].pixels();
        let i = k * l.planes + c;
        let [r0, power, start, width] = r.on.rule.numbers();
        self.push(
            Kernel::RelResolve,
            Params {
                a: [l.num[i], l.den[k], l.usum[i], n as u32],
                b: [b[0], b[1], b[2], 1 + c as u32],
                c: [at, 1 + l.planes as u32, 0, 0],
                f: [inv_n, r.floor, start, width],
                g: [r0, power, WEIGHT_LN_MIN, slots::LEAST_SCALE],
                ..Default::default()
            },
            n,
        );
        true
    }
}

impl GpuFold {
    /// The planes' pyramids in the work arena, free once the frames are folded:
    /// where they start, and how many f32 they take.
    pub(super) fn planes_room(&self) -> (u32, usize) {
        let l = &self.layout;
        let last = l.sizes.len() - 1;
        let start = l.plane_lv[0][0];
        let end = l.plane_lv[l.planes - 1][last] as usize + l.sizes[last].pixels();
        (start, end - start as usize)
    }

    /// The selected accumulator's sums and greatest evidences back to 0, which
    /// the kernels read as the least evidence.
    pub(super) fn reset_relative(&self) {
        if self.layout.relative.is_some() {
            let mut encoder = self
                .device
                .create_command_encoder(&wgpu::CommandEncoderDescriptor {
                    label: Some("fold-relative-reset"),
                });
            encoder.clear_buffer(&self.relative[self.target], 0, None);
            self.queue.submit([encoder.finish()]);
        }
    }

    /// [`BandMerge::share_relative_evidence`] for the two accumulators: each
    /// place's greatest evidence becomes the greater of the two halves'. Call it
    /// after the last frame and before either half is finished. Without the rule
    /// it does nothing.
    pub fn share_relative_evidence(&mut self) -> Result<(), String> {
        let Some(r) = &self.layout.relative else {
            return Ok(());
        };
        if self.acc.len() != 2 {
            return Err("GPU relative evidence: there is no second accumulator".into());
        }
        let (staging, room) = self.planes_room();
        // (region, places, first place of the level in a half's copy)
        let mut places = 0usize;
        let levels: Vec<(u32, usize, usize)> = r
            .levels()
            .zip(&r.at)
            .map(|(k, &at)| {
                let (n, first) = (self.layout.sizes[k].pixels(), places);
                places += n;
                (at, n, first)
            })
            .collect();
        if 2 * places > room {
            return Err("GPU relative evidence: the evidences do not fit the workspace".into());
        }
        let copy_at = |half: usize, first: usize| staging + (half * places + first) as u32;
        let mut encoder = self
            .device
            .create_command_encoder(&wgpu::CommandEncoderDescriptor {
                label: Some("fold-relative-share"),
            });
        for half in 0..2 {
            for &(at, n, first) in &levels {
                encoder.copy_buffer_to_buffer(
                    &self.relative[half],
                    u64::from(at) * 4,
                    &self.work,
                    u64::from(copy_at(half, first)) * 4,
                    n as u64 * 4,
                );
            }
        }
        self.queue.submit([encoder.finish()]);
        let planes = self.layout.planes as u32;
        let target = self.target;
        for half in 0..2 {
            let mut rec = Recorder { calls: Vec::new() };
            for &(at, n, first) in &levels {
                rec.push(
                    Kernel::RelAdd,
                    Params {
                        a: [0, copy_at(1 - half, first), n as u32, planes],
                        b: [at, 0, 0, 1],
                        ..Default::default()
                    },
                    n,
                );
            }
            self.select_accumulator(half);
            self.submit(rec);
        }
        self.select_accumulator(target);
        Ok(())
    }

    /// The second accumulator's slots joined to the first's, through a copy in
    /// the planes' pyramids, a level in parts where it does not fit: the rule's part of
    /// [`Self::absorb_second_accumulator`], the first accumulator selected.
    pub(super) fn join_relative(&mut self) -> Result<(), String> {
        let Some(r) = &self.layout.relative else {
            return Ok(());
        };
        let (staging, room) = self.planes_room();
        let floats = Relative::floats(self.layout.planes);
        let levels: Vec<(u32, usize)> = r
            .levels()
            .zip(&r.at)
            .map(|(k, &at)| (at, self.layout.sizes[k].pixels()))
            .collect();
        for (at, n) in levels {
            let part = n.min(room / floats);
            if part == 0 {
                return Err("GPU relative evidence: no place fits the workspace".into());
            }
            for first in (0..n).step_by(part) {
                let m = part.min(n - first);
                let mut encoder =
                    self.device
                        .create_command_encoder(&wgpu::CommandEncoderDescriptor {
                            label: Some("fold-relative-copy"),
                        });
                // The region holds one float of every place, then the next.
                let (runs, run) = if m == n { (1, n * floats) } else { (floats, m) };
                for i in 0..runs {
                    encoder.copy_buffer_to_buffer(
                        &self.relative[1],
                        (u64::from(at) + (i * n + first) as u64) * 4,
                        &self.work,
                        (u64::from(staging) + (i * m) as u64) * 4,
                        run as u64 * 4,
                    );
                }
                self.queue.submit([encoder.finish()]);
                let mut rec = Recorder { calls: Vec::new() };
                rec.push(
                    Kernel::RelJoin,
                    Params {
                        a: [at, staging, n as u32, 1 + self.layout.planes as u32],
                        b: [first as u32, m as u32, 0, 0],
                        ..Default::default()
                    },
                    m,
                );
                self.submit(rec);
            }
        }
        Ok(())
    }

    /// The selected accumulator's slots into `merge`: copied, or joined to the
    /// ones it holds.
    pub(super) fn read_relative(&self, merge: &mut BandMerge, join: bool) -> Result<(), String> {
        let Some(r) = &self.layout.relative else {
            return Ok(());
        };
        assert_eq!(
            merge.relative_evidence_levels(),
            r.levels(),
            "reading a chunk into a merge without its slots"
        );
        let floats = Relative::floats(self.layout.planes);
        for (k, &at) in r.levels().zip(&r.at) {
            let region = (at, self.layout.sizes[k].pixels() * floats);
            let held = self.read_buffer(&self.relative[self.target], &[region])?;
            merge.put_relative_evidence(k, &held[0], join);
        }
        Ok(())
    }
}
