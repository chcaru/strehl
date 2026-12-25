// "An array of my own that lasts from plane to plane", as somebody would write it.
@group(0) @binding(13) var<storage, read_write> mine: array<f32>;

@compute @workgroup_size(256)
fn clamp_hull(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    if (i >= p.a.w) { return; }
    mine[i] = work[p.a.x + i];
}
