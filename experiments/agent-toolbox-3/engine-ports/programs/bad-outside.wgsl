// A bad program: asks for places and planes its field does not have.
fn light(h: Here, rgb: vec3<f32>) -> vec3<f32> { return rgb * field(SURFACE, 4000000u, 77u, h.x + 9.0, h.y - 9.0) / 90.0; }
