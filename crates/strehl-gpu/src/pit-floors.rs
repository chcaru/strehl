//! The second read of `STREHL_PYRAMID_PITS` on the device
//! ([`strehl_core::pyramid::PitRead`]): what the first read leaves for it, the steps
//! it takes with each plane, and its sums. The kernels are `pit_*` in `fold.wgsl`;
//! the record is `experiments/quality-fixes-2026-12-18/qf-pitcard.md`.
//!
//! It asks for no memory of its own. Once the first read has been read back its
//! accumulator is free, and everything the second read holds lies there; the planes
//! are prepared, lifted, decomposed and weighed in the work arena as ever.
use super::*;
use strehl_core::pyramid::{FirstRead, PitSums, PitWeighing, SITE_LIFT_PLANES, noise_unit_min};

/// The sizes merged again, the levels of the keys, and how many sizes above its own a
/// level's light is held against the picture at (`pyramid-pit-floors.rs`).
const FINE: usize = 4;
const KEYS: std::ops::RangeInclusive<usize> = 2..=4;
const LIGHTS: usize = 2;
/// The largest size whose light is asked for.
const LAST_LIGHT: usize = FINE - 1 + LIGHTS;
/// `fold.wgsl`'s `PIT_NONE`.
const NONE: u32 = u32::MAX;

/// The second read while its planes are folded.
#[derive(Clone)]
pub(super) struct Pits {
    at: Places,
    keys: [&'static [(usize, f32)]; FINE],
    squarings: u32,
    pedestal: f32,
    allowance: f32,
    width: f32,
    excuse: f32,
    noise: [f32; 2],
}

/// Where it keeps what, in the first accumulator.
#[derive(Clone)]
struct Places {
    /// By fine level: its sums, the first colour's and the step to the next, that of
    /// the weights, their power of two, and the best factor.
    num: [u32; FINE],
    stride: [u32; FINE],
    den: [u32; FINE],
    top: [u32; FINE],
    best: [u32; FINE],
    /// The least luma, its noise over the model's, the greatest, its noise.
    seen: [u32; 4],
    /// Today's green at levels 1 to 5, and brought from the next size to 0 and 1.
    now: [u32; LAST_LIGHT],
    now_above: [u32; 2],
    /// Of the plane in hand. By fine level its weight, and the share of it that the
    /// haze rule leaves; the factor of one level at a time.
    weight: [u32; FINE],
    share: [u32; FINE],
    factor: u32,
    /// Its keys at levels 2 to 4, its misfit at levels 1 to 5, its green at 0 and 1.
    keyed: [u32; 3],
    misfit: [u32; LAST_LIGHT],
    own: [u32; 2],
}

/// Room for a number of every plane in each of two reads, behind the highlight
/// fusion's counts: how many planes, and where the next plane's goes.
pub(super) struct Numbers {
    planes: usize,
    next: Option<usize>,
}

impl Numbers {
    /// The first of its two words.
    fn word(&self, read: usize, index: usize) -> usize {
        assert!(
            read < 2 && index < self.planes,
            "plane {index} of read {read}"
        );
        FUSION_TAGS * 8 + 2 * (read * self.planes + index)
    }
}

impl Places {
    fn of(l: &Layout) -> Result<Self, String> {
        let p = l.planes;
        let level = |k: usize| -> Result<u32, String> {
            let first = l.num[k * p];
            let step = l.num[k * p + 1].wrapping_sub(first);
            let even = (1..p).all(|c| l.num[k * p + c] == first.wrapping_add(c as u32 * step));
            let error = "GPU second read: the sums of a level lie in two bindings";
            even.then_some(step).ok_or_else(|| error.to_owned())
        };
        let mut stride = [0; FINE];
        for (k, stride) in stride.iter_mut().enumerate() {
            *stride = level(k)?;
        }
        // Level 0's regions are large enough for any other level.
        Ok(Self {
            num: std::array::from_fn(|k| l.num[k * p]),
            stride,
            den: std::array::from_fn(|k| l.den[k]),
            top: std::array::from_fn(|k| l.zmax[k]),
            best: std::array::from_fn(|k| l.zsum[k]),
            seen: [l.lo[0], l.lo[1], l.hi[0], l.hi[1]],
            now: std::array::from_fn(|i| l.usum[(i + 1) * p]),
            now_above: std::array::from_fn(|k| l.usum[k * p + 1]),
            weight: std::array::from_fn(|k| l.lo[2 + k]),
            share: std::array::from_fn(|k| l.lo[6 + k]),
            factor: l.lo[10],
            keyed: std::array::from_fn(|i| l.hi[2 + i]),
            misfit: std::array::from_fn(|i| l.hi[5 + i]),
            own: [l.hi[10], l.hi[11]],
        })
    }
}

impl Recorder {
    /// `n` values of the work arena into the accumulator.
    fn pit_put(&mut self, from: u32, to: u32, n: usize) {
        let a = [from, to, n as u32, 0];
        self.push(
            Kernel::PitPut,
            Params {
                a,
                ..Default::default()
            },
            n,
        );
    }

