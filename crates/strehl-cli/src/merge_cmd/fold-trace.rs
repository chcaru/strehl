//! `STREHL_FOLD_TRACE=1`: where a GPU fold's time goes, per step, printed
//! after the fold (round-2 performance plan, stage Q6b). Off by default; on,
//! it only reads the clock around steps that run anyway. Never arithmetic.
use std::sync::atomic::{AtomicBool, AtomicU64, Ordering};
use std::time::Instant;

pub const ENV: &str = "STREHL_FOLD_TRACE";

#[derive(Clone, Copy)]
pub(crate) enum Step {
    /// The fold thread waiting for a decoded plane.
    WaitDecode,
    /// Uploading a plane (`GpuFold::stage`).
    Stage,
    ProbeSubmit,
    ProbeCollect,
    /// The fold's submission (`add_staged`).
    Add,
    /// Handing kept luma to the depth records.
    Luma,
    /// A decoder thread decoding a plane (and its group).
    Decode,
    /// A decoder thread waiting for room in the window.
    DecoderIdle,
    /// Within a plane's decode: member 1's file.
    DecodeFile,
    /// Within it: the capture identity.
    Identity,
    /// Within it: the group's other members (and their check).
    Group,
    /// Within it: planning the plane's highlight fusion (plan X4).
    Highlight,
    /// When tracing only: waiting for the device to run the chunk's queued
    /// fold work, so [`Step::Finish`] is the readback alone.
    DeviceDrain,
    /// Reading the chunk's totals back from the device (`finish_chunk`).
    Finish,
    /// The desktop's per-plane admission maps: collecting the GPU fold's
    /// read-backs and writing their records (`emit_gpu_support`).
    Evidence,
    /// The fold thread planning a plane's highlight fusion.
    FoldHighlight,
    /// Within members 2-4: measuring a group no journal holds (the group
    /// check, `pixel_shift_cmd::measure`), on whichever thread runs it.
    GroupCheck,
    /// Highlight planning (`highlight_fusion::prepare`), on whichever
    /// thread: getting the decoded companion (waiting for its loader).
    HlLoad,
    /// A companion decoded and judged (`decode_companion`), any thread.
    HlCompanion,
    /// Within it: the RAW files of the companion and its rungs.
    HlFiles,
    /// Within it: the groups' measurements (journal or fresh).
    HlMeasure,
    /// Within it: a refused group rebuilt (N11).
    HlRebuild,
    /// Within it: the ladder fused (N13), and of that the rungs' measurement.
    HlLadder,
    HlLadderMeasure,
    /// `prepare`: the data ratio, the shift (measured or awaited), the
    /// brightness map and the ratio fit.
    HlDataRatio,
    HlShift,
    HlShiftWait,
    HlBright,
    HlFit,
    /// The glint layer's cell weights of a frame, where it is prepared
    /// (`glint_layer::frame_cells`).
    GlintCells,
    /// The glint layer's add of a frame, on the thread that folds it.
    GlintAdd,
    /// Lane gate-windows: member 1 of a refused group kept as decoded, for
    /// the restoration's member-1 plan (a decoder thread).
    MemberKeep,
    /// The member-1 plan's device submission (the fold thread).
    MemberSubmit,
    /// The member-1 plan's read-back and record (the pool).
    MemberRecord,
    /// The member-1 plan measured on the CPU (a preparing thread).
    MemberCpu,
    /// Within the group checks under windows-first: the windows estimator
    /// (`pixel_shift_windows::measure`) and the witness run again at its
    /// offsets (`witness_without_ptc` and the measurement's finish).
    WindowsMeasure,
    WitnessRerun,
    /// Within a plane's decode: plan P2's hit test and repair of its group
    /// (`STREHL_SITE_HITS=reject`).
    SiteHits,
}

