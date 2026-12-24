// "Every hair stays sharp, and the light around it comes from a lens thrown out of focus." Fine detail from the surface, coarse light
// from planes `away` beyond it. SURFACE, one plane, one channel: the depth of the surface in plane numbers.
const away: f32 = -30.0;      // planes; minus is towards the back in a capture that starts at the back
const from_level: u32 = 3u;   // detail of 2 to 8 merge px and finer stays; 16 px and coarser glows
fn bell(h: Here, s: f32, t: f32) -> f32 { let d = (f32(h.plane) - s) / t; return exp(-0.5 * d * d); }
fn vote(h: Here, w: f32, detail: f32) -> f32 {
    if (h.level >= from_level) { return 0.0; }
    return w * bell(h, field(SURFACE, 0u, 0u, h.x, h.y), 8.0);
}
fn share(h: Here) -> f32 {
    let s = field(SURFACE, 0u, 0u, h.x, h.y);
    let at = select(s, clamp(s + away, 2.0, f32(h.planes) - 3.0), h.level >= from_level);
    return bell(h, at, 3.0) * f32(h.planes) / (3.0 * 2.5066);
}
