// "Let me see into the black shell beside its own glare." Every plane is evened by its own surroundings (a mean of 441
// places, 41 merge px wide) before the planes are mixed, so a glint spreads its glare over none but its own plane.
fn light(h: Here, rgb: vec3<f32>) -> vec3<f32> {
    var sum = 0.0;
    for (var y = -10; y <= 10; y = y + 1) { for (var x = -10; x <= 10; x = x + 1) { sum = sum + green_at(h, 2 * x, 2 * y); } }
    let mean = max(sum / 441.0, 0.0);
    return rgb * 700.0 / (mean + 200.0);
}
