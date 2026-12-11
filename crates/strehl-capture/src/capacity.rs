//! Admission: no reclaimable files are assumed, and no compression ratio
//! that has not been measured. The receiver keeps, per camera model and ISO,
//! the stored sizes of the last [`HISTORY_FRAMES`] RAWs it saved
//! ([`StoredSizes`], beside its settings, surviving restarts). A plan counts
//! each RAW at 1.15 times the largest of them at the plan's ISO; at twice the
//! largest of any ISO (or of the session) when that ISO has none; at the
//! camera's limit when there is nothing ([`frame_bound_for`], C6 of the
//! 2026-12 frontier plan). The receiver's archives hold an A7CR RAW of
//! 125 MB in 44 to 53 MB at ISO 100, so counting every RAW at the limit
//! refused stacks that fit; one high-ISO frame bounding a whole session at
//! twice its size refused an ISO 100 stack with twice its need free. A run's
//! own check, at most five seconds old before each group, uses the same
//! bound over the newest history and stops the run before the disk fills
//! when a subject stores worse than history says.
use anyhow::{Result, ensure};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::collections::{BTreeMap, VecDeque};
use std::path::Path;

use crate::model::Highlight;

pub const HEADROOM: u64 = 512 * 1024 * 1024;
// Codec framing is <= 13,328 bytes; also allow archive headers and receipts.
pub const PER_FILE_OVERHEAD: u64 = 64 * 1024;

pub fn raw_limit(status: &Value) -> u64 {
    status["raw_max_bytes"]
        .as_u64()
        .filter(|n| (1024..=crate::transport::MAX_RAW).contains(n))
        .unwrap_or(crate::transport::MAX_RAW)
}
pub fn required(frames: usize, raw_bytes: u64) -> Result<u64> {
    ensure!(
        frames > 0 && (1024..=crate::transport::MAX_RAW).contains(&raw_bytes),
        "Invalid storage estimate"
    );
    (frames as u64)
        .checked_mul(raw_bytes + PER_FILE_OVERHEAD)
        .and_then(|n| n.checked_add(HEADROOM))
        .ok_or_else(|| anyhow::anyhow!("Storage estimate overflow"))
}
/// C6 rework: [`required`] with the RAWs in flight (taken or about to be
/// taken, not yet stored on the PC: the Pi's queue and the next group)
/// counted at `limit`, the largest the camera can produce, and the rest at
/// `bound`. A history that under-counts a subject then costs at most the
/// RAWs not yet taken, never the ones already committed, so the run's check
/// stops a run before the disk goes below the headroom.
pub fn required_in_flight(frames: usize, in_flight: usize, bound: u64, limit: u64) -> Result<u64> {
    let in_flight = in_flight.min(frames);
    let rest = frames - in_flight;
    let committed = if in_flight > 0 {
        required(in_flight, limit.max(bound))? - HEADROOM
    } else {
        0
    };
    let later = if rest > 0 {
        required(rest, bound)? - HEADROOM
    } else {
        ensure!(frames > 0, "Invalid storage estimate");
        0
    };
    committed
        .checked_add(later)
        .and_then(|n| n.checked_add(HEADROOM))
        .ok_or_else(|| anyhow::anyhow!("Storage estimate overflow"))
}
/// What the run's check before a group counts (`PcCamera::prepare_capture`):
/// the RAWs still to take as planned (at least this group) and the Pi's
/// queue, and how many of them are in flight (the queue and this group),
/// which [`required_in_flight`] counts at the camera's limit. `taken` is
/// every RAW taken so far, retakes included.
pub fn run_check_frames(
    planned: usize,
    taken: usize,
    pending: usize,
    shots: usize,
) -> (usize, usize) {
    // Not `(planned - taken + pending).max(shots)`: after retakes the plan
    // says nothing is left, and the queue and this group were then counted
    // as one group in flight.
    (
        planned.saturating_sub(taken).max(shots) + pending,
        pending + shots,
    )
}
/// [`check`] over [`required_in_flight`].
pub fn check_in_flight(
    free: Option<u64>,
    frames: usize,
    in_flight: usize,
    bound: u64,
    limit: u64,
) -> Result<u64> {
    let needed = required_in_flight(frames, in_flight, bound, limit)?;
    refuse_unless_free(free, needed)
}
fn refuse_unless_free(free: Option<u64>, needed: u64) -> Result<u64> {
    let free =
        free.ok_or_else(|| anyhow::anyhow!("Cannot verify free space on the PC capture disk"))?;
    ensure!(
        free >= needed,
        "Stack needs up to {:.2} GB including headroom; only {:.2} GB is free. Shorten the stack or choose another disk",
        needed as f64 / 1e9,
        free as f64 / 1e9
    );
    Ok(needed)
}
/// What one RAW may take on the PC disk without a camera model or ISO (the
/// rule before C6): twice the largest file the receiver has stored this
/// session (`stored_max_bytes` in the transfer report), never more than
/// `raw_limit`; `raw_limit` until one is stored. [`frame_bound_for`] with
/// neither.
pub fn frame_bound(raw_limit: u64, report: &Value) -> u64 {
    frame_bound_for(raw_limit, report, None, None).bytes
}
/// The request headers a RAW is sent with (C6): the camera model and the ISO
/// property value it was taken at, for the receiver's [`StoredSizes`].
pub const MODEL_HEADER: &str = "x-strehl-camera-model";
pub const ISO_HEADER: &str = "x-strehl-iso";
/// Stored sizes kept per camera model and ISO.
pub const HISTORY_FRAMES: usize = 200;
/// Bounds on the history file: camera models, and ISOs a model.
const HISTORY_MODELS: usize = 16;
const HISTORY_ISOS: usize = 64;

