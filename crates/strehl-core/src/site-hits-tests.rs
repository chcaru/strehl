//! Planted controls for [`super::reject`] on synthetic four-shot groups.

use super::*;
use crate::noise::Levels;

const BLACK: f32 = 512.0;
const W: usize = 64;
const H: usize = 64;
/// The A7CR's sequence: member `k` reads member 0's scene site `s` at `s + o`.
const OFFSETS: [(isize, isize); 4] = [(0, 0), (0, 1), (-1, 1), (-1, 0)];
const LAYOUT: Layout = Layout {
    stride: W + 6,
    buffer_height: H + 4,
    active: [4, 2, W, H],
    black: BLACK,
    white: 16383.0,
};

fn noise() -> NoiseModel {
    crate::profile::noise_model_for(
        "ILCE-7CR",
        Some(100.0),
        Levels {
            black: BLACK,
            white: 15360.0,
        },
    )
}

struct Rng(u64);
impl Rng {
    fn next(&mut self) -> f64 {
        self.0 ^= self.0 << 13;
        self.0 ^= self.0 >> 7;
        self.0 ^= self.0 << 17;
        (self.0 >> 11) as f64 / (1u64 << 53) as f64
    }
    fn gauss(&mut self) -> f64 {
        let (u, v) = (self.next().max(1e-12), self.next());
        (-2.0 * u.ln()).sqrt() * (2.0 * std::f64::consts::PI * v).cos()
    }
}

/// Four members of the scene `scene(sx, sy)` (DN above black at member 0's
/// active site), each with the model's noise; the margin holds black.
fn group(scene: impl Fn(f64, f64) -> f64, seed: u64) -> Vec<Vec<u16>> {
    let n = noise();
    let mut rng = Rng(seed | 1);
    (0..4)
        .map(|k| {
            let mut d = vec![BLACK as u16; LAYOUT.stride * LAYOUT.buffer_height];
            for y in 0..H {
                for x in 0..W {
                    let (sx, sy) = (
                        x as f64 - OFFSETS[k].0 as f64,
                        y as f64 - OFFSETS[k].1 as f64,
                    );
                    let s = scene(sx, sy);
                    let p = CfaPlane::rggb_at(x, y);
                    let v = f64::from(BLACK) + s + rng.gauss() * f64::from(n.sigma(p, s as f32));
                    d[(LAYOUT.active[1] + y) * LAYOUT.stride + LAYOUT.active[0] + x] =
                        v.round().clamp(0.0, 16383.0) as u16;
                }
            }
            d
        })
        .collect()
}

fn at(d: &[u16], x: usize, y: usize) -> u16 {
    d[(LAYOUT.active[1] + y) * LAYOUT.stride + LAYOUT.active[0] + x]
}

fn put(d: &mut [u16], x: usize, y: usize, v: u16) {
    d[(LAYOUT.active[1] + y) * LAYOUT.stride + LAYOUT.active[0] + x] = v;
}

fn run(members: &mut [Vec<u16>], parallel: bool) -> Outcome {
    let mut views: Vec<&mut [u16]> = members.iter_mut().map(|d| d.as_mut_slice()).collect();
    reject(
        &mut views,
        &[LAYOUT; 4],
        &OFFSETS,
        &[1.0; 4],
        &noise(),
        Params::default(),
        parallel,
    )
}

#[test]
fn a_hit_in_one_frame_is_found_and_replaced_by_its_neighbours_median() {
    let mut g = group(|_, _| 10.0, 7);
    let before = g.clone();
    let v = at(&g[2], 30, 31) + 3285;
    put(&mut g[2], 30, 31, v);
    let out = run(&mut g, true);
    assert_eq!(out.tally.total(), 1, "{:?}", out.tally);
    assert_eq!(out.tally.hits, vec![0, 0, 1, 0]);
    assert_eq!(out.tally.by_excess[4], 1);
    let h = out.hits[0];
    assert_eq!((h.member, h.x, h.y, h.value), (2, 30, 31, v));
    let mut nb: Vec<u16> = NEIGHBOURS
        .iter()
        .map(|(dx, dy)| at(&before[2], (30 + dx) as usize, (31 + dy) as usize))
        .collect();
    nb.sort_unstable();
    assert_eq!(
        h.repaired,
        (u32::from(nb[3]) + u32::from(nb[4])).div_ceil(2) as u16
    );
    assert_eq!(at(&g[2], 30, 31), h.repaired);
    // Nothing else changed.
    put(&mut g[2], 30, 31, at(&before[2], 30, 31));
    assert_eq!(g, before);
}

