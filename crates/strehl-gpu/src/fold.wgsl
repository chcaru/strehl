// The default pyramid fold, one frame at a time, bit-identical to
// strehl_core::pyramid::BandMerge::add_frame_with_gain on its default route.
//
// Every expression mirrors its CPU counterpart operand for operand; the host
// decorates every float arithmetic result NoContraction, so no multiply-add is
// fused. f32 division goes through f64 (exact on the measured device; native
// f32 division was not). ln/exp are crate::portable_math, with their f64
// constants supplied in `consts`, not written as literals.

struct P {
    a: vec4<u32>,
    b: vec4<u32>,
    c: vec4<u32>,
    d: vec4<u32>,
    e: vec4<u32>,
    f: vec4<f32>,
    g: vec4<f32>,
}

@group(0) @binding(0) var<uniform> p: P;
@group(0) @binding(1) var<storage, read_write> work: array<f32>;
@group(0) @binding(2) var<storage, read_write> acc: array<f32>;
@group(0) @binding(3) var<storage, read> consts: array<f64>;
// Raw u16 CFA frames, two samples per word, low half first. Slot 1 (the
// probe) is written on the device by `noise`.
@group(0) @binding(4) var<storage, read_write> raw: array<u32>;
// Per-site pulls, 8 f64 each: a.re, a.im, b.re, b.im, ox, oy, cx, cy.
@group(0) @binding(5) var<storage, read> xf: array<f64>;
// f64 partial sums.
@group(0) @binding(6) var<storage, read_write> red: array<f64>;
// The accumulators' second bank: wgpu caps a storage binding below 2 GiB,
// and twelve planes' totals at 61 MP need 3.8 GB. An accumulator offset
// with ACC_BANK set addresses acc_hi (each region lies in one bank).
@group(0) @binding(7) var<storage, read_write> acc_hi: array<f32>;
const ACC_BANK: u32 = 0x40000000u;
// Full-resolution planar channels (`mhc`, `assemble`), read by `gather`:
// their own binding, so the work arena stays below the binding cap with
// twelve planes' pyramids.
@group(0) @binding(8) var<storage, read_write> rgbw: array<f32>;
// Highlight companions (plan X4): raw u16 frames like `raw`, one slot of up
// to four members per frame slot. `sensel` reads here for a sample index
// with COMP_BIT set.
@group(0) @binding(9) var<storage, read> comp: array<u32>;
// Highlight fusion counts, eight words per frame tag (`hl_blend`).
@group(0) @binding(10) var<storage, read_write> stats: array<atomic<u32>>;
const COMP_BIT: u32 = 0x80000000u;

fn acc_ld(o: u32) -> f32 {
    if (o >= ACC_BANK) { return acc_hi[o - ACC_BANK]; }
    return acc[o];
}

fn acc_st(o: u32, v: f32) {
    if (o >= ACC_BANK) { acc_hi[o - ACC_BANK] = v; } else { acc[o] = v; }
}

// consts layout: [0..12) LN_SERIES, [12..27) EXP_SERIES, 27 LN2, 28 INV_LN2, 29 SQRT2,
// [30..45) LN64_SERIES, [45..56) SIN_SERIES, [56..67) COS_SERIES, 67 PIO2_HI,
// 68 PIO2_LO, 69 PIO2_HI + PIO2_LO, 70 TAU, 71 LN_UNIFORM_FLOOR, 72 2^-24,
// [73..) the f32 screen's constants, each an f32 widened exactly (C_F32 + F_*).
const C_LN: u32 = 0u;
const C_EXP: u32 = 12u;
const C_LN2: u32 = 27u;
const C_INV_LN2: u32 = 28u;
const C_SQRT2: u32 = 29u;
const C_LN64: u32 = 30u;
const C_SIN: u32 = 45u;
const C_COS: u32 = 56u;
const C_PIO2_HI: u32 = 67u;
const C_PIO2_LO: u32 = 68u;
const C_PIO2: u32 = 69u;
const C_TAU: u32 = 70u;
const C_LN_FLOOR: u32 = 71u;
const C_INV_2_24: u32 = 72u;
const C_F32: u32 = 73u;
const F_SQRT2: u32 = 0u;
const F_LN2: u32 = 1u;
const F_LN_FLOOR: u32 = 2u;
const F_T3: u32 = 3u;
const F_T5: u32 = 4u;
const F_T7: u32 = 5u;
const F_T9: u32 = 6u;
const F_T11: u32 = 7u;
const F_XSCALE: u32 = 8u;
const F_S3: u32 = 9u;
const F_S5: u32 = 10u;
const F_S7: u32 = 11u;
const F_S9: u32 = 12u;
const F_C2: u32 = 13u;
const F_C4: u32 = 14u;
const F_C6: u32 = 15u;
const F_C8: u32 = 16u;
const F_C10: u32 = 17u;

const K0: f32 = 0.0625;
const K1: f32 = 0.25;
const K2: f32 = 0.375;

fn kern(t: u32) -> f32 {
    switch t {
        case 0u, 4u: { return K0; }
        case 1u, 3u: { return K1; }
        default: { return K2; }
    }
}


fn clampi(i: i32, n: u32) -> u32 {
    return u32(clamp(i, 0, i32(n) - 1));
}

fn div(a: f32, b: f32) -> f32 {
    return f32(f64(a) / f64(b));
}

fn inf_pos() -> f32 { return bitcast<f32>(0x7f800000u); }
fn inf_neg() -> f32 { return bitcast<f32>(0xff800000u); }

fn pow2(k: i32) -> f64 {
    return f64(bitcast<f32>(u32(k + 127) << 23u));
}

// crate::portable_math::ln for x >= 0 (the fold never passes NaN or < 0).
fn pln(x: f32) -> f32 {
    if (x == 0.0) { return inf_neg(); }
    if (x == inf_pos()) { return inf_pos(); }
    return f32(pln64(x));
}

// portable_math::ln's f64 value before its rounding to f32, for a finite x > 0.
fn pln64(x: f32) -> f64 {
    var bits = bitcast<u32>(x);
    var e = i32((bits >> 23u) & 0xffu);
    if (e == 0) {
        bits = bitcast<u32>(x * 16777216.0);
        e = i32((bits >> 23u) & 0xffu) - 24;
    }
    var m = f64(bitcast<f32>((bits & 0x007fffffu) | 0x3f800000u));
    e = e - 127;
    if (m > consts[C_SQRT2]) {
        m = m * f64(0.5);
        e = e + 1;
    }
    let s = (m - f64(1.0)) / (m + f64(1.0));
    let s2 = s * s;
    var q = consts[C_LN + 11u];
    for (var k = 11u; k > 0u; k = k - 1u) {
        q = q * s2 + consts[C_LN + k - 1u];
    }
    let lnm = f64(2.0) * s * q;
    return f64(e) * consts[C_LN2] + lnm;
}

// crate::portable_math::exp for a finite x.
fn pexp(x: f32) -> f32 {
    if (x > 89.0) { return inf_pos(); }
    if (x < -104.0) { return 0.0; }
    return f32(pexp64(x));
}

// portable_math::exp's f64 value before its rounding to f32, for x in [-104, 89].
fn pexp64(x: f32) -> f64 {
    let xd = f64(x);
    let k = floor(xd * consts[C_INV_LN2] + f64(0.5));
    let r = xd - k * consts[C_LN2];
    var q = consts[C_EXP + 14u];
    for (var n = 14u; n > 0u; n = n - 1u) {
        q = q * r + consts[C_EXP + n - 1u];
    }
    let ki = i32(k);
    let k1 = ki / 2;
    return q * pow2(k1) * pow2(ki - k1);
}

// ---------------------------------------------------------------------------
// f32 screens for the weight's ln and exp. f64 is slow on most GPUs (1/64 of
// f32 on this one), and these two f64 evaluations were about two thirds of
// the level kernel. Each screen computes the result as an unevaluated f32 sum
// hi + lo (double-float, error-free transformations only: no fma, so the
// module stays free of fused arithmetic) with error far below f32 rounding,
// and returns hi when hi + lo is farther than a bound from every f32 rounding
// boundary: then the f64 value rounds to hi too. Otherwise the caller uses the
// f64 function. Exactness is not argued from the bound alone: `screen_census`
// runs every input either can receive on this device against the f64 function
// (tests/screen-census.rs) and must find no accepted value that differs.
// ---------------------------------------------------------------------------

// Tables in `work` at offset 0 (`weight_screen_tables`): ln's 128 entries of
// (r, -ln r hi, lo), then exp's 64 entries of (2^(j/64) hi, lo).
const TAB_LN: u32 = 0u;
const TAB_EXP: u32 = 384u;
// Each screen's error bound on hi + lo: a relative part for the table, the
// reduction and the summation, and a part proportional to the polynomial tail,
// which is evaluated in plain f32 (2^-24 relative). The census checks that the
// measured error is at most half the bound at every input.
const BOUND_REL: f32 = 0x1p-36f;
const BOUND_TAIL: f32 = 0x1p-21f;

struct Screen { v: f32, ok: bool }

fn two_sum(a: f32, b: f32) -> vec2<f32> {
    let s = a + b;
    let bb = s - a;
    return vec2(s, (a - (s - bb)) + (b - bb));
}

// |a| >= |b|, or a == 0.
fn fast_two_sum(a: f32, b: f32) -> vec2<f32> {
    let s = a + b;
    return vec2(s, b - (s - a));
}

// Dekker's exact product, a * b = p + e, for |a|, |b| far from overflow.
fn split(a: f32) -> vec2<f32> {
    let c = 4097.0 * a;
    let h = c - (c - a);
    return vec2(h, a - h);
}

fn two_prod(a: f32, b: f32) -> vec2<f32> {
    let p = a * b;
    let sa = split(a);
    let sb = split(b);
    let e = ((sa.x * sb.x - p) + sa.x * sb.y + sa.y * sb.x) + sa.y * sb.y;
    return vec2(p, e);
}

// Whether every value within `bound` of hi + lo (hi = fl(hi + lo)) rounds to
// hi in f32.
fn rounds_to_hi(hi: f32, lo: f32, bound: f32) -> bool {
    let bits = bitcast<u32>(hi);
    let e = (bits >> 23u) & 0xffu;
    if (e <= 25u || e == 255u) { return false; }
    // Half an ulp of hi, or a quarter toward zero from a power of two.
    var half = bitcast<f32>((e - 24u) << 23u);
    if ((bits & 0x007fffffu) == 0u && lo != 0.0 && (bitcast<u32>(lo) >> 31u) != (bits >> 31u)) {
        half = half * 0.5;
    }
    return abs(lo) + bound < half;
}

// ln(x) as hi + lo, and the error bound, for a normal x > 0.
fn ln_df(x: f32) -> vec3<f32> {
    let bits = bitcast<u32>(x);
    let j = (bits >> 16u) & 0x7fu;
    let m = bitcast<f32>((bits & 0x007fffffu) | 0x3f800000u);
    // x = 2^e m, m in [1, 2); the upper half of the table is stored as
    // ln(m) - ln 2 with e + 1, so a value near 1 from below does not cancel.
    let e = f32(i32((bits >> 23u) & 0xffu) - 127 + select(0, 1, j >= 64u));
    let r = work[TAB_LN + 3u * j];
    // t = m r - 1, exactly: th + tl.
    let pr = two_prod(m, r);
    let th = pr.x - 1.0;
    let tl = pr.y;
    // ln(1 + t) - th = th^2 (-1/2 + th/3 - ...) + tl / (1 + th).
    let t2 = th * th;
    let tail = t2 * (-0.5 + th * (0.33333334 + th * (-0.25 + th * (0.2 + th * (-0.16666667 + th * 0.14285715)))))
        + tl * ((1.0 - th) + t2);
    // e ln2 + (-ln r) + th, then the small terms.
    let a = two_sum(e * bitcast<f32>(0x3f317200u), work[TAB_LN + 3u * j + 1u]);
    let b = two_sum(a.x, th);
    let low = (((a.y + b.y) + e * bitcast<f32>(0x35bfbe8eu)) + work[TAB_LN + 3u * j + 2u]) + tail;
    let y = fast_two_sum(b.x, low);
    return vec3(y, abs(y.x) * BOUND_REL + abs(tail) * BOUND_TAIL);
}

fn ln_screen(x: f32) -> Screen {
    let be = (bitcast<u32>(x) >> 23u) & 0xffu;
    if (be == 0u || be == 255u) { return Screen(0.0, false); }
    let y = ln_df(x);
    return Screen(y.x, rounds_to_hi(y.x, y.y, y.z));
}

// exp(x) / 2^k as hi + lo near [1, 2) with its error bound, and k, for x in
// [-80, 80].
struct ExpDf { y: vec3<f32>, k: i32 }

fn exp_df(x: f32) -> ExpDf {
    // n = round(x 64 / ln2); r = x - n ln2/64, ln2/64 = C1 + C2 + C3 with
    // C1 and C2 of 11 bits, so n C1 and n C2 are exact (|n| < 2^13).
    let nf = floor(x * bitcast<f32>(0x42b8aa3bu) + 0.5);
    let r1 = x - nf * bitcast<f32>(0x3c318000u);
    let s = two_sum(r1, -(nf * bitcast<f32>(0xb65e8000u)));
    let rr = fast_two_sum(s.x, s.y - nf * bitcast<f32>(0xae02e308u));
    let rh = rr.x;
    // e^r - 1 - rh = rh^2 (1/2 + rh/6 + ...) + rl (1 + rh).
    let r2 = rh * rh;
    let tail = r2 * (0.5 + rh * (0.16666667 + rh * (0.041666668 + rh * 0.008333334)))
        + rr.y * (1.0 + rh);
    let n = i32(nf);
    let j = u32(n & 63);
    let th = work[TAB_EXP + 2u * j];
    let tl = work[TAB_EXP + 2u * j + 1u];
    // T (1 + p), p = rh + tail: th + th rh + (th tail + tl (1 + rh)).
    let a = two_prod(th, rh);
    let b = two_sum(th, a.x);
    let low = ((b.y + a.y) + th * tail) + tl * (1.0 + rh);
    let y = fast_two_sum(b.x, low);
    return ExpDf(vec3(y, abs(y.x) * BOUND_REL + abs(th * tail) * BOUND_TAIL), n >> 6u);
}

fn exp_screen(x: f32) -> Screen {
    let d = exp_df(x);
    if (!rounds_to_hi(d.y.x, d.y.y, d.y.z)) { return Screen(0.0, false); }
    // Exact: the result is a normal f32 for x in [-80, 80].
    return Screen(d.y.x * bitcast<f32>(u32(d.k + 127) << 23u), true);
}

// Rust f32::clamp(WEIGHT_LN_MIN, WEIGHT_LN_MAX) = clamp(-60, 80) for a
// non-NaN value (pyramid.rs; the lower bound was -80 until survey E10).
fn clamp80(x: f32) -> f32 {
    if (x < -60.0) { return -60.0; }
    if (x > 80.0) { return 80.0; }
    return x;
}

// select_weight with r_floor == 0. ln and exp through their screens, falling
// back to the f64 functions where a screen cannot decide.
fn select_weight(excess: f32, floor_: f32, pw: f32, reference: f32) -> f32 {
    if (excess <= 0.0) { return 0.0; }
    let r = div(div(excess, max(floor_, 1.0)), reference);
    if (pw == 1.0) { return r; }
    if (pw == 2.0) { return r * r; }
    let ls = ln_screen(r);
    var l: f32;
    if (ls.ok) { l = ls.v; } else { l = pln(r); }
    let z = clamp80(pw * l);
    let es = exp_screen(z);
    if (es.ok) { return es.v; }
    return pexp(z);
}
fn gid(id: vec3<u32>, nwg: vec3<u32>) -> u32 {
    return id.x + id.y * nwg.x * 256u;
}

