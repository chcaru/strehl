//! `strehl pixel-shift <run>`: discover four-shot groups from a capture run's
//! own records and check each one (plan stage D).
//!
//! Authority, in order: the capture journal's per-file bindings
//! (`events.jsonl`, `capture_buffered` / `capture_complete`: plane, group,
//! member index, SHA-256), confirmed by a durable `transfer-receipts.jsonl`
//! entry with the same hash. Groups are never inferred from file counts or
//! timestamps. A group with a missing, undurable or mismatched member is
//! reported incomplete and is never assembled.
// `!(x < limit)` is deliberate throughout: it also rejects NaN.
#![allow(clippy::neg_cmp_op_on_partial_ord)]
use anyhow::{Context, Result, ensure};
use rayon::prelude::*;
use serde_json::{Value, json};
use std::collections::{BTreeMap, HashMap};
use std::path::{Path, PathBuf};
use strehl_core::pixel_shift::{self, MemberView};

#[path = "pixel-shift-offsets.rs"]
mod offsets;
pub use offsets::{
    OFFSETS_ENV, OffsetsMode, WindowRemeasure, measure_windows, window_settings, witness_failed,
};
#[path = "pixel-shift-exact.rs"]
mod exact;
#[path = "pixel-shift-report.rs"]
mod report;
pub use exact::{ExactRecord, GUARD_SHARE, POSITION_ERROR, PlaceFit, decide_exact, place_fit};
pub use report::{GroupRecord, MemberRecord, RECORD_VERSION, Verdict, record_path};

#[derive(clap::Args, Debug)]
pub struct PixelShiftArgs {
    /// Capture run folder (with manifest.json, events.jsonl and receipts).
    pub dir: PathBuf,
    /// Write the full per-group report, including tile maps, as JSON here.
    #[arg(long)]
    pub json: Option<PathBuf>,
    /// Check at most this many groups.
    #[arg(long)]
    pub limit: Option<usize>,
    /// Check every group taken, retakes included, not only the group of
    /// each plane the stack uses.
    #[arg(long)]
    pub all_groups: bool,
    /// The subject (a manifest with `plan.subject`, or `strehl subject
    /// --out`): a demoted group is retaken only when the subject's own check
    /// fails (plan S4). Default: the capture manifest's subject, if any.
    #[arg(long)]
    pub subject: Option<PathBuf>,
}

/// The subject note of a group's report line (empty without a subject).
fn subject_note(gate: &Value) -> String {
    let s = &gate["subject"];
    if s.is_null() {
        return String::new();
    }
    format!(
        " | subject: local p99 {:.3} px over {} tiles, {}",
        s["local_px"].as_f64().unwrap_or(f64::NAN),
        s["tiles_measured"],
        if gate["backdrop_only"] == true {
            "backdrop only, no retake"
        } else if gate["retake"] == true {
            "retake"
        } else {
            "no retake"
        }
    )
}

/// One bound RAW member as the journal records it.
#[derive(Clone, Debug)]
pub struct BoundFile {
    pub name: String,
    pub path: PathBuf,
    pub plane: u64,
    pub group_id: String,
    pub member_index: u64,
    pub members: u64,
    pub sha256: String,
    pub durable: bool,
}

/// The exposure tier a group was taken in (plan X3, `impl/tiers.md`): the
/// journal's `tier`, absent meaning [`Tier::Base`]. Only base groups make
/// the stack; a highlight group is a companion of a base group
/// (`highlight_fusion`); any other tier (`shadow`) is recorded and not used.
#[derive(Clone, Debug, Default, PartialEq, Eq, Hash)]
pub enum Tier {
    #[default]
    Base,
    Highlight,
    Other(String),
}

impl Tier {
    fn parse(v: &Value) -> Option<Self> {
        Some(match v.as_str()? {
            "base" => Tier::Base,
            "highlight" => Tier::Highlight,
            other => Tier::Other(other.into()),
        })
    }

    pub fn name(&self) -> &str {
        match self {
            Tier::Base => "base",
            Tier::Highlight => "highlight",
            Tier::Other(s) => s,
        }
    }
}

/// One focal plane's group as recorded.
#[derive(Clone, Debug)]
pub struct RecordedGroup {
    pub plane: u64,
    /// Focus position the controller recorded for this plane, if any.
    pub target: Option<u64>,
    pub group_id: String,
    pub files: Vec<BoundFile>,
    /// All `members` files present, ordered 1..=n, each with a durable receipt
    /// whose hash matches the binding.
    pub complete: bool,
    /// The group's exposure tier (absent in the journal: base).
    pub tier: Tier,
    /// The commanded ShutterSpeed code the journal records for the group
    /// (`data.exposure.shutter`), if any.
    pub shutter: Option<u64>,
}

fn jsonl(path: &Path) -> Result<Vec<Value>> {
    let text = std::fs::read_to_string(path).with_context(|| format!("read {}", path.display()))?;
    // A torn final line (a run still being written) is ignored, not fatal.
    Ok(text
        .lines()
        .filter_map(|l| serde_json::from_str::<Value>(l).ok())
        .collect())
}

/// Durable receipts by logical file name, with their SHA-256.
pub fn receipts(dir: &Path) -> Result<HashMap<String, String>> {
    let path = dir.join("transfer-receipts.jsonl");
    if !path.is_file() {
        return Ok(HashMap::new());
    }
    Ok(jsonl(&path)?
        .into_iter()
        .filter(|r| r["durable"] == true && r["ok"] == true)
        .filter_map(|r| {
            Some((
                r["logical_name"].as_str()?.to_string(),
                r["sha256"].as_str()?.to_string(),
            ))
        })
        .collect())
}

impl RecordedGroup {
    /// The group's identity within its run: the camera's group id, or for a
    /// single-shot file without one, its file name.
    pub fn key(&self) -> String {
        if self.group_id.is_empty() {
            self.files
                .first()
                .map_or_else(String::new, |f| f.name.clone())
        } else {
            self.group_id.clone()
        }
    }
}

/// The run's focal planes, in plane order, each as the group the stack uses:
/// its last complete group, so a retake taken during the capture (error
/// correction) supersedes the group it repeats; or, if no group of the plane
/// is complete, its last group. A run without retakes has one group a plane.
pub fn recorded_groups(dir: &Path) -> Result<Vec<RecordedGroup>> {
    Ok(plane_groups(all_groups(dir)?))
}

/// [`recorded_groups`]'s choice among [`all_groups`]: base groups only, so a
/// highlight group taken at a plane never replaces the plane's group.
pub fn plane_groups(groups: Vec<RecordedGroup>) -> Vec<RecordedGroup> {
    tier_groups(groups, &Tier::Base).into_values().collect()
}

/// The last complete group of each plane in `tier` (or the last group, if
/// none of the plane's is complete), by plane number.
pub fn tier_groups(groups: Vec<RecordedGroup>, tier: &Tier) -> BTreeMap<u64, RecordedGroup> {
    let mut planes: BTreeMap<u64, RecordedGroup> = BTreeMap::new();
    for g in groups.into_iter().filter(|g| &g.tier == tier) {
        match planes.get(&g.plane) {
            Some(kept) if kept.complete && !g.complete => {}
            _ => {
                planes.insert(g.plane, g);
            }
        }
    }
    planes
}

/// Survey N13: each plane's highlight groups as an exposure ladder, longest
/// first: its complete four-shot highlight groups, the last of each shutter
/// (a later group at the same shutter is a retake of it). Groups with no
/// recorded shutter cannot be ordered: of those only the last is kept, after
/// the timed ones. With one shutter a plane, the first rung is exactly
/// [`tier_groups`]'s choice among the complete groups.
pub fn highlight_ladders(groups: &[RecordedGroup]) -> BTreeMap<u64, Vec<RecordedGroup>> {
    let mut planes: BTreeMap<u64, Vec<RecordedGroup>> = BTreeMap::new();
    for g in groups
        .iter()
        .filter(|g| g.tier == Tier::Highlight && g.complete && g.files.len() == 4)
    {
        let rungs = planes.entry(g.plane).or_default();
        let same = |r: &RecordedGroup| match (r.shutter, g.shutter) {
            (Some(a), Some(b)) => a == b,
            (None, None) => true,
            _ => false,
        };
        rungs.retain(|r| !same(r));
        rungs.push(g.clone());
    }
    for rungs in planes.values_mut() {
        // Longest first; untimed last (a stable sort keeps journal order
        // among equals).
        rungs.sort_by(|a, b| {
            let s = |g: &RecordedGroup| g.shutter.and_then(shutter_seconds);
            match (s(a), s(b)) {
                (Some(x), Some(y)) => y.total_cmp(&x),
                (Some(_), None) => std::cmp::Ordering::Less,
                (None, Some(_)) => std::cmp::Ordering::Greater,
                (None, None) => std::cmp::Ordering::Equal,
            }
        });
    }
    planes
}

/// The capture's highlight plan (`manifest.json` `plan.highlight`) and the
/// base shutter, as far as the run records them.
#[derive(Clone, Debug, Default)]
pub struct HighlightPlan {
    /// `every`: a highlight group at every plane (1) or every second (2).
    pub every: Option<u64>,
    /// The highlight groups' commanded ShutterSpeed code.
    pub shutter: Option<u64>,
    /// The run's ShutterSpeed code at its start (the base exposure).
    pub base_shutter: Option<u64>,
}

/// [`HighlightPlan`] from `dir/manifest.json` (all fields absent when the
/// manifest or the plan is).
pub fn highlight_plan(dir: &Path) -> HighlightPlan {
    let Ok(text) = std::fs::read_to_string(dir.join("manifest.json")) else {
        return HighlightPlan::default();
    };
    let Ok(m) = serde_json::from_str::<Value>(&text) else {
        return HighlightPlan::default();
    };
    let h = &m["plan"]["highlight"];
    HighlightPlan {
        every: h["every"].as_u64(),
        shutter: h["shutter"].as_u64(),
        base_shutter: m["initial_status"]["properties"]["ShutterSpeed"]["value"].as_u64(),
    }
}

/// Seconds of a Sony ShutterSpeed code (`numerator << 16 | denominator`;
/// as `strehl_capture::timing::shutter_seconds`), `None` for bulb or an
/// unknown code.
pub fn shutter_seconds(code: u64) -> Option<f64> {
    if code == 0 || code >= u64::from(u32::MAX) {
        return None;
    }
    let (n, d) = (code >> 16, code & 0xffff);
    (n > 0 && d > 0).then(|| n as f64 / d as f64)
}

/// Every group the run recorded, retakes included, in recording order.
pub fn all_groups(dir: &Path) -> Result<Vec<RecordedGroup>> {
    let events = dir.join("events.jsonl");
    ensure!(
        events.is_file(),
        "{} has no capture journal (events.jsonl); pixel-shift groups are only taken from the capture's own records, never inferred",
        dir.display()
    );
    let durable = receipts(dir)?;
    let mut groups: Vec<RecordedGroup> = Vec::new();
    let mut index: HashMap<(u64, String), usize> = HashMap::new();
    for e in jsonl(&events)? {
        if !matches!(
            e["event"].as_str(),
            Some("capture_buffered" | "capture_complete")
        ) {
            continue;
        }
        let Some(files) = e["data"]["response"]["files"].as_array() else {
            continue;
        };
        let target = e["data"]["target"].as_u64();
        // The exposure tier (plan X3): per file, else the event's; absent
        // means base, as every run before tiers.
        let event_tier = Tier::parse(&e["data"]["tier"]).unwrap_or_default();
        let shutter = e["data"]["exposure"]["shutter"].as_u64();
        for f in files {
            let tier = Tier::parse(&f["tier"]).unwrap_or_else(|| event_tier.clone());
            let (Some(name), Some(plane), Some(sha)) = (
                f["name"].as_str(),
                f["plane"].as_u64(),
                f["sha256"].as_str(),
            ) else {
                continue;
            };
            let archived = dir.join(format!("{name}.straw"));
            let path = if archived.is_file() {
                archived
            } else {
                dir.join(name)
            };
            let bound = BoundFile {
                name: name.into(),
                durable: durable.get(name).is_some_and(|h| h == sha) && path.is_file(),
                path,
                plane,
                group_id: f["group_id"].as_str().unwrap_or("").into(),
                member_index: f["member_index"].as_u64().unwrap_or(1),
                members: f["members"].as_u64().unwrap_or(1),
                sha256: sha.into(),
            };
            // Members of one exposure group share its id; a single-shot file
            // without one is a group of its own.
            let key = if bound.group_id.is_empty() && bound.members == 1 {
                bound.name.clone()
            } else {
                bound.group_id.clone()
            };
            let at = *index.entry((plane, key)).or_insert_with(|| {
                groups.push(RecordedGroup {
                    plane,
                    target,
                    group_id: bound.group_id.clone(),
                    files: Vec::new(),
                    complete: false,
                    tier: tier.clone(),
                    shutter,
                });
                groups.len() - 1
            });
            groups[at].files.push(bound);
        }
    }
    for g in &mut groups {
        g.files.sort_by_key(|f| f.member_index);
        let n = g.files.first().map_or(0, |f| f.members) as usize;
        g.complete = n > 0
            && g.files.len() == n
            && g.files.iter().enumerate().all(|(i, f)| {
                f.member_index == i as u64 + 1
                    && f.members == n as u64
                    && f.group_id == g.group_id
                    && f.durable
            });
    }
    Ok(groups)
}

/// Measured geometry and photometry of one four-member group.
#[derive(Clone, Debug)]
pub struct GroupCheck {
    pub offsets: [(isize, isize); 4],
    /// Structure factor of each member's fit (1 = scene dominates noise).
    pub precision: [f64; 4],
    pub residual: [[f64; 2]; 4],
    pub gains: [f64; 4],
    pub parities: bool,
}

pub fn views(frames: &[strehl_raw::Frame]) -> [MemberView<'_>; 4] {
    std::array::from_fn(|k| {
        let f = &frames[k];
        MemberView {
            data: &f.data,
            stride: f.stride,
            buffer_height: f.buffer_height,
            active: [f.active.x, f.active.y, f.active.width, f.active.height],
            black: f.levels.black,
            white: f.levels.white,
        }
    })
}

/// The group check's registration search radius and position step, and its
/// witness tile: one set for the CPU and the device.
const CHECK_SEARCH: isize = 2;
const CHECK_STEP: usize = 2;
const CHECK_TILE: usize = 64;

