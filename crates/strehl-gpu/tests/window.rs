//! The bench's copy of one rectangle (`GpuFold::with_window`,
//! `GpuFold::read_window`): the samples it hands back are the samples the fold
//! was given, and the fold that keeps one is the fold that does not. Needs a
//! Vulkan GPU with f64, so it is ignored by default:
//! `cargo test -p strehl-gpu --test window -- --ignored`.
use strehl_core::pyramid::{BandMerge, MergeConfig};
use strehl_gpu::GpuFold;

/// Whole-numbered planes, each sample's value its own: a copy one sample off
/// is another picture.
fn frame(w: usize, h: usize, f: usize) -> Vec<Vec<f32>> {
    let draw = |i: usize, c: usize| (i * 7919 + c * 104_729 + f * 31_337) % 16_381;
    (0..4)
        .map(|c| (0..w * h).map(|i| draw(i, c) as f32).collect())
        .collect()
}

fn crop(p: &[f32], width: usize, [x, y, w, h]: [usize; 4]) -> Vec<f32> {
    let rows = (y..y + h).flat_map(|r| &p[r * width + x..][..w]);
    rows.copied().collect()
}

#[test]
#[ignore = "needs a Vulkan GPU with f64"]
fn the_window_is_what_was_folded_and_changes_nothing() {
    let (w, h) = (640, 427);
    let rect = [256, 0, 301, 427];
    let cfg = MergeConfig {
        bands: 5,
        ..Default::default()
    };
    let (mut plain, mut kept) = (BandMerge::new(w, h, 4, cfg), BandMerge::new(w, h, 4, cfg));
    let mut without = GpuFold::new(&plain).expect("GPU fold");
    let mut with = GpuFold::with_window(&kept, (w, h), [0, 0, w, h], Some(rect)).expect("GPU fold");
    assert!(without.read_window().is_err(), "none was asked for");
    for f in 0..5 {
        let planes = frame(w, h, f);
        let luma = planes[1].iter().zip(&planes[2]).map(|(a, b)| 0.5 * (a + b));
        let var: Vec<f32> = luma.map(|l| 0.3 * l + 7.0).collect();
        let refs: Vec<&[f32]> = planes.iter().map(Vec::as_slice).collect();
        let beta = [0.41, 0.093];
        without.add_frame(&mut plain, &refs, &var, Some(&beta));
        with.add_frame(&mut kept, &refs, &var, Some(&beta));
        let got = with.read_window().expect("the window");
        assert_eq!(got.len(), 5);
        for (c, (got, given)) in got.iter().zip(planes.iter().chain([&var])).enumerate() {
            assert!(*got == crop(given, w, rect), "frame {f}, plane {c}");
            // The comparison sees a rectangle one sample off.
            assert!(*got != crop(given, w, [255, 0, 301, 427]));
        }
    }
    without.finish_chunk(&mut plain).expect("read back");
    with.finish_chunk(&mut kept).expect("read back");
    let (a, b) = (plain.totals_mut(), kept.totals_mut());
    for (a, b) in [
        (a.num, b.num),
        (a.den, b.den),
        (a.lsum, b.lsum),
        (a.hi, b.hi),
    ] {
        let bits = |v: &[Vec<f32>]| v.concat().iter().map(|x| x.to_bits()).collect::<Vec<_>>();
        assert!(bits(a) == bits(b), "the fold is the same either way");
    }
}

#[test]
#[ignore = "needs a Vulkan GPU with f64"]
fn a_window_past_the_fold_is_refused() {
    let merge = BandMerge::new(640, 427, 4, MergeConfig::default());
    let whole = [0, 0, 640, 427];
    assert!(GpuFold::with_window(&merge, (640, 427), whole, Some([512, 0, 200, 427])).is_err());
}
