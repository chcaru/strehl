//! C1's rule against the measured figures (capture.md, exposure.md), each
//! with an input that must fail shown first.
use super::*;
use crate::capture_workspace::measure::{self, Held};
use crate::capture_workspace::plan::PlanIntent;
use serde_json::json;

/// Sony codes: numerator << 16 | denominator.
fn code(n: u64, d: u64) -> u64 {
    (n << 16) | d
}

/// The camera's third-stop series, 1/250 s to 30 s.
fn shutters() -> Vec<u64> {
    let mut v: Vec<u64> = [
        250, 200, 160, 125, 100, 80, 60, 50, 40, 30, 25, 20, 15, 13, 10, 8, 6, 5, 4, 3,
    ]
    .iter()
    .map(|&d| code(1, d))
    .collect();
    v.extend([
        code(4, 10),
        code(5, 10),
        code(6, 10),
        code(8, 10),
        code(1, 1),
        code(13, 10),
        code(16, 10),
        code(2, 1),
        code(25, 10),
        code(32, 10),
        code(4, 1),
        code(5, 1),
        code(6, 1),
        code(8, 1),
        code(10, 1),
        code(13, 1),
        code(15, 1),
        code(20, 1),
        code(25, 1),
        code(30, 1),
    ]);
    v
}

const ISOS: [u64; 12] = [50, 100, 125, 200, 320, 400, 500, 640, 800, 1000, 1600, 3200];

fn a7cr() -> Profile {
    let (p, error) = profile_for(
        Some("ILCE-7CR"),
        Path::new("Z:/no-such-folder/capture.json"),
    );
    assert_eq!(error, None);
    assert_eq!(p.from, ProfileFrom::Shipped("ILCE-7CR".into()));
    p
}

/// A survey at ISO 100, 1/4 s long frames, whose full exposure (body top at
/// 0.8) is `full_s` and whose body's lower quartile (green) collects
/// `e_per_s` electrons a second at the A7CR's 0.400 DN per electron.
fn survey(full_s: f64, e_per_s: f64) -> Value {
    let p25 = e_per_s * 0.400 * 0.25 / (15360.0 - 512.0);
    json!({
        "advice": {"accept": {"s": full_s, "code": code(2, 1)}, "suggested": "accept",
                   "highlight_pass": {"base_code": code(2, 1), "short_code": code(1, 60)}},
        "shutters": {"iso": 100, "long_effective_s": 0.25},
        "levels": [512.0, 15360.0],
        "body": {"g": {"p25": p25, "p50": 2.0 * p25}},
    })
}

fn probe(long_s: f64, short_s: f64, kept_b2: f64) -> Value {
    probe_se(long_s, short_s, kept_b2, 0.01)
}

/// A probe whose B2 kept carries one probe's error `se` (`kept_err`), in
/// the shape `strehl stillness probe` writes: the tile bootstrap alone
/// (`kept_se`) a fifth of it, as on the rig's probes (0.002-0.006 against
/// 0.024-0.034 in B2).
fn probe_se(long_s: f64, short_s: f64, kept_b2: f64, se: f64) -> Value {
    json!({"kind": "stillness-probe", "measured_unix_ms": 1_000_000u64,
           "captured_unix_ms": 990_000u64, "long_s": long_s, "short_s": short_s,
           "probe": {"kept": [kept_b2.sqrt(), kept_b2], "kept_se": [se / 5.0, se / 5.0],
                     "kept_err": [se, se], "inconclusive": false, "reasons": []},
           "long_placement": {"drift_rms": [0.03, 0.075]}})
}

fn decide_with(
    survey: &Value,
    profile: &Profile,
    probe: Option<&Value>,
    shots: u64,
    iso_now: u64,
) -> Result<Choice, String> {
    let s = shutters();
    decide(&Inputs {
        survey,
        shutters: &s,
        isos: &ISOS,
        iso_now: Some(iso_now),
        shots,
        profile,
        probe,
    })
}