// a = (dst, n, value_bits, arena: 0 work / 1 acc)
@compute @workgroup_size(256)
fn fill(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    if (i >= p.a.y) { return; }
    let v = bitcast<f32>(p.a.z);
    if (p.a.w == 0u) { work[p.a.x + i] = v; } else { acc_st(p.a.x + i, v); }
}

// a = (g1, g2, dst, n): luma = 0.5 * (g1 + g2)
@compute @workgroup_size(256)
fn luma(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    if (i >= p.a.w) { return; }
    work[p.a.z + i] = 0.5 * (work[p.a.x + i] + work[p.a.y + i]);
}

// a = (plane, lo, hi, n)
@compute @workgroup_size(256)
fn hull(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    if (i >= p.a.w) { return; }
    let v = work[p.a.x + i];
    acc_st(p.a.y + i, min(acc_ld(p.a.y + i), v));
    acc_st(p.a.z + i, max(acc_ld(p.a.z + i), v));
}

// reduce, horizontal: a = (src, sw, sh, scratch), b.x = dw. Over dw x sh.
@compute @workgroup_size(256)
fn reduce_h(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    let dw = p.b.x; let sw = p.a.y;
    if (i >= dw * p.a.z) { return; }
    let x = i % dw; let y = i / dw;
    let c = i32(2u * x);
    var s = 0.0;
    for (var t = 0u; t < 5u; t = t + 1u) {
        s = s + kern(t) * work[p.a.x + y * sw + clampi(c + i32(t) - 2, sw)];
    }
    work[p.a.w + i] = s;
}

// reduce, vertical: a = (scratch, dw, sh, dst), b.x = dh. Over dw x dh.
@compute @workgroup_size(256)
fn reduce_v(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    let dw = p.a.y; let sh = p.a.z;
    if (i >= dw * p.b.x) { return; }
    let x = i % dw; let y = i / dw;
    let c = i32(2u * y);
    var o = 0.0;
    for (var t = 0u; t < 5u; t = t + 1u) {
        o = o + kern(t) * work[p.a.x + clampi(c + i32(t) - 2, sh) * dw + x];
    }
    work[p.a.w + i] = o;
}

fn expand_tap(src: u32, sw: u32, row: u32, x: u32) -> f32 {
    let c = x / 2u;
    let base = src + row * sw;
    if (x % 2u == 0u) {
        return 0.125 * work[base + clampi(i32(c) - 1, sw)]
            + 0.75 * work[base + c]
            + 0.125 * work[base + clampi(i32(c) + 1, sw)];
    }
    return 0.5 * (work[base + c] + work[base + clampi(i32(c) + 1, sw)]);
}

// expand, horizontal: a = (src, sw, sh, scratch), b.x = dw. Over dw x sh.
@compute @workgroup_size(256)
fn expand_h(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    let dw = p.b.x;
    if (i >= dw * p.a.z) { return; }
    let x = i % dw; let y = i / dw;
    work[p.a.w + i] = expand_tap(p.a.x, p.a.y, y, x);
}

// expand, vertical, fused with the Laplacian difference, in place:
// a = (scratch, dw, sh, dst), b.x = dh. dst -= e.
@compute @workgroup_size(256)
fn expand_sub_v(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    let dw = p.a.y; let sh = p.a.z;
    if (i >= dw * p.b.x) { return; }
    let x = i % dw; let y = i / dw;
    let c = y / 2u;
    let s = p.a.x;
    var e: f32;
    if (y % 2u == 0u) {
        e = 0.125 * work[s + clampi(i32(c) - 1, sh) * dw + x]
            + 0.75 * work[s + c * dw + x]
            + 0.125 * work[s + clampi(i32(c) + 1, sh) * dw + x];
    } else {
        e = 0.5 * (work[s + c * dw + x] + work[s + clampi(i32(c) + 1, sh) * dw + x]);
    }
    work[p.a.w + i] = work[p.a.w + i] - e;
}

// Band energy, horizontal, squaring on the fly: a = (lv, w, h, scratch).
@compute @workgroup_size(256)
fn smooth_h(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    let w = p.a.y;
    if (i >= w * p.a.z) { return; }
    let x = i % w; let y = i / w;
    var s = 0.0;
    for (var t = 0u; t < 5u; t = t + 1u) {
        let v = work[p.a.x + y * w + clampi(i32(x) + i32(t) - 2, w)];
        s = s + kern(t) * (v * v);
    }
    work[p.a.w + i] = s;
}

// Band energy, vertical: a = (scratch, w, h, sq).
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
    work[p.a.w + i] = o;
}

// One level's evidence, weight and ensemble sums (fused_pooled_level).
// a = (sq, vv, lv, ev), b = (ev_next, weight, n, flags: 1 first, 2 ensemble,
// 4 averaged, 8 a shorter exposure's extra noise at d.x, taken off g.z times),
// c = (zmax, zsum, lsum, esum), f = (beta, gate, p, ratio),
// g.x = levels, g.y = the noise unit's floor (noise_unit_min), g.w = the
// weights' reference.
@compute @workgroup_size(256)
fn level(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    if (i >= p.b.z) { return; }
    let flags = p.b.w;
    if ((flags & 4u) != 0u) {
        work[p.b.y + i] = 0.0;
        return;
    }
    let beta = p.f.x; let gate = p.f.y; let pw = p.f.z; let ratio = p.f.w;
    let v = work[p.a.y + i];
    let energy = work[p.a.x + i];
    var e = energy;
    if ((flags & 8u) != 0u) {
        e = max(energy - p.g.z * (beta * max(work[p.d.x + i], 0.0)), 0.0);
    }
    let u = max(beta * max(v, 0.0), p.g.y);
    var ev: f32;
    if ((flags & 1u) != 0u) {
        ev = div(e, u);
    } else {
        ev = ratio * work[p.b.x + i] + div(e, u);
    }
    work[p.a.w + i] = ev;
    let eff = div(u * ev, p.g.x);
    let fl = gate * beta * max(v, 0.0);
    let excess = max(eff - fl, 0.0);
    work[p.b.y + i] = select_weight(excess, fl, pw, p.g.w);
    if ((flags & 2u) != 0u) {
        let z = div(e, max(beta * max(v, 0.0), p.g.y));
        acc_st(p.c.x + i, max(acc_ld(p.c.x + i), z));
        acc_st(p.c.y + i, acc_ld(p.c.y + i) + z);
        acc_st(p.c.z + i, acc_ld(p.c.z + i) + work[p.a.z + i]);
        acc_st(p.c.w + i, acc_ld(p.c.w + i) + energy);
    }
}

// STREHL_PYRAMID_ONE_EXPOSURE (`one_exposure::OneExposure::part`): the long
// exposure's part of a frame's noise in place, and what a shorter one adds.
// a = (luma, variance, more, n), f = (dark, gain, over).
@compute @workgroup_size(256)
fn one_exposure(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    if (i >= p.a.w) { return; }
    let own = p.f.x + p.f.y * max(work[p.a.x + i], 0.0);
    let v = work[p.a.y + i];
    var more = 0.0;
    if (v > p.f.z * own) { more = v - own; }
    work[p.a.z + i] = more;
    if (more > 0.0) { work[p.a.y + i] = v - more; }
}

// The desktop's per-plane admission map of a level's weights: bit j of
// word i is `weight > 0` at lattice site 16 i + j, sampled at the nearest
// coefficient exactly as the CPU observer samples it (`ui-diagnostics.rs`:
// source = min((2 s + 1) n / (2 m), n - 1) on each axis). Sixteen bits a
// word, stored as an exact f32 integer, so no payload is a float bit
// pattern. Reads weights only; nothing here reaches an accumulator.
fn support_word(i: u32, weight: u32, w: u32, h: u32, dst: u32, lw: u32, lh: u32) {
    let n = lw * lh;
    var bits = 0u;
    for (var j = 0u; j < 16u; j = j + 1u) {
        let s = i * 16u + j;
        if (s >= n) { break; }
        let sx = min(((2u * (s % lw) + 1u) * w) / (2u * lw), w - 1u);
        let sy = min(((2u * (s / lw) + 1u) * h) / (2u * lh), h - 1u);
        if (work[weight + sy * w + sx] > 0.0) {
            bits = bits | (1u << j);
        }
    }
    work[dst + i] = f32(bits);
}

// accumulate_level, soft-power: a = (weight, den, n, planes | 0x100 adds den),
// b = plane level offsets (work), c = num offsets (acc), d = usum offsets (acc),
// e = the level's admission map (dst, lattice w, lattice h, level w), lattice
// w 0 for none. The weights are complete before this dispatch, so its first
// threads also sample the map: no dispatch or barrier of its own.
@compute @workgroup_size(256)
fn accum(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    if (i >= p.a.z) { return; }
    if (p.e.y != 0u && i * 16u < p.e.y * p.e.z) {
        support_word(i, p.a.x, p.e.w, p.a.z / p.e.w, p.e.x, p.e.y, p.e.z);
    }
    let w = work[p.a.x + i];
    // a.w: the planes in this dispatch (at most four), | 0x100 on the
    // dispatch that also adds the shared weight to den (the first of a
    // level's), so each element still receives one addition per frame.
    if ((p.a.w & 0x100u) != 0u) {
        acc_st(p.a.y + i, acc_ld(p.a.y + i) + w);
    }
    for (var c = 0u; c < (p.a.w & 0xffu); c = c + 1u) {
        let l = work[p.b[c] + i];
        acc_st(p.c[c] + i, acc_ld(p.c[c] + i) + w * div(l, 65536.0));
        acc_st(p.d[c] + i, acc_ld(p.d[c] + i) + l);
    }
}

// ---------------------------------------------------------------------------
// Frame preparation: the full-resolution gather, extraction, luma variance and
// the gate-floor probe's luma, each mirroring align_cmd / gatefloor / pyramid
// operand for operand.
// ---------------------------------------------------------------------------

// Raw sample at word-offset `base` + `i` samples.
fn sensel(base: u32, i: u32) -> u32 {
    let k = base + i;
    let j = k & ~COMP_BIT;
    var w: u32;
    if ((k & COMP_BIT) != 0u) { w = comp[j / 2u]; } else { w = raw[j / 2u]; }
    return (w >> (16u * (j & 1u))) & 65535u;
}

// demosaic::reflect
fn reflect(index: i32, n: i32) -> i32 {
    if (n <= 1) { return 0; }
    var i = index;
    loop {
        if (i < 0) { i = -i; } else if (i >= n) { i = 2 * (n - 1) - i; } else { break; }
    }
    return i;
}

// rggb_channel_index on local coordinates: 0 R, 1 G, 2 B.
fn channel(x: u32, y: u32) -> u32 {
    if ((y & 1u) == 0u && (x & 1u) == 0u) { return 0u; }
    if ((y & 1u) == 1u && (x & 1u) == 1u) { return 2u; }
    return 1u;
}

struct Mosaic { base: u32, stride: u32, fw: i32, fh: i32 }

// The black-subtracted, white-balanced mosaic sample at (x, y), mirrored.
fn mosaic(m: Mosaic, x: i32, y: i32) -> f32 {
    let sx = u32(reflect(x, m.fw));
    let sy = u32(reflect(y, m.fh));
    let gain = p.f[1u + channel(sx, sy)];
    return (f32(sensel(m.base, sy * m.stride + sx)) - p.f.x) * gain;
}

const FG = array<vec3<f32>, 9>(
    vec3(0., 0., 4.), vec3(-1., 0., 2.), vec3(1., 0., 2.), vec3(0., -1., 2.), vec3(0., 1., 2.),
    vec3(-2., 0., -1.), vec3(2., 0., -1.), vec3(0., -2., -1.), vec3(0., 2., -1.));
const FH = array<vec3<f32>, 11>(
    vec3(0., 0., 5.), vec3(-1., 0., 4.), vec3(1., 0., 4.), vec3(-2., 0., -1.), vec3(2., 0., -1.),
    vec3(-1., -1., -1.), vec3(1., -1., -1.), vec3(-1., 1., -1.), vec3(1., 1., -1.),
    vec3(0., -2., 0.5), vec3(0., 2., 0.5));
const FV = array<vec3<f32>, 11>(
    vec3(0., 0., 5.), vec3(0., -1., 4.), vec3(0., 1., 4.), vec3(0., -2., -1.), vec3(0., 2., -1.),
    vec3(-1., -1., -1.), vec3(1., -1., -1.), vec3(-1., 1., -1.), vec3(1., 1., -1.),
    vec3(-2., 0., 0.5), vec3(2., 0., 0.5));
const FX = array<vec3<f32>, 9>(
    vec3(0., 0., 6.), vec3(-1., -1., 2.), vec3(1., -1., 2.), vec3(-1., 1., 2.), vec3(1., 1., 2.),
    vec3(-2., 0., -1.5), vec3(2., 0., -1.5), vec3(0., -2., -1.5), vec3(0., 2., -1.5));

// The tables above written out: demosaic::conv's taps, in table order, as
// straight-line code. Indexing a constant table at run time inside a switch
// kept the loop from unrolling and the tables out of registers; the operations
// and their order are the table's, so the result is the same.

// The mosaic sample at (x, y) when the whole 5x5 neighbourhood is inside the
// frame (`mosaic` without reflection): the same expression.
fn mosaic_in(m: Mosaic, x: i32, y: i32) -> f32 {
    let sx = u32(x);
    let sy = u32(y);
    let gain = p.f[1u + channel(sx, sy)];
    return (f32(sensel(m.base, sy * m.stride + sx)) - p.f.x) * gain;
}

fn tap(m: Mosaic, x: i32, y: i32, inside: bool) -> f32 {
    if (inside) { return mosaic_in(m, x, y); }
    return mosaic(m, x, y);
}

// FG
fn conv_g(m: Mosaic, x: i32, y: i32, inside: bool) -> f32 {
    var acc = 0.0;
    acc = acc + 4. * tap(m, x, y, inside);
    acc = acc + 2. * tap(m, x - 1, y, inside);
    acc = acc + 2. * tap(m, x + 1, y, inside);
    acc = acc + 2. * tap(m, x, y - 1, inside);
    acc = acc + 2. * tap(m, x, y + 1, inside);
    acc = acc + -1. * tap(m, x - 2, y, inside);
    acc = acc + -1. * tap(m, x + 2, y, inside);
    acc = acc + -1. * tap(m, x, y - 2, inside);
    acc = acc + -1. * tap(m, x, y + 2, inside);
    return acc * 0.125;
}

// FH
fn conv_h(m: Mosaic, x: i32, y: i32, inside: bool) -> f32 {
    var acc = 0.0;
    acc = acc + 5. * tap(m, x, y, inside);
    acc = acc + 4. * tap(m, x - 1, y, inside);
    acc = acc + 4. * tap(m, x + 1, y, inside);
    acc = acc + -1. * tap(m, x - 2, y, inside);
    acc = acc + -1. * tap(m, x + 2, y, inside);
    acc = acc + -1. * tap(m, x - 1, y - 1, inside);
    acc = acc + -1. * tap(m, x + 1, y - 1, inside);
    acc = acc + -1. * tap(m, x - 1, y + 1, inside);
    acc = acc + -1. * tap(m, x + 1, y + 1, inside);
    acc = acc + 0.5 * tap(m, x, y - 2, inside);
    acc = acc + 0.5 * tap(m, x, y + 2, inside);
    return acc * 0.125;
}

