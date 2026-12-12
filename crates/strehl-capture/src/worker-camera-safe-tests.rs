//! Camera-safe (brief `camera-safe`, 2026-12-11): a camera that stops
//! answering while the host lives. With managed power its plug is switched
//! off and the next connect request switches it on; without, only the words
//! change. On the loopback plug fixture (`power-fixture.rs`): no real plug.
use super::*;
use crate::power::fixture::{CAMERA_IP, LIGHT_IP, Plugs};
use std::{
    net::Ipv4Addr,
    sync::atomic::{AtomicBool, AtomicUsize},
};

/// A camera that stops answering: once `silent` is set, every call fails as
/// the rig's did on 2026-12-11. `fail_capture_at`: that capture (from 1)
/// fails, and sets `silent` when `goes_silent`.
struct Silent {
    demo: Demo,
    silent: Arc<AtomicBool>,
    status_calls: Arc<AtomicUsize>,
    captures: usize,
    fail_capture_at: Option<usize>,
    goes_silent: bool,
    /// Where `release_after_cut` is noted, in order with other events (the
    /// plug fixture's log).
    log: Option<Arc<Mutex<Vec<String>>>>,
    /// Standby works and sets this (the camera leaves USB).
    standby: Option<Arc<AtomicBool>>,
}
impl Silent {
    fn answer(&self) -> Result<()> {
        ensure!(
            !self.silent.load(Ordering::SeqCst),
            "USB write failed: -7, 0 bytes"
        );
        Ok(())
    }
}
impl Camera for Silent {
    fn identity(&self) -> Value {
        self.demo.identity()
    }
    fn status(&mut self) -> Result<Value> {
        self.status_calls.fetch_add(1, Ordering::SeqCst);
        self.answer()?;
        self.demo.status()
    }
    fn configure(&mut self) -> Result<()> {
        self.answer()
    }
    fn focus(&mut self, target: u16, settle_ms: u32) -> Result<Value> {
        self.answer()?;
        self.demo.focus(target, settle_ms)
    }
    fn capture(&mut self, timeout_s: u32) -> Result<Value> {
        self.answer()?;
        self.captures += 1;
        if self.fail_capture_at == Some(self.captures) {
            if self.goes_silent {
                self.silent.store(true, Ordering::SeqCst);
            }
            bail!("Capture group did not complete; no shutter retry");
        }
        self.demo.capture(timeout_s)
    }
    fn preview(&mut self) -> Result<Preview> {
        self.answer()?;
        self.demo.preview()
    }
    fn magnify(&mut self, _: u32, _: u16, _: u16) -> Result<()> {
        self.answer()
    }
    fn disconnect(&mut self) -> Result<Value> {
        self.demo.disconnect()
    }
    fn standby(&mut self) -> Result<()> {
        self.answer()?;
        let gone = self
            .standby
            .as_ref()
            .context("This test camera has no standby")?;
        gone.store(true, Ordering::SeqCst);
        Ok(())
    }
    fn release_after_cut(&mut self, wait: Duration) -> bool {
        if let Some(log) = &self.log {
            log.lock()
                .unwrap()
                .push(format!("release_after_cut {}", wait.as_secs()));
        }
        false
    }
}

/// The camera's behaviour for a bench: what each opening does.
#[derive(Clone)]
struct Script {
    /// Openings (from 1) whose connect fails.
    fail_open: Vec<usize>,
    fail_capture_at: Option<usize>,
    goes_silent: bool,
    /// The connect fails as the host's refusal of a RAW left in memory.
    unbound_raw: bool,
    /// The connect fails before the camera is asked (the PC unreachable
    /// while queued transfers are delivered, say).
    before_camera: bool,
    /// Notes `release_after_cut` here.
    log: Option<Arc<Mutex<Vec<String>>>>,
    /// The camera's standby works and sets this.
    standby: Option<Arc<AtomicBool>>,
}

