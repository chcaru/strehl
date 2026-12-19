//! Synthetic checks of `strehl survey`'s arithmetic: frames built with known
//! ratios, bodies and glints.

use super::*;
use strehl_core::noise::Levels;

const BLACK: f32 = 512.0;
const WHITE: f32 = 16383.0;
const W: usize = 256;
const H: usize = 192;

fn view(data: &[u16]) -> CfaView<'_> {
    CfaView {
        data,
        stride: W,
        x0: 0,
        y0: 0,
        width: W,
        height: H,
        black: BLACK,
        white: WHITE,
    }
}

/// A smooth body between 0.10 and 0.30 of full scale (long), with texture.
fn body_share(x: usize, y: usize) -> f64 {
    let t = ((x * 7919 + y * 104_729) % 97) as f64 / 97.0;
    0.10 + 0.15 * (x as f64 / W as f64) + 0.05 * t
}

fn dn(share: f64) -> u16 {
    (f64::from(BLACK) + share * f64::from(WHITE - BLACK))
        .round()
        .clamp(0.0, f64::from(WHITE)) as u16
}

/// Long and short frames: `glints` at `glint` times the long full scale.
fn frames(ratio: f64, glints: &[(usize, usize)], glint: f64) -> (Vec<u16>, Vec<u16>) {
    let mut long = vec![0u16; W * H];
    let mut short = vec![0u16; W * H];
    for y in 0..H {
        for x in 0..W {
            let r = if glints.contains(&(x, y)) {
                glint
            } else {
                body_share(x, y)
            };
            long[y * W + x] = dn(r);
            short[y * W + x] = dn(r * ratio);
        }
    }
    (long, short)
}

fn noise() -> NoiseModel {
    profile::noise_model_for(
        "synthetic",
        Some(100.0),
        Levels {
            black: BLACK,
            white: WHITE,
        },
    )
}

const LONG: u64 = 0x10004; // 1/4
const SHORT: u64 = 0x1003c; // 1/60

fn pair(focus: u64, long: &[u16], short: &[u16], ratio_hint: f64) -> PairResult {
    let mask = SiteMask::all([W, H]);
    let (vl, vs) = (view(long), view(short));
    let lp = long_pass(&vl, &mask);
    let n = noise();
    let var = |c: usize, s: f32| n.variance(plane_of(c), s);
    let ratio = measure_ratio(&vl, &vs, &var);
    let used = ratio.ratio.unwrap_or(ratio_hint);
    let v: Vec<(f64, u64)> = {
        let mut v = as_values(&lp.hist[1], BLACK, WHITE - BLACK, 1.0);
        v.sort_by(|a, b| a.0.total_cmp(&b.0));
        v
    };
    let p99 = weighted_percentile(&v, 0.99).unwrap();
    let sigma = |c: usize, s: f32| n.sigma(plane_of(c), s);
    let cut = set_aside_cut([p99 * f64::from(WHITE - BLACK); 3], used, &sigma);
    let pass = pair_pass(&vl, &vs, &mask, used, cut);
    PairResult {
        focus,
        long_code: LONG,
        short_code: SHORT,
        ratio,
        used,
        pass,
        long_hist: lp.hist,
        pinned_long: lp.pinned,
        noise: n,
    }
}

#[test]
fn shutter_codes() {
    assert_eq!(code_seconds(0x10004), Some(0.25));
    assert_eq!(code_seconds(851_978), Some(1.3));
    assert_eq!(code_seconds(0), None);
    assert_eq!(code_seconds(0xffff_ffff), None);
    assert_eq!(effective_seconds(1.0 / 60.0), 1.0 / 64.0);
    assert!((effective_seconds(1.3) - 2f64.powf(1.0 / 3.0)).abs() < 1e-12);
    assert!((effective_seconds(1.0 / 3.0) - 2f64.powf(-5.0 / 3.0)).abs() < 1e-12);
    assert_eq!(effective_seconds(0.25), 0.25);
    assert_eq!(code_label(0x1003c), "1/60");
    assert_eq!(code_label(851_978), "1.3");
    let offered = [0x1003c, 0x10004, 851_978, 655_370, 0x10028, 0];
    assert_eq!(nearest_code(&offered, 1.2), Some(851_978));
    assert_eq!(nearest_code(&offered, 0.26), Some(0x10004));
    assert_eq!(longest_within(&offered, 1.2), Some(655_370));
    assert_eq!(longest_within(&offered, 0.25), Some(0x10004));
    assert_eq!(longest_within(&offered, 0.001), None);
    assert_eq!(nearest_code(&[], 1.0), None);
}

/// The ratio is measured from the frames, not taken from the codes: a
/// light 3 % dimmer in the short frame reads as such.
#[test]
fn ratio_is_measured() {
    let true_ratio = 0.0625 * 0.97;
    let (long, short) = frames(true_ratio, &[], 0.0);
    let n = noise();
    let var = |c: usize, s: f32| n.variance(plane_of(c), s);
    let m = measure_ratio(&view(&long), &view(&short), &var);
    let r = m.ratio.unwrap();
    assert!((r / true_ratio - 1.0).abs() < 0.01, "{r} vs {true_ratio}");
    assert!(m.cells >= crate::exposure_ratio::MIN_CELLS);
    for c in m.per_colour {
        assert!((c.unwrap() / true_ratio - 1.0).abs() < 0.01);
    }
    // A flat dark frame gives no measurement.
    let dark = vec![BLACK as u16; W * H];
    assert_eq!(measure_ratio(&view(&dark), &view(&dark), &var).ratio, None);
}

