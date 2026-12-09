//! `STREHL_PLACEMENT_FIELD`: each frame's local placement correction, from
//! this solve's own tile measurements (fix round 2026-12-09, placement lane;
//! `crates/strehl-cli/src/merge_cmd/placement-field.rs` consumes it).
//!
//! Per tile of the solve's grid, every kept measurement `(i, j)` there reads,
//! against the chosen placements, a residual `r_ij = d - pred_ij`. Where the
//! similarity is right locally it is noise; what remains is local
//! (`experiments/fixes-2026-12-09/placement.md`: on the scarab and the close
//! weevil it adds up along paths, `r(i, i+2) = r(i, i+1) + r(i+1, i+2)` with
//! slope 0.98-1.00, and persists from one plane to the next). So the tile's
//! residuals are integrated into per-frame offsets `u_k` with
//! `r_ij = u_j - u_i`, least squares over every direct pair of every span at
//! once (no chain), the gauge `u = 0` at the tile's own focus (the median
//! pair midpoint): the frames in focus there keep the map's placement and
//! their neighbours move onto them. Frames beyond a tile's measured range
//! hold the nearest measured frame's offset. Tiles without measurements take
//! the mean of their measured 4-neighbours, repeatedly, outward. Then one
//! separable `[1 2 1] / 4` pass over the nodes (edges held): a single tile's
//! offsets carry 0.2-0.3 px of measurement noise, and on held-out tiles one
//! pass keeps the vertical gain while trimming the horizontal noise
//! (`placement.md`, held-out table).
use super::*;
use strehl_core::align::LocalField;

/// A tile needs this many kept measurements for its own offsets.
const MIN_ROWS: usize = 6;
/// Ridge on the normal equations (their null space is the common offset,
/// which the gauge then sets).
const RIDGE: f64 = 1e-6;

/// One tile's offsets for every frame (`None` when the tile has too few
/// measurements or its system is singular).
fn tile_offsets(rows: &[(usize, usize, Cx)], n: usize) -> Option<Vec<Cx>> {
    if rows.len() < MIN_ROWS {
        return None;
    }
    let mut ks: Vec<usize> = rows.iter().flat_map(|r| [r.0, r.1]).collect();
    ks.sort_unstable();
    ks.dedup();
    let m = ks.len();
    let at = |k: usize| ks.binary_search(&k).expect("a measured frame");
    let mut nm = vec![0f64; m * m];
    let (mut bx, mut by) = (vec![0f64; m], vec![0f64; m]);
    for &(i, j, r) in rows {
        let (a, b) = (at(i), at(j));
        nm[a * m + a] += 1.0;
        nm[b * m + b] += 1.0;
        nm[a * m + b] -= 1.0;
        nm[b * m + a] -= 1.0;
        bx[b] += r.re;
        bx[a] -= r.re;
        by[b] += r.im;
        by[a] -= r.im;
    }
    for d in 0..m {
        nm[d * m + d] += RIDGE;
    }
    let ux = cholesky_solve(nm.clone(), bx, m)?;
    let uy = cholesky_solve(nm, by, m)?;
    let mut mids: Vec<f64> = rows.iter().map(|r| 0.5 * (r.0 + r.1) as f64).collect();
    let focus = quantile(&mut mids, 0.5);
    let interp = |v: &[f64], x: f64| -> f64 {
        let first = ks[0] as f64;
        let last = ks[m - 1] as f64;
        if x <= first {
            return v[0];
        }
        if x >= last {
            return v[m - 1];
        }
        let hi = ks.partition_point(|&k| (k as f64) < x);
        let (k0, k1) = (ks[hi - 1] as f64, ks[hi] as f64);
        let t = (x - k0) / (k1 - k0);
        v[hi - 1] + t * (v[hi] - v[hi - 1])
    };
    let (gx, gy) = (interp(&ux, focus), interp(&uy, focus));
    Some(
        (0..n)
            .map(|k| Cx::new(interp(&ux, k as f64) - gx, interp(&uy, k as f64) - gy))
            .collect(),
    )
}

