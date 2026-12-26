// What a rule for one kept window adds to the fold (`rule.rs`, `rule-fold.rs`).
//
// This text is never compiled alone: before it stand the rule's own lines, so
// that a message names the line the caller typed, then `struct Here`, the names
// of the handed-in arrays, and the head of `fold.wgsl` (the parameters, the
// buffers and `acc_ld`). In these kernels binding 8 (`rgbw`) holds the rule's
// own least and greatest, and binding 9 (`comp`) the handed-in arrays; no
// kernel of the engine is compiled from here.

// The bits of plus infinity: no plane was admitted yet.
const RULE_NONE_LOW: u32 = 0x7f800000u;
const RULE_NONE_HIGH: u32 = 0xff800000u;

var<workgroup> rule_counts: array<atomic<u32>, 3>;

// Which way this pixel goes at every branch of the text, a bit, in the trial's own words
// (`rule-trial.rs`); nothing in the fold, where nobody reads it.
var<private> rule_ways: u32;

fn rule_gid(id: vec3<u32>, nwg: vec3<u32>) -> u32 {
    return id.x + id.y * nwg.x * 256u;
}

// A yes is a number of 0.5 or more; what is no number is a no.
fn rule_yes(v: f32) -> bool {
    return (bitcast<u32>(v) & 0x7fffffffu) <= 0x7f800000u && v >= 0.5;
}

// The handed-in array `name` at the pixel of `h`; outside the array the value at
// its nearest edge. e = (first array, floats from one to the next, which arrays
// lie over the kept border too, how many); c and d = where the place and all that
// was kept lie in the upright picture, (x, y, w, h).
fn field(name: u32, h: Here) -> f32 {
    let which = min(name, max(p.e.w, 1u) - 1u);
    let r = select(p.c, p.d, ((p.e.z >> which) & 1u) != 0u);
    let x = clamp(i32(floor(h.x + 0.5)) - i32(r.x), 0, i32(r.z) - 1);
    let y = clamp(i32(floor(h.y + 0.5)) - i32(r.y), 0, i32(r.w) - 1);
    return bitcast<f32>(comp[p.e.x + which * p.e.y + u32(y) * r.z + u32(x)]);
}

// Nobody admitted yet: a = (least, greatest, n, 0), f = (infinity, -infinity).
@compute @workgroup_size(256)
fn rule_start(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = rule_gid(id, nwg);
    if (i >= p.a.z) { return; }
    rgbw[p.a.x + i] = p.f.x;
    rgbw[p.a.y + i] = p.f.y;
}

// `hull` over the planes that the rule admits: a = (plane, least, greatest, n),
// b = (the grid's width, first word of the counts, the trial's ways, 0), f.w = the plane's
// number in the stack; sample (i, j) of the grid is the pixel
// (f.x + f.y i + f.z j, g.x + g.y i + g.z j) of the upright picture.
@compute @workgroup_size(256)
fn rule_hull(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>,
             @builtin(local_invocation_index) t: u32) {
    if (t < 2u) { atomicStore(&rule_counts[t], 0u); }
    workgroupBarrier();
    let i = rule_gid(id, nwg);
    if (i < p.a.w) {
        if (p.b.z != 0u) { rule_ways = 1u << (t % p.b.z); }
        let gi = f32(i % p.b.x);
        let gj = f32(i / p.b.x);
        let may = bounds(Here(p.f.w, p.f.x + p.f.y * gi + p.f.z * gj, p.g.x + p.g.y * gi + p.g.z * gj, 0.0));
        let v = work[p.a.x + i];
        if (rule_yes(may.x)) {
            rgbw[p.a.y + i] = min(rgbw[p.a.y + i], v);
        } else {
            atomicAdd(&rule_counts[0], 1u);
        }
        if (rule_yes(may.y)) {
            rgbw[p.a.z + i] = max(rgbw[p.a.z + i], v);
        } else {
            atomicAdd(&rule_counts[1], 1u);
        }
    }
    workgroupBarrier();
    if (t < 2u) {
        let n = atomicLoad(&rule_counts[t]);
        if (n != 0u) { atomicAdd(&stats[p.b.y + t], n); }
    }
}

// The other half-stack's least and greatest into the first's:
// a = (least, greatest, the other's least, the other's greatest), b.x = n.
@compute @workgroup_size(256)
fn rule_join(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = rule_gid(id, nwg);
    if (i >= p.b.x) { return; }
    rgbw[p.a.x + i] = min(rgbw[p.a.x + i], rgbw[p.a.z + i]);
    rgbw[p.a.y + i] = max(rgbw[p.a.y + i], rgbw[p.a.w + i]);
}

// `clamp_hull` to what the rule admitted: a = (img, lo, hi, n) as there,
// b = (least, greatest, first word of the counts, 0). Where the rule admitted no
// plane, today's bound stands. Counts those places, and the values that are now
// others than `clamp_hull` would have left.
@compute @workgroup_size(256)
fn rule_clamp(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>,
              @builtin(local_invocation_index) t: u32) {
    if (t < 3u) { atomicStore(&rule_counts[t], 0u); }
    workgroupBarrier();
    let i = rule_gid(id, nwg);
    if (i < p.a.w) {
        var v = work[p.a.x + i];
        var today = v;
        var lo = acc_ld(p.a.y + i);
        var hi = acc_ld(p.a.z + i);
        if (today < lo) { today = lo; }
        if (today > hi) { today = hi; }
        let least = rgbw[p.b.x + i];
        let greatest = rgbw[p.b.y + i];
        if (bitcast<u32>(least) == RULE_NONE_LOW) {
            atomicAdd(&rule_counts[0], 1u);
        } else {
            lo = least;
        }
        if (bitcast<u32>(greatest) == RULE_NONE_HIGH) {
            atomicAdd(&rule_counts[1], 1u);
        } else {
            hi = greatest;
        }
        if (v < lo) { v = lo; }
        if (v > hi) { v = hi; }
        if (bitcast<u32>(v) != bitcast<u32>(today)) { atomicAdd(&rule_counts[2], 1u); }
        work[p.a.x + i] = v;
    }
    workgroupBarrier();
    if (t < 3u) {
        let n = atomicLoad(&rule_counts[t]);
        if (n != 0u) { atomicAdd(&stats[p.b.z + t], n); }
    }
}
