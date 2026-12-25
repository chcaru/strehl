// A helper with the name of a function of the language itself, beside a real change.
fn max(a: f32, b: f32) -> f32 {
    return a + b;
}

fn kern(t: u32) -> f32 {
    switch t {
        case 0u, 4u: { return 0.05; }
        case 1u, 3u: { return 0.25; }
        default: { return 0.4; }
    }
}
