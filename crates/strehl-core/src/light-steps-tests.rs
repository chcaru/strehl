use super::*;

const BLACK: f32 = 512.0;
const WHITE: f32 = 15360.0;
/// Active area with padding round it, so a sum that strayed outside it would
/// show.
const PAD: usize = 6;
const W: usize = 2 * MARGIN + 6 * BLOCK + 10;
const H: usize = 2 * MARGIN + 4 * BLOCK + 2;

/// A frame whose light over black at (x, y) of the active area is
/// `light(x, y)` times `gain[site]`; padding at the clip.
fn frame(light: impl Fn(usize, usize) -> f32, gain: [f32; 4]) -> (Vec<u16>, usize) {
    let stride = W + 2 * PAD;
    let mut data = vec![16383u16; stride * (H + 2 * PAD)];
    for y in 0..H {
        for x in 0..W {
            let site = 2 * (y % 2) + x % 2;
            let v = BLACK + light(x, y) * gain[site];
            data[(y + PAD) * stride + x + PAD] = v.round().clamp(0.0, 16383.0) as u16;
        }
    }
    (data, stride)
}

fn sig(light: impl Fn(usize, usize) -> f32, gain: [f32; 4]) -> Signature {
    let (data, stride) = frame(light, gain);
    Signature::of(&data, stride, PAD, PAD, W, H, BLACK, WHITE)
}

/// Structure that moves with focus: a pattern with block-scale variation.
fn scene(x: usize, y: usize) -> f32 {
    2000.0 + 1500.0 * ((x as f32 * 0.013).sin() * (y as f32 * 0.021).cos()).abs()
}

#[test]
fn the_signature_sums_each_site_over_black_inside_the_active_area_only() {
    let s = sig(|_, _| 1000.0, [1.0, 2.0, 2.0, 3.0]);
    assert_eq!((s.cols, s.rows), (6, 4));
    assert_eq!(s.samples, (BLOCK * BLOCK / 4) as u32);
    let n = s.samples as f32;
    for b in &s.sums {
        assert_eq!(*b, [1000.0 * n, 2000.0 * n, 2000.0 * n, 3000.0 * n]);
    }
    assert!(
        s.near_clip.iter().all(|c| !c),
        "the padding is at the clip, the area is not"
    );
}

#[test]
fn a_photosite_near_the_clip_marks_its_block() {
    let (mut data, stride) = frame(|_, _| 1000.0, [1.0; 4]);
    // One photosite at 0.95 of the range in the second block of the first row.
    let x = PAD + MARGIN + BLOCK + 7;
    let y = PAD + MARGIN + 3;
    data[y * stride + x] = (BLACK + NEAR_CLIP * (WHITE - BLACK)).ceil() as u16;
    let s = Signature::of(&data, stride, PAD, PAD, W, H, BLACK, WHITE);
    let marked: Vec<usize> = (0..s.near_clip.len()).filter(|&i| s.near_clip[i]).collect();
    assert_eq!(marked, vec![1]);
    // One code under the line is not marked.
    data[y * stride + x] -= 1;
    let s = Signature::of(&data, stride, PAD, PAD, W, H, BLACK, WHITE);
    assert!(s.near_clip.iter().all(|c| !c));
}

#[test]
fn a_planted_gain_reads_back_and_a_steady_frame_reads_one() {
    let a = sig(scene, [1.0; 4]);
    let steady = step(&a, &sig(scene, [1.0; 4])).unwrap();
    assert_eq!(steady.joint, 0.0);
    for g in [0.90f32, 0.97, 1.03, 1.10] {
        let s = step(&a, &sig(scene, [g; 4])).unwrap();
        assert!((s.joint - f64::from(g).ln()).abs() < 2e-4, "{g}: {s:?}");
        for site in s.sites {
            assert!((site.unwrap() - f64::from(g).ln()).abs() < 2e-4);
        }
    }
}

