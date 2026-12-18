"""Lane qh-shadow, tests 2 and 6 (the review's repeat-set finding): how much of the finest band an average of groups
at one plane keeps, through the engine and registered locally, and why.

    python finest.py <render dir> <out.json>

Every reading is a signal transfer against ONE independent reference: the product's own group at 60 680 (pp41-off,
shot 40 minutes before the repeat set, so independent of every repeat-set group). For an arm X, on each 128 px tile
whose anchor (t12x-mean) is textured in 0.15-0.30 cycles/px (in focus at 60 680), both X and the reference are
registered onto the anchor locally (phase correlation on the tile's luminance, 1/20 px, Fourier shift: no
resampling loss), and the green cross-spectrum cross(X, ref) is summed per band over the tiles. X's transfer
relative to the median single group is the ratio of sums. The reference's own transfer, its noise and its content
difference cancel in the ratio; X's noise does not enter a cross with an independent reference.

Arms: the twelve single groups (g1..g6, g11..g16; g2 = p1a-mean, g3 = p1b-mean), each rendered alone: the engine
applies no warp to a lone frame (its reference), so no resampling. The engine's means (p6a-mean = groups 1-6,
p6b-mean = 11-16, p2a-mean = 2-3, t12x-mean) and default fold (p6b-def). This lane's means of the same singles,
each single registered locally onto the anchor by Fourier shift before averaging ('local-1-6', 'local-11-16'), and
the same singles shifted by the local registration but each through a Catmull-Rom resampling at the shift's
fractional phase ('cr-local-11-16': the engine's one resampling, emulated). Also, per single group, the residual of
its local shift field after a translation-and-scale fit over the tiles (what a per-frame similarity cannot follow).
"""
import json
import os
import sys

import numpy as np
from scipy.ndimage import map_coordinates

import shadow as S

R, out = sys.argv[1], sys.argv[2]
mp = lambda t: S.master(os.path.join(R, t, 'master.tiff'))  # noqa: E731
anchor = mp('t12x-mean')
ref = mp('pp41-off')
singles = {1: 'g1-off', 2: 'p1a-mean', 3: 'p1b-mean', 4: 'g4-off', 5: 'g5-off', 6: 'g6-off', 11: 'g11-off',
           12: 'g12-off', 13: 'g13-off', 14: 'g14-off', 15: 'g15-off', 16: 'g16-off'}
singles = {g: t for g, t in singles.items() if os.path.exists(os.path.join(R, t, 'master.tiff'))}
means = [t for t in ('p6a-mean', 'p6b-mean', 'p2a-mean', 't12x-mean', 'p6b-def', 'p1a-mean')
         if os.path.exists(os.path.join(R, t, 'master.tiff'))]
M = {t: mp(t) for t in list(singles.values()) + means}
B = [(0.05, 0.15), (0.15, 0.25), (0.25, 0.30), (0.30, 0.35), (0.35, 0.40), (0.40, 0.45)]
T = 128
MAXG = float(os.environ.get('QHS_MAXG', '0.6'))  # tiles with green over this (master units) left out; 0 keeps all
P = 24


def cr_weights(t):
    """Catmull-Rom (a = -0.5) taps for fractional phase t in [0, 1)."""
    a = -0.5
    x = np.array([1 + t, t, 1 - t, 2 - t])
    w = np.where(x <= 1, (a + 2) * x ** 3 - (a + 3) * x ** 2 + 1, a * x ** 3 - 5 * a * x ** 2 + 8 * a * x - 4 * a)
    return w / w.sum()


def cr_shift(img, dy, dx):
    """Shift by (dy, dx) with integer indexing plus separable Catmull-Rom at the fractional phase."""
    iy, ix = int(np.floor(dy)), int(np.floor(dx))
    fy, fx = dy - iy, dx - ix
    out = np.roll(np.roll(img, iy, 0), ix, 1)
    wy, wx = cr_weights(1 - fy if fy else 0.0), cr_weights(1 - fx if fx else 0.0)
    # content moves forward by the fraction: sample at x - f, taps at -2..+1 around floor(x - f)
    if fy:
        out = sum(w * np.roll(out, k, 0) for w, k in zip(wy, (2, 1, 0, -1)))
    if fx:
        out = sum(w * np.roll(out, k, 1) for w, k in zip(wx, (2, 1, 0, -1)))
    return out


def local(m, y, x, a_lum, oy=0, ox=0):
    c = S.crop(m, y - oy - P, x - ox - P, T + 2 * P)
    dy, dx = S.phase_corr(a_lum, S.lum(c[P:P + T, P:P + T]), up=20)
    g = S.fshift(c[..., 1], dy, dx)[P:P + T, P:P + T]
    return g, (dy, dx), c[..., 1]


