//! Lane c8b: "Measure this hold"'s stages on what the workspace sees, the
//! rework's phases at one shutter (released, held, released).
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
    let dir = std::env::temp_dir().join(format!(
        "strehl-hold-measure-test-{}-{}-{route}-{}",
        std::process::id(),
        unix_ms(),
        (released.0 * 1000.0) as u32
    ));
    let mut m = HoldMeasure::in_dir(&entry(route), dir);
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
                    let held = hold.as_ref().is_some_and(|h| h.held)
                        || (route == "ask" && m.phases.len() == 2);
                    let (l, s) = if held { (1.0, 1.0) } else { released };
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
            }
        }
        all.extend(todo);
        if m.stage == Stage::ByHand {
            m.done_by_hand(t0 + t, ms0 + t.as_millis() as u64);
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
fn a_measure_runs_released_held_released_and_finds_a_shared_loss() {
    let (m, all) = run("command", (0.89, 0.88));
    assert_eq!(m.stage, Stage::Done, "{:?}", m.error);
    assert_eq!(m.phases.len(), 3);
    for p in &m.phases {
        assert!((9..=10).contains(&p.probes.len()), "{}", p.probes.len());
    }
    assert_eq!(all.iter().filter(|d| **d == Do::Stand).count(), 1);
    assert_eq!(all.iter().filter(|d| **d == Do::Release).count(), 1);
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
    // Three probes that never read end it (control: each is counted).
    assert!(matches!(
        m.step(&seen(1, None, true)).as_slice(),
        [Do::Probe(_)]
    ));
    let _ = m.step(&seen(2, None, true));
    let _ = m.step(&seen(3, None, true));
    assert_eq!(m.stage, Stage::Measuring, "two failures do not end it");
    let _ = m.step(&seen(4, None, true));
    assert_eq!(m.stage, Stage::Failed);
    // The host could not apply it: released, failed.
    let dir = std::env::temp_dir().join(format!("strehl-hold-measure-test-fail2-{}", unix_ms()));
    let mut m = HoldMeasure::in_dir(&entry("command"), dir);
    m.start(t0, 1_000_000);
    m.phases[0].since = t0 - PHASE;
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
