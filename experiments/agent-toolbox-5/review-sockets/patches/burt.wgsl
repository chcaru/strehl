// R3. The pyramid's five-tap kernel with a = 0.4 (0.05, 0.25, 0.4), the one Burt
// and Adelson recommend as nearest to a Gaussian, for the engine's 1-4-6-4-1.
// One small helper; four kernels call it (both reductions, both smoothings).
fn kern(t: u32) -> f32 {
    switch t {
        case 0u, 4u: { return 0.05; }
        case 1u, 3u: { return 0.25; }
        default: { return 0.4; }
    }
}
