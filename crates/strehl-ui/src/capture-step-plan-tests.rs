use serde_json::json;

use super::super::measure::{self, Held};
use super::super::plan::PlanIntent;
use super::super::plan_settings::{PlanSettings, StepRule};
use super::*;

/// Sony codes: numerator << 16 | denominator.
fn code(n: u64, d: u64) -> u64 {
    (n << 16) | d
}

/// A survey's `step.coherent` as the estimator writes it: three bands, the
/// finest with signal `finest`, widths per band (`None`: not fitted).
fn coherent(finest: Option<usize>, widths: [Option<f64>; 3], offered: Option<u32>) -> Value {
    let bands: Vec<Value> = widths
        .iter()
        .enumerate()
        .map(|(b, w)| {
            json!({"lo": 0.06 * (b as f64 + 1.0), "hi": 0.06 * (b as f64 + 2.0), "width": w,
                   "signal": finest.is_some_and(|f| b <= f)})
        })
        .collect();
    json!({"positions": 40, "tiles": 20, "bands": bands, "finest_band": finest,
           "width": finest.and_then(|f| widths[f]), "step_offered": offered, "notes": []})
}

#[test]
fn the_step_is_six_tenths_of_the_finest_width() {
    // The butterfly's W3 (21.1 units, f/8): 12 where the estimator offers 9.
    let c = coherent(Some(2), [Some(41.6), Some(27.0), Some(21.1)], Some(9));
    let s = choose(&c, 8, Some(780)).unwrap();
    assert_eq!(
        (s.step, s.today, s.band, s.fallback, s.bound.clone()),
        (12, 8, 2, false, None)
    );
    // The scarab (18.2): 10.
    let c = coherent(Some(2), [Some(32.6), Some(22.6), Some(18.2)], Some(8));
    assert_eq!(choose(&c, 6, Some(801)).unwrap().step, 10);
    // A width that supports a finer step than today's gives it (more planes).
    let c = coherent(Some(2), [Some(20.0), Some(14.0), Some(10.0)], Some(4));
    let s = choose(&c, 8, Some(400)).unwrap();
    assert_eq!((s.step, s.bound), (6, None));
}

#[test]
fn a_fallback_band_is_bounded_by_the_finer_band_or_today() {
    // W3 had too little signal; its width was still fitted: 0.6 x 21.1 = 12,
    // not 0.6 x 27.0 = 16.
    let c = coherent(Some(1), [Some(41.6), Some(27.0), Some(21.1)], Some(12));
    let s = choose(&c, 8, Some(780)).unwrap();
    assert!(s.fallback);
    assert_eq!((s.step, s.finer), (12, Some(21.1)));
    assert_eq!(s.bound, Some(Bound::FinerBand { width: 21.1 }));
    // W3 not fitted at all: never coarser than today's step.
    let c = coherent(Some(1), [Some(41.6), Some(27.0), None], Some(12));
    let s = choose(&c, 8, Some(780)).unwrap();
    assert_eq!(
        (s.step, s.bound.clone(), s.finer),
        (8, Some(Bound::Today), None)
    );
    // ... and a finer step than today's from the fallback band stands.
    let c = coherent(Some(1), [Some(20.0), Some(10.0), None], Some(4));
    assert_eq!(choose(&c, 8, None).unwrap().step, 6);
    // Only W1 with signal: bounded by the finest fitted width above it (W3),
    // not only the next band (review hardening).
    let c = coherent(Some(0), [Some(41.6), Some(27.0), Some(21.1)], Some(18));
    let s = choose(&c, 8, None).unwrap();
    assert_eq!(
        (s.step, s.bound),
        (12, Some(Bound::FinerBand { width: 21.1 }))
    );
}

#[test]
fn the_estimators_refusal_and_a_missing_width_keep_todays_step() {
    let mut c = coherent(Some(2), [Some(41.6), Some(27.0), Some(21.1)], None);
    c["notes"] = json!(["no step offered: only 3 tiles gave a width (10 needed)"]);
    let e = choose(&c, 8, None).unwrap_err();
    assert!(e.contains("only 3 tiles"), "{e}");
    assert!(choose(&json!(null), 8, None).is_err());
    assert!(choose(&coherent(None, [None, None, None], Some(9)), 8, None).is_err());
}

