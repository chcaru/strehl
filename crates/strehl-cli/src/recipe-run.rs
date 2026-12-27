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
const RESTORE_FROM: &str = crate::merge_cmd::restore_from::ENV;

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
    // Before its stack or a switch is judged: another format may mean other things by the same words.
    if recipe.format != FORMAT {
        let new = &recipe.unknown;
        let new = match new.len() {
            0 => String::new(),
            _ => format!(
                " It holds what this program does not know: {}.",
                new.join(", ")
            ),
        };
        let program = match &recipe.program {
            Some(p) => format!(" ([engine] program = {})", p.get(..12).unwrap_or(p)),
            None => String::new(),
        };
        anyhow::bail!(
            "the recipe is written in format {}, and this program runs format {FORMAT} only. Nothing was rendered: \
             it may ask for steps that would be left out without a word.{new}\n  what to do  : take the strehl that \
             the recipe was written for{program}. The file is not touched.",
            recipe.format
        );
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
        switches::known(key).context("in [merge.why]")?;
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
    // An option may need a place to write to, which is the command's to give and not the recipe's.
    let has_out = |a: &String| a == "-o" || a == "--out" || a.starts_with("--out=");
    let place = match recipe.arguments.iter().any(has_out) {
        true => &[][..],
        false => &["--out", "x.tif"][..],
    };
    let named = crate::stack_options(
        ["strehl", "stack", "."]
            .iter()
            .chain(place)
            .map(|s| s.to_string())
            .chain(recipe.arguments.iter().cloned())
            .map(Into::into),
    )
    .map_err(|e| anyhow::anyhow!("[engine] arguments cannot be used: {e}"))?;
    let extra = difference(here.options, &named);
    let absent = difference(&named, here.options);
    if let Some(repair) = extra.iter().find(|w| w.starts_with("--region-recipe")) {
        bail!(
            "the command has {repair}, which the recipe does not name. It rebuilds regions from chosen frames, and \
             turns the colour carry and the restoration off.\n  what to do  : leave it out; or, if it belongs to this \
             picture, name it in the recipe: [engine] arguments = [\"--region-recipe\", ...]"
        );
    }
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
        if let Some(left) = self.left_to_others() {
            out.push(format!(
                "  not done here: {left}. The form is checked and the text is kept; the picture is without it"
            ));
        }
        out.extend(self.warnings.iter().map(|w| format!("  WARNING: {w}")));
        out
    }

    /// What the recipe asks for and `strehl stack` does not do.
    fn left_to_others(&self) -> Option<String> {
        let mut left: Vec<String> = self.recipe.steps.iter().map(|s| s.to_string()).collect();
        if self.recipe.hands > 0 {
            left.push(format!("[[hand]] ({})", self.recipe.hands));
        }
        (!left.is_empty()).then(|| left.join(", "))
    }

    /// Write beside each picture what ran (`<picture>.made.toml`) and the recipe itself (`<picture>.recipe.toml`).
    /// `kept` is the record of the master whose pixels a region repair kept.
    pub fn finish(&self, pictures: &[&Path], kept: Option<&Carried>) -> Result<()> {
        if pictures.is_empty() {
            eprintln!("recipe          : no picture was written, so nothing is written beside it");
        }
        for picture in pictures {
            let mut made = self.made(switches::environment(), picture, &sha_file(picture)?)?;
            if let Some(kept) = kept {
                let mut doc: DocumentMut = made.parse()?;
                kept.add_to(&mut doc, REPAIRED)?;
                made = doc.to_string();
            }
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
        let mut doc = head(picture, picture_sha, &self.program);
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
        let from = |s: &Switch, setting: &str| {
            let set = self.sets.iter().find(|x| x.switch.name == s.name);
            let who = match set {
                Some(x) if x.line.value == setting => "the recipe",
                Some(_) => "the command, over the recipe",
                None => "the command",
            };
            (who, set.and_then(|x| x.line.why.clone()))
        };
        let rows = what_ran(&mut doc, &environment, &self.options, &from)?;
        doc["ignored_inherited"] = pairs(&self.ignored);
        doc["machine"] = pairs(&self.kept);
        doc["warnings"] = list(&mut self.warnings.iter().cloned());
        doc["switch"] = Item::ArrayOfTables(rows);
        for key in ["owed", "ignored_inherited", "machine", "warnings"] {
            one_a_line(&mut doc, key);
        }
        Ok(format!(
            "# What ran to make this picture. Written by strehl; the recipe lies beside it.\n{doc}"
        ))
    }
}

