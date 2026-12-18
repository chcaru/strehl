"""Lane qh-shadow, test 6: what a group folded as one shot (its member 1 alone) costs where it is the sharpest
plane: groups 9 and 10 of the repeat set (the gate's fall-backs) against their four-shot neighbours 11 to 13, each
rendered alone (restoration off).

    python oneshot.py <render dir> <out.json>

Signal: as finest.py (green cross-spectrum with the product's own group at 60 680, pp41-off, an independent
reference, per 128 px textured tile after local registration), relative to the four-shot neighbours' median.
Noise: P(g - h) between two singles of the same kind after local registration, in 0.30-0.50 cycles/px on the
flattest half of the tiles, for one-shot (9 against 10) and four-shot (11 against 12) pairs; it holds residual
signal differences too, alike for both pairs.
"""
import json
import os
import sys

import numpy as np

import shadow as S

R, out = sys.argv[1], sys.argv[2]
mp = lambda t: S.master(os.path.join(R, t, 'master.tiff'))  # noqa: E731
anchor = mp('t12x-mean')
ref = mp('pp41-off')
G = {g: mp('g%d-off' % g) for g in (9, 10, 11, 12, 13)}
B = [(0.05, 0.15), (0.15, 0.25), (0.25, 0.30), (0.30, 0.35), (0.35, 0.40)]
T, P = 128, 24
gy, gx = S.phase_corr(S.lum(S.crop(anchor, 5300, 3600, 512)), S.lum(S.crop(ref, 5300, 3600, 512)), up=4)
gy, gx = int(round(gy)), int(round(gx))


def local(m, y, x, a, oy=0, ox=0):
    c = S.crop(m, y - oy - P, x - ox - P, T + 2 * P)
    dy, dx = S.phase_corr(a, S.lum(c[P:P + T, P:P + T]), up=5)
    return S.fshift(c[..., 1], dy, dx)[P:P + T, P:P + T]


acc, noise = {}, {'one-shot (9 - 10)': [], 'four-shot (11 - 12)': []}
tex = []
for y in range(256, 6336 - 256 - T, T):
    for x in range(256, 9504 - 256 - T, T):
        a = S.lum(S.crop(anchor, y, x, T))
        if a.mean() < 0.02:
            continue
        tr = S.band_power(a, 0.15, 0.30) / a.mean() ** 2
        loc = {g: local(m, y, x, a) for g, m in G.items()}
        if tr >= 0.03 and not (y - gy - P < 0 or x - gx - P < 0):
            r = local(ref, y, x, a, gy, gx)
            for g, v in loc.items():
                for lo, hi in B:
                    acc.setdefault((g, lo), []).append(S.band_cross(v, r, lo, hi))
        tex.append((tr, S.band_power(loc[9] - loc[10], 0.30, 0.50), S.band_power(loc[11] - loc[12], 0.30, 0.50)))
med = {lo: np.median([np.sum(acc[(g, lo)]) for g in (11, 12, 13)]) for lo, _ in B}
res = dict(tiles_textured=len(acc[(9, 0.05)]), bands=['%.2f-%.2f' % b for b in B])
for g in G:
    res['group %d %s' % (g, 'one-shot' if g in (9, 10) else 'four-shot')] = [
        round(float(np.sum(acc[(g, lo)]) / med[lo]), 3) for lo, _ in B]
t = np.array(tex)
flat = t[t[:, 0] <= np.median(t[:, 0])]
res['noise power 0.30-0.50, flatter half, one-shot pair over four-shot pair'] = round(
    float(np.median(flat[:, 1]) / np.median(flat[:, 2])), 3)
print(json.dumps(res, indent=1))
json.dump(res, open(out, 'w'), indent=1)
