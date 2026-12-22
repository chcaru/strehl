//! Lane qf-lightwarn, powerwords: the host's standing messages on the real
//! station, painted from its fixtures (no host, plug or camera).
use super::super::{CaptureWorkspace, fixture};
use super::*;
use fixture::{CAMERA_MAY_BE_ON, FAULT_ADDED, FAULT_REASON, PC_WAIT};
use serde_json::json;

/// The light fixture's line in flight (`fixture::light_progress`).
const LIGHT: &str = "The light fell 10 % between planes 23 and 24. If it goes on, pause until the light \
    settles.";
const FALSE_COMFORT: [&str; 2] = ["On track", "Nothing needs you"];

fn station(name: &str) -> (tempfile::TempDir, CaptureWorkspace) {
    let dir = tempfile::tempdir().unwrap();
    let mut ws = CaptureWorkspace::new(Some(dir.path().join("capture.json")));
    ws.load_fixture(name).unwrap();
    (dir, ws)
}

/// Rewrites the fixture's host state.
fn with_state(ws: &mut CaptureWorkspace, change: impl FnOnce(&mut Value)) {
    let mut s = ws.connection.as_ref().unwrap().snapshot();
    let mut state = s.state.clone();
    change(&mut state);
    s.set_state(state);
    ws.connection = Some(crate::capture_client::Connection::fixture(s));
}

fn texts(out: &egui::FullOutput) -> Vec<String> {
    fn walk(shape: &egui::Shape, out: &mut Vec<String>) {
        match shape {
            egui::Shape::Text(t) => out.push(t.galley.text().to_owned()),
            egui::Shape::Vec(parts) => parts.iter().for_each(|p| walk(p, out)),
            _ => {}
        }
    }
    let mut v = Vec::new();
    for s in &out.shapes {
        walk(&s.shape, &mut v);
    }
    v
}

fn paint(show: impl Fn(&mut Ui)) -> Vec<String> {
    let ctx = egui::Context::default();
    crate::theme::install(&ctx);
    let mut out = Default::default();
    // Twice: a scroll area knows its content's height on the second pass.
    for i in 0..2 {
        out = ctx.run(
            egui::RawInput {
                screen_rect: Some(egui::Rect::from_min_size(
                    egui::Pos2::ZERO,
                    egui::vec2(1400.0, 1000.0),
                )),
                time: Some(f64::from(i) * 0.1),
                ..Default::default()
            },
            |ctx| {
                egui::CentralPanel::default()
                    .frame(egui::Frame::NONE)
                    .show(ctx, |ui| show(ui));
            },
        );
    }
    texts(&out)
}

/// The station's canvas and inspector (its two places in the window).
fn view(ws: &mut CaptureWorkspace) -> Vec<String> {
    let ws = std::cell::RefCell::new(ws);
    let mut all = paint(|ui| ws.borrow_mut().station_canvas(ui));
    all.extend(paint(|ui| {
        ui.set_max_width(380.0);
        ws.borrow_mut().station_inspector(ui)
    }));
    all
}

fn glance(ws: &mut CaptureWorkspace) -> Vec<String> {
    let ws = std::cell::RefCell::new(ws);
    paint(|ui| ws.borrow_mut().station_glance(ui))
}

