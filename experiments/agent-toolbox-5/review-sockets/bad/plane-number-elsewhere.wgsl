// Asks for the plane's number (`p.d.x`) in a kernel that is not given it.
@compute @workgroup_size(256)
fn smooth_v(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    let w = p.a.y; let h = p.a.z;
    if (i >= w * h) { return; }
    let x = i % w; let y = i / w;
    var o = 0.0;
    for (var t = 0u; t < 5u; t = t + 1u) {
        o = o + kern(t) * work[p.a.x + clampi(i32(y) + i32(t) - 2, h) * w + x];
    }
    if (p.d.x > 60u) { o = 0.0; }
    work[p.a.w + i] = o;
}
