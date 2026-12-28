//! Reading a history's file, and what is said of one that is not as it was
//! written.
//!
//! Every line ends in a check of its own text and carries the check of the line
//! before it. Three things can be wrong, and each is said:
//!
//! - **Somebody changed it by hand**: a line reads well and its check does not
//!   fit, or a number is not there. The file is its person's, so that is said
//!   ([`History::noticed`]) and the lines count as they stand.
//! - **It cannot be read whole**: a line is damaged, or a later Strehl wrote
//!   it. The lines after it are read, but nobody knows what it did: nothing is
//!   added, and nothing is offered.
//! - **It may be another photograph's**: the same, until a person says so.
//!
//! A line and its line end are written in one go and flushed to the disk before
//! its author is answered. So a power cut leaves a file *without* a line end at
//! its end, and in it the beginning of a line of which nobody was told: that is
//! left out, and counted, also when the next write was cut as well. A last line
//! that does not read was spoilt later, and is damaged, if the file has its line
//! end or if the line has its check: then it was written whole.
//!
//! Lines that were cut off whole at the very end leave no trace here. The second
//! copy has them: see `history-spare.rs`. Whoever saw them gives the check of the last
//! one along ([`History::check`]), and is refused.
use super::mend::parts_of;
use super::settings::{known, neutral_names};
use super::*;
use serde_json::Value;

/// The longest number a line may have: what every JSON reader keeps exactly.
const LAST_NUMBER: u64 = 1 << 53;
/// `,"check":"` with its 16 letters, and the end of the line.
const CHECK: usize = 28;
/// What a photograph's own file may end in.
const PHOTOGRAPHS: [&str; 7] = ["tiff", "tif", "dng", "png", "jpg", "jpeg", "avif"];

/// Which photograph a history belongs to, so that it is known again after a
/// copy or a move, and a stranger is refused. Not a path: files of a person's
/// folders stay out of it.
#[derive(Debug, Clone, Default, PartialEq, Eq, Serialize, Deserialize)]
pub struct Whose {
    /// The photograph's file name, for people.
    #[serde(default, skip_serializing_if = "none")]
    pub name: String,
    #[serde(default, skip_serializing_if = "none")]
    pub bytes: u64,
    /// A fingerprint of sixteen pieces of the file: the whole of a master is
    /// too much to read at every step.
    #[serde(default, skip_serializing_if = "none")]
    pub print: String,
    /// With no photograph beside it, a fingerprint of the place it was begun in.
    #[serde(default, skip_serializing_if = "none")]
    pub place: String,
    /// The scene-linear master that lay beside it (`master.tiff`), which is what a
    /// window develops where there is one. Of no bytes: there was none. Lines that
    /// were written before this was asked say nothing.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub linear: Option<Linear>,
}

/// A linear master, by its content.
#[derive(Debug, Clone, Default, PartialEq, Eq, Serialize, Deserialize)]
pub struct Linear {
    pub bytes: u64,
    pub print: String,
}

/// The linear master beside a photograph. A photograph that is itself called so has
/// no other.
fn linear_file(edits: &Path) -> Option<PathBuf> {
    let own = stem(edits).is_some_and(|name| name == "master");
    let file = edits.with_file_name("master.tiff");
    (!own && file.is_file()).then_some(file)
}

impl Whose {
    /// The photograph beside a settings file, else the place itself.
    pub(super) fn of(edits: &Path) -> Self {
        let there = Self::beside(edits).into_iter().next();
        there.unwrap_or_else(|| Self {
            place: Self::place_of(edits),
            ..Self::default()
        })
    }

    /// The same, with the linear master that lies there now.
    pub(super) fn with_linear(edits: &Path) -> Self {
        Self {
            linear: Some(Self::linear_beside(edits)),
            ..Self::of(edits)
        }
    }

    fn linear_beside(edits: &Path) -> Linear {
        let there = linear_file(edits).and_then(|file| Self::look(&file));
        there.map_or_else(Linear::default, |w| Linear {
            bytes: w.bytes,
            print: w.print,
        })
    }

