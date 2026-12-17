//! Lane closeup-cal: the calibration pass at the close-up, and the plan's
//! expected size, as rig night 9 met them (2026-12-17).
//!
//! The pass is driven through `poll_pass` against a simulated lens: each
//! frame the host's state carries the lens position, its known travel and a
//! new live-view frame whose tiles are sharp near their own focus (a weak
//! texture everywhere else), so the sweeps, their windows and the host
//! requests are the product's own. The lens stops at its ends as the host
//! does (`keep_inside`), and learns an end when sent past it.
use super::super::measure::{self, Stage};
use super::super::plan;
use super::super::sweep;
use super::*;
use crate::capture_client::{ShutterStored, StoredRaws, TestInbox};
use eframe::egui;
use serde_json::{Value, json};
use std::sync::Arc;

/// The preview's tile grid (32 px tiles): 640 x 384, as a live view.
const COLS: usize = 20;
const ROWS: usize = 12;
/// A tile's sharpness falls off over this many focus units either side of
/// its focus (a preview tile's curve is many sharp depths wide).
const CURVE: f64 = 400.0;

/// The simulated lens and live view.
struct Rig {
    position: u16,
    /// The lens's real ends, and the ends the host has learnt.
    travel: (u16, u16),
    known: (Option<u16>, Option<u16>),
    generation: u64,
    /// Per tile (row-major), the focus where it is sharpest; `None`: ground.
    foci: Vec<Option<f64>>,
}

impl Rig {
    fn new(position: u16, foci: Vec<Option<f64>>) -> Self {
        Self {
            position,
            travel: (1509, 63_487),
            known: (Some(1509), Some(63_487)),
            generation: 1,
            foci,
        }
    }

    /// The host moves the lens, stopping at an end and learning it.
    fn move_to(&mut self, target: u16) {
        self.position = if target > self.travel.1 {
            self.known.1 = Some(self.travel.1);
            self.travel.1
        } else if target < self.travel.0 {
            self.known.0 = Some(self.travel.0);
            self.travel.0
        } else {
            target
        };
    }

    fn image(&self) -> egui::ColorImage {
        let (w, h) = (COLS * sweep::TILE, ROWS * sweep::TILE);
        let p = f64::from(self.position);
        let mut px = Vec::with_capacity(w * h);
        for y in 0..h {
            for x in 0..w {
                let t = (y / sweep::TILE) * COLS + x / sweep::TILE;
                let a = 0.03
                    + self.foci[t].map_or(0.0, |f| {
                        0.30 * (-(p - f).powi(2) / (2.0 * CURVE * CURVE)).exp()
                    });
                let sign = if (x / 2 + y / 2) % 2 == 0 { 1.0 } else { -1.0 };
                let v = ((0.45 + sign * a) * 255.0).round().clamp(0.0, 255.0) as u8;
                px.push(egui::Color32::from_rgb(v, v, v));
            }
        }
        egui::ColorImage::new([w, h], px)
    }

    fn state(&self) -> Value {
        json!({"camera_revision":4,"plan_revision":3,"sequence_id":2,"phase":"ready","connected":true,
            "busy":false,"editable":true,"position":self.position,
            "plan":{"start":58197,"end":60220,"step":17,"settle_ms":500,"approach":128,"capture_timeout_s":120},
            "start_set":true,"end_set":true,"planned":120,"shots_per_plane":4,"raw_max_bytes":80000000,
            "lens_travel":{"near":self.known.0,"far":self.known.1},
            "capabilities":{"test_shot":true,"exposure_check":true,"exposure_tiers":true,"survey_kind":true}})
    }

    fn snapshot(&self) -> Snapshot {
        let mut s = Snapshot {
            online: true,
            observed: Some(Instant::now()),
            receiver: json!({"ok":true,"free_bytes":1_000_000_000_000u64}),
            preview: Some((self.generation, Arc::new(self.image()))),
            ..Default::default()
        };
        s.set_state(self.state());
        s
    }
}

/// What a pass did: every Focus it sent, where it ended, and its error.
#[derive(Debug, PartialEq)]
struct Outcome {
    focus: Vec<u16>,
    stage: &'static str,
    error: Option<String>,
    /// Any request other than a focus move sent while the pass swept
    /// (question 1 after rig day 10: a window's seam asks the host nothing).
    others: Vec<String>,
}

