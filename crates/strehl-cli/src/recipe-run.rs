//! What the engine does with a recipe: check it against the register, the stack and the running program, put its
//! switches in force, and write beside the master what ran. `recipe.rs` holds the format, `switches.rs` the register.
//!
//! `Plan::put_in_force` is the one place where a recipe's switches reach the code that reads them.

use std::ffi::OsString;
use std::io::Read;
use std::path::{Path, PathBuf};

use anyhow::{Context, Result, bail, ensure};
use sha2::{Digest, Sha256};
use toml_edit::{Array, ArrayOfTables, DocumentMut, Item, Table, value};

use crate::recipe::{FORMAT, Line, Recipe};
use crate::switches::{self, Given, Stage, Switch};

const PREFIX: &str = "STREHL_";
const WARPMAP: &str = "STREHL_WARPMAP";

/// The start of a new recipe from an old one.
const START_FROM: &str = "python scripts/bench/recipe.py start-from";

/// What a check is made against.
pub struct Here<'a> {
    pub stack: &'a Path,
    pub limit: Option<usize>,
    /// The command's options as given (`stack_options`).
    pub options: &'a [Given],
    pub environment: Vec<(String, String)>,
    /// SHA-256 of the running program.
    pub program: &'a str,
}

/// One switch the recipe sets.
#[derive(Debug)]
pub struct Set {
    pub switch: &'static Switch,
    pub line: Line,
}

/// A recipe that may run here.
#[derive(Debug)]
pub struct Plan {
    path: PathBuf,
    bytes: Vec<u8>,
    recipe: Recipe,
    files: String,
    program: String,
    options: Vec<Given>,
    sets: Vec<Set>,
    /// Inherited switches that change pixels: removed.
    ignored: Vec<(String, String)>,
    /// Inherited machine switches: kept.
    kept: Vec<(String, String)>,
    warnings: Vec<String>,
    kept_unknown: Vec<String>,
}

fn sha(bytes: &[u8]) -> String {
    Sha256::digest(bytes)
        .iter()
        .map(|b| format!("{b:02x}"))
        .collect()
}

fn sha_file(path: &Path) -> Result<String> {
    let mut hasher = Sha256::new();
    let mut file =
        std::fs::File::open(path).with_context(|| format!("reading {}", path.display()))?;
    let mut buffer = vec![0u8; 1 << 20];
    loop {
        match file.read(&mut buffer)? {
            0 => break,
            n => hasher.update(&buffer[..n]),
        }
    }
    Ok(hasher
        .finalize()
        .iter()
        .map(|b| format!("{b:02x}"))
        .collect())
}

/// A stack's identity: SHA-256 over the name and size of each RAW file, in order of name. Frame files carry the same
/// names in every capture, so the sizes tell stacks apart; a stack that is compacted later gets another identity.
pub fn identity(stack: &Path) -> Result<String> {
    let mut text = String::new();
    for path in crate::raw_paths(stack, None)? {
        let name = path.file_name().unwrap_or_default().to_string_lossy();
        text.push_str(&format!("{name}\t{}\n", std::fs::metadata(&path)?.len()));
    }
    Ok(sha(text.as_bytes()))
}

