//! The light during a capture, as the capture checker reads it (lane
//! qf-lightwarn; the measure is `strehl_core::light_steps`).
//!
//! `strehl follow` decodes every group while a capture is written to this
//! PC. For each base group it reads member 1's light block by block (one pass
//! over a frame it already holds; no exposure, no second decode) and compares
//! it with the planes 1, 2, 4, 8 and 16 below it, and with those above when a
//! plane arrives late (a retake). The links go into the plane's journal line
//! under [`KEY`]; the desktop reads them as planes arrive, and the render and
//! the Checks read them afterwards. Nothing here changes a pixel.
//!
//! A link names the group at its other end, so a link to a group a retake
//! replaced is not used: the reading is always between the groups the stack
//! uses.
use serde_json::{Value, json};
use std::collections::BTreeMap;
use strehl_core::light_steps::{LINKS, Link, Reading, Signature, Step};

/// The key of a plane's links in its journal line.
pub const KEY: &str = "light";
/// The links' version: a line of another version is not read. The journal has
/// no key on the program that wrote it, so raise this whenever a link's numbers
/// would come out different for the same RAW (the block grid, the margin, the
/// clip or darkness tests, the median, the sign), or their layout changes. The
/// thresholds and the words are applied when the journal is read: changing them
/// needs no new version.
pub const VERSION: u64 = 1;
/// Planes below the newest whose member 1 is kept in memory (about 56 KB a
/// plane on a 61-megapixel sensor).
pub const KEPT_PLANES: u64 = 32;

/// Member 1's light block by block (statistics over the active area only).
pub fn signature(frame: &strehl_raw::Frame) -> Signature {
    Signature::of(
        &frame.data,
        frame.stride,
        frame.active.x,
        frame.active.y,
        frame.active.width,
        frame.active.height,
        frame.levels.black,
        frame.levels.white,
    )
}

/// A plane's member 1 as the checker keeps it.
#[derive(Clone, Debug)]
pub struct Held {
    pub group: String,
    /// The exposure: two planes are compared only at the same one.
    pub shutter: Option<u64>,
    pub iso: Option<f32>,
    pub signature: Signature,
}

impl Held {
    pub fn of(group: &crate::pixel_shift_cmd::RecordedGroup, member1: &strehl_raw::Frame) -> Self {
        Self {
            group: group.key(),
            shutter: group.shutter,
            iso: member1.iso,
            signature: signature(member1),
        }
    }
    fn same_exposure(&self, o: &Self) -> bool {
        self.shutter == o.shutter && self.iso == o.iso
    }
}

/// The checker's memory of the planes' member 1 while it runs.
#[derive(Default)]
pub struct Tracker {
    held: BTreeMap<u64, Held>,
}

fn num(v: f64) -> Value {
    // Six decimals of a log ratio: 0.0001 % of the light.
    json!((v * 1e6).round() / 1e6)
}

impl Tracker {
    /// Plane `plane`'s newly checked base group `held`: its links to the
    /// planes 1, 2, 4, 8 and 16 below and above it that are held at the same
    /// exposure, as the object kept in its journal line. `fetch` gives a
    /// neighbour one plane away that is not held (after a restart, or a
    /// retake late in the run): the group the stack uses there, read again.
    pub fn push(
        &mut self,
        plane: u64,
        held: Held,
        mut fetch: impl FnMut(u64) -> Option<Held>,
    ) -> Value {
        for q in [plane.checked_sub(1), plane.checked_add(1)]
            .into_iter()
            .flatten()
        {
            if !self.held.contains_key(&q)
                && let Some(h) = fetch(q)
            {
                self.held.insert(q, h);
            }
        }
        let mut links = Vec::new();
        for d in LINKS {
            for q in [plane.checked_sub(d), plane.checked_add(d)]
                .into_iter()
                .flatten()
            {
                let Some(other) = self.held.get(&q).filter(|o| o.same_exposure(&held)) else {
                    continue;
                };
                if let Some(s) = strehl_core::light_steps::step(&other.signature, &held.signature) {
                    links.push(json!([
                        q,
                        other.group,
                        num(s.joint),
                        s.sites.map(|v| v.map_or(Value::Null, num)),
                        s.pairs
                    ]));
                }
            }
        }
        self.held.insert(plane, held);
        if let Some(&top) = self.held.keys().next_back() {
            let floor = top.saturating_sub(KEPT_PLANES);
            self.held
                .retain(|&p, _| p >= floor || p.abs_diff(plane) <= 16);
        }
        json!({"v": VERSION, "links": links})
    }
}

/// A plane's journal line is for a base group (not a highlight rung, a
/// sentinel or a record line).
fn base_line(v: &Value) -> Option<u64> {
    let plane = v["plane"].as_u64()?;
    v["tier"]
        .as_str()
        .is_none_or(|t| t == "base")
        .then_some(plane)
}

