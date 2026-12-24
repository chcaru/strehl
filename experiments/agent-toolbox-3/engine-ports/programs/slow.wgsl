// A slow program: 441 looks at the plane's own surroundings for every colour of every pixel. The picture it
// makes is the plane's light over the mean of its neighbourhood: a local contrast taken plane by plane.
fn light(h: Here, rgb: vec3<f32>) -> vec3<f32> {
    var sum = 0.0;
    for (var y = -10; y <= 10; y = y + 1) { for (var x = -10; x <= 10; x = x + 1) { sum = sum + green_at(h, 2 * x, 2 * y); } }
    let mean = max(sum / 441.0, 0.0);
    return rgb * 700.0 / (mean + 200.0);
}