// FV
fn conv_v(m: Mosaic, x: i32, y: i32, inside: bool) -> f32 {
    var acc = 0.0;
    acc = acc + 5. * tap(m, x, y, inside);
    acc = acc + 4. * tap(m, x, y - 1, inside);
    acc = acc + 4. * tap(m, x, y + 1, inside);
    acc = acc + -1. * tap(m, x, y - 2, inside);
    acc = acc + -1. * tap(m, x, y + 2, inside);
    acc = acc + -1. * tap(m, x - 1, y - 1, inside);
    acc = acc + -1. * tap(m, x + 1, y - 1, inside);
    acc = acc + -1. * tap(m, x - 1, y + 1, inside);
    acc = acc + -1. * tap(m, x + 1, y + 1, inside);
    acc = acc + 0.5 * tap(m, x - 2, y, inside);
    acc = acc + 0.5 * tap(m, x + 2, y, inside);
    return acc * 0.125;
}

// FX
fn conv_x(m: Mosaic, x: i32, y: i32, inside: bool) -> f32 {
    var acc = 0.0;
    acc = acc + 6. * tap(m, x, y, inside);
    acc = acc + 2. * tap(m, x - 1, y - 1, inside);
    acc = acc + 2. * tap(m, x + 1, y - 1, inside);
    acc = acc + 2. * tap(m, x - 1, y + 1, inside);
    acc = acc + 2. * tap(m, x + 1, y + 1, inside);
    acc = acc + -1.5 * tap(m, x - 2, y, inside);
    acc = acc + -1.5 * tap(m, x + 2, y, inside);
    acc = acc + -1.5 * tap(m, x, y - 2, inside);
    acc = acc + -1.5 * tap(m, x, y + 2, inside);
    return acc * 0.125;
}

// Malvar over the active region into planar channels at `a.x`, one 2x2 CFA
// quad per invocation (R G / G B), so a warp runs one path rather than every
// parity's; each sample's value is the same expression as before.
// a = (rgb, fw, fh, green_only), b = (raw_base, stride), f = (black, gR, gG, gB).
// Dispatched over (fw / 2) * (fh / 2) quads; fw and fh are even.
@compute @workgroup_size(256)
fn mhc(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let q = gid(id, nwg);
    let fw = p.a.y; let fh = p.a.z;
    let qw = fw / 2u;
    if (q >= qw * (fh / 2u)) { return; }
    let x = 2u * (q % qw); let y = 2u * (q / qw);
    let m = Mosaic(p.b.x, p.b.y, i32(fw), i32(fh));
    let xi = i32(x); let yi = i32(y);
    // Every tap of all four samples inside the frame: no reflection needed.
    let inside = x >= 2u && y >= 2u && x + 3u < fw && y + 3u < fh;
    let n = fw * fh;
    let o = p.a.x + y * fw + x;
    let r = tap(m, xi, yi, inside);
    let g1 = tap(m, xi + 1, yi, inside);
    let g2 = tap(m, xi, yi + 1, inside);
    let b = tap(m, xi + 1, yi + 1, inside);
    if (p.a.w != 0u) {
        rgbw[o] = conv_g(m, xi, yi, inside);
        rgbw[o + 1u] = g1;
        rgbw[o + fw] = g2;
        rgbw[o + fw + 1u] = conv_g(m, xi + 1, yi + 1, inside);
        return;
    }
    // (x, y): red known.
    rgbw[o] = r;
    rgbw[o + n] = conv_g(m, xi, yi, inside);
    rgbw[o + 2u * n] = conv_x(m, xi, yi, inside);
    // (x + 1, y): green on a red row.
    rgbw[o + 1u] = conv_h(m, xi + 1, yi, inside);
    rgbw[o + n + 1u] = g1;
    rgbw[o + 2u * n + 1u] = conv_v(m, xi + 1, yi, inside);
    // (x, y + 1): green on a blue row.
    rgbw[o + fw] = conv_v(m, xi, yi + 1, inside);
    rgbw[o + n + fw] = g2;
    rgbw[o + 2u * n + fw] = conv_h(m, xi, yi + 1, inside);
    // (x + 1, y + 1): blue known.
    rgbw[o + fw + 1u] = conv_x(m, xi + 1, yi + 1, inside);
    rgbw[o + n + fw + 1u] = conv_g(m, xi + 1, yi + 1, inside);
    rgbw[o + 2u * n + fw + 1u] = b;
}
fn cr_weights(f: f32) -> vec4<f32> {
    let f2 = f * f;
    let f3 = f2 * f;
    return vec4(-0.5 * f3 + f2 - 0.5 * f, 1.5 * f3 - 2.5 * f2 + 1.0,
                -1.5 * f3 + 2.0 * f2 + 0.5 * f, 0.5 * f3 - 0.5 * f2);
}

// f32::round (ties away) then clamp to [0, 65535], as `as u16` after it.
fn quantize(v: f32) -> u32 {
    let magnitude = bitcast<u32>(v) & 0x7fffffffu;
    if (magnitude > 0x7f800000u) { return 0u; }
    if (v <= 0.0) { return 0u; }
    if (v >= 65535.0) { return 65535u; }
    let whole = u32(v);
    return whole + select(0u, 1u, v - f32(whole) >= 0.5);
}

// One CFA site's checked Catmull-Rom pull, quantised as the writeback does and
// extracted as `extract_planes` does: (code - black).max(0).
// `src` is the channel plane, `s` the site's pull index in `xf`.
fn gather_value(src: u32, fw: u32, fh: u32, s: u32, px: u32, py: u32) -> f32 {
    let o = 8u * s;
    let ar = xf[o]; let ai = xf[o + 1u]; let br = xf[o + 2u]; let bi = xf[o + 3u];
    let ox = xf[o + 4u]; let oy = xf[o + 5u]; let cx = xf[o + 6u]; let cy = xf[o + 7u];
    // Similarity::apply_at: q = a * (p - c) + b, then + c.
    let pr = (f64(px) + ox) - cx;
    let pi = (f64(py) + oy) - cy;
    let qr = (ar * pr - ai * pi) + br;
    let qi = (ar * pi + ai * pr) + bi;
    let x = f64(2.0) * (qr + cx);
    let y = f64(2.0) * (qi + cy);
    let black = p.f.x;
    var code: u32;
    if (x >= f64(1.5) && y >= f64(1.5) && x <= f64(fw) - f64(2.5) && y <= f64(fh) - f64(2.5)) {
        let x0 = min(u32(x), fw - 3u);
        let y0 = min(u32(y), fh - 3u);
        let wx = cr_weights(f32(x - f64(x0)));
        let wy = cr_weights(f32(y - f64(y0)));
        let base = src + (y0 - 1u) * fw + x0 - 1u;
        var acc = 0.0;
        for (var dy = 0u; dy < 4u; dy = dy + 1u) {
            let row = base + dy * fw;
            var r = 0.0;
            r = r + rgbw[row] * wx[0];
            r = r + rgbw[row + 1u] * wx[1];
            r = r + rgbw[row + 2u] * wx[2];
            r = r + rgbw[row + 3u] * wx[3];
            acc = acc + r * wy[dy];
        }
        code = quantize(acc * p.f.y + black);
    } else {
        code = p.c.x;
    }
    return max(f32(code) - black, 0.0);
}

// Gather one site into a compact plane over the analysis rectangle.
// a = (channel plane, fw, fh, dst), b = (rect.x, rect.y, lw, lh), c = (black_dn, site),
// f = (black, inverse gain).
@compute @workgroup_size(256)
fn gather(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    let lw = p.b.z;
    if (i >= lw * p.b.w) { return; }
    let lx = i % lw; let ly = i / lw;
    work[p.a.w + i] = gather_value(p.a.x, p.a.y, p.a.z, p.c.y, p.b.x + lx, p.b.y + ly);
}

// An unwarped site, extracted directly: a = (raw_base, stride, dst, _),
// b = (rect.x, rect.y, lw, lh), c = (dx, dy), f.x = black.
@compute @workgroup_size(256)
fn extract(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    let lw = p.b.z;
    if (i >= lw * p.b.w) { return; }
    let lx = i % lw; let ly = i / lw;
    let sx = 2u * (p.b.x + lx) + p.c.x;
    let sy = 2u * (p.b.y + ly) + p.c.y;
    work[p.a.z + i] = max(f32(sensel(p.a.x, sy * p.a.y + sx)) - p.f.x, 0.0);
}

// luma_variance: sigma = sqrt(0.25 * (var_G1 + var_G2)) through f64, var = sigma^2.
// a = (luma, dst, n), f = (gain_G1, read_G1, gain_G2, read_G2).
@compute @workgroup_size(256)
fn variance(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    if (i >= p.a.z) { return; }
    let s = max(work[p.a.x + i], 0.0);
    let v1 = p.f.x * s + p.f.y * p.f.y;
    let v2 = p.f.z * s + p.f.w * p.f.w;
    let sigma = f32(sqrt(f64(0.25 * (v1 + v2))));
    work[p.a.y + i] = sigma * sigma;
}

var<workgroup> tree64: array<f64, 256>;

// Sum each thread's `s` across the workgroup into tree64[0]. Every invocation
// must call it (it holds barriers).
fn tree_sum(t: u32, s: f64) {
    tree64[t] = s;
    workgroupBarrier();
    for (var w = 128u; w > 0u; w = w >> 1u) {
        if (t < w) { tree64[t] = tree64[t] + tree64[t + w]; }
        workgroupBarrier();
    }
}

// Partial f64 sums of `n` values in chunks of `a.w`, one chunk per workgroup:
// a = (src, n, red_base, chunk). Exact for the probe luma (half-integers far
// below 2^52), so order is free: each thread sums a strided share of the chunk
// (coalesced loads), then the workgroup sums the shares as a tree.
@compute @workgroup_size(256)
fn sum64(@builtin(workgroup_id) wid: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>,
         @builtin(local_invocation_index) t: u32) {
    let c = wid.x + wid.y * nwg.x;
    let start = c * p.a.w;
    let end = min(start + p.a.w, p.a.y);
    var s = f64(0.0);
    for (var j = start + t; j < end; j = j + 256u) { s = s + f64(work[p.a.x + j]); }
    tree_sum(t, s);
    if (t == 0u && start < p.a.y) { red[p.a.z + c] = tree64[0]; }
}

// Sum the `a.y` exact partials at red[a.x] into red[a.z] (sum64's; their
// order is free): one workgroup's strided shares, then a tree.
@compute @workgroup_size(256)
fn sum64_finish(@builtin(local_invocation_index) t: u32) {
    var s = f64(0.0);
    for (var j = t; j < p.a.y; j = j + 256u) { s = s + red[p.a.x + j]; }
    tree_sum(t, s);
    if (t == 0u) { red[p.a.z] = tree64[0]; }
}
// The probe's zero-mean: v -= (sum / n) as f32. a = (luma, n, red_index).
@compute @workgroup_size(256)
fn demean(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    if (i >= p.a.y) { return; }
    let mean = f32(red[p.a.z] / f64(p.a.y));
    work[p.a.x + i] = work[p.a.x + i] - mean;
}

// ---------------------------------------------------------------------------
// The gate-floor probe's noise, generated in place of a host upload: a copy of
// the frame (slot 0) into slot 1 with the active complete quads replaced by
// gatefloor::fill_probe_noise's values. SplitMix64 is emulated in u32 pairs;
// Box-Muller is crate::portable_math::probe_gaussian_pair.
// ---------------------------------------------------------------------------

// A u64 as (low, high).
fn mul32(a: u32, b: u32) -> vec2<u32> {
    let a0 = a & 0xffffu; let a1 = a >> 16u;
    let b0 = b & 0xffffu; let b1 = b >> 16u;
    let p00 = a0 * b0; let p01 = a0 * b1; let p10 = a1 * b0; let p11 = a1 * b1;
    let mid = (p00 >> 16u) + (p01 & 0xffffu) + (p10 & 0xffffu);
    return vec2((p00 & 0xffffu) | (mid << 16u), p11 + (p01 >> 16u) + (p10 >> 16u) + (mid >> 16u));
}

fn mul64(a: vec2<u32>, b: vec2<u32>) -> vec2<u32> {
    let l = mul32(a.x, b.x);
    return vec2(l.x, l.y + a.x * b.y + a.y * b.x);
}

fn add64(a: vec2<u32>, b: vec2<u32>) -> vec2<u32> {
    let lo = a.x + b.x;
    return vec2(lo, a.y + b.y + select(0u, 1u, lo < a.x));
}

// z ^ (z >> n) for 0 < n < 32.
fn xorshr(z: vec2<u32>, n: u32) -> vec2<u32> {
    return vec2(z.x ^ ((z.x >> n) | (z.y << (32u - n))), z.y ^ (z.y >> n));
}

// The 24-bit draw after `n` SplitMix64 steps from `seed`.
fn splitmix24(seed: vec2<u32>, n: u32) -> u32 {
    var z = add64(seed, mul64(vec2(0x7F4A7C15u, 0x9E3779B9u), vec2(n, 0u)));
    z = mul64(xorshr(z, 30u), vec2(0x1CE4E5B9u, 0xBF58476Du));
    z = mul64(xorshr(z, 27u), vec2(0x133111EBu, 0x94D049BBu));
    return (z.y ^ (z.y >> 31u)) >> 8u;
}

// portable_math::ln_u24 for 1 <= k < 2^24.
fn ln_u24(k: u32) -> f64 {
    let bits = bitcast<u32>(f32(k));
    var e = i32((bits >> 23u) & 0xffu) - 127;
    var m = f64(bitcast<f32>((bits & 0x007fffffu) | 0x3f800000u));
    if (m > consts[C_SQRT2]) {
        m = m * f64(0.5);
        e = e + 1;
    }
    let s = (m - f64(1.0)) / (m + f64(1.0));
    let s2 = s * s;
    var q = consts[C_LN64 + 14u];
    for (var i = 14u; i > 0u; i = i - 1u) {
        q = q * s2 + consts[C_LN64 + i - 1u];
    }
    return f64(e - 24) * consts[C_LN2] + f64(2.0) * s * q;
}

// portable_math::probe_gaussian_pair: (r cos th, r sin th).
fn gaussian_pair(k1: u32, k2: u32) -> vec2<f64> {
    var ln_u1 = consts[C_LN_FLOOR];
    if (k1 != 0u) { ln_u1 = ln_u24(k1); }
    let r = sqrt(f64(-2.0) * ln_u1);
    let th = consts[C_TAU] * (f64(k2) * consts[C_INV_2_24]);
    // portable_math::sin_cos
    let q = floor(th / consts[C_PIO2] + f64(0.5));
    let t = th - q * consts[C_PIO2_HI] - q * consts[C_PIO2_LO];
    let t2 = t * t;
    var sn = consts[C_SIN + 10u];
    var cs = consts[C_COS + 10u];
    for (var i = 10u; i > 0u; i = i - 1u) {
        sn = sn * t2 + consts[C_SIN + i - 1u];
        cs = cs * t2 + consts[C_COS + i - 1u];
    }
    sn = t * sn;
    var s: f64; var c: f64;
    switch (u32(i32(q)) & 3u) {
        case 0u: { s = sn; c = cs; }
        case 1u: { s = cs; c = -sn; }
        case 2u: { s = -sn; c = -cs; }
        default: { s = -cs; c = sn; }
    }
    return vec2(r * c, r * s);
}

// f64::round (ties away), clamp to [0, 65535], as u16.
fn quantize64(v: f64) -> u32 {
    if (v < f64(0.5)) { return 0u; }
    if (v >= f64(65535.0)) { return 65535u; }
    let w = floor(v);
    return u32(w) + select(0u, 1u, v - w >= f64(0.5));
}

// portable_math's f32 screen, operand for operand.
fn cf(i: u32) -> f32 { return f32(consts[C_F32 + i]); }

fn recip32(d: f32) -> f32 {
    var y = bitcast<f32>(0x7EF311C3u - bitcast<u32>(d));
    for (var i = 0u; i < 3u; i = i + 1u) { y = y * (2.0 - d * y); }
    return y;
}

