//! `STREHL_PYRAMID_PITS=two-reads` in a whole render, on the processor: the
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
    Mended, PitRead, PlaneIn, SITE_LIFT_PLANES, pits_default, site_lift_default,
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

/// Before a `strehl stack` reads a shot: the card does not have the second read.
pub(crate) fn preflight_card() -> Result<()> {
    match pits_default().then(gpu_fold_requested).transpose()? {
        None | Some(GpuFoldRequest::Off) => Ok(()),
        Some(_) => anyhow::bail!(
            "{PITS_ENV}=two-reads is not possible here: only the processor's fold has it so far. \
             Set {GPU_FOLD_ENV}=off beside it"
        ),
    }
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
    PitRead::refusal(cfg, planes, site_lift_default())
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
    planes: Vec<(usize, u64)>,
    /// The noise of the darkest and the brightest plane at each site.
    noise: Extremes,
}

impl Seen {
    /// `noise` is the model the merge is given.
    pub(super) fn new(sites: usize, noise: &NoiseModel) -> Self {
        Self {
            planes: Vec::new(),
            noise: Extremes::new(sites, SiteNoise::of(noise)),
        }
    }

    pub(super) fn note(&mut self, index: usize, plane: PlaneIn) {
        self.planes.push((index, number(plane)));
        self.noise.see(plane.luma, plane.variance);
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
        } = seen;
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
            let (mut now, mut next) = slots.split_at_mut(half);
            let read = pool.install(|| {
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
            });
            // As the first read ends its pass, in the same order.
            ahead.stop();
            crate::highlight_fusion::end_pass();
            strehl_raw::preload::clear();
            read
        })?;
        drop(slots);
        let all = seen.iter().fold(0u64, |h, s| h.rotate_left(7) ^ s.1);
        eprintln!(
            "second read     : all {} planes came out as in the first read, every bit ({all:016x})",
            seen.len()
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
        Ok(done)
    }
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
    let gone = short.paths.iter().chain(rungs).filter(|p| !p.is_file());
    gone.map(|p| {
        p.file_name()
            .unwrap_or_default()
            .to_string_lossy()
            .into_owned()
    })
    .collect()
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
    let gone = short_gone(path);
    ensure!(
        gone.is_empty(),
        "{PITS_ENV}=two-reads: a short exposure of plane {index} is missing now ({}), and the first \
         read had it, so the two reads do not belong together. Nothing is written",
        gone.join(", ")
    );
    anyhow::bail!(
        "{PITS_ENV}=two-reads: plane {index} came out otherwise when it was read again, so the two \
         reads do not belong together. Nothing is written"
    )
}
