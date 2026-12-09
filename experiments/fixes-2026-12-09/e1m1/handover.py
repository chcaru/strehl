"""E1: is the highlight fusion's hand-over clean at body scale? Compare a render whose base clips part
of the body (arm B: 0.4 s base, 1/10 s and 1/160 s rungs) with one that does not clip it there
(arm A: the same capture's 1/10 s group as base, 1/160 s its tier), both BT.709 linear masters
(pre-tone) of the same build.

  python handover.py <B master> <A master> <out.json> [--plant-step EPS] [--plant-seam EPS]
                     [--v-lo V --v-hi V] [--label L] [--tiles]

Method (quad resolution: each master box-averaged 2 x 2):
* A is registered onto B (per-tile phase correlation of band-passed green, an affine fitted robustly,
  cubic resampling), so both see the same subject point.
* Level coordinate v = 4 x A's green low-passed (Gaussian 2 quad px), 4 x 4 quad (8 x 8 photosite) max filter: B's base level the
  fusion's window max sees, in master units (B = 4 A where both are base). The hand-over is located in
  the data: where B and A use the same 1/10 s samples (above B's hand-over), their pixel-level log
  ratio loses B's own noise.
* Per bin of v: median level ratio R_c = B_c / A_c per quad pixel and channel,
  normalised by its median over the bins under v_lo; colour = R_R / R_G, R_B / R_G;
  sd of the quad-level log ratio about its local mean (LP Gaussian 3 quad px; noise of B against A); fine-energy ratio mean(HP_B^2/LP_B^2) /
  mean(HP_A^2/LP_A^2), HP = X - Gaussian(X, 1 quad px) (noise plus finest detail, B against A).
* Signed distance (quad px) to the hand-over contour (v = (v_lo + v_hi) / 2), the same quantities:
  a step shows as a change across 0, a seam as a bump at 0.
* Controls: --plant-step multiplies B by 1 + EPS smoothstep(v_lo, v_hi, v) (a ratio error at the
  hand-over: must read as a step of EPS); --plant-seam by 1 + EPS 4 w (1 - w) (must read as a bump).
* --tiles: per 256 photosite tile, contrast power of the full-resolution green in B1 0.06-0.15,
  B2 0.15-0.30, B3 0.30-0.50 cy/px (the audit's estimator: mean removed, Hann, divided by the window
  energy, samples and mean squared; auto power, i.e. signal + noise), B over A, by class (PLA / razor
  by the razor line x = 0.554 y + 4488 photosites; share of the tile above v_hi).
"""
import argparse
import json

import numpy as np
import tifffile
from scipy import ndimage
from skimage.registration import phase_cross_correlation

ap = argparse.ArgumentParser()
ap.add_argument('B')
ap.add_argument('A')
ap.add_argument('out')
ap.add_argument('--plant-step', type=float, default=0.0)
ap.add_argument('--plant-seam', type=float, default=0.0)
ap.add_argument('--v-lo', type=float, default=None)
ap.add_argument('--v-hi', type=float, default=None)
ap.add_argument('--label', default='')
ap.add_argument('--tiles', action='store_true')
ap.add_argument('--ratio', type=float, default=4.0)
ap.add_argument('--upper-max', type=float, default=None, help='top of the above-hand-over band (default v_lo x ratio x 0.85)')
a = ap.parse_args()


