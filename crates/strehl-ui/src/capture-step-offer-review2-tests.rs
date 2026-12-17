//! Review of lane step-offer, round 2 (reviewer's tests, not product code),
//! against the lane's head 601fd798d. Tests marked `ignore` assert what the
//! root's ruling asks for and fail there; `r2_probe_*` print what the review
//! record quotes (`--nocapture`).
use super::control_harness as sim;
use super::*;
use crate::capture_client::TestInbox;
use strehl_capture::session::Session;

fn weevil_coherent() -> Value {
    super::step_offer_tests::weevil_coherent()
}

/// As the lane's `pass_with`: the simulator ready, `marks` (start, end) set
/// on the host before the calibration and held as "Mark start here" holds
/// them, the option on, the weevil's width and a highlight-pass advice
/// (groups every 2 planes), the pass ended and its fill sent.
fn pass_with(root: &Path, marks: Option<(u16, u16)>) -> (Session, CaptureWorkspace, TestInbox) {
    let session = sim::simulator(root, None);
    sim::ready(&session);
    if let Some((a, b)) = marks {
        for (id, c) in [
            ("review2-hand-f1", Command::Focus { target: a }),
            ("review2-hand-m1", Command::Mark { start: true }),
            ("review2-hand-f2", Command::Focus { target: b }),
            ("review2-hand-m2", Command::Mark { start: false }),
        ] {
            sim::dispatch(&session, id, c).unwrap();
            sim::until(&session, |s| s["busy"] == false);
        }
    }
    let desk = root.join("desktop");
    std::fs::create_dir_all(&desk).unwrap();
    std::fs::write(desk.join("capture-step-offer.json"), r#"{"offer":true}"#).unwrap();
    let mut ws = CaptureWorkspace::new(Some(desk.join("capture.json")));
    let inbox = sim::attach(&mut ws, &session);
    ws.held.bounds = marks.is_some();
    let target = session.state()["position"].as_u64().unwrap() as u16;
    let mut facts = fixture::pass_facts(true);
    let survey = facts.survey.as_mut().unwrap();
    survey["step"]["coherent"] = weevil_coherent();
    survey["advice"] = json!({"suggested":"highlight_pass",
        "highlight_pass":{"base_code":393_226u64,"short_code":65_541u64}});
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
    assert_eq!(ws.pass.stage_name(), "done", "the pass ended");
    settle(&session, root, &mut ws, &inbox);
    (session, ws, inbox)
}

fn settle(session: &Session, root: &Path, ws: &mut CaptureWorkspace, inbox: &TestInbox) {
    sim::pump_until(session, root, ws, inbox, &mut Vec::new(), |ws, st| {
        ws.fill_queue.is_empty()
            && ws.station.mark_at.is_none()
            && ws.station.mark_queue.is_empty()
            && ws.pending_highlight.is_none()
            && st["busy"] == false
    });
    sim::pump_until(session, root, ws, inbox, &mut Vec::new(), |ws, _| {
        let s = ws.snapshot_typed();
        s.fresh() && s.host.editable && !s.pending
    });
}

fn plan_of(session: &Session) -> Value {
    let p = session.state()["plan"].clone();
    json!({"start": p["start"], "end": p["end"], "step": p["step"],
        "every": p["highlight"]["every"], "shutter": p["highlight"]["shutter"]})
}

/// (c) Accept all after Use: every value Use set and held goes back to the
/// calibration's (step, ends, groups every 2) and nothing stays held.
#[test]
#[ignore = "review step-offer round 2, R1: fails at 601fd798d"]
fn r1_accept_all_after_use_leaves_nothing_half_held() {
    let root = tempfile::tempdir().unwrap();
    let (session, mut ws, inbox) = pass_with(root.path(), None);
    let before = plan_of(&session);
    assert_eq!(before["every"], 2, "precondition: {before}");
    ws.answer_step_offer(true).unwrap();
    settle(&session, root.path(), &mut ws, &inbox);
    let used = plan_of(&session);
    assert_eq!((&used["step"], &used["every"]), (&json!(12), &json!(1)));
    let s = ws.snapshot_typed();
    ws.apply_plan(&s, plan::PlanIntent::TakeAllCalibrated);
    settle(&session, root.path(), &mut ws, &inbox);
    let after = plan_of(&session);
    let line = ws.snapshot()["plan_view"]["step_offer"].clone();
    println!(
        "R1 before={before} used={used} after={after} held={:?} line={line}",
        ws.held
    );
    assert_eq!(
        after, before,
        "Accept all left part of Use: held {:?}",
        ws.held
    );
    assert_eq!(ws.held, measure::Held::default(), "still held");
}

/// (b) Hand marks in odd shapes: printed, then asserted only where the
/// ruling is plain (never narrowed; orientation kept).
#[test]
fn r2_probe_hand_marks() {
    for (name, marks) in [
        ("wide-start-narrow-end", (37_000, 37_783)),
        ("reversed", (37_783, 37_087)),
        ("reversed-wide-narrow", (37_900, 37_087)),
        ("equal", (37_400, 37_400)),
    ] {
        let root = tempfile::tempdir().unwrap();
        let (session, mut ws, inbox) = pass_with(root.path(), Some(marks));
        let snap = ws.snapshot();
        let line = snap["plan_view"]["step_offer"].clone();
        let before = plan_of(&session);
        let used = if line["state"] == "offered" {
            ws.answer_step_offer(true).unwrap();
            settle(&session, root.path(), &mut ws, &inbox);
            Some(plan_of(&session))
        } else {
            None
        };
        println!(
            "R2 {name}: before={before} tools={} line={} after_use={used:?}",
            snap["tools"]["step_offer"], line["line"]
        );
        if let Some(u) = used {
            let (a0, b0) = (
                before["start"].as_u64().unwrap(),
                before["end"].as_u64().unwrap(),
            );
            let (a1, b1) = (u["start"].as_u64().unwrap(), u["end"].as_u64().unwrap());
            assert_eq!(a0 <= b0, a1 <= b1, "{name}: orientation");
            assert!(
                a1.min(b1) <= a0.min(b0) && a1.max(b1) >= a0.max(b0),
                "{name}: narrowed"
            );
        }
    }
}

/// A host plan with the lens's travel ends: Start and End, step 6, groups
/// every 2 planes.
fn host_with_travel(start: u16, end: u16, near: u16, far: u16) -> Snapshot {
    let mut s = Snapshot {
        online: true,
        observed: Some(Instant::now()),
        ..Default::default()
    };
    s.set_state(
        json!({"camera_revision":1,"plan_revision":1,"sequence_id":1,"phase":"ready",
        "connected":true,"busy":false,"editable":true,"position":start,
        "plan":{"start":start,"end":end,"step":6,"settle_ms":500,"approach":128,
            "capture_timeout_s":120,"highlight":{"shutter": (1u64 << 16) | 15, "every": 2,
            "first_plane": 1, "last_plane": u32::MAX, "shots": 4}},
        "start_set":true,"end_set":true,"shots_per_plane":4,
        "lens_travel":{"near":near,"far":far},
        "exposure":{"iso":100,"shutter":(1u64 << 16) | 2}}),
    );
    s
}

/// (b) Marks at the lens's travel end: the needed Start (37,053) lies past
/// the near end (37,070). The line must not claim the subject's ends are
/// seen in focus when the clamp stops Start short of where the planner
/// needs it.
#[test]
#[ignore = "review step-offer round 2, R3: fails at 601fd798d"]
fn r3_a_clamped_end_is_not_said_to_see_the_subject_in_focus() {
    let s = host_with_travel(37_087, 37_783, 37_070, 60_000);
    assert_eq!(s.host.lens_travel.range(), (37_070, 60_000), "precondition");
    let o = step_offer::Offer {
        step: 12,
        bounds: (37_053, 37_817),
        today: 6,
        every: Some(1),
        pass: None,
        answer: None,
    };
    let c = step_offer::change(&o, &s, 0.0).unwrap();
    assert_eq!(c.bounds, Some((37_070, 37_817)), "clamped to the near end");
    let v = step_offer::view(&o, &s, 0.0, Some(9)).unwrap();
    println!("R3 line={}", v.line);
    assert!(
        !v.line.contains("seen in focus") || v.line.contains("travel"),
        "claims the ends are seen in focus past the lens's travel: {}",
        v.line
    );
}

/// (d) Keep mine, then the option off and on: still kept (no line) until
/// the next calibration, which offers again.
#[test]
fn r4_keep_then_off_and_on() {
    let root = tempfile::tempdir().unwrap();
    let (session, mut ws, inbox) = pass_with(root.path(), None);
    assert_eq!(ws.snapshot()["plan_view"]["step_offer"]["state"], "offered");
    ws.answer_step_offer(false).unwrap();
    assert!(ws.snapshot()["plan_view"]["step_offer"].is_null());
    ws.set_step_offer(false).unwrap();
    ws.set_step_offer(true).unwrap();
    let after = ws.snapshot();
    println!(
        "R4 after off/on: line={} tools={}",
        after["plan_view"]["step_offer"], after["tools"]["step_offer"]
    );
    assert!(after["plan_view"]["step_offer"].is_null(), "Keep forgotten");
    ws.pass.stage = measure::Stage::Return {
        target: session.state()["position"].as_u64().unwrap() as u16,
        exposure_sent: true,
        moved: None,
    };
    ws.pass.finished = None;
    sim::pump(&session, root.path(), &mut ws, &inbox, &mut Vec::new());
    settle(&session, root.path(), &mut ws, &inbox);
    assert_eq!(
        ws.snapshot()["plan_view"]["step_offer"]["state"],
        "offered",
        "the next calibration offers again"
    );
}

/// (a) What the block says before Use when Use will hold the exposure, and
/// what a later calibration with another shutter then does.
#[test]
fn r5_probe_exposure_hold() {
    let root = tempfile::tempdir().unwrap();
    let (session, mut ws, inbox) = pass_with(root.path(), None);
    let line = ws.snapshot()["plan_view"]["step_offer"]["line"].clone();
    ws.answer_step_offer(true).unwrap();
    settle(&session, root.path(), &mut ws, &inbox);
    // A later calibration whose advice is another base shutter.
    if let Some(v) = ws.pass.facts.survey.as_mut() {
        v["advice"]["highlight_pass"]["base_code"] = json!(65_538u64);
    }
    ws.pass.stage = measure::Stage::Return {
        target: session.state()["position"].as_u64().unwrap() as u16,
        exposure_sent: true,
        moved: None,
    };
    ws.pass.finished = None;
    sim::pump(&session, root.path(), &mut ws, &inbox, &mut Vec::new());
    settle(&session, root.path(), &mut ws, &inbox);
    let s = ws.snapshot_typed();
    let v = ws.pass_view(&s, Instant::now());
    let differs = plan::differing(
        &s,
        s.host.plan.as_ref().unwrap().step,
        &ws.calibration_result(),
        v.values,
    );
    println!(
        "R5 line_before_use={line} mentions_exposure={} applied={:?} host_shutter={} differs={differs:?}",
        line.as_str().unwrap_or_default().contains("exposure")
            || line.as_str().unwrap_or_default().contains("shutter"),
        ws.pass.applied,
        session.state()["exposure"]["shutter"]
    );
}