/// Runs a pass from `stage` (a sweep or a search) until it leaves the
/// sweeps, with the lens-growing switch `extend`.
fn run(
    rig: &mut Rig,
    stage: fn(u16, (u16, u16)) -> Stage,
    extend: bool,
) -> (Outcome, measure::Pass) {
    let dir = tempfile::tempdir().unwrap();
    let mut ws = CaptureWorkspace::new(Some(dir.path().join("capture.json")));
    let (connection, inbox): (Connection, TestInbox) = Connection::detached(rig.snapshot());
    ws.connection = Some(connection);
    let reach = (rig.known.0.unwrap_or(0), rig.known.1.unwrap_or(u16::MAX));
    ws.pass = measure::Pass {
        stage: stage(rig.position, reach),
        w0: measure::DEFAULT_DEPTH,
        started: Some(Instant::now()),
        extend,
        ..Default::default()
    };
    let mut focus = Vec::new();
    let mut others = Vec::new();
    for _ in 0..20_000 {
        rig.generation += 1;
        ws.connection.as_ref().unwrap().replace(rig.snapshot());
        let s = ws.connection.as_ref().unwrap().snapshot();
        ws.poll_pass(&s, Instant::now());
        let mut sent = false;
        while let Some(r) = inbox.command() {
            if let Command::Focus { target } = r.command {
                focus.push(target);
                rig.move_to(target);
            } else {
                others.push(format!("{:?}", r.command));
            }
            sent = true;
        }
        if !matches!(ws.pass.stage, Stage::Sweep { .. } | Stage::Search { .. }) {
            break;
        }
        if !sent {
            std::thread::sleep(std::time::Duration::from_millis(1));
        }
    }
    let error = match &ws.pass.stage {
        Stage::Failed(why) => Some(why.clone()),
        _ => None,
    };
    let outcome = Outcome {
        focus,
        stage: ws.pass.stage_name(),
        error,
        others,
    };
    (outcome, std::mem::take(&mut ws.pass))
}

fn sweep_at(seed: u16, reach: (u16, u16)) -> Stage {
    measure::start_sweep(seed, reach, Instant::now())
}

fn search(_: u16, reach: (u16, u16)) -> Stage {
    measure::start_search(reach, Instant::now())
}

/// The weevil at the close-up as the night's sweeps read it: ten bands two
/// tiles wide in focus from 56,225 to 60,149 (the sweeps' in-focus range,
/// 56,225 to 60,153), the bottom two rows ground, and a patch of 16 tiles
/// sharp at 60,600. The patch is what the night's failure needs: the pass
/// said "still in focus at the sweep's far end" with the window ending at
/// 60,487 and 60,400, which takes at least 3 % of the prominent tiles, each
/// with three such neighbours, peaking at the window's last position, so
/// sharp past about 60,400 (DERIVED from `Peaks::off_end`). The second
/// test shows the band alone does not fail.
fn weevil(patch: bool) -> Vec<Option<f64>> {
    (0..COLS * ROWS)
        .map(|t| {
            let (c, r) = (t % COLS, t / COLS);
            if r >= ROWS - 2 {
                None
            } else if patch && c >= COLS - 4 && r < 4 {
                Some(60_600.0)
            } else {
                Some(56_225.0 + 436.0 * (c / 2) as f64)
            }
        })
        .collect()
}

/// The night's two `calibrate` runs replayed with the switch off: the lens
/// at 62,000 fails at 60,487 and at 60,400 fails at 60,400, through the
/// windows the rig saw (57,487 to 63,487, then 54,487 to 60,487). This is
/// the input the fix must turn round.
#[test]
fn off_the_close_up_fails_as_on_the_rig() {
    let mut rig = Rig::new(62_000, weevil(true));
    let (o, pass) = run(&mut rig, sweep_at, false);
    assert_eq!(o.stage, "failed", "{o:?}");
    assert_eq!(
        o.error.as_deref(),
        Some(
            "The subject is still in focus at the sweep's far end, 60,487: move the lens past it and calibrate again"
        )
    );
    // The windows: 57,487 to 63,487 (approached from 57,359), then
    // 54,487 to 60,487 (approached from 54,359).
    let w1 = sweep::window(62_000, (1509, 63_487));
    let w2 = sweep::window(57_487, (1509, 63_487));
    assert_eq!((w1[0], *w1.last().unwrap()), (57_487, 63_487));
    assert_eq!((w2[0], *w2.last().unwrap()), (54_487, 60_487));
    let mut expected = vec![w1[0] - sweep::APPROACH];
    expected.extend(&w1);
    expected.push(w2[0] - sweep::APPROACH);
    expected.extend(&w2);
    assert_eq!(o.focus, expected);
    let p = pass.facts.peaks.as_ref().unwrap();
    assert_eq!(p.window, (54_487.0, 60_487.0));
    assert_eq!(p.off_end(), Some(1));
    // The lens at 60,400: the same failure at 60,400.
    let mut rig = Rig::new(60_400, weevil(true));
    let (o, _) = run(&mut rig, sweep_at, false);
    assert_eq!(
        o.error.as_deref(),
        Some(
            "The subject is still in focus at the sweep's far end, 60,400: move the lens past it and calibrate again"
        )
    );
}

/// Without the patch past 60,400 the band alone is found today: the
/// night's failure says detail was sharp past the window's end.
#[test]
fn off_the_band_alone_is_found() {
    let mut rig = Rig::new(62_000, weevil(false));
    let (o, pass) = run(&mut rig, sweep_at, false);
    assert_eq!(o.stage, "light", "{o:?}");
    let (lo, hi) = pass.facts.peaks.unwrap().range.unwrap();
    assert!(
        (lo - 56_225.0).abs() < 60.0 && (hi - 60_149.0).abs() < 60.0,
        "{lo} {hi}"
    );
}

