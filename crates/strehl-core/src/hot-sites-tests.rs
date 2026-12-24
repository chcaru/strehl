use super::*;
use crate::noise::{Levels, PlaneNoise, Provenance};

const W: usize = 48;
const H: usize = 40;
const BLACK: f32 = 512.0;
const WHITE: f32 = 15360.0;
/// Where a group's shots read the scene (`pixel_shift`'s sequence).
const SHOTS: [(isize, isize); 4] = [(0, 0), (0, 1), (-1, 1), (-1, 0)];

fn noise() -> NoiseModel {
    let plane = PlaneNoise {
        gain_dn_per_e: 0.404,
        read_noise_e: 3.3,
        levels: Levels {
            black: BLACK,
            white: WHITE,
        },
    };
    NoiseModel::new([plane; 4], 100.0, Provenance::Fallback)
}

/// Zero-mean deviates with the injected model's sigma, from a fixed seed.
struct Rng(u64);

impl Rng {
    fn normal(&mut self) -> f32 {
        let mut sum = 0.0;
        for _ in 0..12 {
            self.0 ^= self.0 << 13;
            self.0 ^= self.0 >> 7;
            self.0 ^= self.0 << 17;
            sum += (self.0 >> 40) as f32 / (1u64 << 24) as f32;
        }
        sum - 6.0
    }
}

/// One shot: `scene` in DN over black at the picture place the site reads,
/// `hot` sites with their excess, and the model's noise.
fn shot(
    rng: &mut Rng,
    shift: (f32, f32),
    scene: impl Fn(f32, f32) -> f32,
    hot: &[(usize, usize, f32)],
) -> Vec<u16> {
    let model = noise();
    let mut out = Vec::with_capacity(W * H);
    for y in 0..H {
        for x in 0..W {
            let mut s = scene(x as f32 + shift.0, y as f32 + shift.1);
            s += hot
                .iter()
                .filter(|(hx, hy, _)| (*hx, *hy) == (x, y))
                .map(|(_, _, e)| *e)
                .sum::<f32>();
            let v = BLACK + s + rng.normal() * model.sigma(CfaPlane::rggb_at(x, y), s);
            out.push(v.round().clamp(0.0, WHITE) as u16);
        }
    }
    out
}

fn view(data: &[u16]) -> Samples<'_> {
    Samples {
        data,
        stride: W,
        x: 0,
        y: 0,
        width: W,
        height: H,
        black: BLACK,
    }
}

/// `n` sampled groups; the picture moves `step` px in x from one to the next.
fn sampled(
    n: usize,
    step: f32,
    scene: impl Fn(f32, f32) -> f32 + Copy,
    hot: &[(usize, usize, f32)],
) -> Vec<Vec<StandOut>> {
    let mut rng = Rng(0x9e37_79b9_7f4a_7c15);
    (0..n)
        .map(|g| {
            let shots = SHOTS.map(|(dx, dy)| {
                let at = (g as f32 * step + dx as f32, dy as f32);
                shot(&mut rng, at, scene, hot)
            });
            stand_outs(&[0, 1, 2, 3].map(|i| view(&shots[i])), &noise(), LAMP)
        })
        .collect()
}

fn travel(step: f32) -> impl Fn(u32, u32, &[usize]) -> f32 {
    move |_, _, g| (g[g.len() - 1] - g[0]) as f32 * step
}

fn places(sites: &[Site]) -> Vec<(u32, u32)> {
    sites.iter().map(|s| (s.x, s.y)).collect()
}

/// A round glint of `peak` DN and Gaussian `sigma` at picture place (20, 18).
fn glint(peak: f32, sigma: f32) -> impl Fn(f32, f32) -> f32 + Copy {
    move |x, y| {
        let r = (x - 20.5).powi(2) + (y - 18.5).powi(2);
        4.0 + peak * (-r / (2.0 * sigma * sigma)).exp()
    }
}

#[test]
fn planted_hot_sites_are_found_and_nothing_else() {
    // Two of them are each other's neighbours, as on the beetle's red line.
    let hot = [
        (20, 10, 130.0),
        (22, 10, 130.0),
        (31, 25, 60.0),
        (30, 5, 60.0),
    ];
    let (sites, still) = recurring(&sampled(8, 1.5, |_, _| 5.0, &hot), travel(1.5));
    assert_eq!(places(&sites), [(30, 5), (20, 10), (22, 10), (31, 25)]);
    assert_eq!(still, LeftAlone::default());
    for s in &sites {
        let e = if s.y == 10 { 130.0 } else { 60.0 };
        assert!(s.low < e && e < s.high, "{s:?} does not hold {e}");
    }
}

