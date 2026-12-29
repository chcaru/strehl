//! Layers: light that somebody computed, laid into Develop as one step (build
//! step P2, part c). A layer's pixels are kept once, in a file under their own
//! fingerprint beside the photograph's history; the settings name that file.
//!
//! One before the curve lies on the master's samples after the heals, inside the
//! neighbourhood stage, so whatever reads that stage has it. One after the curve
//! lies on the display value. HDR has no display value and leaves it out.
//!
//! The file: a line of text, one of JSON ([`Head`]), then for each tile its light
//! as 16-bit numbers, low byte first, RGB by rows, and its mask likewise when it
//! has one. Before the curve a number `q` is `low + (top - low) (q / 65535)^2`, so
//! the dark parts keep their steps; after it, `q / 65535` of the sRGB-coded value.
use crate::{DevelopmentRecipe, OutputColorSpace};
use anyhow::{Context, Result, bail, ensure};
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
use std::{
    collections::HashMap,
    path::Path,
    sync::{Arc, Mutex, OnceLock, Weak},
    time::SystemTime,
};

/// Which light a file holds. A layer after the curve is in SDR and in no HDR.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum FileLight {
    Sdr,
    Hdr,
    /// One file for both screens: an SDR picture, and a gain map that makes the HDR
    /// one of it.
    Both,
}

/// The settings number of a photograph with a layer. An older Strehl refuses it.
pub const SETTINGS_WITH_LAYERS: u32 = 2;
/// The number with a layer that carries debts (part e). A build that knows 2 alone
/// would export it and not say them.
pub const SETTINGS_WITH_DEBTS: u32 = 3;
/// What a render says of itself, on a picture and on all that is made of its light.
pub const RUN_MARKS: [&str; 4] = [
    "EXPERIMENT",
    "NOT CLEARED",
    "NOT TIMED",
    "REFUSED AS A DEFAULT",
];
pub const MAX_LAYERS: usize = 64;
const FIRST_LINE: &[u8] = b"STREHL-LAYER 1\n";
/// A tile's side.
pub const LAYER_TILE: u32 = 256;
const MAX_HEAD: usize = 8 * 1024 * 1024;

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum LayerPlace {
    /// On the linear light, after the heals and before the black key.
    Before,
    /// On the picture as it is shown.
    After,
}

/// A layer in the settings. Only a step of the history's own kind makes one.
#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Layer {
    /// The number of the step that made it.
    pub id: String,
    #[serde(default, skip_serializing_if = "String::is_empty")]
    pub name: String,
    /// Of the file that holds its pixels.
    pub sha256: String,
    pub curve: LayerPlace,
    /// 0 to 1, over its mask.
    pub strength: f32,
    /// What was done to the light, in the words of `history::Mark`.
    pub marks: Vec<String>,
    /// Of the renders whose light is in it, where that is not this photograph's own
    /// master: their marks ([`RUN_MARKS`]) and, a line each, what is still to be
    /// checked. With any of it the settings have number 3.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub owed: Vec<String>,
    #[serde(skip)]
    pub pixels: Held,
}

/// Heads the marks in an exported file's description.
pub const MARKED: &str = "Marked by Strehl: ";

/// The marks among a layer's debts. A line without any of them has a check open.
pub fn run_marks(owed: &[String]) -> Vec<String> {
    let known = owed.iter().filter(|w| RUN_MARKS.contains(&w.as_str()));
    let known: Vec<String> = known.cloned().collect();
    match known.is_empty() && !owed.is_empty() {
        true => vec!["NOT CLEARED".into()],
        false => known,
    }
}

/// A description with the marks under it.
pub fn with_marks(description: &str, marks: &[String]) -> String {
    let end = if description.is_empty() { "" } else { "\n" };
    format!("{description}{end}{MARKED}{}", marks.join(", "))
}

/// Where a layer's pixels are.
#[derive(Debug, Clone, Default)]
pub enum Held {
    /// Nobody has read them.
    #[default]
    Unread,
    Here(Arc<LayerPixels>),
    /// They are not what the settings name, and why. Nothing is drawn for them.
    Gone(String),
}

