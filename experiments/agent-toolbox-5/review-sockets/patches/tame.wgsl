// R2. Glints with less pull. Two functions and two things of its own: a plane's
// detail enters the chosen sum bent towards a limit, so one blown sparkle in one
// plane cannot own the place, and the choice between planes is a little sharper.
const TAME_LIMIT: f32 = 1500.0;

fn tamed(l: f32) -> f32 {
    return div(l, 1.0 + abs(l) / TAME_LIMIT);
}

@compute @workgroup_size(256)
fn accum(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    if (i >= p.a.z) { return; }
    if (p.e.y != 0u && i * 16u < p.e.y * p.e.z) {
        support_word(i, p.a.x, p.e.w, p.a.z / p.e.w, p.e.x, p.e.y, p.e.z);
    }
    let w = work[p.a.x + i];
    if ((p.a.w & 0x100u) != 0u) {
        acc_st(p.a.y + i, acc_ld(p.a.y + i) + w);
    }
    for (var c = 0u; c < (p.a.w & 0xffu); c = c + 1u) {
        let l = work[p.b[c] + i];
        acc_st(p.c[c] + i, acc_ld(p.c[c] + i) + w * div(tamed(l), 65536.0));
        acc_st(p.d[c] + i, acc_ld(p.d[c] + i) + l);
    }
}

fn select_weight(excess: f32, floor_: f32, pw: f32) -> f32 {
    if (excess <= 0.0) { return 0.0; }
    let r = div(div(excess, max(floor_, 1.0)), 64.0);
    let sharper = 1.25 * pw;
    let ls = ln_screen(r);
    var l: f32;
    if (ls.ok) { l = ls.v; } else { l = pln(r); }
    let z = clamp80(sharper * l);
    let es = exp_screen(z);
    if (es.ok) { return es.v; }
    return pexp(z);
}
