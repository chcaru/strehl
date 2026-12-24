//! `STREHL_PYRAMID_COARSE_EVIDENCE` through the whole render, on made frames.
use super::*;
use coarse_evidence::{
    banner, for_pass, memory_line, name_in_record, original_without_rule, preflight,
    room_accumulators, temporal_guide, with_rule,
};
use strehl_core::pyramid::RelativeEvidence;

/// Two frames keep the fixture's fine texture; the rest show a coarse pattern
/// of their own and no fine detail, as planes out of focus do.
fn frames() -> Vec<Frame> {
    (0..6)
        .map(|k| {
            let mut f = fixture_frame(96, 72, k * 7);
            if k >= 2 {
                for y in 0..72 {
                    for x in 0..96 {
                        let site = [1400, 2300, 3100, 4200][(y % 2) * 2 + x % 2];
                        let phase = (x + 16 * k) as f64 / 24.0 + (y as f64 / 24.0).sin();
                        let coarse = 2500.0 * (1.0 + phase.sin());
                        f.data[(f.active.y + y) * f.stride + f.active.x + x] =
                            512 + site + coarse as u16;
                    }
                }
            }
            f
        })
        .collect()
}

fn render(dir: &Path, name: &str, pyramid: MergeConfig) -> Result<Vec<u8>> {
    let mut opts = fixture_options(dir.join(format!("{name}.tiff")));
    opts.pyramid = pyramid;
    run_fixture(&opts, &FixtureSource::new(frames()), None, None)?;
    Ok(fs::read(opts.out.unwrap())?)
}

fn config(on: Option<RelativeEvidence>) -> MergeConfig {
    MergeConfig {
        bands: 3,
        relative_evidence: on,
        ..Default::default()
    }
}

/// The rule reaches the picture through every merge of a render: a pair of
/// chunks of which one has it and one has not would stop in `absorb`.
#[test]
fn the_rule_reaches_the_picture_and_only_when_asked_for() {
    let dir = work_dir("coarse-evidence");
    let off = render(&dir, "off", config(None)).unwrap();
    assert_eq!(off, render(&dir, "again", config(None)).unwrap());
    let on = config(Some(RelativeEvidence::reviewed()));
    let on = render(&dir, "on", on).unwrap();
    assert_ne!(off, on);
    let floor = config(Some(RelativeEvidence::with_floor()));
    let floor = render(&dir, "floor", floor).unwrap();
    assert!(floor != off && floor != on);
}

#[test]
fn renders_the_rule_does_not_fold_are_refused() {
    let dir = work_dir("coarse-evidence-refused");
    let on = config(Some(RelativeEvidence::reviewed()));
    let refused = |name: &str, pyramid, change: &dyn Fn(&mut MergeOptions)| {
        let mut opts = fixture_options(dir.join(format!("{name}.tiff")));
        opts.pyramid = pyramid;
        change(&mut opts);
        // The whole render stops as the check does, and writes nothing.
        let said = preflight(&opts, 3).expect_err(name).to_string();
        let source = FixtureSource::new(frames());
        let render = run_fixture(&opts, &source, None, None).unwrap_err();
        assert_eq!(render.to_string(), said);
        assert!(!opts.out.unwrap().exists());
        assert!(said.starts_with("STREHL_PYRAMID_COARSE_EVIDENCE=relative is not possible here: "));
        said
    };
    let mean = MergeConfig {
        base: BaseBand::Mean,
        ..on
    };
    assert!(refused("mean", mean, &|_| ()).ends_with("the base is not weighted"));
    let hull = MergeConfig {
        hull: strehl_core::pyramid::Hull::PerLevel,
        ..on
    };
    assert!(refused("hull", hull, &|_| ()).ends_with("the per-level hull is on"));
    let shallow = MergeConfig { bands: 1, ..on };
    let mut opts = fixture_options(dir.join("shallow.tiff"));
    opts.pyramid = shallow;
    assert!(preflight(&opts, 1).is_err());
    let region = refused("region", on, &|opts| {
        opts.region_only = Some(RegionOnly {
            master: "none".into(),
            photo: "none".into(),
        });
    });
    assert!(region.contains("source-region repair"));
    let estimator = refused_backend(&dir, on);
    assert!(estimator.ends_with("it belongs to --merge pyramid"));
    let mut opts = fixture_options(dir.join("floor.tiff"));
    opts.pyramid = MergeConfig {
        relative_evidence: Some(RelativeEvidence::with_floor()),
        ..mean
    };
    let said = preflight(&opts, 3).unwrap_err().to_string();
    assert!(said.contains("_EVIDENCE=relative-contrast is not possible"));
    let asked = [None, Some("off"), Some("on"), Some("shift")];
    assert_eq!(asked.map(temporal_guide), [false, false, true, true]);
    // Without the rule the same check stops nothing.
    let mut opts = fixture_options(dir.join("off.tiff"));
    opts.pyramid = MergeConfig {
        relative_evidence: None,
        ..mean
    };
    preflight(&opts, 3).unwrap();
}

