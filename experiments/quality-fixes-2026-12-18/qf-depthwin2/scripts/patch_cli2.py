"""qf-depthwin2: the windowed ensemble decision, CLI side (merge_cmd.rs; run once)."""
import sys

p = sys.argv[1]
s = open(p, encoding='utf-8').read()


def rep(old, new):
    global s
    assert s.count(old) == 1, (s.count(old), old[:80])
    s = s.replace(old, new)


rep("""/// The second half-stack's device totals absorbed into the first's.
fn device_absorb(""", """/// Lane qf-depthwin2: with the depth window's windowed mean, accumulator
/// `acc`'s per-coefficient sums of admissions become `merge`'s ensemble frame
/// counts ([`BandMerge::set_ensemble_counts`]); without it, nothing.
fn device_window_counts(device: &mut FinishDevice, acc: usize, merge: &mut BandMerge) -> Result<()> {
    #[cfg(feature = "gpu")]
    {
        device.select_accumulator(acc);
        if let Some(counts) = device.window_counts().map_err(|e| anyhow::anyhow!(e))? {
            merge.set_ensemble_counts(counts);
        }
        Ok(())
    }
    #[cfg(not(feature = "gpu"))]
    {
        let _ = (acc, merge);
        match *device {}
    }
}

/// The second half-stack's device totals absorbed into the first's.
fn device_absorb(""")
rep("""    if let Some(odd) = halves {""", """    if let Some(mut odd) = halves {""")
rep("""            Some(dev) => {
                // The host's part of each half's finish (the blend
                // maps), side by side; the device resolves and collapses.
                let (even_plan, odd_plan) =""", """            Some(dev) => {
                device_window_counts(dev, 0, &mut merge)?;
                device_window_counts(dev, 1, &mut odd)?;
                // The host's part of each half's finish (the blend
                // maps), side by side; the device resolves and collapses.
                let (even_plan, odd_plan) =""")
rep("""        Some(dev) => {
            let plan = merge.finish_plan();
            let planes = device_finish(dev, 0, &plan)?;""", """        Some(dev) => {
            device_window_counts(dev, 0, &mut merge)?;
            let plan = merge.finish_plan();
            let planes = device_finish(dev, 0, &plan)?;""")
open(p, 'w', encoding='utf-8', newline='\n').write(s)
print('ok')