pub fn check_group(m: &[MemberView<'_>; 4]) -> GroupCheck {
    check_from_fits(group_fits(m))
}

/// Members 2-4 registered against member 1 on the CPU, with the gain term
/// when this process asks for it ([`group_check_gain`]).
fn group_fits(m: &[MemberView<'_>; 4]) -> [pixel_shift::Fit; 3] {
    group_fits_with(m, group_check_gain())
}

/// [`group_fits`] with the gain term on or off whatever the switch.
fn group_fits_with(m: &[MemberView<'_>; 4], gain_term: bool) -> [pixel_shift::Fit; 3] {
    // One reference integral for the three fits, which run side by side
    // (each fit is a pure function of its two members).
    let reference = pixel_shift::Reference::new(&m[0], CHECK_SEARCH).with_gain_term(gain_term);
    let fits: Vec<pixel_shift::Fit> = m[1..]
        .par_iter()
        .map(|member| reference.register(member, CHECK_STEP))
        .collect();
    fits.try_into().expect("three members")
}

/// [`GroupCheck`] of members 2-4's fits.
fn check_from_fits(fits: [pixel_shift::Fit; 3]) -> GroupCheck {
    let mut c = GroupCheck {
        offsets: [(0, 0); 4],
        precision: [1.0; 4],
        residual: [[0.0; 2]; 4],
        gains: [1.0; 4],
        parities: false,
    };
    for (k, fit) in (1..4).zip(fits) {
        c.offsets[k] = fit.offset;
        c.precision[k] = fit.structure;
        c.residual[k] = fit.residual;
        c.gains[k] = fit.gain;
    }
    c.parities = pixel_shift::covers_all_parities(&c.offsets);
    c
}

fn quantiles(v: &[f32]) -> Value {
    let mut s: Vec<f32> = v.iter().copied().filter(|x| x.is_finite()).collect();
    s.sort_by(f32::total_cmp);
    let q = |p: f64| s.get(((s.len().max(1) - 1) as f64 * p) as usize).copied();
    json!({"p50":q(0.5),"p90":q(0.9),"p99":q(0.99),"max":s.last(),"over_2":s.iter().filter(|x| **x > 2.0).count(),"tiles":s.len()})
}

pub fn run(args: &PixelShiftArgs) -> Result<()> {
    let mut groups = if args.all_groups {
        all_groups(&args.dir)?
    } else {
        recorded_groups(&args.dir)?
    };
    if let Some(n) = args.limit {
        groups.truncate(n);
    }
    let four: Vec<&RecordedGroup> = groups
        .iter()
        .filter(|g| g.files.len() == 4 || g.files.first().is_some_and(|f| f.members == 4))
        .collect();
    println!("run             : {}", args.dir.display());
    println!(
        "groups          : {} recorded planes, {} four-shot, {} complete",
        groups.len(),
        four.len(),
        four.iter().filter(|g| g.complete).count()
    );
    ensure!(!four.is_empty(), "no four-shot groups recorded in this run");
    let subject = crate::subject_use::resolve(&args.dir, args.subject.as_deref())?;
    let mut region = None;
    if let Some(s) = &subject {
        println!(
            "subject         : {} ({} ring(s)); a demoted group is retaken only when the subject's tiles fail",
            s.origin.as_str(),
            s.rings.len()
        );
    }
    let residual = ResidualMode::from_env()?;
    let offsets_mode = OffsetsMode::from_env()?;
    if group_check_gain_setting()? {
        println!("group check     : members fitted with a gain term ({GROUP_CHECK_GAIN_ENV}=on)");
    }
    // Pass 1: geometry, gains and photon-transfer bins under the injected model.
    let mut reports = Vec::new();
    let mut ptc = Vec::new();
    let mut model = None;
    let mut checked = Vec::new();
    for g in &four {
        if !g.complete {
            reports.push(json!({"plane":g.plane,"group_id":g.group_id,"verdict":"incomplete",
                "members":g.files.iter().map(|f| json!({"name":f.name,"durable":f.durable,"member_index":f.member_index})).collect::<Vec<_>>()}));
            continue;
        }
        let frames: Vec<strehl_raw::Frame> = g
            .files
            .par_iter()
            .map(|f| strehl_raw::decode(&f.path).with_context(|| f.path.display().to_string()))
            .collect::<Result<_>>()?;
        let noise = model.get_or_insert_with(|| {
            strehl_core::profile::noise_model_for(
                &frames[0].camera,
                frames[0].iso,
                strehl_core::noise::Levels {
                    black: frames[0].levels.black,
                    white: frames[0].levels.white,
                },
            )
        });
        // The stack's own measurement and gate, under the injected model.
        let (gm, w) = measure_with_witness([&frames[0], &frames[1], &frames[2], &frames[3]], noise);
        // P4 step 2: a group the witness could not place, measured from its
        // own windows as the stack would (`STREHL_PIXEL_SHIFT_OFFSETS`).
        if offsets_mode.remeasures(&gm, residual) {
            let (m2, rec) = measure_windows(
                [&frames[0], &frames[1], &frames[2], &frames[3]],
                noise,
                residual,
                &gm,
            );
            let m2 = m2.map(|m| {
                if offsets_mode == OffsetsMode::WindowsFirst {
                    offsets::pairs_from_windows(&m)
                } else {
                    m
                }
            });
            let m = m2.as_ref().unwrap_or(&gm);
            let gate = judge(m, residual);
            let c = &m.check;
            println!(
                "plane {:>4}      : windows {} | offsets {:?} residual {:?} | gate: {}",
                g.plane,
                offsets::windows_note(&rec),
                &c.offsets[1..],
                &c.residual[1..],
                gate.as_deref().unwrap_or("pass")
            );
            reports.push(json!({"plane":g.plane,"group_id":g.group_id,
                "verdict":gate.as_deref().unwrap_or("pass"),
                "gate":{"reason":gate,"witness_reason":rec.witness_reason},
                "measured_by": if rec.used { "windows" } else { "witness" },
                "windows":{"used":rec.used,"level_dn":rec.placement.level_dn,
                    "windows":rec.placement.windows,
                    "members":rec.placement.members.iter().map(|p| json!({
                        "position":p.position,"spread":p.spread,"gain":p.gain,"accepted":p.accepted
                    })).collect::<Vec<_>>()},
                "offsets":c.offsets,"structure":&c.precision[1..],"residual_px":c.residual,"gains":c.gains,
                "witness_pair_shift_px":m.witness.as_ref().map(|w| w.pair_shift),
                "local_px":m.witness.as_ref().map(|w| w.local_px)}));
            continue;
        }
        let gate = judge(&gm, residual);
        let mut gate_json = json!({"reason":gate,"retake":retake_helps(&gm, residual),
            "local_px":gm.witness.as_ref().map(|s| s.local_px),"local_tolerance_px":LOCAL_TOLERANCE_PX,
            "residual_mode":format!("{residual:?}")});
        if let Some(s) = &subject {
            let r = region
                .get_or_insert_with(|| s.region([frames[0].active.width, frames[0].active.height]));
            let sub = crate::subject_use::check_subject(
                [&frames[0], &frames[1], &frames[2], &frames[3]],
                noise,
                r,
                s.scale_at(g.target.map(|t| t as f64)),
                &gm,
                w.as_ref(),
                residual,
            );
            let weighted = crate::subject_use::weigh(gate.is_some(), &sub);
            gate_json["retake_without_subject"] = gate_json["retake"].clone();
            gate_json["retake"] = json!(weighted.retake);
            gate_json["backdrop_only"] = json!(weighted.backdrop_only);
            gate_json["subject"] = crate::subject_use::check_json(&sub, &gm);
        }
        // As the capture checker decides (follow): a slip the render's
        // measured assembly rebuilds is not retaken.
        if gate.is_some()
            && g.tier == Tier::Base
            && crate::measured_assembly::mode().rebuilds_refused()
            && assembly_rebuilds(&gm, residual)
        {
            gate_json["rebuilt"] = json!(true);
            gate_json["retake"] = json!(false);
        }
        let c = gm.check.clone();
        let Some(w) = w.filter(|_| c.parities) else {
            println!(
                "plane {:>4}      : offsets {:?} structure {:.3} {:.3} {:.3} | demote: offsets do not cover the four CFA parities | gate: {}{}",
                g.plane,
                &c.offsets[1..],
                c.precision[1],
                c.precision[2],
                c.precision[3],
                gate.as_deref().unwrap_or("pass"),
                subject_note(&gate_json)
            );
            reports.push(json!({"plane":g.plane,"group_id":g.group_id,
                "verdict":"demote: offsets do not cover the four CFA parities","gate":gate_json,
                "offsets":c.offsets,"structure":&c.precision[1..],"residual_px":c.residual,"gains":c.gains}));
            continue;
        };
        // Pool photon transfer only from groups whose witness agrees with
        // itself everywhere (scale-free, so the uncalibrated model cancels);
        // a moved or mismatched member would inflate the fitted noise.
        let t = quantiles(&w.tile_z2);
        if t["p99"]
            .as_f64()
            .zip(t["p50"].as_f64())
            .is_some_and(|(a, b)| a / b < TILE_RATIO_TOLERANCE)
        {
            ptc.extend(w.ptc.iter().copied());
        }
        checked.push((g, c, w.mean_z2, gate_json, w.tile_local_px));
    }
    let fit = pixel_shift::fit_photon_transfer(&ptc);
    let provenance = model.as_ref().map(|m| format!("{:?}", m.provenance));
    println!(
        "noise           : injected {} ; witness photon transfer {}",
        provenance.as_deref().unwrap_or("none"),
        fit.map_or("not fitted".into(), |(g, r)| format!(
            "gain {g:.4} DN/e-, read noise {r:.3} DN (MEASURED from this run's green witness; self-fitted, so z below tests registration, not the model)"
        ))
    );
    // Pass 2: witness tile maps under the fitted model.
    for (g, c, injected_z2, gate, local) in checked {
        let frames: Vec<strehl_raw::Frame> = g
            .files
            .par_iter()
            .map(|f| strehl_raw::decode(&f.path).with_context(|| f.path.display().to_string()))
            .collect::<Result<_>>()?;
        let m = views(&frames);
        let (gain, read) = fit.unwrap_or((1.0, 4.0));
        let model = |s: f32| (read * read) as f32 + gain as f32 * s.max(0.0);
        let w = pixel_shift::witness(&m, &c.offsets, &c.gains, model, 64);
        let max_residual = w
            .pair_shift
            .iter()
            .map(|d| d[0].hypot(d[1]))
            .fold(0.0, f64::max);
        let tiles = quantiles(&w.tile_z2);
        let verdict = if !c.parities {
            "demote: offsets do not cover the four CFA parities"
        } else if !(max_residual < PAIR_SHIFT_TOLERANCE_PX) {
            "demote: witness pairs misregistered beyond tolerance"
        } else if tiles["p99"]
            .as_f64()
            .zip(tiles["p50"].as_f64())
            .is_none_or(|(a, b)| !(a / b < TILE_RATIO_TOLERANCE))
        {
            "demote: witness tiles disagree locally"
        } else {
            "pass"
        };
        println!(
            "plane {:>4}      : offsets {:?} witness shift max {:.3} px gains {:.4} {:.4} {:.4} | z2 mean {:.2} tiles p50 {:.2} p99 {:.2} | {} | local p99 {:.3} px | gate: {}{}",
            g.plane,
            &c.offsets[1..],
            max_residual,
            c.gains[1],
            c.gains[2],
            c.gains[3],
            w.mean_z2,
            tiles["p50"].as_f64().unwrap_or(f64::NAN),
            tiles["p99"].as_f64().unwrap_or(f64::NAN),
            verdict,
            gate["local_px"].as_f64().unwrap_or(f64::NAN),
            gate["reason"].as_str().unwrap_or("pass"),
            subject_note(&gate)
        );
        reports.push(json!({"plane":g.plane,"group_id":g.group_id,"verdict":verdict,"gate":gate,
            "tile_local_px":quantiles(&local),"tile_local_map":local,
            "offsets":c.offsets,"structure":&c.precision[1..],"residual_px":c.residual,"gains":c.gains,
            "witness_pair_shift_px":w.pair_shift,"witness_pair_shift_quadrants_px":w.pair_shift_quadrants,"witness_pairs":w.pair_members,"mean_z2_fitted":w.mean_z2,"mean_z2_injected":injected_z2,"tile_z2":tiles,
            "tile":w.tile,"tile_grid":w.tiles,"tile_map":w.tile_z2}));
    }
    if let Some(path) = &args.json {
        let mut doc = json!({"run":args.dir,"injected_noise":provenance,
            "witness_ptc":fit.map(|(g,r)| json!({"gain_dn_per_e":g,"read_noise_dn":r})),
            "ptc_bins":ptc,"groups":reports});
        if let Some(s) = &subject {
            doc["subject"] = json!(s.origin.as_str());
        }
        std::fs::write(path, serde_json::to_string_pretty(&doc)? + "\n")?;
        println!("report          : {}", path.display());
    }
    Ok(())
}

/// Largest whole-frame witness pair misregistration a group may have, in
/// photosites. Sixteen static A7CR groups (capture 2, 2026-11-14, 0.6 and
/// 1.6 s) measured 0.046-0.127: a systematic part of about 0.05 that repeats
/// in every group, group-to-group scatter of 0.02-0.05 (two to four times the
/// estimator's 0.012, so real member motion) and a reproducible rotation of
/// about 1e-5 rad. 0.2 passes every static group; provisional until a group
/// disturbed on purpose shows where real failures sit.
pub const PAIR_SHIFT_TOLERANCE_PX: f64 = 0.2;
/// `STREHL_PIXEL_SHIFT_RESIDUAL`: `compensate` (the default) corrects each
/// member's measured sub-photosite displacement at the assembly
/// (`pixel_shift::compensate_rows`) and gates on the witness misregistration
/// that compensation leaves; `negate` applies it reversed (the placebo,
/// gated the same way); `off` assembles at the integer offsets and gates on
/// the raw witness, as before 2026-11-16.
///
/// MEASURED on the A7CR scarab four-shot run (2026-11-16, odd/even halves
/// with `STREHL_CARRY_RGB=on`): `off` demoted 13 groups at 0.20-0.29
/// photosite (and one for local motion); `compensate` assembles all but the
/// local-motion one, for 1.43x the fine-detail signal-to-noise (17.3 / 18.2
/// / 17.4 against 12.1 / 12.9 / 11.9). Assembling them uncompensated
/// (`remosaic-ungated`) reads the same, so at this N_eff (~12) a 0.1-0.3
/// photosite residual costs nothing measurable; doubling it (`negate`) costs
/// 10 %. The compensation keeps the gate meaningful where the lens is
/// sharper. It costs about 9 % of fold time.
pub const RESIDUAL_ENV: &str = "STREHL_PIXEL_SHIFT_RESIDUAL";

/// How the assembly treats the members' measured residual displacement.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub enum ResidualMode {
    Off,
    #[default]
    Compensate,
    Negate,
}

impl ResidualMode {
    pub fn from_env() -> Result<Self> {
        match std::env::var(RESIDUAL_ENV).ok().as_deref().map(str::trim) {
            None | Some("") | Some("compensate") => Ok(Self::Compensate),
            Some("off") => Ok(Self::Off),
            Some("negate") => Ok(Self::Negate),
            Some(other) => {
                anyhow::bail!("{RESIDUAL_ENV}: expected off, compensate or negate, got {other:?}")
            }
        }
    }

    /// The sign the gather applies the residuals with, if at all.
    pub fn sign(self) -> Option<f32> {
        match self {
            Self::Off => None,
            Self::Compensate => Some(1.0),
            Self::Negate => Some(-1.0),
        }
    }
}

/// Largest witness tile p99/median `z^2` the check judged until 2026-11-23.
/// Static groups measured 1.09-1.37; a member from a neighbouring focal
/// plane measured 4.20. No longer judged: it measures how statistically
/// clear a mismatch is, which grows with light (MEASURED on the close tile:
/// the same offset failed at 0.26 px at 1 s and 0.59 px at 1/4 s).
/// Reported only.
pub const TILE_RATIO_TOLERANCE: f64 = 2.5;

/// The lens's blur width on the A7CR rig, photosites: the full width at half
/// maximum of the diffraction core, `1.03 / cutoff`, at the green cutoff the
/// restoration fits (0.588 cycles/px on the close tile, 0.616 on the scarab;
/// N_eff 11 to 13). Other blur only widens it.
pub const BLUR_WIDTH_PX: f64 = 1.7;

/// Fraction of [`BLUR_WIDTH_PX`] by which the shots may disagree in places
/// once each pair's whole-group shift is taken out
/// ([`WitnessSummary::local_px`]): 0.51 px.
///
/// MEASURED on the close tile (2026-11-23, every group of the 1/4 s and the
/// stopped 1 s capture): groups with no fault read 0.20 px at p99 at small
/// offsets at either exposure, rising to about 0.3 px at 0.4-0.7 px offsets
/// and 0.5-0.6 px at 0.8-1.0 px (first-order removal of the pair's shift).
/// Planted on real groups: a 768 px patch of one shot moved 1 px reads
/// 1.01-1.19 px, moved 2 px 2.14-2.37 px; one shot from the next focal
/// plane 1.10-1.68 px. ARGUED: whole-frame misregistration of 0.1-0.3 px
/// cost nothing measurable on the scarab and 0.2-0.6 px cost 10 % of the
/// fine detail (see [`RESIDUAL_ENV`]), so harm begins near a third of the
/// blur width; the limit sits there, above the fault-free population and
/// half of the smallest planted fault.
pub const LOCAL_FRACTION: f64 = 0.3;

/// [`LOCAL_FRACTION`] of the blur width, photosites.
pub const LOCAL_TOLERANCE_PX: f64 = LOCAL_FRACTION * BLUR_WIDTH_PX;

/// How a [`StackGroups`] stack treats its four-shot groups.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum GroupMode {
    /// Assemble groups that pass every check; fold the rest as member 1.
    Remosaic,
    /// Comparison arm: assemble every group whose offsets are measured and
    /// cover the four CFA parities, ignoring the witness tolerances.
    Ungated,
    /// Comparison arm: fold every group as its member 1 (the same frames,
    /// demosaiced), so a pixel-shift arm can be compared on identical inputs.
    Member1,
}

/// `STREHL_PIXEL_SHIFT`: `off` (default; every RAW is an ordinary frame) or
/// `remosaic` (plan stage E: one frame per focal plane, measured channels at
/// the gather, the rest of the merge unchanged).
pub const PIXEL_SHIFT_ENV: &str = "STREHL_PIXEL_SHIFT";

/// Whether this render assembles four-shot groups from measured channels
/// (`STREHL_PIXEL_SHIFT=remosaic` or `remosaic-ungated`): the stacks on which
/// colour carry and optical restoration are on by default.
/// Windows-first in force for this render (lane gate-windows): the mode
/// ([`OffsetsMode::WindowsFirst`], the default) on a render that assembles
/// four-shot groups. Everything windows-first adds outside the gate (the
/// member-1 plan, the kept refinement, the preview's band measurement) asks
/// this, so a single-shot render is as before whatever the switch.
pub fn windows_first_in_force() -> Result<bool> {
    Ok(assembly_requested() && OffsetsMode::from_env()? == OffsetsMode::WindowsFirst)
}

pub fn assembly_requested() -> bool {
    matches!(
        std::env::var(PIXEL_SHIFT_ENV)
            .ok()
            .as_deref()
            .map(str::trim),
        Some("remosaic") | Some("remosaic-ungated")
    )
}

/// Q42: a folder the capture journal names a four-shot capture, stacked
/// without `STREHL_PIXEL_SHIFT`, folds every RAW as an ordinary frame (784
/// frames for a 196-plane stack) and says nothing; the desktop sets the
/// switch, a bare `strehl stack` does not. The line to print, if so.
pub fn unassembled_four_shot_note(dir: &Path) -> Option<String> {
    let switch = std::env::var(PIXEL_SHIFT_ENV).ok();
    if switch.as_deref().is_some_and(|v| !v.trim().is_empty()) {
        return None;
    }
    let manifest: serde_json::Value = std::fs::read(dir.join("manifest.json"))
        .ok()
        .and_then(|b| serde_json::from_slice(&b).ok())?;
    four_shot_note(&manifest)
}

fn four_shot_note(manifest: &serde_json::Value) -> Option<String> {
    let shots = manifest["camera"]["pixel_shift_shots"]
        .as_u64()
        .or_else(|| manifest["pixel_shift_shots"].as_u64())?;
    (shots == 4).then(|| {
        format!(
            "pixel shift     : NOT ASSEMBLED -- this folder is a four-shot capture ({} planes); every RAW is folded as an ordinary frame. Set {PIXEL_SHIFT_ENV}=remosaic to assemble its groups (the desktop does)",
            manifest["planned_planes"]
                .as_u64()
                .map_or_else(|| "its".to_owned(), |n| n.to_string())
        )
    })
}

/// `STREHL_GROUP_JOURNAL`: `on` (the default) keeps every group measurement
/// in a journal beside the warp maps (`cache_root()/groups/`), shared by
/// renders and `strehl follow`, so a group is measured once, ever; `off`
/// neither reads nor writes it. A record is used only for the same code
/// version ([`GROUP_CHECK_VERSION`]), the same four files (each archive's
/// declared SHA-256, which its full decode verifies) and the same noise
/// model; its numbers are stored as exact bits, so a journaled measurement
/// is the measurement. On the A7CR scarab four-shot run a measurement is
/// 0.1-0.2 s of the whole machine per group (37 s for 196 groups).
pub const GROUP_JOURNAL_ENV: &str = "STREHL_GROUP_JOURNAL";

fn journal_enabled() -> Result<bool> {
    match std::env::var(GROUP_JOURNAL_ENV) {
        Err(std::env::VarError::NotPresent) => Ok(true),
        Err(e) => Err(e).context(GROUP_JOURNAL_ENV),
        Ok(v) => match v.trim() {
            "" | "on" | "1" => Ok(true),
            "off" | "0" => Ok(false),
            other => anyhow::bail!("{GROUP_JOURNAL_ENV}={other:?} is not on or off"),
        },
    }
}

/// A journal record's key: each member's archive SHA-256 and the noise
/// model's identity.
type JournalKey = ([String; 4], String);

/// The version of N11's member fields kept in the journal: raise it with
/// any change to what [`crate::measured_assembly::measure_fields`] returns.
pub const FIELDS_VERSION: u32 = 1;

/// One member's N11 field as a journal value (exact bits), or null.
fn field_json(f: &Option<crate::measured_assembly::Field>) -> Value {
    match f {
        None => Value::Null,
        Some(f) => json!({
            "centre": f.centre.map(bits),
            "a": f.a.map(|r| r.map(bits)),
            "offset": f.offset.map(bits),
        }),
    }
}

fn field_from_json(v: &Value) -> Option<Option<crate::measured_assembly::Field>> {
    if v.is_null() {
        return Some(None);
    }
    let pair = |v: &Value| -> Option<[f64; 2]> {
        let a = v.as_array()?;
        (a.len() == 2).then_some(())?;
        Some([unbits(&a[0])?, unbits(&a[1])?])
    };
    let a = v["a"].as_array()?;
    (a.len() == 2).then_some(())?;
    Some(Some(crate::measured_assembly::Field {
        centre: pair(&v["centre"])?,
        a: [pair(&a[0])?, pair(&a[1])?],
        offset: pair(&v["offset"])?,
        rows: None,
    }))
}

/// The group-measurement journal of one capture folder.
pub struct GroupJournal {
    path: PathBuf,
    records: std::sync::Mutex<HashMap<JournalKey, GroupMeasurement>>,
    /// N11's member fields of a four-shot group (`FIELDS_VERSION`), beside
    /// the measurements: the same key, so the same files and noise model,
    /// and so the same fits they were measured from.
    fields_path: PathBuf,
    fields: std::sync::Mutex<HashMap<JournalKey, Vec<Option<crate::measured_assembly::Field>>>>,
    /// Lane gate-windows: under `STREHL_PIXEL_SHIFT_OFFSETS=windows-first`,
    /// what each group's windows measured (`offsets::WindowRemeasure`),
    /// beside the measurements: the same key, with the estimator's settings
    /// and the residual mode. A later render of the capture reads them
    /// instead of measuring the windows and the witness at their offsets
    /// again.
    windows_path: PathBuf,
    windows: std::sync::Mutex<HashMap<(JournalKey, String), offsets::WindowRemeasure>>,
    /// Records written, and records used, this process.
    written: std::sync::atomic::AtomicUsize,
    used: std::sync::atomic::AtomicUsize,
    /// The group check version its records are read and written at
    /// ([`group_check_version`]: with the gain term, a version of its own).
    version: u32,
}

/// A stable identity of the injected noise model (SHA-256 of its `Debug`,
/// which prints every float round-trip exactly), with the hot-site map in
/// force and the program that applies it. `None`: nothing may be kept.
fn noise_identity(noise: &strehl_core::noise::NoiseModel) -> Option<String> {
    use sha2::Digest;
    let map = crate::hot_sites::kept_key_suffix()?;
    Some(hex(&sha2::Sha256::digest(
        format!("{noise:?}{map}").as_bytes(),
    )))
}

/// The injected model's `Debug`, and the identity of the hot-site map the
/// samples are repaired with when one is in force (`STREHL_HOT_SITES`):
/// a measurement of repaired samples is never read for unrepaired ones.
fn model_key(noise: &strehl_core::noise::NoiseModel) -> String {
    format!("{noise:?}{}", crate::hot_sites::key_suffix())
}

/// `key` for what is measured from a group after [`StackGroups::repair_hits`]
/// (`STREHL_SITE_HITS`): unchanged with the switch off. The group check and
/// the windows read the members before that repair, and keep the plain key.
/// `None`: what is measured may not be kept.
fn repaired_key(mut key: JournalKey) -> Option<JournalKey> {
    key.1 += &crate::site_hits::key_suffix()?;
    Some(key)
}

fn hex(bytes: &[u8]) -> String {
    bytes.iter().map(|b| format!("{b:02x}")).collect()
}

fn bits(v: f64) -> String {
    format!("{:016x}", v.to_bits())
}

fn unbits(v: &Value) -> Option<f64> {
    u64::from_str_radix(v.as_str()?, 16)
        .ok()
        .map(f64::from_bits)
}

/// A measurement as a journal value: every float as its exact bits.
fn measurement_json(m: &GroupMeasurement) -> Value {
    let c = &m.check;
    json!({
        "offsets": c.offsets.map(|(x, y)| [x as i64, y as i64]),
        "precision": c.precision.map(bits),
        "residual": c.residual.map(|r| r.map(bits)),
        "gains": c.gains.map(bits),
        "parities": c.parities,
        "witness": m.witness.as_ref().map(|w| json!({
            "pair_shift": w.pair_shift.map(|p| p.map(bits)),
            "pair_members": w.pair_members,
            "tile_ratio": bits(w.tile_ratio),
            "local_px": bits(w.local_px),
            "local_tiles": w.local_tiles,
            "inside": w.inside.map(|i| json!({
                "pair_shift": i.pair_shift.map(|p| p.map(bits)),
                "local_px": bits(i.local_px),
            })),
        })),
        "margins": m.margins,
        "levels_agree": m.levels_agree,
    })
}

fn measurement_from_json(v: &Value) -> Option<GroupMeasurement> {
    let arr4 = |v: &Value| -> Option<[f64; 4]> {
        let a = v.as_array()?;
        (a.len() == 4).then_some(())?;
        Some([
            unbits(&a[0])?,
            unbits(&a[1])?,
            unbits(&a[2])?,
            unbits(&a[3])?,
        ])
    };
    let pair = |v: &Value| -> Option<[f64; 2]> {
        let a = v.as_array()?;
        (a.len() == 2).then_some(())?;
        Some([unbits(&a[0])?, unbits(&a[1])?])
    };
    let offsets: Vec<(isize, isize)> = v["offsets"]
        .as_array()?
        .iter()
        .map(|o| Some((o[0].as_i64()? as isize, o[1].as_i64()? as isize)))
        .collect::<Option<_>>()?;
    let residual: Vec<[f64; 2]> = v["residual"]
        .as_array()?
        .iter()
        .map(pair)
        .collect::<Option<_>>()?;
    let witness = match &v["witness"] {
        Value::Null => None,
        w => {
            let shift: Vec<[f64; 2]> = w["pair_shift"]
                .as_array()?
                .iter()
                .map(pair)
                .collect::<Option<_>>()?;
            let members: Vec<[usize; 2]> = w["pair_members"]
                .as_array()?
                .iter()
                .map(|p| Some([p[0].as_u64()? as usize, p[1].as_u64()? as usize]))
                .collect::<Option<_>>()?;
            Some(WitnessSummary {
                pair_shift: shift.try_into().ok()?,
                pair_members: members.try_into().ok()?,
                tile_ratio: unbits(&w["tile_ratio"])?,
                local_px: unbits(&w["local_px"])?,
                local_tiles: w["local_tiles"].as_u64()? as usize,
                // A record of a build before it has none, and keeps its words.
                inside: match &w["inside"] {
                    Value::Null => None,
                    i => Some(Inside {
                        pair_shift: [pair(&i["pair_shift"][0])?, pair(&i["pair_shift"][1])?],
                        local_px: unbits(&i["local_px"])?,
                    }),
                },
            })
        }
    };
    let margins: Vec<usize> = v["margins"]
        .as_array()?
        .iter()
        .map(|m| m.as_u64().map(|m| m as usize))
        .collect::<Option<_>>()?;
    Some(GroupMeasurement {
        check: GroupCheck {
            offsets: offsets.try_into().ok()?,
            precision: arr4(&v["precision"])?,
            residual: residual.try_into().ok()?,
            gains: arr4(&v["gains"])?,
            parities: v["parities"].as_bool()?,
        },
        witness,
        margins: margins.try_into().ok()?,
        levels_agree: v["levels_agree"].as_bool()?,
    })
}

/// The journal's windows records in `path` of this code's versions (group
/// check `version`, [`group_check_version`]; a torn or foreign line is
/// skipped), by key and identity.
fn load_windows(
    path: &Path,
    version: u32,
) -> HashMap<(JournalKey, String), offsets::WindowRemeasure> {
    let mut windows = HashMap::new();
    if let Ok(text) = std::fs::read_to_string(path) {
        for line in text.lines() {
            let Ok(r) = serde_json::from_str::<Value>(line) else {
                continue;
            };
            if r["v"].as_u64() != Some(u64::from(version))
                || r["wv"].as_u64() != Some(u64::from(WINDOWS_JOURNAL_VERSION))
            {
                continue;
            }
            let (Some(shas), Some(noise), Some(id), Some(w)) = (
                r["sha256"].as_array().and_then(|a| {
                    a.iter()
                        .map(|s| s.as_str().map(str::to_string))
                        .collect::<Option<Vec<String>>>()?
                        .try_into()
                        .ok()
                }),
                r["noise"].as_str(),
                r["id"].as_str(),
                offsets::remeasure_from_json(&r["w"]),
            ) else {
                continue;
            };
            windows.insert(((shas, noise.to_string()), id.to_string()), w);
        }
    }
    windows
}

impl GroupJournal {
    /// The journal of the capture folder `dir`, with its readable records
    /// of this code version (a torn or foreign line is skipped), or `None`
    /// under `STREHL_GROUP_JOURNAL=off`.
    pub fn open(dir: &Path) -> Result<Option<Self>> {
        group_check_gain_setting()?;
        Self::open_at(dir, group_check_version())
    }

    /// [`Self::open`] at the group check version `version`.
    fn open_at(dir: &Path, version: u32) -> Result<Option<Self>> {
        if !journal_enabled()? {
            return Ok(None);
        }
        use sha2::Digest;
        let canonical = std::fs::canonicalize(dir).unwrap_or_else(|_| dir.to_path_buf());
        let digest = sha2::Sha256::digest(canonical.to_string_lossy().as_bytes());
        let leaf = dir
            .file_name()
            .map(|n| n.to_string_lossy().into_owned())
            .unwrap_or_else(|| "stack".into());
        let path = crate::align_cmd::cache_root()
            .join("groups")
            .join(format!("{leaf}-{}.jsonl", &hex(&digest)[..16]));
        Ok(Some(Self::at_path(path, version)))
    }

    /// The journal whose measurements are kept in `path` (fields and windows
    /// beside it), with its records of group check `version`.
    fn at_path(path: PathBuf, version: u32) -> Self {
        let mut records = HashMap::new();
        if let Ok(text) = std::fs::read_to_string(&path) {
            for line in text.lines() {
                let Ok(r) = serde_json::from_str::<Value>(line) else {
                    continue;
                };
                if r["v"].as_u64() != Some(u64::from(version)) {
                    continue;
                }
                let (Some(shas), Some(noise), Some(m)) = (
                    r["sha256"].as_array().and_then(|a| {
                        a.iter()
                            .map(|s| s.as_str().map(str::to_string))
                            .collect::<Option<Vec<String>>>()?
                            .try_into()
                            .ok()
                    }),
                    r["noise"].as_str(),
                    measurement_from_json(&r["m"]),
                ) else {
                    continue;
                };
                records.insert((shas, noise.to_string()), m);
            }
        }
        let fields_path = path.with_extension("fields.jsonl");
        let mut fields = HashMap::new();
        if let Ok(text) = std::fs::read_to_string(&fields_path) {
            for line in text.lines() {
                let Ok(r) = serde_json::from_str::<Value>(line) else {
                    continue;
                };
                if r["v"].as_u64() != Some(u64::from(version))
                    || r["fv"].as_u64() != Some(u64::from(FIELDS_VERSION))
                {
                    continue;
                }
                let (Some(shas), Some(noise), Some(f)) = (
                    r["sha256"].as_array().and_then(|a| {
                        a.iter()
                            .map(|s| s.as_str().map(str::to_string))
                            .collect::<Option<Vec<String>>>()?
                            .try_into()
                            .ok()
                    }),
                    r["noise"].as_str(),
                    r["fields"]
                        .as_array()
                        .and_then(|a| a.iter().map(field_from_json).collect::<Option<Vec<_>>>()),
                ) else {
                    continue;
                };
                fields.insert((shas, noise.to_string()), f);
            }
        }
        let windows_path = path.with_extension("windows.jsonl");
        let windows = load_windows(&windows_path, version);
        Self {
            path,
            records: std::sync::Mutex::new(records),
            fields_path,
            fields: std::sync::Mutex::new(fields),
            windows_path,
            windows: std::sync::Mutex::new(windows),
            written: Default::default(),
            used: Default::default(),
            version,
        }
    }

    /// The four members' archive SHA-256, if every one is an archive.
    fn key(members: [&Path; 4], noise: &strehl_core::noise::NoiseModel) -> Option<JournalKey> {
        let shas: Vec<String> = members
            .iter()
            .map(|p| strehl_raw::archive_sha256(p))
            .collect::<Option<_>>()?;
        Some((shas.try_into().ok()?, noise_identity(noise)?))
    }

    fn get(&self, key: &JournalKey) -> Option<GroupMeasurement> {
        let m = self.records.lock().unwrap().get(key).cloned();
        if m.is_some() {
            self.used.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
        }
        m
    }

    /// Append one record (one line, flushed); a failure to write costs only
    /// the next render a measurement, so it is reported, not fatal.
    pub fn append(&self, key: JournalKey, plane: usize, m: &GroupMeasurement) {
        use std::io::Write;
        let line = json!({
            "v": self.version,
            "sha256": key.0,
            "noise": key.1,
            "plane": plane,
            "m": measurement_json(m),
        })
        .to_string();
        let mut records = self.records.lock().unwrap();
        let written = self
            .path
            .parent()
            .map_or(Ok(()), std::fs::create_dir_all)
            .and_then(|()| {
                let mut f = std::fs::OpenOptions::new()
                    .create(true)
                    .append(true)
                    .open(&self.path)?;
                writeln!(f, "{line}")?;
                f.flush()
            });
        match written {
            Ok(()) => {
                self.written
                    .fetch_add(1, std::sync::atomic::Ordering::Relaxed);
                records.insert(key, m.clone());
            }
            Err(e) => eprintln!(
                "pixel shift     : could not journal a group measurement in {}: {e}",
                self.path.display()
            ),
        }
    }

    /// N11's member fields of the group `key`, if kept.
    fn get_fields(&self, key: &JournalKey) -> Option<Vec<Option<crate::measured_assembly::Field>>> {
        self.fields.lock().unwrap().get(key).cloned()
    }

    /// Keep N11's member fields of the group `key` (one line, flushed); a
    /// failure costs only the next render a measurement.
    fn append_fields(
        &self,
        key: JournalKey,
        plane: usize,
        fields: &[Option<crate::measured_assembly::Field>],
    ) {
        use std::io::Write;
        let line = json!({
            "v": self.version,
            "fv": FIELDS_VERSION,
            "sha256": key.0,
            "noise": key.1,
            "plane": plane,
            "fields": fields.iter().map(field_json).collect::<Vec<_>>(),
        })
        .to_string();
        let mut map = self.fields.lock().unwrap();
        let written = self
            .fields_path
            .parent()
            .map_or(Ok(()), std::fs::create_dir_all)
            .and_then(|()| {
                let mut f = std::fs::OpenOptions::new()
                    .create(true)
                    .append(true)
                    .open(&self.fields_path)?;
                writeln!(f, "{line}")?;
                f.flush()
            });
        match written {
            Ok(()) => {
                map.insert(key, fields.to_vec());
            }
            Err(e) => eprintln!(
                "pixel shift     : could not journal a group's fields in {}: {e}",
                self.fields_path.display()
            ),
        }
    }

    /// Lane gate-windows: what the windows measured for the group `key`
    /// under the estimator settings and residual mode `id`, if kept.
    fn get_windows(&self, key: &JournalKey, id: &str) -> Option<offsets::WindowRemeasure> {
        let w = self
            .windows
            .lock()
            .unwrap()
            .get(&(key.clone(), id.to_string()))
            .cloned();
        if w.is_some() {
            self.used.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
        }
        w
    }

    /// Keep what the windows measured for the group `key` (one line,
    /// flushed); a failure costs only the next render a measurement.
    fn append_windows(
        &self,
        key: JournalKey,
        id: &str,
        plane: usize,
        w: &offsets::WindowRemeasure,
    ) {
        use std::io::Write;
        let line = json!({
            "v": self.version,
            "wv": WINDOWS_JOURNAL_VERSION,
            "sha256": key.0,
            "noise": key.1,
            "id": id,
            "plane": plane,
            "w": offsets::remeasure_json(w),
        })
        .to_string();
        let mut map = self.windows.lock().unwrap();
        let written = self
            .windows_path
            .parent()
            .map_or(Ok(()), std::fs::create_dir_all)
            .and_then(|()| {
                let mut f = std::fs::OpenOptions::new()
                    .create(true)
                    .append(true)
                    .open(&self.windows_path)?;
                writeln!(f, "{line}")?;
                f.flush()
            });
        match written {
            Ok(()) => {
                self.written
                    .fetch_add(1, std::sync::atomic::Ordering::Relaxed);
                map.insert((key, id.to_string()), w.clone());
            }
            Err(e) => eprintln!(
                "pixel shift     : could not journal a group's windows in {}: {e}",
                self.windows_path.display()
            ),
        }
    }

    /// Records used and written by this process so far.
    pub fn counts(&self) -> (usize, usize) {
        (
            self.used.load(std::sync::atomic::Ordering::Relaxed),
            self.written.load(std::sync::atomic::Ordering::Relaxed),
        )
    }
}

/// Measure a group, or take its measurement from `journal`, and journal a
/// fresh one: what `strehl follow` shares with the render. The whole
/// witness comes back only when the group was measured here.
pub fn measure_journaled(
    journal: Option<&GroupJournal>,
    paths: [&Path; 4],
    frames: [&strehl_raw::Frame; 4],
    noise: &strehl_core::noise::NoiseModel,
    plane: usize,
) -> (GroupMeasurement, Option<pixel_shift::Witness>) {
    let key = journal.and_then(|_| GroupJournal::key(paths, noise));
    if let (Some(j), Some(k)) = (journal, key.as_ref())
        && let Some(m) = j.get(k)
    {
        return (m, None);
    }
    let (m, witness) = measure_with_witness(frames, noise);
    if let (Some(j), Some(k)) = (journal, key) {
        j.append(k, plane, &m);
    }
    (m, witness)
}

/// [`measure`] of one group through this process's measurements and then
/// `journal`, journaling a fresh one: for a highlight companion
/// (`highlight_fusion`), measured as the stack measures its own groups.
pub(crate) fn measure_cached(
    journal: Option<&GroupJournal>,
    paths: [&Path; 4],
    frames: [&strehl_raw::Frame; 4],
    noise: &strehl_core::noise::NoiseModel,
    plane: usize,
) -> std::sync::Arc<GroupMeasurement> {
    let key = MeasurementKey {
        members: paths.map(Path::to_path_buf),
        noise: model_key(noise),
    };
    if let Some(m) = measured_groups().lock().unwrap().get(&key).cloned() {
        return m;
    }
    let journal_key = journal.and_then(|_| GroupJournal::key(paths, noise));
    let known = match (journal, journal_key.as_ref()) {
        (Some(j), Some(k)) => j.get(k),
        _ => None,
    };
    let m = match known {
        Some(m) => m,
        None => {
            let m = crate::merge_cmd::fold_trace::time(
                crate::merge_cmd::fold_trace::Step::GroupCheck,
                || measure(frames, noise),
            );
            if let (Some(j), Some(k)) = (journal, journal_key) {
                j.append(k, plane, &m);
            }
            m
        }
    };
    let m = std::sync::Arc::new(m);
    measured_groups()
        .lock()
        .unwrap()
        .insert(key, std::sync::Arc::clone(&m));
    m
}

/// The fewest usable groups a tier needs for [`StackGroups::stillness_line`].
pub const STILLNESS_MIN_GROUPS: usize = 8;

/// Members 1-4's placements (offset plus residual, photosites) of a group
/// whose four fits are usable: the parities covered, every member's
/// structure above 0.9 (as N11 asks of a field) and finite residuals.
fn member_placements(c: &GroupCheck) -> Option<[[f64; 2]; 4]> {
    let usable = c.parities
        && c.precision[1..].iter().all(|p| *p > 0.9)
        && c.residual.iter().flatten().all(|v| v.is_finite());
    usable.then(|| {
        std::array::from_fn(|k| {
            [
                c.offsets[k].0 as f64 + c.residual[k][0],
                c.offsets[k].1 as f64 + c.residual[k][1],
            ]
        })
    })
}

/// Every current-version record of a group journal, as member 1's SHA-256
/// to the group's usable member placements ([`member_placements`]): what
/// `strehl run-report --groups` reads.
pub(crate) fn journal_placements(path: &Path) -> Result<HashMap<String, [[f64; 2]; 4]>> {
    let text = std::fs::read_to_string(path).with_context(|| format!("{}", path.display()))?;
    let mut out = HashMap::new();
    for line in text.lines() {
        let Ok(v) = serde_json::from_str::<Value>(line) else {
            continue;
        };
        if v["v"].as_u64() != Some(u64::from(group_check_version())) {
            continue;
        }
        let (Some(sha), Some(m)) = (v["sha256"][0].as_str(), measurement_from_json(&v["m"])) else {
            continue;
        };
        if let Some(p) = member_placements(&m.check) {
            out.insert(sha.to_string(), p);
        }
    }
    Ok(out)
}

/// RMS across and down of members 2-4's placements about each member's mean
/// over the groups: the motion between a group's exposures, the actuator's
/// constant offsets removed. `None` under [`STILLNESS_MIN_GROUPS`] groups.
fn member_scatter(groups: &[[[f64; 2]; 4]]) -> Option<[f64; 2]> {
    if groups.len() < STILLNESS_MIN_GROUPS {
        return None;
    }
    let n = groups.len() as f64;
    let mut sum = [0.0f64; 2];
    for k in 1..4 {
        for a in 0..2 {
            let mean = groups.iter().map(|g| g[k][a]).sum::<f64>() / n;
            sum[a] += groups.iter().map(|g| (g[k][a] - mean).powi(2)).sum::<f64>();
        }
    }
    Some(sum.map(|s| (s / (3.0 * n)).sqrt()))
}

/// A group's identity for [`measured_groups`]: its four files and the noise
/// model the witness was measured under.
#[derive(Clone, PartialEq, Eq, Hash)]
struct MeasurementKey {
    members: [PathBuf; 4],
    /// `Debug` of the injected model; Rust prints every float in it
    /// round-trip exactly.
    noise: String,
}

type MeasuredGroups = std::sync::Mutex<HashMap<MeasurementKey, std::sync::Arc<GroupMeasurement>>>;

/// Every group measured in this process. A render builds one [`StackGroups`]
/// per pass (the lateral-colour preview, then the render with its depth
/// measurement and fold), and each pass decodes the same groups.
fn measured_groups() -> &'static MeasuredGroups {
    static GROUPS: std::sync::OnceLock<MeasuredGroups> = std::sync::OnceLock::new();
    GROUPS.get_or_init(Default::default)
}

/// What a pass has said once (P4 counts reconciled, lane p4c). A render
/// builds one [`StackGroups`] per pass (the lateral-colour preview, then the
/// render), and each pass says each of its groups' demotion, rebuild and
/// folded members once, even when a decode is repeated within it
/// (`STREHL_AXIAL_CA`). Until 2026-12-11 these sets were the process's, so
/// a group the preview had reported was not reported again by the render,
/// and the desktop, which skips the preview's lines, never saw it: on the
/// frontier product stack its Checks tab counted 19 rebuilt planes where
/// the render rebuilt 22 (the 3 refused among the preview's 7 groups).
#[derive(Default)]
struct Said {
    groups: std::sync::Mutex<std::collections::HashSet<MeasurementKey>>,
    assemblies: std::sync::Mutex<std::collections::HashSet<PathBuf>>,
    folds: std::sync::Mutex<std::collections::HashSet<PathBuf>>,
}

impl Said {
    /// Whether this pass has not yet reported on the group `key`.
    fn group(&self, key: &MeasurementKey) -> bool {
        self.groups.lock().unwrap().insert(key.clone())
    }

    /// Whether this pass has not yet reported assembling the group whose
    /// stacked frame is `path` from measured positions.
    fn assembly(&self, path: &Path) -> bool {
        self.assemblies.lock().unwrap().insert(path.to_path_buf())
    }

    /// Whether this pass has not yet reported folding the members of the
    /// demoted group whose member 1 is `path`.
    fn fold(&self, path: &Path) -> bool {
        self.folds.lock().unwrap().insert(path.to_path_buf())
    }
}

fn take_member_buffer() -> Option<Vec<u16>> {
    crate::align_cmd::take_member_buffer()
}

/// Decode a group's members 2-4: each on one thread, cache-resident; the
/// three side by side on the shared pool, or with `serial` in turn on this
/// thread.
fn decode_members(others: &[PathBuf; 3], serial: bool) -> Result<[strehl_raw::Frame; 3]> {
    let decode = |p: &PathBuf| {
        strehl_raw::decode_serial(p, take_member_buffer()).with_context(|| p.display().to_string())
    };
    let frames: Vec<strehl_raw::Frame> = if serial {
        others.iter().map(decode).collect::<Result<_>>()?
    } else {
        others.par_iter().map(decode).collect::<Result<_>>()?
    };
    frames
        .try_into()
        .map_err(|_| anyhow::anyhow!("group size changed"))
}

/// Return a group's member buffers to the pool once nothing reads them.
pub(crate) fn recycle_members(members: [strehl_raw::Frame; 3]) {
    crate::align_cmd::recycle_members(members);
}

