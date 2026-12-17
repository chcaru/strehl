//! Review of lane closeup-cal: the same inputs as `review-tests.rs` on main
//! 740ddf815 (no switch there), for the request-trace diff. Included only
//! while the review runs, in a scratch worktree of main.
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

fn run(rig: &mut Rig, search: bool) -> (Outcome, measure::Pass) {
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

#[test]
fn review_main_traces() {
    let ordinary = band(23_850.0, 25_206.0);
    for (name, search) in [("ordinary-seed", false), ("ordinary-search", true)] {
        let mut a = Rig::new(24_528, ordinary.clone());
        let (o, p) = run(&mut a, search);
        trace(&format!("{name}-main"), &o, &p);
    }
    let mut a = Rig::new(25_000, band(20_000.0, 23_400.0));
    let (o, p) = run(&mut a, false);
    trace("one-move-main", &o, &p);
    let mut foci = band(56_225.0, 60_149.0);
    for (t, f) in foci.iter_mut().enumerate() {
        let (c, r) = (t % COLS, t / COLS);
        if c >= COLS - 4 && r < 4 {
            *f = Some(63_900.0);
        }
    }
    let mut a = Rig::new(62_000, foci);
    let (o, p) = run(&mut a, false);
    trace("past-end-main", &o, &p);
}
