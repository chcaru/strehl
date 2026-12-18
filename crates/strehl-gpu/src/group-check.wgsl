// The four-shot group check on the device (round-2 plan stage Q13), operand
// for operand `strehl_core::pixel_shift`'s registration and green witness.
//
// Every f64 sum the CPU forms is formed here by one invocation, from zero, in
// the CPU's order: an integral's row prefix by one invocation per row and its
// column pass by one per column; the reference terms and the normal
// equations by one per row of positions (the rows are added on the host in
// row order, `normal_from_rows`); the witness's per-tile sums by one per
// tile and its pair-regression sums by one per half tile row. The host
// decorates every float result NoContraction (no fused multiply-add) and
// asks for denormals to be preserved. f64 division is the device's; the
// host's self-test and `STREHL_GROUP_CHECK_VERIFY` compare it bit for bit.

struct P {
    // Member k: stride, buffer height, active x, active y (buffer coordinates).
    geo: array<vec4<u32>, 4>,
    // Member k: first sample's index in `raw` (u16 units), bits of black,
    // bits of the clip threshold `CLIP_FRACTION * (white - black)`, bits of
    // the witness's inverse gain.
    lev: array<vec4<u32>, 4>,
    // Member k's integer offset (x, y), unused, unused.
    off: array<vec4<i32>, 4>,
    // Per site parity `(x & 1) | (y & 1) << 1`: witness members a and b, bits
    // of `ia * ia + ib * ib`, unused.
    par: array<vec4<u32>, 4>,
    // Integral window: x0, y0 (active coordinates), iw, ih.
    win: vec4<i32>,
    // Positions: roi x, roi y, count across, count down.
    roi: vec4<i32>,
    // step, the integral built or read (its first element in `ints`), the
    // member an integral is built from, the reference integral's first element.
    m: vec4<i32>,
    // Read offset o (x, y) of the normal equations; witness width, height.
    n: vec4<i32>,
    // Witness tile, tiles across, tiles down, control (0: none; 1: the normal
    // equations' positions summed backwards; 2: each half tile row's pair
    // sums backwards; 3: each witness tile column by column): a deliberate
    // order change the equality tests catch.
    t: vec4<u32>,
    // White balance (red, green, blue), unused.
    bal: vec4<f32>,
    // Noise model of a green photosite: gain DN per electron, (read DN)^2.
    v: vec4<f32>,
    // The registration's form (lane qf-gate, Q13): 0 the nine sums a row of
    // positions; 1 the gain-term form's thirteen (`pixel_shift::GAIN_ROW`),
    // with the reference's three more per row after its five. Unused,
    // unused, unused.
    q: vec4<u32>,
}

@group(0) @binding(0) var<uniform> p: P;
// The four members' u16 samples, two per word, low half first.
@group(0) @binding(1) var<storage, read> raw: array<u32>;
// Integral images, (iw + 1) x (ih + 1) each.
@group(0) @binding(2) var<storage, read_write> ints: array<f64>;
// Reference terms: [c, gx, gy] per position row by row, then per row of
// positions [gx gx, gx gy, gy gy, c, count], then in the gain-term form per
// row [gx c, gy c, c c].
@group(0) @binding(3) var<storage, read_write> terms: array<f64>;
// Results read back by the host.
@group(0) @binding(4) var<storage, read_write> out: array<f64>;

const BLOCK: i32 = 8;

// The u16 sample at raw index `i`.
fn sample(i: u32) -> u32 {
    let word = raw[i >> 1u];
    if ((i & 1u) == 1u) {
        return word >> 16u;
    }
    return word & 0xffffu;
}

// `MemberView::at`'s bounds: whether active (x, y) of member k is in its buffer.
fn inside(k: u32, x: i32, y: i32) -> bool {
    let g = p.geo[k];
    let bx = i32(g.z) + x;
    let by = i32(g.w) + y;
    return bx >= 0 && by >= 0 && bx < i32(g.x) && by < i32(g.y);
}

// `MemberView::at`'s black-subtracted value (call only where `inside`).
fn at(k: u32, x: i32, y: i32) -> f32 {
    let g = p.geo[k];
    let bx = u32(i32(g.z) + x);
    let by = u32(i32(g.w) + y);
    return f32(sample(p.lev[k].x + by * g.x + bx)) - bitcast<f32>(p.lev[k].y);
}

