//! Controls for N3's guide edges: the sharpness gate, the estimator reading a
//! planted transform through the gate, the guided solve, the placebo and the
//! consistency score.

use super::*;
use strehl_core::align::solve_global_in_component;

/// A smooth random texture: sum of many Gaussian blobs, deterministic.
fn texture(w: usize, h: usize, seed: u64, sigma: f64) -> Vec<f32> {
    let mut s = seed.max(1);
    let mut rnd = || {
        s ^= s << 13;
        s ^= s >> 7;
        s ^= s << 17;
        (s % 1_000_000) as f64 / 1_000_000.0
    };
    let blobs: Vec<(f64, f64, f64)> = (0..(w * h / 120))
        .map(|_| (rnd() * w as f64, rnd() * h as f64, rnd() * 2.0 - 1.0))
        .collect();
    let mut out = vec![200f32; w * h];
    let r = (3.0 * sigma).ceil() as i64;
    for (bx, by, amp) in blobs {
        let (x0, y0) = (bx as i64, by as i64);
        for y in (y0 - r).max(0)..(y0 + r + 1).min(h as i64) {
            for x in (x0 - r).max(0)..(x0 + r + 1).min(w as i64) {
                let d2 = (x as f64 - bx).powi(2) + (y as f64 - by).powi(2);
                out[y as usize * w + x as usize] +=
                    (60.0 * amp * (-d2 / (2.0 * sigma * sigma)).exp()) as f32;
            }
        }
    }
    out
}

fn blur(plane: &[f32], w: usize, h: usize, sigma: f64) -> Vec<f32> {
    let k = gaussian(sigma);
    let r = k.len() / 2;
    let mut tmp = vec![0f32; w * h];
    for y in 0..h {
        for x in 0..w {
            let mut a = 0f32;
            for (i, kv) in k.iter().enumerate() {
                let xx = (x + i).saturating_sub(r).min(w - 1);
                a += kv * plane[y * w + xx];
            }
            tmp[y * w + x] = a;
        }
    }
    let mut out = vec![0f32; w * h];
    for y in 0..h {
        for x in 0..w {
            let mut a = 0f32;
            for (i, kv) in k.iter().enumerate() {
                let yy = (y + i).saturating_sub(r).min(h - 1);
                a += kv * tmp[yy * w + x];
            }
            out[y * w + x] = a;
        }
    }
    out
}

const W: usize = 960;
const H: usize = 640;

fn geom() -> PlaneGeometry {
    PlaneGeometry {
        width: W,
        height: H,
    }
}

#[test]
fn the_sharpness_gate_admits_tiles_near_best_focus_only() {
    let cfg = AlignConfig::deep();
    let sharp = texture(W, H, 7, 1.6);
    let defocused = blur(&sharp, W, H, 4.0);
    // Two planes of a "stack": one sharp on the left, one on the right.
    let half = |left_sharp: bool| -> Vec<f32> {
        (0..W * H)
            .map(|k| {
                if (k % W < W / 2) == left_sharp {
                    sharp[k]
                } else {
                    defocused[k]
                }
            })
            .collect()
    };
    let (a, b) = (half(true), half(false));
    let spots = ladder_spots(geom(), &a, &cfg).unwrap();
    let ea = energies(&a, geom(), &spots, cfg.fine_tile);
    let eb = energies(&b, geom(), &spots, cfg.fine_tile);
    let best: Vec<f32> = ea.iter().zip(&eb).map(|(x, y)| x.max(*y)).collect();
    let mask = sharp_mask(&ea, &best, DEFAULT_SHARP);
    assert!(
        spots.iter().any(|s| s.0 >= W / 2),
        "the fixture has defocused tiles"
    );
    for (s, keep) in spots.iter().zip(&mask) {
        // Wholly defocused in `a`: refused. Wholly sharp: admitted.
        if s.0 >= W / 2 {
            assert!(!keep, "admitted a defocused tile at {}", s.0);
        }
        if s.0 + cfg.fine_tile <= W / 2 {
            assert!(keep, "refused a sharp tile at {}", s.0);
        }
    }
    // Zero admits every tile.
    assert!(sharp_mask(&ea, &best, 0.0).iter().all(|k| *k));
    // The energy normaliser makes the gate blind to exposure.
    let brighter: Vec<f32> = a.iter().map(|v| v * 4.0).collect();
    let e4 = energies(&brighter, geom(), &spots, cfg.fine_tile);
    for (x, y) in ea.iter().zip(&e4) {
        assert!((x - y).abs() <= 1e-4 * x.abs().max(1e-12), "{x} vs {y}");
    }
}

