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
    let h = holds.clone();
    let poster: super::desktop::Poster = Arc::new(move |_, command| match command {
        crate::session::Command::HoldDesktop { names } => h.desktop_seen(names),
        crate::session::Command::HoldResult {
            request,
            outcome,
            detail,
        } => {
            assert!(detail.as_deref().is_none_or(|d| !d.contains("TOKEN")));
            h.desktop_reply(request, &outcome, detail)
        }
        _ => unreachable!(),
    });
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
