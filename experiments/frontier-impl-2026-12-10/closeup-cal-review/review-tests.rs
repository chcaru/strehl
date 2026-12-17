//! Review of lane closeup-cal: failing inputs the lane's tests do not hold.
//! Included only while the review runs (a `#[path]` module in
//! `capture-station.rs`, never committed there). The simulated lens and live
//! view are the lane's (`capture-closeup-pass-tests.rs`), copied so this file
//! stands alone; every pass runs through the product's `poll_pass`.
//!
//! Traces of every Focus request go to `REVIEW_OUT` when it is set, one file a
//! case, so the switch-on, switch-off and main runs can be diffed outside.
use super::super::measure::{self, Stage};
use super::super::sweep;
use super::*;
use crate::capture_client::TestInbox;
use eframe::egui;
use serde_json::{Value, json};
use std::sync::Arc;

const COLS: usize = 20;
const ROWS: usize = 12;
const CURVE: f64 = 400.0;

struct Rig {
    position: u16,
    travel: (u16, u16),
    known: (Option<u16>, Option<u16>),
    generation: u64,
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
            "plan":{"start":23850,"end":25206,"step":8,"settle_ms":500,"approach":128,"capture_timeout_s":120},
            "start_set":true,"end_set":true,"planned":170,"shots_per_plane":4,"raw_max_bytes":80000000,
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

#[derive(Debug)]
struct Outcome {
    focus: Vec<u16>,
    stage: &'static str,
    error: Option<String>,
}

fn run(rig: &mut Rig, search: bool, extend: bool) -> (Outcome, measure::Pass) {
    let dir = tempfile::tempdir().unwrap();
    let mut ws = CaptureWorkspace::new(Some(dir.path().join("capture.json")));
    let (connection, inbox): (Connection, TestInbox) = Connection::detached(rig.snapshot());
    ws.connection = Some(connection);
    let reach = (rig.known.0.unwrap_or(0), rig.known.1.unwrap_or(u16::MAX));
    let now = Instant::now();
    ws.pass = measure::Pass {
        stage: if search {
            measure::start_search(reach, now)
        } else {
            measure::start_sweep(rig.position, reach, now)
        },
        searched: search,
        w0: measure::DEFAULT_DEPTH,
        started: Some(now),
        extend,
        ..Default::default()
    };
    let mut focus = Vec::new();
    for _ in 0..40_000 {
        rig.generation += 1;
        ws.connection.as_ref().unwrap().replace(rig.snapshot());
        let s = ws.connection.as_ref().unwrap().snapshot();
        ws.poll_pass(&s, Instant::now());
        let mut sent = false;
        while let Some(r) = inbox.command() {
            if let Command::Focus { target } = r.command {
                focus.push(target);
                rig.move_to(target);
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
    let stage = ws.pass.stage_name();
    (
        Outcome {
            focus,
            stage,
            error,
        },
        std::mem::take(&mut ws.pass),
    )
}

/// Writes a trace for the diff outside: the stage, the error, the range and
/// every Focus request, one a line.
fn trace(name: &str, o: &Outcome, pass: &measure::Pass) {
    let Ok(dir) = std::env::var("REVIEW_OUT") else {
        return;
    };
    let range = pass.facts.peaks.as_ref().and_then(|p| p.range);
    let window = pass.facts.peaks.as_ref().map(|p| p.window);
    let mut text = format!(
        "stage {}\nerror {:?}\nrange {:?}\nwindow {:?}\nrequests {}\n",
        o.stage,
        o.error,
        range.map(|(a, b)| (a.round(), b.round())),
        window,
        o.focus.len()
    );
    for f in &o.focus {
        text.push_str(&format!("{f}\n"));
    }
    std::fs::write(std::path::Path::new(&dir).join(format!("{name}.txt")), text).unwrap();
}

fn band(from: f64, to: f64) -> Vec<Option<f64>> {
    (0..COLS * ROWS)
        .map(|t| {
            let (c, r) = (t % COLS, t / COLS);
            (r < ROWS - 2).then(|| from + (to - from) * (c / 2) as f64 / 9.0)
        })
        .collect()
}

/// The owner's usual whole-body plan at 1x (23,850 to 25,206): the seed the
/// marks give (their middle) and the whole-travel search. On and off must
/// send the same requests and find the same range; the traces go out for
/// the diff against main.
#[test]
fn review_ordinary_whole_body_same_requests() {
    let foci = band(23_850.0, 25_206.0);
    for (name, search) in [("ordinary-seed", false), ("ordinary-search", true)] {
        let mut a = Rig::new(24_528, foci.clone());
        let mut b = Rig::new(24_528, foci.clone());
        let (on, p_on) = run(&mut a, search, true);
        let (off, p_off) = run(&mut b, search, false);
        trace(&format!("{name}-on"), &on, &p_on);
        trace(&format!("{name}-off"), &off, &p_off);
        assert_eq!(on.focus, off.focus, "{name}");
        assert_eq!(on.stage, "light", "{name}: {on:?}");
        assert_eq!(off.stage, "light", "{name}");
        assert_eq!(p_on.facts.peaks, p_off.facts.peaks, "{name}");
        assert_eq!(p_on.extended, 0);
        eprintln!(
            "{name}: {} requests, range {:?}",
            on.focus.len(),
            p_on.facts.peaks.as_ref().and_then(|p| p.range)
        );
    }
}

/// A subject 3,400 units deep seeded 1,600 above its far end: off moves the
/// window once and finds it; on grows the window once. Same range; requests
/// counted for the record.
#[test]
fn review_one_move_case_on_and_off() {
    let foci = band(20_000.0, 23_400.0);
    let mut a = Rig::new(25_000, foci.clone());
    let mut b = Rig::new(25_000, foci);
    let (on, p_on) = run(&mut a, false, true);
    let (off, p_off) = run(&mut b, false, false);
    trace("one-move-on", &on, &p_on);
    trace("one-move-off", &off, &p_off);
    assert_eq!(on.stage, "light", "{on:?}");
    assert_eq!(off.stage, "light", "{off:?}");
    let (r_on, r_off) = (
        p_on.facts.peaks.as_ref().unwrap().range.unwrap(),
        p_off.facts.peaks.as_ref().unwrap().range.unwrap(),
    );
    eprintln!(
        "one move: on {} requests {:?}; off {} requests {:?}",
        on.focus.len(),
        r_on,
        off.focus.len(),
        r_off
    );
    assert!((r_on.0 - r_off.0).abs() < 60.0 && (r_on.1 - r_off.1).abs() < 60.0);
}

/// Night 9's band (56,225 to 60,149) and a 4 x 4 patch of tiles that only
/// sharpens toward the lens's far end (in focus at 63,900, past the end the
/// lens can reach): anything nearer than the subject that is still sharpening
/// at the end (a pin head, a fibre, a highlight's rim). Lens at 62,000, as on
/// night 9. What off and on do with it.
#[test]
fn review_detail_past_the_lens_end_beside_a_subject_that_fits() {
    let mut foci = band(56_225.0, 60_149.0);
    for (t, f) in foci.iter_mut().enumerate() {
        let (c, r) = (t % COLS, t / COLS);
        if c >= COLS - 4 && r < 4 {
            *f = Some(63_900.0);
        }
    }
    let mut a = Rig::new(62_000, foci.clone());
    let mut b = Rig::new(62_000, foci);
    let (on, p_on) = run(&mut a, false, true);
    let (off, p_off) = run(&mut b, false, false);
    trace("past-end-on", &on, &p_on);
    trace("past-end-off", &off, &p_off);
    let row = |p: &measure::Pass| {
        p.rows()
            .into_iter()
            .find(|r| r[0] == "In focus")
            .map(|r| r[1].clone())
    };
    eprintln!(
        "past end: off {} {:?} range {:?} row {:?}",
        off.stage,
        off.error,
        p_off.facts.peaks.as_ref().and_then(|p| p.range),
        row(&p_off)
    );
    eprintln!(
        "past end: on {} {:?} range {:?} cut {:?} row {:?}",
        on.stage,
        on.error,
        p_on.facts.peaks.as_ref().and_then(|p| p.range),
        p_on.facts.lens_cut,
        row(&p_on)
    );
    // What this review asserts is what happens, so the record can cite it.
    assert_eq!(off.stage, "light");
    assert_eq!(on.stage, "light");
    assert_eq!(p_on.facts.lens_cut, (None, Some(63_487)));
    let (_, hi) = p_on.facts.peaks.as_ref().unwrap().range.unwrap();
    assert!(hi < 60_300.0, "no kept peak past the band: {hi}");
}

/// The low end of travel (1,509): a subject in focus from 800 to 4,400 (past
/// the near end). On, the sweep names the near end; the survey then starts
/// at 1,509, and the host refuses an upward approach from 1,381.
#[test]
fn review_cut_at_the_near_end() {
    let foci = band(800.0, 4_400.0);
    let mut a = Rig::new(3_000, foci.clone());
    let (on, p_on) = run(&mut a, false, true);
    let mut b = Rig::new(3_000, foci);
    let (off, _) = run(&mut b, false, false);
    eprintln!("near end: off {} {:?}", off.stage, off.error);
    eprintln!(
        "near end: on {} {:?} cut {:?} range {:?}",
        on.stage,
        on.error,
        p_on.facts.lens_cut,
        p_on.facts.peaks.as_ref().and_then(|p| p.range)
    );
    assert_eq!(on.stage, "light", "{on:?}");
    assert_eq!(p_on.facts.lens_cut, (Some(1509), None));
    // The survey grid start_survey would ask for (range widened to the cut).
    let (lo, hi) = p_on.facts.peaks.as_ref().unwrap().range.unwrap();
    let (positions, _) = measure::survey_grid(
        (lo.min(1509.0), hi),
        lo,
        measure::DEFAULT_DEPTH,
        (65_546, 65_541),
        (1509, 63_487),
    );
    let first = positions[0];
    let approach_from = i32::from(first) - 128;
    eprintln!("near end: survey first {first}, approach from {approach_from}");
    let travel = strehl_capture::model::LensTravel {
        near: Some(1509),
        far: Some(63_487),
    };
    let outside = u16::try_from(approach_from)
        .ok()
        .and_then(|from| travel.outside([from]));
    eprintln!("near end: host's travel check on the approach: {outside:?}");
    assert!(outside.is_some(), "the host would refuse the approach");
}

/// A far end the host holds that is not the lens's (a stall taken for an end:
/// `LensTravel` says it happens and widens the end when the lens later lands
/// beyond it). The lens really reaches 63,487; the host's record says 60,000.
/// Night 9's band runs to 60,149. Off and on, from the lens at 59,000.
#[test]
fn review_a_stale_far_end_is_taken_for_the_lens_end() {
    let foci = band(56_225.0, 60_149.0);
    let mut a = Rig::new(59_000, foci.clone());
    a.known.1 = Some(60_000);
    let (on, p_on) = run(&mut a, false, true);
    let mut b = Rig::new(59_000, foci);
    b.known.1 = Some(60_000);
    let (off, _) = run(&mut b, false, false);
    let row = p_on
        .rows()
        .into_iter()
        .find(|r| r[0] == "In focus")
        .map(|r| r[1].clone());
    eprintln!("stale end: off {} {:?}", off.stage, off.error);
    eprintln!(
        "stale end: on {} {:?} cut {:?} row {:?}",
        on.stage, on.error, p_on.facts.lens_cut, row
    );
    assert_eq!(on.stage, "light", "{on:?}");
    assert_eq!(p_on.facts.lens_cut, (None, Some(60_000)));
}

/// Both sides off at once (a subject 12,000 deep around the seed): the pass
/// grows both ways and finds it.
#[test]
fn review_both_sides_grow() {
    let foci = band(20_000.0, 32_000.0);
    let mut a = Rig::new(26_000, foci);
    let (on, p_on) = run(&mut a, false, true);
    trace("both-sides-on", &on, &p_on);
    eprintln!(
        "both sides: {} {:?} extended {} requests {} range {:?}",
        on.stage,
        on.error,
        p_on.extended,
        on.focus.len(),
        p_on.facts.peaks.as_ref().and_then(|p| p.range)
    );
    assert_eq!(on.stage, "light", "{on:?}");
}
