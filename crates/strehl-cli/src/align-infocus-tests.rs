//! Tests for the in-focus registration (GA). Each names the input that would
//! make it fail.

use super::*;

/// A smooth texture with energy in the fine band, exact under any shift.
fn texture(x: f64, y: f64) -> f32 {
    let mut v = 0.0;
    for (k, (fx, fy, ph)) in [
        (0.31, 0.07, 0.3),
        (-0.11, 0.27, 1.1),
        (0.19, -0.23, 2.0),
        (0.05, 0.36, 0.7),
        (0.41, 0.13, 2.9),
    ]
    .iter()
    .enumerate()
    {
        v += (1.0 + 0.2 * k as f64) * (fx * x + fy * y + ph).sin();
    }
    v as f32
}

fn geom(w: usize, h: usize) -> PlaneGeometry {
    PlaneGeometry {
        width: w,
        height: h,
    }
}

fn prepared_from(f: impl Fn(f64, f64) -> f32, g: PlaneGeometry) -> Prepared {
    let (w, h) = (g.width, g.height);
    let s: Vec<f32> = (0..w * h)
        .map(|k| f((k % w) as f64, (k / w) as f64))
        .collect();
    let fine = blur(&s, w, h, 1.0);
    let coarse = blur(&s, w, h, 3.0);
    let band: Vec<f32> = fine.iter().zip(&coarse).map(|(a, b)| a - b).collect();
    Prepared::from_band(band, g, Vec::new())
}

#[test]
fn blur_keeps_a_constant_and_the_kernel_sums_to_one() {
    let k = gaussian(3.0);
    assert!((k.iter().sum::<f32>() - 1.0).abs() < 1e-5);
    let src = vec![2.5f32; 37 * 23];
    let out = blur(&src, 37, 23, 6.0);
    assert!(out.iter().all(|v| (v - 2.5).abs() < 1e-4));
}

#[test]
fn dilation_reaches_exactly_the_radius() {
    let (w, h) = (31, 21);
    let mut m = vec![false; w * h];
    m[10 * w + 15] = true;
    let d = dilate(&m, w, h, 3);
    assert!(d[10 * w + 18] && d[13 * w + 12] && d[7 * w + 15]);
    assert!(!d[10 * w + 19] && !d[14 * w + 15] && !d[10 * w + 11]);
}

#[test]
fn a_planted_subpixel_shift_is_recovered() {
    // Failing input: a sign error in the update, or sampling the wrong frame,
    // reads -d or 0 instead of d.
    let g = geom(600, 420);
    let grid = Grid::of(g);
    assert_eq!((grid.nx, grid.ny), (3, 2));
    let d = (0.37, -0.61);
    let a = prepared_from(texture, g);
    let b = prepared_from(|x, y| texture(x - d.0, y - d.1), g);
    let (sw, sh) = survey_size(g);
    let mask = vec![true; sw * sh];
    for (tx, ty) in [(0, 0), (1, 1), (2, 0)] {
        let m = measure_tile(&a, &b, &mask, &mask, g, &grid, (tx, ty), (0, 1), Cx::ZERO)
            .expect("a textured tile measures");
        assert!(
            (m.dx - d.0).abs() < 0.01 && (m.dy - d.1).abs() < 0.01,
            "{m:?}"
        );
        assert!(m.last_step < 0.05);
    }
    // Started 1.5 px away it still converges (the ordinary map's error on the scarab).
    let m = measure_tile(
        &a,
        &b,
        &mask,
        &mask,
        g,
        &grid,
        (1, 0),
        (0, 1),
        Cx::new(1.5, -1.2),
    )
    .unwrap();
    assert!(
        (m.dx - d.0).abs() < 0.02 && (m.dy - d.1).abs() < 0.02,
        "{m:?}"
    );
}

#[test]
fn a_tile_with_nothing_in_focus_is_not_a_measurement() {
    let g = geom(600, 420);
    let grid = Grid::of(g);
    let a = prepared_from(texture, g);
    let (sw, sh) = survey_size(g);
    let none = vec![false; sw * sh];
    let all = vec![true; sw * sh];
    assert!(measure_tile(&a, &a, &none, &all, g, &grid, (0, 0), (0, 1), Cx::ZERO).is_none());
}

