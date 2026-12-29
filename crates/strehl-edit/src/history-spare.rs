//! The second copy of a history: what says that lines are gone from its end.
//!
//! No line can tell of the lines after it. So a file that was cut off at the end of a
//! line, or emptied, or put back from an older copy, reads as whole, and a hold of the
//! person's that stood there is gone without a word. Every line is therefore written
//! into a second file beside the first, `<photo>.strehl-history.spare.jsonl`, after the
//! first has it for good.
//!
//! - **The second has more, and the first is its beginning**: the end was lost. The
//!   lines are read from the second copy at once, so what they hold is held, and the
//!   next writer puts them back.
//! - **The first went on otherwise**: another program wrote after the loss. The first
//!   counts, for its person may have meant it, and the second is kept under another
//!   name, for nobody else has those lines.
//!
//! Both are steps of Strehl's own that change nothing: so the list says it for good.
//! Lines that are *damaged* are another matter: see `history-mend.rs`.
use super::mend::parts_of;
use super::read::{as_written, own_check, sane};
use super::*;

/// What is said where both files are gone begins so.
pub(super) const GONE: &str = "The history of this photograph is gone";
/// How Strehl signs what it says of the second copy.
const SPARE: &str = "the second copy of the history";
/// As much of its end as is looked at to see that nothing is wrong: the check of the
/// last line, which hangs on every line before it.
const END: usize = 48;

/// The second copy beside a settings file.
pub fn history_spare_path(edits: &Path) -> PathBuf {
    match stem(edits) {
        Some(stem) => edits.with_file_name(format!("{stem}.strehl-history.spare.jsonl")),
        None => edits.with_extension("history-spare"),
    }
}

/// Where a photograph has no history: what is to be said if it had one. The two files can
/// not say it, for both are gone or empty, or have a piece of a line and no whole one. But
/// what only a history leaves beside them may
/// lie there still: the pixels that it kept, a copy that was put aside, or the second file
/// itself, empty, for it is never made without a line. Where nothing of that lies there,
/// nobody can know, and nothing is said.
///
/// One case reads the same as a loss: a power cut in the first line of a first step that
/// lays a layer, whose pixels are kept before it. The second file is not there then, so the
/// words leave it open.
pub fn history_is_gone(edits: &Path) -> Option<String> {
    let there = |path: &Path| std::fs::metadata(path).ok().map(|m| m.len());
    let (first, second) = (
        there(&history_path(edits)),
        there(&history_spare_path(edits)),
    );
    match first {
        // A first step that was refused leaves it so, and its files are kept by then: see
        // [`History::take_back_a_beginning`]. That is no loss.
        Some(0) if second.is_none() => return None,
        Some(1..) if !matches!(History::open(edits), Ok(None)) => return None,
        _ => {}
    }
    let files = history_files_path(edits);
    let left = match std::fs::read_dir(&files).is_ok_and(|mut f| f.next().is_some()) {
        true => name_of(&files),
        false => {
            let begins = [
                format!("{}.strehl-history.damaged-", stem(edits)?),
                format!("{}.strehl-history.spare.", stem(edits)?),
            ];
            let beside = std::fs::read_dir(edits.parent()?).ok()?.flatten();
            let mut names: Vec<String> = beside
                .map(|f| f.file_name().to_string_lossy().into_owned())
                .filter(|n| begins.iter().any(|b| n.starts_with(b)))
                .collect();
            names.sort_unstable();
            names.into_iter().next()?
        }
    };
    let how = match (first, second) {
        (Some(1..), None) => {
            ", or was cut off as it began: its file has no whole line, and the second copy is away"
        }
        (Some(1..), _) | (_, Some(1..)) => ": neither of its two files has a whole line",
        _ => ": its two files are away or empty",
    };
    Some(format!(
        "{GONE}{how}, though {left} lies there. The picture and its \
         settings stand. Its steps and versions are not here any more, and nothing that you held is held: \
         hold it again"
    ))
}

/// What the second copy says of the first.
#[derive(Debug, Default)]
pub(super) enum Spare {
    /// There is none.
    #[default]
    None,
    /// The first begins with it: so many bytes.
    Begins(usize),
    /// The first is only its beginning. The whole text, and in words what was gone.
    HasMore(Vec<u8>, String),
    /// It has lines that the first has not, in words, though the first went on; or has
    /// none, and is only not the same any more.
    Apart(Option<String>),
}

/// Lines in words: their numbers, and that a hold was among them.
fn told(lines: &[Line]) -> String {
    let numbers: Vec<u64> = lines.iter().map(|l| l.n).collect();
    let named = match numbers.len() {
        1 => "line",
        _ => "lines",
    };
    let holds = lines.iter().any(|l| l.is("hold") || l.is("limit"));
    format!(
        "{named} {}{}",
        listed(&numbers),
        match holds {
            true => ", a hold or a limit of the person's among them",
            false => "",
        }
    )
}

