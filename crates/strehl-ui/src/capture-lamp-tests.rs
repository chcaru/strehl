//! Frontier C5's desktop side: the settings, the check's commands, its
//! result against the lamp now, the strip chip and the lamp's history.
use super::*;
use serde_json::json;

fn snapshot(state: Value) -> Snapshot {
    let mut s = Snapshot {
        online: true,
        observed: Some(Instant::now()),
        ..Default::default()
    };
    s.set_state(state);
    s
}

fn ready(shots: u64, light: Value) -> Value {
    json!({"camera_revision":4,"plan_revision":3,"sequence_id":2,"phase":"ready","connected":true,
        "busy":false,"editable":true,"position":37556,"camera_model":"ILCE-7CR",
        "plan":{"start":37100,"end":37764,"step":7,"settle_ms":500,"approach":128,"capture_timeout_s":120},
        "shots_per_plane":shots,"pixel_shift_options":[1,4],
        "capabilities":{"survey_kind":true},
        "power":{"light":light,"camera":{"on":true,"watts":2.0},"available":true,
            "can_manage":true,"manage_stack":false,"warmup_seconds":5}})
}

fn steadiness(rms: f64) -> Steadiness {
    let levels: Vec<f64> = (0..FRAMES)
        .map(|i| 1000.0 * (1.0 + rms * if i % 2 == 0 { 1.0 } else { -1.0 }))
        .collect();
    lamp_check_cmd::steadiness(&levels).unwrap()
}

fn result(rms: f64, light_since: Option<Instant>) -> LampResult {
    LampResult {
        steadiness: steadiness(rms),
        at: Instant::now(),
        unix: 0,
        light_since,
    }
}

