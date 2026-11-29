//! Controls for the research rotation constraint (survey item Q2). Plants
//! establish the operator's algebra, not anything about a real stack.
//!
//! Every plant carries curvature in translation and scale (rule 6, M103
//! amendment): a straight-line plant would let a constraint that is only
//! right on straight lines pass.

use super::*;

fn geom() -> PlaneGeometry {
    PlaneGeometry::from_active(7032, 4688)
}

/// Exact-algebra options: unit edges, no track prior, so an exact edge set
/// is fitted exactly.
fn opts() -> GlobalOptions {
    GlobalOptions::new(geom())
}

/// The production solve options (`strehl align`'s defaults: unit edges,
/// track prior on at lambda 1, huber 1 px). The prior pulls a curved plant
/// off its truth by a little under 1e-3 px.
fn production() -> GlobalOptions {
    GlobalOptions {
        smooth: 1.0,
        smooth_huber_px: Some(1.0),
        ..GlobalOptions::new(geom())
    }
}

const N: usize = 61;
const REF: usize = 30;

/// Curved translation and scale, and the given rotation (`Im(A)`) per frame.
fn truth(rot: impl Fn(usize) -> f64) -> Vec<Similarity> {
    (0..N)
        .map(|k| {
            let t = k as f64 / (N - 1) as f64;
            Similarity::from_params(SimilarityParams {
                ax: 10.0 * t + 46.0 * t * t,
                ay: 7.0 * t - 16.0 * t * t,
                g: 0.003 * t + 0.002 * t * t,
                rot: rot(k),
            })
        })
        .collect()
}

/// The V the 2026-11-26 dragonfly's solve shows: +4.1 mrad at one end, 0 at
/// the reference, +0.9 at the other.
fn v_rotation(k: usize) -> f64 {
    if k < REF {
        4.1e-3 * (REF - k) as f64 / REF as f64
    } else {
        0.9e-3 * (k - REF) as f64 / (N - 1 - REF) as f64
    }
}

/// Exact edges on the production span ladder (no noise).
fn ladder(truth: &[Similarity]) -> Vec<AlignEdge> {
    let mut edges = Vec::new();
    for span in [1usize, 2, 4, 8, 16, 32] {
        for i in 0..N - span {
            let j = i + span;
            edges.push(AlignEdge {
                i,
                j,
                t: Similarity::relative(truth[i], truth[j]).unwrap(),
                rms: 0.2,
                used: 40,
                lever: 1200.0,
            });
        }
    }
    edges
}

fn solve(edges: &[AlignEdge], model: RotationModel) -> Vec<Similarity> {
    solve_with(edges, model, &opts())
}

fn solve_with(edges: &[AlignEdge], model: RotationModel, o: &GlobalOptions) -> Vec<Similarity> {
    solve_global_in_component_with_rotation(edges, N, o, REF, model)
        .expect("solvable")
        .into_iter()
        .map(|p| p.expect("every frame is in the component"))
        .collect()
}

fn rebased(p: &[Similarity]) -> Vec<Similarity> {
    let inv = p[REF].invert().unwrap();
    p.iter().map(|t| inv.then(*t)).collect()
}

/// Median worst-corner residual of the measured edges against a solve.
fn median_residual(p: &[Similarity], edges: &[AlignEdge]) -> f64 {
    let placement: Placement = p.iter().copied().map(Some).collect();
    let mut e: Vec<f64> = edge_errors(&placement, edges, geom())
        .iter()
        .map(|x| x.err)
        .collect();
    e.sort_by(|a, b| a.partial_cmp(b).unwrap());
    e[e.len() / 2]
}

#[test]
fn free_is_bit_identical_to_the_ordinary_solve() {
    let edges = ladder(&truth(v_rotation));
    let ordinary = solve_global_in_component(&edges, N, &production(), REF).unwrap();
    let free =
        solve_global_in_component_with_rotation(&edges, N, &production(), REF, RotationModel::Free)
            .unwrap();
    for (a, b) in ordinary.iter().zip(&free) {
        let (a, b) = (a.unwrap(), b.unwrap());
        for (x, y) in [
            (a.a.re, b.a.re),
            (a.a.im, b.a.im),
            (a.b.re, b.b.re),
            (a.b.im, b.b.im),
        ] {
            assert_eq!(x.to_bits(), y.to_bits());
        }
    }
}

