//! What a TRUE look costs, and how far a quick one is from it: the product's own functions on one master.
//! Copy to crates/strehl-edit/examples/ and run with `true-look <master.tiff>`.
//! Native regions: `render_display_region` (equals the export at full size). A small whole picture: the export's own
//! pixels, `render_export_preview` (develop all, resize, sharpen), against the display's strided region.
use std::{path::Path, sync::atomic::AtomicBool, time::Instant};
use strehl_edit::{
    DevelopmentRecipe, DisplayRegionRequest, ExportExtras, ExportSettings, OutputSharpening, Resize,
    load_tiff, render_export_preview,
};

fn main() {
    let master = std::env::args().nth(1).expect("master");
    let cancel = AtomicBool::new(false);
    let start = Instant::now();
    let image = load_tiff(Path::new(&master)).expect("master");
    println!("open {}x{}: {:.2} s", image.width, image.height, start.elapsed().as_secs_f64());
    let mut relief = DevelopmentRecipe::default();
    relief.relief = 0.5;
    for (name, recipe) in [("default", DevelopmentRecipe::default()), ("relief 0.5", relief)] {
        let region = |min: [u32; 2], size: [u32; 2], stride: u32| {
            let r = DisplayRegionRequest { min, max: [min[0] + size[0], min[1] + size[1]], stride };
            image.render_display_region_mode(&recipe, r, &cancel, false).expect("region")
        };
        for (what, min, size, stride) in [
            ("native 400 x 400", [5300, 2700], [400, 400], 1),
            ("native 1600 x 1000", [4000, 2400], [1600, 1000], 1),
            ("whole, stride 8 (quick)", [0, 0], [image.width, image.height], 8),
        ] {
            let mut t = Vec::new();
            for _ in 0..4 {
                let s = Instant::now();
                std::hint::black_box(region(min, size, stride));
                t.push(format!("{:.0}", s.elapsed().as_secs_f64() * 1e3));
            }
            println!("{name}: {what}: {} ms", t.join(" / "));
        }
        let quick = region([0, 0], [image.width, image.height], 8);
        for sharpen in [false, true] {
            let settings = ExportSettings {
                resize: Some(Resize { long_edge: quick.size[0].max(quick.size[1]), filter: Default::default() }),
                sharpen: sharpen.then(|| OutputSharpening { amount: 0.5, radius_px: 0.7, threshold: 0.01 }),
                ..Default::default()
            };
            let mut t = Vec::new();
            let mut last = None;
            for _ in 0..3 {
                let s = Instant::now();
                last = render_export_preview(&image, &recipe, &settings, &ExportExtras::default(), &cancel).expect("preview");
                t.push(format!("{:.2}", s.elapsed().as_secs_f64()));
            }
            let real = last.expect("a resize changes pixels");
            println!("{name}: whole {}x{}, TRUE, sharpened {sharpen}: {} s", real.size[0], real.size[1], t.join(" / "));
            if real.size == quick.size {
                let mut d: Vec<u8> = real.rgb.chunks(3).zip(quick.rgb.chunks(3)).filter(|(a, _)| a.iter().any(|&v| v > 8))
                    .map(|(a, b)| (0..3).map(|c| a[c].abs_diff(b[c])).max().unwrap()).collect();
                d.sort_unstable();
                let mean = d.iter().map(|&v| f64::from(v)).sum::<f64>() / d.len() as f64;
                println!("   quick against true on {} lit pixels: mean {mean:.2} codes, 99 in 100 within {}, worst {}", d.len(), d[d.len() * 99 / 100], d[d.len() - 1]);
            }
        }
    }
}