    /// A linear master lies here that this history was not written for: a window would
    /// develop its light under steps that were made on another. In words; and what is
    /// said where it is only gone.
    fn another_linear(&self, edits: &Path) -> Option<Result<String, String>> {
        let (then, now) = (self.linear.as_ref()?, Self::linear_beside(edits));
        if *then == now {
            return None;
        }
        let name = &self.name;
        Some(match (then.bytes, now.bytes) {
            (_, 0) => Err(format!(
                "master.tiff, the linear master of {name}, is not beside it any more, so what is \
                 developed is {name} itself"
            )),
            (0, _) => Ok(format!(
                "A linear master, master.tiff, lies beside {name} now, and none did when this history \
                 was written. It would be developed in the place of {name}"
            )),
            _ => Ok(format!(
                "master.tiff beside {name} is not the linear master that this history was written for: \
                 a render or another program has written it anew, and {name} is the old one"
            )),
        })
    }

    /// Would a window that opens the photograph now develop the picture that it
    /// developed then? As far as that was asked.
    pub(super) fn has_its_linear(&self, edits: &Path) -> bool {
        let now = Self::linear_beside(edits);
        self.linear.as_ref().is_none_or(|then| *then == now)
    }

    /// Where the file is that a window developed then, if it lies in the folder
    /// under another name: the linear master, or the photograph where there was no
    /// other. Else why it is not known or not there.
    pub(super) fn developed(&self, edits: &Path) -> Result<PathBuf, String> {
        let name = &self.name;
        match &self.linear {
            Some(linear) if linear.bytes > 0 => {
                let was = Self {
                    bytes: linear.bytes,
                    print: linear.print.clone(),
                    ..Self::default()
                };
                was.elsewhere(edits).ok_or_else(|| {
                    format!(
                        "the linear master before it, master.tiff of {} bytes, is not in the \
                         folder any more",
                        linear.bytes
                    )
                })
            }
            None if linear_file(edits).is_some() => Err(format!(
                "a linear master lies in the folder now (master.tiff), and this history does not \
                 say which one belonged to the {name} before it"
            )),
            _ => self.elsewhere(edits).ok_or_else(|| {
                format!(
                    "the master before it, {name} of {} bytes, is not in the folder any more",
                    self.bytes
                )
            }),
        }
    }

    fn place_of(edits: &Path) -> String {
        let folder = edits.parent().filter(|p| !p.as_os_str().is_empty());
        let folder = folder.unwrap_or(Path::new("."));
        let folder = std::fs::canonicalize(folder).unwrap_or_else(|_| folder.into());
        let place = folder.join(edits.file_name().unwrap_or_default());
        print(place.to_string_lossy().to_lowercase().as_bytes())
    }

    /// Every photograph that lies beside a settings file under its name.
    fn beside(edits: &Path) -> Vec<Self> {
        let name = stem(edits).or_else(|| Some(edits.file_stem()?.to_string_lossy().into_owned()));
        let name = name.unwrap_or_default();
        let files = PHOTOGRAPHS.map(|end| edits.with_file_name(format!("{name}.{end}")));
        files.iter().filter_map(|file| Self::look(file)).collect()
    }

    /// The first of them, as a file.
    pub(super) fn file_beside(edits: &Path) -> Option<PathBuf> {
        let name = &Self::beside(edits).into_iter().next()?.name;
        Some(edits.with_file_name(name))
    }

    /// This very picture under another name in the same folder.
    pub(super) fn elsewhere(&self, edits: &Path) -> Option<PathBuf> {
        let folder = edits.parent().filter(|p| !p.as_os_str().is_empty());
        let files = std::fs::read_dir(folder.unwrap_or(Path::new("."))).ok()?;
        let photograph = |file: &PathBuf| {
            let ending = file.extension().unwrap_or_default().to_string_lossy();
            PHOTOGRAPHS.contains(&&*ending.to_lowercase())
        };
        let same_length = |file: &PathBuf| file.metadata().is_ok_and(|m| m.len() == self.bytes);
        let mut files: Vec<PathBuf> = files.flatten().map(|f| f.path()).collect();
        files.sort();
        let mut files = files.into_iter().filter(photograph).filter(same_length);
        files.find(|file| Self::look(file).is_some_and(|w| w.print == self.print))
    }

    #[cfg(test)]
    pub(super) fn look_at(file: &Path) -> Self {
        Self::look(file).unwrap()
    }