#[test]
fn the_parallel_and_serial_scans_agree() {
    let mut a = group(|_, _| 10.0, 11);
    for (k, x, y) in [(0, 10, 12), (1, 40, 41), (3, 55, 20)] {
        let v = at(&a[k], x, y) + 900;
        put(&mut a[k], x, y, v);
    }
    let mut b = a.clone();
    let (oa, ob) = (run(&mut a, true), run(&mut b, false));
    assert_eq!(a, b);
    assert_eq!(oa.tally, ob.tally);
    assert_eq!(oa.tally.total(), 3);
}

/// A point of light in every shot of the group, as sharp as the optics at
/// f/8 allow (sigma 0.85 photosite) and sharper (0.7), at many sub-site
/// positions and bright to dim: no sample changes.
#[test]
fn a_point_of_light_in_every_shot_survives_at_full_value() {
    let mut seed = 3;
    for sigma in [0.85, 0.7] {
        for peak in [3000.0, 300.0, 60.0] {
            for i in 0..24 {
                let cx = 20.0 + (i % 6) as f64 * 4.37;
                let cy = 18.0 + (i / 6) as f64 * 6.53;
                let scene = move |sx: f64, sy: f64| {
                    let r2 = (sx - cx).powi(2) + (sy - cy).powi(2);
                    10.0 + peak * (-r2 / (2.0 * sigma * sigma)).exp()
                };
                seed += 2;
                let mut g = group(scene, seed);
                let before = g.clone();
                let out = run(&mut g, false);
                assert_eq!(
                    out.tally.total(),
                    0,
                    "sigma {sigma} peak {peak} at ({cx}, {cy}): {:?} {:?}",
                    out.tally,
                    out.hits
                );
                assert_eq!(g, before);
            }
        }
    }
}

/// The failing input for the test above: with a witness no light can satisfy,
/// the same point of light is taken for a hit. The witness is what keeps it.
#[test]
fn without_its_witness_the_test_would_take_a_point_of_light() {
    let scene = |sx: f64, sy: f64| {
        let r2 = (sx - 30.0).powi(2) + (sy - 30.0).powi(2);
        10.0 + 3000.0 * (-r2 / (2.0 * 0.85 * 0.85)).exp()
    };
    let mut g = group(scene, 23);
    let mut views: Vec<&mut [u16]> = g.iter_mut().map(|d| d.as_mut_slice()).collect();
    let blind = Params {
        witness: 10.0,
        witness_alone: 10.0,
        ..Params::default()
    };
    let out = reject(
        &mut views,
        &[LAYOUT; 4],
        &OFFSETS,
        &[1.0; 4],
        &noise(),
        blind,
        true,
    );
    assert!(out.tally.total() >= 1, "{:?}", out.tally);
}

#[test]
fn a_site_hot_in_every_frame_is_left_for_the_noisy_site_map() {
    let mut g = group(|_, _| 10.0, 5);
    for d in g.iter_mut() {
        let v = at(d, 21, 20) + 500;
        put(d, 21, 20, v);
    }
    let before = g.clone();
    let out = run(&mut g, true);
    assert_eq!(out.tally.total(), 0, "{:?}", out.tally);
    assert!(out.tally.witnessed >= 4, "{:?}", out.tally);
    assert_eq!(g, before);
}

/// Beside a clipped sample the test stands aside; a hit that is itself
/// clipped, on a dark ground, is still repaired.
#[test]
fn a_clipped_neighbourhood_is_left_and_a_clipped_hit_is_not() {
    let mut g = group(|_, _| 10.0, 29);
    // A blown light, clipped in every shot, and a hit beside it.
    for d in g.iter_mut() {
        for (x, y) in [(31, 30), (32, 30), (31, 31), (32, 31)] {
            put(d, x, y, 16383);
        }
    }
    let v = at(&g[1], 29, 30) + 4000;
    put(&mut g[1], 29, 30, v);
    // A clipped hit alone.
    put(&mut g[2], 12, 41, 16383);
    let out = run(&mut g, true);
    assert_eq!(out.tally.total(), 1, "{:?} {:?}", out.tally, out.hits);
    assert!(out.tally.near_clipping >= 1, "{:?}", out.tally);
    assert_eq!(at(&g[1], 29, 30), v);
    assert_eq!(
        (out.hits[0].member, out.hits[0].x, out.hits[0].y),
        (2, 12, 41)
    );
    assert!(at(&g[2], 12, 41) < 600);
}