struct Bench {
    worker: Worker,
    silent: Arc<AtomicBool>,
    status_calls: Arc<AtomicUsize>,
    openings: Arc<AtomicUsize>,
    temp: tempfile::TempDir,
}
impl Bench {
    /// A worker on `rig` (none: no plug configured), "manage power" as
    /// given.
    fn new(rig: Option<Arc<RigPower>>, manage: bool, script: Script) -> Self {
        let silent = Arc::new(AtomicBool::new(false));
        let status_calls = Arc::new(AtomicUsize::new(0));
        let openings = Arc::new(AtomicUsize::new(0));
        let (sl, st, op) = (silent.clone(), status_calls.clone(), openings.clone());
        let worker = Worker::with_power(
            Box::new(move || {
                let n = op.fetch_add(1, Ordering::SeqCst) + 1;
                if script.unbound_raw {
                    return Err(crate::transfer::UnboundRaw.into());
                }
                if script.before_camera {
                    return Err(crate::transfer::BeforeCamera(
                        "Receiver unreachable: error sending request".into(),
                    )
                    .into());
                }
                ensure!(
                    !script.fail_open.contains(&n),
                    "USB write failed: -7, 0 bytes"
                );
                Ok(Box::new(Silent {
                    demo: Demo {
                        delay_ms: 0,
                        ..Demo::default()
                    },
                    silent: sl.clone(),
                    status_calls: st.clone(),
                    captures: 0,
                    fail_capture_at: script.fail_capture_at,
                    goes_silent: script.goes_silent,
                    log: script.log.clone(),
                    standby: script.standby.clone(),
                }))
            }),
            rig,
        );
        worker.state.lock().unwrap().manage_power = manage;
        Self {
            worker,
            silent,
            status_calls,
            openings,
            temp: tempfile::tempdir().unwrap(),
        }
    }
    fn until(&self, what: &str, predicate: impl Fn(&Snapshot) -> bool) -> Snapshot {
        let end = Instant::now() + Duration::from_secs(10);
        loop {
            let s = self.worker.snapshot();
            if predicate(&s) {
                return s;
            }
            assert!(
                Instant::now() < end,
                "Timeout ({what}): {:?} {}",
                s.phase,
                s.message
            );
            thread::sleep(Duration::from_millis(5));
        }
    }
    /// Sends `action` and waits until the worker is done with it.
    fn run(&self, action: Action) -> Snapshot {
        let revision = self.worker.snapshot().revision;
        self.worker.send(revision, action).unwrap();
        self.until("the command", |s| !s.command_pending)
    }
    fn connect(&self) -> Snapshot {
        let s = self.run(Action::Connect);
        assert_eq!(s.phase, Phase::Ready, "{}", s.message);
        s
    }
    fn capture(&self) -> Snapshot {
        self.run(Action::Capture {
            plan: Plan {
                start: 60600,
                end: 60603,
                ..Plan::default()
            },
            root: self.temp.path().into(),
            positions: None,
            // The light is switched on (warm-up 0) but nothing is switched
            // off at the end: the test watches the camera's plug.
            keep_power_on: true,
            kind: PositionsKind::Positions,
            shutters: None,
        })
    }
}

fn script() -> Script {
    Script {
        fail_open: Vec::new(),
        fail_capture_at: None,
        goes_silent: false,
        unbound_raw: false,
        before_camera: false,
        log: None,
        standby: None,
    }
}

/// The switch requests to one plug, as `on`/`off`.
fn switched(plugs: &Plugs, ip: Ipv4Addr) -> Vec<&'static str> {
    plugs
        .requests()
        .iter()
        .filter(|r| r.starts_with(&format!("Switch.Set {ip} ")))
        .map(|r| if r.ends_with("true}") { "on" } else { "off" })
        .collect()
}

/// Item 2, a connect: with managed power a connect that fails switches the
/// camera's plug off, once, and the state says so; the next connect request
/// (Connect sends `Power` while the plug reads off, or Reconnect) switches
/// it on and connects afresh. A request that fails again costs one cycle
/// and nothing is retried after it.
#[test]
fn a_connect_that_fails_with_managed_power_cuts_the_camera_once() {
    let plugs = Plugs::start();
    plugs.rig.set(Outlet::Camera, true).unwrap();
    plugs.clear();
    let bench = Bench::new(
        Some(plugs.rig.clone()),
        true,
        Script {
            fail_open: vec![1, 3],
            ..script()
        },
    );
    let failed = bench.run(Action::Connect);
    assert!(
        !plugs.is_on(CAMERA_IP),
        "the camera's plug was switched off"
    );
    assert_eq!(switched(&plugs, CAMERA_IP), ["off"]);
    assert!(switched(&plugs, LIGHT_IP).is_empty(), "the light is left");
    assert_eq!(failed.not_answering, Some(NotAnswering::PowerCut));
    assert_eq!(failed.phase, Phase::Disconnected);
    assert!(!failed.connected);
    let words = failed.failure.clone().unwrap();
    assert!(
        words.starts_with("The camera is not answering, so Strehl switched its power off.")
            && words.ends_with("USB write failed: -7, 0 bytes"),
        "{words}"
    );
    assert_eq!(failed.message, words);
    // The next connect request: Power on (as Connect sends while the plug
    // reads off), and it connects.
    plugs.clear();
    let s = bench.run(Action::Power {
        device: Outlet::Camera,
        on: true,
    });
    assert_eq!(s.phase, Phase::Ready, "{}", s.message);
    assert_eq!(switched(&plugs, CAMERA_IP), ["on"]);
    assert_eq!(s.not_answering, None);
    assert_eq!(s.failure, None);
    // A camera that stops answering at the next connect: one cycle, on
    // then off, in that request; nothing after it.
    bench.run(Action::Disconnect);
    plugs.rig.set(Outlet::Camera, false).unwrap();
    plugs.clear();
    let again = bench.run(Action::Power {
        device: Outlet::Camera,
        on: true,
    });
    assert_eq!(again.not_answering, Some(NotAnswering::PowerCut));
    thread::sleep(Duration::from_millis(600));
    assert_eq!(switched(&plugs, CAMERA_IP), ["on", "off"], "never loops");
    assert_eq!(bench.openings.load(Ordering::SeqCst), 3);
    assert!(!plugs.is_on(CAMERA_IP));
    // Reconnect is a connect request too: the plug is switched on first.
    plugs.clear();
    let s = bench.run(Action::Recover {
        acknowledge_uncertain: false,
    });
    assert_eq!(s.phase, Phase::Ready, "{}", s.message);
    assert_eq!(switched(&plugs, CAMERA_IP), ["on"]);
    assert_eq!(s.not_answering, None);
}

