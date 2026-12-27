//! A kept window carried to the finished picture (`strehl window --finish`).
//!
//! After the fold a whole render adds the glint layer, restores the lens's blur and
//! writes the linear master. All of it reads near a pixel only, but for a few numbers
//! that belong to the whole picture or to the shot: [`Record`]. A render that fills a
//! window writes them beside it once its master is written, and one that restored
//! writes them beside its linear master too ([`leave`]); this module hands them to the
//! same functions, over the window's planes and light. `restore-from.rs` hands the
//! restoration among them to another render.
//!
//! The tone, the gamut's knee and the ground key are measured on the whole picture.
//! They touch the photograph of 16 bits and never the master, and are not carried.
use super::*;
use crate::merge_cmd::optical_restore::Outcome;

/// The record of the render that filled the window, and its SHA-256.
const FILE: &str = "finish.json";
const LIST: &str = "finish.sha256";
/// Merge samples from the window's border to where a finished sample is the whole
/// render's, given that render's merge. Folded anew it is [`BORDER`]. See
/// `experiments/agent-toolbox-build/s1/window-finish.md`.
pub(super) const HALO: usize = 128;

/// Switches that act after the fold and that a window can be finished under.
pub(super) const AFTER: [&str; 18] = [
    glint_layer::ENV,
    glint_layer::RING_ENV,
    glint_layer::RIM_ENV,
    glint_layer::SPARE_ENV,
    glint_layer::BRIGHT_ENV,
    glint_layer::CONSERVE_ENV,
    glint_layer::CORE_ENV,
    glint_layer::CORE_TEST_ENV,
    glint_layer::POWER_ENV,
    glint_layer::RADIUS_ENV,
    glint_layer::RESTORE_ENV,
    glint_layer::RING_SIGMA_ENV,
    glint_layer::SPLIT_CAP_ENV,
    optical_restore::GLINTS_ENV,
    optical_restore::GLINTS_CAP_ENV,
    optical_restore::NOISE_GATE_ENV,
    optical_restore::NOISE_GATE_SIGMA_ENV,
    restore_from::ENV,
];
/// Switches of the restoration's measurement: only with `--alone`, for with a
/// record the measurement is done.
pub(super) const MEASURES: [&str; 5] = [
    optical_restore::DETAIL_ENV,
    optical_restore::CUTOFF_ENV,
    optical_restore::SIGMA_ENV,
    optical_restore::CLIP_ENV,
    optical_restore::TILES_ENV,
];

// ---- what a render leaves behind -------------------------------------------

/// The window that this pass filled, or found: its folder and key.
static FILLED: Mutex<Option<(PathBuf, String)>> = Mutex::new(None);

/// This pass keeps the window `kept`.
pub(super) fn filled(kept: &Path, key: &str) {
    *locked(&FILLED) = Some((kept.to_owned(), key.to_owned()));
}

pub(super) fn forget() {
    *locked(&FILLED) = None;
    *locked(&SUBJECT) = None;
}

/// The subject's level that the glint layer measured on the picture, or the one
/// that a record hands it.
static SUBJECT: Mutex<Option<f32>> = Mutex::new(None);
static HANDED: Mutex<Option<f32>> = Mutex::new(None);

pub(in crate::merge_cmd) fn note_subject(level: f32) {
    *locked(&SUBJECT) = Some(level);
}

pub(in crate::merge_cmd) fn handed_subject() -> Option<f32> {
    *locked(&HANDED)
}

/// What a render knows as it writes its master.
pub(in crate::merge_cmd) struct Shot<'a> {
    pub wb: Option<[f32; 3]>,
    pub matrix: Option<&'a ([[f32; 3]; 3], String)>,
    pub exposure: Exposure,
    pub space: image_out::OutputSpace,
    /// Something between the fold and the master that a window does not repeat.
    pub beyond: Option<&'static str>,
    pub noise: &'a NoiseModel,
    /// The folder of the shots, and the linear master if one was written.
    pub stack: &'a Path,
    pub master: Option<&'a Path>,
}

