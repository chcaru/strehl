// "Depth as colour." Every plane gives its light in its own hue, from red at the deepest to violet at the
// nearest, so a point that belongs to one plane is pure and a blur is the mixture it is.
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