/// Item 2, a transfer: a capture fault after which the camera gives no
/// status when asked once has its plug switched off; one after which it
/// still answers is left as today (control first).
#[test]
fn a_fault_after_which_the_camera_does_not_answer_cuts_its_power() {
    for goes_silent in [false, true] {
        let plugs = Plugs::start();
        let bench = Bench::new(
            Some(plugs.rig.clone()),
            true,
            Script {
                fail_capture_at: Some(2),
                goes_silent,
                ..script()
            },
        );
        plugs.rig.set(Outlet::Camera, true).unwrap();
        bench.connect();
        plugs.clear();
        let s = bench.capture();
        if goes_silent {
            assert!(bench.silent.load(Ordering::SeqCst));
            assert_eq!(switched(&plugs, CAMERA_IP), ["off"]);
            assert_eq!(s.not_answering, Some(NotAnswering::PowerCut));
            assert_eq!(s.phase, Phase::Disconnected);
            assert!(!s.connected);
            let words = s.failure.clone().unwrap();
            assert!(
                words.starts_with("The camera is not answering, so Strehl")
                    && words.ends_with("Capture group did not complete; no shutter retry"),
                "{words}"
            );
            // The run's journal and its count are kept.
            assert!(s.journal.is_some());
            assert_eq!(s.completed, 1);
        } else {
            assert!(switched(&plugs, CAMERA_IP).is_empty(), "answers: left on");
            assert_eq!(s.not_answering, None);
            assert_eq!(s.phase, Phase::Fault);
            assert_eq!(
                s.failure.as_deref(),
                Some("Capture group did not complete; no shutter retry")
            );
        }
    }
}

/// The brief's control: with managed power off, or no plug configured, the
/// same failures send no plug request and ask the camera nothing more; only
/// the failed connect's words change (item 4). The fault leaves its words as
/// they were.
#[test]
fn without_managed_power_no_plug_is_called_and_only_words_change() {
    for configured in [true, false] {
        let plugs = Plugs::start();
        let rig = configured.then(|| plugs.rig.clone());
        // A failed connect.
        let bench = Bench::new(
            rig.clone(),
            false,
            Script {
                fail_open: vec![1],
                ..script()
            },
        );
        let s = bench.run(Action::Connect);
        assert_eq!(s.phase, Phase::Disconnected);
        assert_eq!(s.not_answering, Some(NotAnswering::ByHand));
        assert_eq!(
            s.failure.as_deref(),
            Some(
                "The camera is not answering. Switch it off and on by hand, then reconnect. \
                 USB write failed: -7, 0 bytes"
            )
        );
        // A capture fault after which the camera is silent: as today.
        let bench = Bench::new(
            rig,
            false,
            Script {
                fail_capture_at: Some(2),
                goes_silent: true,
                ..script()
            },
        );
        bench.connect();
        let asked = bench.status_calls.load(Ordering::SeqCst);
        let s = bench.capture();
        assert_eq!(s.phase, Phase::Fault);
        assert!(s.connected);
        assert_eq!(s.not_answering, None);
        assert_eq!(
            s.failure.as_deref(),
            Some("Capture group did not complete; no shutter retry")
        );
        // The capture's own status reads only: no probe was added.
        let during = bench.status_calls.load(Ordering::SeqCst) - asked;
        let control = {
            let b = Bench::new(
                None,
                false,
                Script {
                    fail_capture_at: Some(2),
                    ..script()
                },
            );
            b.connect();
            let a = b.status_calls.load(Ordering::SeqCst);
            b.capture();
            b.status_calls.load(Ordering::SeqCst) - a
        };
        assert_eq!(during, control, "no extra status read");
        assert!(
            plugs.requests().is_empty(),
            "no plug request at all: {:?}",
            plugs.requests()
        );
    }
}

