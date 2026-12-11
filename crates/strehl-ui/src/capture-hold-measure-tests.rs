//! Lane c8b: "Measure this hold"'s stages on what the workspace sees, the
//! rework's phases at one shutter (held, released, held).
use super::*;
use serde_json::json;
use strehl_cli::stillness_hold::Verdict;
use strehl_cli::stillness_phases::GroupPowers;

fn entry(route: &str) -> Entry {
    Entry {
        name: "Heating".into(),
        route: route.into(),
        line: (route == "ask").then(|| "Heating off?".into()),
        ..Entry::default()
    }
}

/// A group's detail file entry: `detail` of the quiet stand's, a small
/// deterministic scatter.
fn group(shutter: f64, at_ms: u64, detail: f64, k: u64) -> GroupPowers {
    let wobble = 1.0 + 0.01 * (((k * 7919) % 13) as f64 / 6.0 - 1.0);
    let d = (detail * wobble) as f32;
    GroupPowers {
        group_id: format!("g{k}"),
        shutter_s: Some(shutter),
        iso: Some(100.0),
        captured_unix_ms: Some(at_ms),
        members: 4,
        level: vec![1000.0; 16],
        clipped: vec![false; 16],
        snr_b1: vec![100.0; 16],
        cross: vec![[2e-4 * d, 1e-4 * d]; 16],
    }
}

/// Runs a measure, probes every 33 s: the released phases' detail is
/// `released` (long, short) of the held one's. Every action it asked.
fn run(route: &str, released: (f64, f64)) -> (HoldMeasure, Vec<Do>) {
    run_model(route, Phase::Held, &|held, _| {
        if held { (1.0, 1.0) } else { released }
    })
}

/// [`run`] with the detail from `model(held, seconds since the last
/// release ended)`, starting with `first`.
fn run_model(
    route: &str,
    first: Phase,
    model: &dyn Fn(bool, Option<f64>) -> (f64, f64),
) -> (HoldMeasure, Vec<Do>) {
    static N: std::sync::atomic::AtomicU32 = std::sync::atomic::AtomicU32::new(0);
    let dir = std::env::temp_dir().join(format!(
        "strehl-hold-measure-test-{}-{}-{route}-{}",
        std::process::id(),
        unix_ms(),
        N.fetch_add(1, std::sync::atomic::Ordering::Relaxed)
    ));
    let mut m = HoldMeasure::in_dir(&entry(route), dir);
    if first == Phase::Released {
        m = m.released_first();
    }
    let mut release_ended: Option<Duration> = None;
    let t0 = Instant::now();
    let ms0 = 1_000_000u64;
    let mut last: Option<Value> = None;
    let mut hold: Option<HoldSeen> = None;
    let mut all = Vec::new();
    let seen = |t: Duration, last: &Option<Value>, hold: &Option<HoldSeen>| -> Seen<'static> {
        // Leaked for the test's lifetime: the stage machine borrows it.
        let probe: Option<&'static Value> = last.clone().map(|v| &*Box::leak(Box::new(v)));
        Seen {
            now: t0 + t,
            now_ms: ms0 + t.as_millis() as u64,
            probe_free: true,
            probe,
            probe_failed: None,
            hold: hold.clone(),
        }
    };
    // Nothing happens before Start.
    assert!(m.step(&seen(Duration::ZERO, &last, &hold)).is_empty());
    m.start(t0, ms0);
    let mut t = Duration::ZERO;
    let mut k = 0u64;
    for _ in 0..400 {
        let todo = m.step(&seen(t, &last, &hold));
        for d in &todo {
            match d {
                Do::Probe(path) => {
                    t += Duration::from_secs(33);
                    k += 1;
                    let held = m.phases.last().is_some_and(|p| p.kind == Phase::Held);
                    let since = release_ended.map(|e| t.saturating_sub(e).as_secs_f64());
                    let (l, s) = model(held, since);
                    let at = ms0 + t.as_millis() as u64;
                    let groups = vec![group(3.2, at, l, k), group(0.4, at + 15_000, s, k + 1000)];
                    std::fs::write(path, serde_json::to_vec(&groups).unwrap()).unwrap();
                    // The probe's own ratio: long over short of the same minute.
                    let ratio = l / s;
                    last = Some(json!({"kind":"stillness-probe","measured_unix_ms": at,
                        "captured_unix_ms": at,
                        "probe":{"kept":[ratio, ratio],"kept_err":[0.007,0.024],"inconclusive":false}}));
                }
                Do::Stand => {
                    hold = Some(HoldSeen {
                        held: true,
                        held_at_ms: Some(ms0 + t.as_millis() as u64),
                        lost: None,
                    })
                }
                Do::Release => hold = None,
                Do::CancelProbe => panic!("a finished measure cancels no probe"),
            }
        }
        all.extend(todo);
        if m.stage == Stage::ByHand {
            m.done_by_hand(t0 + t, ms0 + t.as_millis() as u64);
        }
        // A released phase ends when the held one after it begins.
        let n = m.phases.len();
        if n >= 2 && m.phases[n - 1].kind == Phase::Held && m.phases[n - 2].kind == Phase::Released
        {
            release_ended = Some(Duration::from_millis(m.phases[n - 1].start_ms - ms0));
        }
        if !m.running() {
            break;
        }
        t += Duration::from_millis(500);
    }
    (m, all)
}

