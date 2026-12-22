"""Reviewer's own unit tests, added to the scratch copy only: a flat bright area where only some planes are replaced."""
import pathlib

p = pathlib.Path('C:/strehl-scratch/impl/qf-review-flakeline/sweep-src/crates/strehl-cli/src/highlight-fusion.rs')
t = p.read_bytes().decode('utf-8').replace('\r\n', '\n')
mark = '    #[test]\n    fn a_flat_bright_area_is_still_averaged_when_only_the_rank_changes() {'
assert t.count(mark) == 1 and 'review_mixed' not in t
new = '''    /// Reviewer: a flat area at `level` of the pin; `short` of `n` planes are replaced (ratio `k`), the rest are
    /// base samples; `amp` of the pin is a weak sine only plane 0 holds. Merged noise over a base plane's.
    fn review_mixed(level: f32, n: usize, short: usize, k: f32, amp: f32, cap: f32, ensemble: bool) -> f32 {
        use strehl_core::pyramid::{
            BandMerge, FrameWorkspace, MergeConfig, Workspace, level_sizes,
        };
        const N: usize = 256;
        let l = level * 15872.0f32;
        let nm = noise();
        let vs = fused_variance(l, 1.0, 1.0, model(&nm), k, 1.0 / k);
        let vb = fused_variance(l, 0.0, 0.0, model(&nm), k, 1.0 / k);
        let cfg = MergeConfig {
            rank_variance_cap: cap,
            rank_ratio: k,
            ensemble,
            ..MergeConfig::default()
        };
        let sizes = level_sizes(N, N, cfg.bands);
        let run = |noisy: bool| {
            let mut merge = BandMerge::new(N, N, 1, cfg);
            let mut fws = FrameWorkspace::new(&sizes, 1);
            let mut seed = 11u64;
            for f in 0..n {
                let v = if f < short { vs } else { vb };
                let frame: Vec<f32> = (0..N * N)
                    .map(|i| {
                        let u: f32 = (0..12)
                            .map(|_| {
                                seed = seed
                                    .wrapping_mul(6_364_136_223_846_793_005)
                                    .wrapping_add(1_442_695_040_888_963_407);
                                (seed >> 40) as f32 / (1u64 << 24) as f32
                            })
                            .sum();
                        let s = if f == 0 { amp * 15872.0 * ((i % N) as f32 * 0.9).sin() } else { 0.0 };
                        l + s + if noisy { v.sqrt() * (u - 6.0) } else { 0.0 }
                    })
                    .collect();
                fws.next_frame();
                merge.add_frame(&[&frame], &frame, &vec![v; N * N], &mut fws);
            }
            merge.finish(&mut Workspace::new(&sizes))
        };
        let out = run(true);
        let mean = out[0].iter().sum::<f32>() / (N * N) as f32;
        let var = out[0].iter().map(|x| (x - mean).powi(2)).sum::<f32>() / (N * N) as f32;
        (var / vb).sqrt()
    }

    #[test]
    fn review_mixed_flat_area() {
        for k in [10.0f32, 50.0] {
            let cap = 0.5 * noise().variance(CfaPlane::G1, 15872.0);
            for ensemble in [true, false] {
                for (n, short) in [(24usize, 24usize), (24, 12), (24, 4), (24, 1)] {
                    for level in [0.7f32, 0.9, 1.5] {
                        let a = review_mixed(level, n, short, k, 0.0, f32::MAX, ensemble);
                        let b = review_mixed(level, n, short, k, 0.0, cap, ensemble);
                        println!(
                            "REVIEW k {k} ensemble {ensemble} replaced {short}/{n} level {level}: noise over a base \\
                             plane's: default {a:.3}, rank {b:.3}, x {:.3}",
                            b / a
                        );
                    }
                }
            }
        }
    }

'''
p.write_bytes(t.replace(mark, new + mark).encode('utf-8'))
print('tests added')
