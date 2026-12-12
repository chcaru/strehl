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
