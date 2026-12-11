//! Lane ctl: Capture's newer controls driven through the control interface
//! (request JSON, revision check, `apply_agent_command`) against the camera
//! host's own simulator, as `strehl-capture-headless --demo` runs it.
use super::*;
use crate::agent_interface::AgentRequest;
use crate::capture_client::TestInbox;
use crate::capture_workspace::CaptureWorkspace;
use crate::capture_workspace::control_harness as sim;
use std::path::Path;
use strehl_capture::session::Command;

const ASK_HOLD: &str =
    r#"{"watchdog":"timer","holds":[{"name":"Fan","route":"ask","line":"Fan off?"}]}"#;

/// An application whose Capture is connected to the simulator.
fn app(root: &Path, session: &strehl_capture::session::Session) -> (StrehlApp, TestInbox) {
    let mut app = StrehlApp::from_launch(4096, LaunchOptions::default());
    app.catalog = Default::default(); // In memory; never the real one.
    app.capture = CaptureWorkspace::new(Some(root.join("desktop").join("capture.json")));
    let inbox = sim::attach(&mut app.capture, session);
    (app, inbox)
}
/// One request as the helper sends it: `command` at the revision of a fresh
/// snapshot, checked and applied as the bridge does. The reply's `result`,
/// or its error.
fn call(app: &mut StrehlApp, command: Value) -> Result<Value, String> {
    app.sync_agent_revision();
    let revision = app.agent_snapshot()["revision"].as_u64().unwrap();
    let request: AgentRequest =
        serde_json::from_value(json!({"expected_revision":revision,"command":command}))
            .map_err(|e| format!("request: {e}"))?;
    request.check_revision(app.agent.revision)?;
    let result = app
        .apply_agent_command(request.command)
        .map_err(|e| format!("{e:#}"))?;
    app.agent.revision = app.agent.revision.wrapping_add(1);
    Ok(result)
}

/// `capture.tools` of a fresh snapshot.
fn tools(app: &mut StrehlApp) -> Value {
    call(app, json!({"operation":"snapshot"})).unwrap()["capture"]["tools"].clone()
}

