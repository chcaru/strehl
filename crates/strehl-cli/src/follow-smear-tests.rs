//! The statistic on synthetic groups: a still group, one member smeared,
//! every member smeared alike (the blind spot), glints; the stack's rule.
use super::*;

/// Lattice side: a 3 x 3 grid of the measure's 256 px tiles.
const N: usize = 1536;

/// A textured scene on an `N x N` lattice: white noise from a fixed
/// generator, smoothed by two 3 x 3 box passes (isotropic), around a level of
/// 2 000 DN with a contrast of a few hundred; flat below row 768 (the last
/// row of tiles, like a ground out of focus), so that the witness floor has
/// tiles to stand on.
fn scene(seed: u64) -> Vec<f32> {
    let mut state = seed;
    let mut next = || {
        state = state
            .wrapping_mul(6_364_136_223_846_793_005)
            .wrapping_add(1_442_695_040_888_963_407);
        ((state >> 33) as f32 / (1u64 << 31) as f32) - 0.5
    };
    let mut v: Vec<f32> = (0..N * N).map(|_| next()).collect();
    for _ in 0..2 {
        let mut o = vec![0.0f32; N * N];
        for y in 1..N - 1 {
            for x in 1..N - 1 {
                let mut s = 0.0;
                for dy in 0..3 {
                    for dx in 0..3 {
                        s += v[(y + dy - 1) * N + x + dx - 1];
                    }
                }
                o[y * N + x] = s / 9.0;
            }
        }
        v = o;
    }
    v.iter()
        .enumerate()
        .map(|(i, &x)| 2_000.0 + if i / N < 768 { 2_000.0 * x } else { 0.0 })
        .collect()
}

/// `v` smeared along y over `len` lattice pixels (a box).
fn smear_y(v: &[f32], len: usize) -> Vec<f32> {
    let mut o = v.to_vec();
    for y in 0..N - len {
        for x in 0..N {
            o[y * N + x] = (0..len).map(|k| v[(y + k) * N + x]).sum::<f32>() / len as f32;
        }
    }
    o
}

/// A member's mosaic: `lattice` at the green sites the measure reads (odd x,
/// even y), black 512, independent noise from `seed`.
fn mosaic(lattice: &[f32], seed: u64) -> Vec<u16> {
    let mut state = seed;
    let mut noise = || {
        state = state
            .wrapping_mul(6_364_136_223_846_793_005)
            .wrapping_add(1_442_695_040_888_963_407);
        ((state >> 33) as f32 / (1u64 << 31) as f32 - 0.5) * 20.0
    };
    let mut m = vec![512u16; 4 * N * N];
    for j in 0..N {
        for i in 0..N {
            let v = (lattice[j * N + i] + noise() + 512.0).clamp(0.0, 16_383.0);
            m[(2 * j) * 2 * N + 2 * i + 1] = v as u16;
        }
    }
    m
}

fn group(members: &[Vec<u16>]) -> Option<GroupSmear> {
    let lattices: Vec<Lattice<'_>> = members
        .iter()
        .map(|m| Lattice::of_mosaic(m, 2 * N, [0, 0, 2 * N, 2 * N], 512.0, 16_383.0))
        .collect();
    measure_lattices(&lattices)
}

#[test]
fn a_still_group_flags_no_member() {
    let s = scene(1);
    let g = group(&(0..4).map(|k| mosaic(&s, 10 + k)).collect::<Vec<_>>()).unwrap();
    assert_eq!(g.tiles, 6);
    assert!(!g.flagged(), "{g:?}");
    for m in &g.members {
        assert!(m.score > 0.97 && m.anisotropy > 0.97, "{m:?}");
    }
}

#[test]
fn one_member_smeared_along_y_is_flagged_along_y() {
    let s = scene(2);
    let blurred = smear_y(&s, 4);
    let members: Vec<Vec<u16>> = (0..4)
        .map(|k| mosaic(if k == 2 { &blurred } else { &s }, 20 + k as u64))
        .collect();
    let g = group(&members).unwrap();
    assert!(g.members[2].flagged, "{g:?}");
    assert_eq!(AXES[g.members[2].axis], "y");
    assert!(
        !g.members[0].flagged && !g.members[1].flagged && !g.members[3].flagged,
        "{g:?}"
    );
}

