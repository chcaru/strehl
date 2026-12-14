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
fn the_stack_speaks_from_sixteen_planes_at_half_flagged() {
    // Under sixteen, the short band decides (its own test).
    assert_eq!(
        stack_words(Counts {
            judged: 15,
            flagged: 11,
            members: 0
        }),
        None
    );
    assert_eq!(
        stack_words(Counts {
            judged: 16,
            flagged: 7,
            members: 0
        }),
        None
    );
    assert_eq!(
        stack_words(Counts {
            judged: 32,
            flagged: 27,
            members: 0
        })
        .as_deref(),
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
    // Round 15: empty or `auto` is the default.
    assert_eq!(parse("").unwrap(), Mode::Auto);
    assert_eq!(parse("auto").unwrap(), Mode::Auto);
    assert_eq!(parse("off").unwrap(), Mode::Off);
    assert_eq!(parse(" on ").unwrap(), Mode::On);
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
    // Round 15: unset is the default, `auto`.
    assert_eq!(switch(None), (Mode::Auto, None));
    assert_eq!(switch(Some("")), (Mode::Auto, None));
    assert_eq!(switch(Some("off")), (Mode::Off, None));
    assert_eq!(switch(Some(" on ")), (Mode::On, None));
    for typo in ["1", "true", "ON", "yes"] {
        let (mode, words) = switch(Some(typo));
        assert_eq!(mode, Mode::Off, "{typo}");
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
    let words = stack_words(Counts {
        judged: 32,
        flagged: 29,
        members: 0,
    })
    .unwrap();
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
    let second = stack_words(Counts {
        judged: 32,
        flagged: 16,
        members: 0,
    });
    assert_eq!(recorded_words_in(&j.join("\n")), second);
    // A record that does not cover the final groups (it counted plane 3's
    // first group, superseded above) is ignored; the one before it, with no
    // plane line between, still stands.
    let mut stale = used.clone();
    stale[3] = serde_json::from_str(&plane(3, "g3", Some(true))).unwrap();
    j.push(stack_record(&stale).to_string());
    assert_eq!(recorded_words_in(&j.join("\n")), second);
}

/// Round 10 and 11: each judged plane's flagged members (0 to 4) as stored,
/// in plane order: rule 2 as built (the checker's replays of rig night 4 and
/// round 5's fourteen stacks) and the lane's detector, which gives the built
/// flags, for the stacks no replay covers
/// (`experiments/frontier-impl-2026-12-10/frame-blur/results/r11/members.json`).
const STILL: &[(&str, &str)] = &[
    ("C7", "00000000"),
    // Read as still; its flags are mild and along y (round 10's record).
    ("item 4", "0100100000000101101000000020110000100100"),
    ("n1", "00000000000000000000000000000000"),
    ("held", "00000000000000000000"),
    ("dense2", "00000000000000000000000000000000000000"),
    (
        "product",
        "0000000000000000000000000000000000000000000000000000",
    ),
    ("B1", "00000000000000000000000000000000"),
    ("B2", "000000000000000"),
    ("B3", "000000000000000000000"),
    ("B4", "000000000000000000000"),
    ("B5", "00000000000000000000000000000000"),
    ("B6", "00000010000010000000000000000000"),
    ("B7", "000000000000000"),
    ("nstack2", "0000000000000000000000000001000000000000000000"),
    ("n3a-4", "000000000000000000000000000000000000"),
    ("butterfly", "0000000000000000"),
    ("gscarab", "000000000000000"),
    ("scarab-old", "000000000000000"),
    ("weevil", "0000000000000000"),
    ("lib 1794689780304", "000100000"),
    ("lib 1794786793543", "000000000000"),
    ("lib 1795476520452", "000000000001"),
    ("lib 1795478933629", "010000000000"),
    ("lib 1795860804269", "000000000000"),
    ("lib 1795947971615", "001000000000"),
    ("lib 1796516720085", "000000000000"),
    ("lib 1796555766941", "000000000000"),
    ("lib 1796590004308", "100000000000"),
    ("lib 1796648455445", "000000000000"),
    ("lib 1796815577662", "100000000000"),
];
const SHAKEN: &[(&str, &str)] = &[
    // The failing input: rig night 4's eight groups with the furnace running.
    ("F-on 1", "23230231"),
    ("F-on 2", "213020321311121211212300"),
    ("n2", "31111122222212120120211322212120"),
    ("n3", "22233221222121113221132223231221"),
    ("n4", "02101222110212022113221021322200"),
];
/// Neither: the g stack (unknown), and the two stacks shot with the furnace
/// running whose frames are not shown shaken (round 12), whose whole stacks
/// stay silent.
const OTHER: &[(&str, &str)] = &[
    ("g", "10000010000010000000"),
    ("furn", "10000000000000000000"),
    ("nstack1", "0010000130000120100000010000000000000100000001"),
];

fn members(s: &str) -> Vec<usize> {
    s.bytes().map(|b| (b - b'0') as usize).collect()
}

/// A judged plane's line with `flagged` of its four members flagged.
fn judged(flagged: usize) -> Value {
    let m: Vec<Value> = (0..4)
        .map(|i| json!({"score": 0.9, "anisotropy": 0.9, "axis": "y", "flagged": i < flagged}))
        .collect();
    json!({"members": 4, "smear": {"flagged": flagged > 0, "tiles": 16, "members": m}})
}

fn words_of(f: &[usize]) -> Option<String> {
    let lines: Vec<Value> = f.iter().map(|&x| judged(x)).collect();
    stack_line(&lines)
}

/// Round 11 (the review's seventh pass): from 8 to 15 judged planes the
/// stack speaks on flagged members (round 13: at least one in four of the
/// judged planes' members), not on planes with one.
#[test]
fn the_short_band_counts_flagged_members() {
    // F-on 1: 16 of 32 members.
    assert!(words_of(&members("23230231")).is_some());
    // Six planes with one member each: 6 of 32, under the line (round
    // 10's plane count spoke here).
    assert_eq!(words_of(&members("11111100")), None);
    // Five planes with two each: 10 of 32 (round 10 was silent here).
    assert!(words_of(&members("22222000")).is_some());
    // The line at 8 planes: 8 of 32 speaks, 7 does not.
    assert!(words_of(&members("41111000")).is_some());
    assert!(words_of(&members("31111000")).is_none());
    // At 15 planes: 15 of 60.
    assert!(words_of(&members("311111111111100")).is_some());
    assert!(words_of(&members("211111111111100")).is_none());
    // Under 8 judged: nothing.
    assert!(words_of(&members("4444444")).is_none());
    // From 16 on, round 5's plane rule, members not counted.
    assert!(words_of(&members("1111111100000000")).is_some());
    assert!(words_of(&members("4444444000000000")).is_none());
}

/// Every stretch of every stored still stack: a prefix is what a capture
/// stopped there is judged on (the verdict is given once the checker ends);
/// any other stretch stands for a shorter capture like it.
#[test]
fn no_stretch_of_a_stored_still_stack_speaks_and_every_shaken_one_does() {
    let mut still_most = 0;
    for (name, s) in STILL {
        let f = members(s);
        for k in 1..=f.len() {
            for i in 0..=f.len() - k {
                assert_eq!(
                    words_of(&f[i..i + k]),
                    None,
                    "{name}: planes {} to {}",
                    i + 1,
                    i + k
                );
            }
        }
        for w in f.windows(8) {
            still_most = still_most.max(w.iter().sum::<usize>());
        }
    }
    let mut shaken_least = usize::MAX;
    for (name, s) in SHAKEN {
        let f = members(s);
        assert!(words_of(&f).is_some(), "{name}");
        for w in f.windows(8) {
            assert!(words_of(w).is_some(), "{name}: an 8-plane stretch");
            shaken_least = shaken_least.min(w.iter().sum::<usize>());
        }
    }
    // The room over 8 planes: still at most 4 of 32 (7 with the N-stack,
    // whose windows have their own test), the line 8, shaken at least 9
    // (one subject's shaken stacks).
    assert_eq!((still_most, shaken_least), (4, 9));
    // Night 2's N-stack's busiest 8 planes (7 of 32) are silent; that it
    // moved there is unconfirmed (round 12). Whole, it and the others stay
    // silent.
    assert!(words_of(&members("13000012")).is_none());
    for (name, s) in OTHER {
        assert!(words_of(&members(s)).is_none(), "{name}");
    }
}

/// Round 11 and 15: off is nothing. With the switch `off` the render reads
/// no stored verdict and says nothing, even when one stands in the engine
/// cache; records stay on disk untouched and speak again under the default.
#[test]
fn with_the_switch_off_a_stored_verdict_is_not_read() {
    let (run, parent) = capture("stack-test-off", 16);
    let cache = parent.join("cache");
    checked(&cache, &run, "1111111111110000");
    let journal = crate::follow_cmd::journal_in(&cache, &run).unwrap();
    let before = std::fs::read(&journal).unwrap();
    assert!(words_now(&cache, &run).is_some(), "a verdict stands");
    assert_eq!(recorded_words_in_mode(Mode::Off, &cache, &run, None), None);
    assert_eq!(std::fs::read(&journal).unwrap(), before, "untouched");
    assert_eq!(
        recorded_words_in_mode(Mode::Auto, &cache, &run, None),
        words_now(&cache, &run)
    );
    std::fs::remove_dir_all(&parent).unwrap();
}

/// Round 15: by default the report speaks from 16 judged planes; the short
/// band (8 to 15) only with the switch `on`; nothing when off.
#[test]
fn by_default_only_a_stack_of_sixteen_planes_or_more_speaks() {
    let lines = |f: &str| -> Vec<Value> { members(f).into_iter().map(judged).collect() };
    let short = lines("23230231"); // F-on 1
    assert_eq!(stack_line_in(&short, Mode::Auto), None);
    assert!(stack_line_in(&short, Mode::On).is_some());
    assert_eq!(stack_line_in(&short, Mode::Off), None);
    let long = lines("2323023123230231");
    assert_eq!(
        stack_line_in(&long, Mode::Auto),
        stack_line_in(&long, Mode::On)
    );
    assert!(stack_line_in(&long, Mode::Auto).is_some());
    assert_eq!(stack_line_in(&long, Mode::Off), None);
    // A stored short record says nothing by default.
    let record = stack_record(&short);
    assert!(record_words_in(&record[STACK_KEY], Mode::Auto).is_none());
    assert!(record_words_in(&record[STACK_KEY], Mode::On).is_some());
    // The CLI's silent words name the band.
    assert!(silent_words(Mode::Auto).contains("fewer than 16"));
    assert!(silent_words(Mode::On).contains("fewer than 8"));
}

/// Round 15: the hold sentence, from the capture's own record, only where it
/// is true.
#[test]
fn the_hold_sentence_names_a_hold_that_was_not_held_and_settled() {
    let ev = |v: Value| v.to_string();
    let applied = |outcome: &str| {
        ev(
            json!({"event": "hold_applied", "data": {"name": "Heating", "outcome": outcome, "route": "command"}}),
        )
    };
    let settled = ev(json!({"event": "holds_settled", "data": {"holds": ["Heating"]}}));
    let summary = |held: bool, outcome: &str, settled: bool| {
        let mut h = json!({"name": "Heating", "outcome": outcome, "ended": "capture_end"});
        if settled {
            h["settled_at_unix_ms"] = json!(1);
        }
        ev(json!({"event": "holds", "data": {"held": held, "holds": [h]}}))
    };
    let other = ev(json!({"event": "capture_buffered", "data": {}}));
    // Held and settled for every shot: nothing.
    let good = [
        applied("held"),
        settled.clone(),
        other.clone(),
        summary(true, "held", true),
    ];
    assert_eq!(hold_sentence_in(&good.join("\n")), None);
    // No hold in the record (a rig that defines none, a hold switched off or
    // not applicable, or a run that takes no holds): nothing.
    assert_eq!(hold_sentence_in(&other), None);
    // A hold that failed to apply: named.
    let failed = [
        applied("failed"),
        other.clone(),
        summary(false, "failed", false),
    ];
    let words = hold_sentence_in(&failed.join("\n")).expect("named");
    assert_eq!(
        words,
        "Heating was not held and settled for this capture and is the likely cause: re-shoot with it held and settled."
    );
    // Held but the capture began before it settled: named.
    let unsettled = [applied("held"), other.clone(), summary(true, "held", false)];
    assert!(hold_sentence_in(&unsettled.join("\n")).is_some());
    // Held and settled, but the host's summary says not every shot was held
    // (a mark): not confirmed, so "may be the cause".
    let marked = [
        applied("held"),
        settled.clone(),
        other.clone(),
        summary(false, "held", true),
    ];
    assert_eq!(
        hold_sentence_in(&marked.join("\n")).as_deref(),
        Some(
            "Heating was not confirmed held and settled for this capture and may be the cause: re-shoot with it held and settled."
        )
    );
    // Night 4's item 1 (the review's eleventh pass): a takeover the host could
    // not confirm settled, marked `over_unsettled`, though it settled before
    // the first frame: not confirmed, not the firm sentence.
    let item1 = [
        ev(
            json!({"event": "hold_applied", "data": {"adopted": true, "name": "Heating", "outcome": "held", "route": "command"}}),
        ),
        ev(
            json!({"event": "hold_marked", "data": {"from_plane": 1, "name": "Heating", "reason": "over_unsettled"}}),
        ),
        settled.clone(),
        other.clone(),
        summary(false, "held", true),
    ];
    let words = hold_sentence_in(&item1.join("\n")).expect("named");
    assert!(
        words.contains("not confirmed held and settled") && words.contains("may be the cause"),
        "{words}"
    );
    assert!(!words.contains("likely"), "{words}");
    // A hold marked failed: firm.
    let marked_failed = [
        applied("held"),
        ev(
            json!({"event": "hold_marked", "data": {"from_plane": 1, "name": "Heating", "reason": "failed"}}),
        ),
        settled.clone(),
        summary(false, "held", true),
    ];
    assert!(
        hold_sentence_in(&marked_failed.join("\n"))
            .unwrap()
            .contains("is the likely cause")
    );
    // A capture stopped before its summary, its hold failed: named.
    assert!(hold_sentence_in(&applied("failed")).is_some());
    // The owner's line: the words, then the sentence.
    let (run, parent) = capture("stack-test-hold", 16);
    let mut events = std::fs::read_to_string(run.join("events.jsonl")).unwrap();
    events.push_str(&format!("{}\n", failed.join("\n")));
    std::fs::write(run.join("events.jsonl"), events).unwrap();
    let line = with_hold_sentence("Moved while shooting: 14 of 16 planes.".into(), &run);
    assert!(
        line.starts_with("Moved while shooting: 14 of 16 planes. Heating was not held"),
        "{line}"
    );
    std::fs::remove_dir_all(&parent).unwrap();
}

/// The words of the record that stands for the capture now (the render's
/// rule with the switch on).
fn words_now(cache: &std::path::Path, run: &std::path::Path) -> Option<String> {
    standing_record(cache, run, None).and_then(|r| record_words(&r))
}

/// Round 10 (the review's fifth pass): a plane whose last group never
/// completed has an `incomplete` line after its complete group; the stack
/// uses the complete one, and so does the checker's own record.
#[test]
fn an_incomplete_last_group_does_not_retire_the_checkers_own_record() {
    let lines: Vec<String> = (0..32)
        .map(|p| plane(p, &format!("g{p}"), Some(p >= 3)))
        .collect();
    let used: Vec<Value> = lines
        .iter()
        .map(|l| serde_json::from_str(l).unwrap())
        .collect();
    let mut j = lines;
    // Written by the checker before its record, as `run` does.
    j.push(
        json!({"plane": 4, "group_id": "g4-retake", "tier": "base", "verdict": "incomplete", "retake": true})
            .to_string(),
    );
    j.push(stack_record(&used).to_string());
    assert_eq!(
        recorded_words_in(&j.join("\n")),
        stack_words(Counts {
            judged: 32,
            flagged: 29,
            members: 0
        })
    );
}

/// A capture journal (`events.jsonl`) and receipts for `planes` four-shot
/// planes, each `g<plane>`, with its member files, in a fresh folder named
/// `name` under a fresh temporary folder; the second value is that parent.
fn capture(name: &str, planes: u64) -> (std::path::PathBuf, std::path::PathBuf) {
    use std::sync::atomic::{AtomicU64, Ordering};
    static NEXT: AtomicU64 = AtomicU64::new(0);
    let parent = std::env::temp_dir().join(format!(
        "strehl-smear-test-{}-{}",
        std::process::id(),
        NEXT.fetch_add(1, Ordering::SeqCst)
    ));
    let run = parent.join(name);
    std::fs::create_dir_all(&run).unwrap();
    let mut events = String::new();
    let mut receipts = String::new();
    for p in 1..=planes {
        events.push_str(&group_event(&run, p, &format!("g{p}"), &mut receipts));
    }
    std::fs::write(run.join("events.jsonl"), events).unwrap();
    std::fs::write(run.join("transfer-receipts.jsonl"), receipts).unwrap();
    (run, parent)
}

/// One group's `capture_complete` event, its receipts appended, its files
/// written.
fn group_event(run: &std::path::Path, p: u64, group: &str, receipts: &mut String) -> String {
    let files: Vec<Value> = (1..=4u64)
        .map(|k| {
            let name = format!("{group}-{k}.ARW");
            let sha = format!("{group}{k}");
            std::fs::write(run.join(&name), b"raw").unwrap();
            receipts.push_str(
                &json!({"logical_name": name, "sha256": sha, "durable": true, "ok": true})
                    .to_string(),
            );
            receipts.push('\n');
            json!({"name": name, "plane": p, "sha256": sha, "group_id": group,
                "member_index": k, "members": 4})
        })
        .collect();
    let mut line = json!({"event": "capture_complete",
        "data": {"target": 1000 + p, "response": {"files": files}}})
    .to_string();
    line.push('\n');
    line
}

/// The checker's journal for the capture at `run` under the cache `cache`:
/// one line a plane (`flagged` from `flags`), then its record.
fn checked(cache: &std::path::Path, run: &std::path::Path, flags: &str) {
    let used: Vec<Value> = flags
        .bytes()
        .enumerate()
        .map(|(i, b)| {
            let p = i as u64 + 1;
            json!({"plane": p, "group_id": format!("g{p}"), "tier": "base", "members": 4,
                "verdict": "pass", "smear": {"flagged": b == b'1'}})
        })
        .collect();
    let mut text: String = used.iter().map(|v| format!("{v}\n")).collect();
    text.push_str(&format!("{}\n", stack_record(&used)));
    std::fs::write(crate::follow_cmd::journal_in(cache, run).unwrap(), text).unwrap();
}

/// Round 10 (the review's fifth pass): a record names the groups it
/// counted, and stands only while the capture still holds them, complete.
#[test]
fn a_plane_deleted_or_retaken_after_the_record_retires_it() {
    let (run, parent) = capture("stack-test-deleted", 16);
    let cache = parent.join("cache");
    checked(&cache, &run, "1111111111110000");
    let words = stack_words(Counts {
        judged: 16,
        flagged: 12,
        members: 0,
    });
    assert!(words.is_some());
    assert_eq!(words_now(&cache, &run), words, "as recorded");
    // One member of plane 3 deleted: the plane is no longer what was judged.
    std::fs::remove_file(run.join("g3-2.ARW")).unwrap();
    assert_eq!(words_now(&cache, &run), None, "a plane deleted");
    std::fs::write(run.join("g3-2.ARW"), b"raw").unwrap();
    assert_eq!(words_now(&cache, &run), words, "restored");
    // A retake the checker never saw (it was not running): plane 5 has a
    // newer complete group, so the stack uses a group the record did not.
    let mut receipts = std::fs::read_to_string(run.join("transfer-receipts.jsonl")).unwrap();
    let mut events = std::fs::read_to_string(run.join("events.jsonl")).unwrap();
    events.push_str(&group_event(&run, 5, "g5-retake", &mut receipts));
    std::fs::write(run.join("events.jsonl"), events).unwrap();
    std::fs::write(run.join("transfer-receipts.jsonl"), receipts).unwrap();
    assert_eq!(words_now(&cache, &run), None, "a retake");
    std::fs::remove_dir_all(&parent).unwrap();
}

/// Round 10 (the review's fourth and fifth passes): the desktop's library
/// copy of the record (`capture-checks.json`, keyed by the capture folder's
/// name) stands in for a cleared engine cache or a copied capture, by the
/// same rule as the checker's own: only while it describes the capture.
#[test]
fn the_library_copy_stands_for_the_capture_as_it_is() {
    let (run, parent) = capture("stack-test-library", 16);
    let cache = parent.join("cache");
    checked(&cache, &run, "1111111111110000");
    let record = standing_record(&cache, &run, None).expect("the checker's own");
    let words = stack_words(Counts {
        judged: 16,
        flagged: 12,
        members: 0,
    });
    assert_eq!(record["words"].as_str(), words.as_deref());
    let library = parent.join("capture-checks.json");
    std::fs::write(
        &library,
        json!({"stack-test-library": record, "another": {"words": "x"}}).to_string(),
    )
    .unwrap();
    // The engine cache cleared: the copy stands.
    std::fs::remove_dir_all(&cache).unwrap();
    assert_eq!(standing_record(&cache, &run, None), None);
    let copy = standing_record(&cache, &run, Some(&library)).expect("the library copy");
    assert_eq!(copy["words"].as_str(), words.as_deref());
    // The capture copied elsewhere: found by its folder's name, checked
    // against the copy's own planes.
    let moved = parent.join("elsewhere").join("stack-test-library");
    std::fs::create_dir_all(&moved).unwrap();
    for e in std::fs::read_dir(&run).unwrap() {
        let e = e.unwrap();
        std::fs::copy(e.path(), moved.join(e.file_name())).unwrap();
    }
    assert!(standing_record(&cache, &moved, Some(&library)).is_some());
    // A plane deleted from the copy: it no longer stands there.
    std::fs::remove_file(moved.join("g9-4.ARW")).unwrap();
    assert_eq!(standing_record(&cache, &moved, Some(&library)), None);
    // Another capture's entry, or none, gives nothing.
    let (other, other_parent) = capture("stack-test-other", 16);
    assert_eq!(standing_record(&cache, &other, Some(&library)), None);
    std::fs::remove_dir_all(&other_parent).unwrap();
    std::fs::remove_dir_all(&parent).unwrap();
}

/// Round 12 (the review's eighth pass): in the short band the line states
/// what the rule counts, smeared frames, so its number never reads milder
/// than a silence; from 16 planes it keeps counting planes.
#[test]
fn the_short_band_states_smeared_frames() {
    assert_eq!(
        words_of(&members("33300000")).as_deref(),
        Some(
            "Moved while shooting: 9 of the 32 frames in 8 planes are smeared along one direction. Fine detail is likely reduced."
        )
    );
    assert_eq!(
        words_of(&members("23230231")).as_deref(),
        Some(
            "Moved while shooting: 16 of the 32 frames in 8 planes are smeared along one direction. Fine detail is likely reduced."
        )
    );
    assert_eq!(
        words_of(&members("1111111100000000")).as_deref(),
        Some(
            "Moved while shooting: 8 of 16 planes have a frame smeared along one direction. Fine detail is likely reduced."
        )
    );
}

/// Round 12: a stored record is read by the current wording, from its
/// counts. A round 11 record in the short band (it has `flagged_members`)
/// is reworded; a round 10 one there (planes only, an older rule) is
/// retired: it says nothing. From 16 planes any record reads as before.
#[test]
fn a_stored_short_record_is_reworded_or_retired() {
    let lines: Vec<String> = (0..8)
        .map(|p| plane(p, &format!("g{p}"), Some(p != 4)))
        .collect();
    let covered: Vec<Value> = (0..8u64)
        .map(|p| json!([p, format!("g{p}"), true]))
        .collect();
    let old_words = "Moved while shooting: 7 of 8 planes have a frame smeared along one direction. Fine detail is likely reduced.";
    let with = |record: Value| {
        let mut j = lines.clone();
        j.push(json!({STACK_KEY: record}).to_string());
        recorded_words_in(&j.join("\n"))
    };
    // Round 11: counts members, words in planes.
    assert_eq!(
        with(json!({"judged": 8, "flagged": 7, "flagged_members": 16, "words": old_words, "planes": covered}))
            .as_deref(),
        Some(
            "Moved while shooting: 16 of the 32 frames in 8 planes are smeared along one direction. Fine detail is likely reduced."
        )
    );
    // Round 11, under the line: silent whatever its words said.
    assert_eq!(
        with(
            json!({"judged": 8, "flagged": 6, "flagged_members": 6, "words": null, "planes": covered})
        ),
        None
    );
    // Round 10: no member count: retired.
    assert_eq!(
        with(json!({"judged": 8, "flagged": 7, "words": old_words, "planes": covered})),
        None
    );
}

/// Round 13: the N-stack's busiest windows (night 2, furnace running, not
/// shown shaken: round 12) stay silent: 7 members over its planes 8 to 15,
/// 8 over 8 to 17. F-on 1 and every shaken 8-plane window still speak.
#[test]
fn the_unconfirmed_n_stack_windows_stay_silent() {
    let f = members("0010000130000120100000010000000000000100000001");
    assert_eq!(f[7..15].iter().sum::<usize>(), 7);
    assert_eq!(f[7..17].iter().sum::<usize>(), 8);
    for k in 8..16 {
        for w in f.windows(k) {
            assert_eq!(words_of(w), None, "{k} planes");
        }
    }
    assert!(words_of(&members("23230231")).is_some(), "F-on 1");
    for (name, s) in SHAKEN {
        for k in 8..16 {
            for w in members(s).windows(k) {
                assert!(words_of(w).is_some(), "{name}: {k} planes");
            }
        }
    }
}
