"""PROTOTYPE (CPU fold only): STREHL_TMP_SITE_LIFT=haar|on|on-hh|on5|on-mc

Each colour's four site planes (0,0) (1,0) (0,1) (1,1) are folded as their quad mean LL and three
details LH (x), HL (y), HH (checker). The `on*` modes also subtract from the details the part LL's
own gradient predicts and add it back from the MERGED LL after the fold:
  on     LH -= (LL[X+1] - LL[X-1]) / 8, HL likewise along y
  on-hh  on, and HH -= (LL[X+1,Y+1] - LL[X-1,Y+1] - LL[X+1,Y-1] + LL[X-1,Y-1]) / 64
  on5    the 5-tap gradient (-LL[X+2] + 8 LL[X+1] - 8 LL[X-1] + LL[X-2]) / 48, and on-hh's HH
  on-mc  on, with the slope limited (monotonized central): 0 at an extremum, at most twice the
         smaller one-sided difference
`haar` is the placebo: the change of basis without the prediction. The fold is linear in the planes
for given weights, so it must give the baseline back.
The hull (input-range clamp) stays a statement about the site planes: bounds taken from the planes as
supplied, clamp applied after the lift is undone.

Apply:   python site-lift-prototype.py      (asserts every anchor; written against main f0f6f8eca)
Revert:  python patch-revert.py site-lift-prototype.py
A prototype for measurement only: it allocates twelve planes per frame and has no GPU path."""
import pathlib

ROOT = pathlib.Path(r'C:\dev\blog\death-of-software\projects\strehl\crates')


def edit(rel, pairs):
    p = ROOT / rel
    raw = p.read_bytes().decode('utf-8')
    crlf = '\r\n' in raw
    t = raw.replace('\r\n', '\n')
    for old, new, count in pairs:
        n = t.count(old)
        assert n == count, (rel, old[:70], n)
        t = t.replace(old, new)
    if crlf:
        t = t.replace('\n', '\r\n')
    p.write_bytes(t.encode('utf-8'))
    print('edited', rel)