/// The coordinator's rule: while any message of the host's stands, in any
/// phase, neither the capture view nor glance says all is well, and both
/// carry the host's words whole. Without one, both phrases are there (the
/// control: the test can see them).
#[test]
fn no_view_says_all_is_well_while_a_host_message_stands() {
    let (_dir, mut ws) = station("flight");
    let (shown, far) = (view(&mut ws), glance(&mut ws));
    assert!(shown.iter().any(|t| t == "On track"), "{shown:?}");
    assert!(far.iter().any(|t| t == "On track"), "{far:?}");
    assert!(far.iter().any(|t| t.starts_with("Nothing needs you")));
    type Change = fn(&mut Value);
    let messages: [(&str, &str, Change); 6] = [
        ("power", CAMERA_MAY_BE_ON, |s| {
            s["power"]["error"] = json!(CAMERA_MAY_BE_ON)
        }),
        ("waiting", PC_WAIT, |s| {
            s["storage"]["state"] = json!("waiting_for_pc");
            s["storage"]["message"] = json!(PC_WAIT);
        }),
        (
            "buffer",
            "Waiting for PC delivery to free RAM; no new exposure",
            |s| {
                s["storage"]["state"] = json!("buffer_full");
                s["storage"]["message"] =
                    json!("Waiting for PC delivery to free RAM; no new exposure");
            },
        ),
        ("given up", "RAW 12 was not saved", |s| {
            s["storage"]["state"] = json!("transfer_failed");
            s["storage"]["message"] = json!("RAW 12 was not saved");
        }),
        ("journal", "the PC stopped answering", |s| {
            s["storage"]["state"] = json!("journal_unsent");
            s["storage"]["message"] = json!("the PC stopped answering");
        }),
        ("failure", FAULT_REASON, |s| {
            s["failure"] = json!({"message":FAULT_REASON})
        }),
    ];
    for (name, words, change) in messages {
        for phase in ["capturing", "paused", "complete", "stopped", "fault"] {
            let done = !matches!(phase, "capturing" | "paused");
            let (_dir, mut ws) = station(if done { "flight+done" } else { "flight" });
            with_state(&mut ws, |s| {
                s["phase"] = json!(phase);
                change(s)
            });
            for (place, all) in [("view", view(&mut ws)), ("glance", glance(&mut ws))] {
                for phrase in FALSE_COMFORT {
                    assert!(
                        !all.iter().any(|t| t.contains(phrase)),
                        "{name}, {phase}: the {place} says {phrase:?}"
                    );
                }
                assert!(
                    all.iter().any(|t| t.contains(words)),
                    "{name}, {phase}: the {place} drops the words: {all:?}"
                );
            }
        }
    }
}

/// While the PC does not answer, the files are not "arriving" and the
/// Transfer row is not green.
#[test]
fn files_do_not_arrive_while_the_pc_is_waited_for() {
    let (_dir, mut ws) = station("glance+pc-wait");
    let far = glance(&mut ws);
    assert!(far.iter().any(|t| t == "Files waiting"), "{far:?}");
    assert!(!far.iter().any(|t| t == "Files arriving"));
    let s = ws.connection.as_ref().unwrap().snapshot();
    assert_eq!(
        super::super::flight::health(&s, None, true)[0].mark,
        Mark::Warn
    );
    let (_dir, mut ws) = station("glance");
    assert!(glance(&mut ws).iter().any(|t| t == "Files arriving"));
}

/// A light warning and a power message stand together on lines of their own,
/// each whole; the power message goes when the host clears it.
#[test]
fn a_power_message_and_a_light_warning_keep_their_own_lines() {
    let (_dir, mut ws) = station("flight+power-light");
    let shown = view(&mut ws);
    assert!(shown.iter().any(|t| t == CAMERA_MAY_BE_ON), "{shown:?}");
    assert!(shown.iter().any(|t| t == LIGHT), "{shown:?}");
    assert!(shown.iter().any(|t| t == "Needs a look"));
    let light = json!({"title":"Light","text":LIGHT});
    assert_eq!(
        ws.plan_public()["standing"],
        json!([{"title":"Power","text":CAMERA_MAY_BE_ON}, light])
    );
    with_state(&mut ws, |s| s["power"]["error"] = Value::Null);
    assert_eq!(ws.plan_public()["standing"], json!([light]));
    let shown = view(&mut ws);
    assert!(!shown.iter().any(|t| t.contains("may still be on")));
    assert!(!shown.iter().any(|t| t == "Power"), "no empty line stays");
}

/// The review of a capture that ended keeps the message, and the plan (where
/// a faulted run lands) has it too, with the failure and the time the camera
/// goes off.
#[test]
fn the_end_and_the_plan_keep_the_message() {
    for name in ["flight+power-done", "plan+power"] {
        let (_dir, mut ws) = station(name);
        let shown = view(&mut ws);
        assert!(
            shown.iter().any(|t| t == CAMERA_MAY_BE_ON),
            "{name}: {shown:?}"
        );
    }
    let (_dir, mut ws) = station("plan+fault");
    let shown = view(&mut ws);
    let whole = format!("{FAULT_REASON}. {FAULT_ADDED} The camera goes off at ");
    assert!(shown.iter().any(|t| t.starts_with(&whole)), "{shown:?}");
    let (_dir, mut ws) = station("plan");
    let shown = view(&mut ws);
    assert!(!shown.iter().any(|t| t == "Power" || t == "PC receiver"));
}

