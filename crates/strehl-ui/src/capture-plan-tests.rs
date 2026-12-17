use super::*;
use crate::capture_client::StoredRaws;
use eframe::egui::{Event, FullOutput, PointerButton, Pos2, RawInput};
use serde_json::json;
use std::time::Instant;

fn snapshot(state: Value) -> Snapshot {
    let mut s = Snapshot {
        online: true,
        observed: Some(Instant::now()),
        receiver: json!({"ok":true,"free_bytes":371_000_000_000u64,"compress_raw":true,"archive_format":2}),
        stored: vec![StoredRaws {
            folder: "stack".into(),
            model: "ILCE-7CR".into(),
            raw_format: "sony-uncompressed".into(),
            raws: 784,
            original: 125_600_000,
            stored: 65_000_000,
            encoding: "strehl-archive-v2".into(),
            by_shutter: None,
            iso: None,
        }],
        // Lane closeup-cal (after rig day 10): the same run as the size
        // sample at ISO 100, its RAWs all at the plan's 1/8 s.
        samples: vec![StoredRaws {
            folder: "stack".into(),
            model: "ILCE-7CR".into(),
            raw_format: "sony-uncompressed".into(),
            raws: 784,
            original: 125_600_000,
            stored: 65_000_000,
            encoding: "strehl-archive-v2".into(),
            by_shutter: Some(vec![crate::capture_client::ShutterStored {
                shutter: 65544,
                raws: 784,
                stored: 65_000_000,
            }]),
            iso: Some(100),
        }],
        ..Default::default()
    };
    s.set_state(state);
    s
}

/// The mockup's plan: marks 37,100 to 37,764, step 7, four-shot, 1/8 s.
fn ready() -> Value {
    json!({"camera_revision":4,"plan_revision":3,"sequence_id":2,"phase":"ready","connected":true,
        "busy":false,"editable":true,"position":37556,"camera_model":"ILCE-7CR","usb_speed_mbps":5000,
        "plan":{"start":37100,"end":37764,"step":7,"settle_ms":500,"approach":128,"capture_timeout_s":120},
        "start_set":true,"end_set":true,"planned":96,"shots_per_plane":4,"pixel_shift_options":[1,4],
        "raw_max_bytes":130000000,"storage_required_bytes":64_700_000_000u64,"initial_seconds":540.0,
        "power":{"light":{"on":true,"watts":41.0},"camera":{"on":true,"watts":2.0},"available":true,
            "can_manage":true,"manage_stack":true,"warmup_seconds":5},
        "exposure":{"iso":100,"shutter":65544,"iso_options":[100,200,400],"shutter_options":[65544,65546],
            "writable":true,"mode":"M","problem":null}})
}

fn calibrated() -> Value {
    json!({"width":50.0,"suggested_step":7,"summary":"Detail stays sharp over about 50 focus units."})
}

fn inputs<'a>(s: &'a Snapshot, blockers: &'a [Blocker]) -> PlanInputs<'a> {
    PlanInputs {
        s,
        blockers,
        step: 7,
        settle_ms: 500,
        calibration: CalibrationView {
            stage: "done",
            result: calibrated(),
            ..Default::default()
        },
        pass: PassView {
            stage: "idle",
            available: true,
            ..Default::default()
        },
        test_shot: TestShotView {
            stage: "idle",
            ..Default::default()
        },
        stillness: ("idle", None),
        body_first: (false, None),
        proof_picture: (false, None),
        lamp: Default::default(),
        holds: Default::default(),
        guide_frames: None,
        subject_depth: None,
        switches: Switches {
            check: true,
            retake: Some(false),
            stack_when_done: true,
            power_down: Some(true),
            guide_frames: None,
        },
        engine: true,
        subjects: &[],
        subject_home: "Captures",
        focus_offsets: None,
    }
}

/// The step table turns the calibrated width into overlap, planes, minutes
/// and gigabytes by the host's own rules, and marks the row past the
/// measured detail limit.
#[test]
fn the_step_table_reads_the_host_rules() {
    let s = snapshot(ready());
    let rows = step_rows(&s, 7, 500, &calibrated());
    let steps: Vec<u16> = rows.iter().map(|r| r.step).collect();
    assert_eq!(steps, [5, 7, 10, 16]);
    let seven = &rows[1];
    assert!(seven.current && !seven.risk);
    assert_eq!(seven.planes, 96, "Plan::positions over 664 units at step 7");
    assert_eq!(seven.overlap.unwrap().floor(), 7.0);
    // 96 four-shot planes: initial_plane(1/8 s, 500 ms, 4) x 96 + setup + warmup.
    let plane = strehl_capture::timing::initial_plane(65544, 500, 4).unwrap();
    let expected =
        (plane.mul_f64(96.0) + strehl_capture::timing::initial_setup(500)).as_secs_f64() + 5.0;
    assert!((seven.seconds.unwrap() - expected).abs() < 1e-6);
    // Expected disk: the last capture's stored size per RAW, times 384 RAWs.
    assert_eq!(seven.bytes, Some(65_000_000 * 384));
    assert!(rows[3].risk, "16: 3x overlap is past the detail limit");
    assert!(!rows[2].risk, "10: 5x is not");
    // A calibrated step outside the candidates joins the table, and so does
    // the coarsest step that keeps the detail (40 / 5 = 8).
    let odd = step_rows(&s, 7, 500, &json!({"width":40.0,"suggested_step":6}));
    assert_eq!(
        odd.iter().map(|r| r.step).collect::<Vec<_>>(),
        [5, 6, 7, 8, 10, 16]
    );
    // The owner's case: the line said "Steps up to 9" with no row for 9.
    let nine = step_rows(&s, 7, 500, &json!({"width":47.0,"suggested_step":6}));
    let view = CalibrationView {
        stage: "done",
        result: json!({"width":47.0}),
        ..Default::default()
    };
    assert!(guide::step_line(&nine, &view).starts_with("Steps up to 9 "));
    let row = nine.iter().find(|r| r.step == 9).expect("a row for 9");
    assert!(!row.risk, "47 / 9 is above the knee");
    // No bounds, no table.
    let mut unmarked = ready();
    unmarked["end_set"] = json!(false);
    assert!(step_rows(&snapshot(unmarked), 7, 500, &calibrated()).is_empty());
    // Without an earlier capture the worst case stands in (lane closeup-cal,
    // `STREHL_PLAN_BYTES` on: no expected figure at all, never the worst case).
    let mut fresh = snapshot(ready());
    fresh.stored.clear();
    fresh.samples.clear();
    let rows = step_rows(&fresh, 7, 500, &calibrated());
    if crate::capture_client::plan_bytes_on() {
        assert_eq!(rows[1].bytes, None);
    } else {
        assert_eq!(rows[1].bytes, worst_bytes(&fresh, 384));
    }
}

