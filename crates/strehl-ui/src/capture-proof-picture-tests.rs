use super::*;
use crate::capture_workspace::fixture::{self, Fixture};
use serde_json::{Value, json};

/// The plan fixture's camera (ISO 100, 1/8 s, f/5.6, four shots at
/// 37,556) with the lens's apertures and a host that sets them.
fn camera() -> Snapshot {
    let mut s = fixture::snapshot(Fixture::Plan);
    let mut state = s.state.clone();
    state["capabilities"]["aperture"] = json!(true);
    state["exposure"]["f_number_options"] =
        json!([560, 630, 710, 800, 1100, 1600, 2000, 2200, 2500, 3200, 4500]);
    state["exposure"]["shutter_options"] = json!([
        65544, 65540, 65538, 65537, 131073, 262145, 524289, 1048577, 1966081, 2621441
    ]);
    s.set_state(state);
    s
}

fn with(s: &Snapshot, f: impl FnOnce(&mut Value)) -> Snapshot {
    let mut s = s.clone();
    let mut state = s.state.clone();
    f(&mut state);
    s.set_state(state);
    s
}

/// f/22 is four stops from f/5.6 (15.4x): 1/8 s becomes the nearest offered,
/// 2 s; what it changes is put back in reverse.
#[test]
fn the_proof_stops_down_to_f22_and_keeps_the_exposure() {
    let s = camera();
    let p = plan(&s).unwrap();
    assert_eq!(p.proof.f_number, 2200);
    assert_eq!(p.proof.shots, 1);
    assert_eq!(p.proof.shutter, 131073, "2 s");
    assert_eq!(p.restore.shutter, 65544);
    assert_eq!(p.restore.shots, 4);
    assert!(p.under_stops < 0.1, "{}", p.under_stops);
    // A host that cannot set the aperture is refused.
    let old = with(&s, |v| v["capabilities"]["aperture"] = json!(false));
    assert!(plan(&old).is_err());
    // Past the longest shutter offered the proof is darker and says so.
    let dark = with(&s, |v| v["exposure"]["shutter"] = json!(1966081)); // 30 s
    let p = plan(&dark).unwrap();
    assert_eq!(p.proof.shutter, 1966081, "30 s is the longest it takes");
    assert!(p.under_stops > 3.9, "{}", p.under_stops);
    let line = ProofPicture::start(&p).line().unwrap();
    assert_eq!(line, "Taking the proof picture…");
}

