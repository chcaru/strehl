//! Review of qf-lightwarn, delta: the host's own code, served on 127.0.0.1 for a real desktop.
//!
//! Copied to `crates/strehl-capture/src/review-serve-tests.rs` in a source checkout of the host lane (bc05f10e0),
//! with `#[cfg(test)] #[path = "review-serve-tests.rs"] mod review_serve_tests;` at the end of `worker.rs`. Nothing of
//! the lane's own changes. The worker, session, web server, transfer code and plug code are the host's; the camera,
//! the PC (this crate's receiver) and the two plugs are the lane's own loopback stand-ins.
//!
//! `STREHL_REVIEW_SERVE=<folder>` with `port.txt` written there; commands are lines appended to `<folder>/do.txt`,
//! each answered by a line in `<folder>/done.txt`. Without the variable the test does nothing.
use super::pcread_tests::Rig;
use super::*;
use crate::{
    power::fixture::Answer,
    transfer::fixture::Does,
};
use std::io::Write;

/// The host's limits, this many times shorter (180 s of the PC's absence are 180 / N s).
const N: u32 = 6;

#[test]
fn review_serve_for_a_desktop() {
    let Some(at) = std::env::var_os("STREHL_REVIEW_SERVE").map(PathBuf::from) else {
        return;
    };
    let left: u64 = std::env::var("STREHL_REVIEW_LEFT_S").map_or(90, |v| v.parse().unwrap());
    let rig = Rig::with(N, false);
    {
        let mut v = rig.worker.state.lock().unwrap();
        v.camera_off_after = Duration::from_secs(left);
        // The host's own interval, in place of the fixture's 0.3 s.
        v.owed_off_every = OWED_OFF_EVERY;
    }
    let Rig { pc, plugs, worker, report, during, silent, busy, temp, .. } = rig;
    let (worker, root) = (Arc::new(worker), temp.path().to_owned());
    let mut session = crate::session::Session::new(
        worker.clone(),
        Arc::new(Mutex::new(crate::session::Controls::new(root.clone()))),
        false,
    );
    session.transfer = Some(report);
    let session = Arc::new(session);
    let serve = |port: u16| {
        crate::remote::WebServer::start_configured(
            session.clone(),
            format!("127.0.0.1:{port}").parse().unwrap(),
            Some("0".repeat(48)),
            None,
        )
        .unwrap()
    };
    let mut web = Some(serve(0));
    let port = web.as_ref().unwrap().port;
    std::fs::write(at.join("port.txt"), port.to_string()).unwrap();
    // The host's status thread (the fixture has none): one try of each plug every 4 s.
    let polled = plugs.rig.clone();
    thread::spawn(move || {
        loop {
            for device in [Outlet::Light, Outlet::Camera] {
                let _ = polled.read_with(device, crate::power::Retry::ONCE);
            }
            thread::sleep(Duration::from_secs(4));
        }
    });
    // One exposure takes the time given.
    let slow = Arc::new(std::sync::atomic::AtomicU64::new(150));
    let wait = slow.clone();
    *during.lock().unwrap() = Box::new(move |_, _| {
        thread::sleep(Duration::from_millis(wait.load(Ordering::SeqCst)));
        Ok(())
    });
    let send = |action: Action| {
        let revision = worker.snapshot().revision;
        worker.send(revision, action).map_or_else(|e| format!("refused: {e:#}"), |_| "sent".into())
    };
    let mut done = 0;
    let end = Instant::now() + Duration::from_secs(3600);
    while Instant::now() < end {
        thread::sleep(Duration::from_millis(50));
        let text = std::fs::read_to_string(at.join("do.txt")).unwrap_or_default();
        let whole = text.rfind('\n').map_or("", |i| &text[..i]);
        let lines: Vec<String> = whole.lines().skip(done).map(str::to_owned).collect();
        for line in lines {
            done += 1;
            let w: Vec<&str> = line.split_whitespace().collect();
            let said = match w[..] {
                ["quit"] => {
                    let mut f = std::fs::OpenOptions::new().create(true).append(true).open(at.join("done.txt")).unwrap();
                    writeln!(f, "{line} -> bye").unwrap();
                    return;
                }
                ["pc", "gone"] => {
                    pc.script(|_, _| Does::Lost);
                    "ok".into()
                }
                ["pc", "back"] => {
                    pc.script(|_, _| Does::Answers);
                    "ok".into()
                }
                ["pc", "slow"] => {
                    pc.script(|m, _| if m == "PUT" { Does::Slow(Duration::from_secs(2)) } else { Does::Answers });
                    "ok".into()
                }
                ["plug", which, "gone"] => {
                    let light = which == "light";
                    plugs.script(move |_, l| if l == light { Answer::Lost } else { Answer::Normal });
                    "ok".into()
                }
                ["plugs", "gone"] => {
                    plugs.script(|_, _| Answer::Lost);
                    "ok".into()
                }
                ["plug", which, "other"] => {
                    let light = which == "light";
                    plugs.script(move |_, l| if l == light { Answer::OtherDevice } else { Answer::Normal });
                    "ok".into()
                }
                ["plugs", "back"] => {
                    plugs.heal();
                    "ok".into()
                }
                ["camera", "silent"] => {
                    silent.store(true, Ordering::SeqCst);
                    "ok".into()
                }
                ["camera", "back"] => {
                    silent.store(false, Ordering::SeqCst);
                    "ok".into()
                }
                ["camera", "busy"] => {
                    busy.store(true, Ordering::SeqCst);
                    "ok".into()
                }
                ["exposure", ms] => {
                    slow.store(ms.parse().unwrap(), Ordering::SeqCst);
                    "ok".into()
                }
                ["group", "fails"] => {
                    *during.lock().unwrap() = Box::new(|_, m| {
                        ensure!(m != 3, "Capture group incomplete or timed out");
                        Ok(())
                    });
                    "ok".into()
                }
                ["web", "down"] => {
                    web = None;
                    "ok".into()
                }
                ["web", "up"] => {
                    web = Some(serve(port));
                    "ok".into()
                }
                ["connect"] => send(Action::Connect),
                ["disconnect"] => send(Action::Disconnect),
                ["recover"] => send(Action::Recover { acknowledge_uncertain: true }),
                ["off", "camera"] => send(Action::Power { device: Outlet::Camera, on: false }),
                ["off", "light"] => send(Action::Power { device: Outlet::Light, on: false }),
                ["stack", planes] => send(Action::Capture {
                    plan: Plan {
                        start: 60600,
                        end: 60600 + planes.parse::<u16>().unwrap() - 1,
                        step: 1,
                        capture_timeout_s: 20,
                        ..Plan::default()
                    },
                    root: root.join("runs"),
                    positions: None,
                    keep_power_on: false,
                    kind: PositionsKind::Positions,
                    shutters: None,
                }),
                _ => "unknown".into(),
            };
            let mut f =
                std::fs::OpenOptions::new().create(true).append(true).open(at.join("done.txt")).unwrap();
            writeln!(f, "{line} -> {said}").unwrap();
        }
        let _ = &web;
    }
}
