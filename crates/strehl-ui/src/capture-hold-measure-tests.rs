//! Lane c8b: "Measure this hold"'s stages on what the workspace sees.
use super::*;
use serde_json::json;

fn entry(route: &str) -> Entry {
    Entry {
        name: "Heating".into(),
        route: route.into(),
        line: (route == "ask").then(|| "Heating off?".into()),
        ..Entry::default()
    }
}
fn probe(at_ms: u64, b2: f64) -> Value {
    json!({"kind":"stillness-probe","measured_unix_ms":at_ms,"captured_unix_ms":at_ms,
        "probe":{"kept":[0.99,b2],"kept_err":[0.007,0.01],"inconclusive":false,"blur_px":0.1}})
}
struct World {
    t0: Instant,
    ms0: u64,
    last: Option<Value>,
    hold: Option<HoldSeen>,
}
impl World {
    fn seen(&self, at: Duration, probe_free: bool) -> Seen<'_> {
        Seen {
            now: self.t0 + at,
            now_ms: self.ms0 + at.as_millis() as u64,
            probe_free,
            probe: self.last.as_ref(),
            probe_failed: None,
            hold: self.hold.clone(),
        }
    }
}
/// Runs a measure with probes every 33 s: released reads `released`, held
/// reads `held`. Returns the measure and every action asked.
fn run(route: &str, released: f64, held: f64) -> (HoldMeasure, Vec<Do>) {
    let mut m = HoldMeasure::new(&entry(route));
    let mut w = World {
        t0: Instant::now(),
        ms0: 1_000_000,
        last: None,
        hold: None,
    };
    let mut all = Vec::new();
    // Nothing happens before Start (the first phase must see the
    // disturbance; the user starts it).
    assert!(m.step(&w.seen(Duration::ZERO, true)).is_empty());
    m.start(w.t0);
    let mut t = Duration::ZERO;
    let step = Duration::from_secs(33);
    for _ in 0..200 {
        let todo = m.step(&w.seen(t, true));
        for d in &todo {
            match d {
                Do::Probe => {
                    // The probe runs for 33 s, then its reading lands.
                    t += step;
                    let held_now = matches!(m.stage, Stage::Held);
                    w.last = Some(probe(
                        w.ms0 + t.as_millis() as u64,
                        if held_now { held } else { released },
                    ));
                }
                Do::Stand => {
                    w.hold = Some(HoldSeen {
                        held: true,
                        held_at_ms: Some(w.ms0 + t.as_millis() as u64),
                        lost: None,
                    })
                }
                Do::Release => w.hold = None,
            }
        }
        all.extend(todo);
        if m.stage == Stage::ByHand {
            m.held_by_hand(w.t0 + t, w.ms0 + t.as_millis() as u64);
        }
        if !m.running() {
            break;
        }
        t += Duration::from_millis(200);
    }
    (m, all)
}

#[test]
fn a_measure_runs_released_then_held_and_releases_what_it_applied() {
    let (m, all) = run("command", 0.89, 0.98);
    assert_eq!(m.stage, Stage::Done);
    let released = m
        .probes
        .iter()
        .filter(|p| p.phase == Phase::Released)
        .count();
    let held = m.probes.len() - released;
    // Five minutes at 33 s a probe: back to back, 9 or 10 a phase.
    assert!((9..=10).contains(&released), "{released}");
    assert!((9..=10).contains(&held), "{held}");
    assert_eq!(all.iter().filter(|d| **d == Do::Stand).count(), 1);
    assert_eq!(all.iter().filter(|d| **d == Do::Release).count(), 1);
    assert_eq!(all.last(), Some(&Do::Release), "released at the end");
    let r = m.result.as_ref().unwrap();
    assert_eq!(r.verdict, stillness_hold::Verdict::Helps);
    let v = m.view(Instant::now());
    assert!(!v.running && !v.failed && !v.lines.is_empty());
}

#[test]
fn a_hold_that_changes_nothing_reads_no_measurable_difference() {
    let (m, _) = run("outlet", 0.98, 0.98);
    assert_eq!(
        m.result.unwrap().verdict,
        stillness_hold::Verdict::NoDifference
    );
}

#[test]
fn an_ask_hold_is_applied_by_hand_and_nothing_is_sent_to_the_host() {
    let (m, all) = run("ask", 0.9, 0.98);
    assert_eq!(m.stage, Stage::Done);
    assert!(!all.iter().any(|d| matches!(d, Do::Stand | Do::Release)));
    assert!(
        m.view(Instant::now())
            .lines
            .iter()
            .any(|l| l.contains("put Heating back"))
    );
}

#[test]
fn a_hold_that_cannot_be_applied_fails_the_measure_and_is_released() {
    let mut m = HoldMeasure::new(&entry("command"));
    let t0 = Instant::now();
    m.start(t0);
    let seen = |at: u64, hold: Option<HoldSeen>| Seen {
        now: t0 + Duration::from_secs(at),
        now_ms: 1_000_000 + at * 1000,
        probe_free: true,
        probe: None,
        probe_failed: None,
        hold,
    };
    // Past the released phase with no reading at all: three failed probes
    // in a row end it first (control: the failure is counted).
    assert_eq!(m.step(&seen(1, None)), vec![Do::Probe]);
    let _ = m.step(&seen(2, None));
    let _ = m.step(&seen(3, None));
    let todo = m.step(&seen(4, None));
    assert_eq!(m.stage, Stage::Failed, "{todo:?}");
    // A hold the host could not apply.
    let mut m = HoldMeasure::new(&entry("command"));
    m.start(t0);
    m.stage = Stage::Released;
    m.phase_since = Some(t0);
    let todo = m.step(&seen(301, None));
    assert_eq!(todo, vec![Do::Stand]);
    let lost = HoldSeen {
        held: false,
        held_at_ms: None,
        lost: Some("Heating could not be applied: `hold` exited with 3".into()),
    };
    let todo = m.step(&seen(302, Some(lost)));
    assert_eq!(todo, vec![Do::Release]);
    assert_eq!(m.stage, Stage::Failed);
    assert!(
        m.view(Instant::now())
            .lines
            .iter()
            .any(|l| l.contains("exited with 3"))
    );
}

#[test]
fn stopping_a_measure_releases_only_what_it_applied() {
    let mut m = HoldMeasure::new(&entry("command"));
    m.start(Instant::now());
    assert!(m.stop().is_empty(), "nothing applied yet");
    let (mut m, _) = run("command", 0.9, 0.98);
    assert!(m.stop().is_empty(), "already released at its end");
}
