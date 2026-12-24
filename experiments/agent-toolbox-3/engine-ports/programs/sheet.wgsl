// "Hold the head, and let the back melt into its own lights."
// Only planes up to `last` may vote; toward the tail `last` lies ever further beneath the shell, so the shell
// is drawn by planes the lens truly took out of focus. The legs lie deeper still and keep their focus.
fn upto(h: Here) -> f32 {
    let last = field(SHEET, 0u, 0u, h.x, h.y);
    return clamp((last + 4.0 - f32(h.plane)) / 4.0, 0.0, 1.0);
}
fn vote(h: Here, w: f32, detail: f32) -> f32 { return w * upto(h); }
fn share(h: Here) -> f32 {
    let last = field(SHEET, 0u, 0u, h.x, h.y);
    let span = field(SHEET, 0u, 1u, h.x, h.y);
    let under = clamp((f32(h.plane) - (last - span) + 4.0) / 4.0, 0.0, 1.0);
    return upto(h) * under * field(SHEET, 0u, 2u, h.x, h.y);
}