/// Glints at 3x the long full scale: pinned in the long frame, read from
/// the short one, set aside from the body; the advice follows.
#[test]
fn census_of_glints() {
    let glints = [(40, 40), (41, 40), (100, 120), (200, 60), (201, 61)];
    let ratio = 0.0625;
    let (long, short) = frames(ratio, &glints, 3.0);
    let p = pair(25_000, &long, &short, ratio);
    assert_eq!(p.pinned_long, glints.len() as u64);
    let offered = [
        0x10004u64, 393_226, 851_978, 655_370, 0x10028, 0x1001e, 0x1003c, 0x100fa,
    ];
    let r = census(&[p], (BLACK, WHITE), LONG, &offered).unwrap();
    // The body excludes the glints (and their two-pixel surround) and tops
    // out near the scene's 0.30.
    assert!(r.body.top < 0.31 && r.body.top > 0.25, "{}", r.body.top);
    assert!(r.body.set_aside_sites >= glints.len() as u64);
    assert!(r.body.set_aside_sites <= 25 * glints.len() as u64);
    // The census top is the glint, within the short frame's quantisation.
    assert!((r.census.top - 3.0).abs() < 0.02, "{}", r.census.top);
    assert_eq!(r.census.highlight_sites, glints.len() as u64);
    assert!(r.census.highlights);
    assert_eq!(r.census.pinned_short_sites, 0);
    assert_eq!(
        r.census.pinned_long_per_position[0].predicted,
        glints.len() as u64
    );
    assert!((r.ratio.measured.unwrap() / ratio - 1.0).abs() < 0.01);
    assert!((r.ratio.commanded - 1.0 / 16.0).abs() < 1e-12);
    assert!((r.ratio.commanded_marked - 1.0 / 15.0).abs() < 1e-12);
    let a = &r.advice;
    assert_eq!(a.suggested, "highlight_pass");
    assert!((a.highlight_pass.base_s - 0.25 * 0.8 / r.body.top).abs() < 1e-9);
    assert!((a.highlight_pass.short_s - 0.25 * 0.8 / (2.0 * r.census.top)).abs() < 1e-9);
    assert!((a.protect.s - 0.25 / (2.0 * r.census.top)).abs() < 1e-9);
    // Protection never exceeds its time; accept pins every glint.
    let pc = a.protect.code.unwrap();
    assert!(code_effective(pc).unwrap() <= a.protect.s);
    assert_eq!(a.accept.code, a.highlight_pass.base_code);
    assert!((a.accept.pinned_sites_per_plane - glints.len() as f64).abs() < 1e-9);
    // Five glint sites: no middle shutter brings enough of them over the
    // floor, so the ladder is the short shutter alone.
    let l = a.ladder.as_ref().unwrap();
    assert_eq!(l.codes, [a.highlight_pass.short_code.unwrap()]);
}

/// Survey N13/N15: a broad iridescent band a little over the base's clip
/// and a few glints far over it. One short shutter (held by the glints)
/// reads the band at a low signal-to-noise; the advice adds a middle
/// shutter that reads it near the floor or above, and orders the ladder
/// longest first, ending at the short shutter.
#[test]
fn a_broad_band_over_the_clip_gets_a_middle_shutter() {
    let ratio = 1.0 / 40.0;
    let glints = [
        (20usize, 20usize),
        (21, 20),
        (230, 170),
        (231, 171),
        (120, 15),
    ];
    let mut long = vec![0u16; W * H];
    let mut short = vec![0u16; W * H];
    for y in 0..H {
        for x in 0..W {
            let band = (60..180).contains(&x) && (50..130).contains(&y);
            let r = if glints.contains(&(x, y)) {
                30.0
            } else if band {
                // 0.4 to 2.4 times the long frame's full scale.
                0.4 + 2.0 * ((x - 60) as f64 / 120.0)
            } else {
                body_share(x, y)
            };
            long[y * W + x] = dn(r);
            short[y * W + x] = dn(r * ratio);
        }
    }
    let p = pair(25_000, &long, &short, ratio);
    let offered = [
        0x10004u64, 0x10008, 0x1000f, 0x1001e, 0x1003c, 0x1007d, 0x100fa, 0x101f4, 0x103e8,
        0x107d0, 0x10fa0, 393_226, 851_978,
    ];
    let r = census(&[p], (BLACK, WHITE), LONG, &offered).unwrap();
    let a = &r.advice;
    let l = a.ladder.as_ref().expect("highlights: a ladder");
    assert!(l.codes.len() >= 2, "{l:?}");
    assert_eq!(
        *l.codes.last().unwrap(),
        a.highlight_pass.short_code.unwrap()
    );
    assert!(
        l.seconds.windows(2).all(|w| w[1] < w[0]),
        "longest first: {l:?}"
    );
    assert!(l.below_floor < 0.5 * l.below_floor_one, "{l:?}");
    assert!(l.median_snr > l.median_snr_one, "{l:?}");
    // The histogram holds the highlight sites over the hand-over.
    let total: f64 = l.histogram.counts.iter().sum();
    assert!(total > 5000.0, "{total}");
}

/// A body without highlights reports none and suggests one exposure.
#[test]
fn no_highlights() {
    let (long, short) = frames(0.0625, &[], 0.0);
    let p = pair(25_000, &long, &short, 0.0625);
    let r = census(&[p], (BLACK, WHITE), LONG, &[]).unwrap();
    assert_eq!(r.census.highlight_sites, 0);
    assert!(!r.census.highlights);
    assert_eq!(r.census.pinned_long_per_position[0].pinned, 0);
    assert_eq!(r.advice.suggested, "accept");
    assert_eq!(r.advice.accept.code, None);
    assert_eq!(r.advice.accept.pinned_sites_per_plane, 0.0);
    // The top of the census is the body's own top.
    assert!(r.census.top < 2.0 * r.body.top);
}