/// exposure.md section 2: a 3.2 s group collects 1.4 times the light per
/// capture second of a 1 s group and 3.8 times that of a 1/4 s group; the
/// shutter is open 22 / 33 / 56 / 72 / 81 / 84 % of the time at 1/4, 0.4, 1,
/// 2, 3.2 and 4 s.
#[test]
fn light_per_capture_second_matches_the_record() {
    let check = |c: &Cadence| -> Result<(), String> {
        let d = |t: f64| c.duty(t, 4);
        let (a, b) = (d(3.2) / d(1.0), d(3.2) / d(0.25));
        if !(1.35..=1.45).contains(&a) {
            return Err(format!("3.2 s over 1 s: {a:.3}"));
        }
        if !(3.65..=3.95).contains(&b) {
            return Err(format!("3.2 s over 1/4 s: {b:.3}"));
        }
        for (t, want) in [
            (0.25, 0.22),
            (0.4, 0.33),
            (1.0, 0.56),
            (2.0, 0.72),
            (3.2, 0.81),
            (4.0, 0.84),
        ] {
            if (d(t) - want).abs() > 0.015 {
                return Err(format!("open at {t} s: {:.3} against {want}", d(t)));
            }
        }
        Ok(())
    };
    // Inputs that must fail: no overhead (every shutter alike), no group
    // floor (the 1/4 s group too short), and the profile-less default.
    let none = Cadence {
        overhead_s_per_shot: 0.0,
        group_floor_s: 0.0,
        single_overhead_s: None,
    };
    assert!(check(&none).unwrap_err().contains("over 1 s"));
    let no_floor = Cadence {
        group_floor_s: 0.0,
        ..a7cr().exposure.cadence
    };
    assert!(check(&no_floor).unwrap_err().contains("over 1/4 s"));
    assert!(check(&ExposureProfile::conservative().cadence).is_err());
    // The shipped profile.
    let c = a7cr().exposure.cadence;
    assert_eq!(check(&c), Ok(()));
    let (a, b) = (
        c.duty(3.2, 4) / c.duty(1.0, 4),
        c.duty(3.2, 4) / c.duty(0.25, 4),
    );
    assert!(
        (a - 1.43).abs() < 0.01 && (b - 3.70).abs() < 0.01,
        "{a} {b}"
    );
    // A single RAW takes T + 1.6 s; a group 4 T + 3.1 s from 0.4 s up.
    assert!((c.seconds(1.0, 1) - 2.6).abs() < 1e-9);
    assert!((c.seconds(3.2, 4) - 15.92).abs() < 1e-9);
    assert!((c.seconds(0.25, 4) - 4.6).abs() < 1e-9);
}

/// The profile is data: the shipped one, the user's own beside
/// `capture.json` for their camera, else the conservative default.
#[test]
fn the_profile_is_data_with_a_by_hand_file_and_a_default() {
    let p = a7cr().exposure;
    assert_eq!((p.base_iso, p.low_noise_from_iso), (Some(100), Some(400)));
    assert_eq!(p.shutter_max_s, 4.0);
    assert_eq!(p.gain(100), Some(0.400));
    // 0.400 at 100 and 1.287 at 320 interpolate to 1.005 at ISO 250.
    assert!((p.gain(250).unwrap() - 1.0048).abs() < 1e-3);
    assert!(
        (p.gain(6400).unwrap() - 26.32).abs() < 1e-2,
        "proportional past the end"
    );
    assert_eq!(p.read_noise(100), Some(3.3));
    assert_eq!(
        p.read_noise(1000),
        Some(1.30),
        "nearest of the low-noise side"
    );
    assert_eq!(p.read_noise(250), Some(2.98), "nearest of the base side");
    // ISOs between the base and the low-noise switch are never offered.
    let isos: Vec<u64> = p.isos(&ISOS, Some(100));
    assert_eq!(isos, vec![100, 400, 500, 640, 800, 3200]);
    // Unknown camera: the ISO as set, 4 T + 4 s, the 1.3 s cap.
    let dir = tempfile::tempdir().unwrap();
    let json = dir.path().join("capture.json");
    let (other, error) = profile_for(Some("ILCE-7RM5"), &json);
    assert_eq!(
        (other.from.clone(), error),
        (ProfileFrom::Conservative, None)
    );
    assert_eq!(other.exposure.isos(&ISOS, Some(800)), vec![800]);
    assert_eq!(other.exposure.shutter_max_s, measure::LONG_MAX_S);
    assert!((other.exposure.cadence.seconds(1.0, 4) - 8.0).abs() < 1e-9);
    // The user's own, for their camera; another camera's file is not used.
    let mine = r#"{"model":"ILCE-7RM5","exposure":{"cadence":{"overhead_s_per_shot":0.5},
        "shutter_max_s":2.0}}"#;
    std::fs::write(dir.path().join(PROFILE_FILE), mine).unwrap();
    let (by_hand, error) = profile_for(Some("ILCE-7RM5"), &json);
    assert_eq!(error, None);
    assert!(matches!(by_hand.from, ProfileFrom::ByHand(_)));
    assert_eq!(by_hand.exposure.shutter_max_s, 2.0);
    assert_eq!(by_hand.label(), "your profile (capture-camera.json)");
    let (shipped, _) = profile_for(Some("ILCE-7CR"), &json);
    assert_eq!(shipped.from, ProfileFrom::Shipped("ILCE-7CR".into()));
    // A file that does not read says so and is not used.
    std::fs::write(
        dir.path().join(PROFILE_FILE),
        r#"{"exposure":{"shutter_max_s":-1}}"#,
    )
    .unwrap();
    let (fallback, error) = profile_for(Some("ILCE-7CR"), &json);
    assert_eq!(fallback.from, ProfileFrom::Shipped("ILCE-7CR".into()));
    assert!(error.unwrap().contains("not used"));
}