#[test]
fn a_stripe_measures_across_itself_only() {
    // Texture varying in x alone: the structure tensor's best direction is x.
    let g = geom(600, 420);
    let grid = Grid::of(g);
    let stripes = |x: f64, _y: f64| ((0.3 * x).sin() + 0.5 * (0.17 * x).sin()) as f32;
    let a = prepared_from(stripes, g);
    let b = prepared_from(|x, y| stripes(x - 0.4, y), g);
    let (sw, sh) = survey_size(g);
    let mask = vec![true; sw * sh];
    if let Some(m) = measure_tile(&a, &b, &mask, &mask, g, &grid, (1, 0), (0, 1), Cx::ZERO) {
        let (nx, ny) = m.best_direction();
        assert!(nx.abs() > 0.99 && ny.abs() < 0.1, "{m:?}");
        assert!((m.dx - 0.4).abs() < 0.02);
    }
}

/// Synthetic tile measurements from a known track. `along_bias` scales the
/// component of the true displacement along each tile's weak direction, as a
/// tile on a leg reads its along-leg shift (the aperture problem).
fn synthetic(
    n: usize,
    reference: usize,
    truth: &Track,
    along_bias: f64,
    noise: f64,
    anisotropic: bool,
) -> Vec<TileShift> {
    let mut rows = Vec::new();
    let mut seed = 12345u64;
    let mut rnd = || {
        seed = seed
            .wrapping_mul(6364136223846793005)
            .wrapping_add(1442695040888963407);
        ((seed >> 33) as f64 / (1u64 << 31) as f64) - 0.5
    };
    let p = truth.placements();
    let _ = reference;
    for s in [1usize, 2, 4, 8] {
        for i in 0..n.saturating_sub(s) {
            let j = i + s;
            for ty in 0..6 {
                for tx in 0..8 {
                    let px = (tx as f64 - 3.5) * 500.0;
                    let py = (ty as f64 - 2.5) * 500.0;
                    let at = Cx::new(px, py);
                    let d = predict(&p, i, j, at).unwrap();
                    // two tiles in three on a leg pointing at the centre (weak
                    // direction radial); the third isotropic body texture
                    let leg = tx % 3 != 0;
                    let r = px.hypot(py).max(1.0);
                    let (rx, ry) = (px / r, py / r);
                    let (cx, cy) = (-ry, rx); // strong: across the leg
                    let along = d.re * rx + d.im * ry;
                    let across = d.re * cx + d.im * cy;
                    let along_m = along * if leg { along_bias } else { 1.0 } + noise * 5.0 * rnd();
                    let across_m = across + noise * rnd();
                    let dx = along_m * rx + across_m * cx;
                    let dy = along_m * ry + across_m * cy;
                    // structure tensor: strong across (1), weak along (0.01)
                    let (ls, lw) = if anisotropic && leg {
                        (1.0, 0.01)
                    } else {
                        (1.0, 1.0)
                    };
                    let a11 = ls * cx * cx + lw * rx * rx;
                    let a12 = ls * cx * cy + lw * rx * ry;
                    let a22 = ls * cy * cy + lw * ry * ry;
                    rows.push(TileShift {
                        i,
                        j,
                        tx,
                        ty,
                        px,
                        py,
                        dx,
                        dy,
                        a11: a11 * 1e2,
                        a12: a12 * 1e2,
                        a22: a22 * 1e2,
                        wsum: 1e4,
                        resid: 1.0,
                        cover: 0.5,
                        last_step: 1e-4,
                        start_dx: dx,
                        start_dy: dy,
                    });
                }
            }
        }
    }
    rows
}

fn truth(n: usize, reference: usize) -> Track {
    let mut t = Track::identity(n);
    for k in 0..n {
        let u = k as f64 - reference as f64;
        t.g[k] = 60e-6 * u + 0.1e-6 * u * u;
        t.tx[k] = 0.02 * u;
        t.ty[k] = -0.01 * u;
    }
    t
}

#[test]
fn information_weighting_recovers_scale_that_an_equal_weight_fit_loses() {
    // The aperture problem: tiles on radial legs read their along-leg (scale)
    // component at 30 %; body tiles read it whole. Weighted by their structure
    // tensors the solve takes scale from the body tiles and recovers the rate;
    // weighted alike, it averages the legs in and reads the rate low.
    let (n, reference) = (30, 15);
    let tr = truth(n, reference);
    let t: Vec<f64> = (0..n).map(|k| k as f64).collect();
    let rate = |track: &Track| (track.g[n - 1] - track.g[0]) / (n - 1) as f64;
    let aniso = synthetic(n, reference, &tr, 0.3, 0.0, true);
    let keep = vec![true; aniso.len()];
    let rows = rows_of(&aniso, &keep, 1.0);
    let fitted = solve_track(&rows, n, reference, &t, false, Model::Track).unwrap();
    let iso = synthetic(n, reference, &tr, 0.3, 0.0, false);
    let rows_iso = rows_of(&iso, &keep, 1.0);
    let equal = solve_track(&rows_iso, n, reference, &t, false, Model::Track).unwrap();
    let want = rate(&tr);
    assert!(
        (rate(&fitted) - want).abs() < 0.15 * want,
        "weighted {} want {want}",
        rate(&fitted)
    );
    assert!(
        rate(&equal) < 0.7 * want,
        "equal weights {} want {want}",
        rate(&equal)
    );
}

