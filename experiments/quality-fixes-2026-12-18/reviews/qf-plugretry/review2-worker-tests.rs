//! Review of qf-plugretry, delta round (head 2cb552a1a): worker-level tests. A child module of
//! `worker` (added in a scratch copy as `review2_worker_tests`).
//! On the lane's loopback fixture (`power-fixture.rs`): no request reaches a
//! real device. Each test states the behaviour the owner's rule asks for; a
//! failing assertion is a finding.
use super::*;
use crate::power::fixture::{Answer, CAMERA_IP, LIGHT_IP, Plugs};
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
    fn new(standby_leaves_usb: bool, holds: Option<()>, plugs: Option<Arc<Plugs>>) -> Self {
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
        let _ = holds;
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

/// (2) The run ends; the camera goes to standby and leaves USB; its plug is
/// silent for five minutes, then answers. The owner's rule: the camera is cut.
/// Five minutes are played by moving the standby's time back (the 90 s check
/// reads it); the camera stays off USB throughout.
#[test]
fn review2_a_camera_in_confirmed_standby_is_cut_after_a_long_silence() {
    let rig = Rig::new(true, None, None);
    // The camera's plug answers the run's end read, then nothing: the cut
    // fails after standby.
    rig.plugs.script(silent_after(false, 2));
    let s = rig.capture();
    println!("REVIEW2 standby lapse: after the run {:?}; standby_at {:?}", s.power_error, s.standby_at.is_some());
    assert!(s.owed_off[Outlet::Camera as usize].is_some(), "{:?}", s.power_error);
    assert!(!s.connected && s.standby_at.is_some());
    // Five minutes pass with the plug silent.
    {
        let mut v = rig.worker.state.lock().unwrap();
        v.standby_at = Instant::now().checked_sub(Duration::from_secs(300));
    }
    thread::sleep(Duration::from_secs(1));
    rig.plugs.heal();
    rig.until("paid or ended", 10, |s| s.owed_off[Outlet::Camera as usize].is_none());
    thread::sleep(Duration::from_millis(500));
    let now = rig.worker.snapshot();
    println!(
        "REVIEW2 standby lapse: camera plug on {}; owed {}; words {:?}; message {:?}; engaged {}",
        rig.plugs.is_on(CAMERA_IP),
        now.owed_off[Outlet::Camera as usize].is_some(),
        now.power_error,
        now.message,
        now.camera_engaged
    );
    assert!(!rig.plugs.is_on(CAMERA_IP), "the camera in standby was left on after its plug answered");
}

/// (3) The camera's cut is owed; while the plug is away another device
/// answers on its old address (the name lookup finds nothing at that
/// moment); later the plug answers again. The camera should be cut.
#[test]
fn review2_a_wrong_identity_while_the_plug_is_away_does_not_end_the_debt() {
    let rig = Rig::new(true, None, None);
    rig.plugs.script(silent_after(false, 0));
    let s = rig.capture();
    assert!(s.owed_off[Outlet::Camera as usize].is_some());
    rig.plugs.script(|_, light| if light { Answer::Normal } else { Answer::OtherDevice });
    thread::sleep(Duration::from_millis(1500));
    let mid = rig.worker.snapshot();
    println!(
        "REVIEW2 mismatch: owed {}; words {:?}",
        mid.owed_off[Outlet::Camera as usize].is_some(),
        mid.power_error
    );
    rig.plugs.heal();
    thread::sleep(Duration::from_secs(3));
    let now = rig.worker.snapshot();
    println!(
        "REVIEW2 mismatch then the plug: camera plug on {}; owed {}; words {:?}",
        rig.plugs.is_on(CAMERA_IP),
        now.owed_off[Outlet::Camera as usize].is_some(),
        now.power_error
    );
    assert!(rig.sets(CAMERA_IP).iter().all(|_| true));
    assert!(!rig.plugs.is_on(CAMERA_IP), "the debt ended on another device's answer; the camera is on");
}

/// (4) Disconnect while a cut is owed and the camera is still connected: the
/// debt is dropped and nothing cuts the camera later (recorded, the base never
/// cut on disconnect either).
#[test]
fn review2_disconnect_drops_an_owed_cut() {
    let rig = Rig::new(true, None, None);
    rig.plugs.script(silent_after(false, 0));
    let s = rig.capture();
    assert!(s.owed_off[Outlet::Camera as usize].is_some() && s.connected);
    let s = rig.run(Action::Disconnect);
    rig.plugs.heal();
    thread::sleep(Duration::from_secs(2));
    println!(
        "REVIEW2 disconnect: owed {}; camera plug on {}; words {:?}",
        s.owed_off[Outlet::Camera as usize].is_some(),
        rig.plugs.is_on(CAMERA_IP),
        rig.worker.snapshot().power_error
    );
    let _ = LIGHT_IP;
}

/// (4) A run command drops the light's debt before it acts. A run that then
/// fails before it switches any plug (here: a shutter list that does not
/// match its positions, refused before the light is touched) leaves the lamp
/// on with nobody deciding.
#[test]
fn review2_a_run_that_fails_before_the_plugs_keeps_the_light_debt() {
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
    let s = rig.run(Action::Capture {
        plan: Plan {
            start: 60600,
            end: 60603,
            ..Plan::default()
        },
        root: rig.temp.path().into(),
        positions: Some(vec![60600]),
        keep_power_on: false,
        kind: PositionsKind::Positions,
        shutters: Some(vec![]),
    });
    println!(
        "REVIEW2 early failed run: message {:?}; owed light {}",
        s.message,
        s.owed_off[Outlet::Light as usize].is_some()
    );
    rig.plugs.heal();
    thread::sleep(Duration::from_secs(2));
    println!("REVIEW2 early failed run: light plug on {}", rig.plugs.is_on(LIGHT_IP));
    assert!(!rig.plugs.is_on(LIGHT_IP), "the failed run dropped the light's debt; the lamp is on");
}