/// A host of today sends none of the new fields, a new one all of them, and
/// one without outlets no `power`: every state is read.
#[test]
fn an_older_host_and_a_new_one_are_both_read() {
    assert!(read(&Value::Null).is_empty());
    assert!(read(&json!({"phase":"capturing","storage":{"mode":"host-pc"}})).is_empty());
    let quiet = json!({"power":{"error":null,"camera_off_in_s":null},"failure":null,
        "storage":{"mode":"host-pc","state":"saved","message":"RAW verified and saved on PC","held_raws":0}});
    assert!(read(&quiet).is_empty());
    let old = read(&json!({"failure":{"message":"Camera disconnected"}}));
    assert_eq!(old.len(), 1);
    assert_eq!(
        (old[0].line().as_str(), old[0].told()),
        ("Camera disconnected", "Camera disconnected")
    );
    let new = read(&json!({"power":{"error":null,"camera_off_in_s":540},
        "failure":{"message":format!("{FAULT_REASON}. {FAULT_ADDED}"),"reason":FAULT_REASON},
        "storage":{"held_raws":7}}));
    assert_eq!(new.len(), 1);
    assert_eq!(new[0].told(), FAULT_REASON);
    assert!(new[0].line().starts_with(&format!(
        "{FAULT_REASON}. {FAULT_ADDED} The camera goes off at "
    )));
    // With no failure the plugs' words say when the camera goes off.
    let plugs =
        read(&json!({"power":{"error":"The camera was not switched off","camera_off_in_s":60}}));
    assert!(
        plugs[0]
            .line()
            .starts_with("The camera was not switched off. The camera goes off at ")
    );
}

/// A transfer given up is said once, not again beside the failure it became.
#[test]
fn a_transfer_given_up_is_not_said_twice() {
    let state = json!({"failure":{"message":format!("{FAULT_REASON}: operation timed out")},
        "storage":{"state":"transfer_failed","message":FAULT_REASON}});
    assert_eq!(read(&state).len(), 1);
}

/// The reason in brackets and the counts may change; the message may not.
#[test]
fn the_gist_ignores_the_attempt_and_keeps_the_message() {
    let again = CAMERA_MAY_BE_ON
        .replace("6 tries over 23 s", "1 try")
        .replace("timed out", "refused");
    assert_ne!(again, CAMERA_MAY_BE_ON);
    assert_eq!(gist(&again), gist(CAMERA_MAY_BE_ON));
    assert_ne!(
        gist(&CAMERA_MAY_BE_ON.replace("The camera", "The studio light")),
        gist(CAMERA_MAY_BE_ON)
    );
}

/// The desktop's last answer from the host is `seconds` old.
fn unanswered(ws: &mut CaptureWorkspace, seconds: u64) {
    let mut s = ws.connection.as_ref().unwrap().snapshot();
    s.online = false;
    s.observed = std::time::Instant::now().checked_sub(std::time::Duration::from_secs(seconds));
    assert!(s.observed.is_some());
    ws.connection = Some(crate::capture_client::Connection::detached(s).0);
}

/// A host that stopped answering during a capture: neither view says all is
/// well, both say since when; one late reply says nothing, an answer clears
/// it, and a capture that ended is not called into question.
#[test]
fn a_host_that_does_not_answer_is_not_on_track() {
    let since = |all: &[String]| all.iter().any(|t| t.contains("No answer since "));
    let (_dir, mut ws) = station("flight");
    unanswered(&mut ws, 45);
    let (shown, far) = (view(&mut ws), glance(&mut ws));
    for (place, all) in [("view", &shown), ("glance", &far)] {
        for phrase in FALSE_COMFORT {
            assert!(
                !all.iter().any(|t| t.contains(phrase)),
                "the {place} says {phrase:?}"
            );
        }
        assert!(all.iter().any(|t| t == "Host not answering"), "{all:?}");
        assert!(since(all), "{all:?}");
    }
    assert!(shown.iter().any(|t| t == "Camera host"));
    // One late reply: a poll waits three seconds at most.
    unanswered(&mut ws, 6);
    let (shown, far) = (view(&mut ws), glance(&mut ws));
    assert!(shown.iter().any(|t| t == "On track") && !since(&shown));
    assert!(far.iter().any(|t| t.starts_with("Nothing needs you")) && !since(&far));
    // It answers again.
    unanswered(&mut ws, 45);
    assert!(since(&view(&mut ws)));
    unanswered(&mut ws, 0);
    assert!(!since(&view(&mut ws)));
    let (_dir, mut ws) = station("glance+silent");
    assert!(since(&glance(&mut ws)));
    // After the end a host may be switched off.
    let (_dir, mut ws) = station("flight+done");
    unanswered(&mut ws, 45);
    let shown = view(&mut ws);
    assert!(shown.iter().any(|t| t == "Finished") && !since(&shown));
}

