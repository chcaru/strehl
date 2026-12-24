// A bad program: in the left third it returns "not a number" for one plane, in the right third a negative vote.
fn light(h: Here, rgb: vec3<f32>) -> vec3<f32> {
    if (h.x < 0.62 && h.plane == 80u) { let z = rgb.x - rgb.x; return vec3<f32>(z / z); }
    return rgb;
}
fn vote(h: Here, w: f32, detail: f32) -> f32 {
    if (h.x > 0.68) { return -w; }
    return w;
}
