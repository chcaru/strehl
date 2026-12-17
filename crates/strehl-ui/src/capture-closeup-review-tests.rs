//! Lane closeup-cal, after its review (`experiments/frontier-impl-2026-12-10/
//! closeup-cal-review.md`): the reviewer's failing inputs, kept as the
//! product's tests with the architect's rulings as their expectations. The
//! simulated lens and live view are the reviewer's (the lane's, copied);
//! every pass runs through the product's `poll_pass`. Written to compile on
//! the code before the fix too, so each finding's test is shown failing
//! there (the record says how).
//!
//! Traces of every Focus request go to `REVIEW_OUT` when it is set, one file a
//! case, so the switch-on, switch-off and main runs can be diffed outside.
use super::super::measure::{self, Stage};
use super::super::sweep;
use super::super::tools::Calibration;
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
    /// The host's move: kept at a recorded end it would cross from inside
    /// (`LensTravel::keep_inside`); the lens stops at its real ends.
    fn move_to(&mut self, target: u16) {
        let kept = strehl_capture::model::LensTravel {
            near: self.known.0,
            far: self.known.1,
        }
        .keep_inside(self.position, target);
        self.position = if kept > self.travel.1 {
            self.known.1 = Some(self.travel.1);
            self.travel.1
        } else if kept < self.travel.0 {
            self.known.0 = Some(self.travel.0);
            self.travel.0
        } else {
            kept
        };
        // Landed beyond a recorded end: the host widens it.
        if self.known.1.is_some_and(|f| self.position > f) {
            self.known.1 = Some(self.position);
        }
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
            "exposure":{"iso":100,"shutter":65546,"iso_options":[100],"shutter_options":[65546,65541],
                "writable":true,"mode":"M","problem":null},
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

/// A pass from a sweep at the lens (or the whole-travel search) until it
/// leaves the sweeps; the workspace is returned for the stages after.
fn run_ws(
    rig: &mut Rig,
    search: bool,
    extend: bool,
) -> (Outcome, CaptureWorkspace, tempfile::TempDir) {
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
        ws,
        dir,
    )
}

fn run(rig: &mut Rig, search: bool, extend: bool) -> (Outcome, measure::Pass) {
    let (o, mut ws, _dir) = run_ws(rig, search, extend);
    (o, std::mem::take(&mut ws.pass))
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

/// The readout's In focus row.
fn row(p: &measure::Pass) -> String {
    p.rows()
        .into_iter()
        .find(|r| r[0] == "In focus")
        .map(|r| r[1].clone())
        .unwrap_or_default()
}

/// What the host's travel check (`session.rs` `within_travel`) refuses for
/// an upward run over `positions` approached from `approach` below its
/// first: a position past an end, or the approach's start past the near end.
fn host_refuses(travel: (u16, u16), positions: &[u16], approach: u16) -> Option<String> {
    let t = strehl_capture::model::LensTravel {
        near: Some(travel.0),
        far: Some(travel.1),
    };
    if let Some((p, side, end)) = t.outside(positions.iter().copied()) {
        return Some(format!("Focus {p} is past the lens's {side} end ({end})"));
    }
    let first = *positions.first()?;
    match u16::try_from(i32::from(first) - i32::from(approach)) {
        Ok(from) => t.outside([from]).map(|(_, side, end)| {
            format!(
                "The approach to {first} would start at {from}, past the lens's {side} end ({end})"
            )
        }),
        Err(_) => Some(format!("The approach to {first} starts below 0")),
    }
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
        assert_eq!(row(&p_on), row(&p_off));
    }
}

/// A subject 3,400 units deep seeded 1,600 above its far end: off moves the
/// window once and finds it; on grows the window once. Same range.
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
    assert!((r_on.0 - r_off.0).abs() < 60.0 && (r_on.1 - r_off.1).abs() < 60.0);
}

/// Review finding 1 (ruling F1). Night 9's band (56,225 to 60,149) and a
/// 4 x 4 patch that only sharpens toward the lens's far end (in focus at
/// 63,900, past what the lens reaches): a pin head, a fibre, a highlight's
/// rim. Lens at 62,000. The kept range ends at the band: no lens end may be
/// named, and the readout shows the kept range as main does.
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
    assert_eq!(off.stage, "light");
    assert_eq!(on.stage, "light", "{on:?}");
    let (_, hi) = p_on.facts.peaks.as_ref().unwrap().range.unwrap();
    assert!(hi < 60_300.0, "no kept peak past the band: {hi}");
    assert!(p_on.public().get("lens_cut").is_none(), "{}", p_on.public());
    let words = row(&p_on);
    assert!(!words.contains("end of travel"), "{words}");
    assert!(
        words.ends_with(&super::super::style::focus_units(hi.round() as u16)),
        "{words}"
    );
}

/// Review finding 3 (ruling F3). The low end of travel (1,509): a subject
/// in focus from 800 to 4,400 (past the near end), lens at 3,000. On, the
/// survey that follows the sweep must be one the host's travel check
/// accepts: an upward run whose approach starts inside the near end.
#[test]
fn review_cut_at_the_near_end() {
    let foci = band(800.0, 4_400.0);
    let mut a = Rig::new(3_000, foci.clone());
    let (on, mut ws, _dir) = run_ws(&mut a, false, true);
    let mut b = Rig::new(3_000, foci);
    let (off, _) = run(&mut b, false, false);
    assert!(off.error.is_some(), "{off:?}");
    assert_eq!(on.stage, "light", "{on:?}");
    let s = ws.connection.as_ref().unwrap().snapshot();
    let busiest = ws.pass.facts.busiest.unwrap();
    let _ = ws.start_survey(&s, busiest, (65_546, 65_541), Instant::now());
    let Calibration::Switching { positions, .. } = &ws.calibration else {
        panic!("no survey asked for: {}", ws.calibration.stage());
    };
    assert_eq!(
        host_refuses((1509, 63_487), positions, 128),
        None,
        "survey from {:?}",
        positions.first()
    );
}

/// Review finding 2 (ruling F2). A far end the host holds that is not the
/// lens's (a stall taken for an end: `LensTravel` says it happens and widens
/// the end when the lens later lands beyond it). The lens really reaches
/// 63,487; the host's record says 60,000. Night 9's band runs to 60,149;
/// lens at 59,000. The end is a recorded one: never said as certain.
#[test]
fn review_a_stale_far_end_is_taken_for_the_lens_end() {
    let foci = band(56_225.0, 60_149.0);
    let mut a = Rig::new(59_000, foci.clone());
    a.known.1 = Some(60_000);
    let (on, p_on) = run(&mut a, false, true);
    let mut b = Rig::new(59_000, foci);
    b.known.1 = Some(60_000);
    let (off, _) = run(&mut b, false, false);
    assert!(
        off.error
            .as_deref()
            .is_some_and(|e| e.contains("move the lens past it")),
        "{off:?}"
    );
    assert_eq!(on.stage, "light", "{on:?}");
    let words = row(&p_on);
    assert!(!words.contains("cut off"), "{words}");
    assert!(
        words.ends_with("60,000, to the lens's recorded end of travel"),
        "{words}"
    );
}

/// Both sides off at once (a subject 12,000 deep around the seed): the pass
/// grows both ways and finds it.
#[test]
fn review_both_sides_grow() {
    let foci = band(20_000.0, 32_000.0);
    let mut a = Rig::new(26_000, foci);
    let (on, p_on) = run(&mut a, false, true);
    trace("both-sides-on", &on, &p_on);
    assert_eq!(on.stage, "light", "{on:?}");
}