/// A connect refused because a RAW from an interrupted download is still in
/// the host's memory touches no camera: no cut, and the refusal's words are
/// as today (the RAW is kept as today).
#[test]
fn a_raw_left_in_memory_is_not_a_silent_camera() {
    let plugs = Plugs::start();
    plugs.rig.set(Outlet::Camera, true).unwrap();
    plugs.clear();
    let bench = Bench::new(
        Some(plugs.rig.clone()),
        true,
        Script {
            unbound_raw: true,
            ..script()
        },
    );
    let s = bench.run(Action::Connect);
    assert!(plugs.requests().is_empty(), "{:?}", plugs.requests());
    assert_eq!(s.not_answering, None);
    assert_eq!(
        s.failure.as_deref(),
        Some(crate::transfer::UnboundRaw.to_string().as_str())
    );
}

/// Review of camera-safe: a connect that fails before the camera is asked
/// (queued transfers not delivered to an unreachable PC, the host's own
/// folders) says nothing about the camera: no cut and no "not answering"
/// words, as for a RAW left in memory. Before the fix the camera's plug was
/// cut and the words blamed the camera.
#[test]
fn a_connect_refused_before_the_camera_is_asked_cuts_nothing() {
    let plugs = Plugs::start();
    plugs.rig.set(Outlet::Camera, true).unwrap();
    plugs.clear();
    let bench = Bench::new(
        Some(plugs.rig.clone()),
        true,
        Script {
            before_camera: true,
            ..script()
        },
    );
    let s = bench.run(Action::Connect);
    assert!(plugs.requests().is_empty(), "{:?}", plugs.requests());
    assert_eq!(s.not_answering, None);
    assert!(
        s.failure
            .as_deref()
            .is_some_and(|f| f.starts_with("Receiver unreachable")),
        "{:?}",
        s.failure
    );
}

/// Item 2 when the plug does not answer either: the words say to switch the
/// camera off and on by hand, and why the cut failed.
#[test]
fn a_cut_that_fails_says_so_and_asks_for_the_hand() {
    let plugs = Plugs::start();
    plugs.rig.set(Outlet::Camera, true).unwrap();
    plugs
        .camera_unreachable
        .store(true, std::sync::atomic::Ordering::SeqCst);
    let bench = Bench::new(
        Some(plugs.rig.clone()),
        true,
        Script {
            fail_open: vec![1],
            ..script()
        },
    );
    let s = bench.run(Action::Connect);
    assert_eq!(s.not_answering, Some(NotAnswering::CutFailed));
    let words = s.failure.clone().unwrap();
    assert!(
        words.starts_with(
            "The camera is not answering, and Strehl could not switch its power off ("
        ) && words.contains("Switch the camera off and on by hand, then reconnect."),
        "{words}"
    );
    assert!(s.power_error.is_some());
    assert!(plugs.is_on(CAMERA_IP));
}

/// The state carries `failure.not_answering`.
#[test]
fn the_state_says_what_was_done_with_the_power() {
    let plugs = Plugs::start();
    plugs.rig.set(Outlet::Camera, true).unwrap();
    let bench = Bench::new(
        Some(plugs.rig.clone()),
        true,
        Script {
            fail_open: vec![1],
            ..script()
        },
    );
    bench.run(Action::Connect);
    let temp = tempfile::tempdir().unwrap();
    let session = crate::session::Session::new(
        Arc::new(bench.worker),
        Arc::new(Mutex::new(crate::session::Controls::new(
            temp.path().into(),
        ))),
        false,
    );
    let state = session.state();
    assert_eq!(state["failure"]["not_answering"], "power_cut");
    assert!(
        state["failure"]["message"]
            .as_str()
            .unwrap()
            .starts_with("The camera is not answering, so Strehl switched its power off.")
    );
    assert_eq!(state["failure"]["can_reconnect"], true);
}

/// Rig day 2, case d2, while the host lives: after the host's own cut the old
/// connection is let go only once the plug reads off (cut first, then the
/// bridge waited for), so the next connect starts a fresh one.
#[test]
fn the_cut_comes_before_the_old_connection_is_let_go() {
    let plugs = Plugs::start();
    plugs.rig.set(Outlet::Camera, true).unwrap();
    let bench = Bench::new(
        Some(plugs.rig.clone()),
        true,
        Script {
            fail_capture_at: Some(2),
            goes_silent: true,
            log: Some(plugs.log.clone()),
            ..script()
        },
    );
    bench.connect();
    plugs.clear();
    let s = bench.capture();
    assert_eq!(s.not_answering, Some(NotAnswering::PowerCut));
    let log = plugs.requests();
    let cut = log
        .iter()
        .position(|r| r.starts_with(&format!("Switch.Set {CAMERA_IP} ")))
        .expect("cut");
    let released = log
        .iter()
        .position(|r| r.starts_with("release_after_cut"))
        .expect("released");
    assert!(cut < released, "{log:?}");
    assert_eq!(
        log[released],
        format!("release_after_cut {}", BRIDGE_AFTER_CUT.as_secs())
    );
}

