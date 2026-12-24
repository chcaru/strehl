// "Less glare" or "more fire", one number. Near the surface the planes with the least light (POWER below 0) or the most (above 0)
// have the say. The mirror light of a glint spreads over a wide disc a few planes away; the skin beneath hardly changes.
// NEEDS ONE THING THE PORT DOES NOT HAVE: lit(h), this plane's own light at this level (its low-pass, green), inside vote and share.
const POWER: f32 = -3.0;
const REACH: f32 = 14.0;
fn near(h: Here) -> f32 { let d = (f32(h.plane) - field(SURFACE, 0u, 0u, h.x, h.y)) / REACH; return exp(-0.5 * d * d); }
fn vote(h: Here, w: f32, detail: f32) -> f32 { return pow(w, 0.4) * near(h) * pow(max(lit(h), 5.0) / 200.0, POWER); }
fn share(h: Here) -> f32 { return near(h) * pow(max(lit(h), 5.0) / 200.0, POWER); }     // needs to be normalised by its own sum
