//! C8 acceptance on a hold that needs no hardware: `hold` and `release` are
//! a program that writes a file (`examples/hold-fixture.rs`, built by `cargo
//! test`), `check` reads it.
use super::*;
use crate::{
    model::{Phase, Plan},
    session::PositionsKind,
    worker::{Action, Snapshot, Worker},
};

const SECRET_ARG: &str = "--key=SECRET-ARG-123";
const TOKEN: &str = "TOKEN-SECRET-456 was=running";

fn fixture() -> String {
    let exe = std::env::current_exe().unwrap();
    let examples = exe.parent().unwrap().parent().unwrap().join("examples");
    let path = examples.join(format!("hold-fixture{}", std::env::consts::EXE_SUFFIX));
    assert!(
        path.exists(),
        "{} is missing: `cargo test -p strehl-capture` builds it",
        path.display()
    );
    path.to_string_lossy().into_owned()
}
/// A `command` hold on the host that runs the fixture against `state`.
fn command_entry(name: &str, state: &Path, extra: Value) -> Value {
    let fx = fixture();
    let st = state.to_string_lossy();
    let mut v = json!({
        "name": name, "route": "command", "on": "host",
        "hold": [fx, "hold", st, SECRET_ARG],
        "release": [fx, "release", st, SECRET_ARG],
        "check": [fx, "check", st],
        "timeout_s": 10,
    });
    for (k, x) in extra.as_object().unwrap() {
        v[k] = x.clone();
    }
    v
}
struct Rig {
    dir: tempfile::TempDir,
    settings: PathBuf,
}
impl Rig {
    fn new(holds: Vec<Value>) -> Self {
        let dir = tempfile::tempdir().unwrap();
        let settings = dir.path().join("holds.json");
        std::fs::write(
            &settings,
            serde_json::to_vec_pretty(&json!({"watchdog": "timer", "holds": holds})).unwrap(),
        )
        .unwrap();
        Self { dir, settings }
    }
    fn state(&self, name: &str) -> PathBuf {
        self.dir.path().join(name)
    }
    fn config(&self) -> HoldsConfig {
        HoldsConfig {
            settings: self.settings.clone(),
            state: self.dir.path().join("holds-state.json"),
            records: self.dir.path().join("records"),
            lan: None,
            watchdog: Vec::new(),
            retries: 5,
            retry_every: Duration::from_millis(60),
            desktop_fresh: Duration::from_secs(15),
            // Lane linux: the timer's checks have their own tests.
            timer_checks: false,
            programs: PathBuf::from(HOLD_PROGRAMS_DIR),
        }
    }
    fn holds(&self) -> Arc<Holds> {
        Holds::start(self.config())
    }
    fn read(&self, name: &str) -> String {
        std::fs::read_to_string(self.state(name)).unwrap_or_default()
    }
    fn log(&self, name: &str) -> String {
        std::fs::read_to_string(self.dir.path().join(format!("{name}.log"))).unwrap_or_default()
    }
}
fn until(w: &Worker, what: &str, predicate: impl Fn(&Snapshot) -> bool) -> Snapshot {
    let end = Instant::now() + Duration::from_secs(30);
    loop {
        let s = w.snapshot();
        if predicate(&s) {
            return s;
        }
        assert!(
            Instant::now() < end,
            "Timeout waiting for {what}: {:?} {}",
            s.phase,
            s.message
        );
        thread::sleep(Duration::from_millis(5));
    }
}
fn wait_for(what: &str, predicate: impl Fn() -> bool) {
    let end = Instant::now() + Duration::from_secs(30);
    while !predicate() {
        assert!(Instant::now() < end, "Timeout waiting for {what}");
        thread::sleep(Duration::from_millis(10));
    }
}
/// A demo camera with `holds` attached, connected and ready.
fn camera(holds: &Arc<Holds>) -> (Worker, Snapshot) {
    let w = Worker::new(PathBuf::new(), true);
    w.attach_holds(holds.clone());
    let revision = w.snapshot().revision;
    w.send(revision, Action::Connect).unwrap();
    let ready = until(&w, "ready", |s| {
        s.phase == Phase::Ready && !s.command_pending
    });
    (w, ready)
}
fn start(w: &Worker, ready: &Snapshot, root: &Path, planes: u16) {
    w.send(
        ready.revision,
        Action::Capture {
            plan: Plan {
                start: 60000,
                end: 60000 + planes - 1,
                ..Plan::default()
            },
            root: root.to_owned(),
            positions: None,
            keep_power_on: false,
            kind: PositionsKind::Positions,
            shutters: None,
        },
    )
    .unwrap();
}
fn ended(w: &Worker) -> Snapshot {
    until(w, "the end", |s| {
        matches!(s.phase, Phase::Complete | Phase::Stopped | Phase::Fault) && !s.command_pending
    })
}
fn events(s: &Snapshot) -> Vec<Value> {
    std::fs::read_to_string(s.journal.as_ref().unwrap().join("events.jsonl"))
        .unwrap()
        .lines()
        .map(|l| serde_json::from_str(l).unwrap())
        .collect()
}
fn named<'a>(events: &'a [Value], event: &str) -> Vec<&'a Value> {
    events.iter().filter(|e| e["event"] == event).collect()
}

#[test]
fn settings_take_each_route_its_own_fields_and_nothing_else() {
    let good = json!({"holds":[
        {"name":"Heating","route":"command","hold":["a"],"release":["b"]},
        {"name":"Fan","route":"command","on":"desktop","settle_s":30},
        {"name":"Pump","route":"outlet","outlet":{"id":"shellyplugusg4-001122334455"}},
        {"name":"Fridge","route":"ask","line":"Fridge off?","when":{"shutter_at_least_s":1.0}},
    ]});
    let file: HoldFile = serde_json::from_value(good).unwrap();
    file.validate().unwrap();
    assert_eq!(file.holds[0].max_minutes, 90);
    assert_eq!(file.holds[0].timeout_s, 20);
    assert_eq!(file.holds[0].on_fail, OnFail::Stop);
    assert!(file.holds[0].enabled);
    assert!(!file.holds[3].when.applies(Some(0.5)));
    assert!(file.holds[3].when.applies(Some(1.0)));
    assert!(file.holds[3].when.applies(None), "an unknown shutter holds");
    for bad in [
        // A desktop command's programs are on the desktop, not the host.
        json!({"name":"Fan","route":"command","on":"desktop","hold":["x"]}),
        json!({"name":"Heating","route":"command","hold":["a"]}),
        json!({"name":"Heating","route":"command","hold":[],"release":["b"]}),
        json!({"name":"Pump","route":"outlet","outlet":{"id":"plug-1"}}),
        json!({"name":"Pump","route":"outlet","outlet":{"id":"shellyplugusg4-001122334455"},"hold":["x"]}),
        json!({"name":"Fridge","route":"ask"}),
        json!({"name":"","route":"ask","line":"x"}),
        json!({"name":"Fridge","route":"ask","line":"x","max_minutes":0}),
        json!({"name":"Fridge","route":"ask","line":"x","when":{"shutter_at_least_s":-1}}),
    ] {
        let file: HoldFile = serde_json::from_value(json!({"holds":[bad.clone()]})).unwrap();
        assert!(file.validate().is_err(), "{bad}");
    }
    assert!(
        serde_json::from_value::<HoldFile>(
            json!({"holds":[{"name":"x","route":"ask","line":"y","shell":"sh"}]})
        )
        .is_err(),
        "unknown fields are refused"
    );
    let two: HoldFile = serde_json::from_value(json!({"holds":[
        {"name":"A","route":"ask","line":"x"},{"name":"A","route":"ask","line":"y"}]}))
    .unwrap();
    assert!(two.validate().is_err(), "names are unique");
}

#[test]
fn a_program_runs_without_a_shell_keeps_its_first_line_and_is_killed_at_its_timeout() {
    let rig = Rig::new(vec![]);
    let st = rig.state("s").to_string_lossy().into_owned();
    let fx = fixture();
    let ran = run_program(
        &[fx.clone(), "hold".into(), st.clone()],
        None,
        None,
        Duration::from_secs(10),
    );
    assert!(ran.ok(), "{ran:?}");
    assert_eq!(ran.first_line, TOKEN, "only the first line is the token");
    // A shell would expand this; run directly it is one literal argument.
    let ran = run_program(
        &[fx.clone(), "check".into(), st.clone(), "$(exit 9)".into()],
        None,
        None,
        Duration::from_secs(10),
    );
    assert_eq!(ran.code, Some(0));
    std::fs::write(format!("{st}.hang-hold"), "").unwrap();
    let t = Instant::now();
    let ran = run_program(&[fx, "hold".into(), st], None, None, Duration::from_secs(1));
    assert!(ran.timed_out && !ran.ok());
    assert!(t.elapsed() < Duration::from_secs(5));
    let missing = run_program(
        &["no-such-program-c8a".into()],
        None,
        None,
        Duration::from_secs(1),
    );
    assert!(missing.not_started.is_some() && !missing.ok());
    assert!(
        !missing
            .describe("hold", Duration::from_secs(1))
            .contains("no-such")
    );
    // At most 256 bytes are kept.
    let long = "x".repeat(400);
    assert_eq!(first_line(long.as_bytes()).len(), TOKEN_BYTES);
    assert_eq!(first_line(b"abc\r\ndef"), "abc");
}

/// Acceptance: a capture cancelled half-way releases within a minute;
/// `release` receives the line `hold` printed; the journal holds neither
/// arguments nor the token.
#[test]
fn a_cancelled_capture_releases_and_the_journal_keeps_no_argument_or_token() {
    let rig = rig_with(|d| {
        vec![command_entry(
            "Heating",
            &d.join("heating"),
            json!({"settle_s": 1}),
        )]
    });
    let holds = rig.holds();
    let (w, ready) = camera(&holds);
    let root = rig.dir.path().join("runs");
    start(&w, &ready, &root, 400);
    until(&w, "three planes", |s| s.completed >= 3);
    assert_eq!(rig.read("heating"), "held");
    let public = holds.public();
    assert_eq!(public["active"][0]["state"], "held");
    assert!(public["active"][0]["until_unix_ms"].as_u64().is_some());
    let stop = Instant::now();
    w.request_stop();
    let s = ended(&w);
    assert_eq!(s.phase, Phase::Stopped);
    wait_for("the release", || rig.read("heating") == "released");
    let took = stop.elapsed();
    assert!(took < Duration::from_secs(60), "{took:?}");
    let log = rig.log("heating");
    assert!(
        log.contains(&format!("release arg=[{TOKEN}] env=[{TOKEN}]")),
        "{log}"
    );
    let ev = events(&s);
    let applied = named(&ev, "hold_applied");
    assert_eq!(applied.len(), 1);
    assert_eq!(applied[0]["data"]["outcome"], "held");
    assert_eq!(applied[0]["data"]["route"], "command");
    let settled = named(&ev, "holds_settled");
    assert_eq!(settled.len(), 1);
    // The settle came before the first exposure.
    let first_intent = ev
        .iter()
        .position(|e| e["event"] == "capture_intent")
        .unwrap();
    let settle_at = ev
        .iter()
        .position(|e| e["event"] == "holds_settled")
        .unwrap();
    assert!(settle_at < first_intent);
    let released = named(&ev, "hold_released");
    assert_eq!(released[0]["data"]["ended"], "capture_end");
    assert!(
        released[0]["data"]["released_at_unix_ms"]
            .as_u64()
            .is_some()
    );
    let summary = named(&ev, "holds");
    assert_eq!(summary[0]["data"]["held"], true);
    // Nothing anywhere in the run's folder or the state carries the
    // arguments or the token.
    for entry in std::fs::read_dir(s.journal.as_ref().unwrap()).unwrap() {
        let text = std::fs::read_to_string(entry.unwrap().path()).unwrap();
        assert!(!text.contains("SECRET-ARG") && !text.contains("TOKEN-SECRET"));
    }
    let state = holds.public().to_string();
    assert!(!state.contains("SECRET-ARG") && !state.contains("TOKEN-SECRET"));
    // Released: no record left for a watchdog.
    assert!(!has_records(&rig.dir.path().join("records")));
}
/// A rig in its own folder with `holds` built from that folder.
fn rig_with(build: impl FnOnce(&Path) -> Vec<Value>) -> Rig {
    let rig = Rig::new(vec![]);
    let holds = build(rig.dir.path());
    std::fs::write(
        &rig.settings,
        serde_json::to_vec(&json!({"watchdog":"timer","holds":holds})).unwrap(),
    )
    .unwrap();
    rig
}

/// Acceptance: `max_minutes` releases with the capture still running and
/// marks the stack from that plane.
#[test]
fn the_cap_releases_mid_capture_and_marks_the_stack_from_that_plane() {
    let rig = rig_with(|d| vec![command_entry("Heating", &d.join("heating"), json!({}))]);
    let holds = rig.holds();
    let (w, ready) = camera(&holds);
    start(&w, &ready, &rig.dir.path().join("runs"), 400);
    let before = until(&w, "three planes", |s| s.completed >= 3).completed;
    holds._cap_now("Heating");
    wait_for("the cap's release", || rig.read("heating") == "released");
    assert_eq!(
        w.snapshot().phase,
        Phase::Capturing,
        "the capture carries on"
    );
    let after = until(&w, "more planes", |s| s.completed >= before + 3).completed;
    assert!(after > before);
    w.request_stop();
    let s = ended(&w);
    let ev = events(&s);
    let marked = named(&ev, "hold_marked");
    assert_eq!(marked.len(), 1, "{ev:?}");
    assert_eq!(marked[0]["data"]["reason"], "cap");
    let from = marked[0]["data"]["from_plane"].as_u64().unwrap() as usize;
    assert!(
        from > before && from <= after + 1,
        "{from} {before} {after}"
    );
    let released = named(&ev, "hold_released");
    assert_eq!(released[0]["data"]["ended"], "cap");
    assert_eq!(named(&ev, "holds")[0]["data"]["held"], false);
    // The capture's own end did not run release a second time.
    assert_eq!(rig.log("heating").matches("release arg").count(), 1);
}

/// "Release now" is the same with `ended: by_hand`.
#[test]
fn release_now_releases_by_hand_and_marks_the_stack() {
    let rig = rig_with(|d| vec![command_entry("Heating", &d.join("heating"), json!({}))]);
    let holds = rig.holds();
    let (w, ready) = camera(&holds);
    start(&w, &ready, &rig.dir.path().join("runs"), 400);
    until(&w, "two planes", |s| s.completed >= 2);
    assert!(holds.release_now("Nothing").is_err());
    holds.release_now("Heating").unwrap();
    wait_for("the release", || rig.read("heating") == "released");
    let n = w.snapshot().completed;
    until(&w, "one more plane", |s| s.completed > n + 1);
    w.request_stop();
    let s = ended(&w);
    let ev = events(&s);
    assert_eq!(named(&ev, "hold_marked")[0]["data"]["reason"], "by_hand");
    assert_eq!(named(&ev, "hold_released")[0]["data"]["ended"], "by_hand");
}

/// Acceptance: `hold` exiting non-zero stops the capture before the first
/// exposure (`stop`) or marks it (`continue`); a `check` that reads
/// "released" after `hold` does the same.
#[test]
fn a_failed_hold_stops_the_capture_or_marks_it() {
    for (fault, on_fail) in [
        ("fail-hold", "stop"),
        ("check-lies", "stop"),
        ("fail-hold", "continue"),
        ("check-lies", "continue"),
    ] {
        let rig = rig_with(|d| {
            vec![command_entry(
                "Heating",
                &d.join("heating"),
                json!({"on_fail": on_fail}),
            )]
        });
        std::fs::write(rig.state(&format!("heating.{fault}")), "").unwrap();
        let holds = rig.holds();
        let (w, ready) = camera(&holds);
        start(&w, &ready, &rig.dir.path().join("runs"), 4);
        let s = ended(&w);
        let ev = events(&s);
        let applied = named(&ev, "hold_applied");
        assert_eq!(applied[0]["data"]["outcome"], "failed", "{fault}");
        let exposures = named(&ev, "capture_intent").len();
        if on_fail == "stop" {
            assert_eq!(s.phase, Phase::Stopped, "{fault}");
            assert_eq!(exposures, 0, "{fault}: no exposure");
            assert_eq!(s.completed, 0);
            assert!(
                s.message.starts_with("Not started · Heating"),
                "{}",
                s.message
            );
            let result: Value = serde_json::from_slice(
                &std::fs::read(s.journal.as_ref().unwrap().join("result.json")).unwrap(),
            )
            .unwrap();
            assert!(
                result["message"]
                    .as_str()
                    .unwrap()
                    .contains("did not start")
            );
        } else {
            assert_eq!(s.phase, Phase::Complete, "{fault}");
            assert_eq!(exposures, 4);
            let marked = named(&ev, "hold_marked");
            assert_eq!(marked[0]["data"]["from_plane"], 1);
            assert_eq!(marked[0]["data"]["reason"], "failed");
            assert_eq!(named(&ev, "holds")[0]["data"]["held"], false);
        }
        // Whatever `hold` did, `release` ran (a check that lies has the
        // fixture write "held" first).
        if fault == "check-lies" {
            assert_eq!(rig.read("heating"), "released", "{fault} {on_fail}");
        }
    }
}

/// Acceptance: a `release` that fails five times raises the standing
/// alert, and Retry clears it once it succeeds. Control: four failures
/// (the fifth retry succeeds) raise none.
#[test]
fn a_release_failing_five_times_is_an_alert_until_retry_succeeds() {
    for failures in [5u32, 6] {
        let rig = rig_with(|d| vec![command_entry("Heating", &d.join("heating"), json!({}))]);
        std::fs::write(rig.state("heating.fail-release"), failures.to_string()).unwrap();
        let holds = rig.holds();
        let (w, ready) = camera(&holds);
        start(&w, &ready, &rig.dir.path().join("runs"), 3);
        let s = ended(&w);
        assert_eq!(s.phase, Phase::Complete);
        let ev = events(&s);
        let failed = named(&ev, "hold_release_failed");
        assert_eq!(failed.len(), 1, "a line in the stack's report");
        assert_eq!(failed[0]["data"]["retrying"], true);
        if failures == 5 {
            // The first try and four retries fail; the fifth retry succeeds.
            wait_for("the fifth retry", || rig.read("heating") == "released");
            thread::sleep(Duration::from_millis(200));
            assert!(holds.public()["alerts"].as_array().unwrap().is_empty());
            continue;
        }
        wait_for("the alert", || {
            !holds.public()["alerts"].as_array().unwrap().is_empty()
        });
        assert_eq!(rig.read("heating"), "held");
        let alert = holds.public()["alerts"][0].clone();
        assert_eq!(alert["name"], "Heating");
        assert!(
            alert["message"]
                .as_str()
                .unwrap()
                .contains("could not be released")
        );
        // No more retries once it is an alert.
        let tries = rig.log("heating").matches("release failed").count();
        assert_eq!(tries, 6, "the first try and five retries");
        thread::sleep(Duration::from_millis(300));
        assert_eq!(rig.log("heating").matches("release failed").count(), 6);
        // The fixture now succeeds; Retry clears the alert.
        holds.retry("Heating").unwrap();
        wait_for("the retry", || {
            holds.public()["alerts"].as_array().unwrap().is_empty()
        });
        assert_eq!(rig.read("heating"), "released");
        assert!(!has_records(&rig.dir.path().join("records")));
        assert!(holds.retry("Heating").is_err(), "nothing left to retry");
    }
}

/// Step 5: a record whose owner is gone is released by the sweep (the
/// watchdog's pass, and every start-up's); a live owner's only after its
/// deadline.
#[test]
fn the_sweep_releases_a_dead_owners_hold_and_a_live_one_only_after_its_deadline() {
    let rig = Rig::new(vec![]);
    let records = rig.dir.path().join("records");
    let fx = fixture();
    let st = rig.state("heating").to_string_lossy().into_owned();
    let undo = || Undo::Command {
        release: vec![fx.clone(), "release".into(), st.clone()],
        check: vec![fx.clone(), "check".into(), st.clone()],
        timeout_s: 10,
    };
    let hold = |lease: &mut Lease| {
        let ran = run_program(
            &[fx.clone(), "hold".into(), st.clone()],
            None,
            None,
            Duration::from_secs(10),
        );
        lease.set_token(&ran.first_line).unwrap();
    };
    // A live owner, deadline ahead: left alone.
    let mut live = Lease::create(&records, "Heating", undo(), Duration::from_secs(3600)).unwrap();
    hold(&mut live);
    assert!(sweep(&records).is_empty());
    assert_eq!(rig.read("heating"), "held");
    // Its owner dies (the lease is dropped, not removed): released.
    drop(live);
    let swept = sweep(&records);
    assert_eq!(swept.len(), 1);
    assert_eq!((swept[0].why, swept[0].released), ("owner gone", true));
    assert_eq!(rig.read("heating"), "released");
    assert!(rig.log("heating").contains(&format!("arg=[{TOKEN}]")));
    assert!(!has_records(&records));
    // A live owner past its deadline: released, the record removed.
    std::fs::write(rig.state("heating"), "running").unwrap();
    let mut late = Lease::create(&records, "Heating", undo(), Duration::ZERO).unwrap();
    hold(&mut late);
    let swept = sweep(&records);
    assert_eq!((swept[0].why, swept[0].released), ("deadline", true));
    assert!(!late.present());
    late.remove();
    // A release that fails leaves the record for the next pass.
    std::fs::write(rig.state("heating.fail-release"), "1").unwrap();
    let mut failing = Lease::create(&records, "Heating", undo(), Duration::from_secs(60)).unwrap();
    hold(&mut failing);
    drop(failing);
    assert!(!sweep(&records)[0].released);
    assert!(has_records(&records));
    assert!(sweep(&records)[0].released);
    assert!(!has_records(&records));
    // The once-mode watchdog is that sweep.
    assert_eq!(
        watchdog_main(&[records.clone().into_os_string(), "--once".into()]),
        0
    );
}

/// Step 5: a start finds records the last run left (a power cut) and
/// releases them; one it cannot release is a standing alert.
#[test]
fn the_start_up_sweep_releases_what_a_previous_run_left() {
    let rig = rig_with(|d| vec![command_entry("Heating", &d.join("heating"), json!({}))]);
    let config = rig.config();
    {
        let holds = Holds::open_for_test(config.clone());
        let mut lease = Lease::create(
            &config.records,
            "Heating",
            Undo::Command {
                release: vec![
                    fixture(),
                    "release".into(),
                    rig.state("heating").to_string_lossy().into(),
                ],
                check: vec![],
                timeout_s: 10,
            },
            Duration::from_secs(3600),
        )
        .unwrap();
        lease.set_token("T").unwrap();
        std::fs::write(rig.state("heating"), "held").unwrap();
        drop(holds);
        drop(lease); // the power goes
    }
    let holds = Holds::open_for_test(config.clone());
    assert_eq!(rig.read("heating"), "released");
    assert_eq!(holds.public()["startup_sweep"][0]["released"], true);
    assert!(holds.public()["alerts"].as_array().unwrap().is_empty());
}

/// Review of c8a: a record the start-up sweep cannot release is a standing
/// alert whose Retry sweeps again and clears it once the release succeeds.
#[test]
fn a_start_up_alert_is_cleared_by_retry() {
    let rig = rig_with(|d| vec![command_entry("Heating", &d.join("heating"), json!({}))]);
    let config = rig.config();
    let release = vec![
        fixture(),
        "release".into(),
        rig.state("heating").to_string_lossy().into(),
    ];
    {
        let mut lease = Lease::create(
            &config.records,
            "Heating",
            Undo::Command {
                release,
                check: vec![],
                timeout_s: 10,
            },
            Duration::from_secs(3600),
        )
        .unwrap();
        lease.set_token("T").unwrap();
        std::fs::write(rig.state("heating"), "held").unwrap();
        drop(lease); // the power goes
    }
    std::fs::write(rig.state("heating.fail-release"), "always").unwrap();
    let holds = Arc::new(Holds::open_for_test(config));
    assert_eq!(rig.read("heating"), "held");
    assert_eq!(holds.public()["alerts"][0]["name"], "Heating");
    std::fs::remove_file(rig.state("heating.fail-release")).unwrap();
    holds.retry("Heating").unwrap();
    wait_for("the alert to clear", || {
        holds.public()["alerts"].as_array().unwrap().is_empty()
    });
    assert_eq!(rig.read("heating"), "released");
    assert!(holds.retry("Heating").is_err(), "nothing left to retry");
}

/// Step 4, a security requirement: no command creates a hold or changes
/// what one runs; the commands file is never written; the state and the
/// journal show no program.
#[test]
fn the_network_can_enable_reorder_and_test_but_never_change_what_runs() {
    use crate::session::CommandRequest;
    let rig = rig_with(|d| {
        vec![
            command_entry("Heating", &d.join("heating"), json!({})),
            json!({"name":"Fridge","route":"ask","line":"Fridge off?"}),
        ]
    });
    let before = std::fs::read(&rig.settings).unwrap();
    let holds = rig.holds();
    for op in [
        json!({"op":"hold_enable","name":"Heating","enabled":false,"hold":["calc.exe"]}),
        json!({"op":"hold_test","name":"Heating","release":["rm","-rf","/"]}),
        json!({"op":"hold_order","names":["Fridge","Heating"],"check":["x"]}),
        json!({"op":"hold_define","name":"X","hold":["x"]}),
        json!({"op":"hold_result","request":1,"outcome":"held","token":"T"}),
    ] {
        let envelope = json!({"id":"request-01","camera_revision":0,"plan_revision":0,"sequence_id":0,"command":op});
        assert!(
            serde_json::from_value::<CommandRequest>(envelope.clone()).is_err(),
            "{envelope}"
        );
    }
    holds.set_enabled("Heating", false).unwrap();
    assert!(holds.set_enabled("Nobody", true).is_err());
    holds
        .set_order(&["Fridge".into(), "Heating".into()])
        .unwrap();
    assert!(holds.set_order(&["Fridge".into()]).is_err());
    let public = holds.public();
    assert_eq!(public["entries"][0]["name"], "Fridge");
    assert_eq!(public["entries"][1]["enabled"], false);
    assert!(
        holds.test("Fridge").is_err(),
        "an ask hold has nothing to test"
    );
    holds.test("Heating").unwrap();
    wait_for("the test", || holds.public()["test"]["state"] == "done");
    let test = holds.public()["test"].clone();
    assert_eq!(
        (test["hold"].clone(), test["released"].clone()),
        (json!("held"), json!(true))
    );
    assert_eq!(rig.read("heating"), "released");
    assert_eq!(
        std::fs::read(&rig.settings).unwrap(),
        before,
        "never written"
    );
    let text = holds.public().to_string();
    assert!(
        !text.contains("SECRET-ARG") && !text.contains("hold-fixture"),
        "{text}"
    );
    // A restart keeps the order and the tick (kept apart from the commands).
    drop(holds);
    let again = Holds::open_for_test(rig.config());
    assert_eq!(again.public()["entries"][0]["name"], "Fridge");
    assert_eq!(again.public()["entries"][1]["enabled"], false);
}