#[test]
fn every_member_smeared_alike_is_not_seen() {
    // The documented blind spot: the members are compared with each other.
    let blurred = smear_y(&scene(3), 4);
    let g = group(&(0..4).map(|k| mosaic(&blurred, 30 + k)).collect::<Vec<_>>()).unwrap();
    assert!(!g.flagged(), "{g:?}");
}

#[test]
fn glints_leave_their_tiles_out_and_flag_nothing() {
    let mut s = scene(4);
    // A clipped spot in one textured tile in every member, and one in
    // another tile in one member only (a glint that moved): both tiles are
    // left out, four remain.
    for &(cx, cy) in &[(400usize, 400usize)] {
        for y in cy - 6..cy + 6 {
            for x in cx - 6..cx + 6 {
                s[y * N + x] = 20_000.0;
            }
        }
    }
    let mut members: Vec<Vec<u16>> = (0..4).map(|k| mosaic(&s, 40 + k)).collect();
    for y in 300..310 {
        for x in 600..610 {
            members[1][(2 * y) * 2 * N + 2 * x + 1] = 16_383;
        }
    }
    let g = group(&members).unwrap();
    assert_eq!(g.tiles, 4, "{g:?}");
    assert!(!g.flagged(), "{g:?}");
}

#[test]
fn too_few_witness_tiles_give_no_verdict() {
    // A flat field: no tile stands over the floor.
    let flat = vec![2_000.0f32; N * N];
    assert!(group(&(0..4).map(|k| mosaic(&flat, 50 + k)).collect::<Vec<_>>()).is_none());
}

#[test]
fn the_stack_speaks_only_over_sixteen_planes_and_half_flagged() {
    assert_eq!(stack_words(15, 15), None);
    assert_eq!(stack_words(16, 7), None);
    assert_eq!(
        stack_words(32, 27).as_deref(),
        Some(
            "Moved while shooting: 27 of 32 planes have a frame smeared along one direction. Fine detail is likely reduced."
        )
    );
    let line = |members: u64, flagged: Option<bool>| match flagged {
        Some(f) => json!({"members": members, "smear": {"flagged": f}}),
        None => json!({"members": members}),
    };
    let mut lines: Vec<Value> = (0..16).map(|i| line(4, Some(i % 2 == 0))).collect();
    assert!(stack_line(&lines).is_some());
    // One-shot planes and planes with no verdict are not judged.
    lines.push(line(1, Some(true)));
    lines.push(line(4, None));
    assert_eq!(
        stack_line(&lines).as_deref(),
        Some(
            "Moved while shooting: 8 of 16 planes have a frame smeared along one direction. Fine detail is likely reduced."
        )
    );
    lines.truncate(15);
    assert_eq!(stack_line(&lines), None);
}

#[test]
fn the_switch_parses() {
    assert!(!parse("").unwrap());
    assert!(!parse("off").unwrap());
    assert!(parse(" on ").unwrap());
    assert!(parse("yes").is_err());
}

