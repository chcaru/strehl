//! Develop's settings as a history sees them: a tree of named places, so that a
//! step can say what it changed, and any step can be left out of the sum.
//!
//! A place is written `/global/exposure` or `/regions/<id>/adjustments/shadows`,
//! with `~0` for `~` and `~1` for `/` in a name. A region goes by its id, a
//! treatment and a key area by the region they belong to. A heal and a dot have
//! no name of their own, so the history gives them one: the number of the step
//! that made them.
use crate::{Adjustments, DevelopmentRecipe, GroundSpot, KeyArea, Plate};
use anyhow::{Context, Result, bail, ensure};
use serde::{Deserialize, Deserializer, Serialize};
use serde_json::{Map, Value, json};
use std::collections::BTreeMap;

/// Lists whose items a step names one by one. Regions first: the others may
/// hang on one.
pub(super) const LISTS: [&str; 6] = [
    "regions",
    "spatial",
    "heals",
    "ground_spots",
    "key_areas",
    "layers",
];
/// That Relief is measured on the subject alone. It goes with Relief: whatever sets
/// that says this too, and without Relief it is not there.
pub(super) const RELIEF_BARE: &str = "/relief_bare";
/// The two groups of sliders. Every other setting changes as a whole.
const GROUPS: [&str; 2] = ["global", "hdr"];

/// Places that a Strehl of format 1 does not know, with the format that does.
///
/// **The rule for a new setting.** Written at its neutral value it must not
/// change what [`whole_settings`] says, or every version kept before it is
/// refused: a new slider keeps to that by itself, a new field of a region, a
/// cover or the like needs `skip_serializing_if`. And its place goes in here, so
/// that a step which uses it carries `needs`, and an older Strehl can say that a
/// newer one wrote the line.
const NEWER: [(&str, u32); 2] = [("/layers", 3), (RELIEF_BARE, 5)];

/// The format that a build needs to understand these changes.
pub(super) fn needs(changes: &[Change]) -> Option<u32> {
    let of = |c: &Change| {
        let named = NEWER.iter().filter(|(place, _)| c.at.starts_with(place));
        // A layer that carries debts says more than format 3 knows.
        let owes = c.now.as_ref().is_some_and(|v| v.get("owed").is_some());
        let owes = (c.at.starts_with("/layers") && owes).then_some(4);
        named.map(|(_, format)| *format).max().max(owes)
    };
    changes.iter().filter_map(of).max()
}

/// One place of the settings: what stood there, and what stands there now.
/// Without `was` nothing stood there; without `now` it was taken away.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct Change {
    pub at: String,
    #[serde(
        default,
        skip_serializing_if = "Option::is_none",
        deserialize_with = "present"
    )]
    pub was: Option<Value>,
    #[serde(
        default,
        skip_serializing_if = "Option::is_none",
        deserialize_with = "present"
    )]
    pub now: Option<Value>,
}

/// A `null` that is written down is a value, not an absence.
fn present<'de, D: Deserializer<'de>>(from: D) -> Result<Option<Value>, D::Error> {
    Value::deserialize(from).map(Some)
}

fn escaped(name: &str) -> String {
    name.replace('~', "~0").replace('/', "~1")
}

/// The names along a place.
pub(super) fn names(at: &str) -> Vec<String> {
    at.split('/')
        .skip(1)
        .map(|n| n.replace("~1", "/").replace("~0", "~"))
        .collect()
}

/// Two places are one thing: the same, or one lies in the other. The order of a
/// list is a thing of its own.
pub(super) fn overlap(a: &str, b: &str) -> bool {
    let inside = |outer: &str, inner: &str| {
        !LISTS.contains(&outer.trim_start_matches('/'))
            && inner
                .strip_prefix(outer)
                .is_some_and(|rest| rest.starts_with('/'))
    };
    a == b || inside(a, b) || inside(b, a)
}

#[derive(Debug, Clone, PartialEq, Default)]
pub(super) struct Settings {
    plain: Map<String, Value>,
    lists: BTreeMap<String, Vec<(String, Value)>>,
}

