//! The second read on a made stack: a dark floor with grain beside a glint whose
//! blur rim sweeps over it, a hair, and black ground; and that neutral numbers
//! give today's merge back.

use super::*;

const W: usize = 320;
const H: usize = 256;
const PLANES: usize = 24;
/// The plane the floor and the hair are sharp in, and the glint's.
const SHARP: usize = 9;
const GLINT: usize = 8;
/// `[x, y, w, h]` in sites: the pit's floor, the hair's surroundings, the ground.
const PIT: [usize; 4] = [78, 78, 36, 36];
const HAIR: [usize; 4] = [176, 60, 24, 72];
const GROUND: [usize; 4] = [264, 24, 48, 144];
const HAIR_AT: usize = 188;
const GLINT_AT: (f32, f32) = (60.0, 96.0);

/// About a normal number, for a seed and a place.
fn draw(s: usize, i: usize) -> f32 {
    let mut sum = 0.0;
    let mut v = (s as u64 + 1).wrapping_mul(0x9E37_79B9_7F4A_7C15) ^ (i as u64);
    for _ in 0..4 {
        v = (v ^ (v >> 31)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        v = (v ^ (v >> 29)).wrapping_mul(0x94D0_49BB_1331_11EB);
        sum += (v >> 40) as f32 / (1u64 << 24) as f32 - 0.5;
    }
    sum * 1.732
}

fn blur(a: &mut [f32], radius: f32) {
    let size = LevelSize {
        width: W,
        height: H,
    };
    let mut scratch = vec![0.0; W * H + W];
    // The kernel's variance is 1, so n passes have a spread of the root of n.
    for _ in 0..(radius * radius).round() as usize {
        smooth5(a, size, &mut scratch);
    }
}

/// The scene without noise as plane `j` sees it, a light for each site.
fn scene(j: usize, dark: bool) -> Vec<f32> {
    let mut grain: Vec<f32> = (0..W * H).map(|i| draw(7, i)).collect();
    blur(&mut grain, 1.0);
    let mut a = vec![0.0; W * H];
    for (i, a) in a.iter_mut().enumerate() {
        let x = i % W;
        *a = match x {
            0..150 => 90.0 + if dark { 110.0 * grain[i] } else { 0.0 },
            150..240 => 1500.0 + 500.0 * grain[i] + if x == HAIR_AT { 1500.0 } else { 0.0 },
            _ => 0.0,
        };
    }
    blur(&mut a, 0.6 * j.abs_diff(SHARP) as f32);
    let r = 1.5 + 6.0 * j.abs_diff(GLINT) as f32;
    for (i, a) in a.iter_mut().enumerate() {
        let (dx, dy) = ((i % W) as f32 - GLINT_AT.0, (i / W) as f32 - GLINT_AT.1);
        let d = (dx * dx + dy * dy).sqrt();
        // A disc of the glint's light with a soft edge.
        let edge = ((r - d) / 10.0 + 0.5).clamp(0.0, 1.0);
        *a += 1e6 / (r * r).max(30.0) * edge * edge * (3.0 - 2.0 * edge);
    }
    a
}

struct Made {
    planes: Vec<Vec<f32>>,
    luma: Vec<f32>,
    variance: Vec<f32>,
}

impl Made {
    fn get(&self) -> (Vec<&[f32]>, &[f32], &[f32]) {
        let planes = self.planes.iter().map(Vec::as_slice).collect();
        (planes, &self.luma, &self.variance)
    }
}

/// Plane `j` as twelve site planes with their noise, and the luma's variance.
fn plane(j: usize) -> Made {
    let scene = scene(j, true);
    let planes: Vec<Vec<f32>> = (0..12)
        .map(|c| {
            let of = |i: usize| {
                let v = scene[i];
                v + (1.8 + 0.4 * v.max(0.0)).sqrt() * draw(100 + 12 * j + c, i)
            };
            (0..W * H).map(of).collect()
        })
        .collect();
    let luma: Vec<f32> = (0..W * H)
        .map(|i| 0.5 * (planes[1][i] + planes[2][i]))
        .collect();
    let variance = luma.iter().map(|v| 0.9 + 0.2 * v.max(0.0)).collect();
    Made {
        planes,
        luma,
        variance,
    }
}

fn config() -> MergeConfig {
    MergeConfig {
        relative_evidence: Some(RelativeEvidence::with_floor()),
        bands: 5,
        ..Default::default()
    }
}

fn first(stack: &[Made]) -> BandMerge {
    first_with(stack, config())
}

fn first_with(stack: &[Made], cfg: MergeConfig) -> BandMerge {
    let mut m = BandMerge::new(W, H, 12, cfg);
    let mut ws = FrameWorkspace::new(&m.sizes.clone(), 12);
    for p in stack {
        let (planes, luma, variance) = p.get();
        ws.next_frame();
        m.add_frame_with_gain(&planes, luma, variance, None, &mut ws);
    }
    m
}

/// The planes' noise as [`plane`] made it: the model's, once over.
fn seen(stack: &[Made]) -> Extremes {
    let mut noise = Extremes::new(W * H, SiteNoise::BY_HAND);
    for p in stack {
        noise.see(&p.luma, &p.variance);
    }
    noise
}

/// The range rule stands on every plane that was merged, or on none.
#[test]
#[should_panic(expected = "planes noted in the first read, and merged")]
fn a_plane_that_was_not_noted_stops_the_second_read() {
    let m = first(&stack()[1..]);
    let _ = PitRead::new(m.clone(), &m.finish_plan(), PitMode::Form, seen(stack()));
}

fn second(m: &BandMerge, stack: &[Made], wide: bool, n: Numbers, other: usize) -> PitRead {
    let mut read = PitRead::with_numbers(m.clone(), &m.finish_plan(), wide, seen(stack), n);
    for (j, p) in stack.iter().enumerate() {
        let (planes, luma, variance) = p.get();
        let of = |planes, luma, variance| PlaneIn {
            planes,
            luma,
            variance,
            beta: None,
        };
        if other == 0 {
            read.add(of(&planes, luma, variance));
        } else {
            let (q, l, v) = stack[(j + other) % stack.len()].get();
            read.add_judged_by(of(&planes, luma, variance), of(&q, l, v));
        }
    }
    read
}

fn inside([x, y, w, h]: [usize; 4]) -> impl Iterator<Item = usize> {
    (y..y + h).flat_map(move |r| (x..x + w).map(move |c| r * W + c))
}

/// The green light of a picture.
fn green(light: &[Vec<f32>]) -> Vec<f32> {
    mean_of(SITE_LIFT_SLOTS[1].map(|c| light[c].as_slice()))
}

/// The spread of `a`'s detail over that of `b`, and how alike they are.
fn against(a: &[f32], b: &[f32], area: [usize; 4]) -> (f64, f64) {
    let fine = |v: &[f32]| {
        let mut soft = v.to_vec();
        blur(&mut soft, 3.0);
        let d = |i: usize| f64::from(v[i] - soft[i]);
        let all: Vec<f64> = inside(area).map(d).collect();
        let mean = all.iter().sum::<f64>() / all.len() as f64;
        all.into_iter().map(|x| x - mean).collect::<Vec<_>>()
    };
    let (a, b) = (fine(a), fine(b));
    let dot = |p: &[f64], q: &[f64]| p.iter().zip(q).map(|(p, q)| p * q).sum::<f64>();
    let (aa, bb) = (dot(&a, &a), dot(&b, &b));
    ((aa / bb).sqrt(), dot(&a, &b) / (aa * bb).sqrt())
}

fn stack() -> &'static [Made] {
    static STACK: OnceLock<Vec<Made>> = OnceLock::new();
    STACK.get_or_init(|| (0..PLANES).map(plane).collect())
}

