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
            stand_outs(&[0, 1, 2, 3].map(|i| view(&shots[i])), &noise())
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
    assert_eq!(still, 0);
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
    assert!(still >= 1);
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
fn still_with_glints(share: f32, hot: &[(usize, usize, f32)]) -> (Vec<Site>, usize) {
    // As wide as green light at the beetle's f/8 (cutoff 0.404 cycles a px).
    let mut groups = sampled(8, 0.0, glint(900.0, 1.08), hot);
    groups[3].extend((0..300).map(|i| StandOut {
        x: 1000 + i,
        y: 1000,
        excess: 100.0,
        spread: 100.0 * share,
    }));
    recurring(&groups, travel(0.0))
}

#[test]
fn where_nothing_moves_only_an_isolated_site_is_mapped() {
    let (sites, still) = still_with_glints(0.3, &[(28, 18, 130.0)]);
    assert_eq!(places(&sites), [(28, 18)]);
    // The glint itself recurs in every group and is refused.
    assert!(still >= 1);
    // The limit of it: within some six px of a bright glint its skirt lights the
    // site's ring as much as the site, and the site is missed.
    assert_eq!(still_with_glints(0.3, &[(24, 18, 130.0)]).0, []);
}

#[test]
fn where_the_lens_is_too_sharp_to_tell_nothing_still_is_mapped() {
    let (sites, still) = still_with_glints(0.02, &[(28, 18, 130.0)]);
    assert_eq!(sites, []);
    assert!(still >= 2);
    // Nor with no glints to judge the lens by.
    let groups = sampled(8, 0.0, |_, _| 3.0, &[(28, 18, 130.0)]);
    assert_eq!(recurring(&groups, travel(0.0)), (vec![], 1));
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

/// Light on a mirror: `level` DN of green with a spot `sigma` px wide that is
/// `share` brighter at (19.5, 18.5), the middle of what red site (20, 18) reads in a
/// group's four shots.
fn mirror(level: f32, share: f32, sigma: f32) -> impl Fn(f32, f32) -> f32 + Copy {
    move |x, y| {
        let r = (x - 19.5).powi(2) + (y - 18.5).powi(2);
        level * (1.0 + share * (-r / (2.0 * sigma * sigma)).exp())
    }
}

/// [`shot`] with each photosite reading its own share of white light.
fn coloured_shot(
    rng: &mut Rng,
    shift: (f32, f32),
    scene: impl Fn(f32, f32) -> f32,
    hot: &[(usize, usize, f32)],
) -> Vec<u16> {
    let share = |x: f32, y: f32| {
        match (
            (x - shift.0).round() as i32 % 2,
            (y - shift.1).round() as i32 % 2,
        ) {
            (0, 0) => 0.49,
            (1, 1) => 0.35,
            _ => 1.0,
        }
    };
    shot(rng, shift, |x, y| scene(x, y) * share(x, y), hot)
}

/// `n` sampled groups of a scene that rests on the sensor. The sensor's own
/// steps inside a group still move it.
fn resting(
    n: usize,
    scene: impl Fn(f32, f32) -> f32 + Copy,
    hot: &[(usize, usize, f32)],
) -> Vec<Vec<StandOut>> {
    let mut rng = Rng(0x9e37_79b9_7f4a_7c15);
    (0..n)
        .map(|_| {
            let shots = SHOTS.map(|(dx, dy)| {
                coloured_shot(&mut rng, (dx as f32, dy as f32), scene, hot)
            });
            stand_outs(&[0, 1, 2, 3].map(|i| view(&shots[i])), &noise())
        })
        .collect()
}

/// Lane qf-hotguard, fault 1. A reflection of the lamp rests on the sensor
/// while the alignment says that the picture moved: 19 of 104 sites of the
/// Sternocera's pass B were such places.
#[test]
fn light_that_rests_on_the_sensor_is_not_a_hot_site() {
    let groups = resting(8, mirror(9000.0, 0.25, 1.2), &[]);
    // The control: the place does stand out in every group.
    assert!(groups.iter().all(|g| !g.is_empty()));
    assert_eq!(recurring(&groups, travel(1.5)).0, []);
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
            stand_outs(&[0, 1, 2, 3].map(|i| view(&shots[i])), &noise())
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
