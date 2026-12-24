use super::*;
use crate::edit_workspace::EditorState;
use strehl_edit::{RegionAdjustment, RegionShape};

fn region(id: &str) -> RegionAdjustment {
    RegionAdjustment {
        id: id.into(),
        name: "Glints".into(),
        note: String::new(),
        shape: RegionShape::Ellipse {
            center: [0.5, 0.5],
            radius: [0.2, 0.2],
        },
        feather: 0.4,
        enabled: true,
        adjustments: Adjustments::default(),
        source_range: None,
    }
}

fn editor() -> EditorState {
    let mut editor = EditorState::default();
    editor.recipe.regions.push(region("glints"));
    editor
}

#[test]
fn the_scope_switch_retargets_the_sliders_and_nothing_else() {
    let mut editor = editor();
    editor
        .apply_develop(&DevelopIntent::Adjust(AdjustmentField::Contrast, 20.0), 1.0)
        .unwrap();
    assert_eq!(editor.recipe.global.contrast, 20.0);
    assert_eq!(editor.recipe.regions[0].adjustments.contrast, 0.0);
    editor
        .apply_develop(&DevelopIntent::SetScope(Some("glints".into())), 2.0)
        .unwrap();
    assert_eq!(editor.selected.as_deref(), Some("glints"));
    editor
        .apply_develop(
            &DevelopIntent::Adjust(AdjustmentField::Highlights, -25.0),
            3.0,
        )
        .unwrap();
    assert_eq!(editor.recipe.regions[0].adjustments.highlights, -25.0);
    assert_eq!(
        editor.recipe.global.highlights, 0.0,
        "the whole photograph is untouched"
    );
    // A missing layer falls back to the whole photograph.
    editor
        .apply_develop(&DevelopIntent::SetScope(Some("gone".into())), 4.0)
        .unwrap();
    assert_eq!(editor.selected, None);
    editor
        .apply_develop(&DevelopIntent::Adjust(AdjustmentField::Exposure, 9.0), 5.0)
        .unwrap();
    assert_eq!(
        editor.recipe.global.exposure, 8.0,
        "clamped to the recipe's range"
    );
    assert!(editor.can_undo(), "adjustments go through the undo journal");
}

#[test]
fn painting_a_stroke_makes_a_depth_repair_from_the_chosen_planes() {
    let mut editor = editor();
    editor
        .apply_develop(&DevelopIntent::SetRepairRange(115, 131), 1.0)
        .unwrap();
    let path: Vec<[f32; 2]> = (0..50).map(|i| [0.3 + i as f32 * 0.002, 0.6]).collect();
    editor
        .apply_develop(
            &DevelopIntent::PaintStroke {
                points: path,
                radius: [0.02, 0.03],
                feather: 0.6,
            },
            2.0,
        )
        .unwrap();
    let repair = editor.recipe.regions.last().unwrap();
    assert!(matches!(repair.shape, RegionShape::Stroke { .. }));
    assert_eq!(repair.name, "Depth repair 1");
    assert_eq!(repair.feather, 0.6);
    assert_eq!(
        repair.source_range,
        Some(strehl_edit::SourceRange {
            first: 115,
            last: 131
        })
    );
    assert_eq!(editor.selected.as_ref(), Some(&repair.id));
    // Re-ranging the selected repair moves its planes.
    editor
        .apply_develop(&DevelopIntent::SetRepairRange(140, 150), 3.0)
        .unwrap();
    assert_eq!(
        editor.recipe.regions.last().unwrap().source_range,
        Some(strehl_edit::SourceRange {
            first: 140,
            last: 150
        })
    );
    editor.recipe.validate().unwrap();
}

