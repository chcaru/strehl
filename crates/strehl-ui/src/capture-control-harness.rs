//! Lane ctl (tests only): the desktop's Capture workspace against the camera
//! host's own simulator (the `Session` and `Worker` that
//! `strehl-capture-headless --demo` runs), for tests that drive Capture
//! through the control interface (`app-agent-capture-tests.rs`). Every
//! request the desktop sends reaches the simulator as it would over the
//! wire, and the desktop sees the simulator's state.
use std::path::Path;
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant};

use serde_json::{Value, json};
use strehl_capture::session::{Command, CommandRequest, Controls, Session};
use strehl_capture::worker::Worker;

use super::CaptureWorkspace;
use crate::capture_client::{Connection, InProgress, Snapshot, TestInbox};

/// The simulator, its runs under `root`, with the holds of `holds_json`
/// (a host's holds settings file; `None`: a host without holds).
pub(crate) fn simulator(root: &Path, holds_json: Option<&str>) -> Session {
    let worker = Arc::new(Worker::new(std::path::PathBuf::new(), true));
    if let Some(text) = holds_json {
        let settings = root.join("holds.json");
        std::fs::write(&settings, text).unwrap();
        worker.attach_holds(strehl_capture::hold::Holds::start(
            strehl_capture::hold::HoldsConfig::host(settings, root, None),
        ));
    }
    Session::new(
        worker,
        Arc::new(Mutex::new(Controls::new(root.into()))),
        true,
    )
}

/// Sends `command` as request `id` on the simulator's current revisions.
pub(crate) fn dispatch(session: &Session, id: &str, command: Command) -> anyhow::Result<()> {
    let state = session.state();
    session
        .dispatch(CommandRequest {
            id: id.into(),
            camera_revision: state["camera_revision"].as_u64().unwrap(),
            plan_revision: state["plan_revision"].as_u64().unwrap(),
            sequence_id: state["sequence_id"].as_u64().unwrap(),
            command,
        })
        .map(|_| ())
}

/// The simulator's state once `done` holds (60 s at most).
pub(crate) fn until(session: &Session, done: impl Fn(&Value) -> bool) -> Value {
    let end = Instant::now() + Duration::from_secs(60);
    loop {
        let state = session.state();
        if done(&state) {
            return state;
        }
        assert!(Instant::now() < end, "{state}");
        std::thread::sleep(Duration::from_millis(10));
    }
}

/// Connected, four-shot, 0.6 s (1/10 s on offer for the probe's short
/// group), Start and End marked a few units apart, idle.
pub(crate) fn ready(session: &Session) -> Value {
    for (id, command) in [
        ("ctl-connect", Command::Connect {}),
        ("ctl-four-shot", Command::PixelShift { shots: 4 }),
        (
            "ctl-exposure",
            Command::Exposure {
                iso: 100,
                shutter: 393226,
            },
        ),
        ("ctl-focus-start", Command::Focus { target: 60500 }),
        ("ctl-mark-start", Command::Mark { start: true }),
        ("ctl-focus-end", Command::Focus { target: 60503 }),
        ("ctl-mark-end", Command::Mark { start: false }),
    ] {
        dispatch(session, id, command).unwrap();
        until(session, |s| {
            s["busy"] == false && s["phase"] != "connecting"
        });
    }
    until(session, |s| {
        s["phase"] == "ready"
            && s["shots_per_plane"] == 4
            && s["exposure"]["shutter"] == 393226
            && s["end_set"] == true
            && s["busy"] == false
    })
}

fn snapshot(state: Value, in_progress: Option<&Path>) -> Snapshot {
    let mut s = Snapshot {
        online: true,
        observed: Some(Instant::now()),
        receiver: json!({"ok":true,"free_bytes":1_000_000_000_000u64}),
        ..Default::default()
    };
    s.set_state(state);
    s.in_progress = in_progress.map(|f| InProgress {
        folder: f.to_owned(),
        idle: Duration::ZERO,
        test: false,
    });
    s
}

