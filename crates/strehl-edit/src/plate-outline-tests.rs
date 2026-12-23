use super::*;
use crate::{Backdrop, ImageOrigin};

/// A beetle on black: an oval body with a narrower head end, six legs and a
/// speck of dust, its long axis `deg` clockwise from up.
fn beetle(deg: f64) -> LinearImage {
    let (w, h) = (1188u32, 792u32);
    let (sin, cos) = deg.to_radians().sin_cos();
    let mut pixels = Vec::with_capacity((w * h * 3) as usize);
    for y in 0..h {
        for x in 0..w {
            let d = [f64::from(x) + 0.5 - 560.0, f64::from(y) + 0.5 - 400.0];
            // Along the body (head positive) and across it.
            let a = d[0] * sin - d[1] * cos;
            let b = d[0] * cos + d[1] * sin;
            let width = 105.0 - 0.18 * a;
            let body = (a / 210.0).powi(2) + (b / width).powi(2) < 1.0;
            let leg = [-90.0, 10.0, 110.0]
                .iter()
                .any(|at| (a - at - 0.25 * b.abs()).abs() < 5.0 && b.abs() < 190.0);
            let dust = (d[0] + 500.0).hypot(d[1] + 330.0) < 6.0;
            let v = if body || leg || dust { 0.3 } else { 1e-5 };
            pixels.extend([v; 3]);
        }
    }
    LinearImage {
        width: w,
        height: h,
        pixels,
        origin: ImageOrigin::SceneLinear,
        baseline: None,
        baked_recipe: None,
    }
}

fn keyed(key: BackdropKey) -> DevelopmentRecipe {
    DevelopmentRecipe {
        backdrop: Some(Backdrop {
            threshold: 0.01,
            softness: 1.0,
            key,
            enabled: true,
            pedestal: 0.0,
        }),
        ..Default::default()
    }
}

fn outline(image: &LinearImage, key: BackdropKey) -> SubjectOutline {
    subject_outline(image, &keyed(key), &AtomicBool::new(false))
        .unwrap()
        .unwrap()
}

#[test]
fn the_axis_and_the_box_follow_the_beetle() {
    for deg in [3.0, 61.7, 88.0, 133.0] {
        for key in [BackdropKey::Ground, BackdropKey::Dark] {
            let found = outline(&beetle(deg), key);
            let off = (found.axis_deg - deg + 90.0).rem_euclid(180.0) - 90.0;
            assert!(off.abs() < 0.5, "{deg}: axis {:.2}", found.axis_deg);
            assert_eq!(found.parts, 1, "the dust is not the subject");
            let up = Plate::whole().with_picture_turn(found.photo, found.turn_for(false));
            let (_, size) = found.bounds(&up);
            // The body's length and the legs' span.
            assert!((size[1] - 420.0).abs() < 14.0, "{deg}: long {size:?}");
            assert!((size[0] - 380.0).abs() < 14.0, "{deg}: wide {size:?}");
            // Half a turn has the same box and the other end up.
            let down = up.with_picture_turn(found.photo, found.turn_for(true));
            let (_, other) = found.bounds(&down);
            assert!((other[0] - size[0]).abs() < 0.1 && (other[1] - size[1]).abs() < 0.1);
            assert_eq!((down.turns + 2) % 4, up.turns);
        }
    }
}

#[test]
fn without_a_key_or_with_a_key_that_draws_nothing_there_is_no_outline() {
    let cancel = AtomicBool::new(false);
    let image = beetle(0.0);
    let none = subject_outline(&image, &DevelopmentRecipe::default(), &cancel).unwrap();
    assert!(none.is_none());
    let mut all = keyed(BackdropKey::Ground);
    all.backdrop.as_mut().unwrap().threshold = 1e-6;
    assert!(subject_outline(&image, &all, &cancel).is_err());
    all.backdrop.as_mut().unwrap().threshold = 0.9;
    assert!(subject_outline(&image, &all, &cancel).is_err());
}

#[test]
fn the_captures_polygon_gives_the_same_shapes() {
    let cancel = AtomicBool::new(false);
    // A long lozenge leaning 45 degrees on a square photograph.
    let points = [[0.2, 0.8], [0.42, 0.42], [0.8, 0.2], [0.58, 0.58]];
    let found = outline_from_polygon(&points, [900, 900], &cancel).unwrap();
    assert!((found.axis_deg - 45.0).abs() < 4.0, "{}", found.axis_deg);
    assert_eq!(found.source, OutlineSource::Capture);
    let (centre, size) = found.bounds(&Plate::whole());
    assert!((centre[0] - 450.0).abs() < 4.0 && (size[0] - 540.0).abs() < 8.0);
    assert!(outline_from_polygon(&points[..2], [900, 900], &cancel).is_err());
}

#[test]
fn distances_are_exact() {
    let (w, h) = (23, 17);
    let mask: Vec<bool> = (0..w * h).map(|i| (i * 7919) % 31 < 3).collect();
    let found = distance2(&mask, [w, h], true);
    for (i, d) in found.iter().enumerate() {
        let want = (0..w * h)
            .filter(|j| mask[*j])
            .map(|j| {
                let dx = (i % w).abs_diff(j % w);
                let dy = (i / w).abs_diff(j / w);
                (dx * dx + dy * dy) as f32
            })
            .fold(f32::INFINITY, f32::min);
        assert_eq!(*d, want);
    }
}

#[test]
fn an_outline_says_when_it_comes_to_the_photographs_edge() {
    let whole = beetle(61.7);
    assert!(!outline(&whole, BackdropKey::Ground).reaches_edge());
    // The same photograph with the head end cut away.
    let keep = 600usize;
    let mut cut = beetle(61.7);
    cut.pixels = whole
        .pixels
        .chunks_exact(whole.width as usize * 3)
        .flat_map(|row| row[..keep * 3].to_vec())
        .collect();
    cut.width = keep as u32;
    assert!(outline(&cut, BackdropKey::Ground).reaches_edge());
}