/// The steps go out one at a time, each after the host shows the last one
/// done; the capture's run is marked; the camera is put back.
#[test]
fn each_step_waits_for_the_last_and_the_camera_is_put_back() {
    let s = camera();
    let p = plan(&s).unwrap();
    let mut proof = ProofPicture::start(&p);
    let mut sent: Vec<Command> = Vec::new();
    let now = Instant::now();
    let mut state = s.clone();
    let step = |proof: &mut ProofPicture, state: &Snapshot, sent: &mut Vec<Command>| {
        proof.poll(state, now, &mut |c| {
            sent.push(c);
            Ok(String::new())
        })
    };
    step(&mut proof, &state, &mut sent);
    assert!(matches!(
        sent.last(),
        Some(Command::PixelShift { shots: 1 })
    ));
    step(&mut proof, &state, &mut sent);
    assert_eq!(sent.len(), 1, "not sent again before the host shows it");
    state = with(&state, |v| v["shots_per_plane"] = json!(1));
    step(&mut proof, &state, &mut sent); // done
    step(&mut proof, &state, &mut sent);
    assert!(matches!(
        sent.last(),
        Some(Command::Aperture { f_number: 2200 })
    ));
    state = with(&state, |v| v["exposure"]["f_number"] = json!(2200));
    step(&mut proof, &state, &mut sent);
    step(&mut proof, &state, &mut sent);
    assert!(matches!(
        sent.last(),
        Some(Command::Exposure {
            iso: 100,
            shutter: 131073
        })
    ));
    state = with(&state, |v| v["exposure"]["shutter"] = json!(131073));
    step(&mut proof, &state, &mut sent);
    let sequence = state.host.sequence_id.unwrap_or(0) + 1;
    step(&mut proof, &state, &mut sent);
    assert!(matches!(
        sent.last(),
        Some(Command::CapturePositions {
            kind: PositionsKind::Test,
            keep_power_on: true,
            ..
        })
    ));
    state = with(&state, |v| {
        v["sequence_id"] = json!(sequence);
        v["phase"] = json!("complete");
    });
    step(&mut proof, &state, &mut sent);
    // Back: shutter, aperture, shots.
    for (k, change) in [
        ("shutter", json!(65544)),
        ("f_number", json!(560)),
        ("shots", json!(4)),
    ] {
        step(&mut proof, &state, &mut sent);
        state = with(&state, |v| match k {
            "shots" => v["shots_per_plane"] = change.clone(),
            other => v["exposure"][other] = change.clone(),
        });
        step(&mut proof, &state, &mut sent);
    }
    assert_eq!(sent.len(), 7, "{sent:?}");
    assert!(matches!(sent[4], Command::Exposure { shutter: 65544, .. }));
    assert!(matches!(sent[5], Command::Aperture { f_number: 560 }));
    assert!(matches!(sent[6], Command::PixelShift { shots: 4 }));
    step(&mut proof, &state, &mut sent);
    // The fixture has no receiver run: said, not a picture of nothing.
    assert_eq!(proof.stage(), "failed");
    assert!(proof.line().unwrap().contains("did not reach this PC"));
}

/// A fake host: each command takes effect at once, the aperture refused.
fn apply(state: &Snapshot, c: &Command) -> Snapshot {
    with(state, |v| match c {
        Command::PixelShift { shots } => v["shots_per_plane"] = json!(shots),
        Command::Aperture { f_number } => v["exposure"]["f_number"] = json!(f_number),
        Command::Exposure { shutter, .. } => v["exposure"]["shutter"] = json!(shutter),
        _ => {}
    })
}

/// A command refused part-way ends the proof, and the camera's settings
/// are still put back.
#[test]
fn a_refused_step_still_puts_the_camera_back() {
    let s = camera();
    let p = plan(&s).unwrap();
    let mut proof = ProofPicture::start(&p);
    let now = Instant::now();
    let mut sent: Vec<Command> = Vec::new();
    let mut state = s.clone();
    let mut refused = 0;
    for _ in 0..40 {
        let mut last = None;
        proof.poll(&state, now, &mut |c| {
            sent.push(c.clone());
            if matches!(c, Command::Aperture { f_number: 2200 }) {
                refused += 1;
                anyhow::bail!("The camera does not offer that aperture")
            }
            last = Some(c);
            Ok(String::new())
        });
        if let Some(c) = last {
            state = apply(&state, &c);
        }
        if !proof.running() {
            break;
        }
    }
    assert_eq!(refused, 1);
    assert!(
        !sent
            .iter()
            .any(|c| matches!(c, Command::CapturePositions { .. })),
        "no frame after a refusal"
    );
    // Shots, then the refused aperture, then back: shutter, aperture, shots.
    assert!(
        matches!(sent.last(), Some(Command::PixelShift { shots: 4 })),
        "{sent:?}"
    );
    assert_eq!(state.host.shots(), 4);
    assert_eq!(state.host.exposure.as_ref().unwrap().f_number, Some(560));
    assert_eq!(state.host.exposure.as_ref().unwrap().shutter, Some(65544));
    assert_eq!(proof.stage(), "failed");
    assert!(
        proof
            .line()
            .unwrap()
            .contains("does not offer that aperture"),
        "{:?}",
        proof.line()
    );
}
/// The develop step on a real RAW, by hand: `STREHL_PROOF_RAW` (read only)
/// to `STREHL_PROOF_PNG`, for looking at.
#[test]
#[ignore = "needs a RAW: STREHL_PROOF_RAW and STREHL_PROOF_PNG"]
fn a_real_raw_develops_for_the_canvas() {
    let raw = std::env::var("STREHL_PROOF_RAW").unwrap();
    let png = std::env::var("STREHL_PROOF_PNG").unwrap();
    let frame = strehl_raw::decode(std::path::Path::new(&raw)).unwrap();
    let ([w, h], rgb) = super::super::planes::preview_of(&frame, PREVIEW_WIDTH);
    assert!(w <= PREVIEW_WIDTH && w > 1000, "{w}");
    image::save_buffer(&png, &rgb, w as u32, h as u32, image::ColorType::Rgb8).unwrap();
}