fn sqrt32(x: f32) -> f32 {
    var y = bitcast<f32>(0x5F3759DFu - (bitcast<u32>(x) >> 1u));
    for (var i = 0u; i < 3u; i = i + 1u) { y = y * (1.5 - 0.5 * x * y * y); }
    return x * y;
}

fn ln_u24_f32(k: u32) -> f32 {
    let bits = bitcast<u32>(f32(k));
    var e = i32((bits >> 23u) & 0xffu) - 127;
    var m = bitcast<f32>((bits & 0x007fffffu) | 0x3f800000u);
    if (m > cf(F_SQRT2)) {
        m = m * 0.5;
        e = e + 1;
    }
    let s = (m - 1.0) * recip32(m + 1.0);
    let s2 = s * s;
    let p = 1.0 + s2 * (cf(F_T3) + s2 * (cf(F_T5) + s2 * (cf(F_T7) + s2 * (cf(F_T9) + s2 * cf(F_T11)))));
    return f32(e - 24) * cf(F_LN2) + 2.0 * s * p;
}

fn gaussian_pair_f32(k1: u32, k2: u32) -> vec2<f32> {
    var ln_u1 = cf(F_LN_FLOOR);
    if (k1 != 0u) { ln_u1 = ln_u24_f32(k1); }
    let r = sqrt32(-2.0 * ln_u1);
    let q = (k2 + (1u << 21u)) >> 22u;
    let f = i32(k2) - i32(q << 22u);
    let x = f32(f) * cf(F_XSCALE);
    let x2 = x * x;
    let s = x * (1.0 + x2 * (cf(F_S3) + x2 * (cf(F_S5) + x2 * (cf(F_S7) + x2 * cf(F_S9)))));
    let c = 1.0 + x2 * (cf(F_C2) + x2 * (cf(F_C4) + x2 * (cf(F_C6) + x2 * (cf(F_C8) + x2 * cf(F_C10)))));
    var cs: vec2<f32>;
    switch (q & 3u) {
        case 0u: { cs = vec2(c, s); }
        case 1u: { cs = vec2(-s, c); }
        case 2u: { cs = vec2(-c, -s); }
        default: { cs = vec2(s, -c); }
    }
    return vec2(r * cs.x, r * cs.y);
}

// The quantised sample when the screened value `v` is farther than `margin`
// from every rounding boundary, else 0xffffffff.
fn screened(v: f64, margin: f64) -> u32 {
    let lo = floor(v - margin + f64(0.5));
    let hi = floor(v + margin + f64(0.5));
    if (lo != hi) { return 0xffffffffu; }
    if (lo <= f64(0.0)) { return 0u; }
    if (lo >= f64(65535.0)) { return 65535u; }
    return u32(lo);
}

// The Box-Muller pair for active-relative sites (row, col & ~1) and (row, col | 1)
// of a fill `width` wide, quantised. Screened in f32; f64 only near a boundary.
fn probe_pair(seed: vec2<u32>, row: u32, col: u32, width: u32) -> vec2<u32> {
    let n = row * width + (col & ~1u) + 1u;
    let k1 = splitmix24(seed, n);
    let k2 = splitmix24(seed, n + 1u);
    let level = xf[192u]; let sigma = xf[193u]; let margin = xf[194u];
    let g32 = gaussian_pair_f32(k1, k2);
    let a = screened(level + sigma * f64(g32.x), margin);
    let b = screened(level + sigma * f64(g32.y), margin);
    if (a != 0xffffffffu && b != 0xffffffffu) { return vec2(a, b); }
    let g = gaussian_pair(k1, k2);
    return vec2(quantize64(level + sigma * g.x), quantize64(level + sigma * g.y));
}

// One word of the probe slot from a frame slot, noise where the fill reaches.
// a = (words, probe word base, stride, width), b = (ax, ay, rows, frame word base),
// c = (seed lo, seed hi);
// xf[192], xf[193] = level, sigma.
@compute @workgroup_size(256)
fn noise(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let w = gid(id, nwg);
    if (w >= p.a.x) { return; }
    var word = raw[p.b.w + w];
    let seed = vec2(p.c.x, p.c.y);
    // A pair covers two adjacent sites of a row; compute each pair once per
    // word (one pair when the word is pair-aligned, else parts of two).
    var have = false;
    var pair_row = 0u; var pair_col = 0u; var pair = vec2(0u, 0u);
    for (var h = 0u; h < 2u; h = h + 1u) {
        let i = 2u * w + h;
        let y = i / p.a.z; let x = i % p.a.z;
        if (y >= p.b.y && y < p.b.y + p.b.z && x >= p.b.x && x < p.b.x + p.a.w) {
            let row = y - p.b.y; let col = x - p.b.x;
            if (!have || row != pair_row || (col & ~1u) != pair_col) {
                pair = probe_pair(seed, row, col, p.a.w);
                pair_row = row; pair_col = col & ~1u; have = true;
            }
            let v = select(pair.x, pair.y, (col & 1u) == 1u);
            word = (word & ~(0xffffu << (16u * h))) | (v << (16u * h));
        }
    }
    raw[p.a.y + w] = word;
}

// gatefloor::square_sum over up to four windows in one dispatch, so that
// their ordered f64 chains (which no reassociation may shorten) run side by
// side. Window j: a, b, c, d = (level, level width, x | y << 16, w | h << 16);
// e = (first row-sum index, windows, total index). Window j's row sums follow
// window j - 1's.
fn sq_window(j: u32) -> vec4<u32> {
    if (j == 0u) { return p.a; }
    if (j == 1u) { return p.b; }
    if (j == 2u) { return p.c; }
    return p.d;
}

// One row's f64 sum of squares, in column order: square_sum's inner sums.
// Loads are issued eight at a time, so the ordered chain waits on memory once
// per eight values.
@compute @workgroup_size(256)
fn rowsq(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    var r = gid(id, nwg);
    var row = p.e.x;
    var j = 0u;
    loop {
        if (j >= p.e.y) { return; }
        let h = sq_window(j).w >> 16u;
        if (r < h) { break; }
        r = r - h; row = row + h; j = j + 1u;
    }
    let win = sq_window(j);
    let n = win.w & 0xffffu;
    let base = win.x + ((win.z >> 16u) + r) * win.y + (win.z & 0xffffu);
    var s = f64(0.0);
    var c = 0u;
    loop {
        if (c + 8u > n) { break; }
        let v0 = f64(work[base + c]); let v1 = f64(work[base + c + 1u]);
        let v2 = f64(work[base + c + 2u]); let v3 = f64(work[base + c + 3u]);
        let v4 = f64(work[base + c + 4u]); let v5 = f64(work[base + c + 5u]);
        let v6 = f64(work[base + c + 6u]); let v7 = f64(work[base + c + 7u]);
        s = s + v0 * v0; s = s + v1 * v1; s = s + v2 * v2; s = s + v3 * v3;
        s = s + v4 * v4; s = s + v5 * v5; s = s + v6 * v6; s = s + v7 * v7;
        c = c + 8u;
    }
    loop {
        if (c >= n) { break; }
        let v = f64(work[base + c]);
        s = s + v * v;
        c = c + 1u;
    }
    red[row + r] = s;
}

// Each window's row sums, in row order, into red[e.z + j]: square_sum's outer
// sum. One invocation per window, loads eight at a time.
@compute @workgroup_size(256)
fn rowsq_finish(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let j = gid(id, nwg);
    if (j >= p.e.y) { return; }
    var b = p.e.x;
    for (var k = 0u; k < j; k = k + 1u) { b = b + (sq_window(k).w >> 16u); }
    let n = sq_window(j).w >> 16u;
    var s = f64(0.0);
    var c = 0u;
    loop {
        if (c + 8u > n) { break; }
        let v0 = red[b + c]; let v1 = red[b + c + 1u];
        let v2 = red[b + c + 2u]; let v3 = red[b + c + 3u];
        let v4 = red[b + c + 4u]; let v5 = red[b + c + 5u];
        let v6 = red[b + c + 6u]; let v7 = red[b + c + 7u];
        s = s + v0; s = s + v1; s = s + v2; s = s + v3;
        s = s + v4; s = s + v5; s = s + v6; s = s + v7;
        c = c + 8u;
    }
    loop {
        if (c >= n) { break; }
        s = s + red[b + c];
        c = c + 1u;
    }
    red[p.e.z + j] = s;
}
// Copy a rectangle of a level to a packed row-major block.
// a = (level, level width, x, w), b = (y, h, dst).
@compute @workgroup_size(256)
fn pack(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    if (i >= p.a.w * p.b.y) { return; }
    let r = i / p.a.w; let c = i % p.a.w;
    work[p.b.z + i] = work[p.a.x + (p.b.x + r) * p.a.y + p.a.z + c];
}

// One frame's ensemble-null window (BandMerge::add_null_windows):
// a = (packed lv, packed energy, n), b = (zmax, zsum, lsum, esum) in acc, f.x = unit.
@compute @workgroup_size(256)
fn null_accum(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    if (i >= p.a.z) { return; }
    let lv = work[p.a.x + i];
    let e = work[p.a.y + i];
    let z = div(e, p.f.x);
    acc_st(p.b.x + i, max(acc_ld(p.b.x + i), z));
    acc_st(p.b.y + i, acc_ld(p.b.y + i) + z);
    acc_st(p.b.z + i, acc_ld(p.b.z + i) + lv);
    acc_st(p.b.w + i, acc_ld(p.b.w + i) + e);
}

// ---------------------------------------------------------------------------
// The screens' census (test only, `GpuFold::screen_census`): every input in
// [a.x, b.x] (f32 bits) against the f64 function on this device.
// a = (first bits, inputs per invocation, 0 ln / 1 exp, invocations),
// b.x = last bits (inclusive). Per invocation, at raw[4 i ..]: accepted values
// that differ from the f64 function's, fallbacks, the smallest input that
// differs (or all ones), and the largest error of hi + lo against the f64 value
// before rounding as a fraction of the bound the screen used (f32 bits).
// ---------------------------------------------------------------------------
@compute @workgroup_size(256)
fn screen_census(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let t = gid(id, nwg);
    if (t >= p.a.w) { return; }
    var bad = 0u;
    var fell = 0u;
    var first = 0xffffffffu;
    var worst = 0.0;
    for (var i = 0u; i < p.a.y; i = i + 1u) {
        let bits = p.a.x + t * p.a.y + i;
        if (bits < p.a.x || bits > p.b.x) { break; }
        let x = bitcast<f32>(bits);
        var want: f32;
        var s: Screen;
        var approx: vec3<f32>;
        var exact: f64;
        if (p.a.z == 0u) {
            want = pln(x);
            s = ln_screen(x);
            approx = ln_df(x);
            exact = pln64(x);
        } else {
            want = pexp(x);
            s = exp_screen(x);
            let d = exp_df(x);
            approx = d.y;
            exact = pexp64(x) * f64(bitcast<f32>(u32(127 - d.k) << 23u));
        }
        if (s.ok) {
            if (bitcast<u32>(s.v) != bitcast<u32>(want)) {
                bad = bad + 1u;
                first = min(first, bits);
            }
        } else {
            fell = fell + 1u;
        }
        if (approx.z > 0.0) {
            worst = max(worst, f32(abs((f64(approx.x) + f64(approx.y)) - exact) / f64(approx.z)));
        }
    }
    raw[4u * t] = bad;
    raw[4u * t + 1u] = fell;
    raw[4u * t + 2u] = first;
    raw[4u * t + 3u] = bitcast<u32>(worst);
}

// ---------------------------------------------------------------------------
// Pixel-shift assembly: align_cmd::warp_fullres_banded's measured rows and,
// when compensating, strehl_core::pixel_shift::compensate_rows, one
// full-resolution sample per invocation, into the planar channels `mhc`
// writes for a single frame. Every float operation is the CPU's, in its
// order, on the same operand types; the residuals arrive already multiplied
// by their sign as f32 and the inverse exposure gains as `(1 / g) as f32`.
// a = (rgb, fw, fh, flags: 1 = compensate)
// b = each member's active-origin sample index in `raw`
// c = (stride, member offsets: 8 bits each, (ox + 8) | (oy + 8) << 4,
//      site table: 8 bits per parity class (x & 1) | (y & 1) << 1, two bits per
//      colour [red, green a, green b, blue] (pixel_shift::site_members), 0)
// d, e = each member's residual x, y (f32 bits)
// f = (black, gain R, gain G, gain B), g = each member's 1 / exposure gain
// ---------------------------------------------------------------------------

// Member j's black-subtracted, exposure-normalised sample at member 1's
// active (x, y): `(dn - black) * inv[j]`.
fn asm_at(j: u32, x: i32, y: i32) -> f32 {
    let o = (p.c.y >> (8u * j)) & 0xffu;
    let ox = i32(o & 0xfu) - 8;
    let oy = i32(o >> 4u) - 8;
    let pos = u32(i32(p.b[j]) + i32(p.c.x) * (y + oy) + (x + ox));
    return (f32(sensel(0u, pos)) - p.f.x) * p.g[j];
}

// The members delivering [red, green a, green b, blue] at (x, y).
fn asm_members(x: i32, y: i32) -> u32 {
    let parity = u32(x & 1) | (u32(y & 1) << 1u);
    return (p.c.z >> (8u * parity)) & 0xffu;
}

// measured_rows' `sample`: white-balanced red, green (the mean of two) and blue.
fn asm_sample(x: i32, y: i32) -> vec3<f32> {
    let t = asm_members(x, y);
    let r = asm_at(t & 3u, x, y) * p.f.y;
    let g = (asm_at((t >> 2u) & 3u, x, y) + asm_at((t >> 4u) & 3u, x, y)) * 0.5 * p.f.z;
    let b = asm_at((t >> 6u) & 3u, x, y) * p.f.w;
    return vec3(r, g, b);
}

@compute @workgroup_size(256)
fn assemble(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    let fw = p.a.y; let fh = p.a.z;
    let n = fw * fh;
    if (i >= n) { return; }
    let x = i32(i % fw); let y = i32(i / fw);
    let v = asm_sample(x, y);
    let o = p.a.x + i;
    if ((p.a.w & 1u) == 0u) {
        rgbw[o] = v.x;
        rgbw[o + n] = v.y;
        rgbw[o + 2u * n] = v.z;
        return;
    }
    // compensate_rows: a central difference in x (span 1 at the frame's edge),
    // half the difference of the clamped rows above and below in y.
    let xm = max(x - 1, 0);
    let xp = min(x + 1, i32(fw) - 1);
    let span = f32(max(xp - xm, 1));
    let left = asm_sample(xm, y);
    let right = asm_sample(xp, y);
    let up = asm_sample(x, clamp(y - 1, 0, i32(fh) - 1));
    let down = asm_sample(x, clamp(y + 1, 0, i32(fh) - 1));
    let t = asm_members(x, y);
    let m0 = t & 3u;
    let m1 = (t >> 2u) & 3u;
    let m2 = (t >> 4u) & 3u;
    let m3 = (t >> 6u) & 3u;
    // red: v + (r . grad)
    let rx = bitcast<f32>(p.d[m0]);
    let ry = bitcast<f32>(p.e[m0]);
    let gxr = div(right.x - left.x, span);
    let gyr = 0.5 * (down.x - up.x);
    rgbw[o] = v.x + (rx * gxr + ry * gyr);
    // green: the mean of its two members' residuals
    let dgx = 0.5 * (bitcast<f32>(p.d[m1]) + bitcast<f32>(p.d[m2]));
    let dgy = 0.5 * (bitcast<f32>(p.e[m1]) + bitcast<f32>(p.e[m2]));
    let gxg = div(right.y - left.y, span);
    let gyg = 0.5 * (down.y - up.y);
    rgbw[o + n] = v.y + (dgx * gxg + dgy * gyg);
    // blue
    let bx = bitcast<f32>(p.d[m3]);
    let by = bitcast<f32>(p.e[m3]);
    let gxb = div(right.z - left.z, span);
    let gyb = 0.5 * (down.z - up.z);
    rgbw[o + 2u * n] = v.z + (bx * gxb + by * gyb);
}

