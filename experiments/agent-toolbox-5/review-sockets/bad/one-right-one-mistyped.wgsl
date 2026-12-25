// Two functions meant to replace the engine's; the second name is mistyped.
fn kern(t: u32) -> f32 {
    switch t {
        case 0u, 4u: { return 0.05; }
        case 1u, 3u: { return 0.25; }
        default: { return 0.4; }
    }
}

fn select_wieght(excess: f32, floor_: f32, pw: f32) -> f32 {
    return 1.0;
}