/// A pixel-shift stack's focal planes and their groups' other members.
pub struct StackGroups {
    /// The stack's injected noise model, for the witness's gradient test.
    noise: std::sync::OnceLock<strehl_core::noise::NoiseModel>,
    /// One path per focal plane: member 1 of a four-shot group, or the single
    /// RAW of a one-shot plane.
    pub planes: Vec<PathBuf>,
    members: HashMap<PathBuf, [PathBuf; 3]>,
    parked: std::sync::Mutex<HashMap<usize, crate::align_cmd::MeasuredGroup>>,
    demoted: std::sync::Mutex<Vec<(usize, String)>>,
    recorded: (usize, usize, usize),
    mode: GroupMode,
    residual: ResidualMode,
    /// `STREHL_GROUP_JOURNAL`: measurements kept across processes.
    journal: Option<std::sync::Arc<GroupJournal>>,
    /// Plan X4: the banner's line about the capture's highlight companions
    /// (installed for the render by `highlight_fusion::companions`).
    companion_line: Option<String>,
    /// Survey Q26 (`STREHL_DEMOTED_MEMBERS`): whether a demoted group's
    /// members are folded into its member 1 ([`crate::demoted_members`]).
    fold_demoted: crate::demoted_members::Mode,
    /// A demoted group's decoded members and measurement, between
    /// [`Self::prepare_with`] and [`Self::fold_demoted`].
    demoted_members: std::sync::Mutex<HashMap<usize, ([strehl_raw::Frame; 3], GroupCheck)>>,
    /// Survey N11 (`STREHL_PIXEL_SHIFT_ASSEMBLY`): which groups are
    /// assembled from where their members were measured
    /// ([`crate::measured_assembly`]).
    assembly: crate::measured_assembly::Mode,
    /// N11: each incomplete group's, or other-than-four-member group's,
    /// stacked path to its other durable members. Empty with N11 off.
    extra: HashMap<PathBuf, Vec<PathBuf>>,
    /// N11: a group's decoded members, their fits and why it is assembled
    /// here, between [`Self::prepare_with`] and [`Self::assemble_measured`].
    measured_members: std::sync::Mutex<HashMap<usize, MeasuredMembers>>,
    /// P4 steps 3-5 (`STREHL_PIXEL_SHIFT_ASSEMBLY=exact`): a group's decoded
    /// members and measurement between [`Self::prepare_with`] and
    /// [`Self::assemble_measured`] ([`exact`]). Empty in every other mode.
    exact_members: std::sync::Mutex<HashMap<usize, exact::Kept>>,
    /// P4: the exact assembly's decision and kernels for each group of this
    /// run, made once (a pure function of the group's files, its gate
    /// verdict and the model) and dropped with the run.
    exact_plans: exact::Plans,
    /// N11: each frame's rebuilt plane's variance scale over an assembled
    /// plane's, for this run (its partial rebuilds read it; the fold reads
    /// it from the parked group). Not under `measured-unscaled`.
    n11_scales: std::sync::Mutex<HashMap<usize, f32>>,
    /// P4 step 2 (`STREHL_PIXEL_SHIFT_OFFSETS`): where a group's offsets
    /// come from when the witness cannot place its members.
    offsets: OffsetsMode,
    /// P4 step 1: what was done with each group, by frame
    /// ([`report`]).
    records: std::sync::Mutex<BTreeMap<usize, GroupRecord>>,
    /// Each base group's plane, id, target and capture time, by the path
    /// the stack folds it as.
    info: HashMap<PathBuf, report::GroupInfo>,
    /// What this pass has said once ([`Said`]).
    said: Said,
}

/// N11: a group's decoded members (the stacked frame excluded), each one's
/// fit against it, and why the group is assembled from measured positions.
type MeasuredMembers = (
    Vec<strehl_raw::Frame>,
    Vec<crate::measured_assembly::MemberFit>,
    &'static str,
);

/// N11: every incomplete group with at least two durable members, and every
/// complete group of other than one or four members (a sixteen-shot group),
/// by the path the stack folds it as (its first durable member, as
/// [`plane_list`] chooses) to its other durable members.
fn extra_groups(groups: &[RecordedGroup]) -> HashMap<PathBuf, Vec<PathBuf>> {
    let mut out = HashMap::new();
    for g in groups {
        if g.complete && matches!(g.files.len(), 1 | 4) {
            continue;
        }
        let durable: Vec<&BoundFile> = g.files.iter().filter(|f| f.durable).collect();
        if durable.len() >= 2 {
            out.insert(
                durable[0].path.clone(),
                durable[1..].iter().map(|f| f.path.clone()).collect(),
            );
        }
    }
    out
}

/// A group's decoded samples, for what this process remembers of them: its
/// files, and the hot-site map they are repaired with (empty without one).
/// A render's lateral-colour preview reads the files as they are and its
/// fold reads them repaired, so neither may take what the other measured.
type SamplesKey = (Vec<PathBuf>, String);

fn samples_key(files: Vec<PathBuf>) -> SamplesKey {
    (files, crate::hot_sites::key_suffix())
}

/// Fits of the extra groups measured in this process, by their samples.
type ExtraFits = HashMap<SamplesKey, Vec<crate::measured_assembly::MemberFit>>;
fn measured_extras() -> &'static std::sync::Mutex<ExtraFits> {
    static FITS: std::sync::OnceLock<std::sync::Mutex<ExtraFits>> = std::sync::OnceLock::new();
    FITS.get_or_init(Default::default)
}

/// N11: each group's measured placement fields, by its samples.
type FieldMap = HashMap<SamplesKey, Vec<Option<crate::measured_assembly::Field>>>;
fn measured_fields() -> &'static std::sync::Mutex<FieldMap> {
    static FIELDS: std::sync::OnceLock<std::sync::Mutex<FieldMap>> = std::sync::OnceLock::new();
    FIELDS.get_or_init(Default::default)
}

fn views_of<'a>(frames: [&'a strehl_raw::Frame; 4]) -> [MemberView<'a>; 4] {
    frames.map(|f| MemberView {
        data: &f.data,
        stride: f.stride,
        buffer_height: f.buffer_height,
        active: [f.active.x, f.active.y, f.active.width, f.active.height],
        black: f.levels.black,
        white: f.levels.white,
    })
}

/// Check one complete four-member group as the stack would: geometry,
/// structure, colour-exact witness registration, margins and levels.
/// Returns the measured group and `None` when it passes, else a reason.
pub fn verdict(
    frames: [&strehl_raw::Frame; 4],
    noise: &strehl_core::noise::NoiseModel,
) -> (GroupCheck, Option<pixel_shift::Witness>, Option<String>) {
    verdict_with(frames, noise, ResidualMode::Off)
}

/// [`verdict`], gating on the witness misregistration the residual
/// compensation leaves when `residual` compensates (or is its placebo): each
/// witness pair's measured shift minus what the members' registration
/// residuals predict for it (`r_b - r_a`). On the A7CR scarab four-shot run
/// the prediction tracked the witness with correlation 0.91-0.98 and slope
/// 0.86-1.00 over 196 groups.
pub fn verdict_with(
    frames: [&strehl_raw::Frame; 4],
    noise: &strehl_core::noise::NoiseModel,
    residual: ResidualMode,
) -> (GroupCheck, Option<pixel_shift::Witness>, Option<String>) {
    let (m, witness) = measure_with_witness(frames, noise);
    let reason = judge(&m, residual);
    (m.check, witness, reason)
}

/// What the witness contributes to a group's verdict.
#[derive(Clone, Copy, Debug)]
pub struct WitnessSummary {
    /// [`pixel_shift::Witness::pair_shift`] and `pair_members`.
    pub pair_shift: [[f64; 2]; 2],
    pub pair_members: [[usize; 2]; 2],
    /// Scale-free tile outlier ratio, p99 / median of the finite tile `z^2`.
    /// Reported, no longer judged: it grows with exposure.
    pub tile_ratio: f64,
    /// p99 over the measured tiles of [`pixel_shift::Witness::tile_local_px`]:
    /// how far, in photosites, the shots disagree in places once each
    /// witness pair's whole-group shift is taken out. `NaN` when no tile has
    /// enough structure.
    pub local_px: f64,
    /// Tiles with a finite local measure: how much of the frame carries
    /// enough signal for the witness to judge.
    pub local_tiles: usize,
    /// The pair shifts and the local measure once more, a few photosites
    /// inside the picture ([`inside_dark_border`]). Only for a group that the
    /// witness refuses and whose shots read a border without light. The
    /// verdict's words and the advice to retake read it; whether a group
    /// passes never does.
    pub inside: Option<Inside>,
}

/// [`WitnessSummary::inside`].
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Inside {
    pub pair_shift: [[f64; 2]; 2],
    pub local_px: f64,
}

/// Everything the group checks compute from a group's four members: a pure
/// function of the samples, the injected noise model and this code
/// ([`GROUP_CHECK_VERSION`]). [`judge`] turns it into a verdict.
#[derive(Clone, Debug)]
pub struct GroupMeasurement {
    pub check: GroupCheck,
    /// `None` when the offsets do not cover the lattice (no witness is run).
    pub witness: Option<WitnessSummary>,
    /// Member 1's buffer margins around its active area: left, top, right,
    /// bottom.
    pub margins: [usize; 4],
    /// Whether members 2-4 have member 1's black and white levels.
    pub levels_agree: bool,
}

/// Version of [`measure`]'s output. Bump it with any change to what
/// `pixel_shift::register`, `pixel_shift::witness`, `pixel_shift::balance`
/// or [`measure`] compute (the pinned-bits test says when): journaled
/// measurements of another version are measured again.
/// 3 (2026-11-25): registration luma free of the CFA-parity alternation
/// (`pixel_shift` `Integral::luma`); version 2 misread members at odd offsets
/// on scenes whose red and blue differ in detail.
/// 4 (2026-11-27): the witness reports how many tiles it measured
/// ([`WitnessSummary::local_tiles`]).
/// A process with the gain term on ([`GROUP_CHECK_GAIN_ENV`]) measures at
/// [`group_check_version`] instead.
pub const GROUP_CHECK_VERSION: u32 = 4;

/// Set in the group check version of a measurement made with the gain term
/// ([`group_check_version`]): far above any version number, so a later
/// bump of [`GROUP_CHECK_VERSION`] never meets it. A journal record of one
/// form is never read by a process of the other, and a build that predates
/// the gain term reads none of its records.
pub const GAIN_TERM_VERSION_BIT: u32 = 1 << 16;

/// `STREHL_GROUP_CHECK_GAIN` (lane qf-gate, quality hunt Q13): `on` fits
/// each member of a four-shot group with a gain term (`e = kk / g - c`,
/// `g` from the fit's own sums: `pixel_shift::gain_normal`), in the group
/// check on the CPU and the device and in the windows' per-window start,
/// so a change of light of a few per cent between a group's members no
/// longer reads as "offsets unmeasurable", and a member whose light lies
/// outside [`GAIN_BOUND`] is refused as a change of light, with a retake.
/// On by default ([`GROUP_CHECK_GAIN_DEFAULT`]; candidate 20, after its
/// review and rule 51 timings): unset or empty is on. `off` (or `0`) is the
/// fit without it, bit for bit as before the lane. Measurements with it on
/// are journaled at a version of their own ([`GAIN_TERM_VERSION_BIT`]).
pub const GROUP_CHECK_GAIN_ENV: &str = "STREHL_GROUP_CHECK_GAIN";

/// The gain term's default when [`GROUP_CHECK_GAIN_ENV`] is unset or empty:
/// on. Every process reads the switch through [`group_check_gain_setting`]
/// (the render, `follow`'s retake decision, `strehl pixel-shift` and the
/// device mirror's flag), so none can disagree.
pub const GROUP_CHECK_GAIN_DEFAULT: bool = true;

/// Whether `v` (the switch's value) asks for the gain term.
fn group_check_gain_from(v: Option<&str>) -> Result<bool> {
    match v.map(str::trim) {
        None | Some("") => Ok(GROUP_CHECK_GAIN_DEFAULT),
        Some("off") | Some("0") => Ok(false),
        Some("on") | Some("1") => Ok(true),
        Some(other) => anyhow::bail!("{GROUP_CHECK_GAIN_ENV}={other:?} is not on or off"),
    }
}

/// [`GROUP_CHECK_GAIN_ENV`] read once per process: a malformed value is an
/// error where the group journal is opened (a render's and `follow`'s
/// start) and in `strehl pixel-shift`; elsewhere it reads as the default.
pub fn group_check_gain_setting() -> Result<bool> {
    static SETTING: std::sync::OnceLock<Result<bool, String>> = std::sync::OnceLock::new();
    SETTING
        .get_or_init(|| {
            group_check_gain_from(std::env::var(GROUP_CHECK_GAIN_ENV).ok().as_deref())
                .map_err(|e| e.to_string())
        })
        .clone()
        .map_err(anyhow::Error::msg)
}

/// Whether this process fits members with the gain term
/// ([`GROUP_CHECK_GAIN_ENV`]).
pub fn group_check_gain() -> bool {
    group_check_gain_setting().unwrap_or(GROUP_CHECK_GAIN_DEFAULT)
}

/// The version of this process's group measurements: [`GROUP_CHECK_VERSION`],
/// with [`GAIN_TERM_VERSION_BIT`] set under the gain term.
pub fn group_check_version() -> u32 {
    version_of(group_check_gain())
}

fn version_of(gain_term: bool) -> u32 {
    if gain_term {
        GROUP_CHECK_VERSION | GAIN_TERM_VERSION_BIT
    } else {
        GROUP_CHECK_VERSION
    }
}

/// The version of the journal's windows records (lane gate-windows): bump
/// when `offsets::measure_windows` or what it keeps changes.
pub const WINDOWS_JOURNAL_VERSION: u32 = 2;

/// Lane gate-windows, rule 51: the SHA-256 of the running binary, once per
/// process. The windows-first caches (the journal's windows records, the
/// kept member-1 plan and the kept refinement) are keyed on it, so a new
/// build measures afresh: a cache must never hand a later build what an
/// earlier build measured. Read through the handle [`build_identity_at_start`]
/// opened, so it is the code this process runs even if the file was replaced
/// on disk meanwhile; by path when no handle was opened (a library caller).
/// `None` (nothing kept or read) when the binary cannot be read.
pub(crate) fn build_identity() -> Option<&'static str> {
    BUILD_ID
        .get_or_init(|| match EXE_AT_START.get() {
            Some(file) => hash_file(file.as_ref()?),
            None => hash_file(&std::fs::File::open(std::env::current_exe().ok()?).ok()?),
        })
        .as_deref()
}

static BUILD_ID: std::sync::OnceLock<Option<String>> = std::sync::OnceLock::new();
static EXE_AT_START: std::sync::OnceLock<Option<std::fs::File>> = std::sync::OnceLock::new();

/// The SHA-256 of an open file's content from its start.
fn hash_file(mut file: &std::fs::File) -> Option<String> {
    use sha2::Digest;
    use std::io::{Read, Seek};
    file.seek(std::io::SeekFrom::Start(0)).ok()?;
    let mut hasher = sha2::Sha256::new();
    let mut buf = vec![0u8; 1 << 20];
    loop {
        let n = file.read(&mut buf).ok()?;
        if n == 0 {
            break;
        }
        hasher.update(&buf[..n]);
    }
    Some(hex(&hasher.finalize()))
}

/// At the engine's start (`run_from`, which the CLI and the desktop's
/// `--engine-worker` both enter), before anything else: open the running
/// binary and keep the handle (review, fifth pass). An executable renamed
/// away while it runs and replaced by another build at its path (an in-place
/// updater) is still this handle's file, so [`build_identity`], read when a
/// cache first needs it, hashes the code that runs. Opening costs no read;
/// the hash is paid only by a render that keys a cache.
pub(crate) fn build_identity_at_start() {
    EXE_AT_START.get_or_init(|| std::fs::File::open(std::env::current_exe().ok()?).ok());
}

/// Whether this process opened its binary at the engine's start.
pub(crate) fn build_identity_pinned() -> bool {
    EXE_AT_START.get().is_some_and(Option::is_some)
}

/// The windows record's identity beside its journal key: the estimator's
/// settings, the residual mode and the build ([`build_identity`]). A record
/// of another identity is not read.
pub(crate) fn windows_record_id(settings: &str, residual: ResidualMode, build: &str) -> String {
    format!("{settings} {residual:?} build {build}")
}

/// Run `f` on a rayon pool of one thread kept by the calling thread, so its
/// parallel loops run in turn there rather than on the shared pool.
fn on_one_thread<R: Send>(f: impl FnOnce() -> R + Send) -> R {
    thread_local! {
        static ONE: Option<rayon::ThreadPool> =
            rayon::ThreadPoolBuilder::new().num_threads(1).build().ok();
    }
    let mut f = Some(f);
    let pooled = ONE.with(|pool| pool.as_ref().map(|p| p.install(f.take().expect("once"))));
    match pooled {
        Some(r) => r,
        None => (f.take().expect("not run"))(),
    }
}

/// Measure one complete four-member group (see [`GroupMeasurement`]).
pub fn measure(
    frames: [&strehl_raw::Frame; 4],
    noise: &strehl_core::noise::NoiseModel,
) -> GroupMeasurement {
    // The witness's photon-transfer bins are for reports only.
    let m = views_of(frames);
    if let Some((c, witness)) = device_check(&m, noise) {
        return finish_measurement(frames, noise, c, witness).0;
    }
    measure_impl(frames, noise, false).0
}

/// `STREHL_GROUP_CHECK_DEVICE`: `auto` (the default) measures a group no journal holds on
/// the device ([`strehl_gpu::group_check`], the same operations in the same
/// order, bit for bit) when one is eligible and passes its group-check
/// self-test, otherwise on the CPU; `off` always on the CPU. Under
/// `STREHL_GPU_FOLD=off` nothing runs on the device. Round-2 plan stage Q13.
pub const GROUP_CHECK_DEVICE_ENV: &str = "STREHL_GROUP_CHECK_DEVICE";

/// `STREHL_GROUP_CHECK_VERIFY=1`: every device measurement is also made on
/// the CPU and the two compared bit for bit; a difference is fatal.
pub const GROUP_CHECK_VERIFY_ENV: &str = "STREHL_GROUP_CHECK_VERIFY";

/// [`GROUP_CHECK_DEVICE_ENV`]'s default when unset: `auto` (on since
/// 2026-12-07; first renders 16-30 % faster on the GPU fold, masters
/// identical; experiments/night-2026-12-07/q13.md).
const GROUP_CHECK_DEVICE_DEFAULT: bool = true;

/// Whether `v` (the switch's value) asks for the device.
fn group_check_device_from(v: Option<&str>) -> Result<bool> {
    match v.map(str::trim) {
        None | Some("") => Ok(GROUP_CHECK_DEVICE_DEFAULT),
        Some("auto") => Ok(true),
        Some("off") => Ok(false),
        Some(other) => {
            anyhow::bail!("{GROUP_CHECK_DEVICE_ENV}={other:?} is not auto or off")
        }
    }
}

