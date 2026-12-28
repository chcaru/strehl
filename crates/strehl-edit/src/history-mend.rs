//! Shutting out the lines of a history that are damaged, so that the others go on.
//!
//! A damaged line closes the whole history: nobody knows what it did. That is right
//! until its person has seen it, and wrong for good: one bad line would lose all the
//! others. So a person, and nobody else, may shut it out:
//!
//! - The file as it was is kept beside it, whole, under another name.
//! - A damaged line that the second copy still has (`history-spare.rs`) is put back.
//! - Every other one is replaced by a `cut` line of the same number, and the chain of
//!   checks goes on over it. The lines that are whole stay byte for byte.
//! - The photograph then stands as its settings file has it. What the lines that are
//!   left would give otherwise, since a step or an undo is gone, is one step more.
//!
//! A line that a newer Strehl wrote is not damaged, and is not shut out. Neither is line
//! 0: without the settings that it began with, no step says what the picture was.
use super::layer::that_can_be_had;
use super::read::{as_written, own_check};
use super::spare::lines_of;
use super::*;

/// How Strehl signs a layer that it lays again, since the line that laid it is damaged.
const SHUT_OUT: &str = "shutting out a damaged line";
/// The step that puts back what stood, and nobody can say any more who did it.
const STOOD: &str = "as it stood before a damaged line was shut out, nobody knows by whom";

/// What has no number of its own.
const A_PIECE: &str = "a piece";

/// A line that does not read, or the second one of its number.
#[derive(Debug, Clone)]
pub(super) struct Damage {
    pub range: std::ops::Range<usize>,
    /// The number, where it can be read.
    pub n: Option<u64>,
    /// The first number that is free there, and the number of the next line that reads.
    pub free: u64,
    pub next: Option<u64>,
    /// Another line has this number already.
    pub second: bool,
    /// A newer Strehl wrote it: it is whole, and only not known here.
    pub newer: bool,
}

/// What came of shutting out.
#[derive(Debug, Clone, Default, PartialEq, Serialize)]
pub struct ShutOut {
    /// The numbers that were cut. A piece that was no line of its own has none.
    pub lines: Vec<u64>,
    /// The numbers whose line is back, from the second copy.
    pub put_back: Vec<u64>,
    /// The name of the file, beside the history, that has all of it as it was.
    pub kept_as: String,
    /// What the person has to know, a sentence each.
    pub said: Vec<String>,
}

/// What a damaged line was, as far as its text says so.
fn act_of(text: &[u8]) -> Option<&'static str> {
    let has = |act: &&str| {
        let word = format!("\"do\":\"{act}\"");
        text.windows(word.len()).any(|w| w == word.as_bytes())
    };
    ACTS.into_iter().find(has)
}

impl History {
    /// Is it closed for damaged lines alone, and can they be shut out?
    pub fn can_shut_out(&self) -> bool {
        self.not_shut_out().is_none()
    }

