//! What the second read refuses, and that it knows a plane it has seen. The whole
//! way through the program is `tests/pits-whole.rs`.
use super::*;
use pits::{PLANES, number, refusal, slices};
use strehl_core::pyramid::PlaneIn;

#[test]
fn a_render_it_cannot_follow_is_refused_in_words() {
    let ok = || {
        let mut opts = fixture_options("out.tiff".into());
        opts.pyramid.relative_evidence = Some(strehl_core::pyramid::RelativeEvidence::with_floor());
        opts
    };
    let says = |change: &dyn Fn(&mut MergeOptions), planes, bands| {
        let mut opts = ok();
        change(&mut opts);
        refusal(&opts, planes, bands).unwrap_or_default()
    };
    assert_eq!(says(&|_| (), PLANES, 8), "");
    let estimator = |o: &mut MergeOptions| o.backend = MergeBackend::Estimator;
    assert!(says(&estimator, PLANES, 8).contains("--merge pyramid"));
    let haze = |o: &mut MergeOptions| o.pyramid.relative_evidence = None;
    assert!(says(&haze, PLANES, 8).contains("COARSE_EVIDENCE=relative-contrast"));
    assert!(says(&|_| (), 4, 8).contains("four shots a plane"));
    assert!(says(&|_| (), PLANES, 4).contains("too small"));
}

/// One bit of one sample, of the noise or of a floor, another place for the same
/// samples: each makes another number.
#[test]
fn a_plane_that_came_out_otherwise_is_known() {
    let part = |s: usize| -> Vec<f32> { (0..40_000).map(|i| ((i * 7 + s) % 911) as f32).collect() };
    let planes = [part(1), part(2)];
    let (luma, var, beta) = (part(3), part(4), [0.5f32, 0.25]);
    let of = |planes: &[Vec<f32>], luma: &[f32], var: &[f32], beta: &[f32]| {
        number(PlaneIn {
            planes: &slices(planes),
            luma,
            variance: var,
            beta: Some(beta),
        })
    };
    let first = of(&planes, &luma, &var, &beta);
    assert_eq!(first, of(&planes, &luma, &var, &beta));
    let nudged = |v: &[f32], i: usize| {
        let mut v = v.to_vec();
        v[i] = f32::from_bits(v[i].to_bits() ^ 1);
        v
    };
    let mut others = vec![first];
    for other in [
        of(&[nudged(&planes[0], 39_999), part(2)], &luma, &var, &beta),
        of(&[part(2), part(1)], &luma, &var, &beta),
        of(&planes, &nudged(&luma, 0), &var, &beta),
        of(&planes, &luma, &nudged(&var, 17_000), &beta),
        of(&planes, &luma, &var, &nudged(&beta, 1)),
        of(&planes, &luma, &var, &beta[..1]),
    ] {
        assert!(!others.contains(&other));
        others.push(other);
    }
}

/// A plane that came out otherwise, or that was not placed the second time, stops
/// the render in words.
#[test]
fn another_plane_stops_the_render() {
    let domain = PyramidDomain::whole(PlaneGeometry {
        width: 16,
        height: 16,
    });
    let mut slot = FramePrep::new(domain, MergeConfig::default());
    slot.planes = vec![vec![1.0; 256]; PLANES];
    slot.luma = vec![1.0; 256];
    slot.var = vec![0.5; 256];
    slot.accepted = true;
    let first = number(pits::plane_in(&slot, &slices(&slot.planes)));
    let told = |slot: &FramePrep| {
        let planes = slices(&slot.planes);
        pits::first_reads(slot, &planes, 7, first, Path::new("no such shot"))
            .map(|_| ())
            .map_err(|e| e.to_string())
    };
    told(&slot).unwrap();
    slot.var[200] = 0.6;
    let why = told(&slot).unwrap_err();
    assert!(why.contains("plane 7 came out otherwise"), "{why}");
    slot.var[200] = 0.5;
    slot.accepted = false;
    assert!(told(&slot).is_err());
}
