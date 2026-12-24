use super::*;
use crate::develop_station::{DevelopCanvas, DevelopTool};
use crate::edit_workspace::{EditorState, LoadedPhoto};
use std::sync::atomic::AtomicBool;
use strehl_edit::{DevelopmentRecipe, LinearImage};

const PHOTO: [u32; 2] = [3000, 2000];

/// A long body lying tilted, 60 degrees clockwise from up.
fn beetle() -> SubjectOutline {
    let (sin, cos) = 60f64.to_radians().sin_cos();
    let points: Vec<[f32; 2]> = (0..180)
        .map(|i| {
            let (s, c) = f64::from(i * 2).to_radians().sin_cos();
            let (x, y) = (c * 250.0, s * 600.0);
            [
                ((1500.0 + cos * x - sin * y) / 3000.0) as f32,
                ((1000.0 + sin * x + cos * y) / 2000.0) as f32,
            ]
        })
        .collect();
    strehl_edit::outline_from_polygon(&points, PHOTO, &AtomicBool::new(false)).unwrap()
}

fn tool() -> PlateTool {
    PlateTool {
        outline: OutlineState::Ready(Arc::new(beetle())),
        ..Default::default()
    }
}

fn size(plate: &Plate) -> [u32; 2] {
    plate.output_size(PHOTO[0], PHOTO[1])
}

#[test]
fn quarter_turns_keep_every_pixel_and_four_come_home() {
    let mut tool = tool();
    let start = Plate::from_view(PHOTO, [1400.0, 900.0], [600.0, 900.0], 12.0);
    let mut frame = Some(start);
    for i in 1..=4 {
        frame = tool
            .act(PlateAction::Quarter(1), frame, PHOTO, false)
            .unwrap();
        let now = frame.unwrap();
        assert_eq!(size(&now), if i % 2 == 1 { [900, 600] } else { [600, 900] });
        assert_eq!([now.min, now.max], [start.min, start.max]);
    }
    assert_eq!(frame, Some(start));
    let half = tool.act(PlateAction::Quarter(2), None, PHOTO, false);
    assert_eq!(half.unwrap().unwrap().picture_turn_deg().abs(), 180.0);
}

#[test]
fn the_frame_keeps_its_size_while_the_photograph_turns() {
    let mut tool = PlateTool::default();
    let start = Plate::from_view(PHOTO, [1500.0, 1000.0], [2000.0, 1500.0], 0.0);
    let turn = |deg, done| PlateAction::Turn { deg, done };
    // While the control is dragged only the draft follows.
    assert_eq!(tool.act(turn(20.0, false), Some(start), PHOTO, true), None);
    assert_eq!(tool.draft.unwrap().picture_turn_deg(), 20.0);
    let keyed = tool
        .act(turn(100.0, true), Some(start), PHOTO, true)
        .unwrap()
        .unwrap();
    assert_eq!(tool.draft, None);
    assert_eq!(size(&keyed), [2000, 1500]);
    assert!((keyed.picture_turn_deg() - 100.0).abs() < 1e-4);
    assert!(!keyed.inside(PHOTO[0], PHOTO[1]));
    // Without a key a frame inside the photograph stays inside it.
    let plain = tool
        .act(turn(20.0, true), Some(start), PHOTO, false)
        .unwrap()
        .unwrap();
    assert!(plain.inside(PHOTO[0], PHOTO[1]));
    let [w, h] = size(&plain).map(f64::from);
    assert!((w / h - 4.0 / 3.0).abs() < 0.002, "{w} x {h}");
    // One that already passes the edge keeps its size, keyed or not.
    let wide = Plate::from_view(PHOTO, [1500.0, 1000.0], [3000.0, 2400.0], 0.0);
    let kept = tool
        .act(turn(5.0, true), Some(wide), PHOTO, false)
        .unwrap()
        .unwrap();
    assert_eq!(size(&kept), [3000, 2400]);
}

