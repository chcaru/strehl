//! Frontier plan D5: a reduced export resized in scene-linear light, then
//! developed (`STREHL_RESIZE_ORDER=linear-first`). Each check is run first on
//! an input or an order that must fail it.
use super::*;
use crate::{
    DevelopmentRecipe, DisplayBaseline, ImageOrigin, OutputSharpening, ResizeFilter,
    resample::resize_rgb_with,
};

fn image(width: u32, height: u32, pixel: impl Fn(u32, u32) -> [f32; 3]) -> LinearImage {
    let mut pixels = Vec::with_capacity(width as usize * height as usize * 3);
    for y in 0..height {
        for x in 0..width {
            pixels.extend(pixel(x, y));
        }
    }
    LinearImage {
        width,
        height,
        pixels,
        origin: ImageOrigin::SceneLinear,
        baseline: Some(DisplayBaseline {
            black: 0.0,
            white: 1.0,
            contrast: 0.55,
            exposure_gain: 1.0,
            shoulder: Some(0.8),
        }),
        baked_recipe: None,
    }
}

fn stages(linear_first: bool, sharpen: Option<OutputSharpening>) -> Stages {
    Stages {
        filter: ResizeFilter::Mitchell,
        sharpen,
        scale_bar: None,
        linear_first,
    }
}

/// The staged buffer of one order: developed, then the stages.
fn export(
    img: &LinearImage,
    crop: Option<&crate::Crop>,
    long_edge: u32,
    linear_first: bool,
    sharpen: Option<OutputSharpening>,
) -> Buffer {
    let recipe = DevelopmentRecipe::default();
    let prepared = recipe.prepare();
    let domain = Domain::Sdr(crate::OutputColorSpace::Srgb, img.srgb_knee());
    let resize = Resize {
        long_edge,
        filter: ResizeFilter::Mitchell,
    };
    let layout = Layout::new(img, crop, Some(&resize)).unwrap();
    assert!(layout.resized());
    let stages = stages(linear_first, sharpen);
    let cancel = AtomicBool::new(false);
    let mut buffer = if linear_first {
        develop_reduced(img, &prepared, domain, &layout, &cancel).unwrap()
    } else {
        develop_buffer(img, &prepared, domain, &layout, None, &cancel).unwrap()
    };
    run_stages(&mut buffer, &layout, &stages, domain, &cancel).unwrap();
    buffer.make_linear();
    buffer
}

fn luminance(p: &[f32]) -> f32 {
    0.2126 * p[0] + 0.7152 * p[1] + 0.0722 * p[2]
}

#[test]
fn the_switch_is_off_by_default() {
    if std::env::var_os(crate::finish_switches::RESIZE_ORDER).is_none() {
        assert!(!crate::finish_switches::resize_linear_first());
    }
}

#[test]
fn the_tent_has_no_negative_weight_where_mitchell_cuts_a_hole() {
    // A glint one output pixel wide and 300 times a dark body: in
    // scene-linear light any negative weight beside it reads under the body
    // (a hole).
    let (w, h) = (64usize, 64usize);
    let mut px = vec![0.01f32; w * h * 3];
    for y in 32..36 {
        for x in 32..36 {
            for c in 0..3 {
                px[(y * w + x) * 3 + c] = 3.0;
            }
        }
    }
    let cancel = AtomicBool::new(false);
    let mitchell = resize_rgb_with(
        &px,
        [64, 64],
        [16, 16],
        ResizeFilter::Mitchell,
        false,
        &cancel,
    )
    .unwrap();
    let tent = crate::resample::resize_tent(&px, [64, 64], [16, 16], &cancel).unwrap();
    let low = |v: &[f32]| v.iter().copied().fold(f32::INFINITY, f32::min);
    // Control: Mitchell's negative lobe digs under the body.
    assert!(low(&mitchell) < 0.01 * 0.5, "control: {}", low(&mitchell));
    assert!(low(&tent) >= 0.01 - 1e-7, "tent hole: {}", low(&tent));
    // The light is kept: the reduced field carries the glint's energy.
    let total = |v: &[f32]| v.iter().map(|&x| f64::from(x)).sum::<f64>();
    let ratio = total(&tent) * 16.0 / total(&px);
    assert!((ratio - 1.0).abs() < 0.01, "energy ratio {ratio}");
}

