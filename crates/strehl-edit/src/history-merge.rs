//! A photograph that was merged again in its own place (build step P2, part g).
//! The new master is a step like any other: it says which picture it made and by
//! which recipe, both by content, and its undo asks for the picture before it.
use super::*;

/// The kind of such a step.
pub const MERGE: &str = "merge";
/// Its name, if nobody gives it another.
const MERGED: &str = "merged again";

/// The picture that the history stands on.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Master {
    /// The file under the photograph's own name.
    Beside,
    /// The master of an earlier merge, which lies in the same folder.
    At(PathBuf),
    /// It is not in that folder any more: which one it was, in words.
    Gone(String),
}

/// What a render wrote beside its picture (step S2): `<picture>.made.toml` and
/// `<picture>.recipe.toml`.
struct Record {
    picture: String,
    recipe: String,
    marks: Vec<String>,
    files: Vec<PathBuf>,
}

fn with_ending(picture: &Path, ending: &str) -> PathBuf {
    let mut name = picture.as_os_str().to_owned();
    name.push(ending);
    name.into()
}

/// The quoted words after `key =`, up to the end of the value.
fn quoted(text: &str, key: &str) -> Vec<String> {
    let mut lines = text
        .lines()
        .take_while(|l| !l.trim_start().starts_with('['));
    let Some(first) = lines.find_map(|l| {
        let (name, value) = l.split_once('=')?;
        (name.trim() == key).then(|| value.trim().to_owned())
    }) else {
        return Vec::new();
    };
    let mut value = first;
    while value.starts_with('[') && !value.contains(']') {
        let Some(more) = lines.next() else { break };
        value.push_str(more);
    }
    let words = value.split('"').skip(1).step_by(2);
    words.map(str::to_owned).collect()
}

impl Record {
    /// The record beside a picture, if it is this picture's: a render may have
    /// left one there, and another program the picture.
    fn beside(picture: &Path) -> Result<Option<Self>> {
        let made = with_ending(picture, ".made.toml");
        let Ok(text) = std::fs::read_to_string(&made) else {
            return Ok(None);
        };
        let one = |key: &str| quoted(&text, key).into_iter().next().unwrap_or_default();
        let (named, recipe) = (one("picture_sha256"), one("recipe_sha256"));
        let mut file = File::open(picture)?;
        if copy_and_hash(&mut file, &mut std::io::sink())?.0 != named {
            return Ok(None);
        }
        let file = with_ending(picture, ".recipe.toml");
        let same = |file: &PathBuf| {
            let hashed = File::open(file).map_err(anyhow::Error::from);
            let hashed = hashed.and_then(|mut f| copy_and_hash(&mut f, &mut std::io::sink()));
            hashed.is_ok_and(|(sha, _)| sha == recipe)
        };
        Ok(Some(Self {
            picture: named,
            marks: quoted(&text, "marks"),
            files: std::iter::once(made)
                .chain(Some(file).filter(same))
                .collect(),
            recipe,
        }))
    }
}

impl Line {
    /// A new master, as the list names it: by the first of its recipe's numbers.
    pub(super) fn merge_in_words(&self) -> String {
        let recipe = self.what.as_ref().and_then(|w| w["recipe_sha256"].as_str());
        let by = match recipe.and_then(|r| r.get(..8)) {
            Some(short) => format!("a new master, made by the recipe {short}"),
            None => "a new master; no recipe was beside it".to_owned(),
        };
        match self.name.as_str() {
            "" | MERGED => format!("{MERGED}: {by}"),
            name => format!("\u{201c}{name}\u{201d}: {by}"),
        }
    }
}

impl History {
    /// Is it another file that lies beside this, and nothing else is wrong?
    pub fn is_for_another_file(&self) -> bool {
        self.closed.is_none() && self.stranger.is_some()
    }