/// Read a recipe and check it for this run. Nothing is changed.
pub fn check(path: &Path, here: Here) -> Result<Plan> {
    let (recipe, bytes) = Recipe::read(path)?;
    let mut warnings = Vec::new();
    if recipe.format != FORMAT {
        warnings.push(format!(
            "the recipe is written in format {}, this program knows format {FORMAT}: what it knows is used, the rest \
             is kept",
            recipe.format
        ));
    }

    let mut sets: Vec<Set> = Vec::new();
    for (lines, merge) in [(&recipe.settings, false), (&recipe.merge, true)] {
        for line in lines {
            // Before and after the merge share one section; `check` words the refusal of any other stage.
            let stage = match switches::find(&line.key) {
                Some(s) if !merge && s.stage != Stage::Machine && s.stage != Stage::Merge => {
                    s.stage
                }
                _ if merge => Stage::Merge,
                _ => Stage::After,
            };
            let switch = switches::check(&line.key, &line.value, stage)?;
            ensure!(
                sets.iter().all(|s| s.switch.name != switch.name),
                "{} ({}) stands in the recipe twice.\n  what to do  : keep one line.",
                switch.word,
                switch.name
            );
            if merge && line.why.is_none() {
                warnings.push(format!("[merge.why] gives no reason for {}", line.key));
            }
            sets.push(Set {
                switch,
                line: line.clone(),
            });
        }
    }
    for key in &recipe.loose_reasons {
        warnings.push(format!(
            "[merge.why] gives a reason for {key}, which [merge] does not set"
        ));
    }

    let files = identity(here.stack)?;
    match recipe.files.as_deref() {
        Some(named) if named == files => {}
        named => bail!(
            "{}\n  what to do  : start a recipe for this stack from it:\n    {START_FROM} {} {} NEW.recipe.toml\n  \
             That copies [engine] and the [merge] lines with their reasons. It leaves [stack], [made], the hands, the \
             places, [fold] and [develop] behind, for they belong to the other photograph.\n  or          : if this \
             is its photograph (compacted since, for example), write under [stack]\n    files = \"{files}\"",
            match named {
                Some(named) => format!(
                    "this recipe belongs to another stack ({}, files {}); this folder holds files {}.",
                    recipe.label,
                    short(named),
                    short(&files)
                ),
                None =>
                    "this recipe does not say which stack it belongs to ([stack] files is missing)."
                        .into(),
            },
            path.display(),
            here.stack.display(),
        ),
    }
    match recipe.program.as_deref() {
        Some(p) if p == here.program => {}
        Some(p) => warnings.push(format!(
            "the recipe was written for program {}, this is {}: the picture may differ from the one it describes",
            short(p),
            short(here.program)
        )),
        None => warnings.push("the recipe names no program ([engine] program)".into()),
    }
    if let Some(n) = here.limit {
        warnings.push(format!(
            "--limit {n}: a part of the stack only, not the recipe's picture"
        ));
    }
    let named = crate::stack_options(
        ["strehl", "stack", "."]
            .into_iter()
            .map(String::from)
            .chain(recipe.arguments.iter().cloned())
            .map(Into::into),
    )
    .map_err(|e| anyhow::anyhow!("[engine] arguments cannot be used: {e}"))?;
    let extra = difference(here.options, &named);
    let absent = difference(&named, here.options);
    if !extra.is_empty() {
        warnings.push(format!(
            "options that the recipe does not name: {}",
            extra.join(" ")
        ));
    }
    if !absent.is_empty() {
        warnings.push(format!(
            "options that the recipe names and the command lacks: {}",
            absent.join(" ")
        ));
    }

    let (mut ignored, mut kept) = (Vec::new(), Vec::new());
    for (name, setting) in here.environment {
        let name = name.to_ascii_uppercase();
        if !name.starts_with(PREFIX) {
            continue;
        }
        match switches::find(&name) {
            Some(s) if s.stage == Stage::Machine => kept.push((name, setting)),
            _ => ignored.push((name, setting)),
        }
    }
    ignored.sort();
    kept.sort();
    let map = kept
        .iter()
        .find(|(n, _)| n == WARPMAP)
        .map(|(_, v)| PathBuf::from(v));
    let map = map
        .filter(|m| m.is_file())
        .map(|m| sha_file(&m))
        .transpose()?;
    match (recipe.placement.as_deref(), map.as_deref()) {
        (Some(named), Some(map)) if named == map => {}
        (Some(named), Some(map)) => warnings.push(format!(
            "the recipe's places are true for placement {}, this run uses {}: look at them again",
            short(named),
            short(map)
        )),
        (Some(named), None) => warnings.push(format!(
            "no placement file is named ({WARPMAP}), so nothing can say whether this is the recipe's placement {}",
            short(named)
        )),
        (None, _) => {}
    }
    let kept_unknown = recipe.unknown.clone();
    Ok(Plan {
        path: path.to_path_buf(),
        bytes,
        recipe,
        files,
        program: here.program.into(),
        options: here.options.to_vec(),
        sets,
        ignored,
        kept,
        warnings,
        kept_unknown,
    })
}

