// "A lantern under the beetle." Light by the plane that caught it, not by a mask or a depth map: what lies
// deep in the stack is lit, what lies near the lens is not, at an antenna's edge as at a hair's.
fn light(h: Here, rgb: vec3<f32>) -> vec3<f32> {
    let deep = 1.0 - smoothstep(62.0, 88.0, f32(h.plane));
    return rgb * mix(1.0, 6.0, deep);
}
