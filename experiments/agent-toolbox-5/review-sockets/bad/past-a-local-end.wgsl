// Reads past the end of a small array of the function's own.
@compute @workgroup_size(256)
fn clamp_hull(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    if (i >= p.a.w) { return; }
    var few = array<f32, 4>(1.0, 2.0, 3.0, 4.0);
    work[p.a.x + i] = few[i];
}