impl PartialEq for Layer {
    fn eq(&self, other: &Self) -> bool {
        let words = |l: &Self| {
            let strength = l.strength.to_bits();
            (
                l.id.clone(),
                l.name.clone(),
                l.sha256.clone(),
                l.curve,
                strength,
                l.marks.clone(),
                l.owed.clone(),
            )
        };
        words(self) == words(other) && self.here().is_some() == other.here().is_some()
    }
}

impl Layer {
    pub fn here(&self) -> Option<&Arc<LayerPixels>> {
        match &self.pixels {
            Held::Here(pixels) => Some(pixels),
            _ => None,
        }
    }

    pub fn validate(&self) -> Result<()> {
        ensure!(
            is_print(&self.sha256),
            "a layer names its pixels by their SHA-256"
        );
        ensure!(
            !self.id.is_empty() && self.id.len() <= 128 && self.name.len() <= 256,
            "a layer's name or number is too long"
        );
        crate::recipe_bounded(self.strength, 0.0, 1.0, "a layer's strength")?;
        ensure!(
            !self.marks.is_empty() && self.marks.iter().all(|m| !m.is_empty() && m.len() <= 64),
            "a layer says what was done to the light"
        );
        ensure!(
            self.owed.len() <= 256 && self.owed.iter().all(|w| !w.is_empty() && w.len() <= 4096),
            "what a layer owes is too long"
        );
        Ok(())
    }

    /// Step 7, "deeper skin".
    pub fn called(&self) -> String {
        match self.name.is_empty() {
            true => format!("step {}", self.id),
            false => format!("step {}, \u{201c}{}\u{201d}", self.id, self.name),
        }
    }
}

fn is_print(text: &str) -> bool {
    text.len() == 64 && text.bytes().all(|b| b.is_ascii_hexdigit())
}

#[derive(Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Head {
    size: [u32; 2],
    curve: LayerPlace,
    /// Column, row, low, top, and whether a mask follows.
    tiles: Vec<(u32, u32, f32, f32, bool)>,
}

#[derive(Debug)]
struct Tile {
    low: f32,
    top: f32,
    width: usize,
    light: usize,
    mask: Option<usize>,
}

/// The pixels of one layer, as they lie in its file.
#[derive(Debug)]
pub struct LayerPixels {
    pub size: [u32; 2],
    pub curve: LayerPlace,
    across: usize,
    /// By place on the photograph's grid of tiles.
    tiles: Vec<Option<Tile>>,
    bytes: Vec<u8>,
    /// The same laid small, for a picture of another size.
    small: Mutex<HashMap<[u32; 2], Arc<Small>>>,
}

/// Light times mask, and mask, averaged over each pixel's part of the whole.
#[derive(Debug)]
pub(crate) struct Small {
    size: [u32; 2],
    pixels: Vec<[f32; 4]>,
}

impl LayerPixels {
    /// Read and checked: a hole, a size that does not fit or a number that is
    /// none is refused, for a layer is never drawn as something else.
    pub fn parse(bytes: Vec<u8>) -> Result<Self> {
        let rest = bytes
            .strip_prefix(FIRST_LINE)
            .context("this is no layer of this Strehl")?;
        let end = rest.iter().take(MAX_HEAD).position(|b| *b == b'\n');
        let end = end.context("a layer without a head")?;
        let head: Head = serde_json::from_slice(&rest[..end]).context("a layer's head")?;
        let [w, h] = head.size;
        crate::image::image_samples(w, h)?;
        let (across, down) = (w.div_ceil(LAYER_TILE), h.div_ceil(LAYER_TILE));
        let mut tiles: Vec<Option<Tile>> = Vec::new();
        tiles.resize_with((across * down) as usize, || None);
        let mut at = FIRST_LINE.len() + end + 1;
        for (x, y, low, top, masked) in head.tiles {
            ensure!(
                x < across && y < down,
                "a layer's tile lies outside its picture"
            );
            ensure!(
                low.is_finite() && top.is_finite() && low <= top,
                "a layer's tile has no light"
            );
            let width = (w - x * LAYER_TILE).min(LAYER_TILE) as usize;
            let count = width * (h - y * LAYER_TILE).min(LAYER_TILE) as usize;
            let light = at;
            at += count * 6;
            let mask = masked.then_some(at);
            at += if masked { count * 2 } else { 0 };
            let tile = &mut tiles[(y * across + x) as usize];
            ensure!(tile.is_none(), "a layer's tile is there twice");
            *tile = Some(Tile {
                low,
                top,
                width,
                light,
                mask,
            });
        }
        ensure!(
            at == bytes.len(),
            "a layer's file is cut short, or has more than it says"
        );
        Ok(Self {
            size: head.size,
            curve: head.curve,
            across: across as usize,
            tiles,
            bytes,
            small: Mutex::default(),
        })
    }