/// The master is written: leave beside the window what it cannot know by itself, and
/// beside the master the restoration that it holds, if it was restored.
pub(in crate::merge_cmd) fn leave(shot: &Shot) {
    let restoration = optical_restore::take_outcome();
    let subject = locked(&SUBJECT).take();
    let filled = locked(&FILLED).take();
    let restored = matches!(restoration, Outcome::Kernels(_));
    let beside = shot.master.and_then(restore_from::beside);
    if let Some(file) = beside.as_deref().filter(|f| !restored && f.is_file()) {
        forget_old(file);
    }
    let beside = beside.filter(|_| restored);
    if filled.is_none() && beside.is_none() {
        return;
    }
    let stops = match (shot.exposure, shot.space) {
        (Exposure::None, _) | (Exposure::Auto, image_out::OutputSpace::Srgb) => Some(0.0),
        (Exposure::Stops(s), _) => Some(s),
        (Exposure::Auto, _) => None,
    };
    let beyond = shot.beyond.or(stops.is_none().then_some("--auto-exposure"));
    // Read before the shots were; its words say whose the kernels are.
    let taken = restore_from::taken().ok().flatten();
    let taken = taken.map_or(String::new(), |t| {
        format!(
            ", with the restoration of another ({}, sha256 {})",
            t.from, t.sha
        )
    });
    let mut record = Record {
        key: None,
        files: crate::recipe_run::identity(shot.stack).ok(),
        build: crate::pixel_shift_cmd::build_identity().map(str::to_owned),
        from: format!("the render that wrote the master beside this file{taken}"),
        beyond: beyond.map(str::to_owned),
        gains: shot.wb,
        matrix: shot.matrix.cloned(),
        stops: stops.unwrap_or(0.0),
        ceiling: crate::highlight_fusion::ceiling_factor(),
        ceilings: crate::highlight_fusion::fused_ceilings(),
        noise: Some(optical_restore::noise_of(shot.noise)),
        subject,
        restoration,
    };
    // The master is whole by now: a full disk here must not make a failed render of it.
    if let Some(file) = beside {
        match record.write_beside(&file) {
            Ok(()) => eprintln!(
                "optical restore : written down beside the master, {}, for {} and `strehl window \
                 --measured`",
                file.display(),
                restore_from::ENV
            ),
            Err(why) => eprintln!("WARNING         : the restoration is not kept: {why:#}"),
        }
    }
    let Some((kept, key)) = filled else {
        return;
    };
    record.key = Some(key);
    record.from = format!("the render that filled this window{taken}");
    match record.write(&kept) {
        Ok(()) => {
            eprintln!("kept window     : its {FILE} is written, for `strehl window --finish`");
        }
        Err(why) => eprintln!(
            "WARNING         : the kept window has no {FILE}, so it cannot be finished with this \
             render's numbers: {why:#}"
        ),
    }
}

/// The record of the master that lay under this name before is not this one's.
fn forget_old(file: &Path) {
    if Record::read(file, None).is_ok() && std::fs::remove_file(file).is_ok() {
        eprintln!(
            "optical restore : took away {}, which was of the master before this one",
            file.display()
        );
    }
}

/// The restoration in a record, whose it is in words, the stack that it was measured
/// on, and the file's SHA-256.
pub(in crate::merge_cmd) fn restoration_of(
    file: &Path,
) -> Result<(Outcome, String, Option<String>, String)> {
    let text = std::fs::read(file).with_context(|| file.display().to_string())?;
    let record = Record::parse(&text, file)?;
    Ok((record.restoration, record.from, record.files, sha256(&text)))
}

