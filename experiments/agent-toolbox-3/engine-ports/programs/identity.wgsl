// The control: nothing asked. The picture must be today's, byte for byte. (`share` needs the restoration's second
// accumulator off; identity-with-share.wgsl is the control for that.)
fn light(h: Here, rgb: vec3<f32>) -> vec3<f32> { return rgb; }
fn vote(h: Here, w: f32, detail: f32) -> f32 { return w; }
