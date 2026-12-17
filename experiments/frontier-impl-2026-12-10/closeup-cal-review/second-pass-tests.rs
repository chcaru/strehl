//! Review of lane closeup-cal, second pass (head 9fd9f93df): inputs against
//! the fixes. Included only while the review runs (a `#[path]` module in
//! `capture-station.rs`, never committed there). The simulated lens and live
//! view are the lane's; the host keeps a move at a recorded end from inside
//! it (`LensTravel::keep_inside`), widens an end the lens lands beyond, and
//! may stall once short of the real end (recorded as the end, as
//! `LensTravel::stopped` does). Every pass runs through `poll_pass`.
use super::super::measure::{self, Stage};
use super::super::plan;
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
    stall: Option<u16>,
    persistent: bool,
    generation: u64,
    foci: Vec<Option<f64>>,
    plan: Value,
}

impl Rig {
    fn new(position: u16, foci: Vec<Option<f64>>) -> Self {
        Self {
            position,
            travel: (1509, 63_487),
            known: (Some(1509), Some(63_487)),
            stall: None,
            persistent: false,
            generation: 1,
            foci,
            plan: json!({"start":23850,"end":25206,"step":8,"settle_ms":500,"approach":128,"capture_timeout_s":120}),
        }
    }
    fn move_to(&mut self, target: u16) {
        let kept = strehl_capture::model::LensTravel {
            near: self.known.0,
            far: self.known.1,
        }
        .keep_inside(self.position, target);
        // A stall short of the real far end, once: the host records it.
        if let Some(st) = self.stall
            && (self.position < st || self.persistent)
            && kept > st
        {
            self.position = st;
            self.known.1 = Some(st);
            if !self.persistent {
                self.stall = None;
            }
            return;
        }
        self.position = if kept > self.travel.1 {
            self.known.1 = Some(self.travel.1);
            self.travel.1
        } else if kept < self.travel.0 {
            self.known.0 = Some(self.travel.0);
            self.travel.0
        } else {
            kept
        };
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
            "busy":false,"editable":true,"position":self.position,"plan":self.plan,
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

fn run(rig: &mut Rig, extend: bool) -> (&'static str, Option<String>, measure::Pass) {
    let dir = tempfile::tempdir().unwrap();
    let mut ws = CaptureWorkspace::new(Some(dir.path().join("capture.json")));
    let (connection, inbox): (Connection, TestInbox) = Connection::detached(rig.snapshot());
    ws.connection = Some(connection);
    let reach = (rig.known.0.unwrap_or(0), rig.known.1.unwrap_or(u16::MAX));
    let now = Instant::now();
    ws.pass = measure::Pass {
        stage: measure::start_sweep(rig.position, reach, now),
        w0: measure::DEFAULT_DEPTH,
        started: Some(now),
        extend,
        ..Default::default()
    };
    for _ in 0..40_000 {
        rig.generation += 1;
        ws.connection.as_ref().unwrap().replace(rig.snapshot());
        let s = ws.connection.as_ref().unwrap().snapshot();
        ws.poll_pass(&s, Instant::now());
        let mut sent = false;
        while let Some(r) = inbox.command() {
            if let Command::Focus { target } = r.command {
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
    (stage, error, std::mem::take(&mut ws.pass))
}

fn band(from: f64, to: f64) -> Vec<Option<f64>> {
    (0..COLS * ROWS)
        .map(|t| {
            let (c, r) = (t % COLS, t / COLS);
            (r < ROWS - 2).then(|| from + (to - from) * (c / 2) as f64 / 9.0)
        })
        .collect()
}

fn with_patch(mut foci: Vec<Option<f64>>, cols: std::ops::Range<usize>, at: f64) -> Vec<Option<f64>> {
    for (t, f) in foci.iter_mut().enumerate() {
        let (c, r) = (t % COLS, t / COLS);
        if cols.contains(&c) && r < 4 {
            *f = Some(at);
        }
    }
    foci
}

fn row(p: &measure::Pass) -> String {
    p.rows()
        .into_iter()
        .find(|r| r[0] == "In focus")
        .map(|r| r[1].clone())
        .unwrap_or_default()
}

/// Point 1, exactly at the threshold: `next_extending` with a kept range
/// ending 374, 375 and 376 units short of a met far end that 5 % of the
/// tiles still peak at.
#[test]
fn second_pass_end_reach_boundary() {
    let peaks = |hi: f64| sweep::Peaks {
        cols: COLS,
        rows: ROWS,
        focus: vec![None; COLS * ROWS],
        range: Some((57_600.0, hi)),
        busiest: Some(60_000.0),
        kept: 120,
        at_first: 0,
        at_last: 10,
        prominent: 200,
        window: (57_487.0, 63_487.0),
        offset: 22.5,
    };
    eprintln!("end_reach {} spacing {}", sweep::end_reach(), sweep::spacing());
    for d in [374.0, 375.0, 376.0] {
        let n = sweep::next_extending(
            &peaks(63_487.0 - d),
            (Some(1509), Some(63_487)),
            (None, Some(63_487)),
            (1509, 63_487),
            0,
        );
        eprintln!("boundary: {d} short -> {n:?}");
    }
    // A lens whose travel is shorter than one window: the sweep's real
    // spacing against the fixed reach.
    let w = sweep::window(62_000, (60_000, 63_487));
    eprintln!(
        "short travel window: {} positions, spacing {}",
        w.len(),
        f64::from(w[1] - w[0])
    );
}

/// Point 1 through the pass: the band's top column moved toward the far end
/// with a patch sharpening past the end; where the end starts being named,
/// against the kept range's distance from it.
#[test]
fn second_pass_end_reach_through_the_pass() {
    for top in (62_950..=63_250).step_by(25) {
        let foci = with_patch(band(56_225.0, f64::from(top)), 16..20, 63_900.0);
        let mut rig = Rig::new(62_000, foci);
        let (stage, error, p) = run(&mut rig, true);
        let hi = p.facts.peaks.as_ref().and_then(|x| x.range).map(|r| r.1);
        eprintln!(
            "through: top {top} -> {stage} {error:?} kept hi {:?} short {:?} cut {:?} row {:?}",
            hi.map(f64::round),
            hi.map(|h| (63_487.0 - h).round()),
            p.facts.lens_cut,
            row(&p)
        );
    }
}

/// Point 1: a stray inside the travel next to the subject's end, and a stray
/// that runs from inside the travel to past the end. On and off.
#[test]
fn second_pass_strays_inside_the_travel() {
    for (name, foci) in [
        (
            "stray at 63,300",
            with_patch(band(56_225.0, 60_149.0), 16..20, 63_300.0),
        ),
        (
            "stray 63,250 to past the end",
            with_patch(
                with_patch(band(56_225.0, 60_149.0), 16..18, 63_250.0),
                18..20,
                63_900.0,
            ),
        ),
    ] {
        for extend in [false, true] {
            let mut rig = Rig::new(62_000, foci.clone());
            let (stage, error, p) = run(&mut rig, extend);
            eprintln!(
                "stray: {name} extend {extend}: {stage} {error:?} range {:?} cut {:?} row {:?}",
                p.facts
                    .peaks
                    .as_ref()
                    .and_then(|x| x.range)
                    .map(|(a, b)| (a.round(), b.round())),
                p.facts.lens_cut,
                row(&p)
            );
        }
    }
}

/// Point 2: the wording with the far end on record (the owner's case), with
/// it unknown, and with a stall short of the real end met in this pass.
#[test]
fn second_pass_met_and_recorded_words() {
    // A dense ramp (every tile its own depth), so tiles peak all the way to
    // the end: the subject really runs past the lens's far end.
    // (A ramp of one depth a tile was tried first: its vertical neighbours
    // differ by 480 units, so the coherence filter keeps nothing near the end
    // and no end is named; the lane's own banding is used instead.)
    let deep = with_patch(band(59_700.0, 63_300.0), 18..20, 63_900.0);
    for (name, known_far, stall, at) in [
        ("far end on record", Some(63_487), None, 62_000),
        ("far end unknown", None, None, 62_000),
        ("stall at 61,500 this session", None, Some(61_500), 60_000),
        ("stall at 63,300, persistent", None, Some(63_300), 62_000),
    ] {
        let persistent = name.contains("persistent");
        let mut rig = Rig::new(at, deep.clone());
        rig.known.1 = known_far;
        rig.stall = stall;
        rig.persistent = persistent;
        let (stage, error, p) = run(&mut rig, true);
        eprintln!(
            "words: {name}: {stage} {error:?} met {:?} cut {:?} row {:?} host far now {:?}",
            p.met,
            p.facts.lens_cut,
            row(&p),
            rig.known.1
        );
        if let Some(end) = p.facts.lens_cut.1 {
            let survey = json!({"survey":{"depth":{"in_focus_first":59_700.0,"in_focus_last":f64::from(end.at),
                "reaches_first":false,"reaches_last":true,"suggested_start":59_640.0,"suggested_end":null}}});
            let r = plan::in_focus(&survey).unwrap();
            let line = plan::lens_end_line(&r, &rig.snapshot(), "In focus", p.facts.lens_cut);
            eprintln!(
                "words: {name}: Depth line {:?}",
                line.map(|l| (l.text, l.action.map(|a| a.1)))
            );
        }
    }
}

/// Point 3: `plan::startable` against the host's own plan rules
/// (`Plan::positions`, `Plan::direction`, `LensTravel::outside`, the
/// approach as `session.rs` `within_travel` takes it), both directions, two
/// approaches, marks at either end.
#[test]
fn second_pass_startable_against_the_host_rule() {
    let travel = strehl_capture::model::LensTravel {
        near: Some(1509),
        far: Some(63_487),
    };
    let mut rig = Rig::new(30_000, band(20_000.0, 21_000.0));
    let mut bad = 0;
    for approach in [128u16, 300] {
        for (start, end) in [(23_850u16, 25_206u16), (25_206, 23_850)] {
            for (lo, hi) in [(1509u16, 4450u16), (59_340, 63_487), (1509, 63_487)] {
                rig.plan = json!({"start":start,"end":end,"step":8,"settle_ms":500,"approach":approach,
                    "capture_timeout_s":120});
                let s = rig.snapshot();
                let (a, b) = plan::startable(lo, hi, &s);
                // Use marks Start then End in the plan's direction.
                let (ps, pe) = if start <= end { (a, b) } else { (b, a) };
                let host: strehl_capture::model::Plan = serde_json::from_value(json!({
                    "start":ps,"end":pe,"step":8,"settle_ms":500,"approach":approach,"capture_timeout_s":120}))
                .unwrap();
                let positions = host.positions().unwrap();
                let first = positions[0];
                let from = i32::from(first) - host.direction() * i32::from(host.approach);
                let refused = travel.outside(positions.iter().copied()).is_some()
                    || u16::try_from(from)
                        .ok()
                        .and_then(|f| travel.outside([f]))
                        .is_some();
                bad += usize::from(refused);
                eprintln!(
                    "startable: approach {approach} plan {start}->{end} marks {lo}..{hi} -> Start {ps} End {pe}, approach from {from}: {}",
                    if refused { "REFUSED" } else { "accepted" }
                );
            }
        }
    }
    assert_eq!(bad, 0);
}
