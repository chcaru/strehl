//! Crop and straighten in Develop: the plate tool (lane qf-plate).
//!
//! The frame stays upright on screen and the photograph turns beneath it, as
//! it will in the finished picture. A drag changes a draft: the device turns
//! the pixels already on screen, and the recipe is set once, on release.
//!
//! The suggestions read the subject's outline from the photograph's own
//! ground key (or the capture's outline). They are never applied by
//! themselves: which end is the head is the photographer's to say, and every
//! suggested number can be dragged or typed over.
use super::{
    CanvasView, DevelopIntent, DevelopView,
    style::{self, ButtonKind, StudioPalette},
};
use crate::hdr_display::Turned;
use eframe::egui::{
    self, Color32, CornerRadius, Pos2, Rect, Response, Sense, Stroke, StrokeKind, Ui, Vec2,
};
use serde::{Deserialize, Serialize};
use std::sync::Arc;
use strehl_edit::{
    OutlineSource, PLATE_FILL, PLATE_FILL_RANGE, PLATE_MAX_AREA, PLATE_MAX_SIDE, Plate,
    SubjectOutline, lowest_terms, plate_size,
};

/// The frame's shape.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "kebab-case")]
pub(crate) enum AspectLock {
    #[default]
    #[serde(rename = "2:3")]
    TwoThree,
    #[serde(rename = "4:5")]
    FourFive,
    #[serde(rename = "1:1")]
    Square,
    Photo,
    /// Also what an unknown name from a later build reads as.
    #[serde(other)]
    Free,
}

impl AspectLock {
    pub(crate) const ALL: [Self; 5] = [
        Self::TwoThree,
        Self::FourFive,
        Self::Square,
        Self::Photo,
        Self::Free,
    ];

    pub(crate) fn label(self) -> &'static str {
        match self {
            Self::TwoThree => "2:3",
            Self::FourFive => "4:5",
            Self::Square => "1:1",
            Self::Photo => "Photo",
            Self::Free => "Free",
        }
    }

    /// Width to height, upright or wide; none when free.
    /// Every shape with a ratio, in the order the tool lists them.
    const SHAPES: [Self; 4] = [Self::TwoThree, Self::FourFive, Self::Square, Self::Photo];

    pub(crate) fn ratio(self, photo: [u32; 2], wide: bool) -> Option<[u32; 2]> {
        let [short, long] = match self {
            Self::TwoThree => [2, 3],
            Self::FourFive => [4, 5],
            Self::Square => [1, 1],
            Self::Photo => {
                let [a, b] = lowest_terms(photo);
                [a.min(b), a.max(b)]
            }
            Self::Free => return None,
        };
        Some(if wide { [long, short] } else { [short, long] })
    }

    /// Whether a finished size has this shape, to the nearest pixel.
    fn fits(self, photo: [u32; 2], size: [u32; 2]) -> bool {
        self.ratio(photo, size[0] > size[1]).is_none_or(|[a, b]| {
            let height = f64::from(size[0]) * f64::from(b) / f64::from(a);
            let width = f64::from(size[1]) * f64::from(a) / f64::from(b);
            (height - f64::from(size[1])).abs() <= 1.0 || (width - f64::from(size[0])).abs() <= 1.0
        })
    }
}

/// The tool's choices, kept with the display preferences and offered for the
/// next photograph.
#[derive(Clone, Copy, Debug, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub(crate) struct PlateSettings {
    /// The share of the frame the outline fills in its tighter direction.
    pub fill: f64,
    pub aspect: AspectLock,
    pub suggestions: bool,
}

impl Default for PlateSettings {
    fn default() -> Self {
        Self {
            fill: PLATE_FILL,
            aspect: AspectLock::default(),
            suggestions: true,
        }
    }
}

impl PlateSettings {
    pub(crate) fn sanitized(mut self) -> Self {
        self.fill = if self.fill.is_finite() {
            self.fill
                .clamp(*PLATE_FILL_RANGE.start(), *PLATE_FILL_RANGE.end())
        } else {
            PLATE_FILL
        };
        self
    }
    pub(crate) fn is_default(&self) -> bool {
        *self == Self::default()
    }
}

/// The subject's outline of the open photograph.
#[derive(Clone, Debug, Default, PartialEq)]
pub(crate) enum OutlineState {
    #[default]
    Unknown,
    Reading,
    Ready(Arc<SubjectOutline>),
    /// Why there is none.
    Absent(String),
}

/// What the tool's controls ask for. `done` is false while a control is
/// still being dragged: only the draft follows.
#[derive(Clone, Copy, Debug, PartialEq)]
pub(crate) enum PlateAction {
    /// The canvas's finished drag.
    Set(Plate),
    /// Quarter turns of the picture, clockwise.
    Quarter(i8),
    /// The whole clockwise turn of the picture, degrees.
    Turn {
        deg: f64,
        done: bool,
    },
    /// Finished width or height, pixels.
    Side {
        axis: usize,
        px: f64,
        done: bool,
    },
    /// The frame's centre, photograph pixels.
    Centre {
        axis: usize,
        px: f64,
        done: bool,
    },
    Aspect(AspectLock),
    Wide(bool),
    Suggestions(bool),
    Fill {
        share: f64,
        done: bool,
    },
    /// The end of the long axis at the outline's axis angle (or, with
    /// `other`, the opposite end) is the head: turn it up and place the frame.
    HeadUp {
        other: bool,
    },
    /// Place the frame on the outline at the present turn.
    Place,
    CentreOnOutline,
    Reset,
}

/// `--crop-tool`: what an offscreen check opens the tool with.
#[derive(Clone, Copy, Debug, PartialEq)]
pub(crate) enum CropLaunch {
    Open,
    Head { other: bool },
    Turning(f64),
}

impl CropLaunch {
    pub(crate) fn parse(text: &str) -> Option<Self> {
        match text {
            "open" => Some(Self::Open),
            "head" => Some(Self::Head { other: false }),
            "other-head" => Some(Self::Head { other: true }),
            _ => text
                .strip_prefix("turning=")
                .and_then(|v| v.parse::<f64>().ok())
                .filter(|v| v.is_finite() && v.abs() <= 180.0)
                .map(Self::Turning),
        }
    }
}

/// Frame size and centre are held to these as they are dragged or typed.
fn limited(plate: Plate, photo: [u32; 2]) -> Plate {
    let size = plate.output_size(photo[0], photo[1]).map(f64::from);
    let area = PLATE_MAX_AREA * f64::from(photo[0]) * f64::from(photo[1]);
    let k = (area / (size[0] * size[1]))
        .sqrt()
        .min(PLATE_MAX_SIDE / size[0].max(size[1]));
    if k >= 1.0 {
        return plate;
    }
    Plate::from_view(
        photo,
        plate.centre_px(photo[0], photo[1]),
        size.map(|v| (v * k).floor().max(1.0)),
        plate.picture_turn_deg(),
    )
}

/// The frame made smaller about its centre, its shape kept, until no part
/// passes the edge.
fn shrunk_inside(plate: Plate, photo: [u32; 2], ratio: Option<[u32; 2]>) -> Plate {
    let centre = plate.centre_px(photo[0], photo[1]);
    let mut k = 1.0f64;
    for corner in plate.corners_px(photo[0], photo[1]) {
        for i in 0..2 {
            let d = corner[i] - centre[i];
            let room = if d > 0.0 {
                f64::from(photo[i]) - centre[i]
            } else {
                centre[i]
            };
            if d.abs() > 1e-9 {
                k = k.min(room.max(0.0) / d.abs());
            }
        }
    }
    if k >= 1.0 {
        return plate;
    }
    // A side a rounding short of a whole pixel is that pixel.
    let size = plate
        .output_size(photo[0], photo[1])
        .map(|v| (f64::from(v) * k + 1e-6).floor().max(1.0));
    let size = match ratio {
        Some([a, b]) if a.max(b) <= 32 => {
            let [a, b] = [a, b].map(f64::from);
            let k = (size[0] / a).min(size[1] / b).floor().max(1.0);
            [a * k, b * k]
        }
        _ => size,
    };
    Plate::from_view(photo, centre, size, plate.picture_turn_deg())
}