#[test]
fn the_solve_recovers_a_planted_track_and_the_census_scores_it() {
    let (n, reference) = (40, 20);
    let tr = truth(n, reference);
    let t: Vec<f64> = (0..n).map(|k| k as f64).collect();
    let meas = synthetic(n, reference, &tr, 1.0, 0.02, true);
    let keep = vec![true; meas.len()];
    // kappa matched to the planted noise (the solve measures it from span 1)
    let rows = rows_of(&meas, &keep, 0.1);
    let fitted = solve_track(&rows, n, reference, &t, false, Model::Track).unwrap();
    // 8 ppm at the stack's ends is 0.02 px at the plane corner
    for k in 0..n {
        assert!(
            (fitted.g[k] - tr.g[k]).abs() < 8e-6,
            "g[{k}] {} vs {}",
            fitted.g[k],
            tr.g[k]
        );
        assert!((fitted.tx[k] - tr.tx[k]).abs() < 0.05);
    }
    // Without noise, on a track the priors do not penalise (no curvature), the
    // solve is exact: a check of its algebra (Jacobian signs, gauge, layout).
    let mut lin = tr.clone();
    for k in 0..n {
        lin.g[k] = 60e-6 * (k as f64 - reference as f64);
    }
    let clean = synthetic(n, reference, &lin, 1.0, 0.0, true);
    let exact = solve_track(
        &rows_of(&clean, &keep, 0.1),
        n,
        reference,
        &t,
        false,
        Model::Track,
    )
    .unwrap();
    for k in 0..n {
        assert!(
            (exact.g[k] - lin.g[k]).abs() < 1e-8,
            "clean g[{k}] {} vs {}",
            exact.g[k],
            lin.g[k]
        );
        assert!((exact.ty[k] - lin.ty[k]).abs() < 1e-5);
    }
    let good = census(&meas, &keep, &fitted.placements(), n);
    let mut wrong = tr.clone();
    for k in 0..n {
        wrong.g[k] = 0.0;
    }
    let bad = census(&meas, &keep, &wrong.placements(), n);
    assert!(good.score < 0.05, "{good:?}");
    // Two tiles in three are legs whose best direction is across them, where
    // a scale error does not show; the body tiles carry it into the tail.
    let p90 = |c: &Census| {
        c.cells
            .iter()
            .filter(|x| x.span == 8)
            .map(|x| x.p90)
            .fold(0.0, f64::max)
    };
    assert!(p90(&bad) > 10.0 * p90(&good), "{bad:?} vs {good:?}");
    // The poly model holds this smooth track as well.
    let poly = solve_track(&rows, n, reference, &t, false, Model::Poly).unwrap();
    assert!((poly.g[0] - tr.g[0]).abs() < 8e-6 && (poly.g[n - 1] - tr.g[n - 1]).abs() < 8e-6);
}

#[test]
fn a_census_plant_reads_back_in_the_planted_frame() {
    // GA0's planted control: shift frame k of a map by (+0.5, 0) and the
    // census of the edges touching k reads 0.5 worse along x-ish directions.
    let (n, reference) = (24, 12);
    let tr = truth(n, reference);
    let meas = synthetic(n, reference, &tr, 1.0, 0.0, true);
    let p = tr.placements();
    let mut planted = p.clone();
    if let Some(Some(s)) = planted.get_mut(5) {
        s.b = s.b + Cx::new(0.5, 0.0);
    }
    let one: Vec<TileShift> = meas
        .iter()
        .copied()
        .filter(|m| m.j - m.i == 1 && (m.i == 5 || m.j == 5))
        .collect();
    let k1 = vec![true; one.len()];
    let base = census(&one, &k1, &p, n);
    let moved = census(&one, &k1, &planted, n);
    assert!(base.span(1).unwrap() < 1e-6);
    let m = moved.span(1).unwrap();
    assert!(m > 0.1 && m <= 0.5 + 1e-9, "{m}");
}

