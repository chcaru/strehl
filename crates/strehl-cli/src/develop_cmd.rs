use anyhow::{Context, Result, ensure};
use clap::{Args, ValueEnum};
use std::{
    path::{Path, PathBuf},
    sync::atomic::AtomicBool,
};
use strehl_edit::{
    DevelopmentRecipe, ExportDateTime, ExportExtras, ExportFormat, ExportMetadata, ExportSettings,
    ImagePreset, OutputColorSpace, OutputSharpening, Resize, ResizeFilter, export_image_with,
    history::history_files_path, import_xmp, load_tiff, seed_ground_key,
};

#[derive(Debug, Clone, Copy, ValueEnum)]
pub enum ExportGamut {
    Srgb,
    DisplayP3,
    Rec2020,
}

#[derive(Debug, Args)]
pub struct DevelopArgs {
    /// Strehl RGB32-float master, or an existing sRGB TIFF for SDR edits.
    pub input: PathBuf,
    #[arg(short, long)]
    pub out: PathBuf,
    /// Versioned JSON development recipe.
    #[arg(long)]
    pub recipe: Option<PathBuf>,
    /// 10-bit PQ HDR AVIF from a linear master. Other formats are SDR.
    #[arg(long)]
    pub hdr: bool,
    /// Output RGB primaries. Default: Rec.2020 for HDR, sRGB for SDR.
    #[arg(long, value_enum)]
    pub color_space: Option<ExportGamut>,
    /// AVIF/JPEG quality, 1..100. Highest supported quality remains lossy.
    #[arg(long, value_parser = clap::value_parser!(u8).range(1..=100))]
    pub quality: Option<u8>,
    /// AVIF encoder speed, 0..10. Higher is faster and can change coding quality.
    #[arg(long, value_parser = clap::value_parser!(u8).range(0..=10))]
    pub speed: Option<u8>,
    /// One AVIF for SDR and HDR screens: the SDR rendition (sRGB) with an
    /// ISO 21496-1 gain map to the HDR rendition. Implies --hdr. Refused
    /// with STREHL_GAIN_MAP=off (lane d6-gainmap; on by default).
    #[arg(long)]
    pub gain_map: bool,
    /// Relief (finish.md D4; lane relief): 0 (off, the default) to 1.25; 1
    /// is the look the owner was shown. A recipe file never holds it.
    #[arg(long, conflicts_with = "side_files")]
    pub relief: Option<f32>,