#[test]
fn a_coarser_step_keeps_at_least_seven_base_planes_as_a_last_resort() {
    assert_eq!(MIN_FRAMES, 7);
    // 60 units at 0.6 x 40 = 24 would be 4 base planes: held to 10 (7).
    let c = coherent(Some(2), [Some(80.0), Some(55.0), Some(40.0)], Some(18));
    let s = choose(&c, 6, Some(60)).unwrap();
    assert_eq!((s.step, s.floor), (10, true));
    assert_eq!(planes(60, s.step), MIN_FRAMES);
    // Never finer than today's for the floor.
    let s = choose(&c, 12, Some(60)).unwrap();
    assert_eq!((s.step, s.floor), (12, true));
    // Enough planes: no floor.
    assert!(!choose(&c, 6, Some(2000)).unwrap().floor);
}

/// A survey whose subject is in focus from `first` to `last` (no sweep
/// positions: no widening), and its depth flags.
fn subject(first: f64, last: f64) -> Value {
    json!({"depth": {"in_focus_first": first, "in_focus_last": last,
                     "reaches_first": false, "reaches_last": false}})
}

fn bounds(lo: u16, hi: u16, owner: bool) -> Option<Bounds> {
    Some(Bounds { lo, hi, owner })
}

fn kept(d: Decision) -> Option<String> {
    match d {
        Decision::Kept(s) => Some(s),
        Decision::Planned { .. } => None,
    }
}

#[test]
fn the_subjects_ends_need_two_steps_of_travel_at_the_new_step() {
    assert_eq!(PAST_FRAMES, 2);
    let plain = PlanIntent::UseAdvice {
        shutter: code(2, 5),
        highlight: None,
        ladder: Vec::new(),
        every: 2,
    };
    // The failing input (lane restore-short, night 5's D1 and P): Start and
    // End inside the subject (a 140-unit middle of a beetle in focus from
    // 62 500 to 62 900). With the owner's marks the plan keeps today's step
    // and says how far out to set them.
    let survey = subject(62_500.0, 62_900.0);
    let mut i = vec![PlanIntent::SetStep(20), plain.clone()];
    let k = kept(decide(
        &choice(9, 20),
        &survey,
        bounds(62_580, 62_720, true),
        &mut i,
        Some(2),
        Some(PACE),
    ))
    .unwrap();
    assert_eq!(
        k,
        "Step 9 kept, with today's highlight groups: step 20 needs Start at or below 62460 and End at or above 62940 for the subject's ends to be seen in focus; set them further out to use it"
    );
    assert_eq!(i, vec![PlanIntent::SetStep(9), plain.clone()]);
    // Enough travel with the owner's marks: planned, marks untouched.
    let survey = subject(1_100.0, 1_700.0);
    let mut i = vec![PlanIntent::SetStep(12), plain.clone()];
    let d = decide(
        &choice(6, 12),
        &survey,
        bounds(1_000, 1_800, true),
        &mut i,
        Some(2),
        Some(PACE),
    );
    assert_eq!(
        d,
        Decision::Planned {
            spans: Some((800, 800))
        }
    );
    // The calibration's own bounds too narrow at the new step: it widens
    // them (its own, not the owner's) and still saves time.
    let survey = subject(1_100.0, 1_700.0);
    let mut i = vec![
        PlanIntent::UseSubjectBounds(1_090, 1_710),
        PlanIntent::SetStep(12),
        plain.clone(),
    ];
    let d = decide(
        &choice(6, 12),
        &survey,
        bounds(1_090, 1_710, false),
        &mut i,
        Some(2),
        Some(PACE),
    );
    assert_eq!(
        d,
        Decision::Planned {
            spans: Some((620, 648))
        }
    );
    assert_eq!(i[0], PlanIntent::UseSubjectBounds(1_076, 1_724));
    let words = line(
        &choice(6, 12),
        Some((620, 648)),
        &i,
        Some(2),
        false,
        Some(PACE),
    );
    assert!(words.contains("; Start and End 28 units further out so the subject's ends are seen in focus; 55 planes instead of 105"), "{words}");
    // The subject reaches past the sweep, or no readout: not checked, kept.
    let mut reach = subject(1_100.0, 1_700.0);
    reach["depth"]["reaches_last"] = json!(true);
    let mut i = vec![PlanIntent::SetStep(12), plain.clone()];
    let k = kept(decide(
        &choice(6, 12),
        &reach,
        bounds(1_000, 1_800, false),
        &mut i,
        Some(2),
        Some(PACE),
    ))
    .unwrap();
    assert!(k.ends_with("the subject reaches past the calibration's sweep, so step 12 cannot be checked against the subject's ends"), "{k}");
    assert_eq!(i[0], PlanIntent::SetStep(6));
    let mut i = vec![PlanIntent::SetStep(12), plain.clone()];
    let k = kept(decide(
        &choice(6, 12),
        &json!({}),
        bounds(1_000, 1_800, false),
        &mut i,
        Some(2),
        Some(PACE),
    ))
    .unwrap();
    assert!(
        k.contains("the calibration did not read where the subject is in focus"),
        "{k}"
    );
    // The most cautious reading: half the sweep's spacing past each end.
    let mut swept = subject(1_100.0, 1_700.0);
    swept["depth"]["per_position"] = json!([
        [1_060.0, 0.0],
        [1_100.0, 3.0],
        [1_700.0, 3.0],
        [1_760.0, 0.0]
    ]);
    assert_eq!(subject_ends(&swept).unwrap(), (1_080.0, 1_730.0));
}

