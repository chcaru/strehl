//! Review of qf-plate: the suggestion on any master.
//! review-plate-outline <master> <edits.json> <seed|asis|off> [x0 y0 x1 y1 cut in pixels]
use std::sync::atomic::AtomicBool;
use strehl_edit::*;

fn main() -> anyhow::Result<()> {
    let a: Vec<String> = std::env::args().skip(1).collect();
    let mut image = load_tiff(std::path::Path::new(&a[0]))?;
    let mut recipe: DevelopmentRecipe = serde_json::from_slice(&std::fs::read(&a[1])?)?;
    if a.len() > 3 {
        let c: Vec<u32> = a[3..7].iter().map(|v| v.parse().unwrap()).collect();
        let (w, h) = (c[2] - c[0], c[3] - c[1]);
        let mut pixels = Vec::with_capacity((w * h * 3) as usize);
        for y in c[1]..c[3] {
            let at = |x: u32| ((y * image.width + x) * 3) as usize;
            pixels.extend_from_slice(&image.pixels[at(c[0])..at(c[2])]);
        }
        image.width = w;
        image.height = h;
        image.pixels = pixels;
    }
    match a[2].as_str() {
        "seed" => recipe = seed_ground_key(&image, recipe, true),
        "off" => recipe.backdrop = None,
        _ => {}
    }
    println!("photo {} x {}; key {:?}", image.width, image.height, recipe.backdrop);
    let start = std::time::Instant::now();
    let found = subject_outline(&image, &recipe, &AtomicBool::new(false));
    println!("took {:.2} s", start.elapsed().as_secs_f64());
    let outline = match found {
        Err(why) => {
            println!("error: {why:#}");
            return Ok(());
        }
        Ok(None) => {
            println!("none: no key");
            return Ok(());
        }
        Ok(Some(outline)) => outline,
    };
    let near = |v: f64, n: u32| v < 1.5 * outline.cell || v > f64::from(n) - 1.5 * outline.cell;
    let touching = outline
        .hull
        .iter()
        .filter(|p| near(p[0], image.width) || near(p[1], image.height))
        .count();
    println!(
        "axis {:.2} elongation {:.3} share {:.4} parts {} hull {} points, {} on the photograph's edge",
        outline.axis_deg,
        outline.elongation,
        outline.share,
        outline.parts,
        outline.hull.len(),
        touching
    );
    println!("ends {:?}", outline.ends);
    let photo = [image.width, image.height];
    for other in [false, true] {
        let turned = Plate::whole().with_picture_turn(photo, outline.turn_for(other));
        let (centre, size) = outline.bounds(&turned);
        let frame = plate_size(size, PLATE_FILL, Some([2, 3]));
        let plate = Plate::from_view(photo, centre, frame, outline.turn_for(other));
        println!(
            "end {other}: turn {:.2} box {:.0} x {:.0} centre {:.0} {:.0} frame {:.0} x {:.0} check {:?}",
            plate.picture_turn_deg(),
            size[0],
            size[1],
            centre[0],
            centre[1],
            frame[0],
            frame[1],
            plate.check(photo[0], photo[1]).err().map(|e| e.to_string())
        );
    }
    println!("hull {:?}", outline.hull.iter().step_by(1 + outline.hull.len() / 24).collect::<Vec<_>>());
    Ok(())
}
