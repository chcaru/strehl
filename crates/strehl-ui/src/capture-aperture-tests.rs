//! The aperture choice keeps the exposure, base and highlight groups alike.
use super::super::focus_offsets::FocusOffsetSetting;
use super::*;
use crate::capture_client::Snapshot;
use serde_json::{Value, json};
use std::time::Instant;

const S_1_15: u64 = 65551;
const S_1_8: u64 = 65544;
const S_0_4: u64 = 262154;
const S_0_6: u64 = 393226;
const S_0_8: u64 = 524298;
const S_1: u64 = 65537;

fn host(f_number: u64, shutter: u64, shutters: &[u64], highlight: Value) -> HostState {
    snapshot(f_number, shutter, shutters, highlight).host
}

fn snapshot(f_number: u64, shutter: u64, shutters: &[u64], highlight: Value) -> Snapshot {
    let mut s = Snapshot {
        online: true,
        observed: Some(Instant::now()),
        ..Default::default()
    };
    s.set_state(
        json!({"camera_revision":4,"plan_revision":3,"sequence_id":2,"phase":"ready",
        "connected":true,"busy":false,"editable":true,"position":37556,
        "plan":{"start":37100,"end":37764,"step":7,"settle_ms":250,"approach":64,
            "capture_timeout_s":60,"highlight":highlight},
        "start_set":true,"end_set":true,"planned":96,"shots_per_plane":4,
        "exposure":{"iso":100,"shutter":shutter,"mode":"M","writable":true,"iso_options":[100,200],
            "shutter_options":shutters,"f_number":f_number,
            "f_number_options":[560,630,710,800,1100]},
        "capabilities":{"new_plan":true,"exposure_tiers":true,"aperture":true,
            "highlight_ladder":true}}),
    );
    s
}

/// Through the workspace: the owner's choice reaches the host as three
/// commands, one a frame once the camera is ready, in the order that keeps
/// the highlight groups shorter than the base.
#[test]
fn the_choice_reaches_the_host_in_order() {
    use crate::capture_client::Connection;
    use strehl_capture::session::Command;
    let dir = tempfile::tempdir().unwrap();
    let mut ws = super::super::CaptureWorkspace::new(Some(dir.path().join("capture.json")));
    let s = snapshot(560, S_0_4, &ALL, every_second(S_1_15));
    let (connection, inbox) = Connection::detached(s.clone());
    ws.connection = Some(connection);
    ws.apply_plan(&s, PlanIntent::SetAperture(800));
    let mut sent = Vec::new();
    for _ in 0..8 {
        while let Some(r) = inbox.command() {
            sent.push(r.command);
        }
        // The detached connection never answers: clear `pending`.
        ws.connection.as_ref().unwrap().replace(s.clone());
        ws.poll_tools();
    }
    let ours: Vec<&Command> = sent
        .iter()
        .filter(|c| {
            matches!(
                c,
                Command::Aperture { .. } | Command::Exposure { .. } | Command::Highlight { .. }
            )
        })
        .collect();
    assert_eq!(ours.len(), 3, "{sent:?}");
    assert!(matches!(ours[0], Command::Aperture { f_number: 800 }));
    assert!(matches!(
        ours[1],
        Command::Exposure {
            iso: 100,
            shutter: S_0_8
        }
    ));
    assert!(
        matches!(ours[2], Command::Highlight { highlight: Some(h) } if h.shutter == S_1_8 && h.every == 2)
    );
    assert!(ws.held.exposure, "the owner's exposure");
    // V5 (on by default): the marks follow best focus to f/8, said once
    // they are marked (this connection never moves the lens).
    assert_eq!(ws.error, None);
    let note = ws.fill_note.clone().unwrap();
    assert!(
        note.contains("Start and End moved -12 focus units"),
        "{note}"
    );
    assert!(
        sent.iter()
            .any(|c| matches!(c, Command::Focus { target: 37_089 })),
        "{sent:?}"
    );
    // One the camera does not offer is refused, nothing sent.
    ws.apply_plan(&s, PlanIntent::SetAperture(900));
    assert!(ws.error.as_deref().unwrap().contains("does not offer f/9"));
}

fn every_second(shutter: u64) -> Value {
    json!({"every":2,"first_plane":1,"last_plane":4294967295u64,"shots":4,"shutter":shutter})
}

const ALL: [u64; 7] = [S_1_15, S_1_8, 65540, S_0_4, S_0_6, S_0_8, S_1];

fn highlight_shutter(intents: &[PlanIntent]) -> Option<u64> {
    intents.iter().find_map(|i| match i {
        PlanIntent::UseHighlight(Some(h)) => Some(h.shutter),
        _ => None,
    })
}

