//! The history in words, and as one value for whoever shows it.
use super::*;
use crate::{Adjustments, KeyChoice};
use std::collections::HashMap;

impl Line {
    /// The line in a few words, for a list.
    pub fn words(&self) -> String {
        let called = if self.name.is_empty() {
            String::new()
        } else {
            format!("\u{201c}{}\u{201d}", self.name)
        };
        match self.act.as_str() {
            "step" | "try" if self.kind == LAYER && !self.changes.is_empty() => {
                self.layer_in_words()
            }
            "step" | "try" => {
                let what = if !self.changes.is_empty() {
                    changes_in_words(&self.changes)
                } else {
                    if self.kind == MERGE {
                        return self.merge_in_words();
                    }
                    let what = self.what.as_ref().map(short).unwrap_or_default();
                    [self.kind.clone(), what].join(" ").trim().to_owned()
                };
                if called.is_empty() {
                    what
                } else {
                    format!("{called}: {what}")
                }
            }
            "undo" => format!("took back {}", listed(&self.of)),
            "keep" => format!("kept the version {called}"),
            "hold" if self.of.is_empty() => format!("holds a place {called}").trim().to_owned(),
            "hold" => format!("holds {}", listed(&self.of)),
            "limit" => format!(
                "only {}{}",
                self.only,
                if self.place.is_some() {
                    ", in one place"
                } else {
                    ""
                }
            ),
            "branch" => format!("began again from {called}"),
            "saved" => "the settings file was written".into(),
            "photograph" => {
                let name = self.whose.as_ref().map_or("", |w| w.name.as_str());
                format!("goes on with the photograph {name}").trim().into()
            }
            "cut" if !self.why.is_empty() => self.why.clone(),
            "cut" => format!("cut out for good {called}").trim().to_owned(),
            _ => "the history begins".into(),
        }
    }
}

pub(super) fn listed(numbers: &[u64]) -> String {
    let shown: Vec<String> = numbers.iter().take(12).map(u64::to_string).collect();
    let more = match numbers.len().saturating_sub(12) {
        0 => String::new(),
        n => format!(" and {n} more"),
    };
    format!("{}{more}", shown.join(", "))
}

fn short(value: &Value) -> String {
    let text = match value {
        Value::Object(all) => {
            let parts = all.iter().map(|(k, v)| match v {
                Value::String(v) => format!("{k} {v}"),
                v => format!("{k} {v}"),
            });
            parts.collect::<Vec<_>>().join(", ")
        }
        Value::String(text) => text.clone(),
        other => other.to_string(),
    };
    if text.chars().count() > 160 {
        text.chars().take(157).chain("...".chars()).collect()
    } else {
        text
    }
}

fn changes_in_words(changes: &[Change]) -> String {
    let side = |v: &Option<Value>| match v {
        Some(Value::Number(n)) => n.to_string(),
        Some(Value::Bool(on)) => if *on { "on" } else { "off" }.into(),
        Some(Value::String(text)) => format!("\u{201c}{text}\u{201d}"),
        Some(_) => "set".into(),
        None => "none".to_owned(),
    };
    let mut said = Vec::new();
    // It goes with Relief, and says nothing of its own beside it.
    let alone = changes.len() == 1;
    let changes: Vec<&Change> = changes
        .iter()
        .filter(|c| alone || c.at != RELIEF_BARE)
        .collect();
    for change in changes.iter().take(8) {
        let names = names(&change.at);
        let last = names.last().map_or("", String::as_str).replace('_', " ");
        let thing = match names[0].as_str() {
            "regions" => "region",
            "heals" => "cover",
            "ground_spots" => "cleared dot",
            "spatial" => "local treatment",
            "key_areas" => "key area",
            _ => "",
        };
        said.push(match (thing, names.len(), &change.was, &change.now) {
            ("", ..) => format!("{last} {} (was {})", side(&change.now), side(&change.was)),
            (_, 1, ..) => format!("order of the {thing}s"),
            (_, 2, None, _) => format!("new {thing} {}", names[1]),
            (_, 2, _, None) => format!("{thing} {} taken away", names[1]),
            (_, 2, ..) => format!("{thing} {} made anew", names[1]),
            _ => format!(
                "{thing} {}: {last} {} (was {})",
                names[1],
                side(&change.now),
                side(&change.was)
            ),
        });
    }
    if changes.len() > 8 {
        said.push(format!("and {} more", changes.len() - 8));
    }
    said.join("; ")
}