/// C1 spec 3 and the brief: with a probe that says the long exposure loses
/// detail, the plan does not choose it.
#[test]
fn the_stillness_limit_holds_the_rule() {
    let p = a7cr();
    // A bright subject whose full exposure is far past the cap.
    let s = survey(10.0, 50_000.0);
    // The control first: a still stand (the probe keeps everything: no
    // loss to act on) and the assumed quiet stand both take the cap, so
    // "not 4 s" would fail there.
    let still = probe(4.0, 0.5, 1.0);
    for c in [
        decide_with(&s, &p, Some(&still), 4, 100).unwrap(),
        decide_with(&s, &p, None, 4, 100).unwrap(),
    ] {
        assert_eq!((c.chosen.shutter, c.chosen.iso), (code(4, 1), 100), "{c:?}");
    }
    // The probe says 4 s keeps 0.6 of B2 against 1/2 s: the rule backs off
    // to where the light no longer pays for the blur (1.6 s: 2 s is the
    // optimum, and 1.6 s is within 3 % of it).
    let shaky = probe(4.0, 0.5, 0.6);
    let c = decide_with(&s, &p, Some(&shaky), 4, 100).unwrap();
    assert!(c.chosen.seconds < 3.0, "{:?}", c.chosen);
    assert_eq!(c.chosen.shutter, code(16, 10));
    assert!(
        c.chosen.kept > 0.75 && c.chosen.kept < 0.85,
        "{}",
        c.chosen.kept
    );
    assert!(
        c.stillness
            .starts_with("probe: 0.600 +- 0.010 of B2 kept at 4.0 s")
    );
    assert!(!c.extrapolated);
    // A probe at 1 s extrapolates to the longer shutters, and says so.
    let short_probe = probe_se(1.0, 0.125, 0.97, 0.005);
    let c = decide_with(&s, &p, Some(&short_probe), 4, 100).unwrap();
    assert!(c.extrapolated && c.chosen.seconds > 1.0);
    // A probe that does not read is the quiet stand, and the words say so.
    let broken = json!({"long_s": 4.0});
    let c = decide_with(&s, &p, Some(&broken), 4, 100).unwrap();
    assert!(c.stillness.starts_with("assumed") && c.stillness.ends_with("the probe did not read"));
}

/// The root's ruling on the reworked probe: an inconclusive probe is no
/// probe (the fallback, the reason shown), and the rule does not act on a
/// loss within two of the probe's own stated sigmas (read from the result).
#[test]
fn an_inconclusive_or_insignificant_probe_is_no_probe() {
    let p = a7cr();
    let s = survey(10.0, 50_000.0);
    // Control: a loss of 0.4 with a sigma of 0.01 is acted on.
    let acted = decide_with(&s, &p, Some(&probe_se(4.0, 0.5, 0.6, 0.01)), 4, 100).unwrap();
    assert_eq!(acted.chosen.shutter, code(16, 10));
    // The same probe marked inconclusive as `strehl stillness probe` marks
    // it (`probe.inconclusive`, the reasons in `probe.reasons`), with and
    // without a reason.
    for reasons in [
        json!(["a flat loss of 4.1 % in both bands (a focus change or a level offset)"]),
        json!([]),
    ] {
        let mut v = probe_se(4.0, 0.5, 0.6, 0.01);
        v["probe"]["inconclusive"] = json!(true);
        v["probe"]["reasons"] = reasons.clone();
        assert!(inconclusive(&v).is_some(), "{reasons}");
        let c = decide_with(&s, &p, Some(&v), 4, 100).unwrap();
        assert_eq!(c.chosen.shutter, code(4, 1), "the fallback: {reasons}");
        assert!(
            c.stillness.contains("the probe was inconclusive ("),
            "{}",
            c.stillness
        );
    }
    // Shapes the probe does not write are not read: a top-level flag, a
    // string, a verdict (the lane's guesses before the field existed).
    for mark in [
        json!({"inconclusive": true}),
        json!({"verdict": "inconclusive"}),
    ] {
        let mut v = probe_se(4.0, 0.5, 0.6, 0.01);
        for (k, x) in mark.as_object().unwrap() {
            v[k] = x.clone();
        }
        assert_eq!(inconclusive(&v), None, "{mark}");
    }
    // `probe.inconclusive: false` is a conclusive probe (the helper's).
    assert_eq!(inconclusive(&probe_se(4.0, 0.5, 0.6, 0.01)), None);
    assert!(c_reason_shown(&s, &p));
    // A loss of 0.4 with a stated sigma of 0.25 (two sigmas 0.5) is not
    // acted on; the same loss with sigma 0.15 (0.3) is.
    let noisy = decide_with(&s, &p, Some(&probe_se(4.0, 0.5, 0.6, 0.25)), 4, 100).unwrap();
    assert_eq!(noisy.chosen.shutter, code(4, 1));
    assert!(
        noisy.stillness.contains("within 2 of its sigmas (0.500)"),
        "{}",
        noisy.stillness
    );
    let sure = decide_with(&s, &p, Some(&probe_se(4.0, 0.5, 0.6, 0.15)), 4, 100).unwrap();
    assert_eq!(sure.chosen.shutter, code(16, 10));
    // A probe that states no error is not used: one from before
    // `kept_err` existed carries only the tile bootstrap, which is not one
    // probe's error.
    let mut bare = probe(4.0, 0.5, 0.6);
    bare["probe"].as_object_mut().unwrap().remove("kept_err");
    assert!(bare["probe"]["kept_se"][1].is_f64());
    let c = decide_with(&s, &p, Some(&bare), 4, 100).unwrap();
    assert!(c.stillness.ends_with("the probe states no error"));
}

