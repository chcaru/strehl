// "Make a glint's disc no louder than the point it came from": every plane's lights pressed down before the fold.
// The way back, on the window's own output: y = x (1 + x / 2000)^-0.6, solved by squeeze_back in window.py.
fn light(h: Here, rgb: vec3<f32>) -> vec3<f32> {
    let g = max(max(rgb.x, max(rgb.y, rgb.z)), 0.0);
    return rgb * pow(1.0 + g / 2000.0, -0.6);
}