/// On: the same two starts and the whole-travel search find both ends,
/// 56,225 and 60,600, inside the lens's travel; no lens end is named.
#[test]
fn on_the_close_up_finds_both_ends() {
    for (position, stage) in [
        (62_000, sweep_at as fn(u16, (u16, u16)) -> Stage),
        (60_400, sweep_at),
        (47_371, search),
    ] {
        let mut rig = Rig::new(position, weevil(true));
        let (o, pass) = run(&mut rig, stage, true);
        assert_eq!(o.stage, "light", "from {position}: {o:?}");
        let p = pass.facts.peaks.as_ref().unwrap();
        let (lo, hi) = p.range.unwrap();
        assert!(
            (lo - 56_225.0).abs() < 60.0 && (hi - 60_600.0).abs() < 60.0,
            "from {position}: {lo} {hi}"
        );
        assert_eq!(p.off_ends(), (false, false), "from {position}");
        assert_eq!(pass.facts.lens_cut, (None, None));
        assert!(pass.extended >= 1 && pass.extended <= sweep::MAX_EXTENSIONS);
        assert!(pass.public().get("lens_cut").is_none());
        // Question 1 after rig day 10: across the windows' seams the pass
        // sends the host focus moves only, as one long sweep would.
        assert!(o.others.is_empty(), "from {position}: {:?}", o.others);
        // Review N4: the bars keep a sweep's spacing over a grown window.
        let bars = p.histogram();
        assert!(bars.len() > sweep::POSITIONS, "{}", bars.len());
        // About one spacing: the span over a whole number of bins.
        let width = bars[1][0] - bars[0][0];
        assert!(
            (width - sweep::spacing()).abs() < 10.0,
            "from {position}: {width}"
        );
        // Every request inside the lens's travel; every sweep move from
        // below (the approach) or upward.
        assert!(o.focus.iter().all(|&f| (1509..=63_487).contains(&f)));
    }
}

/// A subject that runs past the lens's end (in focus from 59,700 to
/// 65,100 in bands 600 apart, the last kept at 63,300; the lens stops at
/// 63,487). Off, the pass tells the owner to move the lens past an end it
/// cannot pass. On, the range stops at the end and nothing is moved past
/// it. The host's recorded end is named as recorded (review F2); an end the
/// sweep itself stood at when asked past it is named as the lens's end.
#[test]
fn past_the_lens_end_is_cut_there_and_said() {
    let deep: Vec<Option<f64>> = (0..COLS * ROWS)
        .map(|t| {
            let (c, r) = (t % COLS, t / COLS);
            (r < ROWS - 2).then_some(59_700.0 + 600.0 * (c / 2) as f64)
        })
        .collect();
    let mut rig = Rig::new(62_000, deep.clone());
    let (o, _) = run(&mut rig, sweep_at, false);
    assert_eq!(
        o.error.as_deref(),
        Some(
            "The subject is still in focus at the sweep's far end, 63,487: move the lens past it and calibrate again"
        )
    );
    let recorded = sweep::LensEnd {
        at: 63_487,
        met: false,
    };
    let mut rig = Rig::new(62_000, deep.clone());
    let (o, pass) = run(&mut rig, sweep_at, true);
    assert_eq!(o.stage, "light", "{o:?}");
    assert_eq!(pass.facts.lens_cut, (None, Some(recorded)));
    assert_eq!(
        pass.public()["lens_cut"],
        json!({"low": null, "high": {"at": 63_487, "met": false}})
    );
    let row =
        |p: &measure::Pass| p.rows().into_iter().find(|r| r[0] == "In focus").unwrap()[1].clone();
    assert!(
        row(&pass).ends_with("63,487, to the lens's recorded end of travel"),
        "{}",
        row(&pass)
    );
    assert!(o.focus.iter().all(|&f| f <= 63_487));
    // The host had not met the end yet: the sweep asks past it, the lens
    // stops there, and that end is the lens's, met in this pass.
    let mut rig = Rig::new(62_000, deep);
    rig.known.1 = None;
    let (o, pass) = run(&mut rig, sweep_at, true);
    assert_eq!(o.stage, "light", "{o:?}");
    assert_eq!(
        pass.facts.lens_cut,
        (
            None,
            Some(sweep::LensEnd {
                at: 63_487,
                met: true
            })
        )
    );
    assert!(
        row(&pass).ends_with("63,487, cut off at the lens's end of travel"),
        "{}",
        row(&pass)
    );
}

