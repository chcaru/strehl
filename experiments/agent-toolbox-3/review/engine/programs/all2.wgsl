// The three at once: the picture must be exactly twice the plain one.
fn light(h: Here, rgb: vec3<f32>) -> vec3<f32> { return 2.0 * rgb; }
fn vote(h: Here, w: f32, detail: f32) -> f32 { return 2.0 * w; }
fn share(h: Here) -> f32 { return 2.0; }
