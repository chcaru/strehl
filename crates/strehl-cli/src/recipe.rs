//! The form of a recipe file: one photograph's stack, engine, merge, hands and debts, as TOML. PROVISIONAL (format 0).
//!
//! Only this file knows the format. It reads, checks the form and writes back; `recipe-run.rs` acts on the result. A
//! key that this program does not know stops a recipe of this format by name, for a misspelt section would drop every
//! switch in it. In a recipe of another format it is kept and named, and the text comes back equal (rule 56): such a
//! recipe may be read, shown and carried on. It is not run: `recipe-run.rs` refuses it.

use std::path::Path;

use anyhow::{Context, Result, bail, ensure};
use toml_edit::{DocumentMut, Item, TableLike, Value};

/// The format this program writes and fully understands. 0 is provisional.
pub const FORMAT: i64 = 0;

/// One switch line, with its reason and places when it stands under `[merge]`.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct Line {
    pub key: String,
    pub value: String,
    pub why: Option<String>,
    /// Upright pixels of the full-size picture.
    pub places: Vec<[f64; 2]>,
}

#[derive(Debug, Default)]
pub struct Recipe {
    doc: DocumentMut,
    /// The parser gives every line a plain end; a file written on Windows gets its own back.
    windows_lines: bool,
    pub format: i64,
    pub label: String,
    /// The stack's identity (`recipe_run::identity`).
    pub files: Option<String>,
    /// SHA-256 of the placement map its places are true for.
    pub placement: Option<String>,
    /// SHA-256 of the program it was written for.
    pub program: Option<String>,
    pub arguments: Vec<String>,
    /// Switches that act before or after the merge.
    pub settings: Vec<Line>,
    pub merge: Vec<Line>,
    /// Reasons whose switch line is missing.
    pub loose_reasons: Vec<String>,
    pub hands: usize,
    /// `[fold]` and `[develop]`, where they stand: their form is checked, and nothing here acts on them.
    pub steps: Vec<&'static str>,
    /// Keys this program does not know.
    pub unknown: Vec<String>,
}

impl Recipe {
    pub fn read(path: &Path) -> Result<(Self, Vec<u8>)> {
        let bytes = std::fs::read(path)
            .with_context(|| format!("reading the recipe {}", path.display()))?;
        let text = std::str::from_utf8(&bytes).context("a recipe is a UTF-8 text file")?;
        let recipe =
            Self::parse(text).with_context(|| format!("in the recipe {}", path.display()))?;
        Ok((recipe, bytes))
    }

    /// The file's text again.
    pub fn to_text(&self) -> String {
        let text = self.doc.to_string();
        if self.windows_lines {
            text.replace('\n', "\r\n")
        } else {
            text
        }
    }

    pub fn parse(text: &str) -> Result<Self> {
        let doc: DocumentMut = text
            .parse()
            .context("this is not a TOML file that can be read")?;
        let mut r = Recipe {
            windows_lines: text.contains("\r\n"),
            ..Recipe::default()
        };
        r.format = doc
            .get("format")
            .with_context(|| format!("it does not say its format.\n  what to do  : write format = {FORMAT} as its first line."))?
            .as_integer()
            .context("format takes a whole number")?;
        for (key, item) in doc.iter() {
            match key {
                "format" => {}
                "stack" => {
                    let t = section(key, item)?;
                    r.label = text_of(t, key, "label")?.unwrap_or_default();
                    r.files = text_of(t, key, "files")?;
                    r.placement = text_of(t, key, "placement")?;
                    r.note_unknown(key, t, &["label", "files", "placement", "planes", "frame"]);
                }
                "engine" => {
                    let t = section(key, item)?;
                    r.program = text_of(t, key, "program")?;
                    text_of(t, key, "build")?;
                    if let Some(list) = t.get("arguments") {
                        r.arguments = list
                            .as_array()
                            .and_then(|a| {
                                a.iter().map(|v| v.as_str().map(str::to_string)).collect()
                            })
                            .context("[engine] arguments takes a list of words in quotes")?;
                    }
                    if let Some(settings) = t.get("settings") {
                        for (k, v) in section("engine.settings", settings)?.iter() {
                            r.settings.push(line("engine.settings", k, v)?);
                        }
                    }
                    r.note_unknown(key, t, &["program", "build", "arguments", "settings"]);
                }
                "merge" => r.read_merge(section(key, item)?)?,
                "fold" | "develop" => {
                    r.steps
                        .push(if key == "fold" { "[fold]" } else { "[develop]" });
                    let t = section(key, item)?;
                    text_of(t, key, "program")?;
                    r.note_unknown(key, t, &["program", "inside", "numbers"]);
                }
                "hand" => r.read_hands(item)?,
                "made" => {
                    let known = ["master", "picture", "program", "placement", "drawn"];
                    r.note_unknown(key, section(key, item)?, &known);
                }
                "owed" => {
                    section(key, item)?;
                }
                other if item.is_table_like() || item.is_array_of_tables() => {
                    r.unknown.push(format!("[{other}]"));
                }
                other => r.unknown.push(other.into()),
            }
        }
        ensure!(
            r.format != FORMAT || r.unknown.is_empty(),
            "format {FORMAT} has no {}.\n  what to do  : check the spelling. The sections are [stack], [engine], \
             [engine.settings], [merge], [merge.why], [fold], [develop], [[hand]], [made] and [owed]; a note of your \
             own goes behind a #.",
            r.unknown.join(", nor ")
        );
        r.doc = doc;
        Ok(r)
    }

