//! Second delta review of lane qf-plugretry (head bc05f10e0): the review's own
//! whole-run tests. Loopback stand-ins only. They need `review3.patch.py`,
//! which puts a gate in front of the stand-in PC (`pc-fixture.rs`), so that it
//! can refuse or drop connections, and lets it store RAWs as the archive does.
use super::pcread_tests::{Rig, scaled};
use super::*;
use crate::{
    power::fixture::{Answer, CAMERA_IP, LIGHT_IP},
    transfer::fixture::{Does, GATE_PASS, GATE_REFUSE, GATE_RESET},
};

const LEFT: Duration = Duration::from_secs(2);

fn rig(left: Duration) -> Rig {
    let rig = Rig::new();
    rig.worker.state.lock().unwrap().camera_off_after = left;
    rig
}
fn pc_gone(rig: &Rig) -> Snapshot {
    rig.at(2, 2, |pc| pc.script(|_, _| Does::Lost));
    let s = rig.run(rig.stack(6));
    assert_eq!(s.phase, Phase::Fault, "{}", s.message);
    assert!(s.connected && !s.exposure_uncertain && rig.plugs.is_on(CAMERA_IP));
    assert!(rig.in_memory() > 0, "a control");
    s
}
/// The camera went to standby and its plug then fell silent, so its cut is
/// owed: at a completed run's end, or (`button`) by "Shut down camera" on a
/// healthy camera.
fn cut_owed(rig: &Rig, button: bool) -> Snapshot {
    rig.plugs.script(|method, light| {
        if !light && method == "Switch.Set" {
            Answer::Lost
        } else {
            Answer::Normal
        }
    });
    let s = rig.run(if button {
        Action::Power {
            device: Outlet::Camera,
            on: false,
        }
    } else {
        rig.stack(2)
    });
    println!(
        "REVIEW3 owed (button {button}): phase {:?} failure {:?}",
        s.phase, s.failure
    );
    assert!(!s.connected && s.standby_kept, "a control");
    assert!(s.owed_off[Outlet::Camera as usize].is_some());
    assert!(rig.plugs.is_on(CAMERA_IP));
    s
}
fn off_within(rig: &Rig, limit: Duration) -> bool {
    let end = Instant::now() + limit;
    while Instant::now() < end {
        if !rig.plugs.is_on(CAMERA_IP) {
            return true;
        }
        thread::sleep(Duration::from_millis(10));
    }
    false
}
fn said(rig: &Rig, what: &str) {
    let s = rig.worker.snapshot();
    println!(
        "REVIEW3 {what}: phase {:?}; connected {}; engaged {}; owed {}; timer {}; failure {:?}; power {:?}; message {:?}",
        s.phase,
        s.connected,
        s.camera_engaged,
        s.owed_off[Outlet::Camera as usize].is_some(),
        s.camera_off.is_some(),
        s.failure,
        s.power_error,
        s.message
    );
}

/// (a) The camera in standby, its cut owed; it comes back on USB by itself;
/// the plug answers. The camera must not stay on with nothing deciding.
fn wakes(button: bool) {
    let rig = rig(LEFT);
    cut_owed(&rig, button);
    rig.plugs.usb_gone.store(false, Ordering::SeqCst);
    rig.until("the standby over", |s| !s.standby_kept);
    // Past the 90 s for which a standby counts anyway.
    rig.worker.state.lock().unwrap().standby_at =
        Instant::now().checked_sub(Duration::from_secs(300));
    rig.plugs.heal();
    rig.until("the debt over", |s| {
        s.owed_off[Outlet::Camera as usize].is_none()
    });
    let off = off_within(&rig, LEFT * 4);
    said(&rig, "woken");
    assert!(off, "the camera is on, with no debt and no timer");
}
#[test]
fn review3_a_camera_that_wakes_after_a_run_is_not_left_on() {
    wakes(false);
}
#[test]
fn review3_a_camera_that_wakes_after_the_button_is_not_left_on() {
    wakes(true);
}