// `cfa_colour` with `rem_euclid`: 0 red, 1 green, 2 blue.
fn colour(x: i32, y: i32) -> u32 {
    let px = x & 1;
    let py = y & 1;
    if (px == 0 && py == 0) { return 0u; }
    if (px == 1 && py == 1) { return 2u; }
    return 1u;
}

// `Integral::new`'s row prefix sums: invocation `i` writes row `i` of the
// integral at `p.m.y` (row 0 and column 0 zero), from member `p.m.z`.
@compute @workgroup_size(32)
fn int_rows(@builtin(global_invocation_id) id: vec3<u32>) {
    let w = p.win.z;
    let h = p.win.w;
    let i = i32(id.x);
    if (i > h) { return; }
    let s = u32(w + 1);
    let base = u32(p.m.y) + u32(i) * s;
    ints[base] = f64(0.0);
    if (i == 0) {
        for (var x = 1u; x < s; x = x + 1u) {
            ints[base + x] = f64(0.0);
        }
        return;
    }
    let k = u32(p.m.z);
    let ay = p.win.y + i - 1;
    var acc = f64(0.0);
    for (var x = 0; x < w; x = x + 1) {
        let ax = p.win.x + x;
        var v = f64(0.0);
        if (inside(k, ax, ay)) {
            v = f64(at(k, ax, ay) * p.bal[colour(ax, ay)]);
        }
        acc = acc + v;
        ints[base + u32(x) + 1u] = acc;
    }
}

// `Integral::new`'s column pass: invocation `x` sweeps column x top to bottom.
@compute @workgroup_size(32)
fn int_cols(@builtin(global_invocation_id) id: vec3<u32>) {
    let s = u32(p.win.z + 1);
    let x = id.x;
    if (x >= s) { return; }
    let rows = u32(p.win.w + 1);
    let base = u32(p.m.y);
    for (var y = 1u; y < rows; y = y + 1u) {
        let here = base + y * s + x;
        ints[here] = ints[here] + ints[here - s];
    }
}

// `Integral::block` of the integral at `b0`.
fn block(b0: u32, x: i32, y: i32) -> f64 {
    let s = u32(p.win.z + 1);
    let xx = u32(x - p.win.x);
    let yy = u32(y - p.win.y);
    let b = u32(BLOCK);
    return ints[b0 + (yy + b) * s + xx + b] - ints[b0 + yy * s + xx + b] - ints[b0 + (yy + b) * s + xx]
        + ints[b0 + yy * s + xx];
}

// `Integral::luma`.
fn luma(b0: u32, x: i32, y: i32) -> f64 {
    return block(b0, x, y) + block(b0, x + 1, y) + block(b0, x, y + 1) + block(b0, x + 1, y + 1);
}

// `Terms::new`: invocation j, row j of positions, from the reference
// integral at `p.m.w`.
@compute @workgroup_size(32)
fn ref_terms(@builtin(global_invocation_id) id: vec3<u32>) {
    let j = id.x;
    let nx = u32(p.roi.z);
    let ny = u32(p.roi.w);
    if (j >= ny) { return; }
    let r = u32(p.m.w);
    let step = p.m.x;
    let y = p.roi.y + i32(j) * step;
    var s0 = f64(0.0);
    var s1 = f64(0.0);
    var s2 = f64(0.0);
    var s3 = f64(0.0);
    var s4 = f64(0.0);
    var s5 = f64(0.0);
    var s6 = f64(0.0);
    var s7 = f64(0.0);
    let gain = p.q.x == 1u;
    for (var i = 0u; i < nx; i = i + 1u) {
        let x = p.roi.x + i32(i) * step;
        let b00 = block(r, x, y);
        let b10 = block(r, x + 1, y);
        let b01 = block(r, x, y + 1);
        let b11 = block(r, x + 1, y + 1);
        let bl0 = block(r, x - 1, y);
        let bl1 = block(r, x - 1, y + 1);
        let br0 = block(r, x + 2, y);
        let br1 = block(r, x + 2, y + 1);
        let bu0 = block(r, x, y - 1);
        let bu1 = block(r, x + 1, y - 1);
        let bd0 = block(r, x, y + 2);
        let bd1 = block(r, x + 1, y + 2);
        let c = b00 + b10 + b01 + b11;
        let right = b10 + br0 + b11 + br1;
        let left = bl0 + b00 + bl1 + b01;
        let down = b01 + b11 + bd0 + bd1;
        let up = bu0 + bu1 + b00 + b10;
        let gx = f64(0.5) * (right - left);
        let gy = f64(0.5) * (down - up);
        s0 = s0 + gx * gx;
        s1 = s1 + gx * gy;
        s2 = s2 + gy * gy;
        s3 = s3 + c;
        s4 = s4 + f64(1.0);
        if (gain) {
            s5 = s5 + gx * c;
            s6 = s6 + gy * c;
            s7 = s7 + c * c;
        }
        let o = 3u * (j * nx + i);
        terms[o] = c;
        terms[o + 1u] = gx;
        terms[o + 2u] = gy;
    }
    let o = 3u * nx * ny + 5u * j;
    terms[o] = s0;
    terms[o + 1u] = s1;
    terms[o + 2u] = s2;
    terms[o + 3u] = s3;
    terms[o + 4u] = s4;
    if (gain) {
        let q = 3u * nx * ny + 5u * ny + 3u * j;
        terms[q] = s5;
        terms[q + 1u] = s6;
        terms[q + 2u] = s7;
    }
}

