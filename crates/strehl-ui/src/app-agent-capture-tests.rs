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

    // Start: held first (c8c), so an `ask` hold is asked for by hand
    // before any probe; Done (the button's own code) begins the held phase.
    call(&mut app, json!({"operation":"hold_measure_start"})).unwrap();
    let refused = sim::pump(&session, root.path(), &mut app.capture, &inbox, &mut sent);
    assert!(refused.is_empty(), "{refused:?}");
    let m = tools(&mut app)["hold_measure"].clone();
    assert_eq!(m["stage"], "by_hand", "{m}");
    assert!(
        !app.capture.still_probe.running(),
        "no probe before the hold"
    );
    call(&mut app, json!({"operation":"hold_measure_done"})).unwrap();
    // Follow it until its first probe's run is on the host.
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
    assert_eq!(m["phase"]["kind"], "held", "{m}");
    assert_eq!(m["probes_asked"], 1, "{m}");
    assert_eq!(m["probe_waiting"], true, "{m}");
    let left = m["left_seconds"].as_u64().unwrap();
    assert!((880..=900).contains(&left), "{m}");
    assert!(
        m["status"]
            .as_str()
            .is_some_and(|s| s.starts_with("Measuring Fan held (phase 1 of 3)")),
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
    // Lane capture-fixes: a Start whose `ask` hold is not ticked is refused
    // when it is sent (before, the run began and its hold refused it); the
    // measure's tick went with its probe, so it is ticked again, as the
    // owner does before Start.
    sim::dispatch(
        &session,
        "ctl-test-tick",
        Command::HoldConfirm {
            names: vec!["Fan".into()],
        },
    )
    .unwrap();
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

/// A settings file with a `command` hold (its programs are never run here)
/// and an `ask` hold.
const FILE_HOLDS: &str = r#"{"watchdog":"timer","holds":[
    {"name":"Heater","route":"command","on":"host","hold":["C:/Windows/System32/where.exe","SECRET-ARG"],
     "release":["C:/Windows/System32/where.exe","SECRET-ARG"],"timeout_s":10},
    {"name":"Fan","route":"ask","line":"Fan off?"}]}"#;

/// One `capture_hold` button, then its request delivered to the host.
fn press(
    app: &mut StrehlApp,
    session: &strehl_capture::session::Session,
    root: &Path,
    inbox: &TestInbox,
    button: Value,
) -> Result<Value, String> {
    let r = call(app, json!({"operation":"capture_hold","button":button}));
    let mut sent = Vec::new();
    let refused = sim::pump(session, root, &mut app.capture, inbox, &mut sent);
    assert!(refused.is_empty(), "the host refused {refused:?}");
    sim::pump(session, root, &mut app.capture, inbox, &mut sent);
    r.map(|_| session.state()["holds"].clone())
}