    fn not_shut_out(&self) -> Option<&'static str> {
        if self.closed.is_none() {
            return Some("No line of this history is damaged. Nothing was changed");
        }
        if self.damage.iter().any(|d| d.newer) {
            return Some(
                "A newer Strehl wrote a line of this history. That line is not damaged, so it is \
                 not shut out: open the photograph with that Strehl. Nothing was changed",
            );
        }
        if self.base.is_none() {
            return Some(
                "The settings that this history began with cannot be read (line 0). Without them \
                 no step says what the picture was, so this line cannot be shut out. Nothing was \
                 changed",
            );
        }
        self.damage
            .is_empty()
            .then_some("No damaged line was found in this history. Nothing was changed")
    }

    /// Shut out every damaged line. Only a person's: a hold or a limit may have stood in
    /// it. `settings` reads what the photograph's settings file has, under the lock.
    pub fn shut_out(
        &mut self,
        by: &Author,
        settings: impl FnOnce() -> Result<Option<DevelopmentRecipe>>,
    ) -> Result<ShutOut> {
        ensure!(
            by.kind == Hand::Person,
            "only a person shuts out a damaged line: a hold or a limit of theirs may have stood \
             in it. They do it in Develop, under the words that say it, or with strehl-history \
             --person. Nothing was changed"
        );
        let mut file = OpenOptions::new()
            .read(true)
            .write(true)
            .open(&self.path)
            .with_context(|| format!("opening {}", self.path.display()))?;
        locked(&file, File::try_lock)?;
        let was = whole(&mut file)?;
        self.read_in(&was);
        let mut done = ShutOut::default();
        let mut bytes = was.clone();
        // A second look finds what a first one could not tell apart.
        for _ in 0..8 {
            if let Some(why) = self.not_shut_out() {
                bail!("{why}");
            }
            bytes = self.without_damage(&bytes, by, &mut done)?;
            self.read_in(&bytes);
            if self.closed.is_none() {
                break;
            }
        }
        if let Some(why) = &self.closed {
            bail!("{why}. Its damaged lines could not be shut out, and nothing was changed");
        }
        let mut layers = Vec::new();
        if let Some(settings) = settings()? {
            let more = self.as_the_file_has_it(by, &settings, &mut done)?;
            let mut text = Vec::new();
            // A line that a power cut left unfinished stays one: no line end without a line.
            if !more.is_empty() && bytes.last().is_some_and(|b| *b != b'\n') {
                text.push(b'\n');
            }
            let mut prev = self.links.last().cloned().unwrap_or_default();
            for mut line in more {
                line.prev = prev;
                sane(&line)?;
                text.extend_from_slice(&written(&mut line)?);
                text.push(b'\n');
                prev = line.check;
            }
            bytes.extend_from_slice(&text);
            self.read_in(&bytes);
            let here = self.now(0).0.recipe()?.layers;
            layers = settings.layers;
            layers.retain(|l| !here.iter().any(|h| h.id == l.id && h.sha256 == l.sha256));
        } else {
            done.said
                .push("No settings file lies beside it: what stands is what the lines give".into());
        }
        done.kept_as = self.keep_as_it_was(&was)?;
        let put = |file: &mut File, bytes: &[u8]| -> std::io::Result<()> {
            file.seek(SeekFrom::Start(0))?;
            file.write_all(bytes)?;
            file.set_len(bytes.len() as u64)?;
            file.sync_all()
        };
        if let Err(error) = put(&mut file, &bytes) {
            let _ = put(&mut file, &was);
            return Err(error).with_context(|| {
                format!("writing the history. As it was, it is in {}", done.kept_as)
            });
        }
        if let Some(aside) = self.copy_what_is_mended(&bytes)? {
            done.said.push(format!(
                "what the second copy had besides is kept in {aside}"
            ));
        }
        drop(file);
        self.lay_again(layers, SHUT_OUT, &mut done.said);
        Ok(done)
    }

    /// These bytes in the place of what was read, for the same asker.
    fn read_in(&mut self, bytes: &[u8]) {
        let as_before = self.as_before;
        *self = Self::read(&self.edits, bytes);
        self.as_before = as_before;
    }

    /// The file with a `cut` line in the place of each damaged one.
    pub(super) fn without_damage(
        &self,
        bytes: &[u8],
        by: &Author,
        done: &mut ShutOut,
    ) -> Result<Vec<u8>> {
        let mut damage = self.damage.clone();
        damage.sort_by_key(|d| (d.range.start, d.second));
        damage.dedup_by_key(|d| d.range.start);
        let spare = std::fs::read(history_spare_path(&self.edits)).unwrap_or_default();
        let now = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .map_or(0, |t| t.as_secs());
        let mut out = Vec::with_capacity(bytes.len());
        let (mut at, mut free) = (0, 0);
        // The last line that was cut, and what the next one names as the one before it.
        let mut cut: Option<(u64, String)> = None;
        for (i, here) in damage.iter().enumerate() {
            let text = &bytes[here.range.clone()];
            out.extend_from_slice(&bytes[at..here.range.start]);
            at = here.range.end;
            free = free.max(here.free);
            let end = here.next.unwrap_or(u64::MAX);
            let after = damage.get(i + 1).filter(|d| d.next == here.next);
            let number = match here.n {
                _ if here.second => None,
                Some(n) if n >= free && n < end => Some(n),
                // The pieces of one line: the one that has the number is that line.
                _ if after.is_some_and(|d| d.n == Some(free)) => None,
                _ if here.next.is_none() && cut.as_ref().is_some_and(|(n, _)| n + 1 == free) => {
                    None
                }
                _ => (free < end).then_some(free),
            };
            if let Some((n, whole)) =
                number.and_then(|n| Some((n, self.whole_in_the_spare(&spare, n)?)))
            {
                done.said.push(format!(
                    "line {n} was damaged and is back as it was, from the second copy"
                ));
                done.put_back.push(n);
                out.extend_from_slice(&whole);
                (cut, free) = (None, n + 1);
                continue;
            }
            let act = act_of(text);
            let called = number
                .or(here.n)
                .map_or(A_PIECE.into(), |n| format!("line {n}"));
            // A piece of a line that stands whole beside it is no loss. A second whole line
            // of that number is one: only what is shorter than the line that counts, and
            // begins as it does, is a piece of it.
            let counts = |n: u64| {
                let check = self.check(n)?;
                lines_of(bytes).find(|l| own_check(l).as_deref() == Some(check) && as_written(l))
            };
            let piece = text.trim_ascii();
            if let Some(n) = here.n
                && number.is_none()
                && counts(n).is_some_and(|l| piece.len() < l.len() && l.starts_with(piece))
            {
                done.said.push(format!(
                    "a piece of line {n}, which stands whole, was taken out"
                ));
                at += usize::from(bytes.get(at) == Some(&b'\n'));
                continue;
            }
            let how = match here.second {
                true => format!("a second {called} was shut out"),
                false => format!("{called} was damaged and is shut out"),
            };
            let what = match act {
                Some(act) => format!("{how}; it was: {act}"),
                None => format!("{how}; what it was cannot be read"),
            };
            done.said.push(match act {
                Some("hold" | "limit") => format!("{what}. It holds nothing now: set it again"),
                None => format!("{what}. If it was a hold or a limit of yours, set it again"),
                _ => what.clone(),
            });
            let Some(n) = number else {
                at += usize::from(bytes.get(at) == Some(&b'\n'));
                continue;
            };
            ensure!(n > 0, "line 0 cannot be shut out");
            let mut stub = Line::new(&self.signed(by)?, "cut");
            (stub.n, stub.at, stub.why) = (n, now, what);
            stub.prev = match cut.take() {
                Some((before, link)) if before + 1 == n => link,
                _ => self.check(n - 1).unwrap_or_default().to_owned(),
            };
            // The check that it had: the next line names it, or it ends in it.
            stub.stood = match self.line(n + 1) {
                Ok(next) => next.prev.clone(),
                Err(_) => own_check(text).unwrap_or_default(),
            };
            sane(&stub)?;
            out.extend_from_slice(&written(&mut stub)?);
            cut = Some((n, link(&stub, b"")));
            free = n + 1;
            done.lines.push(n);
        }
        out.extend_from_slice(&bytes[at..]);
        // What was left of a line that is back is no loss.
        if done.lines.is_empty() && !done.put_back.is_empty() {
            done.said.retain(|s| !s.starts_with(A_PIECE));
        }
        Ok(out)
    }

    /// The lines after which the photograph stands as its settings file has it. An undo
    /// that is gone gives back a step that was off, and a step that is gone took its
    /// change with it; the file still has the picture that all of them gave.
    fn as_the_file_has_it(
        &self,
        by: &Author,
        settings: &DevelopmentRecipe,
        done: &mut ShutOut,
    ) -> Result<Vec<Line>> {
        let mut lines = Vec::new();
        let at = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .map_or(0, |t| t.as_secs());
        let mut on = self.steps_on(0);
        // The layers that the file does not name: the undo that took them off is gone.
        let named = |n: &u64| {
            let layer = self.line(*n).ok().and_then(Line::as_layer);
            layer.is_none_or(|l| settings.layers.iter().any(|s| s.sha256 == l.sha256))
        };
        let off: Vec<u64> = on.iter().copied().filter(|n| !named(n)).collect();
        if !off.is_empty() {
            on.retain(|n| !off.contains(n));
            let mut line = Line::new(&self.signed(by)?, "undo");
            (line.n, line.at, line.of) = (self.last() + 1, at, off.clone());
            line.why = "the settings file does not have this layer, and a line that was damaged \
                        may have taken it off"
                .into();
            done.said.push(format!(
                "the layer of step {} is off, as in the settings file. Switch it on if you want it",
                listed(&off)
            ));
            lines.push(line);
        }
        let n = self.last() + 1 + lines.len() as u64;
        // What the lines say that the file held, by the lines that are left. If that is
        // what it holds, whatever came later is only not saved yet, and stands.
        let spoken = self.last_word_on_the_file().map_or(0, |l| l.n);
        let then = self.lay(&self.standing(0, spoken, &[])).0;
        let now = self.lay(&on).0;
        let changes = now.changes_but_layers(settings, n)?;
        if changes.is_empty()
            || then.changes_but_layers(settings, n)?.is_empty()
            || self.saved_after(settings)?.is_some()
        {
            return Ok(lines);
        }
        let mut line = self.found_line(&now, changes, &on)?;
        (line.n, line.at, line.name) = (n, at, STOOD.into());
        done.said.push(format!(
            "step {n} puts back what the settings file has and the lines that are left do not give"
        ));
        lines.push(line);
        Ok(lines)
    }

    /// The layers that the settings file has and no line does any more.
    pub(super) fn lay_again(
        &mut self,
        layers: Vec<crate::Layer>,
        by: &str,
        told: &mut Vec<String>,
    ) {
        if layers.is_empty() {
            return;
        }
        let (here, gone) = that_can_be_had(&self.edits, layers);
        for what in gone {
            told.push(format!("the layer of {what} is off"));
        }
        for (new, name) in here {
            let say = Say {
                name: name.clone(),
                ..Say::default()
            };
            told.push(match self.layer(&Author::strehl(by), &new, &say) {
                Ok(laid) => format!(
                    "the layer \u{201c}{name}\u{201d} is laid again, as step {}",
                    listed(&laid.lines)
                ),
                Err(why) => format!("the layer \u{201c}{name}\u{201d} is off: {why:#}"),
            });
        }
    }

    /// Keep the whole file, as it was, under another name.
    fn keep_as_it_was(&self, bytes: &[u8]) -> Result<String> {
        let name = self.path.file_name().unwrap_or_default();
        let name = name.to_string_lossy();
        let name = name.strip_suffix(".jsonl").unwrap_or(&name);
        let name = format!("{name}.damaged-{}.jsonl", print(bytes));
        let path = self.path.with_file_name(&name);
        if std::fs::read(&path).is_ok_and(|there| there == bytes) {
            return Ok(name);
        }
        let kept = OpenOptions::new()
            .write(true)
            .create_new(true)
            .open(&path)
            .and_then(|mut file| {
                file.write_all(bytes)?;
                file.sync_all()
            });
        kept.with_context(|| {
            format!("keeping the history as it is in {name}. Nothing was changed")
        })?;
        Ok(name)
    }

    pub(super) fn damaged(
        &mut self,
        text: &[u8],
        n: Option<u64>,
        place: (usize, u64, Option<u64>),
    ) {
        let (start, free, next) = place;
        let needs = serde_json::from_slice::<Value>(text)
            .ok()
            .and_then(|v| v["needs"].as_u64());
        self.damage.push(Damage {
            range: start..start + text.len(),
            n,
            free,
            next,
            second: false,
            newer: as_written(text) || needs.is_some_and(|f| f > u64::from(HISTORY_FORMAT)),
        });
    }
}