// `Terms::normal`: invocation j writes row j's nine sums
// `[gx gx, gx gy, gy gy, gx e, gy e, kk, c, e e, count]`, from the member
// integral at `p.m.y` read at offset `p.n.xy`; in the gain-term form
// (`p.q.x == 1`) `Terms::normal_gain`'s thirteen.
@compute @workgroup_size(32)
fn normal(@builtin(global_invocation_id) id: vec3<u32>) {
    let j = id.x;
    let nx = u32(p.roi.z);
    let ny = u32(p.roi.w);
    if (j >= ny) { return; }
    if (p.q.x == 1u) {
        normal_gain(j, nx, ny);
        return;
    }
    let k = u32(p.m.y);
    let step = p.m.x;
    let y = p.roi.y + i32(j) * step;
    var a3 = f64(0.0);
    var a4 = f64(0.0);
    var a5 = f64(0.0);
    var a7 = f64(0.0);
    for (var q = 0u; q < nx; q = q + 1u) {
        var i = q;
        if (p.t.w == 1u) { i = nx - 1u - q; }
        let x = p.roi.x + i32(i) * step;
        let o = 3u * (j * nx + i);
        let c = terms[o];
        let gx = terms[o + 1u];
        let gy = terms[o + 2u];
        let kk = luma(k, x + p.n.x, y + p.n.y);
        let e = kk - c;
        a3 = a3 + gx * e;
        a4 = a4 + gy * e;
        a5 = a5 + kk;
        a7 = a7 + e * e;
    }
    let s = 3u * nx * ny + 5u * j;
    let r = 9u * j;
    out[r] = terms[s];
    out[r + 1u] = terms[s + 1u];
    out[r + 2u] = terms[s + 2u];
    out[r + 3u] = a3;
    out[r + 4u] = a4;
    out[r + 5u] = a5;
    out[r + 6u] = terms[s + 3u];
    out[r + 7u] = a7;
    out[r + 8u] = terms[s + 4u];
}

// `Terms::normal_gain`: row j's thirteen sums `[gx gx, gx gy, gy gy, gx kk,
// gy kk, kk, c, kk kk, count, gx c, gy c, c c, kk c]`; the host finishes
// them (`pixel_shift::gain_normal`), so no division runs here.
fn normal_gain(j: u32, nx: u32, ny: u32) {
    let k = u32(p.m.y);
    let step = p.m.x;
    let y = p.roi.y + i32(j) * step;
    var m3 = f64(0.0);
    var m4 = f64(0.0);
    var a5 = f64(0.0);
    var m7 = f64(0.0);
    var m12 = f64(0.0);
    for (var q = 0u; q < nx; q = q + 1u) {
        var i = q;
        if (p.t.w == 1u) { i = nx - 1u - q; }
        let x = p.roi.x + i32(i) * step;
        let o = 3u * (j * nx + i);
        let c = terms[o];
        let gx = terms[o + 1u];
        let gy = terms[o + 2u];
        let kk = luma(k, x + p.n.x, y + p.n.y);
        m3 = m3 + gx * kk;
        m4 = m4 + gy * kk;
        a5 = a5 + kk;
        m7 = m7 + kk * kk;
        m12 = m12 + kk * c;
    }
    let s = 3u * nx * ny + 5u * j;
    let g = 3u * nx * ny + 5u * ny + 3u * j;
    let r = 13u * j;
    out[r] = terms[s];
    out[r + 1u] = terms[s + 1u];
    out[r + 2u] = terms[s + 2u];
    out[r + 3u] = m3;
    out[r + 4u] = m4;
    out[r + 5u] = a5;
    out[r + 6u] = terms[s + 3u];
    out[r + 7u] = m7;
    out[r + 8u] = terms[s + 4u];
    out[r + 9u] = terms[g];
    out[r + 10u] = terms[g + 1u];
    out[r + 11u] = terms[g + 2u];
    out[r + 12u] = m12;
}