// ---- Depth energies (`depth_guide::record`, round-2 plan stage Q6a) ----
// The optical restoration's depth measurement from a frame's level-0 luma:
// two separable Gaussian blurs (`axial_colour::blur_into`: edge clamped, each
// output summing its taps in tap order from zero), then per 8 x 8 cell the
// mean of the squared differences of luma and blur and of the two blurs
// (`cell_energy_of_difference`: 64 f64 terms in row-major order, divided by
// 64, rounded to f32). Taps are the CPU's f32 values, widened into consts.
const C_TAPS: u32 = 91u;

fn dg_ld(in_rgbw: bool, i: u32) -> f32 {
    if (in_rgbw) { return rgbw[i]; }
    return work[i];
}

// a = (src, w, h, dst), b = (r, taps, first tap, flags: 1 src in rgbw).
// Writes rgbw.
@compute @workgroup_size(256)
fn dg_blur_h(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    let w = p.a.y;
    if (i >= w * p.a.z) { return; }
    let x = i % w; let y = i / w;
    let r = i32(p.b.x);
    let src_rgbw = (p.b.w & 1u) != 0u;
    var acc = 0.0;
    for (var t = 0u; t < p.b.y; t = t + 1u) {
        let kv = f32(consts[C_TAPS + p.b.z + t]);
        acc = acc + kv * dg_ld(src_rgbw, p.a.x + y * w + clampi(i32(x) + i32(t) - r, w));
    }
    rgbw[p.a.w + i] = acc;
}

// a = (src in rgbw, w, h, dst in rgbw), b = (r, taps, first tap, 0).
@compute @workgroup_size(256)
fn dg_blur_v(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    let w = p.a.y; let h = p.a.z;
    if (i >= w * h) { return; }
    let x = i % w; let y = i / w;
    let r = i32(p.b.x);
    var o = 0.0;
    for (var t = 0u; t < p.b.y; t = t + 1u) {
        let kv = f32(consts[C_TAPS + p.b.z + t]);
        o = o + kv * rgbw[p.a.x + clampi(i32(y) + i32(t) - r, h) * w + x];
    }
    rgbw[p.a.w + i] = o;
}

// One cell per invocation: a = (first, second, w, dst in rgbw), b = (cw, ch,
// flags: 1 first in rgbw, 0).
@compute @workgroup_size(256)
fn dg_energy(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let c = gid(id, nwg);
    let cw = p.b.x;
    if (c >= cw * p.b.y) { return; }
    let cx = c % cw; let cy = c / cw;
    let w = p.a.z;
    let a_rgbw = (p.b.z & 1u) != 0u;
    var s = f64(0.0);
    for (var y = 0u; y < 8u; y = y + 1u) {
        for (var x = 0u; x < 8u; x = x + 1u) {
            let o = (cy * 8u + y) * w + cx * 8u + x;
            let d = f64(dg_ld(a_rgbw, p.a.x + o) - rgbw[p.a.y + o]);
            s = s + d * d;
        }
    }
    // Division by 64 is exact: the same value as the CPU's `s / 64.0`.
    rgbw[p.a.w + c] = f32(s * f64(0.015625));
}

// The optical restoration's reference crops of one gathered plane, packed
// into the full-resolution buffer after the gather has read it (round-2
// plan stage Q18). A copy: the crops hold the plane's own bits.
// a = (plane at level 0 in work, plane width, windows, dst in rgbw),
// b = (plane index, planes, side, first window in consts); window k's
// top-left corner is (consts[C_CROPS + b.w + 2k], consts[C_CROPS + b.w + 2k + 1]).
const C_CROPS: u32 = 155u;

@compute @workgroup_size(256)
fn crop(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    let side = p.b.z;
    let per = side * side;
    if (i >= p.a.z * per) { return; }
    let k = i / per;
    let r = (i % per) / side;
    let c = i % side;
    let x = u32(consts[C_CROPS + p.b.w + 2u * k]);
    let y = u32(consts[C_CROPS + p.b.w + 2u * k + 1u]);
    rgbw[p.a.w + (k * p.b.y + p.b.x) * per + r * side + c] = work[p.a.x + (y + r) * p.a.y + x + c];
}

// ---------------------------------------------------------------------------
// The finish on the device (round-3 performance plan, R2): the default route
// of BandMerge::finish_with_report -- soft-power resolve with the mean
// fallback and the host's blend maps, the collapse, the input-range hull
// clamp -- and BandMerge::absorb's combination of two accumulators, each
// operand for operand.
// ---------------------------------------------------------------------------

// Resolve one level of one plane into `work`:
// a = (num, den, usum, n) accumulator offsets and count,
// b = (out, blend, has blend, 0) work offsets; f.x = 1.0 / frames as f32.
// `den > 0`: sel = (num / den) * 65536 (resolve_soft_numerator), lerped
// toward the mean where the blend is below 1; otherwise the mean.
@compute @workgroup_size(256)
fn resolve(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    if (i >= p.a.w) { return; }
    let den = acc_ld(p.a.y + i);
    var o: f32;
    if (den > 0.0) {
        let sel = div(acc_ld(p.a.x + i), den) * 65536.0;
        o = sel;
        if (p.b.z != 0u) {
            let b = work[p.b.y + i];
            if (b < 1.0) {
                let mean = acc_ld(p.a.z + i) * p.f.x;
                o = mean + b * (sel - mean);
            }
        }
    } else {
        o = acc_ld(p.a.z + i) * p.f.x;
    }
    work[p.b.x + i] = o;
}

// expand, vertical, added to the level in place (Pyramid::collapse's
// `expanded += data[k]`): a = (scratch, dw, sh, dst), b.x = dh. dst = e + dst.
@compute @workgroup_size(256)
fn expand_add_v(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    let dw = p.a.y; let sh = p.a.z;
    if (i >= dw * p.b.x) { return; }
    let x = i % dw; let y = i / dw;
    let c = y / 2u;
    let s = p.a.x;
    var e: f32;
    if (y % 2u == 0u) {
        e = 0.125 * work[s + clampi(i32(c) - 1, sh) * dw + x]
            + 0.75 * work[s + c * dw + x]
            + 0.125 * work[s + clampi(i32(c) + 1, sh) * dw + x];
    } else {
        e = 0.5 * (work[s + c * dw + x] + work[s + clampi(i32(c) + 1, sh) * dw + x]);
    }
    work[p.a.w + i] = e + work[p.a.w + i];
}

// f32::clamp to the input-range hull, in place: a = (img, lo, hi, n), lo and
// hi accumulator offsets.
@compute @workgroup_size(256)
fn clamp_hull(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    if (i >= p.a.w) { return; }
    var v = work[p.a.x + i];
    let lo = acc_ld(p.a.y + i);
    let hi = acc_ld(p.a.z + i);
    if (v < lo) { v = lo; }
    if (v > hi) { v = hi; }
    work[p.a.x + i] = v;
}

// The site lift's change of basis for one colour, per quad, in place
// (pyramid.rs `site_haar` / `site_unhaar`, operand for operand): a = the
// colour's four plane offsets in site order (0,0) (1,0) (0,1) (1,1),
// b = (n, inverse, pair, 0). Forward: sites into LL, LH, HL, HH; inverse:
// back. Pair mode (b.z = 1, a four-plane merge's green pair; pyramid.rs
// `pair_haar` / `pair_unhaar`): a.x, a.y hold the sites (1,0) and (0,1),
// forward into the mean and half the difference, inverse back.
@compute @workgroup_size(256)
fn site_haar(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    if (i >= p.b.x) { return; }
    if (p.b.z != 0u) {
        let g1 = work[p.a.x + i];
        let g2 = work[p.a.y + i];
        if (p.b.y == 0u) {
            work[p.a.x + i] = 0.5 * (g1 + g2);
            work[p.a.y + i] = 0.5 * (g1 - g2);
        } else {
            // g1, g2 hold the mean and half the difference.
            work[p.a.x + i] = g1 + g2;
            work[p.a.y + i] = g1 - g2;
        }
        return;
    }
    let a = work[p.a.x + i];
    let b = work[p.a.y + i];
    let c = work[p.a.z + i];
    let d = work[p.a.w + i];
    if (p.b.y == 0u) {
        work[p.a.x + i] = 0.25 * (((a + b) + c) + d);
        work[p.a.y + i] = 0.25 * (((b + d) - a) - c);
        work[p.a.z + i] = 0.25 * (((c + d) - a) - b);
        work[p.a.w + i] = 0.25 * (((a + d) - b) - c);
    } else {
        // a, b, c, d hold LL, LH, HL, HH.
        work[p.a.x + i] = ((a - b) - c) + d;
        work[p.a.y + i] = ((a + b) - c) - d;
        work[p.a.z + i] = ((a - b) + c) - d;
        work[p.a.w + i] = ((a + b) + c) + d;
    }
}

fn site_ll(x: i32, y: i32) -> f32 {
    return work[p.a.x + clampi(y, p.b.y) * p.b.x + clampi(x, p.b.x)];
}

// The site lift's prediction (pyramid.rs `site_predict`): the part of LH,
// HL and HH a smooth LL implies, taken out (b.z = 0) or put back (b.z = 1),
// in place: a = (LL, LH, HL, HH) offsets, b = (w, h, restore, pair). LL is
// only read. `x * 0.015625` is `x / 64` exactly (f32 division is not exact
// here). Pair mode (b.w = 1; pyramid.rs `pair_predict_row`): a.x holds the
// green pair's mean, a.y half its difference, which loses or regains an
// eighth of the difference of the mean's central differences along x and y.
@compute @workgroup_size(256)
fn site_predict(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    let w = p.b.x;
    if (i >= w * p.b.y) { return; }
    let x = i32(i % w);
    let y = i32(i / w);
    if (p.b.w != 0u) {
        let q = 0.125 * ((site_ll(x + 1, y) - site_ll(x - 1, y)) - (site_ll(x, y + 1) - site_ll(x, y - 1)));
        if (p.b.z != 0u) {
            work[p.a.y + i] = work[p.a.y + i] + q;
        } else {
            work[p.a.y + i] = work[p.a.y + i] - q;
        }
        return;
    }
    let gx = 0.5 * (site_ll(x + 1, y) - site_ll(x - 1, y));
    let gy = 0.5 * (site_ll(x, y + 1) - site_ll(x, y - 1));
    let gxy = ((site_ll(x + 1, y + 1) - site_ll(x - 1, y + 1)) - site_ll(x + 1, y - 1))
        + site_ll(x - 1, y - 1);
    let px = 0.25 * gx;
    let py = 0.25 * gy;
    let pxy = gxy * 0.015625;
    if (p.b.z != 0u) {
        work[p.a.y + i] = work[p.a.y + i] + px;
        work[p.a.z + i] = work[p.a.z + i] + py;
        work[p.a.w + i] = work[p.a.w + i] + pxy;
    } else {
        work[p.a.y + i] = work[p.a.y + i] - px;
        work[p.a.z + i] = work[p.a.z + i] - py;
        work[p.a.w + i] = work[p.a.w + i] - pxy;
    }
}

// absorb's `a = op(a, b)` into this accumulator from a copy of the other's
// in `work`: a = (dst accumulator offset, src work offset, n, op), op 0 add,
// 1 min, 2 max (the fold's hull uses the same min and max).
@compute @workgroup_size(256)
fn combine(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    if (i >= p.a.z) { return; }
    let a = acc_ld(p.a.x + i);
    let b = work[p.a.y + i];
    var v: f32;
    switch p.a.w {
        case 1u: { v = min(a, b); }
        case 2u: { v = max(a, b); }
        default: { v = a + b; }
    }
    acc_st(p.a.x + i, v);
}

// ---- Highlight fusion (plan X4), as `highlight_fusion::Fusion` ----
// The base group's brightness per active photosite (`Bright::of`): the
// largest of its members' samples at their offsets, raw codes.
// a = (dst, w, h, members), b = member bases (raw samples), c = (active x,
// active y, stride, buffer rows), d.x = offsets, 8 bits a member:
// (ox + 8) | (oy + 8) << 4.
@compute @workgroup_size(256)
fn hl_bright(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    let w = p.a.y;
    if (i >= w * p.a.z) { return; }
    let x = i32(i % w); let y = i32(i / w);
    var m = 0u;
    for (var j = 0u; j < p.a.w; j = j + 1u) {
        let o = (p.d.x >> (8u * j)) & 255u;
        let bx = i32(p.c.x) + x + i32(o & 15u) - 8;
        let by = i32(p.c.y) + y + i32(o >> 4u) - 8;
        if (bx >= 0 && by >= 0 && bx < i32(p.c.z) && by < i32(p.c.w)) {
            m = max(m, sensel(p.b[j], u32(by) * p.c.z + u32(bx)));
        }
    }
    rgbw[p.a.x + i] = f32(m);
}

// Each row's maxima over the two windows `Bright::max` takes about a
// photosite's floor x, [x - 1 - r, x + 2 + r] with each end clamped to the
// row, for r = widen (wide) and reach (narrow), over x in [-pad, w + pad).
// a = (src, wide dst, narrow dst, padded width), b = (w, h, pad, widen),
// c.x = reach.
@compute @workgroup_size(256)
fn hl_dilate_h(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    let pw = p.a.w;
    let w = i32(p.b.x);
    if (i >= pw * p.b.y) { return; }
    let x = i32(i % pw) - i32(p.b.z);
    let row = p.a.x + (i / pw) * p.b.x;
    let wd = i32(p.b.w); let r = i32(p.c.x);
    var m = 0.0;
    for (var k = clamp(x - 1 - wd, 0, w - 1); k <= clamp(x + 2 + wd, 0, w - 1); k = k + 1) {
        m = max(m, rgbw[row + u32(k)]);
    }
    var n = 0.0;
    for (var k = clamp(x - 1 - r, 0, w - 1); k <= clamp(x + 2 + r, 0, w - 1); k = k + 1) {
        n = max(n, rgbw[row + u32(k)]);
    }
    rgbw[p.a.y + i] = m;
    rgbw[p.a.z + i] = n;
}

// The same down the columns of the row maxima, over y in [-pad, h + pad).
// a = (wide src, narrow src, wide dst, narrow dst), b = (padded width, h,
// pad, widen), c.x = reach.
@compute @workgroup_size(256)
fn hl_dilate_v(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    let pw = p.b.x;
    let h = i32(p.b.y);
    let pad = i32(p.b.z);
    if (i >= pw * (p.b.y + 2u * p.b.z)) { return; }
    let x = i % pw;
    let y = i32(i / pw) - pad;
    let wd = i32(p.b.w); let r = i32(p.c.x);
    var m = 0.0;
    for (var k = clamp(y - 1 - wd, 0, h - 1); k <= clamp(y + 2 + wd, 0, h - 1); k = k + 1) {
        m = max(m, rgbw[p.a.x + u32(k) * pw + x]);
    }
    var n = 0.0;
    for (var k = clamp(y - 1 - r, 0, h - 1); k <= clamp(y + 2 + r, 0, h - 1); k = k + 1) {
        n = max(n, rgbw[p.a.y + u32(k) * pw + x]);
    }
    rgbw[p.a.z + i] = m;
    rgbw[p.a.w + i] = n;
}

