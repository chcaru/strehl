//! The review's own probes of the key areas (qf-review-keyarea): degenerate shapes and files, and the share against a slow exact
//! distance. Temporary: placed beside key-areas-tests.rs for one run and taken out again.
use super::*;
use crate::{Backdrop, RegionAdjustment};

fn recipe(shapes: Vec<(RegionShape, KeyChoice)>) -> DevelopmentRecipe {
    let mut r = DevelopmentRecipe {
        backdrop: Some(Backdrop { threshold: 0.002, softness: 1.0, key: BackdropKey::Dark, enabled: true, pedestal: 0.0 }),
        ..Default::default()
    };
    for (i, (shape, choice)) in shapes.into_iter().enumerate() {
        let id = format!("r{i}");
        r.regions.push(RegionAdjustment { id: id.clone(), name: id.clone(), note: String::new(), shape, feather: 0.4, enabled: true, adjustments: Default::default(), source_range: None });
        r.set_key_choice(&id, Some(choice));
    }
    r
}

#[test]
fn review_probe_degenerate_shapes() {
    let p = |points: &[[f32; 2]]| RegionShape::Polygon { points: points.to_vec() };
    let spiral: Vec<[f32; 2]> = (0..256).map(|i| { let a = i as f32 * 0.7; let r = 0.45 * i as f32 / 256.0; [0.5 + r * a.cos(), 0.5 + r * a.sin()] }).collect();
    for (name, shape) in [
        ("one point", p(&[[0.5, 0.5]; 3])),
        ("a line", p(&[[0.1, 0.5], [0.5, 0.5], [0.9, 0.5]])),
        ("a line on the border", p(&[[0.0, 0.0], [0.5, 0.0], [1.0, 0.0]])),
        ("eight", p(&[[0.1, 0.1], [0.9, 0.9], [0.9, 0.1], [0.1, 0.9]])),
        ("spiral", p(&spiral)),
        ("whole", RegionShape::Rectangle { min: [0.0, 0.0], max: [1.0, 1.0] }),
        ("speck ellipse", RegionShape::Ellipse { center: [1.0, 1.0], radius: [0.0001, 0.0001] }),
        ("needle ellipse", RegionShape::Ellipse { center: [0.5, 0.5], radius: [1.0, 0.0001] }),
        ("dot stroke", RegionShape::Stroke { points: vec![[0.3, 0.3]], radius: [0.001, 0.001] }),
    ] {
        for size in [[1u32, 1], [1, 700], [700, 1], [3, 2], [950, 634]] {
            for choice in [KeyChoice::Keep, KeyChoice::Black] {
                let r = recipe(vec![(shape.clone(), choice)]);
                let s = key_area_shares(&r, size).unwrap();
                assert_eq!(s.len(), (size[0] * size[1]) as usize);
                assert!(s.iter().all(|v| v.is_finite() && (0.0..=1.0).contains(v)), "{name} {size:?}");
                if size == [950, 634] && choice == KeyChoice::Keep {
                    let least = s.iter().copied().fold(1.0f32, f32::min);
                    println!("{name}: valid {}, touched {}, deepest share {least}", r.validate().is_ok(), s.iter().filter(|v| **v < 1.0).count());
                }
            }
        }
    }
}

/// The share of a random star against a slow exact distance in f64: never touched outside, whole past the edge, and the same at any
/// split of a row into runs.
#[test]
fn review_probe_share_is_the_distance() {
    let size = [1900u32, 1267];
    let mut seed = 7u64;
    let mut next = || { seed = seed.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407); (seed >> 33) as f64 / (1u64 << 31) as f64 };
    let mut worst = 0.0f64;
    for _ in 0..6 {
        let n = 9 + (next() * 30.0) as usize;
        let points: Vec<[f32; 2]> = (0..n).map(|i| { let a = i as f64 / n as f64 * 6.2831853; let r = 0.12 + 0.3 * next(); [(0.5 + r * a.cos()) as f32, (0.5 + r * a.sin()) as f32] }).collect();
        let r = recipe(vec![(RegionShape::Polygon { points: points.clone() }, KeyChoice::Keep)]);
        let areas = KeyAreas::new(&r, size).unwrap();
        let edge = f64::from(areas.areas[0].edge);
        for y in (0..size[1] as i64).step_by(7) {
            let mut row = vec![1.0f32; size[0] as usize];
            areas.row(0, y, &mut row);
            let mut part = vec![1.0f32; 501];
            areas.row(333, y, &mut part);
            for (a, b) in part.iter().zip(&row[333..834]) { assert_eq!(a.to_bits(), b.to_bits()); }
            for x in (0..size[0] as usize).step_by(5) {
                let q = [x as f64 + 0.5, y as f64 + 0.5];
                let (mut inside, mut d) = (false, f64::MAX);
                for i in 0..n {
                    let [a, b] = [points[i], points[(i + 1) % n]].map(|p| [f64::from(p[0]) * f64::from(size[0]), f64::from(p[1]) * f64::from(size[1])]);
                    let v = [b[0] - a[0], b[1] - a[1]];
                    let w = [q[0] - a[0], q[1] - a[1]];
                    if (a[1] > q[1]) != (b[1] > q[1]) && w[0] < v[0] * w[1] / v[1] { inside = !inside; }
                    let t = ((w[0] * v[0] + w[1] * v[1]) / (v[0] * v[0] + v[1] * v[1])).clamp(0.0, 1.0);
                    d = d.min((w[0] - t * v[0]).hypot(w[1] - t * v[1]));
                }
                if d < 0.01 { continue; }
                let want = if inside { 1.0 - f64::from(crate::recipe::feathered_weight(d as f32, edge as f32)) } else { 1.0 };
                worst = worst.max((want - f64::from(row[x])).abs());
                if !inside { assert_eq!(row[x], 1.0, "outside touched"); }
            }
        }
    }
    println!("largest difference of the share from the exact distance: {worst:.5}");
    assert!(worst < 0.01);
}

#[test]
fn review_probe_files() {
    for (name, text) in [
        ("empty", ""), ("list", "[]"), ("no areas", r#"{"format":1}"#), ("null", r#"{"format":1,"areas":null}"#),
        ("empty id", r#"{"format":1,"areas":[{"region":"","choice":"keep"}]}"#),
        ("later field", r#"{"format":1,"areas":[{"region":"a","choice":"keep","edge":3}],"x":{}}"#),
        ("Keep in capitals", r#"{"format":1,"areas":[{"region":"a","choice":"Keep"}]}"#),
    ] {
        let read = serde_json::from_str::<KeyAreasFile>(text).map_err(|e| e.to_string()).and_then(|f| f.validate().map_err(|e| e.to_string()).map(|()| f));
        println!("{name}: {read:?}");
    }
}