/// A body near black (a backdrop) is noise against its own percentiles: it
/// is neither set aside nor counted as highlights, and one exposure is
/// suggested.
#[test]
fn dark_body_has_no_highlights() {
    let n = noise();
    let s0 = f64::from(n.sigma(CfaPlane::G1, 0.0));
    // Bounded noise: the sum of four uniforms, at most two deviations.
    let wobble = |i: usize, salt: usize| -> f64 {
        (0..4)
            .map(|k| ((i * 2_654_435_761 + (k + salt) * 40_503) % 1000) as f64 / 1000.0 - 0.5)
            .sum::<f64>()
            * s0
    };
    let level = f64::from(WHITE - BLACK) * 0.0005;
    let mut long = vec![0u16; W * H];
    let mut short = vec![0u16; W * H];
    for (i, (l, s)) in long.iter_mut().zip(short.iter_mut()).enumerate() {
        *l = (f64::from(BLACK) + level + wobble(i, 1)).round() as u16;
        *s = (f64::from(BLACK) + level * 0.0625 + wobble(i, 7)).round() as u16;
    }
    let p = pair(25_000, &long, &short, 0.0625);
    assert!(p.ratio.ratio.is_none(), "nothing is well exposed in both");
    let r = census(&[p], (BLACK, WHITE), LONG, &[]).unwrap();
    assert!(
        r.body.set_aside_sites < (W * H / 100) as u64,
        "{} set aside",
        r.body.set_aside_sites
    );
    assert_eq!(r.census.highlight_sites, 0);
    assert_eq!(r.advice.suggested, "accept");
    // Accepting at a long exposure extrapolates the long frame, not the
    // short frame's noise: nothing pins.
    assert_eq!(r.advice.accept.pinned_sites_per_plane, 0.0);
}

/// Hot pixels add the same DN to both frames: bright in the short frame
/// against its ratio, they do not scale with exposure, and the long frame
/// does not confirm them.
#[test]
fn fixed_pattern_is_not_radiance() {
    let hot = [(30usize, 30usize), (150, 100), (220, 170)];
    let (mut long, mut short) = frames(0.0625, &[], 0.0);
    for &(x, y) in &hot {
        long[y * W + x] += 600;
        short[y * W + x] += 600;
    }
    let p = pair(25_000, &long, &short, 0.0625);
    assert!(p.pass.unconfirmed >= hot.len() as u64);
    let r = census(&[p], (BLACK, WHITE), LONG, &[]).unwrap();
    assert_eq!(r.census.highlight_sites, 0);
    assert!(!r.census.highlights);
    assert!(r.census.top < 0.31, "{}", r.census.top);
    assert_eq!(r.advice.suggested, "accept");
}

/// Pooled statistics do not depend on the order of the pairs.
#[test]
fn census_is_order_free() {
    let (l1, s1) = frames(0.0625, &[(10, 10)], 2.0);
    let (l2, s2) = frames(0.0600, &[(90, 90), (91, 90)], 4.0);
    let a = pair(100, &l1, &s1, 0.0625);
    let b = pair(200, &l2, &s2, 0.06);
    let ab = census(&[a.clone(), b.clone()], (BLACK, WHITE), LONG, &[]).unwrap();
    let ba = census(&[b, a], (BLACK, WHITE), LONG, &[]).unwrap();
    assert_eq!(ab.body, ba.body);
    assert_eq!(ab.census.tails, ba.census.tails);
    assert_eq!(ab.census.highlight_sites, ba.census.highlight_sites);
    assert_eq!(ab.advice, ba.advice);
    assert!((ab.census.top - 4.0).abs() < 0.03, "{}", ab.census.top);
}

fn shot(focus: u64, shutter: u64, order: usize) -> Shot {
    Shot {
        plane: order as u64 + 1,
        focus,
        shutter,
        iso: Some(100),
        tier: "base".into(),
        path: PathBuf::from(format!("frame-{order}.ARW")),
        order,
    }
}

/// Pairs, long frames and the dense cluster, whatever order the journal
/// lists them in; a retake replaces the earlier shot.
#[test]
fn classify_survey() {
    let mut all = Vec::new();
    for (k, f) in [24_000u64, 24_400, 24_800, 25_200].into_iter().enumerate() {
        all.push(shot(f, LONG, 2 * k));
        all.push(shot(f, SHORT, 2 * k + 1));
    }
    for k in 0..6 {
        all.push(shot(24_500 + 8 * k, LONG, 20 + k as usize));
    }
    all.push(shot(24_400, SHORT, 40)); // a retake
    // Long-only positions elsewhere in the range are not the cluster.
    all.push(shot(23_000, LONG, 41));
    all.push(shot(26_000, LONG, 42));
    // A later long shot at a pair's focus: the pair keeps the long shot
    // taken next to its short one.
    all.push(shot(24_800, LONG, 50));
    let plan = classify(&all).unwrap();
    assert_eq!(plan.pairs[2].0.order, 4);
    assert_eq!(plan.long_code, LONG);
    assert_eq!(plan.short_code, Some(SHORT));
    assert_eq!(plan.pairs.len(), 4);
    assert_eq!(plan.pairs[1].1.order, 40);
    assert_eq!(plan.longs.len(), 12);
    assert!(plan.dense_is_cluster);
    assert_eq!(
        plan.dense.iter().map(|s| s.focus).collect::<Vec<_>>(),
        (0..6).map(|k| 24_500 + 8 * k).collect::<Vec<u64>>()
    );
    let mut reversed = all.clone();
    reversed.reverse();
    assert_eq!(classify(&reversed).unwrap(), plan);
    let mut rotated = all.clone();
    rotated.rotate_left(5);
    assert_eq!(classify(&rotated).unwrap(), plan);
    // Without a dense cluster the step uses every long position.
    let pairs_only: Vec<Shot> = all.iter().filter(|s| s.order < 8).cloned().collect();
    let p = classify(&pairs_only).unwrap();
    assert!(!p.dense_is_cluster);
    assert_eq!(p.dense.len(), 4);
}

/// Lane qf-survey: the shots of a survey as its journal recorded them
/// (focus and shutter per ordinal, `grid_facts.py`).
fn recorded(text: &str) -> Vec<Shot> {
    let v: serde_json::Value = serde_json::from_str(text).unwrap();
    let p = v["positions"].as_array().unwrap();
    let c = v["codes"].as_array().unwrap();
    p.iter()
        .zip(c)
        .enumerate()
        .map(|(k, (p, c))| shot(p.as_u64().unwrap(), c.as_u64().unwrap(), k))
        .collect()
}

