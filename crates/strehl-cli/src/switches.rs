//! The register of the engine's switches (`switches.toml`): what each `STREHL_*` name does, the stage it acts at, its
//! values, its default and its rung on the ladder. Read only when a recipe asks; a render without one never parses it.

use std::sync::OnceLock;

use anyhow::{Context, Result, anyhow, bail};
use toml_edit::{DocumentMut, Item, Table};

const TEXT: &str = include_str!("switches.toml");

/// Where in a render a switch acts.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Stage {
    Before,
    Merge,
    After,
    Machine,
}

impl Stage {
    pub fn words(self) -> &'static str {
        match self {
            Stage::Before => "before the merge",
            Stage::Merge => "at the merge",
            Stage::After => "after the merge",
            Stage::Machine => "on the machine (threads, memory, device, caches, instruments)",
        }
    }
}

/// How far a switch has climbed.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Rung {
    Default,
    Cleared,
    NotTimed,
    NotCleared,
    Refused,
    Experiment,
    Machine,
}

/// What a switch takes besides its words.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Form {
    Words,
    Number(f64, f64),
    Int(f64, f64),
    Numbers(usize, f64, f64),
    Path,
    /// Only the engine's own reader can check it.
    Text,
}

#[derive(Clone, Debug)]
pub struct Switch {
    pub name: String,
    /// The short word a recipe may use.
    pub word: String,
    pub what: String,
    pub stage: Stage,
    pub values: Vec<String>,
    pub form: Form,
    pub default: String,
    pub shipped: Vec<String>,
    pub rung: Rung,
    pub timed: bool,
    pub owed: Vec<String>,
    pub record: String,
}

pub struct Register {
    pub switches: Vec<Switch>,
    /// Names in the sources that are no switches, with the reason.
    pub others: Vec<(String, String)>,
}

/// The register compiled into this program.
pub fn register() -> &'static Register {
    static REGISTER: OnceLock<Register> = OnceLock::new();
    REGISTER.get_or_init(|| parse(TEXT).expect("switches.toml is checked by a test"))
}

fn parse(text: &str) -> Result<Register> {
    let doc: DocumentMut = text.parse()?;
    let mut register = Register {
        switches: Vec::new(),
        others: Vec::new(),
    };
    for (name, item) in doc.iter() {
        let table = item
            .as_table()
            .with_context(|| format!("{name} is no table"))?;
        if name == "not-switches" {
            for (other, why) in table.iter() {
                register
                    .others
                    .push((other.into(), why.as_str().context("a reason")?.into()));
            }
        } else {
            register
                .switches
                .push(switch(name, table).with_context(|| name.to_string())?);
        }
    }
    Ok(register)
}

