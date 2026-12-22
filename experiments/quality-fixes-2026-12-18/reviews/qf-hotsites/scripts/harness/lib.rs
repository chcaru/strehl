//! The code under review (strehl-core's hot_sites), callable from Python on frames of the reviewer's choice.
//! Frames are the active area only, u16 with black 512 included.
use std::slice::{from_raw_parts, from_raw_parts_mut};
use strehl_core::align::Cx;
use strehl_core::align::Similarity;
use strehl_core::hot_sites::{HotSites, Samples, Site, StandOut, recurring, stand_outs};
use strehl_core::noise::{Levels, NoiseModel};

const LEVELS: Levels = Levels { black: 512.0, white: 15360.0 };

fn noise() -> NoiseModel {
    strehl_core::profile::noise_model_for("ILCE-7CR", Some(100.0), LEVELS)
}

fn samples(data: &[u16], w: usize, h: usize) -> Samples<'_> {
    Samples { data, stride: w, x: 0, y: 0, width: w, height: h, black: 512.0 }
}

/// Sigma of the injected model, to compare with the reviewer's own.
#[unsafe(no_mangle)]
pub extern "C" fn hs_sigma(plane_x: usize, plane_y: usize, level: f32) -> f32 {
    noise().sigma(strehl_core::CfaPlane::rggb_at(plane_x, plane_y), level)
}

#[unsafe(no_mangle)]
pub unsafe extern "C" fn hs_stand_outs(
    f: *const *const u16, w: usize, h: usize, xy: *mut u32, es: *mut f32, cap: usize,
) -> usize {
    unsafe {
        let p = from_raw_parts(f, 4);
        let v = [0, 1, 2, 3].map(|i| samples(from_raw_parts(p[i], w * h), w, h));
        let out = stand_outs(&v, &noise());
        let xy = from_raw_parts_mut(xy, 2 * cap);
        let es = from_raw_parts_mut(es, 2 * cap);
        for (i, s) in out.iter().take(cap).enumerate() {
            xy[2 * i] = s.x;
            xy[2 * i + 1] = s.y;
            es[2 * i] = s.excess;
            es[2 * i + 1] = s.spread;
        }
        out.len()
    }
}

/// `place`: (a.re, a.im, b.re, b.im) of each group's placement, as the render's own `find` takes them.
/// `scale` multiplies the travel (1 as in the program, 0 for a picture that does not move).
#[unsafe(no_mangle)]
pub unsafe extern "C" fn hs_recurring(
    n: usize, counts: *const usize, xy: *const u32, es: *const f32, place: *const f64, w: usize, h: usize, scale: f64,
    out_xy: *mut u32, out: *mut f32, cap: usize, still: *mut usize,
) -> usize {
    unsafe {
        let counts = from_raw_parts(counts, n);
        let total: usize = counts.iter().sum();
        let (xy, es) = (from_raw_parts(xy, 2 * total), from_raw_parts(es, 2 * total));
        let mut at = 0;
        let lists: Vec<Vec<StandOut>> = counts
            .iter()
            .map(|c| {
                let l = (at..at + c)
                    .map(|i| StandOut { x: xy[2 * i], y: xy[2 * i + 1], excess: es[2 * i], spread: es[2 * i + 1] })
                    .collect();
                at += c;
                l
            })
            .collect();
        let pl = from_raw_parts(place, 4 * n);
        let back: Vec<Similarity> = (0..n)
            .map(|i| {
                Similarity { a: Cx::new(pl[4 * i], pl[4 * i + 1]), b: Cx::new(pl[4 * i + 2], pl[4 * i + 3]) }
                    .invert()
                    .unwrap()
            })
            .collect();
        let (cx, cy) = (w as f64 / 2.0 - 0.5, h as f64 / 2.0 - 0.5);
        let travel = |x: u32, y: u32, g: &[usize]| {
            let p = Cx::new((f64::from(x) - cx) / 2.0, (f64::from(y) - cy) / 2.0);
            let q: Vec<Cx> = g.iter().map(|g| back[*g].apply(p)).collect();
            let span = |f: fn(&Cx) -> f64| {
                q.iter().map(f).fold(f64::MIN, f64::max) - q.iter().map(f).fold(f64::MAX, f64::min)
            };
            (scale * 2.0 * span(|c| c.re).hypot(span(|c| c.im))) as f32
        };
        let (sites, s) = recurring(&lists, travel);
        *still = s;
        let (oxy, o) = (from_raw_parts_mut(out_xy, 2 * cap), from_raw_parts_mut(out, 3 * cap));
        for (i, s) in sites.iter().take(cap).enumerate() {
            oxy[2 * i] = s.x;
            oxy[2 * i + 1] = s.y;
            o[3 * i] = s.low;
            o[3 * i + 1] = s.high;
            o[3 * i + 2] = s.seen as f32;
        }
        sites.len()
    }
}

/// Repairs `frame` in place. `factor` NaN: the frame's own. Returns the factor used.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn hs_repair(
    frame: *mut u16, w: usize, h: usize, n: usize, xy: *const u32, lh: *const f32, factor: f32, changed: *mut usize,
) -> f32 {
    unsafe {
        let data = from_raw_parts_mut(frame, w * h);
        let (xy, lh) = (from_raw_parts(xy, 2 * n), from_raw_parts(lh, 2 * n));
        let sites = (0..n)
            .map(|i| Site { x: xy[2 * i], y: xy[2 * i + 1], low: lh[2 * i], high: lh[2 * i + 1], seen: 8 })
            .collect();
        let m = HotSites::new(w, h, sites, noise());
        let f = if factor.is_nan() { m.factor(&samples(data, w, h), 15360.0) } else { factor };
        let r = m.repair(data, |d| samples(d, w, h), 15360.0, f, None);
        *changed = r.changed;
        f
    }
}
