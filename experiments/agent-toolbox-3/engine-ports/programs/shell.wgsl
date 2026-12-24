// The other half of hairs.wgsl: the shell with nothing that stands in front of it.
fn front(h: Here) -> f32 {
    return smoothstep(5.0, 10.0, f32(h.plane) - field(SURFACE, 0u, 0u, h.x, h.y));
}
fn vote(h: Here, w: f32, detail: f32) -> f32 { return w * (1.0 - front(h)); }