    fn look(file: &Path) -> Option<Self> {
        const PIECE: u64 = 64 * 1024;
        let name = file.file_name()?.to_string_lossy().into_owned();
        let mut file = File::open(file).ok()?;
        let bytes = file.metadata().ok().filter(|m| m.is_file())?.len();
        let mut hash = Sha256::new();
        for i in 0..16 {
            file.seek(SeekFrom::Start(bytes.saturating_sub(PIECE) / 15 * i))
                .ok()?;
            let mut piece = Vec::new();
            Read::by_ref(&mut file)
                .take(PIECE)
                .read_to_end(&mut piece)
                .ok()?;
            hash.update(&piece);
        }
        // The very end, which the division above may miss by a few bytes.
        file.seek(SeekFrom::Start(bytes.saturating_sub(PIECE)))
            .ok()?;
        let mut piece = Vec::new();
        file.read_to_end(&mut piece).ok()?;
        hash.update(&piece);
        Some(Self {
            name,
            bytes,
            print: hex(&hash.finalize()[..8]),
            place: String::new(),
            linear: None,
        })
    }

    /// Why this is not what lies beside `edits`: what is known, and no more.
    fn stranger(&self, edits: &Path) -> String {
        let there = Self::beside(edits);
        let name = &self.name;
        match there.first() {
            _ if self.place.is_empty() && there.iter().any(|w| w.name == *name) => format!(
                "{name} is not the file that this history was written for: it has changed since, \
                 as by a new render or by a tag that was written into it, or another photograph \
                 lies there under its name"
            ),
            _ if self.place.is_empty() => format!(
                "This history was written for {name}, and the photograph beside it is another file"
            ),
            Some(now) if self.place == Self::place_of(edits) => format!(
                "This history was begun here before there was a photograph beside it, so it does \
                 not say whether it is {}'s",
                now.name
            ),
            _ => "This history was begun in another place, without a photograph beside it".into(),
        }
    }

    /// Is this the photograph beside `edits`? `None` when none lies there.
    pub(super) fn is_beside(&self, edits: &Path) -> Option<bool> {
        if !self.place.is_empty() {
            return Some(self.place == Self::of(edits).place);
        }
        let there = Self::beside(edits);
        let same = |w: &Self| w.bytes == self.bytes && w.print == self.print;
        (!there.is_empty()).then(|| there.iter().any(same))
    }
}

/// A line as the file has it: its JSON, and last a check of all before it.
pub(super) fn written(line: &mut Line) -> Result<Vec<u8>> {
    line.check = String::new();
    let mut text = serde_json::to_vec(line)?;
    text.pop();
    line.check = print(&text);
    text.extend_from_slice(format!(",\"check\":\"{}\"}}", line.check).as_bytes());
    Ok(text)
}

pub(super) fn as_written(text: &[u8]) -> bool {
    let Some(at) = text.len().checked_sub(CHECK) else {
        return false;
    };
    let (body, end) = text.split_at(at);
    end == format!(",\"check\":\"{}\"}}", print(body)).as_bytes()
}

/// What the next line names as the one before it. A line that was cut for good
/// keeps the check that it had, so the chain goes on over it.
pub(super) fn link(line: &Line, text: &[u8]) -> String {
    match (line.stood.is_empty(), line.check.is_empty()) {
        (false, _) => line.stood.clone(),
        (true, false) => line.check.clone(),
        (true, true) => print(text),
    }
}

/// Could this line have been written here? Never a panic later for want of it.
pub(super) fn sane(line: &Line) -> Result<()> {
    let n = line.n;
    ensure!(
        line.needs.is_none_or(|f| f <= HISTORY_FORMAT) && ACTS.contains(&line.act.as_str()),
        "a newer Strehl wrote line {n}"
    );
    ensure!(n < LAST_NUMBER, "line {n} has no number of a line");
    let named = [line.from, line.group, line.took, line.held, Some(line.on)];
    let far = named.into_iter().flatten().chain(line.of.iter().copied());
    if let Some(far) = far.max().filter(|m| *m >= n && *m > 0) {
        bail!("line {n} names line {far}, which was not there yet");
    }
    let mut next = 0;
    for [first, end] in &line.pins {
        ensure!(
            next <= *first && first <= end && *end < n.max(1),
            "line {n} names steps that were not there yet"
        );
        next = end + 1;
    }
    if let Some(place) = &line.place {
        let wrong = || format!("line {n} names a place that is none");
        place.validate().with_context(wrong)?;
    }
    for change in &line.changes {
        if let Err(error) = known(change) {
            // Without the list of everything that would have been right.
            let error = format!("{error:#}");
            let error = error.split(", expected").next().unwrap_or_default();
            bail!(
                "line {n} sets something that this Strehl does not know or allow ({}: {error}). A \
                 newer one may have written it",
                change.at
            );
        }
    }
    if n == 0 {
        ensure!(line.is("begin"), "line 0 does not begin a history");
        let settings = line.settings.as_ref();
        let settings = settings.context("the settings it began with (line 0) are missing")?;
        settings_from(settings).context("the settings it began with (line 0)")?;
    }
    Ok(())
}