/// The reason for the rework, on the measure itself: a loss the long and
/// the short exposure share. The probe's own pairing reads no difference
/// (it is the second line, never the verdict); the phases find it.
#[test]
fn a_measure_runs_held_released_held_and_finds_a_shared_loss() {
    let (m, all) = run("command", (0.89, 0.88));
    assert_eq!(m.stage, Stage::Done, "{:?}", m.error);
    let kinds: Vec<Phase> = m.phases.iter().map(|p| p.kind).collect();
    assert_eq!(kinds, [Phase::Held, Phase::Released, Phase::Held]);
    for p in &m.phases {
        assert!((9..=10).contains(&p.probes.len()), "{}", p.probes.len());
    }
    // Applied for each held phase, released for the released one and at
    // the end.
    assert_eq!(all.iter().filter(|d| **d == Do::Stand).count(), 2);
    assert_eq!(all.iter().filter(|d| **d == Do::Release).count(), 2);
    assert_eq!(all.last(), Some(&Do::Release));
    let c = m.comparison.as_ref().unwrap();
    assert_eq!(c.verdict, Verdict::Helps, "{:?}", c.lines);
    assert_eq!(c.speed.as_deref(), Some("fast"));
    assert_eq!(
        m.ratio.as_ref().unwrap().verdict,
        Verdict::NoDifference,
        "the old pairing misses it"
    );
    let v = m.view(Instant::now());
    assert!(v.lines[0].starts_with("The hold helps"), "{:?}", v.lines);
    assert!(
        v.lines
            .iter()
            .any(|l| l.starts_with("The probe's own long-against-short reading")),
        "{:?}",
        v.lines
    );
}

#[test]
fn a_hold_that_changes_nothing_reads_no_measurable_difference_and_says_why() {
    let (m, _) = run("outlet", (1.0, 1.0));
    let c = m.comparison.as_ref().unwrap();
    assert_eq!(c.verdict, Verdict::NoDifference, "{:?}", c.lines);
    assert!(c.lines[0].contains("may not have been active"));
}

#[test]
fn an_ask_hold_is_applied_and_put_back_by_hand_and_nothing_is_sent_to_the_host() {
    let (m, all) = run("ask", (0.9, 0.9));
    assert_eq!(m.stage, Stage::Done);
    assert_eq!(m.phases.len(), 3);
    assert!(!all.iter().any(|d| matches!(d, Do::Stand | Do::Release)));
    assert_eq!(m.comparison.as_ref().unwrap().verdict, Verdict::Helps);
}

#[test]
fn a_hold_that_cannot_be_applied_fails_the_measure_and_is_released() {
    let dir = std::env::temp_dir().join(format!("strehl-hold-measure-test-fail-{}", unix_ms()));
    let mut m = HoldMeasure::in_dir(&entry("command"), dir);
    let t0 = Instant::now();
    m.start(t0, 1_000_000);
    let seen = |at: u64, hold: Option<HoldSeen>, free: bool| Seen {
        now: t0 + Duration::from_secs(at),
        now_ms: 1_000_000 + at * 1000,
        probe_free: free,
        probe: None,
        probe_failed: Some("the frames did not arrive"),
        hold,
    };
    // Held first: the hold is applied, then probes.
    assert_eq!(m.step(&seen(0, None, true)), vec![Do::Stand]);
    let held = || {
        Some(HoldSeen {
            held: true,
            held_at_ms: Some(1_000_000),
            lost: None,
        })
    };
    assert!(m.step(&seen(0, held(), true)).is_empty());
    // Three probes that never read end it (control: each is counted).
    assert!(matches!(
        m.step(&seen(1, held(), true)).as_slice(),
        [Do::Probe(_)]
    ));
    let _ = m.step(&seen(2, held(), true));
    let _ = m.step(&seen(3, held(), true));
    assert_eq!(m.stage, Stage::Measuring, "two failures do not end it");
    assert_eq!(m.step(&seen(4, held(), true)), vec![Do::Release]);
    assert_eq!(m.stage, Stage::Failed);
    // The host could not apply it: released, failed.
    let dir = std::env::temp_dir().join(format!("strehl-hold-measure-test-fail2-{}", unix_ms()));
    let mut m = HoldMeasure::in_dir(&entry("command"), dir);
    m.start(t0, 1_000_000);
    assert_eq!(m.step(&seen(1, None, true)), vec![Do::Stand]);
    let lost = HoldSeen {
        held: false,
        held_at_ms: None,
        lost: Some("Heating could not be applied: `hold` exited with 3".into()),
    };
    assert_eq!(m.step(&seen(2, Some(lost), true)), vec![Do::Release]);
    assert_eq!(m.stage, Stage::Failed);
    assert!(
        m.view(Instant::now())
            .lines
            .iter()
            .any(|l| l.contains("exited with 3"))
    );
}

