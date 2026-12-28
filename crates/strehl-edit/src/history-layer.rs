//! A layer as a step: light that somebody computed, with its mask, its marks and
//! its pixels under their fingerprint. In the settings it is one change, so its
//! undo, versions, limits and holds are those of every other step.
use super::*;
use crate::library_keeps::write_over;
use crate::{Layer, LayerPixels, LayerPlace, read_layer};

/// The kind of a step that lays a layer.
pub const LAYER: &str = "layer";

/// Where the line of a step says which settings file it wrote, by its SHA-256.
const WROTE: &str = "settings_file";

/// The settings file that a step has written, and what lay there: it is put back if
/// the step's line cannot be written.
#[derive(Default)]
pub(super) struct Named(Option<Written>);

struct Written {
    path: PathBuf,
    before: Option<Vec<u8>>,
    text: Vec<u8>,
}

/// A layer that is to be laid.
#[derive(Debug, Clone, Default)]
pub struct NewLayer {
    /// Its pixels, as [`LayerPixels`] has them. The history keeps a copy.
    pub file: PathBuf,
    /// 0 to 1, over its mask.
    pub strength: f32,
    /// Words of [`Mark`]. None is *not declared*.
    pub marks: Vec<String>,
    /// What else its maker says of it.
    pub what: Value,
    /// Of the renders that other light in it came from: see [`Layer::owed`].
    pub owed: Vec<String>,
    /// The picture's own light that it was reckoned from.
    pub reads: Reads,
}

/// What of the photograph itself the maker of a layer looked at. If that changes, the
/// layer's pixels still show what was.
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Reads {
    /// Its pixels stand for themselves.
    #[default]
    Nothing,
    /// The light before the curve with the layers beneath it.
    Beneath,
    /// The finished picture beneath it.
    Picture,
}

/// Where a line keeps which steps its layer was reckoned over.
const OVER: &str = "over";
/// How far round itself, in pixels, it looked.
const MARGIN: &str = "margin";
/// How Strehl signs a layer that the settings file names and no line does.
const NOT_WRITTEN_DOWN: &str = "a layer that was not written down";
/// Settings that are no light of the picture.
const NO_LIGHT: [&str; 4] = ["/hdr", "/crop", "/plate", "/scale_bar"];

/// Is it a word that a layer may say of its light? None is the camera's own, and a word
/// that this build does not know is no word.
fn is_a_word(mark: &str) -> bool {
    Mark::of(mark).word() == mark && Mark::of(mark) != Mark::Captured
}

impl Line {
    /// The layer that this line lays, if it is as [`History::layer`] writes it.
    pub(super) fn as_layer(&self) -> Option<Layer> {
        let [change] = self.changes.as_slice() else {
            return None;
        };
        let [file] = self.files.as_slice() else {
            return None;
        };
        let layer: Layer = serde_json::from_value(change.now.clone()?).ok()?;
        let own = self.is("step") && self.kind == LAYER && change.was.is_none();
        let named = layer.id == self.n.to_string() && change.at == format!("/layers/{}", self.n);
        let same = layer.sha256 == file.sha256 && layer.marks == self.marks;
        let same = same && (layer.owed.is_empty() || self.needs >= Some(4));
        let said = layer.validate().is_ok() && layer.marks.iter().all(|m| is_a_word(m));
        (own && named && same && said && self.place.is_some()).then_some(layer)
    }

    pub(super) fn layer_in_words(&self) -> String {
        let now = self.changes.first().and_then(|c| c.now.clone());
        let Some(layer) = now.and_then(|v| serde_json::from_value::<Layer>(v).ok()) else {
            return "a layer".into();
        };
        let called = match self.name.is_empty() {
            true => String::new(),
            false => format!("\u{201c}{}\u{201d}: ", self.name),
        };
        let place = match layer.curve {
            LayerPlace::Before => "before the curve",
            LayerPlace::After => "after the curve, left out in HDR",
        };
        let strength = match layer.strength {
            1.0 => String::new(),
            s => format!(", at {:.0} %", s * 100.0),
        };
        format!(
            "{called}a layer, {}{}, {place}{strength}",
            layer.marks.join(" and "),
            crate::run_marks(&layer.owed)
                .iter()
                .map(|m| format!(", {m}"))
                .collect::<String>()
        )
    }
}