/// (a) The camera stays in standby; the plug answers the owed cut but does
/// not switch, once, then works again.
fn no_effect_once(button: bool) {
    let rig = rig(LEFT);
    cut_owed(&rig, button);
    rig.plugs.script(|method, light| {
        if !light && method == "Switch.Set" {
            Answer::NoEffect
        } else {
            Answer::Normal
        }
    });
    rig.until("the refusal", |s| {
        s.owed_off[Outlet::Camera as usize].is_none()
    });
    rig.plugs.heal();
    let off = off_within(&rig, LEFT * 4);
    said(&rig, "refused once");
    assert!(off, "the camera is on, with no debt and no timer");
}
#[test]
fn review3_a_plug_that_refuses_an_owed_cut_after_a_run_is_asked_again() {
    no_effect_once(false);
}
#[test]
fn review3_a_plug_that_refuses_an_owed_cut_after_the_button_is_asked_again() {
    no_effect_once(true);
}

/// (a) A healthy camera left on by Disconnect (allowed today, no time); then a
/// command that has nothing to do with the camera is refused. Is the camera
/// cut for that? Recorded, not judged.
#[test]
fn review3_an_unrelated_failure_after_a_healthy_disconnect() {
    let rig = rig(LEFT);
    rig.run(Action::Disconnect);
    assert!(rig.plugs.is_on(CAMERA_IP), "a control");
    thread::sleep(LEFT * 2);
    let before = rig.plugs.is_on(CAMERA_IP);
    rig.run(Action::Export {
        folder: rig.temp.path().join("nothing-here"),
    });
    let off = off_within(&rig, LEFT * 3);
    println!("REVIEW3 healthy disconnect: on before {before}; after an unrelated failure off {off}");
    said(&rig, "unrelated failure");
}

/// (a) A fault with the PC gone and RAWs held; the page says the camera goes
/// off by itself. Somebody presses Disconnect. Is the camera still switched
/// off, and does anything still say that RAWs are on the Pi?
#[test]
fn review3_a_disconnect_after_a_fault_does_not_leave_the_camera_on() {
    let rig = rig(LEFT);
    pc_gone(&rig);
    rig.until("the time given", |s| s.camera_off.is_some());
    let held = rig.in_memory();
    rig.run(Action::Disconnect);
    let off = off_within(&rig, LEFT * 4);
    said(&rig, "disconnected after a fault");
    println!(
        "REVIEW3 disconnected after a fault: {held} RAWs held before, {} now; storage {}",
        rig.in_memory(),
        rig.report.lock().unwrap()
    );
    assert!(off, "the camera is on, with no timer and no words about it");
}

/// (f) The same, the words only: RAWs are on the Pi, so the state must say
/// not to switch it off.
#[test]
fn review3_held_raws_are_said_after_a_disconnect() {
    let rig = rig(Duration::from_secs(60));
    pc_gone(&rig);
    let s = rig.run(Action::Disconnect);
    assert!(rig.in_memory() > 0, "a control");
    let report = rig.report.lock().unwrap().clone();
    let Rig {
        worker,
        temp,
        plugs: _plugs,
        pc: _pc,
        report: shared,
        ..
    } = rig;
    let mut session = crate::session::Session::new(
        Arc::new(worker),
        Arc::new(Mutex::new(crate::session::Controls::new(
            temp.path().into(),
        ))),
        false,
    );
    session.transfer = Some(shared);
    let state = session.state();
    println!(
        "REVIEW3 words after a disconnect: message {:?}; failure {}; power error {}; storage state {} message {}",
        s.message, state["failure"], state["power"]["error"], state["storage"]["state"], report["message"]
    );
    let shown = [
        &state["message"],
        &state["failure"]["message"],
        &state["power"]["error"],
        &state["storage"]["message"],
    ]
    .iter()
    .filter_map(|v| v.as_str())
    .collect::<Vec<_>>()
    .join(" | ");
    assert!(
        shown.contains("do not switch the Pi off") || shown.contains("Keep the Pi powered"),
        "{shown}"
    );
}