#[test]
fn a_flat_field_keeps_every_sample() {
    for level in [0.0, 10.0, 200.0, 3000.0] {
        let mut g = group(|_, _| level, 9 + level as u64);
        let before = g.clone();
        let out = run(&mut g, true);
        assert_eq!(out.tally.total(), 0, "level {level}: {:?}", out.tally);
        assert_eq!(g, before);
    }
}

#[test]
fn a_hit_whose_witness_window_leaves_the_active_area_is_left_alone() {
    let mut g = group(|_, _| 10.0, 13);
    // Member 0's (2, 9): member 2 reads it at (1, 10); its window reaches x = -1.
    let v = at(&g[0], 2, 9) + 2000;
    put(&mut g[0], 2, 9, v);
    let out = run(&mut g, true);
    assert_eq!(out.tally.total(), 0, "{:?}", out.tally);
    assert_eq!(out.tally.unwitnessable, 1);
    assert_eq!(at(&g[0], 2, 9), v);
}

/// A filled blue site (P6) carries a share of the blue site beside it: the
/// hit hides it from the first pass and the second look finds it.
#[test]
fn the_second_look_finds_what_the_hit_hid() {
    let mut g = group(|_, _| 10.0, 17);
    let (hit, echo) = (at(&g[0], 31, 31) + 3000, at(&g[0], 31, 33) + 480);
    put(&mut g[0], 31, 31, hit);
    put(&mut g[0], 31, 33, echo);
    let out = run(&mut g, true);
    assert_eq!(out.tally.total(), 2, "{:?}", out.hits);
    assert_eq!(out.tally.second, 1);
    assert!(
        out.hits
            .iter()
            .any(|h| (h.x, h.y, h.second) == (31, 33, true))
    );
    assert!(at(&g[0], 31, 33) < 600);
}

#[test]
fn a_group_of_one_tests_nothing() {
    let mut g = group(|_, _| 10.0, 19);
    let v = at(&g[0], 30, 30) + 3000;
    put(&mut g[0], 30, 30, v);
    let mut one = [g.swap_remove(0)];
    let mut views: Vec<&mut [u16]> = one.iter_mut().map(|d| d.as_mut_slice()).collect();
    let out = reject(
        &mut views,
        &[LAYOUT],
        &[(0, 0)],
        &[1.0],
        &noise(),
        Params::default(),
        true,
    );
    assert_eq!(out.tally.total(), 0);
    assert_eq!(at(&one[0], 30, 30), v);
}

/// The scan's level table may only reject what the spatial test would: at
/// every raw value its threshold is no greater than `k` sigma at that level
/// for every plane, with and without plan P6's filled sites (whose sigma is
/// lower), at ISO 100 and 1600.
#[test]
fn the_level_table_never_rejects_what_the_test_would_take() {
    let params = Params::default();
    let k = params.k;
    for iso in [100.0, 1600.0] {
        let plain = crate::profile::noise_model_for(
            "ILCE-7CR",
            Some(iso),
            Levels {
                black: BLACK,
                white: 16383.0,
            },
        );
        let sites = crate::profile::filled_sites_map("ILCE-7CR")
            .expect("the A7CR has a map")
            .unwrap()
            .for_active_at([32, 20, 9504, 6336], iso)
            .unwrap();
        let (fx, fy) = (1..9504)
            .step_by(2)
            .flat_map(|x| (1..6336).step_by(2).map(move |y| (x, y)))
            .find(|&(x, y)| sites.is_filled(x, y))
            .expect("a filled blue site");
        let filled = plain.clone().with_filled_sites(sites);
        for noise in [&plain, &filled] {
            let table = thresholds(noise, &params, BLACK);
            for v in (0..=u16::MAX).step_by(7) {
                let s = (f32::from(v) - BLACK).max(0.0);
                let t = f32::from(table[usize::from(v)]);
                for p in CfaPlane::ALL {
                    let floor = params.floor_e * noise.plane(p).gain_dn_per_e;
                    assert!(
                        t <= (k * noise.sigma_at(p, 2, 2, s)).max(floor),
                        "{v} {p:?}"
                    );
                }
                let floor = params.floor_e * noise.plane(CfaPlane::B).gain_dn_per_e;
                assert!(
                    t <= (k * noise.sigma_at(CfaPlane::B, fx, fy, s)).max(floor),
                    "{v} filled"
                );
            }
        }
    }
}