/// Rig day 2, case d2: the camera stopped answering and its plug was cut by
/// someone else (by hand, or by the host before a restart lost managed
/// power). The host held the faulted connection, refused Connect and Power
/// on, and needed a restart. Now, once the plug reads off, it lets go and
/// the next connect switches the camera on and connects, with no restart.
/// Control first: while the plug reads on, the faulted connection is kept.
#[test]
fn a_faulted_camera_whose_plug_reads_off_is_let_go_and_reconnects() {
    let plugs = Plugs::start();
    plugs.rig.set(Outlet::Camera, true).unwrap();
    let bench = Bench::new(
        Some(plugs.rig.clone()),
        false,
        Script {
            log: Some(plugs.log.clone()),
            ..script()
        },
    );
    bench.connect();
    // The camera stops answering while idle: the status read faults.
    bench.silent.store(true, Ordering::SeqCst);
    let fault = bench.until("the idle fault", |s| s.phase == Phase::Fault);
    assert!(fault.connected);
    assert_eq!(fault.not_answering, Some(NotAnswering::ByHand));
    // The plug still reads on: kept.
    thread::sleep(Duration::from_millis(600));
    assert!(bench.worker.snapshot().connected, "control: plug on, kept");
    // Cut by hand (the fixture's plug read off by the status reading).
    plugs.clear();
    plugs.rig.set(Outlet::Camera, false).unwrap();
    bench.silent.store(false, Ordering::SeqCst);
    let gone = bench.until("let go", |s| !s.connected);
    assert_eq!(gone.phase, Phase::Disconnected);
    assert_eq!(gone.not_answering, Some(NotAnswering::PlugOff));
    let words = gone.failure.clone().unwrap();
    assert_eq!(
        words,
        "The camera's plug reads off, so Strehl let go of the camera. \
         Reconnect to switch it on and connect afresh. Camera status failed: USB write failed: -7, 0 bytes"
    );
    assert!(
        plugs
            .requests()
            .iter()
            .any(|r| r.starts_with("release_after_cut")),
        "{:?}",
        plugs.requests()
    );
    // The next connect: Power on (the plug reads off), and it connects.
    let s = bench.run(Action::Power {
        device: Outlet::Camera,
        on: true,
    });
    assert_eq!(s.phase, Phase::Ready, "{}", s.message);
    assert!(s.connected && s.failure.is_none() && s.not_answering.is_none());
    assert_eq!(switched(&plugs, CAMERA_IP), ["off", "on"]);
}

/// The root's ruling (2026-12-11): "Shut down camera" on a camera that does
/// not answer cuts its plug without standby, and says so; with no plug it
/// says to switch the camera off by hand. Control first: a camera that
/// answers but refuses standby is not cut.
#[test]
fn shut_down_cuts_a_camera_that_does_not_answer() {
    let off = || Action::Power {
        device: Outlet::Camera,
        on: false,
    };
    let kind = |s: &Snapshot| serde_json::to_value(s.not_answering).unwrap();
    // Control: it answers (status reads) but its standby fails: not cut.
    let plugs = Plugs::start();
    plugs.rig.set(Outlet::Camera, true).unwrap();
    let bench = Bench::new(Some(plugs.rig.clone()), false, script());
    bench.connect();
    plugs.clear();
    let s = bench.run(off());
    assert!(plugs.is_on(CAMERA_IP), "an answering camera is not cut");
    assert!(switched(&plugs, CAMERA_IP).is_empty());
    assert!(s.power_error.is_some());
    // Silent while idle (the status read faulted): cut without standby.
    let plugs = Plugs::start();
    plugs.rig.set(Outlet::Camera, true).unwrap();
    let bench = Bench::new(Some(plugs.rig.clone()), false, script());
    bench.connect();
    bench.silent.store(true, Ordering::SeqCst);
    bench.until("the idle fault", |s| s.phase == Phase::Fault);
    plugs.clear();
    let s = bench.run(off());
    assert_eq!(switched(&plugs, CAMERA_IP), ["off"]);
    assert!(!s.connected && s.phase == Phase::Disconnected);
    assert_eq!(kind(&s), "cut_without_standby");
    assert!(
        s.message
            .starts_with("The camera did not answer, so Strehl cut its power without standby."),
        "{}",
        s.message
    );
    assert_eq!(s.power_error, None);
    // Reconnect switches it on and connects, managed power off as here.
    bench.silent.store(false, Ordering::SeqCst);
    plugs.clear();
    let s = bench.run(Action::Recover {
        acknowledge_uncertain: false,
    });
    assert_eq!(s.phase, Phase::Ready, "{}", s.message);
    assert_eq!(switched(&plugs, CAMERA_IP), ["on"]);
    // Silent after a capture fault, the exposure uncertain: still cut.
    let plugs = Plugs::start();
    plugs.rig.set(Outlet::Camera, true).unwrap();
    let bench = Bench::new(
        Some(plugs.rig.clone()),
        false,
        Script {
            fail_capture_at: Some(2),
            goes_silent: true,
            ..script()
        },
    );
    bench.connect();
    let fault = bench.capture();
    assert_eq!(fault.phase, Phase::Fault);
    plugs.clear();
    let revision = bench.worker.snapshot().revision;
    bench.worker.send(revision, off()).unwrap();
    let s = bench.until("the cut", |s| !s.command_pending);
    assert_eq!(switched(&plugs, CAMERA_IP), ["off"]);
    assert_eq!(kind(&s), "cut_without_standby");
    // No plug configured: the camera must be switched off by hand.
    let bench = Bench::new(None, false, script());
    let revision = bench.worker.snapshot().revision;
    let refused = bench.worker.send(revision, off()).unwrap_err().to_string();
    assert!(
        refused.contains("switch the camera off by hand"),
        "{refused}"
    );
}

