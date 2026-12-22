//! Review of qf-plugretry: the run's end on the BASE commit 343247a60, on the base's own loopback
//! fixture. A child module of `worker` in a scratch copy of the base (`review_base_worker_tests`).
//! The camera's plug does not answer at the run's end, then answers again. The owner's rule asks
//! that the camera is not left on.
use super::*;
use crate::power::fixture::{CAMERA_IP, LIGHT_IP, Plugs};
use std::sync::atomic::AtomicBool;

struct Cam {
    demo: Demo,
    usb_gone: Arc<AtomicBool>,
}
impl Camera for Cam {
    fn identity(&self) -> Value {
        let mut v = self.demo.identity();
        v["hello"] = json!({"power_off_protocol": 1});
        v
    }
    fn status(&mut self) -> Result<Value> {
        self.demo.status()
    }
    fn configure(&mut self) -> Result<()> {
        Ok(())
    }
    fn focus(&mut self, target: u16, settle_ms: u32) -> Result<Value> {
        self.demo.focus(target, settle_ms)
    }
    fn capture(&mut self, timeout_s: u32) -> Result<Value> {
        self.demo.capture(timeout_s)
    }
    fn preview(&mut self) -> Result<Preview> {
        self.demo.preview()
    }
    fn magnify(&mut self, _: u32, _: u16, _: u16) -> Result<()> {
        Ok(())
    }
    fn disconnect(&mut self) -> Result<Value> {
        self.demo.disconnect()
    }
    fn standby(&mut self) -> Result<()> {
        self.usb_gone.store(true, Ordering::SeqCst);
        Ok(())
    }
    fn release_after_cut(&mut self, _: Duration) -> bool {
        false
    }
}

fn wait_idle(worker: &Worker) -> Snapshot {
    let end = Instant::now() + Duration::from_secs(60);
    loop {
        let s = worker.snapshot();
        if !s.command_pending {
            return s;
        }
        assert!(Instant::now() < end, "the command never ended");
        thread::sleep(Duration::from_millis(5));
    }
}

#[test]
fn review_base_one_miss_at_the_runs_end_leaves_the_camera_on() {
    let plugs = Arc::new(Plugs::start());
    plugs.rig.set(Outlet::Camera, true).unwrap();
    let gone = plugs.usb_gone.clone();
    let worker = Worker::with_power(
        Box::new(move || {
            Ok(Box::new(Cam {
                demo: Demo {
                    delay_ms: 0,
                    ..Demo::default()
                },
                usb_gone: gone.clone(),
            }))
        }),
        Some(plugs.rig.clone()),
    );
    worker.state.lock().unwrap().manage_power = true;
    worker.send(worker.snapshot().revision, Action::Connect).unwrap();
    assert_eq!(wait_idle(&worker).phase, Phase::Ready);
    let temp = tempfile::tempdir().unwrap();
    // The camera's plug does not answer from now on (the base fixture's 502).
    plugs.camera_unreachable.store(true, Ordering::SeqCst);
    plugs.clear();
    worker
        .send(
            worker.snapshot().revision,
            Action::Capture {
                plan: Plan {
                    start: 60600,
                    end: 60603,
                    ..Plan::default()
                },
                root: temp.path().into(),
                positions: None,
                keep_power_on: false,
                kind: PositionsKind::Positions,
                shutters: None,
            },
        )
        .unwrap();
    let s = wait_idle(&worker);
    println!("REVIEW base run's end: message {:?}; power_error {:?}", s.message, s.power_error);
    let camera_requests = plugs
        .requests()
        .iter()
        .filter(|r| r.contains(&CAMERA_IP.to_string()))
        .count();
    // The plug answers again; the base has nothing left to try.
    plugs.camera_unreachable.store(false, Ordering::SeqCst);
    plugs.clear();
    thread::sleep(Duration::from_secs(5));
    let later: Vec<String> = plugs
        .requests()
        .into_iter()
        .filter(|r| r.starts_with("Switch.Set"))
        .collect();
    println!(
        "REVIEW base: camera requests at the end {camera_requests}; light off {}; camera plug on {}; \
         switch requests in the 5 s after the plug answered again {later:?}",
        !plugs.is_on(LIGHT_IP),
        plugs.is_on(CAMERA_IP)
    );
    assert!(!plugs.is_on(CAMERA_IP), "the base left the camera on with no further try");
}
