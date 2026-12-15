//! C8 holds in the capture's sequence (rework after the review of c8a, R3):
//! every frame that ends up in a stack is taken under the stack's holds,
//! retakes and passes after the capture included, and the journal says for
//! every shot whether it was held. On the simulated PC camera.
use super::*;
use crate::{
    backend::sim::{Fail, PcSim},
    hold::{Holds, HoldsConfig},
};

fn fixture() -> String {
    let exe = std::env::current_exe().unwrap();
    let examples = exe.parent().unwrap().parent().unwrap().join("examples");
    examples
        .join(format!("hold-fixture{}", std::env::consts::EXE_SUFFIX))
        .to_string_lossy()
        .into_owned()
}

struct Bench {
    temp: tempfile::TempDir,
    shared: Shared,
    control: Arc<AtomicU8>,
    plan: Plan,
    holds: Arc<Holds>,
}
impl Bench {
    /// `planes` planes, error correction on, one `command` hold "Heating"
    /// (the fixture on `heating` in the folder) with `extra` fields.
    fn new(planes: u16, extra: Value) -> Self {
        Self::new_with(planes, extra, true)
    }
    /// [`Bench::new`]; `clock` false: the holds without their clock thread
    /// (lane session-hold: a kept hold's time is then never passed by the
    /// wall clock, so a test of taking it over cannot race it).
    fn new_with(planes: u16, extra: Value, clock: bool) -> Self {
        let temp = tempfile::tempdir().unwrap();
        let st = temp.path().join("heating").to_string_lossy().into_owned();
        let fx = fixture();
        let mut entry = json!({"name":"Heating","route":"command","on":"host",
            "hold":[fx, "hold", st], "release":[fx, "release", st], "check":[fx, "check", st],
            "timeout_s": 10});
        for (k, v) in extra.as_object().unwrap() {
            entry[k] = v.clone();
        }
        let settings = temp.path().join("holds.json");
        std::fs::write(
            &settings,
            serde_json::to_vec(&json!({"watchdog":"timer","holds":[entry]})).unwrap(),
        )
        .unwrap();
        let config = HoldsConfig {
            settings,
            state: temp.path().join("holds-state.json"),
            records: temp.path().join("records"),
            lan: None,
            watchdog: Vec::new(),
            retries: 5,
            retry_every: Duration::from_millis(60),
            desktop_fresh: Duration::from_secs(15),
            // Lane linux: the timer's checks have their own tests.
            timer_checks: false,
            programs: PathBuf::from(crate::hold::HOLD_PROGRAMS_DIR),
        };
        let holds = if clock {
            Holds::start(config)
        } else {
            Arc::new(Holds::open_for_test(config))
        };
        Self {
            shared: Arc::new(Mutex::new(Snapshot {
                error_correction: true,
                max_retakes: 2,
                holds: Some(holds.clone()),
                ..Snapshot::default()
            })),
            control: Arc::new(AtomicU8::new(RUN)),
            plan: Plan {
                start: 60000,
                end: 60000 + planes - 1,
                step: 1,
                ..Plan::default()
            },
            holds,
            temp,
        }
    }
    fn capture(&self, camera: &mut PcSim, explicit: Option<Explicit>) {
        capture(
            camera,
            &self.shared,
            &self.control,
            self.plan.clone(),
            self.temp.path().into(),
            explicit,
            None,
        )
        .unwrap();
    }
    fn events(&self) -> Vec<Value> {
        let run = self.shared.lock().unwrap().journal.clone().unwrap();
        std::fs::read_to_string(run.join("events.jsonl"))
            .unwrap()
            .lines()
            .map(|l| serde_json::from_str(l).unwrap())
            .collect()
    }
    fn state(&self) -> String {
        std::fs::read_to_string(self.temp.path().join("heating")).unwrap_or_default()
    }
    fn log(&self) -> String {
        std::fs::read_to_string(self.temp.path().join("heating.log")).unwrap_or_default()
    }
}
fn at(events: &[Value], event: &str) -> Vec<usize> {
    events
        .iter()
        .enumerate()
        .filter(|(_, e)| e["event"] == event)
        .map(|(i, _)| i)
        .collect()
}

