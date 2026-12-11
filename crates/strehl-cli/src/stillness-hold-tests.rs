use super::*;

fn p(phase: Phase, at_s: u64, b2: f64, err: f64) -> HoldProbe {
    HoldProbe {
        phase,
        at_unix_ms: Some(1_000_000 + at_s * 1000),
        kept: [1.0, b2],
        kept_err: [0.005, err],
        inconclusive: false,
        blur_px: None,
    }
}

/// Six probes a phase, 60 s apart from `t0_s`, B2 = `values`.
fn phase(ph: Phase, t0_s: u64, values: &[f64], err: f64) -> Vec<HoldProbe> {
    values
        .iter()
        .enumerate()
        .map(|(i, &v)| p(ph, t0_s + 60 * i as u64, v, err))
        .collect()
}

const HELD_AT: u64 = 1_000_000 + 330 * 1000;

#[test]
fn a_hold_that_helps_reads_helps_and_its_settle() {
    let mut v = phase(
        Phase::Released,
        0,
        &[0.89, 0.88, 0.90, 0.89, 0.90, 0.88],
        0.02,
    );
    // Held from 330 s: the first probe (30 s after) is still shaking.
    v.extend(phase(
        Phase::Held,
        360,
        &[0.90, 0.98, 0.97, 0.98, 0.99, 0.98],
        0.02,
    ));
    let m = measure(&v, Some(HELD_AT));
    assert_eq!(m.verdict, Verdict::Helps, "{:?}", m.lines);
    let d = m.difference.unwrap();
    assert!((d - (0.9667 - 0.8900)).abs() < 1e-3, "{d}");
    // Settled from the second held probe, 420 s: 90 s after the hold.
    assert_eq!(m.settle_s, Some(90), "{:?}", m.lines);
    assert!(m.lines[0].starts_with("Mid-band signal kept: 0.89 +- 0.01 released, 0.97 +- 0.01 held (6 and 6 probes): the hold helps"), "{}", m.lines[0]);
    assert!(
        m.lines
            .iter()
            .any(|l| l
                == "The stand settles in about 90 s after the hold; offered as its settle time")
    );
    // Control: without the hold's time the settle is not offered.
    let m = measure(&v, None);
    assert_eq!(m.verdict, Verdict::Helps);
    assert_eq!(m.settle_s, None);
    assert!(m.reasons.iter().any(|r| r.contains("not known")));
}

#[test]
fn settle_rounds_up_and_reads_zero_when_settled_at_once() {
    let mut v = phase(Phase::Released, 0, &[0.89, 0.89, 0.89], 0.01);
    v.extend(phase(Phase::Held, 331, &[0.98, 0.98, 0.98], 0.01));
    let m = measure(&v, Some(HELD_AT));
    assert_eq!(m.verdict, Verdict::Helps);
    // 1 s after the hold rounds up to 10 s.
    assert_eq!(m.settle_s, Some(10));
    let m = measure(&v, Some(HELD_AT + 5000));
    assert_eq!(m.settle_s, Some(0));
}

#[test]
fn settle_not_found_when_the_held_probes_never_hold_a_level() {
    let mut v = phase(Phase::Released, 0, &[0.80, 0.80, 0.80, 0.80], 0.005);
    // Climbing all the way: each held probe more than 2 sigma from the late mean
    // except the last; one probe alone does not show a level.
    v.extend(phase(Phase::Held, 360, &[0.86, 0.90, 0.94, 0.98], 0.005));
    let m = measure(&v, Some(HELD_AT));
    assert_eq!(m.verdict, Verdict::Helps, "{:?}", m.lines);
    assert_eq!(m.settle_s, None, "{:?}", m.lines);
    assert!(
        m.lines
            .iter()
            .any(|l| l.starts_with("How long the stand takes to settle could not be read"))
    );
    // The failing variant of the same series: the last two agree, so it settles.
    let mut w = phase(Phase::Released, 0, &[0.80, 0.80, 0.80, 0.80], 0.005);
    w.extend(phase(Phase::Held, 360, &[0.86, 0.90, 0.98, 0.98], 0.005));
    let m = measure(&w, Some(HELD_AT));
    assert_eq!(m.settle_s, Some(150), "{:?}", m.lines);
}