/// Off by default; the file round-trips; a bad frequency falls back to the
/// defaults with a message. The rung rule reaches `strehl survey` only when
/// it is on.
#[test]
fn settings_default_off_and_round_trip() {
    let d = LampSetting::default();
    assert!(!d.check_in_calibration && !d.rung_rule);
    assert_eq!(d.ripple_hz, 120.0);
    assert!(d.survey_args().is_empty(), "off: the survey as before");
    let on = LampSetting {
        rung_rule: true,
        ripple_hz: 100.0,
        ..d.clone()
    };
    assert_eq!(
        on.survey_args(),
        [OsString::from("--ripple-hz"), OsString::from("100")]
    );
    let dir = tempfile::tempdir().unwrap();
    let path = LampSetting::path(&dir.path().join("capture.json"));
    assert_eq!(LampSetting::load(&path), (d.clone(), None), "no file");
    on.save(&path).unwrap();
    assert_eq!(LampSetting::load(&path), (on, None));
    std::fs::write(&path, br#"{"ripple_hz": 0}"#).unwrap();
    let (fallback, why) = LampSetting::load(&path);
    assert_eq!(fallback, d);
    assert!(why.unwrap().contains("ripple"));
}

/// A four-shot camera is set to one shot for the frames and put back; a
/// single-shot camera is left alone. The frames are twenty at the lens's
/// position, a survey-kind run (never a stack), with power kept on.
#[test]
fn the_check_takes_twenty_single_frames_and_puts_the_shots_back() {
    let s = snapshot(ready(4, json!({"on":true,"watts":168.0})));
    let mut lamp = LampCheck::default();
    lamp.start(&s, None).unwrap();
    let Stage::Running { steps, restore, .. } = &lamp.stage else {
        panic!("running")
    };
    assert_eq!(
        Vec::from(steps.clone()),
        [Step::Shots(1), Step::Capture(37556)]
    );
    assert_eq!(Vec::from(restore.clone()), [Step::Shots(4)]);
    match Step::Capture(37556).command(&s) {
        Command::CapturePositions {
            positions,
            keep_power_on,
            kind,
            shutters,
        } => {
            assert_eq!(positions, vec![37556; FRAMES]);
            assert!(keep_power_on);
            assert_eq!(kind, PositionsKind::Survey);
            assert_eq!(shutters, None);
        }
        other => panic!("{other:?}"),
    }
    assert!(lamp.start(&s, None).is_err(), "one at a time");
    let one = snapshot(ready(1, json!({"on":true,"watts":168.0})));
    let mut lamp = LampCheck::default();
    lamp.start(&one, None).unwrap();
    let Stage::Running { steps, restore, .. } = &lamp.stage else {
        panic!("running")
    };
    assert_eq!(Vec::from(steps.clone()), [Step::Capture(37556)]);
    assert!(restore.is_empty());
    // The first poll sends the first command.
    let mut sent = Vec::new();
    lamp.poll(&one, Instant::now(), &mut |c| {
        sent.push(c);
        Ok(String::new())
    });
    assert_eq!(sent.len(), 1);
    assert!(matches!(sent[0], Command::CapturePositions { .. }));
}

/// The result against the lamp now (C5 step 2): steady, not steady, or
/// switched since. Control first: the same result with the lamp as it was
/// reads as measured.
#[test]
fn a_switch_after_the_check_makes_it_stale() {
    let t0 = Instant::now();
    let mut lamp = LampCheck::default();
    assert_eq!(lamp.state(Some(t0), Some(true)), State::Unchecked);
    lamp.last = Some(result(0.0004, Some(t0)));
    assert_eq!(lamp.state(Some(t0), Some(true)), State::Steady);
    let later = t0 + Duration::from_secs(60);
    assert_eq!(lamp.state(Some(later), Some(true)), State::Switched);
    assert_eq!(lamp.state(None, Some(false)), State::Switched);
    lamp.last = Some(result(0.017, Some(t0)));
    assert_eq!(lamp.state(Some(t0), Some(true)), State::NotSteady);
    // No outlets and no switch seen (a lamp powered by hand): the check
    // stands as measured.
    lamp.last = Some(result(0.0004, None));
    assert_eq!(lamp.state(None, None), State::Steady);
    // Review: frames taken with the outlet off (or not yet read), the lamp
    // switched on since: the check no longer speaks for it.
    assert_eq!(lamp.state(Some(later), Some(true)), State::Switched);
}

/// Review: only a check's own run is read and deleted. The run comes from
/// the host's last receipt, which can still name an earlier stack when none
/// of the check's frames has arrived. Control first: a check's run is
/// removed.
#[test]
fn only_the_checks_own_run_is_read_or_deleted() {
    let dir = tempfile::tempdir().unwrap();
    let run = |name: &str, manifest: Value| {
        let p = dir.path().join(name);
        std::fs::create_dir_all(&p).unwrap();
        std::fs::write(p.join("manifest.json"), manifest.to_string()).unwrap();
        std::fs::write(p.join("events.jsonl"), "").unwrap();
        p
    };
    let mut ready = snapshot(ready(1, json!(null)));
    let mut state = ready.state.clone();
    state["capabilities"]["survey_kind"] = json!(true);
    ready.set_state(state);
    let asked = Step::Capture(37556).asked(&ready).unwrap();
    let at = vec![37556u16; FRAMES];
    let check = run(
        "check",
        json!({"capture_kind":"survey","focus_positions":at,"planned_raws":FRAMES,"pixel_shift_shots":1}),
    );
    let stack = run(
        "stack",
        json!({"capture_kind":"plan","focus_positions":at,"planned_raws":312,"pixel_shift_shots":4}),
    );
    let positions = run(
        "positions",
        json!({"capture_kind":"positions","focus_positions":[37556,37570],"planned_raws":36,"pixel_shift_shots":1}),
    );
    let elsewhere = run(
        "elsewhere",
        json!({"capture_kind":"survey","focus_positions":vec![40000u16; FRAMES],"planned_raws":FRAMES,"pixel_shift_shots":1}),
    );
    assert_eq!(asked.judge(&check), Judgement::Mine);
    assert!(own_run::remove(&check, Some(&asked)));
    assert!(!check.exists(), "the check's run is deleted");
    for other in [&stack, &positions, &elsewhere] {
        assert_ne!(asked.judge(other), Judgement::Mine, "{}", other.display());
        assert!(!own_run::remove(other, Some(&asked)));
        assert!(other.exists(), "{} kept", other.display());
    }
}

/// The plan's line and the strip's chip: steady is an Ok chip with no fix;
/// not steady and switched are warnings whose fix checks again; never a
/// chip before a check.
#[test]
fn lines_and_chips() {
    let now = Instant::now();
    let mut lamp = LampCheck::default();
    assert!(lamp.chip(now, State::Unchecked).is_none());
    assert!(lamp.line(now, State::Unchecked).is_none());
    lamp.last = Some(result(0.0004, None));
    let line = lamp.line(now, State::Steady).unwrap();
    assert!(
        line.starts_with("Lamp steady to 0.04 % rms over 20 frames"),
        "{line}"
    );
    let chip = lamp.chip(now, State::Steady).unwrap();
    assert_eq!((chip.label, chip.mark, chip.fix), ("Lamp", Mark::Ok, None));
    lamp.last = Some(result(0.017, None));
    let line = lamp.line(now, State::NotSteady).unwrap();
    assert!(
        line.starts_with("The lamp is not steady: 1.70 % rms"),
        "{line}"
    );
    assert!(line.contains("measure again"), "{line}");
    let chip = lamp.chip(now, State::NotSteady).unwrap();
    assert_eq!(
        (chip.label, chip.mark, chip.fix),
        ("Lamp", Mark::Warn, Some(Fix::CheckLamp))
    );
    let chip = lamp.chip(now, State::Switched).unwrap();
    assert_eq!((chip.label, chip.mark), ("Lamp", Mark::Warn));
    assert!(chip.sentence.unwrap().contains("lens cap"));
    let v = lamp.public(now, State::NotSteady);
    assert_eq!(v["state"], "not_steady");
    assert_eq!(v["stage"], "idle");
    assert!(v["result"]["steadiness"]["rms"].as_f64().unwrap() > 0.01);
}

/// "Lamp on for N min" (C5 step 3): the host's count when it switched the
/// lamp on, else this desktop's; nothing without outlets.
#[test]
fn the_lamp_history_beside_the_plan() {
    let host = snapshot(ready(4, json!({"on":true,"watts":168.0,"on_for_s":725})));
    assert_eq!(history(&host, None).as_deref(), Some("Lamp on for 12 min"));
    let seen = snapshot(ready(4, json!({"on":true,"watts":168.0})));
    assert_eq!(
        history(&seen, Some(Duration::from_secs(3 * 3600 + 120))).as_deref(),
        Some("Lamp on for 3 h 2 min (as this desktop saw it)")
    );
    assert_eq!(history(&seen, None), None);
    let off = snapshot(ready(4, json!({"on":false,"watts":0.0})));
    assert_eq!(history(&off, None).as_deref(), Some("Lamp off"));
    let mut bare = ready(4, Value::Null);
    bare.as_object_mut().unwrap().remove("power");
    assert_eq!(history(&snapshot(bare), None), None);
}