/// The numbers of the whole picture and of the shot that finishing needs.
///
/// A record made by hand may say `null`, but may not leave out what would change the
/// answer in silence: those fields are read by `Option::deserialize`.
#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
struct Record {
    /// The window whose render measured this; `None` for numbers from elsewhere.
    key: Option<String>,
    /// The stack that it was measured on (`recipe_run::identity`); a record of an
    /// older build does not say.
    #[serde(default)]
    files: Option<String>,
    build: Option<String>,
    /// Where the numbers come from, in words.
    from: String,
    /// What the render did besides, that a window cannot repeat.
    #[serde(deserialize_with = "Option::deserialize")]
    beyond: Option<String>,
    /// White balance, and the camera's matrix with where it was found.
    #[serde(deserialize_with = "Option::deserialize")]
    gains: Option<[f32; 3]>,
    #[serde(deserialize_with = "Option::deserialize")]
    matrix: Option<([[f32; 3]; 3], String)>,
    stops: f32,
    /// Where the shorter exposures clip, over the base's full scale.
    #[serde(deserialize_with = "Option::deserialize")]
    ceiling: Option<f32>,
    ceilings: Vec<f32>,
    /// By colour, steps an electron and read noise in steps.
    noise: Option<[(f32, f32); 3]>,
    /// The subject's level in the glint layer; `None` where the render had no layer.
    #[serde(deserialize_with = "Option::deserialize")]
    subject: Option<f32>,
    /// The restoration's kernels for red, green and blue, or that it did not run.
    restoration: Outcome,
}

impl Record {
    fn write(&self, dir: &Path) -> Result<()> {
        let text = serde_json::to_vec_pretty(self)?;
        std::fs::write(dir.join(LIST), sha256(&text))?;
        std::fs::write(dir.join(FILE), text).with_context(|| format!("writing {FILE}"))
    }

    /// The same text as one file, beside a master.
    fn write_beside(&self, file: &Path) -> Result<()> {
        let text = serde_json::to_vec_pretty(self)?;
        std::fs::write(file, text).with_context(|| format!("writing {}", file.display()))
    }

    fn read(path: &Path, sha: Option<&Path>) -> Result<Self> {
        let text = std::fs::read(path).with_context(|| path.display().to_string())?;
        if let Some(sha) = sha {
            let kept_as = std::fs::read_to_string(sha).unwrap_or_default();
            ensure!(
                kept_as.trim() == sha256(&text),
                "{} is not as the render wrote it. {AGAIN}",
                path.display()
            );
        }
        Self::parse(&text, path)
    }

    fn parse(text: &[u8], path: &Path) -> Result<Self> {
        let record: Self = serde_json::from_slice(text)
            .with_context(|| format!("{} is not a finishing record", path.display()))?;
        let kernels = match &record.restoration {
            Outcome::Kernels(set) => set.0.as_slice(),
            _ => &[],
        };
        for k in kernels {
            let side = 2 * k.radius + 1;
            ensure!(
                k.taps.len() == side * side && k.taps.iter().all(|t| t.is_finite()),
                "{}: a kernel of radius {} has {} numbers",
                path.display(),
                k.radius,
                k.taps.len()
            );
        }
        Ok(record)
    }
}

// ---- finishing a window ----------------------------------------------------

/// What `--finish` was asked, read before the fold.
pub(super) struct Asked {
    record: Record,
    /// The word for the result's own record: where the measurement comes from.
    measured: &'static str,
    alone: bool,
    /// Merge samples from a cut edge to where the finish is true.
    true_from: usize,
}