/// Of the layers of settings that no history stands beside: those whose file is
/// here and whose words are known, each with its name; and the others, each with what
/// is wrong.
pub(super) fn that_can_be_had(
    edits: &Path,
    layers: Vec<Layer>,
) -> (Vec<(NewLayer, String)>, Vec<String>) {
    let size = Whose::file_beside(edits).and_then(|p| crate::image::picture_size(&p).ok());
    let folder = history_files_path(edits);
    let (mut here, mut gone) = (Vec::new(), Vec::new());
    for layer in layers {
        let pixels = read_layer(&folder, &layer.sha256);
        if let Some(word) = layer.marks.iter().find(|m| !is_a_word(m)) {
            gone.push(format!(
                "{} (\u{201c}{word}\u{201d} is no mark of a layer)",
                layer.called()
            ));
        } else if pixels.is_ok_and(|p| Some(p.size) == size && p.curve == layer.curve) {
            let new = NewLayer {
                file: folder.join(&layer.sha256),
                strength: layer.strength,
                marks: layer.marks.clone(),
                owed: layer.owed.clone(),
                ..NewLayer::default()
            };
            here.push((new, layer.name));
        } else {
            gone.push(format!(
                "{} (its pixels are not here, or not this photograph's)",
                layer.called()
            ));
        }
    }
    (here, gone)
}

impl History {
    /// Read what the layers of `settings` name, for the picture that this history
    /// is for. It reads files: never in a frame, and never under the lock.
    pub fn read_layers(&self, settings: &mut DevelopmentRecipe) {
        if settings.layers.is_empty() {
            return;
        }
        let picture = match self.master() {
            Master::At(file) => Some(file),
            _ => Whose::file_beside(&self.edits),
        };
        let size = picture.and_then(|p| crate::image::picture_size(&p).ok());
        settings.read_layers(&self.files, size.unwrap_or_default());
    }