/// A subject inside the first window (the dragonfly's kind, 32,400 to
/// 33,000): on and off send the same requests and find the same range.
#[test]
fn an_ordinary_subject_is_swept_the_same_on_and_off() {
    let thin: Vec<Option<f64>> = (0..COLS * ROWS)
        .map(|t| (t / COLS < ROWS - 2).then_some(32_400.0 + 60.0 * ((t % COLS) / 2) as f64))
        .collect();
    let mut a = Rig::new(32_700, thin.clone());
    let mut b = Rig::new(32_700, thin);
    let (on, p_on) = run(&mut a, sweep_at, true);
    let (off, p_off) = run(&mut b, sweep_at, false);
    assert_eq!(on, off);
    assert_eq!(on.stage, "light");
    let w = sweep::window(32_700, (1509, 63_487));
    assert_eq!(on.focus[0], w[0] - sweep::APPROACH);
    assert_eq!(on.focus[1..], w[..]);
    assert_eq!(p_on.facts.peaks, p_off.facts.peaks);
    assert_eq!(p_on.extended, 0);
    // The snapshot alike but for the seconds the sweeps took.
    let timeless = |mut v: Value| {
        v["seconds"] = Value::Null;
        v["sweep"]["seconds"] = Value::Null;
        v
    };
    assert_eq!(timeless(p_on.public()), timeless(p_off.public()));
    assert!(p_on.public().get("lens_cut").is_none());
}

/// A subject deeper than four windows (fifty patches of 2 x 2 tiles in
/// focus from 20,000 to 60,000, 816 apart) still fails after three windows
/// added, and says to mark the ends by hand (review N1).
#[test]
fn a_subject_deeper_than_the_windows_allowed_still_fails() {
    let deep: Vec<Option<f64>> = (0..COLS * ROWS)
        .map(|t| {
            let (c, r) = (t % COLS, t / COLS);
            (r < ROWS - 2).then(|| 20_000.0 + 816.0 * (c / 2 + 10 * (r / 2)) as f64)
        })
        .collect();
    let mut rig = Rig::new(40_000, deep);
    let (o, pass) = run(&mut rig, sweep_at, true);
    assert_eq!(o.stage, "failed", "{o:?}");
    assert_eq!(pass.extended, sweep::MAX_EXTENSIONS);
    assert!(
        o.error.as_deref().is_some_and(|e| e.starts_with(
            "The subject is deeper than the calibration can follow: still in focus at the sweep's"
        ) && e
            .ends_with("after 3 added windows. Mark Start and End by hand")),
        "{o:?}"
    );
}

/// The windows added: on the first window's spacing, none past the lens.
#[test]
fn an_extension_continues_the_grid_and_stops_at_the_lens() {
    let w = sweep::window(60_000, (1509, 63_487));
    let down = sweep::extension(w[0], *w.last().unwrap(), -1, (1509, 63_487));
    assert_eq!(down.len(), sweep::POSITIONS - 1);
    assert_eq!(*down.last().unwrap(), w[0] - 187);
    assert_eq!(down[0], w[0] - 6000);
    assert!(down.windows(2).all(|p| p[0] < p[1]));
    // At the far end: the window already ends there.
    assert!(sweep::extension(w[0], 63_487, 1, (1509, 63_487)).is_empty());
    // Near the near end: it stops at the end itself.
    let low = sweep::extension(4_000, 10_000, -1, (1509, 63_487));
    assert_eq!(low[0], 1509);
    assert!(low.iter().all(|&p| p >= 1509));
}

/// The plan's Depth line when the survey is still in focus at a lens end
/// the sweep's kept range reached. Met in this pass: the subject is cut
/// off. Only recorded by the host: the plan stops there and the line keeps
/// main's advice to move past it and calibrate again (review F2). Use sets
/// the end as the limit either way. No end from the sweep, or the survey
/// short of it: the line of before ("the subject may go on").
#[test]
fn the_plan_says_cut_off_at_the_lens_end() {
    let rig = Rig::new(62_000, weevil(true));
    let s = rig.snapshot();
    let at_end = json!({"survey":{"depth":{"in_focus_first":59_400.0,"in_focus_last":63_487.0,
        "reaches_first":false,"reaches_last":true,"suggested_start":59_340.0,"suggested_end":null}}});
    let r = plan::in_focus(&at_end).unwrap();
    let end = |met| (None, Some(sweep::LensEnd { at: 63_487, met }));
    let line = plan::lens_end_line(&r, &s, "In focus from 59,400 to 63,487", end(true)).unwrap();
    assert!(
        line.text.contains(
            "Still in focus at the lens's end of travel, 63,487, met in this calibration"
        ) && line.text.contains("the subject is cut off"),
        "{}",
        line.text
    );
    assert_eq!(
        line.action.map(|a| a.1),
        Some(plan::PlanIntent::UseSubjectBounds(59_340, 63_487))
    );
    let line = plan::lens_end_line(&r, &s, "In focus from 59,400 to 63,487", end(false)).unwrap();
    assert!(
        line.text.contains(
            "Still in focus at the lens's recorded end, 63,487: the plan stops there. If the lens can focus further, move it past that end and calibrate again."
        ) && !line.text.contains("cut off"),
        "{}",
        line.text
    );
    assert_eq!(
        line.action.map(|a| a.1),
        Some(plan::PlanIntent::UseSubjectBounds(59_340, 63_487))
    );
    // The fill uses the end as the limit (as it did: measured_bounds).
    assert_eq!(
        measure::measured_bounds(&at_end["survey"], None),
        Some((59_340, 63_487))
    );
    // No end from the sweep (review F1): the line of before.
    assert!(plan::lens_end_line(&r, &s, "x", (None, None)).is_none());
    // Short of the lens's end: not a lens end.
    let short = json!({"survey":{"depth":{"in_focus_first":59_400.0,"in_focus_last":62_000.0,
        "reaches_first":false,"reaches_last":true,"suggested_start":59_340.0}}});
    let r = plan::in_focus(&short).unwrap();
    assert!(plan::lens_end_line(&r, &s, "x", end(true)).is_none());
}