#[test]
fn finishing_intents_edit_the_recipe_and_view_intents_do_not() {
    let mut editor = editor();
    for intent in [
        DevelopIntent::AddHeal(auto_heal([0.5, 0.5], [0.01, 0.015])),
        DevelopIntent::SetBackdrop(Some(Backdrop {
            threshold: 0.012,
            softness: 1.0,
            key: BackdropKey::Dark,
            enabled: true,
            pedestal: 0.0,
        })),
        DevelopIntent::AddNote([0.2, 0.3]),
    ] {
        let revision = editor.revision;
        assert!(editor.apply_develop(&intent, 1.0).unwrap(), "{intent:?}");
        assert_ne!(editor.revision, revision, "{intent:?} changed nothing");
    }
    assert_eq!(editor.recipe.heals.len(), 1);
    let note = editor.recipe.regions.last().unwrap();
    assert_eq!(layers::region_kind(note), layers::LayerKind::Note);
    let revision = editor.revision;
    for intent in [
        DevelopIntent::SelectTool(DevelopTool::DepthBrush),
        DevelopIntent::SetCompare(Compare::Split),
        DevelopIntent::SetSurround(Surround::Grey),
        DevelopIntent::SetBrush {
            size_px: 60.0,
            feather: 0.3,
        },
    ] {
        assert!(editor.apply_develop(&intent, 2.0).unwrap());
    }
    assert_eq!(editor.revision, revision, "view choices are not edits");
    assert_eq!(editor.develop.tool, DevelopTool::DepthBrush);
    assert_eq!(editor.develop.compare, Compare::Split);
    assert!(!editor.before, "split shows the edit on one side");
    assert_eq!(editor.develop.brush_px, 60.0);
    // App-level intents are left to the app.
    assert!(
        !editor
            .apply_develop(&DevelopIntent::PickLook(1), 3.0)
            .unwrap()
    );
    assert!(
        !editor
            .apply_develop(&DevelopIntent::StartRepair, 3.0)
            .unwrap()
    );
}

#[test]
fn the_canvas_state_survives_a_new_photograph() {
    let mut editor = editor();
    editor
        .apply_develop(&DevelopIntent::SelectTool(DevelopTool::Crop), 1.0)
        .unwrap();
    editor.develop.repair_range = Some((1, 2));
    editor.develop.outbox.push(DevelopIntent::Export);
    editor.reset_document();
    assert_eq!(editor.develop.tool, DevelopTool::Crop);
    assert_eq!(
        editor.develop.repair_range, None,
        "planes belong to a stack"
    );
    assert!(editor.develop.outbox.is_empty());
}

#[test]
fn geometry_helpers_stay_inside_the_photograph() {
    assert_eq!(default_range(299), (120, 178));
    assert_eq!(default_range(1), (0, 0));
    for center in [[0.01, 0.5], [0.99, 0.5], [0.5, 0.99], [0.99, 0.99]] {
        let heal = auto_heal(center, [0.02, 0.03]);
        heal.validate().unwrap();
    }
}

#[test]
fn the_histogram_counts_luminance_and_names_the_clipping() {
    let mut rgb = vec![0u8; 300];
    rgb.extend(vec![128u8; 600]);
    rgb.extend(vec![255u8; 3]);
    let h = Histogram::from_rgb8(&rgb);
    assert_eq!(h.bins.iter().sum::<u32>(), 301);
    assert_eq!(h.bins[0], 100);
    assert!((h.shadows - 100.0 / 301.0).abs() < 1e-6);
    assert_eq!(h.caption(), "highlights 0.3 % at white");
    let dark = Histogram::from_rgb8(&[0, 0, 0, 200, 200, 200]);
    assert_eq!(dark.caption(), "shadows 50 % below 1 %");
}

pub(super) fn view<'a>(
    recipe: &'a DevelopmentRecipe,
    versions: &'a [VersionRow],
    palette: &'a StudioPalette,
) -> DevelopView<'a> {
    DevelopView {
        subject_outline: false,
        palette,
        recipe,
        scope: None,
        histogram: None,
        look: Some(0),
        look_amount: Some(0.6),
        look_busy: false,
        versions,
        render: "Render 3",
        repair: RepairView::default(),
        planes: Some(299),
        um_per_px: Some(2.0),
        image_size: [7032, 4688],
        hdr_photo: true,
        hdr_available: false,
        hdr_display: false,
        display: Vec::new(),
        ground_status: None,
        ground_robust: true,
        spot_status: None,
        relief_held: None,
        plate_held: None,
        key_areas_held: None,
        plate_note: None,
        plate: None,
    }
}