fn switch(name: &str, t: &Table) -> Result<Switch> {
    const KEYS: [&str; 13] = [
        "word", "what", "stage", "values", "form", "count", "range", "default", "shipped", "rung",
        "timed", "owed", "record",
    ];
    if let Some((key, _)) = t.iter().find(|(k, _)| !KEYS.contains(k)) {
        bail!("no such key: {key}");
    }
    let text = |key: &str| {
        t.get(key)
            .and_then(Item::as_str)
            .map(str::to_string)
            .ok_or_else(|| anyhow!("{key} is missing"))
    };
    let list = |key: &str| -> Vec<String> {
        t.get(key)
            .and_then(Item::as_array)
            .map(|a| {
                a.iter()
                    .filter_map(|v| v.as_str())
                    .map(str::to_string)
                    .collect()
            })
            .unwrap_or_default()
    };
    let range = || -> Result<(f64, f64)> {
        let a = t.get("range").and_then(Item::as_array).context("range")?;
        let v: Vec<f64> = a.iter().filter_map(|v| v.as_float()).collect();
        anyhow::ensure!(v.len() == 2 && v[0] < v[1], "range takes two numbers");
        Ok((v[0], v[1]))
    };
    let form = match t.get("form").and_then(Item::as_str) {
        None => Form::Words,
        Some("path") => Form::Path,
        Some("text") => Form::Text,
        Some("number") => range().map(|(a, b)| Form::Number(a, b))?,
        Some("int") => range().map(|(a, b)| Form::Int(a, b))?,
        Some("numbers") => {
            let (a, b) = range()?;
            let n = t.get("count").and_then(Item::as_integer).context("count")?;
            Form::Numbers(n as usize, a, b)
        }
        Some(other) => bail!("no such form: {other}"),
    };
    let made = Switch {
        name: name.into(),
        word: text("word")
            .unwrap_or_else(|_| name.trim_start_matches("STREHL_").to_ascii_lowercase()),
        what: text("what")?,
        stage: match text("stage")?.as_str() {
            "before" => Stage::Before,
            "merge" => Stage::Merge,
            "after" => Stage::After,
            "machine" => Stage::Machine,
            other => bail!("no such stage: {other}"),
        },
        values: list("values"),
        form,
        default: text("default")?,
        shipped: list("shipped"),
        rung: match text("rung")?.as_str() {
            "default" => Rung::Default,
            "cleared" => Rung::Cleared,
            "not-timed" => Rung::NotTimed,
            "not-cleared" => Rung::NotCleared,
            "refused" => Rung::Refused,
            "experiment" => Rung::Experiment,
            "machine" => Rung::Machine,
            other => bail!("no such rung: {other}"),
        },
        timed: t.get("timed").and_then(Item::as_bool).unwrap_or(true),
        owed: list("owed"),
        record: text("record")?,
    };
    anyhow::ensure!(
        made.form != Form::Words || !made.values.is_empty(),
        "it takes no value at all"
    );
    anyhow::ensure!(
        (made.stage == Stage::Machine) == (made.rung == Rung::Machine),
        "the machine is a stage and a rung together"
    );
    anyhow::ensure!(
        made.owed.is_empty() != matches!(made.rung, Rung::NotTimed | Rung::NotCleared),
        "a debt is named exactly when something is owed"
    );
    Ok(made)
}

/// The switch of this full name or short word.
pub fn find(key: &str) -> Option<&'static Switch> {
    register()
        .switches
        .iter()
        .find(|s| s.name.eq_ignore_ascii_case(key) || s.word == key)
}

/// The switch `key` with `value`, if it may stand where only `stage` acts; else why not, and what to do.
pub fn check(key: &str, value: &str, stage: Stage) -> Result<&'static Switch> {
    let s = known(key)?;
    if s.stage != stage {
        bail!(
            "{} ({}) acts {}, not {}.\n  what to do  : {}",
            s.word,
            s.name,
            s.stage.words(),
            stage.words(),
            match s.stage {
                Stage::Machine =>
                    "take the line out. A recipe describes a photograph, not a machine; set it in the environment.",
                Stage::Merge => "move the line to [merge], with its reason under [merge.why].",
                Stage::Before | Stage::After => "move the line to [engine.settings].",
            }
        );
    }
    s.takes(value)?;
    Ok(s)
}

/// The switch of this name, or a refusal that names the nearest ones.
pub fn known(key: &str) -> Result<&'static Switch> {
    if let Some(s) = find(key) {
        return Ok(s);
    }
    if let Some((_, why)) = register().others.iter().find(|(n, _)| n == key) {
        bail!("{key} is no switch: {why}.\n  what to do  : take the line out.");
    }
    let plain = key.to_ascii_lowercase().replace('-', "_");
    let plain = plain.trim_start_matches("strehl_");
    let mut near: Vec<(usize, &Switch)> = register()
        .switches
        .iter()
        .filter(|s| s.stage != Stage::Machine)
        .map(|s| (distance(plain, &s.word), s))
        .collect();
    near.sort_by_key(|(d, _)| *d);
    let near: Vec<&str> = near
        .iter()
        .filter(|(d, s)| *d <= 3 || s.word.contains(plain) || plain.contains(s.word.as_str()))
        .take(3)
        .map(|(_, s)| s.word.as_str())
        .collect();
    bail!(
        "this program knows no switch called {key}.\n  what to do  : {}",
        if near.is_empty() {
            "check the spelling against crates/strehl-cli/src/switches.toml, or use the program the recipe names.".into()
        } else {
            format!("check the spelling. Near it: {}.", near.join(", "))
        }
    )
}