#[test]
fn a_glint_keeps_its_light_through_the_chain() {
    // Body 0.01, one glint of 3.0 (300 times it) at (33, 33); reduced by 4.
    let img = image(64, 64, |x, y| {
        if (x, y) == (33, 33) {
            [3.0; 3]
        } else {
            [0.01; 3]
        }
    });
    // The tent's response at the glint's output pixel (8, 8): centre 34,
    // offset -0.5 source px, weight 0.875 of a window summing to 4 per axis.
    let share = (0.875f32 / 4.0).powi(2);
    let expected_raw = [0.01 + (3.0 - 0.01) * share; 3];
    let knee = img.srgb_knee();
    let recipe = DevelopmentRecipe::default();
    let prepared = recipe.prepare();
    let expected = crate::image::srgb_decode(
        sdr_value(
            &img,
            &prepared,
            crate::OutputColorSpace::Srgb,
            &knee,
            expected_raw,
            [8.5 / 16.0, 8.5 / 16.0],
        )[1],
    );
    let new = export(&img, None, 16, true, None);
    let today = export(&img, None, 16, false, None);
    let at = (8 * 16 + 8) * 3;
    let new_y = luminance(&new.pixels[at..at + 3]);
    let today_y = luminance(&today.pixels[at..at + 3]);
    // Before the hold and compensation the value is the kernel's response
    // exactly; after them it may only move inside the local range.
    let developed = {
        let resize = Resize {
            long_edge: 16,
            filter: ResizeFilter::Mitchell,
        };
        let layout = Layout::new(&img, None, Some(&resize)).unwrap();
        let domain = Domain::Sdr(crate::OutputColorSpace::Srgb, knee);
        let mut b =
            develop_reduced(&img, &prepared, domain, &layout, &AtomicBool::new(false)).unwrap();
        b.make_linear();
        luminance(&b.pixels[at..at + 3])
    };
    assert!(
        (developed - expected).abs() < 1e-5,
        "developed {developed} against the kernel's response {expected}"
    );
    // Control: today's order compresses the glint before averaging it.
    assert!(
        today_y < 0.6 * new_y,
        "today {today_y} against linear-first {new_y}"
    );
    assert!((new_y - developed).abs() <= 0.15 * developed, "{new_y}");
}

#[test]
fn a_flat_field_is_unchanged_to_one_code() {
    let colour = [0.18f32, 0.12, 0.05];
    let img = image(64, 48, |_, _| colour);
    let recipe = DevelopmentRecipe::default();
    let full = sdr_value(
        &img,
        &recipe.prepare(),
        crate::OutputColorSpace::Srgb,
        &img.srgb_knee(),
        colour,
        [0.5, 0.5],
    );
    let worst = |b: &Buffer| {
        (0..b.pixels.len() / 3)
            .map(|i| {
                let p = b.coded(i);
                (0..3)
                    .map(|c| ((p[c] - full[c]) * 65535.0).abs())
                    .fold(0.0f32, f32::max)
            })
            .fold(0.0f32, f32::max)
    };
    let sharp = Some(OutputSharpening::default());
    let new = export(&img, None, 16, true, sharp);
    let today = export(&img, None, 16, false, sharp);
    // Control: the measure sees a one-percent change.
    let mut moved = export(&img, None, 16, true, sharp);
    moved.pixels.iter_mut().for_each(|v| *v *= 1.01);
    assert!(worst(&moved) > 1.0, "control {}", worst(&moved));
    assert!(worst(&new) <= 1.0, "linear-first {}", worst(&new));
    assert!(worst(&today) <= 1.0, "today {}", worst(&today));
}

#[test]
fn a_black_ground_beside_a_bright_silhouette_is_not_rung_or_clipped() {
    // Ground (exact black) left of x = 48, a silhouette at 3 times white
    // right of it; reduced by 4 the edge falls at output column 12.
    let img = image(
        96,
        64,
        |x, _| {
            if x < 48 { [0.0; 3] } else { [3.0, 2.4, 0.6] }
        },
    );
    let sharp = Some(OutputSharpening::default());
    let count = |b: &Buffer| {
        let mut lit = std::collections::BTreeSet::new();
        let mut negative = 0;
        for y in 0..16usize {
            for x in 0..12usize {
                let p = &b.pixels[(y * 24 + x) * 3..(y * 24 + x) * 3 + 3];
                if p.iter().any(|&v| v > 0.0) {
                    lit.insert(x);
                }
                negative += p.iter().filter(|&&v| v < 0.0).count();
            }
        }
        (lit, negative)
    };
    let (lit_new, negative_new) = count(&export(&img, None, 24, true, sharp));
    let (_, negative_today) = count(&export(&img, None, 24, false, sharp));
    // Control: Mitchell's negative lobe pushes the ground under black,
    // which the encoder clips.
    assert!(negative_today > 0, "control");
    assert_eq!(negative_new, 0);
    // Only the column the tent's support reaches from the silhouette.
    assert_eq!(lit_new.into_iter().collect::<Vec<_>>(), vec![11]);
}