    /// The file.
    pub fn bytes(&self) -> &[u8] {
        &self.bytes
    }

    fn number(&self, at: usize) -> f32 {
        f32::from(u16::from_le_bytes([self.bytes[at], self.bytes[at + 1]])) / 65535.0
    }

    /// The layer's light and its mask at a pixel; `None` where it has none.
    #[inline]
    pub fn at(&self, x: u32, y: u32) -> Option<([f32; 3], f32)> {
        let place = (y / LAYER_TILE) as usize * self.across + (x / LAYER_TILE) as usize;
        let tile = self.tiles.get(place)?.as_ref()?;
        let i = (y % LAYER_TILE) as usize * tile.width + (x % LAYER_TILE) as usize;
        let mask = tile.mask.map_or(1.0, |at| self.number(at + i * 2));
        if mask <= 0.0 {
            return None;
        }
        let light = std::array::from_fn(|c| {
            let q = self.number(tile.light + (i * 3 + c) * 2);
            match self.curve {
                LayerPlace::Before => tile.low + (tile.top - tile.low) * q * q,
                LayerPlace::After => q,
            }
        });
        Some((light, mask))
    }

    /// Has it any mask at a pixel?
    #[inline]
    pub fn covers(&self, x: u32, y: u32) -> bool {
        let place = (y / LAYER_TILE) as usize * self.across + (x / LAYER_TILE) as usize;
        let i = |t: &Tile| (y % LAYER_TILE) as usize * t.width + (x % LAYER_TILE) as usize;
        let tile = self.tiles.get(place).and_then(Option::as_ref);
        tile.is_some_and(|t| t.mask.is_none_or(|at| self.number(at + i(t) * 2) > 0.0))
    }