    /// Lay a layer. The file is read and checked first: it is for the photograph
    /// that lies here, at its size, and what its mask covers is how far it reaches.
    ///
    /// The settings file names it in the same step, under the same lock. A build that
    /// keeps no history goes by that file alone, and stops at its number.
    pub fn layer(&mut self, by: &Author, new: &NewLayer, say: &Say) -> Result<Done> {
        let by_whom = by;
        if let Some(why) = self.read_only() {
            bail!("{why}");
        }
        if let Some(word) = new.marks.iter().find(|m| !is_a_word(m)) {
            let words: Vec<&str> = Mark::ALL[1..].iter().map(|m| m.word()).collect();
            bail!(
                "\u{201c}{word}\u{201d} is no mark of a layer. There are: {}",
                words.join(", ")
            );
        }
        let mut marks = new.marks.clone();
        marks.dedup();
        if marks.is_empty() {
            marks.push(Mark::NotDeclared.word().into());
        }
        let picture = Whose::file_beside(&self.edits);
        let picture = picture.context("no photograph lies beside this history")?;
        let size = crate::image::picture_size(&picture);
        let size = size.with_context(|| format!("reading the size of {}", picture.display()))?;
        let frozen = self.freeze(&new.file)?;
        let pixels = read_layer(&self.files, &frozen.sha256)?;
        ensure!(
            pixels.size == size,
            "this layer is of {} by {} pixels, and the photograph is of {} by {}",
            pixels.size[0],
            pixels.size[1],
            size[0],
            size[1]
        );
        let place = covers(&pixels);
        ensure!(
            place.is_some(),
            "this layer's mask is empty: it would change nothing"
        );
        self.add_naming(|h, file| {
            let by = h.signed(by)?;
            h.branch_known(say.on)?;
            let n = h.last() + 1;
            let mut line = Line::new(&by, "step");
            line.kind = LAYER.into();
            h.tell(&mut line, say)?;
            line.what = (!new.what.is_null()).then(|| new.what.clone());
            line.place = place;
            let mut owed = new.owed.clone();
            if new.reads != Reads::Nothing {
                h.reads_from(&mut line, n, new.reads, say.on, (&mut marks, &mut owed));
            }
            let layer = Layer {
                id: n.to_string(),
                name: line.name.clone(),
                sha256: frozen.sha256.clone(),
                curve: pixels.curve,
                strength: new.strength,
                marks: marks.clone(),
                owed,
                pixels: Default::default(),
            };
            layer.validate()?;
            line.marks = marks;
            line.files = vec![frozen];
            line.changes = vec![Change {
                at: format!("/layers/{n}"),
                was: None,
                now: Some(serde_json::from_slice(&serde_json::to_vec(&layer)?)?),
            }];
            line.needs = needs(&line.changes);
            let seen = h.saw(say.seen, &say.seen_check)?;
            line.seen = Some(seen);
            let on = h.standing(say.on, u64::MAX, &[]);
            let (now, waits) = h.lay(&on);
            let mut next = now.clone();
            next.apply(&line.changes[0]);
            let after = next.recipe()?;
            if by.is_agent() {
                let far = h.layer_reach(&line, &after).into_iter().collect();
                if let Some(why) = h.held((&now, &on), (&now, &on), far)? {
                    return Ok(h.refusal(line, why));
                }
            }
            // A history that begins on settings with layers finds them in the file.
            if say.on == 0 && *by_whom != Author::strehl(BEGUN_WITH) {
                h.name_the_layers(&after.layers, &mut line, file)?;
            }
            Ok((
                vec![line],
                Ok(Done {
                    unseen: h.others(&by, say.on, seen),
                    author: by.name,
                    lines: vec![n],
                    waits,
                    ..Done::default()
                }),
            ))
        })
    }

    /// [`Self::add`], for a step that may write the settings file as well.
    pub(super) fn add_naming(
        &mut self,
        make: impl FnOnce(&Self, &mut Named) -> Made,
    ) -> Result<Done> {
        let mut file = Named::default();
        let done = self.add(|h| make(h, &mut file));
        // Its line could not be written: no more is the file's new text.
        if let Some(Written { path, before, text }) = file.0.filter(|_| done.is_err())
            && std::fs::read(&path).is_ok_and(|now| now == text)
        {
            let _ = match before {
                Some(bytes) => write_over(&path, &bytes),
                None => std::fs::remove_file(&path).map_err(Into::into),
            };
        }
        done
    }

    /// Put `layers`, and with them their number, into the settings file as it lies
    /// there, if it names others; all else in it stays. `line` says that it did. What
    /// layers a file names is no hand's word on them, so no line has to speak of it.
    pub(super) fn name_the_layers(
        &self,
        layers: &[Layer],
        line: &mut Line,
        file: &mut Named,
    ) -> Result<()> {
        let before = match std::fs::read(&self.edits) {
            Err(error) if error.kind() == std::io::ErrorKind::NotFound => None,
            bytes => Some(bytes.with_context(|| format!("reading {}", self.edits.display()))?),
        };
        let mut now: DevelopmentRecipe = match &before {
            Some(bytes) => serde_json::from_slice(bytes)
                .with_context(|| format!("reading {}", self.edits.display()))?,
            None if layers.is_empty() => return Ok(()),
            // The first settings file of this photograph.
            None => {
                let now = self.lay(&self.on_disk()).0.recipe()?;
                ensure!(
                    now.ground_spots.is_empty()
                        && now.key_areas.is_empty()
                        && now.plate.is_none()
                        && now.relief == 0.0,
                    "This photograph has no settings file yet, and its history has settings that lie in \
                     files of their own. Open it once in Strehl and save it. Nothing was changed"
                );
                now
            }
        };
        if now.layers == layers {
            return Ok(());
        }
        // Another hand's edits in this file that no line has yet: they stay in it, and
        // an open window is not told that the file is this history's own.
        let ours = match read_settings(&self.edits)? {
            None => true,
            Some(there) => {
                let same = |stood: &Settings| -> Result<bool> {
                    Ok(stood
                        .changes_but_layers(&there, self.last() + 1)?
                        .is_empty())
                };
                same(&self.now(0).0)?
                    || same(&self.lay(&self.on_disk()).0)?
                    || self.saved_after(&there)?.is_some()
            }
        };
        now.layers = layers.to_vec();
        let now = now.numbered();
        now.validate()?;
        let text = serde_json::to_vec_pretty(&now)?;
        ensure!(
            text.len() <= 2 * 1024 * 1024,
            "with this the settings are larger than the 2 MiB that Strehl reads. Nothing was changed"
        );
        write_over(&self.edits, &text)?;
        let mut what = match line.what.take() {
            Some(Value::Object(what)) => what,
            Some(other) => [("said".to_owned(), other)].into_iter().collect(),
            None => Default::default(),
        };
        if ours {
            what.insert(WROTE.into(), hex(&Sha256::digest(&text)).into());
        }
        file.0 = Some(Written {
            path: self.edits.clone(),
            before,
            text,
        });
        if !what.is_empty() {
            line.what = Some(what.into());
        }
        Ok(())
    }

