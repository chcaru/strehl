// The engine's own choice of detail, but the broad tones from the subject's own planes only.
fn off(h: Here) -> f32 { return f32(h.plane) - field(SURFACE, 0u, 0u, h.x, h.y); }
fn vote(h: Here, w: f32, detail: f32) -> f32 {
    return select(w, w * (1.0 - smoothstep(7.0, 9.0, abs(off(h)))), h.level >= 3u);
}
fn share(h: Here) -> f32 { let d = off(h) / 3.0; return exp(-0.5 * d * d); }
