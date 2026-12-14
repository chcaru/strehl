use serde_json::json;

use super::super::measure::{self, Held};
use super::super::plan::PlanIntent;
use super::super::plan_settings::{PlanSettings, StepRule};
use super::*;

/// Sony codes: numerator << 16 | denominator.
fn code(n: u64, d: u64) -> u64 {
    (n << 16) | d
}

/// A survey's `step.coherent` as the estimator writes it: the estimator's
/// three bands, the finest with signal `finest`, widths per band (`None`: not
/// fitted). Its 12 fitted tiles' energy widths are twice the finest width,
/// so the five-frame bound does not act unless a test sets fits of its own.
fn coherent(finest: Option<usize>, widths: [Option<f64>; 3], offered: Option<u32>) -> Value {
    let edges = [(0.06, 0.12), (0.12, 0.18), (0.18, 0.26)];
    let bands: Vec<Value> = widths
        .iter()
        .zip(edges)
        .enumerate()
        .map(|(b, (w, (lo, hi)))| {
            json!({"lo": lo, "hi": hi, "width": w, "signal": finest.is_some_and(|f| b <= f)})
        })
        .collect();
    let w = finest.and_then(|f| widths[f]).unwrap_or(10.0);
    let fits: Vec<Value> = (0..12).map(|_| json!({"energy_sigma": 2.0 * w})).collect();
    json!({"positions": 40, "tiles": 20, "bands": bands, "finest_band": finest,
           "width": finest.and_then(|f| widths[f]), "step_offered": offered, "tile_fits": fits,
           "notes": []})
}