/// Review F3: Use never offers marks the host's travel check refuses. The
/// starting mark is approached from 128 units before it, so at a lens end
/// on its side it is held 128 inside (an upward plan's Start at the near
/// end; a downward plan's Start at the far end); the line says so.
#[test]
fn the_use_marks_are_ones_the_host_accepts() {
    let rig = Rig::new(3_000, weevil(false));
    let mut s = rig.snapshot();
    let near = sweep::LensEnd {
        at: 1509,
        met: false,
    };
    // The survey after a near cut starts at 1,637 (`survey_reach`).
    assert_eq!(
        measure::survey_reach((1509, 63_487), 128, true),
        (1637, 63_487)
    );
    assert_eq!(
        measure::survey_reach((1509, 63_487), 128, false),
        (1509, 63_487)
    );
    let low = json!({"survey":{"depth":{"in_focus_first":1_637.0,"in_focus_last":4_400.0,
        "reaches_first":true,"reaches_last":false,"suggested_end":4_450.0}}});
    let r = plan::in_focus(&low).unwrap();
    let line = plan::lens_end_line(&r, &s, "x", (Some(near), None)).unwrap();
    assert_eq!(
        line.action.map(|a| a.1),
        Some(plan::PlanIntent::UseSubjectBounds(1637, 4450))
    );
    assert!(line.text.contains("recorded end, 1,509"), "{}", line.text);
    // A downward plan (Start above End) cut at the far end: Start, the
    // high mark, held 128 inside 63,487.
    let plan = s.host.plan.as_mut().unwrap();
    (plan.start, plan.end) = (60_220, 58_197);
    let high = json!({"survey":{"depth":{"in_focus_first":59_400.0,"in_focus_last":63_487.0,
        "reaches_first":false,"reaches_last":true,"suggested_start":59_340.0}}});
    let r = plan::in_focus(&high).unwrap();
    let far = sweep::LensEnd {
        at: 63_487,
        met: true,
    };
    let line = plan::lens_end_line(&r, &s, "x", (None, Some(far))).unwrap();
    assert_eq!(
        line.action.map(|a| a.1),
        Some(plan::PlanIntent::UseSubjectBounds(59_340, 63_359))
    );
    assert!(
        line.text.contains("held 128 units inside it"),
        "{}",
        line.text
    );
    assert_eq!(plan::startable(59_340, 63_487, &s), (59_340, 63_359));
}

// ---------------------------------------------------------------------
// (b) The plan's expected size.

/// Sony codes: numerator << 16 | denominator.
fn code(n: u64, d: u64) -> u64 {
    (n << 16) | d
}

/// Night 9's tile as stored (`closeup-cal/stored-sizes.json`, MEASURED from
/// its receipts and journal): 480 RAWs at 2.5 s, 240 at 1/8 s, 240 at
/// 1/80 s; 29,825,918,005 bytes in all.
fn night9_tile() -> StoredRaws {
    StoredRaws {
        folder: "stack-1797504313105-91147".into(),
        model: "ILCE-7CR".into(),
        raw_format: "sony-uncompressed".into(),
        raws: 960,
        original: 124_642_824,
        stored: 31_068_664,
        encoding: "strehl-archive-v2".into(),
        // In code order, as the reader gives them.
        by_shutter: Some(vec![
            ShutterStored {
                shutter: code(1, 8),
                raws: 240,
                stored: 26_371_967,
            },
            ShutterStored {
                shutter: code(1, 80),
                raws: 240,
                stored: 21_933_475,
            },
            ShutterStored {
                shutter: code(25, 10),
                raws: 480,
                stored: 37_984_608,
            },
        ]),
        iso: Some(100),
    }
}

/// Night 7's first weevil stack as stored: 244 RAWs at 5 s, 124 at 0.5 s.
fn night7() -> StoredRaws {
    StoredRaws {
        folder: "stack-1797418181422-52011".into(),
        model: "ILCE-7CR".into(),
        raw_format: "sony-uncompressed".into(),
        raws: 368,
        original: 125_306_234,
        stored: 35_080_918,
        encoding: "strehl-archive-v2".into(),
        by_shutter: Some(vec![
            ShutterStored {
                shutter: code(50, 10),
                raws: 244,
                stored: 38_073_902,
            },
            ShutterStored {
                shutter: code(5, 10),
                raws: 124,
                stored: 29_191_498,
            },
        ]),
        iso: Some(100),
    }
}