fn frame(
    ctx: &egui::Context,
    events: Vec<egui::Event>,
    show: impl FnOnce(&mut Ui),
) -> egui::FullOutput {
    let mut show = Some(show);
    ctx.run(
        egui::RawInput {
            screen_rect: Some(Rect::from_min_size(Pos2::ZERO, egui::vec2(348.0, 980.0))),
            events,
            ..Default::default()
        },
        |ctx| {
            egui::CentralPanel::default()
                .frame(egui::Frame::NONE)
                .show(ctx, |ui| {
                    if let Some(show) = show.take() {
                        show(ui);
                    }
                });
        },
    )
}

fn text_at(output: &egui::FullOutput, text: &str) -> Option<Pos2> {
    output.shapes.iter().find_map(|s| match &s.shape {
        egui::Shape::Text(t) if t.galley.text() == text => Some(t.pos + t.galley.size() * 0.5),
        _ => None,
    })
}

fn click(at: Pos2) -> Vec<egui::Event> {
    vec![
        egui::Event::PointerMoved(at),
        egui::Event::PointerButton {
            pos: at,
            button: egui::PointerButton::Primary,
            pressed: true,
            modifiers: Default::default(),
        },
        egui::Event::PointerButton {
            pos: at,
            button: egui::PointerButton::Primary,
            pressed: false,
            modifiers: Default::default(),
        },
    ]
}

#[test]
fn inspector_clicks_become_intents_and_pointer_motion_raises_none() {
    let ctx = egui::Context::default();
    let palette = StudioPalette::GRAPHITE;
    let mut recipe = DevelopmentRecipe::default();
    recipe.regions.push(region("glints"));
    let versions = vec![VersionRow {
        id: String::new(),
        name: "Edited now".into(),
        detail: "1 layer".into(),
        current: true,
    }];
    let rows = layers::layer_rows(&recipe, |_| false);
    let mut panel = DevelopPanel::default();
    let mut intents = Vec::new();
    let output = frame(&ctx, Vec::new(), |ui| {
        intents = inspector(ui, &mut panel, &view(&recipe, &versions, &palette), &rows)
    });
    assert!(intents.is_empty());
    for label in [
        "Natural",
        "Signature",
        "Whole photograph",
        "Glints",
        "Pick neutral",
        "Export…",
        "Save version",
    ] {
        assert!(text_at(&output, label).is_some(), "{label} not drawn");
    }
    // Pointer-only motion over the inspector raises nothing.
    for y in (100..900).step_by(37) {
        let mut moved = Vec::new();
        frame(
            &ctx,
            vec![egui::Event::PointerMoved(egui::pos2(170.0, y as f32))],
            |ui| moved = inspector(ui, &mut panel, &view(&recipe, &versions, &palette), &rows),
        );
        assert!(moved.is_empty(), "pointer motion at y={y} raised {moved:?}");
    }
    let signature = text_at(&output, "Signature").unwrap();
    frame(&ctx, click(signature), |ui| {
        intents = inspector(ui, &mut panel, &view(&recipe, &versions, &palette), &rows)
    });
    assert_eq!(intents, vec![DevelopIntent::PickLook(1)]);
    let scope = text_at(&output, "Glints").unwrap();
    frame(&ctx, click(scope), |ui| {
        intents = inspector(ui, &mut panel, &view(&recipe, &versions, &palette), &rows)
    });
    assert_eq!(
        intents,
        vec![DevelopIntent::SetScope(Some("glints".into()))]
    );
    let export = text_at(&output, "Export…").unwrap();
    frame(&ctx, click(export), |ui| {
        intents = inspector(ui, &mut panel, &view(&recipe, &versions, &palette), &rows)
    });
    assert_eq!(intents, vec![DevelopIntent::Export]);
}

fn strip(
    ctx: &egui::Context,
    events: Vec<egui::Event>,
    view: &DevelopView<'_>,
) -> (egui::FullOutput, Vec<DevelopIntent>) {
    let canvas = DevelopCanvas {
        tool: DevelopTool::Backdrop,
        ..Default::default()
    };
    let mut intents = Vec::new();
    let output = ctx.run(
        egui::RawInput {
            screen_rect: Some(Rect::from_min_size(Pos2::ZERO, egui::vec2(1800.0, 60.0))),
            events,
            ..Default::default()
        },
        |ctx| {
            egui::CentralPanel::default()
                .frame(egui::Frame::NONE)
                .show(ctx, |ui| {
                    ui.horizontal(|ui| intents = control_strip(ui, view, &canvas));
                });
        },
    );
    (output, intents)
}

