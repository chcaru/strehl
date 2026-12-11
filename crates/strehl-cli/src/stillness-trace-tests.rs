use super::*;
use serde_json::{Value, json};

/// 2026-12-10 02:00:00 UTC.
const T0: u64 = 1_796_868_000_000;

struct Rng(u64);
impl Rng {
    /// Uniform in [-1, 1).
    fn u(&mut self) -> f64 {
        self.0 ^= self.0 << 13;
        self.0 ^= self.0 >> 7;
        self.0 ^= self.0 << 17;
        2.0 * ((self.0 >> 11) as f64 / (1u64 << 53) as f64) - 1.0
    }
}

const NOMINAL: [[f64; 2]; 3] = [[0.0, -1.0], [1.0, -1.0], [1.0, 0.0]];
/// The mechanism's constant bias, which the per-member median removes.
const BIAS: [[f64; 2]; 3] = [[-0.04, 0.05], [0.12, -0.08], [0.15, 0.3]];

/// A version-1 group: members' positions nominal + bias + `amp` times noise.
fn group(i: usize, rng: &mut Rng, amp: f64) -> Value {
    let members: Vec<Value> = (0..3)
        .map(|k| {
            let pos = [
                NOMINAL[k][0] + BIAS[k][0] + amp * rng.u(),
                NOMINAL[k][1] + BIAS[k][1] + amp * rng.u(),
            ];
            let off = [NOMINAL[k][0] as i64, NOMINAL[k][1] as i64];
            json!({
                "member": k + 2,
                "offset": off,
                "residual": [pos[0] - off[0] as f64, pos[1] - off[1] as f64],
                "position": pos,
                "structure": 0.8,
                "spread": null,
                "gain": 1.0,
            })
        })
        .collect();
    json!({
        "frame": i,
        "plane": i + 1,
        "group_id": format!("ptp-1-{i}"),
        "target": 56500,
        "captured_unix_ms": T0 + 10_000 * i as u64 + 7_000,
        "member1": format!("frame-{:06}.ARW", 4 * i + 1),
        "measured_by": "witness",
        "members": members,
        "witness": null,
        "windows": null,
        "verdict": "assembled",
        "reason": null,
        "members_used": 4,
    })
}

/// `n` groups, noise amplitude `amp(i)`.
fn record(n: usize, seed: u64, amp: impl Fn(usize) -> f64) -> Value {
    let mut rng = Rng(seed);
    let groups: Vec<Value> = (0..n).map(|i| group(i, &mut rng, amp(i))).collect();
    json!({"version": 1, "capture": "C:/nowhere", "groups": groups})
}

fn run(r: &Value, journal: Option<&str>) -> Trace {
    trace_at_offset(r, journal, 0).unwrap()
}

#[test]
fn record_path_replaces_the_extension() {
    assert_eq!(
        record_path(Path::new("C:/out/result.tiff")),
        PathBuf::from("C:/out/result.four-shot-groups.json")
    );
    assert_eq!(
        record_path(Path::new("out/stack")),
        PathBuf::from("out/stack.four-shot-groups.json")
    );
}

#[test]
fn a_planted_step_is_named_and_a_flat_series_is_not() {
    // Failing input first: the same stack with no step names nothing.
    let flat = run(&record(40, 7, |_| 0.08), None);
    assert!(flat.less_still.is_empty(), "{:?}", flat.lines);
    // The finding, then what the trace cannot see and the record read.
    assert_eq!(flat.lines.len(), 3);
    assert!(flat.lines[1].contains("not blur within one exposure"));
    assert!(flat.lines[2].starts_with("Read from the per-group record, version"));
    assert!(
        flat.lines[0].starts_with("Stillness trace: nothing disturbed the stand"),
        "{}",
        flat.lines[0]
    );
    assert!(flat.groups.iter().all(|g| !g.less_still));
    // Exactly constant positions: no spread at all; the floor keeps a
    // rounding-sized excess from being named.
    let still = run(&record(40, 7, |_| 0.0), None);
    assert!(still.less_still.is_empty(), "{:?}", still.lines);
    assert_eq!(still.baseline, Some(0.0));
    assert_eq!(still.limit, Some(FLOOR));

    // Planes 16 to 25 (frames 15-24) shake five times as much.
    let step = run(
        &record(40, 7, |i| if (15..25).contains(&i) { 0.4 } else { 0.08 }),
        None,
    );
    assert_eq!(step.less_still.len(), 1, "{:?}", step.lines);
    let s = &step.less_still[0];
    assert!((15..=17).contains(&s.first_plane), "{s:?}");
    assert!((24..=25).contains(&s.last_plane), "{s:?}");
    assert_eq!(
        s.from_unix_ms,
        Some(T0 + 10_000 * (s.first_plane - 1) + 7_000)
    );
    let l = &step.lines[0];
    assert!(
        l.starts_with(&format!(
            "Planes {} to {} (02:0",
            s.first_plane, s.last_plane
        )),
        "{l}"
    );
    assert!(
        l.contains("were less still: the shots of a group landed"),
        "{l}"
    );
    assert!(l.contains("from their usual places against"), "{l}");
    assert!(step.elsewhere_rms.unwrap() < s.score_rms.unwrap() / 2.0);
}