/// (f) A disconnect gave an owed cut up; Connect takes the camera back. What
/// does the page still say about the power?
#[test]
fn review3_words_after_a_given_up_cut_and_a_connect() {
    let rig = rig(LEFT);
    // The plug is silent from the run's end on: read, so no standby either.
    rig.at(2, 4, |_| {});
    let plugs_silent = |method: &str, light: bool| {
        let _ = method;
        if light { Answer::Normal } else { Answer::Lost }
    };
    rig.plugs.script(plugs_silent);
    let s = rig.run(rig.stack(2));
    assert!(s.connected && s.owed_off[Outlet::Camera as usize].is_some(), "{}", s.message);
    let s = rig.run(Action::Disconnect);
    println!("REVIEW3 given up: {:?} / {:?}", s.message, s.power_error);
    rig.plugs.heal();
    let s = rig.run(Action::Connect);
    println!("REVIEW3 connected again: {:?} / {:?}", s.message, s.power_error);
    assert_eq!(s.phase, Phase::Ready);
    assert_eq!(s.power_error, None, "connected, and the page says the camera is left on");
}

/// (a) A Reconnect sent just as the time runs out: whichever comes first,
/// the end is one of two clean states.
#[test]
fn review3_a_reconnect_at_the_moment_the_time_runs_out() {
    let left = Duration::from_millis(400);
    let mut ends = [0, 0];
    for i in 0..24u64 {
        let rig = rig(left);
        *rig.during.lock().unwrap() = Box::new(|p, m| {
            ensure!((p, m) != (1, 3), "Capture group incomplete or timed out");
            Ok(())
        });
        // The floor is the plan's 5 s; here it is not what is looked at.
        let s = rig.run(rig.stack(2));
        assert_eq!(s.phase, Phase::Fault);
        let at = {
            rig.worker.state.lock().unwrap().capture_timeout_s = 0;
            rig.worker.state.lock().unwrap().camera_off = None;
            rig.until("the time given", |s| s.camera_off.is_some())
                .camera_off
                .unwrap()
                .at
        };
        let aim = at + Duration::from_millis(i * 20) - Duration::from_millis(60);
        thread::sleep(aim.saturating_duration_since(Instant::now()));
        *rig.during.lock().unwrap() = Box::new(|_, _| Ok(()));
        // As a client does: again, if the state moved on under it.
        let end = Instant::now() + Duration::from_secs(10);
        while rig
            .worker
            .send(
                rig.worker.snapshot().revision,
                Action::Recover {
                    acknowledge_uncertain: true,
                },
            )
            .is_err()
        {
            assert!(Instant::now() < end);
            thread::sleep(Duration::from_millis(2));
        }
        let s = rig.until("the command", |s| !s.command_pending);
        assert_eq!(s.phase, Phase::Ready, "{i}: {}", s.message);
        thread::sleep(left * 3);
        let s = rig.worker.snapshot();
        assert!(
            s.connected && rig.plugs.is_on(CAMERA_IP) && s.failure.is_none(),
            "{i}: connected {} plug {} failure {:?}",
            s.connected,
            rig.plugs.is_on(CAMERA_IP),
            s.failure
        );
        ends[usize::from(!rig.standbys.lock().unwrap().is_empty())] += 1;
    }
    println!("REVIEW3 race: reconnected first {}, switched off first {}", ends[0], ends[1]);
}

/// (a) A clean stop of the host while the time runs: camera and lamp off,
/// the RAWs kept, the PC still away.
#[test]
fn review3_a_clean_stop_while_the_time_runs() {
    let one = rig(Duration::from_secs(60));
    pc_gone(&one);
    one.until("the time given", |s| s.camera_off.is_some());
    let held = one.in_memory();
    let from = Instant::now();
    let words = one.worker.clean_stop();
    println!("REVIEW3 clean stop: {:?}: {words}", from.elapsed());
    assert!(!one.plugs.is_on(LIGHT_IP));
    assert!(
        !one.plugs.is_on(CAMERA_IP)
            || words.contains("watchdog") && one.worker.snapshot().camera_engaged,
        "on, and the record is gone: {words}"
    );
    assert_eq!(one.in_memory(), held);

    // After a group that did not finish, with the lamp still kept for it.
    let two = rig(Duration::from_secs(60));
    *two.during.lock().unwrap() = Box::new(|p, m| {
        ensure!((p, m) != (2, 3), "Capture group incomplete or timed out");
        Ok(())
    });
    two.run(two.stack(4));
    assert!(two.plugs.is_on(LIGHT_IP));
    let words = two.worker.clean_stop();
    println!("REVIEW3 clean stop after a failed group: {words}");
    println!(
        "REVIEW3 clean stop after a failed group: camera on {}, light on {}, engaged {}",
        two.plugs.is_on(CAMERA_IP),
        two.plugs.is_on(LIGHT_IP),
        two.worker.snapshot().camera_engaged
    );
}

