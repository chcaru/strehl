//! Review of qf-plugretry: worker-level tests. A child module of `worker`
//! (added in a scratch copy by `#[path = "review-worker-tests.rs"] mod review_worker_tests;`).
//! On the lane's loopback fixture (`power-fixture.rs`): no request reaches a
//! real device. Each test states the behaviour the owner's rule asks for; a
//! failing assertion is a finding.
use super::*;
use crate::hold::{Holds, HoldsConfig, PlugSwitch};
use crate::power::fixture::{Answer, CAMERA_ID, CAMERA_IP, LIGHT_ID, LIGHT_IP, Plugs};
use crate::hold::Plug;
use std::net::Ipv4Addr;
use std::sync::atomic::{AtomicBool, AtomicUsize};

/// The lane's test camera, with a switch for a standby that is acknowledged
/// but never leaves USB.
struct Cam {
    demo: Demo,
    silent: Arc<AtomicBool>,
    usb_gone: Arc<AtomicBool>,
    standby_leaves_usb: bool,
    standbys: Arc<AtomicUsize>,
}
impl Cam {
    fn answer(&self) -> Result<()> {
        ensure!(!self.silent.load(Ordering::SeqCst), "USB write failed: -7, 0 bytes");
        Ok(())
    }
}
impl Camera for Cam {
    fn identity(&self) -> Value {
        let mut v = self.demo.identity();
        v["hello"] = json!({"power_off_protocol": 1});
        v
    }
    fn status(&mut self) -> Result<Value> {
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
        self.standbys.fetch_add(1, Ordering::SeqCst);
        if self.standby_leaves_usb {
            self.usb_gone.store(true, Ordering::SeqCst);
        }
        Ok(())
    }
    fn release_after_cut(&mut self, _: Duration) -> bool {
        false
    }
}

struct Rig {
    plugs: Arc<Plugs>,
    worker: Worker,
    standbys: Arc<AtomicUsize>,
    temp: tempfile::TempDir,
}
impl Rig {
    fn new(standby_leaves_usb: bool, holds: Option<Arc<Holds>>, plugs: Option<Arc<Plugs>>) -> Self {
        let plugs = plugs.unwrap_or_else(|| Arc::new(Plugs::start()));
        plugs.rig.set(Outlet::Camera, true).unwrap();
        let silent = Arc::new(AtomicBool::new(false));
        let standbys = Arc::new(AtomicUsize::new(0));
        let (sl, gone, sb) = (silent.clone(), plugs.usb_gone.clone(), standbys.clone());
        let worker = Worker::with_power(
            Box::new(move || {
                Ok(Box::new(Cam {
                    demo: Demo {
                        delay_ms: 0,
                        ..Demo::default()
                    },
                    silent: sl.clone(),
                    usb_gone: gone.clone(),
                    standby_leaves_usb,
                    standbys: sb.clone(),
                }))
            }),
            Some(plugs.rig.clone()),
        );
        if let Some(h) = holds {
            worker.attach_holds(h);
        }
        worker.state.lock().unwrap().owed_off_every = Duration::from_millis(300);
        let rig = Self {
            plugs,
            worker,
            standbys,
            temp: tempfile::tempdir().unwrap(),
        };
        let s = rig.run(Action::PowerPlan(true));
        assert!(s.manage_power, "{:?}", s.power_error);
        let s = rig.run(Action::Connect);
        assert_eq!(s.phase, Phase::Ready, "{}", s.message);
        rig.plugs.clear();
        rig
    }
    fn until(&self, what: &str, secs: u64, predicate: impl Fn(&Snapshot) -> bool) -> Option<Snapshot> {
        let end = Instant::now() + Duration::from_secs(secs);
        loop {
            let s = self.worker.snapshot();
            if predicate(&s) {
                return Some(s);
            }
            if Instant::now() >= end {
                println!("REVIEW until({what}) timed out: {:?} {:?}", s.phase, s.power_error);
                return None;
            }
            thread::sleep(Duration::from_millis(5));
        }
    }
    fn run(&self, action: Action) -> Snapshot {
        let revision = self.worker.snapshot().revision;
        self.worker.send(revision, action).unwrap();
        self.until("the command", 60, |s| !s.command_pending).unwrap()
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
            keep_power_on: false,
            kind: PositionsKind::Positions,
            shutters: None,
        })
    }
    fn sets(&self, ip: Ipv4Addr) -> Vec<&'static str> {
        self.plugs
            .requests()
            .iter()
            .filter(|r| r.starts_with(&format!("Switch.Set {ip} ")))
            .map(|r| if r.ends_with("true}") { "on" } else { "off" })
            .collect()
    }
}
fn silent_after(light: bool, after: usize) -> impl FnMut(&str, bool) -> Answer + Send {
    let n = AtomicUsize::new(0);
    move |_, is_light| {
        if is_light == light && n.fetch_add(1, Ordering::SeqCst) >= after {
            Answer::Lost
        } else {
            Answer::Normal
        }
    }
}

