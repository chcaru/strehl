// "Sharp here, and falling away as a lens would, from there." Focus as a field.
// FOCUS, one plane, four channels: 0 the plane to take (S), 1 how many planes deep, 2 planes / sum of the bell, so that shares
// average 1, 3 how much the engine's own choice counts (1 where S is the surface itself, 0 where blur is asked for).
fn bell(h: Here) -> f32 {
    let d = (f32(h.plane) - field(FOCUS, 0u, 0u, h.x, h.y)) / field(FOCUS, 0u, 1u, h.x, h.y);
    return exp(-0.5 * d * d);
}
fn vote(h: Here, w: f32, detail: f32) -> f32 {
    return w * bell(h) * step(0.5, field(FOCUS, 0u, 3u, h.x, h.y));
}
fn share(h: Here) -> f32 { return bell(h) * field(FOCUS, 0u, 2u, h.x, h.y); }