/// Step 2 `ask`: a manual start needs the tick; a scheduled stack lists the
/// reminder and proceeds; the end says "you can put it back now".
#[test]
fn an_ask_hold_needs_its_tick_unless_scheduled_and_reminds_at_the_end() {
    let rig = rig_with(|_| vec![json!({"name":"Heating","route":"ask","line":"Heating off?"})]);
    let holds = rig.holds();
    let (w, ready) = camera(&holds);
    start(&w, &ready, &rig.dir.path().join("runs"), 3);
    let s = ended(&w);
    assert_eq!(s.phase, Phase::Stopped);
    assert!(s.message.contains("Heating off?"), "{}", s.message);
    assert!(holds.public()["reminders"].as_array().unwrap().is_empty());
    for (confirmed, scheduled, outcome) in [(true, false, "held"), (false, true, "reminder")] {
        holds.set_next(
            if confirmed {
                vec!["Heating".into()]
            } else {
                vec![]
            },
            scheduled,
        );
        let r = w.snapshot();
        start(&w, &r, &rig.dir.path().join("runs"), 3);
        let s = until(&w, "complete", |s| {
            s.phase == Phase::Complete && !s.command_pending && s.revision > r.revision + 1
        });
        let ev = events(&s);
        assert_eq!(named(&ev, "hold_applied")[0]["data"]["outcome"], outcome);
        assert_eq!(named(&ev, "capture_intent").len(), 3);
        assert_eq!(holds.public()["reminders"], json!(["Heating"]));
        holds.dismiss("Heating");
        assert!(holds.public()["reminders"].as_array().unwrap().is_empty());
    }
}

/// Lane capture-fixes, defect 2: an `ask` hold (`stop`) not ticked is
/// refused when the start is asked for, in begin's words; a scheduled stack
/// proceeds past it. Ticks fresh at an admitted start count for it however
/// long its warm-ups take (here aged past the ten minutes after the
/// admission): begin holds. Aged so without an admission, begin refuses as
/// before, and ticks already stale are not admitted.
#[test]
fn a_start_is_admitted_on_its_ticks_and_keeps_them_through_the_warm_ups() {
    let rig = rig_with(|_| vec![json!({"name":"Fan","route":"ask","line":"Fan off?"})]);
    let holds = rig.holds();
    let not_ticked = "Fan: \"Fan off?\" was not ticked before the start; the capture did not start";
    assert_eq!(holds.admit_start(None, false).as_deref(), Some(not_ticked));
    assert_eq!(holds.admit_start(None, true), None, "a scheduled stack");
    let plan = Plan {
        start: 500,
        end: 501,
        ..Plan::default()
    };
    let mut log = Journal::create(
        &rig.dir.path().join("j"),
        &plan,
        &plan.positions().unwrap(),
        "plan",
        json!({}),
        json!({}),
    )
    .unwrap();
    let age = |holds: &Holds| {
        holds.inner.lock().unwrap().next.at = Instant::now().checked_sub(Duration::from_secs(700));
    };
    holds.set_next(vec!["Fan".into()], false);
    assert_eq!(holds.admit_start(None, false), None);
    age(&holds);
    assert_eq!(holds.public()["confirmed"], json!(["Fan"]), "still shown");
    let begun = holds.begin(None, &mut log).unwrap();
    assert!(begun.refused.is_none(), "{begun:?}");
    holds.end(&mut log).unwrap();
    // Without the admission: as before.
    holds.set_next(vec!["Fan".into()], false);
    age(&holds);
    let begun = holds.begin(None, &mut log).unwrap();
    assert!(
        begun
            .refused
            .as_deref()
            .is_some_and(|r| r.contains("was not ticked")),
        "{begun:?}"
    );
    holds.set_next(vec!["Fan".into()], false);
    age(&holds);
    assert_eq!(holds.admit_start(None, false).as_deref(), Some(not_ticked));
}

/// Review of capture-fixes: ticks kept for a start that was admitted but
/// never applied its holds (stopped in its warm-up, say) are not ticks for a
/// later start: that one is judged on ticks given within ten minutes, as
/// before. Failed first: a second Start 40 min later was admitted on the
/// first one's ticks.
#[test]
fn ticks_kept_for_a_start_do_not_admit_a_later_one() {
    let rig = rig_with(|_| vec![json!({"name":"Fan","route":"ask","line":"Fan off?"})]);
    let holds = rig.holds();
    holds.set_next(vec!["Fan".into()], false);
    assert_eq!(holds.admit_start(None, false), None);
    // That start is stopped during its warm-up: `begin` never runs. Forty
    // minutes later, with no new tick, Start again.
    holds.inner.lock().unwrap().next.at = Instant::now().checked_sub(Duration::from_secs(2400));
    assert_eq!(
        holds.admit_start(None, false).as_deref(),
        Some("Fan: \"Fan off?\" was not ticked before the start; the capture did not start")
    );
}

/// Lane capture-fixes, second reading of the review's fix: a start stopped
/// in its warm-up ends (`end` runs, `begin` never did). Its kept ticks end
/// with it, so the page does not show as ticked what a new Start would
/// refuse as not ticked; while it runs they are shown.
#[test]
fn a_stopped_start_gives_its_ticks_back_to_the_ten_minutes() {
    let rig = rig_with(|_| vec![json!({"name":"Fan","route":"ask","line":"Fan off?"})]);
    let holds = rig.holds();
    holds.set_next(vec!["Fan".into()], false);
    assert_eq!(holds.admit_start(None, false), None);
    holds.inner.lock().unwrap().next.at = Instant::now().checked_sub(Duration::from_secs(700));
    assert_eq!(
        holds.public()["confirmed"],
        json!(["Fan"]),
        "kept while it runs"
    );
    let plan = Plan {
        start: 500,
        end: 501,
        ..Plan::default()
    };
    let mut log = Journal::create(
        &rig.dir.path().join("j"),
        &plan,
        &plan.positions().unwrap(),
        "plan",
        json!({}),
        json!({}),
    )
    .unwrap();
    holds.end(&mut log).unwrap();
    assert_eq!(holds.public()["confirmed"], json!([]), "the page agrees");
    assert!(holds.admit_start(None, false).is_some(), "with the Start");
}

/// Step 10: with no holds nothing runs and nothing is journalled.
#[test]
fn with_no_holds_nothing_runs_and_nothing_is_journalled() {
    let rig = Rig::new(vec![]);
    std::fs::remove_file(&rig.settings).unwrap();
    let holds = rig.holds();
    assert!(!holds.configured());
    let (w, ready) = camera(&holds);
    start(&w, &ready, &rig.dir.path().join("runs"), 3);
    let s = ended(&w);
    assert_eq!(s.phase, Phase::Complete);
    let text = std::fs::read_to_string(s.journal.unwrap().join("events.jsonl")).unwrap();
    assert!(!text.contains("hold"), "{text}");
    assert!(holds.public()["entries"].as_array().unwrap().is_empty());
    // A disabled hold, or one whose `when` the plan's shutter misses, is
    // the same.
    let rig = rig_with(|d| {
        vec![command_entry(
            "Heating",
            &d.join("heating"),
            json!({"when":{"shutter_at_least_s": 30.0}}),
        )]
    });
    let holds = rig.holds();
    let (w, ready) = camera(&holds);
    start(&w, &ready, &rig.dir.path().join("runs"), 3);
    let s = ended(&w);
    let text = std::fs::read_to_string(s.journal.unwrap().join("events.jsonl")).unwrap();
    assert!(!text.contains("hold"), "{text}");
    assert_eq!(rig.read("heating"), "");
}

/// Step 5: the planner says where a cap falls and counts the settle.
#[test]
fn the_planner_says_where_a_cap_releases_the_hold() {
    let rig = rig_with(|d| {
        vec![command_entry(
            "Heating",
            &d.join("heating"),
            json!({"max_minutes": 30, "settle_s": 60}),
        )]
    });
    let holds = Holds::open_for_test(rig.config());
    let plan = holds.plan(
        Some(1.0),
        Some(300),
        Some(Duration::from_secs(8)),
        Duration::from_secs(2),
    );
    // (1800 - 60 - 2) / 8 = 217.25
    assert_eq!(plan["caps"][0]["after_plane"], 217);
    assert_eq!(
        plan["caps"][0]["message"],
        "Heating will be released after plane 217 of 300"
    );
    assert_eq!(plan["settle_s"], 60);
    let short = holds.plan(
        Some(1.0),
        Some(100),
        Some(Duration::from_secs(8)),
        Duration::ZERO,
    );
    assert!(short["caps"].as_array().unwrap().is_empty());
    assert_eq!(holds.settle_for(Some(1.0)), Duration::from_secs(60));
}

/// Step 3: a hold run by the desktop, through the agent; with no desktop
/// it fails by its `on_fail`, and the schedule warns of it.
#[test]
fn a_desktop_hold_is_run_by_the_desktop_and_fails_without_one() {
    use super::desktop::{Agent, AgentConfig, DesktopCommand, DesktopFile};
    let rig = rig_with(|_| vec![json!({"name":"Fan","route":"command","on":"desktop"})]);
    let holds = rig.holds();
    assert_eq!(holds.schedule_warnings(None).len(), 1);
    assert!(holds.schedule_warnings(None)[0].contains("the stack will not start"));
    // No desktop connected: `stop`.
    let (w, ready) = camera(&holds);
    start(&w, &ready, &rig.dir.path().join("runs"), 3);
    let s = ended(&w);
    assert_eq!(s.phase, Phase::Stopped);
    assert!(s.message.contains("no desktop"), "{}", s.message);
    // A desktop with the command.
    let desk = rig.dir.path().join("desktop");
    std::fs::create_dir_all(&desk).unwrap();
    let st = desk.join("fan");
    let fx = fixture();
    let file = DesktopFile {
        watchdog: Some(WatchdogMode::Timer),
        holds: vec![DesktopCommand {
            name: "Fan".into(),
            hold: vec![
                fx.clone(),
                "hold".into(),
                st.to_string_lossy().into(),
                SECRET_ARG.into(),
            ],
            release: vec![fx.clone(), "release".into(), st.to_string_lossy().into()],
            check: vec![fx, "check".into(), st.to_string_lossy().into()],
            timeout_s: 10,
        }],
    };
    std::fs::write(desk.join("holds.json"), serde_json::to_vec(&file).unwrap()).unwrap();
    let poster = desktop_poster(&holds);
    let mut config = AgentConfig::in_folder(&desk);
    config.heartbeat = Duration::from_millis(100);
    let agent = Arc::new(Agent::start(config, poster));
    let stop = Arc::new(std::sync::atomic::AtomicBool::new(false));
    let feeder = {
        let (h, a, stop) = (holds.clone(), agent.clone(), stop.clone());
        thread::spawn(move || {
            while !stop.load(std::sync::atomic::Ordering::Relaxed) {
                let state = json!({"capabilities":{"holds":true},"holds":h.public()});
                a.observe(&state, "", "");
                thread::sleep(Duration::from_millis(30));
            }
        })
    };
    wait_for("the desktop", || holds.desktop_connected("Fan"));
    let r = w.snapshot();
    start(&w, &r, &rig.dir.path().join("runs"), 3);
    let s = until(&w, "complete", |s| {
        s.phase == Phase::Complete && !s.command_pending && s.revision > r.revision + 1
    });
    let ev = events(&s);
    let applied = named(&ev, "hold_applied");
    assert_eq!(applied[0]["data"]["outcome"], "held");
    assert_eq!(applied[0]["data"]["on"], "desktop");
    assert_eq!(
        named(&ev, "hold_released")[0]["data"]["ended"],
        "capture_end"
    );
    assert_eq!(std::fs::read_to_string(&st).unwrap(), "released");
    let log = std::fs::read_to_string(desk.join("fan.log")).unwrap();
    assert!(log.contains(&format!("arg=[{TOKEN}]")), "{log}");
    assert!(!has_records(&desk.join("holds")));
    stop.store(true, std::sync::atomic::Ordering::Relaxed);
    feeder.join().unwrap();
}

/// Step 2 `outlet`: switched off for the hold and returned to the state it
/// was read in, through a loopback fixture (no real plug or network).
#[test]
fn an_outlet_hold_switches_off_and_returns_the_plug_to_how_it_was() {
    use axum::{Json, Router, routing::post};
    use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering};
    let id = "shellyplugusg4-001122334455";
    let on = Arc::new(AtomicBool::new(true));
    let writes = Arc::new(AtomicUsize::new(0));
    let listener = std::net::TcpListener::bind("127.0.0.1:0").unwrap();
    listener.set_nonblocking(true).unwrap();
    let address = listener.local_addr().unwrap();
    let (stop, done) = tokio::sync::oneshot::channel::<()>();
    let (status, set, count) = (on.clone(), on.clone(), writes.clone());
    let server = thread::spawn(move || {
        tokio::runtime::Builder::new_current_thread()
            .enable_all()
            .build()
            .unwrap()
            .block_on(async move {
                let app = Router::new()
                    .route(
                        "/rpc/Shelly.GetDeviceInfo",
                        post(move || async move {
                            Json(json!({"id":id,"model":"S4PL-00116US","gen":4}))
                        }),
                    )
                    .route(
                        "/rpc/Switch.GetStatus",
                        post(move || {
                            let v = status.load(Ordering::SeqCst);
                            async move { Json(json!({"id":0,"output":v,"apower":0.0})) }
                        }),
                    )
                    .route(
                        "/rpc/Switch.Set",
                        post(move |Json(p): Json<Value>| {
                            count.fetch_add(1, Ordering::SeqCst);
                            set.store(p["on"].as_bool().unwrap(), Ordering::SeqCst);
                            async { Json(json!({"was_on":true})) }
                        }),
                    );
                axum::serve(tokio::net::TcpListener::from_std(listener).unwrap(), app)
                    .with_graceful_shutdown(async {
                        let _ = done.await;
                    })
                    .await
                    .unwrap();
            })
    });
    let rig = rig_with(|_| {
        vec![json!({"name":"Pump","route":"outlet","outlet":{"id":id,"ip":"10.42.17.22"}})]
    });
    let mut config = rig.config();
    config.lan = Some("10.42.17.0/24".into());
    let mut holds = Holds::open_for_test(config);
    holds.set_plugs(PlugSwitch::with_client(
        Lan::parse("10.42.17.0/24").unwrap(),
        Client::builder()
            .proxy(reqwest::Proxy::all(format!("http://{address}")).unwrap())
            .retry(reqwest::retry::never())
            .build()
            .unwrap(),
    ));
    let holds = Arc::new(holds);
    let journal_root = rig.dir.path().join("j");
    let plan = Plan {
        start: 500,
        end: 501,
        ..Plan::default()
    };
    for was_on in [true, false] {
        on.store(was_on, Ordering::SeqCst);
        let mut log = Journal::create(
            &journal_root,
            &plan,
            &plan.positions().unwrap(),
            "plan",
            json!({}),
            json!({}),
        )
        .unwrap();
        let begun = holds.begin(None, &mut log).unwrap();
        assert!(begun.refused.is_none(), "{begun:?}");
        assert!(!on.load(Ordering::SeqCst), "off for the hold");
        holds.end(&mut log).unwrap();
        assert_eq!(on.load(Ordering::SeqCst), was_on, "back as it was read");
    }
    assert_eq!(writes.load(Ordering::SeqCst), 2, "one off, one back on");
    let _ = stop.send(());
    server.join().unwrap();
}

/// Review of c8a: a capture started while a hold is being tested waits for
/// the test, so the test's release cannot undo the capture's hold; and one
/// test runs at a time.
#[test]
fn a_start_during_a_test_is_refused_and_tests_do_not_overlap() {
    let rig = rig_with(|d| {
        vec![command_entry(
            "Heating",
            &d.join("heating"),
            json!({"timeout_s": 3, "check": []}),
        )]
    });
    // The test's `hold` takes until its timeout: the test is still running
    // when the capture starts.
    std::fs::write(rig.state("heating.hang-hold"), "").unwrap();
    let holds = rig.holds();
    holds.test("Heating").unwrap();
    assert!(holds.test("Heating").is_err(), "one test at a time");
    let plan = Plan {
        start: 500,
        end: 501,
        ..Plan::default()
    };
    let journal_root = rig.dir.path().join("j");
    let mut log = Journal::create(
        &journal_root,
        &plan,
        &plan.positions().unwrap(),
        "plan",
        json!({}),
        json!({}),
    )
    .unwrap();
    let begun = holds.begin(None, &mut log).unwrap();
    assert!(
        begun
            .refused
            .as_deref()
            .is_some_and(|r| r.contains("tested")),
        "{begun:?}"
    );
    assert!(holds.public()["active"].as_array().unwrap().is_empty());
    wait_for("the test", || holds.public()["test"]["state"] == "done");
    std::fs::remove_file(rig.state("heating.hang-hold")).unwrap();
    let begun = holds.begin(None, &mut log).unwrap();
    assert!(begun.refused.is_none(), "{begun:?}");
    assert_eq!(rig.read("heating"), "held");
    holds.end(&mut log).unwrap();
    assert_eq!(rig.read("heating"), "released");
}

/// Review of c8a: a typing slip in a holds file does not put an argument
/// into the error the journal and the network carry.
#[test]
fn a_settings_parse_error_quotes_no_argument() {
    let rig = Rig::new(vec![]);
    std::fs::write(
        &rig.settings,
        r#"{"holds":[{"name":"Heating","route":"command","hold":"prog --key=SECRET-ARG-123","release":["prog"]}]}"#,
    )
    .unwrap();
    let e = format!("{:#}", HoldFile::load(&rig.settings).unwrap_err());
    assert!(!e.contains("SECRET-ARG") && e.contains("line 1"), "{e}");
    let desk = rig.dir.path().join("desk.json");
    std::fs::write(
        &desk,
        r#"{"holds":[{"name":"Fan","hold":"prog --key=SECRET-ARG-123","release":["prog"]}]}"#,
    )
    .unwrap();
    let e = format!("{:#}", desktop::DesktopFile::load(&desk).unwrap_err());
    assert!(!e.contains("SECRET-ARG"), "{e}");
    // A misspelt field is still named.
    std::fs::write(
        &rig.settings,
        r#"{"holds":[{"name":"Fan","route":"ask","line":"x","settle":3}]}"#,
    )
    .unwrap();
    let e = format!("{:#}", HoldFile::load(&rig.settings).unwrap_err());
    assert!(e.contains("unknown field `settle`"), "{e}");
}

/// Rework after review, R4: a hold whose earlier release is still failing
/// is not applied again (the old record's retry, Retry or deadline would
/// release it in the middle of the new capture); it fails by its `on_fail`.
#[test]
fn a_hold_whose_release_is_failing_is_not_applied_again() {
    let rig = rig_with(|d| vec![command_entry("Heating", &d.join("heating"), json!({}))]);
    std::fs::write(rig.state("heating.fail-release"), "always").unwrap();
    let holds = rig.holds();
    let plan = Plan {
        start: 500,
        end: 501,
        ..Plan::default()
    };
    let journal_root = rig.dir.path().join("j");
    let mut log = Journal::create(
        &journal_root,
        &plan,
        &plan.positions().unwrap(),
        "plan",
        json!({}),
        json!({}),
    )
    .unwrap();
    let begun = holds.begin(None, &mut log).unwrap();
    assert!(begun.refused.is_none(), "{begun:?}");
    holds.end(&mut log).unwrap();
    assert_eq!(rig.read("heating"), "held", "its release fails");
    let begun = holds.begin(None, &mut log).unwrap();
    assert!(
        begun
            .refused
            .as_deref()
            .is_some_and(|r| r.contains("Heating")),
        "{begun:?}"
    );
    assert_eq!(
        rig.log("heating").matches("hold was=").count(),
        1,
        "`hold` ran once"
    );
    assert!(holds.test("Heating").is_err(), "nor tested");
    // Lane capture-fixes: once its retries end in an alert, which waits for
    // the owner, a start is refused when it is asked for, in begin's words.
    wait_for("the alert", || {
        !holds.public()["alerts"].as_array().unwrap().is_empty()
    });
    assert_eq!(
        holds.admit_start(None, false).as_deref(),
        Some(
            "Heating: its earlier release has not succeeded yet; Retry it, or release it by hand and Retry; the capture did not start"
        )
    );
    // Once Retry succeeds it can be applied again.
    std::fs::remove_file(rig.state("heating.fail-release")).unwrap();
    holds.retry("Heating").unwrap();
    wait_for("the retry", || rig.read("heating") == "released");
    wait_for("the alert to clear", || {
        holds.public()["active"]
            .as_array()
            .unwrap()
            .iter()
            .all(|a| a["state"] != "failing" && a["state"] != "releasing")
    });
    let begun = holds.begin(None, &mut log).unwrap();
    assert!(begun.refused.is_none(), "{begun:?}");
    holds.end(&mut log).unwrap();
    assert_eq!(rig.read("heating"), "released");
}

/// Rework after review: a record's deadline is kept on a clock that does
/// not jump with the wall clock. A live owner's hold is not released because
/// the wall clock was set forward past the deadline it would have had.
#[test]
fn a_wall_clock_jump_does_not_release_a_live_owners_hold() {
    let rig = Rig::new(vec![]);
    let records = rig.dir.path().join("records");
    let fx = fixture();
    let st = rig.state("heating").to_string_lossy().into_owned();
    let mut live = Lease::create(
        &records,
        "Heating",
        Undo::Command {
            release: vec![fx.clone(), "release".into(), st.clone()],
            check: vec![],
            timeout_s: 10,
        },
        Duration::from_secs(3600),
    )
    .unwrap();
    live.set_token("T").unwrap();
    std::fs::write(rig.state("heating"), "held").unwrap();
    // The wall clock jumps an hour and more forward: the wall-clock
    // deadline written in the record has passed.
    let path = records.join(format!("{}.json", live.record.id));
    let mut v: Value = serde_json::from_slice(&std::fs::read(&path).unwrap()).unwrap();
    v["deadline_unix_ms"] = json!(1);
    std::fs::write(&path, serde_json::to_vec(&v).unwrap()).unwrap();
    assert!(sweep(&records).is_empty(), "the owner lives");
    assert_eq!(rig.read("heating"), "held");
    live.remove();
}

/// Rework after review: two desktops whose files both define the hold are
/// connected; only one runs it, and the same one releases it.
#[test]
fn two_desktops_run_one_hold_once() {
    use super::desktop::{Agent, AgentConfig, DesktopCommand, DesktopFile};
    let rig = rig_with(|_| vec![json!({"name":"Fan","route":"command","on":"desktop"})]);
    let holds = rig.holds();
    let fx = fixture();
    let stop = Arc::new(std::sync::atomic::AtomicBool::new(false));
    let mut feeders = Vec::new();
    let mut states = Vec::new();
    for n in 1..=2 {
        let desk = rig.dir.path().join(format!("desktop-{n}"));
        std::fs::create_dir_all(&desk).unwrap();
        let st = desk.join("fan").to_string_lossy().into_owned();
        let file = DesktopFile {
            watchdog: Some(WatchdogMode::Timer),
            holds: vec![DesktopCommand {
                name: "Fan".into(),
                hold: vec![fx.clone(), "hold".into(), st.clone()],
                release: vec![fx.clone(), "release".into(), st.clone()],
                check: vec![],
                timeout_s: 10,
            }],
        };
        std::fs::write(desk.join("holds.json"), serde_json::to_vec(&file).unwrap()).unwrap();
        states.push(desk.join("fan"));
        let agent = Arc::new(Agent::start(
            {
                let mut c = AgentConfig::in_folder(&desk);
                c.heartbeat = Duration::from_millis(100);
                c
            },
            desktop_poster(&holds),
        ));
        let (h, a, stop) = (holds.clone(), agent.clone(), stop.clone());
        feeders.push(thread::spawn(move || {
            while !stop.load(std::sync::atomic::Ordering::Relaxed) {
                let state = json!({"capabilities":{"holds":true},"holds":h.public()});
                a.observe(&state, "", "");
                thread::sleep(Duration::from_millis(30));
            }
        }));
    }
    wait_for("the desktops", || holds.desktop_connected("Fan"));
    thread::sleep(Duration::from_millis(400));
    let plan = Plan {
        start: 500,
        end: 501,
        ..Plan::default()
    };
    let mut log = Journal::create(
        &rig.dir.path().join("j"),
        &plan,
        &plan.positions().unwrap(),
        "plan",
        json!({}),
        json!({}),
    )
    .unwrap();
    let begun = holds.begin(None, &mut log).unwrap();
    assert!(begun.refused.is_none(), "{begun:?}");
    thread::sleep(Duration::from_millis(500));
    let ran: Vec<usize> = states
        .iter()
        .map(|st| {
            std::fs::read_to_string(format!("{}.log", st.display()))
                .unwrap_or_default()
                .matches("hold was=")
                .count()
        })
        .collect();
    assert_eq!(ran.iter().sum::<usize>(), 1, "one desktop ran it: {ran:?}");
    holds.end(&mut log).unwrap();
    let one = ran.iter().position(|&n| n == 1).unwrap();
    assert_eq!(std::fs::read_to_string(&states[one]).unwrap(), "released");
    stop.store(true, std::sync::atomic::Ordering::Relaxed);
    for f in feeders {
        f.join().unwrap();
    }
}
/// The desktop's answers delivered straight to `holds`, as the host's
/// command handler would.
fn desktop_poster(holds: &Arc<Holds>) -> super::desktop::Poster {
    let h = holds.clone();
    Arc::new(move |_, command| match command {
        crate::session::Command::HoldDesktop { names, desktop } => {
            h.desktop_seen(desktop.as_deref().unwrap_or(""), names)
        }
        crate::session::Command::HoldResult {
            request,
            outcome,
            detail,
            desktop,
        } => {
            assert!(detail.as_deref().is_none_or(|d| !d.contains("TOKEN")));
            h.desktop_reply(desktop.as_deref().unwrap_or(""), request, &outcome, detail)
        }
        // Session-hold round 2: a desktop tells its host at a sleep or a
        // session end, as "Release now".
        crate::session::Command::HoldReleaseNow { name } => h.release_now(&name),
        _ => unreachable!(),
    })
}

