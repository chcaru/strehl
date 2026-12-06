//! X57: "Shoot again with these settings" reads the clicked stack's plan and
//! gives it to the host through its own commands, with capability checks.
use super::super::CaptureWorkspace;
use super::*;
use crate::capture_client::{Connection, Snapshot};
use serde_json::json;
use std::time::Instant;
use strehl_capture::session::Command;

/// The shape of a rig capture's manifest (the 2026-12 four-shot captures),
/// trimmed to what the plan reads.
fn manifest() -> Value {
    json!({
        "capture_kind": "plan",
        "pixel_shift_shots": 4,
        "initial_status": {"properties": {
            "FNumber": {"value": 800, "writable": true, "allowed": [560, 800]},
            "IsoSensitivity": {"value": 100, "writable": true},
            "ShutterSpeed": {"value": 524298, "writable": true}
        }},
        "plan": {
            "start": 22611, "end": 23412, "step": 6, "settle_ms": 500,
            "approach": 128, "capture_timeout_s": 120,
            "highlight": {"every": 2, "first_plane": 1, "last_plane": 4294967295u64,
                "shots": 4, "shutter": 65544, "shorter": 65561},
            "subject": {"rings": [[[0.2, 0.2], [0.8, 0.2], [0.8, 0.8], [0.2, 0.8]]],
                "provenance": {"kind": "manual"}}
        }
    })
}

fn ready(capabilities: Value) -> Snapshot {
    let mut s = Snapshot {
        online: true,
        observed: Some(Instant::now()),
        receiver: json!({"ok":true,"free_bytes":1_000_000_000_000u64}),
        ..Default::default()
    };
    s.set_state(json!({"camera_revision":4,"plan_revision":3,"sequence_id":2,"phase":"ready",
        "connected":true,"busy":false,"editable":true,"position":37556,
        "plan":{"start":37100,"end":37764,"step":7,"settle_ms":250,"approach":64,"capture_timeout_s":60},
        "start_set":true,"end_set":true,"planned":96,"shots_per_plane":1,"raw_max_bytes":80000000,
        "exposure":{"iso":200,"shutter":65544,"mode":"M","writable":true,"iso_options":[100,200],
            "shutter_options":[65544,65561,524298],"f_number":560,"f_number_options":[560,800]},
        "capabilities":capabilities}));
    s
}

fn all() -> Value {
    json!({"new_plan":true,"subject":true,"exposure_tiers":true,"aperture":true,
        "highlight_ladder":true,"test_shot":true,"exposure_check":true})
}

#[test]
fn a_manifest_gives_its_whole_plan() {
    let p = from_manifest(&manifest()).unwrap();
    assert_eq!(
        (
            p.plan.start,
            p.plan.end,
            p.plan.step,
            p.plan.settle_ms,
            p.plan.approach
        ),
        (22611, 23412, 6, 500, 128)
    );
    assert_eq!(
        (p.shots, p.iso, p.shutter, p.f_number),
        (Some(4), Some(100), Some(524298), Some(800))
    );
    let h = p.plan.highlight.unwrap();
    assert_eq!((h.every, h.shutter, h.shorter), (2, 65544, Some(65561)));
    assert!(outline(&p).is_some());
    assert_eq!(
        intents(&p),
        [
            PlanIntent::SetFourShot(true),
            PlanIntent::Exposure {
                iso: 100,
                shutter: 524298
            },
            PlanIntent::UseAperture(800),
            PlanIntent::UsePlanSettings {
                step: 6,
                settle_ms: 500,
                approach: 128,
                capture_timeout_s: 120
            },
            PlanIntent::UseHighlight(Some(h)),
            PlanIntent::UseBounds {
                start: 22611,
                end: 23412
            },
        ]
    );
    // No plan: not a rig capture.
    assert!(from_manifest(&json!({"camera": {}})).is_err());
    // A stack without highlight groups clears them; without an exposure
    // record, the exposure is left as it is.
    let mut bare = manifest();
    bare["plan"].as_object_mut().unwrap().remove("highlight");
    bare["initial_status"] = json!({});
    let p = from_manifest(&bare).unwrap();
    let i = intents(&p);
    assert!(i.contains(&PlanIntent::UseHighlight(None)));
    assert!(
        !i.iter()
            .any(|i| matches!(i, PlanIntent::Exposure { .. } | PlanIntent::UseAperture(_)))
    );
    assert!(summary("Dorsal", &p, None).contains("Not applied: its exposure (not recorded)"));
}