#[test]
fn sharpening_is_held_inside_the_local_range() {
    // A textured body with scattered glints, sharpened hard.
    let img = image(128, 96, |x, y| {
        let t = 0.05 + 0.03 * (((x * 7 + y * 13) % 11) as f32 / 10.0);
        if (x * 31 + y * 17) % 97 == 0 {
            [2.5, 2.0, 0.4]
        } else {
            [t, t * 0.8, t * 0.5]
        }
    });
    let hard = Some(OutputSharpening {
        amount: 2.0,
        radius_px: 1.0,
        threshold: 0.0,
    });
    let recipe = DevelopmentRecipe::default();
    let prepared = recipe.prepare();
    let domain = Domain::Sdr(crate::OutputColorSpace::Srgb, img.srgb_knee());
    let resize = Resize {
        long_edge: 32,
        filter: ResizeFilter::Mitchell,
    };
    let layout = Layout::new(&img, None, Some(&resize)).unwrap();
    let cancel = AtomicBool::new(false);
    let mut reference = develop_reduced(&img, &prepared, domain, &layout, &cancel).unwrap();
    reference.make_linear();
    let outside = |b: &Buffer| {
        let [w, h] = b.size.map(|v| v as usize);
        let mut n = 0;
        for y in 0..h {
            for x in 0..w {
                for c in 0..3 {
                    let mut lo = f32::INFINITY;
                    let mut hi = f32::NEG_INFINITY;
                    for yy in y.saturating_sub(1)..=(y + 1).min(h - 1) {
                        for xx in x.saturating_sub(1)..=(x + 1).min(w - 1) {
                            let v = reference.pixels[(yy * w + xx) * 3 + c];
                            lo = lo.min(v);
                            hi = hi.max(v);
                        }
                    }
                    let v = b.pixels[(y * w + x) * 3 + c];
                    n += usize::from(v < lo || v > hi);
                }
            }
        }
        n
    };
    // Control: the same sharpening without the hold leaves the range.
    let mut free = Buffer {
        size: reference.size,
        pixels: reference.pixels.clone(),
        linear: true,
        alpha: None,
    };
    crate::sharpen::sharpen(
        &mut free.pixels,
        free.size,
        hard.as_ref().unwrap(),
        Coding::Srgb,
        |p| crate::OutputColorSpace::Srgb.luminance(p),
        &cancel,
    )
    .unwrap();
    assert!(outside(&free) > 0, "control");
    let held = export(&img, None, 32, true, hard);
    assert_eq!(outside(&held), 0);
}

#[test]
fn reduced_coordinates_match_the_developed_pixels() {
    let img = image(200, 120, |x, y| [x as f32 * 0.001, y as f32 * 0.001, 0.1]);
    let crops = [
        None,
        Some(crate::Crop {
            min: [0.1, 0.2],
            max: [0.8, 0.9],
            angle_deg: 0.0,
        }),
        Some(crate::Crop {
            min: [0.2, 0.2],
            max: [0.8, 0.8],
            angle_deg: 7.0,
        }),
    ];
    for crop in crops.iter() {
        let layout = Layout::new(&img, crop.as_ref(), None).unwrap();
        for (x, y) in [
            (0u32, 0u32),
            (5, 9),
            (layout.developed[0] - 1, layout.developed[1] - 1),
        ] {
            let (_, uv) = layout.sample(&img, x, y);
            let at = layout.uv_at(&img, f64::from(x) + 0.5, f64::from(y) + 0.5);
            assert!(
                (uv[0] - at[0]).abs() < 1e-6 && (uv[1] - at[1]).abs() < 1e-6,
                "{uv:?} {at:?}"
            );
        }
    }
}

#[test]
fn a_cropped_reduced_export_runs_in_both_orders() {
    let img = image(240, 160, |x, y| {
        [0.02 + x as f32 * 0.001, 0.05, 0.01 + y as f32 * 1e-4]
    });
    let crop = crate::Crop {
        min: [0.1, 0.1],
        max: [0.9, 0.9],
        angle_deg: 4.0,
    };
    let new = export(&img, Some(&crop), 48, true, None);
    let today = export(&img, Some(&crop), 48, false, None);
    assert_eq!(new.size, today.size);
    // A smooth ramp: the two orders agree to a few codes.
    let worst = (0..new.pixels.len() / 3)
        .map(|i| {
            let (a, b) = (new.coded(i), today.coded(i));
            (0..3).map(|c| (a[c] - b[c]).abs()).fold(0.0f32, f32::max)
        })
        .fold(0.0f32, f32::max);
    assert!(worst * 255.0 < 2.0, "{}", worst * 255.0);
}