/// C8 step 6 through the interface: "Measure this hold" opened for a named
/// hold, started, followed (its phase, probes, time left), stopped and
/// closed; the probe it asked for goes with it, and Start then begins a
/// capture. Controls first: an unknown hold and a Start with nothing open
/// are refused with their reasons.
#[test]
fn a_hold_measure_is_started_followed_and_stopped_through_the_interface() {
    let root = tempfile::tempdir().unwrap();
    let session = sim::simulator(root.path(), Some(ASK_HOLD));
    sim::ready(&session);
    let (mut app, inbox) = app(root.path(), &session);
    let mut sent = Vec::new();
    sim::pump(&session, root.path(), &mut app.capture, &inbox, &mut sent);

    // Controls: refused, with the reason, and nothing opened.
    let e = call(
        &mut app,
        json!({"operation":"hold_measure_open","name":"Heater"}),
    )
    .unwrap_err();
    assert!(e.contains("no hold named"), "{e}");
    let e = call(&mut app, json!({"operation":"hold_measure_start"})).unwrap_err();
    assert!(e.contains("No measure is waiting for Start"), "{e}");
    let e = call(&mut app, json!({"operation":"hold_measure_stop"})).unwrap_err();
    assert!(e.contains("No measure is running"), "{e}");
    let t = tools(&mut app);
    assert!(t["hold_measure"].is_null(), "{t}");
    assert!(t["hold_measure_refused"].is_null(), "offered: {t}");

    // Open: the explanation, waiting for Start; nothing taken.
    call(
        &mut app,
        json!({"operation":"hold_measure_open","name":"Fan"}),
    )
    .unwrap();
    let m = tools(&mut app)["hold_measure"].clone();
    assert_eq!(m["name"], "Fan", "{m}");
    assert_eq!(m["stage"], "explain", "{m}");
    assert_eq!(m["left_seconds"], 900, "{m}");
    let e = call(
        &mut app,
        json!({"operation":"hold_measure_open","name":"Fan"}),
    )
    .unwrap_err();
    assert!(e.contains("measure is open"), "a second is refused: {e}");

    // Start, and follow it until its first probe's run is on the host.
    call(&mut app, json!({"operation":"hold_measure_start"})).unwrap();
    let refused = sim::pump_until(
        &session,
        root.path(),
        &mut app.capture,
        &inbox,
        &mut sent,
        |ws, state| {
            ws.still_probe.running()
                && state["capture_requests"]
                    .as_array()
                    .is_some_and(|a| a.iter().any(|r| r["run"].is_string()))
        },
    );
    assert!(refused.is_empty(), "{refused:?}");
    let m = tools(&mut app)["hold_measure"].clone();
    assert_eq!(m["stage"], "measuring", "{m}");
    assert_eq!(m["running"], true, "{m}");
    assert_eq!(m["phase"]["index"], 1, "{m}");
    assert_eq!(m["phase"]["of"], 3, "{m}");
    assert_eq!(m["phase"]["kind"], "released", "{m}");
    assert_eq!(m["probes_asked"], 1, "{m}");
    assert_eq!(m["probe_waiting"], true, "{m}");
    let left = m["left_seconds"].as_u64().unwrap();
    assert!((880..=900).contains(&left), "{m}");
    assert!(
        m["status"]
            .as_str()
            .is_some_and(|s| s.starts_with("Measuring Fan released (phase 1 of 3)")),
        "{m}"
    );
    let e = call(&mut app, json!({"operation":"hold_measure_close"})).unwrap_err();
    assert!(e.contains("stop it first"), "{e}");

    // Stop: the measure ends, and the probe it asked for is cancelled.
    // The simulator's short run may end before the Stop: the desktop tells
    // the host to stop only a run it sees running.
    let active = app.capture.snapshot_typed().host.phase.active();
    call(&mut app, json!({"operation":"hold_measure_stop"})).unwrap();
    let t = tools(&mut app);
    let m = &t["hold_measure"];
    assert_eq!(m["stage"], "failed", "{m}");
    assert_eq!(m["error"], "Measure stopped", "{m}");
    assert_eq!(m["running"], false, "{m}");
    assert_eq!(t["calibration"]["stillness"]["running"], false, "{t}");
    assert_eq!(t["calibration"]["stillness"]["wanted"], false, "{t}");
    assert!(
        app.capture.probe_cancelled_for_tests(),
        "its run is followed"
    );
    let refused = sim::deliver(&session, &inbox, &mut sent);
    assert!(refused.is_empty(), "{refused:?}");
    assert!(
        !active || sent.iter().any(|(_, c)| matches!(c, Command::Stop {})),
        "the host is told to stop the probe's run"
    );
    call(&mut app, json!({"operation":"hold_measure_close"})).unwrap();
    assert!(tools(&mut app)["hold_measure"].is_null());

    // Start: once the stopped run has ended on the host, Start begins.
    let stopped_at = std::time::Instant::now();
    let refused = sim::pump_until(
        &session,
        root.path(),
        &mut app.capture,
        &inbox,
        &mut sent,
        |ws, state| {
            !ws.probe_cancelled_for_tests()
                && state["busy"] == false
                && state["phase"] != "capturing"
        },
    );
    assert!(refused.is_empty(), "{refused:?}");
    let settled = stopped_at.elapsed();
    call(
        &mut app,
        json!({"operation":"start_capture","subject":"Control test"}),
    )
    .unwrap();
    let refused = sim::deliver(&session, &inbox, &mut sent);
    assert!(refused.is_empty(), "{refused:?}");
    let id = sent
        .iter()
        .rev()
        .find(|(_, c)| matches!(c, Command::Start { .. }))
        .map(|(id, _)| id.clone())
        .expect("the Start is sent");
    let refused = sim::pump_until(
        &session,
        root.path(),
        &mut app.capture,
        &inbox,
        &mut sent,
        |_, state| {
            state["capture_requests"].as_array().is_some_and(|a| {
                a.iter().any(|r| {
                    r["id"] == id.as_str() && (r["run"].is_string() || !r["error"].is_null())
                })
            })
        },
    );
    assert!(refused.is_empty(), "{refused:?}");
    sim::start_began(&session.state(), &sent).unwrap();
    eprintln!("from the measure's Stop to the host idle: {settled:?}");
    // The simulator's short stack may have ended already: refused then.
    let _ = sim::dispatch(&session, "ctl-test-stop", Command::Stop {});
}