/// (a) The button straight after a group that did not finish, on a camera
/// that reports idle (as a body that does not report a single exposure
/// would): is the capture timeout honoured? Recorded, not judged.
#[test]
fn review3_the_button_does_not_wait_for_the_capture_timeout() {
    let rig = rig(Duration::from_secs(60));
    *rig.during.lock().unwrap() = Box::new(|p, m| {
        ensure!((p, m) != (2, 3), "Capture group incomplete or timed out");
        Ok(())
    });
    rig.run(rig.stack(4));
    let from = Instant::now();
    rig.run(Action::Power {
        device: Outlet::Camera,
        on: false,
    });
    println!(
        "REVIEW3 button after a failed group: plug on {} after {:?}, {:?}",
        rig.plugs.is_on(CAMERA_IP),
        from.elapsed(),
        rig.standbys.lock().unwrap()
    );
}

/// (d) The PC refuses connections (its port is closed) or accepts and drops
/// them, from inside a group, for a minute at the host's scale.
fn away(gate: u8, restart: bool) {
    let rig = Rig::new();
    rig.at(2, 2, move |pc| {
        pc.gate(gate);
    });
    let pc = rig.pc.clone();
    let back = thread::spawn(move || {
        while pc.gated() == GATE_PASS {
            thread::sleep(Duration::from_millis(5));
        }
        thread::sleep(scaled(60.0));
        if restart {
            pc.restart();
        }
        pc.gate(GATE_PASS);
    });
    let from = Instant::now();
    let s = rig.run(rig.stack(5));
    back.join().unwrap();
    println!(
        "REVIEW3 gate {gate} restart {restart}: {:?} in {:?}; absences {:?}; longest in a group {:?}",
        s.phase,
        from.elapsed(),
        rig.absences(),
        rig.longest_inside_a_group()
    );
    assert_eq!(s.phase, Phase::Complete, "{}", s.message);
    assert!(!rig.absences().is_empty(), "a control");
    assert_eq!(rig.taken(), 20);
    rig.whole_on_pc(5);
    rig.both_off();
}
#[test]
fn review3_a_pc_that_refuses_connections_is_waited_for() {
    away(GATE_REFUSE, false);
}
#[test]
fn review3_a_pc_that_drops_connections_is_waited_for() {
    away(GATE_RESET, false);
}
/// As a PC that restarts: the port closed, then a new receiver on the same
/// folder and settings.
#[test]
fn review3_a_pc_that_restarts_is_waited_for() {
    away(GATE_REFUSE, true);
}
/// Refused for good: the run ends at the limit, no sooner and no later, the
/// lamp is off, the camera goes off at its time, the RAWs are kept, and the
/// next Reconnect delivers them.
#[test]
fn review3_a_pc_that_refuses_for_good_ends_the_run_at_the_limit() {
    let rig = rig(LEFT);
    let gone = Arc::new(Mutex::new(None));
    let mark = gone.clone();
    rig.at(2, 2, move |pc| {
        *mark.lock().unwrap() = Some(Instant::now());
        pc.gate(GATE_REFUSE);
    });
    let s = rig.run(rig.stack(6));
    let waited = gone.lock().unwrap().unwrap().elapsed();
    println!("REVIEW3 refused for good: {:?} after {waited:?}: {}", s.phase, s.message);
    assert_eq!(s.phase, Phase::Fault);
    assert!(waited > scaled(171.0) && waited < scaled(180.0) + Duration::from_secs(5));
    assert!(!rig.plugs.is_on(LIGHT_IP));
    let held = rig.in_memory();
    assert!(held > 0);
    assert!(off_within(&rig, LEFT * 5), "the camera");
    assert_eq!(rig.in_memory(), held);
    rig.pc.gate(GATE_PASS);
    let s = rig.run(Action::Recover {
        acknowledge_uncertain: false,
    });
    assert_eq!(s.phase, Phase::Ready, "{}", s.message);
    rig.whole_on_pc(rig.taken() / 4);
}

