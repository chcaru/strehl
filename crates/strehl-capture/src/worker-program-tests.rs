//! C1: a stack as the program the host runs, with the camera's warm-up and
//! the sentinel planes (V3) as entries, on the simulated PC camera.
use super::*;
use crate::backend::sim::{Fail, PcSim};
use crate::program::{Sentinels, WarmUpMode, WarmUpRule};

struct Bench {
    temp: tempfile::TempDir,
    shared: Shared,
    control: Arc<AtomicU8>,
    plan: Plan,
}

impl Bench {
    fn new(planes: u16) -> Self {
        Self {
            temp: tempfile::tempdir().unwrap(),
            shared: Arc::new(Mutex::new(Snapshot {
                error_correction: true,
                ..Snapshot::default()
            })),
            control: Arc::new(AtomicU8::new(RUN)),
            plan: Plan {
                start: 60000,
                end: 60000 + planes - 1,
                step: 1,
                ..Plan::default()
            },
        }
    }
    fn run(&self, camera: &mut PcSim, settings: &ProgramSettings) -> Result<()> {
        capture_program(
            camera,
            &self.shared,
            &self.control,
            self.plan.clone(),
            self.temp.path().into(),
            None,
            None,
            None,
            settings,
        )
    }
    fn dir(&self) -> PathBuf {
        self.shared.lock().unwrap().journal.clone().unwrap()
    }
    fn named(&self, event: &str) -> Vec<Value> {
        std::fs::read_to_string(self.dir().join("events.jsonl"))
            .unwrap()
            .lines()
            .map(|l| serde_json::from_str::<Value>(l).unwrap())
            .filter(|e| e["event"] == event)
            .map(|e| e["data"].clone())
            .collect()
    }
}

fn sentinels_on() -> ProgramSettings {
    ProgramSettings {
        sentinels: Sentinels { enabled: true },
        ..ProgramSettings::off()
    }
}

/// V3 through C1: the first and middle planes again at the middle of the
/// stack, all three at its end, each under its plane's own number with tier
/// `sentinel`; error correction's retake of plane 2 is unaffected, the plane
/// after the middle visit is approached again, and a retake afterwards does
/// not count the sentinels as the plane's tries.
#[test]
fn a_stack_takes_its_sentinels_under_their_planes_numbers() {
    let bench = Bench::new(8);
    let mut camera = PcSim::new(vec![((2, 1), Fail::Retake)]);
    bench.run(&mut camera, &sentinels_on()).unwrap();
    let s = bench.shared.lock().unwrap().clone();
    assert_eq!(s.phase, Phase::Complete);
    assert_eq!(s.completed, 8, "only the planes count as planes");
    // Planes 1 (first), 4 (middle of eight) and 8 (last).
    assert_eq!(camera.tries(1), 3);
    assert_eq!(camera.tries(4), 3);
    assert_eq!(camera.tries(8), 2);
    assert_eq!(camera.tries(2), 2, "the retake as before");
    for p in [3, 5, 6, 7] {
        assert_eq!(camera.tries(p), 1);
    }
    let done = bench.named("sentinel_complete");
    let visits: Vec<(u64, &str)> = done
        .iter()
        .map(|d| (d["plane"].as_u64().unwrap(), d["visit"].as_str().unwrap()))
        .collect();
    assert_eq!(
        visits,
        [
            (1, "middle"),
            (4, "middle"),
            (1, "end"),
            (4, "end"),
            (8, "end")
        ]
    );
    let tiers: Vec<String> = bench
        .named("capture_buffered")
        .iter()
        .chain(bench.named("capture_complete").iter())
        .map(|d| d["tier"].as_str().unwrap_or("base").to_owned())
        .collect();
    assert_eq!(tiers.iter().filter(|t| *t == "sentinel").count(), 5);
    // The program is in the journal: what it added and where.
    let program = &bench.named("program")[0];
    assert_eq!(program["planes"], 8);
    assert_eq!(program["sentinels"].as_array().unwrap().len(), 5);
    // The plane after the middle visit (plane 5, 60004) is approached from
    // below again: the move before it is its approach point.
    let at = camera
        .focuses
        .iter()
        .rposition(|&f| f == 60004)
        .expect("plane 5 visited");
    assert_eq!(camera.focuses[at - 1], 60004 - 128);
    assert_eq!(bench.named("reapproach_complete").len(), 1);
    // The run's record for retakes afterwards: plane 1 has one try.
    let record = RunRecord::read(&bench.dir()).unwrap();
    assert_eq!(record.tries[&1].0, 1);
    assert_eq!(record.tries[&2].0, 2);
    assert_eq!(record.planes, 8);
    assert_eq!(record.frames, (8 + 1 + 5) * 4);
}

