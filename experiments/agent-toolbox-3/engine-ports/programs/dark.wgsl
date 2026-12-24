// "Believe the plane that is not blinded." A plane whose own light here is a wide disc of glare gives way to one that
// is dark here. No depth map: `lit` is the plane's own light, blurred to the level's size.
fn dark(h: Here) -> f32 { return pow(max(lit(h), 20.0) / 100.0, -2.0); }
fn vote(h: Here, w: f32, detail: f32) -> f32 { return pow(w, 0.4) * dark(h); }
fn share(h: Here) -> f32 { return dark(h); }