    /// The accumulator's values at level `from` brought to the finer level `to`, at
    /// `dst` in the work arena: `expand`, over and over. The noise's pyramid, which
    /// nothing reads any more, holds the levels between.
    fn pit_brought(&mut self, l: &Layout, src: u32, from: usize, to: usize, dst: u32) {
        let mut src = (src, true);
        for k in (to..from).rev() {
            let (s, d) = (l.sizes[k + 1], l.sizes[k]);
            let into = if k == to { dst } else { l.var_lv[k] };
            self.push(
                Kernel::PitUpH,
                Params {
                    a: [src.0, s.width as u32, s.height as u32, l.scratch],
                    b: [d.width as u32, u32::from(src.1), 0, 0],
                    ..Default::default()
                },
                d.width * s.height,
            );
            self.push(
                Kernel::PitUpV,
                Params {
                    a: [l.scratch, d.width as u32, s.height as u32, into],
                    b: [d.height as u32, 0, 0, 0],
                    ..Default::default()
                },
                d.pixels(),
            );
            src = (into, false);
        }
    }
}

impl GpuFold {
    /// Take a number of every bit of each of `planes` planes as it is folded, in two
    /// reads ([`Self::number_next`], [`Self::plane_numbers`]): one more dispatch a plane
    /// and nothing read back until it is asked for. Call it before the first plane.
    pub fn number_planes(&mut self, planes: usize) {
        self.stats = self.device.create_buffer(&wgpu::BufferDescriptor {
            label: Some("fold-fusion-stats-and-numbers"),
            size: ((FUSION_TAGS * 8 + 4 * planes) * 4) as u64,
            usage: wgpu::BufferUsages::STORAGE
                | wgpu::BufferUsages::COPY_DST
                | wgpu::BufferUsages::COPY_SRC,
            mapped_at_creation: false,
        });
        self.numbers = Some(Numbers { planes, next: None });
        self.rebind();
    }

    /// The next plane folded is plane `index` of read `read`, 0 or 1.
    pub fn number_next(&mut self, read: usize, index: usize) {
        if let Some(numbers) = self.numbers.as_mut() {
            numbers.next = Some(numbers.word(read, index));
        }
    }

    pub(super) fn record_number(&self, rec: &mut Recorder) {
        let Some(word) = self.numbers.as_ref().and_then(|n| n.next) else {
            return;
        };
        let (l, n) = (&self.layout, self.layout.sizes[0].pixels());
        let first = l.plane_lv[0][0];
        let stride = l.plane_lv.get(1).map_or(0, |p| p[0] - first);
        rec.push(
            Kernel::PitNumber,
            Params {
                a: [first, stride, l.planes as u32, l.var_lv[0]],
                b: [n as u32, word as u32, 0, 0],
                ..Default::default()
            },
            n,
        );
    }

    /// The numbers of read `read` by plane; 0 of a plane that was not folded. Waits for
    /// the device.
    pub fn plane_numbers(&self, read: usize) -> Result<Vec<u64>, String> {
        let numbers = self
            .numbers
            .as_ref()
            .ok_or("GPU fold: no numbers are kept")?;
        let at = (numbers.word(read, 0) as u32, 2 * numbers.planes);
        let words = self.read_buffer(&self.stats, &[at])?;
        let bits = |v: f32| u64::from(v.to_bits());
        let (pairs, _) = words[0].as_chunks::<2>();
        let whole = |[high, low]: &[f32; 2]| bits(*high) << 32 | bits(*low);
        Ok(pairs.iter().map(whole).collect())
    }

