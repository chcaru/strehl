//! `STREHL_PYRAMID_PITS=two-reads` in a whole render, on either fold: the
//! second read of a stack's shots (`strehl_core::pyramid::PitRead`). An
//! experiment, off by default; the record is
//! `experiments/quality-fixes-2026-12-18/qf-pitfit-whole.md`.
//!
//! The first read is the fold of every render. This module says which renders
//! are refused, prepares every plane once more as that fold prepared it, and
//! makes sure that it did: a plane that comes out otherwise stops the render.
use super::*;
use strehl_core::pyramid::{Extremes, FinishPlan, PITS_ENV, PitMode, SiteNoise};
use strehl_core::pyramid::{
    Mended, PitRead, PlaneIn, SITE_LIFT_PLANES, pits_default, site_detail_whole_default,
    site_lift_default,
};

/// Whether this pass is followed by the second read: not the preview for the
/// lateral colour, which folds as ever.
pub(super) fn follows() -> bool {
    pits_default() && !ca_refine::preview_active()
}

/// Stop a command that folds without the second read and was asked for it, before
/// it reads a shot.
#[cfg(feature = "multi-stack")]
pub(crate) fn not_here() -> Result<()> {
    ensure!(
        !pits_default(),
        "{PITS_ENV}=two-reads is not possible here: session fusion reads its shots once"
    );
    Ok(())
}

/// Before a `strehl stack` reads a shot: what the card's fold must not be asked beside
/// the second read. Nothing where the processor folds.
pub(crate) fn preflight_card() -> Result<()> {
    match pits_default().then(gpu_fold_requested).transpose()? {
        None | Some(GpuFoldRequest::Off) => Ok(()),
        Some(_) => card_can(
            !gpu_prep_off_from(env_switch(GPU_PREP_ENV)?.as_deref())?,
            !device_finish_off_from(env_switch(DEVICE_FINISH_ENV)?.as_deref())?,
            finish_check()?,
        ),
    }
}

/// Whether the card's fold of this pass can be followed by the second read: it
/// prepares the planes itself, and it holds the sums that it finishes.
pub(super) fn card_can(prepares: bool, finishes: bool, checked: bool) -> Result<()> {
    let why = match (prepares, finishes, checked) {
        (false, ..) => "on the card it needs the card's own preparation of the planes",
        (_, false, _) => "on the card it needs the sums that the card finishes",
        (.., true) => "it was not looked at with STREHL_FINISH_CHECK on the card",
        _ => return Ok(()),
    };
    anyhow::bail!(
        "{PITS_ENV}=two-reads is not possible here: {why}. Set {GPU_FOLD_ENV}=off beside it"
    )
}

/// Stop a render the second read cannot follow. `planes` are the channels a
/// plane is folded as, `bands` the bands under the base.
pub(super) fn preflight(opts: &MergeOptions, planes: usize, bands: usize) -> Result<()> {
    if !pits_default() {
        return Ok(());
    }
    preflight_card()?;
    ensure!(
        crate::guide_tone::mode()? == crate::guide_tone::Mode::Off,
        "{PITS_ENV}=two-reads is not possible here: it was not looked at with the guide frames' \
         tones ({})",
        crate::guide_tone::ENV
    );
    ensure!(
        placement_check::mode()? == placement_check::Mode::Off,
        "{PITS_ENV}=two-reads is not possible here: it was not looked at with {}",
        placement_check::ENV
    );
    match refusal(opts, planes, bands) {
        Some(why) => anyhow::bail!("{PITS_ENV}=two-reads is not possible here: {why}"),
        None => Ok(()),
    }
}

pub(super) fn refusal(opts: &MergeOptions, planes: usize, bands: usize) -> Option<&'static str> {
    if opts.backend != MergeBackend::Pyramid {
        return Some("it belongs to --merge pyramid");
    }
    if opts.sensor_master.enabled() {
        return Some("a sensor master's record would not say that the picture was read twice");
    }
    // It reads the stack a third time: not looked at beside the form.
    if confidence_map_path(opts).is_some() {
        return Some("it was not looked at with a map of confidence (--confidence-map)");
    }
    let cfg = MergeConfig {
        bands,
        ..opts.pyramid
    };
    PitRead::refusal(
        cfg,
        planes,
        site_lift_default() && !site_detail_whole_default(),
    )
}

/// The channels a four-shot plane is folded as.
pub(super) const PLANES: usize = SITE_LIFT_PLANES;