    // The export's own steps (hunt log Q53). Unused, the command's output is
    // the bytes it wrote before them.
    /// The desktop's `export-presets.json`: take the export settings from the
    /// image preset named by `--preset`, as the desktop's Export batch does.
    #[arg(long, requires = "preset", conflicts_with_all = ["hdr", "color_space", "quality", "speed", "gain_map"])]
    pub export_presets: Option<PathBuf>,
    /// The preset's name in `--export-presets` (for example `Web` or `HDR`).
    #[arg(long, requires = "export_presets")]
    pub preset: Option<String>,
    /// Fit within this long edge, in linear light (never enlarges). With a
    /// preset, replaces its resize.
    #[arg(long, value_parser = clap::value_parser!(u32).range(16..=65_535))]
    pub long_edge: Option<u32>,
    /// The resize filter. Needs a resize (`--long-edge` or the preset's).
    #[arg(long, value_enum)]
    pub resize_filter: Option<CliResizeFilter>,
    /// Output sharpening after any resize: the amount, 0..2. Any sharpening
    /// option turns sharpening on; unset values are the preset's or the
    /// desktop's defaults.
    #[arg(long)]
    pub sharpen_amount: Option<f32>,
    /// Output sharpening: the Gaussian sigma in output pixels, 0.3..4.
    #[arg(long)]
    pub sharpen_radius: Option<f32>,
    /// Output sharpening: the coring threshold in coded units, 0..0.25.
    #[arg(long)]
    pub sharpen_threshold: Option<f32>,
    /// The Artist tag. With a preset, written only when the preset's
    /// "Copyright and description" is on, as the desktop does.
    #[arg(long)]
    pub artist: Option<String>,
    /// The Copyright tag (as `--artist`).
    #[arg(long)]
    pub copyright: Option<String>,
    /// The description (as `--artist`, under the preset's description switch).
    #[arg(long)]
    pub description: Option<String>,
    /// The file's DateTime, `YYYY-MM-DDTHH:MM:SS` local civil time. The
    /// desktop writes the time of its export; without this option the
    /// command line writes no date.
    #[arg(long, value_parser = parse_date_time)]
    pub date_time: Option<[u16; 6]>,
    /// The zone offset of `--date-time` in minutes east of UTC.
    #[arg(
        long,
        default_value_t = 0,
        requires = "date_time",
        allow_hyphen_values = true
    )]
    pub utc_offset_minutes: i16,
    /// The subject's scale, micrometres per master pixel, for a preset's
    /// burnt-in scale bar.
    #[arg(long)]
    pub um_per_px: Option<f64>,
    /// Seed the ground key as the desktop's Develop does when it opens the
    /// photograph (`strehl_edit::seed_ground_key`): only when the recipe has
    /// no backdrop and its seeded key was not removed.
    #[arg(long)]
    pub seed_ground_key: bool,
    /// Measure the seeded key on the largest ground region only (the
    /// desktop's "ground pockets" switch off); the default is robust.
    #[arg(long, requires = "seed_ground_key")]
    pub ground_largest_only: bool,
    /// Read the dust dots', Relief's, the plate's and the key areas' files beside
    /// `--recipe`, as the desktop does on opening; any such file that cannot be read stops.
    /// Without this option or `--without-side-files`, the command stops when
    /// such a file exists (`--relief` counts as a choice about Relief's).
    #[arg(long, requires = "recipe")]
    pub side_files: bool,
    /// The folder with the pixels of the settings' layers (settings number 2):
    /// `<photo>.strehl-history`. Without it they are looked for beside `--recipe`
    /// and beside the input. A layer that is not found, or was changed, stops.
    #[arg(long, requires = "recipe")]
    pub layers: Option<PathBuf>,
    /// Leave out the dots', Relief's, the plate's and the key areas' files beside
    /// `--recipe` on purpose: the picture is then not the one Develop shows.
    #[arg(long, requires = "recipe", conflicts_with = "side_files")]
    pub without_side_files: bool,
}

/// What the command does not follow from the desktop (the review of
/// 2026-12-20), shown at the end of `strehl develop --help`.
pub const LIMITS: &str = "\
Not followed from the desktop:
  - one-file gain-map marks (export-presets.gain-map.json) are not read; a
    preset gives its plain file, and a \"gain_map\" field written into the
    presets file is ignored, as the desktop ignores it;
  - a coverage mask beside the photograph is ignored (the desktop refuses
    AVIF and writes alpha into PNG and TIFF);
  - without an edits file the desktop uses the master's baked recipe; this
    command uses the default recipe, and pending depth repairs are not baked;
  - the zone of --date-time defaults to UTC: PNG, TIFF and JPEG carry it in
    XMP CreateDate, where the desktop writes its local zone; give
    --utc-offset-minutes (AVIF carries no zone).";

/// The dots', Relief's, plate's or key areas' file beside `edits` that these
/// options would leave out without a word, as an error naming the way out.
fn refuse_silent_drop(args: &DevelopArgs, edits: &Path) -> Result<()> {
    if args.side_files || args.without_side_files {
        return Ok(());
    }
    let spots = strehl_edit::ground_spots_path(edits);
    let relief = strehl_edit::relief_path(edits);
    let plate = strehl_edit::plate_path(edits);
    let areas = strehl_edit::key_areas_path(edits);
    let left_out: Vec<String> = [
        (spots.exists(), "the dust dots", &spots),
        (relief.exists() && args.relief.is_none(), "Relief", &relief),
        (plate.exists(), "the plate", &plate),
        (areas.exists(), "the key areas", &areas),
    ]
    .into_iter()
    .filter(|(found, ..)| *found)
    .map(|(_, what, path)| format!("{what} ({})", path.display()))
    .collect();
    ensure!(
        left_out.is_empty(),
        "the photograph has a file beside its edits that Develop applies on opening: {}. \
         Give --side-files to apply it as Develop does, or --without-side-files to leave it out \
         on purpose",
        left_out.join(", ")
    );
    Ok(())
}