#[test]
fn positions_are_normalised_to_the_median_step() {
    let p = [19475.0, 19482.0, 19489.0, 19503.0];
    let u = normalised_positions(Some(&p), 4);
    assert_eq!(u, vec![0.0, 1.0, 2.0, 4.0]);
    let down = [100.0, 90.0, 80.0];
    assert_eq!(normalised_positions(Some(&down), 3), vec![0.0, 1.0, 2.0]);
    assert_eq!(normalised_positions(None, 3), vec![0.0, 1.0, 2.0]);
    assert!((chebyshev(3, 0.5) - (4.0 * 0.125 - 1.5)).abs() < 1e-12);
}

#[test]
fn the_stabiliser_caps_and_has_unit_noise() {
    let st = Stabiliser {
        a: 0.5,
        b: 9.0,
        cap_dn: 1000.0,
        full_scale_dn: 15000.0,
        subject_median_dn: 100.0,
    };
    assert_eq!(st.apply(5000.0), st.apply(1000.0));
    // unit noise: ds/dL * sigma(L) = 1
    let l = 400.0f32;
    let ds = f64::from(st.apply(l + 0.5) - st.apply(l - 0.5));
    let sigma = (0.5 * 400.0 + 9.0f64).sqrt();
    assert!((ds * sigma - 1.0).abs() < 1e-3, "{}", ds * sigma);
}

// ---------------------------------------------------------------------------
// The first-built blur and tile fit, kept as references: the faster versions
// must give the same bits. Failing input: any change of summation order (a
// reordered tap loop, a pixel visited out of row order) or a sampled box
// that misses a neighbour the differences read.
// ---------------------------------------------------------------------------

/// The blur as first built (per-output horizontal loop): the reference.
fn reference_blur(src: &[f32], w: usize, h: usize, sigma: f64) -> Vec<f32> {
    let k = gaussian(sigma);
    let r = k.len() / 2;
    let mut tmp = vec![0f32; w * h];
    tmp.par_chunks_mut(w).enumerate().for_each(|(y, out)| {
        let row = &src[y * w..(y + 1) * w];
        for (x, o) in out.iter_mut().enumerate() {
            let mut acc = 0f32;
            if x >= r && x + r < w {
                let s = &row[x - r..=x + r];
                for (a, b) in s.iter().zip(&k) {
                    acc += a * b;
                }
            } else {
                for (t, kv) in k.iter().enumerate() {
                    let xx = (x + t).saturating_sub(r).min(w - 1);
                    acc += row[xx] * kv;
                }
            }
            *o = acc;
        }
    });
    let mut out = vec![0f32; w * h];
    out.par_chunks_mut(w).enumerate().for_each(|(y, o)| {
        for (t, kv) in k.iter().enumerate() {
            let yy = (y + t).saturating_sub(r).min(h - 1);
            let row = &tmp[yy * w..(yy + 1) * w];
            for (a, b) in o.iter_mut().zip(row) {
                *a += b * kv;
            }
        }
    });
    out
}

/// `src` sampled at `(x0 + c + dx, y0 + r + dy)` for a `TILE x TILE` tile,
/// Catmull-Rom, clamped borders.
fn reference_sample_shifted(
    src: &[f32],
    w: usize,
    h: usize,
    (x0, y0): (usize, usize),
    (dx, dy): (f64, f64),
    out: &mut [f32],
) {
    let ix = dx.floor();
    let iy = dy.floor();
    let wx = catmull_rom((dx - ix) as f32);
    let wy = catmull_rom((dy - iy) as f32);
    let (ix, iy) = (ix as isize, iy as isize);
    let clampx = |x: isize| x.clamp(0, w as isize - 1) as usize;
    let clampy = |y: isize| y.clamp(0, h as isize - 1) as usize;
    // horizontal pass over TILE + 3 rows
    let mut tmp = vec![0f32; (TILE + 3) * TILE];
    for rr in 0..TILE + 3 {
        let y = clampy(y0 as isize + iy + rr as isize - 1);
        let row = &src[y * w..(y + 1) * w];
        let base = x0 as isize + ix - 1;
        let t = &mut tmp[rr * TILE..(rr + 1) * TILE];
        if base >= 0 && (base + TILE as isize + 3) <= w as isize {
            let b = base as usize;
            for (c, o) in t.iter_mut().enumerate() {
                let s = &row[b + c..b + c + 4];
                *o = s[0] * wx[0] + s[1] * wx[1] + s[2] * wx[2] + s[3] * wx[3];
            }
        } else {
            for (c, o) in t.iter_mut().enumerate() {
                let mut acc = 0f32;
                for (n, wv) in wx.iter().enumerate() {
                    acc += row[clampx(base + c as isize + n as isize)] * wv;
                }
                *o = acc;
            }
        }
    }
    for r in 0..TILE {
        let o = &mut out[r * TILE..(r + 1) * TILE];
        o.fill(0.0);
        for (m, wv) in wy.iter().enumerate() {
            let t = &tmp[(r + m) * TILE..(r + m + 1) * TILE];
            for (a, b) in o.iter_mut().zip(t) {
                *a += b * wv;
            }
        }
    }
}