#[test]
fn the_backdrop_strip_shows_the_measured_key_and_asks_a_worker_for_it() {
    let ctx = egui::Context::default();
    let palette = StudioPalette::GRAPHITE;
    let versions = Vec::new();
    let ground = Backdrop {
        threshold: 0.000476,
        softness: 1.0,
        key: BackdropKey::Ground,
        enabled: true,
        pedestal: 0.000472,
    };
    let recipe = DevelopmentRecipe {
        backdrop: Some(ground),
        ..Default::default()
    };
    let mut seen = view(&recipe, &versions, &palette);
    seen.ground_status = Some("measuring the ground…".into());
    let (output, intents) = strip(&ctx, Vec::new(), &seen);
    assert!(intents.is_empty());
    for label in [
        "Measured",
        "Dark ground",
        "0.048 % over the ground",
        "MEASURE AGAIN",
        "measuring the ground…",
    ] {
        assert!(text_at(&output, label).is_some(), "{label} not drawn");
    }
    let again = text_at(&output, "MEASURE AGAIN").unwrap();
    strip(&ctx, vec![egui::Event::PointerMoved(again)], &seen);
    let (_, intents) = strip(&ctx, click(again), &seen);
    assert_eq!(intents, vec![DevelopIntent::MeasureGround]);
    // The region rule is shown with the key and switches either way.
    let pockets = text_at(&output, crate::controls::GROUND_POCKETS_LABEL)
        .expect("the ground's region rule is drawn");
    strip(&ctx, vec![egui::Event::PointerMoved(pockets)], &seen);
    let (_, intents) = strip(&ctx, click(pockets), &seen);
    assert_eq!(intents, vec![DevelopIntent::SetGroundRobust(false)]);
    let mut first = view(&recipe, &versions, &palette);
    first.ground_robust = false;
    strip(&ctx, vec![egui::Event::PointerMoved(pockets)], &first);
    let (_, intents) = strip(&ctx, click(pockets), &first);
    assert_eq!(intents, vec![DevelopIntent::SetGroundRobust(true)]);
    // Back to a hand-set dark ground: no pedestal, the dark key's level.
    let dark = text_at(&output, "Dark ground").unwrap();
    strip(&ctx, vec![egui::Event::PointerMoved(dark)], &seen);
    let (_, intents) = strip(&ctx, click(dark), &seen);
    assert_eq!(
        intents,
        vec![DevelopIntent::SetBackdrop(Some(Backdrop {
            threshold: 0.012,
            key: BackdropKey::Dark,
            pedestal: 0.0,
            ..ground
        }))]
    );
    // With no backdrop, "Measured" asks for a measurement, never a guess.
    let plain = DevelopmentRecipe::default();
    let empty = view(&plain, &versions, &palette);
    let (output, _) = strip(&ctx, Vec::new(), &empty);
    assert!(text_at(&output, "MEASURE AGAIN").is_none());
    let measured = text_at(&output, "Measured").unwrap();
    strip(&ctx, vec![egui::Event::PointerMoved(measured)], &empty);
    let (_, intents) = strip(&ctx, click(measured), &empty);
    assert_eq!(intents, vec![DevelopIntent::MeasureGround]);
}

#[test]
fn the_tools_strip_and_keys_choose_tools() {
    let ctx = egui::Context::default();
    let palette = StudioPalette::GRAPHITE;
    let mut chosen = None;
    frame(&ctx, Vec::new(), |ui| {
        chosen = tools_strip(ui, &palette, DevelopTool::Move)
    });
    assert_eq!(chosen, None);
    // The fourth tool (after one separator) is the depth brush; icons are
    // centred on the strip, here the whole 348 px test panel.
    let at = egui::pos2(174.0, 8.0 + 3.0 * 34.0 + 13.0 + 16.0);
    frame(&ctx, click(at), |ui| {
        chosen = tools_strip(ui, &palette, DevelopTool::Move)
    });
    assert_eq!(chosen, Some(DevelopTool::DepthBrush));
    let mut keyed = None;
    let _ = ctx.run(
        egui::RawInput {
            events: vec![egui::Event::Key {
                key: egui::Key::B,
                physical_key: None,
                pressed: true,
                repeat: false,
                modifiers: Default::default(),
            }],
            ..Default::default()
        },
        |ctx| keyed = tool_shortcut(ctx),
    );
    assert_eq!(keyed, Some(DevelopTool::DepthBrush));
}