/// The ruling, on the session: a faulted camera offers "Shut down camera"
/// (`power.can_stop_camera`) and the command is accepted.
#[test]
fn the_session_offers_shut_down_for_a_camera_that_does_not_answer() {
    let plugs = Plugs::start();
    plugs.rig.set(Outlet::Camera, true).unwrap();
    let bench = Bench::new(Some(plugs.rig.clone()), false, script());
    bench.connect();
    bench.silent.store(true, Ordering::SeqCst);
    bench.until("the idle fault", |s| s.phase == Phase::Fault);
    let temp = tempfile::tempdir().unwrap();
    let session = crate::session::Session::new(
        Arc::new(bench.worker),
        Arc::new(Mutex::new(crate::session::Controls::new(
            temp.path().into(),
        ))),
        false,
    );
    let state = session.state();
    assert_eq!(
        state["power"]["can_stop_camera"], true,
        "{}",
        state["power"]
    );
    let request = crate::session::CommandRequest {
        id: "shut-down-1".into(),
        camera_revision: state["camera_revision"].as_u64().unwrap(),
        plan_revision: state["plan_revision"].as_u64().unwrap(),
        sequence_id: state["sequence_id"].as_u64().unwrap(),
        command: crate::session::Command::Power {
            device: Outlet::Camera,
            on: false,
        },
    };
    session.dispatch(request).unwrap();
    let end = Instant::now() + Duration::from_secs(10);
    while plugs.is_on(CAMERA_IP) {
        assert!(Instant::now() < end, "not cut");
        thread::sleep(Duration::from_millis(20));
    }
}

/// The root's addition: "manage power" survives a host restart. Kept in the
/// host's state folder when it is switched; restored at the next start with
/// its record, so a death right after a restart is still cut. Control
/// first: a host whose file says off (or has no file) starts with it off.
#[test]
fn managed_power_survives_a_restart() {
    let dir = tempfile::tempdir().unwrap();
    let file = dir.path().join("managed-power.json");
    let plugs = Plugs::start();
    let start = |plugs: &Plugs| {
        let holds = Arc::new(crate::hold::Holds::open_for_test(
            crate::hold::HoldsConfig {
                settings: dir.path().join("holds.json"),
                state: dir.path().join("holds-state.json"),
                records: dir.path().join("records"),
                lan: None,
                watchdog: Vec::new(),
                retries: 5,
                retry_every: Duration::from_millis(60),
                desktop_fresh: Duration::from_secs(15),
                timer_checks: false,
                programs: PathBuf::from(crate::hold::HOLD_PROGRAMS_DIR),
            },
        ));
        holds.manage_power_plugs(
            plugs
                .rig
                .plugs()
                .iter()
                .map(|p| crate::hold::Plug {
                    id: p.id.clone(),
                    ip: p.ip,
                })
                .collect(),
            "10.42.17.0/24".into(),
        );
        let bench = Bench::new(Some(plugs.rig.clone()), false, script());
        bench.worker.attach_holds(holds.clone());
        bench.worker.keep_managed_power(file.clone());
        (bench, holds)
    };
    // No file: off.
    let (bench, holds) = start(&plugs);
    assert!(!bench.worker.snapshot().manage_power && !holds.power_guarded());
    // Switched on: kept.
    let s = bench.run(Action::PowerPlan(true));
    assert!(s.manage_power, "{}", s.message);
    drop((bench, holds));
    // The next start: restored, with its record.
    let (bench, holds) = start(&plugs);
    assert!(bench.worker.snapshot().manage_power, "restored");
    assert!(holds.power_guarded(), "its record is kept again");
    // Switched off: kept off.
    bench.run(Action::PowerPlan(false));
    drop((bench, holds));
    let (bench, holds) = start(&plugs);
    assert!(!bench.worker.snapshot().manage_power && !holds.power_guarded());
}