#[test]
fn a_change_in_one_colour_shows_in_its_site_not_in_the_joint_step() {
    let a = sig(scene, [1.0; 4]);
    let s = step(&a, &sig(scene, [1.0, 1.0, 1.0, 1.10])).unwrap();
    assert!(s.joint.abs() < 1e-4, "{s:?}");
    assert!((s.sites[3].unwrap() - 1.10f64.ln()).abs() < 2e-4);
    assert!(s.sites[0].unwrap().abs() < 1e-4);
}

#[test]
fn dark_and_clipped_blocks_give_no_reading() {
    let dark = sig(|_, _| 200.0, [1.0; 4]);
    assert_eq!(step(&dark, &dark), None);
    let clipped = sig(|_, _| 14200.0, [1.0; 4]);
    assert_eq!(step(&clipped, &clipped), None);
}

fn link(from: u64, to: u64, joint: f64) -> Link {
    Link {
        from,
        to,
        step: Step {
            joint,
            sites: [Some(joint); 4],
            pairs: 1000,
        },
    }
}

/// Links of 1, 2, 4, 8 and 16 planes over `levels` (log, plane `i + 1`).
fn links_of(levels: &[f64]) -> Vec<Link> {
    let mut out = Vec::new();
    for i in 0..levels.len() {
        for d in LINKS {
            let j = i + d as usize;
            if j < levels.len() {
                out.push(link(i as u64 + 1, j as u64 + 1, levels[j] - levels[i]));
            }
        }
    }
    out
}

#[test]
fn steady_light_says_nothing() {
    let levels: Vec<f64> = (0..200).map(|i| 0.003 * ((i as f64) * 0.7).sin()).collect();
    let r = Reading::of(
        &links_of(&levels),
        &[(1, vec![1.0, 1.01, 0.99, 1.005])],
        &Default::default(),
    );
    assert_eq!(r.planes, 200);
    assert_eq!(r.neighbours, 199);
    assert!(!r.warns(), "{r:?}");
    assert_eq!(r.words(), None);
    assert_eq!(r.live_words(), None);
}

#[test]
fn a_step_is_named_with_its_size_and_its_planes() {
    let mut levels = vec![0.0; 64];
    for (i, l) in levels.iter_mut().enumerate().skip(23) {
        *l = 0.9f64.ln()
            + if i >= 40 {
                0.8f64.ln() - 0.9f64.ln()
            } else {
                0.0
            };
    }
    let r = Reading::of(&links_of(&levels), &[], &Default::default());
    assert!(r.step_warns());
    let s = r.largest_step.unwrap();
    assert_eq!((s.from, s.to), (40, 41));
    assert_eq!(
        r.words().unwrap(),
        "During this capture the light fell 11 % between planes 40 and 41 (the largest of 2 steps, and \
         the last). If the picture shows it, let the light settle and capture again."
    );
    assert_eq!(
        r.live_words().unwrap(),
        "The light changed 2 times, last between planes 40 and 41 (fell 11 %). If it goes on, pause \
         until the light settles."
    );
}

#[test]
fn a_step_under_the_line_says_nothing() {
    let mut levels = vec![0.0; 40];
    for l in levels.iter_mut().skip(20) {
        *l = 1.035f64.ln();
    }
    let r = Reading::of(&links_of(&levels), &[], &Default::default());
    assert!(!r.warns(), "{r:?}");
    for l in levels.iter_mut().skip(20) {
        *l = 1.041f64.ln();
    }
    assert!(Reading::of(&links_of(&levels), &[], &Default::default()).step_warns());
}

#[test]
fn a_drift_in_small_steps_is_seen_over_the_window() {
    // 0.5 % a plane over 20 planes: no step near the line, 8 % over 16 planes.
    let levels: Vec<f64> = (0..100)
        .map(|i| 1.005f64.ln() * (i as f64 - 40.0).clamp(0.0, 20.0))
        .collect();
    let r = Reading::of(&links_of(&levels), &[], &Default::default());
    assert!(!r.step_warns());
    assert!(r.window_warns(), "{r:?}");
    let w = r.window.unwrap();
    assert_eq!(w.to - w.from, 16);
    assert_eq!(
        r.live_words().unwrap(),
        "The light rose 8 % over planes 41 to 57. If it goes on, pause until the light settles."
    );
    assert_eq!(
        r.words().unwrap(),
        "During this capture the light rose 8 % over planes 41 to 57. If the picture shows it, let the \
         light settle and capture again."
    );
}