// ------------------------------------------------- clear to ground (spot-tool)

/// A 400 x 200 keyed photograph: a noisy ground at the pedestal, a subject
/// disc at (100, 100), dust dots at (300, 100) and (350, 150).
fn dusty_editor() -> EditorState {
    use std::sync::Arc;
    let (w, h) = (400u32, 200u32);
    let mut pixels = Vec::with_capacity((w * h * 3) as usize);
    for y in 0..h {
        for x in 0..w {
            let (fx, fy) = (x as f32 + 0.5, y as f32 + 0.5);
            let i = (y * w + x) as u64;
            let n = ((i.wrapping_mul(0x9e37_79b9_7f4a_7c15) >> 40) as f32) / (1u64 << 24) as f32;
            let mut v = 1e-4 * (1.0 + 0.3 * (n - 0.5));
            if (fx - 100.0).hypot(fy - 100.0) < 40.0 {
                v += 3e-3;
            }
            if [[300.5, 100.5], [350.5, 150.5]]
                .iter()
                .any(|d: &[f32; 2]| (fx - d[0]).hypot(fy - d[1]) < 1.2)
            {
                v += 4e-3;
            }
            pixels.extend([v; 3]);
        }
    }
    let image = Arc::new(strehl_edit::LinearImage {
        width: w,
        height: h,
        pixels,
        origin: strehl_edit::ImageOrigin::SceneLinear,
        baseline: None,
        baked_recipe: None,
    });
    let recipe = DevelopmentRecipe {
        backdrop: Some(Backdrop {
            threshold: 5e-5,
            softness: 1.0,
            key: BackdropKey::Ground,
            enabled: true,
            pedestal: 1e-4,
        }),
        ..Default::default()
    };
    let mut editor = EditorState::default();
    editor.path = Some("dusty.tiff".into());
    editor.loaded = Some(crate::edit_workspace::LoadedPhoto {
        coverage: None,
        preview: Arc::new(image.preview(64)),
        image,
        recipe: recipe.clone(),
        source: "dusty.tiff".into(),
        warnings: vec![],
        spots: Default::default(),
        relief: Default::default(),
        plate: Default::default(),
        key_areas: Default::default(),
    });
    editor.recipe = recipe;
    editor
}

fn ground_click(editor: &mut EditorState, x: f32, y: f32) {
    editor
        .apply_develop(
            &DevelopIntent::ClearGround {
                at: [x / 400.0, y / 200.0],
                reach_px: 4,
            },
            1.0,
        )
        .unwrap();
}