/// The render's record names the second read only when it is on.
pub(crate) fn name_in_record(doc: &mut serde_json::Value) {
    if pits_default() {
        doc["pits"] = serde_json::json!("two-reads");
    }
}

/// A plane as the second read takes it.
pub(super) fn plane_in<'a>(p: &'a FramePrep, planes: &'a [&'a [f32]]) -> PlaneIn<'a> {
    PlaneIn {
        planes,
        luma: &p.luma,
        variance: &p.var,
        beta: (!p.beta.is_empty()).then_some(p.beta.as_slice()),
    }
}

pub(super) fn slices(planes: &[Vec<f32>]) -> Vec<&[f32]> {
    planes.iter().map(Vec::as_slice).collect()
}

/// The planes the first read folded, in its order, each with one number made of
/// every bit that was folded.
pub(super) struct Seen {
    /// Where the card folds, it has each plane's number, and this is that of its floor.
    planes: Vec<(usize, u64)>,
    model: SiteNoise,
    /// The noise of the darkest and the brightest plane at each site; the card gathers
    /// that itself.
    noise: Option<Extremes>,
}

impl Seen {
    /// `noise` is the model the merge is given.
    pub(super) fn new(sites: usize, noise: &NoiseModel, card: bool) -> Self {
        let model = SiteNoise::of(noise);
        Self {
            planes: Vec::new(),
            model,
            noise: (!card).then(|| Extremes::new(sites, model)),
        }
    }

    /// A plane that the card prepared, with the floor measured for it.
    pub(super) fn note_on_card(&mut self, index: usize, beta: &[f32]) {
        let mix = |h: u64, v: &f32| (h ^ u64::from(v.to_bits())).wrapping_mul(0x100_0000_01b3);
        self.planes.push((index, beta.iter().fold(1, mix)));
    }

    pub(super) fn note(&mut self, index: usize, plane: PlaneIn) {
        self.planes.push((index, number(plane)));
        if let Some(noise) = self.noise.as_mut() {
            noise.see(plane.luma, plane.variance);
        }
    }
}

pub(super) fn number(p: PlaneIn) -> u64 {
    const PRIME: u64 = 0x0000_0100_0000_01b3;
    let parts = p.planes.iter().copied();
    let parts = parts.chain([p.luma, p.variance, p.beta.unwrap_or_default()]);
    let mix = |h: u64, v: u64| (h ^ v).wrapping_mul(PRIME).rotate_left(23);
    parts.enumerate().fold(0, |all, (c, part)| {
        let one: u64 = part
            .par_chunks(1 << 14)
            .enumerate()
            .map(|(i, chunk)| {
                let seed = mix(0xcbf2_9ce4_8422_2325, i as u64);
                chunk.iter().fold(seed, |h, v| mix(h, v.to_bits().into()))
            })
            .reduce(|| 0, u64::wrapping_add);
        mix(mix(all, c as u64), one)
    })
}

/// The second read on the card that folded the first, whose sums its first
/// accumulator holds. It finishes on the processor.
pub(super) struct OnCard<'a> {
    #[cfg_attr(not(feature = "gpu"), allow(dead_code))]
    device: &'a mut FinishDevice,
    #[cfg_attr(not(feature = "gpu"), allow(dead_code))]
    merge: &'a mut BandMerge,
    again: PitRead,
}

#[cfg(feature = "gpu")]
impl<'a> OnCard<'a> {
    /// `merge` counted the first read's planes and `plan` is its finish.
    pub(super) fn begin(
        device: &'a mut FinishDevice,
        merge: &'a mut BandMerge,
        plan: &FinishPlan,
        mode: PitMode,
        noise: SiteNoise,
    ) -> Result<Self> {
        device.select_accumulator(0);
        let first = device.first_read(plan).map_err(anyhow::Error::msg)?;
        let again = PitRead::from_executor(merge, plan, mode, noise, first);
        let begun = device.begin_second_read(again.for_executor());
        begun.map_err(anyhow::Error::msg)?;
        Ok(Self {
            device,
            merge,
            again,
        })
    }

    /// One plane the processor prepared.
    pub(super) fn add(&mut self, prep: &FramePrep) {
        let beta = (!prep.beta.is_empty()).then_some(prep.beta.as_slice());
        let planes = slices(&prep.planes);
        self.device.add_frame(self.merge, &planes, &prep.var, beta);
    }

    /// Every plane is in: the read, as the processor would hold it now.
    pub(super) fn end(mut self) -> Result<PitRead> {
        let (sums, times) = self.device.end_second_read().map_err(anyhow::Error::msg)?;
        self.again.take_sums(sums, times);
        Ok(self.again)
    }
}