fn advice(every: u16) -> PlanIntent {
    PlanIntent::UseAdvice {
        shutter: code(2, 5),
        highlight: Some(code(1, 15)),
        ladder: Vec::new(),
        every,
    }
}

fn choice(today: u16, step: u16) -> StepChoice {
    StepChoice {
        step,
        today,
        width: 18.2,
        band: 2,
        fallback: false,
        finer: None,
        bound: None,
        floor: false,
    }
}

#[test]
fn highlight_groups_are_spaced_no_wider_in_focus_than_today() {
    // The owner's stacks (today every 2nd plane): butterfly 8 -> 12, scarab
    // 6 -> 10, golden beetle 7 -> 12: every plane, as "every plane" gave.
    for (today, step) in [(8, 12), (6, 10), (7, 12)] {
        let mut i = vec![PlanIntent::SetStep(step), advice(2)];
        assert_eq!(group_spacing(&choice(today, step), 2, &mut i), Some(1));
        assert_eq!(i[1], advice(1));
    }
    // A little coarser (7 -> 8): every 2nd plane would be 16 units apart
    // against 14 today, so every plane.
    let mut i = vec![advice(2)];
    assert_eq!(group_spacing(&choice(7, 8), 2, &mut i), Some(1));
    // Today every 4th plane at 6 (24 units): at 8, every 3rd (24 units).
    let mut i = vec![advice(4)];
    assert_eq!(group_spacing(&choice(6, 8), 4, &mut i), Some(3));
    assert_eq!(i[0], advice(3));
    // Not coarser: as planned.
    let mut i = vec![advice(2)];
    assert_eq!(group_spacing(&choice(6, 6), 2, &mut i), None);
    assert_eq!(i[0], advice(2));
    // No highlight groups: nothing to move.
    let plain = PlanIntent::UseAdvice {
        shutter: code(2, 5),
        highlight: None,
        ladder: Vec::new(),
        every: 2,
    };
    let mut i = vec![plain.clone()];
    assert_eq!(group_spacing(&choice(6, 10), 2, &mut i), None);
    assert_eq!(i[0], plain);
    // C1's intent too.
    let mut i = vec![PlanIntent::UseExposure {
        iso: 0,
        shutter: code(1, 1),
        highlight: Some(code(1, 10)),
        ladder: vec![code(1, 100)],
        every: 2,
    }];
    assert_eq!(group_spacing(&choice(8, 12), 2, &mut i), Some(1));
    assert!(matches!(i[0], PlanIntent::UseExposure { every: 1, .. }));
}