fn list(words: &mut dyn Iterator<Item = String>) -> Item {
    value(words.collect::<Array>())
}

fn pairs(p: &[(String, String)]) -> Item {
    list(&mut p.iter().map(|(n, v)| {
        let shown = match switches::find(n) {
            Some(s) => s.shown(v),
            None if v.contains(['/', '\\']) => "(a path)".into(),
            None => v.clone(),
        };
        format!("{n}={shown}")
    }))
}

fn one_a_line(doc: &mut DocumentMut, key: &str) {
    if let Some(a) = doc[key].as_array_mut()
        && !a.is_empty()
    {
        a.iter_mut().for_each(|v| v.decor_mut().set_prefix("\n  "));
        a.set_trailing_comma(true);
        a.set_trailing("\n");
    }
}

/// The first lines of a record: which picture, and which program made it.
fn head(picture: &Path, picture_sha: &str, program: &str) -> DocumentMut {
    let mut doc = DocumentMut::new();
    doc["format"] = value(FORMAT);
    doc["picture"] = value(name_of(picture));
    doc["picture_sha256"] = value(picture_sha);
    doc["program_sha256"] = value(program);
    doc["build"] = value(env!("STREHL_BUILD_ID"));
    doc
}

/// Who set a switch to this value, and the reason that stands with it.
type SetBy<'a> = &'a dyn Fn(&Switch, &str) -> (&'static str, Option<String>);

/// Write into a record what a render was given: the placement, the command, the marks and the debts. The rows of its
/// switches are returned, for they stand last. `from` says of a switch who set it, and why.
fn what_ran(
    doc: &mut DocumentMut,
    environment: &[(String, String)],
    options: &[Given],
    from: SetBy,
) -> Result<ArrayOfTables> {
    if let Some((_, map)) = environment.iter().find(|(n, _)| n == WARPMAP)
        && Path::new(map).is_file()
    {
        doc["placement_sha256"] = value(sha_file(Path::new(map))?);
    }
    // The switch's row holds the file's name only, and a name says nothing of what is in it.
    if let Some((_, file)) = environment.iter().find(|(n, _)| n == RESTORE_FROM)
        && Path::new(file).is_file()
    {
        doc["restoration_sha256"] = value(sha_file(Path::new(file))?);
    }
    // No folder is written: this file travels with the picture.
    let words = ["stack".to_string(), "(the stack)".to_string()];
    doc["command"] = list(
        &mut words
            .into_iter()
            .chain(options.iter().map(switches::option_word)),
    );
    let mut rows = ArrayOfTables::new();
    let mut owed: Vec<String> = Vec::new();
    let mut all_marks: Vec<&str> = Vec::new();
    for given in options {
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
        let (who, why) = from(s, setting);
        row["from"] = value(who);
        if let Some(why) = why {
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
    Ok(rows)
}

/// Set by the desktop for every render that it starts, and by programs that read its progress lines.
const FROM_THE_DESKTOP: &str = "STREHL_UI_PROGRESS";

/// A `strehl stack` without a recipe that was given something with a debt. The record beside its picture is the only
/// place where that can stand: without one the desktop would export the picture unmarked.
#[derive(Debug)]
pub struct ByHand {
    options: Vec<Given>,
    environment: Vec<(String, String)>,
}

impl ByHand {
    /// None where nothing has a debt: such a render leaves no file beside its picture, as ever. What the desktop's
    /// own controls send is no reason for a record in a render that the desktop starts, and is one anywhere else.
    pub fn note(options: &[Given], environment: Vec<(String, String)>) -> Option<Self> {
        let desktop = environment
            .iter()
            .any(|(n, v)| n == FROM_THE_DESKTOP && v.trim() == "1");
        // An empty setting, and a nought for a switch that is off anyway, set nothing.
        let environment: Vec<(String, String)> = environment
            .into_iter()
            .filter(|(n, v)| {
                !v.trim().is_empty() && !switches::find(n).is_some_and(|s| s.is_off(v))
            })
            .collect();
        let switch = environment.iter().any(|(n, v)| {
            switches::find(n)
                .is_some_and(|s| !s.debts(v).is_empty() && !(desktop && s.is_offered(v)))
        });
        let option = options.iter().any(|g| {
            let sent = switches::option(&g.0).is_some_and(|o| o.is_offered(&g.1));
            !switches::option_marks(g).is_empty() && !(desktop && sent)
        });
        (switch || option).then(|| ByHand {
            options: options.to_vec(),
            environment,
        })
    }

    /// Write the record beside each picture.
    pub fn finish(&self, stack: &Path, program: &str, pictures: &[&Path]) -> Result<()> {
        for picture in pictures {
            let mut doc = head(picture, &sha_file(picture)?, program);
            doc["files"] = value(identity(stack)?);
            let from = |_: &Switch, _: &str| ("the command", None);
            let rows = what_ran(&mut doc, &self.environment, &self.options, &from)?;
            let machine = |n: &str| switches::find(n).is_some_and(|s| s.stage == Stage::Machine);
            let mut kept = self.environment.clone();
            kept.retain(|(n, _)| machine(n));
            kept.sort();
            doc["machine"] = pairs(&kept);
            doc["switch"] = Item::ArrayOfTables(rows);
            one_a_line(&mut doc, "owed");
            one_a_line(&mut doc, "machine");
            let text = format!(
                "# What ran to make this picture, by hand and without a recipe. Written by strehl.\n{doc}"
            );
            write_beside(picture, MADE, text.as_bytes())?;
        }
        Ok(())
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

/// `master.tiff` as `master.partial.tiff`: the desktop's name for it until its render has ended.
fn before_the_rename(picture: &Path) -> PathBuf {
    let mut name = OsString::from(picture.file_stem().unwrap_or_default());
    name.push(".partial");
    if let Some(ending) = picture.extension() {
        name.push(".");
        name.push(ending);
    }
    picture.with_file_name(name)
}

fn write_beside(picture: &Path, ending: &str, bytes: &[u8]) -> Result<()> {
    let path = beside(picture, ending);
    std::fs::write(&path, bytes).with_context(|| format!("writing {}", path.display()))?;
    eprintln!("recipe          : wrote {}", path.display());
    Ok(())
}

/// How every record begins, also one of the bench's `render.py`.
const BEGINS: &str = "# What ran to make this picture";

/// An ordinary render has written this picture. A record that still lies there names the picture that was there before,
/// and would mark this one: it is taken away. One that names these very pixels stays, and so does a file of any other
/// kind.
pub fn forget(picture: &Path) -> Result<()> {
    for file in [picture.to_path_buf(), before_the_rename(picture)] {
        let record = beside(&file, MADE);
        let Ok(text) = std::fs::read_to_string(&record) else {
            continue;
        };
        let named = text.parse::<DocumentMut>().ok();
        let named = named.and_then(|d| Some(d.get("picture_sha256")?.as_str()?.to_string()));
        if !text.starts_with(BEGINS) || !picture.is_file() || named == Some(sha_file(picture)?) {
            continue;
        }
        std::fs::remove_file(&record).with_context(|| format!("removing {}", record.display()))?;
        eprintln!(
            "by hand         : took away {}, which was of the picture before this one",
            record.display()
        );
    }
    Ok(())
}

/// The marks that a picture can carry.
const MARKS: [&str; 4] = strehl_edit::RUN_MARKS;

/// What the layers in a picture did to its light, in a line of the record of its
/// own: these are words of the photograph's history, not of a recipe.
const LAYERS: &str = "layers";
/// The layers that the picture's settings have and the picture has not, by name.
const LEFT_OUT: &str = "layers_left_out";
/// Those that only the SDR picture of a file for both screens has.
const ONLY_IN_SDR: &str = "layers_only_in_sdr";

/// Say beside an exported picture what its layers did to the light, and which of them
/// are not in it, as those after the curve in HDR. The picture says the first itself
/// too, but a program that reads only records is to know.
///
/// What the renders owe whose light a layer brought, their marks among it, joins the
/// marks and debts of the picture's own master.
pub fn say_layers(picture: &Path, report: &strehl_edit::ExportReport) -> Result<()> {
    let (marks, owed) = (&report.marks, &report.owed);
    let left_out = &report.layers_left_out;
    let path = beside(picture, MADE);
    let mut doc: DocumentMut = match path.is_file() {
        true => std::fs::read_to_string(&path)?.parse()?,
        false if marks.is_empty() && left_out.is_empty() => return Ok(()),
        false => DocumentMut::new(),
    };
    // Such a record of the picture that lay here before says nothing of this one.
    let own = [
        "picture",
        "picture_sha256",
        LAYERS,
        LEFT_OUT,
        ONLY_IN_SDR,
        "marks",
        "owed",
    ];
    if (doc.contains_key(LAYERS) || doc.contains_key(LEFT_OUT))
        && doc.iter().all(|(key, _)| own.contains(&key))
        && doc["picture_sha256"].as_str() != Some(sha_file(picture)?.as_str())
    {
        std::fs::remove_file(&path)?;
        doc = DocumentMut::new();
    }
    if marks.is_empty() && left_out.is_empty() {
        return Ok(());
    }
    if doc.get("picture").is_none() {
        doc["picture"] = value(name_of(picture));
        doc["picture_sha256"] = value(sha_file(picture)?);
    }
    add_words(&mut doc, LAYERS, marks);
    add_words(&mut doc, LEFT_OUT, left_out);
    add_words(&mut doc, ONLY_IN_SDR, &report.layers_only_in_sdr);
    add_words(&mut doc, "marks", &strehl_edit::run_marks(owed));
    let lines = owed.iter().filter(|w| !MARKS.contains(&w.as_str()));
    add_words(&mut doc, "owed", &lines.cloned().collect::<Vec<_>>());
    write_beside(picture, MADE, doc.to_string().as_bytes())
}

/// Add words to a list of a record, each once.
fn add_words(doc: &mut DocumentMut, key: &str, more: &[String]) {
    let mut all = words(doc, key);
    for word in more {
        if !all.contains(word) {
            all.push(word.clone());
        }
    }
    if !all.is_empty() {
        doc[key] = value(all.iter().collect::<Array>());
    }
}

/// The marks and the debts of a record. Its own words are not enough: an older record has no line `marks`, gives
/// some values no debt and does not know that an option can change the merge. So its `owed` lines are read as well,
/// and its switches and options are looked up in today's register.
fn marks_and_debts(doc: &DocumentMut) -> (Vec<String>, Vec<String>) {
    let known = |m: &String| MARKS.contains(&m.as_str());
    let mut marks = words(doc, "marks");
    let mut owed = words(doc, "owed");
    for line in &owed {
        for part in line.split(": ") {
            let said: Vec<String> = part.split(", ").map(str::to_string).collect();
            if said.iter().all(known) {
                marks.extend(said);
            }
        }
    }
    let mut add = |what: String, said: &[&str], debts: &[String]| {
        if !debts.is_empty() {
            marks.extend(said.iter().map(|m| m.to_string()));
            if !owed.iter().any(|o| o.starts_with(&format!("{what}: "))) {
                owed.push(debt_line(&what, said, debts));
            }
        }
    };
    let rows = doc.get("switch").and_then(Item::as_array_of_tables);
    let text = |t: &Table, key: &str| t.get(key).and_then(Item::as_str).map(str::to_string);
    let rows: Vec<&Table> = rows.into_iter().flatten().collect();
    // A row's own marks count even when this program no longer knows the switch.
    let own = rows.iter().filter_map(|t| t.get("marks")?.as_array());
    let own = own.flatten().filter_map(|v| v.as_str().map(str::to_string));
    let own: Vec<String> = own.collect();
    let rows = rows
        .iter()
        .filter_map(|t| Some((text(t, "name")?, text(t, "value")?)));
    let kept = words(doc, "machine").into_iter();
    let kept = kept.filter_map(|p| p.split_once('=').map(|(n, v)| (n.into(), v.into())));
    for (name, setting) in rows.chain(kept) {
        if let Some(s) = switches::find(&name) {
            let what = format!("{} = {}", s.word, s.shown(&setting));
            add(what, &s.marks(&setting), &s.debts(&setting));
        }
    }
    let command = words(doc, "command");
    let given = crate::stack_options(
        std::iter::once("strehl".into()).chain(command.iter().map(Into::into)),
    );
    match given {
        _ if command.is_empty() => {}
        Ok(given) => {
            for g in &given {
                let marks = switches::option_marks(g);
                if !marks.is_empty() {
                    add(
                        switches::option_word(g),
                        &marks,
                        &[switches::OPTION_DEBT.into()],
                    );
                }
            }
        }
        Err(_) => add(
            "its command".into(),
            &["NOT CLEARED"],
            &["this program cannot read it, so nobody can say what its options did".into()],
        ),
    }
    marks.extend(own);
    marks.retain(known);
    marks.sort_unstable();
    marks.dedup();
    (marks, owed)
}

/// What `<master>.made.toml` says, to go on beside a picture made from that master.
pub struct Carried {
    doc: DocumentMut,
    master: PathBuf,
    /// The file that holds the marks.
    record: PathBuf,
}

/// How a picture was made from a marked master: the word for its record.
pub const DEVELOPED: &str = "developed";
pub const REPAIRED: &str = "repaired";

impl Carried {
    /// The record beside this master; none for a master made without a recipe and without a debt. A desktop render ends
    /// by renaming its files, so a record may have stayed under the name before that: it is read too, and neither hides
    /// the other.
    pub fn read(master: &Path) -> Result<Option<Self>> {
        let mut found: Option<Carried> = None;
        for file in [master.to_path_buf(), before_the_rename(master)] {
            let record = beside(&file, MADE);
            if !record.is_file() {
                continue;
            }
            let text = std::fs::read_to_string(&record)
                .with_context(|| format!("reading {}", record.display()))?;
            let doc: DocumentMut = text
                .parse()
                .with_context(|| format!("{} is damaged", record.display()))?;
            match &mut found {
                None => {
                    found = Some(Carried {
                        doc,
                        master: master.to_path_buf(),
                        record,
                    });
                }
                Some(own) => own.join(&doc, record),
            }
        }
        Ok(found)
    }

    /// What layers did to the light of this picture before it was developed again.
    pub fn layers(&self) -> Vec<String> {
        words(&self.doc, LAYERS)
    }

    /// Take over the marks and debts of a second record of the same master.
    fn join(&mut self, other: &DocumentMut, record: PathBuf) {
        let (mut marks, mut owed) = marks_and_debts(&self.doc);
        if marks.is_empty() && owed.is_empty() {
            self.record = record;
        }
        let (more, debts) = marks_and_debts(other);
        for (list, new) in [(&mut marks, more), (&mut owed, debts)] {
            for line in new {
                if !list.contains(&line) {
                    list.push(line);
                }
            }
        }
        self.doc["marks"] = value(marks.iter().collect::<Array>());
        self.doc["owed"] = value(owed.iter().collect::<Array>());
        add_words(&mut self.doc, LAYERS, &words(other, LAYERS));
    }

    /// Add the master's marks, debts and warnings to the record of a picture made from it.
    fn add_to(&self, doc: &mut DocumentMut, how: &str) -> Result<()> {
        let mine = sha_file(&self.master)?;
        let (mut marks, mut owed) = marks_and_debts(&self.doc);
        let mut warnings = words(&self.doc, "warnings");
        if self.doc.get("picture_sha256").and_then(Item::as_str) != Some(mine.as_str()) {
            warnings.push(
                "the master has changed since its record was written: its marks may not be complete"
                    .to_string(),
            );
        }
        marks.extend(words(doc, "marks"));
        marks.sort_unstable();
        marks.dedup();
        for (list, key) in [(&mut owed, "owed"), (&mut warnings, "warnings")] {
            for line in words(doc, key) {
                if !list.contains(&line) {
                    list.push(line);
                }
            }
            doc[key] = value(list.iter().collect::<Array>());
        }
        doc["marks"] = value(marks.iter().collect::<Array>());
        add_words(doc, LAYERS, &words(&self.doc, LAYERS));
        doc[format!("{how}_from").as_str()] = value(name_of(&self.master));
        doc[format!("{how}_from_sha256").as_str()] = value(mine);
        eprintln!(
            "recipe          : this picture carries: {}",
            if marks.is_empty() {
                "no mark".into()
            } else {
                marks.join(", ")
            }
        );
        Ok(())
    }

    /// Write the record beside a picture made from the master without a recipe of its own: the master's record, with
    /// the debts of any setting and option that this work itself was given.
    pub fn finish(&self, picture: &Path, how: &str, options: &[Given]) -> Result<()> {
        let mut doc = self.doc.clone();
        let (mut marks, mut owed) = (Vec::new(), Vec::new());
        for given in options {
            let said = switches::option_marks(given);
            if !said.is_empty() {
                let what = format!("{how} with {}", switches::option_word(given));
                owed.push(debt_line(&what, &said, &[switches::OPTION_DEBT.into()]));
                marks.extend(said);
            }
        }
        for (name, setting) in switches::environment() {
            let Some(s) = switches::find(&name) else {
                continue;
            };
            let debts = s.debts(&setting);
            if (s.stage == Stage::After || how == REPAIRED) && !debts.is_empty() {
                let what = format!("{how} with {} = {}", s.word, s.shown(&setting));
                owed.push(debt_line(&what, &s.marks(&setting), &debts));
                marks.extend(s.marks(&setting));
            }
        }
        doc["picture"] = value(name_of(picture));
        doc["picture_sha256"] = value(sha_file(picture)?);
        doc["marks"] = value(marks.iter().copied().collect::<Array>());
        doc["owed"] = value(owed.iter().collect::<Array>());
        self.add_to(&mut doc, how)?;
        write_beside(picture, MADE, doc.to_string().as_bytes())
    }
}

/// A program that cannot write the marks beside its picture must not make one from a marked master. `photograph` is
/// the file that is open. Its folder's master is asked too, and the other picture of a desktop render that never ended.
pub fn refuse_without_marks(photograph: &Path) -> Result<()> {
    let others = ["master.tiff", "result.partial.tiff"];
    let others = others.map(|name| photograph.with_file_name(name));
    let master = photograph.with_file_name("master.tiff");
    let source = if master.is_file() {
        master.as_path()
    } else {
        photograph
    };
    for file in std::iter::once(photograph).chain(others.iter().map(PathBuf::as_path)) {
        refuse_marked(file, source)?;
    }
    Ok(())
}

/// The same for one picture alone, such as the master of an earlier merge that somebody kept beside the newest.
pub fn refuse_picture_without_marks(picture: &Path) -> Result<()> {
    refuse_marked(picture, picture)
}

fn refuse_marked(file: &Path, source: &Path) -> Result<()> {
    let Some(carried) = Carried::read(file)? else {
        return Ok(());
    };
    let (mut marks, owed) = marks_and_debts(&carried.doc);
    marks.extend(words(&carried.doc, LAYERS));
    ensure!(
        marks.is_empty() && owed.is_empty(),
        "This photograph is marked {}: {} says what is still to be checked, and an export from here would lose \
         that. Use the command line: strehl develop {} --out PICTURE",
        marks.join(", "),
        name_of(&carried.record),
        name_of(source),
    );
    Ok(())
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
