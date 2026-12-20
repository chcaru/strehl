"""qf-depthwin2: the windowed ensemble decision in crates/strehl-core/src/pyramid.rs (run once)."""
import sys

p = sys.argv[1]
s = open(p, encoding='utf-8').read()


def rep(old, new):
    global s
    assert s.count(old) == 1, (s.count(old), old[:80])
    s = s.replace(old, new)


rep("""    guide: Option<(std::sync::Arc<DepthGuide>, f32)>,
""", """    guide: Option<(std::sync::Arc<DepthGuide>, f32)>,
    /// Lane qf-depthwin2 (the depth window's stage one, a prototype; `None`
    /// unless [`Self::set_ensemble_counts`]): per Laplacian level, each
    /// coefficient's sum of frame admissions. The ensemble's sums are then the
    /// admitted frames' (the device weighted them), and its dominance test
    /// counts these frames instead of every frame.
    ensemble_counts: Option<Vec<Vec<f32>>>,
""")
rep("""            guide: None,
""", """            guide: None,
            ensemble_counts: None,
""")
rep("""    pub fn frames(&self) -> u32 {
        self.frames
    }""", """    pub fn frames(&self) -> u32 {
        self.frames
    }

    /// Lane qf-depthwin2: the per-coefficient frame counts the ensemble's
    /// dominance test uses ([`Self::ensemble_counts`]'s field), one vector per
    /// Laplacian level from level 0. Panics on a size mismatch.
    pub fn set_ensemble_counts(&mut self, counts: Vec<Vec<f32>>) {
        let nb = self.sizes.len() - 1;
        assert!(counts.len() >= nb, "ensemble counts for {} of {nb} levels", counts.len());
        for (k, c) in counts.iter().take(nb).enumerate() {
            assert_eq!(c.len(), self.sizes[k].pixels(), "ensemble counts of level {k}");
        }
        self.ensemble_counts = Some(counts);
    }""")
rep("""        let frames = self.frames;
        let b = (0..px)
            .into_par_iter()
            .map(|j| {
                let e = self.esum[k][j];
                let dominance = dominance_blend(self.zmax[k][j], self.zsum[k][j], frames, dlo, dhi);""", """        let frames = self.frames;
        let counts = self.ensemble_counts.as_ref().map(|c| &c[k][..px]);
        let b = (0..px)
            .into_par_iter()
            .map(|j| {
                let e = self.esum[k][j];
                let dominance = match counts {
                    // Lane qf-depthwin2: the admitted frames' count here.
                    Some(n) => dominance_blend_n(self.zmax[k][j], self.zsum[k][j], n[j], dlo, dhi),
                    None => dominance_blend(self.zmax[k][j], self.zsum[k][j], frames, dlo, dhi),
                };""")
rep("""fn dominance_blend(zmax: f32, zsum: f32, frames: u32, lo: f32, hi: f32) -> f32 {""", """/// [`dominance_blend`] over a fractional frame count (lane qf-depthwin2's
/// admitted frames): under two frames there is nothing to compare, and the
/// selection stands.
fn dominance_blend_n(zmax: f32, zsum: f32, n: f32, lo: f32, hi: f32) -> f32 {
    if n.is_nan() || n < 2.0 {
        return 1.0;
    }
    let rest = (zsum - zmax).max(0.0) / (n - 1.0);
    if rest.is_nan() || rest <= 0.0 {
        return 1.0;
    }
    let typical = ((rest / 2.0).ln() / std::f32::consts::LN_2).clamp(0.0, 1.0);
    log_ramp(zmax / rest, lo, hi).max(typical)
}

fn dominance_blend(zmax: f32, zsum: f32, frames: u32, lo: f32, hi: f32) -> f32 {""")
open(p, 'w', encoding='utf-8', newline='\n').write(s)
print('ok')