/// The floor: a single-frame excursion of 100 DN at ISO 100 (the swinging
/// sites' tail reaches about that, veil.md 2.4) is left, 140 DN is taken; at
/// ISO 1 600 the floor is the same charge, so 16 times the DN.
#[test]
fn the_floor_leaves_the_noise_tail_and_scales_with_the_gain() {
    let mut g = group(|_, _| 10.0, 31);
    let before = g.clone();
    let v = at(&g[3], 20, 21) + 100;
    put(&mut g[3], 20, 21, v);
    let out = run(&mut g, true);
    assert_eq!(out.tally.total(), 0, "{:?}", out.tally);
    put(&mut g[3], 20, 21, at(&before[3], 20, 21) + 140);
    let out = run(&mut g, true);
    assert_eq!(out.tally.total(), 1, "{:?}", out.tally);
    let p = Params::default();
    let at_iso = |iso: f32| {
        let n = crate::profile::noise_model_for(
            "ILCE-7CR",
            Some(iso),
            Levels {
                black: BLACK,
                white: 16383.0,
            },
        );
        floor_e_dn(&n, &p)
    };
    let (lo, hi) = (at_iso(100.0), at_iso(1600.0));
    assert!((120.0..140.0).contains(&lo), "{lo}");
    assert!((hi / lo - 16.0).abs() < 0.2, "{lo} {hi}");
}

/// A particle's track (as traced on s650: 1 108 DN with 204 and about 100 DN
/// beside it in one frame): the part under the floor is taken by the second
/// look, because it sits beside a confirmed hit.
#[test]
fn a_track_under_the_floor_beside_a_hit_is_taken() {
    let mut g = group(|_, _| 10.0, 37);
    for (x, y, e) in [(30, 30, 1100), (31, 30, 200), (32, 31, 90)] {
        let v = at(&g[0], x, y) + e;
        put(&mut g[0], x, y, v);
    }
    let out = run(&mut g, true);
    assert_eq!(out.tally.total(), 3, "{:?}", out.hits);
    assert!(
        out.hits
            .iter()
            .any(|h| (h.x, h.y, h.second) == (32, 31, true))
    );
}

/// On a lit surface a glint that moved between the shots looks like a hit, so
/// the test stands aside there; the same excess on a dim ground is taken.
#[test]
fn a_site_on_a_lit_background_is_left_alone() {
    for (level, taken) in [(80.0, 1), (300.0, 0), (3000.0, 0)] {
        let mut g = group(|_, _| level, 31);
        let v = at(&g[3], 30, 30) + 1500;
        put(&mut g[3], 30, 30, v);
        let out = run(&mut g, true);
        assert_eq!(out.tally.total(), taken, "level {level}: {:?}", out.tally);
        assert_eq!(out.tally.on_light, 1 - taken, "level {level}");
        assert_eq!(at(&g[3], 30, 30) == v, taken == 0);
    }
}

/// A surface lit in green and dark in blue is a lit surface: a blue site there
/// is left alone, though the blue round it is dark.
#[test]
fn a_blue_site_on_a_green_surface_is_left_alone() {
    let mut g = group(|_, _| 10.0, 41);
    for (k, d) in g.iter_mut().enumerate() {
        for y in 0..H {
            for x in 0..W {
                if colour(x as isize, y as isize) == 1 {
                    let v = at(d, x, y) + 500 + (k as u16);
                    put(d, x, y, v);
                }
            }
        }
    }
    let v = at(&g[1], 31, 31) + 400;
    put(&mut g[1], 31, 31, v);
    let out = run(&mut g, true);
    assert_eq!(out.tally.total(), 0, "{:?}", out.tally);
    assert_eq!(out.tally.on_light, 1, "{:?}", out.tally);
    assert_eq!(at(&g[1], 31, 31), v);
}

