// A drawing: no plane's light is used at all. The table of words calls a fold "chosen".
fn light(h: Here, rgb: vec3<f32>) -> vec3<f32> {
    let r = distance(h.px, vec2<f32>(6168.0, 2768.0));
    return vec3<f32>(300.0, 2000.0, 1200.0) * (1.0 - smoothstep(300.0, 320.0, r));
}
