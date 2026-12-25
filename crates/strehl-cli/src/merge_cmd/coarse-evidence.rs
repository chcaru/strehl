//! `STREHL_PYRAMID_COARSE_EVIDENCE=relative`: the fold's rule of relative
//! evidence across planes (`strehl_core::evidence_slots`), as a render asks for
//! it; `relative-contrast` is the same rule with its contrast floor. An
//! experiment, off by default.
//!
//! The stack command puts the rule into its merge configuration, so every merge
//! of the render has it, those of later chunks and half-stacks too. This module
//! holds what surrounds the fold: which renders are refused, what the log says,
//! and what the render's record says.
use super::*;
pub(super) use strehl_core::pyramid::COARSE_EVIDENCE_ENV as ENV;
use strehl_core::pyramid::{RelativeEvidence, coarse_evidence_default};

/// The rule this process was asked for, `None` when it is off.
pub(crate) fn asked() -> Option<RelativeEvidence> {
    #[cfg(test)]
    if TEST_ON.with(std::cell::Cell::get) {
        return Some(RelativeEvidence::reviewed());
    }
    coarse_evidence_default()
}

#[cfg(test)]
thread_local! {
    /// The switch is read once a process: a test turns it on for its thread.
    static TEST_ON: std::cell::Cell<bool> = const { std::cell::Cell::new(false) };
}

/// Run `f` on this thread as a render that was asked for the rule.
#[cfg(test)]
pub(crate) fn with_rule<R>(f: impl FnOnce() -> R) -> R {
    struct Restore(bool);
    impl Drop for Restore {
        fn drop(&mut self) {
            TEST_ON.with(|t| t.set(self.0));
        }
    }
    let _restore = Restore(TEST_ON.with(|t| t.replace(true)));
    f()
}

#[cfg(all(test, feature = "gpu"))]
thread_local! {
    /// The device tests this thread has asked a made device for.
    static MADE_DEVICE: std::cell::RefCell<Option<Vec<DeviceTest>>> =
        const { std::cell::RefCell::new(None) };
}

/// Run `f` on this thread with a made device in place of the real one: it folds
/// as the CPU does, but not under the rule. Also the tests it was asked for.
#[cfg(all(test, feature = "gpu"))]
pub(super) fn with_made_device<R>(f: impl FnOnce() -> R) -> (R, Vec<DeviceTest>) {
    MADE_DEVICE.with(|d| *d.borrow_mut() = Some(Vec::new()));
    let said = f();
    let asked = MADE_DEVICE.with(|d| d.borrow_mut().take());
    (said, asked.expect("the made device"))
}

/// The made device's answer, `None` where the real one is to be tested.
#[cfg(all(test, feature = "gpu"))]
pub(super) fn made_device(test: DeviceTest) -> Option<std::result::Result<(), String>> {
    MADE_DEVICE.with(|d| {
        d.borrow_mut().as_mut().map(|asked| {
            asked.push(test);
            match test {
                DeviceTest::Fold => Ok(()),
                DeviceTest::Relative => Err("the made device".into()),
            }
        })
    })
}

/// Stop a render the rule cannot fold, or does not yet: `bands` are the bands
/// under the base. Nothing is ignored in silence.
pub(super) fn preflight(opts: &MergeOptions, bands: usize) -> Result<()> {
    pits::preflight(opts, pits::PLANES, bands)?;
    let Some(on) = opts.pyramid.relative_evidence else {
        if let Some(plan) = &opts.region_only {
            let log = std::env::var_os(REUSE_CA_ENV).filter(|v| !v.is_empty());
            original_without_rule(&plan.photo, log.as_ref().map(Path::new))?;
        }
        return Ok(());
    };
    let planes = colour_carry::band_planes();
    let repairs = region_repair::Repairs::load(opts.region_recipe.as_deref())?;
    let why = if opts.backend != MergeBackend::Pyramid {
        Some("it belongs to --merge pyramid")
    } else if opts.region_only.is_some() || repairs.active() {
        Some("source-region repair does not fold with it")
    } else if depth_guide::requested()? || fusion_calibrated::requested() {
        Some("depth-guided fusion (STREHL_FUSION) makes its own selection")
    } else if temporal_guide(std::env::var("STREHL_TEMPORAL_ENERGY").ok().as_deref()) {
        Some("temporal energy (STREHL_TEMPORAL_ENERGY) puts its own evidence in the fold")
    } else {
        BandMerge::relative_evidence_refusal(opts.pyramid, planes, bands)
    };
    match why {
        Some(why) => anyhow::bail!("{ENV}={} is not possible here: {why}", on.asked_as()),
        None => Ok(()),
    }
}