#[test]
fn a_planted_transform_is_read_back_through_the_production_path() {
    let cfg = AlignConfig::deep();
    let sharp = texture(W, H, 11, 1.6);
    let guide = blur(&sharp, W, H, 1.0);
    let plant = similarity_of(2000.0, 1.0, 3.3, -2.1);
    let moved = planted(&guide, geom(), plant);
    let frame = |p: Vec<f32>| ladder_frame(geom(), p, &cfg);
    let (fp, fg, fm) = (frame(sharp.clone()), frame(guide), frame(moved));
    let spots = ladder_spots(geom(), &sharp, &cfg).unwrap();
    // Every other tile: a subset, as the gate makes one.
    let mask: Vec<bool> = (0..spots.len()).map(|k| k % 2 == 0).collect();
    let t0 = observe_pair(&fp, &fg, geom(), &spots, &cfg).expect("plain tiles");
    let t1 = observe_pair(&fp, &fm, geom(), &spots, &cfg).expect("planted tiles");
    let e0 = fit_tiles(&t0, &mask, &cfg, (0, 1)).expect("plain pair");
    let e1 = fit_tiles(&t1, &mask, &cfg, (0, 1)).expect("planted pair");
    let p = params(e0.t.invert().unwrap().then(e1.t));
    assert!((p.scale_ppm - 2000.0).abs() < 60.0, "scale {}", p.scale_ppm);
    assert!(
        (p.rotation_mrad - 1.0).abs() < 0.06,
        "rotation {}",
        p.rotation_mrad
    );
    assert!((p.tx_px - 3.3).abs() < 0.05, "tx {}", p.tx_px);
    assert!((p.ty_px + 2.1).abs() < 0.05, "ty {}", p.ty_px);
    // The unplanted pair is the identity.
    assert!(e0.t.corner_err(Similarity::IDENTITY, geom()) < 0.05);
}

