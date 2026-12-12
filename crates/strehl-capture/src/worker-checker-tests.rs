//! Lane capture-fixes, defect 1: error correction and a checker on a busy
//! PC. The rig's step 8 of 2026-12-11 (stack-1797027339439-3769), replayed
//! on the simulated PC camera: five planes, a two-group highlight ladder on
//! planes 1, 3 and 5, the groups taken when the rig took them, and a checker
//! that checks every group one at a time, as slowly as it did there.
use super::*;
use crate::backend::sim::{Fail, PcSim, SlowChecker};

/// A unit of the replay: one second of the rig. Plane 2's check arrives
/// about 1.1 units after the host asks for it at the start of plane 4,
/// 15.4 units after its group, so a unit is long enough that the host's
/// timing under a busy test run does not move the ask past it.
const UNIT: Duration = Duration::from_millis(80);

/// When the rig's eleven groups were taken (s from the first; events.jsonl
/// of stack-1797027339439-3769): plane 1 and its two highlight groups,
/// plane 2, plane 3 and its two, plane 4, plane 5 and its two.
const RIG_AT: [f64; 11] = [
    0.00, 4.08, 8.10, 15.39, 22.69, 26.86, 30.73, 38.18, 45.49, 49.54, 53.56,
];

/// The checker's times for the first four groups on the rig (its log, in
/// rig-day2.md), repeated: 2.5 to 11 s a group, against 0.2-0.4 s unloaded.
const RIG_TOOK: [f64; 4] = [7.26, 2.76, 8.88, 11.16];

/// The rig's checker: RAWs on the PC 1.2 s after their group (1.1-1.3 s
/// measured), its verdict relayed 0.5 s after its check.
fn rig_checker(took: &[f64], dies_after: Option<usize>) -> SlowChecker {
    SlowChecker {
        unit: UNIT,
        at: RIG_AT.to_vec(),
        durable: 1.2,
        took: took.to_vec(),
        relay: 0.5,
        dies_after,
        taken: Vec::new(),
        base_first: None,
    }
}

/// Which of the rig's groups are base groups (plane 4's retake, the twelfth,
/// is one too: the list repeats).
const RIG_BASE: [bool; 11] = [
    true, false, false, true, true, false, false, true, true, false, false,
];

struct Replay {
    camera: PcSim,
    shared: Shared,
    events: Vec<Value>,
    /// Every distinct message the state showed during the capture.
    messages: Vec<String>,
    /// The replay's unit (one rig second).
    unit: Duration,
}

impl Replay {
    /// The rig's stack with `checker`; plane 4's first group fails its
    /// check and asks for a retake. Error correction's waits in units.
    fn run(checker: SlowChecker) -> Self {
        Self::run_with(checker, 5, vec![((4, 1), Fail::Retake)])
    }
    /// `planes` planes in the rig's pattern (a two-group ladder on every
    /// odd plane), failing as `fail` says.
    fn run_with(checker: SlowChecker, planes: u16, fail: Vec<((u64, usize), Fail)>) -> Self {
        let unit = checker.unit;
        let temp = tempfile::tempdir().unwrap();
        let shared: Shared = Arc::new(Mutex::new(Snapshot {
            error_correction: true,
            max_retakes: 2,
            ..Snapshot::default()
        }));
        let mut camera = PcSim::new(fail);
        camera.checker = Some(checker);
        let plan = Plan {
            start: 60000,
            end: 60000 + planes - 1,
            step: 1,
            highlight: Some(crate::model::Highlight {
                shorter: Some(65541),
                react: true,
                ..crate::model::Highlight::single(393226, 2, 1, u32::from(planes), 4)
            }),
            ..Plan::default()
        };
        TEST_VERDICT_WAITS.set(Some((unit * 15, unit * 60)));
        // What the phone page and the desktop would read, sampled.
        let done = Arc::new(std::sync::atomic::AtomicBool::new(false));
        let sampler = {
            let (shared, done) = (shared.clone(), done.clone());
            thread::spawn(move || {
                let mut seen: Vec<String> = Vec::new();
                while !done.load(Ordering::SeqCst) {
                    let m = shared.lock().unwrap().message.clone();
                    if seen.last() != Some(&m) {
                        seen.push(m);
                    }
                    thread::sleep(Duration::from_millis(5));
                }
                seen
            })
        };
        let result = capture(
            &mut camera,
            &shared,
            &AtomicU8::new(RUN),
            plan,
            temp.path().into(),
            None,
            None,
        );
        TEST_VERDICT_WAITS.set(None);
        done.store(true, Ordering::SeqCst);
        let messages = sampler.join().unwrap();
        result.unwrap();
        let run = shared.lock().unwrap().journal.clone().unwrap();
        let events = std::fs::read_to_string(run.join("events.jsonl"))
            .unwrap()
            .lines()
            .map(|l| serde_json::from_str(l).unwrap())
            .collect();
        Self {
            camera,
            shared,
            events,
            messages,
            unit,
        }
    }
    fn named(&self, event: &str) -> Vec<&Value> {
        self.events.iter().filter(|e| e["event"] == event).collect()
    }
    /// Rig seconds from group `index`'s record to `event`'s.
    fn after_group(&self, index: usize, event: &Value) -> f64 {
        let groups = self.named("capture_buffered");
        let ms = event["unix_ms"].as_u64().unwrap() - groups[index]["unix_ms"].as_u64().unwrap();
        ms as f64 / self.unit.as_millis() as f64
    }
    /// Rig seconds from the last check reaching the PC's receiver (the
    /// simulated checker's own times) to `event`.
    fn after_last_check(&self, event: &Value) -> f64 {
        let sim = self.camera.checker.as_ref().unwrap();
        let last = (0..sim.taken.len())
            .filter_map(|i| sim.ready(i))
            .max()
            .unwrap();
        let groups = self.named("capture_buffered");
        let event_rig = (event["unix_ms"].as_u64().unwrap()
            - groups[0]["unix_ms"].as_u64().unwrap()) as f64
            / self.unit.as_millis() as f64;
        event_rig - last.duration_since(sim.taken[0]).as_secs_f64() / self.unit.as_secs_f64()
    }
}

