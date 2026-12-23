use super::*;
use strehl_core::light_steps::{CHANGED, Signature};

/// A signature whose every block and site holds `level` DN over black.
fn flat(level: f32) -> Signature {
    let samples = 64 * 64;
    Signature {
        cols: 6,
        rows: 4,
        sums: vec![[level * samples as f32; 4]; 24],
        near_clip: vec![false; 24],
        samples,
    }
}

fn held(group: &str, level: f32) -> Held {
    Held {
        group: group.into(),
        shutter: Some(65546),
        iso: Some(100.0),
        signature: flat(level),
    }
}

fn line(plane: u64, group: &str, light: Value) -> Value {
    json!({"plane": plane, "group_id": group, "members": 4, "verdict": "pass", "gains": [1.0, 1.0, 1.0, 1.0],
        "light": light})
}

/// Planes 1..=n at `levels`, pushed in order; their journal lines.
fn journal(levels: &[f32]) -> Vec<Value> {
    let mut t = Tracker::default();
    levels
        .iter()
        .enumerate()
        .map(|(i, &l)| {
            let p = i as u64 + 1;
            let g = format!("g{p}");
            line(p, &g, t.push(p, held(&g, l), |_| None))
        })
        .collect()
}

#[test]
fn links_reach_one_two_four_eight_and_sixteen_planes_below() {
    let lines = journal(&[1000.0; 20]);
    let back: Vec<u64> = lines[19]["light"]["links"]
        .as_array()
        .unwrap()
        .iter()
        .map(|l| l[0].as_u64().unwrap())
        .collect();
    assert_eq!(back, vec![19, 18, 16, 12, 4]);
    assert_eq!(lines[0]["light"]["links"], json!([]));
    assert_eq!(lines[19]["light"]["v"], 1);
}

#[test]
fn a_journal_with_a_step_reads_it_and_a_steady_one_says_nothing() {
    let steady = reading_of(journal(&[1000.0; 40]).iter(), None);
    assert_eq!(steady.planes, 40);
    assert_eq!(steady.words(), None);
    let mut levels = vec![1000.0; 40];
    for l in levels.iter_mut().skip(23) {
        *l = 900.0;
    }
    let r = reading_of(journal(&levels).iter(), None);
    let s = r.largest_step.unwrap();
    assert_eq!((s.from, s.to), (23, 24));
    assert_eq!(
        r.words().unwrap(),
        "During this capture the light fell 10 % between planes 23 and 24. If the picture shows it, let \
         the light settle and capture again."
    );
}

#[test]
fn a_link_to_a_group_a_retake_replaced_is_not_used() {
    let mut t = Tracker::default();
    let mut lines = Vec::new();
    for (p, level) in [(1, 1000.0), (2, 1000.0), (3, 800.0)] {
        let g = format!("g{p}");
        lines.push(line(p, &g, t.push(p, held(&g, level), |_| None)));
    }
    // Plane 3 taken again in steady light: its new line links back to 2 and
    // 1; plane 3's first group, and its links, no longer count.
    lines.push(line(3, "g3b", t.push(3, held("g3b", 1000.0), |_| None)));
    let r = reading_of(lines.iter(), None);
    assert_eq!(r.words(), None, "{r:?}");
    assert_eq!(r.neighbours, 2);
    // A retake of plane 2 between 1 and 3 links forward to plane 3's group.
    lines.push(line(2, "g2b", t.push(2, held("g2b", 1000.0), |_| None)));
    let r = reading_of(lines.iter(), None);
    assert_eq!(
        r.neighbours, 2,
        "1 to 2 and 2 to 3, both from the retake's line"
    );
}

#[test]
fn an_incomplete_line_after_a_complete_group_does_not_displace_it() {
    let mut lines = journal(&[1000.0, 900.0]);
    lines.push(json!({"plane": 2, "group_id": "g2x", "verdict": "incomplete"}));
    let r = reading_of(lines.iter(), None);
    assert_eq!(r.neighbours, 1);
}

#[test]
fn planes_are_compared_only_at_the_same_exposure() {
    let mut t = Tracker::default();
    t.push(1, held("g1", 1000.0), |_| None);
    let other = Held {
        shutter: Some(65556),
        ..held("g2", 500.0)
    };
    let v = t.push(2, other, |_| None);
    assert_eq!(v["links"], json!([]));
}