/// Lane c5 review follow-up (2026-12-10): the proof waits for the sequence
/// it predicted when it sent its capture (`sequence_id + 1`). If its own run
/// never starts on the host (it fails before the host counts the sequence),
/// the next run anyone starts takes that number. Here that run is a stack
/// in a temporary library. At base e7b7bd752 the proof took the stack's
/// folder from `in_progress`, timed out after `STEP_TIMEOUT`, and deleted
/// the folder while the stack was still being captured (this test failed
/// there, exit 101). Lane g1: the stack is left alone, never marked as a
/// test run, and the proof says its frame did not arrive.
#[test]
fn a_stack_that_takes_the_proofs_sequence_is_never_deleted() {
    let dir = tempfile::tempdir().unwrap();
    let stack = dir.path().join("library").join("stack-1796999999999-1");
    std::fs::create_dir_all(&stack).unwrap();
    std::fs::write(
        stack.join("manifest.json"),
        json!({"capture_kind":"plan","planned_raws":384,"pixel_shift_shots":4}).to_string(),
    )
    .unwrap();
    std::fs::write(stack.join("events.jsonl"), "").unwrap();
    std::fs::write(stack.join("frame-000001.ARW"), b"the owner's frame").unwrap();
    let s = camera();
    let q = s.host.sequence_id.unwrap_or(0) + 1;
    let t0 = Instant::now();
    // The proof's capture was sent and is waiting for sequence `q`.
    let step = Step::Capture(37556);
    let run = OwnRun::sent(&s, step.asked().unwrap(), "proof-request".into(), t0);
    assert_eq!(run.sequence(), Some(q));
    let mut proof = ProofPicture::Running {
        steps: VecDeque::from([step]),
        restore: VecDeque::new(),
        sent: Some(t0),
        run: Some(run),
        failure: None,
        line: String::new(),
    };
    // The owner's stack is sequence `q`, being captured into the library.
    let mut capturing = with(&s, |v| {
        v["sequence_id"] = json!(q);
        v["phase"] = json!("capturing");
        v["busy"] = json!(true);
    });
    capturing.in_progress = Some(crate::capture_client::InProgress {
        folder: stack.clone(),
        idle: Duration::ZERO,
        test: false,
    });
    let mut send = |_c: Command| -> anyhow::Result<String> { Ok(String::new()) };
    let mut marked = Vec::new();
    for seconds in [1u64, 121, 122, 123] {
        marked.extend(proof.poll(&capturing, t0 + Duration::from_secs(seconds), &mut send));
    }
    assert!(
        stack.join("frame-000001.ARW").is_file(),
        "the stack was deleted; the proof is {} ({:?})",
        proof.stage(),
        proof.line()
    );
    assert!(
        marked.is_empty(),
        "the stack was marked a test run: {marked:?}"
    );
    assert_eq!(proof.stage(), "failed");
    let line = proof.line().unwrap();
    assert!(
        line.contains("did not arrive") && line.contains("it is a stack"),
        "{line}"
    );
    // The stack ends: still nothing is read or removed.
    let complete = with(&capturing, |v| {
        v["phase"] = json!("complete");
        v["busy"] = json!(false);
    });
    proof.poll(&complete, t0 + Duration::from_secs(200), &mut send);
    assert!(stack.join("frame-000001.ARW").is_file());
}