def quad(path):
    m = tifffile.memmap(path)
    H, W = m.shape[:2]
    out = np.zeros((H // 2, W // 2, 3), np.float32)
    for y0 in range(0, H, 512):
        blk = np.asarray(m[y0:y0 + 512], np.float32)
        out[y0 // 2:y0 // 2 + blk.shape[0] // 2] = blk.reshape(blk.shape[0] // 2, 2, W // 2, 2, 3).mean((1, 3))
    return out


B = quad(a.B)
A = quad(a.A)
h, w = B.shape[:2]

# --- register A onto B (affine, robust) ---
bp = lambda z: ndimage.gaussian_filter(z, 1.0) - ndimage.gaussian_filter(z, 6.0)  # noqa: E731
gB = bp(np.log1p(np.maximum(B[..., 1], 0) / max(np.median(B[..., 1]), 1e-6)))
gA = bp(np.log1p(np.maximum(A[..., 1], 0) / max(np.median(A[..., 1]), 1e-6)))
T = 256
hann = np.outer(np.hanning(T), np.hanning(T))
pts, sh = [], []
for y0 in range(64, h - T - 64, T):
    for x0 in range(64, w - T - 64, T):
        tb, ta = gB[y0:y0 + T, x0:x0 + T], gA[y0:y0 + T, x0:x0 + T]
        if tb.std() < 1e-3:
            continue
        s, err, _ = phase_cross_correlation(tb * hann, ta * hann, upsample_factor=20, normalization=None)
        pts.append((y0 + T / 2, x0 + T / 2))
        sh.append(s)
pts, sh = np.array(pts), np.array(sh)
X = np.c_[pts[:, 1], pts[:, 0], np.ones(len(pts))]
keep = np.ones(len(pts), bool)
for _ in range(4):
    cy = np.linalg.lstsq(X[keep], sh[keep, 0], rcond=None)[0]
    cx = np.linalg.lstsq(X[keep], sh[keep, 1], rcond=None)[0]
    res = np.hypot(sh[:, 0] - X @ cy, sh[:, 1] - X @ cx)
    keep = res < max(3 * np.median(res[keep]), 0.05)
reg = {'tiles': int(len(pts)), 'kept': int(keep.sum()), 'resid_median_quad_px': float(np.median(res[keep])),
       'shift_centre_quad_px': [float(np.array([w / 2, h / 2, 1]) @ cy), float(np.array([w / 2, h / 2, 1]) @ cx)],
       'cy': cy.tolist(), 'cx': cx.tolist()}
print('registration', json.dumps(reg), flush=True)
yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
# phase_cross_correlation(ref=B, moving=A) gives the shift that registers A onto B: B(p) = A(p - s)
sy = (cy[0] * xx + cy[1] * yy + cy[2]).astype(np.float32)
sx = (cx[0] * xx + cx[1] * yy + cx[2]).astype(np.float32)
Aw = np.stack([ndimage.map_coordinates(A[..., c], [yy - sy, xx - sx], order=3, mode='nearest') for c in range(3)], -1)
del A, yy, xx, sy, sx
edge = 16
valid = np.zeros((h, w), bool)
valid[edge:-edge, edge:-edge] = True

# v from A's green low-passed first (Gaussian 2 quad px): a coordinate taken from the same noisy pixels as the
# ratio selects A's noise (high-v bins pick A high, B / A low); the low-pass leaves the pixel's own noise
# about 4 % weight
v = a.ratio * ndimage.maximum_filter(ndimage.gaussian_filter(Aw[..., 1], 2.0), size=4)
v_lo, v_hi = a.v_lo, a.v_hi
if v_lo is not None and (a.plant_step or a.plant_seam):
    t = np.clip((v - v_lo) / (v_hi - v_lo), 0, 1)
    wgt = t * t * (3 - 2 * t)
    fac = 1 + a.plant_step * wgt + a.plant_seam * 4 * wgt * (1 - wgt)
    B *= fac[..., None]

LPs = 3.0
LB = np.stack([ndimage.gaussian_filter(B[..., c], LPs) for c in range(3)], -1)
LA = np.stack([ndimage.gaussian_filter(Aw[..., c], LPs) for c in range(3)], -1)
R = LB / np.maximum(LA, 1e-9)
lr = np.log(np.maximum(B[..., 1], 1e-9) / np.maximum(Aw[..., 1], 1e-9)) - np.log(np.maximum(R[..., 1], 1e-9))
# the level ratio itself is taken per quad pixel (medians over many pixels): a ratio of low-passed images
# dilutes a per-site step with its darker neighbours (a planted 3 % step read +0.6 % that way)
R = B / np.where(np.abs(Aw) > 1e-9, Aw, 1e-9)
HB = (B[..., 1] - ndimage.gaussian_filter(B[..., 1], 1.0)) ** 2 / np.maximum(LB[..., 1], 1e-9) ** 2
HA = (Aw[..., 1] - ndimage.gaussian_filter(Aw[..., 1], 1.0)) ** 2 / np.maximum(LA[..., 1], 1e-9) ** 2

# classes: PLA left of the razor's cutting edge (photosites x = 0.554 y + 4488), razor right of its bevel
qy, qx = np.mgrid[0:h, 0:w]
line = (0.554 * (2 * qy) + 4488) / 2
cls = {'pla': (qx < line - 75) & valid, 'razor': (qx > line + 150) & valid}
del qy, qx
lit = LA[..., 1] > np.percentile(LA[..., 1][valid], 5) * 4

pos = v[valid & lit]
edges = np.exp(np.linspace(np.log(np.percentile(pos, 0.05)), np.log(np.percentile(pos, 99.95)), 49))


def binned(mask):
    rows = []
    idx = np.digitize(v[mask], edges) - 1
    RR, RG, RB, L, hb, ha = R[..., 0][mask], R[..., 1][mask], R[..., 2][mask], lr[mask], HB[mask], HA[mask]
    for k in range(len(edges) - 1):
        s = idx == k
        n = int(s.sum())
        if n < 400:
            continue
        g = np.median(RG[s])
        mad = np.median(np.abs(L[s] - np.median(L[s]))) * 1.4826
        rows.append({'v': float(np.sqrt(edges[k] * edges[k + 1])), 'n': n, 'R_G': float(g),
                     'R_R/R_G': float(np.median(RR[s] / RG[s])), 'R_B/R_G': float(np.median(RB[s] / RG[s])),
                     'logratio_sd': float(mad), 'fine_B_over_A': float(hb[s].mean() / max(ha[s].mean(), 1e-30))})
    return rows


out = {'label': a.label, 'B': a.B, 'A': a.A, 'registration': reg, 'plant_step': a.plant_step,
       'plant_seam': a.plant_seam, 'v_lo': v_lo, 'v_hi': v_hi, 'classes': {}}
for name, m in cls.items():
    m = m & lit
    rows = binned(m)
    out['classes'][name] = {'pixels': int(m.sum()), 'bins': rows}
    if v_lo is not None:
        base = [r for r in rows if r['v'] < v_lo]
        norm = {k: float(np.median([r[k] for r in base])) for k in ('R_G', 'R_R/R_G', 'R_B/R_G')} if base else None
        out['classes'][name]['base_norm'] = norm
        # above-hand-over band (B on its 1/10 s rung, A on its own 1/10 s base): up to A's own hand-over
        up = [r for r in rows if v_hi * 1.1 < r['v'] < (a.upper_max or v_lo * a.ratio * 0.85)]
        mid = [r for r in rows if v_lo <= r['v'] <= v_hi]
        if norm:
            out['classes'][name]['step'] = {
                'base_bins': len(base), 'upper_bins': len(up), 'transition_bins': len(mid),
                'R_G_upper_over_base': float(np.median([r['R_G'] for r in up]) / norm['R_G']) if up else None,
                'R_G_transition_over_base': float(np.median([r['R_G'] for r in mid]) / norm['R_G']) if mid else None,
                'RR_upper_over_base': float(np.median([r['R_R/R_G'] for r in up]) / norm['R_R/R_G']) if up else None,
                'RB_upper_over_base': float(np.median([r['R_B/R_G'] for r in up]) / norm['R_B/R_G']) if up else None,
                'base_R_G_spread_p10_p90': [float(np.percentile([r['R_G'] / norm['R_G'] for r in base], q)) for q in (10, 90)],
            }
        # signed distance to the hand-over contour
        inside = v > 0.5 * (v_lo + v_hi)
        d = np.where(inside, ndimage.distance_transform_edt(inside), -ndimage.distance_transform_edt(~inside))
        prof = []
        for d0 in range(-12, 13):
            s = m & (np.abs(d - d0) < 0.5) if d0 != 0 else m & (np.abs(d) < 1.0)
            if s.sum() < 400:
                continue
            prof.append({'d': d0, 'n': int(s.sum()), 'R_G': float(np.median(R[..., 1][s]) / (norm['R_G'] if norm else 1)),
                         'R_R/R_G': float(np.median(R[..., 0][s] / R[..., 1][s])), 'R_B/R_G': float(np.median(R[..., 2][s] / R[..., 1][s])),
                         'logratio_sd': float(np.median(np.abs(lr[s] - np.median(lr[s]))) * 1.4826),
                         'fine_B_over_A': float(HB[s].mean() / max(HA[s].mean(), 1e-30))})
        out['classes'][name]['distance_profile'] = prof
        out['classes'][name]['share_above_v_hi'] = float((v[m] > v_hi).mean())
        out['classes'][name]['share_in_transition'] = float(((v[m] > v_lo) & (v[m] <= v_hi)).mean())

if a.tiles:
    BANDS = ((0.06, 0.15), (0.15, 0.30), (0.30, 0.50))
    Tt = 256
    hn = np.outer(np.hanning(Tt), np.hanning(Tt))
    WE = float((hn ** 2).sum())
    f = np.fft.fftfreq(Tt)
    fr = np.hypot(f[:, None], f[None, :])
    ax = (np.abs(f[:, None]) < 1.5 / Tt) | (np.abs(f[None, :]) < 1.5 / Tt)
    sel = [(fr >= lo) & (fr < hi) & ~ax for lo, hi in BANDS]
    mB, mA = tifffile.memmap(a.B), tifffile.memmap(a.A)
    vfull = v  # quad grid
    rows = []
    H2, W2 = mB.shape[:2]
    for j in range(H2 // Tt):
        sb = np.asarray(mB[j * Tt:(j + 1) * Tt, :, 1], np.float64)
        sa = np.asarray(mA[j * Tt:(j + 1) * Tt, :, 1], np.float64)
        for i in range(W2 // Tt):
            res = []
            for tile in (sb[:, i * Tt:(i + 1) * Tt], sa[:, i * Tt:(i + 1) * Tt]):
                mu = tile.mean()
                F = np.abs(np.fft.fft2((tile - mu) * hn)) ** 2 / (WE * Tt * Tt * max(mu, 1e-12) ** 2)
                res.append([float(F[s].sum()) for s in sel] + [mu])
            cyq, cxq = (j * Tt + Tt // 2) // 2, (i * Tt + Tt // 2) // 2
            vq = vfull[j * Tt // 2:(j + 1) * Tt // 2, i * Tt // 2:(i + 1) * Tt // 2]
            xline = 0.554 * (j * Tt + Tt / 2) + 4488
            c = 'pla' if i * Tt + Tt < xline - 150 else ('razor' if i * Tt > xline + 300 else 'edge')
            rows.append({'j': j, 'i': i, 'class': c, 'P_B': res[0][:3], 'P_A': res[1][:3], 'mean_B': res[0][3], 'mean_A': res[1][3],
                         'share_above_v_hi': float((vq > (v_hi or np.inf)).mean())})
    tiles = rows
    summ = {}
    for c in ('pla', 'razor'):
        for lo, hi, nm in ((0, 0.05, 'fused<5%'), (0.05, 0.5, 'fused 5-50%'), (0.5, 1.01, 'fused>50%')):
            tt = [t for t in tiles if t['class'] == c and lo <= t['share_above_v_hi'] < hi and t['mean_A'] > 0]
            if not tt:
                continue
            PB = np.array([t['P_B'] for t in tt])
            PA = np.array([t['P_A'] for t in tt])
            summ[c + ' ' + nm] = {'tiles': len(tt), 'amp_ratio_median': np.median(np.sqrt(PB / PA), 0).round(4).tolist(),
                                  'amp_ratio_pooled': np.sqrt(PB.sum(0) / PA.sum(0)).round(4).tolist()}
    out['tiles_summary'] = summ
    out['tiles'] = tiles
json.dump(out, open(a.out, 'w'), indent=1)
for name, c in out['classes'].items():
    print(name, c['pixels'], json.dumps(c.get('step')), 'share>v_hi', c.get('share_above_v_hi'))
if 'tiles_summary' in out:
    print(json.dumps(out['tiles_summary'], indent=0))
