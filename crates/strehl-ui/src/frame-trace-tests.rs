use super::*;

/// The trace's sinks are process-wide: tests that arm them run one at a time.
static SERIAL: Mutex<()> = Mutex::new(());

fn script(text: &str) -> Script {
    serde_json::from_str(text).unwrap()
}

const SCRIPT: &str = r#"{"schema":1,"settle_ms":100,"phases":[
    {"name":"scrub","kind":"scrub","steps":11,"passes":2,"interval_ms":10},
    {"name":"zoom","kind":"zoom","steps":4,"interval_ms":40,"notch":60},
    {"name":"pan","kind":"pan","steps":8,"interval_ms":8,"radius":0.1}
]}"#;

#[test]
fn the_script_expands_to_a_fixed_schedule() {
    let plan = expand(&script(SCRIPT)).unwrap();
    let scrub: Vec<_> = plan.steps.iter().filter(|s| s.phase == 0).collect();
    assert_eq!(scrub.len(), 11);
    assert!(scrub.iter().all(|s| s.target == Target::Scrub));
    // Across, then back: the middle step is the far end, the last the start.
    let x = |step: &Step| match step.action {
        Action::Move([x, 0.5]) => x,
        other => panic!("{other:?}"),
    };
    assert!((x(scrub[0]) - 0.02).abs() < 1e-6);
    assert!((x(scrub[5]) - 0.98).abs() < 1e-6);
    assert!((x(scrub[10]) - 0.02).abs() < 1e-6);
    assert!(x(scrub[3]) > x(scrub[2]) && x(scrub[7]) < x(scrub[6]));
    assert_eq!(scrub[10].at_ms, 100.0);
    // Phase windows: last event + settle, back to back.
    assert_eq!(plan.windows[0], [0.0, 200.0]);
    let zoom: Vec<_> = plan.steps.iter().filter(|s| s.phase == 1).collect();
    assert_eq!(zoom.len(), 5, "pointer move + 4 notches");
    assert_eq!(zoom[0].at_ms, 200.0);
    let notches: Vec<f32> = zoom
        .iter()
        .filter_map(|s| match s.action {
            Action::Wheel(_, d) => Some(d),
            _ => None,
        })
        .collect();
    assert_eq!(notches, [60.0, 60.0, -60.0, -60.0]);
    assert_eq!(plan.windows[1], [200.0, 200.0 + 4.0 * 40.0 + 100.0]);
    let pan: Vec<_> = plan.steps.iter().filter(|s| s.phase == 2).collect();
    assert_eq!(pan.len(), 8 + 3, "move, press, 8 moves, release");
    assert_eq!(pan[1].action, Action::Press([0.5, 0.5]));
    assert!(matches!(pan[10].action, Action::Release(_)));
    assert!(pan.iter().all(|s| s.target == Target::Photo));
    // Same script, same schedule.
    assert_eq!(expand(&script(SCRIPT)).unwrap().steps, plan.steps);
}