/// The scarab of 2026-12-05 as a calibration would have seen it: bounds
/// 22 621 to 23 422, 0.4 s with 1/15 s highlight groups, W3 18.2 units.
fn scarab_survey(sharp_width: f64) -> Value {
    json!({
        "depth": {"suggested_start": 22621, "suggested_end": 23422,
                  "in_focus_first": 22680, "in_focus_last": 23360},
        "step": {"width": sharp_width,
                 "coherent": coherent(Some(2), [Some(32.6), Some(22.6), Some(18.2)], Some(8))},
        "advice": {"suggested": "highlight_pass",
                   "highlight_pass": {"base_code": code(2, 5), "short_code": code(1, 15)}}
    })
}

fn on() -> PlanSettings {
    let mut s = PlanSettings::default();
    s.plan.step = StepRule::CoherentWidth;
    s
}

const PACE: Pace = Pace {
    settle_ms: 500,
    shots: 4,
    shutter_now: None,
};

#[test]
fn the_plan_sets_the_step_the_groups_and_one_line_for_the_owner() {
    let survey = scarab_survey(12.0);
    let today = measure::step_for(12.0);
    assert!(today < 10, "the fixture's own step must be finer: {today}");
    let (intents, set, _) = measure::plan_fill(
        &survey,
        Held::default(),
        None,
        None,
        &on(),
        None,
        Some(PACE),
    );
    assert!(intents.contains(&PlanIntent::SetStep(10)), "{intents:?}");
    assert!(intents.contains(&advice(1)), "{intents:?}");
    let line = set.iter().find(|w| w.starts_with("Step ")).unwrap();
    let (new, old) = (planes(801, 10), planes(801, today));
    let before = stack_seconds(old, code(2, 5), &[code(1, 15)], 2, PACE).unwrap();
    let after = stack_seconds(new, code(2, 5), &[code(1, 15)], 1, PACE).unwrap();
    assert!(before > after + 30.0, "{before} {after}");
    let words = format!(
        "Step 10 instead of {today}, from how deep the finest detail stays sharp here (18 units); {new} planes instead of {old}, about {:.0} minutes less; highlight groups on every plane",
        (before - after) / 60.0
    );
    assert_eq!(line, &words);
    // Without a pace the time cannot be worked out: today's plan stands.
    let (intents, set, _) =
        measure::plan_fill(&survey, Held::default(), None, None, &on(), None, None);
    assert!(intents.contains(&PlanIntent::SetStep(today)) && intents.contains(&advice(2)));
    assert!(
        set.contains(&format!(
            "Step {today} kept, with today's highlight groups: the time step 10 would save could not be worked out"
        )),
        "{set:?}"
    );
}

#[test]
fn with_the_exposure_held_the_line_says_what_to_do_about_its_groups() {
    let survey = scarab_survey(12.0);
    let held = Held {
        exposure: true,
        ..Held::default()
    };
    let pace = Pace {
        shutter_now: Some(code(2, 5)),
        ..PACE
    };
    let (intents, set, _) = measure::plan_fill(&survey, held, None, None, &on(), None, Some(pace));
    assert!(
        !intents
            .iter()
            .any(|i| matches!(i, PlanIntent::UseAdvice { .. }))
    );
    let line = set.iter().find(|w| w.starts_with("Step 10")).unwrap();
    assert!(line.contains("minutes less"), "{line}");
    assert!(
        line.ends_with(
            "the exposure is held: if it has highlight groups, space them no further apart in focus than today's"
        ),
        "{line}"
    );
}

#[test]
fn off_the_fill_is_unchanged_with_any_pace() {
    let off = PlanSettings::default();
    for survey in [scarab_survey(12.0), scarab_survey(48.0)] {
        for held in [
            Held::default(),
            Held {
                step: true,
                exposure: true,
                ..Held::default()
            },
        ] {
            let today = measure::fill_with(&survey, held, None, None);
            for pace in [None, Some(PACE)] {
                assert_eq!(
                    measure::plan_fill(&survey, held, None, None, &off, None, pace),
                    today
                );
            }
        }
    }
}