/// (a) A clean stop with an owed light switch-off whose plug still does not
/// answer must still put the engaged camera in standby and cut it (the run's
/// end tries both plugs whatever the other did; the clean stop must too).
#[test]
fn review_a_clean_stop_cuts_the_camera_even_when_the_owed_light_fails() {
    let rig = Rig::new(true, None, None);
    rig.run(Action::Power {
        device: Outlet::Light,
        on: true,
    });
    rig.plugs.script(|_, light| if light { Answer::Lost } else { Answer::Normal });
    let s = rig.run(Action::Power {
        device: Outlet::Light,
        on: false,
    });
    assert!(s.owed_off[Outlet::Light as usize].is_some());
    assert!(s.camera_engaged && s.connected);
    let words = rig.worker.clean_stop();
    println!("REVIEW clean stop words: {words}");
    assert!(
        !rig.plugs.is_on(CAMERA_IP),
        "the clean stop left the engaged camera on: {words}; camera sets {:?}",
        rig.sets(CAMERA_IP)
    );
}

/// (a, j) An owed cut while the camera is still connected, whose plug then
/// answers "off" (switched off at the plug, or back from a power loss off):
/// the camera is off, so nothing is owed and nothing should say "still on".
#[test]
fn review_an_owed_cut_whose_plug_reads_off_is_settled() {
    let rig = Rig::new(true, None, None);
    rig.worker.state.lock().unwrap().owed_off_every = Duration::from_secs(2);
    rig.plugs.script(silent_after(false, 0));
    let s = rig.capture();
    assert!(s.owed_off[Outlet::Camera as usize].is_some() && s.connected);
    // The plug answers again, off (no request of the worker's).
    rig.plugs.heal();
    rig.plugs.rig.set(Outlet::Camera, false).unwrap();
    let settled = rig.until("settled", 8, |s| s.owed_off[Outlet::Camera as usize].is_none());
    let now = rig.worker.snapshot();
    println!("REVIEW owed-but-off words: {:?}", now.power_error);
    assert!(
        settled.is_some(),
        "still owed with the plug reading off: {:?}",
        now.power_error
    );
}

/// (a, b) The base never cuts a camera that answers until its standby is
/// confirmed (it has left USB). An owed cut must not either: here the
/// standby is acknowledged but the camera stays on USB.
#[test]
fn review_an_owed_cut_never_cuts_a_camera_whose_standby_is_unconfirmed() {
    let rig = Rig::new(false, None, None);
    rig.plugs.script(silent_after(false, 0));
    let s = rig.capture();
    assert!(s.owed_off[Outlet::Camera as usize].is_some() && s.connected);
    rig.plugs.heal();
    thread::sleep(Duration::from_secs(3));
    let now = rig.worker.snapshot();
    println!(
        "REVIEW unconfirmed standby: standbys {} camera sets {:?} owed {:?} words {:?}",
        rig.standbys.load(Ordering::SeqCst),
        rig.sets(CAMERA_IP),
        now.owed_off[Outlet::Camera as usize].is_some(),
        now.power_error
    );
    assert!(
        rig.sets(CAMERA_IP).is_empty(),
        "cut without a confirmed standby: {:?}",
        rig.sets(CAMERA_IP)
    );
}