/// A camera model as sent in [`MODEL_HEADER`]: printable ASCII, 1 to 64 bytes.
pub fn valid_model(model: &str) -> bool {
    (1..=64).contains(&model.len()) && model.bytes().all(|c| (0x20..0x7f).contains(&c))
}
/// A fixed ISO as the camera's property value (not 0, not auto).
pub fn valid_iso(iso: u64) -> bool {
    iso > 0 && iso <= u64::from(u32::MAX) && iso & 0xff_ffff != 0xff_ffff
}

/// What one RAW is counted at, and from what (`basis`): `iso_history`
/// (1.15 times the largest stored at the plan's ISO), `any_iso` (twice the
/// largest stored at any ISO, or this session), `limit` (nothing stored).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct FrameBound {
    pub bytes: u64,
    pub basis: &'static str,
}
/// C6: what one RAW of a plan at `iso` with the camera `model` may take on
/// the PC disk, from the receiver's history in the transfer report and the
/// session's largest stored file (`stored_max_bytes`). Never above
/// `raw_limit`. The history is the one for how the receiver stores RAWs
/// (`compress_raw` in the report): `stored_sizes` for compressed (the
/// receiver's default, and what a report without the field means),
/// `stored_sizes_uncompressed` otherwise. The session's largest is not used
/// for an uncompressed receiver: it may be a compressed size.
pub fn frame_bound_for(
    raw_limit: u64,
    report: &Value,
    model: Option<&str>,
    iso: Option<u64>,
) -> FrameBound {
    let largest = |v: &Value| v["max_bytes"].as_u64().filter(|&n| n > 0);
    let compressed = report["compress_raw"].as_bool() != Some(false);
    let key = if compressed {
        "stored_sizes"
    } else {
        "stored_sizes_uncompressed"
    };
    let history = model.map(|m| &report[key][m]);
    if let (Some(h), Some(iso)) = (history, iso)
        && let Some(n) = largest(&h[iso.to_string()])
    {
        return FrameBound {
            bytes: n.saturating_mul(23).div_ceil(20).min(raw_limit),
            basis: "iso_history",
        };
    }
    let any = history
        .and_then(Value::as_object)
        .into_iter()
        .flat_map(|isos| isos.values())
        .filter_map(largest)
        .chain(
            report["stored_max_bytes"]
                .as_u64()
                .filter(|&n| n > 0 && compressed),
        )
        .max();
    match any {
        Some(n) => FrameBound {
            bytes: n.saturating_mul(2).min(raw_limit),
            basis: "any_iso",
        },
        None => FrameBound {
            bytes: raw_limit,
            basis: "limit",
        },
    }
}