#[test]
fn a_disturbance_that_moves_every_other_group_is_named_by_the_window() {
    // Frames 20-31: every second group shakes, the others are as still as
    // before (the furnace series' pattern).
    let alt = |i: usize| {
        if (20..32).contains(&i) && i.is_multiple_of(2) {
            0.45
        } else {
            0.08
        }
    };
    let t = run(&record(48, 11, alt), None);
    assert_eq!(t.less_still.len(), 1, "{:?}", t.lines);
    let s = &t.less_still[0];
    assert!(s.first_plane >= 19 && s.last_plane <= 33, "{s:?}");
    // Control: the same number of shaking groups spread over the stack, one
    // in every four, is not a span.
    let spread = |i: usize| if i % 8 == 3 { 0.45 } else { 0.08 };
    let u = run(&record(48, 11, spread), None);
    assert!(u.less_still.is_empty(), "{:?}", u.lines);
}

#[test]
fn unmeasured_groups_are_skipped() {
    let mut r = record(30, 3, |i| if (10..20).contains(&i) { 0.4 } else { 0.08 });
    // Frames 4 and 14: no residual (the gate could not measure them).
    for i in [4, 14] {
        for m in r["groups"][i]["members"].as_array_mut().unwrap() {
            m["residual"] = Value::Null;
            m["position"] = json!([1.0e3, 1.0e3]);
        }
    }
    // Frame 5: one member's position not finite (null).
    r["groups"][5]["members"][0]["position"] = json!([null, 0.0]);
    let t = run(&r, None);
    assert_eq!(t.groups[4].score, None);
    assert_eq!(t.groups[14].score, None);
    assert!(t.groups[5].score.is_some());
    assert!(!t.groups[14].less_still);
    assert_eq!(t.less_still.len(), 1, "{:?}", t.lines);
    // The far-off positions of the unmeasured groups did not move the medians.
    assert!(t.baseline.unwrap() < 0.2, "{:?}", t.baseline);
    // Too few measured groups: nothing judged.
    let few = run(&record(5, 3, |_| 0.1), None);
    assert!(few.limit.is_none() && few.less_still.is_empty());
    assert!(few.lines[0].contains("too few to say"), "{}", few.lines[0]);
    // None measured at all.
    let mut none = record(3, 3, |_| 0.1);
    for g in none["groups"].as_array_mut().unwrap() {
        for m in g["members"].as_array_mut().unwrap() {
            m["residual"] = Value::Null;
        }
    }
    let t = run(&none, None);
    assert!(t.baseline.is_none());
    assert!(t.lines[0].starts_with("Stillness trace: no group's shots could be measured"));
}

/// Version 2: members carry `sigma` and `captured_unix_ms`, the group
/// `member1_captured_unix_ms`.
fn v2(r: &Value, sigma: impl Fn(usize) -> f64) -> Value {
    let mut r = r.clone();
    r["version"] = json!(2);
    for (i, g) in r["groups"].as_array_mut().unwrap().iter_mut().enumerate() {
        let end = g["captured_unix_ms"].as_u64().unwrap();
        g["member1_captured_unix_ms"] = json!(end - 6_000);
        for (k, m) in g["members"].as_array_mut().unwrap().iter_mut().enumerate() {
            m["sigma"] = json!([sigma(i), sigma(i)]);
            m["captured_unix_ms"] = json!(end - 4_000 + 2_000 * k as u64);
        }
        g["witness"] = json!({"pair_shift": [[0.0, 0.0], [0.0, 0.0]], "local_px": 0.1, "pair_members": [[1, 3], [0, 2]]});
    }
    r
}