#[test]
fn a_subset_refit_is_the_estimator_on_that_subset_bit_for_bit() {
    let cfg = AlignConfig::deep();
    let sharp = texture(W, H, 17, 1.6);
    // A defocused, transformed partner, so tiles refuse and outliers occur.
    let soft = blur(&sharp, W, H, 2.5);
    let moved = planted(&soft, geom(), similarity_of(9000.0, -2.0, -4.0, 6.0));
    let frame = |p: Vec<f32>| ladder_frame(geom(), p, &cfg);
    let (fp, fm) = (frame(sharp.clone()), frame(moved));
    let spots = ladder_spots(geom(), &sharp, &cfg).unwrap();
    let tiles = observe_pair(&fp, &fm, geom(), &spots, &cfg).expect("tiles");
    let mut state = 0x1234_5678_u64;
    let mut refused = 0;
    let mut fitted = 0;
    // Explicit small subsets first: one tile short of the floor, at the
    // floor, and one past it.
    let explicit: Vec<Vec<bool>> = [cfg.min_tiles - 1, cfg.min_tiles, cfg.min_tiles + 1]
        .into_iter()
        .map(|m| (0..spots.len()).map(|k| k * 5 % spots.len() < m).collect())
        .collect();
    for keep in &explicit {
        let subset: Vec<(usize, usize)> = spots
            .iter()
            .zip(keep)
            .filter(|(_, k)| **k)
            .map(|(s, _)| *s)
            .collect();
        let direct = measure_pair(&fp, &fm, geom(), &subset, &cfg, (3, 9));
        let refit = fit_tiles(&tiles, keep, &cfg, (3, 9));
        assert!(
            same_bits(direct, refit),
            "{} tiles: {direct:?} vs {refit:?}",
            subset.len()
        );
        match refit {
            Some(_) => fitted += 1,
            None => refused += 1,
        }
    }
    for trial in 0..18 {
        let keep: Vec<bool> = (0..spots.len())
            .map(|_| {
                state ^= state << 13;
                state ^= state >> 7;
                state ^= state << 17;
                // Thin the subsets as trials go on, to reach refusals.
                (state % 100) < 92 - 5 * trial
            })
            .collect();
        let subset: Vec<(usize, usize)> = spots
            .iter()
            .zip(&keep)
            .filter(|(_, k)| **k)
            .map(|(s, _)| *s)
            .collect();
        let direct = measure_pair(&fp, &fm, geom(), &subset, &cfg, (3, 9));
        let refit = fit_tiles(&tiles, &keep, &cfg, (3, 9));
        assert!(
            same_bits(direct, refit),
            "trial {trial}: {direct:?} vs {refit:?}"
        );
        match refit {
            Some(_) => fitted += 1,
            None => refused += 1,
        }
    }
    assert!(
        fitted > 4 && refused > 0,
        "{fitted} fitted, {refused} refused"
    );
    // The check itself fails on a different edge.
    let a = fit_tiles(&tiles, &vec![true; spots.len()], &cfg, (3, 9));
    let mut b = a;
    if let Some(e) = b.as_mut() {
        e.t.b = e.t.b + Cx::new(1e-12, 0.0);
    }
    assert!(!same_bits(a, b));
}

#[test]
fn a_guide_of_independent_noise_gives_no_edge() {
    let cfg = AlignConfig::deep();
    let sharp = texture(W, H, 13, 1.6);
    let noise = texture(W, H, 99, 0.6);
    let frame = |p: Vec<f32>| ladder_frame(geom(), p, &cfg);
    let spots = ladder_spots(geom(), &sharp, &cfg).unwrap();
    let edge = measure_pair(&frame(sharp), &frame(noise), geom(), &spots, &cfg, (0, 1));
    assert!(edge.is_none(), "correlated independent textures: {edge:?}");
}

/// A curved plane track and two guide nodes, with exact edges.
fn plant_graph(n: usize) -> (Placement, Vec<AlignEdge>, Vec<AlignEdge>) {
    let truth: Placement = (0..n + 2)
        .map(|k| {
            let x = k.min(n) as f64;
            Some(if k < n {
                similarity_of(18.0 * 14.0 * x, 0.002 * x * x, 0.3 * x, -0.02 * x * x)
            } else {
                similarity_of(18.0 * 14.0 * (k - n) as f64 * 20.0, 0.1, 1.5, -0.5)
            })
        })
        .collect();
    let edge = |i: usize, j: usize| AlignEdge {
        i,
        j,
        t: Similarity::relative(truth[i].unwrap(), truth[j].unwrap()).unwrap(),
        rms: 0.2,
        used: 40,
        lever: 300.0,
    };
    let ladder: Vec<AlignEdge> = super::super::ladder_pairs(n, &[1, 2, 4, 8])
        .into_iter()
        .map(|(i, j)| edge(i, j))
        .collect();
    let mut guides: Vec<AlignEdge> = (0..n).map(|p| edge(p, n + (p * 2 / n))).collect();
    guides.push(edge(n, n + 1));
    (truth, ladder, guides)
}