/// The same plan with both options off is its plan: no program event, no
/// sentinel, no warm-up, the planes in order.
#[test]
fn a_plan_with_the_options_off_runs_as_before() {
    let bench = Bench::new(8);
    let mut camera = PcSim::new(vec![]);
    bench.run(&mut camera, &ProgramSettings::off()).unwrap();
    assert!(bench.named("program").is_empty());
    assert!(bench.named("camera_warm_up").is_empty());
    assert!(bench.named("sentinel_intent").is_empty());
    let planes: Vec<u64> = camera.groups.iter().map(|g| g.0).collect();
    assert_eq!(planes, (1..=8).collect::<Vec<_>>());
    // Every move: the approach, then each plane once.
    let mut expected = vec![60000 - 128];
    expected.extend(60000..=60007);
    assert_eq!(camera.focuses, expected);
}

/// A stack of too few planes, or kept on the card, takes no sentinels.
#[test]
fn a_short_stack_takes_no_sentinels() {
    let bench = Bench::new(5);
    let mut camera = PcSim::new(vec![]);
    bench.run(&mut camera, &sentinels_on()).unwrap();
    assert!(bench.named("sentinel_intent").is_empty());
    assert_eq!(camera.groups.len(), 5);
}

fn warm_rule(mode: WarmUpMode, minutes: f64) -> ProgramSettings {
    ProgramSettings {
        warm_up: WarmUpRule {
            mode,
            minutes,
            ..WarmUpRule::default()
        },
        ..ProgramSettings::off()
    }
}

/// Review 2026-12-07 section 5: a camera whose time on is only a lower
/// bound (no plug, so counted from the connect) is not held. The wait is
/// offered (the state and journal say how long it would be) and the stack
/// starts at once; a camera already warm used to wait up to 13.7 minutes.
#[test]
fn a_lower_bound_age_is_not_held() {
    let bench = Bench::new(3);
    {
        let mut v = bench.shared.lock().unwrap();
        v.connected = true;
        v.connected_at = Some(Instant::now() - Duration::from_millis(58_000));
    }
    let mut camera = PcSim::new(vec![]);
    let t = Instant::now();
    bench
        .run(&mut camera, &warm_rule(WarmUpMode::Minutes, 1.0))
        .unwrap();
    let w = &bench.named("camera_warm_up")[0];
    assert_eq!(w["outcome"], "offered", "{w}");
    assert!(w["waited_s"].as_f64().unwrap() < 0.5, "{w}");
    assert!(t.elapsed() < Duration::from_millis(1500));
    assert_eq!(w["start"]["known"], false);
    assert_eq!(w["start"]["wait_s"], 0.0);
    assert!(w["start"]["offered_wait_s"].as_f64().unwrap() > 1.0, "{w}");
    assert_eq!(camera.groups.len(), 3);
}

/// The owner's "Wait" on a lower-bound age: the rule's wait is kept as if
/// the age were exact, and the request is used up by the stack. A clock
/// lost during the wait (the camera's connection gone, no plug) no longer
/// freezes it: the wait counts on from the last reading.
#[test]
fn a_wait_asked_for_is_kept_and_survives_a_lost_clock() {
    for lose in [false, true] {
        let bench = Bench::new(3);
        {
            let mut v = bench.shared.lock().unwrap();
            v.connected = true;
            v.connected_at = Some(Instant::now() - Duration::from_millis(58_000));
            v.wait_warm_up = true;
        }
        let shared = bench.shared.clone();
        let watcher = thread::spawn(move || {
            let end = Instant::now() + Duration::from_secs(10);
            let mut lost = false;
            loop {
                let mut v = shared.lock().unwrap();
                let waiting = v.starting.as_ref().is_some_and(|st| st.stage == "camera");
                if waiting && lose && !lost {
                    v.connected = false;
                    lost = true;
                }
                if lost && !waiting {
                    v.connected = true;
                    return;
                }
                if Instant::now() > end {
                    // Frozen: end it so the test reports, not hangs.
                    v.skip_warm_up = true;
                    v.connected = true;
                    return;
                }
                if !lose && v.phase == Phase::Complete {
                    return;
                }
                drop(v);
                thread::sleep(Duration::from_millis(10));
            }
        });
        let mut camera = PcSim::new(vec![]);
        bench
            .run(&mut camera, &warm_rule(WarmUpMode::Minutes, 1.0))
            .unwrap();
        watcher.join().unwrap();
        let w = &bench.named("camera_warm_up")[0];
        assert_eq!(w["outcome"], "waited", "lose {lose}: {w}");
        let waited = w["waited_s"].as_f64().unwrap();
        assert!((0.5..3.5).contains(&waited), "lose {lose}: {waited}");
        assert_eq!(w["start"]["wait_requested"], true);
        assert!(!bench.shared.lock().unwrap().wait_warm_up, "used up");
        assert_eq!(camera.groups.len(), 3);
    }
}