/// Rework after review, R1: an owner that died while its `hold` ran may
/// have left that program running; a watchdog waits until it would have
/// timed out before it releases, so the hold cannot be applied after the
/// release. A record whose `hold` returned is released at once.
#[test]
fn a_watchdog_waits_for_a_hold_that_may_still_be_running() {
    let rig = Rig::new(vec![]);
    let records = rig.dir.path().join("records");
    let fx = fixture();
    let st = rig.state("heating").to_string_lossy().into_owned();
    let undo = Undo::Command {
        release: vec![fx.clone(), "release".into(), st.clone()],
        check: vec![],
        timeout_s: 10,
    };
    let lease = Lease::create_applying(
        &records,
        "Heating",
        undo,
        Duration::from_secs(3600),
        Some(Duration::from_secs(10)),
    )
    .unwrap();
    let path = records.join(format!("{}.json", lease.record.id));
    drop(lease); // the owner dies while `hold` runs
    assert!(sweep(&records).is_empty(), "waits for the `hold`");
    assert_eq!(rig.read("heating"), "");
    // Once that `hold` would have timed out: released.
    let mut v: Value = serde_json::from_slice(&std::fs::read(&path).unwrap()).unwrap();
    v["applying_until_boot_ms"] = json!(sys::boot_ms().saturating_sub(1));
    std::fs::write(&path, serde_json::to_vec(&v).unwrap()).unwrap();
    let swept = sweep(&records);
    assert_eq!((swept[0].why, swept[0].released), ("owner gone", true));
    assert_eq!(rig.read("heating"), "released");
    // A restart (the boot clock below the record's start): no wait.
    let lease = Lease::create_applying(
        &records,
        "Heating",
        Undo::Command {
            release: vec![fx, "release".into(), st],
            check: vec![],
            timeout_s: 10,
        },
        Duration::from_secs(3600),
        Some(Duration::from_secs(600)),
    )
    .unwrap();
    let path = records.join(format!("{}.json", lease.record.id));
    drop(lease);
    let mut v: Value = serde_json::from_slice(&std::fs::read(&path).unwrap()).unwrap();
    v["created_boot_ms"] = json!(sys::boot_ms() + 3_600_000);
    v["applying_until_boot_ms"] = json!(sys::boot_ms() + 3_700_000);
    std::fs::write(&path, serde_json::to_vec(&v).unwrap()).unwrap();
    assert_eq!(sweep(&records).len(), 1, "released after a restart");
}

/// Rework after review: a second helper started while one sweeps stands by
/// and takes over when the first is gone (a helper in a job that died with
/// its starter is replaced by one outside it).
#[test]
fn a_second_watchdog_stands_by_and_takes_over() {
    let rig = Rig::new(vec![]);
    let records = rig.dir.path().join("records");
    std::fs::create_dir_all(&records).unwrap();
    let fx = fixture();
    let st = rig.state("heating").to_string_lossy().into_owned();
    let mut lease = Lease::create(
        &records,
        "Heating",
        Undo::Command {
            release: vec![fx, "release".into(), st],
            check: vec![],
            timeout_s: 10,
        },
        Duration::from_secs(3600),
    )
    .unwrap();
    lease.set_token("T").unwrap();
    // A first helper holds the sweep.
    let first = OpenOptions::new()
        .create(true)
        .truncate(false)
        .write(true)
        .open(records.join("watchdog.lock"))
        .unwrap();
    first.try_lock().unwrap();
    assert!(watchdog_running(&records));
    let dir = records.clone();
    let second = thread::spawn(move || watchdog_main(&[dir.into_os_string()]));
    thread::sleep(Duration::from_millis(300));
    assert!(!second.is_finished(), "it stands by while records remain");
    drop(lease); // the owner dies
    assert_eq!(
        rig.read("heating"),
        "",
        "the first (dead) helper sweeps nothing"
    );
    drop(first); // the first helper dies
    // The second sweeps every 5 s: within one period it releases and exits.
    let end = Instant::now() + Duration::from_secs(15);
    while !second.is_finished() {
        assert!(Instant::now() < end, "the second took over");
        thread::sleep(Duration::from_millis(50));
    }
    assert_eq!(second.join().unwrap(), 0);
    assert_eq!(rig.read("heating"), "released");
}

/// Rework after review, R2: the desktop releases what it holds for a host
/// that no longer asks for it: one that restarted (its `boot` changed),
/// one whose state stopped showing the hold, one it cannot reach. The host
/// marks its stack when that desktop stops calling.
#[test]
fn the_desktop_releases_a_hold_its_host_no_longer_asks_for() {
    use super::desktop::{Agent, AgentConfig, DesktopCommand, DesktopFile};
    use std::sync::atomic::{AtomicBool, AtomicU8, Ordering};
    for case in ["unreachable", "restarted", "not shown"] {
        let rig = rig_with(|_| vec![json!({"name":"Fan","route":"command","on":"desktop"})]);
        let mut config = rig.config();
        config.desktop_fresh = Duration::from_millis(600);
        let holds = Holds::start(config);
        let desk = rig.dir.path().join("desktop");
        std::fs::create_dir_all(&desk).unwrap();
        let st = desk.join("fan");
        let fx = fixture();
        let file = DesktopFile {
            watchdog: Some(WatchdogMode::Timer),
            holds: vec![DesktopCommand {
                name: "Fan".into(),
                hold: vec![fx.clone(), "hold".into(), st.to_string_lossy().into()],
                release: vec![fx, "release".into(), st.to_string_lossy().into()],
                check: vec![],
                timeout_s: 10,
            }],
        };
        std::fs::write(desk.join("holds.json"), serde_json::to_vec(&file).unwrap()).unwrap();
        // The host is reachable while `up`; its state is fed as read, or
        // (0) as is, (1) with another boot, (2) without its holds' list.
        let up = Arc::new(AtomicBool::new(true));
        let twist = Arc::new(AtomicU8::new(0));
        let inner = desktop_poster(&holds);
        let reachable = up.clone();
        let poster: super::desktop::Poster = Arc::new(move |seen, command| {
            ensure!(reachable.load(Ordering::SeqCst), "connection refused");
            inner(seen, command)
        });
        let mut ac = AgentConfig::in_folder(&desk);
        ac.heartbeat = Duration::from_millis(100);
        ac.unwanted_after = Duration::from_secs(3);
        ac.lost_after = Duration::from_secs(2);
        let agent = Arc::new(Agent::start(ac, poster));
        let stop = Arc::new(AtomicBool::new(false));
        let feeder = {
            let (h, a, stop, up, twist) = (
                holds.clone(),
                agent.clone(),
                stop.clone(),
                up.clone(),
                twist.clone(),
            );
            thread::spawn(move || {
                while !stop.load(Ordering::Relaxed) {
                    if up.load(Ordering::SeqCst) {
                        let mut state = json!({"capabilities":{"holds":true},"holds":h.public()});
                        match twist.load(Ordering::SeqCst) {
                            1 => state["holds"]["boot"] = json!("another-boot"),
                            2 => state["holds"]["active"] = json!([]),
                            _ => {}
                        }
                        a.observe(&state, "", "");
                    }
                    thread::sleep(Duration::from_millis(30));
                }
            })
        };
        wait_for("the desktop", || holds.desktop_connected("Fan"));
        let plan = Plan {
            start: 500,
            end: 501,
            ..Plan::default()
        };
        let mut log = Journal::create(
            &rig.dir.path().join("j"),
            &plan,
            &plan.positions().unwrap(),
            "plan",
            json!({}),
            json!({}),
        )
        .unwrap();
        let begun = holds.begin(None, &mut log).unwrap();
        assert!(begun.refused.is_none(), "{case}: {begun:?}");
        assert_eq!(std::fs::read_to_string(&st).unwrap(), "held");
        // Still held while the host asks for it.
        thread::sleep(Duration::from_millis(1500));
        assert_eq!(std::fs::read_to_string(&st).unwrap(), "held", "{case}");
        let t = Instant::now();
        match case {
            "unreachable" => up.store(false, Ordering::SeqCst),
            "restarted" => twist.store(1, Ordering::SeqCst),
            _ => twist.store(2, Ordering::SeqCst),
        }
        wait_for(case, || {
            std::fs::read_to_string(&st).unwrap_or_default() == "released"
        });
        let took = t.elapsed();
        let limit = match case {
            "unreachable" => Duration::from_secs(4),
            // At once: well before `unwanted_after` (3 s here).
            "restarted" => Duration::from_secs(2),
            _ => Duration::from_secs(5),
        };
        assert!(took < limit, "{case}: {took:?}");
        if case == "unreachable" {
            // The host stopped hearing from the desktop: the stack is
            // marked from the next shot.
            wait_for("the mark", || {
                holds
                    .inner
                    .lock()
                    .unwrap()
                    .marks
                    .iter()
                    .any(|m| m.reason == "desktop_lost")
            });
            up.store(true, Ordering::SeqCst);
        }
        twist.store(0, Ordering::SeqCst);
        // The end asks for the release: answered as already released.
        holds.end(&mut log).unwrap();
        assert_eq!(agent.status()["held"], json!([]));
        stop.store(true, Ordering::Relaxed);
        feeder.join().unwrap();
    }
}

/// Fifth reading of hold-state: a desktop whose hold another desktop now
/// applies keeps its record and runs nothing while that hold is on, also
/// when the host restarted meanwhile (third reading of a6453a463: the
/// restart was noticed first and the old release undid the other desktop's
/// hold mid-capture). When the other hold has ended (its release put back
/// what it found: held), this desktop puts back what it found, with its own
/// token: the appliance is as it was before either (before, the record was
/// dropped and the appliance left held). The fixture honours tokens.
#[test]
fn a_desktop_puts_its_hold_back_after_the_desktop_that_took_it_over() {
    use super::desktop::{Agent, AgentConfig, DesktopCommand, DesktopFile};
    use std::sync::atomic::{AtomicBool, AtomicU8, Ordering};
    for restarted in [false, true] {
        let rig = rig_with(|_| vec![json!({"name":"Fan","route":"command","on":"desktop"})]);
        let mut config = rig.config();
        config.desktop_fresh = Duration::from_millis(600);
        let holds = Holds::start(config);
        let desk = rig.dir.path().join("desktop");
        std::fs::create_dir_all(&desk).unwrap();
        let st = desk.join("fan");
        std::fs::write(&st, "running").unwrap();
        std::fs::write(desk.join("fan.honour-tokens"), "").unwrap();
        let fx = fixture();
        let file = DesktopFile {
            watchdog: Some(WatchdogMode::Timer),
            holds: vec![DesktopCommand {
                name: "Fan".into(),
                hold: vec![fx.clone(), "hold".into(), st.to_string_lossy().into()],
                release: vec![fx, "release".into(), st.to_string_lossy().into()],
                check: vec![],
                timeout_s: 10,
            }],
        };
        std::fs::write(desk.join("holds.json"), serde_json::to_vec(&file).unwrap()).unwrap();
        // 0: as read; 1: another desktop holds Fan; 2: its hold has ended.
        let other = Arc::new(AtomicU8::new(0));
        let mut ac = AgentConfig::in_folder(&desk);
        ac.heartbeat = Duration::from_millis(100);
        ac.unwanted_after = Duration::from_secs(3);
        ac.lost_after = Duration::from_secs(2);
        let agent = Arc::new(Agent::start(ac, desktop_poster(&holds)));
        let stop = Arc::new(AtomicBool::new(false));
        let feeder = {
            let (h, a, stop, other) = (holds.clone(), agent.clone(), stop.clone(), other.clone());
            thread::spawn(move || {
                while !stop.load(Ordering::Relaxed) {
                    let mut state = json!({"capabilities":{"holds":true},"holds":h.public()});
                    let phase = other.load(Ordering::SeqCst);
                    if phase > 0 {
                        let word = if phase == 1 { "held" } else { "released" };
                        state["holds"]["active"] =
                            json!([{"name":"Fan","desktop":"another-desktop","state":word}]);
                        if restarted {
                            state["holds"]["boot"] = json!("another-boot");
                        }
                    }
                    a.observe(&state, "", "");
                    thread::sleep(Duration::from_millis(30));
                }
            })
        };
        wait_for("the desktop", || holds.desktop_connected("Fan"));
        let plan = Plan {
            start: 500,
            end: 501,
            ..Plan::default()
        };
        let mut log = Journal::create(
            &rig.dir.path().join("j"),
            &plan,
            &plan.positions().unwrap(),
            "plan",
            json!({}),
            json!({}),
        )
        .unwrap();
        let begun = holds.begin(None, &mut log).unwrap();
        assert!(begun.refused.is_none(), "{begun:?}");
        assert_eq!(std::fs::read_to_string(&st).unwrap(), "held");
        other.store(1, Ordering::SeqCst);
        thread::sleep(Duration::from_millis(1500));
        assert_eq!(
            std::fs::read_to_string(&st).unwrap(),
            "held",
            "restarted {restarted}: the other desktop's hold was undone"
        );
        assert_ne!(
            agent.status()["held"],
            json!([]),
            "restarted {restarted}: the record that knows the state before was dropped"
        );
        // The other hold ends: its release puts back what it found (held).
        other.store(2, Ordering::SeqCst);
        wait_for("put back as before", || {
            std::fs::read_to_string(&st).unwrap_or_default() == "running"
        });
        assert_eq!(agent.status()["held"], json!([]));
        stop.store(true, Ordering::Relaxed);
        feeder.join().unwrap();
    }
}

/// Fifth reading of hold-state: a desktop hold applied over an appliance
/// its `check` already reads held (another hold on it) puts back what it
/// found, held, and that release is done, not failed: no retries that would
/// put the earlier hold's state back again after that hold's own release.
/// Control: applied over a running appliance, it puts back running. The
/// fixture honours tokens.
#[test]
fn a_hold_applied_over_a_held_appliance_releases_to_held_without_failing() {
    use super::desktop::{Agent, AgentConfig, DesktopCommand, DesktopFile};
    use std::sync::atomic::{AtomicBool, Ordering};
    for before in ["running", "held"] {
        let rig = rig_with(|_| vec![json!({"name":"Fan","route":"command","on":"desktop"})]);
        let holds = Holds::start(rig.config());
        let desk = rig.dir.path().join("desktop");
        std::fs::create_dir_all(&desk).unwrap();
        let st = desk.join("fan");
        std::fs::write(&st, before).unwrap();
        std::fs::write(desk.join("fan.honour-tokens"), "").unwrap();
        let fx = fixture();
        let arg = |what: &str| vec![fx.clone(), what.into(), st.to_string_lossy().into()];
        let file = DesktopFile {
            watchdog: Some(WatchdogMode::Timer),
            holds: vec![DesktopCommand {
                name: "Fan".into(),
                hold: arg("hold"),
                release: arg("release"),
                check: arg("check"),
                timeout_s: 10,
            }],
        };
        std::fs::write(desk.join("holds.json"), serde_json::to_vec(&file).unwrap()).unwrap();
        let mut ac = AgentConfig::in_folder(&desk);
        ac.heartbeat = Duration::from_millis(100);
        let agent = Arc::new(Agent::start(ac, desktop_poster(&holds)));
        let stop = Arc::new(AtomicBool::new(false));
        let feeder = {
            let (h, a, stop) = (holds.clone(), agent.clone(), stop.clone());
            thread::spawn(move || {
                while !stop.load(Ordering::Relaxed) {
                    let state = json!({"capabilities":{"holds":true},"holds":h.public()});
                    a.observe(&state, "", "");
                    thread::sleep(Duration::from_millis(30));
                }
            })
        };
        wait_for("the desktop", || holds.desktop_connected("Fan"));
        let plan = Plan {
            start: 500,
            end: 501,
            ..Plan::default()
        };
        let mut log = Journal::create(
            &rig.dir.path().join("j"),
            &plan,
            &plan.positions().unwrap(),
            "plan",
            json!({}),
            json!({}),
        )
        .unwrap();
        let begun = holds.begin(None, &mut log).unwrap();
        assert!(begun.refused.is_none(), "{begun:?}");
        holds.end(&mut log).unwrap();
        assert_eq!(std::fs::read_to_string(&st).unwrap(), before, "{before}");
        // Ended, not failing: nothing retried, no notice.
        let failing = holds.public()["active"]
            .as_array()
            .unwrap()
            .iter()
            .any(|a| a["name"] == "Fan" && a["state"] != "released");
        assert!(!failing, "{before}: {}", holds.public()["active"]);
        assert!(
            holds.public()["alerts"].as_array().unwrap().is_empty(),
            "{before}"
        );
        assert_eq!(agent.status()["held"], json!([]), "{before}");
        stop.store(true, Ordering::Relaxed);
        feeder.join().unwrap();
    }
}

/// Second review of c8a: a refused start ends its holds inside `begin`, and
/// the capture ends them again; a release still failing is journalled once.
#[test]
fn a_refused_start_journals_its_failed_release_once() {
    let rig = rig_with(|d| vec![command_entry("Heating", &d.join("heating"), json!({}))]);
    std::fs::write(rig.state("heating.fail-hold"), "").unwrap();
    std::fs::write(rig.state("heating.fail-release"), "always").unwrap();
    let holds = rig.holds();
    let plan = Plan {
        start: 500,
        end: 501,
        ..Plan::default()
    };
    let mut log = Journal::create(
        &rig.dir.path().join("j"),
        &plan,
        &plan.positions().unwrap(),
        "plan",
        json!({}),
        json!({}),
    )
    .unwrap();
    let begun = holds.begin(None, &mut log).unwrap();
    assert!(begun.refused.is_some());
    holds.end(&mut log).unwrap(); // the capture's own end
    let text = std::fs::read_to_string(log.directory.join("events.jsonl")).unwrap();
    let count = |event: &str| text.matches(&format!("\"event\":\"{event}\"")).count();
    assert_eq!(count("hold_release_failed"), 1, "{text}");
    assert_eq!(count("holds"), 1, "{text}");
}

/// Lane c8b (review of c8a, open point): a `hold` program that died with
/// its owner is recorded as such, and the watchdog releases at once rather
/// than waiting out the program's time limit plus 10 s. A program still
/// running, or a record without the program (an older build's), is waited
/// for as before.
#[test]
fn a_hold_program_that_died_with_its_owner_is_not_waited_for() {
    let rig = Rig::new(vec![]);
    let records = rig.dir.path().join("records");
    let fx = fixture();
    let st = rig.state("heating").to_string_lossy().into_owned();
    let undo = || Undo::Command {
        release: vec![fx.clone(), "release".into(), st.clone()],
        check: vec![],
        timeout_s: 10,
    };
    let applying = || {
        Lease::create_applying(
            &records,
            "Heating",
            undo(),
            Duration::from_secs(3600),
            Some(Duration::from_secs(600)),
        )
        .unwrap()
    };
    // A program that is still running: `hold` asleep (the fixture's slow
    // hold), contained as the host starts it.
    std::fs::write(rig.state("heating.slow-hold"), "60").unwrap();
    let mut command = std::process::Command::new(&fx);
    command.args(["hold", &st]);
    let mut running = sys::spawn_contained(&mut command).unwrap();
    let mut lease = applying();
    lease
        .set_program(running.child.id(), running.contained())
        .unwrap();
    drop(lease); // the owner dies while `hold` runs
    assert!(
        sweep(&records).is_empty(),
        "a program still running is waited for"
    );
    // It dies (as it does with its owner): released at once.
    running.kill();
    drop(running);
    let swept = sweep(&records);
    assert_eq!(swept.len(), 1, "{swept:?}");
    assert_eq!(
        (swept[0].why, swept[0].released),
        ("owner gone; its hold program died with it", true)
    );
    assert_eq!(rig.read("heating"), "released");
    // Control: the same with no program noted (an older build's record) is
    // still waited for.
    let lease = applying();
    drop(lease);
    assert!(sweep(&records).is_empty(), "no program noted: waits");
    // `run_hold` notes the program while it runs and clears it after.
    std::fs::remove_file(rig.state("heating.slow-hold")).unwrap();
    for entry in std::fs::read_dir(&records).unwrap().flatten() {
        let _ = std::fs::remove_file(entry.path());
    }
    let mut lease = applying();
    let ran = lease.run_hold(
        &[fx.clone(), "hold".into(), st.clone()],
        Duration::from_secs(10),
    );
    assert!(ran.ok());
    assert!(lease.record.program.is_none() && lease.record.applying_until_boot_ms.is_none());
    let on_disk: Value = serde_json::from_slice(
        &std::fs::read(records.join(format!("{}.json", lease.record.id))).unwrap(),
    )
    .unwrap();
    assert!(on_disk.get("program").is_none(), "{on_disk}");
    lease.remove();
}

/// Lane c8b (review of c8a, open point): a watchdog helper left inside the
/// host's job is a standing notice in the state, until one starts outside.
#[test]
fn a_watchdog_left_in_the_job_is_a_standing_notice() {
    let rig = Rig::new(vec![]);
    let holds = rig.holds();
    // Control first: nothing to say by default.
    assert!(holds.public()["watchdog_warning"].is_null());
    holds.note_watchdog(WatchdogStart::InJob);
    let p = holds.public();
    let warning = p["watchdog_warning"].as_str().unwrap();
    assert!(warning.contains("not released"), "{warning}");
    // Standing: it stays, and an outside start clears it.
    assert_eq!(holds.public()["watchdog_warning"], p["watchdog_warning"]);
    holds.note_watchdog(WatchdogStart::Outside);
    assert!(holds.public()["watchdog_warning"].is_null());
}

fn journal(rig: &Rig, name: &str) -> Journal {
    let plan = Plan {
        start: 500,
        end: 501,
        ..Plan::default()
    };
    Journal::create(
        &rig.dir.path().join(name),
        &plan,
        &plan.positions().unwrap(),
        "plan",
        json!({}),
        json!({}),
    )
    .unwrap()
}
fn journal_text(log: &Journal) -> String {
    std::fs::read_to_string(log.directory.join("events.jsonl")).unwrap()
}
fn standing(holds: &Holds, name: &str) -> Option<Value> {
    holds.public()["active"]
        .as_array()
        .unwrap()
        .iter()
        .find(|a| a["name"] == name && a["standing"] == true)
        .cloned()
}

/// Lane c8b (the root's ruling on the review of c8a): `ask` and `outlet`
/// holds can be made and changed in the UI; a `command` cannot, by
/// construction (no field of a hold made there carries a program), and the
/// settings file is never written.
#[test]
fn holds_made_in_the_ui_are_ask_or_outlet_and_never_run_a_program() {
    use crate::session::CommandRequest;
    let rig = rig_with(|d| vec![command_entry("Heating", &d.join("heating"), json!({}))]);
    let before = std::fs::read(&rig.settings).unwrap();
    let holds = rig.holds();
    let envelope = |op: Value| json!({"id":"request-01","camera_revision":0,"plan_revision":0,"sequence_id":0,"command":op});
    // Failing inputs first: a program in any form is refused at the parse.
    for op in [
        json!({"op":"hold_define","entry":{"name":"X","route":"command","hold":["calc.exe"],"release":["x"]}}),
        json!({"op":"hold_define","entry":{"name":"X","route":"ask","line":"X?","check":["x"]}}),
        json!({"op":"hold_define","entry":{"name":"X","route":"command","on":"desktop"}}),
        json!({"op":"hold_define","name":"X","hold":["x"]}),
    ] {
        assert!(
            serde_json::from_value::<CommandRequest>(envelope(op.clone())).is_err(),
            "{op}"
        );
    }
    // A command route without programs parses, and is refused.
    let request: CommandRequest = serde_json::from_value(envelope(
        json!({"op":"hold_define","entry":{"name":"X","route":"command"}}),
    ))
    .unwrap();
    let crate::session::Command::HoldDefine { entry, .. } = request.command else {
        panic!()
    };
    let refused = holds.define(entry, None).unwrap_err().to_string();
    assert!(refused.contains("settings file"), "{refused}");
    // An ask hold: made, listed as made here, applied like any other.
    let fan: UiHold = serde_json::from_value(
        json!({"name":"Fan","route":"ask","line":"Fan off?","settle_s":30,"max_minutes":20}),
    )
    .unwrap();
    holds.define(fan.clone(), None).unwrap();
    let p = holds.public();
    let entries = p["entries"].as_array().unwrap();
    assert_eq!(entries.len(), 2);
    assert_eq!(
        (entries[0]["defined"].clone(), entries[1]["defined"].clone()),
        (json!("file"), json!("ui"))
    );
    assert_eq!(entries[1]["line"], "Fan off?");
    // Not over a hold of the settings file; not twice.
    let mut clash = fan.clone();
    clash.name = "Heating".into();
    assert!(holds.define(clash, None).is_err());
    assert!(
        holds.remove("Heating").is_err(),
        "a file's hold is removed there"
    );
    // Renamed, with its tick carried.
    holds.set_enabled("Fan", false).unwrap();
    let mut renamed = fan.clone();
    renamed.name = "Air".into();
    holds.define(renamed, Some("Fan")).unwrap();
    let p = holds.public();
    assert_eq!(p["entries"][1]["name"], "Air");
    assert_eq!(p["entries"][1]["enabled"], false);
    // Outlets: never the rig's own; only on the capture LAN.
    holds.reserve_plugs(vec!["shellyplugusg4-aabbccddeeff".into()]);
    let outlet = |id: &str| -> UiHold {
        serde_json::from_value(json!({"name":"Pump","route":"outlet","outlet":{"id":id}})).unwrap()
    };
    let e = holds
        .define(outlet("shellyplugusg4-aabbccddeeff"), None)
        .unwrap_err()
        .to_string();
    assert!(e.contains("rig's own"), "{e}");
    let e = holds
        .define(outlet("shellyplugusg4-001122334455"), None)
        .unwrap_err()
        .to_string();
    assert!(e.contains("capture LAN"), "{e}");
    // Applied as any hold: the tick, then held.
    holds.set_enabled("Air", true).unwrap();
    holds.set_next(vec!["Air".into()], false);
    let mut log = journal(&rig, "j");
    let begun = holds.begin(None, &mut log).unwrap();
    assert!(begun.refused.is_none(), "{begun:?}");
    assert!(begun.names.contains(&"Air".into()));
    assert!(holds.remove("Air").is_err(), "not while applied");
    holds.end(&mut log).unwrap();
    // Kept across a restart, in its own file; the commands file untouched.
    drop(holds);
    let again = Holds::open_for_test(rig.config());
    assert_eq!(again.public()["entries"][1]["name"], "Air");
    again.remove("Air").unwrap();
    assert_eq!(again.public()["entries"].as_array().unwrap().len(), 1);
    assert_eq!(
        std::fs::read(&rig.settings).unwrap(),
        before,
        "never written"
    );
    let text = again.public().to_string();
    assert!(
        !text.contains("SECRET-ARG") && !text.contains("hold-fixture"),
        "{text}"
    );
}