/// Lane qf-survey: rig night 11's survey (and day 10's) put grid positions
/// inside the cluster, 4 and 5 units from cluster positions. Before, the
/// closest gap was the grid's and no cluster was found: the step read every
/// long position (day 10's readout: "every long position (no dense
/// cluster): 158 positions spaced 45 units"). Now the cluster is found, the
/// grid's positions inside it with it.
#[test]
fn a_grid_position_inside_the_cluster_does_not_hide_it() {
    let night11 = recorded(include_str!(
        "../../../experiments/quality-fixes-2026-12-18/qf-survey/n11-grid.json"
    ));
    let plan = classify(&night11).unwrap();
    assert_eq!(plan.long_code, 851_978);
    assert!(plan.dense_is_cluster, "{} dense", plan.dense.len());
    let dense: Vec<u64> = plan.dense.iter().map(|s| s.focus).collect();
    // The 25 cluster positions, 60,882 to 61,098 at 9 units, are all in it.
    for k in 0..25 {
        assert!(dense.contains(&(60_882 + 9 * k)), "{dense:?}");
    }
    // Nothing far from the cluster: every dense shot lies within it, give
    // or take one grid spacing at the ends.
    assert!(
        dense.iter().all(|f| (60_837..=61_143).contains(f)),
        "{dense:?}"
    );
    assert!(dense.len() <= 31, "{dense:?}");
    let day10 = recorded(include_str!(
        "../../../experiments/quality-fixes-2026-12-18/qf-survey/d10-grid.json"
    ));
    let plan = classify(&day10).unwrap();
    assert!(plan.dense_is_cluster);
    let dense: Vec<u64> = plan.dense.iter().map(|s| s.focus).collect();
    for k in 0..25 {
        assert!(dense.contains(&(59_999 + 9 * k)), "{dense:?}");
    }
    assert!(
        dense.iter().all(|f| (59_954..=60_260).contains(f)),
        "{dense:?}"
    );
}

/// Review of lane qf-survey after rig day 12 part 3: the surveys as their
/// journals recorded them (focus target and shutter per frame, read by
/// `journal_shots.py`). The lens-memory passes planned 41 cluster positions
/// 28.5 and 36.6 apart; whole-unit gaps of 28 and 29 (36 and 37) with grid
/// pairs on cluster positions left double gaps of 57 (73) that broke the run
/// into 7 (10) shots, and the reader fell back to a sparse grid (146.3,
/// 167.0). The noon pass at 29.0 apart found its 36 (a grid frame two gaps
/// below now joins: 37), and the sweep-seeded pass its 61, as before.
#[test]
fn the_rig_day12_clusters_are_found_whole() {
    let day12 = |name: &str| {
        let text = match name {
            "ap-pass1" => include_str!(
                "../../../experiments/quality-fixes-2026-12-18/reviews/qf-survey/day12-ap-pass1-grid.json"
            ),
            "ap-pass2" => include_str!(
                "../../../experiments/quality-fixes-2026-12-18/reviews/qf-survey/day12-ap-pass2-grid.json"
            ),
            "ap-pass3" => include_str!(
                "../../../experiments/quality-fixes-2026-12-18/reviews/qf-survey/day12-ap-pass3-grid.json"
            ),
            _ => include_str!(
                "../../../experiments/quality-fixes-2026-12-18/reviews/qf-survey/day12-pass3-grid.json"
            ),
        };
        let plan = classify(&recorded(text)).unwrap();
        assert!(plan.dense_is_cluster, "{name}");
        let f: Vec<u64> = plan.dense.iter().map(|s| s.focus).collect();
        let mut gaps: Vec<u64> = f.windows(2).map(|w| w[1] - w[0]).collect();
        gaps.sort_unstable();
        (f.len(), f[0], f[f.len() - 1], gaps[gaps.len() / 2])
    };
    // Pass 2 (lens memory 114.1): 41 planned at 28.5, 5 of them grid pairs.
    assert_eq!(day12("ap-pass2"), (37, 55_996, 57_195, 29));
    // Pass 3 (lens memory 146.3): 41 planned at 36.6.
    assert_eq!(day12("ap-pass3"), (39, 55_797, 57_334, 37));
    // Noon, lens memory 116.1, 41 at 29.0: the same cluster, one grid frame
    // 59 below it joined.
    assert_eq!(day12("pass3"), (37, 55_973, 57_192, 29));
    // Pass 1, seeded from the sweep: 55 at 26.4, as before.
    assert_eq!(day12("ap-pass1"), (61, 55_917, 57_341, 26));
    // The bound: 41 positions 28.9 apart have gaps of 28 and 29, and a pair
    // at 30,029 leaves a double gap of 58, two over twice the smallest.
    let mut all = Vec::new();
    for k in 0..41u64 {
        let f = (30_000.0 + 28.9 * k as f64).round() as u64;
        all.push(shot(f, LONG, all.len()));
        if k == 1 {
            all.push(shot(f, SHORT, all.len()));
        }
    }
    let plan = classify(&all).unwrap();
    assert!(plan.dense_is_cluster);
    assert_eq!(plan.dense.len(), 40, "{}", plan.dense.len());
}

/// Control for the change above: a cluster with no grid position inside
/// is found as before, and a run at the closest gap is kept even when a
/// larger gap would find a longer one.
#[test]
fn a_clean_cluster_is_found_as_before() {
    let mut all = Vec::new();
    for k in 0..10u64 {
        all.push(shot(30_000 + 90 * k, LONG, all.len()));
        all.push(shot(30_000 + 90 * k + 45, LONG, all.len()));
        all.push(shot(30_000 + 90 * k + 45, SHORT, all.len()));
    }
    // The cluster at 9 units from 30,180: the grid's long-only positions
    // inside it (30,270 and 30,360) fall on cluster positions.
    for k in 0..25u64 {
        all.push(shot(30_180 + 9 * k, LONG, all.len()));
    }
    let plan = classify(&all).unwrap();
    assert!(plan.dense_is_cluster);
    // The cluster alone: the grid's long-only 30,090 and 30,450 lie 90 and
    // 54 units off, which a larger gap would take in. The grid's pairs at
    // 30,225 and 30,315 are pairs (a short frame there too), not the
    // cluster's, as before.
    let dense: Vec<u64> = plan.dense.iter().map(|s| s.focus).collect();
    assert_eq!(
        dense,
        (0..25)
            .map(|k| 30_180 + 9 * k)
            .filter(|f| ![30_225, 30_315].contains(f))
            .collect::<Vec<u64>>()
    );
}