/// U11: a finished calibration's card says the plan in one line and names
/// each held value that differs (W2's case: the marks of an earlier staging
/// beside a new step and shutter); once the plan matches, nothing differs.
#[test]
fn the_review_card_names_what_the_plan_holds_against_the_calibration() {
    let s = snapshot(ready());
    let blockers = [];
    let mut i = inputs(&s, &blockers);
    assert_eq!(review_card(&i), None, "no pass has run");
    i.pass.stage = "done";
    assert_eq!(review_card(&i), None, "a pass that gave nothing");
    i.pass.values = super::super::measure::Calibrated {
        bounds: Some((56_791, 59_903)),
        step: Some(14),
        shutter: Some(65546),
        iso: None,
    };
    let card = review_card(&i).unwrap();
    let fields: Vec<&str> = card.differs.iter().map(|d| d.field).collect();
    assert_eq!(fields, ["bounds", "step", "exposure"]);
    assert_eq!(card.differs[0].held, "37,100 \u{2013} 37,764");
    assert_eq!(card.differs[0].calibrated, "56,791 \u{2013} 59,903");
    assert_eq!(card.differs[1].held, "7");
    let planes = plane_count(56_791, 59_903, 14);
    assert!(
        card.plan.starts_with(&format!(
            "56,791 \u{2013} 59,903 \u{b7} step 14: {planes} planes, "
        )),
        "{}",
        card.plan
    );
    let bytes = 65_000_000 * (planes as u64 * 4);
    assert!(
        card.plan.contains(&style::gigabytes(bytes)),
        "{}",
        card.plan
    );
    assert!(
        card.plan
            .ends_with(&format!(" \u{b7} {} ISO 100", style::shutter_label(65546)))
    );
    assert_eq!(card.highlight, None);
    // The plan as the calibration gives it: nothing held against it.
    let mut taken = ready();
    taken["plan"]["start"] = json!(56_791);
    taken["plan"]["end"] = json!(59_903);
    taken["exposure"]["shutter"] = json!(65546);
    taken["plan"]["highlight"] =
        json!({"shutter":65546,"every":2,"first_plane":1,"last_plane":223,"shots":4});
    let s = snapshot(taken);
    let mut i = inputs(&s, &blockers);
    i.step = 14;
    i.pass.stage = "done";
    i.pass.values = super::super::measure::Calibrated {
        bounds: Some((56_791, 59_903)),
        step: Some(14),
        shutter: Some(65546),
        iso: None,
    };
    let card = review_card(&i).unwrap();
    assert!(card.differs.is_empty(), "{:?}", card.differs);
    assert_eq!(
        card.highlight.as_deref(),
        Some(
            format!(
                "Highlight groups every 2 planes at {}",
                style::shutter_label(65546)
            )
            .as_str()
        )
    );
    // Marks unset: the range is "not marked", not a range of zeros.
    let mut unmarked = ready();
    unmarked["start_set"] = json!(false);
    let s = snapshot(unmarked);
    let mut i = inputs(&s, &blockers);
    i.pass.stage = "done";
    i.pass.values.bounds = Some((56_791, 59_903));
    assert_eq!(review_card(&i).unwrap().differs[0].held, "not marked");
}

/// Lane step-offer, review round 2 (R1): while a Use's groups' spacing
/// stands, the card names it (and so offers Accept all); without one (the
/// option off) the card is as before.
#[test]
fn the_review_card_names_a_uses_groups_spacing_while_it_stands() {
    let mut taken = ready();
    taken["plan"]["start"] = json!(56_791);
    taken["plan"]["end"] = json!(59_903);
    taken["exposure"]["shutter"] = json!(65546);
    taken["plan"]["highlight"] =
        json!({"shutter":65546,"every":1,"first_plane":1,"last_plane":223,"shots":4});
    let s = snapshot(taken);
    let blockers = [];
    let mut i = inputs(&s, &blockers);
    i.step = 14;
    i.pass.stage = "done";
    i.pass.values = super::super::measure::Calibrated {
        bounds: Some((56_791, 59_903)),
        step: Some(14),
        shutter: Some(65546),
        iso: None,
    };
    assert!(review_card(&i).unwrap().differs.is_empty());
    i.pass.step_offer.spacing = Some((1, 2));
    let card = review_card(&i).unwrap();
    let d = &card.differs[..];
    assert_eq!(d.len(), 1, "{d:?}");
    assert_eq!(
        (
            d[0].field,
            d[0].what,
            d[0].held.as_str(),
            d[0].calibrated.as_str()
        ),
        (
            "spacing",
            "Highlight groups",
            "every plane",
            "every 2 planes"
        )
    );
}

/// U11: marks that already hold the in-focus range are not a difference,
/// and the card's plan keeps them (Accept all would not move them).
#[test]
fn marks_that_fit_the_in_focus_range_stay_on_the_card() {
    let s = snapshot(ready());
    let blockers = [];
    let mut i = inputs(&s, &blockers);
    i.calibration.result = json!({"width":45.0,"suggested_step":6,"survey":{"depth":{
        "in_focus_first":37112.0,"in_focus_last":37758.0,
        "suggested_start":37087,"suggested_end":37783}}});
    i.pass.stage = "done";
    i.pass.values = super::super::measure::Calibrated {
        bounds: Some((37_087, 37_783)),
        step: Some(6),
        shutter: Some(65544),
        iso: None,
    };
    assert_eq!(
        differing(&s, 7, &i.calibration.result, i.pass.values),
        ["step"]
    );
    let card = review_card(&i).unwrap();
    assert_eq!(card.differs.len(), 1);
    let planes = plane_count(37_100, 37_764, 6);
    assert!(
        card.plan.starts_with(&format!(
            "37,100 \u{2013} 37,764 \u{b7} step 6: {planes} planes"
        )),
        "{}",
        card.plan
    );
    // Marks short of the in-focus range are a difference.
    let mut short = ready();
    short["plan"]["end"] = json!(37_500);
    let s = snapshot(short);
    assert_eq!(
        differing(&s, 6, &i.calibration.result, i.pass.values),
        ["bounds"]
    );
}