fn reference_gradients(t: &[f32], gx: &mut [f32], gy: &mut [f32]) {
    for r in 0..TILE {
        for c in 0..TILE {
            let i = r * TILE + c;
            let (l, rr) = (c.saturating_sub(1), (c + 1).min(TILE - 1));
            gx[i] = (t[r * TILE + rr] - t[r * TILE + l]) / (rr - l) as f32;
            let (u, d) = (r.saturating_sub(1), (r + 1).min(TILE - 1));
            gy[i] = (t[d * TILE + c] - t[u * TILE + c]) / (d - u) as f32;
        }
    }
}

/// The tile fit as first built (whole tile, fresh buffers): the reference.
#[allow(clippy::too_many_arguments)]
fn reference_measure_tile(
    a: &Prepared,
    b: &Prepared,
    mask_a: &[bool],
    mask_b: &[bool],
    geom: PlaneGeometry,
    grid: &Grid,
    (tx, ty): (usize, usize),
    (i, j): (usize, usize),
    start: Cx,
) -> Option<TileShift> {
    let (w, h) = (geom.width, geom.height);
    let (sw, _) = survey_size(geom);
    let x0 = grid.ox + tx * TILE;
    let y0 = grid.oy + ty * TILE;
    // weights and the reference tile
    let mut wt = vec![0f32; TILE * TILE];
    let mut bi = vec![0f32; TILE * TILE];
    let mut covered = 0usize;
    for r in 0..TILE {
        let y = y0 + r;
        let cr = (y / CELL).min(mask_a.len() / sw - 1);
        for c in 0..TILE {
            let x = x0 + c;
            let cc = (x / CELL).min(sw - 1);
            let both = mask_a[cr * sw + cc] && mask_b[cr * sw + cc];
            let k = r * TILE + c;
            bi[k] = a.band[y * w + x];
            if both {
                covered += 1;
                wt[k] = a.weight_at(x, y, w).min(b.weight_at(x, y, w));
            }
        }
    }
    let cover = covered as f64 / (TILE * TILE) as f64;
    if cover < MIN_COVER || wt.iter().all(|&v| v <= 0.0) {
        return None;
    }
    let mut gxa = vec![0f32; TILE * TILE];
    let mut gya = vec![0f32; TILE * TILE];
    reference_gradients(&bi, &mut gxa, &mut gya);
    let mut bs = vec![0f32; TILE * TILE];
    let mut gxb = vec![0f32; TILE * TILE];
    let mut gyb = vec![0f32; TILE * TILE];
    let (mut dx, mut dy) = (start.re, start.im);
    let mut last = f64::INFINITY;
    let mut sums = [0f64; 7];
    for it in 0..=LK_ITERS {
        reference_sample_shifted(&b.band, w, h, (x0, y0), (dx, dy), &mut bs);
        reference_gradients(&bs, &mut gxb, &mut gyb);
        sums = [0f64; 7];
        for k in 0..TILE * TILE {
            let wv = wt[k];
            if wv <= 0.0 {
                continue;
            }
            let gx = 0.5 * (gxa[k] + gxb[k]);
            let gy = 0.5 * (gya[k] + gyb[k]);
            let e = bi[k] - bs[k];
            let (wv, gx, gy, e) = (f64::from(wv), f64::from(gx), f64::from(gy), f64::from(e));
            sums[0] += wv * gx * gx;
            sums[1] += wv * gx * gy;
            sums[2] += wv * gy * gy;
            sums[3] += wv * gx * e;
            sums[4] += wv * gy * e;
            sums[5] += wv * e * e;
            sums[6] += wv;
        }
        if it == LK_ITERS {
            break;
        }
        let det = sums[0] * sums[2] - sums[1] * sums[1];
        if det.is_nan() || det <= 1e-12 {
            return None;
        }
        let sx = ((sums[2] * sums[3] - sums[1] * sums[4]) / det).clamp(-2.0, 2.0);
        let sy = ((sums[0] * sums[4] - sums[1] * sums[3]) / det).clamp(-2.0, 2.0);
        dx += sx;
        dy += sy;
        last = sx.hypot(sy);
        if last < 1e-3 {
            reference_sample_shifted(&b.band, w, h, (x0, y0), (dx, dy), &mut bs);
            reference_gradients(&bs, &mut gxb, &mut gyb);
            sums = [0f64; 7];
            for k in 0..TILE * TILE {
                let wv = wt[k];
                if wv <= 0.0 {
                    continue;
                }
                let gx = f64::from(0.5 * (gxa[k] + gxb[k]));
                let gy = f64::from(0.5 * (gya[k] + gyb[k]));
                let e = f64::from(bi[k] - bs[k]);
                let wv = f64::from(wv);
                sums[0] += wv * gx * gx;
                sums[1] += wv * gx * gy;
                sums[2] += wv * gy * gy;
                sums[5] += wv * e * e;
                sums[6] += wv;
            }
            break;
        }
    }
    if sums[6].is_nan() || sums[6] <= 0.0 || !dx.is_finite() || !dy.is_finite() {
        return None;
    }
    let p = grid.centre(tx, ty, geom);
    Some(TileShift {
        i,
        j,
        tx,
        ty,
        px: p.re,
        py: p.im,
        dx,
        dy,
        a11: sums[0],
        a12: sums[1],
        a22: sums[2],
        wsum: sums[6],
        resid: sums[5] / sums[6],
        cover,
        last_step: last,
        start_dx: start.re,
        start_dy: start.im,
    })
}