/// (d) A PC that is there for a second in every ten (20 s of every 200 at the
/// host's scale), with no absence as long as the limit: how long does a run
/// of eight planes hold the lamp on? Recorded.
#[test]
fn review3_a_pc_that_comes_and_goes_has_no_bound_in_sum() {
    let rig = Rig::new();
    rig.at(1, 1, |pc| {
        let from = Instant::now();
        pc.script(move |_, _| {
            if from.elapsed().as_secs_f64() % 9.0 < 8.0 {
                Does::Lost
            } else {
                Does::Answers
            }
        });
    });
    let from = Instant::now();
    let s = rig.run(rig.stack(16));
    let sum: f64 = rig.absences().iter().sum();
    println!(
        "REVIEW3 comes and goes: {:?} after {:?} ({:.0} s at the host's scale), {} planes, absences {:?}, in sum {:.0} s at the host's scale",
        s.phase,
        from.elapsed(),
        from.elapsed().as_secs_f64() * 20.0,
        s.completed,
        rig.absences(),
        sum * 20.0
    );
    assert!(!rig.plugs.is_on(LIGHT_IP));
}

/// (f) The camera is off, cut by the time after its owed cut was refused.
/// The page's power line must not still say that it was not switched off.
#[test]
fn review3_no_stale_power_words_once_the_camera_is_off() {
    let rig = rig(LEFT);
    cut_owed(&rig, false);
    rig.plugs.usb_gone.store(false, Ordering::SeqCst);
    rig.until("the standby over", |s| !s.standby_kept);
    rig.worker.state.lock().unwrap().standby_at =
        Instant::now().checked_sub(Duration::from_secs(300));
    rig.plugs.heal();
    assert!(off_within(&rig, LEFT * 5), "a control");
    let s = rig.until("the end", |s| !s.camera_engaged);
    assert!(
        !s.power_error
            .as_deref()
            .is_some_and(|w| w.contains("was not switched off")),
        "off, and the page says: {:?}",
        s.power_error
    );
}

/// (f) A completed run whose camera refused its own switch-off (busy), so no
/// failure stands: once the time has switched it off, the message must not
/// stay at "Switching the camera off...".
#[test]
fn review3_the_message_after_a_switch_off_without_a_failure() {
    let mut stuck = Vec::new();
    for stays_busy in [false, true] {
        let rig = rig(LEFT);
        rig.busy.store(true, Ordering::SeqCst);
        let s = rig.run(rig.stack(2));
        assert_eq!(s.phase, Phase::Complete, "{}", s.message);
        assert!(s.failure.is_none() && rig.plugs.is_on(CAMERA_IP), "a control");
        println!("REVIEW3 a refused run's end: {:?} / {:?}", s.message, s.power_error);
        rig.busy.store(stays_busy, Ordering::SeqCst);
        assert!(off_within(&rig, LEFT * 8), "a control");
        rig.until("the end", |s| !s.camera_engaged);
        thread::sleep(Duration::from_millis(500));
        said(&rig, if stays_busy { "off, stayed busy" } else { "off, was idle" });
        let s = rig.worker.snapshot();
        if s.message.contains("Switching the camera off") {
            stuck.push(stays_busy);
        }
    }
    assert!(stuck.is_empty(), "off, and still \"Switching the camera off\": busy {stuck:?}");
}