    /// What the second read needs of the first, which the selected accumulator holds
    /// whole: today's levels as [`Self::finish_planes`] resolves them before it
    /// collapses them, the mean of all planes, the range and the greatest evidence.
    /// About four fifths of the accumulator, read back.
    pub fn first_read(&mut self, plan: &FinishPlan) -> Result<FirstRead, String> {
        self.no_rule()?;
        self.upload_blends(plan)?;
        let l = &self.layout;
        let (nl, p) = (l.sizes.len(), l.planes);
        let greatest = l
            .relative
            .as_ref()
            .and_then(|r| r.at(FirstRead::GREATEST_AT));
        let greatest = greatest.ok_or("GPU second read: it stands on the haze rule")?;
        if !self.hull || !self.ensemble || !self.site_lift || p != SITE_LIFT_PLANES {
            return Err("GPU second read: this fold does not hold what it needs".into());
        }
        if nl <= LAST_LIGHT {
            return Err("GPU second read: the picture is too small".into());
        }
        let mut rec = Recorder { calls: Vec::new() };
        for c in 0..p {
            self.record_resolve(&mut rec, plan, c);
        }
        let l = &self.layout;
        let by_level = |at: &dyn Fn(usize, usize) -> u32| -> Vec<(u32, usize)> {
            let level = |c: usize| (0..nl).map(move |k| (k, c));
            let all = (0..p).flat_map(level);
            all.map(|(k, c)| (at(k, c), l.sizes[k].pixels())).collect()
        };
        let merged = by_level(&|k, c| l.plane_lv[c][k]);
        let sums = by_level(&|k, c| l.usum[k * p + c]);
        let n0 = l.sizes[0].pixels();
        let range: Vec<(u32, usize)> = l.lo.iter().chain(&l.hi).map(|&at| (at, n0)).collect();
        let evidence = [(greatest, l.sizes[FirstRead::GREATEST_AT].pixels())];
        self.submit(rec);
        let channels = |flat: Vec<Vec<f32>>| -> Vec<Vec<Vec<f32>>> {
            let mut flat = flat.into_iter();
            (0..p).map(|_| flat.by_ref().take(nl).collect()).collect()
        };
        let today = channels(self.read_work(&merged)?);
        let mut mean = self.read_accumulator(&sums)?;
        for level in &mut mean {
            level.par_iter_mut().for_each(|v| *v *= plan.inv_n);
        }
        let mut lo = self.read_accumulator(&range)?;
        let hi = lo.split_off(p);
        let mut greatest = self.read_buffer(&self.relative[self.target], &evidence)?;
        let mut greatest = greatest.pop().unwrap_or_default();
        let least = strehl_core::evidence_slots::LEAST_EVIDENCE;
        greatest.par_iter_mut().for_each(|e| *e = e.max(least));
        Ok(FirstRead {
            today,
            mean: channels(mean),
            lo,
            hi,
            greatest,
        })
    }

    /// A rule for one window moves the last clamp of the merge it was given to. The
    /// second read has a clamp of its own, to the range of all planes.
    fn no_rule(&self) -> Result<(), String> {
        match self.rules {
            Some(_) => Err("GPU second read: it was never tried beside a rule (--rule)".into()),
            None => Ok(()),
        }
    }

    /// Regions of the selected accumulator, in their order.
    fn read_accumulator(&self, regions: &[(u32, usize)]) -> Result<Vec<Vec<f32>>, String> {
        let mut out: Vec<Vec<f32>> = regions.iter().map(|_| Vec::new()).collect();
        for bank in 0..2 {
            let here = |i: &usize| acc_bank(regions[*i].0).0 == bank;
            let of: Vec<usize> = (0..regions.len()).filter(here).collect();
            let at: Vec<(u32, usize)> = of
                .iter()
                .map(|&i| (acc_bank(regions[i].0).1 as u32, regions[i].1))
                .collect();
            let read = self.read_buffer(&self.acc[self.target][bank], &at)?;
            for (i, read) in of.into_iter().zip(read) {
                out[i] = read;
            }
        }
        Ok(out)
    }

