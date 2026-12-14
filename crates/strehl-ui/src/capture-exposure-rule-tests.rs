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
        "advice": {"accept": {"s": full_s, "code": code(1, 1)}, "suggested": "accept",
                   "highlight_pass": {"base_code": code(2, 1), "short_code": code(1, 60)}},
        "shutters": {"iso": 100, "long_effective_s": 0.25},
        "levels": [512.0, 15360.0],
        "body": {"g": {"p25": p25, "p50": 2.0 * p25}},
    })
}

fn probe(long_s: f64, short_s: f64, kept_b2: f64) -> Value {
    probe_se(long_s, short_s, kept_b2, 0.01)
}

/// A probe whose B2 kept carries its own error `se` (tiles `kept_se` and
/// members `kept_members_se`, in quadrature), in the shape `strehl
/// stillness probe` writes, and states the same as its `kept_err`.
fn probe_se(long_s: f64, short_s: f64, kept_b2: f64, se: f64) -> Value {
    json!({"kind": "stillness-probe", "measured_unix_ms": 1_000_000u64,
           "captured_unix_ms": 990_000u64, "long_s": long_s, "short_s": short_s,
           "probe": {"kept": [kept_b2.sqrt(), kept_b2], "kept_se": [0.6 * se, 0.6 * se],
                     "kept_members_se": [0.8 * se, 0.8 * se],
                     "kept_err": [se, se], "inconclusive": false, "reasons": []},
           "long_placement": {"drift_rms": [0.03, 0.075], "unmeasured": false}})
}

/// The lens, aperture and focus the tests' plans and probes are made in.
fn here() -> super::super::stand::Conditions {
    super::super::stand::Conditions {
        lens: Some("Test macro lens".into()),
        focus: Some(37_556),
        f_number: Some(800),
    }
}

/// Now in the tests: a day after the stand's probes.
const NOW_MS: u64 = 500_000 + 86_400_000;

/// A stand this rig measured still at 4 s against 1/2 s (an earlier
/// calibration's probe), its long group drifting 0.08 / 0.20 photosite.
fn still_stand() -> super::super::stand::StandData {
    let mut v = probe_se(4.0, 0.5, 1.0, 0.005);
    v["captured_unix_ms"] = json!(500_000u64);
    v["long_placement"]["drift_rms"] = json!([0.08, 0.20]);
    let mut stand = super::super::stand::StandData::default();
    assert!(stand.record(&v, &here()));
    stand
}

fn decide_with(
    survey: &Value,
    profile: &Profile,
    probe: Option<&Value>,
    shots: u64,
    iso_now: u64,
) -> Result<Choice, String> {
    decide_on(&still_stand(), survey, profile, probe, shots, iso_now)
}