/// Lane c8b (C8 step 8): holds applied for a calibration stay applied, the
/// capture takes them over (no second `hold`, the settle not waited again
/// once passed), and leaving releases them; a cap still releases one; one
/// the capture does not take is released at its start.
#[test]
fn standing_holds_are_kept_taken_over_by_the_capture_and_released_on_leaving() {
    let rig = rig_with(|d| {
        vec![
            command_entry("Heating", &d.join("heating"), json!({"settle_s": 1})),
            command_entry("Fan", &d.join("fan"), json!({})),
        ]
    });
    let holds = rig.holds();
    let holds_run = |log: &str| log.matches("hold was=").count();
    // Applied and kept.
    holds.stand(&[]).unwrap();
    wait_for("both standing", || {
        standing(&holds, "Heating").is_some() && standing(&holds, "Fan").is_some()
    });
    assert_eq!(
        (rig.read("heating"), rig.read("fan")),
        ("held".into(), "held".into())
    );
    let h = standing(&holds, "Heating").unwrap();
    assert_eq!(
        h["settle_until_unix_ms"].as_u64().unwrap(),
        h["held_at_unix_ms"].as_u64().unwrap() + 1000
    );
    assert!(holds.test("Heating").is_err(), "no test while standing");
    holds.stand(&[]).unwrap();
    thread::sleep(Duration::from_millis(200));
    assert_eq!(holds_run(&rig.log("heating")), 1, "not applied twice");
    // Fan is switched off before the start: released at the start; Heating
    // is taken over.
    holds.set_enabled("Fan", false).unwrap();
    thread::sleep(Duration::from_millis(1100));
    let mut log = journal(&rig, "j1");
    let begun = holds.begin(None, &mut log).unwrap();
    assert!(begun.refused.is_none(), "{begun:?}");
    assert_eq!(begun.names, vec!["Heating".to_owned()]);
    assert!(begun.settle < Duration::from_millis(200), "{begun:?}");
    assert_eq!(rig.read("fan"), "released");
    assert_eq!(
        holds_run(&rig.log("heating")),
        1,
        "taken over, not run again"
    );
    holds.settled(&mut log).unwrap();
    holds.end(&mut log).unwrap();
    assert_eq!(rig.read("heating"), "released");
    let text = journal_text(&log);
    assert!(text.contains("\"adopted\":true"), "{text}");
    assert!(text.contains("\"held\":true"), "{text}");
    // Leaving releases them.
    holds.set_enabled("Fan", true).unwrap();
    holds.stand(&["Fan".into()]).unwrap();
    wait_for("Fan standing", || standing(&holds, "Fan").is_some());
    assert_eq!(rig.read("heating"), "released", "only the one named");
    holds.release_standing().unwrap();
    wait_for("Fan released", || rig.read("fan") == "released");
    // A cap releases a standing hold, and marks nothing.
    holds.stand(&["Heating".into()]).unwrap();
    wait_for("Heating standing", || standing(&holds, "Heating").is_some());
    holds._cap_now("Heating");
    // The fixture writes its state before it exits: wait for the host to
    // see the release end too (under a full run's load `begin` came first).
    wait_for("the cap", || {
        rig.read("heating") == "released"
            && standing(&holds, "Heating").is_none_or(|a| a["state"] == "released")
    });
    let mut log = journal(&rig, "j2");
    let begun = holds.begin(None, &mut log).unwrap();
    assert!(begun.refused.is_none(), "{begun:?}");
    holds.end(&mut log).unwrap();
    let text = journal_text(&log);
    assert!(!text.contains("hold_marked"), "{text}");
    assert!(!text.contains("\"adopted\""), "applied afresh: {text}");
}

/// Review of c8b: a hold standing since a calibration is taken over with
/// the cap it has left, so the planner's warning counts from its hold, not
/// from the capture's start.
#[test]
fn the_planner_counts_a_standing_holds_cap_from_when_it_was_applied() {
    let rig = rig_with(|d| {
        vec![command_entry(
            "Heating",
            &d.join("heating"),
            json!({"max_minutes": 30}),
        )]
    });
    let holds = rig.holds();
    let at = |holds: &Holds| {
        holds.plan(
            Some(1.0),
            Some(200),
            Some(Duration::from_secs(8)),
            Duration::ZERO,
        )["caps"]
            .clone()
    };
    // A fresh hold: 1800 / 8 = 225 planes of room, more than 200.
    assert!(at(&holds).as_array().unwrap().is_empty());
    holds.stand(&[]).unwrap();
    wait_for("standing", || standing(&holds, "Heating").is_some());
    // The calibration and its review used 20 of its 30 minutes.
    holds._cap_in("Heating", Duration::from_secs(600));
    let caps = at(&holds);
    let after = caps[0]["after_plane"].as_u64().unwrap();
    assert!((74..=75).contains(&after), "{caps}");
    holds.release_standing().unwrap();
    wait_for("released", || rig.read("heating") == "released");
}

/// Lane linux: with the timer as its watchdog, a host refuses a `command`
/// hold whose programs or files are where the timer's service cannot see
/// them, naming the folder to use and never the argument (it may carry a
/// secret).
#[test]
fn a_command_hold_the_timer_cannot_reach_is_refused_with_the_folder_to_use() {
    let file = |watchdog: &str, release: &[&str]| -> HoldFile {
        serde_json::from_value(json!({"watchdog": watchdog, "holds": [{
            "name": "Heating", "route": "command", "on": "host",
            "hold": [format!("{HOLD_PROGRAMS_DIR}/heating"), "hold"],
            "release": release}]}))
        .unwrap()
    };
    for (release, folder) in [
        (&["/home/someone/heating", "release"][..], "/home"),
        (&["python3", "/root/heating.py"][..], "/root"),
        (
            &["/usr/bin/heating", "--state=/tmp/heating-SECRET"][..],
            "/tmp",
        ),
        (
            &["/usr/local/lib/strehl-capture/holds/../../../../../var/tmp/x"][..],
            "/var/tmp",
        ),
    ] {
        let e = format!(
            "{:#}",
            file("timer", release).check_timer_reach().unwrap_err()
        );
        assert!(e.contains(&format!("under {folder},")), "{e}");
        assert!(e.contains(HOLD_PROGRAMS_DIR), "{e}");
        assert!(
            !e.contains("SECRET") && !e.contains("heating.py") && !e.contains("someone"),
            "{e}"
        );
        // Control: the same programs with a helper as the watchdog.
        assert!(file("helper", release).check_timer_reach().is_ok());
    }
    // Control: places the timer's service reaches are accepted.
    let ours = format!("{HOLD_PROGRAMS_DIR}/heating");
    for release in [
        &[ours.as_str(), "release"][..],
        &["curl", "-d", "x"][..],
        &["/homework/x"][..],
        &[
            "/usr/bin/heating",
            "--state=/var/lib/strehl-capture/heating",
        ][..],
    ] {
        assert!(
            file("timer", release).check_timer_reach().is_ok(),
            "{release:?}"
        );
    }
    // The host reading such a file: its error, and no hold.
    let rig = Rig::new(vec![
        json!({"name": "Heating", "route": "command", "on": "host",
        "hold": [ours, "hold"], "release": ["/home/someone/heating", "release"]}),
    ]);
    let mut config = rig.config();
    config.timer_checks = true;
    let p = Holds::open_for_test(config).public();
    assert!(
        p["error"].as_str().unwrap().contains(HOLD_PROGRAMS_DIR),
        "{p}"
    );
    assert!(p["entries"].as_array().unwrap().is_empty());
    // Control: without the timer's checks the same file loads.
    let p = Holds::open_for_test(rig.config()).public();
    assert!(p["error"].is_null(), "{p}");
    assert_eq!(p["entries"].as_array().unwrap().len(), 1);
}

/// Lane linux: with the timer as its watchdog, the host's standing notice
/// says when no pass of the timer has been seen, at start-up and before a
/// hold is applied, and clears once one has: true both ways.
#[test]
fn the_host_says_when_its_timer_watchdog_has_not_run() {
    // An outlet hold: no program paths, so the same on every system (a
    // command hold's fixture lives under /tmp or /home on Linux, which the
    // timer's checks refuse).
    let pump = json!({"name": "Pump", "route": "outlet",
        "outlet": {"id": "shellyplugusg4-001122334455"}});
    let rig = Rig::new(vec![pump.clone()]);
    let mut config = rig.config();
    config.timer_checks = true;
    let records = config.records.clone();
    // Start-up, no pass yet: the notice.
    let holds = Arc::new(Holds::open_for_test(config.clone()));
    assert_eq!(holds.public()["watchdog_warning"], WATCHDOG_TIMER_ABSENT);
    // One pass of what the timer runs: no notice at the next look.
    assert_eq!(
        watchdog_main(&[records.clone().into_os_string(), "--once".into()]),
        0
    );
    assert!(heartbeat_fresh(&records));
    holds.note_timer();
    assert!(holds.public()["watchdog_warning"].is_null());
    // A stale heartbeat, or one from before a restart: the notice again.
    let beat = |at: u64| {
        std::fs::write(records.join(HEARTBEAT), json!({"boot_ms": at}).to_string()).unwrap();
    };
    beat(sys::boot_ms().saturating_sub(HEARTBEAT_FRESH_MS + 5_000));
    holds.note_timer();
    assert_eq!(holds.public()["watchdog_warning"], WATCHDOG_TIMER_ABSENT);
    beat(sys::boot_ms() + 3_600_000);
    holds.note_timer();
    assert_eq!(holds.public()["watchdog_warning"], WATCHDOG_TIMER_ABSENT);
    // Before a hold is applied it looks again (this instance has no clock;
    // the outlet's apply then fails here, with no capture LAN).
    beat(sys::boot_ms());
    holds.test("Pump").unwrap();
    wait_for("the test", || holds.public()["test"]["state"] == "done");
    assert!(holds.public()["watchdog_warning"].is_null());
    // A start-up that finds a recent pass: no notice.
    assert!(Holds::open_for_test(config.clone()).public()["watchdog_warning"].is_null());
    // Only while a hold of this host needs the watchdog: an `ask` hold has
    // nothing to release.
    let ask = Rig::new(vec![
        json!({"name":"Fridge","route":"ask","line":"Fridge off?"}),
    ]);
    let mut config = ask.config();
    config.timer_checks = true;
    assert!(Holds::open_for_test(config).public()["watchdog_warning"].is_null());
    // Control: a helper as the watchdog never gives this notice.
    let helper = Rig::new(vec![]);
    std::fs::write(
        &helper.settings,
        serde_json::to_vec(&json!({"watchdog": "helper", "holds": [pump]})).unwrap(),
    )
    .unwrap();
    let mut config = helper.config();
    config.timer_checks = true;
    assert!(Holds::open_for_test(config).public()["watchdog_warning"].is_null());
}

/// The root's ruling on the review of lane linux: on a Linux host a
/// `command` hold runs a program only from the holds folder, by its real
/// path, and only one the host's own user cannot change. Refused: a program
/// in the host's state folder; a link from outside into the holds folder; a
/// `..` out of it; a system program; the folder's own program when the
/// folder, or the file, is writable by this user. The sentence names the
/// folder, never the argument. Control: a read-only program in a read-only
/// folder is accepted; as root, the deploy's form (another owner, 0755) too.
#[cfg(target_os = "linux")]
#[test]
fn a_command_hold_runs_only_a_program_from_the_holds_folder_the_host_cannot_change() {
    use std::os::unix::fs::{PermissionsExt, symlink};
    let mode = |p: &Path, m: u32| {
        std::fs::set_permissions(p, std::fs::Permissions::from_mode(m)).unwrap();
    };
    let base = tempfile::tempdir().unwrap();
    let programs = base.path().join("holds");
    let state = base.path().join("state");
    std::fs::create_dir_all(&programs).unwrap();
    std::fs::create_dir_all(&state).unwrap();
    let ours = programs.join("heating");
    let in_state = state.join("heating");
    for p in [&ours, &in_state] {
        std::fs::write(p, "#!/bin/sh\n").unwrap();
        mode(p, 0o555);
    }
    let link = state.join("heating-link");
    symlink(&ours, &link).unwrap();
    let dotdot = programs.join("../state/heating");
    let file = |program: &Path| -> HoldFile {
        serde_json::from_value(json!({"holds": [{
            "name": "Heating", "route": "command", "on": "host",
            "hold": [ours, "hold"], "release": [program, "release", "SECRET"]}]}))
        .unwrap()
    };
    let refused = |program: &Path, why: &str| {
        let e = match file(program).check_programs(&programs) {
            Ok(()) => panic!("{why}: accepted"),
            Err(e) => format!("{e:#}"),
        };
        // (`hold` too names the folder's own program: refused first when
        // that is the one at fault.)
        assert!(e.contains("runs a program from outside"), "{why}: {e}");
        assert!(e.contains(&programs.display().to_string()), "{why}: {e}");
        assert!(!e.contains("SECRET"), "{why}: {e}");
    };
    // A holds folder this user can write: even its own program is refused.
    mode(&programs, 0o755);
    refused(&ours, "a writable holds folder");
    // Control first: the folder and the program read-only to this user.
    mode(&programs, 0o555);
    file(&ours).check_programs(&programs).unwrap();
    refused(&in_state, "the state folder");
    refused(&link, "a link from outside into the holds folder");
    refused(&dotdot, "a `..` out of the holds folder");
    refused(Path::new("/bin/sh"), "a system program");
    // The program file writable by this user.
    mode(&ours, 0o755);
    refused(&ours, "a writable program");
    mode(&ours, 0o555);
    // The host loading such a file: the sentence, and no hold.
    let rig = Rig::new(vec![
        json!({"name": "Heating", "route": "command", "on": "host",
        "hold": [ours, "hold"], "release": [in_state, "release"]}),
    ]);
    let mut config = rig.config();
    config.timer_checks = true;
    config.programs = programs.clone();
    let p = Holds::open_for_test(config).public();
    let error = p["error"].as_str().unwrap_or_default().to_owned();
    assert!(error.contains("runs a program from outside"), "{p}");
    assert!(p["entries"].as_array().unwrap().is_empty(), "{p}");
    // As root: the deploy's form (owned by another user, 0755) is accepted
    // and the same with world write refused.
    if sys::user_and_groups().0 == 0 {
        let deployed = base.path().join("deployed");
        std::fs::create_dir_all(&deployed).unwrap();
        let program = deployed.join("heating");
        std::fs::write(&program, "#!/bin/sh\n").unwrap();
        for p in [&deployed, &program] {
            std::os::unix::fs::chown(p, Some(65534), Some(65534)).unwrap();
            mode(p, 0o755);
        }
        let deployed_file: HoldFile = serde_json::from_value(json!({"holds": [{
            "name": "Heating", "route": "command", "on": "host",
            "hold": [program, "hold"], "release": [program, "release"]}]}))
        .unwrap();
        deployed_file.check_programs(&deployed).unwrap();
        mode(&deployed, 0o757);
        assert!(deployed_file.check_programs(&deployed).is_err());
        mode(&deployed, 0o755);
    }
    // Leave the folders removable.
    mode(&programs, 0o755);
}

/// Acceptance lane: "Fan: you can put it back now" stood through the next
/// capture, which held Fan again. Applying a hold again clears its
/// reminder; releasing it raises one again. Failed first: the reminder was
/// still in the state while the hold was held.
#[test]
fn a_reminder_to_put_a_hold_back_goes_when_it_is_applied_again() {
    let rig = rig_with(|_| vec![json!({"name":"Fan","route":"ask","line":"Fan off?"})]);
    let holds = rig.holds();
    holds.set_next(vec!["Fan".into()], false);
    let mut log = journal(&rig, "j1");
    assert!(holds.begin(None, &mut log).unwrap().refused.is_none());
    holds.end(&mut log).unwrap();
    assert_eq!(holds.public()["reminders"], json!(["Fan"]));
    // The next capture holds Fan again (ticked, reminder not dismissed).
    holds.set_next(vec!["Fan".into()], false);
    let mut log = journal(&rig, "j2");
    let begun = holds.begin(None, &mut log).unwrap();
    assert_eq!(begun.names, vec!["Fan".to_owned()]);
    assert!(
        holds.public()["reminders"].as_array().unwrap().is_empty(),
        "no 'put it back' while it is held: {}",
        holds.public()["reminders"]
    );
    holds.end(&mut log).unwrap();
    assert_eq!(
        holds.public()["reminders"],
        json!(["Fan"]),
        "and again at its release"
    );
    // A hold kept standing for a calibration clears it too.
    holds.set_next(vec!["Fan".into()], false);
    holds.stand(&[]).unwrap();
    wait_for("Fan standing", || standing(&holds, "Fan").is_some());
    assert!(holds.public()["reminders"].as_array().unwrap().is_empty());
}

/// Final review: a by-hand hold that is not applied (its box not ticked,
/// so the start fails it) has not been put in its quiet state again, so
/// its reminder to put it back stays; for a capture and for a standing
/// hold. Failed first: the reminder went before the hold was applied.
#[test]
fn a_reminder_stays_when_the_hold_is_not_applied_again() {
    let rig = rig_with(|_| vec![json!({"name":"Fan","route":"ask","line":"Fan off?"})]);
    let holds = rig.holds();
    holds.set_next(vec!["Fan".into()], false);
    let mut log = journal(&rig, "j1");
    assert!(holds.begin(None, &mut log).unwrap().refused.is_none());
    holds.end(&mut log).unwrap();
    assert_eq!(holds.public()["reminders"], json!(["Fan"]));
    // The next start without the tick: Fan fails (on_fail stop), nothing
    // is applied, and the reminder stands.
    holds.set_next(Vec::new(), false);
    let mut log = journal(&rig, "j2");
    assert!(holds.begin(None, &mut log).unwrap().refused.is_some());
    holds.end(&mut log).unwrap();
    assert_eq!(holds.public()["reminders"], json!(["Fan"]), "after a start");
    // Kept standing without the tick: not applied either.
    holds.set_next(Vec::new(), false);
    holds.stand(&[]).unwrap();
    wait_for("Fan's standing attempt", || {
        standing(&holds, "Fan").is_some()
    });
    assert_eq!(holds.public()["reminders"], json!(["Fan"]), "after a stand");
}

/// Final review (root's question): a hold a capture applied and that then
/// leaves the hold list while the capture runs (switched off, its settings
/// file rewritten without it, or the file made unreadable) is still released
/// at the capture's end and at its cancel: the host releases from its own
/// record of what it applied, never from the list as it reads now.
#[test]
fn a_hold_taken_off_the_list_mid_capture_is_still_released() {
    for (change, cancel) in [
        ("disabled", false),
        ("disabled", true),
        ("rewritten", false),
        ("rewritten", true),
        ("unreadable", false),
        ("unreadable", true),
    ] {
        let rig = rig_with(|d| {
            vec![command_entry(
                "Heating",
                &d.join("heating"),
                json!({"settle_s": 1}),
            )]
        });
        let holds = rig.holds();
        let (w, ready) = camera(&holds);
        start(
            &w,
            &ready,
            &rig.dir.path().join("runs"),
            if cancel { 400 } else { 12 },
        );
        wait_for("held", || rig.read("heating") == "held");
        match change {
            "disabled" => holds.set_enabled("Heating", false).unwrap(),
            "rewritten" => std::fs::write(
                &rig.settings,
                serde_json::to_vec(&json!({"watchdog":"timer","holds":[]})).unwrap(),
            )
            .unwrap(),
            _ => std::fs::write(&rig.settings, b"{ not json").unwrap(),
        }
        // The host reads the list again (its tick, or the state).
        let _ = holds.public();
        thread::sleep(Duration::from_millis(400));
        assert_eq!(
            rig.read("heating"),
            "held",
            "{change}: still held mid-capture"
        );
        if cancel {
            w.request_stop();
        }
        let s = ended(&w);
        wait_for(&format!("{change} cancel={cancel}: the release"), || {
            rig.read("heating") == "released"
        });
        assert!(
            !has_records(&rig.dir.path().join("records")),
            "{change}: no record left"
        );
        let ev = events(&s);
        assert_eq!(named(&ev, "hold_released").len(), 1, "{change}");
    }
}

/// Final review: a hold kept standing (the calibration's, "Measure this
/// hold"'s) whose settings file is rewritten without it is still released
/// by Release now / the measure's end.
#[test]
fn a_standing_hold_taken_off_the_list_is_still_released() {
    let rig = rig_with(|d| vec![command_entry("Heating", &d.join("heating"), json!({}))]);
    let holds = rig.holds();
    holds.stand(&["Heating".to_owned()]).unwrap();
    wait_for("standing", || {
        rig.read("heating") == "held" && standing(&holds, "Heating").is_some()
    });
    std::fs::write(
        &rig.settings,
        serde_json::to_vec(&json!({"watchdog":"timer","holds":[]})).unwrap(),
    )
    .unwrap();
    let _ = holds.public();
    holds.release_standing().unwrap();
    wait_for("the release", || rig.read("heating") == "released");
    wait_for("no record", || {
        !has_records(&rig.dir.path().join("records"))
    });
}

/// A desktop that answers the host's requests for `name` while `alive`: it
/// calls in, applies holds asked of it (answers "held"), releases what it
/// holds ("released"), and answers a release of what it does not hold as a
/// desktop whose record is gone does ("released", detail "watchdog").
/// Stands in for the desktop agent.
fn fake_desktop(
    holds: &Arc<Holds>,
    id: &'static str,
    name: &'static str,
    alive: Arc<std::sync::atomic::AtomicBool>,
) -> thread::JoinHandle<()> {
    fake_desktop_restoring(holds, id, name, alive, "released")
}
/// [`fake_desktop`], answering `restore` with `restore` (`release_run`: a
/// hold with no `check`, eighth reading).
fn fake_desktop_restoring(
    holds: &Arc<Holds>,
    id: &'static str,
    name: &'static str,
    alive: Arc<std::sync::atomic::AtomicBool>,
    restore: &'static str,
) -> thread::JoinHandle<()> {
    let h = holds.clone();
    thread::spawn(move || {
        let mut holding = false;
        while alive.load(std::sync::atomic::Ordering::SeqCst) {
            let _ = h.desktop_seen(id, vec![name.into()]);
            for r in h.public()["desktop_requests"]
                .as_array()
                .cloned()
                .unwrap_or_default()
            {
                if r["desktop"] == id {
                    let (outcome, detail) =
                        if r["action"] == "hold" || r["action"] == "hold_unchecked" {
                            holding = true;
                            ("held", None)
                        } else if r["action"] == "confirm" || r["action"] == "alive" {
                            (if holding { "held" } else { "released" }, None)
                        } else if r["action"] == "restore" || r["action"] == "restore_idle" {
                            // Runs its release program whatever it holds.
                            holding = false;
                            (restore, None)
                        } else if std::mem::take(&mut holding) {
                            ("released", None)
                        } else {
                            ("released", Some("watchdog".to_owned()))
                        };
                    let _ = h.desktop_reply(id, r["id"].as_u64().unwrap(), outcome, detail);
                }
            }
            thread::sleep(Duration::from_millis(20));
        }
    })
}

/// Lane hold-state (the rig's case d3): the desktop that held a hold is
/// killed; its own watchdog puts the appliance back. The host cannot see
/// that. It must stop calling the hold held ("desktop lost: state
/// unknown"), not turn a release it cannot ask for into a failed release
/// and an alert nobody can clear, and clear what it says once a desktop
/// that runs the hold reports, or the owner dismisses it. Failed first on
/// e74f4a401: the hold stayed "held", and its release became the alert
/// "could not be released" that only a host restart removed.
#[test]
fn a_desktop_hold_whose_desktop_died_is_not_shown_held_and_its_notice_clears() {
    use std::sync::atomic::{AtomicBool, Ordering};
    for clear_by in ["desktop returns", "dismissed"] {
        let rig = rig_with(|_| {
            vec![json!({"name":"Heating","route":"command","on":"desktop","max_minutes":30})]
        });
        let mut config = rig.config();
        config.desktop_fresh = Duration::from_millis(300);
        let holds = Holds::start(config);
        let alive = Arc::new(AtomicBool::new(true));
        let d1 = fake_desktop(&holds, "desktop-one", "Heating", alive.clone());
        let state = |h: &Holds| -> Option<Value> {
            h.public()["active"]
                .as_array()
                .unwrap()
                .iter()
                .find(|a| a["name"] == "Heating")
                .cloned()
        };
        wait_for("the desktop", || holds.desktop_connected("Heating"));
        holds.stand(&["Heating".into()]).unwrap();
        wait_for("held", || {
            state(&holds).is_some_and(|a| a["state"] == "held")
        });
        // The desktop is killed.
        alive.store(false, Ordering::SeqCst);
        d1.join().unwrap();
        wait_for("the desktop lost", || !holds.desktop_connected("Heating"));
        thread::sleep(Duration::from_millis(400));
        let a = state(&holds).unwrap();
        assert_ne!(a["state"], "held", "{clear_by}: {a}");
        assert_eq!(a["state"], "unknown", "{a}");
        // Leaving Capture: a release it cannot ask for is not a failed one.
        holds.release_standing().unwrap();
        wait_for("the release", || {
            state(&holds).is_none_or(|a| a["state"] != "releasing")
        });
        thread::sleep(Duration::from_millis(300));
        let p = holds.public();
        let alerts = p["alerts"].as_array().unwrap();
        assert_eq!(alerts.len(), 1, "{p}");
        let message = alerts[0]["message"].as_str().unwrap();
        assert!(message.contains("state is unknown"), "{message}");
        assert!(!message.contains("could not be released"), "{message}");
        // Review of hold-state: nor is it shown released.
        assert!(
            state(&holds).is_none_or(|a| a["state"] == "unknown"),
            "{}",
            holds.public()
        );
        assert!(
            state(&holds).is_none_or(|a| a["state"] != "failing"),
            "{}",
            holds.public()
        );
        match clear_by {
            "desktop returns" => {
                // Review of hold-state: another desktop that defines the
                // hold (a second PC, or a new instance beside a hung one)
                // never held it, so its "released" proves nothing: the
                // notice stays and the hold is not called released.
                let other = Arc::new(AtomicBool::new(true));
                let d2 = fake_desktop(&holds, "desktop-two", "Heating", other.clone());
                wait_for("the other desktop", || holds.desktop_connected("Heating"));
                thread::sleep(Duration::from_millis(600));
                assert_eq!(
                    holds.public()["alerts"].as_array().unwrap().len(),
                    1,
                    "{}",
                    holds.public()
                );
                assert!(
                    state(&holds).is_none_or(|a| a["released_at_unix_ms"].is_null()),
                    "{}",
                    holds.public()
                );
                // The desktop that applied it calls again and reports it
                // released (its watchdog put it back): the notice clears.
                let alive = Arc::new(AtomicBool::new(true));
                let d1 = fake_desktop(&holds, "desktop-one", "Heating", alive.clone());
                wait_for("the notice cleared", || {
                    holds.public()["alerts"].as_array().unwrap().is_empty()
                });
                let a = state(&holds);
                assert!(a.as_ref().is_none_or(|a| a["state"] == "released"), "{a:?}");
                alive.store(false, Ordering::SeqCst);
                other.store(false, Ordering::SeqCst);
                d1.join().unwrap();
                d2.join().unwrap();
            }
            _ => {
                holds.dismiss("Heating");
                assert!(holds.public()["alerts"].as_array().unwrap().is_empty());
            }
        }
    }
}

