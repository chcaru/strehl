//! Review of qf-lightwarn: light changes given to the lane's own Tracker and reading, and the words each gets.
//!
//! Built as an example of `strehl-cli` on the lane's commit (222f5b67b): copy to
//! `crates/strehl-cli/examples/review-lightwarn-cases.rs`, then
//! `cargo run --locked --release -p strehl-cli --example review-lightwarn-cases`.
//! Every frame is flat, so nothing here is the estimator's error: the cases try the rules and the words.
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
) {
    let mut t = Tracker::default();
    let mut lines: Vec<Value> = Vec::new();
    for p in (1..=n).filter(|p| keep(*p)) {
        let g = format!("g{p}");
        let l = t.push(p, frame(&g, shutter(p), light(p).map(|v| v * 2000.0)), |_| None);
        lines.push(json!({"plane": p, "group_id": g, "members": 4, "verdict": "pass", "gains": gains(p), "light": l}));
    }
    let r = light_check::reading_of(lines.iter(), None);
    println!("{name}");
    println!("    during : {}", r.live_words().unwrap_or_else(|| "(nothing)".into()));
    println!("    after  : {}", r.words().unwrap_or_else(|| "(nothing)".into()));
    println!(
        "    checks : {}",
        r.words()
            .or_else(|| light_check::steady_words(&r, Some(n as usize)))
            .unwrap_or_else(|| "(no line: the row reads \"Not measured (four-shot gains only)\")".into())
    );
}

fn main() {
    let one = |_: u64| 1u64;
    let even = |_: u64| [1.0, 1.0, 1.0, 1.0];
    let all = |_: u64| true;
    let grey = |g: f64| [g; 4];
    case("1. a drift of 8 % over 190 planes", 190, |p| grey(1.08f64.powf((p - 1) as f64 / 189.0)), one, even, all);
    case("2. a drift of 0.35 % a plane over 190 planes (the light nearly doubles)", 190, |p| grey(1.0035f64.powi(p as i32 - 1)), one, even, all);
    case("3. red falls 8 % between planes 95 and 96, green and blue steady", 190, |p| if p < 96 { [1.0; 4] } else { [0.92, 1.0, 1.0, 1.0] }, one, even, all);
    case("4. red falls 10 %, blue rises 10 % between planes 95 and 96", 190, |p| if p < 96 { [1.0; 4] } else { [0.9, 1.0, 1.0, 1.1] }, one, even, all);
    case("5. a 10 % step spread over three planes (190 planes)", 190, |p| grey(0.9f64.powf((p.clamp(95, 98) - 95) as f64 / 3.0)), one, even, all);
    case("6. the same step in a capture of four planes", 4, |p| grey(0.9f64.powf((p - 1) as f64 / 3.0)), one, even, all);
    case("7. the lamp flickers: every second plane 3.9 % dim", 190, |p| grey(if p % 2 == 0 { 0.961 } else { 1.0 }), one, even, all);
    case("8. the shutter changes at plane 96 and the light halves with it (the shutter recorded)", 190, |p| grey(if p < 96 { 1.0 } else { 0.5 }), |p| if p < 96 { 1 } else { 2 }, even, all);
    case("9. planes 90 to 109 missing, the light 30 % down after the gap", 190, |p| grey(if p < 90 { 1.0 } else { 0.7 }), one, even, |p| !(90..=109).contains(&p));
    case("10. one plane, its shots within 0.4 %", 1, |_| grey(1.0), one, |_| [1.0, 1.004, 1.0, 1.0], all);
    case("11. one plane, one shot 7 % off", 1, |_| grey(1.0), one, |_| [1.0, 0.93, 1.0, 1.0], all);
    case("12. 190 steady planes, one plane with one shot 7 % off (the gate divides it out)", 190, |_| grey(1.0), one, |p| if p == 5 { [1.0, 0.93, 1.0, 1.0] } else { [1.0; 4] }, all);
    case("13. one plane of 190 5 % dim (one flash weak), the rest steady", 190, |p| grey(if p == 40 { 0.95 } else { 1.0 }), one, even, all);
    case("14. two steps: 12 % at plane 20, 11 % at plane 170", 190, |p| grey(if p < 20 { 1.0 } else if p < 170 { 0.88 } else { 0.88 * 0.89 }), one, even, all);
    case("15. a 60-minute-old step: 5 % at plane 10, steady for 180 planes", 190, |p| grey(if p < 10 { 1.0 } else { 0.95 }), one, even, all);
}