// Pull `s` of `xf` at analysis pixel (px, py), in photosites of the
// full-resolution planes: `2 * apply_at(px + ox, py + oy)`, as `gather_value`.
fn hl_at(s: u32, px: u32, py: u32) -> vec2<f64> {
    let o = 8u * s;
    let ar = xf[o]; let ai = xf[o + 1u]; let br = xf[o + 2u]; let bi = xf[o + 3u];
    let ox = xf[o + 4u]; let oy = xf[o + 5u]; let cx = xf[o + 6u]; let cy = xf[o + 7u];
    let pr = (f64(px) + ox) - cx;
    let pi = (f64(py) + oy) - cy;
    let qr = (ar * pr - ai * pi) + br;
    let qi = (ar * pi + ai * pr) + bi;
    return vec2(f64(2.0) * (qr + cx), f64(2.0) * (qi + cy));
}

// floor(v) clamped to [-pad, n - 1 + pad], plus pad: an index into a padded
// dilation (beyond it every window clamps to the same photosites).
fn hl_cell(v: f64, n: u32, pad: u32) -> u32 {
    let lo = -f64(pad);
    let hi = (f64(n) - f64(1.0)) + f64(pad);
    return u32(i32(clamp(floor(v), lo, hi)) + i32(pad));
}

// STREHL_HIGHLIGHT_EDGE=long (flag 32, the frame's words in `xf` from `o`): the
// least and the most of the frame's own samples of colour `c` at the four
// photosites round a pull, black taken off, and their brightest raw code, of all
// colours and of its own, as `highlight_fusion::edge::LongTiles::four`.
fn hl_four(o: u32, c: i32, q: vec2<f64>, black: f32) -> vec4<f32> {
    let ax = i32(xf[o + 4u]); let ay = i32(xf[o + 5u]);
    let stride = i32(xf[o + 6u]); let rows = i32(xf[o + 7u]);
    let offsets = u32(xf[o + 8u]);
    let w = i32(xf[o + 13u]); let h = i32(xf[o + 14u]);
    let x0 = i32(floor(q.x)); let y0 = i32(floor(q.y));
    var low = 1.0e30; var high = -1.0e30; var m = 0u; var own = 0u;
    for (var t = 0; t < 4; t = t + 1) {
        let x = clamp(x0 + (t & 1), 0, w - 1);
        let y = clamp(y0 + (t >> 1u), 0, h - 1);
        var v = 0.0;
        for (var j = 0u; j < 4u; j = j + 1u) {
            let e = (offsets >> (8u * j)) & 255u;
            let mx = x + i32(e & 15u) - 8;
            let my = y + i32(e >> 4u) - 8;
            let bx = clamp(ax + mx, 0, stride - 1);
            let by = clamp(ay + my, 0, rows - 1);
            let s = sensel(u32(xf[o + j]), u32(by * stride + bx));
            m = max(m, s);
            if ((mx & 1) + (my & 1) == c) {
                v = v + (f32(s) - black) * f32(xf[o + 9u + j]);
                own = max(own, s);
            }
        }
        if (c == 1) { v = v * 0.5; }
        low = min(low, v);
        high = max(high, v);
    }
    return vec4(low, high, f32(m), f32(own));
}

// `highlight_fusion::ramp` of a raw code, with a blend's parameters.
fn hl_ramp(raw: f32) -> f32 {
    let u = clamp(div(div(raw - p.f.x, p.f.w) - p.g.x, p.g.y), 0.0, 1.0);
    return u * u * (3.0 - 2.0 * u);
}

var<workgroup> hl_counts: array<atomic<u32>, 5>;

// Blend the companion into one gathered site's level-0 plane where the base
// group's brightness about the site's pull reaches the ramp, as the engine's
// `highlight_fusion::Fusion::blend_site`: w = ramp(wide max); the
// companion's sample through its own pull, times the ratio, blended by w.
// Counts patched sites, w = 1 sites, pinned sites (narrow max at the pin),
// pinned sites not fully replaced, and companion samples near its own pin.
// a = (plane, companion channel plane, fw, fh), b = rect, c = (base pull,
// companion pull, flags: 1 carried, 2 writes w1, 4 writes w2, stats word),
// d = (wide, narrow, padded width, pad), e = (w, h, w1 plane, w2 plane),
// f = (black, inverse gain, ratio, full), g = (ramp lo, ramp span, pin,
// companion pin). Flag 32 (`hl_four`; the colour at flags >> 6, its words at
// flags >> 8, 23 bits): the weight from
// the four photosites round the pull, and both exposures held by the frame's own
// samples there, as `highlight_fusion::edge::held`. With the top bit
// (STREHL_HIGHLIGHT_EDGE=colour) by the brightest in the site's own colour, and
// by all four as far as `hl_apart` found the exposures to disagree.
@compute @workgroup_size(256)
fn hl_blend(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>,
            @builtin(local_invocation_index) t: u32) {
    if (t < 5u) { atomicStore(&hl_counts[t], 0u); }
    workgroupBarrier();
    let i = gid(id, nwg);
    let lw = p.b.z;
    if (i < lw * p.b.w) {
        let px = p.b.x + i % lw; let py = p.b.y + i / lw;
        let q = hl_at(p.c.x, px, py);
        var wt = 0.0;
        var pinned = false;
        var pins = false;
        if (abs(q.x) <= f64(1e300) && abs(q.y) <= f64(1e300)) {
            let pad = p.d.w;
            let cell = hl_cell(q.y, p.e.y, pad) * p.d.z + hl_cell(q.x, p.e.x, pad);
            let m = rgbw[p.d.x + cell];
            pins = m >= p.g.z;
            let u = clamp(div(div(m - p.f.x, p.f.w) - p.g.x, p.g.y), 0.0, 1.0);
            wt = u * u * (3.0 - 2.0 * u);
            pinned = rgbw[p.d.y + cell] >= p.g.z;
        }
        var covered = false;
            var four = vec4(0.0);
        let edge = wt > 0.0 && (p.c.z & 32u) != 0u;
        if (edge) {
            four = hl_four((p.c.z >> 8u) & 0x7fffffu, i32((p.c.z >> 6u) & 3u), q, p.f.x);
        }
        if (wt > 0.0) {
            let fw = p.a.z; let fh = p.a.w;
            let c = hl_at(p.c.y, px, py);
            var v = 0.0;
            var held_short = 0.0;
            var at_pin = false;
            let inside = c.x >= f64(1.5) && c.y >= f64(1.5)
                && c.x <= f64(fw) - f64(2.5) && c.y <= f64(fh) - f64(2.5);
            if (inside) {
                let x0 = min(u32(c.x), fw - 3u);
                let y0 = min(u32(c.y), fh - 3u);
                let wx = cr_weights(f32(c.x - f64(x0)));
                let wy = cr_weights(f32(c.y - f64(y0)));
                let base = p.a.y + (y0 - 1u) * fw + x0 - 1u;
                var acc = 0.0;
                for (var dy = 0u; dy < 4u; dy = dy + 1u) {
                    let row = base + dy * fw;
                    var r = 0.0;
                    r = r + rgbw[row] * wx[0];
                    r = r + rgbw[row + 1u] * wx[1];
                    r = r + rgbw[row + 2u] * wx[2];
                    r = r + rgbw[row + 3u] * wx[3];
                    acc = acc + r * wy[dy];
                }
                if ((p.c.z & 1u) != 0u) {
                    // A carried channel, quantised as a native site's.
                    v = max(f32(quantize(acc * p.f.y + p.f.x)) - p.f.x, 0.0);
                } else {
                    v = acc * p.f.y;
                }
            }
            // A carried sample outside the support reads zero; a native one
            // leaves the site alone.
            covered = inside || (p.c.z & 1u) != 0u;
            if (covered) {
                let at = p.a.x + i;
                let keep = 1.0 - wt;
                // STREHL_HIGHLIGHT_PINNED_HUE=lift (flag 8): where the
                // photosite's largest raw companion sample (`hl_pin_max`, the
                // plane after w2) reaches the companion's pin and this
                // colour's own sample is at 0.9 of it (the engine's
                // `LIFT_OWN`), the larger of its sample and the level of the
                // photosite's unclipped colours (their largest white-balanced
                // sample, the third plane), or with none unclipped (-1e30
                // there, the engine's `LIFT_NONE`) its largest white-balanced
                // sample (the second), over this colour's gain: a clipped
                // colour raised, never lowered.
                var vb = v;
                if ((p.c.z & 8u) != 0u) {
                    let n = lw * p.b.w;
                    let m = rgbw[p.e.w + n + i];
                    if (m >= p.g.w && v >= 0.9 * p.g.w) {
                        var level = rgbw[p.e.w + 3u * n + i];
                        if (!(level > -1.0e29)) { level = rgbw[p.e.w + 2u * n + i]; }
                        vb = max(v, level * p.f.y);
                    }
                }
                if (edge) {
                    held_short = p.f.z * vb;
                } else {
                    work[at] = work[at] * keep + (p.f.z * vb) * wt;
                    atomicAdd(&hl_counts[0], 1u);
                    if (wt >= 1.0) { atomicAdd(&hl_counts[1], 1u); }
                }
                at_pin = v >= p.g.w;
                if (at_pin && !edge) { atomicAdd(&hl_counts[4], 1u); }
            }
            if (edge) {
                let at = p.a.x + i;
                let low = max(four.x, 0.0);
                let high = max(four.y, 0.0);
                var held_long = min(max(work[at], low), high);
                wt = hl_ramp(four.z);
                if ((p.c.z & 0x80000000u) != 0u) {
                    let own = hl_ramp(four.w);
                    wt = own + (wt - own) * rgbw[p.e.w + 4u * lw * p.b.w + i];
                    pinned = four.w >= p.g.z;
                } else {
                    pinned = four.z >= p.g.z;
                }
                covered = covered && wt > 0.0;
                if (covered) {
                    held_short = max(held_short, low);
                    if (wt < 1.0 || (pins && !pinned)) { held_short = min(held_short, high); }
                    held_long = held_long * (1.0 - wt) + held_short * wt;
                    atomicAdd(&hl_counts[0], 1u);
                    if (wt >= 1.0) { atomicAdd(&hl_counts[1], 1u); }
                    if (at_pin) { atomicAdd(&hl_counts[4], 1u); }
                }
                work[at] = held_long;
            }
            if (pinned) {
                atomicAdd(&hl_counts[2], 1u);
                if (!covered || wt < 1.0) { atomicAdd(&hl_counts[3], 1u); }
            }
        }
        let wv = select(0.0, wt, covered);
        if ((p.c.z & 2u) != 0u) { rgbw[p.e.z + i] = wv; }
        if ((p.c.z & 4u) != 0u) { rgbw[p.e.w + i] = wv; }
    }
    workgroupBarrier();
    if (t < 5u) {
        let n = atomicLoad(&hl_counts[t]);
        if (n != 0u) { atomicAdd(&stats[p.c.w + t], n); }
    }
}

// STREHL_HIGHLIGHT_EDGE=colour, before any plane of a photosite is blended: how
// far the two exposures tell a different light of this plane's colour
// (`highlight_fusion::edge::apart`, operand for operand), stored (flag 16, the
// photosite's first colour) or kept as the largest so far in the fourth plane
// after w2 (e.w + 4n), which `hl_blend` reads with the top bit. Parameters as
// `hl_blend`'s but g.zw: this colour's noise power a DN of light, and at none.
@compute @workgroup_size(256)
fn hl_apart(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    let lw = p.b.z;
    if (i >= lw * p.b.w) { return; }
    let at = p.e.w + 4u * lw * p.b.w + i;
    if ((p.c.z & 16u) != 0u) { rgbw[at] = 0.0; }
    let px = p.b.x + i % lw; let py = p.b.y + i / lw;
    let q = hl_at(p.c.x, px, py);
    if (!(abs(q.x) <= f64(1e300) && abs(q.y) <= f64(1e300))) { return; }
    let pad = p.d.w;
    let cell = hl_cell(q.y, p.e.y, pad) * p.d.z + hl_cell(q.x, p.e.x, pad);
    if (!(hl_ramp(rgbw[p.d.x + cell]) > 0.0)) { return; }
    let four = hl_four((p.c.z >> 8u) & 0x7fffffu, i32((p.c.z >> 6u) & 3u), q, p.f.x);
    if (hl_ramp(four.w) >= 0.5) { return; }
    let fw = p.a.z; let fh = p.a.w;
    let c = hl_at(p.c.y, px, py);
    let inside = c.x >= f64(1.5) && c.y >= f64(1.5)
        && c.x <= f64(fw) - f64(2.5) && c.y <= f64(fh) - f64(2.5);
    if (!inside && (p.c.z & 1u) == 0u) { return; }
    var v = 0.0;
    if (inside) {
        let x0 = min(u32(c.x), fw - 3u);
        let y0 = min(u32(c.y), fh - 3u);
        let wx = cr_weights(f32(c.x - f64(x0)));
        let wy = cr_weights(f32(c.y - f64(y0)));
        let base = p.a.y + (y0 - 1u) * fw + x0 - 1u;
        var acc = 0.0;
        for (var dy = 0u; dy < 4u; dy = dy + 1u) {
            let row = base + dy * fw;
            var r = 0.0;
            r = r + rgbw[row] * wx[0];
            r = r + rgbw[row + 1u] * wx[1];
            r = r + rgbw[row + 2u] * wx[2];
            r = r + rgbw[row + 3u] * wx[3];
            acc = acc + r * wy[dy];
        }
        if ((p.c.z & 1u) != 0u) {
            v = max(f32(quantize(acc * p.f.y + p.f.x)) - p.f.x, 0.0);
        } else {
            v = acc * p.f.y;
        }
    }
    let low = max(four.x, 0.0);
    let high = max(four.y, 0.0);
    let l = min(max(work[p.a.x + i], low), high);
    let k = p.f.z;
    let s = max(k * v, low);
    let top = max(max(l, s), 1.0);
    let d = abs(l - s);
    let power = k * k * (p.g.z * div(top, k) + p.g.w);
    let noises = clamp(div(div(d * d, power) - 6.25, 6.0), 0.0, 1.0);
    let light = clamp(div(div(d, top) - 0.15, 0.15), 0.0, 1.0);
    rgbw[at] = max(rgbw[at], min(noises, light));
}

// STREHL_HIGHLIGHT_PINNED_HUE=lift: the companion's sample of one plane at
// every site of the rect, exactly as `hl_blend` reads it (zero where a
// native site has none), and the same times this colour's white-balance
// gain (f.z), stored (flag 16, the photosite's first colour) or kept as the
// largest so far in the two planes after w2 (e.w + n, e.w + 2n, n the rect
// size), and the largest white-balanced among the colours under 0.9 of the
// pin in a third (e.w + 3n; -1e30 for none), which `hl_blend` reads with
// flag 8. Parameters as `hl_blend`'s but f.z; flag 1 carried.
@compute @workgroup_size(256)
fn hl_pin_max(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    let lw = p.b.z;
    if (i >= lw * p.b.w) { return; }
    let px = p.b.x + i % lw; let py = p.b.y + i / lw;
    let fw = p.a.z; let fh = p.a.w;
    let c = hl_at(p.c.y, px, py);
    var v = 0.0;
    let inside = c.x >= f64(1.5) && c.y >= f64(1.5)
        && c.x <= f64(fw) - f64(2.5) && c.y <= f64(fh) - f64(2.5);
    if (inside) {
        let x0 = min(u32(c.x), fw - 3u);
        let y0 = min(u32(c.y), fh - 3u);
        let wx = cr_weights(f32(c.x - f64(x0)));
        let wy = cr_weights(f32(c.y - f64(y0)));
        let base = p.a.y + (y0 - 1u) * fw + x0 - 1u;
        var acc = 0.0;
        for (var dy = 0u; dy < 4u; dy = dy + 1u) {
            let row = base + dy * fw;
            var r = 0.0;
            r = r + rgbw[row] * wx[0];
            r = r + rgbw[row + 1u] * wx[1];
            r = r + rgbw[row + 2u] * wx[2];
            r = r + rgbw[row + 3u] * wx[3];
            acc = acc + r * wy[dy];
        }
        if ((p.c.z & 1u) != 0u) {
            v = max(f32(quantize(acc * p.f.y + p.f.x)) - p.f.x, 0.0);
        } else {
            v = acc * p.f.y;
        }
    }
    let n = lw * p.b.w;
    let at = p.e.w + n + i;
    let vw = v * p.f.z;
    // The unclipped colours' level: a colour under 0.9 of the pin counts; a
    // clipped one, or a native site without a sample, is -1e30 (none).
    var vo = -1.0e30;
    if ((inside || (p.c.z & 1u) != 0u) && v < 0.9 * p.g.w) { vo = vw; }
    if ((p.c.z & 16u) != 0u) {
        rgbw[at] = v;
        rgbw[at + n] = vw;
        rgbw[at + 2u * n] = vo;
    } else {
        rgbw[at] = max(rgbw[at], v);
        rgbw[at + n] = max(rgbw[at + n], vw);
        rgbw[at + 2u * n] = max(rgbw[at + 2u * n], vo);
    }
}