#[test]
fn stopping_releases_only_what_it_applied_and_the_detail_files_go_with_it() {
    let dir = std::env::temp_dir().join(format!("strehl-hold-measure-test-stop-{}", unix_ms()));
    let mut m = HoldMeasure::in_dir(&entry("command"), dir.clone());
    m.start(Instant::now(), 1);
    assert!(m.stop().is_empty(), "nothing applied yet");
    assert!(dir.is_dir());
    drop(m);
    assert!(!dir.exists(), "its detail files are removed with it");
    let (mut m, _) = run("command", (0.9, 0.9));
    assert!(m.stop().is_empty(), "already released for the last phase");
    let dir = m.dir().to_owned();
    drop(m);
    assert!(!dir.exists());
}

/// Lane ctl: Stop with a probe asked for and not yet read cancels that probe
/// (Start is not held for frames nobody reads); with none asked, nothing.
#[test]
fn stopping_cancels_the_probe_it_asked_for() {
    let dir = std::env::temp_dir().join(format!("strehl-hold-measure-test-cancel-{}", unix_ms()));
    let mut m = HoldMeasure::in_dir(&entry("ask"), dir);
    let t0 = Instant::now();
    m.start(t0, 1);
    let seen = Seen {
        now: t0,
        now_ms: 2,
        probe_free: true,
        probe: None,
        probe_failed: None,
        hold: None,
    };
    // Held first (c8c): an `ask` hold is put in its quiet state by hand
    // before the first probe.
    assert!(m.step(&seen).is_empty(), "waits for the hold by hand");
    m.done_by_hand(t0, 2);
    assert!(matches!(m.step(&seen).as_slice(), [Do::Probe(_)]));
    assert_eq!(m.stop(), vec![Do::CancelProbe]);
    assert!(m.stop().is_empty(), "once");
}

/// Integration (round 3): "Measure this hold" takes its frames through the
/// stillness probe's own path (one function, `send_probe_run`): its probe
/// is a test run of one focus position at one shutter (the long first), the
/// request every host accepts, with the groups' detail asked for beside.
#[test]
fn a_measure_takes_its_frames_through_the_probes_one_path() {
    use crate::capture_client::{Connection, Snapshot};
    use crate::capture_workspace::CaptureWorkspace;
    use strehl_capture::session::{Command, PositionsKind};
    let state = json!({"camera_revision":4,"plan_revision":3,"sequence_id":2,"phase":"ready",
        "connected":true,"busy":false,"editable":true,"position":37556,
        "plan":{"start":37100,"end":37764,"step":7,"settle_ms":500,"approach":128,"capture_timeout_s":120},
        "start_set":true,"end_set":true,"planned":96,"shots_per_plane":4,"pixel_shift_options":[1,4],
        "raw_max_bytes":80000000,"storage":{"mode":"host-pc"},
        "exposure":{"iso":100,"shutter":65544,"f_number":560,"f_number_options":[560],
            "mode":"M","writable":true,"iso_options":[100],"shutter_options":[65544,65596]},
        "capabilities":{"test_shot":true,"exposure_check":true,"survey_kind":true,
            "start_keep_power":true,"run_request":true},
        "capture_requests":[]});
    let mut s = Snapshot {
        online: true,
        observed: Some(Instant::now()),
        receiver: json!({"ok":true,"free_bytes":1_000_000_000_000u64}),
        ..Default::default()
    };
    s.set_state(state);
    let dir = tempfile::tempdir().unwrap();
    let mut ws = CaptureWorkspace::new(Some(dir.path().join("capture.json")));
    let (connection, inbox) = Connection::detached(s.clone());
    ws.connection = Some(connection);
    ws.engine = Some(dir.path().join("strehl.exe"));
    ws.pass.facts.busiest = Some(37556);
    let powers = dir.path().join("probe-powers.json");
    ws.hold_measure_do(&s, vec![Do::Probe(powers.clone())]);
    assert!(
        ws.pass.facts.stillness_wanted,
        "the measure asked for the probe"
    );
    assert_eq!(ws.still_probe_powers.as_ref(), Some(&powers));
    ws.poll_tools();
    let request = inbox.command().expect("the probe's first run is sent");
    match request.command {
        Command::CapturePositions {
            kind: PositionsKind::Test,
            positions,
            shutters: Some(shutters),
            ..
        } => {
            assert_eq!(positions, vec![37556], "one focus position");
            assert_eq!(
                shutters,
                vec![65544],
                "the long exposure first, one shutter"
            );
        }
        other => panic!("{other:?}"),
    }
    assert!(ws.still_probe.running());
}