/// `size` in the ratio, in whole units of it when its numbers are small.
fn shaped(width: f64, [a, b]: [u32; 2]) -> [f64; 2] {
    let (a, b) = (f64::from(a), f64::from(b));
    if a.max(b) <= 32.0 {
        let k = (width / a).round().max(1.0);
        [a * k, b * k]
    } else {
        [width, width * b / a].map(|v| v.round().max(1.0))
    }
}

/// The handle a drag took.
#[derive(Clone, Copy, Debug, PartialEq)]
enum Grip {
    /// Sides of the upright frame: -1 left or top, 1 right or bottom.
    Sides(i8, i8),
    Move,
    /// Outside the frame: the photograph turns beneath it.
    Turn,
    /// The view, not the frame.
    Pan,
}

#[derive(Clone, Copy, Debug)]
struct Drag {
    grip: Grip,
    start: Plate,
    press: Pos2,
    /// The frame's centre on screen at the press.
    centre: Pos2,
    following: bool,
}

/// Where the photograph lies on the canvas. Screen point
/// `canvas centre + offset` shows photograph pixel `anchor`.
#[derive(Clone, Copy, Debug, PartialEq)]
struct Place {
    anchor: [f64; 2],
    offset: Vec2,
    /// Points per photograph pixel.
    scale: f64,
}

#[derive(Clone, Copy, Debug)]
struct Ease {
    from: Place,
    at: f64,
}

/// One canvas's own fit, zoom and pan.
#[derive(Clone, Copy, Debug, Default)]
pub(crate) struct FrameView {
    place: Option<Place>,
    ease: Option<Ease>,
    turn: f64,
    /// Zoomed or panned by hand: the view no longer fits itself.
    by_hand: bool,
}

const EASE: f64 = 0.12;
/// Points per photograph pixel at most (1600 % on a plain display).
const MAX_SCALE: f64 = 16.0;

impl Place {
    fn screen(&self, canvas: Rect, plate: &Plate, p: [f64; 2]) -> Pos2 {
        let d = plate.from_photo([p[0] - self.anchor[0], p[1] - self.anchor[1]]);
        canvas.center()
            + self.offset
            + egui::vec2((d[0] * self.scale) as f32, (d[1] * self.scale) as f32)
    }
    /// The same view named by another photograph pixel.
    fn anchored(self, plate: &Plate, anchor: [f64; 2]) -> Self {
        let d = plate.from_photo([anchor[0] - self.anchor[0], anchor[1] - self.anchor[1]]);
        Self {
            anchor,
            offset: self.offset
                + egui::vec2((d[0] * self.scale) as f32, (d[1] * self.scale) as f32),
            ..self
        }
    }
    fn turned(&self, canvas: Rect, plate: &Plate, photo: [u32; 2]) -> Turned {
        let [w, h] = photo.map(f64::from);
        let origin = self.screen(canvas, plate, [0.0, 0.0]);
        let side = |v: [f64; 2]| {
            let d = plate.from_photo(v);
            egui::vec2((d[0] * self.scale) as f32, (d[1] * self.scale) as f32)
        };
        Turned {
            origin,
            across: side([w, 0.0]),
            down: side([0.0, h]),
        }
    }
}

impl FrameView {
    /// The view that shows the whole frame, and with `around` the whole
    /// photograph too.
    fn fit(canvas: Rect, plate: &Plate, photo: [u32; 2], around: bool, margin: f32) -> Place {
        let centre = plate.centre_px(photo[0], photo[1]);
        let half = plate
            .output_size(photo[0], photo[1])
            .map(|v| f64::from(v) * 0.5);
        let (mut lo, mut hi) = (half.map(|v| -v), half);
        if around {
            let [w, h] = photo.map(f64::from);
            for p in [[0.0, 0.0], [w, 0.0], [w, h], [0.0, h]] {
                let q = plate.from_photo([p[0] - centre[0], p[1] - centre[1]]);
                for i in 0..2 {
                    lo[i] = lo[i].min(q[i]);
                    hi[i] = hi[i].max(q[i]);
                }
            }
        }
        let room = (canvas.size() - Vec2::splat(margin * 2.0)).max(Vec2::splat(16.0));
        let scale = (f64::from(room.x) / (hi[0] - lo[0])).min(f64::from(room.y) / (hi[1] - lo[1]));
        Place {
            anchor: centre,
            offset: egui::vec2(
                (-(lo[0] + hi[0]) * 0.5 * scale) as f32,
                (-(lo[1] + hi[1]) * 0.5 * scale) as f32,
            ),
            scale,
        }
    }

    /// Settle on `goal` unless the view is held by hand; the way there is
    /// eased when only the framing changed, never when the picture turned.
    fn settle(&mut self, goal: Place, plate: &Plate, now: f64) {
        let turn = plate.picture_turn_deg();
        let turned = (turn - self.turn).abs() > 1e-6;
        self.turn = turn;
        let Some(place) = self.place else {
            self.place = Some(goal);
            return;
        };
        if self.by_hand || place == goal {
            return;
        }
        self.ease = (!turned).then(|| Ease {
            from: place.anchored(plate, goal.anchor),
            at: now,
        });
        self.place = Some(goal);
    }

    /// The view this frame, part of the way while it eases.
    fn shown(&mut self, now: f64, ctx: &egui::Context) -> Place {
        let place = self.place.unwrap_or(Place {
            anchor: [0.0; 2],
            offset: Vec2::ZERO,
            scale: 1.0,
        });
        let Some(ease) = self.ease else {
            return place;
        };
        let t = ((now - ease.at) / EASE).clamp(0.0, 1.0);
        if t >= 1.0 {
            self.ease = None;
            return place;
        }
        ctx.request_repaint();
        let k = egui::emath::easing::cubic_out(t as f32);
        Place {
            anchor: place.anchor,
            offset: ease.from.offset + (place.offset - ease.from.offset) * k,
            scale: ease.from.scale * (place.scale / ease.from.scale).powf(f64::from(k)),
        }
    }

    fn zoom(&mut self, canvas: Rect, factor: f64, at: Pos2) {
        if let Some(place) = &mut self.place {
            let scale = (place.scale * factor).clamp(1e-3, MAX_SCALE);
            let k = (scale / place.scale) as f32;
            let to = at - canvas.center();
            place.offset = to + (place.offset - to) * k;
            place.scale = scale;
            self.by_hand = true;
            self.ease = None;
        }
    }

    fn pan(&mut self, by: Vec2) {
        if let Some(place) = &mut self.place {
            place.offset += by;
            self.by_hand = true;
            self.ease = None;
        }
    }

