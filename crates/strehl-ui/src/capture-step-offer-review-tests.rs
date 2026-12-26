//! Review of lane step-offer (reviewer's tests, not product code). The D1 to
//! D5 tests assert what the brief asks for and failed at f3208cddf (they
//! were `ignore`d there); taken into the lane's branch after the review and
//! run with the rest. `review_probe` prints what the
//! review record quotes (`--nocapture`).
use super::control_harness as sim;
use super::step_offer_tests as offer;
use super::*;
use crate::capture_client::TestInbox;
use strehl_capture::session::Session;

const ON: [(&str, &str); 1] = [("capture-step-offer.json", r#"{"offer":true}"#)];

/// Pumps until nothing is waiting to be sent and the camera is idle.
fn settle(session: &Session, root: &Path, ws: &mut CaptureWorkspace, inbox: &TestInbox) {
    sim::pump_until(session, root, ws, inbox, &mut Vec::new(), |ws, st| {
        ws.fill_queue.is_empty()
            && ws.station.mark_at.is_none()
            && ws.station.mark_queue.is_empty()
            && ws.pending_highlight.is_none()
            && st["busy"] == false
    });
    sim::pump(session, root, ws, inbox, &mut Vec::new());
    sim::pump_until(session, root, ws, inbox, &mut Vec::new(), |ws, _| {
        let s = ws.snapshot_typed();
        s.fresh() && s.host.editable && !s.pending
    });
    // A dragged bound that was given up is on its way no more either.
    assert_eq!(ws.error, None);
}

/// A later calibration of the same subject ends (as the lane's own
/// interface test makes one), and its fill is sent.
fn later_calibration(session: &Session, root: &Path, ws: &mut CaptureWorkspace, inbox: &TestInbox) {
    ws.pass.stage = measure::Stage::Return {
        target: session.state()["position"].as_u64().unwrap() as u16,
        exposure_sent: true,
        moved: None,
    };
    ws.pass.finished = None;
    sim::pump(session, root, ws, inbox, &mut Vec::new());
    settle(session, root, ws, inbox);
}

/// Use, then a pass of the same calibration again: returns the host's plan
/// after Use and after the later calibration, and the line after it.
fn use_then_recalibrate(root: &Path) -> (Value, Value, Value) {
    let session = sim::simulator(root, None);
    sim::ready(&session);
    let desk = root.join("desktop");
    std::fs::create_dir_all(&desk).unwrap();
    std::fs::write(desk.join(ON[0].0), ON[0].1).unwrap();
    let mut ws = CaptureWorkspace::new(Some(desk.join("capture.json")));
    let inbox = sim::attach(&mut ws, &session);
    let target = session.state()["position"].as_u64().unwrap() as u16;
    let mut facts = fixture::pass_facts(true);
    facts.survey.as_mut().unwrap()["step"]["coherent"] = offer::weevil_coherent();
    ws.pass = measure::Pass {
        stage: measure::Stage::Return {
            target,
            exposure_sent: true,
            moved: None,
        },
        facts,
        started: Some(Instant::now()),
        ..Default::default()
    };
    sim::pump(&session, root, &mut ws, &inbox, &mut Vec::new());
    settle(&session, root, &mut ws, &inbox);
    ws.answer_step_offer(true).unwrap();
    settle(&session, root, &mut ws, &inbox);
    let after_use = session.state()["plan"].clone();
    later_calibration(&session, root, &mut ws, &inbox);
    let after_later = session.state()["plan"].clone();
    let line = ws.snapshot()["plan_view"]["step_offer"].clone();
    (after_use, after_later, line)
}

/// D1: after Use, a later calibration moves Start and End back in to its own
/// (narrower) bounds while the step stays 12: Use did not hold the ends it
/// moved, as marking them by hand would (`MarkStart` sets `held.bounds`).
#[test]
fn d1_a_later_calibration_keeps_the_ends_use_set() {
    let root = tempfile::tempdir().unwrap();
    let (after_use, after_later, line) = use_then_recalibrate(root.path());
    assert_eq!(
        (&after_use["start"], &after_use["end"], &after_use["step"]),
        (&json!(37_053), &json!(37_817), &json!(12))
    );
    assert_eq!(
        (
            &after_later["start"],
            &after_later["end"],
            &after_later["step"]
        ),
        (&json!(37_053), &json!(37_817), &json!(12)),
        "the later calibration moved Use's ends; line {line}"
    );
}

/// A host plan as the lane's unit tests make one: Start and End, step,
/// highlight groups every `every` planes, four shots at 1/2 s.
fn host(start: u16, end: u16, step: u16, every: u16) -> Snapshot {
    let mut s = Snapshot {
        online: true,
        observed: Some(Instant::now()),
        ..Default::default()
    };
    s.set_state(
        json!({"camera_revision":1,"plan_revision":1,"sequence_id":1,"phase":"ready",
        "connected":true,"busy":false,"editable":true,"position":start,
        "plan":{"start":start,"end":end,"step":step,"settle_ms":500,"approach":128,
            "capture_timeout_s":120,"highlight":{"shutter": (1u64 << 16) | 15, "every": every,
            "first_plane": 1, "last_plane": u32::MAX, "shots": 4}},
        "start_set":true,"end_set":true,"shots_per_plane":4,
        "exposure":{"iso":100,"shutter":(1u64 << 16) | 2}}),
    );
    s
}

/// D2: Use spaces the groups every plane at step 12 (from every 2 at the
/// calibration's step) but does not hold the exposure, so a later
/// calibration's fill sends its own groups every 2 planes again; the step
/// stays 12 (held). The line then compares the groups with the host's step
/// (12), not the calibration's, and says "in use": groups 24 units apart in
/// focus, the spacing the planner's rule exists to prevent, with no word.
#[test]
fn d2_after_a_later_calibration_the_groups_are_not_said_in_use() {
    let mut survey = fixture::pass_facts(true).survey.unwrap();
    survey["advice"] = json!({"suggested":"highlight_pass",
        "highlight_pass":{"base_code":393_226u64,"short_code":65_551u64}});
    // What Use leaves held: the step only (the lane's interface test).
    let held = measure::Held {
        step: true,
        ..Default::default()
    };
    let (later, _, _) = measure::fill_with(&survey, held, Some((37_053, 37_817)), None);
    assert!(
        later
            .iter()
            .any(|i| matches!(i, plan::PlanIntent::UseAdvice { every: 2, .. })),
        "the later fill re-sends groups every 2 planes: {later:?}"
    );
    // The host after that fill: step 12, Use's ends, groups every 2 planes.
    let s = host(37_053, 37_817, 12, 2);
    let o = step_offer::Offer {
        step: 12,
        bounds: (37_053, 37_817),
        // Taken in by the lane after the review: the offer now carries the
        // calibration's step and groups' spacing (none planned here).
        today: measure::step_for(45.0),
        every: None,
        pass: None,
        answer: Some(step_offer::Answer::Used),
    };
    let v = step_offer::view(&o, &s, 0.0, Some(9)).unwrap();
    assert_ne!(
        v.state,
        step_offer::State::InUse,
        "said in use with groups every 2 planes at step 12: {v:?}"
    );
}

/// D3: the line says "in use" for a step nobody pressed Use for: the owner
/// sets step 12 and marks the same Start and End from the phone page (or
/// types them), and the column's markers (the review card, Accept all)
/// become the offer's.
#[test]
fn d3_in_use_only_after_use() {
    let root = tempfile::tempdir().unwrap();
    let (session, mut ws, inbox) =
        offer::ended_pass(root.path(), &ON, Some(offer::weevil_coherent()));
    let today = offer::filled(&session, root.path(), &mut ws, &inbox)["step"].clone();
    settle(&session, root.path(), &mut ws, &inbox);
    let before = {
        let s = ws.snapshot_typed();
        ws.pass_view(&s, Instant::now()).values
    };
    // By hand, on the host (as the phone page or the step table would).
    for (id, c) in [
        ("review-hand-f1", Command::Focus { target: 37_053 }),
        ("review-hand-m1", Command::Mark { start: true }),
        ("review-hand-f2", Command::Focus { target: 37_817 }),
        ("review-hand-m2", Command::Mark { start: false }),
    ] {
        sim::dispatch(&session, id, c).unwrap();
        sim::pump_until(
            &session,
            root.path(),
            &mut ws,
            &inbox,
            &mut Vec::new(),
            |_, st| st["busy"] == false,
        );
    }
    let s = ws.snapshot_typed();
    ws.held.step = true;
    ws.apply_plan(&s, plan::PlanIntent::SetStep(12));
    sim::pump_until(
        &session,
        root.path(),
        &mut ws,
        &inbox,
        &mut Vec::new(),
        |_, st| st["plan"]["step"] == 12 && st["busy"] == false,
    );
    sim::pump(&session, root.path(), &mut ws, &inbox, &mut Vec::new());
    let snap = ws.snapshot();
    let s = ws.snapshot_typed();
    let after = ws.pass_view(&s, Instant::now()).values;
    assert!(snap["tools"]["step_offer"]["offer"]["answer"].is_null());
    assert_ne!(
        snap["plan_view"]["step_offer"]["state"], "in_use",
        "in use without Use: {}",
        snap["plan_view"]["step_offer"]
    );
    assert_eq!(
        after.step,
        Some(today.as_u64().unwrap() as u16),
        "the review card's step marker became the offer's (was {before:?})"
    );
}

/// D4: a measured step equal to the calibration's own is "offered" as a
/// block that reads in use straight after the calibration, unasked.
#[test]
fn d4_a_measured_step_equal_to_the_calibrations_offers_nothing() {
    let today = measure::step_for(45.0);
    let w = (f64::from(today) + 0.5) / 0.6;
    let mut c = offer::weevil_coherent();
    c["width"] = json!(w);
    c["bands"][2]["width"] = json!(w);
    let root = tempfile::tempdir().unwrap();
    let (session, mut ws, inbox) = offer::ended_pass(root.path(), &ON, Some(c));
    offer::filled(&session, root.path(), &mut ws, &inbox);
    let snap = ws.snapshot();
    assert_eq!(
        snap["tools"]["step_offer"]["offer"]["step"], today,
        "precondition: the planner's step equals the calibration's ({w:.2} units)"
    );
    assert!(
        snap["plan_view"]["step_offer"].is_null(),
        "a block for no change: {}",
        snap["plan_view"]["step_offer"]
    );
}

/// D5: the calibration is stale (the outline changed after the survey); the
/// review card says "calibrate again", the block still offers Use.
#[test]
fn d5_no_offer_from_a_stale_calibration() {
    let root = tempfile::tempdir().unwrap();
    let (session, mut ws, inbox) =
        offer::ended_pass(root.path(), &ON, Some(offer::weevil_coherent()));
    offer::filled(&session, root.path(), &mut ws, &inbox);
    ws.pass.outline_key = Some("another outline".into());
    let s = ws.snapshot_typed();
    let v = ws.pass_view(&s, Instant::now());
    assert!(v.stale.is_some(), "precondition: the pass is stale");
    assert!(
        v.step_offer.view.is_none(),
        "offered from a stale calibration: {:?}",
        v.step_offer.view
    );
}

/// Probe: the owner's marks held (set with "Mark start here" / "Mark end
/// here", or X57's reuse, before the calibration): is anything offered?
#[test]
fn review_probe_held_marks() {
    let root = tempfile::tempdir().unwrap();
    let root = root.path();
    let session = sim::simulator(root, None);
    sim::ready(&session);
    // The owner's marks where the calibration would put them.
    for (id, c) in [
        ("review-held-f1", Command::Focus { target: 37_087 }),
        ("review-held-m1", Command::Mark { start: true }),
        ("review-held-f2", Command::Focus { target: 37_783 }),
        ("review-held-m2", Command::Mark { start: false }),
    ] {
        sim::dispatch(&session, id, c).unwrap();
        let end = Instant::now() + std::time::Duration::from_secs(60);
        while session.state()["busy"] != false {
            assert!(Instant::now() < end);
            std::thread::sleep(std::time::Duration::from_millis(20));
        }
    }
    let desk = root.join("desktop");
    std::fs::create_dir_all(&desk).unwrap();
    std::fs::write(desk.join(ON[0].0), ON[0].1).unwrap();
    let mut ws = CaptureWorkspace::new(Some(desk.join("capture.json")));
    let inbox = sim::attach(&mut ws, &session);
    let target = session.state()["position"].as_u64().unwrap() as u16;
    let mut facts = fixture::pass_facts(true);
    facts.survey.as_mut().unwrap()["step"]["coherent"] = offer::weevil_coherent();
    ws.held.bounds = true;
    ws.pass = measure::Pass {
        stage: measure::Stage::Return {
            target,
            exposure_sent: true,
            moved: None,
        },
        facts,
        started: Some(Instant::now()),
        ..Default::default()
    };
    sim::pump(&session, root, &mut ws, &inbox, &mut Vec::new());
    settle(&session, root, &mut ws, &inbox);
    let snap = ws.snapshot();
    println!(
        "PROBE held-marks host=({},{}) step={} tools={} line={}",
        session.state()["plan"]["start"],
        session.state()["plan"]["end"],
        session.state()["plan"]["step"],
        snap["tools"]["step_offer"],
        snap["plan_view"]["step_offer"]
    );
}

/// Facts the record quotes, printed: off with a damaged or a stale option
/// file, and the host's plan after Use against the same values set by hand.
#[test]
fn review_probe() {
    // Off with files main never reads.
    for (name, text) in [
        ("off-file", r#"{"offer":false,"later":1}"#),
        ("damaged", "{not json"),
        ("wrong-type", r#"{"offer":"yes"}"#),
    ] {
        let root = tempfile::tempdir().unwrap();
        let (session, mut ws, inbox) = offer::ended_pass(
            root.path(),
            &[("capture-step-offer.json", text)],
            Some(offer::weevil_coherent()),
        );
        let queued = format!("{:?}", ws.fill_queue);
        offer::filled(&session, root.path(), &mut ws, &inbox);
        let after =
            std::fs::read(root.path().join("desktop").join("capture-step-offer.json")).unwrap();
        println!(
            "PROBE off {name}: error={:?} line={} queued_len={} file_unchanged={}",
            ws.error,
            ws.snapshot()["plan_view"]["step_offer"],
            queued.len(),
            after == text.as_bytes()
        );
    }
    // Use against the same values by hand (no option file on the hand path).
    let mut plans = Vec::new();
    for by_hand in [false, true] {
        let root = tempfile::tempdir().unwrap();
        let files: &[(&str, &str)] = if by_hand { &[] } else { &ON };
        let (session, mut ws, inbox) =
            offer::ended_pass(root.path(), files, Some(offer::weevil_coherent()));
        offer::filled(&session, root.path(), &mut ws, &inbox);
        settle(&session, root.path(), &mut ws, &inbox);
        let mut sent = Vec::new();
        if by_hand {
            let s = ws.snapshot_typed();
            ws.apply_plan(&s, plan::PlanIntent::UseSubjectBounds(37_053, 37_817));
            ws.held.step = true;
            ws.apply_plan(&s, plan::PlanIntent::SetStep(12));
        } else {
            ws.answer_step_offer(true).unwrap();
        }
        for _ in 0..3 {
            sim::pump(&session, root.path(), &mut ws, &inbox, &mut sent);
        }
        settle(&session, root.path(), &mut ws, &inbox);
        let mut plan = session.state()["plan"].clone();
        if let Some(o) = plan.as_object_mut() {
            o.remove("revision");
        }
        let kinds: Vec<String> = sent
            .iter()
            .map(|(_, c)| {
                format!("{c:?}")
                    .split([' ', '{', '('])
                    .next()
                    .unwrap()
                    .to_owned()
            })
            .collect();
        println!(
            "PROBE {} plan={plan} held={:?} sent={kinds:?}",
            if by_hand { "hand" } else { "use" },
            ws.held
        );
        plans.push(plan);
    }
    println!("PROBE plans_equal={}", plans[0] == plans[1]);
}
