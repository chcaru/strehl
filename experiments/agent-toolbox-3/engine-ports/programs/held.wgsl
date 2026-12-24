// "Do not let planes that are nowhere near the shell speak about the shell." Votes only within 8 planes of the
// subject, and the broad tones from the 3 or so planes nearest to it.
fn off(h: Here) -> f32 { return f32(h.plane) - field(SURFACE, 0u, 0u, h.x, h.y); }
fn vote(h: Here, w: f32, detail: f32) -> f32 { return w * (1.0 - smoothstep(7.0, 9.0, abs(off(h)))); }
fn share(h: Here) -> f32 { let d = off(h) / 3.0; return exp(-0.5 * d * d); }