#[test]
fn what_a_host_cannot_take_is_said() {
    let p = from_manifest(&manifest()).unwrap();
    let full = ready(all());
    let said = summary("Dorsal", &p, Some(&full.host));
    assert!(said.starts_with("Shoot again from Dorsal: Start 22611 and End 23412, step 6, settle 500 ms, approach 128, ISO 100 at 0.8 s, f/8, four-shot, highlight groups every second plane at 1/8 s, 1/25 s, its subject outline."), "{said}");
    assert!(!said.contains("Not applied"), "{said}");
    let old = ready(json!({"new_plan":true}));
    let said = summary("Dorsal", &p, Some(&old.host));
    assert!(
        said.contains("the aperture (this host cannot set it)"),
        "{said}"
    );
    assert!(
        said.contains("highlight groups (this host cannot take them)"),
        "{said}"
    );
    assert!(
        said.contains("the outline (this host cannot keep one)"),
        "{said}"
    );
    assert!(summary("Dorsal", &p, None).contains("not answering"));
    // At apply time, the same checks.
    let h = p.plan.highlight;
    assert!(highlight_for(h, &old.host.capabilities).is_err());
    let no_ladder = ready(json!({"exposure_tiers":true})).host.capabilities;
    let first = highlight_for(h, &no_ladder).unwrap().unwrap();
    assert_eq!((first.shutter, first.shorter), (65544, None));
    assert_eq!(highlight_for(None, &old.host.capabilities), Ok(None));
    assert_eq!(aperture_for(800, &full.host), Ok(800));
    assert!(
        aperture_for(800, &old.host)
            .unwrap_err()
            .contains("set f/8 on the camera")
    );
    assert!(
        aperture_for(1100, &full.host)
            .unwrap_err()
            .contains("does not offer f/11")
    );
}

/// The whole button: the host is sent each of the stack's values in turn,
/// then the lens is moved to Start to mark it.
#[test]
fn shoot_again_sends_the_stacks_plan_to_the_host() {
    let dir = tempfile::tempdir().unwrap();
    let mut ws = CaptureWorkspace::new(Some(dir.path().join("capture.json")));
    let s = ready(all());
    let (connection, inbox) = Connection::detached(s.clone());
    ws.connection = Some(connection);
    let p = from_manifest(&manifest()).unwrap();
    ws.shoot_again("Dorsal", &p);
    let mut sent = Vec::new();
    for _ in 0..16 {
        while let Some(r) = inbox.command() {
            sent.push(r.command);
        }
        // The detached connection never answers: clear `pending`.
        ws.connection.as_ref().unwrap().replace(s.clone());
        ws.poll_tools();
    }
    while let Some(r) = inbox.command() {
        sent.push(r.command);
    }
    let names: Vec<String> = sent
        .iter()
        .map(|c| {
            format!("{c:?}")
                .split([' ', '{', '('])
                .next()
                .unwrap()
                .to_owned()
        })
        .collect();
    assert_eq!(
        names,
        [
            "NewPlan",
            "Subject",
            "PixelShift",
            "Exposure",
            "Aperture",
            "Settings",
            "Highlight",
            "Focus"
        ],
        "{sent:?}"
    );
    assert!(matches!(sent[2], Command::PixelShift { shots: 4 }));
    assert!(matches!(
        sent[3],
        Command::Exposure {
            iso: 100,
            shutter: 524298
        }
    ));
    assert!(matches!(sent[4], Command::Aperture { f_number: 800 }));
    assert!(matches!(
        sent[5],
        Command::Settings {
            step: 6,
            settle_ms: 500,
            approach: 128,
            capture_timeout_s: 120
        }
    ));
    assert!(
        matches!(&sent[6], Command::Highlight { highlight: Some(h) } if h.shorter == Some(65561))
    );
    assert!(matches!(sent[7], Command::Focus { target: 22611 }));
    assert!(
        ws.held.bounds && ws.held.step && ws.held.exposure,
        "the owner's values"
    );
    // At Start, it is marked; End is next.
    let mut at_start = ready(all());
    at_start.set_state(json!({"camera_revision":5,"plan_revision":3,"sequence_id":2,
        "phase":"ready","connected":true,"busy":false,"editable":true,"position":22611,
        "plan":{"start":37100,"end":37764,"step":6,"settle_ms":500,"approach":128,"capture_timeout_s":120},
        "start_set":false,"end_set":false,"shots_per_plane":4,"capabilities":all()}));
    ws.focus_flight = None;
    for _ in 0..4 {
        ws.connection.as_ref().unwrap().replace(at_start.clone());
        ws.poll_tools();
    }
    let mut more = Vec::new();
    while let Some(r) = inbox.command() {
        more.push(r.command);
    }
    assert!(
        more.iter()
            .any(|c| matches!(c, Command::Mark { start: true })),
        "{more:?}"
    );
    assert!(
        more.iter()
            .any(|c| matches!(c, Command::Focus { target: 23412 })),
        "{more:?}"
    );
}

/// A capture running: nothing is queued for the next plan.
#[test]
fn shoot_again_waits_for_a_running_capture() {
    let dir = tempfile::tempdir().unwrap();
    let mut ws = CaptureWorkspace::new(Some(dir.path().join("capture.json")));
    let mut s = ready(all());
    s.set_state(
        json!({"phase":"capturing","connected":true,"busy":true,"editable":false,
        "capabilities":all()}),
    );
    let (connection, inbox) = Connection::detached(s);
    ws.connection = Some(connection);
    let said = ws.shoot_again("Dorsal", &from_manifest(&manifest()).unwrap());
    assert!(said.starts_with("A capture is running"), "{said}");
    assert!(ws.fill_queue.is_empty());
    assert!(inbox.command().is_none());
}