fn distance(a: &str, b: &str) -> usize {
    let b: Vec<char> = b.chars().collect();
    let mut row: Vec<usize> = (0..=b.len()).collect();
    for (i, x) in a.chars().enumerate() {
        let mut corner = row[0];
        row[0] = i + 1;
        for (j, y) in b.iter().enumerate() {
            let next = (corner + usize::from(x != *y)).min(row[j].min(row[j + 1]) + 1);
            corner = row[j + 1];
            row[j + 1] = next;
        }
    }
    row[b.len()]
}

impl Switch {
    /// Whether the switch takes this value.
    pub fn takes(&self, value: &str) -> Result<()> {
        let number =
            |v: &str, a: f64, b: f64| v.trim().parse::<f64>().is_ok_and(|x| (a..=b).contains(&x));
        let good = !value.trim().is_empty()
            && (self.values.iter().any(|v| v == value)
                || match self.form {
                    Form::Words => false,
                    Form::Path | Form::Text => true,
                    Form::Number(a, b) => number(value, a, b),
                    Form::Int(a, b) => value.parse::<u64>().is_ok() && number(value, a, b),
                    Form::Numbers(n, a, b) => {
                        value.split(',').count() == n && value.split(',').all(|v| number(v, a, b))
                    }
                });
        if good {
            return Ok(());
        }
        bail!(
            "{} ({}) does not take {value:?}.\n  what to do  : write {}; or leave the line out, which means {}.",
            self.word,
            self.name,
            self.takes_words(),
            self.default
        )
    }

    fn takes_words(&self) -> String {
        let mut words = self.values.clone();
        match self.form {
            Form::Words => {}
            Form::Number(a, b) => words.push(format!("a number from {a} to {b}")),
            Form::Int(a, b) => words.push(format!("a whole number from {a} to {b}")),
            Form::Numbers(n, a, b) => {
                words.push(format!("{n} numbers from {a} to {b} with commas between"))
            }
            Form::Path => words.push("a path".into()),
            Form::Text => words.push("the text its reader expects".into()),
        }
        words.join(", or ")
    }

    /// The marks this value carries into a picture's file.
    pub fn marks(&self, value: &str) -> Vec<&'static str> {
        let number = |v: &str| v.parse::<f64>().ok();
        let same = |v: &str| v == value || (number(v).is_some() && number(v) == number(value));
        if self.rung == Rung::Machine {
            return vec!["machine"];
        }
        if same(&self.default) || self.shipped.iter().any(|v| same(v)) {
            return vec!["default"];
        }
        match self.rung {
            Rung::Cleared => vec!["timed and cleared"],
            Rung::NotTimed => vec!["NOT TIMED"],
            Rung::NotCleared if self.timed => vec!["NOT CLEARED"],
            Rung::NotCleared => vec!["NOT CLEARED", "NOT TIMED"],
            Rung::Refused => vec!["REFUSED AS A DEFAULT"],
            Rung::Default | Rung::Experiment | Rung::Machine => vec!["EXPERIMENT"],
        }
    }

    /// What is still owed on a picture made with this value.
    pub fn debts(&self, value: &str) -> &[String] {
        if self.marks(value) == ["default"] {
            &[]
        } else {
            &self.owed
        }
    }
}

#[cfg(test)]
#[path = "switches-tests.rs"]
mod tests;