/// The table's plane counts are exactly the host's `Plan::positions()`.
#[test]
fn plane_counts_match_the_hosts_positions() {
    for (start, end) in [
        (37_100, 37_764),
        (37_764, 37_100),
        (500, 500),
        (0, 65_535),
        (1000, 1001),
    ] {
        for step in [1, 2, 5, 7, 10, 16, 64, 999] {
            let plan = strehl_capture::model::Plan {
                start,
                end,
                step,
                ..Default::default()
            };
            if let Ok(p) = plan.positions() {
                assert_eq!(
                    plane_count(start, end, step),
                    p.len(),
                    "{start}..{end} step {step}"
                );
            }
        }
    }
}

#[test]
fn lines_say_what_the_rig_test_shot_and_calibration_found() {
    let s = snapshot(ready());
    assert_eq!(rig_summary(&s), "A7CR on · USB 5 Gbit/s · light 41 W");
    let mut off = ready();
    off["connected"] = json!(false);
    assert!(rig_summary(&snapshot(off)).starts_with("Camera not connected"));
    let levels = RawLevels {
        path: "frame-000001.ARW".into(),
        camera: "ILCE-7CR".into(),
        iso: Some(100.0),
        black: 512.0,
        white: 15360.0,
        samples: 10,
        clipped_share: 0.0,
        shadow_level: 0.012,
        median_level: 0.2,
        highlight_level: 0.9,
        colours: [crate::capture_workspace::test_shot::ColourLevels {
            highlight_level: 0.9,
            ..Default::default()
        }; 3],
        brightest: 1,
        in_subject: false,
    };
    let line = test_shot_sentence(&TestShotView {
        stage: "done",
        levels: Some(levels),
        exposure: None,
        apertures: None,
        taken: None,
        error: None,
    })
    .unwrap();
    assert_eq!(
        line,
        "Test shot read from the RAW: nothing clipped, green brightest at 90 %, shadows at 1.2 % of full scale"
    );
    let view = CalibrationView {
        stage: "done",
        result: calibrated(),
        ..Default::default()
    };
    assert_eq!(
        calibration_sentence(&view, 7),
        "Calibrated · any point is sharp in 7 planes"
    );
    let waiting = CalibrationView {
        stage: "capturing",
        gives_up_in: Some(std::time::Duration::from_secs(300)),
        ..Default::default()
    };
    assert_eq!(
        calibration_sentence(&waiting, 7),
        "Calibrating: capturing · gives up in 300 s"
    );
    let rows = step_rows(&s, 7, 500, &calibrated());
    let summary = strip_summary(&s, &rows);
    assert!(summary.starts_with("96 planes · 384 RAWs · "), "{summary}");
    let (ends, disk) = footer_lines(&s, &rows);
    assert!(ends.is_some());
    assert_eq!(disk, "371 GB free · needs up to 64.7 GB");
    // The host's program: the camera's warm-up wait and the sentinels end
    // the stack later than its planes alone (rig, 2026-12-07: "Ends about"
    // left the wait out).
    let planes = rows.iter().find(|r| r.current).unwrap().seconds.unwrap();
    assert_eq!(seconds_to_end(&s, &rows), Some(planes));
    let mut s = s;
    s.host.program = Some(crate::capture_client::host::ProgramState {
        sentinel_seconds: Some(51.0),
        warm_up_wait_s: Some(600.0),
        ..Default::default()
    });
    assert_eq!(seconds_to_end(&s, &rows), Some(planes + 651.0));
}

thread_local! {
    static CLOCK: std::cell::Cell<f64> = const { std::cell::Cell::new(0.0) };
}

fn frame(
    ctx: &egui::Context,
    view: &mut PlanView,
    input: &PlanInputs<'_>,
    _time: f64,
    events: Vec<Event>,
) -> (FullOutput, Vec<PlanIntent>) {
    let time = CLOCK.with(|c| {
        c.set(c.get() + 0.05);
        c.get()
    });
    let mut intents = Vec::new();
    let raw = RawInput {
        // Tall enough for every step with the Calibrate step above Depth.
        screen_rect: Some(Rect::from_min_size(Pos2::ZERO, egui::vec2(348.0, 1400.0))),
        time: Some(time),
        events,
        ..Default::default()
    };
    let palette = CapturePalette::default();
    let out = ctx.run(raw, |ctx| {
        egui::CentralPanel::default()
            .frame(egui::Frame::NONE)
            .show(ctx, |ui| intents = view.show(ui, input, &palette));
    });
    (out, intents)
}

fn text_at(out: &FullOutput, label: &str) -> Option<Pos2> {
    out.shapes.iter().find_map(|s| match &s.shape {
        egui::Shape::Text(t) if t.galley.text() == label => Some(t.visual_bounding_rect().center()),
        _ => None,
    })
}

fn click(
    ctx: &egui::Context,
    view: &mut PlanView,
    input: &PlanInputs<'_>,
    label: &str,
) -> Vec<PlanIntent> {
    let (out, _) = frame(ctx, view, input, 0.0, vec![]);
    let at = text_at(&out, label).unwrap_or_else(|| panic!("{label} is not drawn"));
    let mut all = Vec::new();
    for (i, events) in [
        vec![
            Event::PointerMoved(at),
            Event::PointerButton {
                pos: at,
                button: PointerButton::Primary,
                pressed: true,
                modifiers: Default::default(),
            },
        ],
        vec![Event::PointerButton {
            pos: at,
            button: PointerButton::Primary,
            pressed: false,
            modifiers: Default::default(),
        }],
    ]
    .into_iter()
    .enumerate()
    {
        all.extend(frame(ctx, view, input, 0.1 * (i + 1) as f64, events).1);
    }
    all
}

