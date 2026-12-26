//! Lane step-offer: the measured step offered in Capture, behind its option
//! (`capture-step-offer.json`, off by default). These tests read only what
//! the commit before the lane already had (the workspace, the camera host's
//! simulator, the snapshot's JSON and the settings folder), so they compile
//! there too: with the option on, the offer tests fail there; the off tests
//! pass on both, and `off_digest` prints what main and this lane must agree
//! on (compared between the two builds' test binaries).
use super::control_harness as sim;
use super::*;
use crate::capture_client::TestInbox;
use strehl_capture::session::Session;

/// The finest band's width on the owner's weevil (rig night 7: 23.1 units),
/// with the estimator's three bands, as `strehl survey --coherent-width`
/// writes them.
pub(crate) fn weevil_coherent() -> Value {
    json!({"positions":25,"step":9.0,"tiles":24,"tiles_considered":61,
        "bands":[{"lo":0.06,"hi":0.12,"width":41.0,"width_planes":4.6,"snr":40.0,"signal":true},
                 {"lo":0.12,"hi":0.18,"width":29.5,"width_planes":3.3,"snr":9.0,"signal":true},
                 {"lo":0.18,"hi":0.26,"width":23.1,"width_planes":2.6,"snr":2.6,"signal":true}],
        "finest_band":2,"width":23.1,"step_offered":10,"no_signal":[],"notes":[]})
}

/// A desktop whose settings folder holds `files`, connected to the camera
/// host's simulator, its calibration at the last stage (the lens and camera
/// put back) with the fixture's survey; `coherent` replaces the survey's
/// `step.coherent` (`Value::Null` removes it). One round: the pass ends as
/// it does on the rig, and its fill is queued.
pub(crate) fn ended_pass(
    root: &Path,
    files: &[(&str, &str)],
    coherent: Option<Value>,
) -> (Session, CaptureWorkspace, TestInbox) {
    let session = sim::simulator(root, None);
    sim::ready(&session);
    let desk = root.join("desktop");
    std::fs::create_dir_all(&desk).unwrap();
    for (name, text) in files {
        std::fs::write(desk.join(name), text).unwrap();
    }
    let mut ws = CaptureWorkspace::new(Some(desk.join("capture.json")));
    let inbox = sim::attach(&mut ws, &session);
    let target = session.state()["position"].as_u64().unwrap() as u16;
    let mut facts = fixture::pass_facts(true);
    if let (Some(c), Some(survey)) = (coherent, facts.survey.as_mut()) {
        if c.is_null() {
            survey["step"].as_object_mut().unwrap().remove("coherent");
        } else {
            survey["step"]["coherent"] = c;
        }
    }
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
    (session, ws, inbox)
}

/// Pumps until the calibration's own fill is on the host (its Start, End and
/// step), and returns the host's plan.
pub(crate) fn filled(
    session: &Session,
    root: &Path,
    ws: &mut CaptureWorkspace,
    inbox: &TestInbox,
) -> Value {
    let today = measure::step_for(45.0);
    sim::pump_until(session, root, ws, inbox, &mut Vec::new(), |ws, state| {
        ws.fill_queue.is_empty()
            && ws.station.mark_at.is_none()
            && ws.station.mark_queue.is_empty()
            && state["plan"]["step"] == today
            && state["plan"]["start"] == 37_087
            && state["plan"]["end"] == 37_783
            && state["busy"] == false
    });
    // The desktop sees the host's plan as it now is.
    sim::pump(session, root, ws, inbox, &mut Vec::new());
    session.state()["plan"].clone()
}

/// The names in the desktop's settings folder.
fn listing(root: &Path) -> Vec<String> {
    let mut names: Vec<String> = std::fs::read_dir(root.join("desktop"))
        .unwrap()
        .map(|e| e.unwrap().file_name().to_string_lossy().into_owned())
        .collect();
    names.sort();
    names
}