/// The reading of the checker's journal lines, in the order written: each
/// plane's group as the stack uses it (the last complete base group, else
/// the last), the links between two such groups, and the gate's gains
/// inside those groups, and the lens position each line names. With `now` (each plane of the capture as it is now,
/// and its group), only planes whose group is still the one the stack uses.
pub fn reading_of<'a>(
    lines: impl IntoIterator<Item = &'a Value>,
    now: Option<&BTreeMap<u64, String>>,
) -> Reading {
    let mut finals: BTreeMap<u64, (&'a Value, bool)> = BTreeMap::new();
    for v in lines {
        let Some(plane) = base_line(v) else { continue };
        let complete = v["verdict"] != "incomplete";
        if finals.get(&plane).is_some_and(|(_, c)| *c) && !complete {
            continue;
        }
        finals.insert(plane, (v, complete));
    }
    if let Some(now) = now {
        finals.retain(|p, (v, _)| {
            now.get(p)
                .is_some_and(|g| v["group_id"].as_str() == Some(g))
        });
    }
    let group = |p: u64| finals.get(&p).and_then(|(v, _)| v["group_id"].as_str());
    let mut links = Vec::new();
    let mut inside = Vec::new();
    let lens = finals
        .iter()
        .filter_map(|(&p, (v, _))| Some((p, v["target"].as_f64()?)))
        .collect();
    for (&plane, (v, _)) in &finals {
        if v["members"] == 4
            && let Some(g) = v["gains"].as_array()
        {
            inside.push((plane, g.iter().filter_map(Value::as_f64).collect()));
        }
        let light = &v[KEY];
        if light["v"].as_u64() != Some(VERSION) {
            continue;
        }
        for l in light["links"].as_array().map_or(&[][..], Vec::as_slice) {
            let (Some(q), Some(gq), Some(joint)) = (l[0].as_u64(), l[1].as_str(), l[2].as_f64())
            else {
                continue;
            };
            if q == plane || group(q) != Some(gq) {
                continue;
            }
            let sign = if q < plane { 1.0 } else { -1.0 };
            let site = |i: usize| l[3][i].as_f64().map(|s| sign * s);
            links.push(Link {
                from: q.min(plane),
                to: q.max(plane),
                step: Step {
                    joint: sign * joint,
                    sites: [site(0), site(1), site(2), site(3)],
                    pairs: l[4].as_u64().unwrap_or(0) as usize,
                },
            });
        }
    }
    Reading::of(&links, &inside, &lens)
}

/// The reading of the capture `run` from its checker's journal under the
/// engine cache `cache_root`, for the planes as they are now, and how many
/// planes the capture has (`None` when its record does not say); `None` with
/// no journal or no plane read.
pub fn recorded(
    cache_root: &std::path::Path,
    run: &std::path::Path,
) -> Option<(Reading, Option<usize>)> {
    let journal = crate::follow_cmd::journal_in(cache_root, run).ok()?;
    let text = std::fs::read_to_string(journal).ok()?;
    let lines: Vec<Value> = text
        .lines()
        .filter_map(|l| serde_json::from_str(l).ok())
        .collect();
    let now: Option<BTreeMap<u64, String>> = crate::follow_smear::capture_planes(run)
        .map(|c| c.into_iter().map(|(p, (g, _))| (p, g)).collect());
    let r = reading_of(lines.iter(), now.as_ref());
    (r.planes > 0 || r.inside.is_some()).then_some((r, now.map(|n| n.len())))
}

/// The line of a capture whose light passed no line: what was compared, of the
/// capture's `total` planes, and the largest changes found. It never calls the
/// light steady: a slow change is not told from the lens and the scene (see
/// `strehl_core::light_steps`). `None` when nothing was read (no two
/// neighbouring planes, no gate gains).
pub fn quiet_words(r: &Reading, total: Option<usize>) -> Option<String> {
    use strehl_core::light_steps::percent;
    let shots = r
        .inside
        .map(|(_, w)| format!("shots of a plane within {:.1} %", 100.0 * w));
    let Some(s) = r.largest_step else {
        return shots.map(|s| format!("Not compared between planes; {s}"));
    };
    let parts = if r.parts > 1 {
        format!(" in {} separate parts", r.parts)
    } else {
        String::new()
    };
    let mut found = vec![format!(
        "steps up to {:.1} % between neighbours",
        percent(s.step.joint)
    )];
    if let Some(w) = r.window {
        found.push(format!("up to {:.1} % within 16 planes", percent(w.log)));
    }
    found.extend(shots);
    let found = found.join(", ");
    Some(match total {
        Some(n) if r.planes < n => format!(
            "Only {} of {n} planes compared{parts}: no sudden change, {found}",
            r.planes
        ),
        _ => format!(
            "No sudden change: {} planes compared{parts}, {found}",
            r.planes
        ),
    })
}

/// The one line for the end of the checker's session and for the render's log:
/// the warning, else the quiet line.
pub fn line(r: &Reading, total: Option<usize>) -> Option<String> {
    r.words().or_else(|| quiet_words(r, total))
}

#[cfg(test)]
#[path = "light-check-tests.rs"]
mod tests;