/// The owner's rig (f/5.6, 0.4 s, highlight groups at 1/15 s) stopped down:
/// one stop to f/8 doubles both shutters; two thirds of a stop to f/7.1
/// takes the nearest the camera offers.
#[test]
fn stopping_down_lengthens_every_shutter_by_the_light_it_loses() {
    let h = host(560, S_0_4, &ALL, every_second(S_1_15));
    let c = change(&h, 800, &off()).unwrap();
    assert_eq!(c.intents[0], PlanIntent::UseAperture(800));
    assert_eq!(
        c.intents[1],
        PlanIntent::Exposure {
            iso: 100,
            shutter: S_0_8
        }
    );
    assert_eq!(highlight_shutter(&c.intents), Some(S_1_8));
    assert!(
        matches!(c.intents[2], PlanIntent::UseHighlight(_)),
        "the base lengthens first"
    );
    assert_eq!(c.note, None);
    let c = change(&h, 710, &off()).unwrap();
    assert!(c.intents.contains(&PlanIntent::Exposure {
        iso: 100,
        shutter: S_0_6
    }));
    assert_eq!(highlight_shutter(&c.intents), Some(S_1_8));
    assert_eq!(c.note, None);
}

/// Opening up shortens the highlight groups before the base, so they stay
/// shorter than it at every step.
#[test]
fn opening_up_shortens_the_highlight_groups_first() {
    let h = host(800, S_0_8, &ALL, every_second(S_1_8));
    let c = change(&h, 560, &off()).unwrap();
    assert_eq!(c.intents[0], PlanIntent::UseAperture(560));
    assert!(matches!(c.intents[1], PlanIntent::UseHighlight(Some(h)) if h.shutter == S_1_15));
    assert_eq!(
        c.intents[2],
        PlanIntent::Exposure {
            iso: 100,
            shutter: S_0_4
        }
    );
}

/// A camera without the shutter that keeps the exposure: the nearest is
/// taken and the difference said. No highlight groups: none are sent.
#[test]
fn a_shutter_that_cannot_follow_is_said() {
    let h = host(560, S_0_4, &[S_0_4, S_1], Value::Null);
    let c = change(&h, 800, &off()).unwrap();
    assert_eq!(
        c.intents,
        [
            PlanIntent::UseAperture(800),
            PlanIntent::Exposure {
                iso: 100,
                shutter: S_1
            }
        ]
    );
    let note = c.note.unwrap();
    assert!(
        note.starts_with("f/8 from f/5.6: the shutter is 0.3 stops over"),
        "{note}"
    );
}

/// The same aperture changes nothing else; one the camera does not offer,
/// or a host that cannot set it, is refused with the reason.
#[test]
fn only_an_offered_aperture_is_set() {
    let h = host(560, S_0_4, &ALL, every_second(S_1_15));
    assert_eq!(
        change(&h, 560, &off()).unwrap().intents,
        [PlanIntent::UseAperture(560)]
    );
    assert!(
        change(&h, 900, &off())
            .unwrap_err()
            .contains("does not offer f/9")
    );
    let mut old = h.clone();
    old.capabilities.aperture = false;
    assert!(
        change(&old, 800, &off())
            .unwrap_err()
            .contains("cannot set it")
    );
}

fn off() -> FocusOffsetSetting {
    FocusOffsetSetting {
        on: false,
        by_hand: None,
    }
}

/// V5: with the focus offsets on, a new aperture moves marked Start and
/// End to where those planes are in focus there (f/5.6 to f/8 on the
/// measured table: 11.5 units lower), after the exposure; back again on
/// opening up; nothing without marks or with the offsets off.
#[test]
fn the_marks_follow_best_focus_to_a_new_aperture() {
    let on = FocusOffsetSetting::default();
    let h = host(560, S_0_4, &ALL, every_second(S_1_15));
    let c = change(&h, 800, &on).unwrap();
    assert_eq!(
        c.intents.last(),
        Some(&PlanIntent::UseBounds {
            start: 37_089,
            end: 37_753
        })
    );
    assert_eq!(c.intents.len(), 4, "aperture, exposure, highlight, marks");
    let note = c.note.unwrap();
    assert!(
        note.starts_with("f/8 from f/5.6: Start and End moved -12 focus units"),
        "{note}"
    );
    let back = change(&host(800, S_0_8, &ALL, every_second(S_1_8)), 560, &on).unwrap();
    assert!(back.intents.contains(&PlanIntent::UseBounds {
        start: 37_112,
        end: 37_776
    }));
    // Without marks there is nothing to move.
    let mut unmarked = h.clone();
    unmarked.end_set = false;
    assert!(
        !change(&unmarked, 800, &on)
            .unwrap()
            .intents
            .iter()
            .any(|i| matches!(i, PlanIntent::UseBounds { .. }))
    );
    assert_eq!(change(&h, 800, &off()).unwrap().intents.len(), 3);
    // The calibration's line names the offset its bounds are taken with.
    let why = stale(Some(560), Some(800), -11.5).unwrap();
    assert!(why.contains("taken -12 focus units over"), "{why}");
}

#[test]
fn a_calibration_at_another_aperture_is_stale() {
    assert_eq!(stale(Some(560), Some(560), 0.0), None);
    assert_eq!(stale(None, Some(800), 0.0), None);
    let why = stale(Some(560), Some(710), 0.0).unwrap();
    assert!(why.starts_with("Calibrated at f/5.6, now f/7.1"), "{why}");
    assert_eq!(exposure_factor(560, 800), (800.0f64 / 560.0).powi(2));
    assert_eq!(f_label(710), "f/7.1");
}