/// Review of lane qf-survey: the step as `step_from` reports it, with only
/// the width and its flag set.
/// (The follow-up: the span in its own widths as well.)
fn read(width: Option<f64>, width_low: bool) -> StepJson {
    read_span(
        width,
        width_low,
        width.map(|_| if width_low { 2.5 } else { 8.0 }),
    )
}

fn read_span(width: Option<f64>, width_low: bool, span_widths: Option<f64>) -> StepJson {
    StepJson {
        width,
        width_low,
        span_widths,
        ..step_from(&[], &[], &[], "test".into())
    }
}

/// Review of lane qf-survey: the reader reads every long position when the
/// found cluster reads low (the lane's fall-back) and when it gives no width
/// at all (the review's addition: on rig night 11's RAWs a cluster of 20 of
/// its 9-unit positions gave none, where every long position read 126 and
/// the reader before the lane read the same); never without a cluster, never
/// when the cluster is all the long positions there are, and never when the
/// cluster's reading stands.
#[test]
fn every_long_position_replaces_a_cluster_that_reads_low_or_nothing() {
    let night11 = recorded(include_str!(
        "../../../experiments/quality-fixes-2026-12-18/qf-survey/n11-grid.json"
    ));
    let plan = classify(&night11).unwrap();
    assert!(plan.dense_is_cluster && plan.longs.len() > plan.dense.len());
    assert_eq!(
        every_long_instead(&plan, &read(Some(88.6), true)),
        Some("every long position (the dense cluster spans under six sharp depths)")
    );
    // The follow-up (the architect's decision 2): under six of its widths,
    // though not under four, it falls back too; at six it stands.
    assert_eq!(
        every_long_instead(&plan, &read_span(Some(117.5), false, Some(4.98))),
        Some("every long position (the dense cluster spans under six sharp depths)")
    );
    assert_eq!(
        every_long_instead(&plan, &read_span(Some(123.5), false, Some(6.0))),
        None
    );
    // Check of the follow-up: the threshold is six, not five (a cluster of
    // 5 to 6 of its widths reads 4 to 7 % low on night 11's survey).
    for span in [5.0, 5.5, 5.99] {
        assert_eq!(
            every_long_instead(&plan, &read_span(Some(120.0), false, Some(span))),
            Some("every long position (the dense cluster spans under six sharp depths)"),
            "{span}"
        );
    }
    assert_eq!(
        every_long_instead(&plan, &read(None, false)),
        Some("every long position (the dense cluster gave no width)")
    );
    assert_eq!(every_long_instead(&plan, &read(Some(126.0), false)), None);
    // Without a cluster the dense set already is every long position.
    let mut none = plan.clone();
    none.dense_is_cluster = false;
    none.dense = none.longs.clone();
    assert_eq!(every_long_instead(&none, &read(None, false)), None);
    assert_eq!(every_long_instead(&none, &read(Some(88.6), true)), None);
    // A cluster that is every long position: nothing else to read.
    let mut all = plan.clone();
    all.dense = all.longs.clone();
    assert_eq!(every_long_instead(&all, &read(None, false)), None);
}

/// Review of lane qf-survey (the architect's decision 3): a width from the
/// fall-back says so, with the cluster's own reading and the grid's long
/// frames a width (night 11: the grid outside its cluster is 45 apart, 2.8
/// frames a width at 125.8).
#[test]
fn the_fall_back_says_where_its_width_came_from() {
    let night11 = recorded(include_str!(
        "../../../experiments/quality-fixes-2026-12-18/qf-survey/n11-grid.json"
    ));
    let plan = classify(&night11).unwrap();
    let cluster = read_span(Some(88.6), true, Some(2.48));
    let mut every = read_span(Some(125.8), false, Some(65.1));
    let kind = every_long_instead(&plan, &cluster).unwrap();
    every.fallback = Some(fallback_json(&plan, kind, &cluster, &every));
    let v = serde_json::to_value(&every).unwrap();
    let f = &v["fallback"];
    assert_eq!(f["reason"], kind);
    assert_eq!(f["cluster"]["width"], 88.6);
    assert_eq!(f["grid_spacing"], 45.0);
    let fpw = f["grid_frames_per_width"].as_f64().unwrap();
    assert!((fpw - 125.8 / 45.0).abs() < 1e-9, "{fpw}");
    assert_eq!(
        f["grid_positions"].as_u64().unwrap() as usize,
        plan.longs.len() - plan.dense.len()
    );
    // Absent when the cluster's reading stands (the JSON as before).
    let v = serde_json::to_value(read(Some(126.0), false)).unwrap();
    assert!(v.get("fallback").is_none());
}

/// Check of the rig-day-12 fix: a survey as the planner makes it for a
/// sweep seed of 56.6 (55 positions 12.58 apart, the grid 56.6 apart): grid
/// long frames split cluster gaps into 6 and 7, and grid pairs on cluster
/// positions leave double gaps of 25. With `2 g + 2` alone the reader kept
/// 4 of the cluster's 51 single long frames (47 missing: the first run
/// passed at a split gap); grown by its own median it takes them all, and nothing
/// beyond one double gap of the cluster.
#[test]
fn a_cluster_split_by_grid_frames_is_found_whole() {
    let round = |x: f64| (x + 0.5).floor() as u64;
    let (w, s, count) = (56.6f64, 56.6 / 4.5, 55usize);
    let (r0, r1) = (40_000.0f64, 41_350.0f64);
    let busiest = 40_270.0;
    let (lo, hi) = (r0 - 3.0 * w, r1 + 2.0 * w);
    let n = ((hi - lo) / w).ceil() as usize + 1;
    let mut taken: Vec<(u64, u64)> = Vec::new();
    for i in 0..n {
        let p = round(lo + w * i as f64);
        taken.push((p, LONG));
        if i % 2 == 0 || i + 1 == n {
            taken.push((p, SHORT));
        }
    }
    let start = busiest - s * (count as f64 - 1.0) / 2.0;
    let cluster: Vec<u64> = (0..count).map(|i| round(start + s * i as f64)).collect();
    taken.extend(cluster.iter().map(|&p| (p, LONG)));
    taken.sort_unstable();
    taken.dedup();
    let all: Vec<Shot> = taken
        .iter()
        .enumerate()
        .map(|(k, &(p, c))| shot(p, c, k))
        .collect();
    let pairs: std::collections::BTreeSet<u64> =
        taken.iter().filter(|t| t.1 == SHORT).map(|t| t.0).collect();
    let singles: Vec<u64> = cluster
        .iter()
        .copied()
        .filter(|p| !pairs.contains(p))
        .collect();
    let plan = classify(&all).unwrap();
    assert!(plan.dense_is_cluster);
    let dense: Vec<u64> = plan.dense.iter().map(|s| s.focus).collect();
    let missing: Vec<&u64> = singles.iter().filter(|p| !dense.contains(p)).collect();
    assert!(
        missing.is_empty(),
        "{} of {} missing: {missing:?}",
        missing.len(),
        singles.len()
    );
    let reach = 2 * (s.ceil() as u64) + 2;
    assert!(
        dense
            .iter()
            .all(|f| cluster[0] - reach <= *f && *f <= cluster[count - 1] + reach),
        "{dense:?}"
    );
}

