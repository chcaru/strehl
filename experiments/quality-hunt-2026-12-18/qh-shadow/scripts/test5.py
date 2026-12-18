"""Lane qh-shadow, test 5: the restoration in linear light (STREHL_RESTORE_DOMAIN=linear, this lane's switch) against
today's square-root domain, each over the unrestored master of the same capture.

    python test5.py <unrestored> <lead1 class json> <out.json> <name=restored master> ...

Same tiles and classes as qh-compute's entry 01 / 02 (lead1-cu.json, 256 px tiles classed on the unrestored master).
Readings per arm, median over a class's tiles:
- level: tile mean restored / unrestored, R / G / B (entry 02's reading);
- delivered amplitude, green, by band, sqrt(P restored / P unrestored): 0.06-0.15, 0.15-0.30, 0.30-0.43 (detail) and
  0.45-0.50 (past the optical cutoff: noise only, so its gain is what the arm does to noise; qh-compute N4: a
  reading of the noise level, not its spectral shape);
- the ring beside glints (qh-compute glint_ring.py's rule, R3 reading 2): over the whole frame in 512 px blocks,
  glint cores where unrestored green is at least 16 x its 31 px median; the annulus 3-8 px outside; share of
  annulus samples whose restored green is under half the unrestored, and the median and 10th percentile ratio.
Controls: the unrestored master against itself reads 1 everywhere (run); the level reading is fooled by any glint
inside a tile (glints are carried unfiltered in both arms, so they bias both alike).
"""
import json
import sys

import numpy as np
from scipy.ndimage import distance_transform_edt, median_filter

import shadow as S

off = S.master(sys.argv[1])
cls = json.load(open(sys.argv[2]))['class_tiles']
out = sys.argv[3]
arms = [a.split('=', 1) for a in sys.argv[4:]]
arms = [('control-self', sys.argv[1])] + arms
M = {n: S.master(p) for n, p in arms}
BANDS = [(0.06, 0.15), (0.15, 0.30), (0.30, 0.43), (0.45, 0.50)]
res = {}
for n in M:
    r = {}
    for c, tl in cls.items():
        lv, amp = [], []
        for (y, x) in tl:
            a = S.crop(M[n], y, x, 256)
            b = S.crop(off, y, x, 256)
            lv.append(a.reshape(-1, 3).mean(0) / np.maximum(b.reshape(-1, 3).mean(0), 1e-12))
            amp.append([np.sqrt(S.band_power(a[..., 1], lo, hi) / max(S.band_power(b[..., 1], lo, hi), 1e-30))
                        for lo, hi in BANDS])
        r[c] = dict(n=len(tl), level_RGB=np.round(np.median(lv, axis=0), 4).tolist(),
                    level_RGB_p10_p90=np.round(np.percentile(lv, [10, 90], axis=0), 4).tolist(),
                    green_amp_by_band=np.round(np.median(amp, axis=0), 3).tolist())
    res[n] = r
    print(n, json.dumps({c: (v['level_RGB'], v['green_amp_by_band']) for c, v in r.items()}), flush=True)
# the ring beside glints, whole frame
ring = {n: [] for n in M}
cores = 0
for y in range(0, 6336 - 512, 512):
    for x in range(0, 9504 - 512, 512):
        b = S.crop(off, y, x, 512)[..., 1]
        body = median_filter(b, size=31, mode='reflect')
        core = (b >= 16 * body) & (body > 0.002)
        if core.sum() < 3:
            continue
        cores += int(core.sum())
        d = distance_transform_edt(~core)
        ann = (d >= 3) & (d <= 8)
        for n in M:
            a = S.crop(M[n], y, x, 512)[..., 1]
            ring[n].append(a[ann] / np.maximum(b[ann], 1e-9))
for n in M:
    v = np.concatenate(ring[n]) if ring[n] else np.array([np.nan])
    res[n]['glint_ring'] = dict(core_samples=cores, annulus_samples=int(v.size),
                                darkened_below_half_pct=round(float(100 * np.mean(v < 0.5)), 2),
                                median=round(float(np.median(v)), 4),
                                p10=round(float(np.percentile(v, 10)), 4), p90=round(float(np.percentile(v, 90)), 4))
    print(n, 'ring', res[n]['glint_ring'], flush=True)
json.dump(res, open(out, 'w'), indent=1)
