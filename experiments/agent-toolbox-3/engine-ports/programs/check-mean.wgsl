// The check of `share`: nobody votes, and planes 58 to 62 carry the mean in unequal parts (their sum is not 1).
// The picture must be the captured planes' own weighted mean, which `checkmean.py` works out from the kept window.
fn vote(h: Here, w: f32, detail: f32) -> f32 { return 0.0; }
fn share(h: Here) -> f32 {
    let d = (f32(h.plane) - 60.0) / 1.5;
    return 20.0 * exp(-0.5 * d * d) * step(abs(f32(h.plane) - 60.0), 2.5);
}