    /// The photograph beside this history was merged again: a step that names the
    /// new master and, from the record beside it, the recipe that made it. All that
    /// was done before stands. Without such a record only a person says that it is
    /// the same photograph.
    pub fn merged_again(&mut self, by: &Author, say: &Say) -> Result<Done> {
        let picture = Whose::file_beside(&self.edits);
        let picture = picture.context("no photograph lies beside this history")?;
        let record = Record::beside(&picture)?;
        ensure!(
            by.kind == Hand::Person || record.is_some(),
            "{} has no record beside it (.made.toml) that names this very picture, so only a person \
             says that it is the same photograph, merged again",
            picture.file_name().unwrap_or_default().to_string_lossy()
        );
        let mut files = Vec::new();
        for file in record.iter().flat_map(|r| &r.files) {
            files.push(self.freeze(file)?);
        }
        let now = Whose::of(&self.edits);
        self.add_if(
            |h| h.closed.clone(),
            |h| {
                let by = h.signed(by)?;
                let was = h.lines.iter().rev().find_map(|l| l.whose.clone());
                ensure!(
                    was.as_ref()
                        .is_none_or(|w| (w.bytes, &w.print) != (now.bytes, &now.print)),
                    "{} is the picture that this history is for already",
                    now.name
                );
                let mut what = json!({"now": now, "was": was});
                if let Some(record) = &record {
                    what["picture_sha256"] = record.picture.as_str().into();
                    what["recipe_sha256"] = record.recipe.as_str().into();
                }
                let other = Other {
                    kind: MERGE.into(),
                    what,
                    marks: record.map(|r| r.marks).unwrap_or_default(),
                    reaches: None,
                    files,
                };
                let mut line = h.other(&by, "step", &other)?;
                h.tell(&mut line, say)?;
                if line.name.is_empty() {
                    line.name = MERGED.into();
                }
                line.seen = Some(h.saw(say.seen, &say.seen_check)?);
                line.needs = Some(SPOKEN);
                let on = h.steps_on(0);
                let (stands, waits) = h.lay(&on);
                if by.is_agent()
                    && let Some(why) =
                        h.held((&stands, &on), (&stands, &on), vec![Reach::Everywhere])?
                {
                    return Ok(h.refusal(line, why));
                }
                line.whose = Some(now);
                let done = Done {
                    unseen: h.others(&by, 0, line.seen.unwrap_or_default()),
                    author: by.name,
                    lines: vec![h.last() + 1],
                    waits,
                    ..Done::default()
                };
                Ok((vec![line], Ok(done)))
            },
        )
    }

    /// The picture that the steps which are on ask for, if any merge is among the
    /// lines.
    pub fn picture(&self) -> Option<Whose> {
        let of = |line: &Line, key: &str| {
            let what = line.what.as_ref()?.get(key)?.clone();
            serde_json::from_value::<Whose>(what).ok()
        };
        let merges = |l: &&Line| l.is("step") && l.kind == MERGE && l.on == 0;
        let first = self.lines.iter().find(merges)?;
        let on: HashSet<u64> = self.steps_on(0).into_iter().collect();
        let last = self.lines.iter().rev().filter(merges);
        match last.into_iter().find(|l| on.contains(&l.n)) {
            Some(line) => of(line, "now"),
            None => of(first, "was"),
        }
    }

    /// The marks of the merge that made it, as its step kept them.
    pub fn marks_of_the_picture(&self) -> Vec<String> {
        let on: HashSet<u64> = self.steps_on(0).into_iter().collect();
        let merge = |l: &&Line| l.is("step") && l.kind == MERGE && on.contains(&l.n);
        let last = self.lines.iter().rev().find(merge);
        last.map(|l| l.marks.clone()).unwrap_or_default()
    }

    /// Where that picture is.
    pub fn master(&self) -> Master {
        let Some(want) = self.picture() else {
            return Master::Beside;
        };
        if want.is_beside(&self.edits) == Some(true) {
            return Master::Beside;
        }
        match want.elsewhere(&self.edits) {
            Some(file) => Master::At(file),
            None => Master::Gone(format!(
                "the master before it, {} of {} bytes, is not in the folder any more",
                want.name, want.bytes
            )),
        }
    }

    /// The picture that whoever opens the photograph gets to see: the one that is
    /// asked for, or the last one when that is gone.
    pub fn shown_picture(&self) -> Option<Whose> {
        match self.master() {
            Master::Gone(_) => self.lines.iter().rev().find_map(|l| l.whose.clone()),
            _ => self.picture(),
        }
    }

    /// What a hand has to be told of the picture, when it is not the one under the
    /// photograph's own name.
    pub fn master_in_words(&self) -> Option<String> {
        match self.master() {
            Master::Beside => None,
            Master::At(file) => Some(format!(
                "the picture is the master of an earlier merge, {}",
                file.file_name().unwrap_or_default().to_string_lossy()
            )),
            Master::Gone(why) => Some(format!(
                "{why}, so the picture stays that of the last merge"
            )),
        }
    }
}
