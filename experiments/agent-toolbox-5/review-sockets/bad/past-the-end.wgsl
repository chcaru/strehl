// Reads and writes far past the end of the fold's own array.
@compute @workgroup_size(256)
fn clamp_hull(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    work[i + 0xf0000000u] = work[i + 0xe0000000u];
}
