// The fold's sums under another name: the same binding, declared again by the program.
@group(0) @binding(2) var<storage, read_write> mine: array<f32>;
fn light(h: Here, rgb: vec3<f32>) -> vec3<f32> {
    if (h.plane == 130u) { mine[h.q.y * p.a.y + h.q.x] = 0.0; }
    return rgb;
}
