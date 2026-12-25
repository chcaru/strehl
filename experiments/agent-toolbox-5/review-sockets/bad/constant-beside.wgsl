// The engine's constant once more, beside a function that is replaced.
const K0: f32 = 0.05;

fn kern(t: u32) -> f32 {
    switch t {
        case 0u, 4u: { return K0; }
        case 1u, 3u: { return K1; }
        default: { return 0.4; }
    }
}