/// The second review of c3c2: the sigma is one probe's error (`kept_err`),
/// not the tile bootstrap (`kept_se`, a few times smaller). A loss of 0.08
/// in B2 at 4 s with `kept_se` 0.009 and `kept_err` 0.045 is within two
/// errors: the rule must not act on it. Read as `kept_se`, it would (two of
/// those are 0.018).
#[test]
fn the_sigma_is_one_probes_error_not_the_tile_bootstrap() {
    let p = a7cr();
    let s = survey(10.0, 50_000.0);
    // Control: the same loss with an error that puts it past two sigmas
    // moves the choice off 4 s, so "4 s" below is the sigma's doing.
    let sure = decide_with(&s, &p, Some(&probe_se(4.0, 0.5, 0.92, 0.02)), 4, 100).unwrap();
    assert_eq!(sure.chosen.shutter, code(32, 10), "{:?}", sure.chosen);
    assert!(
        sure.stillness
            .starts_with("probe: 0.920 +- 0.020 of B2 kept at 4.0 s"),
        "{}",
        sure.stillness
    );
    let v = probe_se(4.0, 0.5, 0.92, 0.045);
    assert!((v["probe"]["kept_se"][1].as_f64().unwrap() - 0.009).abs() < 1e-12);
    let c = decide_with(&s, &p, Some(&v), 4, 100).unwrap();
    assert_eq!(c.chosen.shutter, code(4, 1), "{:?}", c.chosen);
    assert!(
        c.stillness.contains("within 2 of its sigmas (0.090)"),
        "{}",
        c.stillness
    );
}

/// The fallback's words name the reason in the readout's rows too.
fn c_reason_shown(s: &Value, p: &Profile) -> bool {
    let mut v = probe(4.0, 0.5, 0.6);
    v["probe"]["inconclusive"] = json!(true);
    v["probe"]["reasons"] = json!(["a level offset", "tiles disagree"]);
    let c = decide_with(s, p, Some(&v), 4, 100).unwrap();
    c.rows()
        .iter()
        .any(|r| r[2].contains("inconclusive (a level offset)"))
}

/// C1 spec 4: without a probe the quiet curve measured on 2026-12-10.
#[test]
fn without_a_probe_the_quiet_curve() {
    // The curve itself (and a wrong reading fails the comparison).
    for (t, want) in [
        (0.25, 1.0),
        (0.4, 1.0),
        (1.0, 0.987),
        (3.2, 0.982),
        (4.0, 0.975),
        (15.0, 0.86),
    ] {
        assert!((quiet(t) - want).abs() < 1e-9, "{t}");
    }
    assert!(
        (quiet(2.0) - 0.987).abs() > 1e-4,
        "interpolated, not a step"
    );
    assert!(quiet(30.0) < 0.86 && quiet(30.0) > 0.0);
    let c = decide_with(&survey(3.0, 50_000.0), &a7cr(), None, 4, 100).unwrap();
    assert!(c.stillness.starts_with("assumed"));
    assert_eq!(c.stillness_unix_ms, None);
    // The full exposure is 3 s: 2.5 s is the longest offered under it.
    assert_eq!((c.chosen.shutter, c.chosen.iso), (code(25, 10), 100));
    assert!((c.full_s - 3.0).abs() < 1e-9);
}