/// C3 through the interface: the stillness probe asked for, its run on the
/// host, then its Cancel: the host is told to stop, the probe ends at once,
/// its run is removed once the host is idle and the plan's shutter is back.
/// Control: Cancel with no probe running is refused.
#[test]
fn a_stillness_probe_is_cancelled_through_the_interface() {
    let root = tempfile::tempdir().unwrap();
    let session = sim::simulator(root.path(), None);
    sim::ready(&session);
    let (mut app, inbox) = app(root.path(), &session);
    let mut sent = Vec::new();
    let e = call(&mut app, json!({"operation":"cancel_stillness_probe"})).unwrap_err();
    assert!(e.contains("No stillness probe is running"), "{e}");
    call(&mut app, json!({"operation":"measure_stillness"})).unwrap();
    let refused = sim::pump_until(
        &session,
        root.path(),
        &mut app.capture,
        &inbox,
        &mut sent,
        |ws, state| ws.still_probe.running() && state["phase"] == "capturing",
    );
    assert!(refused.is_empty(), "{refused:?}");
    assert_eq!(tools(&mut app)["calibration"]["stillness"]["running"], true);
    let active = app.capture.snapshot_typed().host.phase.active();
    call(&mut app, json!({"operation":"cancel_stillness_probe"})).unwrap();
    let t = tools(&mut app);
    assert_eq!(t["calibration"]["stillness"]["running"], false, "{t}");
    assert_eq!(
        t["calibration"]["stillness"]["error"], "The stillness probe was cancelled",
        "{t}"
    );
    let e = call(&mut app, json!({"operation":"cancel_stillness_probe"})).unwrap_err();
    assert!(e.contains("No stillness probe is running"), "{e}");
    let refused = sim::pump_until(
        &session,
        root.path(),
        &mut app.capture,
        &inbox,
        &mut sent,
        |ws, state| {
            !ws.probe_cancelled_for_tests()
                && state["busy"] == false
                && state["phase"] != "capturing"
                && state["exposure"]["shutter"] == 393226
        },
    );
    assert!(refused.is_empty(), "{refused:?}");
    assert!(!active || sent.iter().any(|(_, c)| matches!(c, Command::Stop {})));
    let state = session.state();
    for r in state["capture_requests"].as_array().unwrap() {
        if let Some(run) = r["run"].as_str() {
            assert!(!root.path().join(run).exists(), "{run} removed: {state}");
        }
    }
}

/// C5 through the interface: the lamp check started, then its Cancel: the
/// host is told to stop and the camera's four shots are put back. Control:
/// Cancel with no check running is refused.
#[test]
fn a_lamp_check_is_cancelled_through_the_interface() {
    let root = tempfile::tempdir().unwrap();
    let session = sim::simulator(root.path(), None);
    sim::ready(&session);
    let (mut app, inbox) = app(root.path(), &session);
    let mut sent = Vec::new();
    let e = call(&mut app, json!({"operation":"cancel_lamp_check"})).unwrap_err();
    assert!(e.contains("not being checked"), "{e}");
    call(&mut app, json!({"operation":"check_lamp"})).unwrap();
    let refused = sim::pump_until(
        &session,
        root.path(),
        &mut app.capture,
        &inbox,
        &mut sent,
        |_, state| state["phase"] == "capturing",
    );
    assert!(refused.is_empty(), "{refused:?}");
    assert_eq!(tools(&mut app)["lamp_check"]["stage"], "running");
    let active = app.capture.snapshot_typed().host.phase.active();
    call(&mut app, json!({"operation":"cancel_lamp_check"})).unwrap();
    let refused = sim::pump_until(
        &session,
        root.path(),
        &mut app.capture,
        &inbox,
        &mut sent,
        |ws, state| !ws.lamp.running() && state["busy"] == false && state["shots_per_plane"] == 4,
    );
    assert!(refused.is_empty(), "{refused:?}");
    assert!(!active || sent.iter().any(|(_, c)| matches!(c, Command::Stop {})));
    let t = tools(&mut app);
    assert_eq!(t["lamp_check"]["stage"], "failed", "{t}");
    let e = call(&mut app, json!({"operation":"cancel_lamp_check"})).unwrap_err();
    assert!(e.contains("not being checked"), "{e}");
}

/// A host without holds: the measure is refused with the reason the
/// snapshot gives.
#[test]
fn a_hold_measure_is_refused_where_the_host_has_no_holds() {
    let root = tempfile::tempdir().unwrap();
    let session = sim::simulator(root.path(), None);
    sim::ready(&session);
    let (mut app, inbox) = app(root.path(), &session);
    sim::pump(
        &session,
        root.path(),
        &mut app.capture,
        &inbox,
        &mut Vec::new(),
    );
    let t = tools(&mut app);
    assert_eq!(
        t["hold_measure_refused"], "This camera host has no holds",
        "{t}"
    );
    let e = call(
        &mut app,
        json!({"operation":"hold_measure_open","name":"Fan"}),
    )
    .unwrap_err();
    assert_eq!(e, "This camera host has no holds");
}