fn short(hash: &str) -> &str {
    hash.get(..12).unwrap_or(hash)
}

/// Options of `a` that `b` lacks or gives another value. Where files lie, and what is only written besides, do not count.
fn difference(a: &[Given], b: &[Given]) -> Vec<String> {
    let pictures = |g: &&Given| {
        !switches::option(&g.0)
            .is_some_and(|o| matches!(o.acts, switches::Acts::Place | switches::Acts::Machine))
    };
    a.iter()
        .filter(pictures)
        .filter(|g| !b.contains(g))
        .map(switches::option_word)
        .collect()
}

impl Plan {
    /// Put the recipe's switches in force for this process, and take the inherited ones out.
    ///
    /// # Safety
    /// No other thread may run: the environment is written.
    pub unsafe fn put_in_force(&self) {
        for (name, _) in &self.ignored {
            unsafe { std::env::remove_var(name) };
        }
        for set in &self.sets {
            unsafe { std::env::set_var(&set.switch.name, &set.line.value) };
        }
    }

    /// The plan in plain lines, for the log.
    pub fn lines(&self) -> Vec<String> {
        let mut out = vec![format!(
            "recipe          : {} ({}), sha256 {}",
            self.path.file_name().unwrap_or_default().to_string_lossy(),
            self.recipe.label,
            sha(&self.bytes)
        )];
        for set in &self.sets {
            let marks = set.switch.marks(&set.line.value);
            out.push(format!(
                "  {} = {}  [{}]  {}",
                set.switch.word,
                set.line.value,
                marks.join(", "),
                set.switch.name
            ));
            for debt in set.switch.debts(&set.line.value) {
                out.push(format!("      owed: {debt}"));
            }
        }
        for given in &self.options {
            let marks = switches::option_marks(given);
            if !marks.is_empty() {
                out.push(format!(
                    "  {}  [{}]",
                    switches::option_word(given),
                    marks.join(", ")
                ));
                out.push(format!("      owed: {}", switches::OPTION_DEBT));
            }
        }
        for (name, setting) in &self.ignored {
            let known = switches::find(name).is_some();
            let word = if known {
                ""
            } else {
                " (this program knows no such switch)"
            };
            out.push(format!("  ignored, inherited: {name}={setting}{word}"));
        }
        for (name, setting) in &self.kept {
            out.push(format!("  kept, the machine's: {name}={setting}"));
        }
        for key in &self.kept_unknown {
            out.push(format!("  not understood, kept: {key}"));
        }
        out.extend(self.warnings.iter().map(|w| format!("  WARNING: {w}")));
        out
    }

    /// Write beside each picture what ran (`<picture>.made.toml`) and the recipe itself (`<picture>.recipe.toml`).
    pub fn finish(&self, pictures: &[&Path]) -> Result<()> {
        if pictures.is_empty() {
            eprintln!("recipe          : no picture was written, so nothing is written beside it");
        }
        for picture in pictures {
            let made = self.made(switches::environment(), picture, &sha_file(picture)?)?;
            write_beside(picture, MADE, made.as_bytes())?;
            write_beside(picture, ".recipe.toml", &self.bytes)?;
        }
        Ok(())
    }