fn merged() -> &'static (BandMerge, Vec<Vec<f32>>) {
    static MERGED: OnceLock<(BandMerge, Vec<Vec<f32>>)> = OnceLock::new();
    MERGED.get_or_init(|| {
        let m = first(stack());
        let light = m.finish(&mut Workspace::new(&m.sizes));
        (m, light)
    })
}

fn mended() -> &'static Mended {
    static MENDED: OnceLock<Mended> = OnceLock::new();
    MENDED.get_or_init(|| second(&merged().0, stack(), false, Numbers::PAGE, 0).finish())
}

fn bits(planes: &[Vec<f32>]) -> Vec<Vec<u32>> {
    let one = |p: &Vec<f32>| p.iter().map(|v| v.to_bits()).collect();
    planes.iter().map(one).collect()
}

/// How far two pictures are apart at most, over all sites and places.
fn farthest(a: &[Vec<f32>], b: &[Vec<f32>]) -> f32 {
    let pairs = a.iter().flatten().zip(b.iter().flatten());
    pairs.map(|(a, b)| (a - b).abs()).fold(0.0, f32::max)
}

#[test]
fn the_switch_takes_two_words() {
    use std::env::VarError;
    let from = |v: &str| pits_from(Ok(v.to_string()));
    assert_eq!(pits_from(Err(VarError::NotPresent)), Ok(false));
    assert_eq!(from("off"), Ok(false));
    assert_eq!(from(" two-reads "), Ok(true));
    for typo in ["", "on", "1", "two-read"] {
        assert!(from(typo).expect_err(typo).starts_with(PITS_ENV));
    }
}