/// Lane hold-state, the neighbours of d3: the desktop killed during a
/// capture (or its settle wait, the same applied hold): the stack is marked
/// from the shot after, the hold reads unknown, the capture's end records
/// `desktop_lost` instead of a failed release, and the run is not called
/// shot held. Control: with the desktop alive the end releases it.
#[test]
fn a_desktop_killed_during_a_capture_ends_its_hold_as_desktop_lost() {
    use std::sync::atomic::{AtomicBool, Ordering};
    for kill in [false, true] {
        let rig = rig_with(|_| {
            vec![json!({"name":"Heating","route":"command","on":"desktop","on_fail":"continue"})]
        });
        let mut config = rig.config();
        config.desktop_fresh = Duration::from_millis(300);
        let holds = Holds::start(config);
        let alive = Arc::new(AtomicBool::new(true));
        let mut d1 = Some(fake_desktop(
            &holds,
            "desktop-one",
            "Heating",
            alive.clone(),
        ));
        wait_for("the desktop", || holds.desktop_connected("Heating"));
        let mut log = journal(&rig, "j");
        let begun = holds.begin(None, &mut log).unwrap();
        assert_eq!(begun.names, vec!["Heating".to_owned()]);
        holds.settled(&mut log).unwrap();
        if kill {
            alive.store(false, Ordering::SeqCst);
            d1.take().unwrap().join().unwrap();
            wait_for("unknown", || {
                holds.public()["active"][0]["state"] == "unknown"
            });
            holds.journal_marks(3, &mut log).unwrap();
        }
        holds.end(&mut log).unwrap();
        let text = journal_text(&log);
        if kill {
            assert!(text.contains("\"reason\":\"desktop_lost\""), "{text}");
            assert!(text.contains("\"ended\":\"desktop_lost\""), "{text}");
            assert!(!text.contains("hold_release_failed"), "{text}");
            assert!(text.contains("\"held\":false"), "{text}");
            assert_eq!(holds.public()["alerts"][0]["unknown"], true);
        } else {
            assert!(text.contains("\"ended\":\"capture_end\""), "{text}");
            assert!(text.contains("\"held\":true"), "{text}");
            assert!(holds.public()["alerts"].as_array().unwrap().is_empty());
            alive.store(false, Ordering::SeqCst);
            d1.take().unwrap().join().unwrap();
        }
    }
}

/// Third reading of hold-state (after the review's fix): once a desktop
/// hold has ended `desktop_lost` and its notice is dismissed, nothing asks
/// that desktop any more, but the host kept listing the hold as `unknown`
/// for it, which a desktop that comes back takes as wanted and keeps
/// applied until its own record deadline (the cap plus four minutes).
/// Dismissed, it is listed so that the desktop lets it go. Failed first on
/// impl/review-day2 9a237d621: still `unknown` for desktop-one.
#[test]
fn a_dismissed_unknown_hold_is_not_listed_as_wanted_by_its_desktop() {
    use std::sync::atomic::{AtomicBool, Ordering};
    let rig = rig_with(|_| {
        vec![json!({"name":"Heating","route":"command","on":"desktop","max_minutes":30})]
    });
    let mut config = rig.config();
    config.desktop_fresh = Duration::from_millis(300);
    let holds = Holds::start(config);
    let alive = Arc::new(AtomicBool::new(true));
    let d1 = fake_desktop(&holds, "desktop-one", "Heating", alive.clone());
    wait_for("the desktop", || holds.desktop_connected("Heating"));
    holds.stand(&["Heating".into()]).unwrap();
    wait_for("held", || {
        standing(&holds, "Heating").is_some_and(|a| a["state"] == "held")
    });
    alive.store(false, Ordering::SeqCst);
    d1.join().unwrap();
    wait_for("unknown", || {
        standing(&holds, "Heating").is_some_and(|a| a["state"] == "unknown")
    });
    holds.release_standing().unwrap();
    wait_for("the notice", || {
        holds.public()["alerts"].as_array().unwrap().len() == 1
    });
    // Control: before the dismiss the desktop would rightly keep it (the
    // host still asks it when it comes back).
    assert_eq!(standing(&holds, "Heating").unwrap()["state"], "unknown");
    holds.dismiss("Heating");
    assert!(holds.public()["alerts"].as_array().unwrap().is_empty());
    let wanted = holds.public()["active"]
        .as_array()
        .unwrap()
        .iter()
        .any(|a| {
            a["name"] == "Heating"
                && a["desktop"] == "desktop-one"
                && matches!(a["state"].as_str(), Some("held" | "releasing" | "unknown"))
        });
    assert!(!wanted, "{}", holds.public());
}

/// Rig re-test of hold-state: a standing desktop hold, its desktop killed,
/// a relaunched desktop running. The owner must be able to clear it from a
/// desktop: Release now (a connected desktop that runs the hold runs its
/// release program; then it reads released, ended by hand) or Dismiss
/// (nothing run; it reads dismissed, not held, not released). Failed first
/// on 696f7c774: `dismiss` left it `unknown` (it only cleared reminders and
/// notices), and there was no release.
#[test]
fn a_lost_standing_hold_is_released_or_dismissed_from_a_desktop() {
    use std::sync::atomic::{AtomicBool, Ordering};
    for action in ["dismiss", "release now"] {
        let rig = rig_with(|_| {
            vec![json!({"name":"Heating","route":"command","on":"desktop","max_minutes":30})]
        });
        let mut config = rig.config();
        config.desktop_fresh = Duration::from_millis(300);
        let holds = Holds::start(config);
        let alive = Arc::new(AtomicBool::new(true));
        let d1 = fake_desktop(&holds, "desktop-one", "Heating", alive.clone());
        wait_for("the desktop", || holds.desktop_connected("Heating"));
        holds.stand(&["Heating".into()]).unwrap();
        wait_for("held", || {
            standing(&holds, "Heating").is_some_and(|a| a["state"] == "held")
        });
        alive.store(false, Ordering::SeqCst);
        d1.join().unwrap();
        wait_for("unknown", || {
            standing(&holds, "Heating").is_some_and(|a| a["state"] == "unknown")
        });
        // With no desktop that runs it, Release now is refused (nothing can
        // run its release).
        assert!(holds.release_lost("Heating").is_err());
        // The desktop is relaunched (a new id).
        let alive2 = Arc::new(AtomicBool::new(true));
        let d2 = fake_desktop(&holds, "desktop-two", "Heating", alive2.clone());
        wait_for("the relaunched desktop", || {
            holds.desktop_connected("Heating")
        });
        if action == "dismiss" {
            holds.dismiss("Heating");
            let a = standing(&holds, "Heating").unwrap();
            assert_eq!(a["state"], "dismissed", "{a}");
            assert_eq!(a["ended"], "desktop_lost", "{a}");
        } else {
            holds.release_lost("Heating").unwrap();
            wait_for("released", || {
                standing(&holds, "Heating").is_some_and(|a| a["state"] == "released")
            });
            let a = standing(&holds, "Heating").unwrap();
            assert_eq!(a["ended"], "by_hand", "{a}");
            assert!(a["released_at_unix_ms"].is_u64(), "{a}");
        }
        assert!(holds.public()["alerts"].as_array().unwrap().is_empty());
        // Nothing is left for the desktops to keep: a stand applies again.
        holds.stand(&["Heating".into()]).unwrap();
        wait_for("held again", || {
            standing(&holds, "Heating").is_some_and(|a| a["state"] == "held")
        });
        holds.release_standing().unwrap();
        alive2.store(false, Ordering::SeqCst);
        d2.join().unwrap();
    }
}

/// Fifth reading: a desktop that answers the host's requests as `id`,
/// releasing with `answer`'s detail (`None`: put back in order).
fn answering_desktop(
    holds: &Arc<Holds>,
    id: &'static str,
    detail: Option<&'static str>,
    alive: Arc<std::sync::atomic::AtomicBool>,
) -> thread::JoinHandle<()> {
    let h = holds.clone();
    thread::spawn(move || {
        while alive.load(std::sync::atomic::Ordering::SeqCst) {
            let _ = h.desktop_seen(id, vec!["Heating".into()]);
            for r in h.public()["desktop_requests"]
                .as_array()
                .cloned()
                .unwrap_or_default()
            {
                if r["desktop"] == id {
                    let outcome = if r["action"] == "hold" {
                        "held"
                    } else {
                        "released"
                    };
                    let _ = h.desktop_reply(
                        id,
                        r["id"].as_u64().unwrap(),
                        outcome,
                        detail.map(str::to_owned),
                    );
                }
            }
            thread::sleep(Duration::from_millis(20));
        }
    })
}

fn heating_notices(holds: &Holds) -> Vec<String> {
    holds.public()["alerts"]
        .as_array()
        .unwrap()
        .iter()
        .filter(|a| a["name"] == "Heating")
        .map(|a| a["message"].as_str().unwrap_or_default().to_owned())
        .collect()
}

/// Fifth reading of hold-state: a hold applied over an unsettled one (its
/// desktop lost, its notice dismissed) tells the owner at its end that the
/// appliance may not be as it was: each release puts back what its own
/// hold found. The notice clears when the earlier desktop reports it put
/// the appliance back in order; it stays, reworded, when that desktop
/// reports it was put back at a time it cannot place (its watchdog); it
/// goes when dismissed, and the next hold tells nothing. Control: with no
/// unsettled hold, no notice.
#[test]
fn a_hold_over_an_unsettled_one_tells_the_owner_at_its_end() {
    use std::sync::atomic::{AtomicBool, Ordering};
    for case in ["control", "in order", "watchdog"] {
        let rig = rig_with(|_| {
            vec![json!({"name":"Heating","route":"command","on":"desktop","max_minutes":30})]
        });
        let mut config = rig.config();
        config.desktop_fresh = Duration::from_millis(300);
        let holds = Holds::start(config);
        let alive = Arc::new(AtomicBool::new(true));
        let mut d1 = Some(fake_desktop(
            &holds,
            "desktop-one",
            "Heating",
            alive.clone(),
        ));
        wait_for("the desktop", || holds.desktop_connected("Heating"));
        holds.stand(&["Heating".into()]).unwrap();
        wait_for("held", || {
            standing(&holds, "Heating").is_some_and(|a| a["state"] == "held")
        });
        if case == "control" {
            holds.release_standing().unwrap();
            wait_for("released", || {
                standing(&holds, "Heating").is_some_and(|a| a["state"] == "released")
            });
        } else {
            // Desktop one is lost with the hold on; its notice dismissed.
            alive.store(false, Ordering::SeqCst);
            d1.take().unwrap().join().unwrap();
            wait_for("unknown", || {
                standing(&holds, "Heating").is_some_and(|a| a["state"] == "unknown")
            });
            holds.dismiss("Heating");
            assert!(heating_notices(&holds).is_empty());
        }
        // Desktop two applies it again, and releases it.
        let alive2 = Arc::new(AtomicBool::new(true));
        // No `check`: running its release again cannot settle it.
        let d2 = fake_desktop_restoring(
            &holds,
            "desktop-two",
            "Heating",
            alive2.clone(),
            "release_run",
        );
        if case == "control" {
            alive.store(false, Ordering::SeqCst);
            d1.take().unwrap().join().unwrap();
        }
        thread::sleep(Duration::from_millis(400));
        let stand_and_release = || {
            holds.stand(&["Heating".into()]).unwrap();
            wait_for("held again", || {
                standing(&holds, "Heating").is_some_and(|a| a["state"] == "held")
            });
            holds.release_standing().unwrap();
            wait_for("released again", || {
                standing(&holds, "Heating").is_some_and(|a| a["state"] == "released")
            });
            thread::sleep(Duration::from_millis(600));
        };
        stand_and_release();
        let told = |words: &str| heating_notices(&holds).iter().any(|m| m.contains(words));
        if case == "control" {
            assert!(
                heating_notices(&holds).is_empty(),
                "{:?}",
                heating_notices(&holds)
            );
        } else {
            assert!(
                told("may now be as that earlier hold left it"),
                "{case}: {:?}",
                heating_notices(&holds)
            );
            // Desktop one comes back under its id.
            let alive1 = Arc::new(AtomicBool::new(true));
            let detail = if case == "in order" {
                None
            } else {
                Some("watchdog")
            };
            let back = answering_desktop(&holds, "desktop-one", detail, alive1.clone());
            if case == "in order" {
                wait_for("the notice cleared", || heating_notices(&holds).is_empty());
            } else {
                wait_for("the notice reworded", || told("may not be as it was"));
                thread::sleep(Duration::from_millis(600));
                assert!(
                    told("may not be as it was"),
                    "{:?}",
                    heating_notices(&holds)
                );
                holds.dismiss("Heating");
                assert!(heating_notices(&holds).is_empty());
                // Settled: the next hold tells nothing.
                stand_and_release();
                assert!(
                    heating_notices(&holds).is_empty(),
                    "{:?}",
                    heating_notices(&holds)
                );
            }
            alive1.store(false, Ordering::SeqCst);
            back.join().unwrap();
        }
        alive2.store(false, Ordering::SeqCst);
        d2.join().unwrap();
    }
}

/// Fifth reading of hold-state: a desktop hold applied when this host
/// stopped is still known when it starts again (`holds-desktop.json`): it
/// reads unknown, and a hold applied over it tells the owner at its end,
/// also when the state folder did not exist yet (MEASURED in the process
/// run "restart-kill": the file was never written). Control: a hold
/// released before the stop leaves nothing.
#[test]
fn a_restarted_host_still_knows_a_desktop_hold_it_had_applied() {
    use std::sync::atomic::{AtomicBool, Ordering};
    for held_at_stop in [false, true] {
        let rig = rig_with(|_| {
            vec![json!({"name":"Heating","route":"command","on":"desktop","max_minutes":30})]
        });
        let mut config = rig.config();
        config.desktop_fresh = Duration::from_millis(300);
        // A state folder not made yet (as a host with only desktop holds).
        config.state = rig.dir.path().join("state").join("holds-state.json");
        let holds = Holds::start(config);
        let alive = Arc::new(AtomicBool::new(true));
        let d1 = fake_desktop(&holds, "desktop-one", "Heating", alive.clone());
        wait_for("the desktop", || holds.desktop_connected("Heating"));
        holds.stand(&["Heating".into()]).unwrap();
        wait_for("held", || {
            standing(&holds, "Heating").is_some_and(|a| a["state"] == "held")
        });
        if !held_at_stop {
            holds.release_standing().unwrap();
            wait_for("released", || {
                standing(&holds, "Heating").is_some_and(|a| a["state"] == "released")
            });
        }
        thread::sleep(Duration::from_millis(600));
        alive.store(false, Ordering::SeqCst);
        d1.join().unwrap();
        // The host stops (no release asked) and starts again.
        drop(holds);
        thread::sleep(Duration::from_millis(400));
        let mut config = rig.config();
        config.desktop_fresh = Duration::from_millis(300);
        // A state folder not made yet (as a host with only desktop holds).
        config.state = rig.dir.path().join("state").join("holds-state.json");
        let holds = Holds::start(config);
        let unknown = heating_notices(&holds);
        assert_eq!(unknown.len(), usize::from(held_at_stop), "{unknown:?}");
        if held_at_stop {
            // A capture's hold refused before anything ran (no desktop that
            // runs it is connected yet) is not one applied over the earlier
            // hold (MEASURED in the process run "restart-kill": a refused
            // hold was told it had been applied over it).
            let plan = Plan {
                start: 500,
                end: 501,
                ..Plan::default()
            };
            let mut log = Journal::create(
                &rig.dir.path().join("j"),
                &plan,
                &plan.positions().unwrap(),
                "plan",
                json!({}),
                json!({}),
            )
            .unwrap();
            let _ = holds.begin(None, &mut log).unwrap();
            holds.end(&mut log).unwrap();
            thread::sleep(Duration::from_millis(600));
            assert!(
                !heating_notices(&holds)
                    .iter()
                    .any(|m| m.contains("may now be as that earlier hold left it")),
                "{:?}",
                heating_notices(&holds)
            );
            holds.dismiss("Heating");
        }
        let alive2 = Arc::new(AtomicBool::new(true));
        // No `check`: running its release again cannot settle it.
        let d2 = fake_desktop_restoring(
            &holds,
            "desktop-two",
            "Heating",
            alive2.clone(),
            "release_run",
        );
        wait_for("desktop two", || holds.desktop_connected("Heating"));
        holds.stand(&["Heating".into()]).unwrap();
        wait_for("held again", || {
            standing(&holds, "Heating").is_some_and(|a| a["state"] == "held")
        });
        holds.release_standing().unwrap();
        wait_for("released again", || {
            standing(&holds, "Heating").is_some_and(|a| a["state"] == "released")
        });
        thread::sleep(Duration::from_millis(600));
        let told = heating_notices(&holds)
            .iter()
            .any(|m| m.contains("may now be as that earlier hold left it"));
        assert_eq!(told, held_at_stop, "{:?}", heating_notices(&holds));
        alive2.store(false, Ordering::SeqCst);
        d2.join().unwrap();
    }
}

/// Review of hold-state (fourth reading): "Release now" through a desktop
/// reads released only when that desktop's `check` reads the appliance
/// released after its release program ran; without a check it reads
/// `release_run` (the program exited 0, which says nothing of the
/// appliance: a script that does nothing without a token would pass).
#[test]
fn release_now_reads_released_only_when_a_check_confirms_it() {
    use super::desktop::{Agent, AgentConfig, DesktopCommand, DesktopFile};
    use std::sync::atomic::{AtomicBool, Ordering};
    for checked in [false, true] {
        let rig = rig_with(|_| {
            vec![json!({"name":"Heating","route":"command","on":"desktop","max_minutes":30})]
        });
        let mut config = rig.config();
        config.desktop_fresh = Duration::from_millis(300);
        let holds = Holds::start(config);
        let alive = Arc::new(AtomicBool::new(true));
        let d1 = fake_desktop(&holds, "desktop-one", "Heating", alive.clone());
        wait_for("the desktop", || holds.desktop_connected("Heating"));
        holds.stand(&["Heating".into()]).unwrap();
        wait_for("held", || {
            standing(&holds, "Heating").is_some_and(|a| a["state"] == "held")
        });
        alive.store(false, Ordering::SeqCst);
        d1.join().unwrap();
        wait_for("unknown", || {
            standing(&holds, "Heating").is_some_and(|a| a["state"] == "unknown")
        });
        // Desktop two: a real agent, asked to run its release program.
        let desk = rig.dir.path().join("desktop");
        std::fs::create_dir_all(&desk).unwrap();
        let st = desk.join("heating");
        std::fs::write(&st, "held").unwrap();
        let fx = fixture();
        let arg = |what: &str| vec![fx.clone(), what.into(), st.to_string_lossy().into()];
        let file = DesktopFile {
            watchdog: Some(WatchdogMode::Timer),
            holds: vec![DesktopCommand {
                name: "Heating".into(),
                hold: arg("hold"),
                release: arg("release"),
                check: if checked { arg("check") } else { vec![] },
                timeout_s: 10,
            }],
        };
        std::fs::write(desk.join("holds.json"), serde_json::to_vec(&file).unwrap()).unwrap();
        let mut ac = AgentConfig::in_folder(&desk);
        ac.heartbeat = Duration::from_millis(100);
        let agent = Arc::new(Agent::start(ac, desktop_poster(&holds)));
        let stop = Arc::new(AtomicBool::new(false));
        let feeder = {
            let (h, a, stop) = (holds.clone(), agent.clone(), stop.clone());
            thread::spawn(move || {
                while !stop.load(Ordering::Relaxed) {
                    let state = json!({"capabilities":{"holds":true},"holds":h.public()});
                    a.observe(&state, "", "");
                    thread::sleep(Duration::from_millis(30));
                }
            })
        };
        wait_for("desktop two", || holds.desktop_connected("Heating"));
        holds.release_lost("Heating").unwrap();
        wait_for("an answer", || {
            standing(&holds, "Heating").is_some_and(|a| a["state"] != "unknown")
        });
        let a = standing(&holds, "Heating").unwrap();
        let want = if checked { "released" } else { "release_run" };
        assert_eq!(a["state"], want, "checked {checked}: {a}");
        assert_eq!(a["ended"], "by_hand", "{a}");
        assert_eq!(std::fs::read_to_string(&st).unwrap(), "released");
        assert!(holds.public()["alerts"].as_array().unwrap().is_empty());
        stop.store(true, Ordering::Relaxed);
        feeder.join().unwrap();
    }
}

/// Rig re-test, the neighbour: Dismiss while a capture that uses the hold
/// is running does not strip the capture of its hold (it stays the
/// capture's, shown unknown and dismissed), and the capture's end raises no
/// notice again. Control: without the dismiss the end raises the notice.
#[test]
fn dismissing_a_lost_hold_during_a_capture_keeps_it_the_captures() {
    use std::sync::atomic::{AtomicBool, Ordering};
    for dismiss in [false, true] {
        let rig = rig_with(|_| {
            vec![json!({"name":"Heating","route":"command","on":"desktop","on_fail":"continue"})]
        });
        let mut config = rig.config();
        config.desktop_fresh = Duration::from_millis(300);
        let holds = Holds::start(config);
        let alive = Arc::new(AtomicBool::new(true));
        let d1 = fake_desktop(&holds, "desktop-one", "Heating", alive.clone());
        wait_for("the desktop", || holds.desktop_connected("Heating"));
        let mut log = journal(&rig, "j");
        holds.begin(None, &mut log).unwrap();
        holds.settled(&mut log).unwrap();
        alive.store(false, Ordering::SeqCst);
        d1.join().unwrap();
        wait_for("unknown", || {
            holds.public()["active"][0]["state"] == "unknown"
        });
        if dismiss {
            holds.dismiss("Heating");
            let a = holds.public()["active"][0].clone();
            assert_eq!(a["state"], "unknown", "still the capture's: {a}");
            assert_eq!(a["dismissed"], true, "{a}");
        }
        holds.journal_marks(2, &mut log).unwrap();
        holds.end(&mut log).unwrap();
        let text = journal_text(&log);
        assert!(text.contains("\"ended\":\"desktop_lost\""), "{text}");
        assert_eq!(
            holds.public()["alerts"].as_array().unwrap().len(),
            usize::from(!dismiss),
            "{}",
            holds.public()
        );
    }
}

/// Fifth reading of hold-state: a capture applied over a dismissed hold
/// (its desktop lost) tells the owner at its end, although the capture's
/// end takes its holds out of `active` at once (MEASURED on the first form
/// of this fix, which looked only in `active`: no notice, and the process
/// run "dismiss-kill" left the appliance held, untold).
#[test]
fn a_capture_over_a_dismissed_hold_tells_the_owner_at_its_end() {
    use std::sync::atomic::{AtomicBool, Ordering};
    let rig = rig_with(|_| {
        vec![json!({"name":"Heating","route":"command","on":"desktop","max_minutes":30})]
    });
    let mut config = rig.config();
    config.desktop_fresh = Duration::from_millis(300);
    let holds = Holds::start(config);
    let alive = Arc::new(AtomicBool::new(true));
    let d1 = fake_desktop(&holds, "desktop-one", "Heating", alive.clone());
    wait_for("the desktop", || holds.desktop_connected("Heating"));
    holds.stand(&["Heating".into()]).unwrap();
    wait_for("held", || {
        standing(&holds, "Heating").is_some_and(|a| a["state"] == "held")
    });
    alive.store(false, Ordering::SeqCst);
    d1.join().unwrap();
    wait_for("unknown", || {
        standing(&holds, "Heating").is_some_and(|a| a["state"] == "unknown")
    });
    holds.dismiss("Heating");
    let alive2 = Arc::new(AtomicBool::new(true));
    // No `check`: the no-token restore after it cannot settle it, so the
    // notice stays to be read (with one, it went within a tick and the wait
    // below could miss it under load).
    let d2 = fake_desktop_restoring(
        &holds,
        "desktop-two",
        "Heating",
        alive2.clone(),
        "release_run",
    );
    wait_for("desktop two", || holds.desktop_connected("Heating"));
    let plan = Plan {
        start: 500,
        end: 501,
        ..Plan::default()
    };
    let mut log = Journal::create(
        &rig.dir.path().join("j"),
        &plan,
        &plan.positions().unwrap(),
        "plan",
        json!({}),
        json!({}),
    )
    .unwrap();
    let begun = holds.begin(None, &mut log).unwrap();
    assert!(begun.refused.is_none(), "{begun:?}");
    assert!(heating_notices(&holds).is_empty(), "nothing while it runs");
    holds.end(&mut log).unwrap();
    wait_for("the notice", || {
        heating_notices(&holds)
            .iter()
            .any(|m| m.contains("may now be as that earlier hold left it"))
    });
    // Review of hold-state (rig night 3): the earlier desktop's watchdog can
    // undo the appliance under this capture at any time, so the stack is
    // marked from its first shot and not called shot held.
    let text = journal_text(&log);
    assert!(text.contains("\"reason\":\"over_unsettled\""), "{text}");
    assert!(text.contains("\"held\":false"), "{text}");
    alive2.store(false, Ordering::SeqCst);
    d2.join().unwrap();
}