/// The line, or its number where that can be read, and what is wrong.
pub(super) fn understood(text: &[u8]) -> Result<Line, (Option<u64>, String)> {
    let error = match serde_json::from_slice::<Line>(text) {
        Ok(line) => match sane(&line) {
            Ok(()) => return Ok(line),
            // No newer one: the word for what it does is spoilt.
            Err(_)
                if !as_written(text)
                    && line.needs.is_none_or(|f| f <= HISTORY_FORMAT)
                    && !ACTS.contains(&line.act.as_str()) =>
            {
                return Err((Some(line.n), format!("line {} is damaged", line.n)));
            }
            Err(why) => return Err((Some(line.n), format!("{why:#}"))),
        },
        Err(error) => error,
    };
    let whole = serde_json::from_slice::<Value>(text).ok();
    let digits: Vec<u8> = text
        .strip_prefix(b"{\"n\":")
        .unwrap_or_default()
        .iter()
        .copied()
        .take_while(u8::is_ascii_digit)
        .collect();
    let n = match &whole {
        Some(value) => value["n"].as_u64(),
        None => String::from_utf8_lossy(&digits).parse().ok(),
    };
    let called = n.map_or("one line".into(), |n| format!("line {n}"));
    let newer = whole.as_ref().and_then(|v| v["needs"].as_u64());
    let why = if newer.is_some_and(|f| f > u64::from(HISTORY_FORMAT)) {
        format!("a newer Strehl wrote {called}")
    } else if whole.is_some() {
        let error = error.to_string();
        let error = error.split(", expected").next().unwrap_or_default();
        format!("{called} is not one that this Strehl knows ({error})")
    } else {
        format!("{called} is damaged")
    };
    Err((n, why))
}

/// The check that it ends in, whether that fits or not.
pub(super) fn own_check(text: &[u8]) -> Option<String> {
    let end = text.len().checked_sub(CHECK).map(|at| &text[at..])?;
    let check = end.strip_prefix(b",\"check\":\"")?.strip_suffix(b"\"}")?;
    let is_one = check.iter().all(u8::is_ascii_hexdigit);
    is_one.then(|| String::from_utf8_lossy(check).into_owned())
}

/// Does it end in a check? Then it was written whole.
fn has_check(text: &[u8]) -> bool {
    own_check(text).is_some()
}

/// The beginning of line `n` and no more: not a whole line in another form.
fn cut_short(text: &[u8], n: u64) -> bool {
    let begins = format!("{{\"n\":{n},");
    let begins = begins.as_bytes();
    let shared = text.len().min(begins.len());
    text[..shared] == begins[..shared] && serde_json::from_slice::<Value>(text).is_err()
}

pub(super) fn listed_words(said: &[String]) -> String {
    let more = match said.len().saturating_sub(6) {
        0 => String::new(),
        n => format!("; and {n} more like these"),
    };
    format!("{}{more}", said[..said.len().min(6)].join("; "))
}