#[test]
fn what_it_cannot_follow_it_refuses() {
    let no = |cfg, planes, lifted| PitRead::refusal(cfg, planes, lifted);
    assert_eq!(no(config(), 12, true), None);
    let with = |on: Option<RelativeEvidence>| MergeConfig {
        relative_evidence: on,
        ..config()
    };
    let floor = RelativeEvidence::with_floor();
    for on in [
        None,
        Some(RelativeEvidence::reviewed()),
        Some(RelativeEvidence {
            contrast: Some(ContrastFloor::new(0.03, 0.06)),
            ..floor
        }),
    ] {
        let why = no(with(on), 12, true).expect("refused");
        assert!(why.contains(COARSE_EVIDENCE_ENV), "{why}");
    }
    // The haze rule may act from 4 px on: the keys stay those of 8 px and up.
    let from_1 = with(Some(RelativeEvidence { finest: 1, ..floor }));
    assert_eq!(no(from_1, 12, true), None);
    let hull = |hull| MergeConfig { hull, ..config() };
    let gateless = MergeConfig {
        ensemble: false,
        ..config()
    };
    let flat = MergeConfig {
        bands: 4,
        ..config()
    };
    for (cfg, planes, lifted, says) in [
        (config(), 4, true, "four shots"),
        (config(), 12, false, "STREHL_SITE_LIFT"),
        (hull(Hull::Unclamped), 12, true, "STREHL_HULL"),
        (hull(Hull::PerLevel), 12, true, "hull"),
        (gateless, 12, true, "STREHL_PYRAMID_ENSEMBLE"),
        (flat, 12, true, "too small"),
    ] {
        let why = no(cfg, planes, lifted).expect(says);
        assert!(why.contains(says), "{why}");
    }
}

/// What the second read takes over is the first read's picture: collapsed and
/// clamped it is `finish`, to the bit.
#[test]
fn the_levels_it_takes_over_are_todays() {
    let (m, light) = merged();
    let mut read = PitRead::new(m.clone(), &m.finish_plan(), PitMode::Form, seen(stack()));
    let mut again = vec![Vec::new(); 12];
    read.picture(None, &SITE_LIFT_SLOTS, |read, slots, mut sites| {
        read.clamp(slots, &mut sites);
        for (c, site) in slots.into_iter().zip(sites) {
            again[c] = site;
        }
    });
    assert_eq!(bits(&again), bits(light));
}

/// Every plane let in with a factor of 1: the second read then sums today's own
/// weights, which it works out anew, and gives today's fine sizes. In 32 bits
/// and in 64.
#[test]
fn letting_everybody_in_gives_todays_levels() {
    let (m, _) = merged();
    for wide in [false, true] {
        let off = second(m, stack(), wide, Numbers::neutral(), 0).from_today();
        println!("everybody let in, {wide}: {off:?} DN off today's levels");
        assert!(off.iter().all(|v| *v < 0.02), "{off:?}");
    }
    // And under the haze rule from level 1 on, whose shares the weights at 4 px
    // then have too; without them that level alone is off.
    let floor = RelativeEvidence::with_floor();
    let from_1 = MergeConfig {
        relative_evidence: Some(RelativeEvidence { finest: 1, ..floor }),
        ..config()
    };
    let one = first_with(stack(), from_1);
    let off = second(&one, stack(), false, Numbers::neutral(), 0).from_today();
    println!("everybody let in, haze from level 1: {off:?}");
    assert!(off.iter().all(|v| *v < 0.02), "{off:?}");
    let other = second(m, stack(), false, Numbers::neutral(), 0);
    let apart = (0..12).map(|c| farthest_level(&other.made(1, c), one_level(&one, c)));
    assert!(apart.fold(0.0, f32::max) > 1.0, "level 1 is the rule's");
    // The form itself is not today's: the figure can tell.
    assert!(second(m, stack(), false, Numbers::PAGE, 0).from_today()[0] > 1.0);
}