/// (f) How long a command waits behind an owed switch-off's try. The lane
/// says at most one try (3 s + L at the host's wait). After a status read
/// clears the plug's "silent" mark, a try is a whole call.
#[test]
fn review_a_command_can_wait_a_whole_call_behind_an_owed_try() {
    let rig = Rig::new(true, None, None);
    rig.worker.state.lock().unwrap().owed_off_every = Duration::from_secs(60);
    rig.run(Action::Power {
        device: Outlet::Light,
        on: true,
    });
    rig.plugs.script(|_, light| if light { Answer::Lost } else { Answer::Normal });
    let s = rig.run(Action::Power {
        device: Outlet::Light,
        on: false,
    });
    assert!(s.owed_off[Outlet::Light as usize].is_some());
    // A status read answers (the mark goes), then the plug is silent again.
    rig.plugs.heal();
    rig.plugs.rig.read(Outlet::Light).unwrap();
    rig.plugs.rig.set(Outlet::Light, true).unwrap();
    rig.plugs.script(|_, light| if light { Answer::Lost } else { Answer::Normal });
    // The owed try is due now.
    {
        let mut v = rig.worker.state.lock().unwrap();
        let why = v.owed_off[Outlet::Light as usize].clone().unwrap().1;
        v.owed_off[Outlet::Light as usize] = Some((Instant::now(), why));
    }
    thread::sleep(Duration::from_millis(400));
    let t = Instant::now();
    rig.run(Action::ErrorCorrection {
        enabled: true,
        max_retakes: 1,
    });
    let waited = t.elapsed();
    println!(
        "REVIEW-TIMING a command behind an owed try (fixture: 1 s wait, 0.1 s between tries): {:.2} s",
        waited.as_secs_f64()
    );
    assert!(
        waited < Duration::from_millis(1600),
        "the command waited {waited:?}, more than one try"
    );
}

// ----- (a) a restart of the host -----

const LAN: &str = "10.42.17.0/24";
fn config(dir: &std::path::Path) -> HoldsConfig {
    HoldsConfig {
        settings: dir.join("holds.json"),
        state: dir.join("holds-state.json"),
        records: dir.join("records"),
        lan: Some(LAN.into()),
        watchdog: Vec::new(),
        retries: 5,
        retry_every: Duration::from_millis(60),
        desktop_fresh: Duration::from_secs(15),
        timer_checks: false,
        programs: PathBuf::from(crate::hold::HOLD_PROGRAMS_DIR),
    }
}
fn open(dir: &std::path::Path, plugs: &Plugs) -> Arc<Holds> {
    let switch = PlugSwitch::with_client(
        crate::lan::Lan::parse(LAN).unwrap(),
        reqwest::blocking::Client::builder()
            .proxy(reqwest::Proxy::all(&plugs.proxy).unwrap())
            .retry(reqwest::retry::never())
            .build()
            .unwrap(),
    );
    let holds = Holds::open_for_test_with(config(dir), switch);
    holds.manage_power_plugs(
        vec![
            Plug {
                id: CAMERA_ID.into(),
                ip: Some(CAMERA_IP),
            },
            Plug {
                id: LIGHT_ID.into(),
                ip: Some(LIGHT_IP),
            },
        ],
        LAN.into(),
    );
    Arc::new(holds)
}
/// The host dies. The record is held by the test (a holds object of its own,
/// opened before the worker), with the engaged flag the worker's
/// `set_engaged` writes; the worker and the record go without a clean stop
/// (the record's lock is released, the record stays). Attaching the holds to
/// the worker kept them alive after the worker was dropped (some clone), so
/// the record is mirrored instead.
fn die(rig: Rig, holds: Arc<Holds>) -> Arc<Plugs> {
    let engaged = rig.worker.snapshot().camera_engaged;
    holds.set_power_engaged(engaged);
    let plugs = rig.plugs.clone();
    drop(rig);
    let holds = Arc::try_unwrap(holds).ok().expect("the test's holds are its own");
    drop(holds);
    plugs
}
fn guard(holds: &Arc<Holds>) {
    holds.guard_power(true).unwrap();
    holds.set_power_engaged(true);
}