/// A lone point of light that the other shots see at a sixth of its height is
/// a glint that changed, not a hit; the wider share is for the second look.
#[test]
fn a_lone_site_the_other_shots_see_faintly_is_left_alone() {
    for (faint, taken) in [(0, 1), (250, 0)] {
        let mut g = group(|_, _| 10.0, 37);
        let v = at(&g[0], 30, 30) + 1500;
        put(&mut g[0], 30, 30, v);
        // The same colour, one photosite pair along, in member 2.
        let f = at(&g[2], 30, 30) + faint;
        put(&mut g[2], 30, 30, f);
        let out = run(&mut g, true);
        assert_eq!(out.tally.total(), taken, "{:?}", out.tally);
        assert_eq!(at(&g[0], 30, 30) == v, taken == 0);
    }
}

/// Candidate 24: with `STREHL_HOT_SITES` and `STREHL_SITE_HITS` both on, the
/// hot sites are repaired first (at the decode) and the specks after (on the
/// decoded group). The other order fails twice, and both places are here:
///
/// - a strike on a hot site is taken for one speck and set to its
///   neighbours' median; the hot-site repair then takes the site's excess out
///   of that repaired sample as if it had been measured, and leaves a hole
///   far below its surroundings;
/// - a hot site of the strike's colour lies in the other shots' windows and
///   passes for light, so a strike beside it stays in the picture.
///
/// The flat scene shows both: every sample must end within its noise.
#[test]
fn hot_sites_are_repaired_before_the_speck_test_reads_the_samples() {
    use crate::hot_sites::{HotSites, Samples, Site};

    #[derive(Clone, Copy)]
    enum Step {
        HotSites,
        Specks,
    }
    /// The order the program runs them in.
    const ORDER: [Step; 2] = [Step::HotSites, Step::Specks];

    const FLAT: f64 = 10.0;
    const HOT: u16 = 277;
    let hot = [(20, 20), (42, 40)];
    let sites = hot
        .iter()
        .map(|&(x, y)| Site {
            x,
            y,
            low: 0.85 * f32::from(HOT),
            high: 1.15 * f32::from(HOT),
            seen: 8,
        })
        .collect();
    let map = HotSites::new(W, H, sites, noise());

    let mut decoded = group(|_, _| FLAT, 53);
    for d in &mut decoded {
        for (x, y) in hot {
            let (x, y) = (x as usize, y as usize);
            let v = at(d, x, y) + HOT;
            put(d, x, y, v);
        }
    }
    // One strike on the first hot site, one two sites from the second.
    for (x, y, strike) in [(20, 20, 3000), (40, 40, 1000)] {
        let v = at(&decoded[2], x, y) + strike;
        put(&mut decoded[2], x, y, v);
    }

    // The samples after both steps: the lowest and the highest over the scene.
    let after = |order: [Step; 2]| {
        let mut g = decoded.clone();
        for step in order {
            match step {
                Step::HotSites => {
                    for d in &mut g {
                        map.repair(
                            d,
                            |data| Samples {
                                data,
                                stride: LAYOUT.stride,
                                x: LAYOUT.active[0],
                                y: LAYOUT.active[1],
                                width: W,
                                height: H,
                                black: BLACK,
                            },
                            LAYOUT.white,
                            1.0,
                            None,
                        );
                    }
                }
                Step::Specks => {
                    run(&mut g, false);
                }
            }
        }
        let (mut low, mut high) = (f64::MAX, f64::MIN);
        for d in &g {
            for y in 0..H {
                for x in 0..W {
                    let over = f64::from(at(d, x, y)) - f64::from(BLACK) - FLAT;
                    low = low.min(over);
                    high = high.max(over);
                }
            }
        }
        (low, high)
    };

    let (low, high) = after(ORDER);
    assert!(low > -20.0 && high < 20.0, "left {low} to {high} DN");
    // The failing input: reversed, a hole at the first place and the strike
    // still there at the second.
    let [first, second] = ORDER;
    let (low, high) = after([second, first]);
    assert!(
        low < -150.0 && high > 900.0,
        "reversed, left {low} to {high} DN"
    );
}
