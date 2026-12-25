// R1. The last clamp with some slack: a value may leave the range the planes
// span at this place by a 32nd of that range. A question for thin bright hairs:
// does the hard clamp cut the crest of a ridge that lies between two samples?
@compute @workgroup_size(256)
fn clamp_hull(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    if (i >= p.a.w) { return; }
    var v = work[p.a.x + i];
    let lo = acc_ld(p.a.y + i);
    let hi = acc_ld(p.a.z + i);
    let slack = 0.03125 * (hi - lo);
    if (v < lo - slack) { v = lo - slack; }
    if (v > hi + slack) { v = hi + slack; }
    work[p.a.x + i] = v;
}