/// What stands in settings, against Strehl's own first ones: a phrase each.
fn stands(recipe: &DevelopmentRecipe) -> Result<Vec<String>> {
    let sliders = |a: &Adjustments| -> Result<Vec<String>> {
        let all = serde_json::from_slice::<Value>(&serde_json::to_vec(a)?)?;
        let all = all.as_object().into_iter().flatten();
        let moved = all.filter(|(_, v)| v.as_f64() != Some(0.0));
        Ok(moved.map(|(k, v)| format!("{k} {v}")).collect())
    };
    let some = |n: usize, one: &str| match n {
        0 => None,
        1 => Some(format!("1 {one}")),
        n => Some(format!("{n} {one}s")),
    };
    let off = |on: bool| if on { "" } else { " (off)" };
    let mut said = sliders(&recipe.global)?;
    for region in &recipe.regions {
        let mut has = sliders(&region.adjustments)?;
        if let Some(choice) = recipe.key_choice(&region.id) {
            has.push(match choice {
                KeyChoice::Black => "cut to black".into(),
                KeyChoice::Keep => "kept from the black key".into(),
            });
        }
        if recipe.adaptive_scope(Some(&region.id)).is_some() {
            has.push("a local treatment".into());
        }
        if has.is_empty() {
            has.push("nothing set".into());
        }
        let off = off(region.enabled);
        said.push(format!("region {}{off}: {}", region.id, has.join(" and ")));
    }
    if recipe.adaptive_scope(None).is_some() {
        said.push("a local treatment of the whole".into());
    }
    said.extend(some(recipe.heals.len(), "cover"));
    said.extend(some(recipe.ground_spots.len(), "cleared dot"));
    if let Some(key) = &recipe.backdrop {
        said.push(format!("the ground's black key{}", off(key.enabled)));
    }
    if recipe.glints() != 1.0 {
        said.push(format!("glints {}", recipe.glints()));
    }
    if recipe.relief != 0.0 {
        let of = match recipe.relief_bare {
            true => ", measured on the subject alone",
            false => "",
        };
        said.push(format!("relief {}{of}", recipe.relief));
    }
    for (there, what) in [
        (recipe.crop.is_some() || recipe.plate.is_some(), "a frame"),
        (recipe.scale_bar.is_some(), "a scale bar"),
    ] {
        if there {
            said.push(what.into());
        }
    }
    let (hdr, plain) = (recipe.hdr, crate::HdrSettings::default());
    if hdr.peak_nits != plain.peak_nits {
        said.push(format!("HDR peak {} nits", hdr.peak_nits));
    }
    Ok(said)
}

impl History {
    /// For every line that an undo keeps off, the last undo that does.
    fn takers(&self, on: Option<u64>, off: &HashSet<u64>) -> HashMap<u64, &Line> {
        let undos = self
            .lines
            .iter()
            .filter(|l| l.is("undo") && on.is_none_or(|on| l.on == on) && !off.contains(&l.n));
        undos
            .flat_map(|l| l.of.iter().map(move |n| (*n, l)))
            .collect()
    }

