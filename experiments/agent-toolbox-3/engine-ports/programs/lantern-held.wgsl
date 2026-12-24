// lantern.wgsl mended. There the plain mean, which carries the broad tones, was a mean over all planes, so a glint's
// wide disc in the deep planes came back six times as bright. Here the mean is taken near the subject's own plane.
fn light(h: Here, rgb: vec3<f32>) -> vec3<f32> {
    let deep = 1.0 - smoothstep(62.0, 88.0, f32(h.plane));
    return rgb * mix(1.0, 6.0, deep);
}
fn near(h: Here) -> f32 {
    let d = (f32(h.plane) - field(DEPTH, 0u, 0u, h.x, h.y)) / 5.0;
    return exp(-0.5 * d * d);
}
fn vote(h: Here, w: f32, detail: f32) -> f32 { return w * (0.001 + near(h)); }
fn share(h: Here) -> f32 { return near(h); }