#[test]
fn the_step_is_six_tenths_of_the_finest_width() {
    // The butterfly's W3 (21.1 units, f/8): 0.6 of it is 12, held to 11 by
    // the five-frame bound (0.56 W), where the estimator offers 9.
    let c = coherent(Some(2), [Some(41.6), Some(27.0), Some(21.1)], Some(9));
    let s = choose(&c, 8, Some(780)).unwrap();
    assert_eq!(
        (s.step, s.today, s.band, s.fallback, s.bound.clone()),
        (11, 8, 2, false, None)
    );
    // The scarab (18.2): 10.
    let c = coherent(Some(2), [Some(32.6), Some(22.6), Some(18.2)], Some(8));
    assert_eq!(choose(&c, 6, Some(801)).unwrap().step, 10);
    // A width that supports a finer step than today's gives it (more planes).
    let c = coherent(Some(2), [Some(20.0), Some(14.0), Some(10.0)], Some(4));
    let s = choose(&c, 8, Some(400)).unwrap();
    assert_eq!((s.step, s.bound), (5, None));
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
    assert_eq!(choose(&c, 8, None).unwrap().step, 5);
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
/// positions: no widening), with suggested bounds 10 units outside and its
/// depth flags.
fn subject(first: f64, last: f64) -> Value {
    json!({"depth": {"in_focus_first": first, "in_focus_last": last,
                     "suggested_start": first - 10.0, "suggested_end": last + 10.0,
                     "reaches_first": false, "reaches_last": false}})
}

fn bounds(lo: u16, hi: u16, owner: bool) -> Option<Bounds> {
    Some(Bounds {
        lo,
        hi,
        lo_owner: owner,
        hi_owner: owner,
    })
}

fn kept(d: Decision) -> Option<String> {
    match d {
        Decision::Kept(s) => Some(s),
        Decision::Planned { .. } => None,
    }
}

fn plain() -> PlanIntent {
    PlanIntent::UseAdvice {
        shutter: code(2, 5),
        highlight: None,
        ladder: Vec::new(),
        every: 2,
    }
}

/// The night 5 beetle near focus 62 700 (lane restore-short): W3 43.1 units
/// (the dense f/8 cluster, lane c3c2), tile energy widths 43 to 73 units (the
/// review's reading of its real curves), today's step 9.
fn beetle() -> Value {
    let mut c = coherent(Some(2), [Some(70.8), Some(48.2), Some(43.1)], Some(19));
    c["tile_fits"] = fits(&[
        43.0, 45.0, 47.0, 50.0, 52.0, 55.0, 58.0, 61.0, 64.0, 67.0, 70.0, 73.0,
    ]);
    c
}

fn fits(e: &[f64]) -> Value {
    json!(
        e.iter()
            .map(|e| json!({"energy_sigma": e}))
            .collect::<Vec<_>>()
    )
}

/// The owner's four stacks as their own coherent widths read them (lane
/// step-thin, `strehl coherent-width` on each stack, `results/logs/*.json`):
/// bands, today's step, span, and every fitted tile's energy width.
/// (name, band widths, today's step, span, tile energy widths)
type OwnerStack = (&'static str, [f64; 3], u16, u16, Vec<f64>);

fn owner_stacks() -> [OwnerStack; 4] {
    [
        (
            "butterfly",
            [41.6, 27.0, 21.1],
            8,
            780,
            vec![
                32.6, 30.3, 29.8, 29.7, 30.9, 35.8, 34.9, 29.4, 59.4, 39.6, 33.6, 28.8, 29.2, 28.3,
                26.1, 32.0, 33.2, 58.1, 37.4, 31.9, 32.2, 29.1, 31.6, 28.6,
            ],
        ),
        (
            "scarab",
            [32.6, 22.6, 18.2],
            6,
            801,
            vec![
                23.7, 26.1, 25.3, 32.5, 23.4, 32.1, 23.4, 29.6, 31.3, 27.4, 65.3, 39.6, 29.0, 29.8,
                27.3, 30.3, 72.0, 56.9, 39.9, 52.2,
            ],
        ),
        (
            "golden beetle",
            [33.7, 25.5, 21.0],
            7,
            1267,
            vec![
                26.2, 26.6, 25.9, 21.6, 26.1, 27.3, 23.2, 26.4, 28.8, 32.4, 26.3, 26.0, 26.4, 25.9,
                24.6, 36.3, 34.3, 25.8, 23.5, 24.7, 24.6, 36.7, 43.8, 23.9,
            ],
        ),
        (
            "weevil",
            [38.3, 26.4, 20.4],
            7,
            1384,
            vec![
                30.7, 25.9, 24.5, 29.9, 29.9, 27.5, 29.8, 32.2, 29.3, 24.3, 26.4, 29.4, 37.8, 30.2,
                30.4, 27.3, 28.3, 30.7, 28.2, 28.6, 40.0, 28.3, 32.6, 25.8,
            ],
        ),
    ]
}

#[test]
fn five_frames_above_thirty_percent_bound_the_step() {
    assert_eq!(RUN_FRAMES, 5.0);
    // 5 frames at the worst phase need step <= 0.792 energy sigmas, and the
    // energy sigma is W / sqrt 2: step <= 0.56 W.
    assert!((run_step(1.0) - 0.792).abs() < 0.001, "{}", run_step(1.0));
    assert!((run_step(curve_width(1.0)) - 0.560).abs() < 0.001);
    // The owner's four stacks plan 11, 10, 11, 11; their tile fits (wider
    // than the engine's curve) are not read.
    for ((name, b, today, span, e), want) in owner_stacks().into_iter().zip([11, 10, 11, 11]) {
        let mut c = coherent(Some(2), [Some(b[0]), Some(b[1]), Some(b[2])], Some(9));
        c["tile_fits"] = fits(&e);
        let s = choose(&c, today, Some(span)).unwrap();
        assert_eq!(s.step, want, "{name}");
        c["tile_fits"] = Value::Null;
        assert_eq!(choose(&c, today, Some(span)).unwrap().step, want, "{name}");
    }
    // Held below 0.6 of the width: the line says so in plain words.
    let c = coherent(Some(2), [Some(41.6), Some(27.0), Some(21.1)], Some(9));
    let s = choose(&c, 8, Some(780)).unwrap();
    assert_eq!((s.step, s.run), (11, Some(21.1 / std::f64::consts::SQRT_2)));
    let w = line(&s, Some((780, 780)), &[plain()], Some(2), false, Some(PACE));
    assert!(
        w.contains(
            ", held to 11 so the restoration can still find where each surface is sharpest;"
        ),
        "{w}"
    );
    assert!(!w.contains('%') && !w.contains("ring"), "{w}");
    // The beetle: 0.6 x 43.1 = 25 is held to 24.
    let s = choose(&beetle(), 9, Some(420)).unwrap();
    assert_eq!(s.step, 24);
}

/// A coarser step only on a stack at least 20 widths deep, counted on the
/// plan's final Start and End (after the calibration's own widening).
#[test]
fn a_coarser_step_needs_twenty_widths_from_start_to_end() {
    assert_eq!(MIN_SPAN_WIDTHS, 20.0);
    let c = StepChoice {
        width: 20.0,
        ..choice(6, 11)
    };
    let survey = subject(100.0, 280.0);
    // 19 widths (380 units): too shallow, today's plan stands.
    let mut i = vec![PlanIntent::SetStep(11), plain()];
    let k = kept(decide(
        &c,
        &survey,
        bounds(0, 380, true),
        &mut i,
        Some(2),
        Some(PACE),
    ))
    .unwrap();
    assert_eq!(
        k,
        "Step 6 kept, with today's highlight groups: Start to End is too shallow for a coarser step"
    );
    assert_eq!(i, vec![PlanIntent::SetStep(6), plain()]);
    // 20 widths (400 units): planned.
    let mut i = vec![PlanIntent::SetStep(11), plain()];
    let d = decide(
        &c,
        &survey,
        bounds(0, 400, true),
        &mut i,
        Some(2),
        Some(PACE),
    );
    assert_eq!(
        d,
        Decision::Planned {
            spans: Some((400, 400))
        }
    );
    // Counted after widening: 370 units of the calibration's own bounds,
    // widened to 33 past each end of a 340-unit subject, span 406: planned.
    let wide = subject(40.0, 380.0);
    let mut i = vec![
        PlanIntent::UseSubjectBounds(30, 400),
        PlanIntent::SetStep(11),
        plain(),
    ];
    let d = decide(
        &c,
        &wide,
        bounds(30, 400, false),
        &mut i,
        Some(2),
        Some(PACE),
    );
    assert_eq!(
        d,
        Decision::Planned {
            spans: Some((370, 406))
        }
    );
    assert_eq!(i[0], PlanIntent::UseSubjectBounds(7, 413));
    // The night 5 beetle's A1 slab (279 units, 6.5 of its 43.1-unit widths)
    // and a 270-unit part with full travel (414 units, 9.6 widths): both too
    // shallow for its step 24.
    let b = choose(&beetle(), 9, Some(279)).unwrap();
    let survey = subject(62_600.0, 62_870.0);
    let mut i = vec![
        PlanIntent::UseSubjectBounds(62_590, 62_880),
        PlanIntent::SetStep(b.step),
        plain(),
    ];
    let k = kept(decide(
        &b,
        &survey,
        bounds(62_590, 62_880, false),
        &mut i,
        Some(2),
        Some(PACE),
    ))
    .unwrap();
    assert!(
        k.ends_with("Start to End is too shallow for a coarser step"),
        "{k}"
    );
    assert_eq!(i[0], PlanIntent::UseSubjectBounds(62_590, 62_880));
    let slab = subject(62_000.0, 63_500.0);
    let mut i = vec![PlanIntent::SetStep(b.step), plain()];
    assert!(
        kept(decide(
            &b,
            &slab,
            bounds(62_600, 62_879, true),
            &mut i,
            Some(2),
            Some(PACE)
        ))
        .is_some()
    );
}

#[test]
fn the_subjects_ends_need_three_steps_and_one_and_a_half_widths_of_travel() {
    assert_eq!((PAST_STEPS, PAST_WIDTHS), (3.0, 1.5));
    // The failing input (lane restore-short, night 5's D1 and P): Start and
    // End inside the subject (a 140-unit middle of a beetle in focus from
    // 62 500 to 62 900). With the owner's marks the plan keeps today's step
    // and says how far out to set them: 3 x 24 = 72 past each end.
    let survey = subject(62_500.0, 62_900.0);
    let c = choose(&beetle(), 9, Some(140)).unwrap();
    let mut i = vec![PlanIntent::SetStep(c.step), plain()];
    let k = kept(decide(
        &c,
        &survey,
        bounds(62_580, 62_720, true),
        &mut i,
        Some(2),
        Some(PACE),
    ))
    .unwrap();
    assert_eq!(
        k,
        "Step 9 kept: step 24 needs Start at 62428 or lower and End at 62972 or higher"
    );
    assert_eq!(i, vec![PlanIntent::SetStep(9), plain()]);
    // 1.5 widths when they are more than 3 steps: step 12, width 18.2 -> 36;
    // width 30 -> 45.
    let survey = subject(1_100.0, 1_700.0);
    let wide = StepChoice {
        width: 30.0,
        ..choice(6, 12)
    };
    assert_eq!(
        ends(&survey, 12, 18.2, bounds(1_100, 1_700, false).unwrap()),
        Ok((1_064, 1_736))
    );
    assert_eq!(
        ends(&survey, 12, 30.0, bounds(1_100, 1_700, false).unwrap()),
        Ok((1_055, 1_745))
    );
    // Enough travel with the owner's marks: planned, marks untouched.
    let mut i = vec![PlanIntent::SetStep(12), plain()];
    let d = decide(
        &wide,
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
    let mut i = vec![
        PlanIntent::UseSubjectBounds(1_090, 1_710),
        PlanIntent::SetStep(12),
        plain(),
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
            spans: Some((620, 672))
        }
    );
    assert_eq!(i[0], PlanIntent::UseSubjectBounds(1_064, 1_736));
    let words = line(
        &choice(6, 12),
        Some((620, 672)),
        &i,
        Some(2),
        false,
        Some(PACE),
    );
    assert!(
        words.contains("; Start and End 52 units further out so the subject's ends are seen in focus; 57 planes instead of 105"),
        "{words}"
    );
    // Widening never shortens: bounds already wider stay as they are.
    let mut i = vec![
        PlanIntent::UseSubjectBounds(900, 1_900),
        PlanIntent::SetStep(12),
        plain(),
    ];
    let d = decide(
        &choice(6, 12),
        &survey,
        bounds(900, 1_900, false),
        &mut i,
        Some(2),
        Some(PACE),
    );
    assert_eq!(
        d,
        Decision::Planned {
            spans: Some((1_000, 1_000))
        }
    );
    assert_eq!(i[0], PlanIntent::UseSubjectBounds(900, 1_900));
    // Per side: the owner's End is never moved; the calibration's Start is.
    let mixed = Some(Bounds {
        lo: 1_090,
        hi: 1_800,
        lo_owner: false,
        hi_owner: true,
    });
    let mut i = vec![
        PlanIntent::UseSubjectBounds(1_090, 1_800),
        PlanIntent::SetStep(12),
        plain(),
    ];
    let d = decide(&choice(6, 12), &survey, mixed, &mut i, Some(2), Some(PACE));
    assert_eq!(
        d,
        Decision::Planned {
            spans: Some((710, 736))
        }
    );
    assert_eq!(i[0], PlanIntent::UseSubjectBounds(1_064, 1_800));
    let short = Some(Bounds {
        lo: 1_000,
        hi: 1_710,
        lo_owner: false,
        hi_owner: true,
    });
    let mut i = vec![
        PlanIntent::UseSubjectBounds(1_000, 1_710),
        PlanIntent::SetStep(12),
        plain(),
    ];
    assert!(
        kept(decide(
            &choice(6, 12),
            &survey,
            short,
            &mut i,
            Some(2),
            Some(PACE)
        ))
        .is_some()
    );
    assert_eq!(
        i,
        vec![
            PlanIntent::UseSubjectBounds(1_000, 1_710),
            PlanIntent::SetStep(6),
            plain()
        ]
    );
    // The subject reaches past the sweep, or no readout: not checked, kept.
    let mut reach = subject(1_100.0, 1_700.0);
    reach["depth"]["reaches_last"] = json!(true);
    let mut i = vec![PlanIntent::SetStep(12), plain()];
    let k = kept(decide(
        &choice(6, 12),
        &reach,
        bounds(1_000, 1_800, false),
        &mut i,
        Some(2),
        Some(PACE),
    ))
    .unwrap();
    assert!(
        k.ends_with("the subject reaches past the calibration's sweep, so step 12 cannot be checked against the subject's ends"),
        "{k}"
    );
    assert_eq!(i[0], PlanIntent::SetStep(6));
    let mut i = vec![PlanIntent::SetStep(12), plain()];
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
    // The most cautious reading: half the sweep's outward spacing past each end.
    let mut swept = subject(1_100.0, 1_700.0);
    swept["depth"]["per_position"] = json!([
        [1_060.0, 0.0],
        [1_100.0, 3.0],
        [1_700.0, 3.0],
        [1_760.0, 0.0]
    ]);
    assert_eq!(subject_ends(&swept).unwrap(), (1_080.0, 1_730.0));
}

/// No suggested Start or End means the subject reaches past the sweep on
/// that side, whatever the reach flags say: refused, so widening can never
/// move an owner's mark that `measured_bounds` kept on that side.
#[test]
fn no_suggested_end_is_read_as_reaching_past_the_sweep() {
    for side in ["suggested_start", "suggested_end"] {
        let mut s = subject(1_100.0, 1_700.0);
        s["depth"][side] = Value::Null;
        assert_eq!(
            subject_ends(&s).unwrap_err(),
            "the subject reaches past the calibration's sweep"
        );
        let mut i = vec![PlanIntent::SetStep(12), plain()];
        assert!(
            kept(decide(
                &choice(6, 12),
                &s,
                bounds(1_000, 1_800, false),
                &mut i,
                Some(2),
                Some(PACE)
            ))
            .is_some()
        );
        assert_eq!(i[0], PlanIntent::SetStep(6));
    }
    // Through the fill: the owner's End kept by `measured_bounds` on a side
    // with no suggestion is the owner's, and nothing is planned.
    let mut survey = scarab_survey(12.0);
    survey["depth"]["suggested_end"] = Value::Null;
    let today = measure::step_for(12.0);
    let (intents, set, _) = measure::plan_fill(
        &survey,
        Held::default(),
        Some((22_600, 23_500)),
        None,
        &on(),
        None,
        Some(PACE),
    );
    assert!(intents.contains(&PlanIntent::SetStep(today)), "{intents:?}");
    assert!(
        set.iter()
            .any(|w| w.contains("reaches past the calibration's sweep")),
        "{set:?}"
    );
}

/// The case that planned no tiles (lane restore-short, "middle 20"): 20
/// planes at step 9 over 171 units inside the beetle. The 7-plane floor lets
/// 20 planes through; the travel guard refuses it.
#[test]
fn twenty_planes_over_171_units_inside_the_subject_are_refused() {
    assert!(planes(171, 9) >= MIN_FRAMES);
    let survey = subject(62_500.0, 62_900.0);
    let c = StepChoice {
        width: 43.1,
        ..choice(6, 9)
    };
    let mut i = vec![PlanIntent::SetStep(9), plain()];
    let k = kept(decide(
        &c,
        &survey,
        bounds(62_614, 62_785, true),
        &mut i,
        Some(2),
        Some(PACE),
    ))
    .unwrap();
    assert!(k.contains("step 9 needs Start at"), "{k}");
    assert_eq!(i[0], PlanIntent::SetStep(6));
}

/// The night 5 beetle with marks giving full travel at its planned step
/// (3 x 24 = 72 units past a 270-unit part in focus from 62 600 to 62 870):
/// what the guard decides.
#[test]
fn the_night_5_beetle_with_full_travel() {
    let survey = subject(62_600.0, 62_870.0);
    let c = choose(&beetle(), 9, Some(420)).unwrap();
    assert_eq!(c.step, 24);
    let mut i = vec![PlanIntent::SetStep(24), plain()];
    // Travel 75 >= max(3 x 24, 1.5 x 43.1) = 72, but Start to End spans 420
    // units, 9.7 of its widths: too shallow, today's plan stands.
    let k = kept(decide(
        &c,
        &survey,
        bounds(62_525, 62_945, true),
        &mut i,
        Some(2),
        Some(PACE),
    ))
    .unwrap();
    assert!(
        k.ends_with("Start to End is too shallow for a coarser step"),
        "{k}"
    );
    assert_eq!(i[0], PlanIntent::SetStep(9));
    // The whole beetle (in focus over 900 units, marks 950 apart, 22 widths):
    // planned at 24.
    let whole = subject(62_300.0, 63_200.0);
    let mut i = vec![PlanIntent::SetStep(24), plain()];
    let d = decide(
        &c,
        &whole,
        bounds(62_225, 63_175 + 100, true),
        &mut i,
        Some(2),
        Some(PACE),
    );
    assert!(matches!(d, Decision::Planned { .. }), "{d:?}");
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
        run: None,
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

/// The scarab's coherent width (its own stack, lane step-thin): W3 18.2 and
/// its 20 fitted tiles' energy widths.
fn scarab_coherent() -> Value {
    let mut c = coherent(Some(2), [Some(32.6), Some(22.6), Some(18.2)], Some(8));
    c["tile_fits"] = fits(&owner_stacks()[1].4);
    c
}

/// The scarab of 2026-12-05 as a calibration would have seen it: bounds
/// 22 621 to 23 422, 0.4 s with 1/15 s highlight groups, W3 18.2 units.
fn scarab_survey(sharp_width: f64) -> Value {
    json!({
        "depth": {"suggested_start": 22621, "suggested_end": 23422,
                  "in_focus_first": 22680, "in_focus_last": 23360},
        "step": {"width": sharp_width, "coherent": scarab_coherent()},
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
    assert!(today < 9, "the fixture's own step must be finer: {today}");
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
            "44 units: step {step} ({SHARE:.2} of it), {} planes over Start to End",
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
    // On: the row states the planner's step and its share of the width. The
    // fixture's Start to End spans under 20 widths, so today's plan stands:
    // the marker stays today's step and the row says so.
    let (_d, ws) = fixture(Some(r#"{"plan":{"step":"coherent-width"}}"#));
    let s = ws.snapshot_typed();
    let v = ws.pass_view(&s, now);
    let marks = s.host.bounds_set().then(|| s.host.plan_bounds());
    let step = planned(&survey, marks).unwrap();
    assert_ne!(Some(step), today);
    assert_eq!(ws.planned_step(&s, &survey), today);
    assert_eq!(v.values.step, today);
    let row = v.rows.iter().find(|r| r[0] == "Coherent width").unwrap();
    assert!(
        row[1].contains(&format!("step {step} ({:.2} of it)", f64::from(step) / w))
            && row[1].ends_with("; today's plan kept"),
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