#[test]
fn clear_to_ground_clears_a_dot_refuses_the_subject_restores_and_undoes() {
    let mut editor = dusty_editor();
    let revision = editor.revision;
    editor
        .apply_develop(&DevelopIntent::SetHealMode(HealMode::Ground), 1.0)
        .unwrap();
    assert_eq!(editor.develop.heal_mode, HealMode::Ground);
    assert_eq!(editor.revision, revision, "the mode is not an edit");
    // The subject and bare ground: nothing changes, and the tool says why.
    ground_click(&mut editor, 100.0, 100.0);
    assert!(editor.recipe.ground_spots.is_empty());
    assert_eq!(
        editor.spot_status.as_deref(),
        Some("part of the subject (over 4 px): left as it is")
    );
    ground_click(&mut editor, 200.0, 40.0);
    assert!(editor.recipe.ground_spots.is_empty());
    assert_eq!(editor.spot_status.as_deref(), Some("nothing lit here"));
    assert_eq!(editor.revision, revision, "refused clicks change nothing");
    // Two dots, each one undo step.
    ground_click(&mut editor, 300.0, 100.0);
    ground_click(&mut editor, 351.0, 151.0);
    assert_eq!(editor.recipe.ground_spots.len(), 2);
    assert!(
        editor
            .spot_status
            .as_deref()
            .is_some_and(|s| s.starts_with("cleared ") && s.ends_with(" px")),
        "{:?}",
        editor.spot_status
    );
    editor.recipe.validate().unwrap();
    let both = editor.recipe.clone();
    // A click on a cleared dot restores it.
    ground_click(&mut editor, 300.0, 100.0);
    assert_eq!(editor.recipe.ground_spots.len(), 1);
    assert_eq!(editor.recipe.ground_spots[0], both.ground_spots[1]);
    assert_eq!(editor.spot_status.as_deref(), Some("restored"));
    // Undo and redo walk the same steps.
    assert!(editor.undo());
    assert_eq!(editor.recipe, both);
    assert!(editor.redo());
    assert_eq!(editor.recipe.ground_spots.len(), 1);
    assert!(editor.undo());
    // Restore all, then undo it.
    editor
        .apply_develop(&DevelopIntent::RestoreAllGround, 1.0)
        .unwrap();
    assert!(editor.recipe.ground_spots.is_empty());
    assert!(editor.undo());
    assert_eq!(editor.recipe, both);
    // The Layers tab lists them, hides them and removes them all.
    let rows = layers::layer_rows(&editor.recipe, |_| false);
    let row = rows
        .iter()
        .find(|r| r.id == layers::LayerId::GroundSpots)
        .expect("a ground spots row");
    assert_eq!(row.detail, "2 dust dots cleared to black");
    let hidden = layers::apply_layer_intent(
        &editor.recipe,
        &layers::LayerIntent::SetVisible(layers::LayerId::GroundSpots, false),
    )
    .unwrap()
    .unwrap();
    assert!(hidden.ground_spots.iter().all(|s| !s.enabled));
    let removed = layers::apply_layer_intent(
        &editor.recipe,
        &layers::LayerIntent::Remove(layers::LayerId::GroundSpots),
    )
    .unwrap()
    .unwrap();
    assert!(removed.ground_spots.is_empty());
    // Without the ground key a click clears nothing and says what is needed.
    editor
        .apply_develop(&DevelopIntent::SetBackdrop(None), 1.0)
        .unwrap();
    let before = editor.recipe.clone();
    ground_click(&mut editor, 250.0, 50.0);
    assert_eq!(editor.recipe, before);
    assert_eq!(
        editor.spot_status.as_deref(),
        Some("needs the measured ground key")
    );
}

/// The Backdrop tool's Key, Keep and Black for the selected region: with a
/// ground or a dark key alone, and not over a held file.
#[test]
fn the_backdrop_tool_offers_a_selected_regions_choice_beside_measure_again() {
    use strehl_edit::KeyChoice;
    let palette = StudioPalette::GRAPHITE;
    let canvas = DevelopCanvas {
        tool: DevelopTool::Backdrop,
        ..Default::default()
    };
    let mut recipe = DevelopmentRecipe::default();
    recipe.regions.push(region("skin"));
    let ctx = egui::Context::default();
    let show = |recipe: &DevelopmentRecipe, scope, held: Option<&str>, events| {
        let mut view = view(recipe, &[], &palette);
        view.scope = scope;
        view.key_areas_held = held.map(str::to_owned);
        let mut intents = Vec::new();
        let output = ctx.run(
            egui::RawInput {
                screen_rect: Some(Rect::from_min_size(Pos2::ZERO, egui::vec2(2400.0, 36.0))),
                events,
                ..Default::default()
            },
            |ctx| {
                egui::CentralPanel::default()
                    .frame(egui::Frame::NONE)
                    .show(ctx, |ui| {
                        ui.with_layout(egui::Layout::left_to_right(egui::Align::Center), |ui| {
                            intents = control_strip(ui, &view, &canvas);
                        });
                    });
            },
        );
        (output, intents)
    };
    for key in [BackdropKey::Ground, BackdropKey::Dark, BackdropKey::Light] {
        recipe.backdrop = Some(Backdrop {
            threshold: 0.002,
            softness: 1.0,
            key,
            enabled: true,
            pedestal: 0.0,
        });
        recipe.key_areas.clear();
        let (output, _) = show(&recipe, Some("skin"), None, vec![]);
        let at = text_at(&output, "Keep");
        assert_eq!(at.is_some(), key != BackdropKey::Light, "{key:?}");
        assert_eq!(text_at(&output, "Black").is_some(), at.is_some());
        let Some(at) = at else {
            assert!(text_at(&output, "Select a region to keep or black it").is_none());
            continue;
        };
        if key == BackdropKey::Ground {
            let again = text_at(&output, "MEASURE AGAIN").expect("beside it");
            assert!(again.x < at.x);
        }
        let (_, intents) = show(&recipe, Some("skin"), None, click(at));
        assert_eq!(
            intents,
            [DevelopIntent::SetKeyChoice(
                "skin".into(),
                Some(KeyChoice::Keep)
            )]
        );
        // Chosen already: no step; and what Keep costs is said.
        recipe.set_key_choice("skin", Some(KeyChoice::Keep));
        let (output, intents) = show(&recipe, Some("skin"), None, click(at));
        assert_eq!(intents, []);
        assert!(text_at(&output, "ground inside is not black").is_some());
        let (output, _) = show(&recipe, None, None, vec![]);
        assert!(text_at(&output, "Keep").is_none());
        assert!(text_at(&output, "Select a region to keep or black it").is_some());
        let (output, _) = show(&recipe, Some("skin"), Some("held"), vec![]);
        assert!(text_at(&output, "Keep").is_none());
        assert!(text_at(&output, "Areas are off here").is_some());
    }
}