#[test]
fn a_moving_glint_is_not_a_hot_site() {
    let scene = glint(900.0, 0.8);
    let groups = sampled(8, 1.5, scene, &[]);
    // The control: within one group the glint does look like one.
    assert!(groups.iter().any(|g| !g.is_empty()));
    assert_eq!(recurring(&groups, travel(1.5)).0, []);
}

#[test]
fn a_glint_that_never_moves_is_left_alone_and_counted() {
    let (sites, still) = recurring(&sampled(8, 0.0, glint(900.0, 0.8), &[]), travel(0.0));
    assert_eq!(sites, []);
    assert!(still.still >= 1);
}

#[test]
fn a_site_too_weak_to_show_as_a_line_is_mapped_too() {
    // Such sites are most of the dots on a black ground.
    let hot = [(20, 10, 14.0), (31, 25, 28.0)];
    let (sites, _) = recurring(&sampled(8, 1.5, |_, _| 3.0, &hot), travel(1.5));
    assert_eq!(places(&sites), [(20, 10), (31, 25)]);
}

/// [`sampled`] on a still picture, with 300 of the stack's glints added to
/// one group's list (the frames here are too small to hold them): `share`
/// is what the lens puts on the ring.
fn still_with_glints(share: f32, hot: &[(usize, usize, f32)]) -> (Vec<Site>, LeftAlone) {
    // As wide as green light at the beetle's f/8 (cutoff 0.404 cycles a px).
    let mut groups = sampled(8, 0.0, glint(900.0, 1.08), hot);
    groups[3].extend((0..300).map(|i| StandOut {
        x: 1000 + i,
        y: 1000,
        excess: 100.0,
        spread: 100.0 * share,
        light: Some(0.7),
    }));
    recurring(&groups, travel(0.0))
}

#[test]
fn where_nothing_moves_only_an_isolated_site_is_mapped() {
    let (sites, still) = still_with_glints(0.3, &[(28, 18, 130.0)]);
    assert_eq!(places(&sites), [(28, 18)]);
    // The glint itself recurs in every group and is refused.
    assert!(still.still >= 1);
    // The limit of it: within some six px of a bright glint its skirt lights the
    // site's ring as much as the site, and the site is missed.
    assert_eq!(still_with_glints(0.3, &[(24, 18, 130.0)]).0, []);
}

#[test]
fn where_the_lens_is_too_sharp_to_tell_nothing_still_is_mapped() {
    let (sites, still) = still_with_glints(0.02, &[(28, 18, 130.0)]);
    assert_eq!(sites, []);
    assert!(still.still >= 2);
    // Nor with no glints to judge the lens by.
    let groups = sampled(8, 0.0, |_, _| 3.0, &[(28, 18, 130.0)]);
    let (sites, left) = recurring(&groups, travel(0.0));
    assert_eq!((sites, left.still), (vec![], 1));
}

#[test]
fn a_frame_that_is_warmer_as_a_whole_is_followed_where_there_is_detail() {
    let quiet: Vec<(u32, u32)> = (0..10).map(|i| (4 + 4 * i, 32)).collect();
    let mut at = quiet.clone();
    at.push((20, 18));
    let sites: Vec<_> = at.iter().map(|&(x, y)| (x, y, 110.0, 150.0)).collect();
    let m = map(&sites);
    let hot = |f: f32| -> Vec<(usize, usize, f32)> {
        at.iter()
            .map(|&(x, y)| (x as usize, y as usize, 130.0 * f))
            .collect()
    };
    let scene = glint(3000.0, 1.0);
    let clean = shot(&mut Rng(3), (0.0, 0.0), scene, &[]);
    for f in [0.3, 1.0, 1.4] {
        let d = shot(&mut Rng(3), (0.0, 0.0), scene, &hot(f));
        assert!((m.factor(&view(&d), WHITE) - f).abs() < 0.05);
        let (out, _) = repaired(&m, &d);
        let i = 18 * W + 20;
        let off = f32::from(out[i]) - f32::from(clean[i]);
        assert!(off.abs() < 60.0, "{off} at {f}");
    }
}

#[test]
fn a_map_reads_back_from_its_text() {
    let m = map(&[(20, 10, 100.1, 170.3), (31, 25, 8.7, 11.0)]);
    let back = HotSites::from_text(&m.to_text(), noise()).unwrap();
    assert_eq!(back.sites(), m.sites());
    assert!(back.fits(W, H));
    let text = m.to_text();
    assert!(HotSites::from_text(&text[..text.len() - 9], noise()).is_none());
    assert!(HotSites::from_text("", noise()).is_none());
}

#[test]
fn noise_alone_gives_no_site() {
    for level in [0.0, 5.0, 400.0, 6000.0] {
        let (sites, _) = recurring(&sampled(8, 1.5, |_, _| level, &[]), travel(1.5));
        assert_eq!(sites, [], "at {level} DN");
    }
}