/// Round 5's tile spectrum, kept as the reference the fast one must equal:
/// the whole `T x T` complex transform, every cell read. With `timed`, the
/// seconds spent reading, windowing, in the row and column transforms and in
/// the sector sums.
fn sectors_plain(l: &Lattice, (x0, y0): (usize, usize), timed: &mut [f64; 6]) -> [f64; 4] {
    use std::time::Instant;
    let t = tables();
    // Round 5's transform exactly: cosines and sines tabled once per call
    // here (round 5 tabled them once per process; the table costs 256
    // values, nothing against a tile).
    let cos: Vec<f64> = (0..T / 2)
        .map(|k| (-2.0 * std::f64::consts::PI * k as f64 / T as f64).cos())
        .collect();
    let sin: Vec<f64> = (0..T / 2)
        .map(|k| (-2.0 * std::f64::consts::PI * k as f64 / T as f64).sin())
        .collect();
    let bits = T.trailing_zeros();
    let rev: Vec<usize> = (0..T)
        .map(|i| i.reverse_bits() >> (usize::BITS - bits))
        .collect();
    let fft_plain = |re: &mut [f64], im: &mut [f64], off: usize, stride: usize| {
        for (i, &j) in rev.iter().enumerate() {
            if i < j {
                re.swap(off + i * stride, off + j * stride);
                im.swap(off + i * stride, off + j * stride);
            }
        }
        let mut len = 2;
        while len <= T {
            let step = T / len;
            for start in (0..T).step_by(len) {
                for k in 0..len / 2 {
                    let (c, s) = (cos[k * step], sin[k * step]);
                    let ia = off + (start + k) * stride;
                    let ib = off + (start + k + len / 2) * stride;
                    let (xr, xi) = (re[ib] * c - im[ib] * s, re[ib] * s + im[ib] * c);
                    re[ib] = re[ia] - xr;
                    im[ib] = im[ia] - xi;
                    re[ia] += xr;
                    im[ia] += xi;
                }
            }
            len *= 2;
        }
    };
    let c0 = Instant::now();
    let mut re = vec![0.0f64; T * T];
    let mut im = vec![0.0f64; T * T];
    timed[5] += c0.elapsed().as_secs_f64();
    let c = Instant::now();
    let mut sum = 0.0;
    for y in 0..T {
        for x in 0..T {
            let v = f64::from(l.at(x0 + x, y0 + y));
            re[y * T + x] = v;
            sum += v;
        }
    }
    timed[0] += c.elapsed().as_secs_f64();
    let c = Instant::now();
    let mean = sum / (T * T) as f64;
    for y in 0..T {
        for x in 0..T {
            re[y * T + x] = (re[y * T + x] - mean) * t.hann[y] * t.hann[x];
        }
    }
    timed[1] += c.elapsed().as_secs_f64();
    let c = Instant::now();
    for y in 0..T {
        fft_plain(&mut re, &mut im, y * T, 1);
    }
    timed[2] += c.elapsed().as_secs_f64();
    let c = Instant::now();
    for x in 0..T {
        fft_plain(&mut re, &mut im, x, T);
    }
    timed[3] += c.elapsed().as_secs_f64();
    let c = Instant::now();
    let mut out = [0.0; 4];
    for (i, s) in t.sector.iter().enumerate() {
        if let Some(k) = s {
            out[*k as usize] += re[i] * re[i] + im[i] * im[i];
        }
    }
    timed[4] += c.elapsed().as_secs_f64();
    let d = mean.max(1.0).powi(2);
    out.map(|p| p / d)
}

#[test]
fn the_fast_spectrum_equals_the_plain_one() {
    let s = scene(5);
    let m = mosaic(&s, 60);
    let l = Lattice::of_mosaic(&m, 2 * N, [0, 0, 2 * N, 2 * N], 512.0, 16_383.0);
    let mut timed = [0.0; 6];
    for o in grid(l.w, l.h) {
        let (a, b) = (sectors(&l, o), sectors_plain(&l, o, &mut timed));
        for k in 0..4 {
            assert!(
                (a[k] - b[k]).abs() <= 1e-9 * b[k].abs().max(1e-30),
                "{o:?} {a:?} {b:?}"
            );
        }
    }
}

/// Where a plane's time goes (run in release on a quiet machine):
/// `cargo test --release --locked -p strehl-cli --lib -- follow_smear --ignored --nocapture`.
#[test]
#[ignore = "a timing, for the record (release build, quiet machine)"]
fn where_the_time_goes() {
    use std::time::Instant;
    let s = scene(6);
    let m = mosaic(&s, 70);
    let l = Lattice::of_mosaic(&m, 2 * N, [0, 0, 2 * N, 2 * N], 512.0, 16_383.0);
    let tiles = grid(l.w, l.h);
    let reps = 20;
    let mut timed = [0.0; 6];
    let c = Instant::now();
    for _ in 0..reps {
        for &o in &tiles {
            std::hint::black_box(sectors_plain(&l, o, &mut timed));
        }
    }
    let n = (reps * tiles.len()) as f64;
    let plain = c.elapsed().as_secs_f64() / n;
    let c = Instant::now();
    for _ in 0..reps {
        for &o in &tiles {
            std::hint::black_box(sectors(&l, o));
        }
    }
    let fast = c.elapsed().as_secs_f64() / n;
    let c = Instant::now();
    for _ in 0..reps {
        for &o in &tiles {
            std::hint::black_box(clipped(&l, o));
        }
    }
    let clip = c.elapsed().as_secs_f64() / n;
    println!(
        "per tile, one core: plain {:.3} ms (allocation {:.3}, reading {:.3}, window {:.3}, rows {:.3}, columns {:.3}, sector sums {:.3}); fast {:.3} ms; clip test {:.3} ms",
        plain * 1e3,
        timed[5] / n * 1e3,
        timed[0] / n * 1e3,
        timed[1] / n * 1e3,
        timed[2] / n * 1e3,
        timed[3] / n * 1e3,
        timed[4] / n * 1e3,
        fast * 1e3,
        clip * 1e3
    );
    // A real group: 160 tiles of member 1, 16 witness tiles of three more.
    let group = Instant::now();
    let members: Vec<Vec<u16>> = (0..4).map(|k| mosaic(&s, 80 + k)).collect();
    let made = group.elapsed();
    let c = Instant::now();
    std::hint::black_box(group_once(&members));
    println!(
        "a synthetic group of {} tiles: {:.1} ms (mosaics made in {:.0} ms, not counted)",
        tiles.len(),
        c.elapsed().as_secs_f64() * 1e3,
        made.as_secs_f64() * 1e3
    );
}