/// Whether the render asks for the temporal experiment. Asked of the request,
/// not of the build: every desktop package is compiled with the experiment.
pub(super) fn temporal_guide(asked: Option<&str>) -> bool {
    !matches!(asked, None | Some("off"))
}

/// Refuse to repair a render that was merged with the rule: the repair folds
/// without it, and its patch would sit in a picture of another merge. What the
/// original was merged with is in the record beside its photograph and in its
/// log, when the repair is given it (`--reuse-ca-from`). A render that kept
/// neither cannot be told apart.
pub(super) fn original_without_rule(photo: &Path, log: Option<&Path>) -> Result<()> {
    let record = crate::stillness_trace::record_path(photo);
    for (path, says) in [
        (Some(record.as_path()), "\"coarse_evidence\""),
        (log, SAYS_ON),
    ] {
        // A file that is not there, or cannot be read, says nothing here.
        let Some((path, text)) = path.and_then(|p| Some((p, std::fs::read(p).ok()?))) else {
            continue;
        };
        if String::from_utf8_lossy(&text).contains(says) {
            anyhow::bail!(
                "the original was merged with {ENV}=relative or its like ({} says so); a repair \
                 folds without that rule and would not match it",
                path.display()
            );
        }
    }
    Ok(())
}

/// This pass's configuration: the lateral-colour preview folds without the
/// rule, so that what it measures, and what is kept of it, stays today's.
pub(super) fn for_pass(cfg: MergeConfig, preview: bool) -> MergeConfig {
    MergeConfig {
        relative_evidence: cfg.relative_evidence.filter(|_| !preview),
        ..cfg
    }
}

/// How the log's line begins in the pass that folds with the rule.
const SAYS_ON: &str = "coarse evidence : relative,";

/// The log's line, `None` when the render does not ask for the rule.
pub(super) fn banner(asked: MergeConfig, pass: MergeConfig) -> Option<String> {
    let on = asked.relative_evidence?;
    Some(match pass.relative_evidence {
        Some(_) => format!("coarse evidence : {on} ({ENV}, an experiment)"),
        None => format!(
            "coarse evidence : off in this preview pass ({ENV}={} after it)",
            on.asked_as()
        ),
    })
}

/// How many accumulators the device's room check asks room for. With the rule
/// each half-stack has its slots beside its totals, so both are counted.
/// Without it the check asks for one, as before the rule: the second
/// half-stack's totals are missing from it.
#[cfg_attr(not(feature = "gpu"), allow(dead_code))]
pub(super) fn room_accumulators(cfg: MergeConfig, halves: bool) -> u64 {
    1 + u64::from(halves && cfg.relative_evidence.is_some())
}

/// The memory plan's line for the rule, `None` when this pass folds without it:
/// `slot_bytes` for each of `accumulators`, on the device or in this process,
/// wherever the fold's totals are.
pub(super) fn memory_line(slot_bytes: usize, accumulators: usize) -> Option<String> {
    let mb = slot_bytes.div_ceil(1 << 20);
    (slot_bytes > 0).then(|| {
        format!(
            "                  relative evidence keeps {mb} MB more in each of {accumulators} \
             accumulator(s), {} MB in all, beside their totals",
            mb * accumulators
        )
    })
}

/// The render's record names the rule only when it is on, so that every other
/// record is unchanged.
pub(crate) fn name_in_record(doc: &mut serde_json::Value) {
    if let Some(on) = asked() {
        doc["coarse_evidence"] = serde_json::json!(on.to_string());
    }
}