/// Released mean 0.9, held mean 0.9 + `d`; both phases' error exactly 0.01
/// (stated error 0.01 * sqrt(4) = 0.02, no scatter), so the difference's
/// error is 0.01 * sqrt(2).
fn edge(d: f64) -> HoldMeasure {
    let mut v = phase(Phase::Released, 0, &[0.9; 4], 0.02);
    v.extend(phase(Phase::Held, 360, &[0.9 + d; 4], 0.02));
    measure(&v, Some(HELD_AT))
}

#[test]
fn two_sigma_edge_on_both_sides() {
    let two_sigma = 2.0 * 0.01 * 2f64.sqrt();
    let m = edge(two_sigma * 0.99);
    assert_eq!(m.verdict, Verdict::NoDifference, "{:?}", m.lines);
    assert!((m.difference_err.unwrap() - 0.01 * 2f64.sqrt()).abs() < 1e-12);
    assert!(
        m.lines[0].ends_with("no measurable difference: within +-0.03"),
        "{}",
        m.lines[0]
    );
    assert_eq!(m.settle_s, None);
    assert_eq!(edge(two_sigma * 1.01).verdict, Verdict::Helps);
    assert_eq!(edge(-two_sigma * 0.99).verdict, Verdict::NoDifference);
    let w = edge(-two_sigma * 1.01);
    assert_eq!(w.verdict, Verdict::Worse);
    assert!(
        w.lines[0].ends_with("the stand was less still with it held"),
        "{}",
        w.lines[0]
    );
    assert_eq!(w.settle_s, None);
}

#[test]
fn the_phase_error_is_never_below_the_stated_error() {
    // Identical values: sample sd 0, so the stated error rules.
    let v = phase(Phase::Released, 0, &[0.9; 4], 0.04);
    let f = figure(&v.iter().collect::<Vec<_>>()).unwrap();
    assert!((f.err - 0.02).abs() < 1e-12, "{}", f.err);
    // Scattered values with small stated errors: the scatter rules.
    let v = phase(Phase::Released, 0, &[0.8, 1.0, 0.8, 1.0], 0.001);
    let f = figure(&v.iter().collect::<Vec<_>>()).unwrap();
    let sd = (4.0 * 0.01 / 3.0f64).sqrt();
    assert!((f.err - sd / 2.0).abs() < 1e-12, "{}", f.err);
    // The scatter makes an apparent gain no difference.
    let mut v = phase(Phase::Released, 0, &[0.8, 1.0, 0.8, 1.0], 0.001);
    v.extend(phase(Phase::Held, 360, &[0.95, 0.95, 0.95, 0.95], 0.001));
    assert_eq!(measure(&v, Some(HELD_AT)).verdict, Verdict::NoDifference);
}

#[test]
fn too_few_or_inconclusive_probes_are_inconclusive() {
    // One held probe.
    let mut v = phase(Phase::Released, 0, &[0.89, 0.89, 0.89], 0.01);
    v.extend(phase(Phase::Held, 360, &[0.98], 0.01));
    let m = measure(&v, Some(HELD_AT));
    assert_eq!(m.verdict, Verdict::Inconclusive);
    assert!(m.held.as_ref().is_some_and(|h| h.used == 1));
    assert_eq!(m.difference, None);
    assert!(
        m.lines[0].contains("with the hold held 1 of 1 probe was usable (2 needed)"),
        "{}",
        m.lines[0]
    );
    // Its control: a second held probe makes it a verdict.
    let mut w = v.clone();
    w.push(p(Phase::Held, 420, 0.98, 0.01));
    assert_eq!(measure(&w, Some(HELD_AT)).verdict, Verdict::Helps);
    // Inconclusive probes are not used: two of three released set aside.
    let mut v = phase(Phase::Released, 0, &[0.89, 0.50, 0.50], 0.01);
    v[1].inconclusive = true;
    v[2].inconclusive = true;
    v.extend(phase(Phase::Held, 360, &[0.98, 0.98, 0.98], 0.01));
    let m = measure(&v, Some(HELD_AT));
    assert_eq!(m.verdict, Verdict::Inconclusive, "{:?}", m.lines);
    assert_eq!(m.released.as_ref().unwrap().used, 1);
    assert_eq!(m.released.as_ref().unwrap().probes, 3);
    assert!(
        m.lines
            .iter()
            .any(|l| l.starts_with("2 of 3 probes with the hold released could not be read"))
    );
    // No released probe at all.
    let v = phase(Phase::Held, 360, &[0.98, 0.98], 0.01);
    let m = measure(&v, None);
    assert_eq!(m.verdict, Verdict::Inconclusive);
    assert!(m.released.is_none());
    assert!(
        m.reasons
            .iter()
            .any(|r| r == "no probe was taken with the hold released")
    );
    // An inconclusive probe among enough usable ones is only reported.
    let mut v = phase(Phase::Released, 0, &[0.89, 0.89, 0.30], 0.01);
    v[2].inconclusive = true;
    v.extend(phase(Phase::Held, 360, &[0.98, 0.98, 0.98], 0.01));
    let m = measure(&v, Some(HELD_AT));
    assert_eq!(m.verdict, Verdict::Helps);
    assert!((m.released.as_ref().unwrap().kept - 0.89).abs() < 1e-12);
}

