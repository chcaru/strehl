//! Review of lane step-offer, round 3 (reviewer's tests, not product code),
//! against the lane's head 3258e92a7: two more attacks on R1. A test marked
//! `ignore` fails there.
use super::control_harness as sim;
use super::*;
use crate::capture_client::TestInbox;
use strehl_capture::session::Session;

/// As round 2's `pass_with` without marks: the option on, the weevil's
/// width, the survey's groups every 2 planes; the pass ended and its fill
/// sent.
fn pass(root: &Path) -> (Session, CaptureWorkspace, TestInbox) {
    let session = sim::simulator(root, None);
    sim::ready(&session);
    let desk = root.join("desktop");
    std::fs::create_dir_all(&desk).unwrap();
    std::fs::write(desk.join("capture-step-offer.json"), r#"{"offer":true}"#).unwrap();
    let mut ws = CaptureWorkspace::new(Some(desk.join("capture.json")));
    let inbox = sim::attach(&mut ws, &session);
    let target = session.state()["position"].as_u64().unwrap() as u16;
    let mut facts = fixture::pass_facts(true);
    let survey = facts.survey.as_mut().unwrap();
    survey["step"]["coherent"] = super::step_offer_tests::weevil_coherent();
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
    // A dragged bound that was given up is on its way no more either.
    assert_eq!(ws.error, None);
}

fn every(session: &Session) -> Value {
    session.state()["plan"]["highlight"]["every"].clone()
}

/// An intent as the station applies a hand edit: the hold first (its
/// `match &intent` in the plan loop), then the intent.
fn by_hand(ws: &mut CaptureWorkspace, intent: plan::PlanIntent) {
    let s = ws.snapshot_typed();
    match &intent {
        plan::PlanIntent::SetStep(_) => ws.held.step = true,
        plan::PlanIntent::UseAdvice { .. }
        | plan::PlanIntent::UseExposure { .. }
        | plan::PlanIntent::SetHighlight(_) => ws.held.exposure = true,
        _ => {}
    }
    ws.apply_plan(&s, intent);
}

/// R1 attack 1: the owner held the exposure by hand before Use (the same
/// exposure, set again from the picker). Accept all must not release it.
#[test]
fn r6_a_hand_hold_before_use_survives_accept_all() {
    let root = tempfile::tempdir().unwrap();
    let (session, mut ws, inbox) = pass(root.path());
    assert_eq!(every(&session), 2, "precondition");
    let e = session.state()["exposure"].clone();
    let s = ws.snapshot_typed();
    // `PlanIntent::Exposure` holds the exposure in `apply_plan` itself.
    ws.apply_plan(
        &s,
        plan::PlanIntent::Exposure {
            iso: e["iso"].as_u64().unwrap(),
            shutter: e["shutter"].as_u64().unwrap(),
        },
    );
    settle(&session, root.path(), &mut ws, &inbox);
    assert!(ws.held.exposure, "precondition: held by hand");
    ws.answer_step_offer(true).unwrap();
    settle(&session, root.path(), &mut ws, &inbox);
    assert_eq!(every(&session), 1, "Use spaced the groups");
    let s = ws.snapshot_typed();
    ws.apply_plan(&s, plan::PlanIntent::TakeAllCalibrated);
    settle(&session, root.path(), &mut ws, &inbox);
    println!("R6 every={} held={:?}", every(&session), ws.held);
    assert_eq!(every(&session), 2, "spacing back");
    assert!(ws.held.exposure, "the owner's own hold was released");
}

/// R1 attack 2: Use, then the owner sets the groups' spacing by hand (every
/// 3 planes), then Accept all. Written first as "the hand edit survives"; it
/// does not (every 2 after, hold released). Judged consistent, not a
/// defect: before Accept all the card names the difference ("Highlight
/// groups: every 3 planes" against "every 2 planes"), and Accept all takes
/// what the card names, releasing that field's hold as `TakeCalibrated`
/// does. Pinned here as found; it differs from main, whose Accept all never
/// names a hand-set spacing (the lane's "found, not fixed" test).
#[test]
fn r7_a_hand_edit_of_the_spacing_after_use_is_named_then_taken() {
    let root = tempfile::tempdir().unwrap();
    let (session, mut ws, inbox) = pass(root.path());
    ws.answer_step_offer(true).unwrap();
    settle(&session, root.path(), &mut ws, &inbox);
    assert_eq!(every(&session), 1, "Use spaced the groups");
    let shutter = session.state()["plan"]["highlight"]["shutter"]
        .as_u64()
        .unwrap();
    by_hand(&mut ws, plan::PlanIntent::SetHighlight(Some((3, shutter))));
    settle(&session, root.path(), &mut ws, &inbox);
    assert_eq!(
        every(&session),
        3,
        "precondition: the hand edit is on the host"
    );
    let s = ws.snapshot_typed();
    let named = ws.step_offer_shown(&s).spacing;
    assert_eq!(named, Some((3, 2)), "the card names the hand-set spacing");
    ws.apply_plan(&s, plan::PlanIntent::TakeAllCalibrated);
    settle(&session, root.path(), &mut ws, &inbox);
    println!(
        "R7 named={named:?} every={} held={:?}",
        every(&session),
        ws.held
    );
    assert_eq!(every(&session), 2, "Accept all takes what the card named");
    assert_eq!(ws.held, measure::Held::default());
}