#[test]
fn the_blur_matches_its_reference_to_the_bit() {
    for (w, h, sigma) in [
        (37, 23, 6.0),
        (200, 9, 1.0),
        (13, 40, 3.0),
        (5, 7, 6.0),
        (38, 3, 6.0),
    ] {
        let src: Vec<f32> = (0..w * h)
            .map(|k| texture((k % w) as f64 * 1.3, (k / w) as f64 * 0.7) * 100.0)
            .collect();
        let a = blur(&src, w, h, sigma);
        let b = reference_blur(&src, w, h, sigma);
        assert!(
            a.iter().zip(&b).all(|(x, y)| x.to_bits() == y.to_bits()),
            "{w} x {h} sigma {sigma}"
        );
    }
}

#[test]
fn the_tile_fit_matches_its_reference_to_the_bit() {
    let g = geom(600, 420);
    let grid = Grid::of(g);
    let d = (0.37, -0.61);
    let a = prepared_from(texture, g);
    let mut b = prepared_from(|x, y| texture(x - d.0, y - d.1), g);
    // a glint hole in b's weights, and a frame-edge tile (clamped sampling)
    b.near = vec![false; 600 * 420];
    for y in 100..140 {
        for x in 250..300 {
            b.near[y * 600 + x] = true;
        }
    }
    let (sw, sh) = survey_size(g);
    let all = vec![true; sw * sh];
    // a sparse, ragged in-focus mask
    let ragged: Vec<bool> = (0..sw * sh)
        .map(|k| (k % sw > 30 && k % sw < 52 && (k / sw) % 3 != 0) || k % 17 == 0)
        .collect();
    let mut sc = TileScratch::new();
    let mut compared = 0;
    for mask in [&all, &ragged] {
        for (tx, ty) in [(0, 0), (1, 0), (2, 0), (0, 1), (1, 1), (2, 1)] {
            for start in [Cx::ZERO, Cx::new(1.5, -1.2), Cx::new(-40.0, 3.0)] {
                let fast = measure_tile_with(
                    &mut sc,
                    &a,
                    &b,
                    mask,
                    mask,
                    g,
                    &grid,
                    (tx, ty),
                    (0, 1),
                    start,
                    false,
                );
                let slow =
                    reference_measure_tile(&a, &b, mask, mask, g, &grid, (tx, ty), (0, 1), start);
                match (fast, slow) {
                    (None, None) => {}
                    (Some(f), Some(s)) => {
                        compared += 1;
                        for (x, y) in [
                            (f.dx, s.dx),
                            (f.dy, s.dy),
                            (f.a11, s.a11),
                            (f.a12, s.a12),
                            (f.a22, s.a22),
                            (f.wsum, s.wsum),
                            (f.resid, s.resid),
                            (f.cover, s.cover),
                            (f.last_step, s.last_step),
                        ] {
                            assert_eq!(x.to_bits(), y.to_bits(), "tile {tx},{ty} start {start:?}");
                        }
                    }
                    (f, s) => panic!("tile {tx},{ty}: {f:?} against {s:?}"),
                }
            }
        }
    }
    assert!(compared >= 20, "{compared}");
}

