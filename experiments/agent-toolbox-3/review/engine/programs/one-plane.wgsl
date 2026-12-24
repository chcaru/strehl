// Only plane 60 votes and only plane 60 has a share: the picture must be plane 60 of the tap.
fn vote(h: Here, w: f32, detail: f32) -> f32 { return select(0.0, w, h.plane == 60u); }
fn share(h: Here) -> f32 { return select(0.0, 1.0, h.plane == 60u); }