#[test]
fn one_choice_turns_the_head_up_and_places_the_frame() {
    let mut tool = tool();
    let outline = beetle();
    assert!(
        (outline.axis_deg - 60.0).abs() < 0.5,
        "{}",
        outline.axis_deg
    );
    let mut turns = Vec::new();
    for other in [false, true] {
        let plate = tool
            .act(PlateAction::HeadUp { other }, None, PHOTO, true)
            .unwrap()
            .unwrap();
        let [w, h] = size(&plate).map(f64::from);
        assert_eq!(w * 3.0, h * 2.0, "2:3 exactly");
        let (centre, bounds) = outline.bounds(&plate);
        let fill = (bounds[0] / w).max(bounds[1] / h);
        assert!((fill - 0.84).abs() < 0.002, "{fill}");
        let at = plate.centre_px(PHOTO[0], PHOTO[1]);
        assert!((at[0] - centre[0]).abs() < 0.01 && (at[1] - centre[1]).abs() < 0.01);
        assert_eq!(tool.head(&plate), Some(other));
        turns.push(plate.picture_turn_deg());
    }
    assert!(
        ((turns[0] - turns[1]).abs() - 180.0).abs() < 1e-3,
        "{turns:?}"
    );
    // Nothing is suggested with the switch off, and nothing is stopped.
    tool.act(PlateAction::Suggestions(false), None, PHOTO, true);
    assert_eq!(
        tool.act(PlateAction::HeadUp { other: false }, None, PHOTO, true),
        None
    );
    assert!(
        tool.act(PlateAction::Quarter(1), None, PHOTO, true)
            .is_some()
    );
}

#[test]
fn a_placed_frame_follows_the_margin_the_shape_and_the_turn() {
    let mut tool = tool();
    let outline = beetle();
    let placed = tool
        .act(PlateAction::HeadUp { other: false }, None, PHOTO, true)
        .unwrap();
    let fill = |plate: Option<Plate>| {
        let plate = plate.unwrap();
        let [w, h] = size(&plate).map(f64::from);
        let bounds = outline.bounds(&plate).1;
        (bounds[0] / w).max(bounds[1] / h)
    };
    let shaped = tool
        .act(PlateAction::Aspect(AspectLock::Square), placed, PHOTO, true)
        .unwrap();
    assert_eq!(size(&shaped.unwrap())[0], size(&shaped.unwrap())[1]);
    assert!((fill(shaped) - 0.84).abs() < 0.002);
    let turned = tool
        .act(
            PlateAction::Turn {
                deg: 20.0,
                done: true,
            },
            placed,
            PHOTO,
            true,
        )
        .unwrap();
    assert!((fill(turned) - 0.84).abs() < 0.002, "{}", fill(turned));
    // An undo brings the old shape back: the tool goes on in it.
    assert_eq!(tool.lock(placed.as_ref(), PHOTO), AspectLock::TwoThree);
    // A frame moved by hand is not pulled back by a turn.
    let by_hand = tool
        .act(
            PlateAction::Centre {
                axis: 0,
                px: 1300.0,
                done: true,
            },
            placed,
            PHOTO,
            true,
        )
        .unwrap();
    let after = tool
        .act(
            PlateAction::Turn {
                deg: 20.0,
                done: true,
            },
            by_hand,
            PHOTO,
            true,
        )
        .unwrap()
        .unwrap();
    assert!((after.centre_px(PHOTO[0], PHOTO[1])[0] - 1300.0).abs() < 1e-3);
    // The margin places it on the outline again, and is kept.
    let filled = tool
        .act(
            PlateAction::Fill {
                share: 0.7,
                done: true,
            },
            by_hand,
            PHOTO,
            true,
        )
        .unwrap();
    assert!((fill(filled) - 0.7).abs() < 0.002);
    assert_eq!(tool.settings.fill, 0.7);
    tool.reset_document();
    assert_eq!(tool.settings.fill, 0.7, "offered for the next photograph");
    assert_eq!(tool.outline, OutlineState::Unknown);
}