#[test]
fn a_site_needs_most_of_the_groups() {
    let one = StandOut {
        x: 9,
        y: 9,
        excess: 50.0,
        spread: 3.0,
        light: Some(0.0),
    };
    let of = |seen: usize, n: usize| {
        let g: Vec<_> = (0..n)
            .map(|i| if i < seen { vec![one] } else { vec![] })
            .collect();
        recurring(&g, |_, _, _| 100.0).0.len()
    };
    assert_eq!((of(4, 8), of(5, 8)), (0, 1));
    assert_eq!((of(3, 4), of(4, 4)), (0, 1));
    assert_eq!(of(3, 3), 0, "three groups are too few");
}

fn map(sites: &[(u32, u32, f32, f32)]) -> HotSites {
    let sites = sites
        .iter()
        .map(|&(x, y, low, high)| Site {
            x,
            y,
            low,
            high,
            seen: 8,
        })
        .collect();
    HotSites::new(W, H, sites, noise())
}

fn repaired(m: &HotSites, data: &[u16]) -> (Vec<u16>, Repaired) {
    let mut d = data.to_vec();
    let factor = m.factor(&view(data), WHITE);
    let r = m.repair(&mut d, view, WHITE, factor, None);
    (d, r)
}

#[test]
fn on_dark_ground_the_site_reads_as_its_surroundings_through_the_drift() {
    let m = map(&[(20, 10, 100.0, 170.0)]);
    for excess in [95.0, 130.0, 180.0] {
        let d = shot(&mut Rng(7), (0.0, 0.0), |_, _| 3.0, &[(20, 10, excess)]);
        let (out, r) = repaired(&m, &d);
        assert_eq!(r.changed, 1);
        let left = f32::from(out[10 * W + 20]) - BLACK - 3.0;
        assert!(left.abs() < 5.0, "{excess} DN leaves {left}");
        let others = (0..W * H).filter(|i| *i != 10 * W + 20);
        assert!(others.into_iter().all(|i| out[i] == d[i]));
    }
}

#[test]
fn a_pair_of_hot_sites_is_repaired_from_the_plain_neighbours() {
    let m = map(&[(20, 10, 110.0, 150.0), (22, 10, 110.0, 150.0)]);
    let hot = [(20, 10, 130.0), (22, 10, 130.0)];
    let d = shot(&mut Rng(11), (0.0, 0.0), |_, _| 3.0, &hot);
    let (out, _) = repaired(&m, &d);
    for x in [20, 22] {
        assert!((f32::from(out[10 * W + x]) - BLACK - 3.0).abs() < 5.0);
    }
}

#[test]
fn light_on_a_hot_site_is_kept() {
    let m = map(&[(20, 18, 110.0, 150.0)]);
    let scene = glint(3000.0, 1.0);
    let clean = shot(&mut Rng(3), (0.0, 0.0), scene, &[]);
    let d = shot(&mut Rng(3), (0.0, 0.0), scene, &[(20, 18, 130.0)]);
    let i = 18 * W + 20;
    let light = f32::from(clean[i]) - BLACK;
    assert!(light > 2000.0);
    let (out, _) = repaired(&m, &d);
    // The mapped excess is known to 20 DN, the shot's own noise is 30.
    let off = f32::from(out[i]) - f32::from(clean[i]);
    assert!(off.abs() < 60.0, "{off} of {light} DN");
}

#[test]
fn a_clipped_sample_is_left_alone() {
    let m = map(&[(20, 18, 110.0, 150.0)]);
    let mut d = shot(&mut Rng(3), (0.0, 0.0), |_, _| 3.0, &[]);
    d[18 * W + 20] = WHITE as u16;
    let (out, r) = repaired(&m, &d);
    assert_eq!((r.changed, r.clipped), (0, 1));
    assert_eq!(out, d);
}

#[test]
fn a_partial_decode_repairs_like_a_whole_one_or_gives_the_row_up() {
    let m = map(&[(20, 10, 110.0, 150.0), (30, 20, 110.0, 150.0)]);
    let hot = [(20, 10, 130.0), (30, 20, 130.0)];
    let d = shot(&mut Rng(5), (0.0, 0.0), |_, _| 3.0, &hot);
    let (whole, _) = repaired(&m, &d);
    let mut wanted = vec![false; H];
    wanted[10] = true;
    let need = m.rows_needed(&wanted, 0);
    let rows: Vec<usize> = (0..H).filter(|y| need[*y]).collect();
    assert_eq!(rows, [8, 9, 10, 11, 12]);
    // Rows 18 to 20 are held as well, 22 is not: site (30, 20) is given up.
    let mut held = need;
    held[18..=20].fill(true);
    let mut part = d.clone();
    for y in (0..H).filter(|y| !held[*y]) {
        part[y * W..(y + 1) * W].fill(0);
    }
    m.repair(
        &mut part,
        view,
        WHITE,
        m.factor(&view(&d), WHITE),
        Some(&mut held),
    );
    assert!(held[10] && !held[20]);
    assert_eq!(part[10 * W..11 * W], whole[10 * W..11 * W]);
}