    /// The text of the file beside the master: what ran, from the environment as the render left it.
    fn made(
        &self,
        environment: Vec<(String, String)>,
        picture: &Path,
        picture_sha: &str,
    ) -> Result<String> {
        let list = |words: &mut dyn Iterator<Item = String>| value(words.collect::<Array>());
        let pairs = |p: &[(String, String)]| {
            list(&mut p.iter().map(|(n, v)| {
                let shown = match switches::find(n) {
                    Some(s) => s.shown(v),
                    None if v.contains(['/', '\\']) => "(a path)".into(),
                    None => v.clone(),
                };
                format!("{n}={shown}")
            }))
        };
        let mut doc = DocumentMut::new();
        doc["format"] = value(FORMAT);
        doc["picture"] = value(
            picture
                .file_name()
                .unwrap_or_default()
                .to_string_lossy()
                .as_ref(),
        );
        doc["picture_sha256"] = value(picture_sha);
        doc["program_sha256"] = value(&self.program);
        doc["build"] = value(env!("STREHL_BUILD_ID"));
        doc["recipe"] = value(
            self.path
                .file_name()
                .unwrap_or_default()
                .to_string_lossy()
                .as_ref(),
        );
        doc["recipe_sha256"] = value(sha(&self.bytes));
        doc["stack"] = value(&self.recipe.label);
        doc["files"] = value(&self.files);
        if let Some((_, map)) = environment.iter().find(|(n, _)| n == WARPMAP)
            && Path::new(map).is_file()
        {
            doc["placement_sha256"] = value(sha_file(Path::new(map))?);
        }
        // No folder is written: this file travels with the picture.
        let words = ["stack".to_string(), "(the stack)".to_string()];
        doc["command"] = list(
            &mut words
                .into_iter()
                .chain(self.options.iter().map(switches::option_word)),
        );

        let mut rows = ArrayOfTables::new();
        let mut owed: Vec<String> = Vec::new();
        let mut all_marks: Vec<&str> = Vec::new();
        for given in &self.options {
            let marks = switches::option_marks(given);
            if !marks.is_empty() {
                owed.push(debt_line(
                    &switches::option_word(given),
                    &marks,
                    &[switches::OPTION_DEBT.into()],
                ));
                all_marks.extend(marks);
            }
        }
        for s in &switches::register().switches {
            let Some((_, setting)) = environment.iter().find(|(n, _)| *n == s.name) else {
                continue;
            };
            if s.stage == Stage::Machine {
                continue;
            }
            let mut row = Table::new();
            row["name"] = value(&s.name);
            row["value"] = value(s.shown(setting));
            row["marks"] = list(&mut s.marks(setting).iter().map(|m| m.to_string()));
            row["stage"] = value(s.stage.words());
            let from = self.sets.iter().find(|x| x.switch.name == s.name);
            row["from"] = value(match from {
                Some(x) if x.line.value == *setting => "the recipe",
                Some(_) => "the command, over the recipe",
                None => "the command",
            });
            if let Some(why) = from.and_then(|x| x.line.why.as_ref()) {
                row["why"] = value(why);
            }
            let debts = s.debts(setting);
            if !debts.is_empty() {
                row["owed"] = list(&mut debts.iter().cloned());
                owed.push(debt_line(
                    &format!("{} = {}", s.word, s.shown(setting)),
                    &s.marks(setting),
                    &debts,
                ));
                all_marks.extend(s.marks(setting));
            }
            rows.push(row);
        }
        all_marks.sort_unstable();
        all_marks.dedup();
        doc["marks"] = list(&mut all_marks.iter().map(|m| m.to_string()));
        doc["owed"] = list(&mut owed.into_iter());
        doc["ignored_inherited"] = pairs(&self.ignored);
        doc["machine"] = pairs(&self.kept);
        doc["not_understood"] = list(&mut self.kept_unknown.iter().cloned());
        doc["warnings"] = list(&mut self.warnings.iter().cloned());
        doc["switch"] = Item::ArrayOfTables(rows);
        for key in [
            "owed",
            "ignored_inherited",
            "machine",
            "not_understood",
            "warnings",
        ] {
            if let Some(a) = doc[key].as_array_mut()
                && !a.is_empty()
            {
                a.iter_mut().for_each(|v| v.decor_mut().set_prefix("\n  "));
                a.set_trailing_comma(true);
                a.set_trailing("\n");
            }
        }
        Ok(format!(
            "# What ran to make this picture. Written by strehl; the recipe lies beside it.\n{doc}"
        ))
    }
}

/// Ending of the file beside a picture that says what ran.
const MADE: &str = ".made.toml";

fn debt_line(what: &str, marks: &[&str], debts: &[String]) -> String {
    format!("{what}: {}: {}", marks.join(", "), debts.join("; "))
}

fn beside(picture: &Path, ending: &str) -> PathBuf {
    let mut name = OsString::from(picture);
    name.push(ending);
    PathBuf::from(name)
}