    /// Show the photograph at `scale` points per pixel about `centre`
    /// (photograph pixels), or about what is in the middle now.
    pub(crate) fn hold(
        &mut self,
        plate: &Plate,
        photo: [u32; 2],
        centre: Option<[f64; 2]>,
        scale: f64,
    ) {
        let anchor = centre.unwrap_or_else(|| match self.place {
            Some(place) => {
                let d = plate.to_photo(
                    [place.offset.x, place.offset.y].map(|v| -f64::from(v) / place.scale),
                );
                [place.anchor[0] + d[0], place.anchor[1] + d[1]]
            }
            None => plate.centre_px(photo[0], photo[1]),
        });
        self.place = Some(Place {
            anchor,
            offset: Vec2::ZERO,
            scale: scale.clamp(1e-3, MAX_SCALE),
        });
        self.turn = plate.picture_turn_deg();
        self.by_hand = true;
        self.ease = None;
    }

    pub(crate) fn fit_again(&mut self) {
        self.by_hand = false;
    }

    pub(crate) fn scale(&self) -> Option<f64> {
        self.place.map(|p| p.scale)
    }

    pub(crate) fn fitted(&self) -> bool {
        !self.by_hand
    }
}

/// The tool: its choices, the draft under a drag, the outline and the view.
#[derive(Debug, Default)]
pub(crate) struct PlateTool {
    pub settings: PlateSettings,
    /// The app has given the kept settings.
    pub settings_known: bool,
    /// The shape chosen for this photograph; none until one is.
    lock: Option<AspectLock>,
    pub draft: Option<Plate>,
    drag: Option<Drag>,
    /// While a control turns the draft: where the frame's centre stays.
    held: Option<Pos2>,
    pub outline: OutlineState,
    view: FrameView,
    /// Export's view of the finished frame.
    pub export_view: FrameView,
    pub launch: Option<CropLaunch>,
    /// The whole canvas, when the app knows it.
    pub canvas: Option<Rect>,
    /// The detail the turned view needs, as [`crate::photo_viewport`]'s
    /// mapping; written by the paint, read once by the next request.
    demand: Option<(Rect, Rect)>,
}

impl PlateTool {
    pub(crate) fn reset_document(&mut self) {
        *self = Self {
            settings: self.settings,
            settings_known: self.settings_known,
            canvas: self.canvas,
            launch: self.launch,
            ..Self::default()
        };
    }

    pub(crate) fn take_demand(&mut self) -> Option<(Rect, Rect)> {
        self.demand.take()
    }

    /// The outline, while suggestions are on.
    pub(crate) fn subject(&self) -> Option<&Arc<SubjectOutline>> {
        match &self.outline {
            OutlineState::Ready(outline) if self.settings.suggestions => Some(outline),
            _ => None,
        }
    }

    /// The shape in effect: the one chosen here, else the kept one, where the
    /// frame has it; else (after an undo, or another photograph's frame) the
    /// one the frame has, or free.
    pub(crate) fn lock(&self, frame: Option<&Plate>, photo: [u32; 2]) -> AspectLock {
        let first = self.lock.unwrap_or(self.settings.aspect);
        let Some(frame) = frame else {
            return first;
        };
        let size = frame.output_size(photo[0], photo[1]);
        std::iter::once(first)
            .chain(AspectLock::SHAPES)
            .find(|lock| lock.fits(photo, size))
            .unwrap_or(AspectLock::Free)
    }

    /// Choose the shape, here and for the next photograph.
    pub(crate) fn choose(&mut self, aspect: AspectLock) {
        self.lock = Some(aspect);
        self.settings.aspect = aspect;
    }

    /// The frame placed on the outline by the kept margin, at a turn.
    fn placed(
        &self,
        outline: &SubjectOutline,
        deg: f64,
        (lock, wide): (AspectLock, bool),
        photo: [u32; 2],
    ) -> Plate {
        let turned = Plate::whole().with_picture_turn(photo, deg);
        let (centre, size) = outline.bounds(&turned);
        let size = plate_size(size, self.settings.fill, lock.ratio(photo, wide));
        limited(Plate::from_view(photo, centre, size, deg), photo)
    }

    /// The frame is where the outline and the kept margin put it.
    fn following(&self, frame: &Plate, lock: AspectLock, photo: [u32; 2]) -> bool {
        let Some(outline) = self.subject() else {
            return false;
        };
        let size = frame.output_size(photo[0], photo[1]);
        let there = self.placed(
            outline,
            frame.picture_turn_deg(),
            (lock, size[0] > size[1]),
            photo,
        );
        let near = |a: [f64; 2], b: [f64; 2]| (0..2).all(|i| (a[i] - b[i]).abs() <= 1.0);
        near(
            size.map(f64::from),
            there.output_size(photo[0], photo[1]).map(f64::from),
        ) && near(
            frame.centre_px(photo[0], photo[1]),
            there.centre_px(photo[0], photo[1]),
        )
    }

    /// `base` with the picture turned to `deg`: a frame that follows the
    /// outline follows it; one inside a photograph whose ground is not keyed
    /// is made smaller to stay inside, as it always was; any other keeps its
    /// finished size.
    fn turned(
        &self,
        base: &Plate,
        deg: f64,
        following: bool,
        (lock, photo, keyed): (AspectLock, [u32; 2], bool),
    ) -> Plate {
        let size = base.output_size(photo[0], photo[1]);
        if following && let Some(outline) = self.subject() {
            return self.placed(outline, deg, (lock, size[0] > size[1]), photo);
        }
        let turned = base.with_picture_turn(photo, deg);
        if !keyed && base.inside(photo[0], photo[1]) {
            shrunk_inside(turned, photo, lock.ratio(photo, size[0] > size[1]))
        } else {
            turned
        }
    }