fn decide_on(
    stand: &super::super::stand::StandData,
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
        stand,
        depth: None,
        conditions: here(),
        now_unix_ms: NOW_MS,
        stored_fit: None,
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
    // Unknown camera: the ISO as set, 4 T + 4 s.
    let dir = tempfile::tempdir().unwrap();
    let json = dir.path().join("capture.json");
    let (other, error) = profile_for(Some("ILCE-7RM5"), &json);
    assert_eq!(
        (other.from.clone(), error),
        (ProfileFrom::Conservative, None)
    );
    assert_eq!(other.exposure.isos(&ISOS, Some(800)), vec![800]);
    assert!((other.exposure.cadence.seconds(1.0, 4) - 8.0).abs() < 1e-9);
    // The user's own, for their camera; another camera's file is not used.
    let mine = "model = \"ILCE-7RM5\"\n[exposure.cadence]\noverhead_s_per_shot = 0.5\n";
    std::fs::write(dir.path().join(PROFILE_FILE), mine).unwrap();
    let (by_hand, error) = profile_for(Some("ILCE-7RM5"), &json);
    assert_eq!(error, None);
    assert!(matches!(by_hand.from, ProfileFrom::ByHand(_)));
    assert_eq!(by_hand.exposure.cadence.overhead_s_per_shot, 0.5);
    assert_eq!(by_hand.label(), "your profile (capture-camera.toml)");
    let (shipped, _) = profile_for(Some("ILCE-7CR"), &json);
    assert_eq!(shipped.from, ProfileFrom::Shipped("ILCE-7CR".into()));
    // A file that does not read says so and is not used.
    std::fs::write(
        dir.path().join(PROFILE_FILE),
        "[exposure.cadence]\noverhead_s_per_shot = -1\n",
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
    // to the longest shutter whose detail, less its error, keeps 0.97 of
    // today's 1 s (1.3 s; the light alone would take 1.6 s to 2 s).
    let shaky = probe(4.0, 0.5, 0.6);
    let c = decide_with(&s, &p, Some(&shaky), 4, 100).unwrap();
    assert!(c.chosen.seconds < 3.0, "{:?}", c.chosen);
    assert_eq!(c.chosen.shutter, code(13, 10));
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
    // A probe that does not read: the stand's earlier probe, and the words
    // say so.
    let broken = json!({"long_s": 4.0});
    let c = decide_with(&s, &p, Some(&broken), 4, 100).unwrap();
    assert!(
        c.stillness
            .contains("(an earlier calibration's, taken 24 h ago)")
            && c.stillness.ends_with("the probe did not read"),
        "{}",
        c.stillness
    );
}

/// The root's ruling on the reworked probe: an inconclusive probe is no
/// probe (the fallback, the reason shown), and the rule does not act on a
/// loss within two of the probe's own stated sigmas (read from the result).
#[test]
fn an_inconclusive_or_insignificant_probe_is_no_probe() {
    let p = a7cr();
    let s = survey(10.0, 50_000.0);
    // Control: a loss of 0.4 with a sigma of 0.01 is acted on (today 1 s:
    // 1.3 s keeps 0.981 - 0.010 of its detail).
    let acted = decide_with(&s, &p, Some(&probe_se(4.0, 0.5, 0.6, 0.01)), 4, 100).unwrap();
    assert_eq!(acted.chosen.shutter, code(13, 10));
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
    // A loss of 0.4 with an error of 0.25 is within two errors, and is
    // said so; it is not read as no loss: 4 s is not chosen.
    let noisy = decide_with(&s, &p, Some(&probe_se(4.0, 0.5, 0.6, 0.25)), 4, 100).unwrap();
    assert_ne!(noisy.chosen.shutter, code(4, 1));
    assert!(
        noisy.stillness.contains("its loss is within 2 errors"),
        "{}",
        noisy.stillness
    );
    // A probe that states no error of its own is not used.
    let mut bare = probe(4.0, 0.5, 0.6);
    bare["probe"].as_object_mut().unwrap().remove("kept_se");
    let c = decide_with(&s, &p, Some(&bare), 4, 100).unwrap();
    assert!(
        c.stillness.ends_with("the probe states no error"),
        "{}",
        c.stillness
    );
}

/// The error is one honest error: the probe's own (tiles and members) with
/// this stand's floor once three repeat probes measure it; until then the
/// error the probe states (`kept_err`, with its default floor), never less
/// than its own (second rework, point 2).
#[test]
fn the_error_is_the_stated_one_until_the_stands_floor_is_measured() {
    let p = a7cr();
    let s = survey(10.0, 50_000.0);
    let mut v = probe_se(4.0, 0.5, 0.92, 0.02);
    v["probe"]["kept_err"] = json!([0.05, 0.05]);
    // No floor measured: the stated 0.05, and the plan says so.
    let c = decide_with(&s, &p, Some(&v), 4, 100).unwrap();
    assert!(
        c.stillness
            .starts_with("probe: 0.920 +- 0.050 of B2 kept at 4.0 s"),
        "{}",
        c.stillness
    );
    assert!(c.notes.iter().any(|n| n.contains("floor is not measured")));
    // A stated error under the probe's own is not believed.
    v["probe"]["kept_err"] = json!([0.001, 0.001]);
    let c = decide_with(&s, &p, Some(&v), 4, 100).unwrap();
    assert!(
        c.stillness.starts_with("probe: 0.920 +- 0.020"),
        "{}",
        c.stillness
    );
    // This stand's repeat probes at 2 s scatter 0.04: the floor, with the
    // probe's own error, replaces the stated one.
    let mut stand = still_stand();
    for (i, k) in [0.95, 0.91, 0.99].iter().enumerate() {
        let mut r = probe_se(2.0, 0.25, *k, 0.005);
        r["captured_unix_ms"] = json!(600_000u64 + i as u64);
        assert!(stand.record(&r, &here()));
    }
    let f = stand.floor(&here()).unwrap();
    assert!((f - 0.0397).abs() < 1e-3, "{f}");
    v["probe"]["kept_err"] = json!([0.5, 0.5]);
    let c = decide_on(&stand, &s, &p, Some(&v), 4, 100).unwrap();
    assert!(
        c.stillness.starts_with("probe: 0.920 +- 0.044"),
        "{}",
        c.stillness
    );
    assert!(!c.notes.iter().any(|n| n.contains("floor is not measured")));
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

/// Without a probe this calibration, the stand's own earlier one (rework
/// 4: no curve of another stand).
#[test]
fn without_a_probe_the_stands_own_record() {
    let c = decide_with(&survey(3.0, 50_000.0), &a7cr(), None, 4, 100).unwrap();
    assert!(
        c.stillness.starts_with("probe: 1.000")
            && c.stillness
                .contains("(an earlier calibration's, taken 24 h ago)"),
        "{}",
        c.stillness
    );
    assert_eq!(c.stillness_unix_ms, Some(500_000));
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
    // No profile at all: 4 T + 4 s.
    let none = Profile {
        from: ProfileFrom::Conservative,
        exposure: ExposureProfile::conservative(),
    };
    let c = decide_with(&s, &none, None, 4, 100).unwrap();
    assert_eq!((c.chosen.shutter, c.chosen.iso), (code(25, 10), 100));
    assert!(
        (c.chosen.duty - c.chosen.seconds / (c.chosen.seconds + 1.0)).abs() < 1e-9,
        "{}",
        c.chosen.duty
    );
    assert_eq!(c.profile, "no camera profile");
    // No full exposure measured: no choice, and why.
    let e = decide_with(&json!({}), &a7cr(), None, 4, 100).unwrap_err();
    assert!(e.contains("no full exposure"));
    // Nothing offered under the full exposure, and no exposure today: no
    // choice.
    let mut tiny = survey(0.001, 50_000.0);
    tiny["advice"]["accept"]
        .as_object_mut()
        .unwrap()
        .remove("code");
    let e = decide_with(&tiny, &a7cr(), None, 4, 100).unwrap_err();
    assert!(e.contains("no offered shutter"), "{e}");
    // With an exposure today, today's is always a candidate.
    let c = decide_with(&survey(0.001, 50_000.0), &a7cr(), None, 4, 100).unwrap();
    assert_eq!(c.chosen.shutter, code(1, 1));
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
    // Without overhead every shutter collects alike on a still stand, so
    // the shortest wins; never under today's 1 s without a measured reason.
    // (Read noise made nothing by a very bright body.)
    let c = decide_with(&survey(4.0, 5.0e7), &free, None, 4, 100).unwrap();
    assert_eq!(c.chosen.shutter, code(1, 1), "{:?}", c.chosen);
    assert!(c.next_pct.unwrap() < 0.1);
}

/// C1 spec 6: the share of groups expected to have a member past a quarter
/// and half a photosite, from the probe's own long group (rework 4: no
/// table of another stand). The random-walk model against the record's
/// member offsets at 2 to 3.2 s (0.17-0.30 / 0.32-0.43 / 0.38-0.47 in y,
/// drift 0.20): it must land inside them.
#[test]
fn the_expected_displaced_groups() {
    let m = member_rms([0.08, 0.20], 1.0);
    for (k, (lo, hi)) in [(0.17, 0.30), (0.32, 0.43), (0.38, 0.47)]
        .iter()
        .enumerate()
    {
        assert!(
            (*lo..=*hi).contains(&m[k][1]),
            "member {}: {:?}",
            k + 2,
            m[k]
        );
    }
    // Control: without the walk (each member at the drift itself) member
    // 3 reads under the record's range.
    let flat = member_rms([0.08, 0.20], 1.0)[0][1] * 0.625f64.sqrt();
    assert!(!(0.32..=0.43).contains(&flat), "{flat}");
    let [q, h] = placement_shares(&m);
    assert!(q > h && (0.15..=0.45).contains(&h), "{q} {h}");
    // A stiller stand (half the drift) halves the spread.
    let [_, h2] = placement_shares(&member_rms([0.04, 0.10], 1.0));
    assert!(h2 < h / 2.0);
    // The plan's shots further apart than the probe's: more spread.
    let [_, h3] = placement_shares(&member_rms([0.08, 0.20], 2.0));
    assert!(h3 > h);
    // From the stand's probe in a plan; single shots have none; a rig with
    // nothing measured has none either, and says so.
    let c = decide_with(&survey(10.0, 50_000.0), &a7cr(), None, 4, 100).unwrap();
    assert!(
        c.shares_from.contains("probe's long group"),
        "{}",
        c.shares_from
    );
    assert!(c.shares.unwrap()[1] > 0.0);
    let one = decide_with(&survey(10.0, 50_000.0), &a7cr(), None, 1, 100).unwrap();
    assert_eq!(one.shares, None);
    let none = decide_on(
        &Default::default(),
        &survey(10.0, 50_000.0),
        &a7cr(),
        None,
        4,
        100,
    )
    .unwrap();
    assert_eq!(
        (none.shares, none.shares_from.as_str()),
        (None, "not measured on this rig")
    );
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
        rows[0][1].starts_with("2 s at ISO 100: shutter open 60 %"),
        "{}",
        rows[0][1]
    );
    assert!(rows[1][2].starts_with("probe: 1.000"), "{}", rows[1][2]);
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
    // A fresh rig has measured nothing of its stand: the plan says so.
    assert!(
        v.rows
            .iter()
            .any(|r| r[0] == "Assumed" && r[1].contains("stillness is not measured")),
        "{:?}",
        v.rows
    );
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

/// Rework 4: nothing of one stand in the product. A rig that has measured
/// nothing gets the calibration's own 1.3 s cap and no assumed curve, and
/// the plan says a fallback was used; the camera profile holds no cap. A
/// rig that has probed to 4 s may go to 4 s.
#[test]
fn nothing_of_one_stand_without_its_measurement() {
    let none = super::super::stand::StandData::default();
    let c = decide_on(&none, &survey(10.0, 50_000.0), &a7cr(), None, 4, 100).unwrap();
    assert_eq!(c.chosen.shutter, code(13, 10), "{:?}", c.chosen);
    assert!(
        c.stillness.contains("not measured on this rig"),
        "{}",
        c.stillness
    );
    assert!(
        c.notes
            .iter()
            .any(|n| n.contains("stillness is not measured"))
    );
    assert!(
        !strehl_core::profile::shipped_data_profile("ILCE-7CR")
            .unwrap()
            .contains("shutter_max_s")
    );
    // Probed to 4 s: up to 4 s.
    let c = decide_with(&survey(10.0, 50_000.0), &a7cr(), None, 4, 100).unwrap();
    assert_eq!(c.chosen.shutter, code(4, 1));
    // This calibration's probe extends the range by itself.
    let fresh = probe_se(2.5, 0.3, 1.0, 0.005);
    let c = decide_on(
        &none,
        &survey(10.0, 50_000.0),
        &a7cr(),
        Some(&fresh),
        4,
        100,
    )
    .unwrap();
    assert_eq!(c.chosen.shutter, code(25, 10));
    // The probe grows the range: twice the longest measured, under the
    // full exposure at the camera's ISO, past the plan's.
    let s = shutters();
    assert_eq!(
        probe_long(&c, &s, Some(100), 1.3, code(1, 1), 500),
        code(25, 10)
    );
    assert_eq!(
        probe_long(&c, &s, Some(100), 4.0, code(1, 1), 500),
        code(8, 1)
    );
    assert_eq!(
        probe_long(&c, &s, Some(400), 4.0, code(1, 1), 500),
        code(25, 10)
    );
    assert_eq!(
        probe_long(&c, &s, Some(100), 0.2, code(1, 1), 500),
        code(1, 1)
    );
}

/// Review of the rework: a stand measured only at short shutters (a probe
/// run at the plan's 1/4 s with the rule off) does not cap the rule under
/// the calibration's own 1.3 s, which a rig that measured nothing gets.
#[test]
fn a_short_measured_range_does_not_cap_under_the_calibrations_own() {
    let mut short = probe_se(0.25, 1.0 / 30.0, 1.0, 0.005);
    short["captured_unix_ms"] = json!(500_000u64);
    let mut stand = super::super::stand::StandData::default();
    assert!(stand.record(&short, &here()));
    let none = super::super::stand::StandData::default();
    let s = survey(10.0, 50_000.0);
    let unmeasured = decide_on(&none, &s, &a7cr(), None, 4, 100).unwrap();
    assert_eq!(unmeasured.chosen.shutter, code(13, 10));
    let c = decide_on(&stand, &s, &a7cr(), None, 4, 100).unwrap();
    assert_eq!(c.chosen.shutter, code(13, 10), "{:?}", c.chosen);
}

/// Rework 1: a floor on detail. The rule never chooses a shutter whose
/// measured kept detail (B2 amplitude) is under 0.97 of the as-today
/// choice's, the item's lit-texture line. The lane's case: 0.6 kept at 4 s
/// gave 1.6 s, 0.96 of a 1 s plan's amplitude.
#[test]
fn the_rule_keeps_the_items_detail_line() {
    let p = a7cr();
    let mut s = survey(10.0, 50_000.0);
    // Today's plan: 1 s.
    s["advice"]["accept"]["code"] = json!(code(1, 1));
    let shaky = probe(4.0, 0.5, 0.6);
    let c = decide_with(&s, &p, Some(&shaky), 4, 100).unwrap();
    let kept_today = 0.6f64.powf(1.0 / 3.5);
    let amplitude = (c.chosen.kept / kept_today).sqrt();
    assert!(amplitude >= 0.97, "{:?}: {amplitude}", c.chosen);
    assert!(
        c.chosen.seconds > 1.0,
        "still more light than today: {:?}",
        c.chosen
    );
    // 1.3 s (1.26 s effective) keeps 0.981 of 1 s's amplitude; 1.6 s
    // (0.958) and longer are excluded, and the readout says so.
    assert_eq!(c.chosen.shutter, code(13, 10));
    assert!((c.detail - amplitude).abs() < 1e-12);
    assert!(c.excluded_by_detail > 0);
    let row = c.rows().into_iter().find(|r| r[0] == "Detail").unwrap();
    assert!(
        row[1].starts_with("0.981 +- 0.010 of the B2 amplitude at today's 1.0 s"),
        "{row:?}"
    );
    // Control: a still stand excludes nothing and takes the cap.
    let c = decide_with(&s, &p, None, 4, 100).unwrap();
    assert_eq!((c.chosen.shutter, c.excluded_by_detail), (code(4, 1), 0));
    // When no offered shutter keeps the line, today's exposure is the
    // choice (it is always a candidate), and the rule's own error path
    // (no exposure today and nothing offered) leaves the plan as today's
    // and says why.
    let only_long = [code(4, 1)];
    let c = decide(&Inputs {
        survey: &s,
        shutters: &only_long,
        isos: &ISOS,
        iso_now: Some(100),
        shots: 4,
        profile: &p,
        probe: Some(&shaky),
        stand: &still_stand(),
        depth: None,
        conditions: here(),
        now_unix_ms: NOW_MS,
        stored_fit: None,
    })
    .unwrap();
    assert_eq!(c.chosen.shutter, code(1, 1));
    assert_eq!(c.excluded_by_detail, 1);
    let mut on = crate::capture_workspace::plan_settings::PlanSettings::default();
    on.plan.exposure = crate::capture_workspace::plan_settings::ExposureRule::ByCaptureTime;
    let rule = Err("no offered shutter".to_string());
    let (intents, set, _) = measure::plan_fill(&s, Held::default(), None, None, &on, Some(&rule));
    assert_eq!(
        intents,
        measure::fill_with(&s, Held::default(), None, None).0
    );
    assert!(
        set.iter()
            .any(|w| w.starts_with("not by capture time: no offered shutter"))
    );
}

/// Rework 2: the highlight ladder's time is in what a plane costs, so
/// "light per second of capture time" holds for a plan with a ladder. The
/// recorded survey takes 1/25 s groups every second plane: at 2 s a plane
/// is the base group (4 x 2 + 3.12 s) and half a highlight group (4.6 s).
#[test]
fn the_ladder_is_paid_for_in_capture_time() {
    let c = decide_with(&recorded(), &a7cr(), None, 4, 100).unwrap();
    assert_eq!(c.highlight, Some(code(1, 25)));
    let t = c.chosen.seconds;
    let want = 4.0 * t / (4.0 * t + 3.12 + 4.6 / 2.0);
    assert!(
        (c.chosen.duty - want).abs() < 1e-9,
        "{} against {want}",
        c.chosen.duty
    );
    assert!((c.chosen.rungs_s - 2.3).abs() < 1e-9);
    // The long shutter's advantage grows with the ladder (the rung costs
    // the same at any base): 3.2 s over 1 s is 1.43 without, 1.65 with one.
    let cad = &a7cr().exposure.cadence;
    let d = |t: f64, extra: f64| 4.0 * t / (cad.seconds(t, 4) + extra);
    assert!((d(3.2, 0.0) / d(1.0, 0.0) - 1.43).abs() < 0.01);
    assert!((d(3.2, 2.3) / d(1.0, 2.3) - 1.65).abs() < 0.01);
    // Control: no highlight groups, nothing charged.
    let plain = decide_with(&survey(2.24, 50_000.0), &a7cr(), None, 4, 100).unwrap();
    assert_eq!(plain.chosen.rungs_s, 0.0);
    assert!(
        (plain.chosen.duty - a7cr().exposure.cadence.duty(plain.chosen.seconds, 4)).abs() < 1e-12
    );
}

/// Rework 3: the rule does not change the step, so a longer shutter is a
/// longer capture; the plan says so beside the choice: the capture time
/// with it and with the as-today exposure.
#[test]
fn the_plan_says_what_the_choice_costs_in_time() {
    let (_dir, ws) = fixture_workspace(true);
    let s = ws.snapshot_typed();
    let v = ws.pass_view(&s, std::time::Instant::now());
    let row = v.rows.iter().find(|r| r[0] == "Capture time");
    assert!(row.is_some(), "{:?}", v.rows);
    let row = row.unwrap();
    assert!(row[1].contains("as today"), "{row:?}");
    assert!(row[2].contains("plan.step"), "{row:?}");
    // The numbers: today 1 s, the stand still to 4 s, 32 planes at step 9.
    let p = a7cr();
    let mut sv = survey(10.0, 50_000.0);
    sv["advice"]["accept"]["code"] = json!(code(1, 1));
    let at = |depth: Option<Depth>| {
        let sh = shutters();
        decide(&Inputs {
            survey: &sv,
            shutters: &sh,
            isos: &ISOS,
            iso_now: Some(100),
            shots: 4,
            profile: &p,
            probe: None,
            stand: &still_stand(),
            depth,
            conditions: here(),
            now_unix_ms: NOW_MS,
            stored_fit: None,
        })
    };
    let depth = |step: u16, width: Option<f64>| Depth {
        bounds: (56_220, 56_499),
        step,
        today_step: 9,
        width,
    };
    let c = at(Some(depth(9, None))).unwrap();
    assert_eq!(c.chosen.shutter, code(4, 1));
    let t = c.time.clone().unwrap();
    assert_eq!((t.planes, t.today_planes), (32, 32));
    assert!((t.seconds - 32.0 * 19.12).abs() < 1e-6, "{t:?}");
    assert!(
        (t.today_seconds.unwrap() - 32.0 * 7.12).abs() < 1e-6,
        "{t:?}"
    );
    assert!(
        c.line(0)
            .contains("Capture 10.2 min at step 9, as today 3.8 min"),
        "{}",
        c.line(0)
    );
    // With the step from the measured width (C2 on): both effects stated,
    // and the step's cost counts against the detail line. Width 44, step
    // 20: 0.975 at half a step against 0.995 at step 9.
    let c = at(Some(depth(20, Some(44.0)))).unwrap();
    let t = c.time.clone().unwrap();
    let [a, b] = t.step_kept.unwrap();
    assert!(
        (a - 0.9745).abs() < 1e-3 && (b - 0.9948).abs() < 1e-3,
        "{a} {b}"
    );
    assert!((c.detail - a / b).abs() < 1e-9, "{}", c.detail);
    assert_eq!(t.planes, 15);
    let row = c
        .rows()
        .into_iter()
        .find(|r| r[0] == "Capture time")
        .unwrap();
    assert!(
        row[2].starts_with("step 20 from the measured width (44 units)"),
        "{row:?}"
    );
    // A step too coarse for the width loses the line by itself: today's
    // exposure, and why.
    let c = at(Some(depth(20, Some(20.0)))).unwrap();
    assert_eq!(c.chosen.shutter, code(1, 1));
    let e = c.why_today.unwrap();
    assert!(
        e.starts_with("the step from the measured width alone keeps 0.90"),
        "{e}"
    );
    // Without a measured stillness the time is still stated.
    // depth_for: as the fill sets it.
    let rec = recorded();
    let cal = measure::calibrated(&rec, None);
    let d = depth_for(&rec, None, Held::default(), None, false).unwrap();
    assert_eq!(
        (Some(d.bounds), Some(d.step), d.width),
        (cal.bounds, cal.step, None)
    );
    let mut wide = rec.clone();
    wide["step"]["coherent"] = json!({"step_offered": 30, "width": 66.0});
    let d = depth_for(&wide, None, Held::default(), None, true).unwrap();
    assert_eq!(
        (d.step, d.today_step, d.width),
        (30, cal.step.unwrap(), Some(66.0))
    );
    assert_eq!(
        depth_for(&wide, None, Held::default(), None, false)
            .unwrap()
            .step,
        cal.step.unwrap()
    );
    let held = Held {
        step: true,
        bounds: true,
        ..Held::default()
    };
    let d = depth_for(&wide, None, held, Some((100, 400, 7)), true).unwrap();
    assert_eq!((d.bounds, d.step, d.today_step), ((100, 400), 7, 7));
}

/// Rework 5: with the rule on, what it adds to a calibration is shown
/// before the calibration starts. On a stand measured to 4 s the survey's
/// 37 long frames may each run 2.7 s longer: about 100 s.
#[test]
fn the_calibrations_added_time_is_shown_before_it_starts() {
    let dir = tempfile::tempdir().unwrap();
    std::fs::write(
        dir.path().join("capture-plan.json"),
        r#"{"plan":{"exposure":"by-capture-time"}}"#,
    )
    .unwrap();
    let memory = measure::LensMemory {
        stand: still_stand(),
        ..Default::default()
    };
    memory
        .save(&dir.path().join("capture-lens-memory.json"))
        .unwrap();
    let ws = crate::capture_workspace::CaptureWorkspace::new(Some(dir.path().join("capture.json")));
    let s = ws.snapshot_typed();
    let v = ws.pass_view(&s, std::time::Instant::now());
    let cost = v.calibration_cost.expect("shown");
    assert!(cost.contains("up to about 100 s more"), "{cost}");
    assert!(cost.contains("to 4.0 s instead of 1.3 s"), "{cost}");
    // The arithmetic: 37 frames x (4 - 1.3) s; with the probe on, two groups
    // at up to 8 s and 1 s by 4 T + 4 s (36 + 8 s).
    let c = calibration_cost(Some(4.0), true).unwrap();
    assert!(
        c.contains("about 100 s more") && c.contains("up to 8.0 s") && c.contains("about 44 s"),
        "{c}"
    );
    // A rig that has measured nothing adds no survey time; nothing at all
    // without the probe.
    assert_eq!(calibration_cost(None, false), None);
    assert_eq!(calibration_cost(Some(1.0), false), None);
    assert!(!calibration_cost(None, true).unwrap().contains("survey"));
    // The switch off: nothing shown.
    std::fs::remove_file(dir.path().join("capture-plan.json")).unwrap();
    let ws = crate::capture_workspace::CaptureWorkspace::new(Some(dir.path().join("capture.json")));
    let s = ws.snapshot_typed();
    assert_eq!(
        ws.pass_view(&s, std::time::Instant::now()).calibration_cost,
        None
    );
}

/// Second rework, point 4: an earlier probe is used only for the conditions
/// it was taken in. A record from another lens (and an old record that
/// names none) is not used: the plan says the stillness is assumed and
/// offers to measure it; reading the file does not fail.
#[test]
fn an_earlier_probe_counts_only_for_its_own_lens_aperture_and_focus() {
    let dir = tempfile::tempdir().unwrap();
    std::fs::write(
        dir.path().join("capture-plan.json"),
        r#"{"plan":{"exposure":"by-capture-time"}}"#,
    )
    .unwrap();
    let other = json!({"entries": [], "stand": {"probes": [
        {"long_s": 4.0, "short_s": 0.5, "kept": 0.9, "own_err": 0.005,
         "captured_unix_ms": 500_000u64, "drift": [0.08, 0.2],
         "lens": "Another lens", "focus": 37_556, "f_number": 560}]}});
    std::fs::write(
        dir.path().join("capture-lens-memory.json"),
        other.to_string(),
    )
    .unwrap();
    let mut ws =
        crate::capture_workspace::CaptureWorkspace::new(Some(dir.path().join("capture.json")));
    ws.load_fixture("plan+readout").unwrap();
    let s = ws.snapshot_typed();
    let v = ws.pass_view(&s, std::time::Instant::now());
    let row = v.rows.iter().find(|r| r[0] == "Kept in motion").unwrap();
    assert!(row[2].starts_with("not measured"), "{row:?}");
    let assumed = v.rows.iter().find(|r| r[0] == "Assumed").unwrap();
    assert!(
        assumed[1].contains(
            "the stand's record: this calibration's lens, aperture or focus is not known"
        ) && assumed[1].contains("measure it with the stillness probe"),
        "{assumed:?}"
    );
    let Some(Ok(choice)) = &v.exposure_rule else {
        panic!("{:?}", v.exposure_rule)
    };
    assert!(choice.measure_offer, "the plan offers to measure");
    // The same record where it holds is used, with its age.
    let mut stand = still_stand();
    let c = decide_on(&stand, &survey(10.0, 50_000.0), &a7cr(), None, 4, 100).unwrap();
    assert!(
        !c.measure_offer && c.stillness.contains("taken 24 h ago"),
        "{}",
        c.stillness
    );
    // Another aperture, or another magnification: not used.
    for other in [
        super::super::stand::Conditions {
            f_number: Some(560),
            ..here()
        },
        super::super::stand::Conditions {
            focus: Some(37_556 - 1_001),
            ..here()
        },
    ] {
        let sv = survey(10.0, 50_000.0);
        let sh = shutters();
        let c = decide(&Inputs {
            survey: &sv,
            shutters: &sh,
            isos: &ISOS,
            iso_now: Some(100),
            shots: 4,
            profile: &a7cr(),
            probe: None,
            stand: &stand,
            depth: None,
            conditions: other.clone(),
            now_unix_ms: NOW_MS,
            stored_fit: None,
        })
        .unwrap();
        assert!(
            c.measure_offer && c.stillness.starts_with("not measured"),
            "{other:?}"
        );
    }
    // An old record (no conditions) counts as assumed; reading it does not
    // fail, and the rest of the lens memory loads.
    stand.probes[0].lens = None;
    let c = decide_on(&stand, &survey(10.0, 50_000.0), &a7cr(), None, 4, 100).unwrap();
    assert!(c.measure_offer && c.notes.iter().any(|n| n.contains("names no lens")));
}

/// A probe of `kept_b2` at 4 s against 1/2 s whose own error and stated
/// error are both `err`.
fn probe_err(kept_b2: f64, err: f64) -> Value {
    let mut v = probe_se(4.0, 0.5, kept_b2, err);
    v["probe"]["kept_err"] = json!([err, err]);
    v
}

/// Second rework, point 2: the detail floor is judged on the lower bound.
/// The review's case: 0.93 kept at 4 s against 1/2 s, today 1 s. With an
/// error of 0.04 the estimate at 4 s is 0.969 of today's detail and the
/// bound far under: nothing longer than today is justified.
#[test]
fn the_floor_is_judged_on_the_lower_bound() {
    let p = a7cr();
    let mut s = survey(10.0, 50_000.0);
    s["advice"]["accept"]["code"] = json!(code(1, 1));
    let c = decide_with(&s, &p, Some(&probe_err(0.93, 0.04)), 4, 100).unwrap();
    assert_eq!(c.chosen.shutter, code(1, 1), "{:?}", c.chosen);
    // The screen shows the estimate with its error, never "no loss", and
    // says the measurement is not precise enough.
    assert!(
        c.stillness.starts_with("probe: 0.930 +- 0.040"),
        "{}",
        c.stillness
    );
    assert!(!c.stillness.contains("none assumed"));
    let why = c.why_today.clone().unwrap();
    assert!(
        why.contains("not precise enough to justify a shutter longer than 1.0 s")
            && why.contains("at 3.2 s the estimate keeps 0.978")
            && why.contains("as little as 0.938"),
        "{why}"
    );
    assert!(c.rows().iter().any(|r| r[0] == "Detail" && r[2] == why));
    // Control: the same estimate measured to 0.01 justifies a longer
    // shutter: at 2.5 s 0.985 - 0.010 is over the line; at 3.2 s 0.978 -
    // 0.010 is not.
    let c = decide_with(&s, &p, Some(&probe_err(0.93, 0.01)), 4, 100).unwrap();
    assert_eq!(c.chosen.shutter, code(25, 10), "{:?}", c.chosen);
    assert!(c.detail - c.detail_err.unwrap() >= 0.97 && c.why_today.is_none());
    // A probe that measured no loss at all, to 0.01: 4 s.
    let c = decide_with(&s, &p, Some(&probe_err(1.0, 0.01)), 4, 100).unwrap();
    assert_eq!(c.chosen.shutter, code(4, 1));
}

/// Second rework, point 3: never worse than today without a stated,
/// measured reason. The review's dim subject: today 5 s, nothing measured:
/// the rule took 1.26 s, 0.71 of today's light per capture second.
#[test]
fn never_less_light_than_today_without_a_measured_reason() {
    let p = a7cr();
    let mut s = survey(5.0, 500.0);
    s["advice"]["accept"]["code"] = json!(code(5, 1));
    let none = super::super::stand::StandData::default();
    let c = decide_on(&none, &s, &p, None, 4, 100).unwrap();
    let today_duty = p.exposure.cadence.duty(5.0, 4);
    assert!(
        c.chosen.duty >= today_duty - 1e-9,
        "{:?} against {today_duty}",
        c.chosen
    );
    assert_eq!(c.chosen.shutter, code(5, 1));
    assert_eq!(c.shorter_reason, None);
    // A measured probe that keeps more at a shorter shutter, but within its
    // error of the line: still today's.
    let mut stand = still_stand();
    stand.probes[0].kept = 0.95;
    stand.probes[0].stated_err = Some(0.03);
    stand.probes[0].long_s = 5.0;
    let c = decide_on(&stand, &s, &p, None, 4, 100).unwrap();
    assert_eq!(c.chosen.shutter, code(5, 1), "{:?}", c.chosen);
    // The probe shows, beyond its error, that today's 5 s loses detail
    // against a shorter one: 0.6 kept at 5 s against 0.6 s, error 0.01. A
    // shorter shutter is chosen and the plan says so with the numbers and
    // the light given up.
    stand.probes[0].kept = 0.6;
    stand.probes[0].stated_err = Some(0.01);
    let c = decide_on(&stand, &s, &p, None, 4, 100).unwrap();
    assert!(c.chosen.seconds < 5.0, "{:?}", c.chosen);
    let why = c.shorter_reason.clone().unwrap();
    assert!(
        why.starts_with("shorter than today's: the probe shows today's 5.0 s keeps")
            && why.contains("+- 0.010 of the detail at")
            && why.contains("giving up"),
        "{why}"
    );
    assert!(c.rows().iter().any(|r| r[0] == "Detail" && r[2] == why));
    // Control: the tie band cannot take the choice under today's light
    // either: with today 2 s, nothing measured, a still stand to 4 s.
    let mut s2 = survey(10.0, 50_000.0);
    s2["advice"]["accept"]["code"] = json!(code(2, 1));
    let c = decide_with(&s2, &p, None, 4, 100).unwrap();
    assert!(c.chosen.seconds >= 2.0 - 1e-9, "{:?}", c.chosen);
}

/// Second rework, point 1: the survey fits its limit. A dim subject on a
/// stand probed (and so grown) to 10 s: the survey's long frames at 10 s
/// would take far past the 360 s limit. The plan drops the longest shutters
/// first until it fits, and says what it left out.
#[test]
fn the_survey_is_planned_within_its_limit() {
    let options = shutters();
    let range = (37_112.0, 37_758.0);
    let plan = measure::plan_survey(
        range,
        37_430.0,
        45.0,
        (code(10, 1), code(1, 3)),
        (0, u16::MAX),
        &options,
        500,
        360.0,
    );
    let secs = plan.seconds.unwrap();
    assert!(secs <= 0.9 * 360.0, "{secs} s: {plan:?}");
    // The arithmetic: 46 long frames and 11 short ones, each T + 1.55 s by
    // the host's timing, plus 1.5 s of setup: at 10 s, 553.5 s; the longest
    // offered that fits 324 s is 5 s (321.7 s, its short frames at 1/6 s).
    let long_n = plan.codes.iter().filter(|&&c| c == plan.shutters.0).count();
    assert_eq!((long_n, plan.codes.len() - long_n), (46, 11));
    assert_eq!(plan.shutters.0, code(5, 1), "{plan:?}");
    assert!((secs - 321.7).abs() < 0.1, "{secs}");
    let why = plan.left_out.clone().unwrap();
    assert!(
        why.starts_with("the survey's long frames held to 5.0 s: at 10.0 s its 57 frames would take 554 s, past 90 % of its 360 s limit"),
        "{why}"
    );
    // Control: shutters that fit are left as asked, the grid unchanged.
    let fits = measure::plan_survey(
        range,
        37_430.0,
        45.0,
        (code(13, 10), code(1, 25)),
        (0, u16::MAX),
        &options,
        500,
        360.0,
    );
    assert_eq!(fits.left_out, None);
    assert_eq!(
        (fits.positions, fits.codes),
        measure::survey_grid(
            range,
            37_430.0,
            45.0,
            (code(13, 10), code(1, 25)),
            (0, u16::MAX)
        )
    );
    assert_eq!(plan.shutters.1, code(1, 6));
    // The probe: twice the longest measured only while no loss is shown,
    // and only what fits 90 % of its own 300 s limit.
    let sv = survey(100.0, 50_000.0);
    let mut c = decide_with(&sv, &a7cr(), None, 4, 100).unwrap();
    let mut sh = shutters();
    sh.push(code(60, 1));
    // (The camera's "30 s" is 32 s.)
    assert_eq!(
        probe_long(&c, &sh, Some(100), 12.0, code(1, 1), 500),
        code(20, 1)
    );
    assert_eq!(
        probe_long(&c, &sh, Some(100), 16.0, code(1, 1), 500),
        code(30, 1)
    );
    assert!(probe_seconds(32.0, 500) <= 270.0 && probe_seconds(64.0, 500) > 270.0);
    assert_eq!(
        probe_long(&c, &sh, Some(100), 40.0, code(1, 1), 500),
        code(30, 1),
        "60 s does not fit the probe's limit"
    );
    c.loss_shown = true;
    assert_eq!(
        probe_long(&c, &sh, Some(100), 4.0, code(1, 1), 500),
        code(4, 1),
        "no growth past a loss"
    );
    // The aperture arms: nine frames fit up to about 34 s.
    let arm = measure::longest_fitting_s(9, 500, 360.0);
    assert!((arm - (324.0 - 1.5) / 9.0 + 1.55).abs() < 1e-9, "{arm}");
}

/// Review of the integration (the camera data profile moved to TOML): a
/// user's `capture-camera.toml` that does not read (TOML that does not
/// parse, a key the format does not have, a value of the wrong type, a
/// value that is not a number, a missing table) is said and never used:
/// the shipped profile, or the conservative default, holds instead. Nothing
/// panics. A file with no `model` fits any camera.
#[test]
fn a_users_camera_profile_that_does_not_read_is_never_used() {
    let dir = tempfile::tempdir().unwrap();
    let json = dir.path().join("capture.json");
    let file = dir.path().join(PROFILE_FILE);
    let bad = [
        (
            "does not parse",
            "[exposure.cadence\noverhead_s_per_shot = 0.5\n",
        ),
        (
            "unknown key",
            "[exposure.cadence]\noverhead_s_per_shot = 0.5\nsingle_overhead = 0.2\n",
        ),
        (
            "unknown key at the top of the table",
            "[exposure]\nbase_isos = 100\n[exposure.cadence]\noverhead_s_per_shot = 0.5\n",
        ),
        (
            "wrong type",
            "[exposure]\nbase_iso = \"100\"\n[exposure.cadence]\noverhead_s_per_shot = 0.5\n",
        ),
        (
            "a float where an ISO is a whole number",
            "[[exposure.sensor]]\niso = 100.5\ngain_dn_per_e = 0.4\nread_noise_e = 3.3\n[exposure.cadence]\noverhead_s_per_shot = 0.5\n",
        ),
        (
            "not a number",
            "[exposure.cadence]\noverhead_s_per_shot = nan\n",
        ),
        ("no cadence", "[exposure]\nbase_iso = 100\n"),
        // (A file that names another camera is that camera's, and is passed
        // over without a word: not this case.)
        ("no exposure table", "[filled_sites]\ncolour = \"B\"\n"),
    ];
    for (why, text) in bad {
        std::fs::write(&file, text).unwrap();
        for (model, fallback) in [
            (Some("ILCE-7CR"), ProfileFrom::Shipped("ILCE-7CR".into())),
            (Some("ILCE-7RM5"), ProfileFrom::Conservative),
            (None, ProfileFrom::Conservative),
        ] {
            let (p, error) = profile_for(model, &json);
            assert_eq!(p.from, fallback, "{why}, {model:?}");
            let error = error.unwrap_or_else(|| panic!("{why}, {model:?}: said"));
            assert!(error.contains("not used"), "{why}: {error}");
        }
    }
    // Control: the same file, read, is used for any camera.
    std::fs::write(&file, "[exposure.cadence]\noverhead_s_per_shot = 0.5\n").unwrap();
    for model in [Some("ILCE-7CR"), Some("ILCE-7RM5"), None] {
        let (p, error) = profile_for(model, &json);
        assert_eq!(error, None, "{model:?}");
        assert!(matches!(p.from, ProfileFrom::ByHand(_)), "{model:?}");
        assert_eq!(p.exposure.cadence.overhead_s_per_shot, 0.5);
    }
}

/// Lane expose-long, the root's rulings of 2026-12-14 (rules 1 to 3). A stand
/// measured still to 16 s, so the stillness cap does not decide.
fn long_stand() -> super::super::stand::StandData {
    let mut v = probe_se(16.0, 2.0, 1.0, 0.005);
    v["captured_unix_ms"] = json!(500_000u64);
    let mut stand = super::super::stand::StandData::default();
    assert!(stand.record(&v, &here()));
    stand
}

fn decide_on_stand(
    stand: &super::super::stand::StandData,
    survey: &Value,
    depth: Depth,
    stored_fit: Option<bool>,
    iso_now: u64,
) -> Choice {
    let sh = shutters();
    let p = a7cr();
    decide(&Inputs {
        survey,
        shutters: &sh,
        isos: &ISOS,
        iso_now: Some(iso_now),
        shots: 4,
        profile: &p,
        probe: None,
        stand,
        depth: Some(depth),
        conditions: here(),
        now_unix_ms: NOW_MS,
        stored_fit,
    })
    .unwrap()
}

fn decide_past(survey: &Value, depth: Depth, stored_fit: Option<bool>) -> Choice {
    decide_on_stand(&long_stand(), survey, depth, stored_fit, 100)
}

/// PLANTED, a failing input only (not a subject): long frames 1 s, full
/// exposure 1 s, body-first ceiling 4 s; green's census 0.20 / `p9999` / 0.9
/// at 1 s, red and blue far under.
fn planted(p9999: f64) -> Value {
    let c = |p999: f64, p9999: f64, max: f64| json!({"p999": p999, "p9999": p9999, "max": max});
    json!({
        "advice": {"accept": {"s": 1.0, "code": code(1, 1)}, "body_first": {"s": 4.0},
                   "suggested": "accept"},
        "shutters": {"iso": 100, "long_effective_s": 1.0},
        "levels": [512.0, 15360.0],
        "body": {"g": {"p25": 0.02, "p50": 0.05}},
        "census": {"r": c(0.05, 0.06, 0.1), "g": c(0.20, p9999, 0.9), "b": c(0.05, 0.06, 0.1)},
    })
}

/// A plan over 279 units from today's step 9; `step` 23 gives 13 planes (the
/// fewest night 5 showed the restoration working at), 40 gives 8.
fn span(step: u16) -> Depth {
    Depth {
        bounds: (62_599, 62_878),
        step,
        today_step: 9,
        width: Some(60.0),
    }
}

/// The census read as shares of the subject's sites, and the classes' line,
/// each with the input on the other side of it.
#[test]
fn the_census_says_isolated_glints_or_areas() {
    let s = planted(0.30);
    let at = |l: f64| share_above(&s, l).unwrap()[1];
    assert!((at(0.20) - 1e-3).abs() < 1e-12 && (at(0.30) - 1e-4).abs() < 1e-12);
    assert_eq!(at(0.95), 0.0);
    assert!(at(0.25) < 1e-3 && at(0.25) > 1e-4 && at(0.6) < 1e-4);
    assert_eq!(clip_class(&s, 1.0), Some(ClipClass::Clear));
    // Full scale at 3.2 s is 0.3125 at 1 s: just over the 99.99th
    // percentile (0.30), so fewer than 1 in 10 000: isolated; at 0.32,
    // areas.
    assert_eq!(clip_class(&s, 3.2), Some(ClipClass::Isolated));
    assert_eq!(clip_class(&planted(0.32), 3.2), Some(ClipClass::Areas));
    let mut none = s.clone();
    none.as_object_mut().unwrap().remove("census");
    assert_eq!(clip_class(&none, 3.2), None);
}

/// Rule 1 (no rung where nothing or isolated glints clip) and the root's
/// ruling of 2026-12-14 on areas: never lengthened past the full exposure,
/// stored fit or not. The other conditions of rule 3 are met throughout (13
/// planes, a stored fit).
#[test]
fn isolated_glints_take_no_rung_and_areas_are_never_lengthened() {
    let c = decide_past(&planted(0.30), span(23), Some(true));
    assert!(c.chosen.past_full, "{:?}", c.chosen);
    assert_eq!(c.chosen.shutter, code(32, 10));
    assert_eq!(
        (c.chosen.clip, c.highlight, c.chosen.rungs_s),
        (Some(ClipClass::Isolated), None, 0.0)
    );
    let w = c.base_words.clone().unwrap();
    assert!(
        w.contains("only isolated glints clip at it") && w.contains("no highlight groups"),
        "{w}"
    );
    assert!(c.line(0).contains(&w), "{}", c.line(0));
    assert!(
        c.words().contains("without highlight groups"),
        "{}",
        c.words()
    );
    // Areas at 3.2 s: left out; the longest base still isolated is taken.
    let c = decide_past(&planted(0.35), span(23), Some(true));
    assert!(
        c.chosen.past_full && c.chosen.seconds < 3.0,
        "{:?}",
        c.chosen
    );
    assert_eq!(c.chosen.clip, Some(ClipClass::Isolated));
    assert!(c.excluded_by_restoration > 0);
    // Areas at every base past the full exposure: never lengthened, though a
    // stored fit lies near the focus; the line says why.
    let mut areas = planted(0.30);
    areas["census"]["g"] = json!({"p999": 0.5, "p9999": 0.98, "max": 1.2});
    assert_eq!(clip_class(&areas, 1.3), Some(ClipClass::Areas));
    let c = decide_past(&areas, span(23), Some(true));
    assert!(
        !c.chosen.past_full && c.chosen.shutter == code(1, 1),
        "{:?}",
        c.chosen
    );
    let w = c.base_words.unwrap();
    assert!(
        w.starts_with("The base was not lengthened past the full exposure (1.0 s): bright areas would clip at 1.3 s")
            && w.contains("the restoration loses the tiles they clip"),
        "{w}"
    );
}

/// Rule 3, conservative: never past the full exposure without a stored lens
/// fit near the focus (the plan cannot count the restoration's tiles), nor
/// with fewer than 13 planes over the subject. Each case with its other side.
#[test]
fn never_past_the_full_exposure_where_the_restoration_could_be_short() {
    let s = planted(0.30);
    for stored in [None, Some(false)] {
        let c = decide_past(&s, span(23), stored);
        assert!(
            !c.chosen.past_full && c.chosen.shutter == code(1, 1),
            "{:?}",
            c.chosen
        );
        assert!(
            c.excluded_by_restoration >= 5,
            "{}",
            c.excluded_by_restoration
        );
        let w = c.base_words.clone().unwrap();
        assert!(
            w.starts_with("The base was not lengthened past the full exposure (1.0 s): at 1.3 s isolated glints would clip")
                && w.contains("the plan cannot tell whether the restoration would keep the 8 clear in-focus tiles"),
            "{w}"
        );
        let store_words = if stored.is_none() {
            "the store of lens fits could not be read"
        } else {
            "no stored lens fit lies near this focus"
        };
        assert!(w.ends_with(store_words), "{w}");
        assert!(
            c.line(0).contains("The base was not lengthened"),
            "{}",
            c.line(0)
        );
    }
    // The other side: a stored fit near the focus, 13 planes.
    let c = decide_past(&s, span(23), Some(true));
    assert!(
        c.chosen.past_full && c.chosen.shutter == code(32, 10),
        "{:?}",
        c.chosen
    );
    // Only 4 s is left out: areas clip there (full scale at 0.25 of
    // the 1 s frame, under the 99.99th percentile, 0.30).
    assert_eq!(c.excluded_by_restoration, 1);
    // Too few planes for the depth map, a stored fit or not: night 5's
    // 8-plane stacks planned no tile.
    let c = decide_past(&s, span(40), Some(true));
    assert!(!c.chosen.past_full, "{:?}", c.chosen);
    let w = c.base_words.unwrap();
    assert!(
        w.contains("the plan puts only 8 planes over the subject"),
        "{w}"
    );
    assert!(w.contains("has been seen to need 13"), "{w}");
}

/// The store: the engine cache the desktop's renders use (one source); a
/// fit counts only for its own camera, lens and converter (by name),
/// aperture, focus within 1 000 units and a passed screen; and no test's
/// workspace reads a product cache.
#[test]
fn the_store_is_the_engines_and_a_fit_counts_only_for_its_own_gear() {
    // One source for the plan and the renders: the cache the render jobs set.
    assert_eq!(
        engine_store_path(),
        strehl_cli::default_cache_root().join("optical-cutoffs.json")
    );
    let dir = tempfile::tempdir().unwrap();
    let ws = super::super::CaptureWorkspace::new(Some(dir.path().join("capture.json")));
    assert!(
        ws.exposure_store.starts_with(dir.path()),
        "{:?}",
        ws.exposure_store
    );
    assert_ne!(ws.exposure_store, engine_store_path());

    let fit = json!({"camera": "ILCE-7CR", "lens_model": "FE 100mm F2.8 Macro GM OSS + 2X Teleconverter",
                     "f_number": 8.0, "focus": 56_270.0, "screen": {"version": 1, "pass": true}});
    let store = |f: Value| json!({"schema": "strehl.optical-cutoffs.v1", "fits": [f]});
    let lens = Some("FE 100mm F2.8 Macro GM OSS + 2X Teleconverter");
    let near =
        |f: Value, focus: f64| stored_fit_near(&store(f), Some("ILCE-7CR"), lens, Some(800), focus);
    assert!(near(fit.clone(), 56_360.0));
    assert!(near(fit.clone(), 57_270.0));
    assert!(!near(fit.clone(), 57_271.0));
    let mut other = fit.clone();
    other["lens_model"] = json!("FE 100mm F2.8 Macro GM OSS");
    assert!(!near(other, 56_360.0));
    let mut wide = fit.clone();
    wide["f_number"] = json!(5.6);
    assert!(!near(wide, 56_360.0));
    let mut unscreened = fit.clone();
    unscreened["screen"]["pass"] = json!(false);
    assert!(!near(unscreened.clone(), 56_360.0));
    unscreened.as_object_mut().unwrap().remove("screen");
    assert!(!near(unscreened, 56_360.0));
    assert!(!stored_fit_near(
        &store(fit),
        None,
        lens,
        Some(800),
        56_360.0
    ));
}

/// The real surveys, and what the switch would plan on the owner's rig
/// (section 14). Night 3's Calibrate survey of the beetle
/// (`results/night5/survey-beetle-night3.json`, `strehl survey
/// --coherent-width` on the installed CLI, from the review) and the recorded
/// pronotum survey of the green scarab (its only edit: the body-first
/// ceiling at two stops, which the survey of its day did not write yet).
#[test]
fn what_the_switch_plans_on_the_real_surveys() {
    let beetle: Value = serde_json::from_str(include_str!(
        "../../../experiments/frontier-impl-2026-12-10/expose-long/results/night5/survey-beetle-night3.json"
    ))
    .unwrap();
    let bdepth = depth_for(&beetle, None, Held::default(), None, true).unwrap();
    let mut scarab = recorded();
    scarab["advice"]["body_first"] = json!({"s": 4.0 * 2.236});
    let sdepth = || Depth {
        bounds: (30_000, 30_279),
        step: 32,
        today_step: 10,
        width: Some(72.3),
    };
    let none = super::super::stand::StandData::default();
    let long = long_stand();
    let show = |what: &str, c: &Choice| {
        let t = c.time.clone().unwrap();
        println!(
            "{what}: {} at {}; highlight {:?} ladder {:?} every {}; step {} planes {} capture {:.0} s; today {:?} step {} planes {} {:.0} s | {}",
            super::super::style::shutter_label(c.chosen.shutter),
            super::super::style::iso_label(c.chosen.iso),
            c.highlight.map(super::super::style::shutter_label),
            c.ladder
                .iter()
                .map(|&r| super::super::style::shutter_label(r))
                .collect::<Vec<_>>(),
            c.every,
            t.step,
            t.planes,
            t.seconds,
            t.today_shutter.map(super::super::style::shutter_label),
            t.today_step,
            t.today_planes,
            t.today_seconds.unwrap_or(0.0),
            c.base_words.clone().unwrap_or_default()
        );
    };
    // The beetle's survey writes no body-first ceiling: nothing past its full
    // exposure (8.3 s at ISO 100) is considered, whatever the stand or store.
    let c = decide_on_stand(&none, &beetle, bdepth.clone(), Some(false), 800);
    show("beetle, no stand record", &c);
    assert!(!c.chosen.past_full && c.ceiling_s.is_none());
    assert_eq!(c.time.clone().unwrap().planes, 63);
    let c = decide_on_stand(&long, &beetle, bdepth.clone(), Some(true), 800);
    show("beetle, a long stand", &c);
    assert!(
        !c.chosen.past_full && c.chosen.seconds > 4.9 && c.chosen.seconds < 5.1,
        "{:?}",
        c.chosen
    );
    // The scarab: no stand record caps it at 1.3 s, under its 2.24 s.
    let c = decide_on_stand(&none, &scarab, sdepth(), Some(true), 100);
    show("scarab, no stand record", &c);
    assert!(
        !c.chosen.past_full && (c.chosen.seconds - 2.0).abs() < 0.01,
        "{:?}",
        c.chosen
    );
    // A long stand: areas clip at every base past 2.24 s, so it is never
    // lengthened, stored fit or not (step 32's 10 planes would also refuse).
    for stored in [Some(false), Some(true)] {
        let c = decide_on_stand(&long, &scarab, sdepth(), stored, 100);
        show(&format!("scarab, a long stand, stored fit {stored:?}"), &c);
        assert!(
            !c.chosen.past_full && (c.chosen.seconds - 2.0).abs() < 0.01,
            "{:?}",
            c.chosen
        );
        assert!(
            c.base_words
                .unwrap()
                .contains("bright areas would clip at 2.5 s")
        );
    }
    // At step 20 (14 planes) and with a stored fit it is still never
    // lengthened: areas clip at every base past its 2.24 s (the ruling).
    let step20 = Depth {
        step: 20,
        ..sdepth()
    };
    let c = decide_on_stand(&long, &scarab, step20.clone(), Some(true), 100);
    show("scarab, a long stand, step 20, stored fit", &c);
    assert!(!c.chosen.past_full, "{:?}", c.chosen);
    assert!(
        c.base_words
            .clone()
            .unwrap()
            .contains("bright areas would clip at 2.5 s")
    );
    let c = decide_on_stand(&long, &scarab, step20, Some(false), 100);
    assert!(!c.chosen.past_full, "{:?}", c.chosen);
}