/// A photograph's settings as one JSON value: what differs from neutral in the
/// recipe and in the files beside it. A slider that a later Strehl adds is not
/// in it before somebody moves it, so the fingerprint of a kept version holds.
pub fn whole_settings(recipe: &DevelopmentRecipe) -> Result<Value> {
    let mut all = all_settings(recipe)?;
    let plain = all_settings(&DevelopmentRecipe::default())?;
    let trim = |of: Option<&mut Value>, group: &str| {
        if let Some(Value::Object(of)) = of {
            of.retain(|name, value| plain[group].get(name) != Some(value));
        }
    };
    for group in GROUPS {
        trim(all.get_mut(group), group);
    }
    if let Some(Value::Array(regions)) = all.get_mut("regions") {
        for region in regions {
            trim(region.get_mut("adjustments"), "global");
        }
    }
    Ok(all)
}

/// The same with every slider, also at its neutral value.
pub(super) fn all_settings(recipe: &DevelopmentRecipe) -> Result<Value> {
    // Through text, so that a number reads as it does in the settings file.
    let mut all: Map<String, Value> = serde_json::from_slice(&serde_json::to_vec(recipe)?)?;
    let text = |value: Vec<u8>| -> Result<Value> { Ok(serde_json::from_slice(&value)?) };
    if recipe.relief != 0.0 {
        all.insert("relief".into(), text(serde_json::to_vec(&recipe.relief)?)?);
        if recipe.relief_bare {
            all.insert("relief_bare".into(), true.into());
        }
    }
    if let Some(plate) = &recipe.plate {
        all.insert("plate".into(), text(serde_json::to_vec(plate)?)?);
    }
    if !recipe.ground_spots.is_empty() {
        let spots = text(serde_json::to_vec(&recipe.ground_spots)?)?;
        all.insert("ground_spots".into(), spots);
    }
    if !recipe.key_areas.is_empty() {
        let areas = text(serde_json::to_vec(&recipe.key_areas)?)?;
        all.insert("key_areas".into(), areas);
    }
    Ok(Value::Object(all))
}

/// The settings that [`whole_settings`] wrote, checked. What they do not name
/// stands at its neutral value.
pub fn settings_from(whole: &Value) -> Result<DevelopmentRecipe> {
    let recipe = parsed(whole)?;
    recipe.validate()?;
    Ok(recipe)
}

/// The sliders of this build that settings written in full do not name.
pub(super) fn neutral_names(written: &Value) -> Vec<String> {
    let all = all_settings(&DevelopmentRecipe::default()).unwrap_or_default();
    let mut new = Vec::new();
    for group in GROUPS {
        let names = all[group].as_object().into_iter().flat_map(Map::keys);
        new.extend(names.filter(|n| written[group].get(n).is_none()).cloned());
    }
    new
}

/// Does this build know the place that a change names, and take what it says?
/// It is tried on settings that hold nothing else.
pub(super) fn known(change: &Change) -> Result<()> {
    let names = names(&change.at);
    let path: Vec<&str> = names.iter().map(String::as_str).collect();
    let now = change.now.clone();
    let alone = |list: &str, item: Value| {
        let id = match list {
            "spatial" => &item["target_region"],
            "key_areas" => &item["region"],
            _ => &Value::Null,
        };
        let mut all = json!({ list: [item.clone()] });
        if let Some(id) = id.as_str() {
            all["regions"] = json!([a_region(id)]);
        }
        all
    };
    match path[..] {
        [] => bail!("it names no setting"),
        ["global", slider] => {
            let sliders: Adjustments = serde_json::from_value(json!({ slider: now }))?;
            sliders.validate()
        }
        [list] if LISTS.contains(&list) => {
            let names = now.as_ref().and_then(Value::as_array);
            let names = names.context("an order is a list of names")?;
            ensure!(names.iter().all(Value::is_string), "an order names things");
            Ok(())
        }
        [list, _] if LISTS.contains(&list) => match now {
            None => Ok(()),
            Some(item) => settings_from(&alone(list, item)).map(|_| ()),
        },
        ["regions", _, ref field @ ..] => {
            let mut region = a_region("x");
            let field: Vec<String> = field.iter().map(|f| (*f).to_owned()).collect();
            ensure!(set_inside(Some(&mut region), &field, now), "no such place");
            settings_from(&json!({ "regions": [region] })).map(|_| ())
        }
        ["spatial", _, "amount"] => {
            ensure!(now.is_some_and(|v| v.is_number()), "it is no number");
            Ok(())
        }
        // What one field of these may be hangs on the others, so only its form.
        [list @ ("heals" | "ground_spots" | "key_areas"), _, field] => {
            let mut item = match list {
                "heals" => json!({"center": [0.5, 0.5], "radius": [0.1, 0.1],
                    "source_offset": [0.0, 0.0]}),
                "ground_spots" => json!({"frame": [1, 1], "origin": [0, 0], "lit": []}),
                _ => json!({"region": "x", "choice": "keep"}),
            };
            set_inside(Some(&mut item), &[field.to_owned()], now);
            parsed(&alone(list, item)).map(|_| ())
        }
        [name] | ["hdr", name] if name != "version" => {
            let mut all = json!({});
            if let Some(now) = now {
                match path.len() {
                    1 => all[name] = now,
                    _ => all["hdr"] = json!({ name: now }),
                }
            }
            let recipe = parsed(&all)?;
            // An order of layers names regions that are not in this alone.
            ensure!(
                name == "layers_order" || recipe.validate().is_ok(),
                "out of range"
            );
            Ok(())
        }
        _ => bail!("no such place"),
    }
}

