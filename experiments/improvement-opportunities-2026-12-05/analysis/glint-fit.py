"""Turn glint tracks (glint-track.py) into lens measurements.

  python glint-fit.py <glints.npz> <out.json> [glints-rg.npz from glint-remeasure.py]

With the third argument the shape measurements come from the red-and-green re-measurement (blue
photosites carry almost no glint light on the green scarab); the per-colour wings still come from
the first file.

Per track a parabola in focus position is fitted to a size (variance, px^2, adaptive Gaussian
moments): size(z) = s0 + a (z - z0)^2. Geometric defocus makes the blur disc's diameter linear
in defocus, so its variance is quadratic. For a uniform disc of diameter D the adaptive moment
reads D^2 / 10.05 per axis (fixed point of the Gaussian-matched weight), so D = 3.17 sqrt(size).

Reported:
  * s0 distribution: the smallest glints bound the point spread of the short exposures.
  * a distribution: the growth of the disc per focus unit; its upper envelope is the full pupil
    (a glint from a nearly flat facet fills only part of the pupil and grows more slowly).
  * astigmatism: z0 of the radial size minus z0 of the tangential size, by field radius.
    Placebo: the same with a random axis per glint in place of the radial direction.
  * axial colour: z0 per colour lattice minus green, on defocused samples only (a single colour's
    lattice undersamples a glint in focus). Positive control: the 2026-11-28 survey read red
    about 3 to 3.5 planes (21 to 25 units) and blue 2 to 2.5 planes (14 to 18 units) past green.
  * in-focus shape: ellipticity and the direction of the long axis at best focus.
"""
import json
import sys

import numpy as np

d = np.load(sys.argv[1])
offs = d['offsets'].astype(np.float64)
focus = d['focus'].astype(np.float64)
step = float(np.median(np.diff(focus)))
z = offs * step                                   # focus units from the seed frame
shape = d['shape']
C = d['C'].astype(np.float64)                     # n, O, (yy, xx, yx), all sites, colour-normalised
ok = d['ok']
if len(sys.argv) > 3:
    d2 = np.load(sys.argv[3])
    C, ok = d2['C'].astype(np.float64), d2['ok'] & np.isfinite(d2['red'])[:, None]
Cc = d['Cc'].astype(np.float64)                   # n, O, colour, (yy, xx, yx)
okc = d['okc']
pos = d['pos']
frame = d['frame']
n = len(frame)
seed = d['seed'].astype(np.float64)
cy, cx = shape[0] / 2, shape[1] / 2
ry, rx = seed[:, 0] - cy, seed[:, 1] - cx
rad = np.hypot(ry, rx)
half_diag = np.hypot(cy, cx)
ey, ex = ry / np.maximum(rad, 1), rx / np.maximum(rad, 1)
rng = np.random.default_rng(11)


def parabola(s, m, top=30.0, need=6):
    """s (n,O) sizes, m (n,O) usable. -> s0, z0, a, good."""
    m = m & np.isfinite(s) & (s < top) & (s > 0)
    w = m.astype(np.float64)
    sv = np.where(m, s, 0)
    Z = np.stack([np.ones_like(z), z, z * z], 1)                  # O,3
    A = np.einsum('no,oi,oj->nij', w, Z, Z)
    b = np.einsum('no,oi->ni', w * sv, Z)
    cnt = m.sum(1)
    good = cnt >= need
    A[~good] = np.eye(3)
    try:
        sol = np.linalg.solve(A + 1e-9 * np.eye(3), b[..., None])[..., 0]
    except np.linalg.LinAlgError:
        sol = np.zeros((len(s), 3))
    c0, c1, c2 = sol[:, 0], sol[:, 1], sol[:, 2]
    with np.errstate(invalid='ignore', divide='ignore'):
        z0 = -c1 / (2 * c2)
        s0 = c0 - c1 * c1 / (4 * c2)
    zlo = np.where(m, z[None], np.inf).min(1)
    zhi = np.where(m, z[None], -np.inf).max(1)
    good &= (c2 > 1e-6) & (z0 > zlo) & (z0 < zhi) & np.isfinite(s0)
    res = np.where(m, s - (c0[:, None] + c1[:, None] * z[None] + c2[:, None] * z[None] ** 2), np.nan)
    rms = np.sqrt(np.nanmean(res ** 2, 1))
    return s0, z0, c2, good, rms


def q(v, ps=(1, 5, 25, 50, 75, 95)):
    v = v[np.isfinite(v)]
    return {'n': int(len(v)), **{'p%d' % p: round(float(np.percentile(v, p)), 4) for p in ps}} if len(v) else {'n': 0}


def med(v):
    v = v[np.isfinite(v)]
    if len(v) < 5:
        return {'n': int(len(v))}
    m = float(np.median(v))
    se = 1.4826 * float(np.median(np.abs(v - m))) / np.sqrt(len(v)) * 1.2533
    return {'n': int(len(v)), 'median': round(m, 3), 'se': round(se, 3)}


out = {'tracks': int(n), 'frame_step_units': step}
size = 0.5 * (C[:, :, 0] + C[:, :, 1])
s0, z0, a, good, rms = parabola(size, ok)
out['size_fit'] = {'fitted': int(good.sum()), 's0_px2': q(s0[good]), 'a_px2_per_unit2': q(a[good]),
                   'disc_px_per_unit': q(3.17 * np.sqrt(a[good])), 'fit_rms_px2': q(rms[good])}