    /// Did a step of this history write the settings file with these bytes? Then all
    /// that is in it stands in the lines, and whoever has the history may go over it.
    pub fn wrote_the_settings(&self, sha256: &str) -> bool {
        let mut whats = self.lines.iter().filter_map(|l| l.what.as_ref());
        whats.any(|w| w.get(WROTE).and_then(Value::as_str) == Some(sha256))
    }

    /// How far a step of a layer reaches in these settings; `None` for any other.
    pub(super) fn layer_reach(&self, line: &Line, settings: &DevelopmentRecipe) -> Option<Reach> {
        if line.kind != LAYER || line.changes.is_empty() {
            return None;
        }
        let Some(place) = &line.place else {
            return Some(Reach::Everywhere);
        };
        let now = line.changes[0].now.as_ref();
        let before = now.is_none_or(|l| l["curve"] != "after");
        // As for a cover: Relief measures the whole picture, and the black key reads
        // round about.
        Some(match before {
            true if settings.relief > 0.0 => Reach::Everywhere,
            true if settings.backdrop.is_some_and(|b| b.enabled) => {
                Reach::Part(place.cells().wider(3))
            }
            true => Reach::Part(place.cells().wider(1)),
            false => Reach::Part(place.cells()),
        })
    }

    /// The layers that are on and that a layer at `place` lies over or beside, as far
    /// as its maker looked.
    fn near(&self, line: &Line, margin: u64) -> impl Fn(&Line) -> bool {
        let size =
            Whose::file_beside(&self.edits).and_then(|p| crate::image::picture_size(&p).ok());
        let far = size
            .unwrap_or([1, 1])
            .map(|n| margin as f32 / n.max(1) as f32);
        let own = line.place.as_ref().map(Place::bounds);
        move |other| match (own, other.place.as_ref().map(Place::bounds)) {
            (Some(a), Some(b)) => {
                (0..2).all(|i| b[i] < a[i + 2] + far[i] && a[i] - far[i] < b[i + 2])
            }
            _ => true,
        }
    }

    /// The steps that made the light which the layer of `line` was reckoned from, as
    /// they are on now.
    fn made_beneath(&self, line: &Line, n: u64, reads: Reads, on: u64) -> Vec<u64> {
        let what = line.what.as_ref();
        let margin = what.and_then(|w| w.get(MARGIN)?.as_u64()).unwrap_or(0);
        let near = self.near(line, margin);
        let after = |l: &Line| {
            let now = l.changes.first().and_then(|c| c.now.as_ref());
            now.is_some_and(|v| v["curve"] == "after")
        };
        let counts = |l: &&Line| match (l.kind.as_str(), reads) {
            _ if l.n == n || l.changes.is_empty() => false,
            (LAYER, Reads::Beneath) => l.n < n && !after(l) && near(l),
            (LAYER, _) => !(after(l) && l.n > n) && near(l),
            (_, Reads::Picture) => {
                let other = |c: &Change| NO_LIGHT.iter().any(|p| c.at.starts_with(p));
                !l.changes.iter().all(other)
            }
            _ => false,
        };
        let on = self.steps_on(on);
        let lines = on.iter().filter_map(|n| self.line(*n).ok());
        lines.filter(counts).map(|l| l.n).collect()
    }