/// A6: with `shifted`, frame j's mask and glint weight are read where its
/// band is (the predicted sample in j). For a shift of whole cells that is
/// the same, to the bit, as the old reading of a frame j whose mask, energy
/// and glint holes were first moved into frame i's coordinates; and it is
/// not the old reading of frame j itself.
#[test]
fn frame_js_mask_is_read_where_its_band_is() {
    let g = geom(600, 420);
    let grid = Grid::of(g);
    let (w, h) = (600usize, 420usize);
    let (dx, dy) = (16isize, -8isize); // two cells right, one up
    let a = prepared_from(texture, g);
    let mut b = prepared_from(
        |x, y| texture(x - dx as f64, y - dy as f64) * (1.0 + 0.3 * (x * 0.01).sin() as f32),
        g,
    );
    b.near = vec![false; w * h];
    for y in 60..120 {
        for x in 300..360 {
            b.near[y * w + x] = true;
        }
    }
    let (sw, sh) = survey_size(g);
    let mask_b: Vec<bool> = (0..sw * sh).map(|k| (k % sw + k / sw) % 5 != 0).collect();
    // Frame j in frame i's coordinates: value at (x, y) is j's at (x+dx, y+dy).
    let moved = |v: &[bool], n: usize, m: usize, sx: isize, sy: isize| -> Vec<bool> {
        (0..n * m)
            .map(|k| {
                let (x, y) = ((k % n) as isize + sx, (k / n) as isize + sy);
                (0..n as isize).contains(&x)
                    && (0..m as isize).contains(&y)
                    && v[y as usize * n + x as usize]
            })
            .collect()
    };
    let q = QUARTER as isize;
    let b_in_i = Prepared {
        band: b.band.clone(),
        energy: (0..b.ew * b.eh)
            .map(|k| {
                let (x, y) = ((k % b.ew) as isize + dx / q, (k / b.ew) as isize + dy / q);
                if (0..b.ew as isize).contains(&x) && (0..b.eh as isize).contains(&y) {
                    b.energy[y as usize * b.ew + x as usize]
                } else {
                    0.0
                }
            })
            .collect(),
        ew: b.ew,
        eh: b.eh,
        near: moved(&b.near, w, h, dx, dy),
    };
    let mask_b_in_i = moved(&mask_b, sw, sh, dx / CELL as isize, dy / CELL as isize);
    let all = vec![true; sw * sh];
    let start = Cx::new(dx as f64, dy as f64);
    let mut sc = TileScratch::new();
    // Interior tiles only: at a frame edge the clamped read and the moved
    // copy differ by construction.
    for (tx, ty) in [(1, 0), (1, 1)] {
        let shifted = measure_tile_with(
            &mut sc,
            &a,
            &b,
            &all,
            &mask_b,
            g,
            &grid,
            (tx, ty),
            (0, 1),
            start,
            true,
        )
        .unwrap();
        let reference = measure_tile_with(
            &mut sc,
            &a,
            &b_in_i,
            &all,
            &mask_b_in_i,
            g,
            &grid,
            (tx, ty),
            (0, 1),
            start,
            false,
        )
        .unwrap();
        for (x, y) in [
            (shifted.dx, reference.dx),
            (shifted.dy, reference.dy),
            (shifted.wsum, reference.wsum),
            (shifted.resid, reference.resid),
            (shifted.cover, reference.cover),
        ] {
            assert_eq!(x.to_bits(), y.to_bits(), "tile {tx},{ty}");
        }
        let same = measure_tile_with(
            &mut sc,
            &a,
            &b,
            &all,
            &mask_b,
            g,
            &grid,
            (tx, ty),
            (0, 1),
            start,
            false,
        )
        .unwrap();
        assert_ne!(
            same.wsum.to_bits(),
            shifted.wsum.to_bits(),
            "tile {tx},{ty}"
        );
    }
}

/// Unit white noise, deterministic.
fn unit_noise(n: usize, seed: u64) -> Vec<f32> {
    let mut x = seed;
    let mut u = || {
        x = x
            .wrapping_mul(6364136223846793005)
            .wrapping_add(1442695040888963407);
        ((x >> 11) as f64 + 0.5) / (1u64 << 53) as f64
    };
    (0..n)
        .map(|_| ((-2.0 * u().ln()).sqrt() * (std::f64::consts::TAU * u()).cos()) as f32)
        .collect()
}

