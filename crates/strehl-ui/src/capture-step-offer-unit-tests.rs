//! Lane step-offer: the option's file, the line's words and what Use sends.
use serde_json::json;

use super::*;
use crate::capture_client::Snapshot;

#[test]
fn a_missing_file_is_off_and_unknown_fields_survive_a_save() {
    let dir = tempfile::tempdir().unwrap();
    let path = Setting::path(&dir.path().join("capture.json"));
    assert_eq!(path.file_name().unwrap(), FILE);
    let (s, error) = Setting::load(&path);
    assert_eq!((s.offer, error), (false, None));
    assert!(!path.exists(), "loading writes nothing");
    std::fs::write(&path, r#"{"offer":true,"later":{"x":1}}"#).unwrap();
    let (mut s, error) = Setting::load(&path);
    assert_eq!((s.offer, error), (true, None));
    s.offer = false;
    s.save(&path).unwrap();
    let v: Value = serde_json::from_slice(&std::fs::read(&path).unwrap()).unwrap();
    assert_eq!(v, json!({"offer": false, "later": {"x": 1}}));
    // Unreadable: off, and the error names the file.
    for text in ["{not json", r#"{"offer":"yes"}"#] {
        std::fs::write(&path, text).unwrap();
        let (s, error) = Setting::load(&path);
        assert!(!s.offer);
        let e = error.unwrap();
        assert!(e.contains(FILE) && e.contains("not offered"), "{e}");
    }
}

#[test]
fn groups_are_spaced_no_wider_in_focus_and_a_finer_step_keeps_them() {
    assert_eq!(spaced(2, 8, 12), 1);
    assert_eq!(spaced(4, 8, 12), 2);
    assert_eq!(spaced(1, 8, 12), 1);
    assert_eq!(spaced(2, 12, 8), 2);
    assert_eq!(spaced(2, 8, 8), 2);
}

/// A host plan: Start and End, step, highlight groups every `every` planes
/// (none for 0), four shots at 1/2 s, settle 500 ms.
fn host(start: u16, end: u16, step: u16, every: u16) -> Snapshot {
    let highlight = (every > 0).then(|| {
        json!({"shutter": (1u64 << 16) | 15, "every": every, "first_plane": 1,
            "last_plane": u32::MAX, "shots": 4})
    });
    let mut s = Snapshot {
        online: true,
        observed: Some(std::time::Instant::now()),
        ..Default::default()
    };
    s.set_state(
        json!({"camera_revision":1,"plan_revision":1,"sequence_id":1,"phase":"ready",
        "connected":true,"busy":false,"editable":true,"position":start,
        "plan":{"start":start,"end":end,"step":step,"settle_ms":500,"approach":128,
            "capture_timeout_s":120,"highlight":highlight},
        "start_set":true,"end_set":true,"shots_per_plane":4,
        "exposure":{"iso":100,"shutter":(1u64 << 16) | 2}}),
    );
    s
}

/// An offer from a calibration at step 8 that planned no groups (the
/// host's groups are spaced from step 8).
fn offer(step: u16, lo: u16, hi: u16) -> Offer {
    Offer {
        step,
        bounds: (lo, hi),
        today: 8,
        every: None,
        pass: None,
        answer: None,
    }
}

fn used(o: &Offer) -> Offer {
    Offer {
        answer: Some(Answer::Used),
        ..o.clone()
    }
}

#[test]
fn the_line_says_the_step_the_planes_each_end_the_groups_and_the_cost() {
    let s = host(24_083, 24_443, 8, 2);
    let o = offer(12, 24_053, 24_473);
    // The table's rule keeps all the detail up to step 9 here.
    let v = view(&o, &s, 0.0, Some(9)).unwrap();
    assert_eq!(v.state, State::Offered);
    assert_eq!(
        (v.use_label.as_str(), v.keep.as_str()),
        ("Use step 12", "Keep mine")
    );
    assert_eq!((v.planes, v.planes_now), (36, 46));
    // Review D7: each end by its own move (30 and 30), not the total (60).
    assert!(
        v.line.starts_with(
            "Step 12 still covers the measured depth: 36 planes instead of 46, Start 30 and End \
             30 units further out so the subject's ends are seen in focus, highlight groups on \
             every plane; the exposure is then kept as yours, about "
        ),
        "{}",
        v.line
    );
    // Review D8: the loss is not confined to bright areas.
    assert!(
        v.line.ends_with(
            ". It is coarser than the steps that keep all the detail (up to 9 here) and can cost \
             a little fine detail, most in the brightest areas."
        ),
        "{}",
        v.line
    );
    // The cost is said only past the table's rule; without a sharp depth,
    // against the plan's step.
    let v = view(&o, &s, 0.0, Some(12)).unwrap();
    assert!(
        !v.line.contains("coarser") && !v.line.contains("cost"),
        "{}",
        v.line
    );
    let v = view(&o, &s, 0.0, None).unwrap();
    assert!(
        v.line.ends_with(
            ". It is coarser than the plan's step and can cost a little fine detail, most in the \
             brightest areas."
        ),
        "{}",
        v.line
    );
    // No numbers of one experiment, and nothing of this house's set-up.
    for word in ["weevil", "%", "polaris", "A7", "f/"] {
        assert!(!v.line.contains(word), "{word}: {}", v.line);
    }
    // What Use sends: the ends moved out, the step, the groups' spacing.
    let c = change(&o, &s, 0.0).unwrap();
    assert_eq!(
        intents(&c),
        vec![
            PlanIntent::UseSubjectBounds(24_053, 24_473),
            PlanIntent::SetStep(12),
            PlanIntent::SetHighlightEvery(1),
        ]
    );
    // Unequal moves are said as they are; Start may be the higher mark.
    let s = host(24_100, 24_443, 8, 0);
    let v = view(&o, &s, 0.0, Some(9)).unwrap();
    assert!(
        v.line.contains("Start 47 and End 30 units further out"),
        "{}",
        v.line
    );
    let s = host(24_443, 24_100, 8, 0);
    let v = view(&o, &s, 0.0, Some(9)).unwrap();
    assert!(
        v.line.contains("Start 30 and End 47 units further out"),
        "{}",
        v.line
    );
    let s = host(24_053, 24_443, 8, 0);
    let v = view(&o, &s, 0.0, Some(9)).unwrap();
    assert!(
        v.line.contains(", End 30 units further out so"),
        "{}",
        v.line
    );
    // Marks already wider than the planner needs stay where they are, and
    // the line says so.
    let s = host(24_000, 24_500, 8, 0);
    let c = change(&o, &s, 0.0).unwrap();
    assert_eq!(c.bounds, None);
    assert_eq!(intents(&c), vec![PlanIntent::SetStep(12)]);
    let v = view(&o, &s, 0.0, Some(9)).unwrap();
    assert!(
        v.line.contains("Start and End stay where they are"),
        "{}",
        v.line
    );
}

/// The measured step not coarser than the plan's: finer, no line at all;
/// the same step, a line only when its ends must move, with no cost.
#[test]
fn a_measured_step_not_coarser_than_the_plans_is_not_offered_as_one() {
    let o = offer(12, 24_053, 24_473);
    for step in [13, 16, 20] {
        let s = host(24_083, 24_443, step, 2);
        assert_eq!(view(&o, &s, 0.0, Some(9)), None, "plan step {step}");
    }
    let s = host(24_083, 24_443, 12, 0);
    let v = view(&o, &s, 0.0, Some(9)).unwrap();
    assert_eq!(v.state, State::Offered);
    assert!(
        v.line.starts_with(
            "Step 12 still covers the measured depth: 36 planes instead of 31, Start 30 and End \
             30 units further out so the subject's ends are seen in focus, "
        ),
        "{}",
        v.line
    );
    assert!(
        !v.line.contains("coarser") && !v.line.contains("cost"),
        "{}",
        v.line
    );
    assert_eq!(
        intents(&change(&o, &s, 0.0).unwrap()),
        vec![
            PlanIntent::UseSubjectBounds(24_053, 24_473),
            PlanIntent::SetStep(12)
        ]
    );
}

/// Review D3, D4: "in use" only after Use, while the plan is the offer; a
/// plan equal to the offer by hand (or the calibration's own step measured
/// again) has no line. Kept: none. Used, then changed by hand: offered.
#[test]
fn in_use_only_after_use_kept_and_moved_by_the_aperture() {
    let s = host(24_053, 24_473, 12, 1);
    let o = offer(12, 24_053, 24_473);
    assert_eq!(view(&o, &s, 0.0, Some(9)), None, "equal by hand: no line");
    let v = view(&used(&o), &s, 0.0, Some(9)).unwrap();
    assert_eq!(v.state, State::InUse);
    assert_eq!(v.line, "Step 12 from the measured depth.");
    let kept = Offer {
        answer: Some(Answer::Kept),
        ..o.clone()
    };
    assert_eq!(view(&kept, &s, 0.0, Some(9)), None);
    let s = host(24_053, 24_473, 9, 1);
    assert_eq!(
        view(&used(&o), &s, 0.0, Some(9)).unwrap().state,
        State::Offered
    );
    // Measured at another aperture: the ends move with the focus offset.
    let s = host(24_083, 24_443, 8, 0);
    let c = change(&o, &s, 15.0).unwrap();
    assert_eq!(c.bounds, Some((24_068, 24_488)));
}

/// Review D2: the groups are spaced from the calibration's step, not the
/// host's: after Use at step 12, groups put back every 2 planes are offered
/// again (every plane), not said in use; groups already as dense stay.
#[test]
fn the_groups_are_spaced_from_the_calibrations_step() {
    let o = Offer {
        every: Some(1),
        ..offer(12, 24_053, 24_473)
    };
    let s = host(24_053, 24_473, 12, 2);
    let v = view(&used(&o), &s, 0.0, Some(9)).unwrap();
    assert_eq!(v.state, State::Offered);
    assert!(
        v.line.contains("highlight groups on every plane"),
        "{}",
        v.line
    );
    assert_eq!(
        intents(&change(&o, &s, 0.0).unwrap()),
        vec![PlanIntent::SetStep(12), PlanIntent::SetHighlightEvery(1)]
    );
    let s = host(24_053, 24_473, 12, 1);
    assert_eq!(
        view(&used(&o), &s, 0.0, Some(9)).unwrap().state,
        State::InUse
    );
}

/// A moved end never passes the lens's travel ends (the host's
/// `lens_travel`).
#[test]
fn a_moved_end_stays_inside_the_lens_travel() {
    let o = offer(12, 24_053, 24_473);
    let mut s = host(24_083, 24_443, 8, 0);
    let mut state = s.state.clone();
    state["lens_travel"] = json!({"near": 24_070, "far": 24_460, "lens": "a lens"});
    s.set_state(state);
    let c = change(&o, &s, 0.0).unwrap();
    assert_eq!(c.bounds, Some((24_070, 24_460)));
    assert_eq!(c.ends, (24_070, 24_460));
    // Review round 2, R3: each end the travel stops short says so, and the
    // line does not say the subject's ends are seen in focus.
    let v = view(&o, &s, 0.0, Some(9)).unwrap();
    assert!(
        v.line.contains(
            "Start 13 of the 30 units further out it needs, as the lens's travel ends there, \
             End 17 of the 30 units further out it needs, as the lens's travel ends there"
        ) && !v.line.contains("seen in focus"),
        "{}",
        v.line
    );
    // One end short, the other in full: neither is said to be in focus.
    let mut s = host(24_083, 24_443, 8, 0);
    let mut state = s.state.clone();
    state["lens_travel"] = json!({"near": 24_070, "far": 30_000, "lens": "a lens"});
    s.set_state(state);
    let v = view(&o, &s, 0.0, Some(9)).unwrap();
    assert!(
        v.line.contains(
            "Start 13 of the 30 units further out it needs, as the lens's travel ends there, \
             End 30 units further out,"
        ) && !v.line.contains("seen in focus"),
        "{}",
        v.line
    );
    // A mark already at the travel's end.
    let mut s = host(24_070, 24_443, 8, 0);
    let mut state = s.state.clone();
    state["lens_travel"] = json!({"near": 24_070, "far": 30_000, "lens": "a lens"});
    s.set_state(state);
    let v = view(&o, &s, 0.0, Some(9)).unwrap();
    assert!(
        v.line.contains(
            "Start cannot move the 17 units out it needs, as the lens's travel ends there, \
             End 30 units further out,"
        ),
        "{}",
        v.line
    );
    // Marks already past the travel's ends are never moved in.
    let mut s = host(24_000, 24_500, 8, 0);
    let mut state = s.state.clone();
    state["lens_travel"] = json!({"near": 24_070, "far": 24_460, "lens": "a lens"});
    s.set_state(state);
    assert_eq!(change(&o, &s, 0.0).unwrap().bounds, None);
}

#[test]
fn without_marks_the_line_names_start_and_end() {
    let mut s = host(0, 0, 8, 0);
    let mut state = s.state.clone();
    state["start_set"] = json!(false);
    state["end_set"] = json!(false);
    s.set_state(state);
    let v = view(&offer(12, 24_053, 24_473), &s, 0.0, Some(9)).unwrap();
    assert!(v.line.contains("Start 24,053 and End 24,473"), "{}", v.line);
}