/// The rig's pattern over `planes` planes: every two planes, one with a
/// two-group ladder and a plain one (the rig's times, 22.69 s a pair), the
/// checker's logged times multiplied by `load`, base groups first unless
/// `in_order`. One rig second is `unit`.
fn long_checker(planes: usize, load: f64, unit: Duration, in_order: bool) -> SlowChecker {
    const PAIR: [f64; 4] = [0.00, 4.08, 8.10, 15.39];
    let at = (0..planes.div_ceil(2))
        .flat_map(|p| PAIR.map(|t| p as f64 * 22.69 + t))
        .collect();
    SlowChecker {
        unit,
        at,
        durable: 1.2,
        took: RIG_TOOK.iter().map(|t| t * load).collect(),
        relay: 0.5,
        dies_after: None,
        taken: Vec::new(),
        base_first: (!in_order).then(|| vec![true, false, false, true]),
    }
}

/// The rig's sequence: the checker reaches plane 2's group only after
/// plane 1's group and its two highlight groups, and its check of it
/// arrives about 16 s after the group. Error correction stays on: the PC
/// is seen checking the run's other groups, so its checks are awaited,
/// plane 4's failed group is retaken, and the journal says each wait that
/// went past 15 s.
#[test]
fn a_checker_slowed_as_on_the_rig_keeps_error_correction_on() {
    let replay = Replay::run(rig_checker(&RIG_TOOK, None));
    let off = replay.named("error_correction_off");
    assert!(off.is_empty(), "error correction went off: {off:?}");
    assert_eq!(replay.camera.tries(4), 2, "plane 4 was retaken");
    assert_eq!(replay.named("retake_intent").len(), 1);
    // Checks that came after 15 s were awaited, each said once: plane 2's
    // when the host asks for it in the 1.1 s before it arrives (the rig's
    // case; timing alone decides it here), and plane 4's and its retake's,
    // which come 20 s and more after their groups.
    let waited = replay.named("check_awaited");
    assert!(
        waited.iter().any(|e| e["data"]["group"] == "ptp-sim-8"),
        "{waited:?}"
    );
    for e in &waited {
        let d = &e["data"];
        // In rig seconds, for the record.
        println!(
            "check_awaited {} ordinal {} for {}: waited {:.1}, last check {:.1} before",
            d["group"],
            d["ordinal"],
            d["for"],
            d["waited_s"].as_f64().unwrap() / UNIT.as_secs_f64(),
            d["last_check_s"].as_f64().unwrap() / UNIT.as_secs_f64()
        );
    }
    let retake = replay.named("retake_intent")[0];
    println!(
        "plane 4 retaken {:.1} after its group",
        replay.after_group(7, retake)
    );
    // The wait at the end that went past 15 s was said, with its bound.
    let slow: Vec<&String> = replay
        .messages
        .iter()
        .filter(|m| m.contains("the PC is checking slowly"))
        .collect();
    println!("{:?}", slow.first());
    assert!(!slow.is_empty(), "{:?}", replay.messages);
    let s = replay.shared.lock().unwrap().clone();
    assert_eq!(s.phase, Phase::Complete);
    assert_eq!(s.error_correction_off, None);
}