/// The review's gap (its mutation B, and round 2's call site): the survey's
/// command line, the one engine-facing change, as the calibration builds it. Off (no file, or `{"offer": false}`), the survey is
/// asked exactly what main asks (`--coherent-width` only with C2's switch).
#[test]
fn off_the_survey_is_asked_what_main_asks() {
    let run = Path::new(r"C:\scratch\run");
    for (files, wants) in [
        (vec![], false),
        (
            vec![("capture-step-offer.json", r#"{"offer":false}"#)],
            false,
        ),
        (vec![("capture-step-offer.json", r#"{"offer":true}"#)], true),
        (
            vec![("capture-plan.json", r#"{"plan":{"step":"coherent-width"}}"#)],
            true,
        ),
    ] {
        let dir = tempfile::tempdir().unwrap();
        for (name, text) in &files {
            std::fs::write(dir.path().join(name), text).unwrap();
        }
        let ws = CaptureWorkspace::new(Some(dir.path().join("capture.json")));
        assert_eq!(ws.measures_width(), wants, "{files:?}");
        // The call site's own arguments (review round 2, (e)): what the
        // calibration hands the engine for its survey.
        let args = ws.calibration_args(true, run);
        assert_eq!(
            args.iter().any(|a| a == "--coherent-width"),
            wants,
            "{files:?}"
        );
        if !wants {
            assert_eq!(args, tools::measure_args(true, run, false));
        }
    }
}

/// Off (no file): the pass fills what it filled before, nothing is offered
/// and no file of the option is written. Passes before and after the lane.
#[test]
fn off_nothing_is_offered_and_no_file_is_written() {
    let root = tempfile::tempdir().unwrap();
    let (session, mut ws, inbox) = ended_pass(root.path(), &[], Some(weevil_coherent()));
    let today = measure::step_for(45.0);
    assert!(
        ws.fill_queue
            .iter()
            .any(|i| *i == plan::PlanIntent::SetStep(today)),
        "{:?}",
        ws.fill_queue
    );
    let plan = filled(&session, root.path(), &mut ws, &inbox);
    assert_eq!(plan["step"], today);
    let snap = ws.snapshot();
    assert!(snap["plan_view"]["step_offer"].is_null(), "{snap}");
    assert!(
        !listing(root.path())
            .iter()
            .any(|n| n.contains("step-offer") || n == "capture-plan.json"),
        "{:?}",
        listing(root.path())
    );
}

/// On: after a calibration that measured the width, Capture offers the
/// measured step as a line with what it would change; the calibration's own
/// fill is unchanged (nothing is applied unasked). Fails before the lane.
#[test]
fn on_a_finished_calibration_offers_the_measured_step_and_applies_nothing() {
    let root = tempfile::tempdir().unwrap();
    let off = {
        let r = tempfile::tempdir().unwrap();
        let (_s, ws, _i) = ended_pass(r.path(), &[], Some(weevil_coherent()));
        format!("{:?}", ws.fill_queue)
    };
    let (session, mut ws, inbox) = ended_pass(
        root.path(),
        &[("capture-step-offer.json", r#"{"offer":true}"#)],
        Some(weevil_coherent()),
    );
    assert_eq!(
        format!("{:?}", ws.fill_queue),
        off,
        "the fill is the calibration's own"
    );
    let plan = filled(&session, root.path(), &mut ws, &inbox);
    let today = measure::step_for(45.0);
    assert_eq!(plan["step"], today, "nothing applied unasked");
    // The calibration's sharp depth as the pass reports it to the step
    // table (45 units): the table's rule keeps all the detail up to step 9.
    ws.calibration = tools::Calibration::Done(json!({"width":45.0,"suggested_step":6}));
    let edge = guide::detail_edge(45.0);
    let snap = ws.snapshot();
    let offer = &snap["plan_view"]["step_offer"];
    let line = offer["line"].as_str().unwrap_or_default();
    let planes_now = (37_783 - 37_087_usize).div_ceil(usize::from(today)) + 1;
    assert!(
        line.starts_with(&format!(
            "Step 12 still covers the measured depth: 65 planes instead of {planes_now}, \
             Start 34 and End 34 units further out so the subject's ends are seen in focus, about "
        )),
        "{snap}"
    );
    assert!(
        line.ends_with(&format!(
            ". It is coarser than the steps that keep all the detail (up to {edge} here) and can \
             cost a little fine detail, most in the brightest areas."
        )),
        "{line}"
    );
    assert_eq!(offer["state"], "offered", "{offer}");
    assert_eq!(offer["use"], "Use step 12", "{offer}");
    assert_eq!(offer["keep"], "Keep mine", "{offer}");
    assert_eq!(snap["tools"]["step_offer"]["offer"]["step"], 12, "{snap}");
    assert_eq!(
        snap["tools"]["step_offer"]["offer"]["bounds"],
        json!([37_053, 37_817])
    );
}

/// On, but nothing the planner can use: no width measured, or a span too
/// shallow for a coarser step. No offer; the step as the calibration set it.
#[test]
fn on_without_a_usable_width_nothing_is_offered() {
    for (coherent, why) in [
        (Value::Null, "no coherent width was measured"),
        (
            json!({"positions":25,"tiles":3,"bands":[],"finest_band":null,"width":null,
                "step_offered":null,"notes":["too few tiles with signal"]}),
            "too few tiles with signal",
        ),
    ] {
        let root = tempfile::tempdir().unwrap();
        let (session, mut ws, inbox) = ended_pass(
            root.path(),
            &[("capture-step-offer.json", r#"{"offer":true}"#)],
            Some(coherent),
        );
        filled(&session, root.path(), &mut ws, &inbox);
        let snap = ws.snapshot();
        assert!(snap["plan_view"]["step_offer"].is_null(), "{snap}");
        assert!(snap["tools"]["step_offer"]["offer"].is_null(), "{snap}");
        let said = snap["tools"]["step_offer"]["why"]
            .as_str()
            .unwrap_or_default();
        assert!(said.contains(why), "{snap}");
    }
}

/// After the review (root's ruling 3, ruling 2 reversed): in use, the review
/// card stays true to the calibration (its step and ends, not the offer's),
/// and the step table shows the step in use as its current row, amber by its
/// own rule.
#[test]
fn in_use_the_card_stays_true_and_the_table_shows_the_step() {
    let dir = tempfile::tempdir().unwrap();
    std::fs::write(
        dir.path().join("capture-step-offer.json"),
        r#"{"offer":true}"#,
    )
    .unwrap();
    let mut ws = CaptureWorkspace::new(Some(dir.path().join("capture.json")));
    ws.load_fixture("plan+step-offer-used").unwrap();
    let s = ws.snapshot_typed();
    let v = ws.pass_view(&s, Instant::now());
    let shown = v.step_offer.view.clone().unwrap();
    assert_eq!(shown.state, step_offer::State::InUse);
    assert_eq!(shown.line, "Step 12 from the measured depth.");
    assert_eq!(v.values.step, Some(measure::step_for(45.0)));
    let calibration = ws.calibration_result();
    assert!(
        plan::differing(&s, 12, &calibration, v.values).contains(&"step"),
        "the card says the plan holds 12 and the calibration gives its own"
    );
    let rows = plan::step_rows(&s, 12, 500, &calibration);
    let row = rows.iter().find(|r| r.current).unwrap();
    assert_eq!((row.step, row.risk), (12, true), "{rows:?}");
    // Off: the same plan, no line.
    let mut off = CaptureWorkspace::new(Some(dir.path().join("off").join("capture.json")));
    off.load_fixture("plan+step-offer-used").unwrap();
    let s = off.snapshot_typed();
    let v = off.pass_view(&s, Instant::now());
    assert_eq!(v.step_offer, step_offer::Shown::default());
}

/// As [`ended_pass`] with the weevil's width, the survey's exposure advice
/// (a 0.6 s base with groups at 1/5 s every 2 planes: shutters the simulator
/// offers) and, with `marks`, Start and End marked by hand before the
/// calibration (held, as "Mark start here" holds them).
fn pass_with(root: &Path, marks: Option<(u16, u16)>) -> (Session, CaptureWorkspace, TestInbox) {
    let session = sim::simulator(root, None);
    sim::ready(&session);
    if let Some((a, b)) = marks {
        for (id, c) in [
            (
                "step-offer-hand-f1",
                strehl_capture::session::Command::Focus { target: a },
            ),
            (
                "step-offer-hand-m1",
                strehl_capture::session::Command::Mark { start: true },
            ),
            (
                "step-offer-hand-f2",
                strehl_capture::session::Command::Focus { target: b },
            ),
            (
                "step-offer-hand-m2",
                strehl_capture::session::Command::Mark { start: false },
            ),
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

/// Pumps until nothing waits to be sent, the camera is idle and the desktop
/// sees the host as it is.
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

/// A later calibration of the same subject ends, and its fill is sent.
fn recalibrate(session: &Session, root: &Path, ws: &mut CaptureWorkspace, inbox: &TestInbox) {
    ws.pass.stage = measure::Stage::Return {
        target: session.state()["position"].as_u64().unwrap() as u16,
        exposure_sent: true,
        moved: None,
    };
    ws.pass.finished = None;
    sim::pump(session, root, ws, inbox, &mut Vec::new());
    settle(session, root, ws, inbox);
}

/// The host's plan: Start, End, step and the groups' spacing.
fn host_plan(session: &Session) -> (Value, Value, Value, Value) {
    let p = session.state()["plan"].clone();
    (
        p["start"].clone(),
        p["end"].clone(),
        p["step"].clone(),
        p["highlight"]["every"].clone(),
    )
}

/// Review D1, D2 end to end against the host's simulator: Use sends the
/// ends, the step and the groups' spacing, each listed in the line and held
/// as a hand edit holds it; a later calibration sends none of them back.
#[test]
fn use_is_held_through_a_later_calibration_groups_included() {
    let root = tempfile::tempdir().unwrap();
    let (session, mut ws, inbox) = pass_with(root.path(), None);
    let today = json!(measure::step_for(45.0));
    assert_eq!(
        host_plan(&session),
        (json!(37_087), json!(37_783), today.clone(), json!(2)),
        "the calibration's own fill, groups every 2 planes"
    );
    let line = ws.snapshot()["plan_view"]["step_offer"].clone();
    assert_eq!(line["state"], "offered", "{line}");
    let words = line["line"].as_str().unwrap();
    assert!(
        words.contains("Start 34 and End 34 units further out")
            && words.contains("highlight groups on every plane"),
        "{words}"
    );
    ws.answer_step_offer(true).unwrap();
    settle(&session, root.path(), &mut ws, &inbox);
    let used = (json!(37_053), json!(37_817), json!(12), json!(1));
    assert_eq!(host_plan(&session), used, "after Use");
    assert!(
        ws.held.step && ws.held.bounds && ws.held.exposure,
        "{:?}",
        ws.held
    );
    assert_eq!(ws.snapshot()["plan_view"]["step_offer"]["state"], "in_use");
    recalibrate(&session, root.path(), &mut ws, &inbox);
    assert_eq!(host_plan(&session), used, "after a later calibration");
    let (_, kept) = ws.pass.applied.clone().unwrap();
    for k in ["Start and End", "Step", "the exposure"] {
        assert!(kept.iter().any(|w| w == k), "{k}: {kept:?}");
    }
    // The later calibration's offer is not answered: the plan already is
    // it, so no block (never "in use" unasked).
    assert!(ws.snapshot()["plan_view"]["step_offer"].is_null());
}

/// After the review (ruling D6): Accept all does what it says, it takes the
/// calibration's values; that ends the Use, and the line is offered again.
#[test]
fn accept_all_takes_the_calibrations_values_and_the_line_is_offered_again() {
    let root = tempfile::tempdir().unwrap();
    let (session, mut ws, inbox) = pass_with(root.path(), None);
    ws.answer_step_offer(true).unwrap();
    settle(&session, root.path(), &mut ws, &inbox);
    let s = ws.snapshot_typed();
    let v = ws.pass_view(&s, Instant::now());
    let fields = plan::differing(&s, 12, &ws.calibration_result(), v.values);
    assert!(fields.contains(&"step"), "{fields:?}");
    // Review round 2, R1: the card names the Use's groups while they stand.
    assert_eq!(v.step_offer.spacing, Some((1, 2)));
    ws.apply_plan(&s, plan::PlanIntent::TakeAllCalibrated);
    settle(&session, root.path(), &mut ws, &inbox);
    let p = host_plan(&session);
    assert_eq!(p.2, json!(measure::step_for(45.0)), "{p:?}");
    // Everything Use set is undone: the groups' spacing and its hold.
    assert_eq!(p.3, json!(2), "{p:?}");
    assert_eq!((p.0, p.1), (json!(37_087), json!(37_783)));
    assert_eq!(ws.held, measure::Held::default());
    let s = ws.snapshot_typed();
    assert_eq!(ws.pass_view(&s, Instant::now()).step_offer.spacing, None);
    assert_eq!(ws.snapshot()["plan_view"]["step_offer"]["state"], "offered");
    assert!(ws.snapshot()["tools"]["step_offer"]["offer"]["answer"].is_null());
}

/// A hold the owner set by hand before Use is the owner's: ending the Use
/// leaves it (Use did not take it), and puts back only Use's spacing.
#[test]
fn ending_a_use_leaves_an_exposure_hold_the_owner_set_before_it() {
    let root = tempfile::tempdir().unwrap();
    let (session, mut ws, inbox) = pass_with(root.path(), None);
    ws.held.exposure = true;
    ws.answer_step_offer(true).unwrap();
    settle(&session, root.path(), &mut ws, &inbox);
    assert_eq!(host_plan(&session).3, json!(1));
    let s = ws.snapshot_typed();
    ws.apply_plan(&s, plan::PlanIntent::TakeAllCalibrated);
    settle(&session, root.path(), &mut ws, &inbox);
    assert_eq!(host_plan(&session).3, json!(2));
    assert!(ws.held.exposure, "the owner's own hold stays");
}

/// Found, not fixed (round 2, R1's constraint): main has the same hole for
/// a spacing set by hand. Groups set every plane by hand with the
/// calibration's shutter: the card says the plan is the calibration's
/// (`differing` compares the shutter and ISO only), and Accept all leaves the
/// groups every plane and the exposure held. Kept ignored: fixing it would
/// change the card with the option off.
#[test]
#[ignore = "found, not fixed: main's Accept all ignores a hand-set groups' spacing"]
fn found_not_fixed_accept_all_ignores_a_hand_set_groups_spacing() {
    let root = tempfile::tempdir().unwrap();
    let (session, mut ws, inbox) = pass_with(root.path(), None);
    let s = ws.snapshot_typed();
    // As the station does for a highlight row's choice (rule 2).
    ws.held.exposure = true;
    ws.apply_plan(&s, plan::PlanIntent::SetHighlight(Some((1, 65_541))));
    settle(&session, root.path(), &mut ws, &inbox);
    assert_eq!(host_plan(&session).3, json!(1), "precondition");
    let s = ws.snapshot_typed();
    ws.apply_plan(&s, plan::PlanIntent::TakeAllCalibrated);
    settle(&session, root.path(), &mut ws, &inbox);
    assert_eq!(
        host_plan(&session).3,
        json!(2),
        "Accept all left the groups"
    );
}

/// Review D9: with marks set by hand the offer still comes. Marks narrower
/// than the ends it needs: it says how far each moves out and Use moves and
/// holds them; marks already wider: the step only, and the marks stay.
#[test]
fn with_marks_set_by_hand_the_offer_moves_them_out_or_keeps_them() {
    let root = tempfile::tempdir().unwrap();
    let (session, mut ws, inbox) = pass_with(root.path(), Some((37_087, 37_783)));
    let words = ws.snapshot()["plan_view"]["step_offer"]["line"].clone();
    assert!(
        words
            .as_str()
            .is_some_and(|w| w.contains("Start 34 and End 34 units further out")),
        "{words} {}",
        ws.snapshot()["tools"]["step_offer"]
    );
    ws.answer_step_offer(true).unwrap();
    settle(&session, root.path(), &mut ws, &inbox);
    let p = host_plan(&session);
    assert_eq!((p.0, p.1, p.2), (json!(37_053), json!(37_817), json!(12)));
    assert!(ws.held.bounds);

    let root = tempfile::tempdir().unwrap();
    let (session, mut ws, inbox) = pass_with(root.path(), Some((37_000, 37_900)));
    let words = ws.snapshot()["plan_view"]["step_offer"]["line"].clone();
    assert!(
        words
            .as_str()
            .is_some_and(|w| w.contains("Start and End stay where they are")),
        "{words} {}",
        ws.snapshot()["tools"]["step_offer"]
    );
    ws.answer_step_offer(true).unwrap();
    settle(&session, root.path(), &mut ws, &inbox);
    let p = host_plan(&session);
    assert_eq!((p.0, p.1, p.2), (json!(37_000), json!(37_900), json!(12)));
}

/// What main and this lane must agree on with the option off, printed for
/// the two builds' test binaries to be compared (`--nocapture`): the pass's
/// fill and its words, the column's values and rows, the readout and plan
/// words of the snapshot (the lane's own keys removed), for no settings
/// file and for C2's switch on.
#[test]
fn off_digest() {
    for (name, files) in [
        ("none", vec![]),
        (
            "coherent-width",
            vec![("capture-plan.json", r#"{"plan":{"step":"coherent-width"}}"#)],
        ),
    ] {
        let root = tempfile::tempdir().unwrap();
        let (session, mut ws, inbox) = ended_pass(root.path(), &files, Some(weevil_coherent()));
        let queued = format!("{:?}", ws.fill_queue);
        let applied = format!("{:?}", ws.pass.applied);
        sim::pump_until(
            &session,
            root.path(),
            &mut ws,
            &inbox,
            &mut Vec::new(),
            |ws, state| {
                ws.fill_queue.is_empty()
                    && ws.station.mark_at.is_none()
                    && ws.station.mark_queue.is_empty()
                    && state["busy"] == false
            },
        );
        sim::pump(&session, root.path(), &mut ws, &inbox, &mut Vec::new());
        let s = ws.snapshot_typed();
        let v = ws.pass_view(&s, Instant::now());
        let mut snap = ws.snapshot();
        let plan_view = snap["plan_view"].as_object_mut().unwrap();
        plan_view.remove("step_offer");
        let digest = json!({
            "queued": queued,
            "applied": applied,
            "values": format!("{:?}", v.values),
            "held": format!("{:?}", v.held),
            "rows": v.rows,
            "stale": v.stale,
            "host_plan": {"start": session.state()["plan"]["start"], "end": session.state()["plan"]["end"],
                "step": session.state()["plan"]["step"]},
            "readout": snap["plan_view"]["calibration"]["readout"],
            "summary": snap["plan_view"]["preflight"]["summary"],
            "plan_settings": snap["tools"]["calibration"]["plan_settings"],
            "files": listing(root.path()),
        });
        println!("OFF-DIGEST {name} {digest}");
    }
}
