//! A photograph that was merged again in its own place (build step P2, part g).
//! The new master is a step like any other: it says which picture it made and by
//! which recipe, both by content, and its undo asks for the picture before it.
use super::*;

/// The kind of such a step.
pub const MERGE: &str = "merge";
/// Its name, if nobody gives it another.
const MERGED: &str = "merged again";
/// What the render's record beside a picture ends in.
const MADE: &str = ".made.toml";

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
    /// What is still to be checked of it.
    owed: Vec<String>,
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
        let made = with_ending(picture, MADE);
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
            owed: quoted(&text, "owed"),
            files: std::iter::once(made)
                .chain(Some(file).filter(same))
                .collect(),
            recipe,
        }))
    }
}

/// What the pictures of other captures owe whose light goes into a layer, by the records
/// beside them: their marks, and a line for each debt that says whose it is.
pub(super) fn owed_by_passes(passes: &[(String, PathBuf)]) -> Result<Vec<String>> {
    let mut owed = Vec::new();
    let mut add = |word: String| {
        if !owed.contains(&word) {
            owed.push(word);
        }
    };
    for (name, file) in passes {
        let record = Record::beside(file).with_context(|| {
            format!("reading the picture of the pass {name}, {}", file.display())
        })?;
        let Some(record) = record else {
            if with_ending(file, MADE).is_file() {
                add("NOT CLEARED".into());
                add(format!(
                    "the pass {name}: the record beside it is of another picture, so nobody knows its marks"
                ));
            }
            continue;
        };
        let (marks, lines): (Vec<_>, Vec<_>) = record
            .marks
            .into_iter()
            .chain(record.owed)
            .partition(|w| crate::RUN_MARKS.contains(&w.as_str()));
        marks.into_iter().for_each(&mut add);
        for line in lines {
            add(format!("the pass {name}: {line}"));
        }
    }
    Ok(owed)
}

impl Whose {
    /// The marks and debts of this picture, by the records beside the files that are
    /// this picture and its linear master, under whatever name they were kept. `None`:
    /// there is no such record.
    fn recorded(&self, edits: &Path) -> Option<[Vec<String>; 2]> {
        let files = [self.elsewhere(edits), self.developed(edits).ok()];
        let mut found: Option<[Vec<String>; 2]> = None;
        for file in files.into_iter().flatten() {
            let Ok(Some(record)) = Record::beside(&file) else {
                continue;
            };
            let all = found.get_or_insert_default();
            for (words, more) in all.iter_mut().zip([record.marks, record.owed]) {
                for word in more {
                    if !words.contains(&word) {
                        words.push(word);
                    }
                }
            }
        }
        found
    }
}