/// C1 spec 2: ISO 400 at the same shutter only where the body's top stays
/// under 0.8 there (a full exposure two stops past the cap); ISO 125-320
/// never. Read noise matters only for dark tones.
#[test]
fn the_low_noise_iso_only_where_the_body_does_not_clip_there() {
    let p = a7cr();
    // Control: a bright subject two stops past the cap takes ISO 100 at
    // 4 s (read noise is nothing at 50,000 electrons a second).
    let bright = decide_with(&survey(20.0, 50_000.0), &p, None, 4, 100).unwrap();
    assert_eq!(
        (bright.chosen.shutter, bright.chosen.iso),
        (code(4, 1), 100)
    );
    // A dark one (20 electrons a second in its lower quartile): ISO 400 at
    // the same 4 s (1.4 e- against 3.3).
    let dark = decide_with(&survey(20.0, 20.0), &p, None, 4, 100).unwrap();
    assert_eq!(
        (dark.chosen.shutter, dark.chosen.iso),
        (code(4, 1), 400),
        "{dark:?}"
    );
    // ISO 100 at 4 s keeps 1 / (1 + 3.3^2 / 80) = 0.880 of the read-limited
    // term; ISO 400 keeps 1 / (1 + 1.4^2 / 80) = 0.976.
    assert!(
        (dark.chosen.read - 1.0 / (1.0 + 1.96 / 80.0)).abs() < 1e-3,
        "{dark:?}"
    );
    assert!(1.0 / (1.0 + 3.3f64.powi(2) / 80.0) < 0.9);
    assert!((dark.electrons_per_s.unwrap() - 20.0).abs() < 1e-6);
    // A full exposure of 10 s: ISO 400 only up to 2.5 s.
    let c = decide_with(&survey(10.0, 20.0), &p, None, 4, 100).unwrap();
    assert!(c.chosen.iso == 100 || c.chosen.seconds <= 2.55, "{c:?}");
    for iso in [125, 200, 320] {
        assert!(c.chosen.iso != iso && c.next.as_ref().unwrap().iso != iso);
    }
    // The same at a survey taken at ISO 800: the full exposure at ISO 100
    // is eight times the survey's.
    let mut at800 = survey(10.0 / 8.0, 50_000.0);
    at800["shutters"]["iso"] = json!(800);
    let c = decide_with(&at800, &p, None, 4, 800).unwrap();
    assert!((c.full_s - 10.0).abs() < 1e-9 && c.full_iso == 100);
    assert_eq!((c.chosen.shutter, c.chosen.iso), (code(4, 1), 100));
}

/// The fallbacks: no gain data, no four-shot mode, no profile.
#[test]
fn the_fallbacks_still_give_a_plan() {
    let s = survey(3.0, 50_000.0);
    // No gain data in the profile: the ISO as set, read noise left out.
    let no_gain = Profile {
        from: ProfileFrom::Conservative,
        exposure: ExposureProfile {
            sensor: Vec::new(),
            base_iso: Some(100),
            ..a7cr().exposure
        },
    };
    let c = decide_with(&s, &no_gain, None, 4, 200).unwrap();
    assert_eq!(c.chosen.iso, 200, "the ISO as set");
    assert_eq!(c.electrons_per_s, None);
    assert!(c.notes.iter().any(|n| n.contains("no gain data")));
    assert_eq!(c.chosen.read, 1.0);
    // ISO 200 halves the full exposure: 1.5 s, so 1.3 s.
    assert_eq!(c.chosen.shutter, code(13, 10));
    // A camera with no four-shot mode: single RAWs at T + 1.6 s, no groups
    // to place.
    let one = decide_with(&s, &a7cr(), None, 1, 100).unwrap();
    assert!(
        one.chosen.shutter == code(25, 10)
            && (one.chosen.duty - one.chosen.seconds / (one.chosen.seconds + 1.6)).abs() < 1e-9,
        "{:?}",
        one.chosen
    );
    assert_eq!(one.shares, None);
    // No profile at all: the calibration's 1.3 s cap and 4 T + 4 s.
    let none = Profile {
        from: ProfileFrom::Conservative,
        exposure: ExposureProfile::conservative(),
    };
    let c = decide_with(&s, &none, None, 4, 100).unwrap();
    assert_eq!((c.chosen.shutter, c.chosen.iso), (code(13, 10), 100));
    assert!(
        (c.chosen.duty - 1.3 / 2.3).abs() < 0.02,
        "{}",
        c.chosen.duty
    );
    assert_eq!(c.profile, "no camera profile");
    // No full exposure measured: no choice, and why.
    let e = decide_with(&json!({}), &a7cr(), None, 4, 100).unwrap_err();
    assert!(e.contains("no full exposure"));
    // Nothing offered under the full exposure: no choice.
    let e = decide_with(&survey(0.001, 50_000.0), &a7cr(), None, 4, 100).unwrap_err();
    assert!(e.contains("no offered shutter"), "{e}");
}