    /// Apply a control. The outer option is none while only the draft (or a
    /// choice) changed; the inner one is the frame to save.
    pub(crate) fn act(
        &mut self,
        action: PlateAction,
        frame: Option<Plate>,
        photo: [u32; 2],
        keyed: bool,
    ) -> Option<Option<Plate>> {
        let base = frame.unwrap_or_else(Plate::whole);
        let lock = self.lock(frame.as_ref(), photo);
        let centre = base.centre_px(photo[0], photo[1]);
        let size = base.output_size(photo[0], photo[1]).map(f64::from);
        let wide = size[0] > size[1];
        let deg = base.picture_turn_deg();
        let inside = base.inside(photo[0], photo[1]);
        // A frame that lay inside the photograph stays inside when only its
        // shape changes.
        let reshaped = |next: Plate, ratio| {
            if inside {
                shrunk_inside(next, photo, ratio)
            } else {
                limited(next, photo)
            }
        };
        let (next, done) = match action {
            PlateAction::Set(plate) => (plate, true),
            PlateAction::Quarter(by) => {
                let turns = (i16::from(base.turns) + i16::from(by)).rem_euclid(4) as u8;
                (Plate { turns, ..base }, true)
            }
            PlateAction::Turn { deg, done } => {
                let following = frame.is_some() && self.following(&base, lock, photo);
                (
                    self.turned(&base, deg, following, (lock, photo, keyed)),
                    done,
                )
            }
            PlateAction::Side { axis, px, done } => {
                let px = px.round().max(16.0);
                let size = match lock.ratio(photo, wide) {
                    Some([a, b]) if axis == 1 => shaped(px * f64::from(a) / f64::from(b), [a, b]),
                    Some(ratio) => shaped(px, ratio),
                    None if axis == 0 => [px, size[1]],
                    None => [size[0], px],
                };
                (
                    limited(Plate::from_view(photo, centre, size, deg), photo),
                    done,
                )
            }
            PlateAction::Centre { axis, px, done } => {
                let mut centre = centre;
                centre[axis] = px.clamp(0.0, f64::from(photo[axis]));
                (Plate::from_view(photo, centre, size, deg), done)
            }
            PlateAction::Aspect(next) => {
                let following = frame.is_some() && self.following(&base, lock, photo);
                self.choose(next);
                let ratio = next.ratio(photo, wide)?;
                if following && let Some(outline) = self.subject() {
                    (self.placed(outline, deg, (next, wide), photo), true)
                } else {
                    // The same area in the new shape.
                    let width =
                        (size[0] * size[1] * f64::from(ratio[0]) / f64::from(ratio[1])).sqrt();
                    let plate = Plate::from_view(photo, centre, shaped(width, ratio), deg);
                    (reshaped(plate, Some(ratio)), true)
                }
            }
            PlateAction::Wide(next) => {
                if next == wide {
                    return None;
                }
                if frame.is_some()
                    && self.following(&base, lock, photo)
                    && let Some(outline) = self.subject()
                {
                    (self.placed(outline, deg, (lock, next), photo), true)
                } else {
                    let plate = Plate::from_view(photo, centre, [size[1], size[0]], deg);
                    (reshaped(plate, lock.ratio(photo, next)), true)
                }
            }
            PlateAction::Suggestions(on) => {
                self.settings.suggestions = on;
                return None;
            }
            PlateAction::Fill { share, done } => {
                self.settings.fill = share;
                self.settings = self.settings.sanitized();
                let outline = self.subject()?;
                (self.placed(outline, deg, (lock, wide), photo), done)
            }
            PlateAction::HeadUp { other } => {
                let outline = self.subject()?;
                let deg = (outline.turn_for(other) * 10.0).round() / 10.0;
                let turned = Plate::whole().with_picture_turn(photo, deg);
                let [w, h] = outline.bounds(&turned).1;
                (self.placed(outline, deg, (lock, w > h), photo), true)
            }
            PlateAction::Place => {
                let outline = self.subject()?;
                (self.placed(outline, deg, (lock, wide), photo), true)
            }
            PlateAction::CentreOnOutline => {
                let centre = self.subject()?.bounds(&base).0;
                (Plate::from_view(photo, centre, size, deg), true)
            }
            PlateAction::Reset => {
                self.draft = None;
                self.held = None;
                self.lock = None;
                self.view.fit_again();
                return Some(None);
            }
        };
        if next.check(photo[0], photo[1]).is_err() {
            return None;
        }
        if done {
            self.draft = None;
            self.held = None;
            Some(Some(next))
        } else {
            self.draft = Some(next);
            None
        }
    }

    /// What `--crop-tool` asked for, once the outline it needs is read.
    pub(crate) fn launch_action(&mut self) -> Option<PlateAction> {
        let action = match self.launch? {
            CropLaunch::Open => None,
            CropLaunch::Turning(deg) => Some(PlateAction::Turn { deg, done: false }),
            CropLaunch::Head { other } => match self.outline {
                OutlineState::Unknown | OutlineState::Reading => return None,
                _ => Some(PlateAction::HeadUp { other }),
            },
        };
        self.launch = None;
        action
    }

    /// Which end of the axis is up now, if one is.
    fn head(&self, plate: &Plate) -> Option<bool> {
        let outline = self.subject()?;
        let turn = plate.picture_turn_deg();
        [false, true].into_iter().find(|&other| {
            let d = (turn - outline.turn_for(other)).rem_euclid(360.0);
            d.min(360.0 - d) < 0.06
        })
    }
}

/// Which way an offset points on screen, in a word or two.
fn direction([x, y]: [f64; 2]) -> &'static str {
    const NAMES: [&str; 8] = [
        "right",
        "bottom right",
        "bottom",
        "bottom left",
        "left",
        "top left",
        "top",
        "top right",
    ];
    let eighth = (y.atan2(x).to_degrees() / 45.0).round() as i64;
    NAMES[eighth.rem_euclid(8) as usize]
}

/// Whether the photograph's ground is keyed to black.
pub(crate) fn keyed(recipe: &strehl_edit::DevelopmentRecipe) -> bool {
    recipe.backdrop.is_some_and(|b| b.enabled)
}

/// An outline under this share of the photograph is rarely the subject.
const LEAST_SHARE: f64 = 0.02;

/// Why a suggestion from this outline should be looked at first: it comes to
/// the photograph's edge, or is a small part of it. None for a good one.
pub(crate) fn doubt(outline: &SubjectOutline) -> Option<String> {
    let why = if outline.reaches_edge() {
        "reaches the photograph's edge, so it may hold ground or miss a part of the subject".into()
    } else if outline.share < LEAST_SHARE {
        format!(
            "is only {:.1} % of the photograph, so it may miss most of the subject",
            outline.share * 100.0
        )
    } else {
        return None;
    };
    Some(format!(
        "Do not trust this suggestion yet: the outline {why}. Check the turn and the frame, or set \
         them by hand."
    ))
}

/// The words when a new frame took the crop an older build left beside the
/// plate.
pub(crate) const CROP_DROPPED: &str = "The crop that an older build left beside this plate was \
     removed when the frame changed. Undo brings it back.";

const NOT_KEYED: &str = "The added area is pure black. This photograph's ground is not keyed, so its \
     edge may show against it.";

// ------------------------------------------------------------------- canvas

const GRIP: f32 = 12.0;
const EDGE: f32 = 6.0;
const SNAP: f32 = 6.0;

fn frame_rect(place: &Place, canvas: Rect, plate: &Plate, photo: [u32; 2]) -> Rect {
    let size = plate
        .output_size(photo[0], photo[1])
        .map(|v| (f64::from(v) * place.scale) as f32);
    Rect::from_center_size(
        place.screen(canvas, plate, plate.centre_px(photo[0], photo[1])),
        size.into(),
    )
}

fn grip_at(frame: Rect, at: Pos2) -> Grip {
    let near = |a: f32, b: f32, reach: f32| (a - b).abs() <= reach;
    let across = |reach: f32| (at.x >= frame.left() - reach) && (at.x <= frame.right() + reach);
    let along = |reach: f32| (at.y >= frame.top() - reach) && (at.y <= frame.bottom() + reach);
    for (sx, x) in [(-1, frame.left()), (1, frame.right())] {
        for (sy, y) in [(-1, frame.top()), (1, frame.bottom())] {
            if near(at.x, x, GRIP) && near(at.y, y, GRIP) {
                return Grip::Sides(sx, sy);
            }
        }
    }
    if along(0.0) && near(at.x, frame.left(), EDGE) {
        Grip::Sides(-1, 0)
    } else if along(0.0) && near(at.x, frame.right(), EDGE) {
        Grip::Sides(1, 0)
    } else if across(0.0) && near(at.y, frame.top(), EDGE) {
        Grip::Sides(0, -1)
    } else if across(0.0) && near(at.y, frame.bottom(), EDGE) {
        Grip::Sides(0, 1)
    } else if frame.contains(at) {
        Grip::Move
    } else {
        Grip::Turn
    }
}

/// A side or corner dragged by `d` finished pixels. The opposite side stays,
/// or with `both` the centre does.
fn resized(
    start: &Plate,
    (sx, sy): (i8, i8),
    d: [f64; 2],
    both: bool,
    ratio: Option<[u32; 2]>,
    photo: [u32; 2],
) -> Plate {
    let size = start.output_size(photo[0], photo[1]).map(f64::from);
    let side = [f64::from(sx), f64::from(sy)];
    let gain = if both { 2.0 } else { 1.0 };
    let mut next: [f64; 2] =
        std::array::from_fn(|i| (size[i] + side[i] * d[i] * gain).round().max(16.0));
    if let Some(ratio) = ratio {
        let [a, b] = ratio.map(f64::from);
        let width = match (sx, sy) {
            (0, _) => next[1] * a / b,
            (_, 0) => next[0],
            _ => next[0].max(next[1] * a / b),
        };
        next = shaped(width.max(16.0), ratio);
    }
    // The kept side: half the change moves the centre away from it.
    let shift: [f64; 2] = std::array::from_fn(|i| {
        if both {
            0.0
        } else {
            side[i] * (next[i] - size[i]) * 0.5
        }
    });
    let shift = start.to_photo(shift);
    let centre = start.centre_px(photo[0], photo[1]);
    Plate::from_view(
        photo,
        [centre[0] + shift[0], centre[1] + shift[1]],
        next,
        start.picture_turn_deg(),
    )
}