impl Asked {
    pub fn read(args: &WindowArgs, head: &Value) -> Result<Self> {
        ensure!(
            args.leave_out.is_none(),
            "--leave-out is a check of the fold alone"
        );
        let own = args.kept.join(FILE);
        let (mut record, measured) = match &args.measured {
            Some(file) => (Record::read(file, None)?, "a file handed in"),
            None => {
                ensure!(
                    own.is_file(),
                    "{} holds no {FILE}: it was filled by a build that did not write one, or its \
                     render never came to its master. Fill it again, or hand in the numbers of the \
                     whole picture with --measured FILE",
                    args.kept.display()
                );
                let record = Record::read(&own, Some(&args.kept.join(LIST)))?;
                ensure!(
                    record.key.as_deref() == head["key"].as_str(),
                    "{} belongs to another window",
                    own.display()
                );
                (record, "the render that filled the window")
            }
        };
        if let Some(what) = &record.beyond {
            bail!("the render also did what a window cannot repeat: {what}");
        }
        let measured = match restore_from::taken()? {
            None => measured,
            Some(taken) => {
                ensure!(
                    !args.alone,
                    "{} takes a restoration, and --alone measures one: leave one of the two out",
                    restore_from::ENV
                );
                match record.files.as_deref() {
                    Some(here) => {
                        restore_from::ensure_same_stack(taken.files.as_deref(), here)?;
                    }
                    None => eprintln!(
                        "NOTE            : this window's record does not say which stack it is of, so \
                         nothing here can tell whether the restoration that {} names is of the same",
                        restore_from::ENV
                    ),
                }
                record.from = format!(
                    "{}, with the restoration of another ({}, sha256 {})",
                    record.from, taken.from, taken.sha
                );
                record.restoration = Outcome::Kernels(taken.kernels);
                if args.measured.is_some() {
                    "a file handed in, and the restoration another one"
                } else {
                    "the render that filled the window, but for the restoration, from a file handed in"
                }
            }
        };
        // Not ignored in silence: a render without the layer leaves no level for it.
        let layer = AFTER[..12].iter().any(|n| std::env::var_os(n).is_some());
        ensure!(
            !layer || args.alone || record.subject.is_some(),
            "{measured} had no glint layer, so its record lacks the subject's level and the \
             layer's switches have nothing to act on"
        );
        if args.alone {
            ensure!(
                args.light.is_none(),
                "--alone needs the fold's half-stacks, and --light brings none: measure on the \
                 fold first, and hand the {FILE} it writes to --measured"
            );
            ensure!(
                head["halves"] == json!(true),
                "--alone needs half-stacks, and this window's render folded without them"
            );
        }
        Ok(Self {
            measured: if args.alone {
                "this window alone"
            } else {
                measured
            },
            record,
            alone: args.alone,
            // A merge folded anew lacks also what glows from beyond the cut: the fold's own edge.
            true_from: if args.light.is_some() { HALO } else { BORDER },
        })
    }

    pub fn alone(&self) -> bool {
        self.alone
    }
}

/// Hands the whole picture's numbers over for one finish, and takes them back.
struct Hand;

impl Drop for Hand {
    fn drop(&mut self) {
        *locked(&HANDED) = None;
        crate::highlight_fusion::hand_ceilings(None);
        forget();
    }
}