/// A checker that stops after plane 1's group: error correction still goes
/// off, once no check has come for `VERDICT_BEHIND` while plane 2's was
/// pending (here 60 s after plane 2's group), and the capture is not held
/// for it; the owner is told why, in the state and the last message.
#[test]
fn a_checker_that_stops_is_still_given_up_on() {
    let replay = Replay::run(rig_checker(&RIG_TOOK, Some(1)));
    let off = replay.named("error_correction_off");
    assert_eq!(off.len(), 1, "{off:?}");
    assert_eq!(off[0]["data"]["ordinal"], 1, "plane 2's check");
    let after = replay.after_last_check(off[0]);
    // In rig seconds, for the record.
    println!(
        "off {after:.1} after the last check arrived, {:.1} after plane 2's group: {}",
        replay.after_group(3, off[0]),
        off[0]["data"]
    );
    // 60 s with no new check, the host reading once a plane (here at most
    // 15.4 s apart) and once a second at the end.
    assert!((55.0..60.0 + 2.0 * 15.4).contains(&after), "{after}");
    assert_eq!(replay.camera.tries(4), 1, "no retake once it is off");
    let s = replay.shared.lock().unwrap().clone();
    assert_eq!(s.phase, Phase::Complete);
    let told = s.error_correction_off.expect("the state says so");
    assert_eq!(told.plane, 2);
    assert!(told.reason.contains("stopped checking"), "{told:?}");
    assert!(
        s.message.contains("error correction went off at plane 2"),
        "{}",
        s.message
    );
}

/// The root's ruling of 2026-12-11: the checker takes base groups first. The
/// rig's stack and load again: error correction stays on and plane 4 is
/// retaken; the highlight groups' checks come after, so the host waits for
/// the reactions' checks at the end, says so with its bound, and gives up
/// on any not in within 60 s, which is recorded and retakes nothing.
#[test]
fn base_groups_first_on_the_rig_keep_retakes_and_let_reactions_wait() {
    let mut checker = rig_checker(&RIG_TOOK, None);
    checker.base_first = Some(RIG_BASE.to_vec());
    let replay = Replay::run(checker);
    assert!(replay.named("error_correction_off").is_empty());
    assert_eq!(replay.camera.tries(4), 2, "plane 4 was retaken");
    for e in replay.named("check_awaited") {
        let d = &e["data"];
        println!(
            "check_awaited {} for {}: waited {:.1}",
            d["group"],
            d["for"],
            d["waited_s"].as_f64().unwrap() / UNIT.as_secs_f64()
        );
    }
    let reactions = replay.named("highlight_reaction");
    for e in &reactions {
        println!("highlight_reaction {}", e["data"]);
    }
    // A reaction given up is recorded with why; none takes a group.
    assert!(
        reactions
            .iter()
            .all(|e| e["data"]["shorter"].is_null() && e["data"]["reason"].is_string()),
        "{reactions:?}"
    );
    let slow: Vec<&String> = replay
        .messages
        .iter()
        .filter(|m| m.contains("the PC is checking slowly"))
        .collect();
    println!("{slow:?}");
    assert!(
        slow.iter()
            .any(|m| m.starts_with("Checking the last highlight groups")),
        "{:?}",
        replay.messages
    );
    let s = replay.shared.lock().unwrap().clone();
    assert_eq!(s.phase, Phase::Complete);
    assert_eq!(s.error_correction_off, None);
}

/// The control: a prompt checker (0.1 s a group). Nothing is awaited past
/// 15 s, nothing is said, and the host asks the PC only what it asked
/// before this lane: base groups and the shortest highlight groups whose
/// reactions it awaits, never a ladder's first highlight group.
#[test]
fn a_prompt_checker_is_asked_as_before() {
    let replay = Replay::run(rig_checker(&[0.1], None));
    assert!(replay.named("error_correction_off").is_empty());
    assert!(replay.named("check_awaited").is_empty());
    assert_eq!(replay.camera.tries(4), 2);
    let first_rungs = ["ptp-sim-2", "ptp-sim-6", "ptp-sim-10"];
    assert!(
        replay
            .camera
            .asked
            .iter()
            .all(|g| !first_rungs.contains(&g.as_str())),
        "{:?}",
        replay.camera.asked
    );
    let s = replay.shared.lock().unwrap().clone();
    assert_eq!(s.error_correction_off, None);
    assert!(!s.message.contains("error correction"), "{}", s.message);
    assert!(
        replay
            .messages
            .iter()
            .all(|m| !m.contains("checking slowly")),
        "{:?}",
        replay.messages
    );
}