#[cfg(not(feature = "gpu"))]
impl<'a> OnCard<'a> {
    pub(super) fn begin(
        device: &'a mut FinishDevice,
        _: &'a mut BandMerge,
        _: &FinishPlan,
        _: PitMode,
        _: SiteNoise,
    ) -> Result<Self> {
        match *device {}
    }

    pub(super) fn add(&mut self, _: &FramePrep) {
        match *self.device {}
    }

    pub(super) fn end(self) -> Result<PitRead> {
        match *self.device {}
    }
}

/// What a plane is prepared from: the first read's own inputs.
pub(super) struct Shots<'a, S: PyramidFrameSource> {
    pub source: &'a S,
    pub paths: &'a [PathBuf],
    pub domain: PyramidDomain,
    pub cfg: MergeConfig,
    pub levels: Levels,
    pub noise: &'a NoiseModel,
    pub warps: Option<&'a WarpMap>,
    pub defect: Option<(&'a crate::stack::DefectPlan, &'a crate::stack::DefectTally)>,
}

impl<S: PyramidFrameSource> Shots<'_, S> {
    fn prepare(&self, slots: &mut [FramePrep], planes: &[(usize, u64)]) -> Result<()> {
        let each = slots.par_iter_mut().zip(planes);
        each.try_for_each(|(slot, (index, _))| {
            slot.prepare_planes(
                self.domain,
                self.source,
                *index,
                self.levels,
                self.noise,
                self.warps,
                self.defect,
                None,
            )
        })
    }

    /// Read the stack a second time, `slots` planes in work at once, and finish
    /// the picture. `merge` holds the whole first read; it is let go before the
    /// first shot is read, for the two do not fit beside each other.
    pub(super) fn read_again(
        &self,
        merge: BandMerge,
        plan: &FinishPlan,
        seen: Seen,
        slots: usize,
        pool: &rayon::ThreadPool,
    ) -> Result<Mended> {
        let started = Instant::now();
        let Seen {
            planes: seen,
            noise,
            ..
        } = seen;
        let noise = noise.context("the second read needs the processor's own first")?;
        let mut again = PitRead::new(merge, plan, PitMode::Form, noise);
        eprintln!(
            "second read     : {} planes once more ({PITS_ENV}=two-reads, an experiment); {:.2} GB \
             held beside the planes in work, the first read's sums are let go. {:.1} % of the \
             darkest and brightest places have the noise of one plain exposure",
            seen.len(),
            again.held_bytes() as f64 / 1e9,
            100.0 * again.plain().0
        );
        // Two sets of slots: one is folded while the next planes are prepared.
        let half = (slots / 2).max(1);
        let mut slots: Vec<FramePrep> = (0..2 * half)
            .map(|_| FramePrep::new(self.domain, self.cfg))
            .collect();
        let decoders = decode_ahead::decoders(false);
        let window = (4 * half).max(8).max(decoders + 2);
        let order: Vec<usize> = seen.iter().map(|s| s.0).collect();
        self.pass(order, window, decoders, false, |shots| {
            let (mut now, mut next) = slots.split_at_mut(half);
            pool.install(|| {
                let sets: Vec<&[(usize, u64)]> = seen.chunks(half).collect();
                shots.prepare(now, sets.first().copied().unwrap_or_default())?;
                for (s, set) in sets.iter().enumerate() {
                    let fold = || -> Result<()> {
                        for (slot, (index, number)) in now.iter().zip(*set) {
                            let planes = slices(&slot.planes);
                            let path = &self.paths[*index];
                            again.add(first_reads(slot, &planes, *index, *number, path)?);
                        }
                        Ok(())
                    };
                    let following = sets.get(s + 1).copied().unwrap_or_default();
                    let (folded, prepared) = rayon::join(fold, || shots.prepare(next, following));
                    folded?;
                    prepared?;
                    std::mem::swap(&mut now, &mut next);
                }
                Ok(())
            })
        })?;
        drop(slots);
        let all = seen.iter().fold(0u64, |h, s| h.rotate_left(7) ^ s.1);
        Ok(told(again, seen.len(), all, started))
    }

    /// The same on the card, whose first accumulator holds the whole first read.
    /// `reader` prepares each plane as it did for that; `merge` counted its planes.
    #[cfg(feature = "gpu")]
    pub(super) fn read_again_on_card(
        &self,
        (mut reader, mut device): (BandWorker, FinishDevice),
        mut merge: BandMerge,
        plan: &FinishPlan,
        seen: &Seen,
        pool: &rayon::ThreadPool,
    ) -> Result<Mended> {
        let started = Instant::now();
        let first = device.plane_numbers(0).map_err(anyhow::Error::msg)?;
        let on = OnCard::begin(&mut device, &mut merge, plan, PitMode::Form, seen.model)?;
        let mut again = on.again;
        eprintln!(
            "second read     : {} planes once more, on the card ({PITS_ENV}=two-reads, an \
             experiment); the first read's sums make room for it there, and it takes no memory of \
             its own on the card",
            seen.planes.len()
        );
        reader.gpu = Some(device);
        reader.alt = None;
        reader.half = false;
        reader.chunk_acc = 0;
        reader.merge = merge;
        reader.again = true;
        reader.seen = Some(Seen {
            planes: Vec::new(),
            model: seen.model,
            noise: None,
        });
        let decoders = decode_ahead::decoders(true);
        let window = 8.max(decoders + 2);
        let order: Vec<usize> = seen.planes.iter().map(|s| s.0).collect();
        self.pass(order.clone(), window, decoders, true, |shots| {
            pool.install(|| -> Result<()> {
                let mut pending: Option<GpuStarted> = None;
                for index in order {
                    let next =
                        reader.gpu_start(shots.source, index, shots.levels, shots.warps, None)?;
                    if let Some(started) = pending.replace(next) {
                        reader.gpu_finish(started, shots.noise, None)?;
                    }
                }
                if let Some(started) = pending {
                    reader.gpu_finish(started, shots.noise, None)?;
                }
                Ok(())
            })
        })?;
        let mut device = reader.gpu.take().expect("given above");
        let came = reader.seen.take().map_or_else(Vec::new, |s| s.planes);
        // Counted again under the same keys: the render's account does not change.
        collect_fusion_counts(&mut device)?;
        let second = device.plane_numbers(1).map_err(anyhow::Error::msg)?;
        for (at, floor) in seen.planes.iter().enumerate() {
            let index = floor.0;
            if came.get(at) != Some(floor) || first[index] != second[index] {
                return Err(otherwise(index, &self.paths[index]));
            }
        }
        let (sums, times) = device.end_second_read().map_err(anyhow::Error::msg)?;
        drop_later((device, reader));
        again.take_sums(sums, times);
        let all = first.iter().fold(0u64, |h, n| h.rotate_left(7) ^ n);
        Ok(told(again, seen.planes.len(), all, started))
    }

    #[cfg(not(feature = "gpu"))]
    pub(super) fn read_again_on_card(
        &self,
        (_, device): (BandWorker, FinishDevice),
        _: BandMerge,
        _: &FinishPlan,
        _: &Seen,
        _: &rayon::ThreadPool,
    ) -> Result<Mended> {
        match device {}
    }

    /// `body` over the shots of the planes `order`, decoded ahead of it as the first
    /// read had them, and the pass ended as that one ended.
    fn pass(
        &self,
        order: Vec<usize>,
        window: usize,
        decoders: usize,
        serially: bool,
        body: impl FnOnce(&Shots<'_, decode_ahead::DecodeAhead<'_, S>>) -> Result<()>,
    ) -> Result<()> {
        self.source.decode_serially(serially);
        if let Some(map) = self.warps {
            let r = self.domain.rect;
            crate::highlight_fusion::begin_pass(
                self.paths,
                &order,
                (0..self.paths.len())
                    .map(|q| placement_of(map, q))
                    .collect(),
                self.domain.full,
                [r.x, r.y, r.width, r.height],
                colour_carry::active(),
                window,
            );
        }
        let ahead = decode_ahead::DecodeAhead::new(self.source, order, window);
        let shots = Shots {
            source: &ahead,
            paths: self.paths,
            domain: self.domain,
            cfg: self.cfg,
            levels: self.levels,
            noise: self.noise,
            warps: self.warps,
            defect: self.defect,
        };
        strehl_raw::preload::open();
        std::thread::scope(|scope| -> Result<()> {
            for _ in 0..decoders {
                scope.spawn(|| ahead.run_decoder());
            }
            for _ in 0..self.source.prefetchers() {
                scope.spawn(|| ahead.run_prefetcher(decode_ahead::PREFETCH_AHEAD));
            }
            let _end_on_unwind = ahead.end_on_unwind();
            let read = body(&shots);
            // As the first read ends its pass, in the same order.
            ahead.stop();
            crate::highlight_fusion::end_pass();
            strehl_raw::preload::clear();
            read
        })?;
        self.source.decode_serially(false);
        Ok(())
    }
}