// The fused luma pixels' variance, as the engine's `fused_variance`, where
// either green was replaced (its weight in w1 or w2 above zero).
// a = (n, w1 plane (w2 follows), luma, var), f = (gain G1, read G1, gain G2,
// read G2), g = (ratio, 1 / ratio).
@compute @workgroup_size(256)
fn hl_variance(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    if (i >= p.a.x) { return; }
    let w1 = rgbw[p.a.y + i];
    let w2 = rgbw[p.a.y + p.a.x + i];
    if (!(w1 > 0.0 || w2 > 0.0)) { return; }
    let s = max(work[p.a.z + i], 0.0);
    let c = s * p.g.y;
    let kk = p.g.x * p.g.x;
    let base1 = p.f.x * s + p.f.y * p.f.y;
    let comp1 = p.f.x * c + p.f.y * p.f.y;
    let base2 = p.f.z * s + p.f.w * p.f.w;
    let comp2 = p.f.z * c + p.f.w * p.f.w;
    let keep1 = 1.0 - w1;
    let keep2 = 1.0 - w2;
    let v1 = keep1 * keep1 * base1 + w1 * w1 * (kk * comp1);
    let v2 = keep2 * keep2 * base2 + w2 * w2 * (kk * comp2);
    work[p.a.w + i] = 0.25 * (v1 + v2);
}

// ---- The glint layer (the engine's `glint_layer`, specular-subject GS3) ----
// Each plane's sum of w x at level 0, then the sum of w (`GpuFold::enable_glint`).
@group(0) @binding(11) var<storage, read_write> glint: array<f32>;

// One cell per invocation: band 0's energies summed over the cell's 3 x 3
// neighbourhood (edge clamped, row-major from the top left); by b.y: 0 times
// the scale; 1 divided by the same cells' noise variances summed the same way
// (`gl_var`; in f64, rounded once); 2 less kv times that sum, at least zero,
// times the scale. Then to the power, at most the cap
// (`glint_layer::cell_weights`).
// a = (energies in rgbw, cw, ch, dst in rgbw), b = (power, mode, variance cells
// in rgbw, 0), f = (scale, cap, kv).
@compute @workgroup_size(256)
fn gl_cells(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let c = gid(id, nwg);
    let cw = p.a.y; let ch = p.a.z;
    if (c >= cw * ch) { return; }
    let cx = i32(c % cw); let cy = i32(c / cw);
    let mode = p.b.y;
    let snr = mode != 0u;
    var s: f32 = 0.0;
    var vs: f32 = 0.0;
    for (var dy = -1; dy <= 1; dy = dy + 1) {
        let y = clampi(cy + dy, ch);
        for (var dx = -1; dx <= 1; dx = dx + 1) {
            let x = clampi(cx + dx, cw);
            s = s + rgbw[p.a.x + y * cw + x];
            if (snr) { vs = vs + rgbw[p.b.z + y * cw + x]; }
        }
    }
    var z = s * p.f.x;
    if (mode == 1u) {
        z = 0.0;
        if (vs > 0.0) { z = div(s, vs); }
    } else if (mode == 2u) {
        z = max(s - p.f.z * vs, 0.0) * p.f.x;
    }
    var v = z;
    for (var k = 1u; k < p.b.x; k = k + 1u) {
        v = v * z;
    }
    rgbw[p.a.w + c] = min(v, p.f.y);
}

// One level-0 pixel per invocation: the weight read bilinearly between cell
// centres (`glint_layer::weight_at`), added to the denominator, and times each
// plane as supplied to that plane's numerator.
// a = (cell weights in rgbw, cw, ch, planes), b = (w, h, plane 0 at level 0 in
// work, plane stride).
@compute @workgroup_size(256)
fn gl_accum(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    let w = p.b.x; let h = p.b.y;
    let n = w * h;
    if (i >= n) { return; }
    let x = i % w; let y = i / w;
    let cw = p.a.y; let ch = p.a.z;
    let fx = clamp((f32(x) - 3.5) * 0.125, 0.0, f32(cw - 1u));
    let x0 = u32(fx);
    let x1 = min(x0 + 1u, cw - 1u);
    let tx = fx - f32(x0);
    let fy = clamp((f32(y) - 3.5) * 0.125, 0.0, f32(ch - 1u));
    let y0 = u32(fy);
    let y1 = min(y0 + 1u, ch - 1u);
    let ty = fy - f32(y0);
    let a = rgbw[p.a.x + y0 * cw + x0];
    let b = rgbw[p.a.x + y0 * cw + x1];
    let c = rgbw[p.a.x + y1 * cw + x0];
    let d = rgbw[p.a.x + y1 * cw + x1];
    let top = a + (b - a) * tx;
    let bottom = c + (d - c) * tx;
    let wt = top + (bottom - top) * ty;
    let planes = p.a.w;
    let dn = planes * n + i;
    glint[dn] = glint[dn] + wt;
    for (var k = 0u; k < planes; k = k + 1u) {
        let o = k * n + i;
        glint[o] = glint[o] + wt * work[p.b.z + k * p.b.w + i];
    }
}

// One cell per invocation: the mean of the level-0 luma noise variance over
// the cell's 8 x 8 px, summed row-major in f32, times 1/64
// (`glint_layer::var_cells`).
// a = (variance in work, w, cw, dst in rgbw), b.x = ch.
@compute @workgroup_size(256)
fn gl_var(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let c = gid(id, nwg);
    let w = p.a.y; let cw = p.a.z; let ch = p.b.x;
    if (c >= cw * ch) { return; }
    let cx = c % cw; let cy = c / cw;
    var s: f32 = 0.0;
    for (var y = cy * 8u; y < cy * 8u + 8u; y = y + 1u) {
        let row = p.a.x + y * w + cx * 8u;
        for (var x = 0u; x < 8u; x = x + 1u) {
            s = s + work[row + x];
        }
    }
    rgbw[p.a.w + c] = s * 0.015625;
}

// The glint layer's lines (the engine's `glint_spare`): one pass of a 5 x 5 opening
// along one axis, the least or the greatest of five samples, cut off at the picture's
// edge. A sample that is not a number counts for nothing.
// a = (src, w, h, dst in rgbw), b = (down the columns, greatest, src in rgbw, 0).
@compute @workgroup_size(256)
fn gl_open(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    let w = p.a.y; let h = p.a.z;
    if (i >= w * h) { return; }
    let down = p.b.x != 0u;
    let at = select(i % w, i / w, down);
    let last = select(w, h, down) - 1u;
    let step = select(1u, w, down);
    let from_ = select(at - 2u, 0u, at < 2u);
    let to = min(at + 2u, last);
    let start = p.a.x + i - at * step;
    let greatest = p.b.y != 0u;
    var m = select(1.0e30, -1.0e30, greatest);
    for (var k = from_; k <= to; k = k + 1u) {
        let o = start + k * step;
        var v = 0.0;
        if (p.b.z != 0u) { v = rgbw[o]; } else { v = work[o]; }
        if (greatest) { if (v > m) { m = v; } } else { if (v < m) { m = v; } }
    }
    rgbw[p.a.w + i] = m;
}

// One level-0 pixel per invocation: what this shot shows of a thin lit thing
// (`glint_spare::strength`).
// a = (opening in rgbw, luma in work, variance in work, w * h),
// b = (dst in rgbw, 0, 0, 0), f = (floor squared, share).
@compute @workgroup_size(256)
fn gl_line(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    if (i >= p.a.w) { return; }
    let y = work[p.a.y + i];
    let top = y - rgbw[p.a.x + i];
    var s = 0.0;
    if (top > 0.0 && top >= p.f.y * y) {
        s = top - div(p.f.x * work[p.a.z + i], top);
        if (!(s > 0.0)) { s = 0.0; }
    }
    rgbw[p.b.x + i] = s;
}

// One level-0 pixel per invocation: the lines are kept (`glint_spare::Seen::add`). The
// shot that shows the most here leaves its strength and its green; the one that shows
// the most within the opening's reach leaves its strength and its three colours here.
// a = (strength in rgbw, the greatest within reach in rgbw, luma in work, w * h),
// b = (dst in glint, plane 0 in work, plane stride, 0).
@compute @workgroup_size(256)
fn gl_keep(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    let n = p.a.w;
    if (i >= n) { return; }
    let d = p.b.x + i;
    let y = work[p.a.z + i];
    let s = rgbw[p.a.x + i];
    if (s > glint[d]) {
        glint[d] = s;
        glint[d + n] = y;
    }
    let near = rgbw[p.a.y + i];
    if (near > glint[d + 2u * n]) {
        let q = p.b.y + i; let t = p.b.z;
        let r = 0.25 * (((work[q] + work[q + 6u * t]) + work[q + 8u * t]) + work[q + 10u * t]);
        let b = 0.25 * (((work[q + 3u * t] + work[q + 5u * t]) + work[q + 7u * t]) + work[q + 9u * t]);
        if (r > -1.0e30 && y > -1.0e30 && b > -1.0e30) {
            glint[d + 2u * n] = near;
            glint[d + 3u * n] = r;
            glint[d + 4u * n] = y;
            glint[d + 5u * n] = b;
        }
    }
}

// Lane gate-windows (windows-first): the member-1 plan's near-clip maxima
// (`GpuFold::member_plan_submit`). One tile per invocation: the largest
// sample of four level-0 planes (work) over the tile's core widened by the
// margin each way, clipped to the plane.
// a = (planes 0-3), b = (w, h, tile, margin), c = (tiles x, tiles y, dst in rgbw, 0).
@compute @workgroup_size(256)
fn tile_max(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let t = gid(id, nwg);
    let tx = p.c.x;
    if (t >= tx * p.c.y) { return; }
    let w = p.b.x; let h = p.b.y; let s = p.b.z; let m = p.b.w;
    let x0 = (t % tx) * s; let y0 = (t / tx) * s;
    let xa = select(x0 - m, 0u, x0 < m);
    let ya = select(y0 - m, 0u, y0 < m);
    let xb = min(x0 + s + m, w);
    let yb = min(y0 + s + m, h);
    var best: f32 = -3.0e38;
    for (var k = 0u; k < 4u; k = k + 1u) {
        let base = p.a[k];
        for (var y = ya; y < yb; y = y + 1u) {
            for (var x = xa; x < xb; x = x + 1u) {
                best = max(best, work[base + y * w + x]);
            }
        }
    }
    rgbw[p.c.z + t] = best;
}

// ---------------------------------------------------------------------------
// Relative evidence across planes (evidence-slots.rs, operand for operand):
// at the coarse levels a plane's weight and its weighted coefficients are kept
// once more, apart by its evidence at the finest level, and weighed when the
// greatest evidence of all planes is known. Off, the binding is a stand-in
// and none of these kernels runs.
//
// One level's region holds, for its n places: n greatest evidences (0 before
// the first plane, read as the least), then for each of 7 slots the sums of
// the weight and of each plane's coefficients, n of each. A node is the top
// bits of an evidence: two in each octave. The first six slots stand for the
// nodes from the one above the greatest evidence downwards; the last, the
// tail, for everything below.
// ---------------------------------------------------------------------------
@group(0) @binding(12) var<storage, read_write> rel: array<f32>;
const REL_SHIFT: u32 = 22u;
const REL_LIVE: u32 = 6u;
const REL_TAIL: u32 = 6u;
const REL_SLOTS: u32 = 7u;
const REL_LEAST: f32 = 0.0625;
const REL_TAIL_RATIO: f32 = 0.0625;

fn rel_node(n: u32) -> f32 { return bitcast<f32>(n << REL_SHIFT); }

fn rel_top(greatest: f32) -> u32 { return (bitcast<u32>(greatest) >> REL_SHIFT) + 1u; }

fn rel_in_tail(n: u32, top: u32) -> bool { return n + REL_LIVE <= top; }

fn rel_node_in(slot: u32, top: u32) -> u32 {
    return top - (top + REL_LIVE - slot) % REL_LIVE;
}

fn rel_sum(at: u32, n: u32, terms: u32, slot: u32, term: u32, i: u32) -> u32 {
    return at + (1u + slot * terms + term) * n + i;
}

// Raise place i's greatest evidence from `had` to `to`: the nodes that leave
// the window go into the tail.
fn rel_rise(at: u32, n: u32, terms: u32, i: u32, had: f32, to: f32) {
    let before = rel_top(had);
    let after = rel_top(to);
    rel[at + i] = to;
    if (before == after) { return; }
    for (var slot = 0u; slot < REL_LIVE; slot = slot + 1u) {
        if (!rel_in_tail(rel_node_in(slot, before), after)) { continue; }
        for (var term = 0u; term < terms; term = term + 1u) {
            let held = rel_sum(at, n, terms, slot, term, i);
            let tail = rel_sum(at, n, terms, REL_TAIL, term, i);
            rel[tail] = rel[tail] + rel[held];
            rel[held] = 0.0;
        }
    }
}

// ContrastFloor::evidence, operand for operand: a plane whose finest detail is
// faint beside its own light gives no evidence, nor does one without light.
fn rel_floor(e: f32, unit: f32, light: f32, least: f32, full: f32) -> f32 {
    if (light <= 0.0 || e <= 1.0) { return 0.0; }
    let l = max(light, 1.0);
    let none = least * l;
    let all = full * l;
    let detail = sqrt32((e - 1.0) * unit);
    if (detail <= none) { return 0.0; }
    if (detail >= all) { return e; }
    return e * div(detail - none, all - none);
}

// One plane of the stack at one level:
// a = (weight, evidence, n, colour planes), b = (region, first colour plane at
// this level in work, colour plane stride, only raise),
// c = (the plane's light, its luma noise variance), f = (the finest level's band
// gain, least noise unit, the contrast floor's two numbers); a second one of
// 0 is no contrast floor, and c is not read.
@compute @workgroup_size(256)
fn rel_add(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    let n = p.a.z;
    if (i >= n) { return; }
    let at = p.b.x;
    let terms = p.a.w + 1u;
    let had = max(rel[at + i], REL_LEAST);
    var e = work[p.a.y + i];
    if (p.f.w > 0.0) {
        let unit = max(p.f.x * max(work[p.c.y + i], 0.0), p.f.y);
        e = rel_floor(e, unit, work[p.c.x + i], p.f.z, p.f.w);
    }
    e = max(e, REL_LEAST);
    let greatest = max(had, e);
    rel_rise(at, n, terms, i, had, greatest);
    if (p.b.w != 0u) { return; }
    let top = rel_top(greatest);
    let node = bitcast<u32>(e) >> REL_SHIFT;
    let share = div(e - rel_node(node), rel_node(node + 1u) - rel_node(node));
    let w = work[p.a.x + i];
    for (var above = 0u; above < 2u; above = above + 1u) {
        var part = share;
        if (above == 0u) { part = 1.0 - share; }
        var slot = REL_TAIL;
        if (!rel_in_tail(node + above, top)) { slot = (node + above) % REL_LIVE; }
        let o = rel_sum(at, n, terms, slot, 0u, i);
        rel[o] = rel[o] + w * part;
        for (var c = 0u; c < p.a.w; c = c + 1u) {
            let x = w * div(work[p.b.y + c * p.b.z + i], 65536.0);
            let oc = o + (c + 1u) * n;
            rel[oc] = rel[oc] + x * part;
        }
    }
}