fn came_back(gone: &str) -> String {
    format!("the end of this history's file was gone and is back from its second copy: {gone}")
}

pub(super) fn lines_of(text: &[u8]) -> impl Iterator<Item = &[u8]> {
    let lines = text.split(|b| *b == b'\n').map(<[u8]>::trim_ascii);
    lines.filter(|l| !l.is_empty())
}

/// The line, if it was written whole.
pub(super) fn whole_line(text: &[u8]) -> Option<Line> {
    let line: Line = serde_json::from_slice(text).ok()?;
    (as_written(text) && sane(&line).is_ok()).then_some(line)
}

impl Spare {
    /// Look at it, beside what the first file has.
    pub fn of(edits: &Path, first: &[u8]) -> Self {
        let Ok(mut file) = File::open(history_spare_path(edits)) else {
            return Self::None;
        };
        let Ok(len) = file.metadata().map(|m| m.len() as usize) else {
            return Self::None;
        };
        if len == 0 {
            return Self::None;
        }
        if len <= first.len() {
            let from = len.saturating_sub(END);
            let mut end = Vec::new();
            let read = file
                .seek(SeekFrom::Start(from as u64))
                .and_then(|_| file.read_to_end(&mut end));
            if read.is_ok() && first[from..len] == end {
                return Self::Begins(len);
            }
        }
        let Ok(second) = file
            .seek(SeekFrom::Start(0))
            .map_err(Into::into)
            .and_then(|_| whole(&mut file))
        else {
            return Self::None;
        };
        // A power cut may leave zeros where the text should be.
        let zeros = first.iter().rev().take_while(|b| **b == 0).count();
        let body = &first[..first.len() - zeros];
        if second.starts_with(body) {
            // From the beginning of the line in which the first one ends.
            let mut end = body.iter().rposition(|b| *b == b'\n').map_or(0, |i| i + 1);
            let mut more = Vec::new();
            for text in second[end..].split_inclusive(|b| *b == b'\n') {
                // The second one may have been cut off as well.
                let Some(line) = whole_line(text.trim_ascii()) else {
                    // Lines that only lost a line end are there still. Its person sees them.
                    let rest: Vec<Line> = lines_of(&second[end..])
                        .flat_map(parts_of)
                        .filter_map(whole_line)
                        .collect();
                    if !rest.is_empty() {
                        more.extend(rest);
                        end = second.len();
                    }
                    break;
                };
                more.push(line);
                end += text.len();
            }
            if more.is_empty() {
                return Self::Apart(None);
            }
            return Self::HasMore(second[..end].to_vec(), told(&more));
        }
        // What the first one's lines end in, also of a line that a hand has changed, and
        // what stood where one was cut out.
        let mut has: HashSet<String> = lines_of(first).filter_map(own_check).collect();
        let cut = lines_of(first).filter_map(|l| serde_json::from_slice::<Line>(l).ok());
        has.extend(cut.map(|l| l.stood));
        let gone: Vec<Line> = lines_of(&second)
            .flat_map(parts_of)
            .filter(|l| as_written(l) && own_check(l).is_none_or(|c| !has.contains(&c)))
            .filter_map(|l| serde_json::from_slice(l).ok())
            .collect();
        Self::Apart((!gone.is_empty()).then(|| told(&gone)))
    }
}

fn name_of(path: &Path) -> String {
    path.file_name()
        .unwrap_or_default()
        .to_string_lossy()
        .into_owned()
}

impl History {
    /// Read the first file, and from the second what the first has lost.
    pub(super) fn read_both(edits: &Path, first: &[u8]) -> Self {
        match Spare::of(edits, first) {
            Spare::HasMore(whole, gone) => {
                let mut history = Self::read(edits, &whole);
                history.noticed.push(format!(
                    "the end of this history's file was gone ({gone}). It is read from the second \
                     copy beside it, {}, and counts",
                    name_of(&history_spare_path(edits))
                ));
                history.short = true;
                history
            }
            Spare::Apart(Some(gone)) => {
                let mut history = Self::read(edits, first);
                if history.closed.is_none() {
                    history.noticed.push(format!(
                        "the second copy of this history, {}, has lines that it has not any more \
                         ({gone}). They do not count",
                        name_of(&history_spare_path(edits))
                    ));
                }
                history
            }
            _ => Self::read(edits, first),
        }
    }