const STEPS: usize = 38;
const NAMES: [&str; STEPS] = [
    "fold thread waiting for decodes",
    "upload (stage)",
    "probe submit",
    "probe collect",
    "fold submit",
    "luma hand-off",
    "decoder threads decoding",
    "decoder threads idle",
    "  of which member 1's decode",
    "  of which identity",
    "  of which members 2-4",
    "  of which highlight planning",
    "device draining queued fold work",
    "totals read back",
    "admission maps (collect, write)",
    "highlight planning (fold thread)",
    "    of which group checks",
    "hl: companion get (load/wait)",
    "hl: companion decode+judge",
    "hl:   RAW files (comp+rungs)",
    "hl:   group measurements",
    "hl:   rebuild (N11)",
    "hl:   ladder fuse (N13)",
    "hl:     of which rung measure",
    "hl: data ratio",
    "hl: shift measured",
    "hl: shift awaited",
    "hl: brightness map",
    "hl: ratio fit",
    "glint layer: frame weights (prep)",
    "glint layer: add (fold thread)",
    "member-1 plan: member 1 kept (decoder)",
    "member-1 plan: submit (fold thread)",
    "member-1 plan: read + record (pool)",
    "member-1 plan: CPU gather + energies (prep)",
    "    of which windows estimator",
    "    of which witness at windows' offsets",
    "  of which site hits (P2)",
];

static ON: AtomicBool = AtomicBool::new(false);
static NANOS: [AtomicU64; STEPS] = [const { AtomicU64::new(0) }; STEPS];
static COUNT: [AtomicU64; STEPS] = [const { AtomicU64::new(0) }; STEPS];

/// Read the switch and clear the totals (once per fold).
pub(super) fn begin() -> anyhow::Result<()> {
    let on = requested()?;
    ON.store(on, Ordering::Relaxed);
    for (n, c) in NANOS.iter().zip(&COUNT) {
        n.store(0, Ordering::Relaxed);
        c.store(0, Ordering::Relaxed);
    }
    Ok(())
}

/// Whether [`ENV`] asks for a trace.
pub(super) fn requested() -> anyhow::Result<bool> {
    requested_from(super::env_switch(ENV)?.as_deref())
}

/// `1` traces; unset, empty, `0` or `off` do not; anything else is refused
/// rather than read as "no trace" (review item I4).
fn requested_from(v: Option<&str>) -> anyhow::Result<bool> {
    match v.map(str::trim) {
        None | Some("" | "0" | "off") => Ok(false),
        Some("1") => Ok(true),
        Some(other) => anyhow::bail!("{ENV}={other:?} is not 1 or 0"),
    }
}

#[cfg(test)]
mod tests {
    use super::requested_from;

    #[test]
    fn fold_trace_refuses_a_typo_and_keeps_its_values() {
        assert!(!requested_from(None).unwrap());
        for off in ["", "0", "off", " 0 "] {
            assert!(!requested_from(Some(off)).unwrap(), "{off:?}");
        }
        assert!(requested_from(Some("1")).unwrap());
        assert!(requested_from(Some(" 1\n")).unwrap());
        for typo in ["on", "true", "l", "2"] {
            let err = requested_from(Some(typo)).unwrap_err().to_string();
            assert!(err.starts_with("STREHL_FOLD_TRACE="), "{typo:?}: {err}");
        }
    }
}

/// Whether this fold is traced.
pub(super) fn on() -> bool {
    ON.load(Ordering::Relaxed)
}

/// Run `f`, adding its time to `step` when tracing.
pub(crate) fn time<T>(step: Step, f: impl FnOnce() -> T) -> T {
    if !ON.load(Ordering::Relaxed) {
        return f();
    }
    let start = Instant::now();
    let out = f();
    NANOS[step as usize].fetch_add(start.elapsed().as_nanos() as u64, Ordering::Relaxed);
    COUNT[step as usize].fetch_add(1, Ordering::Relaxed);
    out
}

/// Print the totals, when tracing, for a fold of `wall` seconds.
pub(super) fn report(wall: f64) {
    if !ON.load(Ordering::Relaxed) {
        return;
    }
    eprintln!("fold trace      : {wall:.2} s of fold ({ENV})");
    for (k, name) in NAMES.iter().enumerate() {
        let (ns, n) = (
            NANOS[k].load(Ordering::Relaxed),
            COUNT[k].load(Ordering::Relaxed),
        );
        if n > 0 {
            eprintln!(
                "                  {name:<32} {:>8.2} s over {n:>5} ({:.1} ms each)",
                ns as f64 * 1e-9,
                ns as f64 * 1e-6 / n as f64
            );
        }
    }
}
