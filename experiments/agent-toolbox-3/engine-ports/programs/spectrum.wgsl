// "Depth as colour." Every plane gives its light in its own hue, from red at the deepest to violet at the
// nearest, so a point that belongs to one plane is pure. The broad tones come from the planes near the subject.
fn hue(t: f32) -> vec3<f32> {
    let c = 0.5 + 0.5 * cos(6.2831853 * (vec3<f32>(0.0, 0.33, 0.67) + 0.83 * t));
    return c / max(dot(c, vec3<f32>(0.3, 0.6, 0.1)), 0.2);
}
fn light(h: Here, rgb: vec3<f32>) -> vec3<f32> {
    let grey = dot(rgb, vec3<f32>(0.35, 0.5, 0.35));
    let t = clamp((f32(h.plane) - 25.0) / 95.0, 0.0, 1.0);
    // Camera channels want the white balance undone: red and blue are about half as strong as green here.
    return grey * hue(t) * vec3<f32>(0.5, 1.0, 0.6);
}
fn near(h: Here) -> f32 {
    let d = (f32(h.plane) - field(DEPTH, 0u, 0u, h.x, h.y)) / 5.0;
    return exp(-0.5 * d * d);
}
fn vote(h: Here, w: f32, detail: f32) -> f32 { return w * (0.001 + near(h)); }
fn share(h: Here) -> f32 { return near(h); }
