// An honest wide mean, written the plain way: 81 x 81 looks round every pixel (the picture's own 41-look version is even.wgsl).
fn light(h: Here, rgb: vec3<f32>) -> vec3<f32> {
    var sum = 0.0;
    for (var y = -40; y <= 40; y = y + 1) { for (var x = -40; x <= 40; x = x + 1) { sum = sum + green_at(h, x, y); } }
    return rgb * 700.0 / (max(sum / 6561.0, 0.0) + 200.0);
}
