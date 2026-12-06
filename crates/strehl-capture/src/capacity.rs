//! Admission: no reclaimable files are assumed, and no compression ratio
//! that has not been measured. Until the receiver has stored a RAW this
//! session every RAW is counted at the camera's limit; after that at twice the
//! largest file it has stored ([`frame_bound`]). The receiver's archives hold
//! a RAW in about a fifth of its size, so counting every RAW at the limit
//! refused stacks that fit four times over. A run's own check, at most five
//! seconds old before each group, uses the same bound and stops the run
//! before the disk fills.
use anyhow::{Result, ensure};
use serde_json::Value;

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
/// What one RAW may take on the PC disk: twice the largest file the
/// receiver has stored this session (`stored_max_bytes` in the transfer
/// report), never more than `raw_limit`; `raw_limit` until one is stored.
pub fn frame_bound(raw_limit: u64, report: &Value) -> u64 {
    report["stored_max_bytes"]
        .as_u64()
        .filter(|&n| n > 0)
        .map_or(raw_limit, |n| n.saturating_mul(2).min(raw_limit))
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