fn a_region(id: &str) -> Value {
    json!({"id": id, "name": "", "feather": 0.0, "enabled": true, "adjustments": {},
        "shape": {"kind": "rectangle", "min": [0.0, 0.0], "max": [1.0, 1.0]}})
}

fn parsed(whole: &Value) -> Result<DevelopmentRecipe> {
    let mut all = whole
        .as_object()
        .context("settings are a list of names and values")?
        .clone();
    let relief: Option<f32> = all
        .remove("relief")
        .map(serde_json::from_value)
        .transpose()?;
    let bare: Option<bool> = all
        .remove("relief_bare")
        .map(serde_json::from_value)
        .transpose()?;
    let plate: Option<Plate> = all
        .remove("plate")
        .map(serde_json::from_value)
        .transpose()?;
    let spots: Option<Vec<GroundSpot>> = all
        .remove("ground_spots")
        .map(serde_json::from_value)
        .transpose()?;
    let areas: Option<Vec<KeyArea>> = all
        .remove("key_areas")
        .map(serde_json::from_value)
        .transpose()?;
    let mut recipe: DevelopmentRecipe = serde_json::from_value(Value::Object(all))?;
    recipe.relief = relief.unwrap_or(0.0);
    recipe.relief_bare = bare.unwrap_or(false);
    recipe.plate = plate;
    recipe.ground_spots = spots.unwrap_or_default();
    recipe.key_areas = areas.unwrap_or_default();
    // The number follows from what is in it; one that nobody here knows stays.
    match recipe.version {
        1..=crate::SETTINGS_WITH_DEBTS => Ok(recipe.numbered()),
        _ => Ok(recipe),
    }
}

/// Are these the same settings, as a history keeps them? What names a region that
/// is gone does not count, nor does the outline that a key area remembers.
pub fn same_settings(a: &DevelopmentRecipe, b: &DevelopmentRecipe) -> bool {
    a == b || tidy(a) == tidy(b)
}

/// Is it a change of the layers? Only the step of a layer has one.
pub(super) fn is_of_layers(change: &Change) -> bool {
    names(&change.at).first().is_some_and(|n| n == "layers")
}

/// The settings as they are kept: without what names a region that is gone.
fn tidy(recipe: &DevelopmentRecipe) -> DevelopmentRecipe {
    let mut recipe = recipe.clone();
    recipe.prune_key_areas();
    for area in &mut recipe.key_areas {
        area.outline = None;
    }
    let ids: Vec<&String> = recipe.regions.iter().map(|r| &r.id).collect();
    recipe.layers_order.retain(|id| ids.contains(&id));
    recipe.relief_bare &= recipe.relief != 0.0;
    for layer in &mut recipe.layers {
        layer.pixels = crate::Held::Unread;
    }
    recipe
}

