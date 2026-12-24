// even.wgsl and held.wgsl together.
fn light(h: Here, rgb: vec3<f32>) -> vec3<f32> {
    var sum = 0.0;
    for (var y = -10; y <= 10; y = y + 1) { for (var x = -10; x <= 10; x = x + 1) { sum = sum + green_at(h, 2 * x, 2 * y); } }
    return rgb * 700.0 / (max(sum / 441.0, 0.0) + 200.0);
}
fn off(h: Here) -> f32 { return f32(h.plane) - field(SURFACE, 0u, 0u, h.x, h.y); }
fn vote(h: Here, w: f32, detail: f32) -> f32 { return w * (1.0 - smoothstep(7.0, 9.0, abs(off(h)))); }
fn share(h: Here) -> f32 { let d = off(h) / 3.0; return exp(-0.5 * d * d); }