#[test]
fn no_line_names_an_appliance() {
    let mut v = phase(Phase::Released, 0, &[0.89, 0.88, 0.90, 0.89], 0.02);
    v.extend(phase(Phase::Held, 360, &[0.90, 0.98, 0.97, 0.98], 0.02));
    let mut all = measure(&v, Some(HELD_AT)).lines;
    all.extend(edge(0.0).lines);
    all.extend(edge(-0.1).lines);
    all.extend(measure(&v[..1], None).lines);
    for l in all {
        let low = l.to_lowercase();
        for w in ["heat", "furnace", "fan", "pump", "fridge", "thermostat"] {
            assert!(!low.contains(w), "{l}");
        }
    }
}

#[test]
fn from_report_reads_a_probe_json() {
    // The shape of `strehl stillness probe --json` (fields trimmed).
    let j: serde_json::Value = serde_json::from_str(
        r#"{
  "kind": "stillness-probe",
  "measured_unix_ms": 1796990000000,
  "captured_unix_ms": 1796948060024,
  "long_s": null,
  "short_s": null,
  "probe": {
    "kept": [0.99333, 0.98987],
    "kept_err": [0.00738, 0.02442],
    "blur_px": 0.109,
    "blur_px_err": 0.053,
    "inconclusive": false,
    "reasons": []
  },
  "lines": []
}"#,
    )
    .unwrap();
    let p = HoldProbe::from_report(Phase::Held, &j).unwrap();
    assert_eq!(p.phase, Phase::Held);
    assert_eq!(p.at_unix_ms, Some(1796948060024));
    assert_eq!(p.kept, [0.99333, 0.98987]);
    assert_eq!(p.kept_err, [0.00738, 0.02442]);
    assert!(!p.inconclusive);
    assert_eq!(p.blur_px, Some(0.109));
    // Without its capture time: the measurement's.
    let mut k = j.clone();
    k["captured_unix_ms"] = serde_json::Value::Null;
    k["probe"]["inconclusive"] = true.into();
    let q = HoldProbe::from_report(Phase::Released, &k).unwrap();
    assert_eq!(q.at_unix_ms, Some(1796990000000));
    assert!(q.inconclusive && !q.usable());
    // Not a probe report.
    assert!(HoldProbe::from_report(Phase::Held, &serde_json::json!({"kind": "x"})).is_none());
    let mut bad = j.clone();
    bad["probe"]["kept"] = serde_json::json!([0.9]);
    assert!(HoldProbe::from_report(Phase::Held, &bad).is_none());
}

#[test]
fn the_measure_round_trips_through_json() {
    let mut v = phase(Phase::Released, 0, &[0.89, 0.88, 0.90], 0.02);
    v.extend(phase(Phase::Held, 360, &[0.98, 0.97, 0.98], 0.02));
    let m = measure(&v, Some(HELD_AT));
    let s = serde_json::to_string(&m).unwrap();
    assert!(s.contains("\"verdict\":\"helps\""), "{s}");
    let back: HoldMeasure = serde_json::from_str(&s).unwrap();
    assert_eq!(back, m);
    let s = serde_json::to_string(&v[0]).unwrap();
    assert!(s.contains("\"phase\":\"released\""), "{s}");
}