/// The ruling of the second review: a host restarted on its own record
/// cuts only what it is answerable for. One run of the host: its holds on
/// the plug fixture, managed power kept in `dir`.
struct Run {
    bench: Bench,
    holds: Arc<crate::hold::Holds>,
    gone: Arc<AtomicBool>,
}
fn host_run(dir: &std::path::Path, plugs: &Plugs) -> Run {
    use reqwest::blocking::Client;
    let switch = crate::hold::PlugSwitch::with_client(
        crate::lan::Lan::parse("10.42.17.0/24").unwrap(),
        Client::builder()
            .proxy(reqwest::Proxy::all(&plugs.proxy).unwrap())
            .retry(reqwest::retry::never())
            .build()
            .unwrap(),
    );
    let holds = Arc::new(crate::hold::Holds::open_for_test_with(
        crate::hold::HoldsConfig {
            settings: dir.join("holds.json"),
            state: dir.join("holds-state.json"),
            records: dir.join("records"),
            lan: Some("10.42.17.0/24".into()),
            watchdog: Vec::new(),
            retries: 5,
            retry_every: Duration::from_millis(60),
            desktop_fresh: Duration::from_secs(15),
            timer_checks: false,
            programs: PathBuf::from(crate::hold::HOLD_PROGRAMS_DIR),
        },
        switch,
    ));
    holds.manage_power_plugs(
        plugs
            .rig
            .plugs()
            .iter()
            .map(|p| crate::hold::Plug {
                id: p.id.clone(),
                ip: p.ip,
            })
            .collect(),
        "10.42.17.0/24".into(),
    );
    plugs.usb_gone.store(false, Ordering::SeqCst);
    let bench = Bench::new(
        Some(plugs.rig.clone()),
        false,
        Script {
            standby: Some(plugs.usb_gone.clone()),
            ..script()
        },
    );
    bench.worker.attach_holds(holds.clone());
    bench
        .worker
        .keep_managed_power(dir.join("managed-power.json"));
    Run {
        bench,
        holds,
        gone: plugs.usb_gone.clone(),
    }
}
/// The host dies: its worker thread ends and the record's lock is let go
/// (dropping the bench only asks the thread to stop).
fn die(run: Run) {
    let holds = run.holds.clone();
    drop(run);
    let end = Instant::now() + Duration::from_secs(10);
    while Arc::strong_count(&holds) > 1 {
        assert!(Instant::now() < end, "the worker thread did not end");
        thread::sleep(Duration::from_millis(10));
    }
}
fn records(dir: &std::path::Path) -> usize {
    std::fs::read_dir(dir.join("records"))
        .map(|d| {
            d.flatten()
                .filter(|e| e.path().extension().is_some_and(|x| x == "json"))
                .count()
        })
        .unwrap_or(0)
}

/// A clean stop with the camera powered by the host powers it off; then a
/// plug switched on by hand is not cut at the next start, and the state
/// says so.
#[test]
fn a_clean_stop_powers_the_camera_off_and_a_later_hand_on_is_not_cut() {
    let dir = tempfile::tempdir().unwrap();
    let plugs = Plugs::start();
    let run = host_run(dir.path(), &plugs);
    run.bench.run(Action::PowerPlan(true));
    let s = run.bench.run(Action::Power {
        device: Outlet::Camera,
        on: true,
    });
    assert_eq!(s.phase, Phase::Ready, "{}", s.message);
    assert!(plugs.is_on(CAMERA_IP) && s.camera_engaged);
    plugs.clear();
    let words = run.bench.worker.clean_stop();
    assert!(words.starts_with("the camera was powered off"), "{words}");
    assert_eq!(switched(&plugs, CAMERA_IP), ["off"], "off at the stop");
    assert!(run.gone.load(Ordering::SeqCst), "in standby first");
    assert_eq!(records(dir.path()), 0, "the record released");
    drop(run);
    // By hand, while the host is down.
    plugs.rig.set(Outlet::Camera, true).unwrap();
    plugs.clear();
    let run = host_run(dir.path(), &plugs);
    let s = run.bench.worker.snapshot();
    assert!(s.manage_power, "restored");
    assert!(plugs.is_on(CAMERA_IP), "{:?}", plugs.requests());
    assert!(switched(&plugs, CAMERA_IP).is_empty());
    assert_eq!(s.message, crate::worker::PLUG_ON_BY_HAND);
    assert!(run.holds.power_guarded());
}