/// The warm-up entry waits before the first plane until the camera has been
/// on as long as the rule asks (here by hand: a camera connected 58 s ago,
/// the wait asked for, and a rule of one minute waits up to 2 s), says so
/// in the journal, and a camera already warm is not held at all.
#[test]
fn the_warm_up_waits_out_the_rule_before_the_first_plane() {
    let bench = Bench::new(3);
    {
        let mut v = bench.shared.lock().unwrap();
        v.connected = true;
        v.connected_at = Some(Instant::now() - Duration::from_millis(58_000));
        v.wait_warm_up = true;
    }
    let mut camera = PcSim::new(vec![]);
    let t = Instant::now();
    bench
        .run(&mut camera, &warm_rule(WarmUpMode::Minutes, 1.0))
        .unwrap();
    let w = &bench.named("camera_warm_up")[0];
    assert_eq!(w["outcome"], "waited");
    let waited = w["waited_s"].as_f64().unwrap();
    assert!((0.5..2.5).contains(&waited), "{waited}");
    assert!(t.elapsed() >= Duration::from_secs(1));
    // It ended when the camera had been on the minute asked for.
    assert!(w["end"]["age_s"].as_f64().unwrap() >= 59.9);
    assert_eq!(w["start"]["source"], "connected");
    assert_eq!(w["start"]["known"], false);
    assert_eq!(camera.groups.len(), 3);
    // Warm already: no wait.
    let bench = Bench::new(3);
    {
        let mut v = bench.shared.lock().unwrap();
        v.connected = true;
        v.connected_at = Some(Instant::now() - Duration::from_secs(3600));
    }
    let mut camera = PcSim::new(vec![]);
    bench
        .run(&mut camera, &warm_rule(WarmUpMode::Rate, 0.0))
        .unwrap();
    let w = &bench.named("camera_warm_up")[0];
    assert_eq!(w["outcome"], "warm");
    assert!(w["waited_s"].as_f64().unwrap() < 0.2);
}

/// While it waits, the state says what for (stage `camera`, its target and
/// the predicted drift); the owner's "start now" ends the wait, and Stop
/// ends the run before any exposure.
#[test]
fn the_warm_up_is_shown_and_can_be_skipped_or_stopped() {
    for stop in [false, true] {
        let bench = Bench::new(3);
        {
            let mut v = bench.shared.lock().unwrap();
            v.connected = true;
            v.connected_at = Some(Instant::now());
            v.wait_warm_up = true;
        }
        let shared = bench.shared.clone();
        let control = bench.control.clone();
        let watcher = thread::spawn(move || {
            let end = Instant::now() + Duration::from_secs(10);
            loop {
                assert!(Instant::now() < end, "the warm-up was never shown");
                let mut v = shared.lock().unwrap();
                if let Some(st) = v.starting.clone().filter(|st| st.stage == "camera") {
                    let j = st.json();
                    if stop {
                        control.store(STOP, Ordering::SeqCst);
                    } else {
                        v.skip_warm_up = true;
                    }
                    return j;
                }
                drop(v);
                thread::sleep(Duration::from_millis(10));
            }
        });
        let mut camera = PcSim::new(vec![]);
        bench
            .run(&mut camera, &warm_rule(WarmUpMode::Rate, 0.0))
            .unwrap();
        let shown = watcher.join().unwrap();
        assert_eq!(shown["camera"]["target"], "drift under 0.2 px/min");
        assert!(shown["camera"]["rate_px_min"].as_f64().unwrap() > 1.2);
        assert!(shown["seconds"].as_f64().unwrap() > 500.0);
        let w = &bench.named("camera_warm_up")[0];
        if stop {
            assert_eq!(w["outcome"], "stopped");
            assert!(camera.groups.is_empty());
            assert_eq!(bench.shared.lock().unwrap().phase, Phase::Stopped);
        } else {
            assert_eq!(w["outcome"], "skipped");
            assert_eq!(camera.groups.len(), 3);
        }
    }
}