tiles = []
for y in range(256, 6336 - 256 - T, T):
    for x in range(256, 9504 - 256 - T, T):
        a = S.lum(S.crop(anchor, y, x, T))
        if a.mean() < 0.02 or S.band_power(a, 0.15, 0.30) < 0.03 * a.mean() ** 2:
            continue
        if MAXG and S.crop(anchor, y - 8, x - 8, T + 16)[..., 1].max() > MAXG:
            continue  # near-clipped glints: their plateau differs between base-only and laddered renders
        tiles.append((y, x, a))
print('tiles', len(tiles), flush=True)
# the product's frame sits about 18 px from the repeat set's: one global offset for the reference first
gy, gx = S.phase_corr(S.lum(S.crop(anchor, 5300, 3600, 512)), S.lum(S.crop(ref, 5300, 3600, 512)), up=4)
gy, gx = int(round(gy)), int(round(gx))
print('reference offset', gy, gx, flush=True)
acc = {}
shifts = {g: [] for g in singles}
for (y, x, a) in tiles:
    if y - gy - P < 0 or x - gx - P < 0 or y - gy + T + P > 6336 or x - gx + T + P > 9504:
        continue
    r, _, _ = local(ref, y, x, a, gy, gx)
    loc = {}
    for g, t in singles.items():
        gl, sh, raw = local(M[t], y, x, a)
        loc[g] = (gl, sh, raw)
        shifts[g].append((y + T / 2, x + T / 2) + sh)
        for lo, hi in B:
            acc.setdefault(('single', g, lo), []).append(S.band_cross(gl, r, lo, hi))
    for t in means:
        gl, _, _ = local(M[t], y, x, a)
        for lo, hi in B:
            acc.setdefault(('mean', t, lo), []).append(S.band_cross(gl, r, lo, hi))
    for name, gs in (('local-1-6', [1, 2, 3, 4, 5, 6]), ('local-11-16', [11, 12, 13, 14, 15, 16])):
        gs = [g for g in gs if g in loc]
        if len(gs) < 3:
            continue
        avg = np.mean([loc[g][0] for g in gs], axis=0)
        for lo, hi in B:
            acc.setdefault(('mean', name, lo), []).append(S.band_cross(avg, r, lo, hi))
        if name == 'local-11-16':
            crs = []
            for g in gs:
                raw, (dy, dx) = loc[g][2], loc[g][1]
                crs.append(cr_shift(raw, dy, dx)[P:P + T, P:P + T])
            avg = np.mean(crs, axis=0)
            for lo, hi in B:
                acc.setdefault(('mean', 'cr-local-11-16', lo), []).append(S.band_cross(avg, r, lo, hi))
            # control: one single through the same Catmull-Rom shift at half a pixel extra
            raw, (dy, dx) = loc[gs[0]][2], loc[gs[0]][1]
            half = S.fshift(cr_shift(raw, dy + 0.5, dx + 0.5), -0.5, -0.5)[P:P + T, P:P + T]
            for lo, hi in B:
                acc.setdefault(('mean', 'control: one group, Catmull-Rom at phase 0.5', lo), []).append(
                    S.band_cross(half, r, lo, hi))
                acc.setdefault(('mean', 'control: that group, exact', lo), []).append(
                    S.band_cross(loc[gs[0]][0], r, lo, hi))
res = dict(tiles=len(tiles), bands=['%.2f-%.2f' % b for b in B])
sing = {g: [float(np.sum(acc[('single', g, lo)])) for lo, _ in B] for g in singles}
med = np.median(np.array(list(sing.values())), axis=0)
res['singles'] = {str(g): [round(v / m, 3) for v, m in zip(sing[g], med)] for g in sing}
res['means'] = {}
for t in sorted({k[1] for k in acc if k[0] == 'mean'}):
    v = [float(np.sum(acc[('mean', t, lo)])) for lo, _ in B]
    res['means'][t] = [round(a / m, 3) for a, m in zip(v, med)]
# residual of each single's local shift field after translation + scale (the engine's per-frame model)
res['shift_residual_px'] = {}
for g, pts in shifts.items():
    p = np.array(pts)
    A = np.c_[np.ones(len(p)), (p[:, 0] - 3168) / 1000, (p[:, 1] - 4752) / 1000]
    cy = np.linalg.lstsq(np.c_[A[:, 0], A[:, 1]], p[:, 2], rcond=None)[0]
    cx = np.linalg.lstsq(np.c_[A[:, 0], A[:, 2]], p[:, 3], rcond=None)[0]
    ry = p[:, 2] - np.c_[A[:, 0], A[:, 1]] @ cy
    rx = p[:, 3] - np.c_[A[:, 0], A[:, 2]] @ cx
    res['shift_residual_px'][str(g)] = dict(mean_shift=[round(float(np.median(p[:, 2])), 2),
                                                        round(float(np.median(p[:, 3])), 2)],
                                            residual_rms=round(float(np.sqrt(np.mean(ry ** 2 + rx ** 2))), 3),
                                            residual_p90=round(float(np.percentile(np.hypot(ry, rx), 90)), 3))
print(json.dumps(res, indent=1))
json.dump(res, open(out, 'w'), indent=1)