/// Level 1 of channel `c` as a finished merge has it.
fn one_level(m: &BandMerge, c: usize) -> Vec<f32> {
    m.resolved(&m.finish_plan()).0[c].level(1).to_vec()
}

fn farthest_level(a: &[f32], b: Vec<f32>) -> f32 {
    a.iter()
        .zip(&b)
        .map(|(a, b)| (a - b).abs())
        .fold(0.0, f32::max)
}

/// The range rule asks the model at each site's own light, times what the merge's
/// noise was over it at the darkest and the brightest plane: at a thousandfold the
/// form acts nowhere, and the read says that no plane has the model's noise.
#[test]
fn the_range_rule_asks_the_noise_of_the_planes() {
    let (m, today) = merged();
    let with = |times: f32| {
        let mut noise = Extremes::new(W * H, SiteNoise::BY_HAND);
        for p in stack() {
            let variance: Vec<f32> = p.variance.iter().map(|v| times * v).collect();
            noise.see(&p.luma, &variance);
        }
        let mut read = PitRead::new(m.clone(), &m.finish_plan(), PitMode::Form, noise);
        for p in stack() {
            let (planes, luma, variance) = p.get();
            read.add(PlaneIn {
                planes: &planes,
                luma,
                variance,
                beta: None,
            });
        }
        (read.plain(), read.finish())
    };
    let share = |m: &[f32]| m.iter().sum::<f32>() / m.len() as f32;
    let ((plain, least), own) = with(1.0);
    assert!(plain == 1.0 && (least - 1.0).abs() < 1e-5);
    assert!(share(&own.mask) > 0.01, "{}", share(&own.mask));
    let ((plain, least), loud) = with(1e6);
    assert!(plain == 0.0 && least > 9e5);
    assert!(share(&loud.mask) < 0.001);
    assert!(farthest(&loud.light, today) > 0.0);
}

/// The model's lines by colour: what the merge's own noise model says at a light,
/// and half of green's for the luma.
#[test]
fn a_site_has_the_noise_of_its_colour() {
    let levels = crate::noise::Levels {
        black: 512.0,
        white: 15360.0,
    };
    let plane = |gain_dn_per_e, read_noise_e| crate::noise::PlaneNoise {
        gain_dn_per_e,
        read_noise_e,
        levels,
    };
    let planes = [
        plane(0.3, 3.0),
        plane(0.4, 3.3),
        plane(0.5, 2.0),
        plane(0.42, 3.4),
    ];
    let model = NoiseModel::new(planes, 100.0, crate::noise::Provenance::Profile);
    let noise = SiteNoise::of(&model);
    let near = |a: f32, b: f32| assert!((a / b - 1.0).abs() < 1e-5, "{a} {b}");
    for v in [-5.0, 0.0, 80.0, 9000.0] {
        near(noise.at(0, v), model.variance(CfaPlane::R, v));
        near(noise.at(2, v), model.variance(CfaPlane::B, v));
        near(noise.luma(v), model.green_luma_sigma(v).powi(2));
    }
}

/// The floor fades: today's level stays where the best factor is 1e-12 or none,
/// the form's stands from 1/1000 on, and between them each decade counts alike.
#[test]
fn todays_level_fades_out_with_the_best_factor() {
    let stays = |best| Numbers::PAGE.todays_share(best);
    assert_eq!([0.0, 1e-30, 1e-12].map(stays), [1.0; 3]);
    assert_eq!([1e-3, 0.5, 1.0].map(stays), [0.0; 3]);
    for (best, share) in [(1e-9, 2.0 / 3.0), (1e-6, 1.0 / 3.0), (1e-4, 1.0 / 9.0)] {
        assert!((stays(best) - share).abs() < 1e-4, "{best}");
    }
}