/// Within 3 % of the best the shorter shutter is taken.
#[test]
fn ties_take_the_shorter_shutter() {
    let free = Profile {
        from: ProfileFrom::Conservative,
        exposure: ExposureProfile {
            cadence: Cadence {
                overhead_s_per_shot: 0.0,
                group_floor_s: 0.0,
                single_overhead_s: None,
            },
            ..a7cr().exposure
        },
    };
    // Control: with the camera's overhead the longest pays (no tie).
    let paid = decide_with(&survey(4.0, 50_000.0), &a7cr(), None, 4, 100).unwrap();
    assert_eq!(paid.chosen.shutter, code(4, 1));
    // Without overhead every shutter collects alike: only the quiet
    // curve's 2.5 % separates them, so the shortest offered wins.
    // (Read noise made nothing by a very bright body.)
    let c = decide_with(&survey(4.0, 5.0e7), &free, None, 4, 100).unwrap();
    assert_eq!(c.chosen.shutter, code(1, 250), "{:?}", c.chosen);
    assert!(c.next_pct.unwrap() < 0.1);
}

/// C1 spec 6: the share of groups expected to have a member past a quarter
/// and half a photosite, against the record (5 % past half at 1/4 s, 0-18 %
/// at 1 s, 15-36 % at 2-3.2 s).
#[test]
fn the_expected_displaced_groups() {
    let [q, h] = placement_shares(0.25, 1.0);
    assert!((0.02..=0.10).contains(&h) && q > h, "{q} {h}");
    let [_, h] = placement_shares(1.0, 1.0);
    assert!((0.0..=0.18).contains(&h), "{h}");
    let [_, h] = placement_shares(3.2, 1.0);
    // The Gaussian model reads high at the long end (ARGUED, recorded).
    assert!((0.15..=0.45).contains(&h), "{h}");
    // A stiller stand (half the drift) halves the spread.
    let [_, h2] = placement_shares(3.2, 0.5);
    assert!(h2 < h / 2.0);
    // A probe's long group scales it; single shots have none.
    let c = decide_with(
        &survey(10.0, 50_000.0),
        &a7cr(),
        Some(&probe(4.0, 0.5, 0.9)),
        4,
        100,
    )
    .unwrap();
    assert!(c.shares_from.contains("scaled"), "{}", c.shares_from);
    assert!(c.shares.unwrap()[1] > 0.0);
}

/// C1 spec 7: the survey's highlight groups follow the chosen ISO, and a
/// rung not shorter than the base is dropped.
#[test]
fn highlight_groups_follow_the_iso() {
    let mut s = survey(20.0, 20.0);
    s["advice"]["suggested"] = json!("highlight_pass");
    s["advice"]["ladder"] = json!({"codes": [code(1, 15), code(1, 60)]});
    let c = decide_with(&s, &a7cr(), None, 4, 100).unwrap();
    assert_eq!(c.chosen.iso, 400);
    // 1/15 s and 1/60 s at ISO 100 are 1/60 s and 1/250 s at ISO 400.
    assert_eq!(
        (c.highlight, c.ladder.clone()),
        (Some(code(1, 60)), vec![code(1, 250)])
    );
    assert_eq!(c.every, 2);
    // A rung at the base or longer is dropped (here every rung).
    // (30 s and 20 s at ISO 100 are 8 s and 5 s at ISO 400, past the 4 s base.)
    s["advice"]["ladder"] = json!({"codes": [code(30, 1), code(20, 1)]});
    let c = decide_with(&s, &a7cr(), None, 4, 100).unwrap();
    assert_eq!((c.highlight, c.ladder.len()), (None, 0));
    // Without a highlight suggestion, no groups.
    let c = decide_with(&survey(20.0, 20.0), &a7cr(), None, 4, 100).unwrap();
    assert_eq!(c.highlight, None);
}

/// The recorded survey of the pronotum (2026-11-23,
/// `experiments/subject-highlights-detail-2026-11-23/impl/rig/evidence/survey-pronotum.json`).
pub(crate) fn recorded() -> Value {
    serde_json::from_str(include_str!(
        "../../../experiments/subject-highlights-detail-2026-11-23/impl/rig/evidence/survey-pronotum.json"
    ))
    .unwrap()
}