#[test]
fn a_neighbour_not_held_is_fetched_once() {
    let mut t = Tracker::default();
    let mut asked = Vec::new();
    let v = t.push(10, held("g10", 900.0), |q| {
        asked.push(q);
        (q == 9).then(|| held("g9", 1000.0))
    });
    assert_eq!(asked, vec![9, 11]);
    assert_eq!(v["links"][0][0], 9);
    asked.clear();
    t.push(11, held("g11", 900.0), |q| {
        asked.push(q);
        None
    });
    assert_eq!(asked, vec![12], "10 is held now");
}

#[test]
fn the_capture_as_it_is_now_decides_which_groups_count() {
    let lines = journal(&[1000.0, 800.0, 800.0]);
    let now: BTreeMap<u64, String> = [
        (1, "g1".to_owned()),
        (2, "other".to_owned()),
        (3, "g3".to_owned()),
    ]
    .into();
    let r = reading_of(lines.iter(), Some(&now));
    // Plane 2's group is not the capture's now: 1 and 3 meet by a link of two.
    assert_eq!((r.planes, r.neighbours), (2, 0), "{r:?}");
    let all = reading_of(lines.iter(), None);
    assert!(all.step_warns());
}

#[test]
fn gains_inside_a_group_are_read_from_the_gate() {
    let mut l = journal(&[1000.0]);
    l[0]["gains"] = json!([1.0, 0.79, 1.0, 1.0]);
    let r = reading_of(l.iter(), None);
    assert!(r.inside_warns());
    assert!(
        super::line(&r, None)
            .unwrap()
            .contains("between the shots of plane 1")
    );
    let quiet = reading_of(journal(&[1000.0, 1000.0]).iter(), None);
    assert_eq!(
        super::line(&quiet, None).unwrap(),
        "No sudden change: 2 planes compared, steps up to 0.0 % between neighbours"
    );
    // Half the planes read (the rest checked by a build without the
    // measure): the words say so.
    assert_eq!(
        quiet_words(&quiet, Some(4)).unwrap(),
        "Only 2 of 4 planes compared: no sudden change, steps up to 0.0 % between neighbours"
    );
    assert_eq!(
        quiet_words(&reading_of(journal(&[1000.0]).iter(), None), Some(1)),
        None
    );
}

/// A journal written before the measure holds the gate's gains and no links:
/// a light that stepped between planes must not read as steady there.
#[test]
fn a_journal_without_links_never_reads_as_steady() {
    let mut lines = journal(&[1000.0, 700.0]);
    for l in &mut lines {
        l.as_object_mut().unwrap().remove(KEY);
        l["gains"] = json!([1.0, 1.004, 1.0, 1.0]);
    }
    let r = reading_of(lines.iter(), None);
    assert_eq!(r.words(), None);
    assert_eq!(
        quiet_words(&r, Some(2)).unwrap(),
        "Not compared between planes; shots of a plane within 0.4 %"
    );
}

#[test]
fn a_line_of_another_version_or_tier_is_not_read() {
    let mut lines = journal(&[1000.0, 800.0]);
    lines[1]["light"]["v"] = json!(2);
    assert_eq!(reading_of(lines.iter(), None).neighbours, 0);
    let mut lines = journal(&[1000.0, 800.0]);
    lines[1]["tier"] = json!("highlight");
    assert_eq!(reading_of(lines.iter(), None).neighbours, 0);
}

// The faults an independent review found, each with the input it gave
// (`experiments/quality-fixes-2026-12-18/reviews/qf-lightwarn.md`, section 9).

/// Planes 1..=n as the checker writes them: `light(p)` the light per site
/// (red, green, green, blue), `shutter(p)`, `gains(p)` the gate's, planes
/// kept, and the lens's position.
struct Case {
    n: u64,
    light: fn(u64) -> [f64; 4],
    shutter: fn(u64) -> u64,
    gains: fn(u64) -> [f64; 4],
    keep: fn(u64) -> bool,
    lens: fn(u64) -> u64,
}

const CASE: Case = Case {
    n: 190,
    light: |_| [1.0; 4],
    shutter: |_| 1,
    gains: |_| [1.0, 1.004, 1.0, 1.0],
    keep: |_| true,
    lens: |p| 30_000 + 8 * p,
};