/// Every frame's field from the solve's measurements against `placements`.
pub(crate) fn measure(
    meas: &[TileShift],
    keep: &[bool],
    placements: &[Option<Similarity>],
    geom: PlaneGeometry,
) -> Vec<Option<LocalField>> {
    let n = placements.len();
    let grid = Grid::of(geom);
    let (nx, ny) = (grid.nx, grid.ny);
    if nx < 2 || ny < 2 {
        return vec![None; n];
    }
    let mut by_tile: Vec<Vec<(usize, usize, Cx)>> = vec![Vec::new(); nx * ny];
    for (m, k) in meas.iter().zip(keep) {
        if !*k || m.tx >= nx || m.ty >= ny {
            continue;
        }
        let at = Cx::new(m.px, m.py);
        if let Some(pred) = predict(placements, m.i, m.j, at) {
            by_tile[m.ty * nx + m.tx].push((m.i, m.j, Cx::new(m.dx, m.dy) - pred));
        }
    }
    let mut nodes: Vec<Option<Vec<Cx>>> = by_tile.par_iter().map(|r| tile_offsets(r, n)).collect();
    // Fill outward: each pass gives an empty node the mean of its filled
    // 4-neighbours as they stood before the pass.
    if nodes.iter().any(Option::is_some) {
        while nodes.iter().any(Option::is_none) {
            let before = nodes.clone();
            for ty in 0..ny {
                for tx in 0..nx {
                    if before[ty * nx + tx].is_some() {
                        continue;
                    }
                    let nb: Vec<&Vec<Cx>> = [(0i64, 1i64), (0, -1), (1, 0), (-1, 0)]
                        .iter()
                        .filter_map(|&(dy, dx)| {
                            let (y, x) = (ty as i64 + dy, tx as i64 + dx);
                            (y >= 0 && x >= 0 && (y as usize) < ny && (x as usize) < nx)
                                .then(|| before[y as usize * nx + x as usize].as_ref())
                                .flatten()
                        })
                        .collect();
                    if !nb.is_empty() {
                        let c = nb.len() as f64;
                        nodes[ty * nx + tx] = Some(
                            (0..n)
                                .map(|k| {
                                    let s = nb.iter().fold(Cx::new(0.0, 0.0), |a, v| a + v[k]);
                                    Cx::new(s.re / c, s.im / c)
                                })
                                .collect(),
                        );
                    }
                }
            }
        }
    } else {
        return vec![None; n];
    }
    let nodes: Vec<Vec<Cx>> = smooth(
        nodes.into_iter().map(|v| v.expect("filled")).collect(),
        nx,
        ny,
    );
    let origin = grid.centre(0, 0, geom);
    (0..n)
        .map(|k| {
            placements[k]?;
            Some(LocalField {
                nx,
                ny,
                x0: origin.re as f32,
                y0: origin.im as f32,
                inv_step: (1.0 / TILE as f64) as f32,
                values: nodes
                    .iter()
                    .map(|v| [v[k].re as f32, v[k].im as f32])
                    .collect(),
            })
        })
        .collect()
}

/// One separable `[1 2 1] / 4` pass over the node grid, edges held.
fn smooth(nodes: Vec<Vec<Cx>>, nx: usize, ny: usize) -> Vec<Vec<Cx>> {
    let pass = |src: &[Vec<Cx>], along_x: bool| -> Vec<Vec<Cx>> {
        (0..nx * ny)
            .map(|at| {
                let (x, y) = (at % nx, at / nx);
                let (lo, hi) = if along_x {
                    (y * nx + x.saturating_sub(1), y * nx + (x + 1).min(nx - 1))
                } else {
                    (y.saturating_sub(1) * nx + x, (y + 1).min(ny - 1) * nx + x)
                };
                src[at]
                    .iter()
                    .zip(&src[lo])
                    .zip(&src[hi])
                    .map(|((c, l), h)| (*l + *c * Cx::new(2.0, 0.0) + *h) * Cx::new(0.25, 0.0))
                    .collect()
            })
            .collect()
    };
    let once = pass(&nodes, true);
    pass(&once, false)
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Rows of every span up to 4 over frames 0..n, read from known offsets.
    fn rows_from(u: &[Cx]) -> Vec<(usize, usize, Cx)> {
        let n = u.len();
        let mut rows = Vec::new();
        for s in 1..=4 {
            for i in 0..n - s {
                rows.push((i, i + s, u[i + s] - u[i]));
            }
        }
        rows
    }

    #[test]
    fn a_planted_offset_track_is_read_back_in_the_focus_gauge() {
        // a curved track, as the defocus offset is (rule 6: no straight plant)
        let u: Vec<Cx> = (0..12)
            .map(|k| {
                let d = k as f64 - 5.5;
                Cx::new(0.01 * d, -0.02 * d * d)
            })
            .collect();
        let got = tile_offsets(&rows_from(&u), 16).unwrap();
        // gauge: zero at the median midpoint (5.5 here, between frames 5 and 6)
        let at_focus = (u[5] + u[6]) * Cx::new(0.5, 0.0);
        for k in 0..12 {
            let want = u[k] - at_focus;
            assert!(
                (got[k] - want).abs() < 1e-5,
                "frame {k}: {:?} against {:?}",
                got[k],
                want
            );
        }
        // beyond the measured frames: held at the last one
        assert_eq!(got[15], got[11]);
    }

    #[test]
    fn smoothing_keeps_a_plane_and_holds_the_edges() {
        let (nx, ny) = (4, 3);
        let plane: Vec<Vec<Cx>> = (0..nx * ny)
            .map(|at| vec![Cx::new((at % nx) as f64, 0.5 * (at / nx) as f64)])
            .collect();
        let s = smooth(plane.clone(), nx, ny);
        // interior nodes of a linear field are unchanged
        assert!((s[nx + 1][0] - plane[nx + 1][0]).abs() < 1e-12);
        // a corner is pulled a quarter step inward on each axis
        assert!((s[0][0] - Cx::new(0.25, 0.125)).abs() < 1e-12);
    }

    #[test]
    fn too_few_rows_give_no_offsets() {
        let u = vec![Cx::new(0.0, 0.0); 8];
        let rows: Vec<_> = rows_from(&u).into_iter().take(MIN_ROWS - 1).collect();
        assert!(tile_offsets(&rows, 8).is_none());
    }
}