/// Connects `ws` to the simulator's present state; calibrated with its
/// busiest position where the lens stands, and an engine that cannot be
/// started (the probe's frames are never read here).
pub(crate) fn attach(ws: &mut CaptureWorkspace, session: &Session) -> TestInbox {
    let state = session.state();
    let (connection, inbox) = Connection::detached(snapshot(state.clone(), None));
    ws.connection = Some(connection);
    ws.pass.facts.busiest = state["position"].as_u64().map(|p| p as u16);
    ws.engine = Some(std::path::PathBuf::from(
        "strehl-engine-not-in-this-test.exe",
    ));
    inbox
}

impl CaptureWorkspace {
    /// A cancelled probe's run is still followed on the host (Start waits
    /// for it, and says so).
    pub(crate) fn probe_cancelled_for_tests(&self) -> bool {
        self.probe_cancelled.is_some()
    }
    /// The values still to be sent once the camera is ready (lane
    /// step-offer).
    pub(crate) fn fill_queue_for_tests(&self) -> Vec<super::plan::PlanIntent> {
        self.fill_queue.iter().cloned().collect()
    }
}

/// The run the simulator is writing or wrote last, as this PC has it.
fn latest_run(root: &Path, state: &Value) -> Option<std::path::PathBuf> {
    let name = state["capture_requests"]
        .as_array()?
        .iter()
        .rev()
        .find_map(|r| r["run"].as_str())?;
    Some(root.join(name)).filter(|p| p.join("manifest.json").is_file())
}

/// One round: the simulator's state to the desktop, the desktop's poll,
/// and its requests to the simulator (with their ids, in `sent`). Returns
/// what the simulator refused.
pub(crate) fn pump(
    session: &Session,
    root: &Path,
    ws: &mut CaptureWorkspace,
    inbox: &TestInbox,
    sent: &mut Vec<(String, Command)>,
) -> Vec<String> {
    let state = session.state();
    let run = latest_run(root, &state);
    ws.connection
        .as_ref()
        .unwrap()
        .replace(snapshot(state, run.as_deref()));
    ws.poll_tools();
    deliver(session, inbox, sent)
}

/// The desktop's requests, delivered to the simulator now.
pub(crate) fn deliver(
    session: &Session,
    inbox: &TestInbox,
    sent: &mut Vec<(String, Command)>,
) -> Vec<String> {
    let mut refused = Vec::new();
    while let Some(request) = inbox.command() {
        sent.push((request.id.clone(), request.command.clone()));
        if let Err(e) = dispatch(session, &request.id, request.command.clone()) {
            refused.push(format!("{:?}: {e:#}", request.command));
        }
    }
    refused
}

/// [`pump`] until `done` holds (60 s at most).
pub(crate) fn pump_until(
    session: &Session,
    root: &Path,
    ws: &mut CaptureWorkspace,
    inbox: &TestInbox,
    sent: &mut Vec<(String, Command)>,
    done: impl Fn(&CaptureWorkspace, &Value) -> bool,
) -> Vec<String> {
    let end = Instant::now() + Duration::from_secs(60);
    let mut refused = Vec::new();
    loop {
        refused.extend(pump(session, root, ws, inbox, sent));
        if done(ws, &session.state()) {
            return refused;
        }
        assert!(
            Instant::now() < end,
            "{refused:?} {:?} {}",
            ws.still_probe,
            session.state()
        );
        std::thread::sleep(Duration::from_millis(20));
    }
}

/// The host's record of the last Start among `sent`: `Ok` once it began a
/// run that has not failed (it may still be running).
pub(crate) fn start_began(state: &Value, sent: &[(String, Command)]) -> Result<(), String> {
    let id = sent
        .iter()
        .rev()
        .find(|(_, c)| matches!(c, Command::Start { .. }))
        .map(|(id, _)| id.clone())
        .ok_or("no Start was sent")?;
    let r = state["capture_requests"]
        .as_array()
        .and_then(|a| a.iter().find(|r| r["id"] == id.as_str()))
        .ok_or_else(|| format!("the host lists no Start {id}: {state}"))?;
    if r["error"].is_null() && r["run"].is_string() {
        Ok(())
    } else {
        Err(format!("the Start did not begin a run: {r}"))
    }
}