edit('strehl-core/src/pyramid.rs', [
    ("""        assert_eq!(planes.len(), self.planes, "wrong number of planes");
        let n0 = self.sizes[0].pixels();
        assert_eq!(luma.len(), n0);
        assert_eq!(variance.len(), n0);
""",
     """        assert_eq!(planes.len(), self.planes, "wrong number of planes");
        let n0 = self.sizes[0].pixels();
        assert_eq!(luma.len(), n0);
        assert_eq!(variance.len(), n0);
        // PROTOTYPE `STREHL_TMP_SITE_LIFT`.
        let lifted: Option<Vec<Vec<f32>>> = (site_lift_mode() > 0 && planes.len() == 12)
            .then(|| site_lift_forward(planes, self.sizes[0], site_lift_mode()));
        let lifted_refs: Vec<&[f32]> = lifted
            .as_ref()
            .map(|s| s.iter().map(|v| v.as_slice()).collect())
            .unwrap_or_default();
        let observed_planes = planes;
        let planes: &[&[f32]] = if lifted.is_some() { &lifted_refs } else { planes };
""", 1),
    ("""                .zip(self.hi.par_iter_mut())
                .zip(planes.par_iter())
                .for_each(|((lo, hi), plane)| {
                    lo[..n0]""",
     """                .zip(self.hi.par_iter_mut())
                .zip(observed_planes.par_iter())
                .for_each(|((lo, hi), plane)| {
                    lo[..n0]""", 1),
    ("""                if self.cfg.hull.bounds() {
                    img.par_iter_mut()
                        .zip(&self.lo[c])
                        .zip(&self.hi[c])
                        .for_each(|((p, l), h)| *p = p.clamp(*l, *h));
                }
                #[cfg(feature = "m194h-pedestal-causality")]
                m194h::post_hull(c, &img);""",
     """                if self.cfg.hull.bounds() && !(site_lift_mode() > 0 && self.planes == 12) {
                    img.par_iter_mut()
                        .zip(&self.lo[c])
                        .zip(&self.hi[c])
                        .for_each(|((p, l), h)| *p = p.clamp(*l, *h));
                }
                #[cfg(feature = "m194h-pedestal-causality")]
                m194h::post_hull(c, &img);""", 1),
    ("""                img
            })
            .collect();
        (planes, report)
    }
""",
     """                img
            })
            .collect();
        let mut planes: Vec<Vec<f32>> = planes;
        if site_lift_mode() > 0 && self.planes == 12 {
            site_lift_inverse(&mut planes, self.sizes[0], site_lift_mode());
            // The hull is a statement about the observations: applied to the
            // site planes, against the bounds taken from the site planes.
            if self.cfg.hull.bounds() {
                for (c, img) in planes.iter_mut().enumerate() {
                    img.par_iter_mut()
                        .zip(&self.lo[c])
                        .zip(&self.hi[c])
                        .for_each(|((p, l), h)| *p = p.clamp(*l, *h));
                }
            }
        }
        (planes, report)
    }
""", 1),
    ("""/// Upper bound on [`MergeConfig::fallback_k`], so [`BandMerge::absorb`] can""",
     """/// PROTOTYPE `STREHL_TMP_SITE_LIFT`: 0 off, 1 `haar` (placebo), 2 `on`,
/// 3 `on-hh`, 4 `on5`, 5 `on-mc`.
fn site_lift_mode() -> u8 {
    match std::env::var("STREHL_TMP_SITE_LIFT").ok().as_deref() {
        Some("haar") => 1,
        Some("on") => 2,
        Some("on-hh") => 3,
        Some("on5") => 4,
        Some("on-mc") => 5,
        _ => 0,
    }
}

/// PROTOTYPE: per colour (red, green, blue), the plane at site `(0,0)`,
/// `(1,0)`, `(0,1)`, `(1,1)`: the four CFA planes, then the carried sites.
const SITE_LIFT_PLANES: [[usize; 4]; 3] = [[0, 6, 8, 10], [4, 1, 2, 11], [5, 7, 9, 3]];

/// PROTOTYPE: add `sign` times the details a smooth `ll` implies (indices
/// clamped at the edges).
fn site_lift_predict(
    ll: &[f32],
    lh: &mut [f32],
    hl: &mut [f32],
    hh: &mut [f32],
    w: usize,
    h: usize,
    sign: f32,
    mode: u8,
) {
    let mc = |a: f32, b: f32| {
        if a * b <= 0.0 {
            0.0
        } else {
            a.signum() * (2.0 * a.abs()).min(2.0 * b.abs()).min(0.5 * (a + b).abs())
        }
    };
    lh.par_chunks_mut(w)
        .zip(hl.par_chunks_mut(w))
        .zip(hh.par_chunks_mut(w))
        .enumerate()
        .for_each(|(y, ((rl, rh), rd))| {
            let at = |x: usize, y: usize| ll[y * w + x];
            let (ym, yp) = (y.saturating_sub(1), (y + 1).min(h - 1));
            let (ym2, yp2) = (y.saturating_sub(2), (y + 2).min(h - 1));
            for x in 0..w {
                let (xm, xp) = (x.saturating_sub(1), (x + 1).min(w - 1));
                let (xm2, xp2) = (x.saturating_sub(2), (x + 2).min(w - 1));
                // The gradient per quad along x and y.
                let (gx, gy) = match mode {
                    4 => (
                        (-at(xp2, y) + 8.0 * at(xp, y) - 8.0 * at(xm, y) + at(xm2, y)) / 12.0,
                        (-at(x, yp2) + 8.0 * at(x, yp) - 8.0 * at(x, ym) + at(x, ym2)) / 12.0,
                    ),
                    5 => (
                        mc(at(x, y) - at(xm, y), at(xp, y) - at(x, y)),
                        mc(at(x, y) - at(x, ym), at(x, yp) - at(x, y)),
                    ),
                    _ => (
                        0.5 * (at(xp, y) - at(xm, y)),
                        0.5 * (at(x, yp) - at(x, ym)),
                    ),
                };
                rl[x] += sign * 0.25 * gx;
                rh[x] += sign * 0.25 * gy;
                if mode == 3 || mode == 4 {
                    rd[x] += sign * (at(xp, yp) - at(xm, yp) - at(xp, ym) + at(xm, ym)) / 64.0;
                }
            }
        });
}

/// PROTOTYPE: the twelve site planes as `LL, LH, HL, HH` per colour, in the
/// slots of sites `(0,0), (1,0), (0,1), (1,1)`.
fn site_lift_forward(planes: &[&[f32]], size: LevelSize, mode: u8) -> Vec<Vec<f32>> {
    let (w, h) = (size.width, size.height);
    let n = w * h;
    let mut out: Vec<Vec<f32>> = (0..12).map(|_| Vec::new()).collect();
    for ch in SITE_LIFT_PLANES {
        let [a, b, c, d] = ch.map(|i| planes[i]);
        let mut ll = vec![0f32; n];
        let mut lh = vec![0f32; n];
        let mut hl = vec![0f32; n];
        let mut hh = vec![0f32; n];
        ll.par_iter_mut()
            .zip(lh.par_iter_mut())
            .zip(hl.par_iter_mut())
            .zip(hh.par_iter_mut())
            .enumerate()
            .for_each(|(i, (((ll, lh), hl), hh))| {
                let (a, b, c, d) = (a[i], b[i], c[i], d[i]);
                *ll = 0.25 * (a + b + c + d);
                *lh = 0.25 * (b + d - a - c);
                *hl = 0.25 * (c + d - a - b);
                *hh = 0.25 * (a + d - b - c);
            });
        if mode >= 2 {
            site_lift_predict(&ll, &mut lh, &mut hl, &mut hh, w, h, -1.0, mode);
        }
        out[ch[0]] = ll;
        out[ch[1]] = lh;
        out[ch[2]] = hl;
        out[ch[3]] = hh;
    }
    out
}

/// PROTOTYPE: [`site_lift_forward`] undone on the merged planes.
fn site_lift_inverse(planes: &mut [Vec<f32>], size: LevelSize, mode: u8) {
    let (w, h) = (size.width, size.height);
    for ch in SITE_LIFT_PLANES {
        let ll = std::mem::take(&mut planes[ch[0]]);
        let mut lh = std::mem::take(&mut planes[ch[1]]);
        let mut hl = std::mem::take(&mut planes[ch[2]]);
        let mut hh = std::mem::take(&mut planes[ch[3]]);
        if mode >= 2 {
            site_lift_predict(&ll, &mut lh, &mut hl, &mut hh, w, h, 1.0, mode);
        }
        let n = ll.len();
        let mut a = vec![0f32; n];
        let mut b = vec![0f32; n];
        let mut c = vec![0f32; n];
        let mut d = vec![0f32; n];
        a.par_iter_mut()
            .zip(b.par_iter_mut())
            .zip(c.par_iter_mut())
            .zip(d.par_iter_mut())
            .enumerate()
            .for_each(|(i, (((a, b), c), d))| {
                let (ll, lh, hl, hh) = (ll[i], lh[i], hl[i], hh[i]);
                *a = ll - lh - hl + hh;
                *b = ll + lh - hl - hh;
                *c = ll - lh + hl - hh;
                *d = ll + lh + hl + hh;
            });
        planes[ch[0]] = a;
        planes[ch[1]] = b;
        planes[ch[2]] = c;
        planes[ch[3]] = d;
    }
}

/// Upper bound on [`MergeConfig::fallback_k`], so [`BandMerge::absorb`] can""", 1),
])