impl History {
    /// Read a file. Nothing is ever written over what cannot be trusted.
    pub(super) fn read(edits: &Path, bytes: &[u8]) -> Self {
        let mut history = Self {
            edits: edits.into(),
            path: history_path(edits),
            files: history_files_path(edits),
            lines: Vec::new(),
            links: Vec::new(),
            base: None,
            closed: None,
            damage: Vec::new(),
            stranger: None,
            noticed: Vec::new(),
            linear_gone: None,
            by_hand: HashSet::new(),
            no_layers: HashSet::new(),
            torn: 0,
            file: OnDisk::Unknown,
            as_before: false,
            short: false,
        };
        let mut texts = Vec::new();
        let start = |text: &[u8]| text.as_ptr() as usize - bytes.as_ptr() as usize;
        // The line end of the file, not of the line: whoever writes after a
        // power cut begins with one, and may be cut off in turn.
        let ended = bytes[bytes.trim_ascii_end().len()..].contains(&b'\n');
        for text in bytes.split(|b| *b == b'\n') {
            // A power cut may leave zeros where the text should be.
            let zeros = text.iter().rev().take_while(|b| **b == 0).count();
            let text = text[..text.len() - zeros].trim_ascii();
            if text.is_empty() {
                history.torn += usize::from(zeros > 0);
            } else {
                texts.push((text, understood(text)));
            }
        }
        let mut bad: Vec<(Option<u64>, String)> = Vec::new();
        let mut good: Vec<(Line, &[u8])> = Vec::new();
        // The number of the next line that reads well, seen from each.
        let mut after = Vec::with_capacity(texts.len());
        let mut next = None;
        for (_, line) in texts.iter().rev() {
            after.push(next);
            next = line.as_ref().map(|l| l.n).ok().or(next);
        }
        let mut expected = 0;
        for ((text, line), next) in texts.into_iter().zip(after.into_iter().rev()) {
            match line {
                Ok(line) => {
                    expected = expected.max(line.n + 1);
                    good.push((line, text));
                }
                // A line that a power cut left unfinished: nobody was told that
                // it was written, and the next one bears its number. Where a line stands
                // before it in the same text, only the line end is lost: that is damage.
                Err(_)
                    if parts_of(text).len() == 1
                        && cut_short(text, expected)
                        && !has_check(text)
                        && next.map_or(!ended, |n| n == expected) =>
                {
                    history.torn += 1;
                }
                Err(wrong) => {
                    history.damaged(text, (start(text), expected, next));
                    bad.push(wrong);
                }
            }
        }
        if good.is_empty() && bad.is_empty() {
            return history;
        }
        history.in_order(good, &mut bad, start);
        history.missing_and_changed(&bad);
        match history.lines.first().filter(|l| l.n == 0) {
            Some(first) => {
                // `sane` has read them once.
                let settings = first.settings.as_ref().and_then(|s| settings_from(s).ok());
                history.base = settings.and_then(|s| Settings::begin(&s).ok());
            }
            None if bad.iter().all(|(n, _)| *n != Some(0)) => bad.push((
                Some(0),
                "the settings it began with (line 0) are missing".into(),
            )),
            None => {}
        }
        if !bad.is_empty() {
            let said: Vec<String> = bad.into_iter().map(|(_, why)| why).collect();
            history.closed = Some(format!(
                "This photograph's history cannot be read whole: {}. What was done there is not \
                 known, so nothing is added to it and nothing is offered from it. The file is kept \
                 as it is",
                listed_words(&said)
            ));
        }
        history.look_whose();
        history.look_at_merges();
        history.look_at_layers();
        history.look_at_the_spares_word();
        history
    }