#[derive(Debug, Clone, Copy, ValueEnum)]
pub enum CliResizeFilter {
    Mitchell,
    Lanczos3,
}

fn parse_date_time(text: &str) -> std::result::Result<[u16; 6], String> {
    let bad = || format!("expected YYYY-MM-DDTHH:MM:SS, got {text:?}");
    let (date, time) = text.split_once(['T', ' ']).ok_or_else(bad)?;
    let mut out = [0u16; 6];
    let parts: Vec<&str> = date.split(['-', ':']).chain(time.split(':')).collect();
    if parts.len() != 6 {
        return Err(bad());
    }
    for (slot, part) in out.iter_mut().zip(parts) {
        *slot = part.parse().map_err(|_| bad())?;
    }
    Ok(out)
}

/// The image preset named `name` in the desktop's export presets file. Only
/// the preset's `output` is read; its `kind` must be `image`.
fn read_preset(path: &Path, name: &str) -> Result<ImagePreset> {
    let file: serde_json::Value =
        serde_json::from_slice(&std::fs::read(path)?).context("reading the export presets")?;
    let presets = file
        .get("presets")
        .and_then(|p| p.as_array())
        .context("the export presets file has no presets")?;
    let found: Vec<&serde_json::Value> = presets
        .iter()
        .filter(|p| p.get("name").and_then(|n| n.as_str()) == Some(name))
        .collect();
    ensure!(
        found.len() == 1,
        "{} presets are named {name:?}",
        found.len()
    );
    let mut output = found[0]
        .get("output")
        .cloned()
        .context("the preset has no output")?;
    let object = output.as_object_mut().context("the preset's output")?;
    ensure!(
        object
            .remove("kind")
            .and_then(|k| k.as_str().map(str::to_owned))
            == Some("image".into()),
        "preset {name:?} does not write an image"
    );
    let mut preset: ImagePreset = serde_json::from_value(output).context("reading the preset")?;
    // The desktop never writes this field and decides it from its marks file
    // alone (`gain-map-marks.rs` `apply_to_presets`), which is not read here.
    if preset.settings.gain_map {
        eprintln!(
            "preset {name:?}: its \"gain_map\" field is ignored, as the desktop ignores it; \
             one-file marks are not read here"
        );
        preset.settings.gain_map = false;
    }
    preset.validate()?;
    Ok(preset)
}

/// The dots', Relief's, plate's and key areas' files beside `edits`, applied as
/// the desktop's Develop applies readable ones on opening.
fn apply_side_files(edits: &Path, frame: [u32; 2], recipe: &mut DevelopmentRecipe) -> Result<()> {
    let spots = strehl_edit::ground_spots_path(edits);
    if spots.exists() {
        let file: strehl_edit::GroundSpotsFile =
            serde_json::from_slice(&std::fs::read(&spots)?).context("reading the dots' file")?;
        file.validate()?;
        ensure!(
            file.ground_spots.iter().all(|s| s.frame == frame),
            "the dots were made on a picture of another size"
        );
        recipe.ground_spots = file.ground_spots;
    }
    recipe.relief = 0.0;
    let relief = strehl_edit::relief_path(edits);
    if relief.exists() {
        let file: strehl_edit::ReliefFile =
            serde_json::from_slice(&std::fs::read(&relief)?).context("reading Relief's file")?;
        file.validate()?;
        recipe.relief = file.relief;
    }
    let plate = strehl_edit::plate_path(edits);
    if plate.exists() {
        let file: strehl_edit::PlateFile =
            serde_json::from_slice(&std::fs::read(&plate)?).context("reading the plate's file")?;
        file.validate()?;
        if let Some(plate) = &file.plate {
            plate.check(frame[0], frame[1])?;
        }
        recipe.plate = file.plate;
    }
    let areas = strehl_edit::key_areas_path(edits);
    if areas.exists() {
        let file: strehl_edit::KeyAreasFile = serde_json::from_slice(&std::fs::read(&areas)?)
            .context("reading the key areas' file")?;
        file.validate()?;
        for (choice, name) in file.give(recipe) {
            eprintln!(
                "warning: {}",
                strehl_edit::lost_key_choice_words(choice, &name)
            );
        }
    }
    Ok(())
}