/// The review of 2026-12-11 (`reviews/capture-fixes/host-rule-sim.py`): with
/// base groups first and the rig's load sustained over 100 planes, error
/// correction went off at plane 94 with 5 % more load (old highlight groups
/// were not asked about) and at plane 20 with 10 % more (a ladder plane,
/// 15.4 s, outlasts the 15 s window), the checker working all along. The
/// root's ruling: lateness never turns error correction off.
fn long_stack_keeps_error_correction_on(load: f64) {
    let unit = Duration::from_millis(25);
    let replay = Replay::run_with(long_checker(100, load, unit, false), 100, vec![]);
    let off = replay.named("error_correction_off");
    let worst = replay
        .named("check_awaited")
        .iter()
        .filter(|e| e["data"]["for"] == "error correction")
        .map(|e| e["data"]["waited_s"].as_f64().unwrap() / unit.as_secs_f64())
        .fold(0.0, f64::max);
    println!(
        "load {load}: {} base checks awaited past 15 s, the worst {worst:.1} rig-s; off: {off:?}",
        replay.named("check_awaited").len()
    );
    assert!(off.is_empty(), "load {load}: {off:?}");
    assert!(replay.named("check_unanswered").is_empty());
    let s = replay.shared.lock().unwrap().clone();
    assert_eq!((s.phase, s.completed), (Phase::Complete, 100));
    assert_eq!(s.error_correction_off, None);
}

#[test]
fn five_percent_more_load_never_turns_error_correction_off() {
    long_stack_keeps_error_correction_on(1.05);
}

#[test]
fn ten_percent_more_load_never_turns_error_correction_off() {
    long_stack_keeps_error_correction_on(1.10);
}

/// The control of the two above: the same stack at 10 % more load, the
/// checker killed after 60 checks. Error correction goes off once, said,
/// within the bound: no new check seen for 60 s, the host reading once a
/// plane, so at most one read after the last check arrived for the host to
/// see it and one after the 60 s (each at most a pair of planes here).
#[test]
fn a_checker_killed_in_a_long_stack_is_still_given_up_on() {
    let unit = Duration::from_millis(25);
    let mut checker = long_checker(100, 1.10, unit, false);
    checker.dies_after = Some(60);
    let replay = Replay::run_with(checker, 100, vec![]);
    let off = replay.named("error_correction_off");
    assert_eq!(off.len(), 1, "{off:?}");
    let after = replay.after_last_check(off[0]);
    println!(
        "off {after:.1} rig-s after the last check arrived: {}",
        off[0]["data"]
    );
    assert!((55.0..60.0 + 2.0 * 22.69).contains(&after), "{after}");
    assert!(
        off[0]["data"]["reason"]
            .as_str()
            .unwrap()
            .contains("stopped checking"),
        "{}",
        off[0]["data"]
    );
    assert!(replay.shared.lock().unwrap().error_correction_off.is_some());
}

/// A verdict that arrives late affects only its own plane. In the order
/// taken, the rig's load over 30 planes puts base checks further behind
/// every plane (plane 14's 60 s late, where error correction used to go
/// off). Plane 20's failed check arrives more than 60 s after its group and
/// is still used: the plane is retaken as any deferred retake is. At the
/// end the last planes' checks do not come within 60 s of their groups:
/// each such plane is recorded as not checked in time, error correction is
/// not said to have gone off, and the end message says how many.
#[test]
fn a_late_verdict_retakes_its_own_plane_and_late_ones_at_the_end_are_recorded() {
    let unit = Duration::from_millis(25);
    let replay = Replay::run_with(
        long_checker(30, 1.0, unit, true),
        30,
        vec![((20, 1), Fail::Retake)],
    );
    assert!(replay.named("error_correction_off").is_empty());
    assert_eq!(replay.camera.tries(20), 2, "plane 20 was retaken");
    let intent = replay.named("retake_intent")[0];
    let late = replay.after_group(39, intent);
    println!("plane 20 retaken {late:.1} rig-s after its group");
    assert!(late > 60.0, "{late}");
    let unchecked = replay.named("check_unanswered");
    for e in &unchecked {
        println!("check_unanswered {}", e["data"]);
    }
    assert!(!unchecked.is_empty());
    let s = replay.shared.lock().unwrap().clone();
    assert_eq!(s.error_correction_off, None);
    assert!(
        s.message.contains(&format!(
            "{} not checked in time",
            if unchecked.len() == 1 {
                "1 plane was".to_owned()
            } else {
                format!("{} planes were", unchecked.len())
            }
        )),
        "{}",
        s.message
    );
}