/// R3: retakes after the capture are taken under the holds again: hold,
/// settle, frames, release, and their own summary in the run's journal.
/// Lane session-hold: on a hold the capture's end releases (here one with no
/// `check`, so it is not kept for the next Start); a hold it keeps is taken
/// over by the retakes (`retakes_after_the_capture_take_over_a_kept_hold`).
#[test]
fn retakes_after_the_capture_take_the_holds_again() {
    let bench = Bench::new(3, json!({"settle_s": 1, "check": []}));
    // Plane 2 fails a check the checker does not retake: the user asks.
    let mut camera = PcSim::new(vec![((2, 1), Fail::Kept)]);
    bench.capture(&mut camera, None);
    assert_eq!(camera.tries(2), 1);
    assert_eq!(bench.state(), "released");
    bench.control.store(RUN, Ordering::SeqCst);
    followup(
        &mut camera,
        &bench.shared,
        &bench.control,
        vec![2],
        None,
        None,
    )
    .unwrap();
    assert_eq!(camera.tries(2), 2);
    assert_eq!(bench.state(), "released", "released after the retakes");
    assert_eq!(bench.log().matches("hold was=").count(), 2, "held twice");
    let ev = bench.events();
    let started = at(&ev, "followup_started")[0];
    let applied: Vec<usize> = at(&ev, "hold_applied")
        .into_iter()
        .filter(|&i| i > started)
        .collect();
    assert_eq!(applied.len(), 1, "the retakes applied the hold");
    let settled = at(&ev, "holds_settled")
        .into_iter()
        .find(|&i| i > started)
        .expect("the retakes waited the settle");
    let retake_intent = at(&ev, "capture_intent")
        .into_iter()
        .find(|&i| i > started)
        .unwrap();
    assert!(settled < retake_intent);
    let released = at(&ev, "hold_released")
        .into_iter()
        .find(|&i| i > started)
        .expect("released after the retakes");
    let last_shot = *at(&ev, "capture_buffered").last().unwrap();
    assert!(released > last_shot);
    let summary = at(&ev, "holds").into_iter().find(|&i| i > started).unwrap();
    assert_eq!(ev[summary]["data"]["held"], true);
    assert_eq!(ev[summary]["data"]["followup"], true);
    assert!(at(&ev, "hold_marked").is_empty());
}

/// Lane session-hold: a completed capture keeps a hold that has a settle and
/// a `check`; the retakes asked for after it take that hold over (no second
/// `hold`, no settle waited again), are shot held, and keep it in turn. The
/// held time and the cap stay the capture's.
#[test]
fn retakes_after_the_capture_take_over_a_kept_hold() {
    let bench = Bench::new_with(3, json!({"settle_s": 1}), false);
    let mut camera = PcSim::new(vec![((2, 1), Fail::Kept)]);
    bench.capture(&mut camera, None);
    assert_eq!(bench.state(), "held", "kept for the next Start");
    let ev = bench.events();
    assert_eq!(at(&ev, "hold_kept").len(), 1, "{ev:?}");
    assert!(at(&ev, "hold_released").is_empty(), "{ev:?}");
    bench.control.store(RUN, Ordering::SeqCst);
    followup(
        &mut camera,
        &bench.shared,
        &bench.control,
        vec![2],
        None,
        None,
    )
    .unwrap();
    assert_eq!(camera.tries(2), 2);
    assert_eq!(bench.log().matches("hold was=").count(), 1, "taken over");
    let ev = bench.events();
    let started = at(&ev, "followup_started")[0];
    let applied: Vec<&Value> = at(&ev, "hold_applied")
        .into_iter()
        .filter(|&i| i > started)
        .map(|i| &ev[i]["data"])
        .collect();
    assert_eq!(applied.len(), 1);
    assert_eq!(applied[0]["kept_from_stack"], true, "{:?}", applied[0]);
    assert_eq!(applied[0]["settle_left_s"], 0, "{:?}", applied[0]);
    let first = &ev[at(&ev, "hold_applied")[0]]["data"];
    assert_eq!(applied[0]["held_at_unix_ms"], first["held_at_unix_ms"]);
    let summary = at(&ev, "holds").into_iter().find(|&i| i > started).unwrap();
    assert_eq!(ev[summary]["data"]["held"], true);
    assert!(
        at(&ev, "hold_kept").into_iter().any(|i| i > started),
        "kept again"
    );
    assert_eq!(bench.state(), "held");
    bench.holds.release_now("Heating").unwrap();
    let end = Instant::now() + Duration::from_secs(30);
    while bench.state() != "released" {
        assert!(Instant::now() < end, "released by hand");
        thread::sleep(Duration::from_millis(20));
    }
}

/// R3: a hold released by hand while the last plane is exposed, with a
/// retake of that plane still to come in the run's tail: the mark is kept
/// in the journal before the shots it affects, and the run is not "held".
#[test]
fn a_release_in_the_runs_tail_is_marked_before_the_next_shot() {
    let bench = Bench::new(3, json!({}));
    let mut camera = PcSim::new(vec![((3, 1), Fail::Retake)]);
    let holds = bench.holds.clone();
    camera.during.push((
        3,
        Box::new(move || {
            holds.release_now("Heating").unwrap();
            let end = Instant::now() + Duration::from_secs(10);
            while holds.public()["active"][0]["state"] == "held" {
                assert!(Instant::now() < end);
                thread::sleep(Duration::from_millis(5));
            }
        }),
    ));
    bench.capture(&mut camera, None);
    assert_eq!(camera.tries(3), 2, "plane 3 was retaken in the tail");
    let ev = bench.events();
    let marks = at(&ev, "hold_marked");
    assert_eq!(marks.len(), 1, "the mark is kept");
    let mark = &ev[marks[0]]["data"];
    assert_eq!(mark["reason"], "by_hand");
    assert_eq!(mark["from_plane"], 3, "from the shot it was released in");
    // Before the record of the shot it was released in, and so before the
    // tail's retake.
    let shots = at(&ev, "capture_buffered");
    assert_eq!(shots.len(), 4);
    assert!(marks[0] < shots[2], "{} {}", marks[0], shots[2]);
    assert_eq!(ev[*at(&ev, "holds").last().unwrap()]["data"]["held"], false);
}