# the smallest in-focus samples themselves (no fit): the best frame of each track
best = np.nanmin(np.where(ok, size, np.nan), 1)
out['smallest_sample_px2'] = q(best)
# compact tracks: small at best focus and well fitted
compact = good & (s0 < 3.0) & (s0 > 0.2) & (rms < 1.5)
out['compact_tracks'] = int(compact.sum())
out['compact'] = {'s0_px2': q(s0[compact]), 'disc_px_per_unit': q(3.17 * np.sqrt(a[compact])),
                  'seed_frames': q(frame[compact].astype(float), (5, 50, 95))}

# astigmatism in the radial / tangential frame, and the placebo with a random axis
def directional(uy, ux):
    c_r = uy ** 2 * C[:, :, 0].T + ux ** 2 * C[:, :, 1].T + 2 * uy * ux * C[:, :, 2].T
    c_t = ux ** 2 * C[:, :, 0].T + uy ** 2 * C[:, :, 1].T - 2 * uy * ux * C[:, :, 2].T
    r0, zr, ar, gr, _ = parabola(c_r.T, ok)
    t0, zt, at, gt, _ = parabola(c_t.T, ok)
    return zr - zt, gr & gt, r0, t0


dz, g2, r0, t0 = directional(ey, ex)
th = rng.uniform(0, np.pi, n)
dzp, g2p, _, _ = directional(np.sin(th), np.cos(th))
sel = good & (s0 < 8) & (rms < 2)
bins = [(0.0, 0.25), (0.25, 0.45), (0.45, 0.65), (0.65, 1.0)]
out['astigmatism_units_radial_minus_tangential'] = {
    'all': med(dz[sel & g2]), 'placebo_random_axis': med(dzp[sel & g2p]),
    'by_radius': [{'r_of_half_diagonal': b, **med(dz[sel & g2 & (rad / half_diag >= b[0]) & (rad / half_diag < b[1])]),
                   'placebo': med(dzp[sel & g2p & (rad / half_diag >= b[0]) & (rad / half_diag < b[1])])} for b in bins]}
# vertical against horizontal in the sensor frame (motion would be here, not in the radial frame)
vy0, zy, ay, gy, _ = parabola(C[:, :, 0], ok)
vx0, zx, ax, gx, _ = parabola(C[:, :, 1], ok)
out['vertical_minus_horizontal'] = {'z0_units': med((zy - zx)[sel & gy & gx]),
                                    's0_px2_vertical': med(vy0[sel & gy & gx]), 's0_px2_horizontal': med(vx0[sel & gy & gx]),
                                    's0_difference': med((vy0 - vx0)[sel & gy & gx])}

# axial colour from the defocused wings
cs = 0.5 * (Cc[:, :, :, 0] + Cc[:, :, :, 1])                       # n, O, colour
wing = okc.all(2) & (cs > 3.0).all(2) & (cs < 30).all(2)
fits = [parabola(cs[:, :, c], wing, need=5) for c in range(3)]
gc = fits[0][3] & fits[1][3] & fits[2][3]
out['axial_colour_units'] = {'red_minus_green': med((fits[0][1] - fits[1][1])[gc]),
                             'blue_minus_green': med((fits[2][1] - fits[1][1])[gc]),
                             'tracks': int(gc.sum()),
                             'red_minus_green_by_radius': [
                                 {'r': b, **med((fits[0][1] - fits[1][1])[gc & (rad / half_diag >= b[0]) & (rad / half_diag < b[1])])} for b in bins],
                             'blue_minus_green_by_radius': [
                                 {'r': b, **med((fits[2][1] - fits[1][1])[gc & (rad / half_diag >= b[0]) & (rad / half_diag < b[1])])} for b in bins]}
# growth per colour (diffraction and pupil are the same; a check that the lattices agree)
out['disc_px_per_unit_by_colour'] = {name: q(3.17 * np.sqrt(fits[c][2][gc]), (25, 50, 75)) for c, name in enumerate('RGB')}

# in-focus shape of compact glints at their best sampled frame
bi = np.nanargmin(np.where(ok, size, np.inf), 1)
Cb = C[np.arange(n), bi]
tr = Cb[:, 0] + Cb[:, 1]
df = np.hypot(Cb[:, 0] - Cb[:, 1], 2 * Cb[:, 2])
ell = df / np.maximum(tr, 1e-6)
ang = 0.5 * np.degrees(np.arctan2(2 * Cb[:, 2], Cb[:, 1] - Cb[:, 0]))    # 0 = long axis along x, 90 = along y
cm = compact & np.isfinite(ell)
hist, _ = np.histogram(np.mod(ang[cm], 180), bins=np.arange(0, 181, 30))
out['in_focus_shape'] = {'ellipticity': q(ell[cm]), 'long_axis_deg_histogram_30deg_bins_from_x': hist.tolist(),
                         'major_px2': q(0.5 * (tr + df)[cm]), 'minor_px2': q(0.5 * (tr - df)[cm]),
                         'yy_px2': q(Cb[cm, 0]), 'xx_px2': q(Cb[cm, 1])}
out['control'] = json.loads(str(d['control']))
json.dump(out, open(sys.argv[2], 'w'), indent=1)
print(json.dumps(out, indent=1))