/// The name an item has by itself, in the lists where it has one.
fn own_name(list: &str, item: &Value) -> Option<String> {
    let text = |key: &str| item.get(key).and_then(Value::as_str).unwrap_or_default();
    match list {
        "regions" => Some(text("id").to_owned()),
        "spatial" => Some(text("target_region").to_owned()),
        "key_areas" => Some(text("region").to_owned()),
        "layers" => Some(text("id").to_owned()),
        _ => None,
    }
}

impl Settings {
    /// The settings a history begins with.
    pub(super) fn begin(recipe: &DevelopmentRecipe) -> Result<Self> {
        let mut settings = Self::default();
        let changes = settings.changes_to(recipe, 0)?;
        for change in &changes {
            settings.apply(change);
        }
        Ok(settings)
    }

    /// The settings as Develop takes them, checked.
    pub(super) fn recipe(&self) -> Result<DevelopmentRecipe> {
        let mut all = self.plain.clone();
        for (list, items) in &self.lists {
            if !items.is_empty() {
                let items = items.iter().map(|(_, item)| item.clone()).collect();
                all.insert(list.clone(), Value::Array(items));
            }
        }
        let has = |id: &Value| {
            self.lists
                .get("regions")
                .is_some_and(|r| r.iter().any(|(name, _)| Some(name.as_str()) == id.as_str()))
        };
        if let Some(Value::Array(order)) = all.get_mut("layers_order") {
            order.retain(has);
        }
        settings_from(&Value::Object(all))
    }

    /// What stands at a place.
    pub(super) fn at(&self, at: &str) -> Option<Value> {
        let names = names(at);
        let (first, rest) = names.split_first()?;
        if let Some(items) = LISTS
            .contains(&first.as_str())
            .then(|| self.lists.get(first))
        {
            let Some((name, rest)) = rest.split_first() else {
                let order = items?.iter().map(|(name, _)| name.clone().into()).collect();
                return Some(Value::Array(order));
            };
            let (_, item) = items?.iter().find(|(n, _)| n == name)?;
            return inside(item, rest).cloned();
        }
        inside(self.plain.get(first)?, rest).cloned()
    }

    /// Put `change` in force. False when the thing it changes is not there.
    pub(super) fn apply(&mut self, change: &Change) -> bool {
        let names = names(&change.at);
        let Some((first, rest)) = names.split_first() else {
            return false;
        };
        if !LISTS.contains(&first.as_str()) {
            if rest.is_empty() {
                set(&mut self.plain, first, change.now.clone());
                return true;
            }
            return set_inside(self.plain.get_mut(first), rest, change.now.clone());
        }
        let Some((name, rest)) = rest.split_first() else {
            // The order of the list. A name that it leaves out goes to the end.
            let order = change.now.as_ref().and_then(Value::as_array);
            let place =
                |name: &str| order.and_then(|o| o.iter().position(|n| n.as_str() == Some(name)));
            let items = self.lists.entry(first.clone()).or_default();
            items.sort_by_key(|(name, _)| place(name).unwrap_or(usize::MAX));
            return true;
        };
        let hangs = matches!(first.as_str(), "spatial" | "key_areas") && !name.is_empty();
        if hangs && change.now.is_some() && !self.holds("regions", name) {
            return false;
        }
        let items = self.lists.entry(first.clone()).or_default();
        let at = items.iter().position(|(n, _)| n == name);
        if !rest.is_empty() {
            return set_inside(at.map(|i| &mut items[i].1), rest, change.now.clone());
        }
        match (at, &change.now) {
            (Some(i), Some(now)) => items[i].1 = now.clone(),
            (None, Some(now)) => items.push((name.clone(), now.clone())),
            (Some(i), None) => {
                items.remove(i);
            }
            (None, None) => {}
        }
        if first == "regions" && change.now.is_none() {
            for list in ["spatial", "key_areas"] {
                if let Some(items) = self.lists.get_mut(list) {
                    items.retain(|(n, _)| n != name);
                }
            }
        }
        true
    }

    fn holds(&self, list: &str, name: &str) -> bool {
        self.lists
            .get(list)
            .is_some_and(|items| items.iter().any(|(n, _)| n == name))
    }