#[test]
fn the_noise_energy_is_what_unit_noise_leaves_in_the_band() {
    // Failing input: a kernel other than the band's (a missing square, the
    // wrong sigma, the 1-D sum) misses the measured energy by a factor.
    let (w, h) = (400, 400);
    let s = unit_noise(w * h, 7);
    let fine = blur(&s, w, h, 1.0);
    let coarse = blur(&s, w, h, 3.0);
    let mut sum = 0.0;
    let mut n = 0.0;
    for y in 20..h - 20 {
        for x in 20..w - 20 {
            let v = f64::from(fine[y * w + x] - coarse[y * w + x]);
            sum += v * v;
            n += 1.0;
        }
    }
    let measured = sum / n;
    let unit = noise_energy();
    assert!(
        (measured / unit - 1.0).abs() < 0.03,
        "{measured} against {unit}"
    );
}

#[test]
fn noise_alone_is_never_in_focus_and_texture_is() {
    // Failing input: without the floor, a plane of noise is its own best
    // through focus, so every cell of it is "in focus".
    let g = geom(400, 320);
    let (w, h) = (g.width, g.height);
    let st = Stabiliser {
        a: 1.0,
        b: 1.0,
        cap_dn: 1e9,
        full_scale_dn: 1e9,
        subject_median_dn: 1.0,
    };
    // planes in DN whose stabilised noise is unit: s = 2 sqrt(L + 1), so a
    // level L0 with noise sqrt(L0 + 1) DN
    let l0 = 400.0f32;
    let sd = (l0 + 1.0).sqrt();
    let plane = |tex: f32, seed: u64| -> Vec<f32> {
        unit_noise(w * h, seed)
            .iter()
            .enumerate()
            .map(|(k, n)| l0 + sd * n + tex * sd * texture((k % w) as f64, (k / w) as f64))
            .collect()
    };
    let mut sc = PrepScratch::default();
    let surveys: Vec<Vec<f32>> = [plane(0.0, 1), plane(0.0, 2), plane(3.0, 3)]
        .iter()
        .map(|p| survey_of_plane(p, g, &st, &mut sc))
        .collect();
    let ident = vec![Some(Similarity::IDENTITY); 3];
    let floor = DEFAULT_FLOOR * noise_energy();
    let noise_only = &surveys[..2];
    let (none, content) = in_focus_masks(noise_only, g, &ident[..2], DEFAULT_IN_FOCUS, floor);
    assert!(content < 0.01, "{content}");
    assert!(
        none.iter()
            .all(|m| m.iter().filter(|v| **v).count() < m.len() / 100)
    );
    let (old, _) = in_focus_masks(noise_only, g, &ident[..2], DEFAULT_IN_FOCUS, 0.0);
    assert!(old[0].iter().filter(|v| **v).count() > old[0].len() / 2);
    let (with, content) = in_focus_masks(&surveys, g, &ident, DEFAULT_IN_FOCUS, floor);
    assert!(content > 0.9, "{content}");
    assert!(with[2].iter().filter(|v| **v).count() > with[2].len() * 9 / 10);
}

#[test]
fn the_survey_samples_are_the_full_band_to_the_bit() {
    // Failing input: a sample position off by one, a kernel applied in another
    // order, or the border rule of the full blur not followed at the edges.
    let g = geom(203, 117);
    let (w, h) = (g.width, g.height);
    let st = Stabiliser {
        a: 1.0,
        b: 1.0,
        cap_dn: 900.0,
        full_scale_dn: 15000.0,
        subject_median_dn: 400.0,
    };
    let plane: Vec<f32> = (0..w * h)
        .map(|k| 400.0 + 60.0 * texture((k % w) as f64, (k / w) as f64))
        .collect();
    let mut sc = PrepScratch::default();
    let mut band = Vec::new();
    band_into(&plane, g, &st, &mut sc, &mut band);
    let rows: Vec<usize> = (0..h).step_by(3).collect();
    let cols: Vec<usize> = (0..w).step_by(5).chain([w - 1]).collect();
    let s = band_samples(&plane, g, &st, &mut sc, &rows, &cols);
    for (j, &y) in rows.iter().enumerate() {
        for (i, &x) in cols.iter().enumerate() {
            assert_eq!(
                s[j * cols.len() + i].to_bits(),
                band[y * w + x].to_bits(),
                "({x}, {y})"
            );
        }
    }
    // the cells' samples fall inside their cells
    let (r, c) = survey_positions(g);
    let (sw, sh) = survey_size(g);
    assert_eq!((r.len(), c.len()), (sh * 2, sw * 2));
    assert!(c.iter().enumerate().all(|(i, &x)| x / CELL == i / 2));
}
