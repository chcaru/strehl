// The same function left in twice, both of one length: an old try and a new one.
fn kern(t: u32) -> f32 {
    switch t {
        case 0u, 4u: { return 0.05; }
        case 1u, 3u: { return 0.25; }
        default: { return 0.40; }
    }
}

fn kern(t: u32) -> f32 {
    switch t {
        case 0u, 4u: { return 0.00; }
        case 1u, 3u: { return 0.25; }
        default: { return 0.50; }
    }
}
