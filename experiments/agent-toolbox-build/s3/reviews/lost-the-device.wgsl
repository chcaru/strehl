alias A = array<f32, 1024>;
fn bounds(h: Here) -> vec2f {
let k = u32(h.x) % 1024u; var s = h.y;
var t0: A; t0[k] = s; s += t0[(k + 7u) % 1024u];
var t1: A; t1[k] = s; s += t1[(k + 7u) % 1024u];
var t2: A; t2[k] = s; s += t2[(k + 7u) % 1024u];
var t3: A; t3[k] = s; s += t3[(k + 7u) % 1024u];
var t4: A; t4[k] = s; s += t4[(k + 7u) % 1024u];
var t5: A; t5[k] = s; s += t5[(k + 7u) % 1024u];
var t6: A; t6[k] = s; s += t6[(k + 7u) % 1024u];
var t7: A; t7[k] = s; s += t7[(k + 7u) % 1024u];
if s > 1e9 { return vec2f(0.0); }
return vec2f(1.0);
}
