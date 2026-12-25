// The name is mistyped: the engine has `clamp_hull`.
@compute @workgroup_size(256)
fn clamp_hul(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    if (i >= p.a.w) { return; }
    work[p.a.x + i] = 0.0;
}