    /// Fold every plane from now on into the second read, until [`Self::end_second_read`]:
    /// [`Self::add_frame`] and [`Self::add_staged`] then weigh a plane with `w` and
    /// count nothing in their merge. The selected accumulator's first read is gone.
    pub fn begin_second_read(&mut self, w: PitWeighing<'_>) -> Result<(), String> {
        self.no_rule()?;
        let l = &self.layout;
        let at = Places::of(l)?;
        let n = |k: usize| l.sizes[k].pixels();
        let mut up: Vec<(&[f32], u32)> = Vec::new();
        for (i, &to) in at.now.iter().enumerate() {
            up.push((&w.now[i + 1], to));
        }
        up.extend(w.now_above.iter().map(Vec::as_slice).zip(at.now_above));
        for (values, to) in up {
            let (bank, start) = acc_bank(to);
            self.queue.write_buffer(
                &self.acc[self.target][bank],
                start as u64 * 4,
                bytemuck::cast_slice(values),
            );
        }
        let mut rec = Recorder { calls: Vec::new() };
        for k in 0..FINE {
            for c in 0..l.planes {
                rec.fill(at.num[k] + c as u32 * at.stride[k], n(k), 0.0, true);
            }
            rec.fill(at.den[k], n(k), 0.0, true);
            rec.fill(at.top[k], n(k), PitSums::NONE, true);
            rec.fill(at.best[k], n(k), 0.0, true);
        }
        for (at, v) in at
            .seen
            .into_iter()
            .zip([f32::INFINITY, 1.0, f32::NEG_INFINITY, 1.0])
        {
            rec.fill(at, n(0), v, true);
        }
        self.submit(rec);
        self.pending_reset[self.target] = false;
        self.pits = Some(Pits {
            at,
            keys: w.keys,
            squarings: w.key_squarings,
            pedestal: w.pedestal,
            allowance: w.allowance,
            width: w.width,
            excuse: w.excuse,
            noise: w.noise,
        });
        Ok(())
    }

    /// The second read's sums, and by site the noise over the model's at its darkest
    /// and its brightest plane. The accumulator is reset before the next fold.
    pub fn end_second_read(&mut self) -> Result<(Vec<PitSums>, Vec<[f32; 2]>), String> {
        let Some(Pits { at, .. }) = self.pits.take() else {
            return Err("GPU second read: it was not begun".into());
        };
        let l = &self.layout;
        let mut sums = Vec::with_capacity(FINE);
        for k in 0..FINE {
            let n = l.sizes[k].pixels();
            let mut regions: Vec<(u32, usize)> = (0..l.planes)
                .map(|c| (at.num[k] + c as u32 * at.stride[k], n))
                .collect();
            regions.extend([at.den[k], at.top[k], at.best[k]].map(|at| (at, n)));
            let mut num = self.read_accumulator(&regions)?;
            let mut rest = num.split_off(l.planes).into_iter();
            let mut next = || rest.next().unwrap_or_default();
            sums.push(PitSums {
                num,
                den: next(),
                top: next(),
                best: next(),
            });
        }
        let n0 = l.sizes[0].pixels();
        let times = self.read_accumulator(&[(at.seen[1], n0), (at.seen[3], n0)])?;
        let times = times[0].par_iter().zip(&times[1]).map(|(a, b)| [*a, *b]);
        let times = times.collect();
        self.pending_reset[self.target] = true;
        Ok((sums, times))
    }