/// Light on a mirror: `level` DN with a spot `sigma` px wide that is `share`
/// brighter at (19.5, 18.5), the middle of what red site (20, 18) reads in a
/// group's four shots.
fn mirror(level: f32, share: f32, sigma: f32) -> impl Fn(f32, f32) -> f32 + Copy {
    move |x, y| {
        let r = (x - 19.5).powi(2) + (y - 18.5).powi(2);
        level * (1.0 + share * (-r / (2.0 * sigma * sigma)).exp())
    }
}

/// What the lamp's white gives red, green and blue photosites.
const LAMP: [f32; 3] = [0.49, 1.0, 0.35];

/// `scene` in the lamp's light, as red, green and blue photosites answer to it.
fn lamp(scene: impl Fn(f32, f32) -> f32 + Copy) -> impl Fn(f32, f32, CfaPlane) -> f32 + Copy {
    move |x, y, plane| {
        scene(x, y)
            * match plane {
                CfaPlane::R => LAMP[0],
                CfaPlane::B => LAMP[2],
                _ => 1.0,
            }
    }
}

/// `n` sampled groups of a scene that rests on the sensor, while the sensor's
/// own steps inside a group move over it. `slipped` groups took none of them.
fn resting(
    n: usize,
    slipped: usize,
    scene: impl Fn(f32, f32, CfaPlane) -> f32 + Copy,
    hot: &[(usize, usize, f32)],
) -> Vec<Vec<StandOut>> {
    resting_under(LAMP, n, slipped, scene, hot)
}

/// [`resting`], the finder told that the lamp's colour is `white`.
fn resting_under(
    white: [f32; 3],
    n: usize,
    slipped: usize,
    scene: impl Fn(f32, f32, CfaPlane) -> f32 + Copy,
    hot: &[(usize, usize, f32)],
) -> Vec<Vec<StandOut>> {
    let mut rng = Rng(0x9e37_79b9_7f4a_7c15);
    (0..n)
        .map(|g| {
            let shots = SHOTS.map(|(dx, dy)| {
                let (dx, dy) = if g < slipped {
                    (0.0, 0.0)
                } else {
                    (dx as f32, dy as f32)
                };
                let seen = |x: f32, y: f32| {
                    let plane = CfaPlane::rggb_at((x - dx) as usize, (y - dy) as usize);
                    scene(x, y, plane)
                };
                shot(&mut rng, (dx, dy), seen, hot)
            });
            stand_outs(&[0, 1, 2, 3].map(|i| view(&shots[i])), &noise(), white)
        })
        .collect()
}

/// Lane qf-hotguard, fault 1. A reflection of the lamp rests on the sensor
/// while the alignment says that the picture moved: 19 of 104 sites of the
/// Sternocera's pass B were such places.
#[test]
fn light_that_rests_on_the_sensor_is_not_a_hot_site() {
    for slipped in [0, 3] {
        let groups = resting(8, slipped, lamp(mirror(9000.0, 0.25, 1.2)), &[]);
        // The control: the place does stand out in every group.
        assert!(groups.iter().all(|g| !g.is_empty()));
        let (sites, left) = recurring(&groups, travel(1.5));
        assert_eq!(sites, [], "{slipped} groups slipped");
        assert!(left.light >= 1 && left.unread == 0, "{left:?}");
    }
}

/// The opposite error: a hot site under the same resting light is found.
#[test]
fn a_hot_site_under_bright_light_is_mapped() {
    for level in [300.0, 3000.0, 9000.0] {
        let hot = [(34, 10, 0.2 * level), (31, 25, 0.2 * level)];
        let groups = resting(8, 0, lamp(mirror(level, 0.25, 1.2)), &hot);
        let (sites, _) = recurring(&groups, travel(1.5));
        assert_eq!(places(&sites), [(34, 10), (31, 25)], "at {level} DN");
    }
}

/// Where every photosite beside it is clipped nothing tells a hot site from
/// light: neither is mapped, and no sample there changes.
#[test]
fn a_place_among_clipped_photosites_is_left_alone() {
    let hot = [(20, 18, 900.0)];
    let groups = resting(8, 0, lamp(|_, _| 20000.0), &hot);
    assert!(groups.iter().all(|g| !g.is_empty()));
    let (sites, left) = recurring(&groups, travel(1.5));
    assert_eq!((sites, left.unread), (vec![], 1));
}