    /// What has to change for these settings to become `after`. New things
    /// without a name of their own get the number `n`.
    pub(super) fn changes_to(&self, after: &DevelopmentRecipe, n: u64) -> Result<Vec<Change>> {
        after.validate()?;
        let after = tidy(after);
        let Value::Object(mut new) = all_settings(&after)? else {
            unreachable!("settings are an object");
        };
        // The number is worked out from the layers, and is no setting.
        new.insert("version".into(), 1.into());
        let mut changes = Vec::new();
        let mut result = self.clone();
        for list in LISTS {
            let items = match new.remove(list) {
                Some(Value::Array(items)) => items,
                _ => Vec::new(),
            };
            let old = self.lists.get(list).map_or(&[][..], Vec::as_slice);
            let named = self.matched(list, old, items, n);
            let mut found = Vec::new();
            for (name, item) in old {
                let at = format!("/{list}/{}", escaped(name));
                match named.iter().find(|(other, _)| other == name) {
                    Some((_, now)) => item_changes(list, &at, item, now, &mut found),
                    None => found.push(Change {
                        at,
                        was: Some(item.clone()),
                        now: None,
                    }),
                }
            }
            for (name, item) in &named {
                if !old.iter().any(|(other, _)| other == name) {
                    found.push(Change {
                        at: format!("/{list}/{}", escaped(name)),
                        was: None,
                        now: Some(item.clone()),
                    });
                }
            }
            for change in &found {
                result.apply(change);
            }
            // Nothing to say of an order that adding at the end gives anyway.
            let order: Vec<Value> = named.iter().map(|(name, _)| name.clone().into()).collect();
            let at = format!("/{list}");
            if !order.is_empty() && result.at(&at) != Some(Value::Array(order.clone())) {
                let change = Change {
                    was: self.at(&at),
                    now: Some(Value::Array(order)),
                    at,
                };
                result.apply(&change);
                found.push(change);
            }
            // A region that goes takes with it what hangs on it.
            changes.extend(found.into_iter().filter(|c| {
                let names = names(&c.at);
                c.now.is_some()
                    || !matches!(list, "spatial" | "key_areas")
                    || names
                        .get(1)
                        .is_none_or(|n| n.is_empty() || result.holds("regions", n))
            }));
        }
        let lists = changes.len();
        let mut plain: Vec<&String> = self.plain.keys().chain(new.keys()).collect();
        plain.sort();
        plain.dedup();
        for name in plain {
            let at = format!("/{}", escaped(name));
            let (was, now) = (self.plain.get(name), new.get(name));
            match (was, now) {
                (Some(Value::Object(was)), Some(Value::Object(now)))
                    if GROUPS.contains(&name.as_str()) =>
                {
                    field_changes(&at, was, now, &mut changes);
                }
                _ if was == now => {}
                _ => changes.push(Change {
                    at,
                    was: was.cloned(),
                    now: now.cloned(),
                }),
            }
        }
        for change in &changes[lists..] {
            result.apply(change);
        }
        ensure!(
            result.recipe()? == after,
            "these settings cannot be written as a list of changes; nothing was written"
        );
        Ok(changes)
    }

    /// What a step of somebody here changes. Whoever sets Relief gets the one that is
    /// measured on the subject alone, and says so with it each time: a step under it
    /// that is taken back then takes that away from nobody. Relief that was set
    /// before stays as it was, till somebody sets it. `as_before`: who asks has the setting
    /// of the history off, and gets what Relief was there.
    pub(super) fn changes_with_relief(
        &self,
        after: &DevelopmentRecipe,
        n: u64,
        as_before: bool,
    ) -> Result<Vec<Change>> {
        let was = self.recipe()?;
        let sets = !as_before && after.relief > 0.0 && after.relief != was.relief;
        let mut after = after.clone();
        // A window may ask before it was shown that it is so.
        after.relief_bare = after.relief > 0.0 && (sets || was.relief_bare);
        let mut changes = self.changes_to(&after, n)?;
        if sets && !changes.iter().any(|c| c.at == RELIEF_BARE) {
            changes.push(Change {
                at: RELIEF_BARE.into(),
                was: Some(true.into()),
                now: Some(true.into()),
            });
        }
        Ok(changes)
    }

