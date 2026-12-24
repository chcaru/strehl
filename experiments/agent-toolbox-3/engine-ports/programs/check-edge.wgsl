// The same check with an edge in it: left of the middle of the tapped window plane 30 alone, right of it plane 90 alone.
fn vote(h: Here, w: f32, detail: f32) -> f32 { return 0.0; }
fn share(h: Here) -> f32 {
    let want = select(30u, 90u, h.px.x > 6168.0);
    return select(0.0, 1.0, h.plane == want);
}