/// Two groups that can be read are enough: a site that lies under a clipped
/// reflection for most of a stack would still draw its line in the rest.
#[test]
fn a_site_that_is_clipped_round_in_most_groups_is_mapped_by_the_others() {
    let hot = [(20, 18, 900.0)];
    let bright = resting(8, 0, lamp(|_, _| 20000.0), &hot);
    let dark = resting(8, 0, lamp(|_, _| 20.0), &hot);
    let of = |n: usize| {
        let groups: Vec<_> = (0..8)
            .map(|g| if g < n { &dark[g] } else { &bright[g] }.clone())
            .collect();
        places(&recurring(&groups, travel(1.5)).0)
    };
    assert_eq!(of(2), [(20, 18)]);
    assert_eq!(of(1), []);
}

/// Where all the light is of one colour the photosites beside have none of
/// their own to compare, and nothing is mapped.
#[test]
fn where_the_photosites_beside_are_dark_they_are_no_witness() {
    let spot = mirror(4000.0, 0.5, 1.2);
    let red = move |x, y, plane| {
        if plane == CfaPlane::R {
            spot(x, y)
        } else {
            0.0
        }
    };
    let (sites, left) = recurring(&resting(8, 0, red, &[]), travel(1.5));
    assert_eq!((sites, left.unread), (vec![], 1));
}

/// The limit of the test, in the open: a spot of one colour that rests on
/// ground of every colour. The greens beside a red site cannot see it.
#[test]
fn a_spot_of_one_colour_that_rests_is_still_taken_for_a_hot_site() {
    let spot = mirror(3000.0, 0.5, 1.2);
    let scene = move |x, y, plane| {
        if plane == CfaPlane::R {
            spot(x, y)
        } else {
            3000.0
        }
    };
    let (sites, _) = recurring(&resting(8, 0, scene, &[]), travel(1.5));
    assert_eq!(places(&sites), [(20, 18)]);
}

/// Lane qf-hotguard, fault 2. A site that is quiet for the first part of a
/// stack is in the map, and its frames from before keep what they show.
#[test]
fn a_site_that_switches_on_part_way_is_left_alone_before() {
    let ground = |_: f32, _: f32| 150.0;
    let hot = [(20, 10, 450.0)];
    let mut rng = Rng(0x9e37_79b9_7f4a_7c15);
    let groups: Vec<_> = (0..8)
        .map(|g| {
            let on = if g < 2 { &[][..] } else { &hot[..] };
            let shots = SHOTS.map(|_| shot(&mut rng, (0.0, 0.0), ground, on));
            stand_outs(&[0, 1, 2, 3].map(|i| view(&shots[i])), &noise(), LAMP)
        })
        .collect();
    let (sites, _) = recurring(&groups, travel(1.5));
    assert_eq!(places(&sites), [(20, 10)]);
    let m = HotSites::new(W, H, sites, noise());
    let i = 10 * W + 20;
    // On: the excess goes.
    let on = shot(&mut Rng(7), (0.0, 0.0), ground, &hot);
    let left = f32::from(repaired(&m, &on).0[i]) - BLACK - 150.0;
    assert!(left.abs() < 40.0, "on, {left} DN are left");
    // Quiet: the sample stays as it is.
    let off = shot(&mut Rng(7), (0.0, 0.0), ground, &[]);
    assert_eq!(repaired(&m, &off).0[i], off[i], "quiet, and changed");
}

/// Sites with two levels change from shot to shot: in the lower one what the
/// site shows is taken, and no hole is left.
#[test]
fn a_lower_state_loses_what_it_shows_and_no_more() {
    let m = map(&[(20, 10, 170.0, 230.0)]);
    let i = 10 * W + 20;
    for state in [0.0, 60.0, 110.0, 200.0] {
        let d = shot(&mut Rng(9), (0.0, 0.0), |_, _| 5.0, &[(20, 10, state)]);
        let left = f32::from(repaired(&m, &d).0[i]) - BLACK - 5.0;
        assert!(left.abs() < 7.0, "of {state} DN {left} are left");
    }
}

/// An edge of `step` DN through the ring of site (20, 18): the site and five of
/// its neighbours lie on the dark side, at 40 DN, and three on the bright one.
fn edge(step: f32) -> impl Fn(f32, f32) -> f32 + Copy {
    move |x, _| if x < 21.0 { 40.0 } else { 40.0 + step }
}