    /// The history as one value: each line with its words and its state, what
    /// stands now, and what is wrong with the file. Its cost grows as the file
    /// does.
    pub fn report(&self, on: u64) -> Result<Value> {
        self.branch_known(on)?;
        let order = self.steps_on(on);
        let standing: HashSet<u64> = order.iter().copied().collect();
        let (settings, waits) = self.lay(&order);
        let waiting: HashSet<u64> = waits.iter().copied().collect();
        let beyond = self.beyond(on);
        let far: HashSet<u64> = beyond.iter().copied().collect();
        let everywhere = self.off(None, u64::MAX, &[]);
        let lifted = self.takers(None, &everywhere);
        let mut branches = HashMap::new();
        for line in self.lines.iter().filter(|l| l.is("undo") || l.n == 0) {
            branches.entry(line.on).or_insert_with(|| {
                let off = self.off(Some(line.on), u64::MAX, &[]);
                let takers = self.takers(Some(line.on), &off);
                (off, takers)
            });
        }
        let nobody = (HashSet::new(), HashMap::new());
        let here = branches.get(&on).unwrap_or(&nobody);
        let mut taken = HashMap::new();
        for line in &self.lines {
            if let Some(took) = line.took {
                taken.entry(took).or_insert(line.n);
            }
        }
        let undone = |by: Option<&&Line>, word: &str| match by {
            Some(l) => json!({"state": word, "by_line": l.n, "by": l.by, "why": l.why}),
            None => json!({"state": word}),
        };
        let state = |line: &Line| {
            let n = line.n;
            match line.act.as_str() {
                "step" if standing.contains(&n) && waiting.contains(&n) => {
                    json!({"state": "waits", "why": "what it changes is not there"})
                }
                "step" if standing.contains(&n) => json!({"state": "on"}),
                "step" if line.on != on && !here.1.contains_key(&n) => {
                    json!({"state": "on another branch"})
                }
                "step" => undone(here.1.get(&n), "off"),
                "try" if !line.refused.is_empty() => {
                    json!({"state": "refused", "why": line.refused})
                }
                "try" => match (lifted.get(&n), taken.get(&n)) {
                    (Some(by), _) => undone(Some(by), "dropped"),
                    (None, Some(l)) => json!({"state": "taken", "by_line": l}),
                    (None, None) => json!({"state": "open"}),
                },
                "undo" => match branches.get(&line.on) {
                    Some((off, takers)) if off.contains(&n) => undone(takers.get(&n), "taken back"),
                    _ => json!({"state": "on"}),
                },
                "hold" | "limit" if everywhere.contains(&n) => undone(lifted.get(&n), "lifted"),
                "cut" => json!({"state": "cut"}),
                _ => json!({"state": "on"}),
            }
        };
        let mut lines = Vec::with_capacity(self.lines.len());
        for line in &self.lines {
            let mut out = json!({
                "n": line.n, "at": line.at, "by": line.by, "do": line.act, "says": line.words(),
                "is": state(line),
            });
            let all = serde_json::to_value(line)?;
            for key in [
                "name", "why", "kind", "what", "changes", "files", "marks", "of", "only", "place",
                "group", "took", "on", "held",
            ] {
                if let Some(value) = all.get(key) {
                    out[key] = value.clone();
                }
            }
            // Where a held place lies, also with what ran into it.
            let held = line.held.and_then(|n| self.line(n).ok());
            let place = line.place.as_ref();
            if let Some(place) = place.or_else(|| held?.place.as_ref()) {
                out["box"] = json!(place.bounds());
            }
            if line.is("keep") {
                let steps = self.pinned(line);
                let steps = steps.iter().filter_map(|n| self.line(*n).ok());
                let steps: Vec<u64> = steps.filter(|l| l.is("step")).map(|l| l.n).collect();
                let off = steps.iter().filter(|n| !standing.contains(n));
                out["off_now"] = off.copied().collect::<Vec<u64>>().into();
                out["holds"] = steps.into();
            }
            if far.contains(&line.n) {
                out["beyond_the_limit"] = true.into();
            }
            lines.push(out);
        }
        let mut stands = settings
            .recipe()
            .and_then(|r| stands(&r))
            .unwrap_or_default();
        for line in order.iter().filter_map(|n| self.line(*n).ok()) {
            if line.kind != SETTINGS {
                stands.push(line.words());
            }
        }
        Ok(json!({
            "file": self.path, "last": self.last(),
            "check": self.check(self.last()), "on": on, "read_only": self.read_only(),
            "noticed": self.noticed, "new_here": self.new_here(), "torn": self.torn,
            "out_of_date": self.layers_out_of_date(on), "steps_on": order, "waits": waits, "beyond": beyond, "stands": stands,
            "lines": lines,
        }))
    }
}
