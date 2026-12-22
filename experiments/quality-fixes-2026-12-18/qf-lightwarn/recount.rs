//! qf-lightwarn, review round: kept checker lines read again by the present rules and words.
//!
//!     lightwarn-recount survey <dump dir> [<dump dir> ...]     one JSON line a capture
//!     lightwarn-recount replay <journal.jsonl> [...]           the live line each time it changes, and the last line
//!     lightwarn-recount cases                                  the review's fifteen made-up captures
//!
//! Built as an example of `strehl-cli` (copy to `crates/strehl-cli/examples/lightwarn-recount.rs`). A dump dir is the
//! independent review's (`reviews/qf-lightwarn/dump.rs`): `<key>.reading.jsonl`, the lines of the checker's own
//! `Tracker` over a capture, and `<key>.jsonl`, one line a frame with the lens position, which the checker's journal
//! has in `target` and is added here. No capture is opened.
use serde_json::{Value, json};
use strehl_cli::light_check::{self, Held, Tracker};
use strehl_core::light_steps::{Signature, percent};

fn lines(path: &str) -> Vec<Value> {
    std::fs::read_to_string(path)
        .unwrap()
        .lines()
        .filter_map(|l| serde_json::from_str(l).ok())
        .collect()
}

fn survey(dir: &str) {
    for v in lines(&format!("{dir}/summary.jsonl")) {
        let key = v["key"].as_str().unwrap();
        let mut j = lines(&format!("{dir}/{key}.reading.jsonl"));
        for f in lines(&format!("{dir}/{key}.jsonl")) {
            if f["used"] == true && f["member"] == 1 {
                for l in j.iter_mut().filter(|l| l["plane"] == f["plane"]) {
                    l["target"] = f["target"].clone();
                }
            }
        }
        let r = light_check::reading_of(j.iter(), None);
        let total = v["used"].as_u64().map(|n| n as usize);
        let mut colour = 0.0f64;
        for l in &j {
            for x in l["light"]["links"].as_array().into_iter().flatten() {
                if x[0]
                    .as_u64()
                    .unwrap()
                    .abs_diff(l["plane"].as_u64().unwrap())
                    == 1
                {
                    let s = |i: usize| x[3][i].as_f64();
                    colour = colour.max(
                        strehl_core::light_steps::Step {
                            joint: 0.0,
                            sites: [s(0), s(1), s(2), s(3)],
                            pairs: 0,
                        }
                        .colour(),
                    );
                }
            }
        }
        println!(
            "{}",
            json!({"key": key, "planes": r.planes, "before": v["words"], "after": r.words(), "live": r.live_words(),
                "line": light_check::line(&r, total), "colour_percent": 100.0 * colour,
                "window_percent": r.window.map(|w| percent(w.log)), "window": r.window.map(|w| [w.from, w.to]),
                "steps": r.steps.len(), "colour_steps": r.colour_steps.len(), "parts": r.parts})
        );
    }
}

fn replay(path: &str) {
    println!("== {}", path.rsplit(['/', '\\']).next().unwrap());
    let mut taken: Vec<Value> = Vec::new();
    let mut last = None;
    for l in lines(path) {
        if l["light"].is_null() {
            continue;
        }
        let plane = l["plane"].clone();
        taken.push(l);
        let live = light_check::reading_of(taken.iter(), None).live_words();
        if live != last {
            println!(
                "after plane {plane:>4}: {}",
                live.as_deref().unwrap_or("(nothing)")
            );
            last = live;
        }
    }
    let r = light_check::reading_of(taken.iter(), None);
    println!("end: {}", light_check::line(&r, None).unwrap_or_default());
}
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
        let l = t.push(
            p,
            frame(&g, shutter(p), light(p).map(|v| v * 2000.0)),
            |_| None,
        );
        lines.push(json!({"plane": p, "group_id": g, "members": 4, "verdict": "pass", "gains": gains(p), "light": l}));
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

