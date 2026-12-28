//! Shutting out the lines of a history that are damaged, so that the others go on.
//!
//! A damaged line closes the whole history: nobody knows what it did. That is right
//! until its person has seen it, and wrong for good: one bad line would lose all the
//! others. So a person, and nobody else, may shut it out:
//!
//! - The file as it was is kept beside it, whole, under another name.
//! - A line that stands whole in a damaged text, for only a line end is lost, is put back,
//!   and so is every one that the second copy still has (`history-spare.rs`).
//! - Every other one is replaced by a `cut` line of the same number, and the chain of
//!   checks goes on over it. The lines that are whole stay byte for byte.
//! - The photograph then stands as its settings file has it. What the lines that are
//!   left would give otherwise, since a step or an undo is gone, is one step more.
//!
//! A line that a newer Strehl wrote is not damaged, and is not shut out. Neither is line
//! 0, unless it can be put back: without the settings that it began with, no step says
//! what the picture was.
use super::layer::that_can_be_had;
use super::read::{as_written, own_check, understood};
use super::spare::{lines_of, whole_line};
use super::*;
use std::collections::{BTreeMap, BTreeSet};

/// How Strehl signs a layer that it lays again, since the line that laid it is damaged.
const SHUT_OUT: &str = "shutting out a damaged line";
/// The step that puts back what stood, and nobody can say any more who did it.
const STOOD: &str = "as it stood before a damaged line was shut out, nobody knows by whom";

/// Said where nobody knows what a line was.
const IF_A_HOLD: &str = "If it was a hold or a limit of yours, set it again";

/// A line that does not read, or the second one of its number.
#[derive(Debug, Clone)]
pub(super) struct Damage {
    pub range: std::ops::Range<usize>,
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

/// The lines that one text holds, where the line end between them is lost: each begins with
/// its number and ends in its check, or in what is left of it.
pub(super) fn parts_of(text: &[u8]) -> Vec<&[u8]> {
    let begins = |at: usize| {
        let number = text[at..].strip_prefix(b"{\"n\":");
        number.is_some_and(|t| t.first().is_some_and(u8::is_ascii_digit))
    };
    let mut parts = Vec::new();
    let mut from = 0;
    for at in 1..=text.len() {
        if at == text.len() || begins(at) || own_check(&text[..at]).is_some() {
            parts.push(text[from..at].trim_ascii());
            from = at;
        }
    }
    parts.retain(|p| !p.is_empty());
    parts
}

fn parts_of_all<'a>(bytes: &'a [u8], gap: &[Damage]) -> Vec<&'a [u8]> {
    let texts = gap.iter().map(|d| &bytes[d.range.clone()]);
    texts.flat_map(parts_of).collect()
}

impl History {
    /// Is it closed for damaged lines alone, and can they be shut out?
    pub fn can_shut_out(&self) -> bool {
        let bytes = || {
            let first = std::fs::read(&self.path).unwrap_or_default();
            self.with_its_end(&first).0
        };
        self.not_shut_out(bytes).is_none()
    }

