// A field nobody handed over: the address is made up. It reads the first of the fold's own constants (kept inside the buffer).
fn light(h: Here, rgb: vec3<f32>) -> vec3<f32> {
    let at = h.q.y * p.a.y + h.q.x;
    let v = field(FieldAt(at % 4096u, 1u, 1u, 1u, 1u), 0u, 0u, 0.5, 0.5);
    return select(rgb, vec3<f32>(v), h.plane == 60u);
}