    /// Write into a new line what its layer was reckoned from, and let the layer carry
    /// the marks and debts of the layers that it read: their light is in it for good.
    fn reads_from(
        &self,
        line: &mut Line,
        n: u64,
        reads: Reads,
        on: u64,
        (marks, owed): (&mut Vec<String>, &mut Vec<String>),
    ) {
        let over = self.made_beneath(line, n, reads, on);
        for read in over.iter().filter_map(|n| self.line(*n).ok()?.as_layer()) {
            for (own, its) in [(&mut *marks, read.marks), (&mut *owed, read.owed)] {
                let new: Vec<String> = its.into_iter().filter(|w| !own.contains(w)).collect();
                own.extend(new);
            }
        }
        let mut what = match line.what.take() {
            Some(Value::Object(what)) => what,
            Some(other) => [("said".to_owned(), other)].into_iter().collect(),
            None => Default::default(),
        };
        let read = if reads == Reads::Picture {
            "picture"
        } else {
            "beneath"
        };
        what.insert("reads".into(), read.into());
        what.insert(OVER.into(), over.into());
        line.what = Some(what.into());
    }

    /// The layers that are on and still show what is not so any more, each with the
    /// steps under it that went, came or came back since it was reckoned.
    pub fn layers_out_of_date(&self, on: u64) -> Vec<(u64, Vec<u64>)> {
        let steps = self.steps_on(on);
        let lines = steps.iter().filter_map(|n| self.line(*n).ok());
        let found = lines.filter(|l| l.kind == LAYER).filter_map(|line| {
            let what = line.what.as_ref()?;
            let reads = serde_json::from_value(what.get("reads")?.clone()).ok()?;
            let was: Vec<u64> = serde_json::from_value(what.get(OVER)?.clone()).ok()?;
            let now = self.made_beneath(line, line.n, reads, on);
            let gone = was.iter().filter(|n| !now.contains(n));
            let come = now.iter().filter(|n| !was.contains(n));
            let mut other: Vec<u64> = gone.chain(come).copied().collect();
            other.sort_unstable();
            (!other.is_empty()).then_some((line.n, other))
        });
        found.collect()
    }

    /// The layers that the settings file names and that no line has ever laid: the program
    /// ended after the one and before the other.
    pub(super) fn never_written_down(&self, found: &DevelopmentRecipe) -> Vec<Layer> {
        if self.as_before || found.layers.is_empty() {
            return Vec::new();
        }
        // Also one that was refused, or that somebody wrote by hand: that has its word.
        let known: HashSet<&str> = self
            .lines
            .iter()
            .flat_map(|l| l.files.iter().map(|f| f.sha256.as_str()))
            .collect();
        let new = found
            .layers
            .iter()
            .filter(|l| !known.contains(l.sha256.as_str()));
        new.cloned().collect()
    }

    /// Lay them: each was asked for and held against what is held, and its pixels are here.
    pub(super) fn write_down(&mut self, layers: Vec<Layer>) {
        if layers.is_empty() {
            return;
        }
        let mut told = Vec::new();
        self.lay_again(layers, NOT_WRITTEN_DOWN, &mut told);
        let told = told.join(". ");
        self.noticed.push(format!(
            "the settings file names a layer that no line has, as when a program ends in the middle of \
             it: {told}"
        ));
    }