/// The second read of `planes` planes, finished, and what the log says of it. `all` is
/// one number of all of theirs.
fn told(again: PitRead, planes: usize, all: u64, started: Instant) -> Mended {
    eprintln!(
        "second read     : all {planes} planes came out as in the first read, every bit \
             ({all:016x}); {:.2} GB held on the processor, {:.1} % of the darkest and brightest \
             places have the noise of one plain exposure",
        again.held_bytes() as f64 / 1e9,
        100.0 * again.plain().0
    );
    let done = again.finish();
    let share = |from: f32| {
        let over = done.mask.iter().filter(|m| **m > from).count();
        100.0 * over as f64 / done.mask.len() as f64
    };
    eprintln!(
        "second read     : the fine sizes are the second read's at {:.2} % of the sites, wholly \
             at {:.2} % ({:.1} s, not a timing). The lines about averaging, and the noise that the \
             restoration measures on half-stacks, tell of the first read",
        share(0.0),
        share(0.99),
        started.elapsed().as_secs_f64()
    );
    let [now, today] = done.written_by_clamp();
    eprintln!(
        "second read     : where it acts, {:.1} % of the picture is still written by the last \
             clamp (today {:.1} %): the sum lies far under the least of all planes, and such a \
             place stays flat",
        100.0 * now,
        100.0 * today
    );
    done
}