/// A ready plan starts on a click; the test shot, the marks, a table row
/// and a switch each say what they ask.
#[test]
fn clicks_become_intents() {
    let ctx = egui::Context::default();
    crate::theme::install(&ctx);
    let s = snapshot(ready());
    let input = inputs(&s, &[]);
    let mut view = PlanView::default();
    assert_eq!(
        click(&ctx, &mut view, &input, "Start stack"),
        [PlanIntent::Start]
    );
    assert_eq!(
        click(&ctx, &mut view, &input, "Test shot"),
        [PlanIntent::TestShot]
    );
    assert_eq!(
        click(&ctx, &mut view, &input, "Mark start here"),
        [PlanIntent::MarkStart]
    );
    assert_eq!(
        click(&ctx, &mut view, &input, "Mark end here"),
        [PlanIntent::MarkEnd]
    );
    assert_eq!(
        click(&ctx, &mut view, &input, "10"),
        [PlanIntent::SetStep(10)]
    );
    assert_eq!(
        click(
            &ctx,
            &mut view,
            &input,
            "Stack it when the capture finishes"
        ),
        [PlanIntent::SetStackWhenDone(false)]
    );
    // The step's title and its button both read "Calibrate": the button is
    // the one at the right.
    let (out, _) = frame(&ctx, &mut view, &input, 0.0, vec![]);
    let at = out
        .shapes
        .iter()
        .filter_map(|s| match &s.shape {
            egui::Shape::Text(t) if t.galley.text() == "Calibrate" => {
                Some(t.visual_bounding_rect().center())
            }
            _ => None,
        })
        .max_by(|a, b| a.x.total_cmp(&b.x))
        .expect("the Calibrate button");
    let press = |pressed| Event::PointerButton {
        pos: at,
        button: PointerButton::Primary,
        pressed,
        modifiers: Default::default(),
    };
    let mut got = frame(
        &ctx,
        &mut view,
        &input,
        0.0,
        vec![Event::PointerMoved(at), press(true)],
    )
    .1;
    got.extend(frame(&ctx, &mut view, &input, 0.0, vec![press(false)]).1);
    got.extend(frame(&ctx, &mut view, &input, 0.0, vec![]).1);
    assert_eq!(got, [PlanIntent::Calibrate]);
}

/// A blocked plan does not start; its blocker is on the Start button and
/// its step's numeral is not green.
#[test]
fn a_blocked_plan_does_not_start() {
    let ctx = egui::Context::default();
    crate::theme::install(&ctx);
    let mut state = ready();
    state["end_set"] = json!(false);
    let s = snapshot(state);
    let blockers = vec![Blocker {
        check: Check::EndMark,
        chip: "End mark",
        sentence: "Mark the end of the focus range".into(),
        fix: Some(Fix::MarkEnd),
    }];
    let input = inputs(&s, &blockers);
    let mut view = PlanView::default();
    assert!(click(&ctx, &mut view, &input, "Start stack").is_empty());
    let (out, _) = frame(&ctx, &mut view, &input, 1.0, vec![]);
    let color = |label: &str| {
        out.shapes.iter().find_map(|s| match &s.shape {
            egui::Shape::Text(t) if t.galley.text() == label => {
                Some(t.galley.job.sections[0].format.color)
            }
            _ => None,
        })
    };
    let palette = CapturePalette::default();
    assert_eq!(color("3"), Some(palette.ink3), "Depth is not ready");
    assert_eq!(color("1"), Some(palette.ok), "the rig is");
}

/// One frame at an inspector width, scrolled to the top.
fn frame_at(
    ctx: &egui::Context,
    view: &mut PlanView,
    input: &PlanInputs<'_>,
    width: f32,
    events: Vec<Event>,
) -> (FullOutput, Vec<PlanIntent>) {
    let time = CLOCK.with(|c| {
        c.set(c.get() + 0.05);
        c.get()
    });
    let mut intents = Vec::new();
    let raw = RawInput {
        screen_rect: Some(Rect::from_min_size(Pos2::ZERO, egui::vec2(width, 1400.0))),
        time: Some(time),
        events,
        ..Default::default()
    };
    let palette = CapturePalette::default();
    let out = ctx.run(raw, |ctx| {
        egui::CentralPanel::default()
            .frame(egui::Frame::NONE)
            .show(ctx, |ui| intents = view.show(ui, input, &palette));
    });
    (out, intents)
}

fn press_at(
    ctx: &egui::Context,
    view: &mut PlanView,
    input: &PlanInputs<'_>,
    at: Pos2,
) -> Vec<PlanIntent> {
    let press = |pressed| Event::PointerButton {
        pos: at,
        button: PointerButton::Primary,
        pressed,
        modifiers: Default::default(),
    };
    let mut all = frame_at(
        ctx,
        view,
        input,
        348.0,
        vec![Event::PointerMoved(at), press(true)],
    )
    .1;
    all.extend(frame_at(ctx, view, input, 348.0, vec![press(false)]).1);
    all
}

fn tested(highlight: f64) -> TestShotView {
    TestShotView {
        stage: "done",
        levels: Some(RawLevels {
            path: "frame-000001.ARW".into(),
            camera: "ILCE-7CR".into(),
            iso: Some(100.0),
            black: 512.0,
            white: 15360.0,
            samples: 10,
            clipped_share: 0.0,
            shadow_level: 0.012,
            median_level: 0.2,
            highlight_level: highlight,
            colours: [crate::capture_workspace::test_shot::ColourLevels {
                highlight_level: highlight,
                ..Default::default()
            }; 3],
            brightest: 1,
            in_subject: false,
        }),
        exposure: Some((100, 65544)),
        apertures: None,
        taken: None,
        error: None,
    }
}