impl Case {
    fn reading(&self) -> Reading {
        let mut t = Tracker::default();
        let lines: Vec<Value> = (1..=self.n)
            .filter(|p| (self.keep)(*p))
            .map(|p| {
                let g = format!("g{p}");
                let h = Held {
                    shutter: Some((self.shutter)(p)),
                    signature: Signature {
                        sums: vec![(self.light)(p).map(|l| (l * 2000.0 * 4096.0) as f32); 24],
                        ..flat(0.0)
                    },
                    ..held(&g, 0.0)
                };
                let mut v = line(p, &g, t.push(p, h, |_| None));
                v["target"] = json!((self.lens)(p));
                v["gains"] = json!((self.gains)(p));
                v
            })
            .collect();
        reading_of(lines.iter(), None)
    }
    /// The Checks' line, and the line during the capture.
    fn said(&self) -> (String, Option<String>) {
        let r = self.reading();
        (
            super::line(&r, Some(self.n as usize)).unwrap(),
            r.live_words(),
        )
    }
}

fn grey(l: f64) -> [f64; 4] {
    [l; 4]
}

/// F1, F2: a reading that passes no line says what was compared, never that
/// the light was steady, and never a change over the whole stack.
#[test]
fn a_quiet_reading_says_what_was_compared_and_not_that_the_light_was_steady() {
    let shots = "shots of a plane within 0.4 %";
    let cases: [(&str, Case, String); 4] = [
        (
            "0.35 % a plane: the light nearly doubles",
            Case {
                light: |p| grey(1.0035f64.powi(p as i32 - 1)),
                ..CASE
            },
            format!(
                "No sudden change: 190 planes compared, steps up to 0.4 % between neighbours, up to 5.7 % \
                 within 16 planes, {shots}"
            ),
        ),
        (
            "the shutter changes half way",
            Case {
                light: |p| grey(if p < 96 { 1.0 } else { 0.5 }),
                shutter: |p| u64::from(p >= 96),
                ..CASE
            },
            format!(
                "No sudden change: 190 planes compared in 2 separate parts, steps up to 0.0 % between \
                 neighbours, up to 0.0 % within 16 planes, {shots}"
            ),
        ),
        (
            "planes 90 to 109 missing, 30 % down after",
            Case {
                light: |p| grey(if p < 90 { 1.0 } else { 0.7 }),
                keep: |p| !(90..=109).contains(&p),
                ..CASE
            },
            format!(
                "Only 170 of 190 planes compared in 2 separate parts: no sudden change, steps up to 0.0 % \
                 between neighbours, up to 0.0 % within 16 planes, {shots}"
            ),
        ),
        (
            "10 % over three planes, a capture of four (F7, open)",
            Case {
                n: 4,
                light: |p| grey(0.9f64.powf((p - 1) as f64 / 3.0)),
                ..CASE
            },
            format!(
                "No sudden change: 4 planes compared, steps up to 3.5 % between neighbours, {shots}"
            ),
        ),
    ];
    for (name, case, want) in cases {
        let (checks, live) = case.said();
        assert!(!checks.contains("teady"), "{name}: {checks}");
        assert!(!checks.contains("over the stack"), "{name}: {checks}");
        assert_eq!(checks, want, "{name}");
        assert_eq!(live, None, "{name}");
    }
    // Every second plane 3.9 % dim: each rise back is 4.1 % of the light
    // before it, over the line.
    let (checks, _) = Case {
        light: |p| grey(if p % 2 == 0 { 0.961 } else { 1.0 }),
        ..CASE
    }
    .said();
    assert!(checks.starts_with(CHANGED), "{checks}");
}

