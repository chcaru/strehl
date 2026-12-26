//! The register of the engine's switches (`switches.toml`): what each `STREHL_*` name does, the stage it acts at, its
//! values, its default and its rung on the ladder. Parsed once a run, when a recipe asks or a setting or option is given.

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
    /// Timed under rule 51. Where the register does not say, it was not.
    pub timed: bool,
    /// Every check still open but the timings.
    pub owed: Vec<String>,
    /// Where the rung was read.
    pub source: Option<String>,
    /// Values that the desktop's own controls send. Without a recipe a render with one stores its lens fit, as ever,
    /// and a render that the desktop starts with one gets no record.
    pub offered: Vec<String>,
    /// Whether it can move the lens fit that a render stores for others.
    pub moves_fit: bool,
    pub record: String,
}

/// What an option of `strehl stack` acts on.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Acts {
    /// Where files lie.
    Place,
    Machine,
    /// The owner's own choice of tone or frame.
    Look,
    Merge,
}

#[derive(Clone, Debug)]
pub struct Opt {
    pub name: String,
    pub acts: Acts,
    /// Values that need no mark.
    pub plain: Vec<String>,
    /// Values that the desktop's own controls send; `any` is every value.
    pub offered: Vec<String>,
}

/// One option as a command gave it: its long name and its values.
pub type Given = (String, Vec<String>);

pub struct Register {
    pub switches: Vec<Switch>,
    /// Names in the sources that are no switches, with the reason.
    pub others: Vec<(String, String)>,
    pub options: Vec<Opt>,
}

const NOT_CLEARED: &str = "NOT CLEARED";
const NOT_TIMED: &str = "NOT TIMED";

impl Opt {
    /// Whether the desktop's own controls send these values.
    pub fn is_offered(&self, values: &[String]) -> bool {
        let sent = |v: &String| self.offered.contains(&v.trim().to_ascii_lowercase());
        self.offered.iter().any(|w| w == "any") || (!values.is_empty() && values.iter().all(sent))
    }

    /// The marks of these values; none for an option that leaves the merge alone or keeps its ordinary value.
    pub fn marks(&self, values: &[String]) -> Vec<&'static str> {
        let plain = |v: &String| self.plain.iter().any(|p| p.eq_ignore_ascii_case(v.trim()));
        if self.acts != Acts::Merge || (!values.is_empty() && values.iter().all(plain)) {
            return Vec::new();
        }
        vec!["EXPERIMENT", NOT_CLEARED, NOT_TIMED]
    }
}

/// The option of `strehl stack` with this long name.
pub fn option(name: &str) -> Option<&'static Opt> {
    register().options.iter().find(|o| o.name == name)
}

/// The marks of an option as given. One that the register does not hold is marked: nothing vouches for it.
pub fn option_marks((name, values): &Given) -> Vec<&'static str> {
    match option(name) {
        Some(o) => o.marks(values),
        None => vec!["EXPERIMENT", NOT_CLEARED, NOT_TIMED],
    }
}

/// What is owed on a picture made with a marked option.
pub const OPTION_DEBT: &str = "every check: this option changes the merge and was never on the ladder; timings \
                               with peak memory (rule 51)";

/// An option in one word, as `--name=value`. A path is cut to its file's name.
pub fn option_word((name, values): &Given) -> String {
    let short = |v: &String| match option(name).map(|o| o.acts) {
        Some(Acts::Place) => file_name(v),
        _ if v.contains(['/', '\\']) => file_name(v),
        _ => v.clone(),
    };
    if values.is_empty() {
        format!("--{name}")
    } else {
        format!(
            "--{name}={}",
            values.iter().map(short).collect::<Vec<_>>().join(",")
        )
    }
}

fn file_name(path: &str) -> String {
    path.rsplit(['/', '\\']).next().unwrap_or(path).to_string()
}

/// The options of this command, and whether a recipe is in force.
static RUN: OnceLock<(Vec<Given>, bool)> = OnceLock::new();

/// Remember this command's options, and whether it renders by recipe, for [`trials`].
pub fn note_run(given: &[Given], recipe: bool) {
    let _ = RUN.set((given.to_vec(), recipe));
}