impl Line {
    fn pictured(&self, key: &str) -> Option<Whose> {
        let what = self.what.as_ref()?.get(key)?.clone();
        serde_json::from_value(what).ok()
    }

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
        let now = Whose::with_linear(&self.edits);
        // Of the picture that goes: a render has written over the record that lay
        // here, so it is the one beside the copy that somebody kept.
        let replaced = self.lines.iter().rev().find_map(|l| l.whose.clone());
        let its_own = replaced.as_ref().and_then(|w| w.recorded(&self.edits));
        self.add_if(
            |h| h.closed.clone(),
            |h| {
                let by = h.signed(by)?;
                let was = h.lines.iter().rev().find_map(|l| l.whose.clone());
                let picture = was
                    .as_ref()
                    .is_none_or(|w| (w.bytes, &w.print) != (now.bytes, &now.print));
                let linear = was.as_ref().and_then(|w| w.linear.as_ref());
                ensure!(
                    picture || linear.is_some_and(|l| Some(l) != now.linear.as_ref()),
                    "{} is the picture that this history is for already",
                    now.name
                );
                ensure!(
                    picture || by.kind == Hand::Person,
                    "{} is the picture that this history is for already, and only the linear master \
                     beside it (master.tiff) is another one. The record beside {} says nothing of \
                     that, so only a person says that it is the same photograph",
                    now.name,
                    now.name
                );
                let mut what = json!({"now": now, "was": was});
                if let Some(record) = &record {
                    // Its own words, also when it has none: that is not the same as
                    // no record.
                    what["marks"] = json!(record.marks);
                    what["owed"] = json!(record.owed);
                    what["picture_sha256"] = record.picture.as_str().into();
                    what["recipe_sha256"] = record.recipe.as_str().into();
                }
                if let Some([marks, owed]) = its_own.filter(|_| was == replaced) {
                    what["was_marks"] = json!(marks);
                    what["was_owed"] = json!(owed);
                }
                let mut line = Line::new(&by, "step");
                line.kind = MERGE.into();
                line.what = Some(what);
                line.files = files;
                line.marks = record.map(|r| r.marks).unwrap_or_default();
                if line.marks.is_empty() {
                    line.marks = vec![Mark::NotDeclared.word().into()];
                }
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

    /// The merges among the lines. A step of that kind counts only as
    /// [`Self::merged_again`] writes it: it takes over from the picture that the
    /// history was for, it is itself what the history is for from there on, nobody
    /// has touched the line, and an agent's has the render's own record of that
    /// picture with it. Any other moves nothing, and is said.
    fn merges(&self) -> impl DoubleEndedIterator<Item = &Line> {
        // A line that was cut out for good may have been what said it.
        let (mut was, mut cut): (Option<&Whose>, bool) = (None, false);
        let mut merges = Vec::new();
        for line in &self.lines {
            let was_it = |w: &Option<Whose>| cut || w.as_ref() == was;
            if line.is("step") && line.kind == MERGE && self.is_a_merge(line, was_it) {
                merges.push(line);
            }
            cut = line.is("cut") || (cut && line.whose.is_none());
            was = line.whose.as_ref().or(was);
        }
        merges.into_iter()
    }

    fn is_a_merge(&self, line: &Line, was_it: impl Fn(&Option<Whose>) -> bool) -> bool {
        let whole = line.on == 0 && !self.by_hand.contains(&line.n);
        let takes_over = line.pictured("now") == line.whose && was_it(&line.pictured("was"));
        whole && takes_over && self.has_the_record(line) != Some(false)
    }

    /// Is the render's record that an agent's step brings this very picture's? The
    /// copy may be gone since: `None`. The person needs none.
    fn has_the_record(&self, line: &Line) -> Option<bool> {
        if !line.by.is_agent() {
            return Some(true);
        }
        let what = line.what.as_ref();
        let named = what.and_then(|w| w["picture_sha256"].as_str());
        let made = line.files.iter().find(|f| f.name.ends_with(MADE));
        let (Some(named), Some(made)) = (named, made) else {
            return Some(false);
        };
        let text = std::fs::read_to_string(self.thawed(made).ok()?).ok()?;
        let says = quoted(&text, "picture_sha256");
        Some(says.first().map(String::as_str) == Some(named))
    }

    pub(super) fn look_at_merges(&mut self) {
        let good: HashSet<u64> = self.merges().map(|l| l.n).collect();
        let other = |l: &&Line| l.is("step") && l.kind == MERGE && !good.contains(&l.n);
        let other: Vec<u64> = self.lines.iter().filter(other).map(|l| l.n).collect();
        if !other.is_empty() {
            self.noticed.push(format!(
                "a new master that its own call did not write ({}): it changes no picture",
                listed(&other)
            ));
        }
    }

    /// The picture that the steps which are on ask for, if any merge is among the
    /// lines.
    pub fn picture(&self) -> Option<Whose> {
        let on: HashSet<u64> = self.steps_on(0).into_iter().collect();
        let first = self.merges().next()?;
        match self.merges().rfind(|l| on.contains(&l.n)) {
            // A tag may have been written into it since, and a person said that it
            // is the same. Up to the next merge that counts.
            Some(line) => {
                let next = self
                    .merges()
                    .find(|m| m.n > line.n)
                    .map_or(u64::MAX, |m| m.n);
                let mut since = self
                    .lines
                    .iter()
                    .rev()
                    .filter(|l| l.n < next && l.n >= line.n);
                since.find_map(|l| l.whose.clone())
            }
            None => first.pictured("was"),
        }
    }

    /// The marks of the picture that is asked for and what is still to be checked of
    /// it: as the record said that its own merge brought, and as the merge after it
    /// found them beside the copy that was kept. A record without a mark has none, and
    /// so has a picture without a record: that is how every picture is judged that lies
    /// there under the photograph's name.
    pub fn marks_of_the_picture(&self) -> Vec<String> {
        let on: HashSet<u64> = self.steps_on(0).into_iter().collect();
        let own = self.merges().rfind(|l| on.contains(&l.n));
        let next = self.merges().find(|l| own.is_none_or(|o| l.n > o.n));
        let mut all: Vec<String> = Vec::new();
        for (line, keys) in [(own, ["marks", "owed"]), (next, ["was_marks", "was_owed"])] {
            let what = line.and_then(|l| l.what.as_ref());
            for said in keys.iter().filter_map(|key| what?.get(key)) {
                let said: Vec<String> = serde_json::from_value(said.clone()).unwrap_or_default();
                all.extend(said);
            }
        }
        // A step of before its record's words were kept apart.
        if let Some(own) = own
            && own.what.as_ref().is_none_or(|w| w.get("marks").is_none())
        {
            all.extend(own.marks.iter().cloned());
            all.retain(|m| m != Mark::NotDeclared.word());
        }
        let mut seen = HashSet::new();
        all.retain(|m| seen.insert(m.clone()));
        all
    }

    /// Where that picture is.
    pub fn master(&self) -> Master {
        let Some(want) = self.picture() else {
            return Master::Beside;
        };
        let last = self.lines.iter().rev().find_map(|l| l.whose.as_ref());
        let beside = want.is_beside(&self.edits) == Some(true);
        if beside && (last == Some(&want) || want.has_its_linear(&self.edits)) {
            return Master::Beside;
        }
        match want.developed(&self.edits) {
            Ok(file) => Master::At(file),
            Err(why) => Master::Gone(why),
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
