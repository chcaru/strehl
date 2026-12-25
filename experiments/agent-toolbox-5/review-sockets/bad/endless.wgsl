// NEVER FOLDED: only asked whether it is let through to the card.
@compute @workgroup_size(256)
fn clamp_hull(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    if (i >= p.a.w) { return; }
    loop {
        work[p.a.x + i] = work[p.a.x + i] + 1.0;
        if (work[p.a.x + i] < -1.0) { break; }
    }
}