/// A plane without weight at a place does not vouch for it, however well it fits.
#[test]
fn only_a_plane_with_weight_vouches_for_a_place() {
    let (m, _) = merged();
    let (plan, noise) = (m.finish_plan(), seen(stack()));
    let mut read = PitRead::with_numbers(m.clone(), &plan, false, noise, Numbers::PAGE);
    let p = &stack()[SHARP];
    let (planes, luma, variance) = p.get();
    read.look(PlaneIn {
        planes: &planes,
        luma,
        variance,
        beta: None,
    });
    read.factor[0].fill(0.5);
    read.weight[0].fill(1.0);
    read.weight[0][7] = 0.0;
    read.take();
    assert_eq!((read.best[0][6], read.best[0][7]), (0.5, 0.0));
    assert_eq!(read.made(0, 4)[7], read.today[4].level(0)[7]);
}

/// The smooth part of a difference goes twice over, never past nothing and never
/// where it has the other sign.
#[test]
fn a_smooth_difference_goes_and_a_fine_one_stays() {
    let size = LevelSize {
        width: 32,
        height: 32,
    };
    let after = |f: &dyn Fn(usize, usize) -> f32| {
        let mut level: Vec<f32> = (0..1024).map(|i| 5.0 + f(i % 32, i / 32)).collect();
        let mut ws = Scratch {
            two: vec![0.0; 1024 + 32],
        };
        Numbers::PAGE.fine_differences(&mut level, &[5.0; 1024], size, &mut ws);
        level.iter().map(|v| v - 5.0).collect::<Vec<f32>>()
    };
    // The same everywhere: all of it goes, and no more.
    assert!(after(&|_, _| -3.0).iter().all(|v| *v == 0.0));
    // Turning its sign from sample to sample: smoothed there is nothing.
    let comb = |x: usize, _: usize| if x.is_multiple_of(2) { 3.0 } else { -3.0 };
    let held = after(&comb);
    assert!((4..28).all(|x| (held[16 * 32 + x] - comb(x, 16)).abs() < 1e-4));
    // One bright row beside nothing: beside it nothing is laid down.
    let row = after(&|_, y| if y == 16 { 8.0 } else { 0.0 });
    assert_eq!(row[14 * 32 + 9], 0.0);
    assert_eq!(row[15 * 32 + 9], 0.0);
    // Three eighths of the row lie in the row itself: twice that is taken.
    assert!(
        (row[16 * 32 + 9] - 2.0).abs() < 1e-4,
        "{}",
        row[16 * 32 + 9]
    );
}

/// Today's merge writes the darkest plane over the whole floor, and half of its
/// grain is gone. The second read gives it back; let in by the evidence and the
/// light of the plane five on, it does not.
#[test]
fn a_made_pit_keeps_its_grain() {
    let (m, today) = merged();
    let truth = green(&stack()[SHARP].planes);
    let written = |light: &[Vec<f32>]| {
        let least = |i: &usize| light[4][*i] <= m.lo[4][*i];
        inside(PIT).filter(least).count() as f32 / 1296.0
    };
    let holds = |(strength, alike): (f64, f64)| (0.8..1.2).contains(&strength) && alike > 0.9;
    let placebo = second(m, stack(), false, Numbers::PAGE, 5).finish();
    let [now, mend, other] = [today, &mended().light, &placebo.light]
        .map(|l| (written(l), against(&green(l), &truth, PIT)));
    println!("pit: today {now:.2?}, the form {mend:.2?}, the placebo {other:.2?}");
    assert!(now.0 > 0.95 && now.1.0 < 0.65, "today is not flat there");
    assert!(mend.0 < 0.7 && holds(mend.1));
    assert!(!holds(other.1));
    // The figure that tells of a place still written by the clamp: over the pit
    // itself, and by its definition the form has no more of it than today.
    let marked = |first: u8| {
        let bits = inside(PIT).map(|i| (mended().by_clamp[i] >> first & 15).count_ones());
        bits.sum::<u32>() as f32 / (4.0 * 1296.0)
    };
    let [now, was] = mended().written_by_clamp();
    println!(
        "written by the clamp: the pit {:.2}, today {:.2}; where the form acts {now:.3}, today {was:.3}",
        marked(0),
        marked(4)
    );
    assert!(marked(4) > 0.9 && marked(0) < 0.6 * marked(4) && now < was);
}