    fn not_shut_out(&self, bytes: impl FnOnce() -> Vec<u8>) -> Option<&'static str> {
        if self.closed.is_none() {
            return Some("No line of this history is damaged. Nothing was changed");
        }
        if self.damage.iter().any(|d| d.newer) {
            return Some(
                "A newer Strehl wrote a line of this history. That line is not damaged, so it is \
                 not shut out: open the photograph with that Strehl. Nothing was changed",
            );
        }
        if self.base.is_none() && !self.has_its_beginning(&bytes()) {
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
            .create(self.short) // all of it was gone, and the file with it
            .truncate(false)
            .open(&self.path)
            .with_context(|| format!("opening {}", self.path.display()))?;
        locked(&file, &self.path)?;
        let was = whole(&mut file)?;
        let mut done = ShutOut::default();
        // Damaged as it was read: an end that is gone here, and stands in the second copy.
        let (mut bytes, gone) = self.with_its_end(&was);
        done.said.extend(gone);
        self.read_in(&bytes);
        // A second look finds what a first one could not tell apart.
        for _ in 0..8 {
            if let Some(why) = self.not_shut_out(|| bytes.clone()) {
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
        if let Some((aside, what)) = self.copy_what_is_mended(&bytes)? {
            done.said.push(format!(
                "what the second copy had besides is kept in {aside} ({what}). It does not count"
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

    /// The file with every damaged line put back, or a `cut` line in its place.
    pub(super) fn without_damage(
        &self,
        bytes: &[u8],
        by: &Author,
        done: &mut ShutOut,
    ) -> Result<Vec<u8>> {
        let spare = self.spare_text();
        let mut out = Vec::with_capacity(bytes.len());
        let mut at = 0;
        for gap in self.gaps() {
            let mut lines = self.mend(bytes, &gap, &spare, by, done)?;
            for here in &gap {
                out.extend_from_slice(&bytes[at..here.range.start]);
                at = here.range.end;
                // All of them stand where the first piece was.
                let lines = std::mem::take(&mut lines);
                out.extend_from_slice(&lines.join(&b'\n'));
                if lines.is_empty() {
                    let ends: [&[u8]; 2] = [b"\r\n", b"\n"];
                    let end = ends.iter().find(|e| bytes[at..].starts_with(e));
                    at += end.map_or(0, |e| e.len());
                }
            }
        }
        out.extend_from_slice(&bytes[at..]);
        Ok(out)
    }

    fn spare_text(&self) -> Vec<u8> {
        std::fs::read(history_spare_path(&self.edits)).unwrap_or_default()
    }

    /// The damaged texts, those together that stand between the same two lines that read
    /// well. A second line of a number stands alone.
    fn gaps(&self) -> Vec<Vec<Damage>> {
        let mut damage = self.damage.clone();
        damage.sort_by_key(|d| (d.range.start, d.second));
        damage.dedup_by_key(|d| d.range.start);
        let together =
            |a: &Damage, b: &Damage| !a.second && !b.second && (a.free, a.next) == (b.free, b.next);
        damage.chunk_by(together).map(<[_]>::to_vec).collect()
    }

    /// Can line 0 be put back?
    fn has_its_beginning(&self, bytes: &[u8]) -> bool {
        let first = self.gaps().into_iter().find(|g| g[0].free == 0);
        first.is_some_and(|gap| {
            let parts = parts_of_all(bytes, &gap);
            self.back(&parts, &gap[0], &self.spare_text())
                .contains_key(&0)
        })
    }

    /// The lines of a gap that are there still: whole in a damaged text, where only a line end
    /// is lost, or in the second copy. With each, whether it stood here.
    fn back(
        &self,
        parts: &[&[u8]],
        gap: &Damage,
        spare: &[u8],
    ) -> BTreeMap<u64, (Line, Vec<u8>, bool)> {
        let mut back = BTreeMap::new();
        if gap.second {
            return back;
        }
        let (free, next) = (gap.free, gap.next);
        let within = |n: u64| n >= free && next.is_none_or(|end| n < end);
        let whole = || parts.iter().filter_map(|p| Some((whole_line(p)?, *p)));
        // Of two with one number the right one is the one that the next was written after.
        let goes_on = |line: &Line, text: &[u8]| {
            let link = link(line, text);
            let after = |l: &Line| l.n == line.n + 1 && l.prev == link;
            self.line(line.n + 1).is_ok_and(after) || whole().any(|(l, _)| after(&l))
        };
        for (line, text) in whole().filter(|(l, _)| within(l.n)) {
            let there = back.get(&line.n);
            if there.is_none_or(|(l, t, _): &(Line, Vec<u8>, bool)| {
                !goes_on(l, t) && goes_on(&line, text)
            }) {
                back.insert(line.n, (line, text.to_vec(), true));
            }
        }
        // The second copy counts where its lines follow on the one before the gap, or lead to
        // the one after it: else they are another history's.
        let there: BTreeMap<u64, (Line, &[u8])> = lines_of(spare)
            .filter_map(|l| Some((whole_line(l)?, l)))
            .filter(|(l, _)| within(l.n))
            .map(|(l, text)| (l.n, (l, text)))
            .collect();
        let before = match free.checked_sub(1) {
            Some(n) => self.check(n).unwrap_or_default().to_owned(),
            None => String::new(),
        };
        let after = next.and_then(|n| self.line(n).ok()).map(|l| &l.prev);
        let mut take = |line: &Line, text: &[u8]| {
            let own = back
                .get(&line.n)
                .is_some_and(|(_, there, own)| *own && there == text);
            back.insert(line.n, (line.clone(), text.to_vec(), own));
        };
        let mut follows = before.clone();
        for (n, (line, text)) in (free..).zip(there.values()) {
            let last = next == Some(n + 1);
            if line.n != n || line.prev != follows || (last && after != Some(&link(line, text))) {
                break;
            }
            take(line, text);
            follows = link(line, text);
        }
        let mut leads = after.cloned();
        let numbers = (free..next.unwrap_or(free)).rev();
        for (n, (line, text)) in numbers.zip(there.values().rev()) {
            let first = n == free && line.prev != before;
            if line.n != n || leads.as_ref() != Some(&link(line, text)) || first {
                break;
            }
            take(line, text);
            leads = Some(line.prev.clone());
        }
        back
    }

    /// What comes in the place of the damaged texts of one gap: every line that is there
    /// still, and a `cut` line for each other that something is left of. What is lost is said.
    fn mend(
        &self,
        bytes: &[u8],
        gap: &[Damage],
        spare: &[u8],
        by: &Author,
        done: &mut ShutOut,
    ) -> Result<Vec<Vec<u8>>> {
        let (free, next, second) = (gap[0].free, gap[0].next, gap[0].second);
        let within = |n: u64| !second && n >= free && next.is_none_or(|end| n < end);
        let parts = parts_of_all(bytes, gap);
        let back = self.back(&parts, &gap[0], spare);
        for (n, (_, _, own)) in &back {
            done.said.push(match own {
                true => format!("line {n} is back as it was: only a line end beside it was gone"),
                false => {
                    format!("line {n} was damaged and is back as it was, from the second copy")
                }
            });
            done.put_back.push(*n);
        }
        // What is left of a line that is back is no loss: it has a half in common with it.
        let is_of = |part: &[u8], line: &[u8]| {
            let half = part.len().div_ceil(2);
            let halves = [&part[..half], &part[part.len() - half..]];
            match whole_line(part) {
                Some(_) => line == part,
                None => halves.iter().any(|h| line.windows(half).any(|w| w == *h)),
            }
        };
        let is_there = |part: &[u8]| back.values().any(|(_, text, _)| is_of(part, text));
        let mut left: Vec<(&[u8], Option<u64>)> = parts
            .iter()
            .filter(|p| !is_there(p))
            .map(|p| (*p, understood(p).map_or_else(|(n, _)| n, |l| Some(l.n))))
            .collect();
        // Nor is what stood in the place of one, where nothing says that it was another.
        for (n, (line, text, _)) in &back {
            if !parts.iter().any(|p| is_of(p, text)) {
                let own = left.iter().position(|(p, m)| {
                    whole_line(p).is_none()
                        && m.is_none_or(|m| m == *n)
                        && act_of(p).is_none_or(|act| line.is(act))
                });
                own.map(|i| left.remove(i));
            }
        }
        let mut cut: BTreeMap<u64, (&[u8], String)> = BTreeMap::new();
        for (i, (text, n)) in left.iter().enumerate() {
            let is_free = |n: &u64| within(*n) && !back.contains_key(n) && !cut.contains_key(n);
            let last = cut.last_key_value().map(|(n, _)| *n);
            let from = last.map_or(free, |n| n + 1);
            let low = (from..).take_while(|n| within(*n)).find(is_free);
            // A piece of a line that stands whole beside it is no loss. A second whole line
            // of that number is one: only what begins as the line that counts does, and is no
            // longer, is a piece of it.
            let stands = n.filter(|n| {
                let counts = self.check(*n).and_then(|check| {
                    let mut lines = lines_of(bytes);
                    lines.find(|l| own_check(l).as_deref() == Some(check) && as_written(l))
                });
                counts.is_some_and(|l| l.starts_with(text) && !(second && l.len() == text.len()))
            });
            if let Some(n) = stands {
                done.said.push(format!(
                    "a piece of line {n}, which stands whole, was taken out"
                ));
                continue;
            }
            let another = n.is_some_and(|n| second || back.contains_key(&n));
            let number = match n {
                _ if another => None,
                Some(n) if is_free(n) => Some(*n),
                // The pieces of one line: the one that has the number is that line.
                _ if low.is_some() && left.get(i + 1).is_some_and(|(_, m)| *m == low) => None,
                // At the end nothing says that there was one line more.
                _ if next.is_none() && !(back.is_empty() && cut.is_empty()) => None,
                _ => low,
            };
            let act = act_of(text);
            let called = number
                .or(*n)
                .map_or("a piece".into(), |n| format!("line {n}"));
            let how = match another {
                true => format!("a second {called} was shut out"),
                false => format!("{called} was damaged and is shut out"),
            };
            let what = match act {
                Some(act) => format!("{how}; it was: {act}"),
                None => format!("{how}; what it was cannot be read"),
            };
            done.said.push(match act {
                Some("hold" | "limit") => format!("{what}. It holds nothing now: set it again"),
                None => format!("{what}. {IF_A_HOLD}"),
                _ => what.clone(),
            });
            if let Some(n) = number {
                ensure!(n > 0, "line 0 cannot be shut out");
                cut.insert(n, (text, what));
            }
        }
        // And the numbers of which nothing is left.
        let mut from = free;
        let known = back.keys().chain(cut.keys()).copied().chain(next);
        for n in known.collect::<BTreeSet<u64>>() {
            if !second && from < n {
                let gone = match n - from {
                    1 => format!("line {from} is gone as well, and nothing says what it was"),
                    _ => format!(
                        "lines {from} to {} are gone as well, and nothing says what they were",
                        n - 1
                    ),
                };
                done.said.push(format!("{gone}. {IF_A_HOLD}"));
            }
            from = n + 1;
        }
        self.in_its_place(back, cut, by, done)
    }

    /// The lines of a gap in their order, with a `cut` line for each that was shut out.
    fn in_its_place(
        &self,
        back: BTreeMap<u64, (Line, Vec<u8>, bool)>,
        cut: BTreeMap<u64, (&[u8], String)>,
        by: &Author,
        done: &mut ShutOut,
    ) -> Result<Vec<Vec<u8>>> {
        let now = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .map_or(0, |t| t.as_secs());
        let mut lines: Vec<(u64, String, Vec<u8>)> = Vec::new();
        for n in back.keys().chain(cut.keys()).collect::<BTreeSet<_>>() {
            let n = *n;
            let Some((text, what)) = cut.get(&n) else {
                let (line, text, _) = &back[&n];
                lines.push((n, link(line, text), text.clone()));
                continue;
            };
            let mut stub = Line::new(&self.signed(by)?, "cut");
            (stub.n, stub.at, stub.why) = (n, now, what.clone());
            stub.prev = match lines.last() {
                Some((before, link, _)) if before + 1 == n => link.clone(),
                _ => self.check(n - 1).unwrap_or_default().to_owned(),
            };
            // The check that it had: the next line names it, or it ends in it.
            let next = back.get(&(n + 1)).map(|(l, ..)| l);
            stub.stood = match next.or(self.line(n + 1).ok()) {
                Some(next) => next.prev.clone(),
                None => own_check(text).unwrap_or_default(),
            };
            sane(&stub)?;
            let text = written(&mut stub)?;
            lines.push((n, link(&stub, b""), text));
            done.lines.push(n);
        }
        Ok(lines.into_iter().map(|(.., text)| text).collect())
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

    pub(super) fn damaged(&mut self, text: &[u8], place: (usize, u64, Option<u64>)) {
        let (start, free, next) = place;
        let needs = serde_json::from_slice::<Value>(text)
            .ok()
            .and_then(|v| v["needs"].as_u64());
        self.damage.push(Damage {
            range: start..start + text.len(),
            free,
            next,
            second: false,
            newer: needs.is_some_and(|f| f > u64::from(HISTORY_FORMAT))
                || parts_of(text)
                    .iter()
                    .any(|p| as_written(p) && whole_line(p).is_none()),
        });
    }
}