/// The mask beside the master, or beside the picture where no master is asked for:
/// 0 where today's fine sizes stand, 65535 where the second read's do, a sample a
/// site of the merge's grid. Beside it, in figures, how much of the picture the form
/// is, and how much of that the last clamp still writes.
pub(super) fn write_mask(
    opts: &MergeOptions,
    out: &Path,
    mended: &strehl_core::pyramid::Mended,
    w: usize,
) -> Result<()> {
    let mask = &mended.mask;
    let beside = opts.linear_master.as_deref().unwrap_or(out);
    let to = beside.with_extension("pits-mask.tiff");
    let grey: Vec<u16> = mask
        .iter()
        .map(|m| (m.clamp(0.0, 1.0) * 65535.0).round() as u16)
        .collect();
    if let Some(folder) = to.parent() {
        std::fs::create_dir_all(folder).ok();
    }
    image_out::write_gray16(&to, w as u32, (mask.len() / w) as u32, &grey)?;
    let share = |from: f32| {
        let over = mask.iter().filter(|m| **m > from).count();
        over as f64 / mask.len() as f64
    };
    let [now, today] = mended.written_by_clamp();
    let figures = serde_json::json!({
        "acts": share(0.0),
        "acts_wholly": share(0.99),
        "written_by_clamp": now,
        "written_by_clamp_today": today,
    });
    std::fs::write(beside.with_extension("pits.json"), format!("{figures}\n"))?;
    eprintln!("second read     : its mask is {}", to.display());
    Ok(())
}

/// The short exposures of the plane whose first shot is `path` that are not there
/// (any more), by name.
fn short_gone(path: &Path) -> Vec<String> {
    let Some(short) = crate::highlight_fusion::companion_of(path) else {
        return Vec::new();
    };
    let rungs = short.rungs.iter().flat_map(|r| &r.paths);
    crate::highlight_fusion::not_there(short.paths.iter().chain(rungs))
}

/// `slot` as the second read takes it, when it is what the first read folded.
/// `path` is the plane's first shot.
pub(super) fn first_reads<'a>(
    slot: &'a FramePrep,
    planes: &'a [&'a [f32]],
    index: usize,
    first: u64,
    path: &Path,
) -> Result<PlaneIn<'a>> {
    let plane = plane_in(slot, planes);
    if slot.accepted && number(plane) == first {
        return Ok(plane);
    }
    Err(otherwise(index, path))
}

/// Plane `index`, whose first shot is `path`, is not what the first read folded.
fn otherwise(index: usize, path: &Path) -> anyhow::Error {
    let gone = short_gone(path);
    if gone.is_empty() {
        return anyhow::anyhow!(
            "{PITS_ENV}=two-reads: plane {index} came out otherwise when it was read again, so the \
             two reads do not belong together. Nothing is written"
        );
    }
    anyhow::anyhow!(
        "{PITS_ENV}=two-reads: a short exposure of plane {index} is missing now ({}), and the first \
         read had it, so the two reads do not belong together. Nothing is written",
        gone.join(", ")
    )
}
