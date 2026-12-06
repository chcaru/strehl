//! Time AVIF exports through `export_image`, the path the desktop uses.
//!
//! export-timing <master.tiff> <recipe.json> <scratch-dir> <spec>...
//!
//! Each spec is `hdr|sdr:<quality>:<effort>` (effort = 10 - speed, as in the
//! export pane). HDR exports use Rec.2020, SDR exports sRGB. The master is
//! loaded once; each export's wall time covers development and encoding.
//! Outputs are deleted after their size is read. Experiment:
//! experiments/avif-encoder-2026-12-05.

use std::{path::Path, sync::atomic::AtomicBool, time::Instant};
use strehl_edit::{
    DevelopmentRecipe, ExportFormat, ExportSettings, OutputColorSpace, export_image, load_tiff,
};

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let (master, recipe, scratch) = (&args[1], &args[2], Path::new(&args[3]));
    let recipe: DevelopmentRecipe =
        serde_json::from_slice(&std::fs::read(recipe).expect("recipe")).expect("recipe JSON");
    let start = Instant::now();
    let image = load_tiff(Path::new(master)).expect("master");
    println!(
        "loaded {}x{} in {:.1} s",
        image.width,
        image.height,
        start.elapsed().as_secs_f64()
    );
    std::fs::create_dir_all(scratch).expect("scratch dir");
    for spec in &args[4..] {
        let parts: Vec<&str> = spec.split(':').collect();
        let hdr = parts[0] == "hdr";
        let quality: u8 = parts[1].parse().expect("quality");
        let effort: u8 = parts[2].parse().expect("effort");
        let settings = ExportSettings {
            format: ExportFormat::Avif,
            color_space: if hdr {
                OutputColorSpace::Rec2020
            } else {
                OutputColorSpace::Srgb
            },
            hdr,
            quality,
            speed: 10 - effort,
            ..Default::default()
        };
        let path = scratch.join(format!("{spec}.avif").replace(':', "-"));
        let start = Instant::now();
        export_image(&path, &image, &recipe, &settings, &AtomicBool::new(false)).expect("export");
        let seconds = start.elapsed().as_secs_f64();
        let bytes = std::fs::metadata(&path).expect("output").len();
        std::fs::remove_file(&path).expect("remove output");
        println!("{spec}\tseconds={seconds:.2}\tbytes={bytes}");
    }
}