/// Every setting of this render that is off its default and can move the lens fit it measures: such a fit must not
/// reach a store that other photographs read. What the desktop's own controls send is passed over unless a recipe is
/// in force: those renders have always stored their fit, and short stacks live on it.
pub fn trials(environment: &[(String, String)]) -> Vec<String> {
    #[cfg(test)]
    let (options, recipe) = PRETENDED.with_borrow(|p| (p.1.clone(), p.2));
    #[cfg(not(test))]
    let (options, recipe) = RUN.get().cloned().unwrap_or_default();
    let switches = register().switches.iter().filter(|s| {
        s.stage != Stage::Machine
            && s.moves_fit
            && environment.iter().any(|(n, v)| {
                *n == s.name && !s.is_off(v) && !s.is_plain(v) && (recipe || !s.is_offered(v))
            })
    });
    let offered = |(name, values): &Given| option(name).is_some_and(|o| o.is_offered(values));
    let options = options
        .iter()
        .filter(|g| !option_marks(g).is_empty() && (recipe || !offered(g)));
    switches
        .map(|s| s.name.clone())
        .chain(options.map(option_word))
        .collect()
}

impl Switch {
    /// The value as it may be written into a file that travels: no private folder.
    pub fn shown(&self, value: &str) -> String {
        match (self.stage, value.contains(['/', '\\'])) {
            (_, false) => value.into(),
            (Stage::Machine, true) => "(a path)".into(),
            (_, true) => file_name(value),
        }
    }
}

/// This process's `STREHL_*` settings.
pub fn environment() -> Vec<(String, String)> {
    let all = std::env::vars_os().filter_map(|(k, v)| {
        Some((
            k.into_string().ok()?.to_ascii_uppercase(),
            v.into_string().ok()?,
        ))
    });
    let all = all.filter(|(n, _)| n.starts_with("STREHL_"));
    #[cfg(test)]
    let all = all.chain(PRETENDED.with_borrow(|p| p.0.clone()));
    all.collect()
}

/// Settings, options, and whether a recipe is in force.
#[cfg(test)]
type Pretended = (Vec<(String, String)>, Vec<Given>, bool);

#[cfg(test)]
thread_local! {
    static PRETENDED: std::cell::RefCell<Pretended> = const { std::cell::RefCell::new((Vec::new(), Vec::new(), false)) };
}

/// Run `f` as if these settings stood in the environment of this thread. A name that begins with `--` is an option.
#[cfg(test)]
pub fn pretend<T>(pairs: &[(&str, &str)], recipe: bool, f: impl FnOnce() -> T) -> T {
    let own = |(n, v): &(&str, &str)| (n.to_string(), v.to_string());
    let (options, settings): (Vec<_>, Vec<_>) =
        pairs.iter().partition(|(n, _)| n.starts_with("--"));
    let options = options
        .iter()
        .map(|(n, v)| (n[2..].to_string(), vec![v.to_string()]));
    PRETENDED.set((
        settings.iter().map(own).collect(),
        options.collect(),
        recipe,
    ));
    let out = f();
    PRETENDED.take();
    out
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
        options: Vec::new(),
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
        } else if name == "options" {
            for (option, item) in table.iter() {
                register
                    .options
                    .push(one_option(option, item).with_context(|| format!("[options] {option}"))?);
            }
        } else {
            register
                .switches
                .push(switch(name, table).with_context(|| name.to_string())?);
        }
    }
    Ok(register)
}

fn one_option(name: &str, item: &Item) -> Result<Opt> {
    let t = item.as_table_like().context("takes { acts = ... }")?;
    let list = |key: &str| {
        let words = t.get(key).and_then(Item::as_array).into_iter().flatten();
        words
            .filter_map(|v| v.as_str().map(str::to_string))
            .collect()
    };
    Ok(Opt {
        name: name.into(),
        acts: match t.get("acts").and_then(Item::as_str) {
            Some("place") => Acts::Place,
            Some("machine") => Acts::Machine,
            Some("look") => Acts::Look,
            Some("merge") => Acts::Merge,
            other => bail!("no such place to act: {other:?}"),
        },
        plain: list("plain"),
        offered: list("offered"),
    })
}