/// Nothing the plan draws runs past the inspector, at its narrowest (300
/// px) and default width, with the rig settings open and a test shot read.
#[test]
fn nothing_runs_past_the_inspector() {
    let ctx = egui::Context::default();
    crate::theme::install(&ctx);
    let mut state = ready();
    state["suggestion"] = json!({"start":37000,"end":37764,"supported_tiles":20,"clipped":false});
    let s = snapshot(state);
    let mut input = inputs(&s, &[]);
    input.test_shot = tested(0.97);
    for width in [300.0, 348.0, 440.0] {
        let mut view = PlanView {
            rig_open: true,
            custom_step: "12".into(),
            ..Default::default()
        };
        frame_at(&ctx, &mut view, &input, width, vec![]);
        let (out, _) = frame_at(&ctx, &mut view, &input, width, vec![]);
        let mut seen = 0;
        for shape in &out.shapes {
            if let egui::Shape::Text(t) = &shape.shape {
                if t.galley.text().is_empty() {
                    continue;
                }
                seen += 1;
                let r = t.visual_bounding_rect();
                assert!(
                    r.right() <= width + 0.5 && r.left() >= -0.5,
                    "at {width}: '{}' runs past the inspector: {r:?}",
                    t.galley.text()
                );
            }
        }
        assert!(seen > 60, "the plan drew its text ({seen})");
    }
}

/// Nothing in the plan's column runs past its margin (16 px inside the
/// inspector), in the states the survey brings: its three exposure
/// choices, highlight groups, the subject's bounds and a stillness result,
/// with the rig settings shut and open. One row wider than the column
/// widens every full-width box after it (owner, 2026-11-24: "not all
/// (most) the containers ... get clipped outside the pane to the right").
#[test]
fn nothing_runs_past_the_plan_column() {
    let ctx = egui::Context::default();
    crate::theme::install(&ctx);
    let mut state = ready();
    state["suggestion"] = json!({"start":37000,"end":37764,"supported_tiles":20,"clipped":false});
    state["capabilities"] = json!({"test_shot":true,"exposure_check":true,"max_retakes":true,
        "queue_retakes":true,"new_plan":true,"subject":true,"exposure_tiers":true});
    state["exposure"]["shutter_options"] = json!([
        65561, 65556, 65551, 65546, 65544, 65540, 65538, 655370, 1310730
    ]);
    state["plan"]["subject"] = json!({"rings":[[[0.2,0.2],[0.8,0.2],[0.8,0.8],[0.2,0.8]]],
        "reference_focus":37500,"rate_ppm":null,"provenance":{"kind":"auto"}});
    state["plan"]["highlight"] = json!({"shutter":65561,"every":2,"first_plane":1,
        "last_plane":96,"shots":4});
    let s = snapshot(state);
    let mut input = inputs(&s, &[]);
    input.test_shot = tested(0.97);
    input.calibration = CalibrationView {
        stage: "done",
        gives_up_in: None,
        result: crate::capture_workspace::fixture::survey_result(),
        finished: None,
    };
    input.subject_depth = Some((37150, 37700));
    input.stillness = (
        "done",
        // The longest line the check writes (the rig's live series of
        // 2026-11-25, while the light was still warming the rig).
        Some("Moves 0.46 px within a second, mostly up-down; drift 1.4 px a minute. Exposures up to 1.1 s keep the blur under a quarter pixel. Still settling (a light switched on warms the rig for some minutes): check again before a long stack. 2 of 155 live frames left out.".into()),
    );
    for width in [300.0, 348.0, 440.0] {
        for rig_open in [false, true] {
            let mut view = PlanView {
                rig_open,
                custom_step: "12".into(),
                ..Default::default()
            };
            frame_at(&ctx, &mut view, &input, width, vec![]);
            let (out, _) = frame_at(&ctx, &mut view, &input, width, vec![]);
            let edge = width - 16.0 + 0.5;
            let mut seen = 0;
            let mut past = Vec::new();
            for shape in &out.shapes {
                let (what, r) = match &shape.shape {
                    egui::Shape::Text(t) if !t.galley.text().is_empty() => {
                        (t.galley.text().to_owned(), t.visual_bounding_rect())
                    }
                    // Boxes drawn in the column (fields, buttons, rows), not
                    // the panel's own fill and rules, which start at its edge.
                    egui::Shape::Rect(r) if r.rect.left() > 8.0 && r.rect.width() > 4.0 => {
                        ("a box".to_owned(), r.rect)
                    }
                    _ => continue,
                };
                seen += 1;
                if r.right() > edge {
                    past.push(format!("{what} to {:.1} at y {:.0}", r.right(), r.top()));
                }
            }
            assert!(
                past.is_empty(),
                "at {width} (rig {rig_open}), past the column's edge {edge}:
{}",
                past.join(
                    "
"
                )
            );
            assert!(seen > 80, "the plan drew its column ({seen})");
        }
    }
}

/// The rig's settings open from its step; the summary names them.
#[test]
fn the_rig_settings_open_from_the_rig_step() {
    let ctx = egui::Context::default();
    crate::theme::install(&ctx);
    let s = snapshot(ready());
    let input = inputs(&s, &[]);
    let mut view = PlanView::default();
    let (out, _) = frame_at(&ctx, &mut view, &input, 348.0, vec![]);
    assert!(text_at(&out, "Approach 128 · settle 500 ms · warm-up 5 s").is_some());
    let at = text_at(&out, "SETTINGS").expect("the Rig step's settings link");
    press_at(&ctx, &mut view, &input, at);
    assert!(view.rig_open);
    let (out, _) = frame_at(&ctx, &mut view, &input, 348.0, vec![]);
    for label in [
        "Approach",
        "Settle",
        "Exposure timeout",
        "Light warm-up",
        "Manage power",
        "Error correction",
    ] {
        assert!(text_at(&out, label).is_some(), "{label}");
    }
}