    /// One plane of the second read, in place of the fold's sums: the planes, the luma
    /// and its noise stand at level 0 as the fold takes them (`record_fold`).
    pub(super) fn record_second_read(
        &self,
        rec: &mut Recorder,
        scalars: &[LevelScalars],
        pits: &Pits,
    ) {
        let (l, at) = (&self.layout, &pits.at);
        let r = l.relative.as_ref().expect("the second read's rule");
        let (sizes, n) = (&l.sizes, |k: usize| l.sizes[k].pixels());
        // `Extremes::see`.
        rec.push(
            Kernel::PitSeen,
            Params {
                a: [l.luma_lv[0], l.var_lv[0], n(0) as u32, 0],
                b: at.seen,
                f: [pits.noise[0], pits.noise[1], 0.0, 0.0],
                ..Default::default()
            },
            n(0),
        );
        rec.site_lift(l, false);
        // The pyramids, no larger than it asks for: the luma's light and the noise to
        // level 4, the differences to level 3, the plane's own green to level 5.
        let some = &sizes[..=*KEYS.end()];
        rec.laplacian_shown(l.scratch, some, &l.luma_lv, |rec| {
            rec.relative_light_to(l, *KEYS.end());
        });
        rec.gaussian(l.scratch, some, &l.var_lv);
        let green = SITE_LIFT_SLOTS[1][0];
        for (c, lv) in l.plane_lv.iter().enumerate() {
            rec.laplacian_shown(l.scratch, some, lv, |rec| {
                if c != green {
                    return;
                }
                for k in some.len()..=LAST_LIGHT {
                    rec.reduce(l.scratch, lv[k - 1], sizes[k - 1], lv[k]);
                }
                for (k, to) in at.own.into_iter().enumerate() {
                    rec.pit_put(lv[k], to, n(k));
                }
                for (k, &own) in lv.iter().enumerate().take(LAST_LIGHT + 1).skip(1) {
                    rec.push(
                        Kernel::PitMisfit,
                        Params {
                            a: [own, at.now[k - 1], at.misfit[k - 1], n(k) as u32],
                            f: [pits.pedestal, pits.allowance, pits.width, 0.0],
                            ..Default::default()
                        },
                        n(k),
                    );
                }
            });
        }
        // Today's weight at each fine size, and what the haze rule holds and leaves.
        for (k, (&s, sc)) in sizes.iter().zip(scalars).enumerate().take(KEYS.end() + 1) {
            if k < FINE {
                let (w, h) = (s.width as u32, s.height as u32);
                for (kernel, from, to) in [
                    (Kernel::SmoothH, l.luma_lv[k], l.scratch),
                    (Kernel::SmoothV, l.scratch, l.sq),
                ] {
                    let a = [from, w, h, to];
                    rec.push(
                        kernel,
                        Params {
                            a,
                            ..Default::default()
                        },
                        n(k),
                    );
                }
                if k > 0 {
                    rec.reduce(l.scratch, l.ev_a, sizes[k - 1], l.ev_b);
                }
                if k == 1 {
                    rec.relative_start(l, l.ev_b);
                }
                rec.push(
                    Kernel::Level,
                    Params {
                        a: [l.sq, l.var_lv[k], l.luma_lv[k], l.ev_a],
                        b: [l.ev_b, l.weight, n(k) as u32, u32::from(k == 0)],
                        f: [sc.beta, sc.gate, sc.p, sc.ratio],
                        g: [sc.levels, noise_unit_min(), 0.0, sc.reference],
                        ..Default::default()
                    },
                    n(k),
                );
                rec.pit_put(l.weight, at.weight[k], n(k));
            }
            let key = k.checked_sub(*KEYS.start()).map_or(NONE, |i| at.keyed[i]);
            let share = at.share.get(k).copied().unwrap_or(NONE);
            rec.relative_held(l, k, scalars[0].beta, [key, share], *KEYS.end());
        }
        // `PitRead::judge` and `PitRead::take`. What is brought to the size in hand
        // lies where the weights above were made.
        for k in 0..FINE {
            let mut brought = [NONE, NONE, l.ev_a, l.ev_b];
            let mut shares = [1.0; 2];
            for (i, &(level, share)) in pits.keys[k].iter().enumerate() {
                brought[i] = [l.sq, l.weight][i];
                shares[i] = share;
                let key = at.keyed[level - KEYS.start()];
                rec.pit_brought(l, key, level, k, brought[i]);
            }
            for (i, &to) in [l.ev_a, l.ev_b].iter().enumerate() {
                rec.pit_brought(l, at.misfit[k + i], k + 1 + i, k, to);
            }
            let above = at.now_above.get(k).copied().unwrap_or(NONE);
            let own = at.own.get(k).copied().unwrap_or(NONE);
            rec.push(
                Kernel::PitJudge,
                Params {
                    a: brought,
                    b: [own, above, at.factor, n(k) as u32],
                    c: [pits.squarings, 0, 0, 0],
                    f: [shares[0], shares[1], pits.pedestal, pits.excuse],
                    ..Default::default()
                },
                n(k),
            );
            let share = if r.at(k).is_some() { at.share[k] } else { NONE };
            let first = l.plane_lv[0][k];
            rec.push(
                Kernel::PitTake,
                Params {
                    a: [at.weight[k], share, at.factor, n(k) as u32],
                    b: [
                        first,
                        l.plane_lv[1][k] - first,
                        l.planes as u32,
                        at.stride[k],
                    ],
                    c: [at.num[k], at.den[k], at.top[k], at.best[k]],
                    ..Default::default()
                },
                n(k),
            );
        }
    }
}