// One witness site's terms (`witness_row_terms`'s, at the buffer's edges as
// `witness` reads them).
struct Site {
    // Whether the z^2 term and the regression terms exist.
    z_ok: bool,
    p_ok: bool,
    z: f64,
    t0: f64,
    t1: f64,
    t2: f64,
    t3: f64,
    t4: f64,
    dd: f64,
    var64: f64,
}

// `MemberView::unclipped` as (ok, value).
fn unclipped(k: u32, x: i32, y: i32, v: ptr<function, f32>) -> bool {
    if (!inside(k, x, y)) { return false; }
    let s = at(k, x, y);
    *v = s;
    return s < bitcast<f32>(p.lev[k].z);
}

fn site(x: i32, y: i32) -> Site {
    var r: Site;
    r.z_ok = false;
    r.p_ok = false;
    let par = p.par[u32((x & 1) | ((y & 1) << 1u))];
    let a = par.x;
    let b = par.y;
    let oa = p.off[a].xy;
    let ob = p.off[b].xy;
    var ga = 0.0;
    var gb = 0.0;
    if (!unclipped(a, x + oa.x, y + oa.y, &ga)) { return r; }
    if (!unclipped(b, x + ob.x, y + ob.y, &gb)) { return r; }
    let ia = bitcast<f32>(p.lev[a].w);
    let ib = bitcast<f32>(p.lev[b].w);
    ga = ga * ia;
    gb = gb * ib;
    let s = 0.5 * (ga + gb);
    let vs = p.v.x * max(s, 0.0) + p.v.y;
    let v = vs * bitcast<f32>(par.z);
    let d = f64(ga - gb);
    if (v > 0.0) {
        r.z = d * d / f64(v);
        r.z_ok = true;
    }
    var pp = 0.0;
    var qq = 0.0;
    var rr = 0.0;
    var uu = 0.0;
    if (unclipped(a, x + oa.x - 1, y + oa.y - 1, &pp)
        && unclipped(a, x + oa.x + 1, y + oa.y + 1, &qq)
        && unclipped(a, x + oa.x + 1, y + oa.y - 1, &rr)
        && unclipped(a, x + oa.x - 1, y + oa.y + 1, &uu)) {
        let d1 = f64((qq - pp) * ia);
        let d2 = f64((rr - uu) * ia);
        let gx = f64(0.25) * (d1 + d2);
        let gy = f64(0.25) * (d1 - d2);
        if (gx * gx + gy * gy > f64(25.0) * f64(vs)) {
            r.t0 = gx * gx;
            r.t1 = gx * gy;
            r.t2 = gy * gy;
            r.t3 = gx * d;
            r.t4 = gy * d;
            r.dd = d * d;
            r.var64 = f64(v);
            r.p_ok = true;
        }
    }
    return r;
}