fn write_beside(picture: &Path, ending: &str, bytes: &[u8]) -> Result<()> {
    let path = beside(picture, ending);
    std::fs::write(&path, bytes).with_context(|| format!("writing {}", path.display()))?;
    eprintln!("recipe          : wrote {}", path.display());
    Ok(())
}

/// What `<master>.made.toml` says, to go on beside a picture developed from that master.
pub struct Carried {
    doc: DocumentMut,
    master: PathBuf,
}

impl Carried {
    /// The record beside this master; none for a master made without a recipe.
    pub fn read(master: &Path) -> Result<Option<Self>> {
        let path = beside(master, MADE);
        if !path.is_file() {
            return Ok(None);
        }
        let text = std::fs::read_to_string(&path)
            .with_context(|| format!("reading {}", path.display()))?;
        let doc = text
            .parse()
            .with_context(|| format!("{} is damaged", path.display()))?;
        Ok(Some(Carried {
            doc,
            master: master.to_path_buf(),
        }))
    }

    /// Write the record beside the finished picture, with the master's marks and debts, and those of any setting that
    /// developing itself was given.
    pub fn finish(self, picture: &Path) -> Result<()> {
        let Carried { mut doc, master } = self;
        let mine = sha_file(&master)?;
        let mut warnings = Vec::new();
        if doc.get("picture_sha256").and_then(Item::as_str) != Some(mine.as_str()) {
            warnings.push(
                "the master has changed since this record was written: its marks may not be complete"
                    .to_string(),
            );
        }
        let mut marks: Vec<String> = words(&doc, "marks");
        let mut owed = words(&doc, "owed");
        for (name, setting) in switches::environment() {
            let Some(s) = switches::find(&name) else {
                continue;
            };
            let debts = s.debts(&setting);
            if s.stage == Stage::After && !debts.is_empty() {
                let what = format!("developing with {} = {}", s.word, s.shown(&setting));
                owed.push(debt_line(&what, &s.marks(&setting), &debts));
                marks.extend(s.marks(&setting).iter().map(|m| m.to_string()));
            }
        }
        marks.sort_unstable();
        marks.dedup();
        warnings.splice(0..0, words(&doc, "warnings"));
        doc["developed_from"] = value(name_of(&master));
        doc["developed_from_sha256"] = value(mine);
        doc["picture"] = value(name_of(picture));
        doc["picture_sha256"] = value(sha_file(picture)?);
        doc["marks"] = value(marks.iter().collect::<Array>());
        doc["owed"] = value(owed.iter().collect::<Array>());
        doc["warnings"] = value(warnings.iter().collect::<Array>());
        eprintln!(
            "recipe          : this picture carries: {}",
            if marks.is_empty() {
                "no mark".into()
            } else {
                marks.join(", ")
            }
        );
        write_beside(picture, MADE, doc.to_string().as_bytes())
    }
}

fn name_of(path: &Path) -> String {
    path.file_name()
        .unwrap_or_default()
        .to_string_lossy()
        .into()
}

fn words(doc: &DocumentMut, key: &str) -> Vec<String> {
    let list = doc.get(key).and_then(Item::as_array);
    list.into_iter()
        .flat_map(|a| a.iter())
        .filter_map(|v| v.as_str().map(str::to_string))
        .collect()
}

/// `strehl stack --recipe`: check, say, and put in force.
///
/// # Safety
/// Called on the command's first thread before any other starts, and before anything reads a switch.
pub unsafe fn begin(
    path: &Path,
    stack: &Path,
    limit: Option<usize>,
    options: &[Given],
) -> Result<Plan> {
    let plan = check(
        path,
        Here {
            stack,
            limit,
            options,
            environment: switches::environment(),
            program: crate::pixel_shift_cmd::build_identity()
                .context("the running program could not be read")?,
        },
    )?;
    for line in plan.lines() {
        eprintln!("{line}");
    }
    unsafe { plan.put_in_force() };
    Ok(plan)
}

#[cfg(test)]
#[path = "recipe-run-tests.rs"]
mod tests;