#[test]
fn spread_keeps_the_ends() {
    let shots: Vec<Shot> = (0..30)
        .map(|k| shot(1000 + 10 * k, LONG, k as usize))
        .collect();
    let s = spread(&shots, 7);
    assert_eq!(s.len(), 7);
    assert_eq!(s[0].focus, 1000);
    assert_eq!(s[6].focus, 1290);
    assert_eq!(spread(&shots[..5], 7).len(), 5);
}

/// The outline scales about the centre with focus by its rate.
#[test]
fn outline_maps_with_focus() {
    let o = Outline {
        rings: vec![vec![[0.25, 0.25], [0.75, 0.25], [0.75, 0.75], [0.25, 0.75]]],
        reference_focus: Some(1000.0),
        ppm_per_unit: Some(-100.0),
    };
    let size = [800, 800];
    let at_ref = o.mask_at(1000.0, size).count();
    let nearer = o.mask_at(0.0, size).count(); // scale exp(0.1)
    let farther = o.mask_at(2000.0, size).count();
    assert_eq!(at_ref, 50 * 50);
    assert!(nearer > at_ref && farther < at_ref);
    let r = (nearer as f64 / at_ref as f64).sqrt();
    assert!((r - 0.1f64.exp()).abs() < 0.03, "{r}");
    // A manifest's plan.subject is read; the host's `rate_ppm` too.
    let v = serde_json::json!({"plan": {"subject": {"rings": o.rings, "reference_focus": 1000, "rate_ppm": -13.0}}});
    let (got, _) = outline_from(&v).unwrap();
    assert_eq!(got.ppm_per_unit, Some(-13.0));
    assert_eq!(got.reference_focus, Some(1000.0));
    assert!(outline_from(&serde_json::json!({"plan": {}})).is_none());
}

/// The step's tile mask restricts the tiles measured.
#[test]
fn step_over_tiles() {
    let positions: Vec<f64> = (0..25).map(|k| 1000.0 + 8.0 * f64::from(k)).collect();
    let sigma = 60.0 / (2.0 * (2.0f64 * 2f64.ln()).sqrt());
    let energies: Vec<Vec<f64>> = positions
        .iter()
        .map(|&p| {
            (0..100)
                .map(|t| {
                    if t < 50 {
                        1.0 + 50.0 * (-(p - 1096.0).powi(2) / (2.0 * sigma * sigma)).exp()
                    } else {
                        1.0
                    }
                })
                .collect()
        })
        .collect();
    let all = step_from(&positions, &energies, &[true; 100], "test".into());
    assert_eq!(all.tiles, 50);
    assert!((all.width.unwrap() - 60.0).abs() < 2.0);
    assert_eq!(all.suggested_step, Some(8));
    let none: Vec<bool> = (0..100).map(|t| t >= 50).collect();
    let flat = step_from(&positions, &energies, &none, "test".into());
    assert_eq!(flat.tiles, 0);
    assert_eq!(flat.width, None);
}

// ------------------------------------------------- body first (2026-12-09)

const OFFERED_BF: [u64; 7] = [
    0x1003c, 0x10010, 0x10008, 0x10004, 0x10002, 655_370, 1_310_730,
];

/// A dark body with a bright thousandth: the base goes the full two stops
/// over `accept`, the highlight groups start at `accept` on every plane, and
/// keep the shortest of the suggested shutters behind it.
#[test]
fn body_first_gives_a_dark_body_two_stops() {
    // Long frame 1/4 s: 99.5 % of the body at 0.05, 0.5 % at 0.4.
    let body = [(0.05, 995u64), (0.4, 5)];
    let accept = (0x10008u64, 0.125);
    let rungs = [0x10010u64, 0x1003c];
    let b = body_first_advice(&body, 0.999, 0.25, accept, &rungs, &OFFERED_BF, 0.125).unwrap();
    assert_eq!(b.code, 0x10002, "{b:?}");
    assert!((b.stops - 2.0).abs() < 1e-9);
    assert_eq!(b.rungs, [0x10008, 0x10010, 0x1003c]);
    assert_eq!(b.every, 1);
    // 0.4 at 1/4 s reads 0.8 at 1/2 s: over the hand-over, under the pin.
    assert!((b.body_share - 0.005).abs() < 1e-12);
    assert_eq!(b.body_pinned_share, 0.0);
    let want = 0.5 + 0.125 + 1.0 / 16.0 + 1.0 / 64.0;
    assert!(
        (b.seconds_per_plane - want).abs() < 1e-9,
        "{}",
        b.seconds_per_plane
    );
}