#[test]
fn a_held_step_is_not_touched_and_a_fallback_is_said() {
    let survey = scarab_survey(12.0);
    let held = Held {
        step: true,
        ..Held::default()
    };
    let (intents, set, _) = measure::plan_fill(&survey, held, None, None, &on(), None, Some(PACE));
    assert!(!intents.iter().any(|i| matches!(i, PlanIntent::SetStep(_))));
    assert!(
        intents.contains(&advice(2)),
        "groups as planned: {intents:?}"
    );
    assert!(!set.iter().any(|w| w.starts_with("Step ")));
    // A fallback with W3 unfitted: today's step, and why.
    let mut survey = scarab_survey(12.0);
    survey["step"]["coherent"] = coherent(Some(1), [Some(32.6), Some(22.6), None], Some(10));
    let today = measure::step_for(12.0);
    let (intents, set, _) = measure::plan_fill(
        &survey,
        Held::default(),
        None,
        None,
        &on(),
        None,
        Some(PACE),
    );
    assert!(intents.contains(&PlanIntent::SetStep(today)));
    assert!(
        intents.contains(&advice(2)),
        "not coarser, groups as planned"
    );
    let line = set.iter().find(|w| w.starts_with("Step ")).unwrap();
    assert!(
        line.starts_with(&format!(
            "Step {today} kept: the finest detail's sharp depth could not be read here;"
        )),
        "{line}"
    );
    // A fallback held to the finest fitted width: one sentence naming the
    // width the step was held to, and nothing that contradicts it.
    let mut survey = scarab_survey(12.0);
    survey["step"]["coherent"] = coherent(Some(1), [Some(32.6), Some(22.6), Some(18.2)], Some(10));
    let (_, set, _) = measure::plan_fill(
        &survey,
        Held::default(),
        None,
        None,
        &on(),
        None,
        Some(PACE),
    );
    let line = set.iter().find(|w| w.starts_with("Step ")).unwrap();
    assert!(
        line.starts_with(&format!(
            "Step 10 instead of {today}: the finest detail's sharp depth could only be read roughly here (18 units), so the step is 0.6 of that;"
        )),
        "{line}"
    );
    assert!(
        !line.contains("23 units") && !line.contains("stays sharp here (23"),
        "{line}"
    );
}

#[test]
fn the_readout_row_states_the_planners_margin_only_with_the_switch_on() {
    let survey = json!({"step":{"width":48.0,
        "coherent":{"positions":25,"tiles":20,"bands":[{"lo":0.06,"hi":0.12},{"lo":0.12,"hi":0.18},{"lo":0.18,"hi":0.26}],
            "finest_band":2,"width":44.0,"step_offered":19}}});
    // Off (no planned step): exactly today's row.
    assert_eq!(
        measure::coherent_row(&survey, Some((1000, 1190)), None).unwrap(),
        [
            "Coherent width".to_owned(),
            "44 units: step 19 (0.45 of it), 11 planes over Start to End".to_owned(),
            "0.18-0.26 cycles/px, 20 tiles, 25 RAWs".to_owned(),
        ]
    );
    // On: the planner's step and its share, from the constant it plans with.
    let step = choose(&survey["step"]["coherent"], 8, Some(190))
        .unwrap()
        .step;
    let row = measure::coherent_row(&survey, Some((1000, 1190)), Some((step, SHARE))).unwrap();
    assert_eq!(
        row[1],
        format!(
            "44 units: step {step} ({SHARE:.1} of it), {} planes over Start to End",
            planes(190, step)
        )
    );
    assert!(!row[1].contains("0.45"));
}