#[test]
fn a_drift_the_links_of_four_do_not_confirm_is_not_a_change() {
    // Links of one plane biased by +0.5 % each (focus moving flux); links of
    // four and longer say the light stood still.
    let mut links = Vec::new();
    for i in 1..100u64 {
        links.push(link(i, i + 1, 1.005f64.ln()));
        for d in [2u64, 4, 8, 16] {
            links.push(link(i, i + d, 0.0));
        }
    }
    let r = Reading::of(&links, &[], &Default::default());
    assert!(!r.window_warns(), "{r:?}");
}

#[test]
fn a_step_between_the_shots_of_a_plane_warns_on_its_own() {
    let r = Reading::of(&[], &[(1, vec![1.0, 0.79, 1.02, 1.0])], &Default::default());
    assert!(r.inside_warns());
    assert_eq!(
        r.words().unwrap(),
        "During this capture the light changed 21 % between the shots of plane 1, which the stack corrects."
    );
    let quiet = Reading::of(&[], &[(1, vec![1.0, 1.05, 0.96, 1.0])], &Default::default());
    assert!(!quiet.warns());
}

#[test]
fn a_step_a_drift_and_a_member_change_read_as_one_sentence() {
    // A 10 % drop at plane 24, a drift of 0.6 % a plane over planes 60 to 80,
    // and a member 21 % off in plane 30.
    let levels: Vec<f64> = (0..100)
        .map(|i| {
            let step = if i >= 23 { 0.9f64.ln() } else { 0.0 };
            step + 1.006f64.ln() * (i as f64 - 59.0).clamp(0.0, 20.0)
        })
        .collect();
    let r = Reading::of(
        &links_of(&levels),
        &[(30, vec![1.0, 1.0, 0.79, 1.0])],
        &Default::default(),
    );
    assert!(
        r.step_warns() && r.window_warns() && r.inside_warns(),
        "{r:?}"
    );
    assert_eq!(
        r.words().unwrap(),
        "During this capture the light fell 10 % between planes 23 and 24, rose 10 % over planes 60 to \
         76, and changed 21 % between the shots of plane 30, which the stack corrects. If the picture \
         shows it, let the light settle and capture again."
    );
    assert_eq!(
        r.live_words().unwrap(),
        "The light changed 2 times, last over planes 60 to 76 (rose 10 %). If it goes on, pause until \
         the light settles."
    );
}

#[test]
fn a_colour_that_moved_more_is_named() {
    let mut links = links_of(&[0.0, 0.0, 0.0]);
    links.push(Link {
        from: 3,
        to: 4,
        step: Step {
            joint: 0.9f64.ln(),
            sites: [
                Some(0.91f64.ln()),
                Some(0.9f64.ln()),
                Some(0.9f64.ln()),
                Some(0.87f64.ln()),
            ],
            pairs: 1000,
        },
    });
    let r = Reading::of(&links, &[], &Default::default());
    assert!(
        r.words()
            .unwrap()
            .contains("fell 10 % between planes 3 and 4 (blue 13 %)"),
        "{:?}",
        r.words()
    );
}

#[test]
fn a_gap_is_bridged_by_a_longer_link_and_a_plane_no_link_reaches_starts_afresh() {
    // Plane 5 missing: 4 to 6 by a link of two.
    let mut links = vec![
        link(1, 2, 0.0),
        link(2, 3, 0.0),
        link(3, 4, 0.0),
        link(4, 6, 0.2),
    ];
    links.push(link(6, 7, 0.0));
    let r = Reading::of(&links, &[], &Default::default());
    assert_eq!(r.parts, 1, "{r:?}");
    // Plane 40 linked to nothing before it.
    links.push(link(40, 41, -0.5));
    let r = Reading::of(&links, &[], &Default::default());
    assert_eq!(r.parts, 2, "{r:?}");
}
