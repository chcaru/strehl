// "The hairs, and only the hairs." Only planes well in front of the shell may vote.
fn front(h: Here) -> f32 {
    return smoothstep(5.0, 10.0, f32(h.plane) - field(SURFACE, 0u, 0u, h.x, h.y));
}
fn vote(h: Here, w: f32, detail: f32) -> f32 { return w * front(h); }