/// The group check of `m` on the device, when the switches and the device
/// allow it: `None` sends the caller to the CPU. A device failure is said
/// once and the process stays on the CPU.
#[cfg(feature = "gpu")]
fn device_check(
    m: &[MemberView<'_>; 4],
    noise: &strehl_core::noise::NoiseModel,
) -> Option<(GroupCheck, Option<pixel_shift::Witness>)> {
    use std::sync::atomic::Ordering;
    let (use_device, verify) = device_settings();
    if !use_device || DEVICE_FAILED.load(Ordering::Relaxed) {
        return None;
    }
    let plane = noise.plane(strehl_core::CfaPlane::G1);
    match strehl_gpu::group_check::group_check_gain_term(
        m,
        CHECK_SEARCH,
        CHECK_STEP,
        CHECK_TILE,
        plane,
        group_check_gain(),
    ) {
        Ok(d) => {
            if verify {
                let fits = group_fits(m);
                let c = check_from_fits(fits);
                let witness = c.parities.then(|| {
                    pixel_shift::witness_without_ptc(
                        m,
                        &c.offsets,
                        &c.gains,
                        |s| noise.variance(strehl_core::CfaPlane::G1, s),
                        CHECK_TILE,
                    )
                });
                let cpu = strehl_gpu::group_check::DeviceGroupCheck { fits, witness };
                let (a, b) = (
                    strehl_gpu::group_check::check_bits(&cpu),
                    strehl_gpu::group_check::check_bits(&d),
                );
                assert!(
                    a == b,
                    "{GROUP_CHECK_VERIFY_ENV}: the device's group check differs from the CPU's \
                     ({} of {} numbers)",
                    a.iter().zip(&b).filter(|(x, y)| x != y).count() + a.len().abs_diff(b.len()),
                    a.len()
                );
                GROUP_CHECK_VERIFIED.fetch_add(1, Ordering::Relaxed);
            }
            GROUP_CHECKS_ON_DEVICE.fetch_add(1, Ordering::Relaxed);
            Some((check_from_fits(d.fits), d.witness))
        }
        Err(e) => {
            if !DEVICE_FAILED.swap(true, Ordering::Relaxed) {
                eprintln!("group check    : on the CPU ({e})");
            }
            None
        }
    }
}

/// A device failure in a group check: said once, and the process stays on
/// the CPU for every later check.
#[cfg(feature = "gpu")]
static DEVICE_FAILED: std::sync::atomic::AtomicBool = std::sync::atomic::AtomicBool::new(false);

/// Whether group checks may use the device, and whether each is verified
/// on the CPU ([`GROUP_CHECK_DEVICE_ENV`], [`GROUP_CHECK_VERIFY_ENV`]): read
/// once per process.
#[cfg(feature = "gpu")]
fn device_settings() -> (bool, bool) {
    static SETTINGS: std::sync::OnceLock<(bool, bool)> = std::sync::OnceLock::new();
    *SETTINGS.get_or_init(|| {
        let fold_off =
            std::env::var(crate::merge_cmd::GPU_FOLD_ENV).is_ok_and(|v| v.trim() == "off");
        let device =
            match group_check_device_from(std::env::var(GROUP_CHECK_DEVICE_ENV).ok().as_deref()) {
                Ok(d) => d && !fold_off,
                Err(e) => {
                    eprintln!("group check    : {e}; measuring on the CPU");
                    false
                }
            };
        let verify = std::env::var(GROUP_CHECK_VERIFY_ENV).is_ok_and(|v| v.trim() == "1");
        (device, verify)
    })
}

/// Lane gate-windows: the witness of `m` at `offsets` and `gains` measured
/// elsewhere (the windows'), on the device when group checks may use it
/// ([`strehl_gpu::group_check::witness_at`], bit for bit), else `None` for
/// the CPU. Verified on the CPU under [`GROUP_CHECK_VERIFY_ENV`].
#[cfg(feature = "gpu")]
pub(crate) fn device_witness(
    m: &[MemberView<'_>; 4],
    offsets: &[(isize, isize); 4],
    gains: &[f64; 4],
    noise: &strehl_core::noise::NoiseModel,
) -> Option<pixel_shift::Witness> {
    use std::sync::atomic::Ordering;
    let (use_device, verify) = device_settings();
    if !use_device || DEVICE_FAILED.load(Ordering::Relaxed) {
        return None;
    }
    let plane = noise.plane(strehl_core::CfaPlane::G1);
    match strehl_gpu::group_check::witness_at(
        m,
        offsets,
        gains,
        CHECK_SEARCH,
        CHECK_STEP,
        CHECK_TILE,
        plane,
    ) {
        Ok(w) => {
            if verify {
                let cpu = pixel_shift::witness_without_ptc(
                    m,
                    offsets,
                    gains,
                    |s| noise.variance(strehl_core::CfaPlane::G1, s),
                    CHECK_TILE,
                );
                let fits = group_fits(m);
                let bits = |w: pixel_shift::Witness| {
                    strehl_gpu::group_check::check_bits(
                        &strehl_gpu::group_check::DeviceGroupCheck {
                            fits,
                            witness: Some(w),
                        },
                    )
                };
                assert!(
                    bits(cpu) == bits(w.clone()),
                    "{GROUP_CHECK_VERIFY_ENV}: the device's witness at the windows' offsets \
                     differs from the CPU's"
                );
                GROUP_CHECK_VERIFIED.fetch_add(1, Ordering::Relaxed);
            }
            Some(w)
        }
        Err(e) => {
            if !DEVICE_FAILED.swap(true, Ordering::Relaxed) {
                eprintln!(
                    "group check    : the witness at the windows' offsets, and every later check, \
                     on the CPU ({e})"
                );
            }
            None
        }
    }
}

#[cfg(not(feature = "gpu"))]
pub(crate) fn device_witness(
    _m: &[MemberView<'_>; 4],
    _offsets: &[(isize, isize); 4],
    _gains: &[f64; 4],
    _noise: &strehl_core::noise::NoiseModel,
) -> Option<pixel_shift::Witness> {
    None
}

#[cfg(not(feature = "gpu"))]
fn device_check(
    _m: &[MemberView<'_>; 4],
    _noise: &strehl_core::noise::NoiseModel,
) -> Option<(GroupCheck, Option<pixel_shift::Witness>)> {
    None
}

/// Groups this process measured on the device, and of them those
/// [`GROUP_CHECK_VERIFY_ENV`] compared with the CPU.
pub static GROUP_CHECKS_ON_DEVICE: std::sync::atomic::AtomicUsize =
    std::sync::atomic::AtomicUsize::new(0);
pub static GROUP_CHECK_VERIFIED: std::sync::atomic::AtomicUsize =
    std::sync::atomic::AtomicUsize::new(0);

/// [`measure`], also returning the whole witness for reports.
pub fn measure_with_witness(
    frames: [&strehl_raw::Frame; 4],
    noise: &strehl_core::noise::NoiseModel,
) -> (GroupMeasurement, Option<pixel_shift::Witness>) {
    measure_impl(frames, noise, true)
}

/// [`measure`], also returning the witness without its photon-transfer bins:
/// its tile map and pair shifts, from the same sums as the group check. The
/// desktop's plane view draws them on the picture.
pub fn measure_with_tiles(
    frames: [&strehl_raw::Frame; 4],
    noise: &strehl_core::noise::NoiseModel,
) -> (GroupMeasurement, Option<pixel_shift::Witness>) {
    measure_impl(frames, noise, false)
}

fn measure_impl(
    frames: [&strehl_raw::Frame; 4],
    noise: &strehl_core::noise::NoiseModel,
    ptc: bool,
) -> (GroupMeasurement, Option<pixel_shift::Witness>) {
    measure_impl_with(frames, noise, ptc, group_check_gain())
}

/// [`measure_impl`] with the gain term on or off whatever the switch (the
/// CPU path; tests compare the two forms in one process).
fn measure_impl_with(
    frames: [&strehl_raw::Frame; 4],
    noise: &strehl_core::noise::NoiseModel,
    ptc: bool,
    gain_term: bool,
) -> (GroupMeasurement, Option<pixel_shift::Witness>) {
    let m = views_of(frames);
    let c = check_from_fits(group_fits_with(&m, gain_term));
    let witness = c.parities.then(|| {
        let variance = |s| noise.variance(strehl_core::CfaPlane::G1, s);
        if ptc {
            pixel_shift::witness(&m, &c.offsets, &c.gains, variance, CHECK_TILE)
        } else {
            pixel_shift::witness_without_ptc(&m, &c.offsets, &c.gains, variance, CHECK_TILE)
        }
    });
    finish_measurement(frames, noise, c, witness)
}

/// [`GroupMeasurement`] of a group's check and witness, however measured.
fn finish_measurement(
    frames: [&strehl_raw::Frame; 4],
    noise: &strehl_core::noise::NoiseModel,
    c: GroupCheck,
    witness: Option<pixel_shift::Witness>,
) -> (GroupMeasurement, Option<pixel_shift::Witness>) {
    let first = frames[0];
    // Scale-free tile outlier ratio: an uncalibrated model scales every tile
    // alike and cancels; motion, a focus slip or a wrong member does not.
    let summary = witness.as_ref().map(|w| {
        let mut t: Vec<f32> = w
            .tile_z2
            .iter()
            .copied()
            .filter(|v| v.is_finite())
            .collect();
        t.sort_by(f32::total_cmp);
        let q = |p: f64| {
            f64::from(
                t.get(((t.len().max(1) - 1) as f64 * p) as usize)
                    .copied()
                    .unwrap_or(f32::NAN),
            )
        };
        WitnessSummary {
            pair_shift: w.pair_shift,
            pair_members: w.pair_members,
            tile_ratio: q(0.99) / q(0.5),
            local_px: local_p99(&w.tile_local_px),
            local_tiles: w.tile_local_px.iter().filter(|v| v.is_finite()).count(),
            inside: None,
        }
    });
    let a = first.active;
    let margins = [
        a.x,
        a.y,
        first.stride - a.x - a.width,
        first.buffer_height - a.y - a.height,
    ];
    let levels_agree = frames[1..].iter().all(|f| f.levels == first.levels);
    let mut m = GroupMeasurement {
        check: c,
        witness: summary,
        margins,
        levels_agree,
    };
    if let Some(inside) = inside_dark_border(frames, noise, &m)
        && let Some(w) = m.witness.as_mut()
    {
        w.inside = Some(inside);
    }
    (m, witness)
}

/// So many samples in a row, all of one value at or under the black level,
/// make a line without light: a decoder pads its buffer with noughts, and a
/// program may write a border of one value, while a line that the sensor
/// read has noise, however dark the scene. A dark ground may lie a little
/// under the nominal black, so the level alone does not tell: in noise drawn
/// as the A7CR's the longest run of one value was 13 (the review's draws).
const NO_LIGHT_RUN: usize = 64;

/// The witness of a refused group once more, a few photosites inside the
/// picture on every side, so that no shot reads past the picture's edge:
/// what the shots themselves disagree by. `None` when the witness refuses
/// nothing, and when every line that the shots read past the edge has light
/// or noise, so no other group pays for it or can change by it.
fn inside_dark_border(
    frames: [&strehl_raw::Frame; 4],
    noise: &strehl_core::noise::NoiseModel,
    m: &GroupMeasurement,
) -> Option<Inside> {
    let w = m.witness.as_ref()?;
    let c = &m.check;
    let apart =
        |mode| !(misregistration(c, w.pair_shift, w.pair_members, mode) < PAIR_SHIFT_TOLERANCE_PX);
    let refused = w.local_px >= LOCAL_TOLERANCE_PX
        || apart(ResidualMode::Off)
        || apart(ResidualMode::Compensate);
    // A read lies up to one photosite (the gradient's) past the offset.
    let reach = 1 + reach_of(c);
    if !refused || !reads_no_light(frames, reach) {
        return None;
    }
    // An even step keeps the colour pattern's phase.
    let step = (reach + 1) & !1;
    let views = views_of(frames);
    if views
        .iter()
        .any(|v| v.active[2] < 4 * step + CHECK_TILE || v.active[3] < 4 * step + CHECK_TILE)
    {
        return None;
    }
    let views = views.map(|mut v| {
        let [x, y, w, h] = v.active;
        v.active = [x + step, y + step, w - 2 * step, h - 2 * step];
        v
    });
    let again = pixel_shift::witness_without_ptc(
        &views,
        &c.offsets,
        &c.gains,
        |s| noise.variance(strehl_core::CfaPlane::G1, s),
        CHECK_TILE,
    );
    Some(Inside {
        pair_shift: again.pair_shift,
        local_px: local_p99(&again.tile_local_px),
    })
}

/// Whether one of the `reach` lines past the picture's edge, on any side and
/// in any shot, lies outside the buffer or holds [`NO_LIGHT_RUN`] samples of
/// one value without light in a row.
fn reads_no_light(frames: [&strehl_raw::Frame; 4], reach: usize) -> bool {
    let dark = |f: &strehl_raw::Frame, sites: &mut dyn Iterator<Item = (usize, usize)>| {
        let (mut run, mut last) = (0, None);
        for (x, y) in sites {
            let v = f.data.get(y * f.stride + x).copied();
            run = match v {
                Some(v) if f32::from(v) > f.levels.black => 0,
                _ if run > 0 && v == last => run + 1,
                _ => 1,
            };
            last = v;
            if run >= NO_LIGHT_RUN {
                return true;
            }
        }
        false
    };
    frames.iter().any(|f| {
        let a = f.active;
        (1..=reach).any(|d| {
            let (right, bottom) = (a.x + a.width - 1 + d, a.y + a.height - 1 + d);
            let rows = a.y..a.y + a.height;
            let columns = a.x..a.x + a.width;
            d > a.x
                || d > a.y
                || right >= f.stride
                || bottom >= f.buffer_height
                || dark(f, &mut rows.clone().map(|y| (a.x - d, y)))
                || dark(f, &mut rows.map(|y| (right, y)))
                || dark(f, &mut columns.clone().map(|x| (x, a.y - d)))
                || dark(f, &mut columns.map(|x| (x, bottom)))
        })
    })
}

/// The farthest whole photosite that a group's members were moved by.
fn reach_of(c: &GroupCheck) -> usize {
    c.offsets
        .iter()
        .map(|o| o.0.unsigned_abs().max(o.1.unsigned_abs()))
        .max()
        .unwrap_or(0)
}

/// The larger shift between the two shots of a witness pair, photosites,
/// less what the members' residuals predict for it (`residual` off: nothing).
fn misregistration(
    c: &GroupCheck,
    pair_shift: [[f64; 2]; 2],
    pair_members: [[usize; 2]; 2],
    residual: ResidualMode,
) -> f64 {
    pair_shift
        .iter()
        .zip(&pair_members)
        .map(|(d, &[a, b])| {
            let (px, py) = if residual == ResidualMode::Off {
                (0.0, 0.0)
            } else {
                (
                    c.residual[b][0] - c.residual[a][0],
                    c.residual[b][1] - c.residual[a][1],
                )
            };
            (d[0] - px).hypot(d[1] - py)
        })
        .fold(0.0, f64::max)
}

/// p99 of the finite tile values (`NaN` when there are none).
fn local_p99(tiles: &[f32]) -> f64 {
    let mut t: Vec<f32> = tiles.iter().copied().filter(|v| v.is_finite()).collect();
    if t.is_empty() {
        return f64::NAN;
    }
    t.sort_by(f32::total_cmp);
    f64::from(t[((t.len() - 1) as f64 * 0.99) as usize])
}

/// The verdict on a measured group: `None` when it may be assembled, else
/// the reason it is demoted. Cheap; `residual` decides whether the witness
/// gate judges what residual compensation leaves.
pub fn judge(m: &GroupMeasurement, residual: ResidualMode) -> Option<String> {
    demotion(m, residual).map(|(reason, _)| reason)
}

/// A witness with fewer measured tiles than this does not demote a
/// highlight group. A group five stops under its base has signal in a few
/// hundred tiles where its base group has thousands (MEASURED on the
/// dragonfly of 2026-11-26: 175 to 193 against 3,200), and there the
/// witness reads its own noise: 73 of 151 such groups were demoted, and on
/// the rig 12 of 13 of them registered against their base group within
/// 0.2 px (capture calibration spec, 5.7 point 4).
pub const WITNESS_SIGNAL_FLOOR: usize = 1000;

/// [`judge`] for a highlight group: under [`WITNESS_SIGNAL_FLOOR`] measured
/// tiles the witness's local and pair tests do not demote it (its
/// whole-group registration, parities, margins and levels still do).
pub fn judge_highlight(m: &GroupMeasurement, residual: ResidualMode) -> Option<String> {
    let thin = m
        .witness
        .as_ref()
        .is_some_and(|w| w.local_tiles < WITNESS_SIGNAL_FLOOR);
    if !thin {
        return judge(m, residual);
    }
    let mut quiet = m.clone();
    if let Some(w) = quiet.witness.as_mut() {
        w.local_px = f64::NAN;
        w.pair_shift = [[0.0; 2]; 2];
    }
    // The pair test compares the witness's shifts with the residuals;
    // with the witness set aside, the residuals are not compared either.
    quiet.check.residual = [[0.0; 2]; 4];
    judge(&quiet, ResidualMode::Off)
}

/// Whether taking the group again could make it pass: only when something
/// changed between its exposures (motion, a focus slip, a level change).
/// Too little scene structure, a wrong shift pattern or photosites leaving
/// the sensor are properties of the plane or the camera mode, and a retake
/// would fail the same way.
pub fn retake_helps(m: &GroupMeasurement, residual: ResidualMode) -> bool {
    demotion(m, residual).is_some_and(|(_, retake)| retake)
}

/// Whether the measured assembly (`STREHL_PIXEL_SHIFT_ASSEMBLY`, N11) will
/// rebuild this refused group as well as a retake could: its only fault is a
/// shot that slipped by a whole photosite, every member is placed by its
/// whole-frame fit (as `measured_assembly::placements` places it), the
/// exposures agree in level, and nothing moved locally where the witness
/// can tell. Such a group's members are sharp and only displaced; a retake
/// would spend about 10 s for what the assembly already recovers (MEASURED
/// on the 2026-11-28 wing: all 63 retakes were slips). A slipped group has
/// no witness (its pairs do not share a lattice), so motion in one part of
/// a slipped member is not seen here; the assembly's robustness weight
/// refuses that member in the tiles where it moved (less light there, not
/// a wrong picture).
pub fn assembly_rebuilds(m: &GroupMeasurement, residual: ResidualMode) -> bool {
    let c = &m.check;
    let slip_only = matches!(demotion(m, residual), Some((ref r, true)) if !c.parities && r.ends_with(SLIP_WORDS));
    let local = m.witness.as_ref().map_or(f64::NAN, |w| w.local_px);
    let reach = c
        .offsets
        .iter()
        .map(|o| o.0.unsigned_abs().max(o.1.unsigned_abs()))
        .max()
        .unwrap_or(0);
    slip_only
        && !(local >= LOCAL_TOLERANCE_PX)
        && m.levels_agree
        && m.margins.iter().all(|g| *g >= reach)
        && crate::measured_assembly::fits_of_check(c)
            .iter()
            .all(crate::measured_assembly::placeable)
}

/// The end of a slip's demotion reason.
const SLIP_WORDS: &str = ": a shot slipped by a whole photosite";

/// The reason of a group whose shots agree, but for a border without light
/// that the shifted ones read.
const DARK_BORDER: &str = "shifted photosites leave the sensor buffer: its border holds no light";

/// The reason a group whose shots disagree in places is demoted.
fn local_reason(local: f64) -> String {
    format!(
        "witness tiles disagree locally by {local:.2} px at p99 (limit {LOCAL_TOLERANCE_PX:.2}): motion, a focus slip or a wrong member"
    )
}

/// The largest change of light between a group's members that the gain
/// term ([`GROUP_CHECK_GAIN_ENV`]) lets the gate accept: each member's gain
/// against member 1 within `1 / GAIN_BOUND ..= GAIN_BOUND` (0.870 to 1.15).
/// Reviewer qf-review-gate (quality fixes 2026-12-18): the assembly divides
/// each member by its one measured gain, which removes a change of light
/// exactly (MEASURED, a planted 0.8 to 1.1 leaves the weave of a clean
/// group) but not its colour (night 11's lamp dips turn red up and blue
/// down by about a tenth of the dip) nor its clipped photosites (a member
/// at gain `g` leaves `1/g` at every clipped site of its parity: about 3 %
/// at 0.9, 6 % at 0.8). The real changes measured reach 13 % (the green
/// scarab ladder; 12 % on night 11's set C, 11 % of flicker at 1/250 s on
/// set F); the bound sits just past them (the architect's decision,
/// 2026-12-18): nothing beyond has been checked in a picture, a change that
/// large is a fault of the light (a misfire, a failing lamp), and it is
/// refused under its own reason so that a retake follows. Off (the default)
/// never reads it.
pub const GAIN_BOUND: f64 = 1.15;

/// The member gain farthest from 1 (in ratio, either way) when it lies
/// outside [`GAIN_BOUND`]; `None` within it.
fn light_change(c: &GroupCheck) -> Option<f64> {
    let worst = c.gains[1..]
        .iter()
        .copied()
        .max_by(|a, b| a.ln().abs().total_cmp(&b.ln().abs()))?;
    (!(worst.ln().abs() <= GAIN_BOUND.ln())).then_some(worst)
}

/// [`judge`]'s reason, and whether a retake could help ([`retake_helps`]).
pub(crate) fn demotion(m: &GroupMeasurement, residual: ResidualMode) -> Option<(String, bool)> {
    demotion_in(m, residual, group_check_gain())
}

/// [`demotion`] with the gain term on or off whatever the switch: with it
/// on, a group whose light changed beyond [`GAIN_BOUND`] is refused for
/// that.
fn demotion_in(
    m: &GroupMeasurement,
    residual: ResidualMode,
    gain_term: bool,
) -> Option<(String, bool)> {
    let c = &m.check;
    // No tile with enough structure to judge reads NaN, and there is
    // nothing there to disagree: the whole-group gate still judges.
    let local = m.witness.as_ref().map_or(f64::NAN, |w| w.local_px).max(0.0);
    let misregistered = |residual: ResidualMode| {
        m.witness.as_ref().map_or(f64::INFINITY, |w| {
            misregistration(c, w.pair_shift, w.pair_members, residual)
        })
    };
    let max_residual = misregistered(residual);
    // What the witness found is the border's fault and not the shots' where
    // it finds nothing a few photosites further in: another try would read
    // the same border.
    let border = m
        .witness
        .as_ref()
        .and_then(|w| Some((w, w.inside?)))
        .is_some_and(|(w, i)| {
            misregistration(c, i.pair_shift, w.pair_members, residual) < PAIR_SHIFT_TOLERANCE_PX
                && i.local_px.max(0.0) < LOCAL_TOLERANCE_PX
        })
        .then(|| (DARK_BORDER.to_owned(), false));
    let reach = reach_of(c);
    let margins = m.margins;
    let measurable = c.precision[1..].iter().all(|r| *r > 0.8);
    // A shot that slipped by a whole photosite lands on another shot's
    // colour site (MEASURED on the close tile: 40 of 95 groups at 1 s, 27 of
    // 190 at 1/4 s, from a sway of up to 1.8 px); another try can land
    // right. A slip past the search window reads as no structure for that
    // shot only, so it is enough that one shot registers on the scene and
    // that the camera shifted at all.
    let slipped =
        c.precision[1..].iter().any(|r| *r > 0.8) && c.offsets[1..].iter().any(|o| *o != (0, 0));
    if !c.parities {
        Some((
            format!(
                "offsets {:?} do not cover the four CFA parities{}",
                &c.offsets[1..],
                if slipped { SLIP_WORDS } else { "" }
            ),
            slipped,
        ))
    } else if !measurable && !(local < LOCAL_TOLERANCE_PX) {
        // A shot that moved in one part of the frame also spoils its
        // whole-frame fit, which then reads as too little structure; the
        // tiles say it moved (MEASURED on the close tile: a 768 px patch of
        // one shot moved 2 px). A plane without structure has no measured
        // tile and reads NaN here, so it is not mistaken for this.
        border.or_else(|| Some((local_reason(local), true)))
    } else if !measurable {
        Some((
            "offsets unmeasurable (too little scene structure)".into(),
            false,
        ))
    } else if let Some(g) = light_change(c).filter(|_| gain_term) {
        Some((
            format!(
                "members differ in light: a member's exposure reads {g:.3} of member 1's (limit {:.3} to {GAIN_BOUND:.3}): the light changed between exposures",
                1.0 / GAIN_BOUND
            ),
            true,
        ))
    } else if !(max_residual < PAIR_SHIFT_TOLERANCE_PX) {
        // MEASURED (2026-11-20, a pencil and a printed part on the studio
        // rig): every group's witness pairs agreed to 0.05-0.15 photosite,
        // but the residuals measured from that plain scene were off by about
        // 0.4, so compensating with them misregistered every group. That is
        // the scene's measurement, not the exposures: a retake would fail
        // the same way. Only a misregistration the exposures show themselves
        // is worth one.
        border.or_else(|| {
            Some((
                format!(
                    "witness pairs misregistered by {max_residual:.3} photosite{}",
                    if residual == ResidualMode::Off {
                        ""
                    } else {
                        " after residual compensation"
                    }
                ),
                !(misregistered(ResidualMode::Off) < PAIR_SHIFT_TOLERANCE_PX),
            ))
        })
    } else if !(local < LOCAL_TOLERANCE_PX) {
        // Judged in photosites against the blur width, with each pair's
        // whole-group shift taken out (the assembly lines the shots up to
        // it), so the same disagreement gets the same verdict at any
        // exposure.
        border.or_else(|| Some((local_reason(local), true)))
    } else if margins.iter().any(|m| *m < reach) {
        Some(("shifted photosites leave the sensor buffer".into(), false))
    } else if !m.levels_agree {
        Some(("members disagree in black or white level".into(), true))
    } else {
        None
    }
}

/// A capture's focal planes as `remosaic` stacks them, with members 2-4 of
/// each complete four-shot group.
struct PlaneList {
    planes: Vec<PathBuf>,
    members: HashMap<PathBuf, [PathBuf; 3]>,
    four: usize,
    single: usize,
    incomplete: usize,
}

fn plane_list(groups: &[RecordedGroup]) -> PlaneList {
    let mut list = PlaneList {
        planes: Vec::new(),
        members: HashMap::new(),
        four: 0,
        single: 0,
        incomplete: 0,
    };
    for g in groups {
        match (g.complete, g.files.len()) {
            (true, 4) => {
                list.planes.push(g.files[0].path.clone());
                list.members.insert(
                    g.files[0].path.clone(),
                    [1, 2, 3].map(|k| g.files[k].path.clone()),
                );
                list.four += 1;
            }
            (true, 1) => {
                list.planes.push(g.files[0].path.clone());
                list.single += 1;
            }
            _ => {
                // An incomplete group contributes its first durable member
                // as an ordinary frame, and says so; never silently dropped.
                if let Some(f) = g.files.iter().find(|f| f.durable) {
                    list.planes.push(f.path.clone());
                }
                list.incomplete += 1;
            }
        }
    }
    list
}

/// The frames a four-shot capture folder stacks as under `remosaic`: one
/// path per focal plane, in the order the stack numbers them (member 1 of a
/// four-shot group, the RAW of a single-shot plane, the first durable member
/// of an incomplete group). `None` when the folder records no complete
/// four-shot group, or has no capture journal at all: such a folder stacks
/// as ordinary frames. For callers that must agree with the stack about
/// frame indices, such as the desktop's capture timeline.
pub fn four_shot_planes(dir: &Path) -> Result<Option<Vec<PathBuf>>> {
    if !dir.join("events.jsonl").is_file() {
        return Ok(None);
    }
    let list = plane_list(&recorded_groups(dir)?);
    Ok((list.four > 0 && !list.planes.is_empty()).then_some(list.planes))
}

impl StackGroups {
    pub fn from_env(dir: &Path, limit: Option<usize>) -> Result<Option<Self>> {
        match std::env::var(PIXEL_SHIFT_ENV)
            .ok()
            .as_deref()
            .map(str::trim)
        {
            None | Some("") | Some("off") => Ok(None),
            Some("remosaic") => Self::discover(dir, limit, GroupMode::Remosaic).map(Some),
            Some("remosaic-ungated") => Self::discover(dir, limit, GroupMode::Ungated).map(Some),
            Some("member1") => Self::discover(dir, limit, GroupMode::Member1).map(Some),
            Some(other) => anyhow::bail!(
                "{PIXEL_SHIFT_ENV}: expected off, remosaic, remosaic-ungated or member1, got {other:?}"
            ),
        }
    }

    /// The groups of the lateral-colour refinement's preview pass. As
    /// [`Self::from_env`], except under `STREHL_PIXEL_SHIFT_OFFSETS=windows-first`
    /// (lane gate-windows, off) with `STREHL_CA_COMPONENTS` off: there the
    /// preview folds every group as its member 1. The refinement measures
    /// red against green per tile on the preview's mosaic. When the windows
    /// assemble most groups, red there comes from one member and green from
    /// the mean of two others, and on aliased fine texture the per-tile
    /// shifts scatter: on B5, 119 of 720 gated tiles fell inside 3 px against
    /// 655 of 718 with today's mostly one-shot preview, and the planted red
    /// shift was read with cross-talk of 0.08 px and 45 ppm (MEASURED, lane
    /// gate-windows). Member 1 alone keeps red and green on one exposure's
    /// lattice, as today's preview mostly did. The lateral colour is the
    /// lens's: the correction it measures is applied to every frame alike.
    pub fn for_ca_preview(dir: &Path, limit: Option<usize>) -> Result<Option<Self>> {
        let remosaic = matches!(
            std::env::var(PIXEL_SHIFT_ENV)
                .ok()
                .as_deref()
                .map(str::trim),
            Some("remosaic") | Some("remosaic-ungated")
        );
        if remosaic
            && OffsetsMode::from_env()? == OffsetsMode::WindowsFirst
            && crate::merge_cmd::colour_components::mode()?
                == crate::merge_cmd::colour_components::Mode::Off
            && std::env::var("STREHL_CA_PREVIEW_GROUPS").ok().as_deref() == Some("member1")
        {
            return Self::discover(dir, limit, GroupMode::Member1).map(Some);
        }
        Self::from_env(dir, limit)
    }

    pub fn discover(dir: &Path, limit: Option<usize>, mode: GroupMode) -> Result<Self> {
        let all = all_groups(dir)?;
        let base = plane_groups(all.clone());
        let PlaneList {
            mut planes,
            members,
            four,
            single,
            incomplete,
        } = plane_list(&base);
        if let Some(n) = limit {
            planes.truncate(n);
        }
        ensure!(
            four > 0,
            "{PIXEL_SHIFT_ENV}=remosaic: no complete four-shot group is recorded in {}",
            dir.display()
        );
        ensure!(!planes.is_empty(), "no focal planes to stack");
        let journal = match mode {
            GroupMode::Member1 => None,
            _ => GroupJournal::open(dir)?.map(std::sync::Arc::new),
        };
        let residual = ResidualMode::from_env()?;
        // The member-1 comparison arm folds member 1 alone whatever the switch.
        let fold_demoted = match mode {
            GroupMode::Member1 => crate::demoted_members::Mode::Off,
            _ => crate::demoted_members::Mode::from_env()?,
        };
        // Survey N11: likewise ignored by the member-1 comparison arm.
        let assembly = match mode {
            GroupMode::Member1 => crate::measured_assembly::Mode::Gated,
            _ => crate::measured_assembly::Mode::from_env()?,
        };
        let extra = if assembly.active() {
            extra_groups(&base)
        } else {
            HashMap::new()
        };
        // P4 step 2: likewise ignored by the member-1 comparison arm.
        let offsets = match mode {
            GroupMode::Member1 => OffsetsMode::Witness,
            _ => OffsetsMode::from_env()?,
        };
        let info = report::group_info(dir, &base);
        // Plan X4: each base plane's highlight companion, installed for the
        // render by member-1 path (none in the member-1 comparison arm).
        let companion_line = match mode {
            GroupMode::Member1 => None,
            _ => crate::highlight_fusion::companions(
                dir,
                &all,
                &base,
                &planes,
                journal.clone(),
                residual,
            )?,
        };
        Ok(Self {
            noise: Default::default(),
            planes,
            members,
            parked: Default::default(),
            demoted: Default::default(),
            recorded: (four, single, incomplete),
            mode,
            residual,
            journal,
            companion_line,
            fold_demoted,
            demoted_members: Default::default(),
            assembly,
            extra,
            measured_members: Default::default(),
            exact_members: Default::default(),
            exact_plans: Default::default(),
            n11_scales: Default::default(),
            said: Default::default(),
            offsets,
            records: Default::default(),
            info,
        })
    }

    /// Survey 2026-12-05 I6: the stand's stillness, read from the group
    /// measurements this process already made. A group's members 2-4 are
    /// placed against member 1 (integer offset plus sub-photosite residual);
    /// the actuator's own error is the same at every plane, the stand's
    /// motion between the exposures is not, so each member's mean placement
    /// over the stack is removed and the scatter left is the motion (with
    /// the estimator's own floor, about 0.02 px). The base groups' members
    /// average their exposure; a highlight group's short members are frozen
    /// samples. `None` with fewer than [`STILLNESS_MIN_GROUPS`] usable
    /// groups in both tiers.
    pub fn stillness_line(&self) -> Option<String> {
        let planes: std::collections::HashSet<&PathBuf> = self.planes.iter().collect();
        let (mut base, mut short) = (BTreeMap::new(), BTreeMap::new());
        for (key, m) in measured_groups().lock().unwrap().iter() {
            let Some(pos) = member_placements(&m.check) else {
                continue;
            };
            let tier = if planes.contains(&key.members[0]) {
                &mut base
            } else {
                &mut short
            };
            tier.insert(key.members[0].clone(), pos);
        }
        let say = |name: &str, tier: &BTreeMap<PathBuf, [[f64; 2]; 4]>| {
            let v: Vec<_> = tier.values().copied().collect();
            member_scatter(&v).map(|[x, y]| {
                format!(
                    "{name} {x:.3} / {y:.3} px rms across / down over {} groups",
                    v.len()
                )
            })
        };
        let parts: Vec<String> = [say("base members", &base), say("highlight members", &short)]
            .into_iter()
            .flatten()
            .collect();
        (!parts.is_empty()).then(|| {
            format!(
                "stillness       : {} (I6: each member against its mean placement over the stack, the actuator's own offsets removed; the estimator alone reads about 0.02)",
                parts.join("; ")
            )
        })
    }

    /// What this pass took from and gave to the group journal.
    pub fn journal_line(&self) -> Option<String> {
        let j = self.journal.as_ref()?;
        let (used, written) = j.counts();
        use std::sync::atomic::Ordering;
        let device = GROUP_CHECKS_ON_DEVICE.load(Ordering::Relaxed);
        let verified = GROUP_CHECK_VERIFIED.load(Ordering::Relaxed);
        let device = match (device, verified) {
            (0, _) => String::new(),
            (d, 0) => {
                format!("; {d} measured on the device in this process ({GROUP_CHECK_DEVICE_ENV})")
            }
            (d, v) => format!(
                "; {d} measured on the device in this process, {v} of them equal to the CPU's bit for bit ({GROUP_CHECK_VERIFY_ENV})"
            ),
        };
        Some(format!(
            "group journal   : {used} measurements reused, {written} measured and kept ({GROUP_JOURNAL_ENV}; {}){device}",
            j.path.display()
        ))
    }

    /// Whether this mode assembles measured channels (and so parks each
    /// group between its decode and its gather), as opposed to `member1`.
    pub fn assembles(&self) -> bool {
        !matches!(self.mode, GroupMode::Member1)
    }

    pub fn banner(&self) -> String {
        let (four, single, incomplete) = self.recorded;
        format!(
            "pixel shift     : {} ({PIXEL_SHIFT_ENV}) -- {} focal planes: {four} four-shot groups assembled from measured channels at the gather, {single} single-shot, {incomplete} incomplete (first durable member as an ordinary frame). Each group's offsets are measured; a group that fails is folded as its member 1 and reported.",
            match self.mode {
                GroupMode::Remosaic => "REMOSAIC",
                GroupMode::Ungated =>
                    "REMOSAIC-UNGATED (comparison arm: witness tolerances ignored)",
                GroupMode::Member1 => "MEMBER1 (comparison arm: every group folded as member 1)",
            },
            self.planes.len()
        ) + match self.residual {
            ResidualMode::Off => "",
            ResidualMode::Compensate => "
                  members' measured sub-photosite residuals COMPENSATED at the assembly (first order); the witness gate judges what compensation leaves (STREHL_PIXEL_SHIFT_RESIDUAL=compensate)",
            ResidualMode::Negate => "
                  members' residuals applied REVERSED: placebo arm (STREHL_PIXEL_SHIFT_RESIDUAL=negate)",
        } + match self.fold_demoted {
            crate::demoted_members::Mode::Off => "",
            crate::demoted_members::Mode::Fold => "
                  a demoted group's members 2-4 FOLDED into member 1 as single-shot light at their measured offsets plus residuals, noise-gated against member 1 (STREHL_DEMOTED_MEMBERS=fold)",
            crate::demoted_members::Mode::Negate => "
                  a demoted group's members 2-4 folded with their residuals REVERSED: placebo arm (STREHL_DEMOTED_MEMBERS=negate)",
        } + &self.assembly_line() + match self.offsets {
            OffsetsMode::Witness => "",
            OffsetsMode::Windows => "
                  P4: a group whose offsets the witness cannot measure is MEASURED FROM ITS OWN WINDOWS before the gate judges it (STREHL_PIXEL_SHIFT_OFFSETS=windows)",
            OffsetsMode::WindowsFirst => "
                  gate-windows arm: EVERY group measured from its own windows first; the gate judges their positions and its pair test reads them (STREHL_PIXEL_SHIFT_OFFSETS=windows-first)",
        } + &self
            .companion_line
            .as_ref()
            .map(|l| format!("\n{l}"))
            .unwrap_or_default()
    }

    /// The banner's N11 line (empty at `gated`).
    fn assembly_line(&self) -> String {
        use crate::measured_assembly::{ENV, Mode};
        let which = match self.assembly {
            Mode::Gated => return String::new(),
            Mode::Measured => "every group of two or more members",
            Mode::Refused => {
                "the groups the gate refuses, incomplete groups and groups of other than four members (passing groups as above)"
            }
            Mode::Negate => "every group of two or more members, residuals REVERSED: placebo arm",
            Mode::Unscaled => {
                "every group of two or more members, every plane gated at the stack's model (diagnostic arm)"
            }
            Mode::Exact | Mode::ExactUnscaled => {
                return format!(
                    "\n                  P4: every four-shot group ASSEMBLED EXACTLY from where its shots landed, measured from its own windows ({ENV}={}): one kernel a group, colour and parity from the members' positions; a group at its places, not placed by its windows, with a position not known well enough at a place, nearly coincident members or members that disagree after assembly goes as {ENV}=refused sends it; N11 rebuilds the refused ones, {} incomplete or other-sized groups among them{}",
                    self.assembly.name(),
                    self.extra.len(),
                    if self.assembly == Mode::ExactUnscaled {
                        "; every plane gated at the stack's model (diagnostic arm)"
                    } else {
                        "; each plane's colours gated at their own noise"
                    }
                );
            }
        };
        format!(
            "\n                  N11: {which} ASSEMBLED FROM MEASURED POSITIONS ({ENV}={}): each colour rebuilt on member 1's grid from every placed member's samples, robustness-weighted per member and tile; {} incomplete or other-sized groups among them; such a plane is gated at its own noise",
            self.assembly.name(),
            self.extra.len()
        )
    }

    /// The noise model, from the first frame decoded.
    fn noise_of(&self, first: &strehl_raw::Frame) -> &strehl_core::noise::NoiseModel {
        self.noise.get_or_init(|| {
            strehl_core::profile::noise_model_for(
                &first.camera,
                first.iso,
                strehl_core::noise::Levels {
                    black: first.levels.black,
                    white: first.levels.white,
                },
            )
        })
    }

    /// N11: keep frame `index`'s decoded members for
    /// [`Self::assemble_measured`].
    fn keep_for_assembly(
        &self,
        index: usize,
        members: Vec<strehl_raw::Frame>,
        fits: Vec<crate::measured_assembly::MemberFit>,
        why: &'static str,
    ) {
        self.measured_members
            .lock()
            .unwrap()
            .insert(index, (members, fits, why));
    }

    /// N11: decode and measure an incomplete or other-sized group's members
    /// (each fit against the stacked frame, once per process).
    fn prepare_extra(
        &self,
        index: usize,
        path: &Path,
        first: &strehl_raw::Frame,
        serial: bool,
    ) -> Result<()> {
        let Some(others) = self.extra.get(path) else {
            return Ok(());
        };
        let _ = self.noise_of(first);
        let decode = |p: &PathBuf| {
            strehl_raw::decode_serial(p, take_member_buffer())
                .with_context(|| p.display().to_string())
        };
        let members: Vec<strehl_raw::Frame> = if serial {
            others.iter().map(decode).collect::<Result<_>>()?
        } else {
            others.par_iter().map(decode).collect::<Result<_>>()?
        };
        let mut key = vec![path.to_path_buf()];
        key.extend(others.iter().cloned());
        let key = samples_key(key);
        let known = measured_extras().lock().unwrap().get(&key).cloned();
        let fits = match known {
            Some(f) => f,
            None => {
                let f = if serial {
                    on_one_thread(|| crate::measured_assembly::measure_members(first, &members))
                } else {
                    crate::measured_assembly::measure_members(first, &members)
                };
                measured_extras().lock().unwrap().insert(key, f.clone());
                f
            }
        };
        let why = if members.len() < 4 {
            "an incomplete group"
        } else {
            "a group of more than four members"
        };
        self.record(index, path, |r| {
            r.verdict = Verdict::Pending;
            r.reason = Some(why.into());
        });
        self.keep_for_assembly(index, members, fits, why);
        Ok(())
    }

    /// N11 (`STREHL_PIXEL_SHIFT_ASSEMBLY`): rebuild frame `index` from its
    /// group's members kept by [`Self::prepare_with`], in place, and park the
    /// virtual group the gather then assembles
    /// ([`crate::measured_assembly`]). Nothing to do with the switch at its
    /// default, or for a frame not kept. A group with nothing placed stays
    /// what the default makes of it (member 1 alone).
    pub fn assemble_measured(
        &self,
        index: usize,
        frame: &mut strehl_raw::Frame,
        serial: bool,
    ) -> Result<()> {
        if !self.assembly.active() {
            return Ok(());
        }
        let _ = serial;
        // P4: a group kept for the exact assembly (none in other modes).
        if self.assembly.exact() {
            let kept = self.exact_members.lock().unwrap().remove(&index);
            if let Some(kept) = kept {
                return self.assemble_exact(index, frame, kept);
            }
        }
        let Some((members, fits, why)) = self.measured_members.lock().unwrap().remove(&index)
        else {
            return Ok(());
        };
        self.assemble_n11(index, frame, members, fits, why, true)
    }

    /// N11's rebuild of frame `index` from `members` placed by `fits`.
    /// `tested`: the samples went through [`Self::repair_hits`]. Those the
    /// exact assembly hands back did not, and their fields keep the plain
    /// key: they are what a render without the speck switch measures.
    fn assemble_n11(
        &self,
        index: usize,
        frame: &mut strehl_raw::Frame,
        members: Vec<strehl_raw::Frame>,
        fits: Vec<crate::measured_assembly::MemberFit>,
        why: &'static str,
        tested: bool,
    ) -> Result<()> {
        let noise = self
            .noise
            .get()
            .context("a group was kept for assembly before the noise model")?;
        let sign = self.assembly.sign();
        let params = crate::measured_assembly::PARAMS;
        // Each member's placement field over the frame, once per process.
        let key = samples_key(
            std::iter::once(frame.path.clone())
                .chain(members.iter().map(|m| m.path.clone()))
                .collect(),
        );
        let known = measured_fields().lock().unwrap().get(&key).cloned();
        // P4 step 2: a group placed from its windows has other fits than
        // the journal's, so its fields are neither read nor kept there.
        let windowed = members.len() == 3
            && offsets::windowed()
                .lock()
                .unwrap()
                .get(&MeasurementKey {
                    members: [
                        frame.path.clone(),
                        members[0].path.clone(),
                        members[1].path.clone(),
                        members[2].path.clone(),
                    ],
                    noise: model_key(noise),
                })
                .is_some_and(|w| w.used);
        // Then the journal (a four-shot group): measured by an earlier render.
        let journal_key = match (self.journal.as_ref(), members.len()) {
            _ if windowed => None,
            (Some(_), 3) => GroupJournal::key(
                [
                    frame.path.as_path(),
                    members[0].path.as_path(),
                    members[1].path.as_path(),
                    members[2].path.as_path(),
                ],
                noise,
            )
            .and_then(|k| if tested { repaired_key(k) } else { Some(k) }),
            _ => None,
        };
        let known = known.or_else(|| {
            let (j, k) = (self.journal.as_ref()?, journal_key.as_ref()?);
            let f = j.get_fields(k)?;
            measured_fields()
                .lock()
                .unwrap()
                .insert(key.clone(), f.clone());
            Some(f)
        });
        let fields = match known {
            Some(f) => f,
            None => {
                // On the shared pool even from a serial decoder thread: one
                // refused group's fits held the fold for seconds on one thread
                // while the other decoder threads idled (rule 51 timing,
                // 2026-11-29). Its loops are ordered, so the result is the same.
                let f = crate::measured_assembly::measure_fields(frame, &members, &fits);
                measured_fields().lock().unwrap().insert(key, f.clone());
                if let (Some(j), Some(k)) = (self.journal.as_ref(), journal_key) {
                    j.append_fields(k, index, &f);
                }
                f
            }
        };
        let run = || {
            crate::measured_assembly::assemble_group(
                frame, members, &fits, &fields, sign, noise, &params,
            )
        };
        // The shared pool, as the fields above (each decoder on its own
        // thread was no faster: 71 s against 68 s on the 2026-11-29 wing).
        let done = run();
        let (outcome, three, _rest) = match done {
            Ok(v) => v,
            Err(members) => {
                if self.said.assembly(&frame.path) {
                    eprintln!(
                        "pixel shift     : frame {index} NOT assembled from measured positions ({}): no member could be placed; folded as the default folds it",
                        crate::measured_assembly::ENV
                    );
                }
                drop(members);
                self.record(index, &frame.path, |r| {
                    r.verdict = Verdict::OneShot;
                    r.members_used = 1;
                });
                return Ok(());
            }
        };
        // The plane's variance scale belongs to this run: kept for its
        // partial rebuilds and carried to the fold on the parked group (not
        // in a process-wide map by frame index, which another run read).
        let noise_scales = self.n11_scale(index, outcome.variance_scale());
        self.record(index, &frame.path, |r| {
            r.verdict = Verdict::Rebuilt;
            r.members_used = outcome.placed;
            r.variance_scale = Some(outcome.variance_scale());
        });
        if self.said.assembly(&frame.path) {
            eprintln!("{}", outcome.report(index, why));
        }
        self.parked.lock().unwrap().insert(
            index,
            crate::align_cmd::MeasuredGroup {
                members: three,
                offsets: crate::measured_assembly::OUTPUT_OFFSETS,
                gains: [1.0; 4],
                residuals: None,
                keep: false,
                noise_scales,
            },
        );
        Ok(())
    }

    /// N11: keep frame `index`'s plane variance scale for this run (not
    /// under `measured-unscaled`, which gates every plane at the stack's
    /// model) and return what the parked group carries to the fold.
    fn n11_scale(&self, index: usize, scale: f32) -> Option<[f32; 3]> {
        if self.assembly == crate::measured_assembly::Mode::Unscaled {
            return None;
        }
        self.n11_scales.lock().unwrap().insert(index, scale);
        Some([scale; 3])
    }

    /// N11: whether frame `index` (at `path`) is assembled from measured
    /// positions in this process, so it is decoded whole, never by rows.
    pub fn assembles_measured(&self, index: usize, path: &Path) -> bool {
        if !self.assembly.active() {
            return false;
        }
        // P4: under the exact assembly every four-shot group is decoded
        // whole (its assembly is not built over rows).
        if self.assembly.exact() && self.members.contains_key(path) {
            return true;
        }
        if self.extra.contains_key(path) {
            return true;
        }
        let (Some(others), Some(noise)) = (self.members.get(path), self.noise.get()) else {
            return false;
        };
        let key = MeasurementKey {
            members: [
                path.to_path_buf(),
                others[0].clone(),
                others[1].clone(),
                others[2].clone(),
            ],
            noise: model_key(noise),
        };
        let m = self.measurement(&key);
        m.is_some_and(|m| self.assembly.takes_passing() || self.gate(index, &m, false).is_some())
    }

    /// N11 for a consumer of only some rows (the optical restoration's
    /// reference tiles, `strehl_raw::decode_rows`): frame `index`'s
    /// four-shot group, already assembled from measured positions in this
    /// process (its fields known, its plane's noise scale recorded), rebuilt
    /// over only the strips those rows need and its four files decoded over
    /// only the rows that reads (`measured_assembly::row_plan`). Returns
    /// member 1 rebuilt and the buffer rows at which it and the parked
    /// virtual group hold the whole assembly's values; `None` when the frame
    /// must be decoded whole instead (any other group, a row the partial
    /// decode could not give).
    pub fn assemble_measured_rows(
        &self,
        index: usize,
        path: &Path,
        rows: &[bool],
    ) -> Result<Option<(strehl_raw::Frame, Vec<bool>)>> {
        if !self.assembly.active() || self.assembly.exact() || self.extra.contains_key(path) {
            return Ok(None);
        }
        let (Some(others), Some(noise)) = (self.members.get(path), self.noise.get()) else {
            return Ok(None);
        };
        let key = MeasurementKey {
            members: [
                path.to_path_buf(),
                others[0].clone(),
                others[1].clone(),
                others[2].clone(),
            ],
            noise: model_key(noise),
        };
        let Some(m) = self.measurement(&key) else {
            return Ok(None);
        };
        let reason = self.gate(index, &m, false);
        if reason.is_none() && !self.assembly.takes_passing() {
            return Ok(None);
        }
        let samples = samples_key(key.members.to_vec());
        let Some(fields) = measured_fields().lock().unwrap().get(&samples).cloned() else {
            return Ok(None);
        };
        let Some(scale) = self.n11_scales.lock().unwrap().get(&index).copied() else {
            return Ok(None);
        };
        let fits = crate::measured_assembly::fits_of_check(&m.check);
        let sign = self.assembly.sign();
        // Member 1 over the wanted rows and a margin the plan needs at most
        // (a member shifted by MAX_SHIFT, a field of a few photosites), then
        // again if its plan reads further.
        let margin = 320usize;
        let mut wide = vec![false; rows.len()];
        for (b, _) in rows.iter().enumerate().filter(|(_, v)| **v) {
            wide[b.saturating_sub(margin)..(b + margin + 1).min(rows.len())].fill(true);
        }
        let (mut first, mut held) = strehl_raw::decode_rows(path, &wide, None)?;
        let (plan, input) = crate::measured_assembly::row_plan(&first, &fits, &fields, sign, rows);
        let covers = |held: &Option<Vec<bool>>| {
            held.as_ref().is_none_or(|h| {
                input
                    .iter()
                    .enumerate()
                    .all(|(b, v)| !*v || h.get(b).copied().unwrap_or(false))
            })
        };
        if !covers(&held) {
            (first, held) = strehl_raw::decode_rows(path, &input, None)?;
            if !covers(&held) {
                return Ok(None);
            }
        }
        let decoded: Vec<(strehl_raw::Frame, Option<Vec<bool>>)> = others
            .par_iter()
            .map(|p| {
                strehl_raw::decode_rows(p, &input, take_member_buffer())
                    .with_context(|| p.display().to_string())
            })
            .collect::<Result<_>>()?;
        let n = first.buffer_height.max(rows.len());
        let mut all = held.unwrap_or_else(|| vec![true; n]);
        all.resize(n, false);
        let mut members = Vec::with_capacity(3);
        for (frame, r) in decoded {
            if let Some(r) = r {
                for (a, b) in all
                    .iter_mut()
                    .zip(r.iter().chain(std::iter::repeat(&false)))
                {
                    *a &= *b;
                }
            }
            members.push(frame);
        }
        let params = crate::measured_assembly::PARAMS;
        let (three, valid) = match crate::measured_assembly::assemble_group_rows(
            &mut first, members, &fits, &fields, sign, noise, &params, &plan, &all,
        ) {
            Ok(v) => v,
            Err(members) => {
                if let Ok(three) = <[strehl_raw::Frame; 3]>::try_from(members) {
                    recycle_members(three);
                }
                return Ok(None);
            }
        };
        // As the whole decode reports it (`prepare_with`).
        if let Some(reason) = reason {
            self.demoted.lock().unwrap().push((index, reason));
        }
        self.parked.lock().unwrap().insert(
            index,
            crate::align_cmd::MeasuredGroup {
                members: three,
                offsets: crate::measured_assembly::OUTPUT_OFFSETS,
                gains: [1.0; 4],
                residuals: None,
                keep: false,
                noise_scales: Some([scale; 3]),
            },
        );
        Ok(Some((first, valid)))
    }

    /// N11: the other members of an incomplete or other-sized group whose
    /// stacked frame is `path` (none with the switch at its default).
    pub fn extra_members_of(&self, path: &Path) -> Option<&Vec<PathBuf>> {
        self.extra.get(path)
    }

    /// Decode and check frame `index`'s other members; park a passing group.
    pub fn prepare(&self, index: usize, path: &Path, first: &strehl_raw::Frame) -> Result<()> {
        self.prepare_with(index, path, first, false)
    }

    /// [`Self::prepare`]; `serial` decodes the members one after another on
    /// the calling thread (a decode-ahead thread among many) instead of side
    /// by side on the shared pool.
    pub fn prepare_with(
        &self,
        index: usize,
        path: &Path,
        first: &strehl_raw::Frame,
        serial: bool,
    ) -> Result<()> {
        let Some(others) = self.members.get(path) else {
            // N11: an incomplete or other-sized group (none when off).
            if self.assembly.active() {
                return self.prepare_extra(index, path, first, serial);
            }
            return Ok(());
        };
        if self.mode == GroupMode::Member1 {
            self.demoted
                .lock()
                .unwrap()
                .push((index, "member1 comparison arm".into()));
            self.record(index, path, |r| {
                r.verdict = Verdict::OneShot;
                r.reason = Some("member1 comparison arm".into());
            });
            return Ok(());
        }
        let noise = self.noise.get_or_init(|| {
            strehl_core::profile::noise_model_for(
                &first.camera,
                first.iso,
                strehl_core::noise::Levels {
                    black: first.levels.black,
                    white: first.levels.white,
                },
            )
        });
        // A group is measured once per process: the preview, the depth pass
        // and the fold each decode it, and the measurement is a pure function
        // of the four files and the noise model (`measure`).
        let key = MeasurementKey {
            members: [
                path.to_path_buf(),
                others[0].clone(),
                others[1].clone(),
                others[2].clone(),
            ],
            noise: model_key(noise),
        };
        let mut known = self.measurement(&key);
        // Then the journal: measured by an earlier render or `strehl follow`.
        let journal_key = self
            .journal
            .as_ref()
            .and_then(|_| GroupJournal::key([path, &others[0], &others[1], &others[2]], noise));
        if known.is_none()
            && let (Some(j), Some(k)) = (self.journal.as_ref(), journal_key.as_ref())
            && let Some(m) = j.get(k)
        {
            let m = std::sync::Arc::new(m);
            measured_groups()
                .lock()
                .unwrap()
                .insert(key.clone(), std::sync::Arc::clone(&m));
            known = Some(m);
        }
        // P4 step 2 (`STREHL_PIXEL_SHIFT_OFFSETS=windows`): a measurement
        // that could not place the members, measured again from the
        // group's windows, once per process.
        let mut early: Option<[strehl_raw::Frame; 3]> = None;
        let mut replaced = None;
        if let Some(m) = &known
            && self.offsets.remeasures(m, self.residual)
            && !offsets::windowed().lock().unwrap().contains_key(&key)
        {
            let members = decode_members(others, serial)?;
            replaced = self.remeasure(
                index,
                &key,
                journal_key.as_ref(),
                [first, &members[0], &members[1], &members[2]],
                m,
                serial,
            );
            early = Some(members);
        }
        if replaced.is_some() {
            known = replaced;
        }
        let report = self.said.group(&key);
        if let Some(m) = &known
            && let Some(reason) = self.gate(index, m, report)
        {
            // Demoted: the other members are not needed at all, unless
            // N11 assembles the group from measured positions or
            // `STREHL_DEMOTED_MEMBERS` folds them into member 1.
            self.record_measured(index, path, &key, m, Some(&reason));
            // P4: the exact assembly takes what positions answer.
            if self.assembly.exact() {
                match exact::not_taken(Some(&reason)) {
                    None => {
                        let members = match early.take() {
                            Some(members) => members,
                            None => decode_members(others, serial)?,
                        };
                        let windows = offsets::windowed().lock().unwrap().get(&key).cloned();
                        self.keep_for_exact(
                            index,
                            exact::Kept {
                                members,
                                m: std::sync::Arc::clone(m),
                                reason: Some(reason),
                                windows,
                            },
                        );
                        return Ok(());
                    }
                    Some(why) => self.record_not_exact(index, path, why),
                }
            }
            self.demoted.lock().unwrap().push((index, reason));
            if self.assembly.active() {
                let members = match early.take() {
                    Some(members) => members,
                    None => decode_members(others, serial)?,
                };
                self.keep_for_assembly(
                    index,
                    members.into(),
                    crate::measured_assembly::fits_of_check(&m.check),
                    "refused by the gate",
                );
                return Ok(());
            }
            if self.fold_demoted.folds() {
                let members = match early.take() {
                    Some(members) => members,
                    None => decode_members(others, serial)?,
                };
                self.demoted_members
                    .lock()
                    .unwrap()
                    .insert(index, (members, m.check.clone()));
            } else if let Some(members) = early.take() {
                recycle_members(members);
            }
            return Ok(());
        }
        let members = match early.take() {
            Some(members) => members,
            None => decode_members(others, serial)?,
        };
        let (m, reason) = match known {
            // Judged above: it passes.
            Some(m) => (m, None),
            None => {
                let frames = [first, &members[0], &members[1], &members[2]];
                // Under decode-ahead every decoding thread checks its own
                // groups: on a pool of one thread each, not the shared pool
                // the sixteen decoders' checks would contend for (MEASURED,
                // round-2 plan section 3.7: 1.36 core-seconds a group on one
                // thread, about 4.4 CPU-seconds through the shared pool). The
                // sums are added in row order whatever the pool
                // (`a_group_measures_the_same_bits_on_any_pool`).
                let m = std::sync::Arc::new(crate::merge_cmd::fold_trace::time(
                    crate::merge_cmd::fold_trace::Step::GroupCheck,
                    || {
                        if serial {
                            on_one_thread(|| measure(frames, noise))
                        } else {
                            measure(frames, noise)
                        }
                    },
                ));
                if let (Some(j), Some(k)) = (self.journal.as_ref(), journal_key.clone()) {
                    j.append(k, index, &m);
                }
                measured_groups()
                    .lock()
                    .unwrap()
                    .insert(key.clone(), std::sync::Arc::clone(&m));
                // P4 step 2, for a group measured here.
                let m = if self.offsets.remeasures(&m, self.residual)
                    && !offsets::windowed().lock().unwrap().contains_key(&key)
                {
                    self.remeasure(index, &key, journal_key.as_ref(), frames, &m, serial)
                        .unwrap_or(m)
                } else {
                    m
                };
                let reason = self.gate(index, &m, report);
                (m, reason)
            }
        };
        self.record_measured(index, path, &key, &m, reason.as_deref());
        // P4: the exact assembly takes every group whose positions it can
        // use; the others go on as `refused` sends them.
        if self.assembly.exact() {
            match exact::not_taken(reason.as_deref()) {
                None => {
                    let windows = offsets::windowed().lock().unwrap().get(&key).cloned();
                    self.keep_for_exact(
                        index,
                        exact::Kept {
                            members,
                            m: std::sync::Arc::clone(&m),
                            reason,
                            windows,
                        },
                    );
                    return Ok(());
                }
                Some(why) => self.record_not_exact(index, path, why),
            }
        }
        match reason {
            Some(reason) if self.assembly.active() => {
                self.keep_for_assembly(
                    index,
                    members.into(),
                    crate::measured_assembly::fits_of_check(&m.check),
                    "refused by the gate",
                );
                self.demoted.lock().unwrap().push((index, reason));
            }
            None if self.assembly.takes_passing() => {
                self.keep_for_assembly(
                    index,
                    members.into(),
                    crate::measured_assembly::fits_of_check(&m.check),
                    "passed the gate",
                );
            }
            Some(reason) => {
                if self.fold_demoted.folds() {
                    self.demoted_members
                        .lock()
                        .unwrap()
                        .insert(index, (members, m.check.clone()));
                } else {
                    recycle_members(members);
                }
                self.demoted.lock().unwrap().push((index, reason));
            }
            None => {
                let c = &m.check;
                self.parked.lock().unwrap().insert(
                    index,
                    crate::align_cmd::MeasuredGroup {
                        members,
                        offsets: c.offsets,
                        gains: c.gains,
                        residuals: self.residual.sign().map(|s| (c.residual, s)),
                        keep: false,
                        noise_scales: None,
                    },
                );
            }
        }
        Ok(())
    }

    /// Plan P2 (`STREHL_SITE_HITS=reject`): test and repair frame `index`'s
    /// group, parked by [`Self::prepare_with`], in place ([`crate::site_hits`]).
    /// A plane with no parked group is folded untested, and counted. Nothing
    /// at all with the switch off.
    pub fn repair_hits(
        &self,
        index: usize,
        path: &Path,
        first: &mut strehl_raw::Frame,
        serial: bool,
    ) -> Result<()> {
        if !crate::site_hits::active()? {
            return Ok(());
        }
        let parked = self.parked.lock().unwrap().remove(&index);
        let Some(mut group) = parked else {
            // A group refused by the gate and kept for N11's rebuild (the
            // default `refused` assembly): its members are decoded, and its
            // fits say where each landed. Tested when every member was
            // measured, at its measured position rounded to a photosite.
            // Taken out of the map for the test and put back, so other decoder
            // threads are not held behind it.
            let kept = self.measured_members.lock().unwrap().remove(&index);
            if let Some(mut entry) = kept {
                let (members, fits, _) = &mut entry;
                let placed = fits.len() == 3
                    && fits
                        .iter()
                        .all(|f| f.structure > crate::measured_assembly::MEASURED);
                let mut done = Ok(());
                if let (true, Ok(members)) = (
                    placed,
                    <&mut [strehl_raw::Frame; 3]>::try_from(members.as_mut_slice()),
                ) {
                    let at = |k: usize| {
                        let f = &fits[k];
                        (
                            (f.offset.0 as f64 + f.residual[0]).round() as isize,
                            (f.offset.1 as f64 + f.residual[1]).round() as isize,
                        )
                    };
                    let offsets = [(0, 0), at(0), at(1), at(2)];
                    let gains = [1.0, fits[0].gain, fits[1].gain, fits[2].gain];
                    done = crate::site_hits::repair(
                        index,
                        first,
                        members,
                        &offsets,
                        &gains,
                        self.noise.get(),
                        !serial,
                    );
                } else {
                    crate::site_hits::untested(index, path, "rebuilt with a member not measured");
                }
                self.measured_members.lock().unwrap().insert(index, entry);
                return done;
            }
            let why = if self.members.contains_key(path) {
                "folded as one shot or assembled exactly"
            } else {
                "one-shot capture"
            };
            crate::site_hits::untested(index, path, why);
            return Ok(());
        };
        let done = crate::site_hits::repair(
            index,
            first,
            &mut group.members,
            &group.offsets,
            &group.gains,
            self.noise.get(),
            !serial,
        );
        self.parked.lock().unwrap().insert(index, group);
        done
    }

    /// Survey Q26 (`STREHL_DEMOTED_MEMBERS`): fold frame `index`'s demoted
    /// group's members, decoded by [`Self::prepare_with`], into `first`
    /// (its member 1) at their measured offsets plus residuals
    /// ([`crate::demoted_members`]). Nothing to do for an assembled, ordinary
    /// or undecoded frame, or with the switch off.
    pub fn fold_demoted(&self, index: usize, first: &mut strehl_raw::Frame) -> Result<()> {
        if !self.fold_demoted.folds() {
            return Ok(());
        }
        let Some((members, check)) = self.demoted_members.lock().unwrap().remove(&index) else {
            return Ok(());
        };
        let noise = self
            .noise
            .get()
            .context("a demoted group was decoded before the noise model")?;
        let placed = crate::demoted_members::placements(&check, first, &members, self.fold_demoted);
        let folded = crate::demoted_members::fold_into(first, &members, &placed, noise);
        // `STREHL_DEMOTED_NOISE` (default off) gates this plane at its samples.
        crate::demoted_noise::record_folded(index, folded.samples_per_site() as f32);
        recycle_members(members);
        if self.said.fold(&first.path) {
            eprintln!(
                "{}",
                crate::demoted_members::report(index, &placed, &folded)
            );
        }
        Ok(())
    }

    /// Whether frame `index` (member 1 at `path`) is a group this process
    /// measured and demoted, whose members `STREHL_DEMOTED_MEMBERS` folds:
    /// such a frame is decoded whole, never by rows (`prepare_rows`
    /// decodes no member of a demoted group).
    pub fn folds_members_of(&self, index: usize, path: &Path) -> bool {
        if !self.fold_demoted.folds() {
            return false;
        }
        let (Some(others), Some(noise)) = (self.members.get(path), self.noise.get()) else {
            return false;
        };
        let key = MeasurementKey {
            members: [
                path.to_path_buf(),
                others[0].clone(),
                others[1].clone(),
                others[2].clone(),
            ],
            noise: model_key(noise),
        };
        let m = self.measurement(&key);
        m.is_some_and(|m| self.gate(index, &m, false).is_some())
    }

    /// [`Self::prepare`] for a member 1 decoded in part
    /// (`strehl_raw::decode_rows`): only for a group this process has
    /// already measured (a measurement needs whole members), whose members
    /// are then decoded over the same `rows`. Returns the buffer rows every
    /// member holds (`None`: every row). An unmeasured group is an error, so
    /// the caller decodes the frame in full instead.
    pub fn prepare_rows(
        &self,
        index: usize,
        path: &Path,
        first: &strehl_raw::Frame,
        rows: &[bool],
    ) -> Result<Option<Vec<bool>>> {
        let Some(others) = self.members.get(path) else {
            return Ok(None);
        };
        if self.mode == GroupMode::Member1 {
            self.demoted
                .lock()
                .unwrap()
                .push((index, "member1 comparison arm".into()));
            return Ok(None);
        }
        let noise = self.noise.get_or_init(|| {
            strehl_core::profile::noise_model_for(
                &first.camera,
                first.iso,
                strehl_core::noise::Levels {
                    black: first.levels.black,
                    white: first.levels.white,
                },
            )
        });
        let key = MeasurementKey {
            members: [
                path.to_path_buf(),
                others[0].clone(),
                others[1].clone(),
                others[2].clone(),
            ],
            noise: model_key(noise),
        };
        let m = self
            .measurement(&key)
            .with_context(|| format!("frame {index}: group not measured in this process"))?;
        if let Some(reason) = self.gate(index, &m, false) {
            self.demoted.lock().unwrap().push((index, reason));
            return Ok(None);
        }
        let decoded: Vec<(strehl_raw::Frame, Option<Vec<bool>>)> = others
            .par_iter()
            .map(|p| {
                strehl_raw::decode_rows(p, rows, take_member_buffer())
                    .with_context(|| p.display().to_string())
            })
            .collect::<Result<_>>()?;
        let mut valid: Option<Vec<bool>> = None;
        let mut frames = Vec::with_capacity(3);
        for (frame, rows) in decoded {
            if let Some(r) = rows {
                valid = Some(match valid {
                    Some(v) => v.iter().zip(&r).map(|(a, b)| *a && *b).collect(),
                    None => r,
                });
            }
            frames.push(frame);
        }
        let members: [strehl_raw::Frame; 3] = frames
            .try_into()
            .map_err(|_| anyhow::anyhow!("group size changed"))?;
        let c = &m.check;
        self.parked.lock().unwrap().insert(
            index,
            crate::align_cmd::MeasuredGroup {
                members,
                offsets: c.offsets,
                gains: c.gains,
                residuals: self.residual.sign().map(|s| (c.residual, s)),
                keep: false,
                noise_scales: None,
            },
        );
        Ok(valid)
    }

    /// P4 step 2: measure the group `key` again from its windows (see
    /// [`offsets`]), keep what they said, and with every member placed
    /// return the measurement that replaces the witness's in this process.
    #[allow(clippy::too_many_arguments)]
    fn remeasure(
        &self,
        index: usize,
        key: &MeasurementKey,
        journal_key: Option<&JournalKey>,
        frames: [&strehl_raw::Frame; 4],
        witness: &GroupMeasurement,
        serial: bool,
    ) -> Option<std::sync::Arc<GroupMeasurement>> {
        let noise = self.noise.get()?;
        let residual = self.residual;
        // The journal's record of these files, model, settings and mode:
        // what measuring would make, bit for bit.
        let id = build_identity().map(|b| {
            windows_record_id(
                &format!("{:?}", offsets::window_settings(noise)),
                residual,
                b,
            )
        });
        let journal = self
            .journal
            .as_ref()
            .zip(journal_key)
            .zip(id.as_deref())
            .map(|((j, k), id)| (j, k, id));
        let kept = journal.and_then(|(j, k, id)| j.get_windows(k, id));
        let w = match kept {
            Some(w) => w,
            None => {
                let run = || measure_windows(frames, noise, residual, witness);
                let (_, w) = crate::merge_cmd::fold_trace::time(
                    crate::merge_cmd::fold_trace::Step::GroupCheck,
                    || if serial { on_one_thread(run) } else { run() },
                );
                if let Some((j, k, id)) = journal {
                    j.append_windows(k.clone(), id, index, &w);
                }
                w
            }
        };
        eprintln!(
            "pixel shift     : frame {index} offsets from its own windows ({OFFSETS_ENV}={}): {}",
            self.offsets.name(),
            offsets::windows_note(&w)
        );
        let replacement = w.replacement.clone();
        offsets::windowed()
            .lock()
            .unwrap()
            .insert(key.clone(), std::sync::Arc::new(w));
        // Not into the witness's cache: a run under `witness` in this
        // process must still read the witness's measurement.
        replacement.map(|r| self.as_judged(r))
    }

    /// The replacement as this run's gate reads it: under `windows-first`
    /// its pair test reads the windows ([`offsets::pairs_from_windows`]).
    /// Applied on reading, so the process's cache keeps one replacement for
    /// both modes.
    fn as_judged(&self, r: std::sync::Arc<GroupMeasurement>) -> std::sync::Arc<GroupMeasurement> {
        if self.offsets == OffsetsMode::WindowsFirst {
            std::sync::Arc::new(offsets::pairs_from_windows(&r))
        } else {
            r
        }
    }

    /// The measurement this run judges group `key` by: under
    /// `STREHL_PIXEL_SHIFT_OFFSETS=windows`, the one its windows replaced
    /// the witness's with, where they did; otherwise the witness's, as the
    /// process measured it.
    fn measurement(&self, key: &MeasurementKey) -> Option<std::sync::Arc<GroupMeasurement>> {
        if self.offsets.reads_windows()
            && let Some(r) = offsets::windowed()
                .lock()
                .unwrap()
                .get(key)
                .and_then(|w| w.replacement.clone())
        {
            return Some(self.as_judged(r));
        }
        measured_groups().lock().unwrap().get(key).cloned()
    }

    /// P4 step 1: frame `index`'s measurement and the gate's verdict on it.
    fn record_measured(
        &self,
        index: usize,
        path: &Path,
        key: &MeasurementKey,
        m: &GroupMeasurement,
        reason: Option<&str>,
    ) {
        let windows = offsets::windowed().lock().unwrap().get(key).cloned();
        let (active, passing) = (self.assembly.active(), self.assembly.takes_passing());
        let compensated = self.residual.sign().is_some();
        self.record(index, path, |r| {
            r.measured(m, windows);
            r.reason = reason.map(str::to_owned);
            match reason {
                None if passing => r.verdict = Verdict::Pending,
                None => {
                    r.verdict = Verdict::Assembled;
                    r.compensated = compensated;
                    r.members_used = 4;
                }
                Some(_) if active => r.verdict = Verdict::Pending,
                Some(_) => {
                    r.verdict = Verdict::OneShot;
                    r.members_used = 1;
                }
            }
        });
    }

    /// The verdict this stack's mode gives frame `index`'s measured group,
    /// reported on stderr when `report` (once per group and process).
    fn gate(&self, index: usize, m: &GroupMeasurement, report: bool) -> Option<String> {
        let c = &m.check;
        // The ungated arm keeps only the structural refusals: offsets that do
        // not cover the lattice or cannot be measured.
        match (self.mode, judge(m, self.residual)) {
            (GroupMode::Ungated, Some(r))
                if c.parities && c.precision[1..].iter().all(|p| *p > 0.8) =>
            {
                if report {
                    eprintln!("pixel shift     : frame {index} assembled despite: {r}");
                }
                None
            }
            (_, Some(r)) => {
                if report {
                    eprintln!("pixel shift     : frame {index} demoted to member 1: {r}");
                }
                Some(r)
            }
            (_, None) => None,
        }
    }

    /// The other three members of the group whose member 1 is `path`.
    pub fn members_of(&self, path: &Path) -> Option<&[PathBuf; 3]> {
        self.members.get(path)
    }

    pub(crate) fn take(&self, index: usize) -> Option<crate::align_cmd::MeasuredGroup> {
        self.parked.lock().unwrap().remove(&index)
    }

    /// Park a group taken with [`Self::take`] again, for the fold.
    pub(crate) fn park(&self, index: usize, group: crate::align_cmd::MeasuredGroup) {
        self.parked.lock().unwrap().insert(index, group);
    }

    /// Each demoted frame once, in frame order. A frame can be decoded more
    /// than once in a render (`STREHL_AXIAL_CA` gathers red and blue a second
    /// time), and each decode records its demotion.
    pub fn demoted(&self) -> Vec<(usize, String)> {
        let mut d = self.demoted.lock().unwrap().clone();
        d.sort_by_key(|(i, _)| *i);
        d.dedup_by_key(|(i, _)| *i);
        d
    }

    /// Whether frame `index`'s group was demoted (lane gate-windows: its
    /// member 1 is then kept as decoded, before a rebuild or fold replaces
    /// it, for the restoration's member-1 plan).
    pub fn is_demoted(&self, index: usize) -> bool {
        self.demoted
            .lock()
            .unwrap()
            .iter()
            .any(|(i, _)| *i == index)
    }
}

#[cfg(test)]
pub(crate) mod tests {
    use super::*;

    /// Lane gate-windows, rule 51: a journaled windows record is read back
    /// only under its own key and identity. A changed RAW member (its
    /// archive SHA-256), another noise model, another residual mode, other
    /// estimator settings or another build each find nothing, so the group
    /// is measured again; the record itself survives a new process (read
    /// back from the file).
    /// Review, fifth pass: a binary renamed away while it runs and replaced
    /// at its path by another build. The handle opened before the swap still
    /// reads the first file, so the identity is the running code's; a read by
    /// path (the code before this fix) gives the new file's.
    #[test]
    fn a_handle_opened_before_a_swap_hashes_the_file_it_opened() {
        use sha2::Digest;
        let dir = std::env::temp_dir().join(format!("gw-swap-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let exe = dir.join("strehl.exe");
        std::fs::write(&exe, b"the build that runs").unwrap();
        let handle = std::fs::File::open(&exe).unwrap();
        std::fs::rename(&exe, dir.join("old.exe")).unwrap();
        std::fs::write(&exe, b"the build copied in").unwrap();
        let running = hex(&sha2::Sha256::digest(b"the build that runs"));
        let copied = hex(&sha2::Sha256::digest(b"the build copied in"));
        assert_eq!(hash_file(&handle).as_deref(), Some(running.as_str()));
        // Twice: the read starts from the file's start each time.
        assert_eq!(hash_file(&handle).as_deref(), Some(running.as_str()));
        let by_path = std::fs::File::open(&exe).unwrap();
        assert_eq!(hash_file(&by_path).as_deref(), Some(copied.as_str()));
        drop((handle, by_path));
        std::fs::remove_dir_all(&dir).unwrap();
    }

    #[test]
    fn a_windows_record_is_read_only_under_its_own_key_and_identity() {
        let dir = std::env::temp_dir().join(format!(
            "gw-windows-journal-{}-{:?}",
            std::process::id(),
            std::thread::current().id()
        ));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).unwrap();
        let member = windows_test_member();
        let w = offsets::WindowRemeasure {
            placement: strehl_core::pixel_shift_windows::Placement {
                members: [member, member, member],
                windows: vec![[10, 20]],
                level_dn: 300.0,
                fits: Vec::new(),
            },
            witness_reason: String::new(),
            used: false,
            replacement: None,
        };
        let journal = GroupJournal {
            path: dir.join("j.jsonl"),
            records: Default::default(),
            fields_path: dir.join("j.fields.jsonl"),
            fields: Default::default(),
            windows_path: dir.join("j.windows.jsonl"),
            windows: Default::default(),
            written: Default::default(),
            used: Default::default(),
            version: GROUP_CHECK_VERSION,
        };
        let shas = || ["a".to_string(), "b".into(), "c".into(), "d".into()];
        let key: JournalKey = (shas(), "noise-1".into());
        let id = windows_record_id("settings-1", ResidualMode::Compensate, "build-1");
        journal.append_windows(key.clone(), &id, 3, &w);
        assert!(journal.get_windows(&key, &id).is_some());
        // Read back from the file, as a later process does.
        let loaded = load_windows(&journal.windows_path, GROUP_CHECK_VERSION);
        assert!(loaded.contains_key(&(key.clone(), id.clone())));
        // Lane qf-gate: a process with the gain term does not read it.
        assert!(load_windows(&journal.windows_path, version_of(true)).is_empty());
        // Each input change misses.
        let mut changed = shas();
        changed[2] = "c-retaken".into();
        assert!(
            journal
                .get_windows(&(changed, "noise-1".into()), &id)
                .is_none()
        );
        assert!(
            journal
                .get_windows(&(shas(), "noise-2".into()), &id)
                .is_none()
        );
        for other in [
            windows_record_id("settings-1", ResidualMode::Negate, "build-1"),
            windows_record_id("settings-2", ResidualMode::Compensate, "build-1"),
            windows_record_id("settings-1", ResidualMode::Compensate, "build-2"),
        ] {
            assert!(journal.get_windows(&key, &other).is_none(), "{other}");
            assert!(!loaded.contains_key(&(key.clone(), other)));
        }
        let _ = std::fs::remove_dir_all(&dir);
    }

    fn windows_test_member() -> strehl_core::pixel_shift_windows::MemberPosition {
        strehl_core::pixel_shift_windows::MemberPosition {
            position: [0.5, -1.0],
            spread: [0.01, 0.02],
            binned: [0.5, -1.0],
            gain: 1.0,
            accepted: true,
            reason: None,
            sigma: [0.002, 0.002],
            windows_used: 10,
        }
    }

    /// Lane p4c: each pass says each group's demotion and rebuild once, even
    /// when an earlier pass of the process (the lateral-colour preview) said
    /// it already; the desktop reads only the render pass. Until 2026-12-11
    /// the second pass stayed silent (19 rebuilt planes on the desktop's
    /// Checks tab against 22 in the render, frontier product stack).
    #[test]
    fn each_pass_says_its_own_groups() {
        let key = MeasurementKey {
            members: ["a", "b", "c", "d"].map(PathBuf::from),
            noise: "model".into(),
        };
        let (preview, render) = (Said::default(), Said::default());
        assert!(preview.group(&key));
        assert!(!preview.group(&key), "once within a pass");
        assert!(render.group(&key), "and again in the next pass");
        let path = Path::new("frame-000001.ARW");
        assert!(preview.assembly(path) && !preview.assembly(path) && render.assembly(path));
        assert!(preview.fold(path) && !preview.fold(path) && render.fold(path));
    }

    #[test]
    fn the_stillness_scatter_removes_the_actuators_offsets_and_reads_the_motion() {
        // The actuator's offsets alone (the same at every plane): no motion.
        let actuator = [[0.0, 0.0], [0.02, -0.98], [0.99, -0.99], [0.98, 0.01]];
        let still = vec![actuator; 40];
        let [x, y] = member_scatter(&still).unwrap();
        assert!(x < 1e-12 && y < 1e-12, "{x} {y}");
        // Planted motion: members 2-4 moved by +-0.1 px across and +-0.05 px
        // down, alternating, so the rms is exactly those amplitudes.
        let moved: Vec<_> = (0..40)
            .map(|i| {
                let s = if i % 2 == 0 { 1.0 } else { -1.0 };
                let mut g = actuator;
                for m in &mut g[1..] {
                    m[0] += 0.1 * s;
                    m[1] += 0.05 * s;
                }
                g
            })
            .collect();
        let [x, y] = member_scatter(&moved).unwrap();
        assert!(
            (x - 0.1).abs() < 1e-12 && (y - 0.05).abs() < 1e-12,
            "{x} {y}"
        );
        // Too few groups to say.
        assert_eq!(member_scatter(&moved[..STILLNESS_MIN_GROUPS - 1]), None);
        // A group with a member the fit could not read is left out.
        let mut c = GroupCheck {
            offsets: [(0, 0), (0, -1), (1, -1), (1, 0)],
            precision: [1.0; 4],
            residual: [[0.0; 2]; 4],
            gains: [1.0; 4],
            parities: true,
        };
        assert!(member_placements(&c).is_some());
        c.precision[2] = 0.5;
        assert!(member_placements(&c).is_none());
    }

    /// Q42: a four-shot capture's manifest is named, a one-shot one is not.
    #[test]
    fn a_four_shot_folder_without_assembly_is_said() {
        let four = serde_json::json!({"camera":{"pixel_shift_shots":4},"planned_planes":196});
        let note = four_shot_note(&four).unwrap();
        assert!(
            note.contains("NOT ASSEMBLED") && note.contains("196 planes"),
            "{note}"
        );
        assert!(note.contains("STREHL_PIXEL_SHIFT=remosaic"));
        let one = serde_json::json!({"camera":{"pixel_shift_shots":1},"planned_planes":30});
        assert_eq!(four_shot_note(&one), None);
        assert_eq!(four_shot_note(&serde_json::json!({})), None);
    }

    /// A four-member group of a smooth, textured scene: member `k` sees the
    /// scene shifted by `shifts[k]` photosites, at exposure `gains[k]`, in a
    /// buffer with a margin around the active area.
    pub(crate) fn synthetic_group(
        shifts: [(isize, isize); 4],
        gains: [f32; 4],
    ) -> [strehl_raw::Frame; 4] {
        synthetic_group_of((320, 224), shifts, gains)
    }

    /// [`synthetic_group`] with an active area of `size`.
    fn synthetic_group_of(
        (aw, ah): (usize, usize),
        shifts: [(isize, isize); 4],
        gains: [f32; 4],
    ) -> [strehl_raw::Frame; 4] {
        let (ox, oy) = (8usize, 6usize);
        let (stride, bh) = (aw + 2 * ox, ah + 2 * oy);
        // Triangle waves: only correctly rounded operations, so the samples
        // (and the pinned measurement) are the same on every platform.
        let tri = |t: f32| ((t.rem_euclid(2.0)) - 1.0).abs();
        let scene = |c: usize, x: isize, y: isize| -> f32 {
            let (xf, yf) = (x as f32, y as f32);
            let base = 900.0 + 400.0 * (tri(xf * 0.07) * tri(yf * 0.053));
            let tex = 300.0 * (((x * 7 + y * 13).rem_euclid(17)) as f32 / 17.0);
            [1.0, 1.6, 0.8][c] * (base + tex)
        };
        std::array::from_fn(|k| {
            let mut data = vec![0u16; stride * bh];
            for by in 0..bh {
                for bx in 0..stride {
                    let (ax, ay) = (bx as isize - ox as isize, by as isize - oy as isize);
                    let c = pixel_shift::cfa_colour(ax, ay);
                    // A little deterministic noise, so the witness has some.
                    let n = ((bx * 31 + by * 17 + k * 7) % 11) as f32 - 5.0;
                    let v = 512.0 + gains[k] * scene(c, ax - shifts[k].0, ay - shifts[k].1) + n;
                    data[by * stride + bx] = v.round() as u16;
                }
            }
            strehl_raw::Frame {
                data,
                stride,
                buffer_height: bh,
                active: strehl_raw::Region {
                    x: ox,
                    y: oy,
                    width: aw,
                    height: ah,
                },
                levels: strehl_core::noise::Levels {
                    black: 512.0,
                    white: 15360.0,
                },
                iso: Some(100.0),
                wb_coeffs: [2.0, 1.0, 1.5, f32::NAN],
                xyz_to_cam_rgbe: [[0.0; 3]; 4],
                color_matrices: Vec::new(),
                camera: "synthetic".into(),
                path: PathBuf::from(format!("synthetic-{k}")),
            }
        })
    }

    pub(crate) fn synthetic_noise() -> strehl_core::noise::NoiseModel {
        strehl_core::profile::noise_model_for(
            "synthetic",
            Some(100.0),
            strehl_core::noise::Levels {
                black: 512.0,
                white: 15360.0,
            },
        )
    }

    /// Every number in a measurement, as bits.
    fn bits(m: &GroupMeasurement) -> Vec<u64> {
        let c = &m.check;
        let mut v: Vec<u64> = Vec::new();
        for o in c.offsets {
            v.extend([o.0 as u64, o.1 as u64]);
        }
        v.extend(c.precision.map(f64::to_bits));
        v.extend(c.residual.iter().flatten().map(|x| x.to_bits()));
        v.extend(c.gains.map(f64::to_bits));
        v.push(u64::from(c.parities));
        if let Some(w) = &m.witness {
            v.extend(w.pair_shift.iter().flatten().map(|x| x.to_bits()));
            v.extend(w.pair_members.iter().flatten().map(|x| *x as u64));
            v.push(w.tile_ratio.to_bits());
            v.push(w.local_px.to_bits());
            v.push(w.local_tiles as u64);
        }
        v.extend(m.margins.map(|x| x as u64));
        v.push(u64::from(m.levels_agree));
        v
    }

    /// A journal record holds the measurement exactly: written and read
    /// back, every number has the same bits, for a passing group and for one
    /// whose offsets do not cover the lattice (no witness).
    #[test]
    fn journal_records_round_trip_exactly() {
        let noise = synthetic_noise();
        for shifts in [
            [(0, 0), (1, 0), (1, 1), (0, 1)],
            [(0, 0), (1, 0), (0, 0), (0, 1)],
        ] {
            let frames = synthetic_group(shifts, [1.0, 1.004, 0.997, 1.0]);
            let m = measure([&frames[0], &frames[1], &frames[2], &frames[3]], &noise);
            let line = measurement_json(&m).to_string();
            let back =
                measurement_from_json(&serde_json::from_str(&line).unwrap()).expect("parses");
            assert_eq!(bits(&m), bits(&back), "{shifts:?}");
            assert_eq!(m.witness.is_some(), back.witness.is_some());
        }
        // A torn or foreign value is refused, not half-read.
        assert!(measurement_from_json(&json!({"offsets": [[0, 0]]})).is_none());
    }

    /// N11's member fields go through the journal as exact bits, an absent
    /// field included; a torn value is refused, not half-read.
    #[test]
    fn journal_fields_round_trip_exactly() {
        let f = crate::measured_assembly::Field {
            centre: [4752.0, 3168.0],
            a: [
                [1.234_567_890_123e-5, -3.0e-7],
                [std::f64::consts::PI * 1e-6, 0.0],
            ],
            offset: [0.1 + 0.2, -0.123_456_789],
            rows: None,
        };
        for v in [Some(f), None] {
            let back = field_from_json(&serde_json::from_str(&field_json(&v).to_string()).unwrap())
                .expect("parses");
            assert_eq!(v, back);
            if let (Some(a), Some(b)) = (v, back) {
                assert_eq!(a.offset[0].to_bits(), b.offset[0].to_bits());
                assert_eq!(a.a[1][0].to_bits(), b.a[1][0].to_bits());
            }
        }
        assert!(field_from_json(&json!({"centre": [1]})).is_none());
    }
    /// Pins the group check's output on a synthetic group, in its default
    /// form (the gain term on, journaled at `GROUP_CHECK_VERSION` with
    /// `GAIN_TERM_VERSION_BIT`) and in its off value (`GROUP_CHECK_VERSION`
    /// alone), whatever this process's environment. If this fails, what the
    /// check computes changed: bump `GROUP_CHECK_VERSION` (journaled
    /// measurements of the old code must not be reused), then update the
    /// digests here.
    #[test]
    fn measurement_bits_are_pinned_to_the_check_version() {
        let frames = synthetic_group([(0, 0), (1, 0), (1, 1), (0, 1)], [1.0, 1.004, 0.997, 1.0]);
        let f = [&frames[0], &frames[1], &frames[2], &frames[3]];
        let noise = synthetic_noise();
        let default = group_check_gain_from(None).expect("the default");
        assert!(default, "the gain term is on by default");
        let m = measure_impl_with(f, &noise, false, default).0;
        assert_eq!(
            (version_of(default), digest_of(&m).as_str()),
            (4 | GAIN_TERM_VERSION_BIT, GAIN_PINNED_DIGEST),
            "the default check's output changed: bump GROUP_CHECK_VERSION and update this digest"
        );
        let off = measure_impl_with(f, &noise, false, false).0;
        assert_eq!(
            (version_of(false), digest_of(&off).as_str()),
            (4, PINNED_DIGEST),
            "the off value's output changed: bump GROUP_CHECK_VERSION and update this digest"
        );
    }

    /// [`measurement_bits_are_pinned_to_the_check_version`]'s digest.
    const PINNED_DIGEST: &str = "cfb79cf134f6606bd16bda3cbb4b84cf8d21d4d24bbfa63e4725e736b5983d9c";

    fn digest_of(m: &GroupMeasurement) -> String {
        use sha2::Digest;
        let bytes: Vec<u8> = bits(m).iter().flat_map(|v| v.to_le_bytes()).collect();
        hex(&sha2::Sha256::digest(&bytes))
    }

    /// Q13: the device's group check of the pinned group has the CPU's
    /// pinned digest, and a device check whose normal equations are summed
    /// in another order (the shader's control 1) does not: the digest
    /// catches an order change. `cargo test -p strehl-cli --lib -- --ignored device_measurement`.
    #[cfg(feature = "gpu")]
    #[test]
    #[ignore = "needs a Vulkan GPU with f64"]
    fn device_measurement_bits_are_pinned_to_the_check_version() {
        let frames = synthetic_group([(0, 0), (1, 0), (1, 1), (0, 1)], [1.0, 1.004, 0.997, 1.0]);
        let f = [&frames[0], &frames[1], &frames[2], &frames[3]];
        let noise = synthetic_noise();
        let m = views_of(f);
        let plane = noise.plane(strehl_core::CfaPlane::G1);
        let on_device = |control: u32| {
            let d = strehl_gpu::group_check::group_check_with_control(
                &m,
                CHECK_SEARCH,
                CHECK_STEP,
                CHECK_TILE,
                plane,
                control,
            )
            .expect("a device group check");
            finish_measurement(f, &noise, check_from_fits(d.fits), d.witness).0
        };
        let mirror = on_device(0);
        assert!(
            mirror.witness.is_some(),
            "the pinned group covers the lattice"
        );
        assert_eq!(
            (GROUP_CHECK_VERSION, digest_of(&mirror).as_str()),
            (4, PINNED_DIGEST),
            "the device's group check is not the CPU's"
        );
        assert_ne!(
            digest_of(&on_device(1)),
            PINNED_DIGEST,
            "control: an order change in the normal equations went unnoticed"
        );
        // Through the public path too, self-test included.
        assert!(strehl_gpu::group_check::self_test().is_ok());
        let d =
            strehl_gpu::group_check::group_check(&m, CHECK_SEARCH, CHECK_STEP, CHECK_TILE, plane)
                .expect("group check");
        let through = finish_measurement(f, &noise, check_from_fits(d.fits), d.witness).0;
        assert_eq!(digest_of(&through), PINNED_DIGEST);
    }

    /// Lane qf-gate: the gain term's switch reads on and off, unset or empty
    /// is the default (on, candidate 20), and anything else is an error, not
    /// a silent default.
    #[test]
    fn the_gain_term_switch_reads_on_and_off() {
        assert!(group_check_gain_from(None).unwrap());
        assert!(group_check_gain_from(Some("")).unwrap());
        assert!(group_check_gain_from(Some(" on ")).unwrap());
        assert!(!group_check_gain_from(Some("off")).unwrap());
        assert!(!group_check_gain_from(Some(" 0 ")).unwrap());
        assert!(group_check_gain_from(Some("on")).unwrap());
        assert!(group_check_gain_from(Some("1")).unwrap());
        assert!(group_check_gain_from(Some("yes")).is_err());
        assert_eq!(version_of(false), GROUP_CHECK_VERSION);
        assert_ne!(version_of(true), GROUP_CHECK_VERSION);
        // A later bump of the version does not meet the gain term's.
        for v in GROUP_CHECK_VERSION..GROUP_CHECK_VERSION + 1000 {
            assert_ne!(v, version_of(true));
        }
    }

    /// Lane qf-gate: measurements with and without the gain term are
    /// journaled apart. A journal opened without it reads today's records
    /// (version 4, as the base build wrote them) and none of the gain
    /// term's; one opened with it reads only its own; each form's fields
    /// likewise.
    #[test]
    fn gain_term_measurements_are_journaled_apart() {
        let dir = std::env::temp_dir().join(format!(
            "qf-gate-journal-{}-{:?}",
            std::process::id(),
            std::thread::current().id()
        ));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).unwrap();
        let path = dir.join("j.jsonl");
        let noise = synthetic_noise();
        let frames = synthetic_group([(0, 0), (1, 0), (1, 1), (0, 1)], [1.0, 1.0, 0.9, 1.0]);
        let f = [&frames[0], &frames[1], &frames[2], &frames[3]];
        let off = measure_impl_with(f, &noise, false, false).0;
        let on = measure_impl_with(f, &noise, false, true).0;
        assert_ne!(bits(&off), bits(&on), "the forms differ on a dimmed member");
        let key: JournalKey = (
            ["a".to_string(), "b".into(), "c".into(), "d".into()],
            "noise-1".into(),
        );
        let field = Some(crate::measured_assembly::Field {
            centre: [1.0, 2.0],
            a: [[0.0; 2]; 2],
            offset: [0.25, -0.5],
            rows: None,
        });
        GroupJournal::at_path(path.clone(), version_of(false)).append(key.clone(), 7, &off);
        GroupJournal::at_path(path.clone(), version_of(false)).append_fields(
            key.clone(),
            7,
            &[field, None, None],
        );
        let on_journal = GroupJournal::at_path(path.clone(), version_of(true));
        assert!(
            on_journal.get(&key).is_none(),
            "the gain term read today's record"
        );
        assert!(on_journal.get_fields(&key).is_none());
        on_journal.append(key.clone(), 7, &on);
        let back_off = GroupJournal::at_path(path.clone(), version_of(false));
        let back_on = GroupJournal::at_path(path.clone(), version_of(true));
        assert_eq!(bits(&back_off.get(&key).unwrap()), bits(&off));
        assert_eq!(bits(&back_on.get(&key).unwrap()), bits(&on));
        assert!(back_off.get_fields(&key).is_some());
        assert!(back_on.get_fields(&key).is_none());
        // Today's records keep today's version number: a base build reads them.
        let text = std::fs::read_to_string(&path).unwrap();
        let versions: Vec<u64> = text
            .lines()
            .map(|l| {
                serde_json::from_str::<Value>(l).unwrap()["v"]
                    .as_u64()
                    .unwrap()
            })
            .collect();
        assert_eq!(versions, [4, u64::from(version_of(true))]);
        let _ = std::fs::remove_dir_all(&dir);
    }

    /// Lane qf-gate: pins `measure`'s output with the gain term on the
    /// pinned group, at the gain term's version (the CPU; the device's is
    /// pinned to the same digest below). Without the gain term the pinned
    /// digest above is unchanged.
    #[test]
    fn gain_term_measurement_bits_are_pinned() {
        let frames = synthetic_group([(0, 0), (1, 0), (1, 1), (0, 1)], [1.0, 1.004, 0.997, 1.0]);
        let f = [&frames[0], &frames[1], &frames[2], &frames[3]];
        let m = measure_impl_with(f, &synthetic_noise(), false, true).0;
        assert_eq!(
            (version_of(true), digest_of(&m).as_str()),
            (
                GROUP_CHECK_VERSION | GAIN_TERM_VERSION_BIT,
                GAIN_PINNED_DIGEST
            ),
            "the gain term's output changed: bump GROUP_CHECK_VERSION and update this digest"
        );
        let off = measure_impl_with(f, &synthetic_noise(), false, false).0;
        assert_eq!(digest_of(&off), PINNED_DIGEST);
    }

    /// [`gain_term_measurement_bits_are_pinned`]'s digest.
    const GAIN_PINNED_DIGEST: &str =
        "5c176a3c68e27883adb8da234529536e7ea502e3d885e8b36777101850f4986d";

    /// Lane qf-gate's fixture as two tests (candidate 20, the gain term on by
    /// default). Member 3 of a group gets `light` of member 1's (on a
    /// pedestal, as a lit subject); `place` puts it where it belongs or a
    /// whole photosite off.
    fn dimmed_group(light: f32, place: (isize, isize)) -> [strehl_raw::Frame; 4] {
        let gains = [1.0, 1.0, light, 1.0];
        let mut f = synthetic_group([(0, 0), (1, 0), place, (0, 1)], gains);
        for (fr, g) in f.iter_mut().zip(gains) {
            for v in fr.data.iter_mut() {
                *v = (f32::from(*v) + g * 3000.0).round() as u16;
            }
        }
        f
    }

    /// A member at 90 % of member 1's light, inside the bound: with the gain
    /// term (the default) the group passes with all four members at their
    /// places; the same member a whole photosite off its place is refused
    /// with the gain term and without it.
    #[test]
    fn a_member_at_ninety_percent_passes_with_four_members() {
        let noise = synthetic_noise();
        let r = ResidualMode::Compensate;
        let g = dimmed_group(0.90, (1, 1));
        let f = [&g[0], &g[1], &g[2], &g[3]];
        let on = measure_impl_with(f, &noise, false, true).0;
        assert_eq!(demotion_in(&on, r, true), None, "{:?}", on.check);
        assert_eq!(on.check.offsets, [(0, 0), (1, 0), (1, 1), (0, 1)]);
        assert!(
            on.check.precision.iter().all(|&p| p > 0.99),
            "{:?}",
            on.check
        );
        assert!(
            (on.check.gains[2] - 0.90).abs() < 2e-3,
            "{:?}",
            on.check.gains
        );
        let slipped = dimmed_group(0.90, (2, 1));
        let f = [&slipped[0], &slipped[1], &slipped[2], &slipped[3]];
        for gain_term in [false, true] {
            let m = measure_impl_with(f, &noise, false, gain_term).0;
            assert!(
                demotion_in(&m, r, gain_term).is_some(),
                "gain term {gain_term}: {:?}",
                m.check
            );
        }
    }

    /// A member at 85 % of member 1's light, outside the 1.15 bound: with the
    /// gain term (the default) the group is placed (its offsets are read
    /// right) but refused as a change of light, with a retake. Without it
    /// (the off value) it is refused too, as before the lane: the member's
    /// structure falls under 0.8 and its offset is misread, as the quality
    /// hunt saw on night 11's group 14.
    #[test]
    fn a_member_at_eighty_five_percent_is_refused_as_a_change_of_light() {
        let noise = synthetic_noise();
        let r = ResidualMode::Compensate;
        let g = dimmed_group(0.85, (1, 1));
        let f = [&g[0], &g[1], &g[2], &g[3]];
        let on = measure_impl_with(f, &noise, false, true).0;
        assert_eq!(on.check.offsets, [(0, 0), (1, 0), (1, 1), (0, 1)]);
        assert!(on.check.precision[2] > 0.99, "{:?}", on.check);
        assert!(
            (on.check.gains[2] - 0.85).abs() < 2e-3,
            "{:?}",
            on.check.gains
        );
        let (reason, retake) = demotion_in(&on, r, true).expect("refused for its light");
        assert!(reason.contains("members differ in light"), "{reason}");
        assert!(reason.contains("the light changed"), "{reason}");
        assert!(retake, "a retake helps a change of light");
        let off = measure_impl_with(f, &noise, false, false).0;
        assert!(off.check.precision[2] < 0.8, "{:?}", off.check);
        assert!(
            demotion_in(&off, r, false).is_some(),
            "the off value: {:?}",
            off.check
        );
    }

    /// Lane qf-gate: the device's group check with the gain term has the
    /// CPU's pinned gain-term digest, and an order change in its normal
    /// equations (control 1) does not.
    /// `cargo test -p strehl-cli --lib -- --ignored device_gain_term`.
    #[cfg(feature = "gpu")]
    #[test]
    #[ignore = "needs a Vulkan GPU with f64"]
    fn device_gain_term_measurement_bits_are_pinned() {
        let frames = synthetic_group([(0, 0), (1, 0), (1, 1), (0, 1)], [1.0, 1.004, 0.997, 1.0]);
        let f = [&frames[0], &frames[1], &frames[2], &frames[3]];
        let noise = synthetic_noise();
        let m = views_of(f);
        let plane = noise.plane(strehl_core::CfaPlane::G1);
        let on_device = |control: u32| {
            let d = strehl_gpu::group_check::group_check_with_control_gain(
                &m,
                CHECK_SEARCH,
                CHECK_STEP,
                CHECK_TILE,
                plane,
                control,
                true,
            )
            .expect("a device group check");
            finish_measurement(f, &noise, check_from_fits(d.fits), d.witness).0
        };
        assert_eq!(digest_of(&on_device(0)), GAIN_PINNED_DIGEST);
        assert_ne!(
            digest_of(&on_device(1)),
            GAIN_PINNED_DIGEST,
            "control: an order change in the gain-term equations went unnoticed"
        );
        assert!(strehl_gpu::group_check::self_test_gain().is_ok());
        let d = strehl_gpu::group_check::group_check_gain_term(
            &m,
            CHECK_SEARCH,
            CHECK_STEP,
            CHECK_TILE,
            plane,
            true,
        )
        .expect("group check");
        let through = finish_measurement(f, &noise, check_from_fits(d.fits), d.witness).0;
        assert_eq!(digest_of(&through), GAIN_PINNED_DIGEST);
        // And off through the same entry is today's.
        let d = strehl_gpu::group_check::group_check_gain_term(
            &m,
            CHECK_SEARCH,
            CHECK_STEP,
            CHECK_TILE,
            plane,
            false,
        )
        .expect("group check");
        let off = finish_measurement(f, &noise, check_from_fits(d.fits), d.witness).0;
        assert_eq!(digest_of(&off), PINNED_DIGEST);
    }

    /// Lane qf-gate, control 6: on every complete four-shot group of real
    /// captures, the device's group check equals the CPU's, every number bit
    /// for bit, without and with the gain term; each arm's witness verdict
    /// is printed (`QFDEV` lines) for the count of what changes.
    ///   QF_DIRS="dir1;dir2" cargo test --release -p strehl-cli --lib qf_device_matches_cpu -- --ignored --nocapture
    #[cfg(feature = "gpu")]
    #[test]
    #[ignore = "lane qf-gate: needs real captures and a Vulkan GPU with f64"]
    fn qf_device_matches_cpu_on_captures() {
        let r = ResidualMode::Compensate;
        let mut compared = 0usize;
        for dir in std::env::var("QF_DIRS")
            .unwrap_or_default()
            .split(';')
            .filter(|d| !d.trim().is_empty())
        {
            let dir = Path::new(dir.trim());
            let name = dir.file_name().unwrap().to_string_lossy().to_string();
            for g in recorded_groups(dir)
                .expect("groups")
                .iter()
                .filter(|g| g.complete && g.files.len() == 4)
            {
                let frames: Vec<strehl_raw::Frame> = g
                    .files
                    .par_iter()
                    .map(|f| strehl_raw::decode(&f.path).expect("decode"))
                    .collect();
                let f = [&frames[0], &frames[1], &frames[2], &frames[3]];
                let noise = strehl_core::profile::noise_model_for(
                    &frames[0].camera,
                    frames[0].iso,
                    strehl_core::noise::Levels {
                        black: frames[0].levels.black,
                        white: frames[0].levels.white,
                    },
                );
                let m = views_of(f);
                let plane = noise.plane(strehl_core::CfaPlane::G1);
                let mut line = format!("QFDEV {name} plane {}", g.plane);
                for gain in [false, true] {
                    let cpu = strehl_gpu::group_check::cpu_group_check_gain(
                        &m,
                        CHECK_SEARCH,
                        CHECK_STEP,
                        CHECK_TILE,
                        plane,
                        gain,
                    );
                    let dev = strehl_gpu::group_check::group_check_gain_term(
                        &m,
                        CHECK_SEARCH,
                        CHECK_STEP,
                        CHECK_TILE,
                        plane,
                        gain,
                    )
                    .expect("a device group check");
                    let (a, b) = (
                        strehl_gpu::group_check::check_bits(&cpu),
                        strehl_gpu::group_check::check_bits(&dev),
                    );
                    let differ = a.iter().zip(&b).filter(|(x, y)| x != y).count();
                    assert!(
                        a.len() == b.len() && differ == 0,
                        "{name} plane {} gain {gain}: {differ} of {} numbers differ",
                        g.plane,
                        a.len()
                    );
                    let cm =
                        finish_measurement(f, &noise, check_from_fits(cpu.fits), cpu.witness).0;
                    let dm =
                        finish_measurement(f, &noise, check_from_fits(dev.fits), dev.witness).0;
                    assert_eq!(bits(&cm), bits(&dm));
                    // The CLI's own CPU path gives the same measurement.
                    let cli = measure_impl_with(f, &noise, false, gain).0;
                    assert_eq!(
                        bits(&cli),
                        bits(&cm),
                        "{name} plane {} gain {gain}",
                        g.plane
                    );
                    line.push_str(&format!(
                        " | {} {} structure {:?} gains {:?} offsets {:?}",
                        if gain { "ON" } else { "off" },
                        judge(&cm, r).unwrap_or_else(|| "pass".into()),
                        cm.check.precision[1..]
                            .iter()
                            .map(|p| (p * 1e3).round() / 1e3)
                            .collect::<Vec<_>>(),
                        cm.check.gains[1..]
                            .iter()
                            .map(|p| (p * 1e4).round() / 1e4)
                            .collect::<Vec<_>>(),
                        &cm.check.offsets[1..],
                    ));
                    compared += 1;
                }
                eprintln!("{line}");
            }
        }
        eprintln!("QFDEV compared {compared} measurements");
        assert!(compared > 0, "no group compared");
    }

    /// Review 2026-12-07 section 3: a fault on the device (its read-back
    /// reported unmapped, as for a lost device) sends the group to the
    /// CPU, which measures it, and the process stays there; before, the
    /// callback's `expect` panicked the decoder thread. It latches this
    /// process onto the CPU, so alone:
    /// `cargo test -p strehl-cli --lib -- --ignored a_device_fault --test-threads 1`.
    #[cfg(feature = "gpu")]
    #[test]
    #[ignore = "needs a Vulkan GPU with f64; leaves the process's group checks on the CPU"]
    fn a_device_fault_measures_the_group_on_the_cpu() {
        use std::sync::atomic::Ordering;
        use strehl_gpu::group_check as gc;
        let frames = synthetic_group([(0, 0), (1, 0), (1, 1), (0, 1)], [1.0, 1.004, 0.997, 1.0]);
        let f = [&frames[0], &frames[1], &frames[2], &frames[3]];
        let noise = synthetic_noise();
        gc::self_test().expect("a working device first");
        let on_device = GROUP_CHECKS_ON_DEVICE.load(Ordering::Relaxed);
        let m = gc::with_fault(gc::Fault::ReadBack, || measure(f, &noise));
        assert_eq!(digest_of(&m), PINNED_DIGEST, "the CPU's measurement");
        assert_eq!(GROUP_CHECKS_ON_DEVICE.load(Ordering::Relaxed), on_device);
        // The fault is gone, but the process stays on the CPU.
        assert_eq!(digest_of(&measure(f, &noise)), PINNED_DIGEST);
        assert_eq!(GROUP_CHECKS_ON_DEVICE.load(Ordering::Relaxed), on_device);
    }

    #[test]
    fn group_check_device_switch_refuses_a_typo() {
        assert!(group_check_device_from(None).unwrap(), "default auto");
        assert!(group_check_device_from(Some("")).unwrap(), "default auto");
        assert!(group_check_device_from(Some("auto")).unwrap());
        assert!(group_check_device_from(Some(" auto\n")).unwrap());
        assert!(!group_check_device_from(Some("off")).unwrap());
        for typo in ["on", "1", "gpu"] {
            assert!(group_check_device_from(Some(typo)).is_err(), "{typo:?}");
        }
    }

    /// The measurement is a pure function of the samples: the same bits on a
    /// pool of one thread and of eight (P1b caches it on that basis).
    #[test]
    fn a_group_measures_the_same_bits_on_any_pool() {
        let frames = synthetic_group([(0, 0), (1, 0), (1, 1), (0, 1)], [1.0, 1.004, 0.997, 1.0]);
        let noise = synthetic_noise();
        let on = |threads: usize| {
            rayon::ThreadPoolBuilder::new()
                .num_threads(threads)
                .build()
                .unwrap()
                .install(|| measure([&frames[0], &frames[1], &frames[2], &frames[3]], &noise))
        };
        let (a, b) = (on(1), on(8));
        assert!(a.witness.is_some(), "the planted group covers the lattice");
        assert_eq!(bits(&a), bits(&b));
        assert_eq!(judge(&a, ResidualMode::Compensate), None, "{:?}", a);
    }

    /// Writes a capture folder: one `capture_buffered` event per group
    /// `(plane, group id, first frame number, members durable)`, four
    /// members each, with receipts for the durable ones.
    fn capture_folder(name: &str, groups: &[(u64, &str, usize, usize)]) -> PathBuf {
        let dir = std::env::temp_dir().join(format!("strehl-retake-{name}-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).unwrap();
        let (mut events, mut receipts) = (String::new(), String::new());
        for &(plane, group, first, durable) in groups {
            let files: Vec<Value> = (0..4)
                .map(|k| {
                    let name = format!("frame-{:06}.ARW", first + k);
                    let sha = format!("{:064x}", first + k);
                    std::fs::write(dir.join(&name), b"raw").unwrap();
                    if k < durable {
                        receipts.push_str(&json!({"logical_name":name,"sha256":sha,"durable":true,"ok":true}).to_string());
                        receipts.push('\n');
                    }
                    json!({"name":name,"plane":plane,"sha256":sha,"group_id":group,"member_index":k+1,"members":4})
                })
                .collect();
            events.push_str(
                &json!({"event":"capture_buffered","data":{"target":100+plane,"response":{"files":files}}})
                    .to_string(),
            );
            events.push('\n');
        }
        std::fs::write(dir.join("events.jsonl"), events).unwrap();
        std::fs::write(dir.join("transfer-receipts.jsonl"), receipts).unwrap();
        dir
    }

    /// A plane retaken during the capture keeps its last complete group; a
    /// run without retakes reads exactly as before.
    #[test]
    fn a_retaken_plane_uses_its_last_complete_group() {
        let plain = capture_folder("plain", &[(1, "g1", 1, 4), (2, "g2", 5, 4)]);
        let groups = recorded_groups(&plain).unwrap();
        assert_eq!(groups.len(), 2);
        assert!(groups.iter().all(|g| g.complete && g.files.len() == 4));
        assert_eq!(all_groups(&plain).unwrap().len(), 2);

        // Plane 2 failed its check and was retaken as g2b; plane 3's retake
        // g3b never completed, so plane 3 keeps its complete first group.
        let dir = capture_folder(
            "retaken",
            &[
                (1, "g1", 1, 4),
                (2, "g2", 5, 4),
                (2, "g2b", 9, 4),
                (3, "g3", 13, 4),
                (3, "g3b", 17, 2),
            ],
        );
        assert_eq!(all_groups(&dir).unwrap().len(), 5);
        let groups = recorded_groups(&dir).unwrap();
        let chosen: Vec<(u64, &str, bool)> = groups
            .iter()
            .map(|g| (g.plane, g.group_id.as_str(), g.complete))
            .collect();
        assert_eq!(chosen, [(1, "g1", true), (2, "g2b", true), (3, "g3", true)]);
        assert_eq!(groups[1].files[0].name, "frame-000009.ARW");
        assert_eq!(groups[1].key(), "g2b");
        let _ = std::fs::remove_dir_all(&plain);
        let _ = std::fs::remove_dir_all(&dir);
    }

    /// Plan X3/X4: a highlight group under its base group's plane number is
    /// neither a retake nor the plane's group; the tier is read per file,
    /// else per event, and absent means base.
    #[test]
    fn a_plane_s_highlight_groups_make_a_ladder_longest_first() {
        let group = |plane: u64, id: &str, tier: Tier, shutter: Option<u64>, complete: bool| {
            RecordedGroup {
                plane,
                target: None,
                group_id: id.into(),
                files: (1..=4)
                    .map(|k| BoundFile {
                        name: format!("{id}-{k}.ARW"),
                        path: PathBuf::from(format!("{id}-{k}.ARW")),
                        plane,
                        group_id: id.into(),
                        member_index: k,
                        members: 4,
                        sha256: String::new(),
                        durable: true,
                    })
                    .collect(),
                complete,
                tier,
                shutter,
            }
        };
        // Codes: 1/8 s, 1/30 s, 1/125 s (numerator << 16 | denominator).
        let (s8, s30, s125) = (65544u64, 65566u64, 65661u64);
        let h = Tier::Highlight;
        let all = vec![
            group(1, "b1", Tier::Base, None, true),
            group(1, "h1-short", h.clone(), Some(s125), true),
            group(1, "h1-mid", h.clone(), Some(s30), true),
            group(1, "h1-long", h.clone(), Some(s8), true),
            // A retake of the 1/30 s group: the later one is kept.
            group(1, "h1-mid-again", h.clone(), Some(s30), true),
            // Incomplete: not a rung.
            group(1, "h1-torn", h.clone(), Some(1u64 << 16 | 500), false),
            group(2, "h2", h.clone(), Some(s30), true),
            group(3, "s3", Tier::Other("shadow".into()), Some(65537), true),
        ];
        let ladders = highlight_ladders(&all);
        let ids =
            |p: u64| -> Vec<&str> { ladders[&p].iter().map(|g| g.group_id.as_str()).collect() };
        assert_eq!(ids(1), ["h1-long", "h1-mid-again", "h1-short"]);
        // One rung: the plane's last complete highlight group, as before.
        assert_eq!(ids(2), ["h2"]);
        assert_eq!(
            tier_groups(all.clone(), &Tier::Highlight)[&2].group_id,
            "h2"
        );
        assert!(!ladders.contains_key(&3), "a shadow group is not a rung");
    }

    #[test]
    fn a_highlight_group_never_replaces_its_plane() {
        let dir = capture_folder(
            "tiers",
            &[
                (1, "b1", 1, 4),
                (1, "h1", 5, 4),
                (2, "b2", 9, 4),
                (2, "h2", 13, 4),
                (3, "s3", 17, 4),
            ],
        );
        // Tag the groups as the Pi does: h1 per file, h2 per event only.
        let text = std::fs::read_to_string(dir.join("events.jsonl")).unwrap();
        let lines: Vec<String> = text
            .lines()
            .map(|l| {
                let mut v: Value = serde_json::from_str(l).unwrap();
                let id = v["data"]["response"]["files"][0]["group_id"]
                    .as_str()
                    .unwrap()
                    .to_string();
                match id.as_str() {
                    "h1" => {
                        for f in v["data"]["response"]["files"].as_array_mut().unwrap() {
                            f["tier"] = json!("highlight");
                        }
                        v["data"]["exposure"] = json!({"iso": 100, "shutter": 65540});
                    }
                    "h2" => {
                        v["data"]["tier"] = json!("highlight");
                        v["data"]["exposure"] = json!({"iso": 100, "shutter": 65540});
                    }
                    "s3" => v["data"]["tier"] = json!("shadow"),
                    "b1" => {
                        v["data"]["tier"] = json!("base");
                        v["data"]["exposure"] = json!({"iso": 100, "shutter": 1310730});
                    }
                    _ => {}
                }
                v.to_string()
            })
            .collect();
        std::fs::write(dir.join("events.jsonl"), lines.join("\n") + "\n").unwrap();
        let all = all_groups(&dir).unwrap();
        let tiers: Vec<(&str, Tier, Option<u64>)> = all
            .iter()
            .map(|g| (g.group_id.as_str(), g.tier.clone(), g.shutter))
            .collect();
        assert_eq!(
            tiers,
            [
                ("b1", Tier::Base, Some(1310730)),
                ("h1", Tier::Highlight, Some(65540)),
                ("b2", Tier::Base, None),
                ("h2", Tier::Highlight, Some(65540)),
                ("s3", Tier::Other("shadow".into()), None),
            ]
        );
        let planes: Vec<(u64, String)> = recorded_groups(&dir)
            .unwrap()
            .iter()
            .map(|g| (g.plane, g.group_id.clone()))
            .collect();
        assert_eq!(planes, [(1, "b1".into()), (2, "b2".into())]);
        let highlights = tier_groups(all, &Tier::Highlight);
        assert_eq!(highlights.keys().copied().collect::<Vec<_>>(), [1, 2]);
        assert_eq!(shutter_seconds(1310730), Some(2.0));
        assert_eq!(shutter_seconds(65540), Some(0.25));
        assert_eq!(shutter_seconds(0), None);
        let _ = std::fs::remove_dir_all(&dir);
    }

    /// h-retake: a retake the user asked for after the capture ended is
    /// recorded after its `finished` event, in the same journal, under its
    /// plane's number; it is the plane's last complete group, so the stack
    /// uses it. The checker keeps the run open until the retakes end.
    #[test]
    fn a_retake_after_the_capture_is_the_group_the_stack_uses() {
        let dir = capture_folder(
            "followup",
            &[
                (1, "g1", 1, 4),
                (2, "g2", 5, 4),
                (3, "g3", 9, 4),
                (2, "g2m", 13, 4),
            ],
        );
        // The capture's end, then the retakes' start, between groups 3 and
        // the manual retake of plane 2, as the host writes them.
        let text = std::fs::read_to_string(dir.join("events.jsonl")).unwrap();
        let mut lines: Vec<&str> = text.lines().collect();
        let finished = json!({"event":"finished","data":{"outcome":"complete"}}).to_string();
        let started =
            json!({"event":"followup_started","data":{"planes":[2],"manual":true}}).to_string();
        lines.insert(3, &started);
        lines.insert(3, &finished);
        std::fs::write(dir.join("events.jsonl"), lines.join("\n") + "\n").unwrap();
        std::fs::write(dir.join("result.json"), "{}").unwrap();
        let groups = recorded_groups(&dir).unwrap();
        let chosen: Vec<(u64, &str)> = groups
            .iter()
            .map(|g| (g.plane, g.group_id.as_str()))
            .collect();
        assert_eq!(chosen, [(1, "g1"), (2, "g2m"), (3, "g3")]);
        assert!(crate::follow_cmd::followup_open(&dir));
        let mut text = std::fs::read_to_string(dir.join("events.jsonl")).unwrap();
        text.push_str(
            &(json!({"event":"followup_finished","data":{"outcome":"complete","taken":1,"skipped":0}})
                .to_string()
                + "\n"),
        );
        std::fs::write(dir.join("events.jsonl"), text).unwrap();
        assert!(!crate::follow_cmd::followup_open(&dir));
        let _ = std::fs::remove_dir_all(&dir);
    }

    /// A highlight group whose witness had too few tiles to judge is not
    /// demoted on the witness; with enough tiles, or for its other checks,
    /// it is.
    #[test]
    fn a_highlight_group_short_of_signal_is_not_demoted_on_its_witness() {
        let frames = synthetic_group([(0, 0), (1, 0), (1, 1), (0, 1)], [1.0, 1.004, 0.997, 1.0]);
        let good = measure(
            [&frames[0], &frames[1], &frames[2], &frames[3]],
            &synthetic_noise(),
        );
        let r = ResidualMode::Compensate;
        let mut thin = good.clone();
        let w = thin.witness.as_mut().unwrap();
        w.local_px = LOCAL_TOLERANCE_PX * 2.0;
        w.pair_shift[0] = [0.6, 0.0];
        w.local_tiles = 180;
        assert!(judge(&thin, r).is_some(), "a base group is still judged");
        assert_eq!(judge_highlight(&thin, r), None);
        let mut rich = thin.clone();
        rich.witness.as_mut().unwrap().local_tiles = WITNESS_SIGNAL_FLOOR;
        assert!(judge_highlight(&rich, r).is_some());
        let mut edge = thin.clone();
        edge.margins = [0; 4];
        assert!(
            judge_highlight(&edge, r)
                .unwrap()
                .contains("leave the sensor buffer")
        );
    }

    /// A border without light that the shifted shots read is named as that,
    /// with no advice to retake; it was called motion. Shots that moved
    /// behind such a border keep the witness's words, and a retake. Whether a
    /// group passes, and every number of it, is as before.
    #[test]
    fn a_dark_border_is_not_called_motion() {
        let noise = synthetic_noise();
        let r = ResidualMode::Compensate;
        // `dark`: which samples past the picture's edge hold no light;
        // `moved`: a patch of shot 3 stands one photosite aside.
        let group = |dark: &dyn Fn(usize, usize) -> bool, value: u16, moved: bool| {
            let shifts = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)];
            let patch = moved.then_some((2, [300, 150, 96, 96], (0.0, 1.0)));
            let mut frames = exposed_group(shifts, 1.0, patch);
            for f in &mut frames {
                let (a, stride) = (f.active, f.stride);
                let inside =
                    |x, y| (a.x..a.x + a.width).contains(&x) && (a.y..a.y + a.height).contains(&y);
                for (i, v) in f.data.iter_mut().enumerate() {
                    let (x, y) = (i % stride, i / stride);
                    if !inside(x, y) && dark(x, y) {
                        *v = value;
                    }
                }
            }
            measure([&frames[0], &frames[1], &frames[2], &frames[3]], &noise)
        };
        let said = |m: &GroupMeasurement| demotion(m, r).unwrap_or_default();
        let inside = |m: &GroupMeasurement| m.witness.unwrap().inside;
        let light = group(&|_, _| false, 0, false);
        assert_eq!((demotion(&light, r), inside(&light)), (None, None));
        for value in [0, 512] {
            // All round, and the right side over the upper part of its length.
            for dark in
                [&|_, _| true, &|x, y| x > 200 && y < 150] as [&dyn Fn(usize, usize) -> bool; 2]
            {
                let m = group(dark, value, false);
                let mut before = m.clone();
                before.witness.as_mut().unwrap().inside = None;
                assert!(said(&before).0.contains("witness") && said(&before).1);
                assert_eq!(said(&m), (DARK_BORDER.to_owned(), false));
                let kept = measurement_from_json(&measurement_json(&m)).unwrap();
                assert!(
                    inside(&m).unwrap().local_px < LOCAL_TOLERANCE_PX,
                    "it was measured"
                );
                assert_eq!(inside(&kept), inside(&m), "the journal keeps it");
            }
            let m = group(&|_, _| true, value, true);
            assert!(
                said(&m).0.contains("witness") && said(&m).1,
                "{:?}",
                said(&m)
            );
        }
        // The desktop and the stack's line know the words.
        assert_eq!(
            report::kind(DARK_BORDER),
            "shifted photosites leave the sensor"
        );
        assert!(DARK_BORDER.contains("sensor buffer"));
        // With light in the border nothing is measured twice.
        let m = group(&|_, _| false, 0, true);
        assert!(said(&m).1 && inside(&m).is_none());
        // A border that no refusal follows is not looked at: a group that
        // passed passes.
        let mut good = light.clone();
        good.margins = [0; 4];
        assert_eq!(
            said(&good),
            ("shifted photosites leave the sensor buffer".into(), false)
        );
        // A scene and a border at the black level have noise: that is light.
        let mut night = synthetic_group([(0, 0), (1, 0), (1, 1), (0, 1)], [1.0; 4]);
        for f in &mut night {
            for (i, v) in f.data.iter_mut().enumerate() {
                *v = 511 + ((i % f.stride + i / f.stride) % 3) as u16;
            }
        }
        assert!(!reads_no_light(
            [&night[0], &night[1], &night[2], &night[3]],
            2
        ));
    }

    /// A ground that the sensor read may lie a little under the nominal
    /// black, with noise: that is no dead border, and the witness's words and
    /// its advice stay. The same border with one value everywhere is one.
    #[test]
    fn noise_a_little_under_black_is_no_dead_border() {
        let mut seed = 0x2545_F491_4F6C_DD1Du64;
        let mut uniform = move || {
            seed ^= seed << 13;
            seed ^= seed >> 7;
            seed ^= seed << 17;
            ((seed >> 11) as f64 + 0.5) / (1u64 << 53) as f64
        };
        for noisy in [true, false] {
            let shifts = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)];
            let mut frames = exposed_group(shifts, 1.0, None);
            for f in &mut frames {
                let (a, stride) = (f.active, f.stride);
                for (i, v) in f.data.iter_mut().enumerate() {
                    let (x, y) = (i % stride, i / stride);
                    let inside =
                        (a.x..a.x + a.width).contains(&x) && (a.y..a.y + a.height).contains(&y);
                    if inside {
                        continue;
                    }
                    // The A7CR's read noise at ISO 100, 1 DN under black.
                    let n =
                        (-2.0 * uniform().ln()).sqrt() * (std::f64::consts::TAU * uniform()).cos();
                    *v = (511.0 + if noisy { 1.334 * n } else { 0.0 }).round() as u16;
                }
            }
            let m = measure(
                [&frames[0], &frames[1], &frames[2], &frames[3]],
                &synthetic_noise(),
            );
            let (reason, retake) = demotion(&m, ResidualMode::Compensate).expect("refused");
            assert_eq!(m.witness.unwrap().inside.is_none(), noisy);
            assert_eq!(reason != DARK_BORDER, noisy, "{reason}");
            assert_eq!(retake, noisy);
        }
    }

    /// A retake is suggested only for a fault of the exposures, never for a
    /// plane a retake would fail the same way.
    #[test]
    fn only_exposure_faults_are_worth_a_retake() {
        let frames = synthetic_group([(0, 0), (1, 0), (1, 1), (0, 1)], [1.0, 1.004, 0.997, 1.0]);
        let good = measure(
            [&frames[0], &frames[1], &frames[2], &frames[3]],
            &synthetic_noise(),
        );
        let r = ResidualMode::Compensate;
        assert!(!retake_helps(&good, r), "a passing group needs no retake");
        let mut flat = good.clone();
        flat.check.precision[2] = 0.3;
        assert!(
            judge(&flat, r)
                .unwrap()
                .contains("too little scene structure")
        );
        assert!(!retake_helps(&flat, r));
        let mut moved = good.clone();
        moved.witness.as_mut().unwrap().local_px = LOCAL_TOLERANCE_PX * 2.0;
        assert!(judge(&moved, r).unwrap().contains("witness tiles disagree"));
        assert!(retake_helps(&moved, r));
        let mut flicker = good.clone();
        flicker.levels_agree = false;
        assert!(judge(&flicker, r).unwrap().contains("black or white level"));
        assert!(retake_helps(&flicker, r));
        let mut edge = good.clone();
        edge.margins = [0; 4];
        assert!(judge(&edge, r).unwrap().contains("leave the sensor buffer"));
        assert!(!retake_helps(&edge, r));
        // Misregistered only once the measured residuals are applied: the
        // exposures agree and the residual estimate is what fails.
        let mut estimate = good.clone();
        let w = estimate.witness.as_mut().unwrap();
        let [a, b] = w.pair_members[0];
        w.pair_shift[0] = [0.05, 0.0];
        estimate.check.residual[b] = [
            estimate.check.residual[a][0] + 0.45,
            estimate.check.residual[a][1],
        ];
        assert!(
            judge(&estimate, r)
                .unwrap()
                .contains("after residual compensation")
        );
        assert!(!retake_helps(&estimate, r));
        // A tile map with nothing measurable judges nothing locally.
        let mut quiet = good.clone();
        quiet.witness.as_mut().unwrap().local_px = f64::NAN;
        assert_eq!(judge(&quiet, r), None);
        // Misregistered in the exposures themselves: worth a retake.
        let mut shaken = good;
        let w = shaken.witness.as_mut().unwrap();
        let [a, b] = w.pair_members[0];
        w.pair_shift[0] = [0.45, 0.0];
        shaken.check.residual[b] = shaken.check.residual[a];
        assert!(judge(&shaken, r).unwrap().contains("misregistered"));
        assert!(retake_helps(&shaken, r));
    }

    /// Reviewer qf-review-gate: with the gain term, a member whose light
    /// changed by more than [`GAIN_BOUND`] (either way) is refused for that,
    /// worth a retake; within it, and always without the gain term, the
    /// verdict is the gate's as before.
    #[test]
    fn a_change_of_light_beyond_the_bound_is_refused_with_the_gain_term_only() {
        let frames = synthetic_group([(0, 0), (1, 0), (1, 1), (0, 1)], [1.0, 1.004, 0.997, 1.0]);
        let good = measure_impl_with(
            [&frames[0], &frames[1], &frames[2], &frames[3]],
            &synthetic_noise(),
            false,
            true,
        )
        .0;
        let r = ResidualMode::Compensate;
        assert_eq!(demotion_in(&good, r, true), None);
        for (g, refused) in [
            (0.88, false),
            (0.871, false),
            (1.14, false),
            // The largest real changes measured: the ladder's 1.133, set C's 0.879.
            (1.133, false),
            (0.879, false),
            (0.869, true),
            (0.5, true),
            (1.16, true),
            (0.0, true),
        ] {
            let mut m = good.clone();
            m.check.gains[2] = g;
            assert_eq!(demotion_in(&m, r, false), None, "off, gain {g}");
            let d = demotion_in(&m, r, true);
            assert_eq!(d.is_some(), refused, "on, gain {g}: {d:?}");
            if let Some((reason, retake)) = d {
                assert!(reason.contains("the light changed"), "{reason}");
                assert!(retake, "a retake helps a change of light");
            }
        }
        // A plane with too little structure keeps that reason.
        let mut flat = good.clone();
        flat.check.gains[1] = 0.5;
        flat.check.precision[2] = 0.3;
        assert!(
            demotion_in(&flat, r, true)
                .unwrap()
                .0
                .contains("too little scene structure")
        );
    }

    /// A group of a continuous scene: a smooth background and, inside a
    /// central oval (the subject), detail from about 16 to 4 photosites a
    /// cycle. Member `k` sees it shifted by `shifts[k]` photosites
    /// (fractions allowed), at `exposure` times a base light of 1000 DN in
    /// green, with noise drawn to the injected (fallback, 1 DN/e) model: at
    /// `exposure` 1 about the close tile's 1/4 s signal-to-noise. `moved`:
    /// one member's patch `[x, y, w, h]` (active coordinates) shifted by a
    /// further `(dx, dy)`.
    fn exposed_group(
        shifts: [(f32, f32); 4],
        exposure: f32,
        moved: Option<(usize, [isize; 4], (f32, f32))>,
    ) -> [strehl_raw::Frame; 4] {
        let (aw, ah) = (512usize, 384usize);
        let (ox, oy) = (8usize, 8usize);
        let (stride, bh) = (aw + 2 * ox, ah + 2 * oy);
        let noise = synthetic_noise();
        let scene = |x: f32, y: f32| -> f32 {
            let w =
                |fx: f32, fy: f32, p: f32| (std::f32::consts::TAU * (fx * x + fy * y) + p).sin();
            let r = ((x - 256.0) / 170.0).powi(2) + ((y - 192.0) / 130.0).powi(2);
            let subject = (1.0 - (r - 1.0) * 4.0).clamp(0.0, 1.0);
            1.2 + 0.35 * w(0.021, 0.013, 0.3) * w(-0.008, 0.019, 1.1)
                + subject
                    * (0.25 * w(0.061, 0.037, 2.0)
                        + 0.20 * w(-0.043, 0.088, 0.7)
                        + 0.15 * w(0.14, -0.09, 1.9)
                        + 0.10 * w(0.05, 0.21, 0.4))
        };
        let mut seed = 0x9E37_79B9_7F4A_7C15u64 ^ u64::from(exposure.to_bits());
        let mut uniform = move || {
            seed ^= seed << 13;
            seed ^= seed >> 7;
            seed ^= seed << 17;
            ((seed >> 11) as f64 + 0.5) / (1u64 << 53) as f64
        };
        std::array::from_fn(|k| {
            let mut data = vec![0u16; stride * bh];
            for by in 0..bh {
                for bx in 0..stride {
                    let (ax, ay) = (bx as isize - ox as isize, by as isize - oy as isize);
                    let (mut sx, mut sy) = shifts[k];
                    if let Some((m, [px, py, pw, ph], (dx, dy))) = moved
                        && m == k
                        && (px..px + pw).contains(&ax)
                        && (py..py + ph).contains(&ay)
                    {
                        sx += dx;
                        sy += dy;
                    }
                    let c = pixel_shift::cfa_colour(ax, ay);
                    let s = exposure
                        * 1000.0
                        * [0.7, 1.0, 0.5][c]
                        * scene(ax as f32 - sx, ay as f32 - sy);
                    let sigma = noise.variance(strehl_core::CfaPlane::G1, s).sqrt();
                    let gauss =
                        (-2.0 * uniform().ln()).sqrt() * (std::f64::consts::TAU * uniform()).cos();
                    let v = 512.0 + s + sigma * gauss as f32;
                    data[by * stride + bx] = v.round().clamp(0.0, 16383.0) as u16;
                }
            }
            strehl_raw::Frame {
                data,
                stride,
                buffer_height: bh,
                active: strehl_raw::Region {
                    x: ox,
                    y: oy,
                    width: aw,
                    height: ah,
                },
                levels: strehl_core::noise::Levels {
                    black: 512.0,
                    white: 15360.0,
                },
                iso: Some(100.0),
                wb_coeffs: [2.0, 1.0, 1.5, f32::NAN],
                xyz_to_cam_rgbe: [[0.0; 3]; 4],
                color_matrices: Vec::new(),
                camera: "synthetic".into(),
                path: PathBuf::from(format!("exposed-{k}")),
            }
        })
    }

    fn measure_group(frames: &[strehl_raw::Frame; 4]) -> GroupMeasurement {
        measure(
            [&frames[0], &frames[1], &frames[2], &frames[3]],
            &synthetic_noise(),
        )
    }

    /// Plan Q5: the same offset between the shots gets the same verdict at
    /// the close tile's 1/4 s light and at four times it. The rig's sway
    /// moves whole shots by 0.2 to 0.5 px; the assembly lines them up to
    /// their measured offsets, so the check judges what is left, in
    /// photosites. The old tile ratio, on the same groups, grows with the
    /// light (the fault this replaces).
    #[test]
    fn the_same_offset_gets_the_same_verdict_at_any_exposure() {
        let r = ResidualMode::Compensate;
        // Members 2 and 3 swayed 0.4 px along y, member 4 0.25 px along x.
        let shifts = [(0.0, 0.0), (1.0, 0.4), (1.0, 1.4), (0.25, 1.0)];
        let dim = measure_group(&exposed_group(shifts, 1.0, None));
        let bright = measure_group(&exposed_group(shifts, 4.0, None));
        let (wd, wb) = (
            dim.witness.as_ref().unwrap(),
            bright.witness.as_ref().unwrap(),
        );
        eprintln!(
            "dim: local {:.3} px, ratio {:.2}, verdict {:?}; bright: local {:.3} px, ratio {:.2}, verdict {:?}",
            wd.local_px,
            wd.tile_ratio,
            judge(&dim, r),
            wb.local_px,
            wb.tile_ratio,
            judge(&bright, r)
        );
        assert_eq!(judge(&dim, r), None, "{dim:?}");
        assert_eq!(judge(&bright, r), None, "{bright:?}");
        assert!((wd.local_px - wb.local_px).abs() < 0.1, "{wd:?} {wb:?}");
        // The statistic the check no longer judges grows with the light, and
        // on these groups it would have passed the dim one and failed the
        // bright one.
        assert!(wb.tile_ratio > 1.5 * wd.tile_ratio, "{wd:?} {wb:?}");
        assert!(
            wd.tile_ratio < TILE_RATIO_TOLERANCE && wb.tile_ratio >= TILE_RATIO_TOLERANCE,
            "{wd:?} {wb:?}"
        );
        // With no sway at all, the same verdict too.
        let still = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)];
        for exposure in [1.0, 4.0] {
            let m = measure_group(&exposed_group(still, exposure, None));
            assert_eq!(judge(&m, r), None, "{m:?}");
        }
    }

    /// Motion in one part of the frame still fails, at either exposure,
    /// and asks for a retake: a 96 px patch of one shot moved 1 px.
    #[test]
    fn motion_in_one_part_of_the_frame_fails_at_any_exposure() {
        let r = ResidualMode::Compensate;
        let shifts = [(0.0, 0.0), (1.0, 0.3), (1.0, 1.3), (0.0, 1.3)];
        for exposure in [1.0, 4.0] {
            let m = measure_group(&exposed_group(
                shifts,
                exposure,
                Some((2, [300, 150, 96, 96], (0.0, 1.0))),
            ));
            let reason = judge(&m, r).unwrap_or_default();
            assert!(
                reason.contains("witness tiles disagree locally"),
                "{exposure}: {m:?}"
            );
            assert!(retake_helps(&m, r));
        }
    }

    /// A shot that slipped by a whole photosite fails, and asks for a
    /// retake: its offsets land on another shot's colour site.
    #[test]
    fn a_whole_photosite_slip_fails_and_asks_for_a_retake() {
        let r = ResidualMode::Compensate;
        for exposure in [1.0, 4.0] {
            let slipped = [(0.0, 0.0), (1.0, 0.3), (1.0, 2.3), (0.0, 1.3)];
            let m = measure_group(&exposed_group(slipped, exposure, None));
            assert!(!m.check.parities, "{m:?}");
            let reason = judge(&m, r).unwrap();
            assert!(
                reason.contains("do not cover the four CFA parities"),
                "{reason}"
            );
            assert!(reason.contains("slipped by a whole photosite"), "{reason}");
            assert!(retake_helps(&m, r));
        }
        // A slip past the search window: that shot reads no structure, the
        // others do. Still a slip.
        let frames = synthetic_group([(0, 0), (1, 0), (2, 1), (0, 1)], [1.0; 4]);
        let mut m = measure(
            [&frames[0], &frames[1], &frames[2], &frames[3]],
            &synthetic_noise(),
        );
        assert!(!m.check.parities);
        m.check.precision[2] = 0.0;
        assert!(judge(&m, r).unwrap().contains("slipped"));
        assert!(retake_helps(&m, r));
        // A scene without structure, or a camera that did not shift, is not
        // a slip: a retake would fail the same way.
        let mut flat = m.clone();
        flat.check.precision = [1.0, 0.3, 0.0, 0.2];
        assert!(!judge(&flat, r).unwrap().contains("slipped"));
        assert!(!retake_helps(&flat, r));
        let mut still = m;
        still.check.offsets = [(0, 0); 4];
        assert!(!retake_helps(&still, r));
    }

    /// A clean slip is rebuilt by the measured assembly and so needs no
    /// retake; a slip with local motion, a member that cannot be placed
    /// (past the search window), or a level change still does.
    #[test]
    fn a_slip_the_assembly_rebuilds_needs_no_retake() {
        let r = ResidualMode::Compensate;
        let slipped = [(0.0, 0.0), (1.0, 0.3), (1.0, 2.3), (0.0, 1.3)];
        let m = measure_group(&exposed_group(slipped, 1.0, None));
        assert!(retake_helps(&m, r));
        assert!(assembly_rebuilds(&m, r), "{m:?}");
        // The placebo mode and the gate do not rebuild it.
        assert!(!crate::measured_assembly::Mode::Negate.rebuilds_refused());
        assert!(!crate::measured_assembly::Mode::Gated.rebuilds_refused());
        assert!(crate::measured_assembly::Mode::Refused.rebuilds_refused());
        // A slipped group has no witness: local motion is the assembly's
        // robustness weight's to refuse, not the checker's.
        assert!(m.witness.is_none());
        // Were the witness to read local motion, it would be retaken.
        let mut moved = m.clone();
        moved.witness = Some(WitnessSummary {
            pair_shift: [[0.0; 2]; 2],
            pair_members: [[0, 1], [2, 3]],
            tile_ratio: 1.0,
            local_px: 2.0 * LOCAL_TOLERANCE_PX,
            inside: None,
            local_tiles: 5000,
        });
        assert!(!assembly_rebuilds(&moved, r));
        // Past the search window: that member is not placed.
        let mut far = m.clone();
        far.check.precision[2] = 0.0;
        far.check.residual[2] = [f64::NAN; 2];
        assert!(retake_helps(&far, r));
        assert!(!assembly_rebuilds(&far, r));
        // A level change.
        let mut levels = m.clone();
        levels.levels_agree = false;
        assert!(!assembly_rebuilds(&levels, r));
        // A group that passes, or fails for another reason, is not "rebuilt".
        let clean = measure_group(&exposed_group(
            [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)],
            1.0,
            None,
        ));
        assert!(!assembly_rebuilds(&clean, r));
    }

    /// Plants on real groups (plan Q5's gate), read-only:
    /// `STREHL_PLANECHECK_FIXTURES="<run dir>|<plane>;..."`. For each plane's
    /// group as the stack uses it: as taken; one shot slipped a whole row; a
    /// patch of one shot moved a whole row (motion in one part); one shot
    /// from the next plane's group (a focus slip or a wrong member).
    /// `cargo test --release -p strehl-cli planted_faults_on_real_groups -- --ignored --nocapture`
    #[test]
    #[ignore = "needs capture folders; set STREHL_PLANECHECK_FIXTURES"]
    fn planted_faults_on_real_groups() {
        let spec = std::env::var("STREHL_PLANECHECK_FIXTURES").expect("STREHL_PLANECHECK_FIXTURES");
        let r = ResidualMode::Compensate;
        let decode = |g: &RecordedGroup| -> Vec<strehl_raw::Frame> {
            g.files
                .iter()
                .map(|f| strehl_raw::decode(&f.path).unwrap())
                .collect()
        };
        let mut failures = Vec::new();
        for item in spec.split(';').filter(|s| !s.trim().is_empty()) {
            let (dir, plane) = item.rsplit_once('|').expect("<dir>|<plane>");
            let plane: u64 = plane.trim().parse().unwrap();
            let groups = recorded_groups(Path::new(dir.trim())).unwrap();
            let at = |p: u64| groups.iter().find(|g| g.plane == p && g.complete).unwrap();
            let mut frames = decode(at(plane));
            let next = decode(at(plane + 1));
            let first = &frames[0];
            let noise = strehl_core::profile::noise_model_for(
                &first.camera,
                first.iso,
                strehl_core::noise::Levels {
                    black: first.levels.black,
                    white: first.levels.white,
                },
            );
            let judge_of = |f: [&strehl_raw::Frame; 4]| {
                let (m, w) = measure_with_tiles(f, &noise);
                (judge(&m, r), retake_helps(&m, r), m, w)
            };
            let (taken, _, m0, w0) = judge_of([&frames[0], &frames[1], &frames[2], &frames[3]]);
            let local0 = m0.witness.as_ref().map_or(f64::NAN, |w| w.local_px);
            // The patch: 768 px square about the median measured tile.
            let w0 = w0.expect("a witness");
            let (mut xs, mut ys) = (Vec::new(), Vec::new());
            for (i, v) in w0.tile_local_px.iter().enumerate() {
                if v.is_finite() {
                    xs.push(i % w0.tiles[0]);
                    ys.push(i / w0.tiles[0]);
                }
            }
            xs.sort_unstable();
            ys.sort_unstable();
            let (cx, cy) = (xs[xs.len() / 2] * w0.tile, ys[ys.len() / 2] * w0.tile);
            let report = |name: &str,
                          (reason, retake, m, _): (
                Option<String>,
                bool,
                GroupMeasurement,
                Option<pixel_shift::Witness>,
            )| {
                eprintln!(
                    "{dir} plane {plane} {name}: local {:.3} px, offsets {:?} structure {:.3?} | {} (retake {retake})",
                    m.witness.as_ref().map_or(f64::NAN, |w| w.local_px),
                    &m.check.offsets[1..],
                    &m.check.precision[1..],
                    reason.as_deref().unwrap_or("pass")
                );
                (reason, retake)
            };
            eprintln!(
                "{dir} plane {plane} as taken: local {local0:.3} px | {}",
                taken.as_deref().unwrap_or("pass")
            );
            // One shot slipped a whole row, up and down.
            let s = frames[2].stride;
            for (name, up) in [
                ("shot 3 slipped one row up", true),
                ("shot 3 slipped one row down", false),
            ] {
                let mut slipped = frames[2].clone();
                if up {
                    slipped.data.rotate_left(s);
                } else {
                    slipped.data.rotate_right(s);
                }
                let (reason, retake) = report(
                    name,
                    judge_of([&frames[0], &frames[1], &slipped, &frames[3]]),
                );
                if !reason
                    .as_deref()
                    .is_some_and(|r| r.contains("slipped by a whole photosite"))
                    || !retake
                {
                    failures.push(format!("{dir} {plane}: {name}: not caught as a slip"));
                }
            }
            // A patch of one shot moved in the scene: by two rows of the
            // mosaic (2 px, each colour onto itself), or by the mean of
            // zero and two rows (1 px, with a little blur).
            let (ax, ay) = (frames[2].active.x + cx, frames[2].active.y + cy);
            let half = 384usize;
            for (name, mix) in [
                ("a 768 px patch of shot 3 moved 2 px", 1.0f32),
                ("a 768 px patch of shot 3 moved 1 px", 0.5),
            ] {
                let mut moved = frames[2].clone();
                for y in ay.saturating_sub(half).max(2)..(ay + half).min(moved.buffer_height) {
                    for x in ax.saturating_sub(half)..(ax + half).min(s) {
                        let (here, above) = (
                            f32::from(frames[2].data[y * s + x]),
                            f32::from(frames[2].data[(y - 2) * s + x]),
                        );
                        moved.data[y * s + x] = (here + mix * (above - here)).round() as u16;
                    }
                }
                let (reason, retake) =
                    report(name, judge_of([&frames[0], &frames[1], &moved, &frames[3]]));
                let caught = reason
                    .as_deref()
                    .is_some_and(|r| r.contains("disagree locally") || r.contains("slipped"));
                if !caught || !retake {
                    failures.push(format!("{dir} {plane}: {name}: not caught"));
                }
            }
            // Shot 4 from the next plane.
            let swapped = frames.pop().unwrap();
            let (reason, _) = report(
                "shot 4 from the next plane",
                judge_of([&frames[0], &frames[1], &frames[2], &next[3]]),
            );
            if reason.is_none() {
                failures.push(format!("{dir} {plane}: next plane's shot passed"));
            }
            drop(swapped);
        }
        assert!(failures.is_empty(), "{failures:#?}");
    }

    /// A one-plane stack whose group (members at `others`, which need not
    /// exist) has `measurement` known to this process, as a render's
    /// earlier pass or the journal would leave it.
    fn one_group_stack(
        first: &strehl_raw::Frame,
        others: [PathBuf; 3],
        measurement: GroupMeasurement,
        fold: crate::demoted_members::Mode,
    ) -> StackGroups {
        let noise = synthetic_noise();
        let key = MeasurementKey {
            members: [
                first.path.clone(),
                others[0].clone(),
                others[1].clone(),
                others[2].clone(),
            ],
            noise: model_key(&noise),
        };
        measured_groups()
            .lock()
            .unwrap()
            .insert(key, std::sync::Arc::new(measurement));
        StackGroups {
            noise: Default::default(),
            planes: vec![first.path.clone()],
            members: HashMap::from([(first.path.clone(), others)]),
            parked: Default::default(),
            demoted: Default::default(),
            recorded: (1, 0, 0),
            mode: GroupMode::Remosaic,
            residual: ResidualMode::Compensate,
            journal: None,
            companion_line: None,
            fold_demoted: fold,
            demoted_members: Default::default(),
            assembly: crate::measured_assembly::Mode::Gated,
            extra: HashMap::new(),
            measured_members: Default::default(),
            exact_members: Default::default(),
            exact_plans: Default::default(),
            n11_scales: Default::default(),
            said: Default::default(),
            offsets: OffsetsMode::Witness,
            records: Default::default(),
            info: HashMap::new(),
        }
    }

    /// A one-plane stack of the four-shot group in `files`, measured as a
    /// passing one.
    pub(crate) fn passing_stack_of(files: &[PathBuf; 4]) -> StackGroups {
        let frames = synthetic_group([(0, 0), (1, 0), (1, 1), (0, 1)], [1.0; 4]);
        let m = measure(
            [&frames[0], &frames[1], &frames[2], &frames[3]],
            &synthetic_noise(),
        );
        assert!(judge(&m, ResidualMode::Compensate).is_none(), "must pass");
        let [mut first, ..] = frames;
        first.path = files[0].clone();
        let others = [1, 2, 3].map(|k| files[k].clone());
        let mut groups = one_group_stack(&first, others, m, crate::demoted_members::Mode::Off);
        groups.assembly = crate::measured_assembly::Mode::Refused;
        let _ = groups.noise.set(synthetic_noise());
        groups
    }

    fn demoted_fixture(tag: &str) -> (strehl_raw::Frame, [PathBuf; 3], GroupMeasurement) {
        // Offsets that do not cover the four parities: demoted.
        let frames = synthetic_group([(0, 0), (1, 0), (0, 0), (0, 1)], [1.0; 4]);
        let m = measure(
            [&frames[0], &frames[1], &frames[2], &frames[3]],
            &synthetic_noise(),
        );
        assert!(
            judge(&m, ResidualMode::Compensate).is_some(),
            "fixture must demote"
        );
        let [mut first, ..] = frames;
        first.path = PathBuf::from(format!("q26-{tag}-member-1.ARW"));
        let others = [2, 3, 4].map(|k| PathBuf::from(format!("q26-{tag}-member-{k}.ARW")));
        (first, others, m)
    }

    /// Q26, switch off (the default): a demoted group known to the process
    /// is demoted exactly as before; its members are not decoded (their
    /// files do not exist and nothing fails), nothing is kept for a fold,
    /// the frame is untouched, and a row decode is not redirected.
    #[test]
    fn with_the_switch_off_a_demoted_group_is_member_1_alone() {
        let (first, others, m) = demoted_fixture("off");
        let groups = one_group_stack(&first, others, m, crate::demoted_members::Mode::Off);
        groups.prepare_with(0, &first.path, &first, true).unwrap();
        assert_eq!(groups.demoted().len(), 1);
        assert!(groups.demoted_members.lock().unwrap().is_empty());
        assert!(groups.take(0).is_none());
        let mut after = first.clone();
        groups.fold_demoted(0, &mut after).unwrap();
        assert!(after.data == first.data);
        assert!(!groups.folds_members_of(0, &first.path));
        assert!(!groups.banner().contains("STREHL_DEMOTED_MEMBERS"));
    }

    /// Q26, switch on: the same group's members are decoded for the fold
    /// (here they do not exist, so the decode fails naming one), a row
    /// decode is redirected to a whole one, and the banner says so.
    #[test]
    fn with_the_switch_on_a_demoted_groups_members_are_decoded() {
        let (first, others, m) = demoted_fixture("on");
        let groups = one_group_stack(&first, others, m, crate::demoted_members::Mode::Fold);
        let e = groups
            .prepare_with(0, &first.path, &first, true)
            .unwrap_err();
        assert!(format!("{e:#}").contains("q26-on-member-"), "{e:#}");
        assert!(groups.folds_members_of(0, &first.path));
        assert!(groups.banner().contains("STREHL_DEMOTED_MEMBERS=fold"));
    }

    /// Q26: `fold_demoted` takes what `prepare_with` kept and folds it into
    /// the frame once; the group's members, measured where they were put,
    /// change member 1's mosaic.
    #[test]
    fn fold_demoted_folds_the_kept_members_once() {
        let frames = synthetic_group([(0, 0), (1, 0), (1, 1), (0, 1)], [1.0; 4]);
        let m = measure(
            [&frames[0], &frames[1], &frames[2], &frames[3]],
            &synthetic_noise(),
        );
        let [mut first, m2, m3, m4] = frames;
        first.path = PathBuf::from("q26-kept-member-1.ARW");
        let others = [2, 3, 4].map(|k| PathBuf::from(format!("q26-kept-member-{k}.ARW")));
        let groups = one_group_stack(
            &first,
            others,
            m.clone(),
            crate::demoted_members::Mode::Fold,
        );
        let _ = groups.noise.set(synthetic_noise());
        groups
            .demoted_members
            .lock()
            .unwrap()
            .insert(0, ([m2, m3, m4], m.check.clone()));
        let mut folded = first.clone();
        groups.fold_demoted(0, &mut folded).unwrap();
        assert!(folded.data != first.data, "the members changed nothing");
        assert!(groups.demoted_members.lock().unwrap().is_empty());
        let mut again = folded.clone();
        groups.fold_demoted(0, &mut again).unwrap();
        assert!(again.data == folded.data, "a second call folded again");
    }

    /// N11 at its default: a demoted group is untouched by the assembly
    /// (nothing kept, nothing parked, no row-decode redirect, no banner).
    #[test]
    fn n11_off_changes_nothing() {
        let (first, others, m) = demoted_fixture("n11-off");
        let groups = one_group_stack(&first, others, m, crate::demoted_members::Mode::Off);
        groups.prepare_with(0, &first.path, &first, true).unwrap();
        assert!(groups.measured_members.lock().unwrap().is_empty());
        let mut after = first.clone();
        groups.assemble_measured(0, &mut after, true).unwrap();
        assert!(after.data == first.data);
        assert!(groups.take(0).is_none());
        assert!(!groups.assembles_measured(0, &first.path));
        assert!(!groups.banner().contains(crate::measured_assembly::ENV));
    }

    /// N11 `refused`: a known demoted group's members are decoded (here
    /// they do not exist, so the decode fails naming one) and its row
    /// decodes go through `assemble_measured_rows` (or whole ones).
    #[test]
    fn n11_refused_decodes_a_demoted_groups_members() {
        let (first, others, m) = demoted_fixture("n11-on");
        let mut groups = one_group_stack(&first, others, m, crate::demoted_members::Mode::Off);
        groups.assembly = crate::measured_assembly::Mode::Refused;
        let e = groups
            .prepare_with(0, &first.path, &first, true)
            .unwrap_err();
        assert!(format!("{e:#}").contains("q26-n11-on-member-"), "{e:#}");
        assert!(groups.assembles_measured(0, &first.path));
        assert!(
            groups
                .banner()
                .contains("STREHL_PIXEL_SHIFT_ASSEMBLY=refused")
        );
    }

    /// N11: the kept members are rebuilt into the frame once, and the
    /// virtual group parked for the gather reads back at the canonical
    /// offsets with unit gains and no residual.
    #[test]
    fn n11_assembles_the_kept_members_into_a_virtual_group() {
        let (first, others, m) = demoted_fixture("n11-kept");
        let frames = synthetic_group([(0, 0), (1, 0), (0, 0), (0, 1)], [1.0; 4]);
        let [_, m2, m3, m4] = frames;
        let mut groups =
            one_group_stack(&first, others, m.clone(), crate::demoted_members::Mode::Off);
        groups.assembly = crate::measured_assembly::Mode::Refused;
        let _ = groups.noise.set(synthetic_noise());
        groups.keep_for_assembly(
            0,
            vec![m2, m3, m4],
            crate::measured_assembly::fits_of_check(&m.check),
            "refused by the gate",
        );
        let mut frame = first.clone();
        groups.assemble_measured(0, &mut frame, true).unwrap();
        assert!(frame.data != first.data, "the frame was not rebuilt");
        let g = groups.take(0).expect("a virtual group is parked");
        assert_eq!(g.offsets, crate::measured_assembly::OUTPUT_OFFSETS);
        assert_eq!(g.gains, [1.0; 4]);
        assert!(g.residuals.is_none());
        assert!(
            g.members
                .iter()
                .all(|f| f.levels == frame.levels && f.active == frame.active)
        );
        assert!(groups.measured_members.lock().unwrap().is_empty());
        let mut again = frame.clone();
        groups.assemble_measured(0, &mut again, true).unwrap();
        assert!(again.data == frame.data, "a second call assembled again");
    }

    /// `STREHL_HOT_SITES`: a render whose lateral-colour preview met a
    /// refused group on samples as they are, and a later render that skips
    /// the preview, rebuild the group to the same bytes. The placement
    /// fields the preview measured must not reach the fold, whose samples
    /// are repaired.
    #[test]
    fn n11_fields_of_unrepaired_samples_never_reach_a_fold_with_a_hot_site_map() {
        let shifts = [(0, 0), (1, 0), (0, 0), (0, 1)];
        // The fields a pass measures, and the frame and members it rebuilds.
        let pass = |tag: &str, hot: bool| {
            // Large enough for a placement field.
            let mut frames = synthetic_group_of((768, 640), shifts, [1.0; 4]);
            let m = measure(
                [&frames[0], &frames[1], &frames[2], &frames[3]],
                &synthetic_noise(),
            );
            for (k, f) in frames.iter_mut().enumerate() {
                f.path = PathBuf::from(format!("hot-fields-{tag}-member-{}.ARW", k + 1));
                if hot {
                    // Hot sites stay on the sensor while the picture moves:
                    // stronger to the right, they tilt the measured placement.
                    for y in (3..f.buffer_height).step_by(9) {
                        for x in (4..f.stride).step_by(11) {
                            f.data[y * f.stride + x] += (2 * x) as u16;
                        }
                    }
                }
            }
            let others = [1, 2, 3].map(|k| frames[k].path.clone());
            let [mut first, m2, m3, m4] = frames;
            let fits = crate::measured_assembly::fits_of_check(&m.check);
            let fields = crate::measured_assembly::measure_fields(
                &first,
                &[m2.clone(), m3.clone(), m4.clone()],
                &fits,
            );
            let mut groups = one_group_stack(&first, others, m, crate::demoted_members::Mode::Off);
            groups.assembly = crate::measured_assembly::Mode::Refused;
            let _ = groups.noise.set(synthetic_noise());
            groups.keep_for_assembly(0, vec![m2, m3, m4], fits, "refused by the gate");
            groups.assemble_measured(0, &mut first, true).unwrap();
            let g = groups.take(0).expect("a virtual group is parked");
            (fields, first.data, g.members.map(|f| f.data))
        };
        let (preview, ..) = pass("first", true);
        let first = crate::hot_sites::with_identity("map", || pass("first", false));
        let second = crate::hot_sites::with_identity("map", || pass("second", false));
        assert!(
            preview != second.0,
            "the fixture's hot sites must move the fields"
        );
        assert!(
            first.1 == second.1 && first.2 == second.2,
            "the first render's fold used what the preview measured"
        );
    }

    /// `STREHL_SITE_HITS`: on one kept journal, a render with the speck
    /// switch and one without rebuild a refused group as each does on an
    /// empty journal, in either order. The placement fields are measured
    /// after the speck repair, so neither may read the other's. Without the
    /// switch the record's key is what it was before the switch existed.
    #[test]
    fn n11_fields_are_journaled_apart_with_and_without_the_speck_switch() {
        let root = std::env::temp_dir().join(format!(
            "c24-speck-fields-{}-{:?}",
            std::process::id(),
            std::thread::current().id()
        ));
        let _ = std::fs::remove_dir_all(&root);
        std::fs::create_dir_all(&root).unwrap();
        // The journal keys a group by its archives' declared hashes.
        let files = [1, 2, 3, 4].map(|k| {
            let path = root.join(format!("member-{k}.ARW.straw"));
            let file = std::fs::File::create(&path).unwrap();
            strehl_raw::codec::archive::write_header(file, 1, &format!("{k:064x}")).unwrap();
            path
        });
        // One render: a journal read from disk, nothing remembered in this
        // process, and samples that differ as a repair makes them differ.
        let pass = |journal: &Path, specks: bool| {
            let shifts = [(0, 0), (1, 0), (0, 0), (0, 1)];
            let mut frames = synthetic_group_of((768, 640), shifts, [1.0; 4]);
            let m = measure(
                [&frames[0], &frames[1], &frames[2], &frames[3]],
                &synthetic_noise(),
            );
            for (f, path) in frames.iter_mut().zip(&files) {
                f.path = path.clone();
                if !specks {
                    for y in (3..f.buffer_height).step_by(9) {
                        for x in (4..f.stride).step_by(11) {
                            f.data[y * f.stride + x] += (2 * x) as u16;
                        }
                    }
                }
            }
            let others = [1, 2, 3].map(|k| files[k].clone());
            let [mut first, m2, m3, m4] = frames;
            let fits = crate::measured_assembly::fits_of_check(&m.check);
            let mut groups = one_group_stack(&first, others, m, crate::demoted_members::Mode::Off);
            groups.assembly = crate::measured_assembly::Mode::Refused;
            groups.journal = Some(std::sync::Arc::new(GroupJournal::at_path(
                journal.to_path_buf(),
                version_of(false),
            )));
            let _ = groups.noise.set(synthetic_noise());
            measured_fields()
                .lock()
                .unwrap()
                .remove(&samples_key(files.to_vec()));
            let run = || {
                groups.keep_for_assembly(0, vec![m2, m3, m4], fits, "refused by the gate");
                groups.assemble_measured(0, &mut first, true).unwrap();
            };
            if specks {
                crate::site_hits::with_reject_keys(run);
            } else {
                run();
            }
            let g = groups.take(0).expect("a virtual group is parked");
            (first.data, g.members.map(|f| f.data))
        };
        let at = |name: &str| root.join(format!("{name}.jsonl"));
        let (off, on) = (pass(&at("off"), false), pass(&at("on"), true));
        // The unset record's key, byte for byte.
        let kept = std::fs::read_to_string(at("off").with_extension("fields.jsonl")).unwrap();
        let record: Value = serde_json::from_str(kept.trim()).unwrap();
        assert_eq!(
            record["noise"].as_str().unwrap(),
            noise_identity(&synthetic_noise()).unwrap()
        );
        pass(&at("on-off"), true);
        assert!(
            pass(&at("on-off"), false) == off,
            "a render without the switch used fields measured after the speck repair"
        );
        pass(&at("off-on"), false);
        assert!(
            pass(&at("off-on"), true) == on,
            "a render with the switch used fields measured without the speck repair"
        );
        let _ = std::fs::remove_dir_all(&root);
    }

    /// The samples the exact assembly hands back were not tested for
    /// specks: with the switch on, the fields measured from them are kept
    /// under the plain key, and those of tested samples under their own.
    #[test]
    fn fields_of_untested_samples_keep_the_plain_key_under_the_speck_switch() {
        let root = std::env::temp_dir().join(format!("c24-untested-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&root);
        std::fs::create_dir_all(&root).unwrap();
        let kept_as = |tag: &str, tested: bool| {
            let files = [1, 2, 3, 4].map(|k| {
                let path = root.join(format!("{tag}-{k}.ARW.straw"));
                let file = std::fs::File::create(&path).unwrap();
                strehl_raw::codec::archive::write_header(file, 1, &format!("{k:064x}")).unwrap();
                path
            });
            let shifts = [(0, 0), (1, 0), (0, 0), (0, 1)];
            let mut frames = synthetic_group(shifts, [1.0; 4]);
            let m = measure(
                [&frames[0], &frames[1], &frames[2], &frames[3]],
                &synthetic_noise(),
            );
            for (f, path) in frames.iter_mut().zip(&files) {
                f.path = path.clone();
            }
            let others = [1, 2, 3].map(|k| files[k].clone());
            let [mut first, m2, m3, m4] = frames;
            let fits = crate::measured_assembly::fits_of_check(&m.check);
            let mut groups = one_group_stack(&first, others, m, crate::demoted_members::Mode::Off);
            groups.assembly = crate::measured_assembly::Mode::Exact;
            let journal = root.join(format!("{tag}.jsonl"));
            groups.journal = Some(std::sync::Arc::new(GroupJournal::at_path(
                journal.clone(),
                version_of(false),
            )));
            let _ = groups.noise.set(synthetic_noise());
            crate::site_hits::with_reject_keys(|| {
                let members = vec![m2, m3, m4];
                groups
                    .assemble_n11(0, &mut first, members, fits, "refused by the gate", tested)
                    .unwrap();
            });
            let kept = std::fs::read_to_string(journal.with_extension("fields.jsonl")).unwrap();
            let record: Value = serde_json::from_str(kept.trim()).unwrap();
            record["noise"].as_str().unwrap().to_string()
        };
        let plain = noise_identity(&synthetic_noise()).unwrap();
        assert_eq!(kept_as("untested", false), plain);
        let tested = kept_as("tested", true);
        assert!(tested != plain && tested.starts_with(&plain), "{tested}");
        let _ = std::fs::remove_dir_all(&root);
    }

    /// N11 `measured` takes a group the gate passes, `refused` leaves it to
    /// the default.
    #[test]
    fn n11_measured_takes_passing_groups_and_refused_does_not() {
        let frames = synthetic_group([(0, 0), (1, 0), (1, 1), (0, 1)], [1.0; 4]);
        let m = measure(
            [&frames[0], &frames[1], &frames[2], &frames[3]],
            &synthetic_noise(),
        );
        assert!(
            judge(&m, ResidualMode::Compensate).is_none(),
            "fixture must pass"
        );
        let [mut first, ..] = frames;
        first.path = PathBuf::from("n11-pass-member-1.ARW");
        let others = [2, 3, 4].map(|k| PathBuf::from(format!("n11-pass-member-{k}.ARW")));
        let mut groups = one_group_stack(&first, others, m, crate::demoted_members::Mode::Off);
        let _ = groups.noise.set(synthetic_noise());
        groups.assembly = crate::measured_assembly::Mode::Refused;
        assert!(!groups.assembles_measured(0, &first.path));
        groups.assembly = crate::measured_assembly::Mode::Measured;
        assert!(groups.assembles_measured(0, &first.path));
    }

    /// N11's extra groups: an incomplete group with two or more durable
    /// members and a complete sixteen-shot group, by the path the stack
    /// folds them as; complete one- and four-member groups are not extra.
    #[test]
    fn n11_extra_groups_are_incomplete_and_other_sized_ones() {
        let file = |g: &str, k: u64, n: u64, durable: bool| BoundFile {
            name: format!("{g}-{k}.ARW"),
            path: PathBuf::from(format!("{g}-{k}.ARW")),
            plane: 0,
            group_id: g.into(),
            member_index: k,
            members: n,
            sha256: String::new(),
            durable,
        };
        let group = |g: &str, files: Vec<BoundFile>, complete: bool| RecordedGroup {
            plane: 0,
            target: None,
            group_id: g.into(),
            files,
            complete,
            tier: Tier::Base,
            shutter: None,
        };
        let groups = vec![
            group(
                "four",
                (1..=4).map(|k| file("four", k, 4, true)).collect(),
                true,
            ),
            group("one", vec![file("one", 1, 1, true)], true),
            group(
                "missing",
                vec![
                    file("missing", 1, 4, false),
                    file("missing", 2, 4, true),
                    file("missing", 3, 4, true),
                    file("missing", 4, 4, true),
                ],
                false,
            ),
            group(
                "sixteen",
                (1..=16).map(|k| file("sixteen", k, 16, true)).collect(),
                true,
            ),
            group("lonely", vec![file("lonely", 1, 4, true)], false),
        ];
        let extra = extra_groups(&groups);
        assert_eq!(extra.len(), 2, "{extra:?}");
        assert_eq!(extra[&PathBuf::from("missing-2.ARW")].len(), 2);
        assert_eq!(extra[&PathBuf::from("sixteen-1.ARW")].len(), 15);
        // The stack folds them as the same paths.
        let list = plane_list(&groups);
        assert!(list.planes.contains(&PathBuf::from("missing-2.ARW")));
        assert!(list.planes.contains(&PathBuf::from("sixteen-1.ARW")));
    }
}