/// The Plan fixture's calibrated pass (`plan+readout`) in a temporary
/// settings folder (no owner's store or cache is read).
fn fixture(
    switch: Option<&str>,
) -> (
    tempfile::TempDir,
    crate::capture_workspace::CaptureWorkspace,
) {
    let dir = tempfile::tempdir().unwrap();
    if let Some(text) = switch {
        std::fs::write(dir.path().join("capture-plan.json"), text).unwrap();
    }
    let mut ws =
        crate::capture_workspace::CaptureWorkspace::new(Some(dir.path().join("capture.json")));
    ws.load_fixture("plan+readout").unwrap();
    (dir, ws)
}

#[test]
fn the_desktops_row_and_step_marker_follow_the_planner_behind_its_switch() {
    let now = std::time::Instant::now();
    // Off: no row (ruling 2), the marker the calibration's own step, and the
    // pass's own readout row built exactly as before the planner existed
    // (the estimator's step and "0.45", counted as before).
    let (_d, ws) = fixture(None);
    let s = ws.snapshot_typed();
    let v = ws.pass_view(&s, now);
    assert!(!v.rows.iter().any(|r| r[0] == "Coherent width"));
    let survey = ws.pass.facts.survey.clone().unwrap();
    let marks = s.host.bounds_set().then(|| s.host.plan_bounds());
    let today = measure::calibrated(&survey, marks).step;
    assert_eq!(v.values.step, today);
    let c = &survey["step"]["coherent"];
    let (w, offered) = (
        c["width"].as_f64().unwrap(),
        c["step_offered"].as_u64().unwrap(),
    );
    let (lo, hi) = measure::measured_bounds(&survey, None).unwrap();
    let old = format!(
        "{w:.0} units: step {offered} (0.45 of it), {} planes over Start to End",
        u64::from(hi - lo) / offered + 1
    );
    let rows = ws.pass.rows();
    let row = rows.iter().find(|r| r[0] == "Coherent width").unwrap();
    assert_eq!(row[1], old);
    // On: the row states 0.6 and the planner's step; the marker is that step.
    let (_d, ws) = fixture(Some(r#"{"plan":{"step":"coherent-width"}}"#));
    let s = ws.snapshot_typed();
    let v = ws.pass_view(&s, now);
    let marks = s.host.bounds_set().then(|| s.host.plan_bounds());
    let step = ws.planned_step(&s, &survey).unwrap();
    assert_eq!(
        Some(step),
        planned(&survey, marks),
        "the fixture's plan saves time"
    );
    assert_ne!(Some(step), today, "the fixture must show a change");
    assert_eq!(v.values.step, Some(step));
    let row = v.rows.iter().find(|r| r[0] == "Coherent width").unwrap();
    assert!(
        row[1].contains(&format!("step {step} ({SHARE:.1} of it)")),
        "{row:?}"
    );
}

/// A subject in focus well inside any bounds below (for the time tests: its
/// ends never bind).
fn far() -> Value {
    subject(200.0, 400.0)
}

/// The coordinator's ruling: the switch never plans a capture longer than
/// today's. A plan that saves under 10 % by the timing model leaves today's
/// step and groups as they were, and says so in one sentence.
#[test]
fn todays_plan_stands_unless_the_planned_one_saves_ten_percent() {
    assert_eq!(MIN_SAVING, 0.10);
    let base = code(2, 5);
    // 7 to 8 with groups every second plane today: every plane at 8 (16
    // units would be wider than today's 14), and that takes longer.
    let c = choice(7, 8);
    let mut i = vec![PlanIntent::SetStep(8), advice(2)];
    let (before, after) = {
        let mut t = i.clone();
        group_spacing(&c, 2, &mut t);
        times(&c, (801, 801), &t, Some(2), Some(PACE)).unwrap()
    };
    assert!(after > before, "{before} {after}");
    let wide = far();
    let k = kept(decide(
        &c,
        &wide,
        bounds(0, 801, true),
        &mut i,
        Some(2),
        Some(PACE),
    ))
    .unwrap();
    assert_eq!(
        k,
        "Step 7 kept, with today's highlight groups: step 8 would not save at least 10 % of the capture time"
    );
    assert_eq!(i, vec![PlanIntent::SetStep(7), advice(2)]);
    // The same step without highlight groups saves 12 %: planned.
    let plain = PlanIntent::UseAdvice {
        shutter: base,
        highlight: None,
        ladder: Vec::new(),
        every: 2,
    };
    let mut i = vec![PlanIntent::SetStep(8), plain.clone()];
    assert!(
        kept(decide(
            &c,
            &wide,
            bounds(0, 801, true),
            &mut i,
            Some(2),
            Some(PACE)
        ))
        .is_none()
    );
    assert_eq!(i, vec![PlanIntent::SetStep(8), plain.clone()]);
    // Either side of the line, no groups: 9 to 10 over 800 units saves
    // just under 10 % (90 to 81 planes); 8 to 9 saves over it (101 to 90).
    let saving = |c: &StepChoice| {
        let (b, a) = times(
            c,
            (800, 800),
            std::slice::from_ref(&plain),
            Some(2),
            Some(PACE),
        )
        .unwrap();
        1.0 - a / b
    };
    let under = choice(9, 10);
    assert!(saving(&under) < MIN_SAVING, "{}", saving(&under));
    let mut i = vec![PlanIntent::SetStep(10), plain.clone()];
    assert!(
        kept(decide(
            &under,
            &wide,
            bounds(0, 800, true),
            &mut i,
            Some(2),
            Some(PACE)
        ))
        .is_some()
    );
    assert_eq!(i[0], PlanIntent::SetStep(9));
    let over = choice(8, 9);
    assert!(saving(&over) >= MIN_SAVING, "{}", saving(&over));
    let mut i = vec![PlanIntent::SetStep(9), plain.clone()];
    assert!(
        kept(decide(
            &over,
            &wide,
            bounds(0, 800, true),
            &mut i,
            Some(2),
            Some(PACE)
        ))
        .is_none()
    );
    assert_eq!(i[0], PlanIntent::SetStep(9));
    // A finer step than today's takes longer: today's stands.
    let mut i = vec![PlanIntent::SetStep(6), plain.clone()];
    assert!(
        kept(decide(
            &choice(8, 6),
            &wide,
            bounds(0, 800, true),
            &mut i,
            Some(2),
            Some(PACE)
        ))
        .is_some()
    );
    assert_eq!(i[0], PlanIntent::SetStep(8));
    // No Start and End: not worked out, today's stands.
    let mut i = vec![PlanIntent::SetStep(12), advice(2)];
    let k = kept(decide(
        &choice(8, 12),
        &wide,
        None,
        &mut i,
        Some(2),
        Some(PACE),
    ))
    .unwrap();
    assert!(k.ends_with("could not be worked out"), "{k}");
    assert_eq!(i, vec![PlanIntent::SetStep(8), advice(2)]);
    // The butterfly of 12-07 (1 s base, 1/10 and 1/100 s groups every second
    // plane, 780 units): step 12 with groups on every plane saves about 6 %
    // by the model, so today's step 8 stands.
    let ladder = PlanIntent::UseAdvice {
        shutter: code(1, 1),
        highlight: Some(code(1, 10)),
        ladder: vec![code(1, 100)],
        every: 2,
    };
    let fly = choice(8, 12);
    let mut i = vec![PlanIntent::SetStep(12), ladder.clone()];
    let (b, a) = {
        let mut t = i.clone();
        group_spacing(&fly, 2, &mut t);
        times(&fly, (780, 780), &t, Some(2), Some(PACE)).unwrap()
    };
    assert!((0.03..0.08).contains(&(1.0 - a / b)), "{}", 1.0 - a / b);
    assert!(
        kept(decide(
            &fly,
            &wide,
            bounds(0, 780, true),
            &mut i,
            Some(2),
            Some(PACE)
        ))
        .is_some()
    );
    assert_eq!(i, vec![PlanIntent::SetStep(8), ladder]);
    // Through the fill: the scarab at 0.6 of its width saves well over 10 %.
    let survey = scarab_survey(12.0);
    let (intents, _, _) = measure::plan_fill(
        &survey,
        Held::default(),
        None,
        None,
        &on(),
        None,
        Some(PACE),
    );
    assert!(intents.contains(&PlanIntent::SetStep(10)) && intents.contains(&advice(1)));
}