impl Kept {
    /// The whole render's own steps from its fold to its linear master, over this
    /// window: `light` is the merged planes. Writes `finished-{name}.tiff`.
    pub(super) fn finish(
        &mut self,
        asked: &Asked,
        light: &[Vec<f32>],
        halves: Option<[Vec<Vec<f32>>; 2]>,
        levels: Levels,
        dir: &Path,
        name: &str,
    ) -> Result<Value> {
        let started = Instant::now();
        let g = self.geometry();
        let r = &asked.record;
        let domain = PyramidDomain::whole(g);
        let noise = match (r.noise, &self.model) {
            (Some(noise), _) => noise,
            (None, Some(model)) => optical_restore::noise_of(model),
            (None, None) => bail!(
                "the record does not hold the noise of the camera: name it, as in --camera \
                 ILCE-7CR:100"
            ),
        };
        let _hand = Hand;
        crate::highlight_fusion::hand_ceilings(Some((r.ceiling, r.ceilings.clone())));
        // What the finish measures itself is noted as a render's is.
        filled(dir, "");
        let layer = asked.alone || r.subject.is_some();
        if !asked.alone {
            *locked(&HANDED) = r.subject;
        }
        // Switched on also where the render had it off: the depth energies that the
        // layer's weights are made of are measured only beside it.
        let restores = asked.alone || !matches!(r.restoration, Outcome::Off);
        let given = (!asked.alone).then(|| r.restoration.clone());
        let restoration = optical_restore::activate_for_window(noise, given);
        // The layer's sums and the depth measurement, as the fold takes them from
        // each plane, in the fold's order.
        let frames = 1 + self.frames.last().map_or(0, |f| f.index);
        let mut prep = self.prep();
        {
            let tap = depth_guide::begin_tap(frames, domain, None, false, false)?;
            ensure!(tap.is_some(), "the depth measurement did not start");
            let _layer = if layer {
                glint_layer::begin(g.width, g.height, self.planes, false)?
            } else {
                None
            };
            for f in 0..self.frames.len() {
                self.read(f, &mut prep)?;
                let index = self.frames[f].index;
                depth_guide::record(index, &prep.luma);
                glint_layer_add(index, &prep.planes, &prep.var, None);
            }
            if asked.alone {
                depth_guide::finish_tap()?;
            }
            glint_layer::prepare(light, g.width, g.height)?;
        }
        if asked.alone {
            let [even, odd] = halves.context("the fold kept no half-stacks")?;
            optical_restore::stash_halves(even, odd);
            optical_restore::refuse_hot_tiles(light, levels.range())?;
            for (index, _) in optical_restore::reference_windows() {
                let f = self.frames.iter().position(|f| f.index == index);
                self.read(
                    f.context("a tile names a plane that is not kept")?,
                    &mut prep,
                )?;
                optical_restore::observe(index, &prep.planes);
            }
        }
        drop(prep);
        let restoration = restores.then_some(restoration);
        let master = dir.join(format!("finished-{name}.tiff"));
        let photograph = dir.join(format!("finished-{name}.photograph.tiff"));
        write_merged_observed(
            Merged::Bands {
                domain,
                planes: light,
            },
            levels,
            r.gains,
            r.matrix.as_ref(),
            image_out::OutputSpace::Srgb,
            true,
            if r.stops == 0.0 {
                Exposure::None
            } else {
                Exposure::Stops(r.stops)
            },
            None,
            &photograph,
            None,
            Some(&master),
            None,
        )?;
        drop(restoration);
        // Its tone was measured on the window, so it is no part of any photograph.
        std::fs::remove_file(&photograph)?;
        let measured = Record {
            key: None,
            build: crate::pixel_shift_cmd::build_identity().map(str::to_owned),
            from: asked.measured.into(),
            subject: locked(&SUBJECT).take().or(r.subject),
            restoration: optical_restore::take_outcome(),
            noise: Some(noise),
            ..r.clone()
        };
        let radii = match &measured.restoration {
            Outcome::Kernels(k) => Some(k.0.iter().map(|k| k.radius).collect::<Vec<_>>()),
            _ => None,
        };
        let said = json!({
            "file": master.file_name().and_then(|n| n.to_str()),
            "measured": asked.measured,
            "measured_from": r.from,
            "measured_by": r.build,
            "subject": measured.subject,
            "layer": layer && glint_layer::settings()?.is_some(),
            "restored": radii.is_some(),
            "kernel_radii": radii,
            "true_from_border": 2 * asked.true_from,
            "left_out": 2 * HALO,
            "seconds": started.elapsed().as_secs_f64(),
        });
        if asked.alone {
            measured.write(dir)?;
        }
        Ok(said)
    }
}

/// An array handed in as the merged planes: `planes * height * width` numbers of 32
/// bits, in the order of `light-*.f32`.
pub(super) fn light_of(path: &Path, kept: &Kept) -> Result<Vec<Vec<f32>>> {
    let bytes = std::fs::read(path).with_context(|| format!("--light {}", path.display()))?;
    let g = kept.geometry();
    let n = g.pixels();
    ensure!(
        bytes.len() == 4 * n * kept.planes,
        "--light {}: {} bytes, and {} planes of {} x {} are {}",
        path.display(),
        bytes.len(),
        kept.planes,
        g.width,
        g.height,
        4 * n * kept.planes
    );
    let planes: Vec<Vec<f32>> = bytes
        .par_chunks_exact(4 * n)
        .map(|p| {
            let (values, _) = p.as_chunks::<4>();
            values.iter().map(|b| f32::from_le_bytes(*b)).collect()
        })
        .collect();
    ensure!(
        planes.par_iter().flatten().all(|v| v.is_finite()),
        "--light {}: it holds a value that is no number",
        path.display()
    );
    Ok(planes)
}