/// How far a moved frame is from an edge of the photograph, in finished
/// pixels, when within `reach` of it: what to add to lie on the edge.
fn snap_to_edges(plate: &Plate, photo: [u32; 2], reach: f64) -> [f64; 2] {
    if plate.angle_deg != 0.0 {
        return [0.0; 2];
    }
    let corners = plate.corners_px(photo[0], photo[1]);
    std::array::from_fn(|i| {
        let lo = corners.iter().map(|c| c[i]).fold(f64::INFINITY, f64::min);
        let hi = corners
            .iter()
            .map(|c| c[i])
            .fold(f64::NEG_INFINITY, f64::max);
        [-lo, f64::from(photo[i]) - hi]
            .into_iter()
            .filter(|d| d.abs() <= reach)
            .min_by(|a, b| a.abs().total_cmp(&b.abs()))
            .unwrap_or(0.0)
    })
}

impl PlateTool {
    /// The whole canvas while the tool is out.
    pub(super) fn canvas(
        &mut self,
        ui: &mut Ui,
        canvas: Rect,
        view: &CanvasView<'_>,
        outbox: &mut Vec<DevelopIntent>,
    ) {
        let photo = view.image_size.map(|v| v.max(1));
        let recipe = view.recipe;
        let keyed = keyed(recipe);
        let saved = recipe.frame();
        let response = ui.interact(
            canvas,
            ui.id().with("plate-canvas"),
            Sense::click_and_drag(),
        );
        let now = ui.input(|i| i.time);
        let before = self.draft.or(saved).unwrap_or_else(Plate::whole);
        if self.view.place.is_none() {
            let goal = FrameView::fit(canvas, &before, photo, true, 26.0);
            self.view.settle(goal, &before, now);
        }
        self.gesture(
            ui,
            &response,
            canvas,
            &before,
            (saved, photo, keyed),
            outbox,
        );
        let plate = self.draft.or(saved).unwrap_or_else(Plate::whole);
        if self.draft.is_none() {
            let goal = FrameView::fit(canvas, &plate, photo, true, 26.0);
            self.view.settle(goal, &plate, now);
        } else if self.drag.is_none() {
            // A control is turning or sizing the draft: the frame's centre
            // stays where it is on screen.
            let at = self.held.unwrap_or_else(|| {
                let base = saved.unwrap_or_else(Plate::whole);
                self.view.shown(now, ui.ctx()).screen(
                    canvas,
                    &base,
                    base.centre_px(photo[0], photo[1]),
                )
            });
            self.held = Some(at);
            self.pin(canvas, &plate, photo, at);
        }
        let place = self.view.shown(now, ui.ctx());
        self.paint(ui, canvas, view, &plate, &place, photo);
        self.ends(ui, canvas, &plate, &place, view.palette, outbox);
        crate::frame_trace::mark_target(ui.ctx(), crate::frame_trace::Target::Photo, canvas);
    }

    /// Keep the frame's centre at a screen point.
    fn pin(&mut self, canvas: Rect, plate: &Plate, photo: [u32; 2], at: Pos2) {
        self.view.ease = None;
        self.view.turn = plate.picture_turn_deg();
        if let Some(place) = &mut self.view.place {
            place.anchor = plate.centre_px(photo[0], photo[1]);
            place.offset = at - canvas.center();
        }
    }

    fn gesture(
        &mut self,
        ui: &Ui,
        response: &Response,
        canvas: Rect,
        plate: &Plate,
        (saved, photo, keyed): (Option<Plate>, [u32; 2], bool),
        outbox: &mut Vec<DevelopIntent>,
    ) {
        let now = ui.input(|i| i.time);
        let place = self.view.shown(now, ui.ctx());
        let frame = frame_rect(&place, canvas, plate, photo);
        let (space, middle, modifiers, escape) = ui.input(|i| {
            (
                i.key_down(egui::Key::Space),
                i.pointer.middle_down(),
                i.modifiers,
                i.key_pressed(egui::Key::Escape),
            )
        });
        if response.double_clicked() {
            self.view.fit_again();
        }
        if let Some(at) = response.hover_pos()
            && self.drag.is_none()
        {
            let (wheel, pinch) = ui.input(|i| (i.raw_scroll_delta.y, i.zoom_delta()));
            let factor = if (pinch - 1.0).abs() > f32::EPSILON {
                pinch
            } else {
                (wheel * 0.004).exp()
            };
            if factor.is_finite() && (factor - 1.0).abs() > f32::EPSILON {
                self.view.zoom(canvas, f64::from(factor), at);
            }
            let grip = if space { Grip::Pan } else { grip_at(frame, at) };
            ui.ctx().set_cursor_icon(match grip {
                Grip::Pan => egui::CursorIcon::Grab,
                Grip::Move => egui::CursorIcon::Move,
                Grip::Turn => egui::CursorIcon::AllScroll,
                Grip::Sides(0, _) => egui::CursorIcon::ResizeVertical,
                Grip::Sides(_, 0) => egui::CursorIcon::ResizeHorizontal,
                Grip::Sides(x, y) if x == y => egui::CursorIcon::ResizeNwSe,
                Grip::Sides(..) => egui::CursorIcon::ResizeNeSw,
            });
        }
        if response.drag_started()
            && let Some(press) = ui
                .input(|i| i.pointer.press_origin())
                .or(response.interact_pointer_pos())
        {
            let grip = if space || middle {
                Grip::Pan
            } else {
                grip_at(frame, press)
            };
            let lock = self.lock(saved.as_ref(), photo);
            self.drag = Some(Drag {
                grip,
                start: *plate,
                press,
                centre: frame.center(),
                following: saved.is_some() && self.following(plate, lock, photo),
            });
            // What is on screen now is what the drag holds.
            self.view.place = Some(place);
            self.view.ease = None;
        }
        if escape && self.drag.take().is_some() {
            self.draft = None;
            return;
        }
        let Some(drag) = self.drag else {
            return;
        };
        if drag.grip == Grip::Pan {
            self.view.pan(response.drag_delta());
            ui.ctx().set_cursor_icon(egui::CursorIcon::Grabbing);
        } else if let Some(at) = response.interact_pointer_pos() {
            let next = self.dragged(&drag, at, modifiers, place.scale, (saved, photo, keyed));
            if next.check(photo[0], photo[1]).is_ok() {
                self.draft = Some(next);
                if drag.grip == Grip::Turn {
                    self.pin(canvas, &next, photo, drag.centre);
                }
            }
        }
        if response.drag_stopped() {
            self.drag = None;
            if let Some(draft) = self.draft {
                outbox.push(DevelopIntent::Plate(PlateAction::Set(draft)));
            }
        }
    }

