//! C5 step 1 on the night's real series (2026-12-10): the per-frame levels
//! `experiments/frontier-2026-12-10/exposure/lamp.py` read from sixty
//! identical 0.4 s RAWs a series. The check takes twenty frames (about
//! 40 s), so each test reads the first twenty.

use super::*;

const SETTLED: &str = include_str!(
    "../../../experiments/frontier-2026-12-10/exposure/results/lamp-series-2-lamp.json"
);
const RELIT: &str = include_str!(
    "../../../experiments/frontier-2026-12-10/exposure/results/lamp-series-3-lamp.json"
);

/// The whole-frame level of each fixture frame: the mean of its four CFA
/// plane means (the script measured each plane over the lit field).
fn levels(text: &str) -> Vec<f64> {
    let v: serde_json::Value = serde_json::from_str(text).unwrap();
    v["frames"]
        .as_array()
        .unwrap()
        .iter()
        .take(FRAMES)
        .map(|f| {
            ["R", "G1", "G2", "B"]
                .iter()
                .map(|k| f[k].as_f64().unwrap())
                .sum::<f64>()
                / 4.0
        })
        .collect()
}

/// Acceptance: a settled lamp (lamp-series-2, 04:15, on 2.4 h) reads under
/// 0.3 % rms; the series taken at the instant of a re-light after 1.8
/// minutes off (lamp-series-3, 04:30) reads over 1 %. Each is the other's
/// failing input: the settled bound fails on the re-lit series and the
/// re-lit bound on the settled one.
#[test]
fn settled_under_three_tenths_relit_over_one_percent() {
    let settled = steadiness(&levels(SETTLED)).unwrap();
    let relit = steadiness(&levels(RELIT)).unwrap();
    assert_eq!((settled.frames, relit.frames), (FRAMES, FRAMES));
    assert!(settled.rms < 0.003, "settled {settled:?}");
    assert!(settled.steady, "{}", settled.line());
    assert!(relit.rms > 0.01, "re-lit {relit:?}");
    assert!(!relit.steady, "{}", relit.line());
    // The controls: each bound fails on the other series.
    assert!(relit.rms >= 0.003);
    assert!(settled.rms <= 0.01);
    assert!(relit.line().starts_with("The lamp is not steady"));
    assert!(
        settled
            .line()
            .starts_with("Lamp steady to 0.04 % rms over 20 frames")
    );
}

/// Acceptance: a planted 2 % step in one frame of a real series is reported
/// as the largest step. Control first: unplanted, the series' own largest
/// step is elsewhere and an order of magnitude smaller.
#[test]
fn a_planted_two_percent_step_is_the_largest() {
    let base = levels(SETTLED);
    let clean = steadiness(&base).unwrap();
    let at = 12;
    assert_ne!(clean.largest_step_at, at, "{clean:?}");
    assert!(clean.largest_step < 0.002, "{clean:?}");
    // A step: the lamp 2 % brighter from frame `at` on.
    let mut stepped = base.clone();
    for v in &mut stepped[at..] {
        *v *= 1.02;
    }
    let s = steadiness(&stepped).unwrap();
    assert_eq!(s.largest_step_at, at, "{s:?}");
    assert!((s.largest_step - 0.02).abs() < 0.002, "{s:?}");
    assert!(
        s.trend > 0.01,
        "a brightening reads as a rising trend: {s:?}"
    );
    // A spike: one frame 2 % bright. Its step in and its step out are both
    // about 2 %; the larger is reported, and it touches the frame.
    let mut spiked = base;
    spiked[at] *= 1.02;
    let s = steadiness(&spiked).unwrap();
    assert!(
        s.largest_step_at == at || s.largest_step_at == at + 1,
        "{s:?}"
    );
    assert!((s.largest_step - 0.02).abs() < 0.002, "{s:?}");
}

/// The statistics on a known series, and what gives none.
#[test]
fn steadiness_arithmetic() {
    let s = steadiness(&[100.0, 101.0, 99.0, 100.0]).unwrap();
    // Median 100: 1.00, 1.01, 0.99, 1.00; mean 1, rms sqrt(0.0002 / 4).
    assert!((s.rms - (0.0002f64 / 4.0).sqrt()).abs() < 1e-12, "{s:?}");
    assert!((s.largest_step - 0.02).abs() < 1e-12);
    assert_eq!(s.largest_step_at, 2);
    assert_eq!((s.min, s.max), (0.99, 1.01));
    // A straight ramp of 1 % a frame over five frames: trend +4 %.
    let r = steadiness(&[100.0, 101.0, 102.0, 103.0, 104.0]).unwrap();
    assert!((r.trend - 0.04 / 1.02 * 1.0).abs() < 1e-9, "{r:?}");
    assert!(steadiness(&[1.0, 1.0]).is_none());
    assert!(steadiness(&[1.0, 0.0, 1.0]).is_none());
    assert!(steadiness(&[1.0, f64::NAN, 1.0]).is_none());
}

#[test]
fn names_sort_as_numbers() {
    let mut v = vec!["b-10.ARW", "b-2.ARW", "b-1.ARW", "DSC00003.ARW"];
    v.sort_by_key(|a| natural_key(a));
    assert_eq!(v, ["b-1.ARW", "b-2.ARW", "b-10.ARW", "DSC00003.ARW"]);
}

/// Review follow-up: frames whose headers state different exposures are
/// reported as such, never judged as a lamp. Control first: one exposure
/// (and frames whose header says nothing) gives no objection.
#[test]
fn mixed_exposures_are_said_not_judged() {
    let e = |shutter_s: f32, iso: u32, f_number: f32| {
        Some(Exposure {
            shutter_s: Some(shutter_s),
            iso: Some(iso),
            f_number: Some(f_number),
        })
    };
    let one = e(0.125, 100, 8.0);
    assert_eq!(mixed_exposures(&[one, one, None, one]), None);
    // A field one header leaves out is not a difference.
    let no_iso = Some(Exposure {
        iso: None,
        ..one.unwrap()
    });
    assert_eq!(mixed_exposures(&[one, no_iso]), None);
    let ladder = [one, one, e(0.25, 100, 8.0), one];
    let why = mixed_exposures(&ladder).unwrap();
    assert!(why.starts_with("The frames are not one exposure"), "{why}");
    assert!(why.contains("3 at 1/8 s ISO 100 f/8.0"), "{why}");
    assert!(why.contains("1 at 1/4 s ISO 100 f/8.0"), "{why}");
    assert!(mixed_exposures(&[one, e(0.125, 200, 8.0)]).is_some(), "ISO");
    assert!(
        mixed_exposures(&[one, e(0.125, 100, 11.0)]).is_some(),
        "aperture"
    );
}