/// The share of the body the longer base hands to the highlight groups
/// holds it back: two percent of the body would reach the hand-over at 1 s,
/// so the base stops at 1/2 s.
#[test]
fn body_first_stops_where_too_much_of_the_body_would_clip() {
    let body = [(0.05, 98u64), (0.3, 2)];
    let accept = (0x10004u64, 0.25);
    let b = body_first_advice(&body, 0.999, 0.25, accept, &[], &OFFERED_BF, 0.25).unwrap();
    assert_eq!(b.code, 0x10002, "{b:?}");
    assert!((b.stops - 1.0).abs() < 1e-9);
    assert_eq!(b.rungs, [0x10004]);
    // A body already at its limit gets nothing.
    let full = [(0.5, 100u64)];
    assert_eq!(
        body_first_advice(&full, 0.999, 0.25, accept, &[], &OFFERED_BF, 0.25),
        None
    );
    // No body, or no timed accept: nothing.
    assert_eq!(
        body_first_advice(&[], 0.999, 0.25, accept, &[], &OFFERED_BF, 0.25),
        None
    );
    assert_eq!(
        body_first_advice(&body, 0.999, 0.25, (0, 0.0), &[], &OFFERED_BF, 0.25),
        None
    );
}

/// The rungs are at most three, `accept` first, each shorter than the one
/// before; a suggested shutter as long as `accept` is dropped.
#[test]
fn body_first_rungs_are_accept_then_the_shortest() {
    let body = [(0.01, 1000u64)];
    let accept = (0x10008u64, 0.125);
    let rungs = [0x10008u64, 0x10010, 0x1003c, 0x100fa];
    let b = body_first_advice(&body, 0.999, 0.25, accept, &rungs, &OFFERED_BF, 0.2).unwrap();
    assert_eq!(b.rungs, [0x10008, 0x1003c, 0x100fa]);
    assert!(
        b.rungs
            .windows(2)
            .all(|w| code_effective(w[1]).unwrap() < code_effective(w[0]).unwrap())
    );
    assert!((b.suggested_seconds_per_plane - 0.2).abs() < 1e-12);
}

/// The census carries the advice: the synthetic body (0.10-0.30 of the long
/// full scale, nearly uniform) has no thin bright tail, so a longer base
/// would hand far more than a percent of it to the highlight groups.
#[test]
fn census_offers_body_first_only_with_room() {
    let glints = [(40, 40), (41, 40), (100, 120)];
    let ratio = 0.0625;
    let (long, short) = frames(ratio, &glints, 3.0);
    let p = pair(25_000, &long, &short, ratio);
    let offered = [
        0x10004u64, 393_226, 851_978, 655_370, 0x10028, 0x1001e, 0x1003c, 0x100fa,
    ];
    let r = census(&[p], (BLACK, WHITE), LONG, &offered).unwrap();
    assert_eq!(r.advice.body_first, None, "{:?}", r.advice.body_first);
}

// ----------------------------------------------------- C5 rung rule (2026-12-10)

const S_8: u64 = 0x10008;
const S_10: u64 = 0x1000a;
const S_15: u64 = 0x1000f;
const S_30: u64 = 0x1001e;
const S_40: u64 = 0x10028;
const S_50: u64 = 0x10032;
const S_60: u64 = 0x1003c;
const S_80: u64 = 0x10050;
const S_100: u64 = 0x10064;
const S_125: u64 = 0x1007d;
const S_160: u64 = 0x100a0;
const S_200: u64 = 0x100c8;
const S_250: u64 = 0x100fa;
const S_320: u64 = 0x10140;

/// The camera's third-stop series from 1/4 s down to 1/320 s.
const THIRDS: [u64; 14] = [
    0x10004, 0x10005, 0x10006, S_8, S_10, 0x1000d, S_15, 0x10014, 0x10019, S_30, S_40, S_50, S_60,
    S_80,
];

fn offered_thirds() -> Vec<u64> {
    THIRDS
        .iter()
        .copied()
        .chain([S_100, S_125, S_160, S_200, S_250, S_320])
        .collect()
}

/// What each rung keeps of a 120 Hz ripple: the block's DERIVED table
/// (capture.md, "The 120 Hz ripple and the highlight rungs"), on the
/// camera's power-of-two times.
#[test]
fn ripple_kept_matches_the_derived_table() {
    let kept = |c: u64| ripple_kept(code_effective(c).unwrap(), 120.0);
    assert!((kept(S_60) - 0.065).abs() < 0.002, "{}", kept(S_60));
    assert!((kept(S_15) - 0.042).abs() < 0.002, "{}", kept(S_15));
    for c in [0x10004u64, 0x10002, S_8, 0x10001] {
        assert_eq!(kept(c), 0.0, "{}", code_label(c));
    }
    assert!((kept(S_100) - 0.15).abs() < 0.01, "{}", kept(S_100));
    assert!((kept(S_160) - 0.31).abs() < 0.01, "{}", kept(S_160));
    assert!((kept(S_200) - 0.52).abs() < 0.01, "{}", kept(S_200));
    assert!((kept(S_250) - 0.68).abs() < 0.01, "{}", kept(S_250));
    // 1/15 to 1/125 s keep 0.04 to 0.07 of it.
    for c in [S_15, S_30, S_60, S_125] {
        assert!(
            (0.04..=0.07).contains(&kept(c)),
            "{} {}",
            code_label(c),
            kept(c)
        );
    }
}

/// The classes at 120 Hz follow the block's rule; at 100 Hz (50 Hz mains)
/// other times are the flat ones (the rule is in ripple periods, not a list
/// of shutters).
#[test]
fn ripple_classes_by_frequency() {
    let r120 = RungRule { ripple_hz: 120.0 };
    for c in [0x10004u64, S_8, S_10, S_40] {
        assert_eq!(r120.class(c), 0, "{}", code_label(c));
    }
    for c in [S_15, S_30, S_60, S_125] {
        assert_eq!(r120.class(c), 1, "{}", code_label(c));
    }
    for c in [S_50, S_80, S_100, S_160, S_200, S_250] {
        assert_eq!(r120.class(c), 2, "{}", code_label(c));
    }
    assert_eq!(r120.class(0), 2, "untimed");
    let r100 = RungRule { ripple_hz: 100.0 };
    assert_eq!(r100.class(S_100), 0, "1/100 s is about one 100 Hz period");
    assert_eq!(r100.class(S_50), 0);
    assert_eq!(r100.class(S_60), 2, "1/64 s is 1.56 periods at 100 Hz");
}