/// Rig night 3 (MEASURED on 64f78fd68): a capture's desktop hold whose
/// desktop was closed mid-stack, its notice dismissed, one ordinary stack,
/// the host restarted; then a standing hold was refused at once, "its
/// earlier release has not succeeded yet", which Retry ("no failed
/// release") and release-standing could not clear. A notice that the state
/// is unknown is not a failed release: the hold now applies (and a hold over
/// an unsettled one is told at its end). With a `check` on the desktop, the
/// ordinary stack's release read back released settles the earlier hold:
/// nothing is left to show after the restart.
#[test]
fn a_hold_after_a_lost_desktop_and_a_restart_is_applied_not_refused() {
    use std::sync::atomic::{AtomicBool, Ordering};
    for detail in [None, Some("checked")] {
        let rig = rig_with(|_| {
            vec![
                json!({"name":"Heating","route":"command","on":"desktop","max_minutes":90,"on_fail":"stop"}),
            ]
        });
        let cfg = || {
            let mut c = rig.config();
            c.desktop_fresh = Duration::from_millis(300);
            c.state = rig.dir.path().join("state").join("holds-state.json");
            c
        };
        let journal = |n: &str| {
            let plan = Plan {
                start: 500,
                end: 501,
                ..Plan::default()
            };
            Journal::create(
                &rig.dir.path().join(n),
                &plan,
                &plan.positions().unwrap(),
                "plan",
                json!({}),
                json!({}),
            )
            .unwrap()
        };
        let holds = Holds::start(cfg());
        // A stack through desktop one, closed mid-stack.
        let alive = Arc::new(AtomicBool::new(true));
        let d1 = fake_desktop(&holds, "desktop-one", "Heating", alive.clone());
        wait_for("desktop one", || holds.desktop_connected("Heating"));
        let mut log = journal("j4");
        assert!(holds.begin(None, &mut log).unwrap().refused.is_none());
        alive.store(false, Ordering::SeqCst);
        d1.join().unwrap();
        thread::sleep(Duration::from_millis(800));
        holds.end(&mut log).unwrap();
        wait_for("unknown", || !heating_notices(&holds).is_empty());
        // The desktop started again (another id); the notice dismissed; one
        // ordinary stack.
        let alive2 = Arc::new(AtomicBool::new(true));
        let d2 = answering_desktop(&holds, "desktop-two", detail, alive2.clone());
        wait_for("desktop two", || holds.desktop_connected("Heating"));
        holds.dismiss("Heating");
        let mut log = journal("j5");
        assert!(holds.begin(None, &mut log).unwrap().refused.is_none());
        holds.end(&mut log).unwrap();
        thread::sleep(Duration::from_millis(600));
        if detail.is_some() {
            assert!(
                heating_notices(&holds).is_empty(),
                "{:?}",
                heating_notices(&holds)
            );
        }
        alive2.store(false, Ordering::SeqCst);
        d2.join().unwrap();
        // The host restarts.
        drop(holds);
        thread::sleep(Duration::from_millis(400));
        let holds = Holds::start(cfg());
        if detail.is_some() {
            assert!(
                heating_notices(&holds).is_empty(),
                "{:?}",
                heating_notices(&holds)
            );
        }
        let alive3 = Arc::new(AtomicBool::new(true));
        let d3 = answering_desktop(&holds, "desktop-three", detail, alive3.clone());
        wait_for("desktop three", || holds.desktop_connected("Heating"));
        // The next step's standing hold, and a capture's admission.
        assert_eq!(holds.admit_start(None, false), None);
        holds.stand(&["Heating".into()]).unwrap();
        wait_for("held", || {
            standing(&holds, "Heating").is_some_and(|a| a["state"] == "held")
        });
        let a = standing(&holds, "Heating").unwrap();
        assert_eq!(a["outcome"], "held", "{detail:?}: {a}");
        holds.release_standing().unwrap();
        wait_for("released", || {
            standing(&holds, "Heating").is_some_and(|a| a["state"] == "released")
        });
        alive3.store(false, Ordering::SeqCst);
        d3.join().unwrap();
    }
}

/// Rig night 3: a standing hold refused before anything ran shows no cap,
/// and release-standing clears it (it stayed listed "until 04:01"). A
/// release that truly failed still refuses the next hold, and Retry runs
/// it.
#[test]
fn a_refused_standing_hold_is_cleared_and_a_failed_release_still_refuses() {
    let rig = rig_with(|d| vec![command_entry("Heating", &d.join("heating"), json!({}))]);
    let holds = Holds::start(rig.config());
    std::fs::write(rig.state("heating.fail-release"), "always").unwrap();
    holds.stand(&["Heating".into()]).unwrap();
    wait_for("held", || {
        standing(&holds, "Heating").is_some_and(|a| a["state"] == "held")
    });
    holds.release_standing().unwrap();
    wait_for("its release failed", || {
        !holds.public()["alerts"].as_array().unwrap().is_empty()
    });
    // A true failure refuses the next hold, without running anything.
    holds.stand(&["Heating".into()]).unwrap();
    thread::sleep(Duration::from_millis(400));
    let refused = holds.public()["active"]
        .as_array()
        .unwrap()
        .iter()
        .find(|a| a["standing"] == true && a["outcome"] == "failed")
        .cloned()
        .unwrap();
    assert_eq!(refused["until_unix_ms"], Value::Null, "{refused}");
    // Retry runs the release; then the refused record is cleared.
    std::fs::remove_file(rig.state("heating.fail-release")).unwrap();
    holds.retry("Heating").unwrap();
    wait_for("the alert cleared", || {
        holds.public()["alerts"].as_array().unwrap().is_empty()
    });
    assert_eq!(rig.read("heating"), "released");
    holds.release_standing().unwrap();
    assert!(
        !holds.public()["active"]
            .as_array()
            .unwrap()
            .iter()
            .any(|a| a["outcome"] == "failed"),
        "{}",
        holds.public()["active"]
    );
    // And the hold applies again.
    holds.stand(&["Heating".into()]).unwrap();
    wait_for("held again", || {
        standing(&holds, "Heating").is_some_and(|a| a["state"] == "held")
    });
    holds.release_standing().unwrap();
}

/// Eighth reading of hold-state: holds come off in the reverse order they
/// went on. A record whose owner is gone waits while a newer record of the
/// same hold is on disk (another hold put on over it), and comes off after
/// it, putting back what the first hold found (MEASURED before: the older
/// came off first, under the newer hold, whose release then left the
/// appliance held). The fixture honours tokens.
#[test]
fn the_sweep_puts_holds_back_newest_first() {
    let dir = tempfile::tempdir().unwrap();
    let records = dir.path().join("records");
    std::fs::create_dir_all(&records).unwrap();
    let st = dir.path().join("heating");
    std::fs::write(&st, "running").unwrap();
    std::fs::write(dir.path().join("heating.honour-tokens"), "").unwrap();
    let fx = fixture();
    let command = || Undo::Command {
        release: vec![fx.clone(), "release".into(), st.to_string_lossy().into()],
        check: vec![],
        timeout_s: 10,
    };
    let hold = |lease: &mut Lease| {
        let ran = lease.run_hold(
            &[fx.clone(), "hold".into(), st.to_string_lossy().into()],
            Duration::from_secs(10),
        );
        assert!(ran.ok());
    };
    // The first hold (found running); its owner goes.
    let mut first =
        Lease::create(&records, "Heating", command(), Duration::from_secs(3600)).unwrap();
    hold(&mut first);
    thread::sleep(Duration::from_millis(20));
    // The second, put on over it (found held), its owner alive.
    let mut second =
        Lease::create(&records, "Heating", command(), Duration::from_secs(3600)).unwrap();
    hold(&mut second);
    drop(first);
    assert!(sweep(&records).iter().all(|s| s.name != "Heating"));
    assert_eq!(
        std::fs::read_to_string(&st).unwrap(),
        "held",
        "not under the second hold"
    );
    // The second comes off (back to held, as it found), then the first.
    undo(&second.record).unwrap();
    second.remove();
    assert_eq!(std::fs::read_to_string(&st).unwrap(), "held");
    let swept = sweep(&records);
    assert!(
        swept.iter().any(|s| s.name == "Heating" && s.released),
        "{swept:?}"
    );
    assert_eq!(std::fs::read_to_string(&st).unwrap(), "running");
}

/// Eighth reading of hold-state: when the last hold over an unsettled one
/// has ended, a desktop that runs the hold runs its release again with no
/// token (a hold program puts back its normal setting then). Read back
/// released, the name is settled and the notice goes; run without a check,
/// the notice stays and says so.
#[test]
fn after_a_stacked_hold_a_desktop_runs_the_release_again() {
    use std::sync::atomic::{AtomicBool, Ordering};
    for restore in ["released", "release_run"] {
        let rig = rig_with(|_| {
            vec![json!({"name":"Heating","route":"command","on":"desktop","max_minutes":30})]
        });
        let mut config = rig.config();
        config.desktop_fresh = Duration::from_millis(300);
        let holds = Holds::start(config);
        let alive = Arc::new(AtomicBool::new(true));
        let d1 = fake_desktop(&holds, "desktop-one", "Heating", alive.clone());
        wait_for("desktop one", || holds.desktop_connected("Heating"));
        holds.stand(&["Heating".into()]).unwrap();
        wait_for("held", || {
            standing(&holds, "Heating").is_some_and(|a| a["state"] == "held")
        });
        alive.store(false, Ordering::SeqCst);
        d1.join().unwrap();
        wait_for("unknown", || {
            standing(&holds, "Heating").is_some_and(|a| a["state"] == "unknown")
        });
        holds.dismiss("Heating");
        let alive2 = Arc::new(AtomicBool::new(true));
        let d2 = fake_desktop_restoring(&holds, "desktop-two", "Heating", alive2.clone(), restore);
        wait_for("desktop two", || holds.desktop_connected("Heating"));
        holds.stand(&["Heating".into()]).unwrap();
        wait_for("held again", || {
            standing(&holds, "Heating").is_some_and(|a| a["state"] == "held")
        });
        holds.release_standing().unwrap();
        thread::sleep(Duration::from_millis(1200));
        let notices = heating_notices(&holds);
        if restore == "released" {
            assert!(notices.is_empty(), "{notices:?}");
            assert!(holds.inner.lock().unwrap().unsettled.is_empty());
        } else {
            assert!(
                notices
                    .iter()
                    .any(|m| m.contains("ran its release again with no token")),
                "{notices:?}"
            );
        }
        alive2.store(false, Ordering::SeqCst);
        d2.join().unwrap();
    }
}

/// Review of hold-state (eighth reading): the host's no-token restore after
/// the last hold over an unsettled one is asked as `restore_idle`. A desktop
/// that holds the hold again by then (the next capture applied it) runs
/// nothing; `restore` would have released that capture's hold.
#[test]
fn an_idle_restore_never_releases_a_hold_this_desktop_has_on() {
    use super::desktop::{Agent, AgentConfig, DesktopCommand, DesktopFile, Poster};
    let rig = rig_with(|_| vec![json!({"name":"Fan","route":"command","on":"desktop"})]);
    let desk = rig.dir.path().join("desktop");
    std::fs::create_dir_all(&desk).unwrap();
    let st = desk.join("fan");
    std::fs::write(&st, "running").unwrap();
    std::fs::write(desk.join("fan.honour-tokens"), "").unwrap();
    let fx = fixture();
    let arg = |what: &str| vec![fx.clone(), what.into(), st.to_string_lossy().into()];
    let file = DesktopFile {
        watchdog: Some(WatchdogMode::Timer),
        holds: vec![DesktopCommand {
            name: "Fan".into(),
            hold: arg("hold"),
            release: arg("release"),
            check: arg("check"),
            timeout_s: 10,
        }],
    };
    std::fs::write(desk.join("holds.json"), serde_json::to_vec(&file).unwrap()).unwrap();
    let ac = AgentConfig::in_folder(&desk);
    let poster: Poster = Arc::new(|_, _| Ok(()));
    let agent = Agent::start(ac, poster);
    assert_eq!(agent.handle("Fan", "hold", 30).0, "held");
    assert_eq!(std::fs::read_to_string(&st).unwrap(), "held");
    let (outcome, detail) = agent.handle("Fan", "restore_idle", 30);
    assert_eq!(outcome, "failed", "{detail:?}");
    assert_eq!(std::fs::read_to_string(&st).unwrap(), "held", "nothing run");
    // Control: `restore` releases the hold this desktop has on.
    agent.handle("Fan", "restore", 30);
    assert_eq!(std::fs::read_to_string(&st).unwrap(), "running");
}

/// Ninth reading of hold-state: the no-token restore after a stacked hold
/// is skipped while the next hold of that name is on; it is not lost: that
/// hold, put on over the same unsettled one, runs it when it ends, and the
/// hold is then settled (nothing left held after the last capture).
#[test]
fn a_skipped_idle_restore_runs_when_the_next_hold_ends() {
    use std::sync::atomic::{AtomicBool, Ordering};
    let rig = rig_with(|_| {
        vec![json!({"name":"Heating","route":"command","on":"desktop","max_minutes":30})]
    });
    let mut config = rig.config();
    config.desktop_fresh = Duration::from_millis(300);
    let holds = Holds::start(config);
    let alive = Arc::new(AtomicBool::new(true));
    let d1 = fake_desktop(&holds, "desktop-one", "Heating", alive.clone());
    wait_for("desktop one", || holds.desktop_connected("Heating"));
    holds.stand(&["Heating".into()]).unwrap();
    wait_for("held", || {
        standing(&holds, "Heating").is_some_and(|a| a["state"] == "held")
    });
    alive.store(false, Ordering::SeqCst);
    d1.join().unwrap();
    wait_for("unknown", || {
        standing(&holds, "Heating").is_some_and(|a| a["state"] == "unknown")
    });
    holds.dismiss("Heating");
    let alive2 = Arc::new(AtomicBool::new(true));
    let d2 = fake_desktop_restoring(&holds, "desktop-two", "Heating", alive2.clone(), "released");
    wait_for("desktop two", || holds.desktop_connected("Heating"));
    // The first hold over it ends and the next goes on before the host's
    // next tick: the restore is skipped.
    holds.stand(&["Heating".into()]).unwrap();
    wait_for("held over", || {
        standing(&holds, "Heating").is_some_and(|a| a["state"] == "held")
    });
    holds.release_standing().unwrap();
    wait_for("released", || {
        standing(&holds, "Heating").is_some_and(|a| a["state"] == "released")
    });
    holds.stand(&["Heating".into()]).unwrap();
    wait_for("held again", || {
        standing(&holds, "Heating").is_some_and(|a| a["state"] == "held")
    });
    thread::sleep(Duration::from_millis(600));
    assert!(
        !holds.inner.lock().unwrap().unsettled.is_empty(),
        "settled while the next hold was on"
    );
    // The last hold ends: the restore runs, and the hold is settled.
    holds.release_standing().unwrap();
    wait_for("settled", || {
        holds.inner.lock().unwrap().unsettled.is_empty() && heating_notices(&holds).is_empty()
    });
    alive2.store(false, Ordering::SeqCst);
    d2.join().unwrap();
}

/// Ninth reading of hold-state: a sweep does not undo an older record of a
/// hold while a newer one of it is being put on in the same folder (the
/// apply mutex), and checks for a newer record when it undoes, not only at
/// its listing.
#[test]
fn a_sweep_waits_for_a_hold_being_put_on() {
    let dir = tempfile::tempdir().unwrap();
    let records = dir.path().join("records");
    std::fs::create_dir_all(&records).unwrap();
    let st = dir.path().join("heating");
    std::fs::write(&st, "running").unwrap();
    std::fs::write(dir.path().join("heating.honour-tokens"), "").unwrap();
    let fx = fixture();
    let command = || Undo::Command {
        release: vec![fx.clone(), "release".into(), st.to_string_lossy().into()],
        check: vec![],
        timeout_s: 10,
    };
    let hold = |lease: &mut Lease| {
        assert!(
            lease
                .run_hold(
                    &[fx.clone(), "hold".into(), st.to_string_lossy().into()],
                    Duration::from_secs(10),
                )
                .ok()
        );
    };
    let mut first =
        Lease::create(&records, "Heating", command(), Duration::from_secs(3600)).unwrap();
    hold(&mut first);
    drop(first);
    // A newer hold is being put on: the apply mutex is held meanwhile.
    let apply = apply_mutex(&records).unwrap();
    let sweeper = {
        let records = records.clone();
        thread::spawn(move || sweep(&records))
    };
    thread::sleep(Duration::from_millis(300));
    assert!(
        !sweeper.is_finished(),
        "the sweep waits for the hold being put on"
    );
    thread::sleep(Duration::from_millis(20));
    let mut second =
        Lease::create(&records, "Heating", command(), Duration::from_secs(3600)).unwrap();
    hold(&mut second);
    drop(apply);
    let swept = sweeper.join().unwrap();
    assert!(swept.iter().all(|s| s.name != "Heating"), "{swept:?}");
    assert_eq!(std::fs::read_to_string(&st).unwrap(), "held");
    // In order: the second comes off, then the first.
    undo(&second.record).unwrap();
    second.remove();
    assert!(
        sweep(&records)
            .iter()
            .any(|s| s.name == "Heating" && s.released)
    );
    assert_eq!(std::fs::read_to_string(&st).unwrap(), "running");
}

/// Ninth reading of hold-state, the review's open race: the helper's sweep
/// and a desktop's sweep after its own release take the same record at
/// once. The record's lock and the apply mutex let one of them put it
/// back, once; the appliance ends as the first hold found it.
#[test]
fn two_sweeps_at_once_put_a_hold_back_once() {
    for _ in 0..5 {
        let dir = tempfile::tempdir().unwrap();
        let records = dir.path().join("records");
        std::fs::create_dir_all(&records).unwrap();
        let st = dir.path().join("heating");
        std::fs::write(&st, "running").unwrap();
        std::fs::write(dir.path().join("heating.honour-tokens"), "").unwrap();
        let fx = fixture();
        let mut first = Lease::create(
            &records,
            "Heating",
            Undo::Command {
                release: vec![fx.clone(), "release".into(), st.to_string_lossy().into()],
                check: vec![],
                timeout_s: 10,
            },
            Duration::from_secs(3600),
        )
        .unwrap();
        assert!(
            first
                .run_hold(
                    &[fx.clone(), "hold".into(), st.to_string_lossy().into()],
                    Duration::from_secs(10)
                )
                .ok()
        );
        drop(first);
        let sweeps: Vec<_> = (0..2)
            .map(|_| {
                let records = records.clone();
                thread::spawn(move || sweep(&records))
            })
            .collect();
        let released: usize = sweeps
            .into_iter()
            .map(|t| t.join().unwrap().iter().filter(|s| s.released).count())
            .sum();
        assert_eq!(released, 1);
        assert_eq!(std::fs::read_to_string(&st).unwrap(), "running");
        let log = std::fs::read_to_string(dir.path().join("heating.log")).unwrap();
        assert_eq!(log.matches("release arg=").count(), 1, "{log}");
    }
}

/// Rig, candidate 3 (MEASURED): the Heating hold stood by a desktop that
/// was then closed (the host showing it unknown); a stand from the next
/// desktop was accepted and ran nothing, so a search or a capture would
/// have run unheld. A stand, or a capture's start, over a lost standing hold
/// now puts the hold on through a desktop that is there; the lost one ends
/// `desktop_lost` with its notice, and admission does not count it as on.
#[test]
fn a_stand_or_a_capture_over_a_lost_standing_hold_puts_the_hold_on() {
    use std::sync::atomic::{AtomicBool, Ordering};
    for how in ["stand", "capture"] {
        let rig = rig_with(|_| {
            vec![
                json!({"name":"Heating","route":"command","on":"desktop","max_minutes":90,"on_fail":"stop"}),
            ]
        });
        let mut config = rig.config();
        config.desktop_fresh = Duration::from_millis(300);
        let holds = Holds::start(config);
        let alive = Arc::new(AtomicBool::new(true));
        let d1 = fake_desktop(&holds, "desktop-one", "Heating", alive.clone());
        wait_for("desktop one", || holds.desktop_connected("Heating"));
        holds.stand(&["Heating".into()]).unwrap();
        wait_for("held", || {
            standing(&holds, "Heating").is_some_and(|a| a["state"] == "held")
        });
        alive.store(false, Ordering::SeqCst);
        d1.join().unwrap();
        wait_for("unknown", || {
            standing(&holds, "Heating").is_some_and(|a| a["state"] == "unknown")
        });
        let alive2 = Arc::new(AtomicBool::new(true));
        let d2 = fake_desktop(&holds, "desktop-two", "Heating", alive2.clone());
        wait_for("desktop two", || holds.desktop_connected("Heating"));
        let on_by_two = || {
            holds.public()["active"]
                .as_array()
                .unwrap()
                .iter()
                .any(|a| {
                    a["name"] == "Heating" && a["state"] == "held" && a["desktop"] == "desktop-two"
                })
        };
        if how == "stand" {
            holds.stand(&["Heating".into()]).unwrap();
            wait_for("put on by desktop two", on_by_two);
            holds.release_standing().unwrap();
        } else {
            assert_eq!(holds.admit_start(None, false), None);
            let plan = Plan {
                start: 500,
                end: 501,
                ..Plan::default()
            };
            let mut log = Journal::create(
                &rig.dir.path().join("j"),
                &plan,
                &plan.positions().unwrap(),
                "plan",
                json!({}),
                json!({}),
            )
            .unwrap();
            let begun = holds.begin(None, &mut log).unwrap();
            assert!(begun.refused.is_none(), "{begun:?}");
            assert!(on_by_two(), "{}", holds.public()["active"]);
            holds.end(&mut log).unwrap();
        }
        alive2.store(false, Ordering::SeqCst);
        d2.join().unwrap();
    }
}

/// Tenth reading of hold-state (MEASURED by the review on 4599ecd6e): a
/// stand, or a capture's start, 0, 1 or 3 s after a standing hold's desktop
/// died (before the host's 15 s notices it) was taken as held already: the
/// stand ran nothing, the capture adopted the dead hold and shot unheld,
/// unmarked. A standing hold is now confirmed by its holder first; with no
/// answer in time it is lost and the hold goes on through a desktop there.
#[test]
fn a_stand_or_a_capture_just_after_the_holder_died_puts_the_hold_on() {
    use std::sync::atomic::{AtomicBool, Ordering};
    for how in ["stand", "capture", "retakes"] {
        for after_s in [0u64, 1, 3] {
            let rig = rig_with(|_| {
                vec![
                    json!({"name":"Heating","route":"command","on":"desktop","max_minutes":90,"on_fail":"stop"}),
                ]
            });
            // The host's own time to notice a silent desktop (15 s).
            let holds = Holds::start(rig.config());
            let alive = Arc::new(AtomicBool::new(true));
            let d1 = fake_desktop(&holds, "desktop-one", "Heating", alive.clone());
            wait_for("desktop one", || holds.desktop_connected("Heating"));
            holds.stand(&["Heating".into()]).unwrap();
            wait_for("held", || {
                standing(&holds, "Heating").is_some_and(|a| a["state"] == "held")
            });
            let alive2 = Arc::new(AtomicBool::new(true));
            let d2 = fake_desktop(&holds, "desktop-two", "Heating", alive2.clone());
            thread::sleep(Duration::from_millis(300));
            // Desktop one dies.
            alive.store(false, Ordering::SeqCst);
            d1.join().unwrap();
            thread::sleep(Duration::from_secs(after_s));
            let on_by_two = || {
                holds.public()["active"]
                    .as_array()
                    .unwrap()
                    .iter()
                    .any(|a| {
                        a["name"] == "Heating"
                            && a["state"] == "held"
                            && a["desktop"] == "desktop-two"
                    })
            };
            if how == "stand" {
                holds.stand(&["Heating".into()]).unwrap();
                wait_for("put on by desktop two", on_by_two);
                holds.release_standing().unwrap();
            } else {
                let plan = Plan {
                    start: 500,
                    end: 501,
                    ..Plan::default()
                };
                let mut log = Journal::create(
                    &rig.dir.path().join("j"),
                    &plan,
                    &plan.positions().unwrap(),
                    "plan",
                    json!({}),
                    json!({}),
                )
                .unwrap();
                // A retake pass applies the holds again through the same path.
                let begun = if how == "retakes" {
                    holds.begin_followup(None, &mut log).unwrap()
                } else {
                    holds.begin(None, &mut log).unwrap()
                };
                assert!(begun.refused.is_none(), "{after_s} s: {begun:?}");
                assert!(on_by_two(), "{after_s} s: {}", holds.public()["active"]);
                let text = journal_text(&log);
                assert!(!text.contains("\"adopted\":true"), "{after_s} s: {text}");
                holds.end(&mut log).unwrap();
            }
            alive2.store(false, Ordering::SeqCst);
            d2.join().unwrap();
        }
    }
}

/// Tenth reading: a standing hold its living holder confirms is taken over
/// (not applied twice), and the confirmation costs about one read of the
/// host's state.
#[test]
fn a_confirmed_standing_hold_is_taken_over_quickly() {
    use std::sync::atomic::{AtomicBool, Ordering};
    let rig = rig_with(|_| {
        vec![
            json!({"name":"Heating","route":"command","on":"desktop","max_minutes":90,"on_fail":"stop"}),
        ]
    });
    let holds = Holds::start(rig.config());
    let alive = Arc::new(AtomicBool::new(true));
    let d1 = fake_desktop(&holds, "desktop-one", "Heating", alive.clone());
    wait_for("desktop one", || holds.desktop_connected("Heating"));
    holds.stand(&["Heating".into()]).unwrap();
    wait_for("held", || {
        standing(&holds, "Heating").is_some_and(|a| a["state"] == "held")
    });
    let plan = Plan {
        start: 500,
        end: 501,
        ..Plan::default()
    };
    let mut log = Journal::create(
        &rig.dir.path().join("j"),
        &plan,
        &plan.positions().unwrap(),
        "plan",
        json!({}),
        json!({}),
    )
    .unwrap();
    let t = Instant::now();
    let begun = holds.begin(None, &mut log).unwrap();
    let took = t.elapsed();
    assert!(begun.refused.is_none(), "{begun:?}");
    assert!(journal_text(&log).contains("\"adopted\":true"));
    assert!(took < Duration::from_secs(1), "{took:?}");
    holds.end(&mut log).unwrap();
    alive.store(false, Ordering::SeqCst);
    d1.join().unwrap();
}

/// Tenth reading: a capture's desktop hold whose desktop goes silent is
/// marked from the first shot after that desktop's last contact, not from
/// when the host noticed (its `desktop_fresh` later): the shots between are
/// not called held.
#[test]
fn a_silent_holder_marks_the_stack_from_its_last_contact() {
    use std::sync::atomic::{AtomicBool, Ordering};
    let rig = rig_with(|_| vec![json!({"name":"Heating","route":"command","on":"desktop"})]);
    let mut config = rig.config();
    config.desktop_fresh = Duration::from_millis(1000);
    let holds = Holds::start(config);
    let alive = Arc::new(AtomicBool::new(true));
    let d1 = fake_desktop(&holds, "desktop-one", "Heating", alive.clone());
    wait_for("desktop one", || holds.desktop_connected("Heating"));
    let plan = Plan {
        start: 500,
        end: 520,
        ..Plan::default()
    };
    let mut log = Journal::create(
        &rig.dir.path().join("j"),
        &plan,
        &plan.positions().unwrap(),
        "plan",
        json!({}),
        json!({}),
    )
    .unwrap();
    assert!(holds.begin(None, &mut log).unwrap().refused.is_none());
    for plane in 1..=12 {
        if plane == 4 {
            alive.store(false, Ordering::SeqCst);
        }
        thread::sleep(Duration::from_millis(250));
        holds.journal_marks(plane, &mut log).unwrap();
    }
    d1.join().unwrap();
    let text = journal_text(&log);
    let line = text
        .lines()
        .find(|l| l.contains("hold_marked"))
        .unwrap_or_else(|| panic!("no mark: {text}"));
    let v: Value = serde_json::from_str(line).unwrap();
    let from = v["data"]["from_plane"].as_u64().unwrap();
    assert!(from <= 4, "marked only from plane {from}: {line}");
    holds.end(&mut log).unwrap();
}

