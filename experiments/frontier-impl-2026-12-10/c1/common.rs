// Golden output of the planner's pure functions on a recorded survey (lane c1).
use super::*;
use serde_json::Value;

fn code(n: u64, d: u64) -> u64 {
    (n << 16) | d
}
fn opts() -> Vec<u64> {
    let mut v: Vec<u64> = [250, 125, 60, 40, 25, 15, 8, 5, 4, 3].iter().map(|&d| code(1, d)).collect();
    v.extend([code(4, 10), code(5, 10), code(8, 10), code(1, 1), code(13, 10), code(16, 10), code(2, 1), code(25, 10), code(32, 10), code(4, 1), code(5, 1), code(8, 1)]);
    v
}

#[test]
fn golden_plan() {
    let survey: Value = serde_json::from_str(include_str!(
        "../../../experiments/subject-highlights-detail-2026-11-23/impl/rig/evidence/survey-pronotum.json"
    ))
    .unwrap();
    let mut out = String::new();
    let holds = [
        Held::default(),
        Held { exposure: true, ..Default::default() },
        Held { bounds: true, step: true, exposure: false, aperture: true },
    ];
    let body = BodyFirstFill { offered: opts(), longest: Some(Some(1.0)) };
    for h in holds {
        for b in [None, Some(body.clone())] {
            for marks in [None, Some((60000u16, 63000u16))] {
                out += &format!("fill {h:?} {b:?} {marks:?}: {:?}\n", fill!(&survey, h, marks, b.clone()));
            }
        }
    }
    let c = calibrated(&survey, None);
    out += &format!("calibrated {:?} {:?} {:?}\n", c.bounds, c.step, c.shutter);
    for cur in opts() {
        out += &format!("test {cur}: {:?}\n", test_pair!(&opts(), cur));
        for top in [0.01, 0.2, 0.6, 0.97] {
            out += &format!("survey {cur} {top}: {:?}\n", survey_pair!(&opts(), cur, Some(top)));
        }
        out += &format!("arms {cur}: {:?}\n", arms_at!(800, &[560, 1100, 2200], (37000.0, 45.0), cur, &opts(), (1500, 63000), |f: u64| -(f as f64) / 100.0));
    }
    std::fs::write(std::env::var("GOLDEN_OUT").unwrap(), out).unwrap();
}