    /// The boxes of its tiles that hold any mask, as pixels: x0, y0, x1, y1.
    pub fn boxes(&self) -> impl Iterator<Item = [u32; 4]> + '_ {
        let there = self.tiles.iter().enumerate().filter(|(_, t)| t.is_some());
        there.map(|(i, _)| {
            let (x, y) = ((i % self.across) as u32, (i / self.across) as u32);
            let [w, h] = self.size;
            let (x, y) = (x * LAYER_TILE, y * LAYER_TILE);
            [x, y, (x + LAYER_TILE).min(w), (y + LAYER_TILE).min(h)]
        })
    }

    fn small(&self, size: [u32; 2]) -> Arc<Small> {
        use rayon::prelude::*;
        let mut small = self.small.lock().unwrap_or_else(|e| e.into_inner());
        if let Some(found) = small.get(&size) {
            return Arc::clone(found);
        }
        // The spans of `LinearImage::preview`, so that both show the same place.
        let span = |i: u32, side: usize| {
            let (i, from, to) = (
                u64::from(i),
                u64::from(self.size[side]),
                u64::from(size[side]),
            );
            let start = i * from / to;
            (start as u32, ((i + 1) * from / to).max(start + 1) as u32)
        };
        let mut pixels = vec![[0.0f32; 4]; size[0] as usize * size[1] as usize];
        let rows = pixels.par_chunks_mut(size[0].max(1) as usize).enumerate();
        rows.for_each(|(row, line)| {
            let (y0, y1) = span(row as u32, 1);
            for (col, out) in line.iter_mut().enumerate() {
                let (x0, x1) = span(col as u32, 0);
                let mut sum = [0.0f64; 4];
                for (light, mask) in
                    (y0..y1).flat_map(|y| (x0..x1).filter_map(move |x| self.at(x, y)))
                {
                    for c in 0..3 {
                        sum[c] += f64::from(light[c] * mask);
                    }
                    sum[3] += f64::from(mask);
                }
                let n = f64::from(x1 - x0) * f64::from(y1 - y0);
                *out = sum.map(|v| (v / n) as f32);
            }
        });
        let made = Arc::new(Small { size, pixels });
        if small.len() >= 6 {
            small.clear();
        }
        small.insert(size, Arc::clone(&made));
        made
    }

    /// The file of a layer whose every pixel `at` gives, tiles without a mask
    /// left out. The bench writes the same in Python.
    pub fn encode(
        size: [u32; 2],
        curve: LayerPlace,
        at: impl Fn(u32, u32) -> ([f32; 3], f32),
    ) -> Result<Vec<u8>> {
        let (mut tiles, mut body) = (Vec::new(), Vec::new());
        let code = |v: f32| ((v.clamp(0.0, 1.0) * 65535.0).round() as u16).to_le_bytes();
        for y0 in (0..size[1]).step_by(LAYER_TILE as usize) {
            for x0 in (0..size[0]).step_by(LAYER_TILE as usize) {
                let ys = y0..(y0 + LAYER_TILE).min(size[1]);
                let place =
                    ys.flat_map(|y| (x0..(x0 + LAYER_TILE).min(size[0])).map(move |x| (x, y)));
                let all: Vec<([f32; 3], f32)> = place.map(|(x, y)| at(x, y)).collect();
                if all.iter().all(|(_, mask)| *mask <= 0.0) {
                    continue;
                }
                ensure!(
                    all.iter()
                        .all(|(v, m)| m.is_finite() && v.iter().all(|v| v.is_finite())),
                    "a layer's light has a number that is none"
                );
                let lights = || all.iter().filter(|(_, m)| *m > 0.0).flat_map(|(v, _)| *v);
                let (low, top) = match curve {
                    LayerPlace::Before => (
                        lights().fold(f32::INFINITY, f32::min),
                        lights().fold(f32::NEG_INFINITY, f32::max),
                    ),
                    LayerPlace::After => (0.0, 1.0),
                };
                let masked = all.iter().any(|(_, m)| *m < 1.0);
                tiles.push((x0 / LAYER_TILE, y0 / LAYER_TILE, low, top, masked));
                for v in all.iter().flat_map(|(v, _)| *v) {
                    let v = if top > low {
                        (v - low) / (top - low)
                    } else {
                        0.0
                    };
                    body.extend(code(match curve {
                        LayerPlace::Before => v.max(0.0).sqrt(),
                        LayerPlace::After => v,
                    }));
                }
                if masked {
                    body.extend(all.iter().flat_map(|(_, m)| code(*m)));
                }
            }
        }
        let mut out = FIRST_LINE.to_vec();
        out.extend(serde_json::to_vec(&Head { size, curve, tiles })?);
        out.push(b'\n');
        out.extend(body);
        Ok(out)
    }
}

type Stamp = (u64, Option<SystemTime>);
/// Files that were read and are in use, by their fingerprint: 0.4 GB is not read
/// again for each step.
static READ: OnceLock<Mutex<Known>> = OnceLock::new();
type Known = HashMap<String, (Stamp, Weak<LayerPixels>)>;

/// The pixels under this fingerprint in the folder of a history, checked.
pub fn read_layer(folder: &Path, sha256: &str) -> Result<Arc<LayerPixels>> {
    ensure!(is_print(sha256), "this is no fingerprint");
    let path = folder.join(sha256);
    let file =
        std::fs::metadata(&path).context("its pixels are gone from beside the photograph")?;
    let stamp = (file.len(), file.modified().ok());
    let read = READ.get_or_init(Mutex::default);
    let known = read
        .lock()
        .unwrap_or_else(|e| e.into_inner())
        .get(sha256)
        .cloned();
    if let Some((was, pixels)) = known
        && was == stamp
        && let Some(pixels) = pixels.upgrade()
    {
        return Ok(pixels);
    }
    let bytes = std::fs::read(&path).context("its pixels cannot be read")?;
    let print: String = Sha256::digest(&bytes)
        .iter()
        .map(|b| format!("{b:02x}"))
        .collect();
    ensure!(print == sha256, "its pixels are not as they were kept");
    let pixels = Arc::new(LayerPixels::parse(bytes)?);
    let mut read = read.lock().unwrap_or_else(|e| e.into_inner());
    read.retain(|_, (_, pixels)| pixels.strong_count() > 0);
    read.insert(sha256.into(), (stamp, Arc::downgrade(&pixels)));
    Ok(pixels)
}