fn refused_backend(dir: &Path, on: MergeConfig) -> String {
    let mut opts = fixture_options(dir.join("estimator.tiff"));
    opts.pyramid = on;
    opts.backend = MergeBackend::Estimator;
    preflight(&opts, 3).unwrap_err().to_string()
}

/// A repair without the rule on a render that was made with it.
#[test]
fn a_repair_across_the_setting_is_refused() {
    let dir = work_dir("coarse-evidence-repair");
    let on = config(Some(RelativeEvidence::reviewed()));
    let (photo, log) = (dir.join("result.tiff"), dir.join("render.log"));
    let record = crate::stillness_trace::record_path(&photo);
    let write_log = |cfg: MergeConfig| {
        // The preview's line, then the render's.
        let lines = [true, false].map(|p| banner(cfg, for_pass(cfg, p)).unwrap_or_default());
        fs::write(&log, lines.join("\n")).unwrap();
    };
    let write_record = || {
        let mut doc = serde_json::json!({"version": 2});
        name_in_record(&mut doc);
        fs::write(&record, serde_json::to_string_pretty(&doc).unwrap()).unwrap();
    };
    let mut opts = fixture_options(dir.join("repaired.tiff"));
    opts.pyramid = config(None);
    opts.region_only = Some(RegionOnly {
        master: dir.join("master.tiff"),
        photo: photo.clone(),
    });
    // Neither file, and both from a render without the rule: as before.
    preflight(&opts, 3).unwrap();
    write_log(config(None));
    write_record();
    preflight(&opts, 3).unwrap();
    original_without_rule(&photo, Some(&log)).unwrap();
    // The record says it, to the whole check; then the log alone.
    with_rule(write_record);
    let said = preflight(&opts, 3).unwrap_err().to_string();
    assert!(
        said.contains("merged with STREHL_PYRAMID_COARSE_EVIDENCE=relative"),
        "{said}"
    );
    fs::remove_file(&record).unwrap();
    write_log(on);
    preflight(&opts, 3).unwrap();
    let said = original_without_rule(&photo, Some(&log))
        .unwrap_err()
        .to_string();
    assert!(said.contains("render.log"), "{said}");
    // With the contrast floor the log is known for the rule's as well.
    write_log(config(Some(RelativeEvidence::with_floor())));
    original_without_rule(&photo, Some(&log)).unwrap_err();
    // A log of the preview alone does not say that the render had it.
    fs::write(&log, banner(on, for_pass(on, true)).unwrap()).unwrap();
    original_without_rule(&photo, Some(&log)).unwrap();
}