/// R3: `when` is judged over every shutter the run uses, not the first.
#[test]
fn when_is_judged_over_every_shutter_the_run_uses() {
    // The demo's shutters: 1/5 s (its own), 0.6 s.
    let bench = Bench::new(1, json!({"when": {"shutter_at_least_s": 0.5}}));
    let mut camera = PcSim::new(vec![]);
    bench.capture(
        &mut camera,
        Some(Explicit {
            positions: vec![60000, 60000],
            kind: crate::session::PositionsKind::Positions,
            shutters: Some(vec![(1 << 16) | 5, 393226]),
        }),
    );
    let ev = bench.events();
    assert_eq!(at(&ev, "hold_applied").len(), 1, "a 0.6 s shot takes it");
    // Control: a run at 1/5 s only does not.
    let bench = Bench::new(2, json!({"when": {"shutter_at_least_s": 0.5}}));
    let mut camera = PcSim::new(vec![]);
    bench.capture(&mut camera, None);
    assert!(at(&bench.events(), "hold_applied").is_empty());
    // A pass at 0.6 s after it does.
    bench.control.store(RUN, Ordering::SeqCst);
    followup(
        &mut camera,
        &bench.shared,
        &bench.control,
        vec![1],
        Some(Pass {
            tier: Tier::named("highlight", 393226).unwrap(),
        }),
        None,
    )
    .unwrap();
    assert_eq!(at(&bench.events(), "hold_applied").len(), 1);
    assert_eq!(bench.state(), "released");
}

/// Review of c8a (second round): a capture, retakes after it and a pass
/// after those, in one run. Every shot's record lies after a hold that was
/// applied and settled with no mark since, and the fixture's own log puts
/// every shot between a `hold` and the next `release`.
#[test]
fn every_shot_of_a_capture_its_retakes_and_a_pass_is_held() {
    let bench = Bench::new(3, json!({}));
    let mut camera = PcSim::new(vec![((2, 1), Fail::Kept)]);
    bench.capture(&mut camera, None);
    bench.control.store(RUN, Ordering::SeqCst);
    followup(
        &mut camera,
        &bench.shared,
        &bench.control,
        vec![2],
        None,
        None,
    )
    .unwrap();
    bench.control.store(RUN, Ordering::SeqCst);
    followup(
        &mut camera,
        &bench.shared,
        &bench.control,
        vec![1, 2, 3],
        Some(Pass {
            tier: Tier::named("highlight", 393226).unwrap(),
        }),
        None,
    )
    .unwrap();
    let ev = bench.events();
    // The journal's own account, shot by shot.
    let (mut held, mut shots) = (false, Vec::new());
    for e in &ev {
        match e["event"].as_str().unwrap_or("") {
            "holds_settled" => held = true,
            "hold_marked" | "hold_released" | "hold_release_failed" => held = false,
            "capture_buffered" | "capture_complete" => {
                shots.push((e["unix_ms"].as_u64().unwrap(), held))
            }
            _ => {}
        }
    }
    assert_eq!(shots.len(), 3 + 1 + 3, "{shots:?}");
    assert!(shots.iter().all(|(_, h)| *h), "{shots:?}");
    let summaries = at(&ev, "holds");
    assert_eq!(
        summaries.len(),
        3,
        "the capture's, the retakes', the pass's"
    );
    assert!(summaries.iter().all(|&i| ev[i]["data"]["held"] == true));
    // The appliance's own account: held from each `hold` to the next
    // `release`, by the fixture's clock.
    let mut spans = Vec::new();
    let mut from = None;
    for line in bench.log().lines() {
        let t: u64 = line.split_whitespace().next().unwrap().parse().unwrap();
        if line.contains(" hold was=") {
            from = Some(t);
        } else if line.contains(" release arg=") {
            spans.push((from.take().unwrap(), t));
        }
    }
    assert_eq!(spans.len(), 3, "{}", bench.log());
    for (t, _) in &shots {
        assert!(
            spans.iter().any(|(a, b)| a <= t && t <= b),
            "shot at {t} outside {spans:?}"
        );
    }
}