/// The exposure guidance applies its suggestion, and "What changes" opens
/// the comparison at its section.
#[test]
fn guidance_applies_and_opens_the_comparison() {
    let ctx = egui::Context::default();
    crate::theme::install(&ctx);
    let s = snapshot(ready());
    let mut input = inputs(&s, &[]);
    // 97 % at 1/8 s: 1/10 s keeps the highlights under 90 %.
    input.test_shot = tested(0.97);
    let mut view = PlanView::default();
    let (out, _) = frame_at(&ctx, &mut view, &input, 348.0, vec![]);
    let apply = text_at(&out, "APPLY").expect("the suggestion's action");
    assert_eq!(
        press_at(&ctx, &mut view, &input, apply),
        [PlanIntent::Exposure {
            iso: 100,
            shutter: 65546
        }]
    );
    let (out, _) = frame_at(&ctx, &mut view, &input, 348.0, vec![]);
    // The exposure guidance's own link: the first below its APPLY (the Depth
    // step's guidance has one too, above it).
    let more = out
        .shapes
        .iter()
        .filter_map(|s| match &s.shape {
            egui::Shape::Text(t) if t.galley.text() == "WHAT CHANGES" => {
                Some(t.visual_bounding_rect().center())
            }
            _ => None,
        })
        .filter(|p| p.y > apply.y)
        .min_by(|a, b| a.y.total_cmp(&b.y))
        .expect("the comparison link");
    assert_eq!(
        press_at(&ctx, &mut view, &input, more),
        [PlanIntent::OpenGuide(GuideTab::Exposure)]
    );
    assert_eq!(view.guide, Some(GuideTab::Exposure));
}

/// A typed step shows what it gives in the table's last row and is chosen
/// with Enter or its link; letters are not kept.
#[test]
fn a_typed_step_is_previewed_and_chosen() {
    let ctx = egui::Context::default();
    crate::theme::install(&ctx);
    let s = snapshot(ready());
    let input = inputs(&s, &[]);
    let mut view = PlanView {
        custom_step: "12".into(),
        ..Default::default()
    };
    let (out, _) = frame_at(&ctx, &mut view, &input, 348.0, vec![]);
    // 664 units at 12: 57 planes, as the host counts them.
    let planes = plane_count(37_100, 37_764, 12).to_string();
    assert_eq!(planes, "57");
    assert!(text_at(&out, &planes).is_some(), "the typed row's planes");
    let link = text_at(&out, "USE STEP 12").expect("the typed step's link");
    assert_eq!(
        press_at(&ctx, &mut view, &input, link),
        [PlanIntent::SetStep(12)]
    );
    // Typed with Enter.
    let field = text_at(&out, "12").expect("the typed step");
    press_at(&ctx, &mut view, &input, field);
    let key = |key| Event::Key {
        key,
        physical_key: None,
        pressed: true,
        repeat: false,
        modifiers: Default::default(),
    };
    frame_at(
        &ctx,
        &mut view,
        &input,
        348.0,
        vec![key(egui::Key::End), Event::Text("x4".into())],
    );
    assert_eq!(view.custom_step, "124", "digits only");
    let (_, sent) = frame_at(&ctx, &mut view, &input, 348.0, vec![key(egui::Key::Enter)]);
    assert_eq!(sent, [PlanIntent::SetStep(124)]);
}

/// Enter that ends typing in a field is the field's: the station, which
/// reads Ctrl+Enter after the plan as Start stack, does not see it.
#[test]
fn enter_in_a_field_is_not_start() {
    let ctx = egui::Context::default();
    crate::theme::install(&ctx);
    let s = snapshot(ready());
    let input = inputs(&s, &[]);
    let mut view = PlanView {
        custom_step: "12".into(),
        ..Default::default()
    };
    let (out, _) = frame_at(&ctx, &mut view, &input, 348.0, vec![]);
    let field = text_at(&out, "12").unwrap();
    press_at(&ctx, &mut view, &input, field);
    let enter = Event::Key {
        key: egui::Key::Enter,
        physical_key: None,
        pressed: true,
        repeat: false,
        modifiers: Default::default(),
    };
    let palette = CapturePalette::default();
    let mut station_saw_enter = None;
    let _ = ctx.run(
        RawInput {
            screen_rect: Some(Rect::from_min_size(Pos2::ZERO, egui::vec2(348.0, 1400.0))),
            events: vec![enter],
            ..Default::default()
        },
        |ctx| {
            egui::CentralPanel::default()
                .frame(egui::Frame::NONE)
                .show(ctx, |ui| {
                    let sent = view.show(ui, &input, &palette);
                    assert_eq!(sent, [PlanIntent::SetStep(12)]);
                    // What the station reads next.
                    station_saw_enter = Some(ui.input(|i| i.key_pressed(egui::Key::Enter)));
                });
        },
    );
    assert_eq!(station_saw_enter, Some(false));
}

/// Plan X3: highlight groups' default shutter is about four stops shorter,
/// from the camera's own list; the plan's time includes their groups at
/// the planes that take one, and the row offers them only to a host that
/// takes them.
#[test]
fn highlight_groups_are_offered_and_counted() {
    // 1/8 s (65544) with 1/125 and 1/500 offered: four stops is 1/128.
    let options = [65544u64, 65661, 66036];
    assert_eq!(shorter_shutter(&options, 65544, 4.0), Some(65661));
    let plain = snapshot(ready());
    let base = stack_seconds(&plain, 96, 500).unwrap();
    let mut state = ready();
    state["plan"]["highlight"] =
        json!({"shutter":65661,"every":2,"first_plane":1,"last_plane":4294967295u64,"shots":4});
    let with = snapshot(state.clone());
    let h = with.host.plan.as_ref().unwrap().highlight.unwrap();
    assert_eq!(highlight_planes(96, &h), 48);
    let group = strehl_capture::timing::highlight_group(65661, 4).unwrap();
    let extra = stack_seconds(&with, 96, 500).unwrap() - base;
    assert!((extra - 48.0 * group.as_secs_f64()).abs() < 1e-6, "{extra}");
    // The row: only for a host with exposure tiers; a click asks for them.
    let ctx = egui::Context::default();
    crate::theme::install(&ctx);
    let mut view = PlanView::default();
    let (out, _) = frame(&ctx, &mut view, &inputs(&plain, &[]), 0.0, vec![]);
    assert!(text_at(&out, "Every 2nd").is_none(), "an older host");
    state["capabilities"] = json!({"exposure_tiers":true});
    state["plan"].as_object_mut().unwrap().remove("highlight");
    let tiers = snapshot(state);
    let intents = click(&ctx, &mut view, &inputs(&tiers, &[]), "Every 2nd");
    assert!(
        intents.contains(&PlanIntent::SetHighlight(Some((2, 66036))))
            || intents
                .iter()
                .any(|i| matches!(i, PlanIntent::SetHighlight(Some((2, _))))),
        "{intents:?}"
    );
}