/// C6: the receiver's record, per camera model, ISO and storage (compressed
/// or not), of the stored sizes of the last [`HISTORY_FRAMES`] RAWs it saved. Kept in a small JSON file
/// beside its settings; a missing or unreadable file is an empty history
/// (admission then falls back to its wider bounds).
#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
pub struct StoredSizes {
    /// RAWs the receiver stored compressed (its archive, the default). A
    /// file from before the split has only this map, and it is read as
    /// compressed: the receiver compresses unless the owner turns it off,
    /// and an uncompressed size read as compressed only over-counts.
    #[serde(default)]
    cameras: History,
    /// RAWs stored as they came (the receiver's compression off).
    #[serde(default, skip_serializing_if = "BTreeMap::is_empty")]
    uncompressed: History,
}
type History = BTreeMap<String, BTreeMap<u64, VecDeque<u64>>>;
impl StoredSizes {
    pub fn load(path: &Path) -> Self {
        std::fs::read(path)
            .ok()
            .and_then(|b| serde_json::from_slice::<Self>(&b).ok())
            .map(Self::bounded)
            .unwrap_or_default()
    }
    pub fn save(&self, path: &Path) -> Result<()> {
        crate::receiver::save_json(path, self)
    }
    /// A file edited by hand is held to the same bounds as a recorded one.
    fn bounded(mut self) -> Self {
        Self::bound_history(&mut self.cameras);
        Self::bound_history(&mut self.uncompressed);
        self
    }
    fn bound_history(history: &mut History) {
        let mut models = 0;
        history.retain(|model, isos| {
            isos.retain(|&iso, sizes| {
                sizes.retain(|&n| n > 0);
                while sizes.len() > HISTORY_FRAMES {
                    sizes.pop_front();
                }
                valid_iso(iso) && !sizes.is_empty()
            });
            while isos.len() > HISTORY_ISOS {
                isos.pop_last();
            }
            let keep = valid_model(model) && !isos.is_empty() && models < HISTORY_MODELS;
            models += usize::from(keep);
            keep
        });
    }
    /// One RAW saved compressed ([`Self::record_stored`]).
    pub fn record(&mut self, model: &str, iso: u64, stored_bytes: u64) -> bool {
        self.record_stored(model, iso, true, stored_bytes)
    }
    /// One saved RAW, `compressed` as the receiver stored it. Refused (false)
    /// for an invalid model or ISO, an empty size, or a model or ISO past the
    /// file's bounds.
    pub fn record_stored(
        &mut self,
        model: &str,
        iso: u64,
        compressed: bool,
        stored_bytes: u64,
    ) -> bool {
        if !valid_model(model) || !valid_iso(iso) || stored_bytes == 0 {
            return false;
        }
        let history = if compressed {
            &mut self.cameras
        } else {
            &mut self.uncompressed
        };
        if !history.contains_key(model) && history.len() >= HISTORY_MODELS {
            return false;
        }
        let isos = history.entry(model.to_owned()).or_default();
        if !isos.contains_key(&iso) && isos.len() >= HISTORY_ISOS {
            return false;
        }
        let sizes = isos.entry(iso).or_default();
        sizes.push_back(stored_bytes);
        while sizes.len() > HISTORY_FRAMES {
            sizes.pop_front();
        }
        true
    }
    /// `{model: {iso: {"max_bytes", "frames"}}}` for compressed RAWs: what
    /// the receiver's status carries as `stored_sizes` and
    /// [`frame_bound_for`] reads.
    pub fn public(&self) -> Value {
        Self::public_of(&self.cameras)
    }
    /// The same for RAWs stored uncompressed: `stored_sizes_uncompressed`.
    pub fn public_uncompressed(&self) -> Value {
        Self::public_of(&self.uncompressed)
    }
    fn public_of(history: &History) -> Value {
        let mut out = serde_json::Map::new();
        for (model, isos) in history {
            let mut m = serde_json::Map::new();
            for (iso, sizes) in isos {
                m.insert(
                    iso.to_string(),
                    json!({"max_bytes":sizes.iter().max(),"frames":sizes.len()}),
                );
            }
            out.insert(model.clone(), Value::Object(m));
        }
        Value::Object(out)
    }
}
/// The RAWs a plan of `planes` planes takes: its groups and its highlight
/// groups (every rung of a ladder). Retakes and highlight reactions are not
/// known beforehand; the run's own check covers them.
pub fn plan_frames(planes: usize, shots: u64, highlight: Option<&Highlight>) -> usize {
    let groups = planes * shots as usize;
    let extra = highlight.map_or(0, |h| {
        let taking = (1..=planes as u64).filter(|&p| h.applies(p)).count();
        taking * h.shutters().count() * usize::from(h.shots)
    });
    groups + extra
}
pub fn check(free: Option<u64>, frames: usize, raw_bytes: u64) -> Result<u64> {
    let needed = required(frames, raw_bytes)?;
    refuse_unless_free(free, needed)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn four_shots_and_incompressible_data_must_fit_before_capture() {
        let raw = crate::ptp::MEMBER_LIMIT;
        let single = required(900, raw).unwrap();
        let four = required(3600, raw).unwrap();
        assert_eq!(four - HEADROOM, 4 * (single - HEADROOM));
        assert!(check(Some(single), 3600, raw).is_err());
        assert!(check(Some(four - 1), 3600, raw).is_err());
        assert!(check(None, 3600, raw).is_err());
        assert_eq!(check(Some(four), 3600, raw).unwrap(), four);
    }
    #[test]
    fn measured_files_bound_a_raw_at_twice_the_largest_and_never_above_the_limit() {
        let raw = crate::ptp::MEMBER_LIMIT;
        assert_eq!(frame_bound(raw, &serde_json::json!({})), raw);
        assert_eq!(
            frame_bound(raw, &serde_json::json!({"stored_max_bytes": 0})),
            raw
        );
        assert_eq!(
            frame_bound(raw, &serde_json::json!({"stored_max_bytes": 25_000_000})),
            50_000_000
        );
        assert_eq!(
            frame_bound(raw, &serde_json::json!({"stored_max_bytes": raw})),
            raw
        );
    }
    const A7CR: &str = "ILCE-7CR";
    /// The 2026-12-10 rig night: ISO 100 RAWs stored at 44 to 53 MB, a
    /// high-ISO frame at 84 MB, 121 four-shot planes, 59 GB free.
    fn iso_100_history() -> StoredSizes {
        let mut sizes = StoredSizes::default();
        for i in 0..HISTORY_FRAMES as u64 {
            assert!(sizes.record(A7CR, 100, 44_000_000 + (i % 10) * 1_000_000));
        }
        sizes
    }

    /// C6 acceptance: a session that begins with ISO 3200 frames then plans
    /// an ISO 100 stack is bounded by the ISO 100 history. Today's bound
    /// (twice the session's largest file) refuses the same plan.
    #[test]
    fn an_iso_100_plan_after_iso_3200_frames_is_bounded_by_the_iso_100_history() {
        let limit = crate::ptp::MEMBER_LIMIT;
        let mut sizes = iso_100_history();
        let mut report = json!({});
        for _ in 0..8 {
            assert!(sizes.record(A7CR, 3200, 84_000_000));
            report["stored_max_bytes"] = json!(84_000_000u64);
        }
        report["stored_sizes"] = sizes.public();
        assert_eq!(report["stored_sizes"][A7CR]["100"]["max_bytes"], 53_000_000);
        assert_eq!(report["stored_sizes"][A7CR]["100"]["frames"], 200);
        let (frames, free) = (121 * 4, 59_000_000_000u64);
        // The failing input: today's bound, 168 MB a RAW, 81.8 GB needed.
        let today = frame_bound(limit, &report);
        assert_eq!(today, limit);
        let refused = check(Some(free), frames, today).unwrap_err().to_string();
        assert!(refused.contains("needs up to 81.77 GB"), "{refused}");
        // C6: 1.15 times the ISO 100 history's largest, 61 MB a RAW.
        let bound = frame_bound_for(limit, &report, Some(A7CR), Some(100));
        assert_eq!(
            bound,
            FrameBound {
                bytes: 60_950_000,
                basis: "iso_history"
            }
        );
        let needed = check(Some(free), frames, bound.bytes).unwrap();
        assert!(needed < 30_100_000_000, "{needed}");
        // An ISO 3200 plan is bounded by its own history.
        assert_eq!(
            frame_bound_for(limit, &report, Some(A7CR), Some(3200)).bytes,
            96_600_000
        );
    }

    /// The fallbacks: an ISO with no history takes twice the largest of any
    /// ISO (or of the session); a camera with none takes the session's
    /// rule; nothing at all takes the camera's limit; never above it.
    #[test]
    fn without_history_at_the_plans_iso_the_bound_widens() {
        let limit = crate::ptp::MEMBER_LIMIT;
        let mut sizes = iso_100_history();
        assert!(sizes.record(A7CR, 800, 60_000_000));
        assert!(sizes.record("ILCE-7RM5", 100, 30_000_000));
        let report = json!({"stored_sizes": sizes.public()});
        let any = frame_bound_for(limit, &report, Some(A7CR), Some(400));
        assert_eq!(
            any,
            FrameBound {
                bytes: 120_000_000,
                basis: "any_iso"
            }
        );
        // No ISO reported: the same.
        assert_eq!(frame_bound_for(limit, &report, Some(A7CR), None), any);
        // The session's largest counts in the wider bound too.
        let mut session = report.clone();
        session["stored_max_bytes"] = json!(70_000_000u64);
        assert_eq!(
            frame_bound_for(limit, &session, Some(A7CR), Some(400)).bytes,
            140_000_000
        );
        // Another camera's history never bounds this one.
        let other = frame_bound_for(limit, &report, Some("ILCE-1"), Some(100));
        assert_eq!(
            other,
            FrameBound {
                bytes: limit,
                basis: "limit"
            }
        );
        assert_eq!(
            frame_bound_for(limit, &session, Some("ILCE-1"), Some(100)),
            FrameBound {
                bytes: 140_000_000,
                basis: "any_iso"
            }
        );
        // Nothing stored anywhere: the camera's limit.
        assert_eq!(frame_bound_for(limit, &json!({}), None, None).bytes, limit);
        assert_eq!(
            frame_bound_for(limit, &json!({"stored_sizes": null}), Some(A7CR), Some(100)).basis,
            "limit"
        );
        // Never above the limit, at either rate.
        let mut big = StoredSizes::default();
        assert!(big.record(A7CR, 100, limit));
        let report = json!({"stored_sizes": big.public()});
        assert_eq!(
            frame_bound_for(limit, &report, Some(A7CR), Some(100)).bytes,
            limit
        );
        assert_eq!(
            frame_bound_for(limit, &report, Some(A7CR), Some(200)).bytes,
            limit
        );
        // Without a model or ISO the rule is today's, exactly.
        for stored in [0u64, 25_000_000, limit] {
            let r = json!({"stored_max_bytes": stored, "stored_sizes": big.public()});
            assert_eq!(
                frame_bound_for(limit, &r, None, None).bytes,
                frame_bound(limit, &r)
            );
        }
    }

    /// The history is the last 200 RAWs of each camera and ISO, refuses
    /// what it cannot key, survives a restart through its file, and starts
    /// empty from a missing or damaged one.
    #[test]
    fn the_history_keeps_the_last_200_and_survives_a_restart() {
        let mut sizes = StoredSizes::default();
        assert!(sizes.record(A7CR, 100, 120_000_000));
        for _ in 0..HISTORY_FRAMES - 1 {
            assert!(sizes.record(A7CR, 100, 50_000_000));
        }
        assert_eq!(sizes.public()[A7CR]["100"]["max_bytes"], 120_000_000);
        assert!(sizes.record(A7CR, 100, 50_000_000));
        assert_eq!(sizes.public()[A7CR]["100"]["max_bytes"], 50_000_000);
        assert_eq!(sizes.public()[A7CR]["100"]["frames"], 200);
        assert!(!sizes.record("", 100, 1));
        assert!(!sizes.record("bad\nmodel", 100, 1));
        assert!(!sizes.record(A7CR, 0, 1));
        assert!(!sizes.record(A7CR, 0xff_ffff, 1));
        assert!(!sizes.record(A7CR, 100, 0));
        for iso in 1..=HISTORY_ISOS as u64 + 4 {
            sizes.record(A7CR, 1000 + iso, 1);
        }
        assert_eq!(
            sizes.public()[A7CR].as_object().unwrap().len(),
            HISTORY_ISOS
        );
        let temp = tempfile::tempdir().unwrap();
        let path = temp.path().join("receiver.stored-sizes.json");
        assert_eq!(StoredSizes::load(&path), StoredSizes::default());
        sizes.save(&path).unwrap();
        let restarted = StoredSizes::load(&path);
        assert_eq!(restarted, sizes);
        assert_eq!(restarted.public(), sizes.public());
        std::fs::write(&path, b"{not json").unwrap();
        assert_eq!(StoredSizes::load(&path), StoredSizes::default());
        // A file edited past the bounds is read within them.
        let long: Vec<u64> = (1..=300).collect();
        std::fs::write(
            &path,
            serde_json::to_vec(
                &json!({"cameras":{A7CR:{"100":long,"0":[5]},"bad\nmodel":{"100":[9]}}}),
            )
            .unwrap(),
        )
        .unwrap();
        let read = StoredSizes::load(&path).public();
        assert_eq!(read, json!({A7CR:{"100":{"max_bytes":300,"frames":200}}}));
    }

    /// C6 rework: sizes stored compressed and uncompressed are kept apart;
    /// a report says which applies (`compress_raw`, compressed when absent);
    /// a file from before the split is read as compressed.
    #[test]
    fn compressed_and_uncompressed_sizes_are_kept_apart() {
        let limit = crate::ptp::MEMBER_LIMIT;
        let mut sizes = iso_100_history();
        assert!(sizes.record_stored(A7CR, 100, false, 125_000_000));
        let mut report = json!({"stored_sizes": sizes.public(),
            "stored_sizes_uncompressed": sizes.public_uncompressed(),
            "stored_max_bytes": 53_000_000u64});
        let at = |report: &Value, iso| frame_bound_for(limit, report, Some(A7CR), Some(iso));
        assert_eq!(at(&report, 100).bytes, 60_950_000);
        report["compress_raw"] = json!(true);
        assert_eq!(at(&report, 100).bytes, 60_950_000);
        // Compression off: the uncompressed history, 1.15 x 125 MB.
        report["compress_raw"] = json!(false);
        assert_eq!(
            at(&report, 100),
            FrameBound {
                bytes: 143_750_000,
                basis: "iso_history"
            }
        );
        // Off, with no uncompressed RAW stored: the limit, not twice a
        // compressed size (the session's largest is left out).
        report["stored_sizes_uncompressed"] = json!({});
        assert_eq!(
            at(&report, 100),
            FrameBound {
                bytes: limit,
                basis: "limit"
            }
        );
        // A file from before the split: its sizes are compressed ones.
        let temp = tempfile::tempdir().unwrap();
        let path = temp.path().join("receiver.stored-sizes.json");
        std::fs::write(&path, br#"{"cameras":{"ILCE-7CR":{"100":[50000000]}}}"#).unwrap();
        let read = StoredSizes::load(&path);
        assert_eq!(
            read.public(),
            json!({A7CR:{"100":{"max_bytes":50_000_000,"frames":1}}})
        );
        assert_eq!(read.public_uncompressed(), json!({}));
        // Both survive a restart.
        sizes.save(&path).unwrap();
        let restarted = StoredSizes::load(&path);
        assert_eq!(restarted, sizes);
        assert_eq!(
            restarted.public_uncompressed()[A7CR]["100"]["max_bytes"],
            125_000_000
        );
    }

    /// One run against a simulated PC disk: the run's own check before each
    /// four-shot group (the five-second check, at most one group old),
    /// counting the rest of the run at the bound the receiver's newest
    /// history gives (`guard` false: no check after the start). `stored(frame)`
    /// is what each RAW takes. The RAWs taken and the bytes left, `None` when
    /// the disk filled.
    fn simulate_run(
        free: u64,
        frames: usize,
        guard: bool,
        stored: impl Fn(usize) -> u64,
    ) -> (usize, Option<u64>) {
        let limit = crate::ptp::MEMBER_LIMIT;
        let mut sizes = iso_100_history();
        let mut free = free;
        let bound = |sizes: &StoredSizes| {
            frame_bound_for(
                limit,
                &json!({"stored_sizes": sizes.public()}),
                Some(A7CR),
                Some(100),
            )
            .bytes
        };
        check(Some(free), frames, bound(&sizes)).expect("admitted at the start");
        let mut taken = 0;
        while taken < frames {
            if guard && check(Some(free), frames - taken, bound(&sizes)).is_err() {
                break;
            }
            for _ in 0..4 {
                let n = stored(taken);
                let Some(left) = free.checked_sub(n) else {
                    return (taken, None);
                };
                free = left;
                sizes.record(A7CR, 100, n);
                taken += 1;
            }
        }
        (taken, Some(free))
    }

    /// C6 acceptance: an incompressible frame planted mid-run stops the run
    /// with the disk above the headroom; the same run without it completes.
    #[test]
    fn an_incompressible_frame_mid_run_stops_the_run_above_the_headroom() {
        let (frames, free) = (121 * 4, 33_000_000_000u64);
        let typical = |i: usize| 46_000_000 + (i as u64 * 7_919) % 6_000_000;
        // The control: as history says, the run completes.
        let (taken, left) = simulate_run(free, frames, true, typical);
        assert_eq!(taken, frames);
        assert!(left.unwrap() > HEADROOM);
        // One RAW stored at its full 125 MB, a third of the way in.
        let planted = |i: usize| if i == 161 { 125_000_000 } else { typical(i) };
        let (taken, left) = simulate_run(free, frames, true, planted);
        assert!(taken > 161 && taken < frames, "stopped after {taken}");
        assert!(left.unwrap() > HEADROOM, "{left:?} bytes left");
        // A subject that stores at full size from there on: without the
        // run's check the disk fills; with it the run stops above the
        // headroom.
        let worse = |i: usize| if i >= 161 { 125_000_000 } else { typical(i) };
        assert_eq!(simulate_run(free, frames, false, worse).1, None);
        let (taken, left) = simulate_run(free, frames, true, worse);
        assert!(taken > 161 && taken < frames, "stopped after {taken}");
        assert!(left.unwrap() > HEADROOM, "{left:?} bytes left");
    }
    /// C6 rework: the run's loop as `PcCamera::prepare_capture` runs it,
    /// against a simulated PC disk. Four-shot groups; before each, room in
    /// the Pi's queue (at most `MAX_PENDING` RAWs: the oldest are delivered
    /// first, all of them at once when `eager`), then the check: a reading
    /// of the receiver every `every` groups (the 5 s round trip), and with
    /// `rework` a check of every group against that reading less what was
    /// stored since, the RAWs in flight (queue and this group) at the
    /// camera's limit. Without `rework`, the lane's rule: the round trip
    /// only, every RAW at the history's bound. The history starts dark (200
    /// RAWs at 30 MB); every RAW of the run stores at `stored`. The disk
    /// starts at exactly the admission figure for `frames` RAWs. Returns the
    /// lowest free space the disk reached, the stopped run's queue
    /// delivered too (negative: the disk filled).
    fn worst_run(
        frames: usize,
        retakes: usize,
        every: usize,
        eager: bool,
        rework: bool,
        stored: u64,
    ) -> i128 {
        const MAX_PENDING: usize = 8;
        let limit = crate::ptp::MEMBER_LIMIT;
        let shots = 4;
        let mut sizes = StoredSizes::default();
        for _ in 0..HISTORY_FRAMES {
            sizes.record(A7CR, 100, 30_000_000);
        }
        let bound = |sizes: &StoredSizes| {
            frame_bound_for(
                limit,
                &json!({"stored_sizes": sizes.public()}),
                Some(A7CR),
                Some(100),
            )
            .bytes
        };
        let in_flight = |pending: usize| if rework { pending + shots } else { 0 };
        let mut free =
            i128::from(required_in_flight(frames, in_flight(0), bound(&sizes), limit).unwrap());
        let mut lowest = free;
        let mut queue = 0usize;
        let (mut taken, mut reading, mut since) = (0usize, 0i128, 0i128);
        let deliver =
            |queue: &mut usize, free: &mut i128, since: &mut i128, sizes: &mut StoredSizes| {
                *queue -= 1;
                *free -= i128::from(stored);
                *since += i128::from(stored);
                sizes.record(A7CR, 100, stored);
            };
        for group in 0.. {
            // Retakes (error correction) take groups past the plan.
            if taken >= frames + retakes * shots {
                break;
            }
            while queue + shots > MAX_PENDING || (eager && queue > 0) {
                deliver(&mut queue, &mut free, &mut since, &mut sizes);
                lowest = lowest.min(free);
            }
            let (remaining, flying) = run_check_frames(frames, taken, queue, shots);
            let flying = if rework { flying } else { 0 };
            let ok = if group % every == 0 {
                reading = free;
                since = 0;
                check_in_flight(
                    u64::try_from(reading).ok(),
                    remaining,
                    flying,
                    bound(&sizes),
                    limit,
                )
                .is_ok()
            } else if rework {
                check_in_flight(
                    u64::try_from(reading - since).ok(),
                    remaining,
                    flying,
                    bound(&sizes),
                    limit,
                )
                .is_ok()
            } else {
                true
            };
            if !ok {
                break;
            }
            taken += shots;
            queue += shots;
        }
        while queue > 0 {
            deliver(&mut queue, &mut free, &mut since, &mut sizes);
            lowest = lowest.min(free);
        }
        lowest
    }

    /// C6 rework: the worst case of the review (a dark history, then RAWs
    /// that do not compress, on a disk filled to the admission figure)
    /// never takes the disk below the headroom, for any plan length, any
    /// spacing of the round trip and either delivery order. The lane's rule
    /// (the RAWs in flight at the history's bound, the round trip only) is
    /// the control: it fills the disk.
    #[test]
    fn a_run_of_large_raws_never_takes_the_disk_below_the_headroom() {
        let limit = crate::ptp::MEMBER_LIMIT;
        let mut worst_lane = i128::MAX;
        for stored in [125_000_000, limit + 13_328] {
            for frames in (4..=64).step_by(4) {
                // Rework review: retaken groups past the plan's last count
                // too (the group about to be taken is in flight).
                for retakes in 0..=2 {
                    for every in 1..=4 {
                        for eager in [false, true] {
                            let lowest = worst_run(frames, retakes, every, eager, true, stored);
                            assert!(
                                lowest >= i128::from(HEADROOM),
                                "{frames} RAWs and {retakes} retakes at {stored}, every {every}, eager {eager}: {lowest}"
                            );
                            worst_lane = worst_lane
                                .min(worst_run(frames, retakes, every, eager, false, stored));
                        }
                    }
                }
            }
        }
        // The control: the lane's rule passes the headroom and fills the disk.
        assert!(worst_lane < 0, "{worst_lane}");
    }

    #[test]
    fn a_plan_counts_its_highlight_groups_and_every_rung() {
        // The green-and-gold scarab's plan: 135 four-shot planes, a highlight
        // group on every second plane from the first: 812 RAWs, not 540.
        let h = Highlight::single(65551, 2, 1, u32::MAX, 4);
        assert_eq!(plan_frames(135, 4, None), 540);
        assert_eq!(plan_frames(135, 4, Some(&h)), 812);
        let ladder = Highlight {
            shorter: Some(65566),
            ..h
        };
        assert_eq!(plan_frames(135, 4, Some(&ladder)), 540 + 2 * 272);
        let late = Highlight::single(65551, 1, 100, 110, 4);
        assert_eq!(plan_frames(105, 4, Some(&late)), 420 + 6 * 4);
    }
}