impl DevelopmentRecipe {
    /// Read the pixels that the layers name, from the folder of the photograph's
    /// history. `size`: of the picture they are for. What cannot be had says why.
    /// It reads files: never in a frame.
    pub fn read_layers(&mut self, folder: &Path, size: [u32; 2]) {
        for layer in &mut self.layers {
            let read = read_layer(folder, &layer.sha256).and_then(|pixels| {
                ensure!(
                    pixels.size == size,
                    "it was made for a picture of {} by {} pixels",
                    pixels.size[0],
                    pixels.size[1]
                );
                ensure!(
                    pixels.curve == layer.curve,
                    "its pixels are for the other side of the curve"
                );
                Ok(pixels)
            });
            layer.pixels = match read {
                Ok(pixels) => Held::Here(pixels),
                Err(why) => Held::Gone(format!("{why:#}")),
            };
        }
    }

    /// The number of these settings: 1 without a layer, 2 with one, 3 where one
    /// carries debts.
    pub fn number(&self) -> u32 {
        match self.layers.as_slice() {
            [] => 1,
            layers if layers.iter().any(|l| !l.owed.is_empty()) => SETTINGS_WITH_DEBTS,
            _ => SETTINGS_WITH_LAYERS,
        }
    }

    /// The same settings with their number.
    pub fn numbered(mut self) -> Self {
        self.version = self.number();
        self
    }

    /// The layers that are not drawn, each with its reason.
    pub fn layers_not_shown(&self) -> Vec<(String, String)> {
        let missing = self.layers.iter().filter_map(|layer| {
            let why = match &layer.pixels {
                Held::Here(_) => return None,
                Held::Gone(why) => why.clone(),
                Held::Unread => "its pixels were not read".into(),
            };
            Some((layer.called(), why))
        });
        missing.collect()
    }

    /// No picture leaves without a layer that its settings name.
    pub fn refuse_without_layers(&self, size: [u32; 2]) -> Result<()> {
        if let Some((layer, why)) = self.layers_not_shown().first() {
            bail!(
                "The layer of {layer} cannot be shown: {why}. Nothing is exported without it. Bring \
                 its file back, or switch the step off"
            );
        }
        for layer in &self.layers {
            ensure!(
                layer.here().is_some_and(|p| p.size == size),
                "The layer of {} was made for a picture of another size",
                layer.called()
            );
        }
        Ok(())
    }

    /// What the layers did to the light of a picture, each word once. HDR has none of
    /// those after the curve.
    pub fn layer_marks(&self, light: FileLight) -> Vec<String> {
        self.of_the_layers(light, |l| &l.marks)
    }

    /// What the layers in a picture owe: the marks of the renders that their light
    /// came from, and what is still to be checked of them.
    pub fn layer_debts(&self, light: FileLight) -> Vec<String> {
        self.of_the_layers(light, |l| &l.owed)
    }

    /// Both, as the picture itself says them: in words, without the lines.
    pub fn layer_words(&self, light: FileLight) -> Vec<String> {
        let mut all = self.layer_marks(light);
        all.extend(run_marks(&self.layer_debts(light)));
        all
    }

    fn of_the_layers(&self, light: FileLight, of: impl Fn(&Layer) -> &Vec<String>) -> Vec<String> {
        let layers = self.layers.iter();
        let layers = layers.filter(|l| light != FileLight::Hdr || l.curve == LayerPlace::Before);
        let mut all: Vec<String> = Vec::new();
        for word in layers.flat_map(of) {
            if !all.contains(word) {
                all.push(word.clone());
            }
        }
        all
    }

    fn drawn(&self, curve: LayerPlace) -> impl Iterator<Item = (&Layer, &Arc<LayerPixels>)> {
        let here = self.layers.iter().filter_map(|l| Some((l, l.here()?)));
        here.filter(move |(l, _)| l.curve == curve && l.strength > 0.0)
    }