/// Plan S4: Auto's sharp range is offered as the bounds with half the
/// calibrated width each side (50 units: 25), with the planes it saves
/// against the marks; once marked, the offer has no action.
#[test]
fn the_subjects_depth_is_offered_as_bounds() {
    let s = snapshot(ready());
    let mut input = inputs(&s, &[]);
    input.subject_depth = Some((37_300, 37_500));
    assert_eq!(subject_bounds(&input), Some((37_275, 37_525)));
    let line = subject_bounds_line(&input).unwrap();
    assert!(
        line.text.contains("fewer planes than the marks"),
        "{}",
        line.text
    );
    assert_eq!(
        line.action.map(|a| a.1),
        Some(PlanIntent::UseSubjectBounds(37_275, 37_525))
    );
    let mut marked = ready();
    marked["plan"]["start"] = json!(37_275);
    marked["plan"]["end"] = json!(37_525);
    let s = snapshot(marked);
    let mut input = inputs(&s, &[]);
    input.subject_depth = Some((37_300, 37_500));
    assert!(subject_bounds_line(&input).unwrap().action.is_none());
}

/// Plan X1: the two-shutter survey takes the dense cluster at the base
/// shutter and 12 positions over the whole range at the base then the short
/// one, all in the capture direction (the host refuses another order).
#[test]
fn the_calibration_survey_takes_two_shutters_in_capture_order() {
    use super::super::tools::{SPREAD_PLANES, SURVEY_PLANES, two_shutter_survey};
    for (start, end) in [(37_100u16, 37_764u16), (37_764, 37_100)] {
        let (positions, shutters) = two_shutter_survey(start, end, 65544, 65661, (0, u16::MAX));
        assert_eq!(positions.len(), SURVEY_PLANES + 2 * SPREAD_PLANES);
        assert_eq!(positions.len(), shutters.len());
        let up = start < end;
        assert!(
            positions
                .windows(2)
                .all(|w| if up { w[0] <= w[1] } else { w[0] >= w[1] })
        );
        assert_eq!(
            shutters.iter().filter(|s| **s == 65661).count(),
            SPREAD_PLANES
        );
        // Each short shot follows its long one at the same position.
        for (i, s) in shutters.iter().enumerate() {
            if *s == 65661 {
                assert_eq!(positions[i - 1], positions[i]);
                assert_eq!(shutters[i - 1], 65544);
            }
        }
        assert!(positions.contains(&37_100) && positions.contains(&37_764));
    }
}

/// Plan X2: the calibration's advice is three rows, the suggested first;
/// using the highlight pass asks for its base shutter and short groups.
#[test]
fn the_calibrations_advice_is_offered_three_ways() {
    let s = snapshot(ready());
    let mut input = inputs(&s, &[]);
    input.calibration.result = json!({"width":50.0,"suggested_step":7,"survey":{
        "census":{"top":4.2},
        "advice":{"suggested":"highlight_pass",
            "highlight_pass":{"base_code":65546,"short_code":65661},
            "protect":{"code":65661},
            "accept":{"code":65546,"pinned_sites_per_plane":4700.0}}}});
    let ctx = egui::Context::default();
    crate::theme::install(&ctx);
    let mut view = PlanView::default();
    let (out, _) = frame(&ctx, &mut view, &input, 0.0, vec![]);
    assert!(text_at(&out, "From the calibration").is_some());
    let intents = click(&ctx, &mut view, &input, "Highlight pass");
    assert!(
        intents.contains(&PlanIntent::UseAdvice {
            shutter: 65546,
            highlight: Some(65661),
            ladder: Vec::new(),
            every: 2,
        }),
        "{intents:?}"
    );
    let intents = click(&ctx, &mut view, &input, "Protect highlights");
    assert!(intents.contains(&PlanIntent::UseAdvice {
        shutter: 65661,
        highlight: None,
        ladder: Vec::new(),
        every: 2,
    }));
    // Survey N15: a ladder is offered (suggested in the highlight pass's
    // place) only by a host that takes it, and asks for its shutters.
    let mut laddered = json!({"width":50.0,"suggested_step":7,"survey":{
        "census":{"top":4.2},
        "advice":{"suggested":"highlight_pass",
            "highlight_pass":{"base_code":65546,"short_code":65661},
            "protect":{"code":65661},
            "accept":{"code":65546,"pinned_sites_per_plane":4700.0},
            "ladder":{"codes":[65546 + 30, 65661],"seconds":[0.03, 0.008],"base_s":0.1,
                "floor":50.0,"below_floor_one":5200.0,"below_floor":300.0,
                "median_snr_one":24.0,"median_snr":71.0,
                "histogram":{"lo_stops":-0.415,"step_stops":0.25,"counts":[900.0,600.0,200.0,40.0,3.0]}}}}});
    input.calibration.result = laddered.clone();
    let mut view = PlanView::default();
    let (out, _) = frame(&ctx, &mut view, &input, 0.0, vec![]);
    assert!(text_at(&out, "Exposure ladder").is_none(), "an older host");
    let mut ready_ladder = ready();
    ready_ladder["capabilities"]["highlight_ladder"] = json!(true);
    let s2 = snapshot(ready_ladder);
    let mut input2 = inputs(&s2, &[]);
    laddered["survey"]["advice"]["ladder"]["codes"] = json!([65576, 65661]);
    input2.calibration.result = laddered;
    let mut view = PlanView::default();
    let _ = frame(&ctx, &mut view, &input2, 0.0, vec![]);
    let intents = click(&ctx, &mut view, &input2, "Exposure ladder");
    assert!(
        intents.contains(&PlanIntent::UseAdvice {
            shutter: 65546,
            highlight: Some(65576),
            ladder: vec![65661],
            every: 2,
        }),
        "{intents:?}"
    );
}