/// Root's ruling on the order: a stand that settles slowly after a release
/// (the furnace night: more than fourteen minutes). Measured released
/// first, the only held phase follows a release and is still rising: no
/// baseline, "inconclusive" (failing first: the order as first built).
/// Measured held first, the first held phase is the baseline and the loss
/// is read.
#[test]
fn held_first_reads_the_loss_where_released_first_has_no_baseline() {
    let model = |held: bool, since: Option<f64>| {
        if !held {
            (0.93, 0.95)
        } else {
            let v = since.map_or(1.0, |s| 1.0 - 0.1 * (-s / 300.0).exp());
            (v, v)
        }
    };
    let (old, _) = run_model("command", Phase::Released, &model);
    let c = old.comparison.as_ref().unwrap();
    assert_eq!(c.verdict, Verdict::Inconclusive, "{:?}", c.lines);
    let (new, _) = run_model("command", Phase::Held, &model);
    let c = new.comparison.as_ref().unwrap();
    assert_eq!(c.verdict, Verdict::Helps, "{:?}", c.lines);
    assert!((c.arms[0].kept[1] - 0.93).abs() < 0.02, "{:?}", c.arms[0]);
    assert_eq!(c.speed.as_deref(), Some("fast"), "{:?}", c.lines);
}

/// Final review: the control interface's account of the time left counts a
/// held phase at its own length (its settle wait and five minutes), as the
/// stage machine runs it. Failed first: a held phase read 0 s left once
/// five minutes had passed, its settle wait still to run, and the whole
/// measure left out both settle waits.
#[test]
fn public_time_left_counts_the_held_phases_settle() {
    let mut e = entry("command");
    e.settle_s = 120;
    let t0 = Instant::now();
    let mut m = HoldMeasure::in_dir(&e, std::env::temp_dir().join("strehl-never-made"));
    let full = 3 * 300 + 2 * 120;
    assert_eq!(m.public(t0)["left_seconds"], json!(full));
    m.stage = Stage::Measuring;
    m.phases.push(PhaseRec {
        kind: Phase::Held,
        since: t0,
        start_ms: 0,
        probes: Vec::new(),
    });
    let v = m.public(t0 + Duration::from_secs(330));
    assert_eq!(v["phase"]["left_seconds"], json!(90.0), "{v}");
    assert_eq!(v["left_seconds"], json!(90 + 300 + 420), "{v}");
}

/// Final review: an `ask` hold set in its quiet state by hand and then
/// stopped in its held phase is still in that state: the measure says it
/// can be put back, as it does when it finishes held. Failed first: only a
/// finished measure said so.
#[test]
fn a_stopped_ask_measure_in_its_held_phase_says_put_it_back() {
    let t0 = Instant::now();
    let mut m = HoldMeasure::in_dir(
        &entry("ask"),
        std::env::temp_dir().join("strehl-never-made"),
    );
    m.stage = Stage::Measuring;
    m.phases.push(PhaseRec {
        kind: Phase::Held,
        since: t0,
        start_ms: 0,
        probes: Vec::new(),
    });
    assert!(m.stop().is_empty(), "nothing was applied by the host");
    let lines = m.view(t0).lines;
    assert!(
        lines.iter().any(|l| l == "You can put Heating back now."),
        "{lines:?}"
    );
    // Stopped in a released phase: nothing to put back.
    let mut m = HoldMeasure::in_dir(
        &entry("ask"),
        std::env::temp_dir().join("strehl-never-made"),
    );
    m.stage = Stage::Measuring;
    m.phases.push(PhaseRec {
        kind: Phase::Released,
        since: t0,
        start_ms: 0,
        probes: Vec::new(),
    });
    m.stop();
    assert!(
        !m.view(t0)
            .lines
            .iter()
            .any(|l| l.contains("put Heating back"))
    );
}

/// Lane hold-state: the desktop that applied a measure's hold was lost:
/// the measure ends with what it measured and says the state is unknown.
#[test]
fn a_measure_whose_desktop_was_lost_says_its_state_is_unknown() {
    let active = vec![super::super::holds::Active {
        name: "Heating".into(),
        route: "command".into(),
        state: "unknown".into(),
        standing: true,
        ..Default::default()
    }];
    let seen = HoldSeen::of(&active, "Heating").unwrap();
    assert!(!seen.held);
    assert_eq!(
        seen.lost.as_deref(),
        Some("Heating: its desktop was lost, state unknown")
    );
}