/// The allowance for structure in the ring, both ways: what it saves and what
/// it hides.
#[test]
fn structure_in_the_ring_is_allowed_for_at_a_price() {
    let i = 18 * W + 20;
    // A hot site in a dark gap one photosite wide: six of its neighbours lie on
    // the bright sides.
    let bright_ring = |x: f32, _: f32| if (x - 20.0).abs() < 1.0 { 40.0 } else { 700.0 };
    let m = map(&[(20, 18, 340.0, 460.0)]);
    let d = shot(&mut Rng(3), (0.0, 0.0), bright_ring, &[(20, 18, 400.0)]);
    // By the noise alone the excess would be ruled out: the hot site reads less
    // than its ring does.
    let sigma = noise().sigma(CfaPlane::R, 700.0 + 460.0);
    let over = f32::from(d[i]) - BLACK - 700.0;
    assert!(over < 340.0 - STAND_OUT_SIGMA * sigma);
    // With the allowance the map is trusted and the excess goes.
    let left = f32::from(repaired(&m, &d).0[i]) - BLACK - 40.0;
    assert!(left.abs() < 70.0, "{left} of 400 DN are left");

    // Structure alone, the site quiet: it lies in the corner of a bright shape,
    // 300 DN over most of its ring. By the noise alone that would be a lower
    // state of the site and would be taken; it is the picture's own light.
    let m = map(&[(20, 18, 850.0, 1150.0)]);
    let corner = |x: f32, y: f32| if x >= 20.0 && y >= 18.0 { 340.0 } else { 40.0 };
    let quiet = shot(&mut Rng(3), (0.0, 0.0), corner, &[]);
    assert!(300.0 > STAND_OUT_SIGMA * noise().sigma(CfaPlane::R, 340.0));
    assert_eq!(repaired(&m, &quiet).0[i], quiet[i], "the corner is kept");

    // The price: a weak lower state is hidden by the same kind of structure.
    let scene = edge(300.0);
    let low = shot(&mut Rng(3), (0.0, 0.0), scene, &[(20, 18, 90.0)]);
    assert!(90.0 > STAND_OUT_SIGMA * noise().sigma(CfaPlane::R, 40.0));
    assert_eq!(repaired(&m, &low).0[i], low[i], "90 DN stay in the sample");
    // On quiet ground they go.
    let flat = shot(&mut Rng(3), (0.0, 0.0), |_, _| 40.0, &[(20, 18, 90.0)]);
    let left = f32::from(repaired(&m, &flat).0[i]) - BLACK - 40.0;
    assert!(left.abs() < 20.0, "{left} DN are left");
}

/// The lamp's white on ground of another colour: `skin` DN in red, green and
/// blue, and a glint of `peak` DN at the middle of what `site` reads.
fn glint_on(
    skin: [f32; 3],
    peak: f32,
    sigma: f32,
    site: (f32, f32),
) -> impl Fn(f32, f32, CfaPlane) -> f32 + Copy {
    let white = lamp(move |x, y| {
        let r = (x - site.0 + 0.5).powi(2) + (y - site.1 - 0.5).powi(2);
        peak * (-r / (2.0 * sigma * sigma)).exp()
    });
    move |x, y, plane| {
        let ground = match plane {
            CfaPlane::R => skin[0],
            CfaPlane::B => skin[2],
            _ => skin[1],
        };
        ground + white(x, y, plane)
    }
}

/// Grey, red, and the greens and blues of a beetle's shell.
const SKINS: [[f32; 3]; 7] = [
    [490.0, 1000.0, 350.0],
    [98.0, 1000.0, 200.0],
    [49.0, 1000.0, 100.0],
    [30.0, 700.0, 700.0],
    [5.0, 100.0, 20.0],
    [1000.0, 200.0, 70.0],
    [0.0, 0.0, 0.0],
];

/// How many of the white glints that rest on the seven skins are mapped, the
/// lamp's colour given as `lamp`: three heights and three widths at a red, a
/// green and a blue site; and how many places stood out in most groups.
fn glints_mapped(lamp: [f32; 3]) -> (usize, usize) {
    let (mut mapped, mut stood) = (0, 0);
    for skin in SKINS {
        for site in [(20.0, 18.0), (21.0, 18.0), (21.0, 19.0)] {
            for peak in [300.0, 1000.0, 4000.0] {
                for sigma in [0.9, 1.2, 1.6] {
                    let scene = glint_on(skin, peak, sigma, site);
                    let groups = resting_under(lamp, 8, 0, scene, &[]);
                    let (sites, left) = recurring(&groups, travel(1.5));
                    mapped += sites.len();
                    stood += sites.len() + left.light + left.unread;
                }
            }
        }
    }
    (mapped, stood)
}

/// Review of qf-hotguard: a white glint that rests on green or blue-green skin
/// is far redder than its ground, and passed for a hot site at a red photosite.
#[test]
fn a_white_glint_that_rests_on_coloured_skin_is_not_a_hot_site() {
    let (mapped, stood) = glints_mapped(LAMP);
    assert!(stood >= 100, "only {stood} stood out");
    assert_eq!(mapped, 0, "of {stood}");
}

/// The frame's white balance is the camera's guess or a hand's setting.
#[test]
fn the_lamp_s_colour_may_be_wrong_by_a_factor_of_two() {
    for k in [0.5, 2.0] {
        let (mapped, stood) = glints_mapped([LAMP[0] * k, 1.0, LAMP[2] * k]);
        assert_eq!(mapped, 0, "red and blue times {k}: of {stood}");
    }
}