    /// What the first file has, and the end that only the second copy has still; and that said.
    pub(super) fn with_its_end(&self, first: &[u8]) -> (Vec<u8>, Option<String>) {
        match Spare::of(&self.edits, first) {
            Spare::HasMore(whole, gone) => (whole, Some(came_back(&gone))),
            _ => (first.to_vec(), None),
        }
    }

    /// Its file had lost lines when this was read, and nobody has put them back yet.
    pub fn lost_its_end(&self) -> bool {
        self.short
    }

    /// Under the lock, before anything is added: put back what the first file lost, or
    /// put a second one aside that has lines of its own; and say so in a line. What the
    /// first file has then.
    pub(super) fn mended_by_the_spare(&self, file: &mut File, first: Vec<u8>) -> Result<Vec<u8>> {
        let (mut bytes, said) = match Spare::of(&self.edits, &first) {
            Spare::HasMore(whole, gone) => (whole, came_back(&gone)),
            Spare::Apart(Some(gone)) if !self.as_before => {
                if Self::read(&self.edits, &first).closed.is_some() {
                    return Ok(first); // its person shuts out the damage first
                }
                let aside = self.put_aside()?;
                (
                    first.clone(),
                    format!(
                        "lines of this history were written over, and are kept in {aside}: {gone}"
                    ),
                )
            }
            _ => return Ok(first),
        };
        let now = Self::read(&self.edits, &bytes);
        if bytes.last().is_some_and(|b| *b != b'\n') {
            bytes.push(b'\n');
        }
        if now.closed.is_none() {
            let mut line = Line::new(&Author::strehl(SPARE), "step");
            line.kind = SETTINGS.into();
            line.name = said;
            line.n = now.last() + 1;
            line.at = SystemTime::now()
                .duration_since(UNIX_EPOCH)
                .map_or(0, |t| t.as_secs());
            line.prev = now.links.last().cloned().unwrap_or_default();
            sane(&line)?;
            bytes.extend_from_slice(&written(&mut line)?);
            bytes.push(b'\n');
        }
        let same = first.iter().zip(&bytes).take_while(|(a, b)| a == b).count();
        let put = file
            .seek(SeekFrom::Start(same as u64))
            .and_then(|_| file.write_all(&bytes[same..]))
            .and_then(|()| file.set_len(bytes.len() as u64))
            .and_then(|()| file.sync_all());
        put.context("putting back the end of the history, from its second copy")?;
        Ok(bytes)
    }

    /// The person has shut out what was damaged. What the second copy had besides is kept.
    pub(super) fn copy_what_is_mended(&self, now: &[u8]) -> Result<Option<(String, String)>> {
        let aside = match Spare::of(&self.edits, now) {
            Spare::Apart(Some(what)) => Some((self.put_aside()?, what)),
            _ => None,
        };
        self.copy_to_the_spare(now);
        Ok(aside)
    }

    /// The second copy under a name of its own.
    fn put_aside(&self) -> Result<String> {
        let spare = history_spare_path(&self.edits);
        let print = print(&std::fs::read(&spare)?);
        let ending = spare.extension().unwrap_or_default().to_string_lossy();
        let aside = spare.with_extension(format!("{print}.{ending}"));
        std::fs::rename(&spare, &aside)
            .with_context(|| format!("putting {} aside", spare.display()))?;
        Ok(name_of(&aside))
    }

    /// The second copy gets what the first has now. The first is what counts, and it is
    /// on the disk already: so a fault here stops nobody, and the next line mends it.
    /// Where the setting is off, a second copy is kept as it should be, and none begun.
    pub(super) fn copy_to_the_spare(&self, now: &[u8]) {
        let begins = match Spare::of(&self.edits, now) {
            Spare::None if self.as_before => return,
            Spare::None => 0,
            Spare::Begins(n) => n,
            Spare::Apart(None) => 0,
            // It has what nobody else has: whoever keeps second copies puts it aside.
            Spare::HasMore(..) | Spare::Apart(Some(_)) => return,
        };
        let spare = history_spare_path(&self.edits);
        let mut open = OpenOptions::new();
        let _ = match begins {
            0 => open.write(true).create(true).truncate(true),
            _ => open.append(true),
        }
        .open(spare)
        .and_then(|mut file| file.write_all(&now[begins..]));
    }

    /// Nobody has seen to it yet: lines came back, or were put aside, and no person has
    /// done anything here since.
    pub(super) fn look_at_the_spares_word(&mut self) {
        let word = Author::strehl(SPARE);
        let since = self.lines.iter().rev();
        let since = since.take_while(|l| l.by.kind != Hand::Person);
        let said: Vec<String> = since
            .filter(|l| l.by == word)
            .map(|l| l.name.clone())
            .collect();
        self.noticed.extend(said);
    }
}
