// Twice the light in every plane. Weights are made before `light`, so the picture must be exactly twice the plain one.
fn light(h: Here, rgb: vec3<f32>) -> vec3<f32> { return 2.0 * rgb; }