    /// The same, whatever layers `after` has.
    pub(super) fn changes_but_layers(
        &self,
        after: &DevelopmentRecipe,
        n: u64,
    ) -> Result<Vec<Change>> {
        let mut changes = self.changes_to(after, n)?;
        changes.retain(|c| !is_of_layers(c));
        Ok(changes)
    }

    /// `items` with their names: their own, or for a heal and a dot the name of
    /// the old one that it is, or that it became: one thing about it changed. Of
    /// one that differs in more, nobody can say that it is the same.
    fn matched(
        &self,
        list: &str,
        old: &[(String, Value)],
        items: Vec<Value>,
        n: u64,
    ) -> Vec<(String, Value)> {
        let mut free: Vec<&(String, Value)> = old.iter().collect();
        let mut named: Vec<(Option<String>, Value)> = items
            .into_iter()
            .map(|item| {
                let name = own_name(list, &item).or_else(|| {
                    let i = free.iter().position(|(_, was)| *was == item)?;
                    Some(free.remove(i).0.clone())
                });
                (name, item)
            })
            .collect();
        for (name, item) in named.iter_mut().filter(|(name, _)| name.is_none()) {
            if let Some(i) = free.iter().position(|(_, was)| one_change(was, item)) {
                *name = Some(free.remove(i).0.clone());
            }
        }
        let mut made = 0;
        named
            .into_iter()
            .map(|(name, item)| {
                let name = name.unwrap_or_else(|| {
                    made += 1;
                    if made == 1 {
                        n.to_string()
                    } else {
                        format!("{n}.{made}")
                    }
                });
                (name, item)
            })
            .collect()
    }
}

/// Two covers, or two dots, that differ in one thing: its place, its size, its
/// source, its form or its switch.
fn one_change(a: &Value, b: &Value) -> bool {
    let differs = |names: &[&str]| names.iter().any(|n| a.get(n) != b.get(n));
    let things: [&[&str]; 7] = [
        &["center"],
        &["radius"],
        &["source_offset"],
        &["frame"],
        &["origin"],
        &["lit", "edge"],
        &["enabled"],
    ];
    things.iter().filter(|names| differs(names)).count() == 1
}

fn inside<'a>(value: &'a Value, names: &[String]) -> Option<&'a Value> {
    names.iter().try_fold(value, |v, name| v.get(name))
}

fn set(map: &mut Map<String, Value>, name: &str, now: Option<Value>) {
    match now {
        Some(now) => {
            map.insert(name.to_owned(), now);
        }
        None => {
            map.remove(name);
        }
    }
}

fn set_inside(value: Option<&mut Value>, names: &[String], now: Option<Value>) -> bool {
    let Some((last, path)) = names.split_last() else {
        return false;
    };
    let target = value.and_then(|v| path.iter().try_fold(v, |v, name| v.get_mut(name)));
    let Some(Value::Object(map)) = target else {
        return false;
    };
    set(map, last, now);
    true
}

fn field_changes(
    at: &str,
    was: &Map<String, Value>,
    now: &Map<String, Value>,
    changes: &mut Vec<Change>,
) {
    let mut names: Vec<&String> = was.keys().chain(now.keys()).collect();
    names.sort();
    names.dedup();
    for name in names {
        let (was, now) = (was.get(name), now.get(name));
        let at = format!("{at}/{}", escaped(name));
        match (was, now) {
            (Some(Value::Object(was)), Some(Value::Object(now))) if name == "adjustments" => {
                field_changes(&at, was, now, changes);
            }
            _ if was == now => {}
            _ => changes.push(Change {
                at,
                was: was.cloned(),
                now: now.cloned(),
            }),
        }
    }
}

/// One item of a list, before and after. A treatment's curves belong together,
/// so all of it changes at once, except when only its strength did.
fn item_changes(list: &str, at: &str, was: &Value, now: &Value, changes: &mut Vec<Change>) {
    let (Value::Object(old), Value::Object(new)) = (was, now) else {
        return;
    };
    let mut fields = Vec::new();
    field_changes(at, old, new, &mut fields);
    if list == "spatial" && fields.iter().any(|c| !c.at.ends_with("/amount")) {
        fields = vec![Change {
            at: at.to_owned(),
            was: Some(was.clone()),
            now: Some(now.clone()),
        }];
    }
    changes.append(&mut fields);
}
