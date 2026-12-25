// A kernel with another group size: the engine still counts in 256.
@compute @workgroup_size(64)
fn clamp_hull(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = id.x + id.y * nwg.x * 64u;
    if (i >= p.a.w) { return; }
    var v = work[p.a.x + i];
    let lo = acc_ld(p.a.y + i);
    let hi = acc_ld(p.a.z + i);
    if (v < lo) { v = lo; }
    if (v > hi) { v = hi; }
    work[p.a.x + i] = v;
}