#[derive(Debug, Args)]
pub struct ImportPresetArgs {
    pub input: PathBuf,
    #[arg(short, long)]
    pub out: PathBuf,
}

pub fn run(args: &DevelopArgs) -> Result<()> {
    ensure!(
        args.input != args.out,
        "development must not overwrite its original master"
    );
    ensure!(
        !args.out.exists(),
        "output already exists; choose a new export filename"
    );
    let mut recipe: DevelopmentRecipe = if let Some(path) = &args.recipe {
        refuse_silent_drop(args, path)?;
        serde_json::from_slice(&std::fs::read(path)?).context("reading development recipe")?
    } else {
        DevelopmentRecipe::default()
    };
    recipe.relief = args.relief.unwrap_or(0.0);
    recipe.validate()?;
    let extension = args
        .out
        .extension()
        .and_then(|x| x.to_str())
        .unwrap_or_default();
    let format = match extension.to_ascii_lowercase().as_str() {
        "avif" => ExportFormat::Avif,
        "tif" | "tiff" => ExportFormat::Tiff,
        "png" => ExportFormat::Png,
        "jpg" | "jpeg" => ExportFormat::Jpeg,
        _ => anyhow::bail!("output extension must be .avif, .tif/.tiff, .png or .jpg/.jpeg"),
    };
    ensure!(
        !args.gain_map || strehl_edit::finish_switches::gain_map_offered(),
        "--gain-map is switched off here ({}=off; lane d6-gainmap)",
        strehl_edit::finish_switches::GAIN_MAP
    );
    let text = |t: &Option<String>| t.clone().unwrap_or_default();
    let mut settings = if let Some(presets) = &args.export_presets {
        let name = args.preset.as_deref().unwrap_or_default();
        let preset = read_preset(presets, name)?;
        ensure!(
            preset.settings.format == format,
            "preset {name:?} writes {:?}; give the output that format's extension",
            preset.settings.format
        );
        preset.resolve(
            &text(&args.artist),
            &text(&args.copyright),
            &text(&args.description),
        )?
    } else {
        let hdr = args.hdr || args.gain_map;
        ExportSettings {
            format,
            hdr,
            gain_map: args.gain_map,
            color_space: match args.color_space {
                Some(ExportGamut::Srgb) => OutputColorSpace::Srgb,
                Some(ExportGamut::DisplayP3) => OutputColorSpace::DisplayP3,
                Some(ExportGamut::Rec2020) => OutputColorSpace::Rec2020,
                None if hdr => OutputColorSpace::Rec2020,
                None => OutputColorSpace::Srgb,
            },
            quality: args.quality.unwrap_or(recipe.hdr.quality),
            speed: args.speed.unwrap_or(recipe.hdr.speed),
            // This command's TIFFs have always carried the recipe; keep them.
            embed_recipe: format == ExportFormat::Tiff,
            metadata: ExportMetadata {
                artist: text(&args.artist),
                copyright: text(&args.copyright),
                description: text(&args.description),
            },
            ..Default::default()
        }
    };
    if let Some(long_edge) = args.long_edge {
        settings.resize = Some(Resize {
            long_edge,
            filter: settings.resize.map(|r| r.filter).unwrap_or_default(),
        });
    }
    if let Some(filter) = args.resize_filter {
        let resize = settings
            .resize
            .as_mut()
            .context("--resize-filter needs a resize: --long-edge or a preset that resizes")?;
        resize.filter = match filter {
            CliResizeFilter::Mitchell => ResizeFilter::Mitchell,
            CliResizeFilter::Lanczos3 => ResizeFilter::Lanczos3,
        };
    }
    if args.sharpen_amount.is_some()
        || args.sharpen_radius.is_some()
        || args.sharpen_threshold.is_some()
    {
        let base = settings.sharpen.unwrap_or_default();
        settings.sharpen = Some(OutputSharpening {
            amount: args.sharpen_amount.unwrap_or(base.amount),
            radius_px: args.sharpen_radius.unwrap_or(base.radius_px),
            threshold: args.sharpen_threshold.unwrap_or(base.threshold),
        });
    }
    settings.validate()?;
    let extras = ExportExtras {
        coverage: None,
        um_per_px: args.um_per_px,
        date_time: args.date_time.map(|[y, mo, d, h, mi, s]| ExportDateTime {
            year: y,
            month: mo as u8,
            day: d as u8,
            hour: h as u8,
            minute: mi as u8,
            second: s as u8,
            utc_offset_minutes: args.utc_offset_minutes,
        }),
    };
    // What the master's own record says (a render by recipe) goes on beside the picture.
    let carried = crate::recipe_run::Carried::read(&args.input)?;
    let layers = carried.as_ref().map(|c| c.layers()).unwrap_or_default();
    if !layers.is_empty() {
        settings.metadata.description =
            strehl_edit::with_marks(&settings.metadata.description, &layers);
    }
    let image = load_tiff(&args.input)?;
    if args.side_files
        && let Some(edits) = &args.recipe
    {
        apply_side_files(edits, [image.width, image.height], &mut recipe)?;
    }
    if args.seed_ground_key {
        recipe = seed_ground_key(&image, recipe, !args.ground_largest_only);
    }
    recipe.validate()?;
    if !recipe.layers.is_empty() {
        let folder = layers_of(args, &recipe)?;
        recipe.read_layers(&folder, [image.width, image.height]);
    }
    if let Some(parent) = args.out.parent().filter(|p| !p.as_os_str().is_empty()) {
        std::fs::create_dir_all(parent)?;
    }
    let report = export_image_with(
        &args.out,
        &image,
        &recipe,
        &settings,
        &extras,
        &AtomicBool::new(false),
    )?;
    println!("{}", serde_json::to_string_pretty(&report)?);
    if let Some(carried) = carried {
        carried.finish(&args.out, crate::recipe_run::DEVELOPED, &[])?;
    }
    crate::recipe_run::say_layers(
        &args.out,
        &report.marks,
        &report.owed,
        &report.layers_left_out,
    )
}