/// The calibration survey's in-focus range (spec 5.2) is read from
/// `survey.depth`; a side the subject reaches has no suggestion.
#[test]
fn the_calibrations_in_focus_range_is_read_from_the_survey() {
    let r = json!({"survey":{"depth":{"in_focus_first":32374.0,"in_focus_last":33174.0,
        "reaches_first":false,"reaches_last":false,"suggested_start":32349.0,"suggested_end":33199.0}}});
    let f = in_focus(&r).unwrap();
    assert_eq!((f.start, f.end), (Some(32349), Some(33199)));
    assert!(!f.reaches_first && !f.reaches_last);
    let past = json!({"survey":{"depth":{"in_focus_first":60830.0,"in_focus_last":62800.0,
        "reaches_first":true,"reaches_last":true}}});
    let f = in_focus(&past).unwrap();
    assert_eq!((f.start, f.end), (None, None));
    assert!(f.reaches_last);
    // A focus-step calibration, or the earlier survey, has none.
    assert_eq!(in_focus(&json!({"width":48.0})), None);
    assert_eq!(
        in_focus(&json!({"survey":{"depth":{"first_focus":32062.0,"last_focus":33262.0}}})),
        None
    );
}

/// A subject still in focus at the survey's last frame is said so, with a
/// pass whose window lies past that end.
#[test]
fn a_subject_past_the_survey_offers_to_search_further() {
    let s = snapshot(ready());
    let mut input = inputs(&s, &[]);
    input.calibration.result = json!({"survey":{"depth":{"in_focus_first":37_200.0,
        "in_focus_last":37_900.0,"reaches_first":false,"reaches_last":true,
        "suggested_start":37_170.0}}});
    let line = in_focus_line(&input).unwrap();
    assert!(
        line.text
            .contains("Still in focus at the survey's last frame"),
        "{}",
        line.text
    );
    assert_eq!(
        line.action.map(|a| a.1),
        Some(PlanIntent::SearchFurther(40_400))
    );
}

/// Owner, 2026-12-07: "the dropdown looked broken though (smooshed
/// width-wise)". The aperture and shutter lists, long enough to scroll,
/// came out about 38 px wide with every value broken after each character
/// (offscreen `plan+picker-aperture` at 1440 px). Every list is now at least
/// its field's width; the ISO list, too short to scroll, kept its values whole
/// but was narrower than its field (60 px under 87).
#[test]
fn a_picker_list_is_as_wide_as_its_field() {
    let palette = CapturePalette::default();
    let apertures: Vec<u64> = vec![
        560, 630, 710, 800, 900, 1000, 1100, 1300, 1400, 1600, 1800, 2000, 2200,
    ];
    let isos: Vec<u64> = vec![100, 200, 400];
    for (id, options, label) in [
        (
            "test-aperture",
            &apertures,
            super::super::aperture::f_label as fn(u64) -> String,
        ),
        ("test-iso", &isos, style::iso_label as fn(u64) -> String),
    ] {
        let ctx = egui::Context::default();
        crate::theme::install(&ctx);
        egui::Popup::open_id(&ctx, egui::Id::new(id));
        let width = 96.0;
        let mut last = None;
        for frame in 0..4 {
            last = Some(ctx.run(
                RawInput {
                    screen_rect: Some(Rect::from_min_size(Pos2::ZERO, egui::vec2(348.0, 900.0))),
                    time: Some(f64::from(frame) / 60.0),
                    ..Default::default()
                },
                |ctx| {
                    egui::CentralPanel::default()
                        .frame(egui::Frame::NONE)
                        .show(ctx, |ui| {
                            let _ = picker(
                                ui,
                                id,
                                width,
                                "value",
                                options,
                                Some(options[3.min(options.len() - 1)]),
                                label,
                                true,
                                &palette,
                            );
                        });
                },
            ));
        }
        let list = ctx
            .memory(|m| m.area_rect(egui::Id::new(id)))
            .expect("the list is open");
        assert!(
            list.width() >= width - 0.5,
            "{id}: list {:.1} px wide under a {width} px field",
            list.width()
        );
        // Every value the list draws is on one line.
        let labels: Vec<String> = options.iter().map(|&o| label(o)).collect();
        let drawn: Vec<(String, usize)> = last
            .unwrap()
            .shapes
            .iter()
            .filter_map(|s| match &s.shape {
                egui::Shape::Text(t) => Some((t.galley.text().to_owned(), t.galley.rows.len())),
                _ => None,
            })
            .filter(|(t, _)| labels.contains(t))
            .collect();
        assert!(drawn.len() >= 3, "{id}: {drawn:?}");
        assert!(
            drawn.iter().all(|(_, rows)| *rows == 1),
            "{id}: values broken over lines: {drawn:?}"
        );
    }
}

/// The plan's minutes against the owner's own captures of 2026-12-02 to
/// 12-07 (their journals, read only by lane step-thin's
/// `journal_cadence.py`; the numbers are copied here): within 10 %.
#[test]
fn the_plans_minutes_match_the_owners_journals() {
    let captures: [(&str, usize, u64, &[u64], f64); 3] = [
        ("butterfly 12-07", 99, 655370, &[65546, 65636], 1152.896),
        ("scarab 12-05", 135, 262154, &[65551], 993.037),
        ("golden beetle 12-02", 182, 1638410, &[65566], 2956.924),
    ];
    for (name, planes, base, groups, measured) in captures {
        let mut state = ready();
        state["power"]["manage_stack"] = json!(false);
        let mut h = json!({"shutter":groups[0],"every":2,"first_plane":1,
            "last_plane":4294967295u64,"shots":4});
        if let Some(g) = groups.get(1) {
            h["shorter"] = json!(g);
        }
        state["plan"]["highlight"] = h;
        let s = snapshot(state);
        let model = stack_seconds_at(&s, planes, 500, base).unwrap();
        let error = model / measured - 1.0;
        assert!(
            error.abs() < 0.10,
            "{name}: {model:.0} s against {measured:.0} s"
        );
    }
}