/// Step 2 of lane ctl: the holds' buttons through the interface, each as
/// its row sends it, and the rules the lanes built hold: a `command` hold
/// (or any hold of the settings file) is never defined, changed or removed
/// here, no program or argument is ever taken, and a button the rows do
/// not offer is refused with the reason. The rows' words are readable.
#[test]
fn the_holds_buttons_work_through_the_interface_and_never_define_a_command() {
    let root = tempfile::tempdir().unwrap();
    let session = sim::simulator(root.path(), Some(FILE_HOLDS));
    sim::ready(&session);
    let (mut app, inbox) = app(root.path(), &session);
    sim::pump(
        &session,
        root.path(),
        &mut app.capture,
        &inbox,
        &mut Vec::new(),
    );
    let file_before = std::fs::read(root.path().join("holds.json")).unwrap();
    let names = |h: &Value| -> Vec<String> {
        h["entries"]
            .as_array()
            .unwrap()
            .iter()
            .map(|e| e["name"].as_str().unwrap().to_owned())
            .collect()
    };

    // Never a command hold, never a program, never a file hold changed.
    let e = press(
        &mut app,
        &session,
        root.path(),
        &inbox,
        json!({"action":"define","hold":{"name":"Pump","route":"command"}}),
    )
    .unwrap_err();
    assert!(e.contains("Only by-hand and outlet holds"), "{e}");
    let e = press(
        &mut app,
        &session,
        root.path(),
        &inbox,
        json!({"action":"define","hold":{"name":"Pump","route":"ask","hold":["calc.exe"]}}),
    )
    .unwrap_err();
    assert!(e.contains("unknown field"), "{e}");
    let e = press(
        &mut app,
        &session,
        root.path(),
        &inbox,
        json!({"action":"define","hold":{"name":"Heater","route":"ask"},"previous":"Heater"}),
    )
    .unwrap_err();
    assert!(e.contains("settings file"), "{e}");
    let e = press(
        &mut app,
        &session,
        root.path(),
        &inbox,
        json!({"action":"remove","name":"Heater"}),
    )
    .unwrap_err();
    assert!(e.contains("settings file"), "{e}");
    let e = press(
        &mut app,
        &session,
        root.path(),
        &inbox,
        json!({"action":"use_settle","name":"Heater","settle_s":90}),
    )
    .unwrap_err();
    assert!(e.contains("settings file"), "{e}");
    // Buttons the rows do not offer.
    let e = press(
        &mut app,
        &session,
        root.path(),
        &inbox,
        json!({"action":"earlier","name":"Heater"}),
    )
    .unwrap_err();
    assert!(e.contains("first in the list"), "{e}");
    let e = press(
        &mut app,
        &session,
        root.path(),
        &inbox,
        json!({"action":"test","name":"Fan"}),
    )
    .unwrap_err();
    assert!(e.contains("no test"), "{e}");
    let e = press(
        &mut app,
        &session,
        root.path(),
        &inbox,
        json!({"action":"release_standing"}),
    )
    .unwrap_err();
    assert!(e.contains("No hold is kept standing"), "{e}");
    let e = press(
        &mut app,
        &session,
        root.path(),
        &inbox,
        json!({"action":"enable","name":"Nobody","enabled":false}),
    )
    .unwrap_err();
    assert!(e.contains("no hold named"), "{e}");

    // Made here: an ask hold, changed, ordered, ticked, switched, removed.
    let h = press(&mut app, &session, root.path(), &inbox,
        json!({"action":"define","hold":{"name":"Lamp fan","route":"ask","line":"Lamp fan off?","settle_s":30}})).unwrap();
    let made = h["entries"]
        .as_array()
        .unwrap()
        .iter()
        .find(|e| e["name"] == "Lamp fan")
        .cloned();
    let made = made.unwrap_or_else(|| panic!("{h}"));
    assert_eq!(made["defined"], "ui", "{made}");
    assert_eq!(made["settle_s"], 30, "{made}");
    let h = press(&mut app, &session, root.path(), &inbox,
        json!({"action":"define","hold":{"name":"Lamp fan","route":"ask","line":"Lamp fan off?","settle_s":45},"previous":"Lamp fan"})).unwrap();
    let made = h["entries"]
        .as_array()
        .unwrap()
        .iter()
        .find(|e| e["name"] == "Lamp fan")
        .unwrap()
        .clone();
    assert_eq!(made["settle_s"], 45, "{made}");
    let h = press(
        &mut app,
        &session,
        root.path(),
        &inbox,
        json!({"action":"earlier","name":"Fan"}),
    )
    .unwrap();
    assert_eq!(names(&h)[0], "Fan", "{h}");
    let h = press(
        &mut app,
        &session,
        root.path(),
        &inbox,
        json!({"action":"tick","name":"Fan","ticked":true}),
    )
    .unwrap();
    assert!(
        h["confirmed"]
            .as_array()
            .unwrap()
            .iter()
            .any(|n| n == "Fan"),
        "{h}"
    );
    let h = press(
        &mut app,
        &session,
        root.path(),
        &inbox,
        json!({"action":"enable","name":"Heater","enabled":false}),
    )
    .unwrap();
    let heater = h["entries"]
        .as_array()
        .unwrap()
        .iter()
        .find(|e| e["name"] == "Heater")
        .unwrap()
        .clone();
    assert_eq!(heater["enabled"], false, "{heater}");

    // The rows' words, without a screenshot.
    let view =
        call(&mut app, json!({"operation":"snapshot"})).unwrap()["capture"]["plan_view"].clone();
    let holds = &view["holds"];
    assert!(
        holds["entries"]
            .as_array()
            .unwrap()
            .iter()
            .any(|e| e["name"] == "Lamp fan"
                && e["words"].as_str().is_some_and(|w| w.contains("by hand"))),
        "{holds}"
    );
    assert!(
        holds["asks"]
            .as_array()
            .unwrap()
            .iter()
            .any(|a| a["name"] == "Fan" && a["ticked"] == true),
        "{holds}"
    );
    assert!(view["preflight"]["chips"].is_array(), "{view}");
    assert!(view["preflight"]["blockers"].is_array(), "{view}");
    assert!(
        !view.to_string().contains("SECRET-ARG"),
        "no argument is shown"
    );

    // The raw host command path (`capture_command`) cannot do it either:
    // the host refuses a command route and a settings file's hold.
    for (i, command) in [
        json!({"op":"hold_define","entry":{"name":"Pump","route":"command"}}),
        json!({"op":"hold_define","entry":{"name":"Pump","route":"ask","hold":["calc.exe"]}}),
        json!({"op":"hold_define","entry":{"name":"Heater","route":"ask"},"previous":"Heater"}),
        json!({"op":"hold_remove","name":"Heater"}),
    ]
    .into_iter()
    .enumerate()
    {
        let st = session.state();
        let request = json!({"id":format!("ctl-raw-{i}"),"camera_revision":st["camera_revision"],
            "plan_revision":st["plan_revision"],"sequence_id":st["sequence_id"],"command":command});
        match call(
            &mut app,
            json!({"operation":"capture_command","request":request}),
        ) {
            Err(e) => assert!(e.contains("request") || e.contains("unknown"), "{e}"),
            Ok(_) => {
                // Lane no-drop: with the request queue on, a request made
                // while the one before is pending waits and goes after it
                // (the round below answers that one); off, it is refused
                // above.
                let refused = if crate::capture_client::outbox::on() {
                    sim::pump(
                        &session,
                        root.path(),
                        &mut app.capture,
                        &inbox,
                        &mut Vec::new(),
                    )
                } else {
                    sim::deliver(&session, &inbox, &mut Vec::new())
                };
                assert_eq!(refused.len(), 1, "the host refuses {command}: {refused:?}");
            }
        }
    }
    sim::pump(
        &session,
        root.path(),
        &mut app.capture,
        &inbox,
        &mut Vec::new(),
    );
    let h = press(
        &mut app,
        &session,
        root.path(),
        &inbox,
        json!({"action":"remove","name":"Lamp fan"}),
    )
    .unwrap();
    assert!(!names(&h).contains(&"Lamp fan".to_owned()), "{h}");
    assert_eq!(
        std::fs::read(root.path().join("holds.json")).unwrap(),
        file_before,
        "the settings file is never written"
    );
}