/// The tile's plan: 58,197 to 60,220 at step 17 (120 planes), four-shot,
/// 2.5 s, highlight groups every second plane at 1/8 s and 1/80 s, ISO 100;
/// `sample` the newest run and the size sample at ISO 100.
fn tile_snapshot(sample: StoredRaws) -> Snapshot {
    let mut s = Snapshot {
        online: true,
        observed: Some(Instant::now()),
        receiver: json!({"ok":true,"free_bytes":56_000_000_000u64,"compress_raw":true,"archive_format":2}),
        stored: vec![sample.clone()],
        samples: vec![StoredRaws {
            iso: Some(100),
            ..sample
        }],
        ..Default::default()
    };
    s.set_state(json!({"camera_revision":4,"plan_revision":3,"sequence_id":2,"phase":"ready",
        "connected":true,"busy":false,"editable":true,"position":58197,"camera_model":"ILCE-7CR",
        "plan":{"start":58197,"end":60220,"step":17,"settle_ms":500,"approach":128,"capture_timeout_s":120,
            "highlight":{"shutter":code(1, 8),"every":2,"first_plane":1,"last_plane":4_294_967_295u64,
                "shots":4,"shorter":code(1, 80),"react":true}},
        "start_set":true,"end_set":true,"planned":120,"shots_per_plane":4,"raw_max_bytes":167_772_160u64,
        "exposure":{"iso":100,"shutter":code(25, 10),"iso_options":[100],"shutter_options":[code(25, 10)],
            "writable":true,"mode":"M","problem":null}}));
    s
}

/// The tile priced from its own sizes is what it stored (29.83 GB); from
/// night 7's, +10.6 % (night 7 stored no rung as dark as 1/8 s or 1/80 s:
/// both at its darkest, 0.5 s, plus 5 %); the estimate before read 14.9 GB
/// (the base groups' 480 RAWs at the run's mean). Every RAW is counted: 960.
#[test]
fn the_expected_size_counts_every_raw_by_its_kind() {
    let s = tile_snapshot(night9_tile());
    assert_eq!(plan::plane_count(58_197, 60_220, 17), 120);
    assert_eq!(plan::stack_raw_count(&s, 120), 960);
    assert_eq!(plan::stack_raws(&s, 120).0, 480);
    let base = Some(code(25, 10));
    let own = plan::expected_stack_bytes(&s, 120, base).unwrap() as f64;
    let stored = 29_825_918_005.0;
    assert!((own / stored - 1.0).abs() < 0.001, "{own}");
    // The estimate before: 480 RAWs at the mean.
    let before = plan::expected_per_raw(&s).unwrap() * 480;
    assert_eq!(before, 31_068_664 * 480);
    assert!((before as f64 / stored - 0.5).abs() < 0.001);
    let s7 = tile_snapshot(night7());
    let from7 = plan::expected_stack_bytes(&s7, 120, base).unwrap() as f64;
    let want = 480.0 * 38_073_902.0 + 480.0 * 29_191_498.0 * plan::UNSTORED_MARGIN;
    assert!((from7 - want).abs() < 2.0, "{from7} against {want}");
    assert!((from7 / stored - 1.106).abs() < 0.002, "{}", from7 / stored);
    // A plan without highlight groups: the base RAWs at the base size.
    let mut plain = tile_snapshot(night9_tile());
    plain.host.plan.as_mut().unwrap().highlight = None;
    assert_eq!(plan::stack_raw_count(&plain, 120), 480);
    assert_eq!(
        plan::expected_stack_bytes(&plain, 120, base),
        Some(37_984_608 * 480)
    );
    // A sample without sizes by shutter is no sample: no figure.
    let mut flat = night9_tile();
    flat.by_shutter = None;
    assert_eq!(
        plan::expected_stack_bytes(&tile_snapshot(flat), 120, base),
        None
    );
}