fn group_once(members: &[Vec<u16>]) -> Option<GroupSmear> {
    group(members)
}

/// Compatibility, the checker's side: a journal written without the field
/// (an older checker, or this one with the switch off) gives no verdict when
/// a later session resumes it with the switch on; a resumed journal mixing
/// both counts only the planes that carry a verdict.
#[test]
fn a_journal_without_the_field_gives_no_verdict_and_a_mixed_one_counts_only_judged_planes() {
    let old: Vec<Value> = (0..32)
        .map(|p| json!({"plane": p, "members": 4, "verdict": "pass", "seconds": 1.0}))
        .collect();
    assert_eq!(stack_line(&old), None);
    let mut mixed = old.clone();
    for (i, v) in mixed.iter_mut().enumerate().skip(16) {
        v["smear"] = json!({"flagged": i % 2 == 0, "tiles": 16});
    }
    assert_eq!(
        stack_line(&mixed).as_deref(),
        Some(
            "Moved while shooting: 8 of 16 planes have a frame smeared along one direction. Fine detail is likely reduced."
        )
    );
    // An unknown extra field on a line changes nothing.
    let mut extra = mixed.clone();
    extra[20]["a_later_field"] = json!({"x": 1});
    assert_eq!(stack_line(&extra), stack_line(&mixed));
}

/// Round 7: a mistyped value never stops the checker (it also drives error
/// correction): it is said once, in plain words, and the smear check is off.
#[test]
fn an_unknown_switch_value_is_said_once_and_treated_as_off() {
    assert_eq!(switch(None), (false, None));
    assert_eq!(switch(Some("")), (false, None));
    assert_eq!(switch(Some("off")), (false, None));
    assert_eq!(switch(Some(" on ")), (true, None));
    for typo in ["1", "true", "ON", "yes"] {
        let (on, words) = switch(Some(typo));
        assert!(!on, "{typo}");
        let words = words.expect("the value is said");
        assert!(words.contains(&format!("{typo:?}")), "{words}");
        assert!(
            words.contains("off for this capture") && words.contains("every other check runs"),
            "{words}"
        );
    }
}

/// Round 7: the verdict is kept with the capture's checks (the checker's
/// journal) and read back as written, the latest session's standing; a
/// journal without it (before this change, or the switch off) reads as none.
#[test]
fn the_verdict_is_recorded_once_and_read_back() {
    let planes: Vec<Value> = (0..32)
        .map(|p| json!({"plane": p, "group_id": format!("g{p}"), "members": 4, "smear": {"flagged": p >= 3}}))
        .collect();
    let record = stack_record(&planes);
    assert!(record.get("plane").is_none() && record.get("group_id").is_none());
    assert_eq!(record[STACK_KEY]["judged"], 32);
    assert_eq!(record[STACK_KEY]["flagged"], 29);
    let mut journal: Vec<String> = planes.iter().map(Value::to_string).collect();
    assert_eq!(
        recorded_words_in(&journal.join("\n")),
        None,
        "no record yet"
    );
    journal.push(record.to_string());
    assert_eq!(
        recorded_words_in(&journal.join("\n")).as_deref(),
        Some(
            "Moved while shooting: 29 of 32 planes have a frame smeared along one direction. Fine detail is likely reduced."
        )
    );
    // A later session over the same journal that judged and did not speak
    // stands (it covers the same final groups).
    let quiet: Vec<Value> = (0..32)
        .map(|p| json!({"plane": p, "group_id": format!("g{p}"), "members": 4, "smear": {"flagged": false}}))
        .collect();
    journal.push(stack_record(&quiet).to_string());
    assert_eq!(recorded_words_in(&journal.join("\n")), None);
    // A journal written with the switch off has no record.
    let off: Vec<String> = (0..32)
        .map(|p| json!({"plane": p, "members": 4, "verdict": "pass"}).to_string())
        .collect();
    assert_eq!(recorded_words_in(&off.join("\n")), None);
}

