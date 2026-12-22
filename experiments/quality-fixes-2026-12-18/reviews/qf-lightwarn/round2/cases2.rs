//! Review of qf-lightwarn, delta (09f8c8986): made-up captures given to the lane's own Tracker, reading and words.
//!
//! Built as an example of `strehl-cli`: copy to `crates/strehl-cli/examples/review-cases2.rs`, then
//! `cargo run --locked --release -p strehl-cli --example review-cases2`. Every frame is flat: the cases try the rules and
//! the words, not the estimator.
use serde_json::{Value, json};
use strehl_cli::light_check::{self, Held, Tracker};
use strehl_core::light_steps::Signature;

fn frame(group: &str, shutter: u64, level: [f64; 4]) -> Held {
    let samples = 4096u32;
    Held {
        group: group.into(),
        shutter: Some(shutter),
        iso: Some(100.0),
        signature: Signature {
            cols: 8,
            rows: 6,
            sums: vec![level.map(|l| (l * f64::from(samples)) as f32); 48],
            near_clip: vec![false; 48],
            samples,
        },
    }
}

/// Planes 1..=n; `light(p)` gives the light per site (R, G, G, B), `shutter(p)` the exposure, `gains(p)` the gate's.
fn case(
    name: &str,
    n: u64,
    light: impl Fn(u64) -> [f64; 4],
    shutter: impl Fn(u64) -> u64,
    gains: impl Fn(u64) -> [f64; 4],
    keep: impl Fn(u64) -> bool,
    lens: impl Fn(u64) -> Option<f64>,
) {
    let mut t = Tracker::default();
    let mut lines: Vec<Value> = Vec::new();
    for p in (1..=n).filter(|p| keep(*p)) {
        let g = format!("g{p}");
        let l = t.push(
            p,
            frame(&g, shutter(p), light(p).map(|v| v * 2000.0)),
            |_| None,
        );
        lines.push(json!({"plane": p, "group_id": g, "members": 4, "verdict": "pass", "gains": gains(p), "light": l}));
        if let Some(t) = lens(p) {
            lines.last_mut().unwrap()["target"] = json!(t);
        }
    }
    let r = light_check::reading_of(lines.iter(), None);
    println!("{name}");
    println!(
        "    during : {}",
        r.live_words().unwrap_or_else(|| "(nothing)".into())
    );
    println!(
        "    checks : {}",
        light_check::line(&r, Some(n as usize)).unwrap_or_else(|| {
            "(no line: the row reads \"Not measured (four-shot gains only)\")".into()
        })
    );
}

fn main() {
    let one = |_: u64| 1u64;
    let even = |_: u64| [1.0, 1.0, 1.0, 1.0];
    let grey = |g: f64| [g; 4];
    let _ = &grey;
    case("A1. planes 40 and 120 of 190 5 % dim, each alone", 190, |p| grey(if p == 40 || p == 120 { 0.95 } else { 1.0 }), one, even, |_| true, |_| None);
    case("A2. planes 40 and 50 of 190 5 % dim, each alone (41 to 49 are good)", 190, |p| grey(if p == 40 || p == 50 { 0.95 } else { 1.0 }), one, even, |_| true, |_| None);
    case("A3. plane 1 of 190 5 % dim, the rest steady", 190, |p| grey(if p == 1 { 0.95 } else { 1.0 }), one, even, |_| true, |_| None);
    case("A4. plane 190 of 190 5 % dim, the rest steady", 190, |p| grey(if p == 190 { 0.95 } else { 1.0 }), one, even, |_| true, |_| None);
    case("A5. plane 40 5 % dim, and the light 6 % down for good from plane 100", 190, |p| grey(if p == 40 { 0.95 } else if p < 100 { 1.0 } else { 0.94 }), one, even, |_| true, |_| None);
    case("A6. the light 8 % down from plane 40, back to 3 % down at 46", 190, |p| grey(if p < 40 { 1.0 } else if p < 46 { 0.92 } else { 0.97 }), one, even, |_| true, |_| None);
    case("A7. the light 10 % down from plane 40 to 60 (21 planes), then back", 190, |p| grey(if (40..=60).contains(&p) { 0.9 } else { 1.0 }), one, even, |_| true, |_| None);
    case("B1. planes 90 to 93 missing (4), the light 30 % down after the gap", 190, |p| grey(if p < 90 { 1.0 } else { 0.7 }), one, even, |p| !(90..=93).contains(&p), |_| None);
    case("B2. planes 90 to 96 missing (7), the light 30 % down after the gap", 190, |p| grey(if p < 90 { 1.0 } else { 0.7 }), one, even, |p| !(90..=96).contains(&p), |_| None);
    case("B3. planes 90 to 104 missing (15), the light 30 % down after the gap", 190, |p| grey(if p < 90 { 1.0 } else { 0.7 }), one, even, |p| !(90..=104).contains(&p), |_| None);
    case("B4. plane 90 missing, the light 30 % down after it", 190, |p| grey(if p < 90 { 1.0 } else { 0.7 }), one, even, |p| p != 90, |_| None);
    case("B5. plane 90 missing, the light 5 % down after it", 190, |p| grey(if p < 90 { 1.0 } else { 0.95 }), one, even, |p| p != 90, |_| None);
    case("B6. planes 90 and 91 missing, the light 30 % down after them", 190, |p| grey(if p < 90 { 1.0 } else { 0.7 }), one, even, |p| p != 90 && p != 91, |_| None);
    case("C1. red alone falls 0.4 % a plane from plane 60 to 100 (15 % in all)", 190, |p| [0.996f64.powi((p.clamp(60, 100) - 60) as i32), 1.0, 1.0, 1.0], one, even, |_| true, |_| None);
    case("C2. red falls 15 % over 190 planes, a lamp that warms", 190, |p| [0.85f64.powf((p - 1) as f64 / 189.0), 1.0, 1.0, 1.0], one, even, |_| true, |_| None);
    case("C3. red falls 2.9 % between 95 and 96, and again between 97 and 98", 190, |p| [if p < 96 { 1.0 } else if p < 98 { 0.971 } else { 0.943 }, 1.0, 1.0, 1.0], one, even, |_| true, |_| None);
    case("D1. the light falls 12 % over planes 80 to 96, lens step 7 (target recorded)", 190, |p| grey(0.88f64.powf((p.clamp(80, 96) - 80) as f64 / 16.0)), one, even, |_| true, |p| Some(37000.0 + 7.0 * p as f64));
    case("D2. the same light, another unit: 100 lens units a plane", 190, |p| grey(0.88f64.powf((p.clamp(80, 96) - 80) as f64 / 16.0)), one, even, |_| true, |p| Some(5000.0 + 100.0 * p as f64));
    case("D3. the same light, a coarse plan of the owner's lens: 40 units a plane", 60, |p| grey(0.88f64.powf((p.clamp(20, 36) - 20) as f64 / 16.0)), one, even, |_| true, |p| Some(37000.0 + 40.0 * p as f64));
    case("D4. the light falls 30 % over planes 80 to 96, 100 lens units a plane", 190, |p| grey(0.70f64.powf((p.clamp(80, 96) - 80) as f64 / 16.0)), one, even, |_| true, |p| Some(5000.0 + 100.0 * p as f64));
    case("E1. every second plane 3.9 % dim (flicker), 190 planes", 190, |p| grey(if p % 2 == 0 { 0.961 } else { 1.0 }), one, even, |_| true, |_| None);
    case("E2. every second plane 4.2 % dim (flicker), 190 planes", 190, |p| grey(if p % 2 == 0 { 0.958 } else { 1.0 }), one, even, |_| true, |_| None);
}