    fn read_merge(&mut self, merge: &dyn TableLike) -> Result<()> {
        for (key, item) in merge.iter().filter(|(k, _)| *k != "why") {
            self.merge.push(line("merge", key, item)?);
        }
        let Some(why) = merge.get("why") else {
            return Ok(());
        };
        for (key, item) in section("merge.why", why)?.iter() {
            let (reason, places) = if let Some(text) = item.as_str() {
                (text.to_string(), Vec::new())
            } else {
                let name = format!("merge.why.{key}");
                let t = section(&name, item)?;
                self.note_unknown(&name, t, &["reason", "at"]);
                let reason = text_of(t, &name, "reason")?
                    .with_context(|| format!("[{name}] needs a reason"))?;
                (
                    reason,
                    t.get("at")
                        .map(|at| places(&name, at))
                        .transpose()?
                        .unwrap_or_default(),
                )
            };
            match self.merge.iter_mut().find(|l| l.key == key) {
                Some(line) => (line.why, line.places) = (Some(reason), places),
                None => self.loose_reasons.push(key.into()),
            }
        }
        Ok(())
    }

    fn read_hands(&mut self, item: &Item) -> Result<()> {
        let hands = item
            .as_array_of_tables()
            .context("a hand is written as [[hand]]")?;
        for (n, hand) in hands.iter().enumerate() {
            let name = format!("hand {}", n + 1);
            text_of(hand, &name, "what")?
                .with_context(|| format!("[{name}] needs what: the kind of hand it is"))?;
            match text_of(hand, &name, "hangs_on")?.as_deref() {
                Some("animal" | "master") => {}
                _ => bail!(
                    "[{name}] needs hangs_on = \"animal\" (it holds while the placement is the same) or \"master\" \
                     (it must be looked at again when the merge changes)"
                ),
            }
            if let Some(at) = hand.get("at") {
                places(&name, at)?;
            }
            self.note_unknown(
                &name,
                hand,
                &["what", "hangs_on", "at", "size", "file", "why", "numbers"],
            );
        }
        self.hands = hands.len();
        Ok(())
    }

    fn note_unknown(&mut self, section: &str, table: &dyn TableLike, known: &[&str]) {
        let new = table.iter().map(|(k, _)| k).filter(|k| !known.contains(k));
        self.unknown.extend(new.map(|k| format!("[{section}] {k}")));
    }
}

fn section<'a>(name: &str, item: &'a Item) -> Result<&'a dyn TableLike> {
    item.as_table_like()
        .with_context(|| format!("[{name}] is a section with lines of its own"))
}

fn text_of(t: &dyn TableLike, section: &str, key: &str) -> Result<Option<String>> {
    t.get(key)
        .map(|v| {
            v.as_str()
                .map(str::to_string)
                .with_context(|| format!("[{section}] {key} takes a text in quotes"))
        })
        .transpose()
}

fn line(section: &str, key: &str, item: &Item) -> Result<Line> {
    let value = match item.as_value() {
        Some(Value::String(v)) => v.value().clone(),
        Some(Value::Integer(v)) => v.value().to_string(),
        Some(Value::Float(v)) => v.value().to_string(),
        Some(Value::Boolean(v)) => bail!(
            "[{section}] {key} = {}: write \"on\" or \"off\" in quotes",
            v.value()
        ),
        _ => bail!("[{section}] {key} takes a word in quotes or a number"),
    };
    Ok(Line {
        key: key.into(),
        value,
        ..Line::default()
    })
}

/// `[x, y]` or a list of them.
fn places(section: &str, item: &Item) -> Result<Vec<[f64; 2]>> {
    let number = |v: &Value| v.as_integer().map(|i| i as f64).or_else(|| v.as_float());
    let pair = |v: &Value| -> Option<[f64; 2]> {
        let a = v.as_array()?;
        let xy = [number(a.get(0)?)?, number(a.get(1)?)?];
        (a.len() == 2 && xy.iter().all(|p| *p >= 0.0)).then_some(xy)
    };
    let found = item.as_value().and_then(|v| match pair(v) {
        Some(one) => Some(vec![one]),
        None => v.as_array()?.iter().map(pair).collect(),
    });
    let found = found.with_context(|| {
        format!("[{section}] at takes a place [x, y] in upright pixels of the full-size picture, or a list of places")
    })?;
    ensure!(!found.is_empty(), "[{section}] at holds no place");
    Ok(found)
}

#[cfg(test)]
#[path = "recipe-tests.rs"]
mod tests;