#[test]
fn bad_scripts_are_refused() {
    for bad in [
        r#"{"schema":2,"phases":[{"name":"a","kind":"pan","steps":4}]}"#,
        r#"{"schema":1,"phases":[]}"#,
        r#"{"schema":1,"phases":[{"name":"a","kind":"pan","steps":1}]}"#,
        r#"{"schema":1,"phases":[{"name":"a","kind":"zoom","steps":4,"out_steps":4}]}"#,
        r#"{"schema":1,"phases":[{"name":"a","kind":"pan","steps":4,"radius":0.9}]}"#,
        r#"{"schema":1,"phases":[{"name":"a","kind":"scrub","steps":4,"interval_ms":0}]}"#,
    ] {
        assert!(expand(&script(bad)).is_err(), "{bad}");
    }
    assert!(serde_json::from_str::<Script>(r#"{"schema":1,"phases":[],"extra":1}"#).is_err());
    assert_eq!(delay_from(None).unwrap(), Duration::ZERO);
    assert_eq!(delay_from(Some("25")).unwrap(), Duration::from_millis(25));
    assert!(delay_from(Some("201")).is_err());
    assert!(delay_from(Some("fast")).is_err());
}

fn paint(start: f64) -> PaintTimes {
    PaintTimes {
        start,
        uploaded: start + 1.0,
        acquired: Some(start + 2.0),
        submitted: start + 3.0,
        presented: Some(start + 4.0),
        gpu_done: None,
        textures: 1,
        texture_bytes: 64,
    }
}

#[test]
fn records_join_paints_by_frame_and_scanout_by_present_count() {
    let _serial = SERIAL.lock().unwrap_or_else(|e| e.into_inner());
    let plan = expand(&script(SCRIPT)).unwrap();
    let mut trace = FrameTrace::new(
        serde_json::from_str(SCRIPT).unwrap(),
        plan,
        PathBuf::from("unused-trace.json"),
        "window",
        Duration::ZERO,
    );
    for frame in [7, 8] {
        trace.records.push(Record {
            frame,
            begin_ms: frame as f64 * 10.0,
            ..Default::default()
        });
    }
    trace.join(Observation {
        frame: 7,
        paint: paint(71.0),
        present_count: Some(40),
        shown: None,
    });
    // A later report names present 40 as shown; its own frame is 41.
    trace.join(Observation {
        frame: 8,
        paint: paint(81.0),
        present_count: Some(41),
        shown: Some((40, 90.0)),
    });
    // A repeated paint report cannot replace the first; an old scanout stays.
    trace.join(Observation {
        frame: 7,
        paint: paint(500.0),
        present_count: Some(99),
        shown: Some((40, 999.0)),
    });
    // A paint for a frame that was never recorded is dropped.
    trace.join(Observation {
        frame: 3,
        paint: paint(1.0),
        present_count: None,
        shown: None,
    });
    assert_eq!(trace.records[0].paint, Some(paint(71.0)));
    assert_eq!(trace.records[0].scanout_ms, Some(90.0));
    assert_eq!(trace.records[1].scanout_ms, None);
    let value = trace.to_json();
    assert_eq!(value["mode"], "window");
    assert_eq!(value["frame_out"], "presented_ms");
    assert_eq!(value["records"][0]["presented_ms"], 75.0);
    assert_eq!(value["records"][0]["scanout_ms"], 90.0);
    assert_eq!(value["records"][1]["present_count"], 41);
    assert_eq!(value["phases"][1]["name"], "zoom");
    assert_eq!(value["phases"][1]["target"], "photo");
    assert_eq!(value["phases"][0]["scheduled"], 11);
    ACTIVE.store(false, Ordering::Relaxed);
}

#[test]
fn a_run_injects_due_events_at_their_targets_and_writes_once() {
    let _serial = SERIAL.lock().unwrap_or_else(|e| e.into_inner());
    let dir = tempfile::tempdir().unwrap();
    let out = dir.path().join("trace.json");
    let text = r#"{"schema":1,"settle_ms":30,"phases":[
        {"name":"pan","kind":"pan","steps":2,"interval_ms":1},
        {"name":"scrub","kind":"scrub","steps":2,"interval_ms":1}
    ]}"#;
    let plan = expand(&script(text)).unwrap();
    let mut trace = FrameTrace::new(
        serde_json::from_str(text).unwrap(),
        plan,
        out.clone(),
        "offscreen",
        Duration::ZERO,
    );
    let ctx = egui::Context::default();
    trace.arm();
    std::thread::sleep(Duration::from_millis(20));
    // Only the photo is on screen: the pan lands, the scrub has no target.
    mark_target(
        &ctx,
        Target::Photo,
        egui::Rect::from_min_size(egui::pos2(100.0, 50.0), egui::vec2(200.0, 100.0)),
    );
    let mut raw = egui::RawInput::default();
    trace.begin_frame(&ctx, &mut raw);
    assert_eq!(raw.events.len(), 5, "move, press, two moves, release");
    assert_eq!(trace.missing, vec![0, 0], "the scrub is not due yet");
    assert_eq!(
        raw.events[0],
        egui::Event::PointerMoved(egui::pos2(200.0, 100.0))
    );
    assert!(raw.focused);
    let record = trace.records.last().unwrap().clone();
    assert_eq!(record.events, 5);
    assert_eq!(record.phase, Some(0));
    assert!(record.input_ms.unwrap() <= record.begin_ms);
    assert!(record.input_ms <= record.last_input_ms);
    trace.add_poll(record.frame, 0.002);
    let photo = PhotoState {
        settled: true,
        view: Some([0.25, 0.0, 0.75, 0.5]),
    };
    trace.note_photo(record.frame + 1, photo);
    assert_eq!(trace.records.last().unwrap().photo, None, "another frame's");
    trace.note_photo(record.frame, photo);
    trace.end_update(record.frame);
    assert_eq!(painting_frame(), record.frame);
    assert!((trace.records.last().unwrap().poll_ms - 2.0).abs() < 1e-9);
    assert!(trace.records.last().unwrap().update_end_ms.is_some());
    // Past the scrub's window with no strip drawn: its events are missing.
    std::thread::sleep(Duration::from_millis(50));
    let mut raw = egui::RawInput::default();
    trace.begin_frame(&ctx, &mut raw);
    assert!(raw.events.is_empty());
    assert_eq!(trace.missing, vec![0, 2]);
    assert_eq!(trace.records.last().unwrap().phase, None);
    for _ in 0..=DRAIN_FRAMES + 1 {
        let _ = ctx.run(egui::RawInput::default(), |_| {});
        let mut raw = egui::RawInput::default();
        trace.begin_frame(&ctx, &mut raw);
        assert!(raw.events.is_empty());
    }
    assert!(trace.done());
    assert!(!active(), "a finished trace disarms the global sinks");
    let written: Value = serde_json::from_slice(&std::fs::read(&out).unwrap()).unwrap();
    assert_eq!(written["mode"], "offscreen");
    assert_eq!(written["frame_out"], "gpu_done_ms");
    assert_eq!(written["phases"][1]["missing_target"], 2);
    assert_eq!(written["phases"][0]["injected"], 5);
    assert_eq!(written["records"][0]["phase"], 0);
    assert_eq!(written["records"][0]["photo_settled"], true);
    assert_eq!(written["records"][0]["photo_view"][2], 0.75);
    assert!(written["records"][1]["photo_settled"].is_null());
    // A second trace may not overwrite the first.
    let script_path = dir.path().join("script.json");
    std::fs::write(&script_path, text).unwrap();
    assert!(FrameTrace::open(&script_path, out, "offscreen").is_err());
}

#[test]
fn a_pressed_scrub_drags_from_its_first_point_and_releases_at_its_last() {
    let plan = expand(&script(
        r#"{"schema":1,"phases":[{"name":"s","kind":"scrub","steps":5,"passes":1,"press":true}]}"#,
    ))
    .unwrap();
    let actions: Vec<_> = plan.steps.iter().map(|s| s.action).collect();
    assert_eq!(actions.len(), 7, "five moves, a press and a release");
    assert!(matches!(actions[0], Action::Move(_)));
    assert_eq!(actions[1], Action::Press([0.02, 0.5]));
    assert!(matches!(actions[6], Action::Release([x, _]) if (x - 0.98).abs() < 1e-6));
    assert!(plan.steps.windows(2).all(|w| w[0].at_ms < w[1].at_ms));
}