/// F3: a change of colour alone warns and is named; the joint step does not
/// see it.
#[test]
fn a_change_of_colour_alone_warns() {
    let (checks, live) = Case {
        light: |p| [if p < 96 { 1.0 } else { 0.85 }, 1.0, 1.0, 1.0],
        ..CASE
    }
    .said();
    assert_eq!(
        checks,
        "During this capture the light changed colour between planes 95 and 96 (red down 15 %). If the \
         picture shows it, let the light settle and capture again."
    );
    assert_eq!(
        live.unwrap(),
        "The light changed colour between planes 95 and 96 (red down 15 %). If it goes on, pause until \
         the light settles."
    );
    let two = Case {
        light: |p| {
            if p < 96 {
                [1.0; 4]
            } else {
                [0.9, 1.0, 1.0, 1.1]
            }
        },
        ..CASE
    };
    assert!(
        two.said().0.contains("(red down 10 %, blue up 10 %)"),
        "{:?}",
        two.said()
    );
    // Under the line of 3 points: nothing. The light's own step carries its
    // colour, and is one change, not two.
    let little = Case {
        light: |p| [if p < 96 { 1.0 } else { 0.972 }, 1.0, 1.0, 1.0],
        ..CASE
    };
    assert_eq!(little.said().1, None);
    let both = Case {
        light: |p| {
            if p < 96 {
                [1.0; 4]
            } else {
                [0.9, 0.9, 0.9, 0.86]
            }
        },
        ..CASE
    }
    .reading();
    assert_eq!((both.steps.len(), both.colour_steps.len()), (1, 0));
    assert!(both.words().unwrap().contains("(blue 14 %)"), "{both:?}");
}

/// F4: the live line counts the changes and names the latest.
#[test]
fn the_live_line_counts_the_changes_and_names_the_latest() {
    // Night 11's lamp: steps at eight planes, the largest not the last.
    fn lamp(p: u64) -> [f64; 4] {
        let steps = [
            (23, 0.92),
            (24, 0.95),
            (26, 0.93),
            (27, 1.09),
            (28, 0.95),
            (31, 0.95),
            (32, 1.09),
            (33, 0.92),
        ];
        grey(steps.iter().filter(|s| p >= s.0).map(|s| s.1).product())
    }
    let at = |n| {
        Case {
            n,
            light: lamp,
            ..CASE
        }
        .reading()
        .live_words()
    };
    assert_eq!(at(22), None);
    assert!(
        at(23)
            .unwrap()
            .starts_with("The light fell 8 % between planes 22 and 23.")
    );
    assert!(
        at(27)
            .unwrap()
            .starts_with("The light changed 4 times, last between planes 26 and 27 (rose 9 %).")
    );
    assert_eq!(
        at(64).unwrap(),
        "The light changed 8 times, last between planes 32 and 33 (fell 8 %). If it goes on, pause \
         until the light settles."
    );
}

/// F5: a change is a share of the light before it, and so are the lines.
#[test]
fn a_fall_is_said_as_a_fall() {
    let spread = Case {
        light: |p| grey(0.9f64.powf((p.clamp(95, 98) - 95) as f64 / 3.0)),
        ..CASE
    };
    assert!(
        spread.said().0.contains("fell 10 % over planes"),
        "{:?}",
        spread.said()
    );
    // 5.8 % down over 16 planes (6.2 % of the light after it): under the line.
    let under = Case {
        light: |p| grey(0.942f64.powf((p.clamp(60, 76) - 60) as f64 / 16.0)),
        ..CASE
    };
    assert_eq!(under.said().1, None);
    let over = Case {
        light: |p| grey(0.938f64.powf((p.clamp(60, 76) - 60) as f64 / 16.0)),
        ..CASE
    };
    assert_eq!(
        over.said().1.unwrap(),
        "The light fell 6 % over planes 60 to 76. If it goes on, pause until the light settles."
    );
}