#[test]
fn the_heal_tool_in_clear_to_ground_mode_raises_a_click_with_its_reach_and_rules_the_spots() {
    let editor = dusty_editor();
    let palette = StudioPalette::GRAPHITE;
    let mut recipe = editor.recipe.clone();
    let image_rect = Rect::from_min_size(egui::pos2(0.0, 0.0), egui::vec2(200.0, 100.0));
    let mut canvas = DevelopCanvas {
        tool: DevelopTool::Heal,
        heal_mode: HealMode::Ground,
        ..Default::default()
    };
    let ctx = egui::Context::default();
    let show = |ctx: &egui::Context, canvas: &mut DevelopCanvas, recipe: &DevelopmentRecipe| {
        frame(ctx, Vec::new(), |ui| {
            canvas.overlay(
                ui,
                image_rect,
                image_rect,
                &CanvasView {
                    palette: &palette,
                    recipe,
                    image_size: [400, 200],
                    um_per_px: None,
                    before: None,
                    before_paint: None,
                    clipping: None,
                    paint: None,
                    surround: Color32::BLACK,
                },
            )
        })
    };
    let plain = show(&ctx, &mut canvas, &recipe);
    // The photograph is shown at half size: 6 points reach 12 pixels.
    frame(&ctx, click(egui::pos2(150.0, 50.0)), |ui| {
        canvas.overlay(
            ui,
            image_rect,
            image_rect,
            &CanvasView {
                palette: &palette,
                recipe: &recipe,
                image_size: [400, 200],
                um_per_px: None,
                before: None,
                before_paint: None,
                clipping: None,
                paint: None,
                surround: Color32::BLACK,
            },
        )
    });
    assert_eq!(
        canvas.take_intents(),
        vec![DevelopIntent::ClearGround {
            at: [0.75, 0.5],
            reach_px: 12,
        }]
    );
    // Each cleared dot is ruled in a square, one per spot.
    let mut cleared = editor;
    ground_click(&mut cleared, 300.0, 100.0);
    recipe = cleared.recipe.clone();
    let output = show(&ctx, &mut canvas, &recipe);
    let squares = |output: &egui::FullOutput| {
        output
            .shapes
            .iter()
            .filter(|s| matches!(s.shape, egui::Shape::Rect(_)))
            .count()
    };
    assert_eq!(squares(&output), squares(&plain) + 1);
}

#[test]
fn with_an_unread_dots_file_a_click_clears_nothing_and_says_why() {
    let mut editor = dusty_editor();
    editor.spots_held = Some(crate::edit_workspace::UNREAD_SPOTS_STATUS.into());
    let before = editor.recipe.clone();
    let revision = editor.revision;
    ground_click(&mut editor, 300.0, 100.0);
    editor
        .apply_develop(&DevelopIntent::RestoreAllGround, 1.0)
        .unwrap();
    assert_eq!(editor.recipe, before);
    assert_eq!(editor.revision, revision);
    assert_eq!(
        editor.spot_status.as_deref(),
        Some(crate::edit_workspace::UNREAD_SPOTS_STATUS)
    );
}
