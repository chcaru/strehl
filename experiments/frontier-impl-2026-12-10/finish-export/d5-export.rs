//! Lane finish-export (D5): export one master with a list of settings, so the
//! same source runs against the build before the change and after it, with
//! `STREHL_RESIZE_ORDER` unset, `off` or `linear-first` (the switch is read
//! once per process, so one process is one arm).
//!
//! cargo run --release --locked -p strehl-edit --example d5-export -- \
//!   <master.tiff> <recipe.json | -> <jobs.json> <out-dir>
//!
//! `jobs.json`: `[{"name": "web-png", "settings": {ExportSettings}}, ...]`.
//! A synthetic master is written instead with
//!   d5-export synth <kind> <out.tiff>
//! where kind is `glint`, `flat` or `edge` (the lane's controls).
//! Writes only into the paths given; never touches a capture folder.
use std::{path::Path, sync::atomic::AtomicBool, time::Instant};
use strehl_edit::{DevelopmentRecipe, ExportSettings, ImageOrigin, LinearImage};

#[derive(serde::Deserialize)]
struct Job {
    name: String,
    settings: ExportSettings,
}

fn synth(kind: &str, out: &Path) -> anyhow::Result<()> {
    let (w, h) = (1024u32, 768u32);
    let mut pixels = vec![0.0f32; w as usize * h as usize * 3];
    let mut set = |x: u32, y: u32, v: [f32; 3]| {
        let i = (y as usize * w as usize + x as usize) * 3;
        pixels[i..i + 3].copy_from_slice(&v);
    };
    match kind {
        // A dark body at 0.01 with single-pixel glints 30 and 300 times it.
        "glint" => {
            for y in 0..h {
                for x in 0..w {
                    set(x, y, [0.01; 3]);
                }
            }
            for gy in 0..6 {
                for gx in 0..8 {
                    let v = if (gx + gy) % 2 == 0 { 0.3 } else { 3.0 };
                    set(64 + gx * 128 + gy * 3, 64 + gy * 128 + gx, [v; 3]);
                }
            }
        }
        "flat" => {
            for y in 0..h {
                for x in 0..w {
                    set(x, y, [0.18, 0.12, 0.05]);
                }
            }
        }
        // Black ground on the left, a bright silhouette (3x white) on the right.
        "edge" => {
            for y in 0..h {
                for x in w / 2..w {
                    set(x, y, [3.0, 2.4, 0.6]);
                }
            }
        }
        _ => anyhow::bail!("kind must be glint, flat or edge"),
    }
    let image = LinearImage {
        width: w,
        height: h,
        pixels,
        origin: ImageOrigin::SceneLinear,
        baseline: Some(strehl_edit::DisplayBaseline {
            black: 0.0,
            white: 1.0,
            contrast: 0.55,
            exposure_gain: 1.0,
            shoulder: Some(0.8),
        }),
        baked_recipe: None,
    };
    strehl_edit::save_linear_tiff(out, &image)
}

fn main() -> anyhow::Result<()> {
    let args: Vec<String> = std::env::args().skip(1).collect();
    if args.first().map(String::as_str) == Some("synth") {
        anyhow::ensure!(args.len() == 3, "usage: synth <kind> <out.tiff>");
        return synth(&args[1], Path::new(&args[2]));
    }
    anyhow::ensure!(
        args.len() == 4,
        "usage: <master.tiff> <recipe.json | -> <jobs.json> <out-dir>"
    );
    eprintln!(
        "STREHL_RESIZE_ORDER={:?}",
        std::env::var("STREHL_RESIZE_ORDER").ok()
    );
    let start = Instant::now();
    let image = strehl_edit::load_tiff(Path::new(&args[0]))?;
    eprintln!(
        "loaded {}x{} in {:.2} s",
        image.width,
        image.height,
        start.elapsed().as_secs_f64()
    );
    let recipe: DevelopmentRecipe = if args[1] == "-" {
        image.baked_recipe.clone().unwrap_or_default()
    } else {
        serde_json::from_slice(&std::fs::read(&args[1])?)?
    };
    let jobs: Vec<Job> = serde_json::from_slice(&std::fs::read(&args[2])?)?;
    let out = Path::new(&args[3]);
    std::fs::create_dir_all(out)?;
    let mut receipt = Vec::new();
    for job in jobs {
        let ext = match job.settings.format {
            strehl_edit::ExportFormat::Avif => "avif",
            strehl_edit::ExportFormat::Tiff => "tiff",
            strehl_edit::ExportFormat::Png => "png",
            strehl_edit::ExportFormat::Jpeg => "jpg",
        };
        let path = out.join(format!("{}.{ext}", job.name));
        let start = Instant::now();
        let report = strehl_edit::export_image(
            &path,
            &image,
            &recipe,
            &job.settings,
            &AtomicBool::new(false),
        )?;
        let seconds = start.elapsed().as_secs_f64();
        eprintln!("{} {:.2} s", job.name, seconds);
        receipt.push(serde_json::json!({
            "name": job.name, "file": path, "seconds": seconds, "report": report,
        }));
    }
    std::fs::write(
        out.join("receipt.json"),
        serde_json::to_vec_pretty(&receipt)?,
    )?;
    Ok(())
}