#[test]
fn version_two_reads_member_times_and_sigmas() {
    let base = record(30, 5, |i| if (10..14).contains(&i) { 0.4 } else { 0.05 });
    // Small stated sigmas: the shaking groups are named.
    let t = run(&v2(&base, |_| 0.01), None);
    assert_eq!(t.record_version, 2);
    assert_eq!(t.groups[0].at_unix_ms, Some(T0 + 1_000));
    let s0 = t.groups[0].sigma.unwrap();
    assert!((s0 - 0.01 * 2f64.sqrt()).abs() < 1e-12, "{s0}");
    assert_eq!(t.less_still.len(), 1, "{:?}", t.lines);
    assert_eq!(
        t.less_still[0].from_unix_ms,
        Some(T0 + 10_000 * (t.less_still[0].first_plane - 1) + 1_000)
    );
    // The same positions stated as too uncertain to tell: nothing named.
    let u = run(
        &v2(&base, |i| if (10..14).contains(&i) { 0.3 } else { 0.01 }),
        None,
    );
    assert!(u.less_still.is_empty(), "{:?}", u.lines);
    // A null sigma (the gate's unmeasurable fit) makes the member
    // unmeasured: its far-off position does not count. Control first: the
    // same position with a sigma reads as a large score.
    let mut w = v2(&base, |_| 0.01);
    w["groups"][0]["members"][2]["position"] = json!([9.5, -3.7]);
    let t = run(&w, None);
    assert!(t.groups[0].score.unwrap() > 3.0, "{:?}", t.groups[0]);
    w["groups"][0]["members"][2]["sigma"] = Value::Null;
    let t = run(&w, None);
    assert!(t.groups[0].score.unwrap() < 0.3, "{:?}", t.groups[0]);
    assert!((t.groups[0].sigma.unwrap() - 0.01 * 2f64.sqrt()).abs() < 1e-12);
    for k in 0..3 {
        w["groups"][1]["members"][k]["sigma"] = Value::Null;
    }
    assert_eq!(run(&w, None).groups[1].score, None);
    // In version 1 there is no sigma: the far-off member counts.
    let mut v = base.clone();
    v["groups"][0]["members"][2]["position"] = json!([9.5, -3.7]);
    assert!(run(&v, None).groups[0].score.unwrap() > 3.0);
    // Version 1 has no sigma.
    assert!(run(&base, None).groups.iter().all(|g| g.sigma.is_none()));
}

fn ev(seq: u64, ms: u64, event: &str, data: Value) -> String {
    json!({"data": data, "event": event, "sequence": seq, "unix_ms": ms}).to_string()
}