/// Tenth reading (MEASURED in the rule's window cases): release-standing
/// asked while standing holds are still being applied released nothing and
/// left the hold being applied on. It is refused now.
#[test]
fn release_standing_while_holds_are_applied_is_refused() {
    let rig = rig_with(|d| vec![command_entry("Heating", &d.join("heating"), json!({}))]);
    std::fs::write(rig.state("heating.slow-hold"), "1").unwrap();
    let holds = Holds::start(rig.config());
    holds.stand(&["Heating".into()]).unwrap();
    thread::sleep(Duration::from_millis(200));
    let refused = holds.release_standing();
    assert!(refused.is_err(), "accepted while applying");
    wait_for("held", || {
        standing(&holds, "Heating").is_some_and(|a| a["state"] == "held")
    });
    holds.release_standing().unwrap();
    wait_for("released", || rig.read("heating") == "released");
}

/// Tenth reading (MEASURED in the rule's window cases): a desktop whose hold
/// went on over an older desktop's lost hold (listed `unknown` before it)
/// refused its own release, "another desktop holds it now", so neither came
/// off. Only a hold listed after this desktop's own counts as on over it.
#[test]
fn a_hold_over_an_older_lost_one_is_released() {
    use super::desktop::{Agent, AgentConfig, DesktopCommand, DesktopFile};
    use std::sync::atomic::{AtomicBool, Ordering};
    let rig = rig_with(|_| vec![json!({"name":"Fan","route":"command","on":"desktop"})]);
    let holds = Holds::start(rig.config());
    let desk = rig.dir.path().join("desktop");
    std::fs::create_dir_all(&desk).unwrap();
    let st = desk.join("fan");
    let fx = fixture();
    let arg = |what: &str| vec![fx.clone(), what.into(), st.to_string_lossy().into()];
    let file = DesktopFile {
        watchdog: Some(WatchdogMode::Timer),
        holds: vec![DesktopCommand {
            name: "Fan".into(),
            hold: arg("hold"),
            release: arg("release"),
            check: vec![],
            timeout_s: 10,
        }],
    };
    std::fs::write(desk.join("holds.json"), serde_json::to_vec(&file).unwrap()).unwrap();
    let mut ac = AgentConfig::in_folder(&desk);
    ac.heartbeat = Duration::from_millis(100);
    let agent = Arc::new(Agent::start(ac, desktop_poster(&holds)));
    let stop = Arc::new(AtomicBool::new(false));
    let feeder = {
        let (h, a, stop) = (holds.clone(), agent.clone(), stop.clone());
        thread::spawn(move || {
            while !stop.load(Ordering::Relaxed) {
                let mut state = json!({"capabilities":{"holds":true},"holds":h.public()});
                // An older desktop's lost hold, listed first.
                let mut active =
                    vec![json!({"name":"Fan","desktop":"older-desktop","state":"unknown"})];
                active.extend(
                    state["holds"]["active"]
                        .as_array()
                        .cloned()
                        .unwrap_or_default(),
                );
                state["holds"]["active"] = json!(active);
                a.observe(&state, "", "");
                thread::sleep(Duration::from_millis(30));
            }
        })
    };
    wait_for("the desktop", || holds.desktop_connected("Fan"));
    let plan = Plan {
        start: 500,
        end: 501,
        ..Plan::default()
    };
    let mut log = Journal::create(
        &rig.dir.path().join("j"),
        &plan,
        &plan.positions().unwrap(),
        "plan",
        json!({}),
        json!({}),
    )
    .unwrap();
    assert!(holds.begin(None, &mut log).unwrap().refused.is_none());
    assert_eq!(std::fs::read_to_string(&st).unwrap(), "held");
    thread::sleep(Duration::from_millis(500));
    holds.end(&mut log).unwrap();
    assert_eq!(std::fs::read_to_string(&st).unwrap(), "released");
    assert!(
        holds.public()["alerts"].as_array().unwrap().is_empty(),
        "{}",
        holds.public()["alerts"]
    );
    stop.store(true, Ordering::Relaxed);
    feeder.join().unwrap();
}

/// Eleventh reading: a desktop agent fed the host's state by a thread
/// (stop the thread and the desktop goes silent, as a dead one), its hold
/// `Fan` the token-honouring fixture with a check that takes `check_s`
/// (`None`: no check) and a check time limit of `limit_s`.
struct FedAgent {
    agent: Arc<super::desktop::Agent>,
    stop: Arc<std::sync::atomic::AtomicBool>,
    /// While set, the desktop reads nothing (a stall): it still calls.
    paused: Arc<std::sync::atomic::AtomicBool>,
    feeder: Option<thread::JoinHandle<()>>,
    st: PathBuf,
}
impl FedAgent {
    fn start(holds: &Arc<Holds>, dir: &Path, check_s: Option<f64>, limit_s: u32) -> Self {
        use super::desktop::{Agent, AgentConfig, DesktopCommand, DesktopFile};
        use std::sync::atomic::{AtomicBool, Ordering};
        std::fs::create_dir_all(dir).unwrap();
        let st = dir.join("fan");
        std::fs::write(&st, "running").unwrap();
        std::fs::write(dir.join("fan.honour-tokens"), "").unwrap();
        if let Some(s) = check_s {
            std::fs::write(dir.join("fan.slow-check"), s.to_string()).unwrap();
        }
        let fx = fixture();
        let arg = |what: &str| vec![fx.clone(), what.into(), st.to_string_lossy().into()];
        let file = DesktopFile {
            watchdog: Some(WatchdogMode::Timer),
            holds: vec![DesktopCommand {
                name: "Fan".into(),
                hold: arg("hold"),
                release: arg("release"),
                check: if check_s.is_some() {
                    arg("check")
                } else {
                    vec![]
                },
                timeout_s: limit_s,
            }],
        };
        std::fs::write(dir.join("holds.json"), serde_json::to_vec(&file).unwrap()).unwrap();
        let mut ac = AgentConfig::in_folder(dir);
        ac.heartbeat = Duration::from_millis(100);
        let agent = Arc::new(Agent::start(ac, desktop_poster(holds)));
        let stop = Arc::new(AtomicBool::new(false));
        let paused = Arc::new(AtomicBool::new(false));
        let feeder = {
            let (h, a, stop, paused) = (holds.clone(), agent.clone(), stop.clone(), paused.clone());
            thread::spawn(move || {
                while !stop.load(Ordering::Relaxed) {
                    let state = json!({"capabilities":{"holds":true},"holds":h.public()});
                    if !paused.load(Ordering::Relaxed) {
                        a.observe(&state, "", "");
                    }
                    // A desktop reads the host's state about twice a second.
                    thread::sleep(Duration::from_millis(500));
                }
            })
        };
        Self {
            agent,
            stop,
            paused,
            feeder: Some(feeder),
            st,
        }
    }
    fn silence(&mut self) {
        self.stop.store(true, std::sync::atomic::Ordering::Relaxed);
        if let Some(f) = self.feeder.take() {
            f.join().unwrap();
        }
    }
}
impl Drop for FedAgent {
    fn drop(&mut self) {
        self.silence();
    }
}

fn fan_journal(rig: &Rig, name: &str) -> Journal {
    let plan = Plan {
        start: 500,
        end: 501,
        ..Plan::default()
    };
    Journal::create(
        &rig.dir.path().join(name),
        &plan,
        &plan.positions().unwrap(),
        "plan",
        json!({}),
        json!({}),
    )
    .unwrap()
}

/// Eleventh reading (MEASURED by the review on afb290bbd): a living desktop
/// whose check took 2.8 s was taken as lost at a Start ("no desktop that
/// runs this hold is connected", a "desktop lost" notice, the heater held
/// until Dismiss). Being alive is now answered at once and the check within
/// its own time limit: with a check of 0.5, 2.0, 2.8 or 5 s, or one that
/// never answers (cut at its 2 s limit), the living holder's standing hold
/// is taken over. Control: the same holder dead (silent) is found lost in
/// about 3 s and the hold goes on through another desktop.
#[test]
fn a_living_holder_with_a_slow_check_is_not_taken_as_lost() {
    use std::sync::atomic::AtomicBool;
    for alive in [true, false] {
        for (check_s, limit_s) in [(0.5, 10), (2.0, 10), (2.8, 10), (5.0, 10), (30.0, 2)] {
            let rig = rig_with(|_| {
                vec![json!({"name":"Fan","route":"command","on":"desktop","on_fail":"stop"})]
            });
            let holds = Holds::start(rig.config());
            let mut one =
                FedAgent::start(&holds, &rig.dir.path().join("one"), Some(check_s), limit_s);
            wait_for("desktop one", || holds.desktop_connected("Fan"));
            holds.stand(&["Fan".into()]).unwrap();
            let standing_held = || {
                holds.public()["active"]
                    .as_array()
                    .unwrap()
                    .iter()
                    .any(|a| a["name"] == "Fan" && a["standing"] == true && a["state"] == "held")
            };
            let end = Instant::now() + Duration::from_secs(60);
            while !standing_held() {
                assert!(Instant::now() < end, "never stood");
                thread::sleep(Duration::from_millis(50));
            }
            let alive2 = Arc::new(AtomicBool::new(true));
            let two = fake_desktop(&holds, "desktop-two", "Fan", alive2.clone());
            if !alive {
                one.silence();
            }
            let mut log = fan_journal(&rig, "j");
            let t = Instant::now();
            let begun = holds.begin(None, &mut log).unwrap();
            let took = t.elapsed();
            let text = journal_text(&log);
            let what = format!("alive {alive}, check {check_s} s: {begun:?} {took:?}");
            assert!(begun.refused.is_none(), "{what}");
            if alive {
                // Thirteenth reading: a check that never answers has the hold
                // held again rather than taken over.
                if check_s < 30.0 {
                    assert!(text.contains("\"adopted\":true"), "{what}: {text}");
                } else {
                    assert!(!text.contains("\"adopted\":true"), "{what}: {text}");
                }
                // Sixteenth reading: a check that never answers leaves the
                // hold put on again "unknown", with one plain notice; a
                // check that answers in its time leaves none.
                let alerts = holds.public()["alerts"].clone();
                let notices = alerts.as_array().unwrap();
                if check_s >= 30.0 {
                    assert!(
                        notices.iter().any(|a| a["info"] == true
                            && a["message"]
                                .as_str()
                                .unwrap_or_default()
                                .contains("could not say whether it held")),
                        "{what}: {alerts}"
                    );
                } else {
                    assert!(notices.is_empty(), "{what}: {alerts}");
                }
                assert_eq!(std::fs::read_to_string(&one.st).unwrap(), "held", "{what}");
            } else {
                assert!(!text.contains("\"adopted\":true"), "{what}: {text}");
                assert!(took < Duration::from_secs(5), "{what}");
                assert!(
                    holds.public()["active"]
                        .as_array()
                        .unwrap()
                        .iter()
                        .any(|a| {
                            a["name"] == "Fan"
                                && a["state"] == "held"
                                && a["desktop"] == "desktop-two"
                        }),
                    "{what}: {}",
                    holds.public()["active"]
                );
            }
            holds.end(&mut log).unwrap();
            alive2.store(false, std::sync::atomic::Ordering::SeqCst);
            two.join().unwrap();
            drop(one);
        }
    }
}

/// Eleventh reading (MEASURED by the review on afb290bbd): the appliance put
/// back by hand while a standing hold was on; Start was refused with
/// "Dismiss its notice" and no notice was shown. A standing hold whose check
/// reads released is now a lost hold like any other: its desktop lets it go
/// and the start puts the hold on again. Between starts nothing re-applies
/// it by itself.
#[test]
fn a_standing_hold_changed_by_hand_is_held_again_at_the_start() {
    let rig =
        rig_with(|_| vec![json!({"name":"Fan","route":"command","on":"desktop","on_fail":"stop"})]);
    let holds = Holds::start(rig.config());
    let one = FedAgent::start(&holds, &rig.dir.path().join("one"), Some(0.1), 10);
    wait_for("desktop one", || holds.desktop_connected("Fan"));
    holds.stand(&["Fan".into()]).unwrap();
    // Held as the host sees it (its answer in, the stand done), not only
    // the fixture's file (under a full run's load the start came first).
    wait_for("held", || {
        standing(&holds, "Fan").is_some_and(|a| a["state"] == "held")
            && !holds.inner.lock().unwrap().standing_applying
    });
    // By hand: the appliance back to running.
    std::fs::write(&one.st, "running").unwrap();
    thread::sleep(Duration::from_secs(2));
    assert_eq!(
        std::fs::read_to_string(&one.st).unwrap(),
        "running",
        "nothing re-applies between starts"
    );
    let mut log = fan_journal(&rig, "j");
    let begun = holds.begin(None, &mut log).unwrap();
    assert!(begun.refused.is_none(), "{begun:?}");
    assert_eq!(
        std::fs::read_to_string(&one.st).unwrap(),
        "held",
        "held again"
    );
    let alerts = holds.public()["alerts"].clone();
    assert!(alerts.as_array().unwrap().is_empty(), "{alerts}");
    holds.end(&mut log).unwrap();
    assert_eq!(std::fs::read_to_string(&one.st).unwrap(), "running");
    let _ = one.agent.status();
}

/// Thirteenth reading (the architect's answer to the twelfth): a living
/// holder whose check never answers (cut at its 2 s limit), the heater
/// changed by hand. The start says so, its desktop releases the old record,
/// and the hold is put on again with its full settle: held and confirmed in
/// the ordinary way, with no notice. If holding it again fails, the start
/// goes by the hold's failure setting: "do not start" refuses it with the
/// ordinary failed-hold words; "go on" goes on, marked, with one plain
/// notice.
#[test]
fn a_hold_whose_check_did_not_answer_is_held_again() {
    for case in ["held again", "fails, stop", "fails, go on"] {
        let on_fail = if case == "fails, go on" {
            "continue"
        } else {
            "stop"
        };
        let rig = rig_with(|_| {
            vec![
                json!({"name":"Fan","route":"command","on":"desktop","on_fail":on_fail,"settle_s":2}),
            ]
        });
        let holds = Holds::start(rig.config());
        let said = Arc::new(Mutex::new(Vec::<String>::new()));
        {
            let said = said.clone();
            holds.set_progress(Box::new(move |w| said.lock().unwrap().push(w.to_owned())));
        }
        let one = FedAgent::start(&holds, &rig.dir.path().join("one"), Some(30.0), 2);
        wait_for("desktop one", || holds.desktop_connected("Fan"));
        holds.stand(&["Fan".into()]).unwrap();
        let end = Instant::now() + Duration::from_secs(60);
        while !(standing(&holds, "Fan").is_some_and(|a| a["state"] == "held")
            && !holds.inner.lock().unwrap().standing_applying)
        {
            assert!(Instant::now() < end, "never stood");
            thread::sleep(Duration::from_millis(50));
        }
        // By hand.
        std::fs::write(&one.st, "running").unwrap();
        if case != "held again" {
            std::fs::write(rig.dir.path().join("one").join("fan.fail-hold"), "").unwrap();
        }
        let mut log = fan_journal(&rig, "j");
        let checks = || {
            std::fs::read_to_string(rig.dir.path().join("one").join("fan.checks"))
                .unwrap_or_default()
                .lines()
                .count()
        };
        let checks_before = checks();
        let t = Instant::now();
        let begun = holds.begin(None, &mut log).unwrap();
        let took = t.elapsed();
        let checks_during = checks() - checks_before;
        holds.journal_marks(1, &mut log).unwrap();
        let text = journal_text(&log);
        let what = format!("{case}: {begun:?} {took:?} checks {checks_during}");
        assert!(
            said.lock()
                .unwrap()
                .iter()
                .any(|w| w == "Fan: its check did not answer; holding it again"),
            "{what}: {:?}",
            said.lock().unwrap()
        );
        assert!(!text.contains("\"adopted\":true"), "{what}: {text}");
        let fx_log = std::fs::read_to_string(rig.dir.path().join("one").join("fan.log")).unwrap();
        match case {
            "held again" => {
                assert!(begun.refused.is_none(), "{what}");
                // Fifteenth reading: the check is run (and its limit waited)
                // twice, not four times (confirm, release, before and after
                // hold): the confirm, and the check after the hold (review
                // of 91f58e80c: it says whether the hold took). Seventeenth
                // reading: counted, not timed (a time bound could not tell
                // the old four waits under load, 9.2 s measured).
                assert_eq!(checks_during, 2, "{what}");
                assert_eq!(
                    begun.settle,
                    Duration::from_secs(2),
                    "{what}: the full settle"
                );
                assert_eq!(std::fs::read_to_string(&one.st).unwrap(), "held", "{what}");
                assert_eq!(fx_log.matches("hold was=").count(), 2, "{what}: {fx_log}");
                // Sixteenth reading: its check silent throughout, nothing
                // confirms the release or the hold put on again: the stack
                // is marked (not called held) and the owner is told.
                assert!(text.contains("hold_marked"), "{what}: {text}");
                assert!(text.contains("\"outcome\":\"unknown\""), "{what}: {text}");
                assert!(
                    !holds.public()["alerts"].as_array().unwrap().is_empty(),
                    "{what}"
                );
                holds.end(&mut log).unwrap();
                assert_eq!(
                    std::fs::read_to_string(&one.st).unwrap(),
                    "running",
                    "{what}"
                );
            }
            "fails, stop" => {
                let why = begun.refused.clone().unwrap_or_default();
                assert!(why.contains("Fan"), "{what}");
                // Fifteenth reading: no capture started, so no notice speaks
                // of "the stack".
                let alerts = holds.public()["alerts"].clone();
                assert!(
                    !alerts.to_string().contains("the stack"),
                    "{what}: {alerts}"
                );
                holds.end(&mut log).unwrap();
            }
            _ => {
                assert!(begun.refused.is_none(), "{what}");
                assert!(text.contains("hold_marked"), "{what}: {text}");
                let alerts = holds.public()["alerts"].clone();
                assert!(
                    alerts.as_array().unwrap().iter().any(|a| a["info"] == true
                        && a["message"]
                            .as_str()
                            .unwrap_or_default()
                            .contains("holding it again failed")),
                    "{what}: {alerts}"
                );
                holds.end(&mut log).unwrap();
            }
        }
        // Nothing left held without a holder: the old record was released,
        // and a hold that failed put nothing on.
        assert_eq!(
            std::fs::read_to_string(&one.st).unwrap(),
            "running",
            "{what}"
        );
        assert!(
            holds.public()["active"]
                .as_array()
                .unwrap()
                .iter()
                .all(|a| a["state"] != "held"),
            "{what}"
        );
    }
}

/// Twelfth reading (MEASURED by the review on 32d3885bb): a living holder
/// stalled for more than 3 s: the Start was refused with "no desktop that
/// runs this hold is connected", which was false. The words now say what
/// happened; the agent's refusal next names Dismiss, which clears it.
#[test]
fn a_stalled_holder_is_told_truly() {
    use std::sync::atomic::Ordering;
    let rig =
        rig_with(|_| vec![json!({"name":"Fan","route":"command","on":"desktop","on_fail":"stop"})]);
    let holds = Holds::start(rig.config());
    let one = FedAgent::start(&holds, &rig.dir.path().join("one"), None, 10);
    wait_for("desktop one", || holds.desktop_connected("Fan"));
    holds.stand(&["Fan".into()]).unwrap();
    wait_for("held", || {
        standing(&holds, "Fan").is_some_and(|a| a["state"] == "held")
            && !holds.inner.lock().unwrap().standing_applying
    });
    // A stall: the desktop still calls, but reads nothing for 5 s.
    one.paused.store(true, Ordering::Relaxed);
    let mut log = fan_journal(&rig, "j");
    let begun = holds.begin(None, &mut log).unwrap();
    let why = begun.refused.clone().unwrap_or_default();
    assert!(why.contains("did not answer in time"), "{begun:?}");
    assert!(!why.contains("no desktop"), "{begun:?}");
    holds.end(&mut log).unwrap();
    one.paused.store(false, Ordering::Relaxed);
    wait_for("desktop one again", || holds.desktop_connected("Fan"));
    // It still holds its earlier hold, shown as lost: its refusal names
    // Dismiss, and runs nothing, so nothing is asked of it at the end and no
    // failed release is left (thirteenth reading: such an alert was a real,
    // narrow path, which only Retry cleared). Dismiss lets it go.
    let mut log = fan_journal(&rig, "j2");
    let begun = holds.begin(None, &mut log).unwrap();
    holds.end(&mut log).unwrap();
    let only_notices = || {
        holds.public()["alerts"]
            .as_array()
            .unwrap()
            .iter()
            .all(|a| a["unknown"] == true || a["info"] == true)
    };
    if let Some(why) = &begun.refused {
        assert!(why.contains("Dismiss"), "{why}");
        thread::sleep(Duration::from_millis(500));
        assert!(only_notices(), "{}", holds.public()["alerts"]);
        // Nothing was asked of it at the end: it still holds its earlier
        // hold until Dismiss (before, the end asked it to release, which
        // could fail into an alert only Retry cleared).
        assert_ne!(one.agent.status()["held"], json!([]), "released at the end");
        holds.dismiss("Fan");
        wait_for("let go", || one.agent.status()["held"] == json!([]));
        let mut log = fan_journal(&rig, "j3");
        let begun = holds.begin(None, &mut log).unwrap();
        assert!(begun.refused.is_none(), "{begun:?}");
        holds.end(&mut log).unwrap();
    }
    assert!(only_notices(), "{}", holds.public()["alerts"]);
}

/// Review of hold-state (ef3d8a050): a start asks a standing hold's holder
/// `alive` and `confirm` at once. When `alive` answers "released" (its
/// watchdog or a restart let the hold go), the `confirm` was left listed in
/// `desktop_requests` for the life of the host. The desktop agent counts any
/// request naming a hold as "wanted" (`wanted` in hold-desktop.rs), so that
/// desktop would keep that hold for good: never let a lost, dismissed hold go
/// within the 10 s its refusal and notice promise. Failed on ef3d8a050.
#[test]
fn a_start_leaves_no_request_listed_after_a_released_alive() {
    use std::sync::atomic::{AtomicBool, Ordering};
    let rig = rig_with(|_| {
        vec![
            json!({"name":"Heating","route":"command","on":"desktop","max_minutes":90,"on_fail":"stop"}),
        ]
    });
    let holds = Holds::start(rig.config());
    let alive = Arc::new(AtomicBool::new(true));
    // Holds when asked; once `stood` is set it has let the standing hold go
    // (its watchdog), so `alive` and `confirm` read released until it is
    // asked to hold again.
    let stood = Arc::new(AtomicBool::new(false));
    let d1 = {
        let (h, alive, stood) = (holds.clone(), alive.clone(), stood.clone());
        thread::spawn(move || {
            let mut holding = false;
            while alive.load(Ordering::SeqCst) {
                let _ = h.desktop_seen("desktop-one", vec!["Heating".into()]);
                if stood.swap(false, Ordering::SeqCst) {
                    holding = false;
                }
                for r in h.public()["desktop_requests"]
                    .as_array()
                    .cloned()
                    .unwrap_or_default()
                {
                    let outcome = match r["action"].as_str() {
                        Some("hold") => {
                            holding = true;
                            "held"
                        }
                        Some("confirm" | "alive") if holding => "held",
                        _ => {
                            holding = false;
                            "released"
                        }
                    };
                    let _ =
                        h.desktop_reply("desktop-one", r["id"].as_u64().unwrap(), outcome, None);
                }
                thread::sleep(Duration::from_millis(20));
            }
        })
    };
    wait_for("desktop one", || holds.desktop_connected("Heating"));
    holds.stand(&["Heating".into()]).unwrap();
    wait_for("held", || {
        standing(&holds, "Heating").is_some_and(|a| a["state"] == "held")
    });
    stood.store(true, Ordering::SeqCst);
    thread::sleep(Duration::from_millis(200));
    let plan = Plan {
        start: 500,
        end: 501,
        ..Plan::default()
    };
    let mut log = Journal::create(
        &rig.dir.path().join("j"),
        &plan,
        &plan.positions().unwrap(),
        "plan",
        json!({}),
        json!({}),
    )
    .unwrap();
    let begun = holds.begin(None, &mut log).unwrap();
    assert!(begun.refused.is_none(), "{begun:?}");
    thread::sleep(Duration::from_millis(500));
    let listed = holds.public()["desktop_requests"].clone();
    holds.end(&mut log).unwrap();
    thread::sleep(Duration::from_millis(500));
    let after_end = holds.public()["desktop_requests"].clone();
    alive.store(false, Ordering::SeqCst);
    d1.join().unwrap();
    assert_eq!(listed, json!([]), "listed after the start");
    assert_eq!(after_end, json!([]), "listed after the end");
}

/// Review of hold-state (ef3d8a050): a standing hold found unconfirmed once
/// (its check did not answer when the stand was pressed again) and confirmed
/// at the start was still taken over as unconfirmed: its stack was marked
/// "unconfirmed" and the owner told "its check did not answer when this
/// capture started", which was not so. Failed on ef3d8a050.
#[test]
fn a_standing_hold_confirmed_at_the_start_is_not_marked_unconfirmed() {
    use std::sync::atomic::{AtomicBool, Ordering};
    let rig = rig_with(|_| {
        vec![
            json!({"name":"Heating","route":"command","on":"desktop","max_minutes":90,"on_fail":"stop"}),
        ]
    });
    let holds = Holds::start(rig.config());
    let alive = Arc::new(AtomicBool::new(true));
    // Holds, and has a check: `alive` reads held with detail "check";
    // `confirm` reads "unknown" while `silent` is set, else held.
    let silent = Arc::new(AtomicBool::new(false));
    let d1 = {
        let (h, alive, silent) = (holds.clone(), alive.clone(), silent.clone());
        thread::spawn(move || {
            while alive.load(Ordering::SeqCst) {
                let _ = h.desktop_seen("desktop-one", vec!["Heating".into()]);
                for r in h.public()["desktop_requests"]
                    .as_array()
                    .cloned()
                    .unwrap_or_default()
                {
                    let (outcome, detail) = match r["action"].as_str() {
                        Some("alive") => ("held", Some("check".to_owned())),
                        Some("confirm") if silent.load(Ordering::SeqCst) => ("unknown", None),
                        // Thirteenth reading: its release is asked before
                        // the hold goes on again.
                        Some("release" | "release_unchecked") => ("released", None),
                        _ => ("held", None),
                    };
                    let id = r["id"].as_u64().unwrap();
                    let _ = h.desktop_reply("desktop-one", id, outcome, detail);
                }
                thread::sleep(Duration::from_millis(20));
            }
        })
    };
    wait_for("desktop one", || holds.desktop_connected("Heating"));
    holds.stand(&["Heating".into()]).unwrap();
    wait_for("held", || {
        standing(&holds, "Heating").is_some_and(|a| a["state"] == "held")
    });
    silent.store(true, Ordering::SeqCst);
    holds.stand(&["Heating".into()]).unwrap();
    // Thirteenth reading: a silent check on a stand has the hold held again
    // (released and applied afresh), so it is never left unconfirmed.
    thread::sleep(Duration::from_millis(300));
    wait_for("held again", || {
        holds.public()["active"]
            .as_array()
            .unwrap()
            .iter()
            .any(|a| {
                a["name"] == "Heating"
                    && a["standing"] == true
                    && a["state"] == "held"
                    && a["unconfirmed"] != true
            })
            && !holds.inner.lock().unwrap().standing_applying
    });
    silent.store(false, Ordering::SeqCst);
    let plan = Plan {
        start: 500,
        end: 501,
        ..Plan::default()
    };
    let mut log = Journal::create(
        &rig.dir.path().join("j"),
        &plan,
        &plan.positions().unwrap(),
        "plan",
        json!({}),
        json!({}),
    )
    .unwrap();
    let begun = holds.begin(None, &mut log).unwrap();
    assert!(begun.refused.is_none(), "{begun:?}");
    let text = journal_text(&log);
    holds.end(&mut log).unwrap();
    alive.store(false, Ordering::SeqCst);
    d1.join().unwrap();
    assert!(text.contains("\"adopted\":true"), "{text}");
    assert!(!text.contains("\"confirmed\":false"), "{text}");
    assert!(!text.contains("\"unconfirmed\""), "{text}");
}