/// The short rung leaves the ripple for the nearest whole stop it can reach
/// without clipping more (never longer) and within two thirds of a stop;
/// a glint that needs a banded time keeps it.
#[test]
fn the_short_rung_moves_off_the_ripple() {
    let r = RungRule { ripple_hz: 120.0 };
    let offered = offered_thirds();
    // Control: the rule leaves times that are not banded where they are.
    for c in [S_8, S_15, S_30, S_40, S_60, S_125] {
        assert_eq!(r.short(&offered, c), c, "{}", code_label(c));
    }
    assert_eq!(r.short(&offered, S_100), S_125);
    assert_eq!(r.short(&offered, S_80), S_125);
    assert_eq!(r.short(&offered, S_50), S_60);
    // Nothing flatter within two thirds of a stop below: needed, kept.
    assert_eq!(r.short(&offered, S_160), S_160);
    assert_eq!(r.short(&offered, S_200), S_200);
    assert_eq!(r.short(&offered, S_250), S_250);
    // A camera that offers no flatter time keeps it too.
    assert_eq!(r.short(&[S_100, S_160], S_100), S_100);
}

/// Glints at ten times the long full scale: the highlight pass's short time
/// is 1/100 s (0.25 s x 0.8 / (10 x 2)). Off, the census keeps 1/100 s and
/// says nothing of the rule (its JSON has no `rung_rule`); on at 120 Hz the
/// short group is 1/125 s, the ladder ends there and the JSON says why.
#[test]
fn census_with_the_rule_moves_a_third_stop_short_rung() {
    let glints = [(40, 40), (41, 40), (100, 120), (200, 60), (201, 61)];
    let ratio = 0.0625;
    let (long, short) = frames(ratio, &glints, 10.0);
    let p = pair(25_000, &long, &short, ratio);
    let offered = offered_thirds();
    let off = census(std::slice::from_ref(&p), (BLACK, WHITE), LONG, &offered).unwrap();
    assert_eq!(
        off.advice.highlight_pass.short_code,
        Some(S_100),
        "{:?}",
        off.advice
    );
    assert_eq!(off.advice.rung_rule, None);
    let json = serde_json::to_value(&off.advice).unwrap();
    assert!(json.get("rung_rule").is_none(), "{json}");
    let same = census_with(
        std::slice::from_ref(&p),
        (BLACK, WHITE),
        LONG,
        &offered,
        None,
    )
    .unwrap();
    assert_eq!(same, off);
    let on = census_with(
        &[p],
        (BLACK, WHITE),
        LONG,
        &offered,
        Some(RungRule { ripple_hz: 120.0 }),
    )
    .unwrap();
    let a = &on.advice;
    assert_eq!(a.highlight_pass.short_code, Some(S_125));
    assert_eq!(*a.ladder.as_ref().unwrap().codes.last().unwrap(), S_125);
    let rr = a.rung_rule.as_ref().unwrap();
    assert_eq!(
        (rr.short_moved_from, rr.short_code),
        (Some(S_100), Some(S_125))
    );
    assert!(rr.ladder_kept.iter().all(|k| *k <= RIPPLE_LOW), "{rr:?}");
    // Only the rungs change: the body, census and the base exposure do not.
    assert_eq!(on.body, off.body);
    assert_eq!(on.census, off.census);
    assert_eq!(a.accept, off.advice.accept);
    assert_eq!(
        a.highlight_pass.base_code,
        off.advice.highlight_pass.base_code
    );
}

/// A band from `lo` to `hi` times the long full scale and three glints at
/// 80 times it (short frames at 1/160 of the long).
fn band_pair(lo: f64, hi: f64) -> PairResult {
    let ratio = 1.0 / 160.0;
    let mut long = vec![0u16; W * H];
    let mut short = vec![0u16; W * H];
    for y in 0..H {
        for x in 0..W {
            let band = (60..180).contains(&x) && (50..130).contains(&y);
            let r = if [(20usize, 20usize), (21, 20), (230, 170)].contains(&(x, y)) {
                80.0
            } else if band {
                lo + (hi - lo) * ((x - 60) as f64 / 120.0)
            } else {
                body_share(x, y)
            };
            long[y * W + x] = dn(r);
            short[y * W + x] = dn(r * ratio);
        }
    }
    pair(25_000, &long, &short, ratio)
}

/// The middle rungs: where the ladder without the rule takes a banded
/// third-stop time (1/80 s, 1/50 s: the control, the line the rule is
/// for), the rule takes the nearest time off the ripple that earns its
/// place. The glints' short rung (1/320 s) is banded and kept: they need
/// it.
#[test]
fn the_rule_keeps_middle_rungs_off_the_ripple() {
    let rule = RungRule { ripple_hz: 120.0 };
    let offered = offered_thirds();
    for (lo, hi, off_mid, on_mid, cost) in [
        (10.0, 19.0, S_80, S_125, 0.0),
        (3.0, 9.0, S_50, S_60, 0.0),
        // Shorter is noisier: 80 band sites a plane fall under the floor,
        // and the rung still earns its place.
        (5.0, 19.0, S_80, S_125, 80.0),
    ] {
        let p = band_pair(lo, hi);
        let off = census(std::slice::from_ref(&p), (BLACK, WHITE), LONG, &offered).unwrap();
        let on = census_with(&[p], (BLACK, WHITE), LONG, &offered, Some(rule)).unwrap();
        let (lf, ln) = (off.advice.ladder.unwrap(), on.advice.ladder.unwrap());
        assert_eq!(lf.codes, [off_mid, S_320], "{lo}-{hi} off {lf:?}");
        assert_eq!(rule.class(off_mid), 2, "the control is banded");
        assert_eq!(ln.codes, [on_mid, S_320], "{lo}-{hi} on {ln:?}");
        assert!(rule.class(on_mid) < 2);
        assert_eq!(rule.short(&offered, S_320), S_320, "the glints need it");
        assert!(
            (ln.below_floor - lf.below_floor - cost).abs() < 1e-9,
            "{ln:?}"
        );
        assert!(ln.below_floor <= 0.5 * ln.below_floor_one);
    }
}