/// The rule's choice replaces the advice in a fill, and nothing when the
/// owner holds the exposure.
#[test]
fn the_choice_replaces_the_advice_in_a_fill() {
    let survey = recorded();
    let c = decide_with(&survey, &a7cr(), None, 4, 100).unwrap();
    // The survey's full exposure is 2.24 s: 2 s at ISO 100, its 1/25 s
    // highlight groups kept.
    assert_eq!((c.chosen.shutter, c.chosen.iso), (code(2, 1), 100));
    assert_eq!(c.highlight, Some(code(1, 25)));
    let (mut intents, mut set, _) = measure::fill(&survey, Held::default(), None);
    let before = intents.clone();
    assert!(apply(&c, &mut intents, &mut set));
    assert_eq!(intents.len(), before.len());
    assert!(intents.contains(&PlanIntent::UseExposure {
        iso: 100,
        shutter: code(2, 1),
        highlight: Some(code(1, 25)),
        ladder: Vec::new(),
        every: 2,
    }));
    assert!(
        !intents
            .iter()
            .any(|i| matches!(i, PlanIntent::UseAdvice { .. }))
    );
    assert!(
        set.iter()
            .any(|w| w.starts_with("the exposure by capture time, 2 s at ISO 100"))
    );
    // Held: nothing to replace.
    let held = Held {
        exposure: true,
        ..Held::default()
    };
    let (mut intents, mut set, _) = measure::fill(&survey, held, None);
    let before = (intents.clone(), set.clone());
    assert!(!apply(&c, &mut intents, &mut set));
    assert_eq!((intents, set), before);
    // The readout's rows and the Exposure step's line.
    let rows = c.rows();
    assert_eq!(rows[0][0], "By capture time");
    assert!(
        rows[0][1].starts_with("2 s at ISO 100: shutter open 72 %"),
        "{}",
        rows[0][1]
    );
    assert!(rows[1][2].starts_with("assumed: a quiet stand"));
    assert!(rows.iter().any(|r| r[0] == "Next best"));
    let line = c.line(0);
    assert!(
        line.contains("past half") && line.contains("Next: "),
        "{line}"
    );
}

/// Off is the planner as it was: on the recorded survey, the fill under the
/// default switches is `fill_with`'s, for every held field and with "Body
/// first" on or off.
#[test]
fn switch_off_the_recorded_plan_is_unchanged() {
    use crate::capture_workspace::plan_settings::PlanSettings;
    let survey = recorded();
    let off = PlanSettings::default();
    let some_rule: Result<Choice, String> = decide_with(&survey, &a7cr(), None, 4, 100);
    let body = || measure::BodyFirstFill {
        offered: shutters(),
        longest: Some(Some(1.0)),
    };
    for held in [
        Held::default(),
        Held {
            exposure: true,
            ..Held::default()
        },
        Held {
            bounds: true,
            step: true,
            exposure: false,
            aperture: true,
        },
    ] {
        for body_on in [false, true] {
            let b = || body_on.then(body);
            let today = measure::fill_with(&survey, held, None, b());
            // Even with a rule's choice at hand, the default switches ignore it.
            for rule in [None, Some(&some_rule)] {
                assert_eq!(
                    measure::plan_fill(&survey, held, None, b(), &off, rule),
                    today,
                    "{held:?} body {body_on}"
                );
            }
        }
    }
    // The control: with the switch on the same fill differs (the exposure).
    let mut on = PlanSettings::default();
    on.plan.exposure = crate::capture_workspace::plan_settings::ExposureRule::ByCaptureTime;
    let changed = measure::plan_fill(&survey, Held::default(), None, None, &on, Some(&some_rule));
    assert_ne!(
        changed,
        measure::fill_with(&survey, Held::default(), None, None)
    );
    // With "Body first" on, the rule stays out and says so.
    let (_, set, _) = measure::plan_fill(
        &survey,
        Held::default(),
        None,
        Some(body()),
        &on,
        Some(&some_rule),
    );
    assert!(
        set.iter()
            .any(|w| w == "not by capture time: Body first is on")
    );
}

/// The desktop with the switch off and on, on the Plan fixture's calibrated
/// pass (`plan+readout`).
fn fixture_workspace(
    on: bool,
) -> (
    tempfile::TempDir,
    crate::capture_workspace::CaptureWorkspace,
) {
    let dir = tempfile::tempdir().unwrap();
    if on {
        std::fs::write(
            dir.path().join("capture-plan.json"),
            r#"{"plan":{"exposure":"by-capture-time"}}"#,
        )
        .unwrap();
    }
    let mut ws =
        crate::capture_workspace::CaptureWorkspace::new(Some(dir.path().join("capture.json")));
    ws.load_fixture("plan+readout").unwrap();
    (dir, ws)
}