/// Thirteenth reading (the review): "try again" was also said for a dead
/// holder. A holder that stopped calling is told as such.
#[test]
fn a_dead_holder_is_not_told_to_try_again() {
    use std::sync::atomic::{AtomicBool, Ordering};
    let rig =
        rig_with(|_| vec![json!({"name":"Fan","route":"command","on":"desktop","on_fail":"stop"})]);
    let holds = Holds::start(rig.config());
    let alive = Arc::new(AtomicBool::new(true));
    let d1 = fake_desktop(&holds, "desktop-one", "Fan", alive.clone());
    wait_for("desktop one", || holds.desktop_connected("Fan"));
    holds.stand(&["Fan".into()]).unwrap();
    wait_for("held", || {
        standing(&holds, "Fan").is_some_and(|a| a["state"] == "held")
            && !holds.inner.lock().unwrap().standing_applying
    });
    alive.store(false, Ordering::SeqCst);
    d1.join().unwrap();
    let mut log = fan_journal(&rig, "j");
    let begun = holds.begin(None, &mut log).unwrap();
    let why = begun.refused.clone().unwrap_or_default();
    assert!(why.contains("has not called since"), "{begun:?}");
    assert!(!why.contains("connected but"), "{begun:?}");
    holds.end(&mut log).unwrap();
}

/// Fifteenth reading (the review, MEASURED: `reapply.py relfail`): a silent
/// check and a release that fails. The release asked at the start failed,
/// its desktop connected, and it read as a lost desktop ("the desktop that
/// applied it was lost") with the agent pointing at Dismiss. It is now an
/// ordinary failing release: the start is refused by it ("its earlier
/// release has not succeeded yet; Retry it"), and it is retried, then a
/// notice with Retry.
#[test]
fn a_release_that_fails_at_the_start_is_an_ordinary_failed_release() {
    let rig =
        rig_with(|_| vec![json!({"name":"Fan","route":"command","on":"desktop","on_fail":"stop"})]);
    let holds = Holds::start(rig.config());
    let one = FedAgent::start(&holds, &rig.dir.path().join("one"), Some(30.0), 2);
    wait_for("desktop one", || holds.desktop_connected("Fan"));
    holds.stand(&["Fan".into()]).unwrap();
    let end = Instant::now() + Duration::from_secs(60);
    while !(standing(&holds, "Fan").is_some_and(|a| a["state"] == "held")
        && !holds.inner.lock().unwrap().standing_applying)
    {
        assert!(Instant::now() < end, "never stood");
        thread::sleep(Duration::from_millis(50));
    }
    std::fs::write(
        rig.dir.path().join("one").join("fan.fail-release"),
        "always",
    )
    .unwrap();
    let mut log = fan_journal(&rig, "j");
    let begun = holds.begin(None, &mut log).unwrap();
    let why = begun.refused.clone().unwrap_or_default();
    assert!(why.contains("Retry"), "{begun:?}");
    holds.end(&mut log).unwrap();
    let text = holds.public()["alerts"].to_string();
    assert!(!text.contains("was lost"), "{text}");
    // Retried, then a notice with Retry (not unknown, not a plain notice).
    wait_for("the failed release notice", || {
        holds.public()["alerts"]
            .as_array()
            .unwrap()
            .iter()
            .any(|a| a["name"] == "Fan" && a["unknown"] != true && a["info"] != true)
    });
    assert_eq!(std::fs::read_to_string(&one.st).unwrap(), "held");
}

/// Fifteenth reading (the review, by reading): a start that is refused (a
/// hold test running) must leave standing holds as they were: not
/// confirmed, released or applied again.
#[test]
fn a_refused_start_leaves_standing_holds_as_they_were() {
    let rig = rig_with(|d| {
        vec![
            json!({"name":"Fan","route":"command","on":"desktop","on_fail":"stop"}),
            command_entry("Lamp", &d.join("lamp"), json!({})),
        ]
    });
    let holds = Holds::start(rig.config());
    let one = FedAgent::start(&holds, &rig.dir.path().join("one"), Some(30.0), 2);
    wait_for("desktop one", || holds.desktop_connected("Fan"));
    holds.stand(&["Fan".into()]).unwrap();
    let end = Instant::now() + Duration::from_secs(60);
    while !(standing(&holds, "Fan").is_some_and(|a| a["state"] == "held")
        && !holds.inner.lock().unwrap().standing_applying)
    {
        assert!(Instant::now() < end, "never stood");
        thread::sleep(Duration::from_millis(50));
    }
    // A hold test is running when the start comes: the start is refused.
    holds.inner.lock().unwrap().test =
        Some(json!({"name": "Lamp", "state": "testing", "started_unix_ms": unix_ms()}));
    let mut log = fan_journal(&rig, "j");
    let begun = holds.begin(None, &mut log).unwrap();
    assert!(begun.refused.is_some(), "{begun:?}");
    let fan_log = std::fs::read_to_string(rig.dir.path().join("one").join("fan.log")).unwrap();
    assert_eq!(fan_log.matches("hold was=").count(), 1, "{fan_log}");
    assert!(!fan_log.contains("release"), "{fan_log}");
    assert_eq!(std::fs::read_to_string(&one.st).unwrap(), "held");
    assert!(standing(&holds, "Fan").is_some_and(|a| a["state"] == "held"));
    holds.inner.lock().unwrap().test = None;
    holds.release_standing().unwrap();
}

/// Review of hold-state (91f58e80c): after a silent check the hold is put on
/// again with `hold_unchecked`, which also skipped the check after the hold.
/// With the check silent throughout, no check ever answered, yet the hold
/// was journalled `held` and the run called shot held (MEASURED end to end:
/// a `hold` that exited 0 without switching the appliance gave a stack
/// called held with the appliance running). The check after the hold is
/// what says it held; a silent one must leave the hold not called held.
/// Failed on 91f58e80c.
#[test]
fn a_hold_put_on_again_is_not_called_held_when_no_check_answered() {
    let rig =
        rig_with(|_| vec![json!({"name":"Fan","route":"command","on":"desktop","on_fail":"stop"})]);
    let holds = Holds::start(rig.config());
    // Its check takes 30 s against a 2 s limit: it never answers.
    let one = FedAgent::start(&holds, &rig.dir.path().join("one"), Some(30.0), 2);
    wait_for("desktop one", || holds.desktop_connected("Fan"));
    holds.stand(&["Fan".into()]).unwrap();
    let end = Instant::now() + Duration::from_secs(60);
    while !(standing(&holds, "Fan").is_some_and(|a| a["state"] == "held")
        && !holds.inner.lock().unwrap().standing_applying)
    {
        assert!(Instant::now() < end, "never stood");
        thread::sleep(Duration::from_millis(50));
    }
    let mut log = fan_journal(&rig, "j");
    let begun = holds.begin(None, &mut log).unwrap();
    assert!(begun.refused.is_none(), "{begun:?}");
    holds.end(&mut log).unwrap();
    let text = journal_text(&log);
    drop(one);
    let applied = text
        .lines()
        .find(|l| l.contains("\"event\":\"hold_applied\""))
        .unwrap_or_default()
        .to_owned();
    assert!(!applied.contains("\"outcome\":\"held\""), "{applied}");
    assert!(text.contains("\"held\":false"), "{text}");
}

/// Fifteenth reading (rig trap, point 7): a released standing record leaves
/// the list 10 minutes after it ended, by the clock given: kept at 9 min
/// 59 s, gone at 10 min. A record whose state is unknown (its desktop lost,
/// unconfirmed) or failing is never dropped; a hold released and then held
/// again is not dropped by the old record's timer. Before and after, the
/// screen lists what is left and no desktop reads a released record as
/// wanted.
#[test]
fn a_released_standing_record_leaves_the_list_after_ten_minutes() {
    use std::sync::atomic::{AtomicBool, Ordering};
    let rig = rig_with(|_| {
        vec![
            json!({"name":"Heating","route":"command","on":"desktop","max_minutes":90}),
            json!({"name":"Fan","route":"command","on":"desktop","max_minutes":90}),
        ]
    });
    let holds = Holds::start(rig.config());
    let alive = Arc::new(AtomicBool::new(true));
    let d1 = fake_desktop(&holds, "desktop-one", "Heating", alive.clone());
    wait_for("desktop one", || holds.desktop_connected("Heating"));
    holds.stand(&["Heating".into()]).unwrap();
    wait_for("held", || {
        standing(&holds, "Heating").is_some_and(|a| a["state"] == "held")
            && !holds.inner.lock().unwrap().standing_applying
    });
    holds.release_standing().unwrap();
    wait_for("released", || {
        standing(&holds, "Heating").is_some_and(|a| a["state"] == "released")
    });
    let ended = standing(&holds, "Heating").unwrap()["released_at_unix_ms"]
        .as_u64()
        .unwrap();
    // A record whose state is unknown, and one failing, beside it.
    {
        let mut inner = holds.inner.lock().unwrap();
        let entry = inner
            .active
            .iter()
            .find(|a| a.entry.name == "Heating")
            .map(|a| HoldEntry {
                name: "Fan".into(),
                ..a.entry.clone()
            })
            .unwrap();
        let record = |id: u64, phase: super::Phase, desktop: &str, lost: bool| Active {
            id,
            entry: entry.clone(),
            lease: None,
            phase,
            outcome: "held",
            failure: None,
            held_at: ended - 60_000,
            settled_at: None,
            released_at: None,
            ended: Some(if lost {
                Ended::DesktopLost
            } else {
                Ended::ByHand
            }),
            release_failure: None,
            cap_at: Instant::now(),
            cap_unix_ms: 0,
            retries_left: 0,
            next_retry: None,
            test: false,
            desktop: Some(desktop.into()),
            lost,
            dismissed: false,
            release_run: false,
            retrying: false,
            run: 0,
            standing: true,
            settle_until: None,
            kept_until: None,
            kept_until_unix_ms: None,
            claimed: false,
        };
        let lost = record(900, super::Phase::Released, "desktop-gone", true);
        let failing = record(901, super::Phase::Failing, "desktop-one", false);
        inner.active.push(lost);
        inner.active.push(failing);
    }
    let listed = |name: &str, state: &str| {
        holds.public()["active"]
            .as_array()
            .unwrap()
            .iter()
            .any(|a| a["name"] == name && a["state"] == state)
    };
    let state = json!({"holds": holds.public()});
    assert!(!super::desktop::wanted_for_test(
        &state,
        "desktop-one",
        "Heating"
    ));
    holds.drop_released_standing_at(ended + 10 * 60 * 1000 - 1000);
    assert!(listed("Heating", "released"), "kept at 9 min 59 s");
    holds.drop_released_standing_at(ended + 10 * 60 * 1000);
    assert!(!listed("Heating", "released"), "gone at 10 min");
    assert!(listed("Fan", "unknown"), "an unknown record stays");
    assert!(listed("Fan", "failing"), "a failing record stays");
    let state = json!({"holds": holds.public()});
    assert!(!super::desktop::wanted_for_test(
        &state,
        "desktop-one",
        "Heating"
    ));
    // Released and held again: the new record is not dropped by the old
    // timer.
    holds
        .inner
        .lock()
        .unwrap()
        .active
        .retain(|a| a.entry.name != "Fan");
    holds.stand(&["Heating".into()]).unwrap();
    wait_for("held again", || {
        standing(&holds, "Heating").is_some_and(|a| a["state"] == "held")
            && !holds.inner.lock().unwrap().standing_applying
    });
    holds.drop_released_standing_at(ended + 60 * 60 * 1000);
    assert!(listed("Heating", "held"), "the hold held again stays");
    let state = json!({"holds": holds.public()});
    assert!(super::desktop::wanted_for_test(
        &state,
        "desktop-one",
        "Heating"
    ));
    holds.release_standing().unwrap();
    alive.store(false, Ordering::SeqCst);
    d1.join().unwrap();
}

/// Sixteenth reading (the architect, after 2f8951cea): a hold whose check
/// could not say whether it held (outcome "unknown") reads so everywhere
/// while the capture runs and after it: its row (outcome "unknown", not
/// "held until"), one plain notice when the capture goes on, the journal and
/// the run summary (not held). Its release still runs at the end.
#[test]
fn a_hold_whose_check_could_not_say_reads_unknown() {
    let rig = rig_with(|_| {
        vec![json!({"name":"Fan","route":"command","on":"desktop","on_fail":"continue"})]
    });
    let holds = Holds::start(rig.config());
    // Its check never answers within its 2 s limit, from the start.
    let one = FedAgent::start(&holds, &rig.dir.path().join("one"), Some(30.0), 2);
    wait_for("desktop one", || holds.desktop_connected("Fan"));
    let mut log = fan_journal(&rig, "j");
    let begun = holds.begin(None, &mut log).unwrap();
    assert!(begun.refused.is_none(), "{begun:?}");
    let row = holds.public()["active"]
        .as_array()
        .unwrap()
        .iter()
        .find(|a| a["name"] == "Fan")
        .cloned()
        .unwrap();
    assert_eq!(row["outcome"], "unknown", "{row}");
    let alerts = holds.public()["alerts"].clone();
    assert!(
        alerts.as_array().unwrap().iter().any(|a| a["info"] == true
            && a["message"]
                .as_str()
                .unwrap_or_default()
                .contains("could not say whether it held")),
        "{alerts}"
    );
    holds.end(&mut log).unwrap();
    let text = journal_text(&log);
    assert!(text.contains("\"outcome\":\"unknown\""), "{text}");
    assert!(text.contains("\"held\":false"), "{text}");
    let fx_log = std::fs::read_to_string(rig.dir.path().join("one").join("fan.log")).unwrap();
    assert!(fx_log.contains("release"), "its release ran: {fx_log}");
    drop(one);
}

/// Sixteenth reading (the mirror of 2f8951cea): after a silent check the
/// old hold is released without its check. A release that exits 0 without
/// switching the appliance (a broken script) was called released; the hold
/// put on again then found it held, kept "was=held", and its release at
/// the end left the appliance held, with nothing said. The unchecked release
/// is now "release run": the old hold stays unsettled, the new one is put on
/// over it, and the owner is told at its end.
#[test]
fn an_unchecked_release_that_did_nothing_is_told() {
    let rig = rig_with(|_| {
        vec![json!({"name":"Fan","route":"command","on":"desktop","on_fail":"continue"})]
    });
    let holds = Holds::start(rig.config());
    let one = FedAgent::start(&holds, &rig.dir.path().join("one"), Some(0.1), 2);
    wait_for("desktop one", || holds.desktop_connected("Fan"));
    holds.stand(&["Fan".into()]).unwrap();
    let end = Instant::now() + Duration::from_secs(60);
    while !(standing(&holds, "Fan").is_some_and(|a| a["state"] == "held")
        && !holds.inner.lock().unwrap().standing_applying)
    {
        assert!(Instant::now() < end, "never stood");
        thread::sleep(Duration::from_millis(50));
    }
    // From now on the check never answers, and the release does nothing.
    let dir = rig.dir.path().join("one");
    std::fs::write(dir.join("fan.slow-check"), "30").unwrap();
    std::fs::write(dir.join("fan.release-noop"), "").unwrap();
    let mut log = fan_journal(&rig, "j");
    let begun = holds.begin(None, &mut log).unwrap();
    assert!(begun.refused.is_none(), "{begun:?}");
    holds.end(&mut log).unwrap();
    // The appliance is left held: the owner must be told it may not be as
    // it was.
    assert_eq!(std::fs::read_to_string(&one.st).unwrap(), "held");
    wait_for("told", || {
        holds.public()["alerts"]
            .as_array()
            .unwrap()
            .iter()
            .any(|a| {
                a["message"]
                    .as_str()
                    .unwrap_or_default()
                    .contains("may now be as that earlier hold left it")
            })
    });
    drop(one);
}

/// Sixteenth reading (d, the review's final on 20d07c5a3): a start while a
/// stand is still being applied past the wait, or while a hold is still
/// coming off, faulted the worker ("still applied" as an error), so the
/// owner had to reconnect. It is now a refusal in plain words, and the next
/// start works once the holds are on. Stop ends the wait at once.
#[test]
fn a_start_during_a_long_stand_is_refused_plainly_and_stop_ends_the_wait() {
    let rig = rig_with(|d| vec![command_entry("Lamp", &d.join("lamp"), json!({}))]);
    let holds = Holds::start(rig.config());
    holds.inner.lock().unwrap().stand_wait = Duration::from_millis(500);
    std::fs::write(rig.state("lamp.slow-hold"), "3").unwrap();
    holds.stand(&["Lamp".into()]).unwrap();
    thread::sleep(Duration::from_millis(200));
    // Past the wait: refused, not an error.
    let mut log = fan_journal(&rig, "j1");
    let begun = holds.begin(None, &mut log).unwrap();
    let why = begun.refused.clone().unwrap_or_default();
    assert!(why.contains("still being applied"), "{begun:?}");
    holds.end(&mut log).unwrap();
    // Stop ends the wait at once.
    holds.inner.lock().unwrap().stand_wait = Duration::from_secs(60);
    let t = Instant::now();
    let mut log = fan_journal(&rig, "j2");
    let begun = holds
        .begin_cancellable(None, &mut log, &|| t.elapsed() > Duration::from_millis(200))
        .unwrap();
    assert!(t.elapsed() < Duration::from_secs(2), "{:?}", t.elapsed());
    assert!(begun.refused.unwrap_or_default().contains("Stopped"));
    holds.end(&mut log).unwrap();
    // The stand done: the next start works.
    wait_for("stood", || !holds.inner.lock().unwrap().standing_applying);
    std::fs::remove_file(rig.state("lamp.slow-hold")).unwrap();
    let mut log = fan_journal(&rig, "j3");
    let begun = holds.begin(None, &mut log).unwrap();
    assert!(begun.refused.is_none(), "{begun:?}");
    holds.end(&mut log).unwrap();
}

/// Sixteenth reading (d): a hold still coming off from an earlier capture
/// refuses a start in plain words, not with an error.
#[test]
fn a_start_while_a_hold_is_still_coming_off_is_refused_plainly() {
    let rig = rig_with(|d| vec![command_entry("Lamp", &d.join("lamp"), json!({}))]);
    let holds = Holds::start(rig.config());
    let mut log = fan_journal(&rig, "j1");
    assert!(holds.begin(None, &mut log).unwrap().refused.is_none());
    // Not ended: its hold is still on.
    let mut log2 = fan_journal(&rig, "j2");
    let begun = holds.begin(None, &mut log2).unwrap();
    let why = begun.refused.clone().unwrap_or_default();
    assert!(why.contains("still applied or coming off"), "{begun:?}");
    holds.end(&mut log).unwrap();
}

/// Sixteenth reading (d): the host's state says when a stand is being
/// applied, for the deploy tool to refuse.
#[test]
fn the_state_says_when_holds_are_being_applied() {
    let rig = rig_with(|d| vec![command_entry("Lamp", &d.join("lamp"), json!({}))]);
    let holds = Holds::start(rig.config());
    assert_eq!(holds.public()["applying"], false);
    std::fs::write(rig.state("lamp.slow-hold"), "2").unwrap();
    holds.stand(&["Lamp".into()]).unwrap();
    thread::sleep(Duration::from_millis(200));
    assert_eq!(holds.public()["applying"], true);
    wait_for("stood", || !holds.inner.lock().unwrap().standing_applying);
    assert_eq!(holds.public()["applying"], false);
    holds.release_standing().unwrap();
}

/// Seventeenth reading (the review of b14a5c479, MEASURED with reapply.py
/// `once`): a check silent only once (the common case). The hold is put on
/// again and its check then confirms it held: it reads held, the stack is
/// not marked, and nothing is said. Before, the unchecked release left it
/// unsettled, so the stack was marked from plane 1 with no notice.
#[test]
fn a_hold_whose_check_was_silent_once_reads_held_and_is_not_marked() {
    let rig = rig_with(|_| {
        vec![json!({"name":"Fan","route":"command","on":"desktop","on_fail":"stop","settle_s":0})]
    });
    let holds = Holds::start(rig.config());
    let dir = rig.dir.path().join("one");
    let one = FedAgent::start(&holds, &dir, Some(0.0), 2);
    wait_for("desktop one", || holds.desktop_connected("Fan"));
    holds.stand(&["Fan".into()]).unwrap();
    let end = Instant::now() + Duration::from_secs(60);
    while !(standing(&holds, "Fan").is_some_and(|a| a["state"] == "held")
        && !holds.inner.lock().unwrap().standing_applying)
    {
        assert!(Instant::now() < end, "never stood");
        thread::sleep(Duration::from_millis(50));
    }
    std::fs::write(dir.join("fan.check-once"), "").unwrap();
    let mut log = fan_journal(&rig, "j");
    let begun = holds.begin(None, &mut log).unwrap();
    assert!(begun.refused.is_none(), "{begun:?}");
    holds.journal_marks(1, &mut log).unwrap();
    let text = journal_text(&log);
    let fx_log = std::fs::read_to_string(dir.join("fan.log")).unwrap();
    // It was held again (released, then put on).
    assert_eq!(fx_log.matches("hold was=").count(), 2, "{fx_log}");
    assert!(!text.contains("hold_marked"), "{text}");
    assert!(!text.contains("\"outcome\":\"unknown\""), "{text}");
    let alerts = holds.public()["alerts"].clone();
    assert!(alerts.as_array().unwrap().is_empty(), "{alerts}");
    let row = holds.public()["active"]
        .as_array()
        .unwrap()
        .iter()
        .find(|a| a["name"] == "Fan" && a["state"] == "held")
        .cloned();
    assert_eq!(row.map(|a| a["outcome"].clone()), Some(json!("held")));
    assert_eq!(std::fs::read_to_string(&one.st).unwrap(), "held");
    holds.end(&mut log).unwrap();
    wait_for("released", || {
        std::fs::read_to_string(&one.st).unwrap() == "running"
    });
    let alerts = holds.public()["alerts"].clone();
    assert!(alerts.as_array().unwrap().is_empty(), "{alerts}");
}

/// Eighteenth reading (the coordinator's question on the double fault): a
/// check silent once, together with a release that exits 0 and switches
/// nothing. The hold put on again finds the appliance still held and records
/// "was held"; its check confirms it held, so the unchecked release is
/// settled (seventeenth reading). Is the appliance then left held at the end
/// with nothing said? The end release runs its check, which reads held, so
/// the release fails and the owner is told (a failing row with Retry). Both
/// a release broken once and one broken throughout.
#[test]
fn a_silent_check_once_and_a_release_that_did_nothing_are_told_at_the_end() {
    for broken in ["once", "throughout"] {
        let rig = rig_with(|_| {
            vec![
                json!({"name":"Fan","route":"command","on":"desktop","on_fail":"stop","settle_s":0}),
            ]
        });
        let holds = Holds::start(rig.config());
        let dir = rig.dir.path().join("one");
        let one = FedAgent::start(&holds, &dir, Some(0.0), 2);
        wait_for("desktop one", || holds.desktop_connected("Fan"));
        holds.stand(&["Fan".into()]).unwrap();
        let end = Instant::now() + Duration::from_secs(60);
        while !(standing(&holds, "Fan").is_some_and(|a| a["state"] == "held")
            && !holds.inner.lock().unwrap().standing_applying)
        {
            assert!(Instant::now() < end, "never stood");
            thread::sleep(Duration::from_millis(50));
        }
        std::fs::write(dir.join("fan.check-once"), "").unwrap();
        std::fs::write(dir.join("fan.release-noop"), "").unwrap();
        let mut log = fan_journal(&rig, "j");
        let begun = holds.begin(None, &mut log).unwrap();
        assert!(begun.refused.is_none(), "{broken}: {begun:?}");
        if broken == "once" {
            std::fs::remove_file(dir.join("fan.release-noop")).unwrap();
        }
        holds.journal_marks(1, &mut log).unwrap();
        holds.end(&mut log).unwrap();
        let told = || {
            let p = holds.public();
            let failing = p["active"]
                .as_array()
                .unwrap()
                .iter()
                .any(|a| a["name"] == "Fan" && a["state"] == "failing");
            let alert = p["alerts"]
                .as_array()
                .unwrap()
                .iter()
                .any(|a| a["name"] == "Fan" && a["info"] != true && a["unknown"] != true);
            failing || alert
        };
        let end = Instant::now() + Duration::from_secs(30);
        while !told() && Instant::now() < end {
            thread::sleep(Duration::from_millis(100));
        }
        let text = journal_text(&log);
        let fx_log = std::fs::read_to_string(dir.join("fan.log")).unwrap();
        eprintln!(
            "{broken}:\nfixture:\n{fx_log}\njournal:\n{text}\npublic:\n{}",
            holds.public()
        );
        // The appliance is left held (its release put back "held").
        assert_eq!(
            std::fs::read_to_string(&one.st).unwrap(),
            "held",
            "{broken}"
        );
        assert!(told(), "{broken}: nothing said: {}", holds.public());
    }
}

/// Lane session-hold: holds kept between the stacks of a session.
#[path = "hold-session-tests.rs"]
mod session;