#[test]
fn journal_spans_and_marks() {
    let j = [
        ev(1, T0 - 60_000, "created", json!({})),
        ev(2, T0 - 30_000, "hold_applied", json!({"name": "Heating", "route": "command", "on": "host", "held_at_unix_ms": T0 - 30_000, "outcome": "held", "on_fail": "stop"})),
        ev(3, T0 - 25_000, "hold_applied", json!({"name": "Pump", "route": "outlet", "held_at_unix_ms": T0 - 25_000, "outcome": "failed", "on_fail": "continue", "failure": "no plug"})),
        ev(4, T0 - 25_000, "hold_marked", json!({"name": "Pump", "from_plane": 1, "reason": "failed"})),
        ev(5, T0 - 1_000, "holds_settled", json!({"settled_at_unix_ms": T0 - 1_000, "holds": ["Heating"]})),
        "not json".to_string(),
        ev(6, T0 + 195_000, "hold_marked", json!({"name": "Heating", "from_plane": 20, "reason": "cap"})),
        ev(7, T0 + 300_000, "hold_released", json!({"name": "Heating", "route": "command", "held_at_unix_ms": T0 - 30_000, "settled_at_unix_ms": T0 - 1_000, "released_at_unix_ms": T0 + 194_000, "ended": "cap", "outcome": "held"})),
        ev(8, T0 + 300_000, "hold_released", json!({"name": "Pump", "route": "outlet", "held_at_unix_ms": T0 - 25_000, "settled_at_unix_ms": null, "released_at_unix_ms": T0 - 25_000, "ended": "capture_end", "outcome": "failed"})),
    ]
    .join("\n");
    let r = record(30, 9, |_| 0.08);
    let t = run(&r, Some(&j));
    assert_eq!(t.spans.len(), 1, "{:?}", t.spans);
    let h = &t.spans[0];
    assert_eq!(h.name, "Heating");
    assert_eq!(h.from_unix_ms, T0 - 30_000);
    assert_eq!(h.settled_unix_ms, Some(T0 - 1_000));
    assert_eq!(h.to_unix_ms, Some(T0 + 194_000));
    assert_eq!(h.ended.as_deref(), Some("cap"));
    assert!(!h.release_failed);
    assert_eq!(t.marks.len(), 2);
    assert_eq!(
        t.marks[1],
        TraceMark {
            name: "Heating".into(),
            from_plane: Some(20),
            reason: "cap".into(),
            at_unix_ms: Some(T0 + 195_000)
        }
    );
    assert!(
        t.lines.iter().any(|l| l
            == "Held by Heating from plane 1; marked from plane 20 (cap); released at 02:03 (cap)"),
        "{:?}",
        t.lines
    );
    assert!(
        t.lines
            .iter()
            .any(|l| l == "Not held by Pump: marked from plane 1 (failed)"),
        "{:?}",
        t.lines
    );
    // Without the journal: no spans, no marks, one finding line (and the
    // two standing ones).
    let n = run(&r, None);
    assert!(n.spans.is_empty() && n.marks.is_empty());
    assert_eq!(n.lines.len(), 3);
}

#[test]
fn a_failed_release_and_a_span_that_overlaps_the_disturbance() {
    let j = [
        ev(1, T0, "hold_applied", json!({"name": "Fan", "route": "ask", "held_at_unix_ms": T0, "outcome": "reminder", "on_fail": "continue"})),
        ev(2, T0 + 500_000, "hold_release_failed", json!({"name": "Fan", "route": "ask", "held_at_unix_ms": T0, "settled_at_unix_ms": null, "released_at_unix_ms": null, "ended": null, "outcome": "reminder", "release_failure": "exit 1", "retrying": true})),
    ]
    .join("\n");
    let r = record(40, 13, |i| if (15..25).contains(&i) { 0.4 } else { 0.08 });
    let t = run(&r, Some(&j));
    assert_eq!(t.spans[0].ended.as_deref(), Some("release_failed"));
    assert!(t.spans[0].release_failed);
    assert_eq!(t.less_still.len(), 1);
    assert!(t.lines[0].ends_with(", with Fan held"), "{}", t.lines[0]);
    assert!(
        t.lines
            .iter()
            .any(|l| l == "Held by Fan from plane 1; its release failed"),
        "{:?}",
        t.lines
    );
}

#[test]
fn clock_reads_local_hours_and_minutes() {
    assert_eq!(clock(T0, 0), "02:00");
    assert_eq!(clock(T0 + 61_000, -480), "18:01");
    assert_eq!(clock(T0, 330), "07:30");
}

#[test]
fn not_a_record_is_an_error() {
    assert!(trace_at_offset(&json!({"groups": []}), None, 0).is_err());
    assert!(trace_at_offset(&json!({"version": 1}), None, 0).is_err());
    let t = trace_at_offset(&json!({"version": 1, "groups": []}), None, 0).unwrap();
    assert!(t.groups.is_empty());
}

#[test]
fn the_trace_round_trips_through_json() {
    let t = run(
        &record(30, 2, |i| if (10..20).contains(&i) { 0.4 } else { 0.08 }),
        None,
    );
    let s = serde_json::to_string(&t).unwrap();
    let back: Trace = serde_json::from_str(&s).unwrap();
    assert_eq!(back, t);
}