// Per tile, in site order (rows down, columns across): the z^2 sum, its
// count, and the tile's regression sums per class `(x + y) & 1`. Writes 18
// values a tile: z2, count, then class 0's eight sums and class 1's.
@compute @workgroup_size(32)
fn wit_tiles(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let t = id.x + id.y * nwg.x * 32u;
    let tile = p.t.x;
    let tx = p.t.y;
    if (t >= tx * p.t.z) { return; }
    let w = u32(p.n.z);
    let h = u32(p.n.w);
    let x0 = (t % tx) * tile;
    let y0 = (t / tx) * tile;
    let x1 = min(x0 + tile, w);
    let y1 = min(y0 + tile, h);
    var z2 = f64(0.0);
    var n = f64(0.0);
    var l: array<f64, 16>;
    for (var i = 0u; i < 16u; i = i + 1u) { l[i] = f64(0.0); }
    let tw = x1 - x0;
    let n_sites = tw * (y1 - y0);
    for (var e = 0u; e < n_sites; e = e + 1u) {
        var x = x0 + e % tw;
        var y = y0 + e / tw;
        if (p.t.w == 3u) {
            // Control: column by column.
            x = x0 + e / (y1 - y0);
            y = y0 + e % (y1 - y0);
        }
        {
            let st = site(i32(x), i32(y));
            if (st.z_ok) {
                z2 = z2 + st.z;
                n = n + f64(1.0);
            }
            if (st.p_ok) {
                let c = 8u * ((x + y) & 1u);
                l[c] = l[c] + st.t0;
                l[c + 1u] = l[c + 1u] + st.t1;
                l[c + 2u] = l[c + 2u] + st.t2;
                l[c + 3u] = l[c + 3u] + st.t3;
                l[c + 4u] = l[c + 4u] + st.t4;
                l[c + 5u] = l[c + 5u] + st.dd;
                l[c + 6u] = l[c + 6u] + st.var64;
                l[c + 7u] = l[c + 7u] + f64(1.0);
            }
        }
    }
    let o = 18u * t;
    out[o] = z2;
    out[o + 1u] = n;
    for (var i = 0u; i < 16u; i = i + 1u) { out[o + 2u + i] = l[i]; }
}

// A block of sites' regression terms, five per site, and per site bit 0:
// it has terms, bit 1: its class `(x + y) & 1`, bit 2: `y >= h / 2`.
var<workgroup> pair_terms: array<f64, 1280>;
var<workgroup> pair_info: array<u32, 256>;

// Per tile row and half (`x >= w / 2`), in site order: the pair-regression
// sums of the half's two quadrants (`y >= h / 2`) per class. One workgroup
// a half tile row: its 256 invocations form a block of 256 consecutive sites'
// terms at a time, then ten of them, one per class and sum, add the block's
// terms to their two sums (top and bottom quadrant) in site order. Every
// sum still takes its sites one by one, in the CPU's order. Writes 20 values
// after the tiles' 18 each: quadrant row (top, bottom), class, five sums.
@compute @workgroup_size(256)
fn wit_pairs(
    @builtin(workgroup_id) wg: vec3<u32>,
    @builtin(num_workgroups) nwg: vec3<u32>,
    @builtin(local_invocation_index) li: u32,
) {
    let i = wg.x + wg.y * nwg.x;
    let tile = p.t.x;
    if (i >= 2u * p.t.z) { return; }
    let w = u32(p.n.z);
    let h = u32(p.n.w);
    let ty = i / 2u;
    let half = i % 2u;
    let xa = select(0u, w / 2u, half == 1u);
    let xb = select(w / 2u, w, half == 1u);
    let hw = xb - xa;
    let y0 = ty * tile;
    let y1 = min(y0 + tile, h);
    let total = hw * (y1 - y0);
    let blocks = (total + 255u) / 256u;
    let cls = li / 5u;
    let k = li % 5u;
    var top = f64(0.0);
    var bottom = f64(0.0);
    for (var bb = 0u; bb < blocks; bb = bb + 1u) {
        var b = bb;
        if (p.t.w == 2u) { b = blocks - 1u - bb; }
        let e = b * 256u + li;
        var info = 0u;
        if (e < total && hw > 0u) {
            let y = y0 + e / hw;
            let x = xa + e % hw;
            let st = site(i32(x), i32(y));
            if (st.p_ok) {
                pair_terms[li] = st.t0;
                pair_terms[256u + li] = st.t1;
                pair_terms[512u + li] = st.t2;
                pair_terms[768u + li] = st.t3;
                pair_terms[1024u + li] = st.t4;
                info = 1u | (((x + y) & 1u) << 1u) | select(0u, 4u, y >= h / 2u);
            }
        }
        pair_info[li] = info;
        workgroupBarrier();
        if (li < 10u) {
            for (var q = 0u; q < 256u; q = q + 1u) {
                var j = q;
                if (p.t.w == 2u) { j = 255u - q; }
                let f = pair_info[j];
                if ((f & 1u) == 1u && ((f >> 1u) & 1u) == cls) {
                    let v = pair_terms[k * 256u + j];
                    if ((f & 4u) == 4u) {
                        bottom = bottom + v;
                    } else {
                        top = top + v;
                    }
                }
            }
        }
        workgroupBarrier();
    }
    if (li < 10u) {
        let o = 18u * p.t.y * p.t.z + 20u * i;
        out[o + 5u * cls + k] = top;
        out[o + 10u + 5u * cls + k] = bottom;
    }
}