fn switch(name: &str, t: &Table) -> Result<Switch> {
    const KEYS: [&str; 16] = [
        "word", "what", "stage", "values", "form", "count", "range", "default", "shipped", "rung",
        "timed", "owed", "source", "fit", "offered", "record",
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
        offered: list("offered"),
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
        timed: t.get("timed").and_then(Item::as_bool).unwrap_or(false),
        owed: list("owed"),
        source: text("source").ok(),
        moves_fit: t.get("fit").and_then(Item::as_bool).unwrap_or(true),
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
    let waits = matches!(made.rung, Rung::NotTimed | Rung::NotCleared);
    if waits {
        anyhow::ensure!(
            t.get("timed").and_then(Item::as_bool).is_some(),
            "it waits, so it must say whether it was timed: timed = true or false"
        );
        anyhow::ensure!(
            made.source.is_some(),
            "it waits, so it must say where its rung was read: source"
        );
    }
    // One rule: any open check besides the timings means not cleared, and nothing else does.
    anyhow::ensure!(
        made.owed.is_empty() == (made.rung != Rung::NotCleared),
        "a check other than the timings is owed exactly when the rung is not-cleared"
    );
    anyhow::ensure!(
        !(made.rung == Rung::NotTimed && made.timed),
        "it was timed and nothing else is owed: that is cleared"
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

    /// Whether the desktop's own controls send this value.
    pub fn is_offered(&self, value: &str) -> bool {
        self.offered.contains(&value.trim().to_ascii_lowercase())
    }

    /// Whether this value is another way to write that a switch is off which is off by default.
    pub fn is_off(&self, value: &str) -> bool {
        matches!(value.trim(), "" | "0") && self.default == "off"
    }

    /// Whether this value is what an ordinary render uses.
    pub fn is_plain(&self, value: &str) -> bool {
        let number = |v: &str| v.parse::<f64>().ok();
        let same = |v: &str| v == value || (number(v).is_some() && number(v) == number(value));
        same(&self.default) || self.shipped.iter().any(|v| same(v))
    }

    /// The marks this value carries into a picture's file. Every value that is neither what ships nor cleared says
    /// NOT CLEARED, so that one word finds them all.
    pub fn marks(&self, value: &str) -> Vec<&'static str> {
        if self.rung == Rung::Machine {
            return vec!["machine"];
        }
        if self.is_plain(value) {
            return vec!["default"];
        }
        let mut marks = match self.rung {
            Rung::Cleared => return vec!["timed and cleared"],
            Rung::NotTimed => Vec::new(),
            Rung::NotCleared => vec![NOT_CLEARED],
            Rung::Refused => vec!["REFUSED AS A DEFAULT", NOT_CLEARED],
            Rung::Default | Rung::Experiment | Rung::Machine => vec!["EXPERIMENT", NOT_CLEARED],
        };
        if !self.timed {
            marks.push(NOT_TIMED);
        }
        marks
    }

    /// What is still owed on a picture made with this value. Never empty for a value that carries a mark in capitals.
    pub fn debts(&self, value: &str) -> Vec<String> {
        if self.rung == Rung::Machine || self.rung == Rung::Cleared || self.is_plain(value) {
            return Vec::new();
        }
        let mut debts = match self.rung {
            Rung::Refused => vec![format!(
                "nothing would clear it: it was measured and refused as a default ({})",
                self.source.as_ref().unwrap_or(&self.record)
            )],
            Rung::Default => vec![format!(
                "every check: an ordinary render uses {}, and this value is a comparison arm",
                self.default
            )],
            Rung::Experiment => {
                vec!["every check: a knob or a control arm that was never on the ladder".into()]
            }
            _ => self.owed.clone(),
        };
        if !self.timed {
            debts.push("timings with peak memory (rule 51)".into());
        }
        debts
    }
}

#[cfg(test)]
#[path = "switches-tests.rs"]
mod tests;