#[test]
fn a_new_shape_stays_inside_and_typed_sides_keep_the_lock() {
    let mut tool = PlateTool::default();
    let act = |tool: &mut PlateTool, action, frame| {
        tool.act(action, frame, PHOTO, false).unwrap().unwrap()
    };
    let square = act(&mut tool, PlateAction::Aspect(AspectLock::Square), None);
    assert_eq!(size(&square), [2000, 2000]);
    let upright = act(
        &mut tool,
        PlateAction::Aspect(AspectLock::FourFive),
        Some(square),
    );
    assert_eq!(size(&upright), [1600, 2000]);
    let wide = act(&mut tool, PlateAction::Wide(true), Some(upright));
    assert_eq!(size(&wide), [2000, 1600]);
    let side = |axis, px| PlateAction::Side {
        axis,
        px,
        done: true,
    };
    assert_eq!(
        size(&act(&mut tool, side(0, 1000.0), Some(wide))),
        [1000, 800]
    );
    assert_eq!(
        size(&act(&mut tool, side(1, 1000.0), Some(wide))),
        [1250, 1000]
    );
    // Free: one side alone. Choosing it changes no frame.
    assert_eq!(
        tool.act(
            PlateAction::Aspect(AspectLock::Free),
            Some(wide),
            PHOTO,
            false
        ),
        None
    );
    assert_eq!(
        size(&act(&mut tool, side(1, 1001.0), Some(wide))),
        [2000, 1001]
    );
    // No typed number passes the limit.
    let huge = act(&mut tool, side(0, 90_000.0), Some(wide));
    huge.check(PHOTO[0], PHOTO[1]).unwrap();
}

#[test]
fn the_lock_shown_is_the_one_the_frame_has() {
    let tool = PlateTool::default();
    assert_eq!(tool.lock(None, PHOTO), AspectLock::TwoThree);
    let odd = Plate::from_view(PHOTO, [1500.0, 1000.0], [900.0, 1000.0], 0.0);
    assert_eq!(tool.lock(Some(&odd), PHOTO), AspectLock::Free);
    let two_three = Plate::from_view(PHOTO, [1500.0, 1000.0], [900.0, 600.0], 0.0);
    assert_eq!(tool.lock(Some(&two_three), PHOTO), AspectLock::TwoThree);
    assert_eq!(AspectLock::Photo.ratio([9504, 6336], false), Some([2, 3]));
}

