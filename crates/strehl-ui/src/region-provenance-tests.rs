use super::*;
use eframe::egui::{Rect, pos2};

fn inputs<'a>(
    progress: &'a PipelineProgress,
    extras: Option<&'a RenderExtras>,
    leading: &'a [usize],
) -> Inputs<'a> {
    Inputs {
        region: Rect::from_min_max(pos2(0.0, 0.0), pos2(0.5, 0.5)),
        size: "12 px",
        support: "Detail at 12 px here comes from planes 3\u{2013}5 (3 planes).",
        leading,
        planes: 10,
        progress,
        capture: None,
        extras,
        pixels: None,
        scene_linear: true,
        develop: None,
    }
}

fn stage<'a>(rows: &'a [Row], name: &str) -> &'a Row {
    rows.iter().find(|r| r.stage == name).unwrap()
}

#[test]
fn every_row_says_its_scope_and_the_stack_wide_ones_say_so() {
    let progress = PipelineProgress::default();
    let rows = rows(&inputs(&progress, None, &[3, 4]));
    assert_eq!(
        rows.iter().map(|r| r.stage).collect::<Vec<_>>(),
        [
            "Capture",
            "Depth",
            "Placement",
            "Merge",
            "Highlights",
            "Restoration",
            "Clipping",
            "Develop"
        ]
    );
    assert_eq!(stage(&rows, "Placement").scope, Scope::Stack);
    assert!(
        stage(&rows, "Placement")
            .fact
            .contains("no placement per region")
    );
    assert_eq!(stage(&rows, "Restoration").scope, Scope::Stack);
    // Nothing recorded: said, not guessed.
    assert!(stage(&rows, "Depth").fact.starts_with("No depth map"));
    assert!(stage(&rows, "Clipping").fact.contains("not loaded"));
    assert!(stage(&rows, "Capture").fact.contains("No capture journal"));
    assert_eq!(
        stage(&rows, "Capture").action,
        Some((RowAction::HoldPlane(3), "Show plane 4".into()))
    );
}

#[test]
fn the_depth_row_reads_the_cells_under_the_region() {
    // 4 x 2 cells; the region is the top-left quarter: cells (0,0), (1,0).
    let extras = RenderExtras {
        depth: Some(DepthMap {
            cells: [4, 2],
            focus: vec![2.0, 4.0, 9.0, 9.0, 9.0, 9.0, 9.0, 9.0],
            frames: (0..10).map(|i| format!("frame-{i}")).collect(),
        }),
        ..RenderExtras::default()
    };
    let progress = PipelineProgress::default();
    let rows = rows(&inputs(&progress, Some(&extras), &[3]));
    let fact = &stage(&rows, "Depth").fact;
    assert!(
        fact.contains("from 2 cells") || fact.contains("of 2 cells"),
        "{fact}"
    );
    assert!(
        !fact.contains("10.0"),
        "a cell outside the region leaked: {fact}"
    );
    // Frames are planes only when every plane was folded.
    let fewer = RenderExtras {
        depth: Some(DepthMap {
            frames: vec!["a".into(); 9],
            ..extras.depth.clone().unwrap()
        }),
        ..RenderExtras::default()
    };
    let rows = super::rows(&inputs(&progress, Some(&fewer), &[3]));
    assert!(stage(&rows, "Depth").fact.contains("frames are not planes"));
}

#[test]
fn the_highlight_row_names_each_leading_plane() {
    let mut extras = RenderExtras::default();
    extras.highlights.insert(
        4,
        HighlightPlane {
            companion_plane: 4,
            ratio: Some(8.1),
            patched_sites: Some(1200),
            refused: None,
            ladder_rungs: None,
        },
    );
    extras.highlights.insert(
        5,
        HighlightPlane {
            companion_plane: 6,
            ratio: None,
            patched_sites: None,
            refused: Some("shift too large".into()),
            ladder_rungs: None,
        },
    );
    let progress = PipelineProgress::default();
    let rows = rows(&inputs(&progress, Some(&extras), &[3, 4, 9]));
    let fact = &stage(&rows, "Highlights").fact;
    assert!(fact.contains("1,200 sites"), "{fact}");
    assert!(
        fact.starts_with("Plane 4: fused with its own highlight group (ratio 8.1)"),
        "{fact}"
    );
    assert!(fact.contains("plane 5: its highlight group was refused (shift too large)"));
    assert!(fact.contains("plane 10: no highlight group"));
    assert!(fact.contains("is not recorded"));
}

#[test]
fn the_report_keeps_a_whole_account_over_a_partial_one() {
    let dir = std::env::temp_dir().join(format!("strehl-provenance-{}", std::process::id()));
    std::fs::create_dir_all(&dir).unwrap();
    std::fs::write(
        dir.join(HIGHLIGHT_REPORT),
        "{\"plane\":2,\"companion_plane\":2,\"ratio\":8.0,\"patched_sites\":10,\"partial\":false}\n\
         {\"plane\":2,\"companion_plane\":2,\"ratio\":1.0,\"patched_sites\":1,\"partial\":true}\n\
         not json\n",
    )
    .unwrap();
    let extras = load_extras(&dir);
    std::fs::remove_dir_all(&dir).unwrap();
    assert_eq!(extras.highlights[&2].ratio, Some(8.0));
    assert_eq!(extras.depth, None);
}

#[test]
fn pixels_are_counted_inside_the_region_only() {
    // 2 x 2 RGB: top-left over white, bottom-right outside sRGB.
    let pixels = [
        1.5, 0.2, 0.2, 0.1, 0.1, 0.1, //
        0.1, 0.1, 0.1, -0.1, 0.5, 0.5,
    ];
    let all = pixel_stats(
        &pixels,
        [2, 2],
        Rect::from_min_max(pos2(0.0, 0.0), pos2(1.0, 1.0)),
    );
    assert_eq!((all.samples, all.over_white, all.outside), (4, 1, 1));
    let corner = pixel_stats(
        &pixels,
        [2, 2],
        Rect::from_min_max(pos2(0.5, 0.5), pos2(1.0, 1.0)),
    );
    assert_eq!(
        (corner.samples, corner.over_white, corner.outside),
        (1, 0, 1)
    );
    // A large region is read on a lattice of at most SAMPLES_MAX pixels.
    let (w, h) = (1024_u32, 1024_u32);
    let mut big = vec![0.5_f32; (w * h * 3) as usize];
    big[0] = 2.0;
    let all = pixel_stats(
        &big,
        [w, h],
        Rect::from_min_max(pos2(0.0, 0.0), pos2(1.0, 1.0)),
    );
    assert_eq!(all.area, 1 << 20);
    assert!(
        all.samples <= SAMPLES_MAX && all.samples >= SAMPLES_MAX / 2,
        "{all:?}"
    );
    assert_eq!(
        all.over_white, 1,
        "the lattice starts at the region's corner"
    );
}

#[test]
fn develop_reports_only_what_acts_here() {
    let mut recipe = strehl_edit::DevelopmentRecipe::default();
    assert_eq!(develop_here(&recipe, [0.5, 0.5]), DevelopHere::default());
    recipe.global.exposure = 0.5;
    let here = develop_here(&recipe, [0.5, 0.5]);
    assert_eq!(here.global, ["exposure +0.50"]);
}