/// A restart with the camera's cut owed: the record is still engaged, so
/// the next start's sweep cuts the camera (and the light) once the plug
/// answers. The lane argued this; here it is run.
#[test]
fn review_a_restart_with_an_owed_camera_cut_cuts_the_camera() {
    let dir = tempfile::tempdir().unwrap();
    let plugs = Arc::new(Plugs::start());
    let holds = open(dir.path(), &plugs);
    guard(&holds);
    let rig = Rig::new(true, None, Some(plugs.clone()));
    rig.plugs.script(silent_after(false, 0));
    let s = rig.capture();
    assert!(s.owed_off[Outlet::Camera as usize].is_some());
    assert!(s.camera_engaged);
    let plugs = die(rig, holds);
    assert!(plugs.is_on(CAMERA_IP));
    plugs.heal();
    plugs.clear();
    let next = open(dir.path(), &plugs);
    println!("REVIEW restart (camera owed): start words {:?}", next.power_at_start());
    assert!(!plugs.is_on(CAMERA_IP), "the restart left the camera on");
}

/// A restart with only the light's switch-off owed (the camera was cut, so
/// the record says "not engaged"): the next start removes the record and
/// switches nothing. The light stays on with nothing left to retry. The
/// same holds at the base (no retry at all there).
#[test]
fn review_a_restart_with_an_owed_light_off_switches_the_light_off() {
    let dir = tempfile::tempdir().unwrap();
    let plugs = Arc::new(Plugs::start());
    let holds = open(dir.path(), &plugs);
    guard(&holds);
    let rig = Rig::new(true, None, Some(plugs.clone()));
    rig.plugs.script(silent_after(true, 6));
    let s = rig.capture();
    assert!(s.owed_off[Outlet::Light as usize].is_some());
    assert!(!s.camera_engaged && !rig.plugs.is_on(CAMERA_IP));
    let plugs = die(rig, holds);
    assert!(plugs.is_on(LIGHT_IP));
    plugs.heal();
    plugs.clear();
    let next = open(dir.path(), &plugs);
    println!(
        "REVIEW restart (light owed): start words {:?}; records left {:?}",
        next.power_at_start(),
        std::fs::read_dir(dir.path().join("records"))
            .map(|d| d.flatten().map(|e| e.file_name()).collect::<Vec<_>>())
            .unwrap_or_default()
    );
    assert!(!plugs.is_on(LIGHT_IP), "the restart left the light on with nothing owed");
}

/// (a, b) A camera-only command (a focus move) drops an owed light
/// switch-off: the light then stays on with nothing left to try, although
/// the move says nothing about the lamp.
#[test]
fn review_a_focus_move_does_not_drop_an_owed_light_off() {
    let rig = Rig::new(true, None, None);
    rig.run(Action::Power {
        device: Outlet::Light,
        on: true,
    });
    rig.plugs.script(|_, light| if light { Answer::Lost } else { Answer::Normal });
    let s = rig.run(Action::Power {
        device: Outlet::Light,
        on: false,
    });
    assert!(s.owed_off[Outlet::Light as usize].is_some());
    let s = rig.run(Action::Move {
        target: 60610,
        settle_ms: 0,
    });
    println!("REVIEW after a move: owed light {:?}", s.owed_off[Outlet::Light as usize].is_some());
    rig.plugs.heal();
    thread::sleep(Duration::from_secs(3));
    assert!(!rig.plugs.is_on(LIGHT_IP), "the move dropped the owed light switch-off");
}