/// (c) N3, the camera's side: a camera cut is owed and the camera is still
/// connected; the next run uses the camera and is told to keep the power on.
/// The old debt must not switch it off afterwards.
#[test]
fn review3_a_run_that_uses_the_camera_takes_its_debt() {
    let rig = Rig::new();
    rig.worker.state.lock().unwrap().owed_off_every = Duration::from_secs(4);
    // Silent from the run's end on, before standby: the camera stays connected.
    rig.plugs
        .script(|_, light| if light { Answer::Normal } else { Answer::Lost });
    let s = rig.run(rig.stack(2));
    assert!(
        s.connected && s.owed_off[Outlet::Camera as usize].is_some(),
        "a control: {}",
        s.message
    );
    rig.plugs.heal();
    let Action::Capture {
        plan,
        root,
        positions,
        kind,
        shutters,
        ..
    } = rig.stack(2)
    else {
        unreachable!()
    };
    let s = rig.run(Action::Capture {
        plan,
        root,
        positions,
        keep_power_on: true,
        kind,
        shutters,
    });
    assert_eq!(s.phase, Phase::Complete, "{}", s.message);
    assert_eq!(rig.taken(), 16, "a control");
    assert!(s.owed_off[Outlet::Camera as usize].is_none(), "the debt stands");
    thread::sleep(Duration::from_secs(5));
    assert!(rig.plugs.is_on(CAMERA_IP), "an old debt cut a camera kept on");
}

/// (d) The PC goes at the last checks, some answered and some not: the planes
/// named unchecked are exactly those whose check never came, and the end
/// comes within the 60 s bound.
fn last_checks(gate: Option<u8>) {
    let rig = Rig::with(20, true);
    let answered: Arc<Mutex<Vec<String>>> = Arc::default();
    let told = answered.clone();
    let mut groups: Vec<String> = Vec::new();
    let mut raws = 0;
    let mut from = None;
    rig.pc.script(move |m, p| {
        raws += usize::from(m == "PUT" && p.ends_with(".ARW"));
        if let Some((_, group)) = p.split_once("/verdicts/") {
            let i = groups.iter().position(|g| g == group).unwrap_or_else(|| {
                groups.push(group.to_owned());
                groups.len() - 1
            });
            // Comes and goes at the end: one second in four.
            if gate.is_none() && raws >= 24 {
                let t: &mut Instant = from.get_or_insert_with(Instant::now);
                if t.elapsed().as_millis() % 1000 < 750 {
                    return Does::Lost;
                }
            }
            if i % 2 == 0 {
                let mut told = told.lock().unwrap();
                if !told.iter().any(|g| g == group) {
                    told.push(group.to_owned());
                }
                return Does::Says(
                    json!({"ok":true,"state":"checked","verdict":"pass","retake":false}),
                );
            }
            return Does::Says(json!({"ok":true,"state":"pending"}));
        }
        Does::Answers
    });
    rig.send(rig.stack(6));
    if let Some(gate) = gate {
        // The last RAWs are on the PC; only checks and the journal are left.
        let end = Instant::now() + Duration::from_secs(60);
        while rig.taken() < 24 || rig.in_memory() > 0 {
            assert!(Instant::now() < end);
            thread::sleep(Duration::from_millis(2));
        }
        rig.pc.gate(gate);
    }
    let from = Instant::now();
    let s = rig.until("the run", |s| !s.command_pending);
    let took = from.elapsed();
    let answered = answered.lock().unwrap().clone();
    let events = rig.journal();
    let mut unanswered: Vec<u64> = events
        .iter()
        .filter(|e| e["event"] == "capture_buffered")
        .enumerate()
        .filter(|(_, e)| {
            let data = e["data"].to_string();
            !answered.iter().any(|g| data.contains(&format!("\"{g}\"")))
        })
        .map(|(i, _)| i as u64 + 1)
        .collect();
    unanswered.sort_unstable();
    println!(
        "REVIEW3 last checks (gate {gate:?}): {:?} {took:?} after the last RAW ({:.0} s at the host's scale); never answered {unanswered:?}; {}",
        s.phase,
        took.as_secs_f64() * 20.0,
        s.message
    );
    assert_eq!(s.phase, Phase::Complete, "{}", s.message);
    assert!(!unanswered.is_empty() && !answered.is_empty(), "a control");
    let list = unanswered
        .iter()
        .map(u64::to_string)
        .collect::<Vec<_>>()
        .join(", ");
    assert!(
        s.message.contains(&format!("(planes {list})")),
        "never answered: {list}; said: {}",
        s.message
    );
    rig.both_off();
}
#[test]
fn review3_last_checks_with_a_pc_that_refuses() {
    last_checks(Some(GATE_REFUSE));
}
#[test]
fn review3_last_checks_with_a_pc_that_comes_and_goes() {
    last_checks(None);
}