    fn dragged(
        &self,
        drag: &Drag,
        at: Pos2,
        modifiers: egui::Modifiers,
        scale: f64,
        (saved, photo, keyed): (Option<Plate>, [u32; 2], bool),
    ) -> Plate {
        let start = &drag.start;
        let lock = self.lock(saved.as_ref(), photo);
        let d = at - drag.press;
        let d = [f64::from(d.x) / scale, f64::from(d.y) / scale];
        let reach = f64::from(SNAP) / scale;
        match drag.grip {
            Grip::Sides(sx, sy) => {
                let size = start.output_size(photo[0], photo[1]);
                let ratio = lock.ratio(photo, size[0] > size[1]);
                let next = resized(start, (sx, sy), d, modifiers.alt, ratio, photo);
                limited(next, photo)
            }
            Grip::Turn => {
                let angle = |p: Pos2| {
                    let v = p - drag.centre;
                    f64::from(v.y).atan2(f64::from(v.x)).to_degrees()
                };
                let deg = start.picture_turn_deg() + angle(at) - angle(drag.press);
                let deg = (deg * 10.0).round() / 10.0;
                self.turned(start, deg, drag.following, (lock, photo, keyed))
            }
            Grip::Move | Grip::Pan => {
                // The frame moves over the photograph, which stays.
                let by = start.to_photo(d);
                let mut centre = start.centre_px(photo[0], photo[1]);
                for i in 0..2 {
                    centre[i] += by[i];
                }
                let size = start.output_size(photo[0], photo[1]).map(f64::from);
                let moved = Plate::from_view(photo, centre, size, start.picture_turn_deg());
                let snap = snap_to_edges(&moved, photo, reach);
                Plate::from_view(
                    photo,
                    [centre[0] + snap[0], centre[1] + snap[1]],
                    size,
                    start.picture_turn_deg(),
                )
            }
        }
    }

    fn want(&mut self, turned: &Turned, canvas: Rect) {
        // The size the photograph has on screen, laid upright, and the part
        // of it the canvas can show.
        let full = Rect::from_min_size(
            Pos2::ZERO,
            egui::vec2(turned.across.length(), turned.down.length()),
        );
        let uv = turned.aperture(canvas);
        self.demand = Some((
            full,
            Rect::from_min_max(
                egui::pos2(uv.min.x * full.width(), uv.min.y * full.height()),
                egui::pos2(uv.max.x * full.width(), uv.max.y * full.height()),
            ),
        ));
    }

    fn paint(
        &mut self,
        ui: &Ui,
        canvas: Rect,
        view: &CanvasView<'_>,
        plate: &Plate,
        place: &Place,
        photo: [u32; 2],
    ) {
        let pal = view.palette;
        let painter = ui.painter().with_clip_rect(canvas);
        let turned = place.turned(canvas, plate, photo);
        self.want(&turned, canvas);
        let frame = frame_rect(place, canvas, plate, photo);
        painter.rect_filled(canvas, CornerRadius::ZERO, view.surround);
        // What the frame adds, then the photograph over it.
        painter.rect_filled(frame, CornerRadius::ZERO, Color32::BLACK);
        let all = Rect::from_min_max(Pos2::ZERO, egui::pos2(1.0, 1.0));
        if let Some(paint) = &view.paint {
            paint.paint_turned(&painter, &turned, canvas);
        }
        if let Some(texture) = view.clipping {
            turned.quad(&painter, texture.id(), all, all, 1.0);
        }
        let shade = Color32::from_black_alpha(140);
        for band in [
            Rect::from_min_max(canvas.min, egui::pos2(canvas.right(), frame.top())),
            Rect::from_min_max(egui::pos2(canvas.left(), frame.bottom()), canvas.max),
            Rect::from_min_max(egui::pos2(canvas.left(), frame.top()), frame.left_bottom()),
            Rect::from_min_max(
                frame.right_top(),
                egui::pos2(canvas.right(), frame.bottom()),
            ),
        ] {
            let band = band.intersect(canvas);
            if band.is_positive() {
                painter.rect_filled(band, CornerRadius::ZERO, shade);
            }
        }
        // Where the photograph ends inside a frame that passes it.
        if !plate.inside(photo[0], photo[1]) {
            let mut edge = turned.corners(all).to_vec();
            edge.push(edge[0]);
            style::dashed(
                &painter.with_clip_rect(frame.intersect(canvas)),
                &edge,
                Stroke::new(1.0_f32, Color32::WHITE.gamma_multiply(0.28)),
                4.0,
                4.0,
            );
        }
        let white = |a: f32| Stroke::new(1.0_f32, Color32::WHITE.gamma_multiply(a));
        for t in [1.0 / 3.0, 2.0 / 3.0] {
            let x = egui::lerp(frame.x_range(), t);
            let y = egui::lerp(frame.y_range(), t);
            painter.vline(x, frame.y_range(), white(0.16));
            painter.hline(frame.x_range(), y, white(0.16));
        }
        painter.rect_stroke(frame, CornerRadius::ZERO, white(0.75), StrokeKind::Outside);
        for (x, y, side) in [
            (frame.left(), frame.top(), 7.0),
            (frame.right(), frame.top(), 7.0),
            (frame.right(), frame.bottom(), 7.0),
            (frame.left(), frame.bottom(), 7.0),
            (frame.center().x, frame.top(), 5.0),
            (frame.right(), frame.center().y, 5.0),
            (frame.center().x, frame.bottom(), 5.0),
            (frame.left(), frame.center().y, 5.0),
        ] {
            painter.rect_filled(
                Rect::from_center_size(egui::pos2(x, y), Vec2::splat(side)),
                CornerRadius::ZERO,
                pal.accent,
            );
        }
        if let Some(bar) = view.recipe.scale_bar.filter(|b| b.enabled)
            && let Some(um) = view.um_per_px
        {
            let size = plate.output_size(photo[0], photo[1]);
            super::paint_scale_bar(&painter, frame, &bar, um, size, pal);
        }
    }

    /// The long axis, ruled, with an end to click at either side.
    fn ends(
        &mut self,
        ui: &mut Ui,
        canvas: Rect,
        plate: &Plate,
        place: &Place,
        pal: &StudioPalette,
        outbox: &mut Vec<DevelopIntent>,
    ) {
        let Some(outline) = self.subject().cloned() else {
            return;
        };
        if self.drag.is_some_and(|d| d.grip != Grip::Pan) {
            return;
        }
        let head = self.head(plate);
        let ends = outline.ends.map(|p| place.screen(canvas, plate, p));
        let along = ends[0] - ends[1];
        if along.length() < 40.0 {
            return;
        }
        let step = along.normalized() * 14.0;
        let at = [ends[0] + step, ends[1] - step];
        let painter = ui.painter().with_clip_rect(canvas);
        style::dashed(
            &painter,
            &[at[0], at[1]],
            Stroke::new(1.0_f32, pal.accent.gamma_multiply(0.55)),
            3.0,
            5.0,
        );
        for (i, at) in at.into_iter().enumerate() {
            let other = i == 1;
            // An end past the canvas is still there to click, at its edge.
            let at = at.clamp(
                canvas.min + Vec2::splat(12.0),
                canvas.max - Vec2::splat(12.0),
            );
            let square = Rect::from_center_size(at, Vec2::splat(13.0));
            let hit = ui
                .interact(
                    square.expand(6.0),
                    ui.id().with(("plate-end", i)),
                    Sense::click(),
                )
                .on_hover_cursor(egui::CursorIcon::PointingHand)
                .on_hover_text(if head == Some(other) {
                    "The head is up"
                } else {
                    "The head is here: turn it up and place the frame"
                });
            let up = head == Some(other);
            let painter = ui.painter().with_clip_rect(canvas);
            painter.rect_filled(square, CornerRadius::ZERO, Color32::from_black_alpha(190));
            painter.rect_stroke(
                square,
                CornerRadius::ZERO,
                Stroke::new(
                    1.0_f32,
                    if hit.hovered() {
                        Color32::WHITE
                    } else {
                        pal.accent
                    },
                ),
                StrokeKind::Inside,
            );
            if up || hit.hovered() {
                // A small triangle: this end points up.
                let c = square.center();
                painter.add(egui::Shape::convex_polygon(
                    vec![
                        c + egui::vec2(0.0, -3.5),
                        c + egui::vec2(3.5, 2.5),
                        c + egui::vec2(-3.5, 2.5),
                    ],
                    if up { pal.accent } else { Color32::WHITE },
                    Stroke::NONE,
                ));
            }
            if head.is_none() {
                painter.galley(
                    square.right_top() + egui::vec2(6.0, 0.0),
                    painter.layout_job(style::caps_job("Head?", 9.5, pal.accent)),
                    pal.accent,
                );
            }
            if hit.clicked() {
                self.view.fit_again();
                outbox.push(DevelopIntent::Plate(PlateAction::HeadUp { other }));
            }
        }
    }