// The review's cases (`reviews/qf-lightwarn/cases.rs`), as it wrote them.
fn cases() {
    let one = |_: u64| 1u64;
    let even = |_: u64| [1.0, 1.0, 1.0, 1.0];
    let all = |_: u64| true;
    let grey = |g: f64| [g; 4];
    case(
        "1. a drift of 8 % over 190 planes",
        190,
        |p| grey(1.08f64.powf((p - 1) as f64 / 189.0)),
        one,
        even,
        all,
    );
    case(
        "2. a drift of 0.35 % a plane over 190 planes (the light nearly doubles)",
        190,
        |p| grey(1.0035f64.powi(p as i32 - 1)),
        one,
        even,
        all,
    );
    case(
        "3. red falls 8 % between planes 95 and 96, green and blue steady",
        190,
        |p| {
            if p < 96 {
                [1.0; 4]
            } else {
                [0.92, 1.0, 1.0, 1.0]
            }
        },
        one,
        even,
        all,
    );
    case(
        "4. red falls 10 %, blue rises 10 % between planes 95 and 96",
        190,
        |p| {
            if p < 96 {
                [1.0; 4]
            } else {
                [0.9, 1.0, 1.0, 1.1]
            }
        },
        one,
        even,
        all,
    );
    case(
        "5. a 10 % step spread over three planes (190 planes)",
        190,
        |p| grey(0.9f64.powf((p.clamp(95, 98) - 95) as f64 / 3.0)),
        one,
        even,
        all,
    );
    case(
        "6. the same step in a capture of four planes",
        4,
        |p| grey(0.9f64.powf((p - 1) as f64 / 3.0)),
        one,
        even,
        all,
    );
    case(
        "7. the lamp flickers: every second plane 3.9 % dim",
        190,
        |p| grey(if p % 2 == 0 { 0.961 } else { 1.0 }),
        one,
        even,
        all,
    );
    case(
        "8. the shutter changes at plane 96 and the light halves with it (the shutter recorded)",
        190,
        |p| grey(if p < 96 { 1.0 } else { 0.5 }),
        |p| if p < 96 { 1 } else { 2 },
        even,
        all,
    );
    case(
        "9. planes 90 to 109 missing, the light 30 % down after the gap",
        190,
        |p| grey(if p < 90 { 1.0 } else { 0.7 }),
        one,
        even,
        |p| !(90..=109).contains(&p),
    );
    case(
        "10. one plane, its shots within 0.4 %",
        1,
        |_| grey(1.0),
        one,
        |_| [1.0, 1.004, 1.0, 1.0],
        all,
    );
    case(
        "11. one plane, one shot 7 % off",
        1,
        |_| grey(1.0),
        one,
        |_| [1.0, 0.93, 1.0, 1.0],
        all,
    );
    case(
        "12. 190 steady planes, one plane with one shot 7 % off (the gate divides it out)",
        190,
        |_| grey(1.0),
        one,
        |p| {
            if p == 5 {
                [1.0, 0.93, 1.0, 1.0]
            } else {
                [1.0; 4]
            }
        },
        all,
    );
    case(
        "13. one plane of 190 5 % dim (one flash weak), the rest steady",
        190,
        |p| grey(if p == 40 { 0.95 } else { 1.0 }),
        one,
        even,
        all,
    );
    case(
        "14. two steps: 12 % at plane 20, 11 % at plane 170",
        190,
        |p| {
            grey(if p < 20 {
                1.0
            } else if p < 170 {
                0.88
            } else {
                0.88 * 0.89
            })
        },
        one,
        even,
        all,
    );
    case(
        "15. a 60-minute-old step: 5 % at plane 10, steady for 180 planes",
        190,
        |p| grey(if p < 10 { 1.0 } else { 0.95 }),
        one,
        even,
        all,
    );
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    match args[0].as_str() {
        "survey" => args[1..].iter().for_each(|d| survey(d)),
        "replay" => args[1..].iter().for_each(|p| replay(p)),
        _ => cases(),
    }
}