/// The folder with the pixels of the settings' layers: that of the photograph
/// whose settings they are, or one beside the input.
fn layers_of(args: &DevelopArgs, recipe: &DevelopmentRecipe) -> Result<PathBuf> {
    if let Some(folder) = &args.layers {
        return Ok(folder.clone());
    }
    let own = args.recipe.as_deref().map(history_files_path);
    let of_input = history_files_path(&args.input.with_extension("strehl-edits.json"));
    let folder = args.input.parent().filter(|p| !p.as_os_str().is_empty());
    let beside = std::fs::read_dir(folder.unwrap_or(Path::new(".")))?;
    let beside = beside.filter_map(|e| Some(e.ok()?.path()));
    let beside = beside.filter(|p| p.extension().is_some_and(|e| e == "strehl-history"));
    let mut folders: Vec<PathBuf> = own.into_iter().chain([of_input]).collect();
    folders.extend(beside);
    let all = |f: &PathBuf| recipe.layers.iter().all(|l| f.join(&l.sha256).is_file());
    Ok(folders
        .iter()
        .find(|f| all(f))
        .unwrap_or(&folders[0])
        .clone())
}

#[cfg(test)]
#[path = "develop-cmd-tests.rs"]
mod tests;

pub fn import(args: &ImportPresetArgs) -> Result<()> {
    ensure!(
        args.input != args.out && !args.out.exists(),
        "choose a new recipe filename"
    );
    let preset = import_xmp(&std::fs::read_to_string(&args.input)?)?;
    std::fs::write(&args.out, serde_json::to_vec_pretty(&preset.recipe)?)?;
    println!("{}", serde_json::to_string_pretty(&preset)?);
    Ok(())
}
