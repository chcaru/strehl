"""Lane qh-shadow, test 2 (the review's question carried to the product): does the fused stack hold less fine signal
than its own best single group at the same place?

    python stack_vs_best.py <render dir> <out.json>

Anchor and the 'best single group': pp41-off, the product's group at 60 680 rendered alone (no warp, no
resampling). On 128 px tiles where it is textured in 0.15-0.30 cycles/px (in focus at 60 680), each arm is registered
onto it locally (phase correlation on the tile, Fourier shift) and its green cross-spectrum with an independent
reference, the repeat set's 6-group mean p6b-mean (shot 40 minutes later, registered the same way), is summed per
band. Arms, restoration off and base groups only unless said: pf-off (the stack, step 17, default fold), ho-off
(odd planes, holding 60 680), he-off (even planes, not holding it), cu-off (the product at default settings, the
highlight groups in), pp41 itself (1 by construction), and pp41 shifted by half a pixel through Catmull-Rom and
back exactly (the resampling's cost alone, the control).
"""
import json
import os
import sys

import numpy as np

import shadow as S
cr_shift = S.cr_shift

R, out = sys.argv[1], sys.argv[2]
mp = lambda p: S.master(p)  # noqa: E731
best = mp(os.path.join(R, 'pp41-off', 'master.tiff'))
refm = mp(os.path.join(R, 'p6b-mean', 'master.tiff'))
arms = {'pf-off (stack, step 17)': os.path.join(R, 'pf-off', 'master.tiff'),
        'ho-off (odd planes, step 34, holds 60 680)': os.path.join(R, 'ho-off', 'master.tiff'),
        'he-off (even planes, step 34, not 60 680)': os.path.join(R, 'he-off', 'master.tiff'),
        'cu-off (default settings, restoration off)': 'C:/strehl-scratch/impl/qh-compute/render/cu-off/master.tiff'}
for tag, label in (('pf-l3', 'pf-l3 (stack, Lanczos-3 resampler)'), ('pf-hm', 'pf-hm (stack, hard-max selection)')):
    if os.path.exists(os.path.join(R, tag, 'master.tiff')):
        arms[label] = os.path.join(R, tag, 'master.tiff')
for kv in filter(None, os.environ.get('QHS_EXTRA', '').split(';')):  # more arms: label=path;label=path
    k, v = kv.split('=', 1)
    arms[k] = v
M = {k: mp(p) for k, p in arms.items()}


def coarse(m, y, x):
    """Integer offset of m against the anchor at a tile, from a 256 px block around it (the stacks' coverage
    scale moves them up to about 30 px from the single group's frame)."""
    cy, cx = min(max(y - 64, 0), 6336 - 256), min(max(x - 64, 0), 9504 - 256)
    dy, dx = S.phase_corr(S.lum(S.crop(best, cy, cx, 256)), S.lum(S.crop(m, cy, cx, 256)), up=1)
    return dy, dx
B = [(0.05, 0.15), (0.15, 0.25), (0.25, 0.30), (0.30, 0.35), (0.35, 0.40), (0.40, 0.45)]
T, P = 128, 24
MAXG = float(os.environ.get('QHS_MAXG', '0.6'))  # tiles with green over this (master units) left out; 0 keeps all
# coarse offset of the repeat set's frame against the product's (about 18 px): one global estimate first
gy, gx = S.phase_corr(S.lum(S.crop(best, 5300, 3600, 512)), S.lum(S.crop(refm, 5300, 3600, 512)), up=4)
print('global offset of the reference', gy, gx, flush=True)


CLIPV = float(os.environ.get('QHS_CLIPV', '0'))  # >0: every panel clipped here (glints made alike in every arm)


def loc(m, y, x, a, oy=0.0, ox=0.0):
    iy, ix = int(round(oy)), int(round(ox))
    c = S.crop(m, y - iy - P, x - ix - P, T + 2 * P)
    if CLIPV:
        c = np.minimum(c, CLIPV)
    dy, dx = S.phase_corr(a, S.lum(c[P:P + T, P:P + T]), up=20)
    return S.fshift(c[..., 1], dy, dx)[P:P + T, P:P + T], c[..., 1], (dy, dx)


acc = {}
n = 0
for y in range(256, 6336 - 256 - T, T):
    for x in range(256, 9504 - 256 - T, T):
        a = S.lum(S.crop(best, y, x, T))
        if a.mean() < 0.02 or S.band_power(a, 0.15, 0.30) < 0.03 * a.mean() ** 2:
            continue
        if MAXG and S.crop(best, y - 8, x - 8, T + 16)[..., 1].max() > MAXG:
            continue  # near-clipped glints: their plateau differs between base-only and laddered renders
        try:
            r, _, _ = loc(refm, y, x, a, gy, gx)
        except Exception:
            continue
        n += 1
        bg = S.crop(best, y, x, T)[..., 1]
        rawb = S.crop(best, y - P, x - P, T + 2 * P)[..., 1]
        if CLIPV:
            bg, rawb = np.minimum(bg, CLIPV), np.minimum(rawb, CLIPV)
        half = S.fshift(cr_shift(rawb, 0.5, 0.5), -0.5, -0.5)[P:P + T, P:P + T]
        for lo, hi in B:
            acc.setdefault(('pp41 (best single group)', lo), []).append(S.band_cross(bg, r, lo, hi))
            acc.setdefault(('control: pp41 through Catmull-Rom at phase 0.5', lo), []).append(
                S.band_cross(half, r, lo, hi))
        for k, m in M.items():
            oy, ox = coarse(m, y, x)
            g, _, (dy, dx) = loc(m, y, x, a, oy, ox)
            acc.setdefault((k, 'resid'), []).append(float(np.hypot(dy, dx)))
            for lo, hi in B:
                acc.setdefault((k, lo), []).append(S.band_cross(g, r, lo, hi))
base = {lo: float(np.sum(acc[('pp41 (best single group)', lo)])) for lo, _ in B}
res = dict(tiles=n, bands=['%.2f-%.2f' % b for b in B], reference_offset=[gy, gx])
for k in sorted({k for k, _ in acc}):
    res[k] = [round(float(np.sum(acc[(k, lo)])) / base[lo], 3) for lo, _ in B]
    if (k, 'resid') in acc:
        res[k + ' | local refinement after the coarse field, px, median / p90'] = [
            round(float(np.median(acc[(k, 'resid')])), 3), round(float(np.percentile(acc[(k, 'resid')], 90)), 3)]
    print('%-50s %s' % (k, res[k]), flush=True)
json.dump(res, open(out, 'w'), indent=1)