/// Round 8: a stored verdict stands only for the journal it summarised.
fn plane(p: u64, group: &str, flagged: Option<bool>) -> String {
    let mut v =
        json!({"plane": p, "group_id": group, "tier": "base", "members": 4, "verdict": "pass"});
    if let Some(f) = flagged {
        v["smear"] = json!({"flagged": f});
    }
    v.to_string()
}

fn shaken_journal() -> (Vec<String>, String) {
    let lines: Vec<String> = (0..32)
        .map(|p| plane(p, &format!("g{p}"), Some(p >= 3)))
        .collect();
    let used: Vec<Value> = lines
        .iter()
        .map(|l| serde_json::from_str(l).unwrap())
        .collect();
    let words = stack_words(32, 29).unwrap();
    let mut journal = lines;
    journal.push(stack_record(&used).to_string());
    (journal, words)
}

#[test]
fn a_retake_after_the_record_retires_it() {
    let (mut j, words) = shaken_journal();
    assert_eq!(recorded_words_in(&j.join("\n")), Some(words));
    // Plane 5 taken again later (a session with the switch off: no verdict).
    j.push(plane(5, "g5-retake", None));
    assert_eq!(recorded_words_in(&j.join("\n")), None);
}

#[test]
fn a_capture_extended_after_the_record_retires_it() {
    let (mut j, _) = shaken_journal();
    j.push(plane(32, "g32", Some(false)));
    assert_eq!(recorded_words_in(&j.join("\n")), None);
}

#[test]
fn a_later_session_with_the_switch_off_retires_it_and_one_that_adds_nothing_does_not() {
    let (mut j, words) = shaken_journal();
    // Resumed with the switch off and nothing new to check: the journal is
    // what the record summarised, so it stands.
    assert_eq!(recorded_words_in(&j.join("\n")), Some(words));
    // Resumed with the switch off and a highlight group checked late: any
    // line naming a plane retires it.
    j.push(
        json!({"plane": 7, "group_id": "h7", "tier": "highlight", "members": 4, "verdict": "pass"})
            .to_string(),
    );
    assert_eq!(recorded_words_in(&j.join("\n")), None);
}

#[test]
fn of_two_records_the_last_that_stands_wins_and_one_that_does_not_is_ignored() {
    let (mut j, _) = shaken_journal();
    // A second session re-checks planes 0 to 15 as unflagged and records:
    // the second record stands.
    let mut used: Vec<Value> = (0..32)
        .map(|p| serde_json::from_str(&plane(p, &format!("g{p}"), Some(p >= 3))).unwrap())
        .collect();
    for p in 0..16u64 {
        let line = plane(p, &format!("g{p}-again"), Some(false));
        used[p as usize] = serde_json::from_str(&line).unwrap();
        j.push(line);
    }
    j.push(stack_record(&used).to_string());
    let second = stack_words(32, 16);
    assert_eq!(recorded_words_in(&j.join("\n")), second);
    // A record that does not cover the final groups (it counted plane 3's
    // first group, superseded above) is ignored; the one before it, with no
    // plane line between, still stands.
    let mut stale = used.clone();
    stale[3] = serde_json::from_str(&plane(3, "g3", Some(true))).unwrap();
    j.push(stack_record(&stale).to_string());
    assert_eq!(recorded_words_in(&j.join("\n")), second);
}