/// After rig day 10 (R1, R3, R5, R6): the figure is priced from the newest
/// size sample at the plan's ISO only, never from a run of another ISO or a
/// run that is not a stack; an exposure the sample never stored is priced
/// from its nearest stored one plus 5 %, never from an older run; it never
/// exceeds the host's own bound for the same RAWs; with no sample there is
/// no figure (never the camera's worst case), and the step row, the strip and
/// the review card agree.
#[test]
fn the_sample_is_the_newest_stack_at_the_plan_iso() {
    let base = Some(code(25, 10));
    let stored = 29_825_918_005.0;
    // The owner's ISO 800 stack of 2026-12-09 (MEASURED, its receipts and
    // journal: 1.6 s 99.2 MB, 0.4 s 86.5 MB, 1/40 s 55.3 MB), newest of all.
    let iso800 = StoredRaws {
        folder: "stack-1796854665711-8919".into(),
        raws: 192,
        stored: 80_314_705,
        original: 134_422_165,
        by_shutter: Some(vec![
            ShutterStored {
                shutter: 1_048_586,
                raws: 64,
                stored: 99_200_000,
            },
            ShutterStored {
                shutter: 262_154,
                raws: 64,
                stored: 86_490_000,
            },
            ShutterStored {
                shutter: 65_576,
                raws: 64,
                stored: 55_260_000,
            },
        ]),
        iso: Some(800),
        ..night9_tile()
    };
    let mut s = tile_snapshot(night9_tile());
    s.stored = vec![iso800.clone()];
    s.samples.insert(0, iso800.clone());
    let got = plan::expected_stack_bytes(&s, 120, base).unwrap() as f64;
    assert!((got / stored - 1.0).abs() < 0.001, "{}", got / stored);
    // Only the ISO 800 stack: no sample at ISO 100, so no figure, and the
    // step table, the strip and the review card show none.
    let mut only800 = tile_snapshot(night9_tile());
    only800.stored = vec![iso800.clone()];
    only800.samples = vec![iso800];
    assert_eq!(plan::expected_stack_bytes(&only800, 120, base), None);
    // The step row and strip take this path only with the switch on; off,
    // they keep main's figure (rule R7).
    let on = crate::capture_client::plan_bytes_on();
    let row = plan::step_row(&only800, 17, 17, 500, Some(121.0));
    if on {
        assert_eq!(row.bytes, None);
        assert!(!plan::strip_summary(&only800, &[row]).contains("GB"));
    }
    // A sample that stored the base only: the rungs at the base plus 5 %.
    let base_only = StoredRaws {
        by_shutter: Some(vec![ShutterStored {
            shutter: code(25, 10),
            raws: 400,
            stored: 37_984_608,
        }]),
        ..night9_tile()
    };
    let s = tile_snapshot(base_only);
    let high = plan::expected_stack_bytes(&s, 120, base).unwrap() as f64;
    let want = 37_984_608.0 * (480.0 + 480.0 * plan::UNSTORED_MARGIN);
    assert!((high - want).abs() < 2.0, "{high} against {want}");
    // The host's bound: 1.15 x the largest at the ISO (39,070,310 on the
    // tile), the first group at the camera's limit, 512 MiB: 44.22 GB. A
    // bound below the figure clips it.
    let mut bounded = tile_snapshot(night9_tile());
    bounded.host.storage_frame_bytes = Some(44_930_857);
    let bound = plan::host_bound(&bounded, 960).unwrap();
    assert!((bound as f64 / 1e9 - 44.22).abs() < 0.01, "{bound}");
    assert!(plan::expected_stack_bytes(&bounded, 120, base).unwrap() <= bound);
    bounded.host.storage_frame_bytes = Some(20_000_000);
    assert_eq!(
        plan::expected_stack_bytes(&bounded, 120, base),
        plan::host_bound(&bounded, 960)
    );
    // The step row, the strip and the review card's figure: one number
    // (with the switch on; off is main's figure).
    if !on {
        return;
    }
    let s = tile_snapshot(night9_tile());
    let row = plan::step_row(&s, 17, 17, 500, Some(121.0));
    let expected = plan::expected_stack_bytes(&s, 120, base);
    assert_eq!(row.bytes, expected);
    assert!(
        plan::strip_summary(&s, &[row])
            .ends_with(&super::super::style::gigabytes(expected.unwrap())),
        "{}",
        plan::strip_summary(&s, &[plan::step_row(&s, 17, 17, 500, Some(121.0))])
    );
}

/// Night 9's tile read by the product's own reader (read only; run by hand
/// with `CLOSEUP_RUN=<the tile's folder>`): a size sample at ISO 100 with
/// three shutters and 960 RAWs, and the plan priced from it equal to what it
/// stored.
#[test]
#[ignore = "needs night 9's capture folder"]
fn the_night9_tile_reads_by_shutter() {
    let Ok(folder) = std::env::var("CLOSEUP_RUN") else {
        return;
    };
    let folder = std::path::PathBuf::from(folder);
    let mut past = crate::capture_client::stored_raws(&folder).unwrap();
    let (iso, sizes) = crate::capture_client::size_sample(&folder).unwrap();
    eprintln!(
        "{} RAWs, mean {}; ISO {iso}; by shutter {sizes:?}",
        past.raws, past.stored
    );
    assert_eq!(iso, 100);
    assert_eq!(sizes.iter().map(|x| x.raws).sum::<usize>(), 960);
    assert_eq!(sizes, night9_tile().by_shutter.unwrap());
    past.by_shutter = Some(sizes);
    let s = tile_snapshot(past);
    let bytes = plan::expected_stack_bytes(&s, 120, Some(code(25, 10))).unwrap();
    eprintln!("expected {bytes} against 29825918005 stored");
    assert!((bytes as f64 / 29_825_918_005.0 - 1.0).abs() < 0.001);
}

/// Sizes between and past the shutters a run took: linear in stops
/// between, held at the ends (never below the darkest measured); past the
/// darkest by more than half a stop, plus 5 %.
#[test]
fn stored_sizes_by_stops_interpolate_and_hold_at_the_ends() {
    let by = night7().by_shutter.unwrap();
    let at = |s: f64| plan::stored_at_stops(&by, s).unwrap();
    assert_eq!(at(0.0), 38_073_902.0);
    assert_eq!(at(10.0), 29_191_498.0, "held at the darkest");
    let mid = at(10f64.log2() / 2.0);
    assert!((mid - 0.5 * (38_073_902.0 + 29_191_498.0)).abs() < 1.0);
    assert!(plan::stored_at_stops(&[], 0.0).is_none());
    let sample = |s: f64| plan::sample_at_stops(&by, s).unwrap();
    assert_eq!(
        sample(10f64.log2() + 0.4),
        29_191_498.0,
        "within half a stop"
    );
    assert_eq!(sample(10.0), 29_191_498.0 * plan::UNSTORED_MARGIN);
}