/// With no white balance the lamp is taken for one that all photosites answer
/// to alike, and the same glints are refused.
#[test]
fn without_a_white_balance_the_places_are_still_judged() {
    let (mapped, stood) = glints_mapped(lamp_colour(None));
    assert_eq!(mapped, 0, "of {stood}");
    let white = lamp_colour(Some([2.0, 1.0, 4.0]));
    assert_eq!(white, [0.5, 1.0, 0.25]);
}

/// A hot site stays one on every skin.
#[test]
fn a_hot_site_on_coloured_skin_is_mapped() {
    for skin in SKINS {
        for site in [(20, 18), (21, 18), (21, 19)] {
            let scene = glint_on(skin, 0.0, 1.0, (0.0, 0.0));
            let groups = resting(8, 0, scene, &[(site.0, site.1, 300.0)]);
            let (sites, left) = recurring(&groups, travel(1.5));
            let site = (site.0 as u32, site.1 as u32);
            assert_eq!(places(&sites), [site], "on {skin:?}: {left:?}");
        }
    }
}

/// Eight groups that each show one site of 100 DN, its neighbours the share of
/// it that is given for the group.
fn with_shares(shares: [f32; 8]) -> Vec<Site> {
    let groups: Vec<_> = shares
        .iter()
        .map(|share| {
            vec![StandOut {
                x: 20,
                y: 10,
                excess: 100.0,
                spread: 3.0,
                light: Some(*share),
            }]
        })
        .collect();
    recurring(&groups, travel(1.5)).0
}

/// The quarter from both sides. Hot sites of eight captures show 0.23 beside
/// them at the most, but for nine weak ones of 6,225 in one; light shows 0.41
/// at the least by geometry, and noise widens both.
#[test]
fn the_limit_lies_between_hot_sites_and_light() {
    assert_eq!(with_shares([0.22; 8]).len(), 1);
    assert_eq!(with_shares([0.30; 8]).len(), 0);
}

/// The groups vote by their median: a glint that lies on the site in three of
/// them does not hide it, and three quiet readings do not clear light.
#[test]
fn the_median_of_the_groups_decides() {
    assert_eq!(
        with_shares([0.0, 0.7, 0.0, 0.7, 0.0, 0.7, 0.0, 0.0]).len(),
        1
    );
    assert_eq!(
        with_shares([0.6, 0.0, 0.6, 0.0, 0.6, 0.0, 0.6, 0.6]).len(),
        0
    );
}

/// Of the four photosites that touch a site the middle two speak. One that is
/// hot itself does not make its neighbour light, and a dead one does not make
/// light a hot site.
#[test]
fn one_odd_photosite_beside_does_not_decide() {
    let hot = [(20, 18, 200.0), (20, 19, 2000.0)];
    let groups = resting(8, 0, lamp(|_, _| 20.0), &hot);
    let (sites, _) = recurring(&groups, travel(1.5));
    assert!(places(&sites).contains(&(20, 18)), "{sites:?}");

    let dead = [(20, 19, -1e5)];
    let groups = resting(8, 0, lamp(mirror(3000.0, 0.5, 1.2)), &dead);
    let (sites, left) = recurring(&groups, travel(1.5));
    assert!(!places(&sites).contains(&(20, 18)), "{sites:?}");
    assert!(left.light >= 1, "{left:?}");
}

/// Red touches a green site on one axis and blue on the other, and each is read
/// against its own colour: on red skin the two lie far apart.
#[test]
fn a_green_site_is_judged_by_red_and_blue_apart() {
    let skin = [4000.0, 1000.0, 100.0];
    let scene = glint_on(skin, 1500.0, 1.2, (21.0, 18.0));
    let groups = resting(8, 0, scene, &[]);
    let shares: Vec<f32> = groups
        .iter()
        .flatten()
        .filter(|s| (s.x, s.y) == (21, 18))
        .filter_map(|s| s.light)
        .collect();
    assert_eq!(shares.len(), 8);
    // White light: about as much beside the site as on it, or more.
    assert!(shares.iter().all(|s| *s > 0.5), "{shares:?}");
}

/// Six mapped sites, five of them round one: too few plain neighbours are
/// left to tell its excess from light. Such a sample keeps what it reads.
#[test]
fn without_plain_neighbours_no_hole_is_made() {
    let near = RING.iter().take(5);
    let near: Vec<_> = near.map(|(dx, dy)| (20 + dx, 18 + dy)).collect();
    let mut sites: Vec<_> = near
        .iter()
        .map(|(x, y)| (*x as u32, *y as u32, 350.0, 450.0))
        .collect();
    sites.push((20, 18, 350.0, 450.0));
    let m = map(&sites);
    let i = 18 * W + 20;
    for ground in [20.0, 600.0, 3000.0] {
        for excess in [0.0, 400.0] {
            let mut hot: Vec<_> = near
                .iter()
                .map(|(x, y)| (*x as usize, *y as usize, 400.0))
                .collect();
            hot.push((20, 18, excess));
            let d = shot(&mut Rng(5), (0.0, 0.0), |_, _| ground, &hot);
            let after = repaired(&m, &d).0[i];
            assert_eq!(after, d[i], "{excess} DN on {ground}");
        }
    }
}