// The other half-stack's level, a copy of its region in work, joined to this
// one's: a = (region, copy, n, terms), b = (the first place copied, how many).
// What would leave the other's window goes through its tail, as raising it
// first would put it there.
@compute @workgroup_size(256)
fn rel_join(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let j = gid(id, nwg);
    let m = p.b.y;
    if (j >= m) { return; }
    let i = p.b.x + j;
    let n = p.a.z;
    let at = p.a.x;
    let src = p.a.y;
    let terms = p.a.w;
    let had = max(rel[at + i], REL_LEAST);
    let other = max(work[src + j], REL_LEAST);
    let greatest = max(had, other);
    rel_rise(at, n, terms, i, had, greatest);
    let theirs = rel_top(other);
    let top = rel_top(greatest);
    for (var term = 0u; term < terms; term = term + 1u) {
        var tail = work[rel_sum(src, m, terms, REL_TAIL, term, j)];
        for (var slot = 0u; slot < REL_LIVE; slot = slot + 1u) {
            let o = work[rel_sum(src, m, terms, slot, term, j)];
            if (rel_in_tail(rel_node_in(slot, theirs), top)) {
                tail = tail + o;
            } else {
                let mine = rel_sum(at, n, terms, slot, term, i);
                rel[mine] = rel[mine] + o;
            }
        }
        let mine = rel_sum(at, n, terms, REL_TAIL, term, i);
        rel[mine] = rel[mine] + tail;
    }
}

// Rule::gain: g = (r0, k, 0, 0), least the logarithm's lower bound.
fn rel_gain(ratio: f32, power: f32, r0: f32, least: f32) -> f32 {
    let l = pln(min(div(ratio, r0), 1.0));
    return pexp(max(power * l, least));
}

// `resolve` for a level under the rule:
// a = (num, den, usum, n) accumulator offsets and count,
// b = (out, blend, has blend, the plane's term), c = (region, terms, 0, 0),
// f = (1 / frames, noise floor, ramp start, ramp width),
// g = (r0, k, the logarithm's lower bound, the least scale).
@compute @workgroup_size(256)
fn rel_resolve(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    let n = p.a.w;
    if (i >= n) { return; }
    let at = p.c.x;
    let terms = p.c.y;
    var den = acc_ld(p.a.y + i);
    var num = acc_ld(p.a.x + i);
    let greatest = max(rel[at + i], REL_LEAST);
    let ramp = clamp(div(div(greatest, p.f.y) - p.f.z, p.f.w), 0.0, 1.0);
    let power = p.g.y * ramp;
    if (power > 0.0) {
        var scale = p.g.w;
        for (var slot = 0u; slot < REL_SLOTS; slot = slot + 1u) {
            scale = max(scale, rel[rel_sum(at, n, terms, slot, 0u, i)]);
        }
        let top = rel_top(greatest);
        den = 0.0;
        num = 0.0;
        for (var slot = 0u; slot < REL_SLOTS; slot = slot + 1u) {
            var ratio = REL_TAIL_RATIO;
            if (slot < REL_LIVE) { ratio = div(rel_node(rel_node_in(slot, top)), greatest); }
            let gain = rel_gain(ratio, power, p.g.x, p.g.z);
            den = den + gain * div(rel[rel_sum(at, n, terms, slot, 0u, i)], scale);
            num = num + gain * div(rel[rel_sum(at, n, terms, slot, p.b.w, i)], scale);
        }
    }
    let mean = acc_ld(p.a.z + i) * p.f.x;
    var o = mean;
    if (den > 0.0) {
        let sel = div(num, den) * 65536.0;
        o = sel;
        if (p.b.z != 0u) {
            let b = work[p.b.y + i];
            if (b < 1.0) { o = mean + b * (sel - mean); }
        }
    }
    work[p.b.x + i] = o;
}

// ---------------------------------------------------------------------------
// The second read of STREHL_PYRAMID_PITS (pyramid-pit-floors.rs, operand for
// operand; `pit-floors.rs` says where everything lies). The first read's
// accumulator holds its regions, so an offset is an accumulator's unless it is
// said to be in work; PIT_NONE is none.
// ---------------------------------------------------------------------------
const PIT_NONE: u32 = 0xffffffffu;
const PIT_NO_TOP: f32 = -1.0e9;

// A value of a region of the accumulator, or of work.
fn pit_ld(in_acc: bool, o: u32) -> f32 {
    if (in_acc) { return acc_ld(o); }
    return work[o];
}

// v * 2^k, exact while the result is an ordinary f64, for |k| up to 480.
fn pit_scaled(v: f64, k: i32) -> f64 {
    let q = k / 4;
    let s = pow2(q);
    return v * s * s * s * pow2(k - 3 * q);
}

// The exponent of a finite f32 over 0, subnormals too.
fn pit_exponent(x: f32) -> i32 {
    let e = i32((bitcast<u32>(x) >> 23u) & 0xffu);
    if (e != 0) { return e - 127; }
    return i32((bitcast<u32>(x * 16777216.0) >> 23u) & 0xffu) - 151;
}

// `Extremes::see`: the least and the greatest luma so far, and the noise there
// over the model's. a = (luma in work, variance in work, n, 0), b = (least, its
// times, greatest, its times), f = the green model (dark, gain).
@compute @workgroup_size(256)
fn pit_seen(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    if (i >= p.a.z) { return; }
    let l = work[p.a.x + i];
    let least = l < acc_ld(p.b.x + i);
    let most = l > acc_ld(p.b.z + i);
    if (!least && !most) { return; }
    let times = div(work[p.a.y + i], 0.5 * (p.f.x + p.f.y * max(l, 0.0)));
    if (least) {
        acc_st(p.b.x + i, l);
        acc_st(p.b.y + i, times);
    }
    if (most) {
        acc_st(p.b.z + i, l);
        acc_st(p.b.w + i, times);
    }
}

// a = (src in work, dst, n).
@compute @workgroup_size(256)
fn pit_put(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    if (i >= p.a.z) { return; }
    acc_st(p.a.y + i, work[p.a.x + i]);
}

fn pit_light(v: f32, pedestal: f32) -> f32 { return max(v, 0.0) + pedestal; }

// How badly a plane's light fits the first read's picture at one size:
// a = (the plane's green in work, the picture's, dst, n),
// f = (pedestal, allowance, width).
@compute @workgroup_size(256)
fn pit_misfit(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    if (i >= p.a.w) { return; }
    let own = pit_light(work[p.a.x + i], p.f.x);
    let now = pit_light(acc_ld(p.a.y + i), p.f.x);
    let a = pln(div(own, now));
    let over = div(max(a - p.f.y, 0.0), p.f.z);
    acc_st(p.a.z + i, over * over);
}

// What the haze rule holds of a plane at one level: a = (evidence, light, luma
// variance, all in work, n), b = (the level's greatest evidences in rel, the key's
// dst or PIT_NONE, the kept share's dst or PIT_NONE, 0), c = the noise floor and
// the logarithm's lower bound as bits, f = `rel_add`'s, g = the rule (r0, k, ramp
// start, ramp width).
@compute @workgroup_size(256)
fn pit_key(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    if (i >= p.a.w) { return; }
    let unit = max(p.f.x * max(work[p.a.z + i], 0.0), p.f.y);
    let held = rel_floor(work[p.a.x + i], unit, work[p.a.y + i], p.f.z, p.f.w);
    let greatest = max(rel[p.b.x + i], REL_LEAST);
    if (p.b.y != PIT_NONE) { acc_st(p.b.y + i, div(held, greatest)); }
    if (p.b.z == PIT_NONE) { return; }
    var kept = 1.0;
    let ramp = clamp(div(div(greatest, bitcast<f32>(p.c.x)) - p.g.z, p.g.w), 0.0, 1.0);
    let power = p.g.y * ramp;
    if (power > 0.0) {
        let top = rel_top(greatest);
        let e = max(held, REL_LEAST);
        let node = bitcast<u32>(e) >> REL_SHIFT;
        let share = div(e - rel_node(node), rel_node(node + 1u) - rel_node(node));
        var gains = vec2(0.0, 0.0);
        for (var above = 0u; above < 2u; above = above + 1u) {
            var ratio = REL_TAIL_RATIO;
            if (!rel_in_tail(node + above, top)) {
                let slot = (node + above) % REL_LIVE;
                ratio = div(rel_node(rel_node_in(slot, top)), greatest);
            }
            gains[above] = rel_gain(ratio, power, p.g.x, bitcast<f32>(p.c.y));
        }
        kept = (1.0 - share) * gains.x + share * gains.y;
    }
    acc_st(p.b.z + i, kept);
}

fn pit_tap(in_acc: bool, src: u32, sw: u32, row: u32, x: u32) -> f32 {
    let c = x / 2u;
    let base = src + row * sw;
    let right = pit_ld(in_acc, base + clampi(i32(c) + 1, sw));
    if (x % 2u == 0u) {
        return 0.125 * pit_ld(in_acc, base + clampi(i32(c) - 1, sw))
            + 0.75 * pit_ld(in_acc, base + c)
            + 0.125 * right;
    }
    return 0.5 * (pit_ld(in_acc, base + c) + right);
}

// `expand`, horizontal: a = (src, sw, sh, scratch), b = (dw, the source is an
// accumulator's).
@compute @workgroup_size(256)
fn pit_up_h(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    let dw = p.b.x;
    if (i >= dw * p.a.z) { return; }
    work[p.a.w + i] = pit_tap(p.b.y != 0u, p.a.x, p.a.y, i / dw, i % dw);
}

// `expand`, vertical, written: a = (scratch, dw, sh, dst in work), b.x = dh.
@compute @workgroup_size(256)
fn pit_up_v(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    let dw = p.a.y; let sh = p.a.z;
    if (i >= dw * p.b.x) { return; }
    let x = i % dw; let y = i / dw;
    let c = y / 2u;
    let s = p.a.x;
    let below = work[s + clampi(i32(c) + 1, sh) * dw + x];
    var e: f32;
    if (y % 2u == 0u) {
        e = 0.125 * work[s + clampi(i32(c) - 1, sh) * dw + x]
            + 0.75 * work[s + c * dw + x]
            + 0.125 * below;
    } else {
        e = 0.5 * (work[s + c * dw + x] + below);
    }
    work[p.a.w + i] = e;
}

// `PitRead::judge` at one level: a = (key, key or PIT_NONE, misfit, misfit, brought
// to this level in work), b = (the plane's green here, the picture's brought from
// the next size, or PIT_NONE where nothing excuses, the factor's dst, n),
// c.x = squarings of a key, f = (the keys' shares, pedestal, excuse).
@compute @workgroup_size(256)
fn pit_judge(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    if (i >= p.b.w) { return; }
    var factor = 1.0;
    for (var k = 0u; k < 2u; k = k + 1u) {
        if (p.a[k] == PIT_NONE) { continue; }
        var x = min(div(max(work[p.a[k] + i], 0.0), p.f[k]), 1.0);
        for (var s = 0u; s < p.c.x; s = s + 1u) { x = x * x; }
        factor = factor * x;
    }
    var fit = 0.0;
    fit = fit + max(work[p.a.z + i], 0.0);
    fit = fit + max(work[p.a.w + i], 0.0);
    if (p.b.y != PIT_NONE && fit > 0.0) {
        let darker = -pln(div(pit_light(acc_ld(p.b.x + i), p.f.z), acc_ld(p.b.y + i) + p.f.z));
        fit = fit * (1.0 - clamp(div(darker, p.f.w), 0.0, 1.0));
    }
    acc_st(p.b.z + i, factor * pexp(-min(fit, 60.0)));
}

// `PitRead::take` at one level: a = (weight, kept share or PIT_NONE, factor, n),
// b = (first colour plane at this level in work, stride, planes, stride of the
// sums), c = (first sum, sum of the weights, their power of two, best factor).
@compute @workgroup_size(256)
fn pit_take(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    if (i >= p.a.w) { return; }
    let w = acc_ld(p.a.x + i);
    var kept = 1.0;
    if (p.a.y != PIT_NONE) { kept = acc_ld(p.a.y + i); }
    let factor = acc_ld(p.a.z + i);
    let weight = f64(w) * f64(kept);
    // The greater by its bits: `max` flushes a subnormal factor, the processor keeps it.
    if (weight > f64(0.0)
        && (bitcast<u32>(factor) & 0x7fffffffu) > (bitcast<u32>(acc_ld(p.c.w + i)) & 0x7fffffffu)) {
        acc_st(p.c.w + i, factor);
    }
    let v = weight * f64(factor);
    var term = 0.0;
    var shift = 1.0;
    if (v > f64(0.0)) {
        var e = pit_exponent(w) + pit_exponent(kept) + pit_exponent(factor);
        let m = pit_scaled(v, -e);
        e = e + i32(m >= f64(2.0)) + i32(m >= f64(4.0)) + i32(m >= f64(8.0));
        var top = acc_ld(p.c.z + i);
        if (f32(e) > top) {
            shift = 0.0;
            if (top > PIT_NO_TOP && i32(top) - e > -160) {
                shift = f32(pit_scaled(f64(1.0), i32(top) - e));
            }
            top = f32(e);
            acc_st(p.c.z + i, top);
        }
        term = f32(pit_scaled(v, -i32(top)));
    }
    acc_st(p.c.y + i, acc_ld(p.c.y + i) * shift + term);
    for (var c = 0u; c < p.b.z; c = c + 1u) {
        let o = p.c.x + c * p.b.w + i;
        acc_st(o, acc_ld(o) * shift + term * work[p.b.x + c * p.b.y + i]);
    }
}

// A number of every bit of a plane as the fold takes it, so that a second read can
// be told from another plane: two sums of a mix of each site's values and its place,
// which no order of adding changes. a = (first colour plane in work, stride, planes,
// luma variance), b = (n, first of the two words of `stats`).
@compute @workgroup_size(256)
fn pit_number(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    if (i >= p.b.x) { return; }
    var h = vec2(0x811c9dc5u ^ (i * 0x9e3779b1u), 0x2f0b4c47u + i * 0x85ebca77u);
    for (var c = 0u; c <= p.a.z; c = c + 1u) {
        var v = bitcast<u32>(work[p.a.w + i]);
        if (c < p.a.z) { v = bitcast<u32>(work[p.a.x + c * p.a.y + i]); }
        h = (h ^ vec2(v, v)) * vec2(0xcc9e2d51u, 0x9e3779b1u);
        h = (h << vec2(13u, 17u)) | (h >> vec2(19u, 15u));
    }
    h = (h ^ (h >> vec2(16u, 15u))) * vec2(0x85ebca6bu, 0xc2b2ae35u);
    h = h ^ (h >> vec2(13u, 16u));
    atomicAdd(&stats[p.b.y], h.x);
    atomicAdd(&stats[p.b.y + 1u], h.y);
}