#[test]
fn a_dragged_side_leaves_the_other_side_where_it_was() {
    let start = Plate::from_view(PHOTO, [1500.0, 1000.0], [900.0, 1350.0], 30.0);
    let corner = |plate: &Plate, i: usize| plate.corners_px(PHOTO[0], PHOTO[1])[i];
    let close = |a: [f64; 2], b: [f64; 2]| (a[0] - b[0]).hypot(a[1] - b[1]) < 1e-3;
    let free = resized(&start, (1, 1), [100.0, 50.0], false, None, PHOTO);
    assert_eq!(size(&free), [1000, 1400]);
    assert!(close(corner(&free, 0), corner(&start, 0)));
    let locked = resized(&start, (-1, 0), [-100.0, 0.0], false, Some([2, 3]), PHOTO);
    assert_eq!(size(&locked), [1000, 1500]);
    let middle = |plate: &Plate| {
        let (a, b) = (corner(plate, 1), corner(plate, 2));
        [(a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5]
    };
    assert!(close(middle(&locked), middle(&start)));
    let both = resized(&start, (1, 0), [50.0, 0.0], true, None, PHOTO);
    assert_eq!(size(&both), [1000, 1350]);
    assert!(close(
        both.centre_px(PHOTO[0], PHOTO[1]),
        start.centre_px(PHOTO[0], PHOTO[1])
    ));
}

#[test]
fn a_turned_view_reads_back_the_point_it_shows() {
    let canvas = Rect::from_min_size(egui::pos2(40.0, 30.0), egui::vec2(900.0, 700.0));
    for deg in [0.0, 28.3, 90.0, 180.0, -61.7] {
        let plate = Plate::from_view(PHOTO, [1200.0, 900.0], [800.0, 1200.0], deg);
        let place = FrameView::fit(canvas, &plate, PHOTO, true, 26.0);
        let turned = place.turned(canvas, &plate, PHOTO);
        for p in [[0.0, 0.0], [3000.0, 0.0], [712.0, 1500.0]] {
            let at = place.screen(canvas, &plate, p);
            let uv = turned.uv(at);
            assert!((f64::from(uv.x) * 3000.0 - p[0]).abs() < 0.05, "{deg}");
            assert!((f64::from(uv.y) * 2000.0 - p[1]).abs() < 0.05, "{deg}");
            assert!(turned.at(uv).distance(at) < 0.01);
            assert!(canvas.contains(at), "{deg}: the whole photograph is shown");
        }
        // The frame itself is upright.
        let frame = frame_rect(&place, canvas, &plate, PHOTO);
        let corners = plate.corners_px(PHOTO[0], PHOTO[1]);
        assert!(
            place
                .screen(canvas, &plate, corners[0])
                .distance(frame.left_top())
                < 0.05
        );
        assert!(
            place
                .screen(canvas, &plate, corners[2])
                .distance(frame.right_bottom())
                < 0.05
        );
        assert_eq!(turned.square(), deg % 90.0 == 0.0);
    }
}

#[test]
fn settings_survive_a_later_builds_words() {
    let kept = PlateSettings {
        fill: 0.9,
        aspect: AspectLock::Photo,
        suggestions: false,
    };
    let text = serde_json::to_string(&kept).unwrap();
    assert_eq!(serde_json::from_str::<PlateSettings>(&text).unwrap(), kept);
    let later: PlateSettings =
        serde_json::from_str(r#"{"fill":7.0,"aspect":"16:9","more":1}"#).unwrap();
    assert_eq!(later.aspect, AspectLock::Free);
    assert_eq!(later.sanitized().fill, 1.0);
}

fn editor() -> EditorState {
    let image = Arc::new(LinearImage {
        width: 300,
        height: 200,
        pixels: vec![0.2; 300 * 200 * 3],
        origin: strehl_edit::ImageOrigin::SceneLinear,
        baseline: None,
        baked_recipe: None,
    });
    let mut editor = EditorState::default();
    editor.path = Some("plate.tiff".into());
    editor.loaded = Some(LoadedPhoto {
        coverage: None,
        preview: Arc::new(image.preview(64)),
        image,
        recipe: Default::default(),
        source: "plate.tiff".into(),
        warnings: vec![],
        spots: Default::default(),
        relief: Default::default(),
        plate: Default::default(),
        key_areas: Default::default(),
    });
    editor
}

#[test]
fn a_frame_is_one_undo_step_and_a_plate_only_where_a_crop_cannot_hold_it() {
    let mut editor = editor();
    let photo = [300, 200];
    let inside = Plate::from_view(photo, [150.0, 100.0], [120.0, 90.0], 3.0);
    let set = |plate| DevelopIntent::Plate(PlateAction::Set(plate));
    assert!(editor.apply_develop(&set(inside), 1.0).unwrap());
    assert!(editor.recipe.crop.is_some() && editor.recipe.plate.is_none());
    let turned = Plate { turns: 1, ..inside };
    editor.apply_develop(&set(turned), 2.0).unwrap();
    assert!(editor.recipe.crop.is_none() && editor.recipe.plate == Some(turned));
    assert!(editor.undo());
    assert!(editor.recipe.crop.is_some() && editor.recipe.plate.is_none());
    assert!(editor.redo());
    // The same frame again is no edit.
    let revision = editor.revision;
    editor.apply_develop(&set(turned), 3.0).unwrap();
    assert_eq!(editor.revision, revision);
    // A crop an older build put beside the plate comes back with Reset.
    let crop = strehl_edit::Crop {
        min: [0.1, 0.1],
        max: [0.5, 0.5],
        angle_deg: 0.0,
    };
    editor.recipe.crop = Some(crop);
    editor
        .apply_develop(&DevelopIntent::Plate(PlateAction::Reset), 4.0)
        .unwrap();
    assert_eq!(
        (editor.recipe.crop, editor.recipe.plate),
        (Some(crop), None)
    );
    editor
        .apply_develop(&DevelopIntent::Plate(PlateAction::Reset), 5.0)
        .unwrap();
    assert_eq!(editor.recipe.frame(), None);
    // A held file: a crop still works, a plate is refused in words.
    editor.plate_held = Some("kept as it was".into());
    editor.apply_develop(&set(inside), 6.0).unwrap();
    let refused = editor.apply_develop(&set(turned), 7.0).unwrap_err();
    assert!(refused.to_string().contains("kept as it was"));
    assert!(editor.recipe.crop.is_some());
}

/// The canvas alone, driven by pointer events.
struct Stage {
    ctx: egui::Context,
    canvas: DevelopCanvas,
    recipe: DevelopmentRecipe,
    time: f64,
}

const AREA: Rect = Rect {
    min: Pos2::ZERO,
    max: Pos2 { x: 960.0, y: 640.0 },
};

impl Stage {
    fn new(recipe: DevelopmentRecipe) -> Self {
        let mut canvas = DevelopCanvas {
            tool: DevelopTool::Crop,
            ..Default::default()
        };
        canvas.plate.canvas = Some(AREA);
        Self {
            ctx: egui::Context::default(),
            canvas,
            recipe,
            time: 1.0,
        }
    }
    fn frame(&mut self, events: Vec<egui::Event>) {
        self.time += 0.016;
        let palette = StudioPalette::default();
        let (canvas, recipe) = (&mut self.canvas, &self.recipe);
        let _ = self.ctx.run(
            egui::RawInput {
                screen_rect: Some(AREA),
                time: Some(self.time),
                events,
                ..Default::default()
            },
            |ctx| {
                egui::CentralPanel::default()
                    .frame(egui::Frame::NONE)
                    .show(ctx, |ui| {
                        let view = CanvasView {
                            palette: &palette,
                            recipe,
                            image_size: PHOTO,
                            um_per_px: None,
                            before: None,
                            before_paint: None,
                            clipping: None,
                            paint: None,
                            surround: Color32::BLACK,
                        };
                        canvas.overlay(ui, AREA, AREA, &view);
                    });
            },
        );
    }
    fn button(at: Pos2, pressed: bool) -> egui::Event {
        egui::Event::PointerButton {
            pos: at,
            button: egui::PointerButton::Primary,
            pressed,
            modifiers: Default::default(),
        }
    }
    /// The frame on screen now.
    fn shown(&self) -> Rect {
        let plate = self
            .canvas
            .plate
            .draft
            .or(self.recipe.frame())
            .unwrap_or_else(Plate::whole);
        frame_rect(&self.canvas.plate.view.place.unwrap(), AREA, &plate, PHOTO)
    }
    /// Press, move in steps, and release; the intents of each frame.
    fn drag(&mut self, from: Pos2, to: Pos2) -> Vec<DevelopIntent> {
        self.frame(vec![egui::Event::PointerMoved(from)]);
        self.frame(vec![Self::button(from, true)]);
        for i in 1..=8 {
            self.frame(vec![egui::Event::PointerMoved(
                from.lerp(to, i as f32 / 8.0),
            )]);
            assert!(
                self.canvas.outbox.is_empty(),
                "nothing reaches the recipe while dragging"
            );
        }
        self.frame(vec![Self::button(to, false)]);
        self.canvas.take_intents()
    }
}

fn set_of(intents: &[DevelopIntent]) -> Plate {
    let [DevelopIntent::Plate(PlateAction::Set(plate))] = intents else {
        panic!("one finished frame, not {intents:?}");
    };
    *plate
}

#[test]
fn drags_on_the_photograph_set_the_frame_once_on_release() {
    let mut stage = Stage::new(DevelopmentRecipe::default());
    stage.frame(vec![]);
    let whole = stage.shown();
    // The top edge, past the photograph: the lock keeps 3:2.
    let edge = whole.center_top();
    let plate = set_of(&stage.drag(edge, edge - egui::vec2(0.0, 40.0)));
    let [w, h] = size(&plate).map(f64::from);
    assert!(h > 2000.0 && (w / h - 1.5).abs() < 1e-3, "{w} x {h}");
    assert!(!plate.inside(PHOTO[0], PHOTO[1]));
    let bottom = plate.corners_px(PHOTO[0], PHOTO[1])[2][1];
    assert!(
        (bottom - 2000.0).abs() < 1.0,
        "the other side stayed: {bottom}"
    );

    // Outside the frame: the photograph turns and the frame does not.
    let start = Plate::from_view(PHOTO, [1500.0, 1000.0], [600.0, 900.0], 0.0);
    let mut stage = Stage::new(DevelopmentRecipe {
        crop: start.to_crop(PHOTO[0], PHOTO[1]),
        backdrop: Some(strehl_edit::Backdrop {
            threshold: 0.012,
            softness: 1.0,
            key: strehl_edit::BackdropKey::Dark,
            enabled: true,
            pedestal: 0.0,
        }),
        ..Default::default()
    });
    stage.frame(vec![]);
    let before = stage.shown();
    let from = before.center() + egui::vec2(0.0, -260.0);
    let to = before.center() + egui::vec2(260.0, 0.0);
    stage.frame(vec![egui::Event::PointerMoved(from)]);
    stage.frame(vec![Stage::button(from, true)]);
    stage.frame(vec![egui::Event::PointerMoved(from.lerp(to, 0.5))]);
    let during = stage.shown();
    assert!(during.center().distance(before.center()) < 0.01);
    assert!((during.size() - before.size()).length() < 0.01);
    stage.frame(vec![egui::Event::PointerMoved(to)]);
    stage.frame(vec![Stage::button(to, false)]);
    let turned = set_of(&stage.canvas.take_intents());
    assert!(
        (turned.picture_turn_deg() - 90.0).abs() < 0.11,
        "{turned:?}"
    );
    assert_eq!(size(&turned), [600, 900]);

    // Inside: the frame moves over the photograph.
    stage.canvas.plate.draft = None;
    stage.frame(vec![]);
    let at = stage.shown().center();
    let moved = set_of(&stage.drag(at, at + egui::vec2(60.0, 0.0)));
    let centre = moved.centre_px(PHOTO[0], PHOTO[1]);
    assert!(
        centre[0] > 1600.0 && (centre[1] - 1000.0).abs() < 1.0,
        "{centre:?}"
    );
    assert_eq!(size(&moved), [600, 900]);
}

#[test]
fn escape_drops_a_drag_and_the_wheel_only_looks_closer() {
    let mut stage = Stage::new(DevelopmentRecipe::default());
    stage.frame(vec![]);
    let edge = stage.shown().left_center();
    stage.frame(vec![egui::Event::PointerMoved(edge)]);
    stage.frame(vec![Stage::button(edge, true)]);
    stage.frame(vec![egui::Event::PointerMoved(
        edge + egui::vec2(80.0, 0.0),
    )]);
    assert!(stage.canvas.plate.draft.is_some());
    stage.frame(vec![egui::Event::Key {
        key: egui::Key::Escape,
        physical_key: None,
        pressed: true,
        repeat: false,
        modifiers: Default::default(),
    }]);
    assert_eq!(stage.canvas.plate.draft, None);
    stage.frame(vec![Stage::button(edge + egui::vec2(80.0, 0.0), false)]);
    assert!(stage.canvas.outbox.is_empty());
    let before = stage.shown().width();
    let at = AREA.center();
    stage.frame(vec![
        egui::Event::PointerMoved(at),
        egui::Event::MouseWheel {
            unit: egui::MouseWheelUnit::Point,
            delta: egui::vec2(0.0, 120.0),
            modifiers: Default::default(),
        },
    ]);
    stage.frame(vec![]);
    assert!(stage.shown().width() > before * 1.3);
    assert!(stage.canvas.outbox.is_empty());
    let demand = stage.canvas.plate.take_demand().unwrap();
    assert!(demand.0.width() > demand.1.width(), "closer than the whole");
    assert_eq!(stage.canvas.plate.take_demand(), None, "asked for once");
}

#[test]
fn a_click_on_the_heads_end_is_the_one_action() {
    let mut stage = Stage::new(DevelopmentRecipe::default());
    let outline = beetle();
    stage.canvas.plate.outline = OutlineState::Ready(Arc::new(outline.clone()));
    stage.frame(vec![]);
    let place = stage.canvas.plate.view.place.unwrap();
    let whole = Plate::whole();
    let ends = outline.ends.map(|p| place.screen(AREA, &whole, p));
    let at = ends[1] - (ends[0] - ends[1]).normalized() * 14.0;
    stage.frame(vec![egui::Event::PointerMoved(at)]);
    stage.frame(vec![Stage::button(at, true)]);
    stage.frame(vec![Stage::button(at, false)]);
    assert_eq!(
        stage.canvas.take_intents(),
        [DevelopIntent::Plate(PlateAction::HeadUp { other: true })]
    );
}

/// One frame of a panel at this width: its words and its shapes.
fn painted(
    ctx: &egui::Context,
    size: Vec2,
    events: Vec<egui::Event>,
    mut show: impl FnMut(&mut Ui),
) -> egui::FullOutput {
    ctx.run(
        egui::RawInput {
            screen_rect: Some(Rect::from_min_size(Pos2::ZERO, size)),
            events,
            ..Default::default()
        },
        |ctx| {
            egui::CentralPanel::default()
                .frame(egui::Frame::NONE)
                .show(ctx, |ui| show(ui));
        },
    )
}

fn words(output: &egui::FullOutput) -> Vec<(String, Rect)> {
    output
        .shapes
        .iter()
        .filter_map(|s| match &s.shape {
            egui::Shape::Text(t) => Some((
                t.galley.text().to_owned(),
                Rect::from_min_size(t.pos, t.galley.size()),
            )),
            _ => None,
        })
        .collect()
}

#[test]
fn the_straighten_slider_goes_the_way_the_picture_turns() {
    let palette = StudioPalette::GRAPHITE;
    let ctx = egui::Context::default();
    let run = |deg: f64, events: Vec<egui::Event>| {
        let recipe = DevelopmentRecipe {
            crop: Plate::from_view(PHOTO, [1500.0, 1000.0], [900.0, 600.0], deg)
                .to_crop(PHOTO[0], PHOTO[1]),
            ..Default::default()
        };
        let mut view = crate::develop_station::tests::view(&recipe, &[], &palette);
        view.image_size = PHOTO;
        let tool = PlateTool::default();
        let mut intents = Vec::new();
        let output = painted(&ctx, egui::vec2(1400.0, 60.0), events, |ui| {
            ui.horizontal(|ui| strip(ui, &view, &tool, &mut intents));
        });
        // The slider's mark: two points wide, thirteen tall.
        let mark = output
            .shapes
            .iter()
            .find_map(|s| match &s.shape {
                egui::Shape::Rect(r)
                    if (r.rect.width() - 2.0).abs() < 0.1
                        && (r.rect.height() - 13.0).abs() < 0.1 =>
                {
                    Some(r.rect.center())
                }
                _ => None,
            })
            .expect("the slider's mark");
        (mark, intents)
    };
    let (middle, _) = run(0.0, vec![]);
    let (right, _) = run(20.0, vec![]);
    let (left, _) = run(-20.0, vec![]);
    assert!(
        right.x > middle.x + 20.0 && left.x < middle.x - 20.0,
        "clockwise lies to the right: {left:?} {middle:?} {right:?}"
    );
    // A click where 20 degrees lies asks for 20 degrees.
    let press = |pressed| Stage::button(right, pressed);
    let (_, intents) = run(
        0.0,
        vec![egui::Event::PointerMoved(right), press(true), press(false)],
    );
    let [DevelopIntent::Plate(PlateAction::Turn { deg, done: true })] = intents[..] else {
        panic!("{intents:?}");
    };
    assert!((deg - 20.0).abs() < 0.7, "{deg}");
}

/// The tool's panel for an outline: its words, top to bottom.
fn panel(outline: SubjectOutline) -> Vec<(String, Rect)> {
    let palette = StudioPalette::GRAPHITE;
    let recipe = DevelopmentRecipe::default();
    let mut view = crate::develop_station::tests::view(&recipe, &[], &palette);
    view.image_size = outline.photo;
    let tool = PlateTool {
        outline: OutlineState::Ready(Arc::new(outline)),
        ..Default::default()
    };
    let output = painted(
        &egui::Context::default(),
        egui::vec2(320.0, 700.0),
        vec![],
        |ui| section(ui, &view, &tool, &mut Vec::new()),
    );
    words(&output)
}

fn doubts(shown: &[(String, Rect)]) -> Vec<&(String, Rect)> {
    shown
        .iter()
        .filter(|(text, _)| text.starts_with("Do not trust"))
        .collect()
}

const MASTER: [u32; 2] = [9504, 6336];

fn polygon(points: &[[f64; 2]]) -> SubjectOutline {
    let points: Vec<[f32; 2]> = points
        .iter()
        .map(|p| std::array::from_fn(|i| (p[i] / f64::from(MASTER[i])) as f32))
        .collect();
    strehl_edit::outline_from_polygon(&points, MASTER, &AtomicBool::new(false)).unwrap()
}

/// The jewel beetle of the review: the key took ground for subject. Its hull
/// as measured, every corner on the photograph's edge.
#[test]
fn an_outline_on_the_photographs_edge_is_doubted_before_the_head_is_asked_for() {
    let outline = polygon(&[
        [2.0, 534.0],
        [34.0, 2.0],
        [6814.0, 2.0],
        [9502.0, 1814.0],
        [9502.0, 4690.0],
        [6734.0, 6334.0],
        [834.0, 6334.0],
        [2.0, 6146.0],
    ]);
    assert!(outline.share > 0.5 && outline.elongation > 1.15);
    let shown = panel(outline.clone());
    let [(text, at)] = doubts(&shown)[..] else {
        panic!("one line of doubt: {shown:?}");
    };
    assert!(text.contains("reaches the photograph's edge"), "{text}");
    let head = shown.iter().find(|(text, _)| text == "Head").unwrap().1;
    assert!(at.bottom() <= head.top(), "said before the choice");
    assert!(at.right() <= 320.0, "it wraps in the panel: {at:?}");
    // Nothing is taken away: the end can still be chosen, the rest still set.
    let mut tool = PlateTool {
        outline: OutlineState::Ready(Arc::new(outline)),
        ..Default::default()
    };
    for action in [
        PlateAction::HeadUp { other: false },
        PlateAction::Quarter(1),
        PlateAction::Turn {
            deg: 30.0,
            done: true,
        },
    ] {
        assert!(tool.act(action, None, MASTER, true).is_some());
    }
}

/// The dragonfly's wings of the review: two bright bands in 0.36 % of the
/// picture.
#[test]
fn a_tiny_outline_is_doubted() {
    let outline = polygon(&[
        [5700.0, 2720.0],
        [8180.0, 1050.0],
        [8224.0, 1108.0],
        [5744.0, 2778.0],
    ]);
    assert!(outline.share < 0.005, "{}", outline.share);
    let shown = panel(outline);
    let [(text, _)] = doubts(&shown)[..] else {
        panic!("one line of doubt: {shown:?}");
    };
    assert!(text.contains("is only 0.4 % of the photograph"), "{text}");
}

#[test]
fn a_good_outline_is_not_doubted() {
    let outline = beetle();
    assert!(!outline.reaches_edge() && outline.share > LEAST_SHARE);
    let shown = panel(outline);
    assert!(doubts(&shown).is_empty(), "{shown:?}");
    assert!(shown.iter().any(|(text, _)| text == "Head"));
}

#[test]
fn a_crop_dropped_with_the_plates_move_is_said_and_undo_brings_it_back() {
    use crate::edit_workspace::plate::CROP_BESIDE_PLATE_WARNING;
    let mut editor = editor();
    let photo = [300, 200];
    let plate = |x| Plate::from_view(photo, [x, 100.0], [120.0, 260.0], 0.0);
    let set = |x| DevelopIntent::Plate(PlateAction::Set(plate(x)));
    let crop = strehl_edit::Crop {
        min: [0.1, 0.1],
        max: [0.5, 0.5],
        angle_deg: 0.0,
    };
    editor
        .apply_develop(&DevelopIntent::SelectTool(DevelopTool::Crop), 0.5)
        .unwrap();
    editor.recipe.plate = Some(plate(150.0));
    editor.recipe.crop = Some(crop);
    editor.warnings = vec![CROP_BESIDE_PLATE_WARNING.into(), "another".into()];
    assert_eq!(editor.plate_note(), None);
    editor.apply_develop(&set(160.0), 1.0).unwrap();
    assert_eq!(
        (editor.recipe.crop, editor.recipe.plate),
        (None, Some(plate(160.0)))
    );
    let note = editor.plate_note().unwrap();
    assert!(note.contains("removed") && note.contains("Undo brings it back"));
    assert_eq!(
        editor.warnings,
        ["another"],
        "Reset no longer brings it back"
    );
    // The panel shows the words.
    let palette = StudioPalette::GRAPHITE;
    let recipe = editor.recipe.clone();
    let mut view = crate::develop_station::tests::view(&recipe, &[], &palette);
    view.image_size = photo;
    view.plate_note = editor.plate_note();
    let output = painted(
        &egui::Context::default(),
        egui::vec2(320.0, 700.0),
        vec![],
        |ui| section(ui, &view, &editor.develop.plate, &mut Vec::new()),
    );
    assert!(words(&output).iter().any(|(text, _)| text == note));
    // Undo: the crop is there again, and the words say that.
    assert!(editor.undo());
    assert_eq!(
        (editor.recipe.crop, editor.recipe.plate),
        (Some(crop), Some(plate(150.0)))
    );
    assert_eq!(editor.plate_note(), Some(CROP_BESIDE_PLATE_WARNING));
    assert!(editor.redo());
    assert_eq!(editor.plate_note(), Some(note));
    // Put away, the tool is quiet; a plate without a crop never speaks.
    editor
        .apply_develop(&DevelopIntent::SelectTool(DevelopTool::Move), 2.0)
        .unwrap();
    assert_eq!(editor.plate_note(), None);
    editor.apply_develop(&set(170.0), 3.0).unwrap();
    assert_eq!(editor.plate_note(), None);
}