#[test]
fn the_guided_solve_without_guide_edges_is_the_ordinary_solve_bit_for_bit() {
    let n = 40;
    let (_, mut ladder, _) = plant_graph(n);
    // Perturb so the IRLS and the prior have work to do.
    for (k, e) in ladder.iter_mut().enumerate() {
        e.t.b = e.t.b + Cx::new(0.05 * ((k % 7) as f64 - 3.0), 0.03 * ((k % 5) as f64 - 2.0));
    }
    let mut opts = GlobalOptions::new(geom());
    opts.smooth = 1.0;
    opts.smooth_huber_px = Some(1.0);
    let ordinary = solve_global_in_component(&ladder, n, &opts, n / 2).unwrap();
    let guided = solve(&ladder, n, n + 2, &opts, n / 2).unwrap();
    assert!(guided[n].is_none() && guided[n + 1].is_none());
    assert_eq!(&guided[..n], &ordinary[..]);
}

#[test]
fn exact_guide_edges_place_planes_and_guides_at_the_truth() {
    let n = 40;
    let (truth, ladder, guides) = plant_graph(n);
    let opts = GlobalOptions::new(geom());
    let mut edges = ladder.clone();
    edges.extend(guides.iter().copied());
    let got = rebased(&solve(&edges, n, n + 2, &opts, n / 2).unwrap(), n / 2);
    let want = rebased(&truth, n / 2);
    for k in 0..n + 2 {
        let e = got[k].unwrap().corner_err(want[k].unwrap(), geom());
        assert!(e < 1e-6, "node {k}: {e}");
    }
}

#[test]
fn consistency_reads_a_misplaced_plane_and_nothing_on_the_truth() {
    let n = 40;
    let (truth, _, guides) = plant_graph(n);
    let truth_r = rebased(&truth, n / 2);
    let g0: Vec<AlignEdge> = guides.iter().copied().filter(|e| e.j == n).collect();
    let rows = consistency(&truth_r, &g0, 0, geom());
    assert_eq!(rows.len(), g0.len());
    assert!(rows.iter().all(|r| r.err_px < 1e-6));
    // Misplace plane 5 by (2, 0) px: its row reads about 2, the rest stay small.
    let mut bad = truth_r.clone();
    let t = bad[5].unwrap();
    bad[5] = Some(Similarity {
        a: t.a,
        b: t.b + Cx::new(2.0, 0.0),
    });
    let rows = consistency(&bad, &g0, 0, geom());
    let r5 = rows.iter().find(|r| r.plane == 5).unwrap();
    assert!((r5.err_px - 2.0).abs() < 0.2, "{}", r5.err_px);
    assert!(!r5.inlier);
    assert!(rows.iter().filter(|r| r.plane != 5).all(|r| r.err_px < 0.1));
}

#[test]
fn the_relabel_placebo_permutes_planes_within_each_guide() {
    let n = 40;
    let (_, _, guides) = plant_graph(n);
    let r = relabelled(&guides, n, 3);
    assert_eq!(r.len(), guides.len());
    for g in [n, n + 1] {
        let mut a: Vec<usize> = guides
            .iter()
            .filter(|e| e.j == g && e.i < n)
            .map(|e| e.i)
            .collect();
        let mut b: Vec<usize> = r
            .iter()
            .filter(|e| e.j == g && e.i < n)
            .map(|e| e.i)
            .collect();
        let moved = guides
            .iter()
            .filter(|e| e.j == g && e.i < n)
            .zip(r.iter().filter(|e| e.j == g && e.i < n))
            .filter(|(x, y)| x.i != y.i)
            .count();
        a.sort_unstable();
        b.sort_unstable();
        assert_eq!(a, b);
        assert!(
            moved > a.len() / 2,
            "only {moved} of {} relabelled",
            a.len()
        );
    }
    // The guide-to-guide edge is untouched.
    assert!(r.iter().any(|e| e.i == n && e.j == n + 1));
}