/// The real reformulation with `Im(A)` unconstrained must reproduce the
/// complex solve; otherwise a constrained arm's change could be the
/// reformulation and not the constraint.
#[test]
fn unconstrained_real_path_reproduces_the_complex_solve() {
    let edges = ladder(&truth(v_rotation));
    let free = solve_with(&edges, RotationModel::Free, &production());
    let real = solve_with(&edges, RotationModel::Drift(0.0), &production());
    for (a, b) in free.iter().zip(&real) {
        assert!(a.corner_err(*b, geom()) < 1e-6, "{a:?} vs {b:?}");
    }
}

/// Positive control: where the truth has no rotation, fixing it at zero
/// costs nothing and recovers the truth.
#[test]
fn zero_recovers_a_rotation_free_truth() {
    let t = truth(|_| 0.0);
    let edges = ladder(&t);
    let p = rebased(&solve(&edges, RotationModel::Zero));
    let want = rebased(&t);
    for (k, (got, want)) in p.iter().zip(&want).enumerate() {
        assert_eq!(got.a.im, 0.0, "frame {k} rotated");
        assert!(got.corner_err(*want, geom()) < 1e-6, "frame {k}");
    }
    assert!(median_residual(&p, &edges) < 1e-6);
}

/// The failing input: a true rotation the constraint forbids. Free fits it
/// exactly; Zero must leave a residual of the size the rotation implies.
#[test]
fn zero_on_a_true_rotation_leaves_the_rotation_in_the_residual() {
    let edges = ladder(&truth(v_rotation));
    let free = median_residual(&solve(&edges, RotationModel::Free), &edges);
    let zero_solve = solve(&edges, RotationModel::Zero);
    let zero = median_residual(&zero_solve, &edges);
    eprintln!("V plant: free {free:.3e} px, zero {zero:.4} px (median edge residual)");
    assert!(free < 1e-6, "free residual {free}");
    assert!(zero_solve.iter().all(|s| s.a.im == 0.0));
    // The same under the production options: the prior cannot absorb it.
    let o = production();
    let free_p = median_residual(&solve_with(&edges, RotationModel::Free, &o), &edges);
    let zero_p = median_residual(&solve_with(&edges, RotationModel::Zero, &o), &edges);
    eprintln!("V plant, production: free {free_p:.3e} px, zero {zero_p:.4} px");
    assert!(free_p < 2e-3 && zero_p > 0.3, "{free_p} {zero_p}");
    // The median edge spans a few frames; at 0.137 mrad per frame on the
    // long side and a corner radius of ~2100 px that is well over 0.3 px.
    assert!(zero > 0.3, "zero residual {zero}");
}

#[test]
fn linear_recovers_a_linear_drift_and_rejects_a_v() {
    let beta = 2.0e-5;
    let t = truth(|k| beta * k as f64);
    let edges = ladder(&t);
    let p = solve(&edges, RotationModel::Linear);
    assert!(median_residual(&p, &edges) < 1e-6);
    // Gauge frame 0: Im(A_k) = beta k exactly.
    for (k, s) in p.iter().enumerate() {
        assert!((s.a.im - beta * k as f64).abs() < 1e-12, "frame {k}");
    }

    let v_edges = ladder(&truth(v_rotation));
    let lin = solve(&v_edges, RotationModel::Linear);
    let im: Vec<f64> = lin.iter().map(|s| s.a.im).collect();
    for w in im.windows(3) {
        assert!(
            (w[0] - 2.0 * w[1] + w[2]).abs() < 1e-15,
            "not linear: {w:?}"
        );
    }
    let r = median_residual(&lin, &v_edges);
    eprintln!("V plant: linear {r:.4} px (median edge residual)");
    assert!(r > 0.1);
}

/// A heavy drift penalty approaches the hard linear model; a light one stays
/// near the free solve.
#[test]
fn drift_interpolates_between_free_and_linear() {
    let edges = ladder(&truth(v_rotation));
    let free = median_residual(&solve(&edges, RotationModel::Free), &edges);
    let light = median_residual(&solve(&edges, RotationModel::Drift(1e-3)), &edges);
    let heavy = median_residual(&solve(&edges, RotationModel::Drift(1e4)), &edges);
    let linear = median_residual(&solve(&edges, RotationModel::Linear), &edges);
    assert!(free <= light && light < heavy, "{free} {light} {heavy}");
    assert!(
        (heavy - linear).abs() < 0.05 * linear,
        "{heavy} vs {linear}"
    );
}