#[test]
fn the_preview_folds_without_the_rule_and_the_log_says_so() {
    let on = config(Some(RelativeEvidence::reviewed()));
    let line = |preview| banner(on, for_pass(on, preview)).unwrap();
    assert_eq!(for_pass(on, true).relative_evidence, None);
    assert_eq!(for_pass(on, false).relative_evidence, on.relative_evidence);
    assert_eq!(
        line(false),
        "coarse evidence : relative, levels 2 to the base, min(1, e / M / 0.5)^16, ramped in from \
         0.7 to 1.4 noise floors, 2 nodes an octave (STREHL_PYRAMID_COARSE_EVIDENCE, an experiment)"
    );
    assert!(line(true).starts_with("coarse evidence : off in this preview pass"));
    let floor = config(Some(RelativeEvidence::with_floor()));
    let line = |preview| banner(floor, for_pass(floor, preview)).unwrap();
    assert!(line(false).contains(
        "2 nodes an octave, no evidence under a contrast of 0.04, all of it over 0.08 (STREHL_"
    ));
    assert!(line(true).contains("=relative-contrast after it"));
    let off = config(None);
    assert_eq!(banner(off, for_pass(off, false)), None);
}

#[test]
fn the_record_names_the_rule_only_when_it_is_on() {
    let named = || {
        let mut doc = serde_json::json!({"version": 2});
        name_in_record(&mut doc);
        doc
    };
    assert_eq!(named(), serde_json::json!({"version": 2}));
    let said = with_rule(named)["coarse_evidence"]
        .as_str()
        .unwrap()
        .to_string();
    assert!(said.starts_with("relative, levels 2 to the base"));
}

/// A render with the rule, with its floor or without, first has the device tested
/// on the rule, and one that fails there does not fold it: the render's log line
/// says so and the CPU folds. Without the rule nothing more is asked.
#[cfg(feature = "gpu")]
#[test]
fn a_render_with_the_rule_first_tests_the_device_on_it() {
    use coarse_evidence::with_made_device;
    assert!(
        gpu_fold_requested().unwrap() == GpuFoldRequest::Auto,
        "this test needs {GPU_FOLD_ENV} unset"
    );
    let domain = PyramidDomain::whole(PlaneGeometry {
        width: 96,
        height: 72,
    });
    for rule in [RelativeEvidence::with_floor(), RelativeEvidence::reviewed()] {
        let (made, asked) =
            with_made_device(|| BandWorker::for_route(domain, config(Some(rule)), false, None));
        assert_eq!(asked, [DeviceTest::Fold, DeviceTest::Relative], "{rule}");
        let (worker, line) = made.unwrap();
        assert!(!worker.gpu_active(), "{rule}");
        assert_eq!(
            line, "off (auto: the device's self-test: the made device); CPU fold",
            "{rule}"
        );
    }
    let (said, asked) = with_made_device(|| gpu_self_test(false));
    assert_eq!((said, asked), (Ok(()), vec![DeviceTest::Fold]));
}

#[test]
fn the_memory_plan_and_the_room_check_count_the_slots() {
    let (off, on) = (config(None), config(Some(RelativeEvidence::reviewed())));
    // The plan's number is what a merge keeps, at the product's planes too.
    for (planes, bands) in [(4, 3), (12, 7), (12, 1)] {
        let cfg = MergeConfig { bands, ..on };
        let planned = BandMerge::planning_relative_floats(640, 427, planes, cfg);
        if bands > 1 {
            let kept = BandMerge::new(640, 427, planes, cfg).relative_evidence_floats();
            assert!(kept > 0);
            assert_eq!(planned, kept, "{planes} planes, {bands} bands");
        } else {
            assert_eq!(planned, 0);
        }
    }
    assert_eq!(BandMerge::planning_relative_floats(640, 427, 12, off), 0);
    assert_eq!(memory_line(0, 2), None);
    let line = memory_line(400 << 20, 2).unwrap();
    assert!(
        line.contains("400 MB more in each of 2 accumulator(s), 800 MB in all"),
        "{line}"
    );
    let asked = [(off, false), (off, true), (on, false), (on, true)];
    assert_eq!(
        asked.map(|(cfg, halves)| room_accumulators(cfg, halves)),
        [1, 1, 1, 2]
    );
}