    /// Is a layer drawn before the curve?
    pub(crate) fn has_layers_before(&self) -> bool {
        self.drawn(LayerPlace::Before).next().is_some()
    }

    fn after_the_curve(&self) -> Vec<String> {
        let after = self.drawn(LayerPlace::After);
        after.map(|(l, _)| l.called()).collect()
    }

    /// The layers that are nowhere in such a file, by name: those after the curve, for
    /// HDR has no place for them.
    pub fn layers_left_out(&self, light: FileLight) -> Vec<String> {
        match light {
            FileLight::Hdr => self.after_the_curve(),
            _ => Vec::new(),
        }
    }

    /// The layers that only the SDR picture of such a file has.
    pub fn layers_only_in_sdr(&self, light: FileLight) -> Vec<String> {
        match light {
            FileLight::Both => self.after_the_curve(),
            _ => Vec::new(),
        }
    }

    /// Either in a sentence, for whoever exports.
    pub fn left_out_in_words(&self, light: FileLight) -> Option<String> {
        let after = match light {
            FileLight::Sdr => return None,
            _ => self.after_the_curve(),
        };
        let (layer, is, lies) = match after.len() {
            0 => return None,
            1 => ("The layer", "is", "It lies"),
            _ => ("The layers", "are", "They lie"),
        };
        let where_it_is = match light {
            FileLight::Both => "in the SDR picture of this file and not in its HDR one",
            _ => "left out of the HDR file",
        };
        Some(format!(
            "{layer} of {} {is} {where_it_is}. {lies} after the curve, and HDR has no such values.",
            after.join(" and ")
        ))
    }
}

/// One layer ready for a picture of one size.
struct Laid {
    strength: f32,
    pixels: Arc<LayerPixels>,
    /// For a picture of another size than the layer's.
    small: Option<Arc<Small>>,
}

/// The layers of one side of the curve for a picture of one size, in their order.
/// Empty, it costs a look at its length.
#[derive(Default)]
pub(crate) struct Layers(Vec<Laid>);

impl Layers {
    #[inline]
    pub fn is_empty(&self) -> bool {
        self.0.is_empty()
    }

    pub fn new(recipe: &DevelopmentRecipe, curve: LayerPlace, size: [u32; 2]) -> Self {
        let laid = recipe.drawn(curve).map(|(layer, pixels)| Laid {
            strength: layer.strength,
            pixels: Arc::clone(pixels),
            small: (pixels.size != size).then(|| pixels.small(size)),
        });
        Self(laid.collect())
    }

    /// Is a pixel of that picture one that they are laid on?
    #[inline]
    pub fn covers(&self, x: u32, y: u32) -> bool {
        self.0.iter().any(|layer| match &layer.small {
            None => layer.pixels.covers(x, y),
            Some(small) => small.pixels[(y * small.size[0] + x) as usize][3] > 0.0,
        })
    }

    /// The part of a place (x0, y0, x1, y1) that lies within `halo` pixels of a layer, as
    /// one box. `size` is the picture's.
    pub fn reach(&self, place: [i64; 4], halo: i64, size: [u32; 2]) -> Option<[i64; 4]> {
        let near = self.0.iter().flat_map(|layer| {
            let own = layer.pixels.size;
            let scaled = move |v: u32, side: usize, up: bool| {
                let v = i64::from(v) * i64::from(size[side]);
                let of = i64::from(own[side]);
                if up { (v + of - 1) / of } else { v / of }
            };
            layer.pixels.boxes().filter_map(move |[x0, y0, x1, y1]| {
                let x = [scaled(x0, 0, false) - halo, scaled(x1, 0, true) + halo];
                let y = [scaled(y0, 1, false) - halo, scaled(y1, 1, true) + halo];
                let x = [x[0].max(place[0]), x[1].min(place[2])];
                let y = [y[0].max(place[1]), y[1].min(place[3])];
                (x[0] < x[1] && y[0] < y[1]).then_some([x[0], y[0], x[1], y[1]])
            })
        });
        near.reduce(|a, b| {
            [
                a[0].min(b[0]),
                a[1].min(b[1]),
                a[2].max(b[2]),
                a[3].max(b[3]),
            ]
        })
    }

