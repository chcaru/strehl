// held.wgsl with the full depth map (legs, ground and all) in place of the smooth surface.
fn off(h: Here) -> f32 { return f32(h.plane) - field(DEPTH, 0u, 0u, h.x, h.y); }
fn vote(h: Here, w: f32, detail: f32) -> f32 { return w * (1.0 - smoothstep(7.0, 9.0, abs(off(h)))); }
fn share(h: Here) -> f32 { let d = off(h) / 3.0; return exp(-0.5 * d * d); }
