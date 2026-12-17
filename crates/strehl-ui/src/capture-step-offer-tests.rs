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
             Start and End 68 units further out so the subject's ends are seen in focus, about "
        )),
        "{snap}"
    );
    assert!(
        line.ends_with(&format!(
            ". It is coarser than the steps that keep all the detail (up to {edge} here) and can \
             cost a little fine detail in the brightest areas."
        )),
        "{line}"
    );
    assert_eq!(offer["state"], "suggested", "{offer}");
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

/// The root's rulings 2 and 3: in use, the calibration's values carry the
/// offer's step and ends (so Accept all cannot undo a Use), and the step
/// table shows the step in use as its current row, amber by its own rule.
#[test]
fn in_use_the_values_are_the_offers_and_the_table_shows_the_step() {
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
    assert_eq!(v.values.step, Some(12));
    assert_eq!(v.values.bounds, Some((37_053, 37_817)));
    let calibration = ws.calibration_result();
    assert!(
        plan::differing(&s, 12, &calibration, v.values).is_empty(),
        "Accept all takes nothing back"
    );
    let rows = plan::step_rows(&s, 12, 500, &calibration);
    let row = rows.iter().find(|r| r.current).unwrap();
    assert_eq!((row.step, row.risk), (12, true), "{rows:?}");
    // Off: the same plan, no line, the calibration's own values.
    let mut off = CaptureWorkspace::new(Some(dir.path().join("off").join("capture.json")));
    off.load_fixture("plan+step-offer-used").unwrap();
    let s = off.snapshot_typed();
    let v = off.pass_view(&s, Instant::now());
    assert_eq!(v.step_offer, step_offer::Shown::default());
    assert_ne!(v.values.step, Some(12));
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
