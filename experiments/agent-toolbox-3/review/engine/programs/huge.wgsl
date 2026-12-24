// A finite number that is not a sane one: it passes the check for "no number".
fn light(h: Here, rgb: vec3<f32>) -> vec3<f32> { return select(rgb, vec3<f32>(3e38), h.x < 0.6); }
fn vote(h: Here, w: f32, detail: f32) -> f32 { return select(w, 3e38, h.y > 0.42); }