/// (a) A real bridge process that cannot open the camera again (it exits, as
/// the bridge does when the camera takes no session): what the worker asks
/// next decides whether the camera is cut at once.
#[cfg(windows)]
#[test]
fn review3_a_bridge_that_cannot_be_opened_again_reads_as_silent() {
    use crate::transfer::{PcCamera, fixture::Pc};
    let temp = tempfile::tempdir().unwrap();
    let bin = temp.path().join("bin");
    std::fs::create_dir_all(&bin).unwrap();
    std::fs::write(
        bin.join("bridge.cmd"),
        "@powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File \"%~dp0bridge.ps1\"\r\n",
    )
    .unwrap();
    std::fs::write(
        bin.join("bridge.ps1"),
        r#"$told = Join-Path $PSScriptRoot 'told.txt'
if (Test-Path $told) { exit 1 }
function Reply($line) { [Console]::Out.Write($line + "`n"); [Console]::Out.Flush() }
Add-Content $told 'open'
Reply '{"ok":true,"capture_protocol":2,"live_view_protocol":1,"host_pipeline_protocol":1,"group_stream_protocol":1,"pixel_shift_shots":4,"power_off_protocol":1}'
while ($null -ne ($line = [Console]::In.ReadLine())) {
    if ($line -eq 'quit') { Reply '{"ok":true,"restored":false}'; exit }
    else { Reply '{"ok":true,"set":{},"pixel_shift_shots":4}' }
}
"#,
    )
    .unwrap();
    let pc = Pc::start(temp.path());
    let mut camera = PcCamera::connect(&bin.join("bridge.cmd"), pc.config(temp.path()), Arc::default()).unwrap();
    camera.configure().unwrap();
    let refused = format!("{:#}", camera.standby_held(true).unwrap_err());
    let status = camera.status().map(|_| ()).map_err(|e| format!("{e:#}"));
    println!("REVIEW3 bridge not opened again: standby {refused:?}; then status {status:?}");
    assert!(status.is_err());
}

/// (e) States this host gives, written for the desktop's own parser
/// (`review3-desktop-state.rs`, main's `capture-host.rs`).
#[test]
fn review3_states_for_the_desktop() {
    let rig = rig(scaled(12_000.0));
    pc_gone(&rig);
    rig.until("the time given", |s| s.camera_off.is_some());
    let Rig {
        worker,
        report,
        temp,
        plugs: _plugs,
        pc: _pc,
        ..
    } = rig;
    let worker = Arc::new(worker);
    let mut session = crate::session::Session::new(
        worker.clone(),
        Arc::new(Mutex::new(crate::session::Controls::new(temp.path().into()))),
        false,
    );
    session.transfer = Some(report.clone());
    let mut check = |what: &str| {
        let state = session.state();
        let parsed = super::review3_desktop::HostState::parse(&state)
            .unwrap_or_else(|e| panic!("{what}: {e}"));
        println!(
            "REVIEW3 desktop reads {what}: failure {:?}; power error {:?}; storage {:?} {:?}",
            parsed.failure.as_ref().and_then(|f| f.message.as_deref()),
            parsed.power.as_ref().and_then(|p| p.error.as_deref()),
            parsed.storage.state,
            parsed.storage.pending_frames
        );
        (state, parsed)
    };
    let (state, parsed) = check("a fault with the time running");
    assert_eq!(
        parsed.failure.unwrap().message.as_deref(),
        state["failure"]["message"].as_str()
    );
    report.lock().unwrap()["state"] = json!("journal_unsent");
    {
        let mut v = worker.state.lock().unwrap();
        v.failure = None;
        v.camera_refused_off = true;
        v.phase = Phase::Complete;
    }
    let (state, parsed) = check("a refused switch-off without a failure");
    assert!(parsed.failure.is_none());
    assert_eq!(parsed.power.unwrap().error.as_deref(), state["power"]["error"].as_str());
}