/// The light alone (review F11): a row of its own with its own mark, a word
/// in the headline and in glance mode, which says why it is amber. Quiet
/// light adds nothing.
#[test]
fn light_that_changed_has_its_own_line_and_a_word_in_glance() {
    let (_dir, mut ws) = station("flight+light");
    let (shown, far) = (view(&mut ws), glance(&mut ws));
    assert!(shown.iter().any(|t| t == "Light"), "{shown:?}");
    assert!(shown.iter().any(|t| t == LIGHT), "{shown:?}");
    let checks = shown.iter().find(|t| t.contains("checked ·")).unwrap();
    assert!(!checks.contains("light"), "{checks}");
    for (place, all) in [("view", &shown), ("glance", &far)] {
        assert!(all.iter().any(|t| t == "Light changed"), "{place}: {all:?}");
        for phrase in FALSE_COMFORT {
            assert!(!all.iter().any(|t| t.contains(phrase)), "{place}");
        }
    }
    assert!(far.iter().any(|t| t.contains(LIGHT)), "{far:?}");
    let (_dir, mut ws) = station("flight");
    assert!(!view(&mut ws).iter().any(|t| t == "Light"));
    // Ended: the whole sentence, once, and no word of pausing.
    let (_dir, mut ws) = station("flight+light-done");
    let shown = view(&mut ws);
    let whole = |t: &&String| t.starts_with("During this capture the light fell 10 %");
    assert_eq!(shown.iter().filter(whole).count(), 1, "{shown:?}");
    assert!(!shown.iter().any(|t| t.contains("pause until")));
    assert!(shown.iter().any(|t| t == "Light changed"));
}

/// D4: a message that stands while the host is silent says when the host was
/// last heard, in every phase and on every page, and the camera's switch-off
/// time counts from that answer: it does not move on with the clock.
#[test]
fn a_message_of_a_silent_host_says_when_it_was_last_heard() {
    let last = |s: u64| format!("Last heard at {}.", style::local_time_in(-(s as f64)));
    for (name, page) in [
        ("flight+power", "flight"),
        ("flight+power-done", "ended"),
        ("plan+power", "plan"),
        ("plan+fault", "fault"),
    ] {
        let (_dir, mut ws) = station(name);
        let shown = view(&mut ws).join("\n");
        assert!(!shown.contains("Last heard"), "{page}: {shown}");
        unanswered(&mut ws, 6);
        assert!(!view(&mut ws).join("\n").contains("Last heard"), "{page}");
        unanswered(&mut ws, 64);
        let (a, shown, b) = (last(64), view(&mut ws).join("\n"), last(64));
        assert!(
            shown.contains(&a) || shown.contains(&b),
            "{page}: {a}: {shown}"
        );
        // Glance mode, and the top bar's rig, which reads the public state.
        let far = glance(&mut ws).join("\n");
        assert!(far.contains("Last heard at "), "{page}: {far}");
        let rig = crate::rig_status::RigSummary::from_snapshot(&ws.snapshot());
        assert!(rig.standing[0].line().contains("Last heard at "), "{page}");
    }
    // 540 s were left at the last answer, 300 s ago: 240 s from now.
    let off = |s: f64| format!("The camera goes off at {}.", style::local_time_in(s));
    let (_dir, mut ws) = station("plan+fault");
    unanswered(&mut ws, 300);
    let (a, shown, b) = (off(240.0), view(&mut ws).join("\n"), off(240.0));
    assert!(shown.contains(&a) || shown.contains(&b), "{a}: {shown}");
    // Past that time nobody here knows whether it did.
    unanswered(&mut ws, 900);
    let was = |s: f64| {
        format!(
            "The camera was due to go off at {}.",
            style::local_time_in(s)
        )
    };
    let (a, shown, b) = (was(-360.0), view(&mut ws).join("\n"), was(-360.0));
    assert!(shown.contains(&a) || shown.contains(&b), "{a}: {shown}");
    assert!(!shown.contains("goes off at"), "{shown}");
}