    /// Export's canvas for a plate: the finished frame alone, upright, with
    /// the same zoom and pan. Returns where the frame lies.
    pub(crate) fn finished(
        &mut self,
        ui: &Ui,
        canvas: Rect,
        plate: &Plate,
        photo: [u32; 2],
        surround: Color32,
        paint: Option<&crate::photo_viewport::PhotoPaint>,
    ) -> Rect {
        let response = ui.interact(
            canvas,
            ui.id().with("plate-finished"),
            Sense::click_and_drag(),
        );
        let now = ui.input(|i| i.time);
        let goal = FrameView::fit(canvas, plate, photo, false, 10.0);
        self.export_view.settle(goal, plate, now);
        if response.double_clicked() {
            self.export_view.fit_again();
        }
        if let Some(at) = response.hover_pos() {
            let (wheel, pinch) = ui.input(|i| (i.raw_scroll_delta.y, i.zoom_delta()));
            let factor = if (pinch - 1.0).abs() > f32::EPSILON {
                pinch
            } else {
                (wheel * 0.004).exp()
            };
            if factor.is_finite() && (factor - 1.0).abs() > f32::EPSILON {
                self.export_view.zoom(canvas, f64::from(factor), at);
            }
            ui.ctx().set_cursor_icon(egui::CursorIcon::Grab);
        }
        if response.dragged() {
            self.export_view.pan(response.drag_delta());
            ui.ctx().set_cursor_icon(egui::CursorIcon::Grabbing);
        }
        let place = self.export_view.shown(now, ui.ctx());
        let turned = place.turned(canvas, plate, photo);
        let frame = frame_rect(&place, canvas, plate, photo);
        let shown = frame.intersect(canvas);
        self.want(&turned, shown);
        let painter = ui.painter().with_clip_rect(canvas);
        painter.rect_filled(canvas, CornerRadius::ZERO, surround);
        painter.rect_filled(frame, CornerRadius::ZERO, Color32::BLACK);
        if let Some(paint) = paint
            && shown.is_positive()
        {
            paint.paint_turned(&painter.with_clip_rect(shown), &turned, shown);
        }
        frame
    }
}

// ----------------------------------------------------------------- controls

/// A typed number: drag it or click and type. The value, and whether it is
/// final.
fn number(
    ui: &mut Ui,
    value: f64,
    range: std::ops::RangeInclusive<f64>,
    (decimals, speed, suffix): (usize, f64, &str),
    width: f32,
) -> Option<(f64, bool)> {
    let mut next = value;
    let response = ui.add_sized(
        [width, 20.0],
        egui::DragValue::new(&mut next)
            .range(range)
            .fixed_decimals(decimals)
            .speed(speed)
            .suffix(suffix)
            .update_while_editing(false),
    );
    if response.drag_stopped() {
        Some((next, true))
    } else if response.changed() {
        Some((next, !response.dragged()))
    } else {
        None
    }
}

/// The height of a row of typed numbers.
const ROW: f32 = 24.0;

/// A row whose words and numbers share one middle line.
fn row(ui: &mut Ui, add: impl FnOnce(&mut Ui)) {
    let size = egui::vec2(ui.available_width(), ROW);
    let layout = egui::Layout::left_to_right(egui::Align::Center);
    ui.allocate_ui_with_layout(size, layout, |ui| {
        ui.spacing_mut().item_spacing.x = 8.0;
        ui.set_min_height(ROW);
        add(ui);
    });
}

fn turn_button(ui: &mut Ui, pal: &StudioPalette, icon: style::Icon, hint: &str) -> bool {
    let (rect, response) = ui.allocate_exact_size(egui::vec2(24.0, 22.0), Sense::click());
    let ink = if response.hovered() {
        pal.ink
    } else {
        pal.ink_2
    };
    style::icon(
        ui.painter(),
        Rect::from_center_size(rect.center(), Vec2::splat(16.0)),
        icon,
        ink,
    );
    response.on_hover_text(hint).clicked()
}

/// The control strip: turns, the angle and the size.
pub(super) fn strip(
    ui: &mut Ui,
    view: &DevelopView<'_>,
    tool: &PlateTool,
    intents: &mut Vec<DevelopIntent>,
) {
    let pal = view.palette;
    let photo = view.image_size.map(|v| v.max(1));
    let saved = view.recipe.frame();
    let plate = tool.draft.or(saved).unwrap_or_else(Plate::whole);
    let mut act = |action| intents.push(DevelopIntent::Plate(action));
    if turn_button(ui, pal, style::Icon::TurnLeft, "A quarter turn left") {
        act(PlateAction::Quarter(-1));
    }
    if turn_button(ui, pal, style::Icon::TurnRight, "A quarter turn right") {
        act(PlateAction::Quarter(1));
    }
    if style::toggle_button(ui, pal, "180°", false)
        .on_hover_text("A half turn")
        .clicked()
    {
        act(PlateAction::Quarter(2));
    }
    style::text(ui, "Straighten", 12.5, pal.ink_2);
    let quarter = f64::from(plate.turns) * 90.0;
    let out = style::inline_slider(ui, pal, -plate.angle_deg, -44.9..=44.9, 150.0);
    if let Some(value) = out.value {
        act(PlateAction::Turn {
            deg: quarter + (f64::from(value) * 10.0).round() / 10.0,
            done: !out.dragging,
        });
    } else if out.released && tool.draft.is_some() {
        act(PlateAction::Turn {
            deg: plate.picture_turn_deg(),
            done: true,
        });
    }
    if let Some((deg, done)) = number(
        ui,
        plate.picture_turn_deg(),
        -180.0..=180.0,
        (1, 0.1, "°"),
        58.0,
    ) {
        act(PlateAction::Turn { deg, done });
    }
    let [w, h] = plate.output_size(photo[0], photo[1]);
    style::text(ui, &format!("{w} × {h}"), 12.5, pal.ink_3);
    if saved.is_some() && style::link(ui, pal, "Reset", false).clicked() {
        act(PlateAction::Reset);
    }
}