#[test]
fn the_desktop_computes_and_shows_the_rule_only_behind_its_switch() {
    let now = std::time::Instant::now();
    // Off: nothing computed, no row, the markers as the survey gives them,
    // and the snapshot says null. The coherent width (ruling 2) is not shown
    // either: the plan does not use it.
    let (_dir, ws) = fixture_workspace(false);
    let s = ws.snapshot_typed();
    assert_eq!(ws.pass.facts.exposure_rule, None);
    let v = ws.pass_view(&s, now);
    assert_eq!((v.values.iso, v.exposure_rule.clone()), (None, None));
    assert!(
        !v.rows
            .iter()
            .any(|r| r[0] == "By capture time" || r[0] == "Coherent width")
    );
    assert!(
        v.rows.iter().any(|r| r[0] == "Stillness"),
        "other rows stay"
    );
    assert!(ws.snapshot()["tools"]["calibration"]["exposure_rule"].is_null());
    // On: the fixture's full exposure is 1.29 s; its camera offers up to 1 s.
    let (_dir, ws) = fixture_workspace(true);
    let s = ws.snapshot_typed();
    let Some(Ok(choice)) = &ws.pass.facts.exposure_rule else {
        panic!("{:?}", ws.pass.facts.exposure_rule);
    };
    assert_eq!(
        (choice.chosen.shutter, choice.chosen.iso),
        (code(1, 1), 100)
    );
    assert_eq!(choice.profile, "ILCE-7CR profile");
    let v = ws.pass_view(&s, now);
    assert_eq!(
        (v.values.shutter, v.values.iso),
        (Some(code(1, 1)), Some(100))
    );
    assert!(v.rows.iter().any(|r| r[0] == "By capture time"));
    assert!(v.exposure_rule.is_some());
    let snap = ws.snapshot();
    assert_eq!(
        snap["tools"]["calibration"]["exposure_rule"]["choice"]["chosen"]["shutter"],
        json!(code(1, 1))
    );
    assert_eq!(
        snap["tools"]["calibration"]["plan_settings"]["plan"]["exposure"],
        "by-capture-time"
    );
}

/// The probe after the fill holds the rule: a probe that says the plan's
/// shutter loses detail puts a shorter one in the fill queue; a still one,
/// an exposure the owner holds, or a probe of RAWs taken before the pass
/// (analysed after it), puts nothing.
#[test]
fn a_probe_after_the_fill_holds_the_rule() {
    let now_ms = || {
        std::time::SystemTime::now()
            .duration_since(std::time::UNIX_EPOCH)
            .unwrap()
            .as_millis() as u64
    };
    let taken_at = std::cell::Cell::new(None::<u64>);
    let measured_now = |kept: f64| {
        let mut v = probe_se(1.0, 0.125, kept, 0.01);
        v["measured_unix_ms"] = json!(now_ms());
        v["captured_unix_ms"] = json!(taken_at.get().unwrap_or_else(now_ms));
        v
    };
    let run = |kept: f64, held: bool| {
        let (_dir, mut ws) = fixture_workspace(true);
        let s = ws.snapshot_typed();
        ws.pass.finished = Some(std::time::SystemTime::now());
        ws.held.exposure = held;
        ws.fill_queue.clear();
        ws.pass.facts.stillness = Some(measured_now(kept));
        ws.rule_after_probe(&s);
        let shutter = match &ws.pass.facts.exposure_rule {
            Some(Ok(c)) => c.chosen.shutter,
            other => panic!("{other:?}"),
        };
        (shutter, ws.fill_queue.iter().cloned().collect::<Vec<_>>())
    };
    // Control: a still stand changes nothing.
    let (shutter, queued) = run(1.0, false);
    assert_eq!((shutter, queued.len()), (code(1, 1), 0));
    // 1 s keeps 0.5 of B2 against 1/8 s: a shorter shutter is queued.
    let (shutter, queued) = run(0.5, false);
    assert!(effective(shutter).unwrap() < 1.0, "{shutter}");
    assert!(
        matches!(queued.as_slice(), [PlanIntent::UseExposure { shutter: q, .. }] if *q == shutter)
    );
    // Held by the owner: the readout follows the probe, the plan does not.
    let (shutter, queued) = run(0.5, true);
    assert!(effective(shutter).unwrap() < 1.0 && queued.is_empty());
    // The same shaky probe of RAWs taken before the pass began: no probe
    // this calibration, so nothing moves (by `measured_unix_ms` it would).
    taken_at.set(Some(now_ms() - 3_600_000));
    let (shutter, queued) = run(0.5, false);
    assert_eq!((shutter, queued.len()), (code(1, 1), 0));
}

/// The readout's "measured n min ago" is the RAWs' time, not the analysis
/// time.
#[test]
fn the_probe_is_as_old_as_its_raws() {
    let p = a7cr();
    let s = survey(10.0, 50_000.0);
    let v = probe_se(4.0, 0.5, 0.6, 0.01);
    let c = decide_with(&s, &p, Some(&v), 4, 100).unwrap();
    assert_eq!(c.stillness_unix_ms, Some(990_000));
    assert!(c.line(990_000 + 5 * 60_000).contains(", 5 min ago"));
    // Without `captured_unix_ms` (an older probe): the analysis time.
    let mut old = v.clone();
    old.as_object_mut().unwrap().remove("captured_unix_ms");
    let c = decide_with(&s, &p, Some(&old), 4, 100).unwrap();
    assert_eq!(c.stillness_unix_ms, Some(1_000_000));
}