/// D3: the lens's own part of a window's change (about 1.2 % for each 300
/// units) raises the window's line; the window is read all the same. The two
/// day 12 sweeps that warned over the line because of the lens stay silent,
/// and a lens position the line does not name raises nothing.
#[test]
fn a_window_the_lens_crossed_fast_has_a_higher_line() {
    // The review's two inputs.
    let coarse = Case {
        n: 60,
        light: |p| grey(0.88f64.powf((p.clamp(20, 36) - 20) as f64 / 16.0)),
        lens: |p| 37_000 + 40 * p,
        ..CASE
    };
    assert_eq!(
        coarse.said().1.unwrap(),
        "The light fell 12 % over planes 20 to 36. If it goes on, pause until the light settles."
    );
    let coarser = Case {
        light: |p| grey(0.70f64.powf((p.clamp(80, 96) - 80) as f64 / 16.0)),
        lens: |p| 5_000 + 100 * p,
        ..CASE
    };
    assert!(
        coarser
            .said()
            .0
            .starts_with("During this capture the light fell 30 % over planes 80 to 96."),
        "{:?}",
        coarser.said()
    );
    // 5.8 % over 12 planes and 678 units: silent, and its size is said.
    let sweep = Case {
        light: |p| grey(0.942f64.powf((p.clamp(54, 66) - 54) as f64 / 12.0)),
        lens: |p| 30_000 + p * 113 / 2,
        ..CASE
    };
    assert_eq!(sweep.said().1, None);
    assert!(sweep.said().0.contains("up to 5.8 % within 16 planes"));
    // 6.6 % over four planes and 356 units.
    fn light(p: u64) -> [f64; 4] {
        grey(0.983f64.powi(p.clamp(121, 125) as i32 - 121))
    }
    let wide = Case {
        light,
        lens: |p| 30_000 + 89 * p,
        ..CASE
    };
    assert_eq!(
        wide.reading().live_words(),
        None,
        "{:?}",
        wide.reading().window
    );
    let near = Case { light, ..CASE };
    assert!(
        near.reading()
            .live_words()
            .unwrap()
            .starts_with("The light fell 7 % over planes")
    );
    let mut lines = vec![];
    let mut t = Tracker::default();
    for p in 1..=20u64 {
        let g = format!("g{p}");
        lines.push(line(
            p,
            &g,
            t.push(p, held(&g, 1000.0 * 0.99f32.powi(p as i32)), |_| None),
        ));
    }
    assert!(reading_of(lines.iter(), None).window_warns());
}

/// F9: what to do, and that a change between the shots of a plane is no loss.
#[test]
fn the_sentence_says_what_to_do() {
    let one_shot = Case {
        gains: |p| {
            if p == 5 {
                [1.0, 0.93, 1.0, 1.0]
            } else {
                [1.0; 4]
            }
        },
        ..CASE
    };
    assert_eq!(
        one_shot.said().0,
        "During this capture the light changed 7 % between the shots of plane 5, which the stack corrects."
    );
    // D2: a plane that passed its checks has no Retake on the page, and the
    // planes between two changes may be good: no plane to take again is named.
    let dip = Case {
        light: |p| grey(if p == 40 { 0.92 } else { 1.0 }),
        ..CASE
    };
    assert_eq!(
        dip.said().0,
        "During this capture the light rose 9 % between planes 40 and 41 (the largest of 2 steps, and the \
         last). If the picture shows it, let the light settle and capture again."
    );
    let apart = Case {
        light: |p| grey(if p == 40 || p == 50 { 0.95 } else { 1.0 }),
        ..CASE
    };
    let (checks, live) = apart.said();
    for words in [checks, live.unwrap()] {
        assert!(!words.contains("take plane"), "{words}");
        assert!(words.contains("settle"), "{words}");
    }
    let stays = Case {
        light: |p| grey(if p < 10 { 1.0 } else { 0.95 }),
        ..CASE
    };
    assert_eq!(
        stays.said().1.unwrap(),
        "The light fell 5 % between planes 9 and 10. If it goes on, pause until the light settles."
    );
}

/// D1: a change across planes that were not read is a change, where a link
/// bridges the gap; under the line its size is said.
#[test]
fn a_change_across_a_gap_is_told() {
    fn light(p: u64) -> [f64; 4] {
        grey(if p < 90 { 1.0 } else { 0.7 })
    }
    // which planes are kept, and the first plane read after the gap
    type Gap = (fn(u64) -> bool, u64);
    let cases: [Gap; 3] = [
        (|p| !(90..=93).contains(&p), 94),
        (|p| !(90..=96).contains(&p), 97),
        (|p| !(90..=104).contains(&p), 105),
    ];
    for (keep, after) in cases {
        let gap = Case {
            light,
            keep,
            ..CASE
        };
        let (checks, live) = gap.said();
        let what = format!("the light fell 30 % over planes 89 to {after}.");
        assert!(
            checks.contains(&what) && checks.starts_with(CHANGED),
            "{checks}"
        );
        assert_eq!(
            live.unwrap(),
            format!(
                "The l{} If it goes on, pause until the light settles.",
                &what[5..]
            )
        );
    }
    let little = Case {
        light: |p| grey(if p < 90 { 1.0 } else { 0.95 }),
        keep: |p| !(90..=96).contains(&p),
        ..CASE
    };
    let (checks, live) = little.said();
    assert_eq!(live, None);
    assert!(
        checks.contains("no sudden change") && checks.contains("up to 5.0 % within 16 planes"),
        "{checks}"
    );
}