/// Step 2 of lane ctl: C1's "By capture time" is refused, with the reason,
/// while the rule is off; C5's lamp settings are set as the rows set them,
/// and a ripple the row does not offer is refused.
#[test]
fn the_exposure_rule_and_the_lamp_settings_through_the_interface() {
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
    let e = call(&mut app, json!({"operation":"use_exposure_rule"})).unwrap_err();
    assert!(e.contains("exposure rule is off"), "{e}");
    let e = call(
        &mut app,
        json!({"operation":"set_lamp_setting","ripple_hz":50}),
    )
    .unwrap_err();
    assert!(e.contains("ripple"), "{e}");
    assert_eq!(tools(&mut app)["lamp_check"]["setting"]["ripple_hz"], 120.0);
    call(
        &mut app,
        json!({"operation":"set_lamp_setting","ripple_hz":100,"rung_rule":true}),
    )
    .unwrap();
    let setting = tools(&mut app)["lamp_check"]["setting"].clone();
    assert_eq!(setting["ripple_hz"], 100.0, "{setting}");
    assert_eq!(setting["rung_rule"], true, "{setting}");
    assert_eq!(setting["check_in_calibration"], false, "{setting}");
}

/// Lane step-offer through the interface, against the host's simulator:
/// with the option on, a finished calibration offers the measured step;
/// `use` puts its Start, End and step on the host and holds the step, so a
/// later calibration leaves it and offers again; `keep` sends nothing; both
/// are refused where no line is offered; the option off hides the line and
/// is saved. Controls first: nothing offered before the calibration.
#[test]
fn the_measured_step_is_offered_used_and_kept_through_the_interface() {
    use crate::capture_workspace::step_offer_tests as offer;
    let on = [("capture-step-offer.json", r#"{"offer":true}"#)];
    // Use.
    let root = tempfile::tempdir().unwrap();
    let (session, ws, inbox) = offer::ended_pass(root.path(), &on, Some(offer::weevil_coherent()));
    let mut app = StrehlApp::from_launch(4096, LaunchOptions::default());
    app.catalog = Default::default();
    app.capture = ws;
    let e = call(&mut app, json!({"operation":"step_offer","answer":"use"})).unwrap_err();
    assert!(e.contains("No measured step is offered now"), "{e}");
    let today = offer::filled(&session, root.path(), &mut app.capture, &inbox)["step"].clone();
    assert_ne!(today, 12);
    let line = |app: &mut StrehlApp| {
        call(app, json!({"operation":"snapshot"})).unwrap()["capture"]["plan_view"]["step_offer"]
            .clone()
    };
    assert_eq!(line(&mut app)["state"], "offered");
    // The button waits for the camera, as in the station.
    sim::pump_until(
        &session,
        root.path(),
        &mut app.capture,
        &inbox,
        &mut Vec::new(),
        |ws, _| {
            let s = ws.snapshot_typed();
            s.fresh() && s.host.editable && !s.pending
        },
    );
    call(&mut app, json!({"operation":"step_offer","answer":"use"})).unwrap();
    assert!(app.capture.held.step, "the step is the owner's now");
    let mut sent = Vec::new();
    let refused = sim::pump_until(
        &session,
        root.path(),
        &mut app.capture,
        &inbox,
        &mut sent,
        |ws, st| {
            ws.fill_queue_for_tests().is_empty()
                && st["plan"]["step"] == 12
                && st["plan"]["start"] == 37_053
                && st["plan"]["end"] == 37_817
                && st["busy"] == false
        },
    );
    assert!(refused.is_empty(), "{refused:?}");
    // The desktop sees the host's plan as it now is.
    sim::pump(&session, root.path(), &mut app.capture, &inbox, &mut sent);
    let l = line(&mut app);
    assert_eq!(l["state"], "in_use", "{l}");
    assert_eq!(l["line"], "Step 12 from the measured depth.", "{l}");
    let e = call(&mut app, json!({"operation":"step_offer","answer":"use"})).unwrap_err();
    assert!(e.contains("No measured step is offered now"), "{e}");
    // A later calibration: its own step is not sent (the owner's is held),
    // and the measured step is offered again.
    app.capture.pass.stage = crate::capture_workspace::measure::Stage::Return {
        target: session.state()["position"].as_u64().unwrap() as u16,
        exposure_sent: true,
        moved: None,
    };
    app.capture.pass.finished = None;
    sim::pump(
        &session,
        root.path(),
        &mut app.capture,
        &inbox,
        &mut Vec::new(),
    );
    assert!(
        !app.capture
            .fill_queue_for_tests()
            .iter()
            .any(|i| matches!(i, crate::capture_workspace::plan::PlanIntent::SetStep(_))),
        "the later calibration leaves the owner's step"
    );
    let (_, kept) = app.capture.pass.applied.clone().unwrap();
    assert!(kept.contains(&"Step".to_string()), "{kept:?}");
    let t = tools(&mut app);
    assert_eq!(t["step_offer"]["offer"]["step"], 12, "{t}");
    assert!(
        t["step_offer"]["offer"]["answer"].is_null(),
        "offered again: {t}"
    );
    // The option off: no line, and the file says so.
    call(
        &mut app,
        json!({"operation":"set_step_offer","enabled":false}),
    )
    .unwrap();
    assert!(line(&mut app).is_null());
    let saved: Value = serde_json::from_slice(
        &std::fs::read(root.path().join("desktop").join("capture-step-offer.json")).unwrap(),
    )
    .unwrap();
    assert_eq!(saved, json!({"offer": false}));

    // Keep: nothing sent, the line gone, then nothing to answer.
    let root = tempfile::tempdir().unwrap();
    let (session, ws, inbox) = offer::ended_pass(root.path(), &on, Some(offer::weevil_coherent()));
    let mut app = StrehlApp::from_launch(4096, LaunchOptions::default());
    app.catalog = Default::default();
    app.capture = ws;
    let plan = offer::filled(&session, root.path(), &mut app.capture, &inbox);
    call(&mut app, json!({"operation":"step_offer","answer":"keep"})).unwrap();
    assert!(line(&mut app).is_null());
    assert!(!app.capture.held.step);
    let mut sent = Vec::new();
    for _ in 0..5 {
        sim::pump(&session, root.path(), &mut app.capture, &inbox, &mut sent);
    }
    assert!(
        !sent
            .iter()
            .any(|(_, c)| matches!(c, Command::Settings { .. })),
        "{sent:?}"
    );
    assert_eq!(session.state()["plan"]["step"], plan["step"]);
    let e = call(&mut app, json!({"operation":"step_offer","answer":"keep"})).unwrap_err();
    assert!(e.contains("No measured step is offered now"), "{e}");
}

/// Root's ruling on lane ctl's question: the raw `capture_command` does not
/// pass the desktop hold runner's own reports to the host (`hold_desktop`,
/// `hold_result`): a script could make the host believe a hold was applied
/// or released when it was not. Refused before anything is sent, with the
/// way to the buttons; a request for an action still passes (control).
#[test]
fn the_raw_capture_command_does_not_pass_the_hold_runners_reports() {
    let root = tempfile::tempdir().unwrap();
    let session = sim::simulator(root.path(), Some(FILE_HOLDS));
    sim::ready(&session);
    let (mut app, inbox) = app(root.path(), &session);
    sim::pump(
        &session,
        root.path(),
        &mut app.capture,
        &inbox,
        &mut Vec::new(),
    );
    let request = |id: &str, command: Value| {
        let st = session.state();
        json!({"id":id,"camera_revision":st["camera_revision"],"plan_revision":st["plan_revision"],
            "sequence_id":st["sequence_id"],"command":command})
    };
    for (id, command) in [
        (
            "ctl-report-1",
            json!({"op":"hold_desktop","names":["Heater"],"desktop":"x"}),
        ),
        (
            "ctl-report-2",
            json!({"op":"hold_result","request":1,"outcome":"held","desktop":"x"}),
        ),
    ] {
        let e = call(
            &mut app,
            json!({"operation":"capture_command","request":request(id, command.clone())}),
        )
        .unwrap_err();
        assert!(e.contains("capture_hold"), "{command}: {e}");
        let mut sent = Vec::new();
        sim::deliver(&session, &inbox, &mut sent);
        assert!(sent.is_empty(), "nothing reaches the host: {sent:?}");
    }
    // Control: an action still passes.
    call(
        &mut app,
        json!({"operation":"capture_command","request":request("ctl-action",
            json!({"op":"hold_enable","name":"Fan","enabled":false}))}),
    )
    .unwrap();
    let mut sent = Vec::new();
    assert!(sim::deliver(&session, &inbox, &mut sent).is_empty());
    assert_eq!(sent.len(), 1, "{sent:?}");
}