    /// Lay them over the value at a pixel of that picture.
    #[inline]
    pub fn over(&self, mut v: [f32; 3], x: u32, y: u32) -> [f32; 3] {
        for layer in &self.0 {
            match &layer.small {
                None => {
                    if let Some((light, mask)) = layer.pixels.at(x, y) {
                        let a = mask * layer.strength;
                        v = std::array::from_fn(|c| {
                            if a >= 1.0 {
                                light[c]
                            } else {
                                v[c] + (light[c] - v[c]) * a
                            }
                        });
                    }
                }
                Some(small) => {
                    let p = small.pixels[(y * small.size[0] + x) as usize];
                    if p[3] > 0.0 {
                        v = std::array::from_fn(|c| v[c] + (p[c] - v[c] * p[3]) * layer.strength);
                    }
                }
            }
        }
        v
    }

    /// The same for a display value at a place between pixels: `uv` are fractions
    /// of the picture. `space`: whose sRGB-coded value `v` is.
    pub fn over_display(&self, mut v: [f32; 3], uv: [f32; 2], space: OutputColorSpace) -> [f32; 3] {
        for layer in &self.0 {
            let size = layer.small.as_ref().map_or(layer.pixels.size, |s| s.size);
            let (light, mask) = layer.between(uv, size);
            let a = mask * layer.strength;
            if a <= 0.0 {
                continue;
            }
            // `light` is its light times its mask.
            let light = in_space(light.map(|c| c / mask), space);
            v = std::array::from_fn(|c| {
                if a >= 1.0 {
                    light[c]
                } else {
                    v[c] + (light[c] - v[c]) * a
                }
            });
        }
        v
    }
}

/// An sRGB value as the sRGB-coded one of the same colour in `space`.
fn in_space(v: [f32; 3], space: OutputColorSpace) -> [f32; 3] {
    if space == OutputColorSpace::Srgb {
        return v;
    }
    let linear = space.convert_from_linear_srgb(v.map(crate::color::decode_srgb));
    linear.map(|v| crate::image::srgb_encode(v.clamp(0.0, 1.0)))
}

impl Laid {
    fn pixel(&self, x: i64, y: i64, size: [u32; 2]) -> [f32; 4] {
        let x = x.clamp(0, i64::from(size[0]) - 1) as u32;
        let y = y.clamp(0, i64::from(size[1]) - 1) as u32;
        match &self.small {
            Some(small) => small.pixels[(y * size[0] + x) as usize],
            None => match self.pixels.at(x, y) {
                Some(([r, g, b], m)) => [r * m, g * m, b * m, m],
                None => [0.0; 4],
            },
        }
    }

    /// Light times mask, and mask: a pixel's own at its middle, and between the
    /// middles by their nearness.
    fn between(&self, uv: [f32; 2], size: [u32; 2]) -> ([f32; 3], f32) {
        let p: [f64; 2] = std::array::from_fn(|i| f64::from(uv[i]) * f64::from(size[i]) - 0.5);
        let near = p.map(f64::round);
        // A 32-bit fraction of 9504 pixels is within a thousandth of a pixel.
        let q = if (0..2).all(|i| (p[i] - near[i]).abs() < 0.01) {
            self.pixel(near[0] as i64, near[1] as i64, size)
        } else {
            let (x, y) = (p[0].floor(), p[1].floor());
            let (fx, fy) = ((p[0] - x) as f32, (p[1] - y) as f32);
            let at = |i: i64, j: i64| self.pixel(x as i64 + i, y as i64 + j, size);
            let (a, b, c, d) = (at(0, 0), at(1, 0), at(0, 1), at(1, 1));
            std::array::from_fn(|i| {
                (a[i] * (1.0 - fx) + b[i] * fx) * (1.0 - fy) + (c[i] * (1.0 - fx) + d[i] * fx) * fy
            })
        };
        ([q[0], q[1], q[2]], q[3])
    }
}

#[cfg(test)]
#[path = "layers-tests.rs"]
mod tests;
