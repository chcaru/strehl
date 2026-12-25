// Placing the planes with a straight line between samples: a kernel no kept window runs.
fn cr_weights(f: f32) -> vec4<f32> {
    return vec4(0.0, 1.0 - f, f, 0.0);
}