/// R1 and R2: a size sample is a finished capture stack (`capture_kind`
/// `plan`, `result.json`, at least eight RAWs, one ISO) whose receipts pair
/// with the journal's RAWs in order and by size; the bytes are each RAW's
/// stored bytes. Anything else is no sample.
#[test]
fn sizes_by_shutter_pair_receipts_with_the_journal() {
    let receipts = vec![
        ("frame-000001.ARW".to_string(), 100, 40),
        ("frame-000002.ARW".to_string(), 101, 42),
        ("frame-000003.ARW".to_string(), 102, 20),
    ];
    let journal = vec![(7, 100), (7, 101), (9, 102)];
    assert_eq!(
        crate::capture_client::stored_by_shutter(&receipts, &journal),
        vec![
            ShutterStored {
                shutter: 7,
                raws: 2,
                stored: 41
            },
            ShutterStored {
                shutter: 9,
                raws: 1,
                stored: 20
            }
        ]
    );
    let mismatch = vec![(7, 100), (7, 999), (9, 102)];
    assert!(crate::capture_client::stored_by_shutter(&receipts, &mismatch).is_empty());
    assert!(crate::capture_client::stored_by_shutter(&receipts, &journal[..2]).is_empty());
    // A run folder, as the receiver and host write it: two four-shot groups
    // at 7 and one at 9 (12 RAWs), original sizes 100 + i, stored 40 + i.
    let dir = tempfile::tempdir().unwrap();
    let run = dir.path();
    let write_run = |isos: [u64; 3], raws: usize| {
        let mut receipts_text = String::from(
            "{\"logical_name\":\"manifest.json\",\"ok\":true,\"bytes\":10,\"storage_bytes\":10}\n",
        );
        for i in 0..raws {
            receipts_text.push_str(
                &json!({"logical_name":format!("frame-{:06}.ARW", i + 1),"ok":true,"bytes":100 + i,
                    "storage_bytes":40 + i,"storage_encoding":"strehl-archive-v2"})
                .to_string(),
            );
            receipts_text.push('\n');
        }
        std::fs::write(run.join("transfer-receipts.jsonl"), receipts_text).unwrap();
        let group = |iso: u64, shutter: u64, from: usize, n: usize| {
            json!({"event":"capture_buffered","data":{"exposure":{"iso":iso,"shutter":shutter},
                "response":{"camera_reply":{"files":(from..from + n).map(|b| json!({"bytes":100 + b})).collect::<Vec<_>>()}}}})
            .to_string()
        };
        let n = raws / 3;
        std::fs::write(
            run.join("events.jsonl"),
            format!(
                "{}\n{}\n{}\n{}\n",
                json!({"event":"created"}),
                group(isos[0], 7, 0, n),
                group(isos[1], 7, n, n),
                group(isos[2], 9, 2 * n, raws - 2 * n)
            ),
        )
        .unwrap();
    };
    write_run([100, 100, 100], 12);
    std::fs::write(run.join("manifest.json"), r#"{"capture_kind":"plan"}"#).unwrap();
    assert_eq!(
        crate::capture_client::size_sample(run),
        None,
        "not finished"
    );
    std::fs::write(run.join("result.json"), "{}").unwrap();
    let (iso, sizes) = crate::capture_client::size_sample(run).unwrap();
    assert_eq!(iso, 100);
    assert_eq!(
        sizes,
        vec![
            ShutterStored {
                shutter: 7,
                raws: 8,
                stored: (40..48).sum::<u64>() / 8
            },
            ShutterStored {
                shutter: 9,
                raws: 4,
                stored: (48..52).sum::<u64>() / 4
            }
        ]
    );
    // Not a stack: a test shot (a proof plane is one), a survey, an aperture
    // arm, or a host too old to say.
    for kind in [
        r#"{"capture_kind":"test"}"#,
        r#"{"capture_kind":"survey"}"#,
        r#"{"capture_kind":"positions"}"#,
        "{}",
    ] {
        std::fs::write(run.join("manifest.json"), kind).unwrap();
        assert_eq!(crate::capture_client::size_sample(run), None, "{kind}");
    }
    std::fs::write(run.join("manifest.json"), r#"{"capture_kind":"plan"}"#).unwrap();
    // Two ISOs in one run, or fewer than eight RAWs: no sample.
    write_run([100, 800, 100], 12);
    assert_eq!(crate::capture_client::size_sample(run), None, "mixed ISO");
    write_run([100, 100, 100], 6);
    assert_eq!(crate::capture_client::size_sample(run), None, "six RAWs");
}