    fn in_order(
        &mut self,
        mut good: Vec<(Line, &[u8])>,
        bad: &mut Vec<(Option<u64>, String)>,
        start: impl Fn(&[u8]) -> usize,
    ) {
        if !good.is_sorted_by_key(|(l, _)| l.n) {
            self.noticed
                .push("lines stand in another order than they were written in".into());
            good.sort_by_key(|(l, _)| l.n);
        }
        let mut before: &[u8] = b"";
        // Of two lines with one number the right one is the one that the rest was written after.
        let twice = good.windows(2).any(|w| w[0].0.n == w[1].0.n);
        let named: HashSet<(u64, String)> = match twice {
            true => good
                .iter()
                .map(|(l, _)| (l.n.wrapping_sub(1), l.prev.clone()))
                .collect(),
            false => HashSet::new(),
        };
        let worth =
            |n: u64, link: String, text: &[u8]| (named.contains(&(n, link)), as_written(text));
        let (mut changed, mut by_hand) = (Vec::new(), Vec::new());
        for (line, text) in good {
            if self.lines.last().is_some_and(|l| l.n == line.n) {
                if text == before {
                    self.noticed.push(format!("line {} stands twice", line.n));
                } else {
                    let why = format!("two lines have the number {}", line.n);
                    bad.push((Some(line.n), why));
                    let there = self.links.last().cloned().unwrap_or_default();
                    let second =
                        worth(line.n, link(&line, text), text) > worth(line.n, there, before);
                    let wrong = if second { before } else { text };
                    self.damaged(wrong, (start(wrong), line.n, None));
                    if let Some(damage) = self.damage.last_mut() {
                        (damage.second, damage.newer) = (true, false);
                    }
                }
                continue;
            }
            before = text;
            let fits = as_written(text);
            let last = self.lines.last().zip(self.links.last());
            if let Some((last, link)) = last
                && last.n + 1 == line.n
                && *link != line.prev
                && fits
                && changed.last() != Some(&last.n)
            {
                self.noticed.push(format!(
                    "line {} was written after another line {} than the one that stands there",
                    line.n, last.n
                ));
            }
            match (fits, line.check.is_empty()) {
                (true, _) => {}
                (_, true) => by_hand.push(line.n),
                (_, false) => changed.push(line.n),
            }
            if !fits {
                self.by_hand.insert(line.n);
            }
            self.links.push(link(&line, text));
            self.lines.push(line);
        }
        let line = |n: &[u64]| if n.len() == 1 { "line" } else { "lines" };
        for (which, what) in [
            (changed, "changed by hand after it was written"),
            (by_hand, "put in by hand, without a check"),
        ] {
            if !which.is_empty() {
                let said = format!("{} {}: {what}", line(&which), listed(&which));
                self.noticed.push(said);
            }
        }
    }

    /// Numbers that are not there, and are no damaged line's.
    fn missing_and_changed(&mut self, bad: &[(Option<u64>, String)]) {
        if bad.iter().any(|(n, _)| n.is_none()) {
            return; // it may be that one
        }
        let mut next = 1;
        let mut gone = Vec::new();
        for n in self.lines.iter().map(|l| l.n) {
            if n > next {
                let here = |m: &u64| (next..n).contains(m);
                let known = bad.iter().filter_map(|(m, _)| *m).filter(here);
                if (known.collect::<HashSet<u64>>().len() as u64) < n - next {
                    gone.push(match n - next {
                        1 => format!("line {next} is gone"),
                        _ => format!("of lines {next} to {} some are gone", n - 1),
                    });
                }
            }
            next = n + 1;
        }
        self.noticed.append(&mut gone);
    }

    fn look_whose(&mut self) {
        let whose = self.lines.iter().rev().find_map(|l| l.whose.clone());
        let Some(whose) = whose else {
            self.noticed
                .push("it does not say which photograph it belongs to".into());
            return;
        };
        match whose.is_beside(&self.edits) {
            Some(true) => match whose.another_linear(&self.edits) {
                Some(Ok(why)) => {
                    self.stranger = Some(format!(
                        "{why}. Nothing is added to it and nothing is offered from it until a person \
                         says that it is the same photograph, merged again"
                    ));
                }
                Some(Err(gone)) => {
                    self.linear_gone = Some(gone.clone());
                    self.noticed.push(gone);
                }
                None => {}
            },
            Some(false) => {
                self.stranger = Some(format!(
                    "{}. Nothing is added to it and nothing is offered from it until somebody \
                     says that it is the same photograph, merged again",
                    whose.stranger(&self.edits)
                ));
            }
            None => self.noticed.push(format!(
                "{}, the photograph it belongs to, is not beside it",
                whose.name
            )),
        }
    }

    /// What somebody did to the file by hand, or what is missing beside it. It
    /// stops nothing: the file is its person's.
    pub fn noticed(&self) -> &[String] {
        &self.noticed
    }

    /// The linear master that this history was written on lies here no more: what a
    /// window develops now has its tone already. In words.
    pub fn linear_gone(&self) -> Option<&str> {
        self.linear_gone.as_deref()
    }

    /// The settings that this Strehl has and the one that began the history did
    /// not: they stand at their neutral values, here and in every version.
    pub fn new_here(&self) -> Vec<String> {
        let first = self.lines.first().and_then(|l| l.settings.as_ref());
        first.map(neutral_names).unwrap_or_default()
    }
}