/// A sample that reads less than the mapped excess cannot hold it, whatever its
/// neighbours do: a quiet site in a dark gap between bright sides.
#[test]
fn a_quiet_site_in_a_dark_gap_is_left_alone() {
    let gap = |x: f32, _: f32| if (x - 20.0).abs() < 1.0 { 40.0 } else { 1240.0 };
    let m = map(&[(20, 18, 340.0, 460.0)]);
    let i = 18 * W + 20;
    let d = shot(&mut Rng(3), (0.0, 0.0), gap, &[]);
    // The ring alone does not rule the excess out.
    let sigma = noise().sigma(CfaPlane::R, 1240.0 + 460.0);
    let ring: Vec<f32> = RING
        .iter()
        .map(|(dx, dy)| f32::from(d[(18 + dy) as usize * W + (20 + dx) as usize]))
        .collect();
    let mean = ring.iter().sum::<f32>() / 8.0;
    let scatter = ring.iter().map(|v| (v - mean).powi(2)).sum::<f32>() / 7.0;
    let over = 40.0 - 1240.0;
    assert!(over > 340.0 - STAND_OUT_SIGMA * (sigma * sigma + scatter).sqrt());
    assert_eq!(repaired(&m, &d).0[i], d[i]);
}

/// Ground that is dark in green and bright in red and blue, so that at a green
/// site the lamp's colour and not the ground's sets the ratio.
const VIOLET: [f32; 3] = [1000.0, 200.0, 1000.0];
/// A lamp that sets no floor at a green site.
const NO_FLOOR: [f32; 3] = [1e9, 1.0, 1e9];

/// The floor holds at green sites too, and it is the site's colour over the
/// neighbour's: the other way round it would be 0.49 and 0.35 here, not 2.0
/// and 2.9.
#[test]
fn a_white_glint_at_a_green_site_is_held_by_the_lamp_s_colour() {
    let (mut mapped, mut without, mut stood) = (0, 0, 0);
    for peak in [1000.0, 2000.0] {
        for sigma in [0.5, 0.7, 0.9] {
            let scene = glint_on(VIOLET, peak, sigma, (21.0, 18.0));
            let of = |lamp| recurring(&resting_under(lamp, 8, 0, scene, &[]), travel(1.5));
            let (sites, left) = of(LAMP);
            mapped += sites.len();
            stood += sites.len() + left.light + left.unread;
            without += of(NO_FLOOR).0.len();
        }
    }
    assert_eq!((stood, without), (6, 6), "the control: without a floor");
    assert_eq!(mapped, 0, "of {stood}");
}

/// What the neighbours show is multiplied, and their noise with it: a weak
/// place that they could speak for without the floor is left alone with it.
#[test]
fn the_noise_of_the_photosites_beside_grows_with_the_floor() {
    let scene = glint_on(VIOLET, 0.0, 1.0, (0.0, 0.0));
    let of = |lamp, excess| {
        let groups = resting_under(lamp, 8, 0, scene, &[(21, 18, excess)]);
        let (sites, left) = recurring(&groups, travel(1.5));
        (places(&sites), left.unread)
    };
    assert_eq!(of(NO_FLOOR, 55.0), (vec![(21, 18)], 0));
    assert_eq!(of(LAMP, 55.0), (vec![], 1));
    // A stronger one they can speak for.
    assert_eq!(of(LAMP, 300.0), (vec![(21, 18)], 0));
}

/// Four plain neighbours are enough to repair a site, and five.
#[test]
fn four_plain_neighbours_are_enough() {
    let i = 18 * W + 20;
    for near in [3, 4] {
        let mut at: Vec<_> = RING.iter().take(near).collect();
        at.push(&(0, 0));
        let at: Vec<_> = at.iter().map(|(dx, dy)| (20 + dx, 18 + dy)).collect();
        let sites: Vec<_> = at
            .iter()
            .map(|(x, y)| (*x as u32, *y as u32, 350.0, 450.0))
            .collect();
        let hot: Vec<_> = at
            .iter()
            .map(|(x, y)| (*x as usize, *y as usize, 400.0))
            .collect();
        let d = shot(&mut Rng(5), (0.0, 0.0), |_, _| 20.0, &hot);
        let left = f32::from(repaired(&map(&sites), &d).0[i]) - BLACK - 20.0;
        assert!(left.abs() < 20.0, "{left} DN with {} plain", 8 - near);
    }
}