/// As the form stands it does not act at either. Told to act wherever a plane has
/// evidence it still keeps the hair, and still leaves the ground alone; without
/// the rule of evidence it does not leave it alone.
#[test]
fn a_made_hair_stays_and_black_ground_does_not_move() {
    let (m, today) = merged();
    let everywhere = Numbers {
        range: (-2e9, -1e9),
        ..Numbers::PAGE
    };
    let nothing_asked = Numbers {
        evidence: (1e-9, 1e-8),
        ..everywhere.clone()
    };
    let [forced, blind] =
        [everywhere, nothing_asked].map(|n| second(m, stack(), false, n, 0).finish());
    let hair = |light: &[Vec<f32>]| {
        let a = green(light);
        let column = |x: usize| {
            let rows = HAIR[1]..HAIR[1] + HAIR[3];
            rows.map(|y| a[y * W + x]).sum::<f32>() / HAIR[3] as f32
        };
        column(HAIR_AT) - 0.5 * (column(HAIR_AT - 4) + column(HAIR_AT + 4))
    };
    let mean = |a: &[f32]| inside(GROUND).map(|i| a[i]).sum::<f32>() / 6912.0;
    let ground = |light: &[Vec<f32>]| mean(&green(light));
    let all = [today, &mended().light, &forced.light, &blind.light];
    println!("hair: {:.1?}", all.map(|l| hair(l)));
    println!("ground: {:.3?}", all.map(|l| ground(l)));
    println!(
        "acts: {:?}",
        [&mended().mask, &forced.mask].map(|m| inside(HAIR).map(|i| m[i]).sum::<f32>() / 1728.0)
    );
    let [now, form, forced, _] = all.map(|l| hair(l));
    assert!(now > 500.0 && form >= 0.98 * now && forced >= 0.95 * now);
    let [now, form, forced, blind] = all.map(|l| ground(l));
    assert!((form - now).abs() < 0.02 && (forced - now).abs() < 0.05);
    assert!((blind - now).abs() > 0.05, "the ground tests nothing");
}

#[test]
fn sums_of_32_bits_are_enough() {
    let wide = second(&merged().0, stack(), true, Numbers::PAGE, 0).finish();
    let off = farthest(&wide.light, &mended().light);
    println!("32 bits against 64: {off} DN at most");
    assert!(off < 0.05, "{off}");
}

/// A weight too small for f32 still counts, and an empty place has no mean.
#[test]
fn a_place_holds_weights_of_any_size() {
    fn told<T: Real>() -> [Option<f32>; 3] {
        let mut l = Level::<T>::new(3, 1);
        let v = [[1e-90, 1e-60, 0.0], [3e-90, 1e40, 0.0], [0.0, 1e-60, 0.0]];
        for (v, band) in v.iter().zip([[4.0f32; 3], [8.0; 3], [99.0; 3]]) {
            l.add(|j| v[j], &[&band]);
        }
        std::array::from_fn(|j| l.mean(0, j))
    }
    for m in [told::<f32>(), told::<f64>()] {
        let [a, b, none] = m;
        assert!((a.unwrap() - 7.0).abs() < 1e-5 && (b.unwrap() - 8.0).abs() < 1e-5);
        assert_eq!(none, None);
    }
}

#[test]
fn the_greatest_round_a_place_stops_at_the_edge() {
    let size = LevelSize {
        width: 7,
        height: 5,
    };
    let mut a: Vec<f32> = (0..35).map(|i| draw(3, i)).collect();
    let was = a.clone();
    greatest_round(&mut a, size, 2);
    for (i, v) in a.iter().enumerate() {
        let near = |j: &usize| (j % 7).abs_diff(i % 7) <= 2 && (j / 7).abs_diff(i / 7) <= 2;
        let most = (0..35).filter(near).map(|j| was[j]);
        assert_eq!(*v, most.fold(f32::NEG_INFINITY, f32::max));
    }
}