/// The tool's part of the inspector, open while the tool is out.
pub(super) fn section(
    ui: &mut Ui,
    view: &DevelopView<'_>,
    tool: &PlateTool,
    intents: &mut Vec<DevelopIntent>,
) {
    let pal = view.palette;
    let photo = view.image_size.map(|v| v.max(1));
    let saved = view.recipe.frame();
    let plate = tool.draft.or(saved).unwrap_or_else(Plate::whole);
    let size = plate.output_size(photo[0], photo[1]);
    let centre = plate.centre_px(photo[0], photo[1]);
    let lock = tool.lock(saved.as_ref(), photo);
    let mut act = |action| intents.push(DevelopIntent::Plate(action));
    style::sect(ui, pal, "Crop and straighten", None);
    ui.horizontal(|ui| {
        ui.spacing_mut().item_spacing.x = 8.0;
        let labels = AspectLock::ALL.map(AspectLock::label);
        let chosen = AspectLock::ALL.iter().position(|a| *a == lock);
        if let Some(i) = style::seg(ui, pal, &labels, chosen) {
            act(PlateAction::Aspect(AspectLock::ALL[i]));
        }
    });
    let label = |ui: &mut Ui, text: &str| {
        ui.allocate_ui_with_layout(
            egui::vec2(46.0, ROW),
            egui::Layout::left_to_right(egui::Align::Center),
            |ui| {
                ui.set_min_width(46.0);
                style::text(ui, text, style::SMALL, pal.ink_2);
            },
        );
    };
    ui.horizontal(|ui| {
        ui.spacing_mut().item_spacing.x = 8.0;
        let square = size[0] == size[1];
        let chosen = (!square).then_some(usize::from(size[0] > size[1]));
        if let Some(i) = style::seg(ui, pal, &["Upright", "Wide"], chosen) {
            act(PlateAction::Wide(i == 1));
        }
    });
    let most = f64::from(photo[0].max(photo[1])) * 4.0;
    row(ui, |ui| {
        label(ui, "Size");
        for (axis, value) in size.into_iter().enumerate() {
            if axis == 1 {
                style::text(ui, "×", style::SMALL, pal.ink_3);
            }
            if let Some((px, done)) =
                number(ui, f64::from(value), 16.0..=most, (0, 4.0, " px"), 84.0)
            {
                act(PlateAction::Side { axis, px, done });
            }
        }
    });
    row(ui, |ui| {
        label(ui, "Centre");
        for axis in 0..2 {
            if axis == 1 {
                style::text(ui, ",", style::SMALL, pal.ink_3);
            }
            if let Some((px, done)) = number(
                ui,
                centre[axis],
                0.0..=f64::from(photo[axis]),
                (0, 4.0, ""),
                84.0,
            ) {
                act(PlateAction::Centre { axis, px, done });
            }
        }
    });
    if !plate.inside(photo[0], photo[1]) && !keyed(view.recipe) {
        style::text(ui, NOT_KEYED, style::SMALL, pal.warn);
        if view.ground_status.is_none()
            && style::link(ui, pal, "Measure the ground", false).clicked()
        {
            intents.push(DevelopIntent::MeasureGround);
        } else if let Some(status) = &view.ground_status {
            style::text(ui, status, style::SMALL, pal.ink_3);
        }
    }
    if let Some(held) = &view.plate_held {
        style::text(ui, held, style::SMALL, pal.warn);
    }
    if let Some(note) = view.plate_note {
        style::text(ui, note, style::SMALL, pal.ink_2);
    }
    suggestions(ui, view, tool, &plate, intents);
    ui.add_space(6.0);
}

fn suggestions(
    ui: &mut Ui,
    view: &DevelopView<'_>,
    tool: &PlateTool,
    plate: &Plate,
    intents: &mut Vec<DevelopIntent>,
) {
    let pal = view.palette;
    let mut act = |action| intents.push(DevelopIntent::Plate(action));
    ui.horizontal(|ui| {
        ui.spacing_mut().item_spacing.x = 8.0;
        let on = tool.settings.suggestions;
        if style::checkbox(ui, pal, on).clicked() {
            act(PlateAction::Suggestions(!on));
        }
        style::text(
            ui,
            "Suggest from the subject's outline",
            style::BODY,
            pal.ink,
        );
    });
    if !tool.settings.suggestions {
        return;
    }
    let outline = match &tool.outline {
        OutlineState::Ready(outline) => outline,
        OutlineState::Absent(why) => {
            style::text(ui, why, style::SMALL, pal.ink_3);
            return;
        }
        OutlineState::Unknown | OutlineState::Reading => {
            style::text(ui, "reading the outline…", style::SMALL, pal.ink_3);
            return;
        }
    };
    if let Some(words) = doubt(outline) {
        style::text(ui, &words, style::SMALL, pal.warn);
    }
    // The two ends, named by where they lie on screen now.
    let head = tool.head(plate);
    let middle: [f64; 2] = std::array::from_fn(|i| (outline.ends[0][i] + outline.ends[1][i]) * 0.5);
    ui.horizontal(|ui| {
        ui.spacing_mut().item_spacing.x = 8.0;
        style::text(ui, "Head", style::SMALL, pal.ink_2);
        let names = outline
            .ends
            .map(|end| direction(plate.from_photo([end[0] - middle[0], end[1] - middle[1]])));
        if let Some(i) = style::seg(ui, pal, &names, head.map(usize::from)) {
            act(PlateAction::HeadUp { other: i == 1 });
        }
        style::text(
            ui,
            if head.is_some() {
                "is up"
            } else {
                "click to turn it up"
            },
            style::SMALL,
            pal.ink_3,
        );
    });
    let width = ui.available_width();
    let out = style::slider(
        ui,
        pal,
        "Outline fills",
        (tool.settings.fill * 100.0) as f32,
        (*PLATE_FILL_RANGE.start() * 100.0) as f32..=(*PLATE_FILL_RANGE.end() * 100.0) as f32,
        (PLATE_FILL * 100.0) as f32,
        style::Number::Whole,
        width,
    );
    if let Some(value) = out.value {
        act(PlateAction::Fill {
            share: f64::from(value.round()) / 100.0,
            done: !out.dragging,
        });
    } else if out.released && tool.draft.is_some() {
        act(PlateAction::Fill {
            share: tool.settings.fill,
            done: true,
        });
    }
    ui.horizontal(|ui| {
        ui.spacing_mut().item_spacing.x = 8.0;
        for (name, hint, action) in [
            (
                "Fit to outline",
                "Place the frame on the outline at this turn",
                PlateAction::Place,
            ),
            (
                "Centre",
                "Centre the frame on the outline and keep its size",
                PlateAction::CentreOnOutline,
            ),
        ] {
            let width = if name == "Centre" { 70.0 } else { 104.0 };
            if style::button(
                ui,
                pal,
                name,
                ButtonKind::Plain,
                egui::vec2(width, 22.0),
                true,
            )
            .on_hover_text(hint)
            .clicked()
            {
                act(action);
            }
        }
    });
    let [w, h] = outline.bounds(plate).1;
    let from = match outline.source {
        OutlineSource::Key(_) => "the ground key",
        OutlineSource::Capture => "the capture",
    };
    style::text(
        ui,
        &format!("outline {w:.0} × {h:.0} px, legs and antennae with it, from {from}"),
        style::SMALL,
        pal.ink_3,
    );
    if outline.elongation < 1.15 {
        style::text(
            ui,
            "The body is about as wide as it is long: its long axis is a guess.",
            style::SMALL,
            pal.ink_3,
        );
    }
}

/// The frame in a line, for the inspector's folded group.
pub(super) fn summary(recipe: &strehl_edit::DevelopmentRecipe, photo: [u32; 2]) -> String {
    match recipe.frame() {
        None => "whole photograph · 0.0°".into(),
        Some(plate) => {
            let [w, h] = plate.output_size(photo[0], photo[1]);
            format!("{w} × {h} · {:.1}°", plate.picture_turn_deg())
        }
    }
}

#[cfg(test)]
#[path = "develop-plate-tests.rs"]
mod tests;