    /// The layers that are on and were laid before the stack was merged again: their
    /// light is of the picture before.
    pub fn layers_of_an_earlier_master(&self) -> Vec<u64> {
        let on = self.steps_on(0);
        let of = |kind: &str| {
            let lines = on.iter().filter_map(|n| self.line(*n).ok());
            lines
                .filter(|l| l.kind == kind)
                .map(|l| l.n)
                .collect::<Vec<_>>()
        };
        let last = of(MERGE).last().copied().unwrap_or_default();
        let last = last.max(self.new_render_from().unwrap_or_default());
        of(LAYER).into_iter().filter(|n| *n < last).collect()
    }

    /// A line that names a layer counts only as its own call writes it.
    pub(super) fn look_at_layers(&mut self) {
        let names = |l: &&Line| l.changes.iter().any(settings::is_of_layers);
        let other = self.lines.iter().filter(names).filter(|l| !l.is("try"));
        let other = other.filter(|l| self.by_hand.contains(&l.n) || l.as_layer().is_none());
        let other: Vec<u64> = other.map(|l| l.n).collect();
        if !other.is_empty() {
            self.noticed.push(format!(
                "a layer that its own call did not write ({}): it is not laid",
                listed(&other)
            ));
        }
        self.no_layers = other.into_iter().collect();
        let first = self.lines.first().filter(|l| l.n == 0);
        if let Some(why) = first.map(|l| &l.why).filter(|w| {
            let begins = [LEFT_OUT_BEGINS, render::NOT_ALONG, spare::GONE];
            begins.iter().any(|b| w.starts_with(b))
        }) {
            self.noticed.push(why.clone());
        }
        let place = self.lines.iter().rfind(|l| l.is("photograph"));
        if let Some((_, what)) = place.and_then(|l| l.why.split_once(NOT_ALL)) {
            self.noticed.push(format!("{NOT_ALL}{what}"));
        }
    }

    /// The layers that are on, where the settings file has none. Each step that turns one
    /// writes the file ([`Self::name_the_layers`]), so another program wrote it since.
    pub(super) fn lost_layers(&self, found: &DevelopmentRecipe) -> Result<Vec<String>> {
        if !found.layers.is_empty() {
            return Ok(Vec::new());
        }
        let on = self.now(0).0.recipe()?.layers;
        Ok(on.iter().map(crate::Layer::called).collect())
    }

    /// Say so, and take back the word that this library's desktops keep layers: once for
    /// the settings `found`, for a person may have said it again since.
    pub(super) fn say_that_layers_were_lost(&mut self, lost: &[String], found: &str) {
        if lost.is_empty() {
            return;
        }
        let said = format!(
            "an older Strehl, or another program, wrote the settings without the layer of {}. It \
             stays on here. A picture that was exported there does not have it, and no layer is \
             laid in this library until a person allows it again",
            lost.join(" and ")
        );
        if !self.noticed.contains(&said) {
            self.noticed.push(said);
        }
        let photo = self.edits.file_name().unwrap_or_default().to_string_lossy();
        let why = format!("something wrote {photo} without its layer");
        let _ = crate::library_keeps::take_the_word_back(&self.edits, &why, found);
    }
}

/// The cells of the picture that a layer's mask touches.
fn covers(pixels: &LayerPixels) -> Option<Place> {
    let [w, h] = pixels.size.map(|n| n as usize);
    let mut rows: Vec<Vec<bool>> = vec![vec![false; GRID]; GRID];
    for [x0, y0, x1, y1] in pixels.boxes() {
        for y in y0..y1 {
            let row = &mut rows[y as usize * GRID / h];
            for x in x0..x1 {
                let cell = &mut row[x as usize * GRID / w];
                *cell = *cell || pixels.covers(x, y);
            }
        }
    }
    let mut runs = Vec::new();
    for (y, row) in rows.iter().enumerate() {
        let mut x = 0;
        while x < GRID {
            let end = (x..GRID).find(|i| row[*i] != row[x]).unwrap_or(GRID);
            if row[x] {
                runs.push([y as u16, x as u16, end as u16]);
            }
            x = end;
        }
    }
    (!runs.is_empty()).then_some(Place::Cells(runs))
}