/// An unclean end (the host died) with the camera powered by the host: the
/// next start cuts it. Control: a host that died having powered nothing
/// leaves a plug switched on by hand alone.
#[test]
fn an_unclean_death_then_a_start_cuts_only_what_the_host_powered() {
    let dir = tempfile::tempdir().unwrap();
    let plugs = Plugs::start();
    let run = host_run(dir.path(), &plugs);
    run.bench.run(Action::PowerPlan(true));
    run.bench.run(Action::Power {
        device: Outlet::Camera,
        on: true,
    });
    die(run); // no clean stop
    plugs.clear();
    let run = host_run(dir.path(), &plugs);
    assert_eq!(switched(&plugs, CAMERA_IP), ["off"], "cut at the start");
    assert!(run.holds.power_at_start().is_some());
    drop(run);
    // Control: the host powered nothing, the plug is on by hand.
    let dir = tempfile::tempdir().unwrap();
    let plugs = Plugs::start();
    let run = host_run(dir.path(), &plugs);
    run.bench.run(Action::PowerPlan(true));
    die(run);
    plugs.rig.set(Outlet::Camera, true).unwrap();
    plugs.clear();
    let run = host_run(dir.path(), &plugs);
    assert!(plugs.is_on(CAMERA_IP));
    assert!(switched(&plugs, CAMERA_IP).is_empty());
    assert_eq!(
        run.bench.worker.snapshot().message,
        crate::worker::PLUG_ON_BY_HAND
    );
}

/// Review note d0878d38d: a camera opened by Reconnect (Recover) must mark
/// the host answerable for it, in the record too. The case: the camera
/// stops answering and the host cuts it (no longer answerable); the owner
/// switches its plug on again by hand; Reconnect opens it through its own
/// factory call (the plug reads on, so no power-on); the host dies and
/// restarts before the timer's pass. The start must cut it.
#[test]
fn a_camera_opened_by_reconnect_is_cut_after_a_death() {
    let dir = tempfile::tempdir().unwrap();
    let plugs = Plugs::start();
    plugs.rig.set(Outlet::Camera, true).unwrap();
    let run = host_run(dir.path(), &plugs);
    run.bench.run(Action::PowerPlan(true));
    run.bench.connect();
    run.bench.silent.store(true, Ordering::SeqCst);
    run.bench.until("the host's cut", |s| {
        s.not_answering == Some(NotAnswering::PowerCut) && !s.command_pending
    });
    assert!(!plugs.is_on(CAMERA_IP));
    assert!(!run.bench.worker.snapshot().camera_engaged);
    // By hand: the plug on again, the camera answering.
    plugs.rig.set(Outlet::Camera, true).unwrap();
    run.bench.silent.store(false, Ordering::SeqCst);
    plugs.clear();
    let s = run.bench.run(Action::Recover {
        acknowledge_uncertain: false,
    });
    assert_eq!(s.phase, Phase::Ready, "{}", s.message);
    assert!(
        switched(&plugs, CAMERA_IP).is_empty(),
        "opened, not powered"
    );
    assert!(s.camera_engaged);
    drop(s); // a snapshot holds the holds too
    die(run);
    plugs.clear();
    let _restarted = host_run(dir.path(), &plugs);
    assert_eq!(
        switched(&plugs, CAMERA_IP),
        ["off"],
        "the camera Reconnect opened is cut at the start"
    );
}

/// The rig, 2026-12-11: after a start that found the plug on by hand, the
/// line stayed after the plug was switched off at the plug. The state
/// follows the plug: the line goes when the plug reads off, when managed
/// power is switched off, and when the host itself powers the camera.
#[test]
fn the_by_hand_line_follows_the_plug() {
    let by_hand = |s: &Snapshot| s.message == crate::worker::PLUG_ON_BY_HAND;
    // A run that leaves managed power on and the record released.
    let setup = |dir: &std::path::Path, plugs: &Plugs| {
        let run = host_run(dir, plugs);
        run.bench.run(Action::PowerPlan(true));
        run.bench.worker.clean_stop();
        drop(run);
        plugs.rig.set(Outlet::Camera, true).unwrap();
        let run = host_run(dir, plugs);
        assert!(by_hand(&run.bench.worker.snapshot()));
        run
    };
    // The plug switched off at the plug.
    let dir = tempfile::tempdir().unwrap();
    let plugs = Plugs::start();
    let run = setup(dir.path(), &plugs);
    plugs.rig.set(Outlet::Camera, false).unwrap();
    run.bench.until("the line cleared", |s| !by_hand(s));
    drop(run);
    // Managed power switched off.
    let dir = tempfile::tempdir().unwrap();
    let plugs = Plugs::start();
    let run = setup(dir.path(), &plugs);
    let s = run.bench.run(Action::PowerPlan(false));
    assert!(!by_hand(&s), "{}", s.message);
    thread::sleep(Duration::from_millis(400));
    assert!(!by_hand(&run.bench.worker.snapshot()));
    drop(run);
    // The host powers the camera (Power on: off first, then on).
    let dir = tempfile::tempdir().unwrap();
    let plugs = Plugs::start();
    let run = setup(dir.path(), &plugs);
    let s = run.bench.run(Action::Power {
        device: Outlet::Camera,
        on: true,
    });
    assert!(!by_hand(&s), "{}", s.message);
}
