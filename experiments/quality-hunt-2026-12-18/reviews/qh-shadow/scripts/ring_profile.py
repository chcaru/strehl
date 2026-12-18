"""Review of qh-shadow, test 5: is the linear-domain restoration's "ring" a ring, or the dark side of a glint
getting darker (its blur halo removed, which is what a restoration should do)?

    python -I ring_profile.py <unrestored> <root (today)> <linear> <lead1-cu.json> <out.json>

Glint cores: the lane's (and qh-compute's R3) rule on the unrestored master, in 512 px blocks: green >= 16 x its
31 px median and that median > 0.002. For every sample within 20 px of a core, its distance d (px) to the nearest
core sample and its body level B (the 31 px median of the unrestored green, which a glint barely moves). Per
distance ring (1 px wide), for each master: the median of v / B (the profile relative to the body), the share of
samples under 0.3 B and under 0 (below black: cannot be a true surface), and the median of v / unrestored.
A restoration that only removes the glint's blur halo brings v / B DOWN towards the body's own texture (about 1)
monotonically with d; a ring takes it UNDER the body and back over it (a sign change in v - B with d).
Then a HYBRID emulated by compositing: today's (root) output within 10 px of a core, the linear output beyond
18 px, a linear blend between (DERIVED: an emulation of a domain switch by region, not an engine arm). Its level
on qh-compute's tile classes (lead1-cu.json, 256 px tiles classed on the unrestored master; tile mean over the
unrestored, median over tiles) and its ring readings, beside today's and linear's.
"""
import json
import sys

import numpy as np
import tifffile
from scipy.ndimage import distance_transform_edt, median_filter

offp, rootp, linp, clsp, outp = sys.argv[1:6]
OFF, ROOT, LIN = (tifffile.memmap(p) for p in (offp, rootp, linp))
H, W = OFF.shape[:2]
B = 512
NEAR, FAR = 10.0, 18.0
D = np.arange(1, 21)
acc = {k: {d: [] for d in D} for k in ('root', 'lin', 'hyb', 'off')}
rel_off = {k: {d: [] for d in D} for k in ('root', 'lin', 'hyb')}
cores = 0


def weight(dist):
    return np.clip((FAR - dist) / (FAR - NEAR), 0, 1)  # 1 = root (near glints), 0 = linear


hyb_level = {}
for y in range(0, H - B + 1, B):
    for x in range(0, W - B + 1, B):
        off = np.asarray(OFF[y:y + B, x:x + B, 1], np.float64)
        body = median_filter(off, size=31, mode='reflect')
        core = (off >= 16 * body) & (body > 0.002)
        if core.sum() < 3:
            continue
        cores += int(core.sum())
        dist = distance_transform_edt(~core)
        root = np.asarray(ROOT[y:y + B, x:x + B, 1], np.float64)
        lin = np.asarray(LIN[y:y + B, x:x + B, 1], np.float64)
        w = weight(dist)
        hyb = w * root + (1 - w) * lin
        di = np.rint(dist).astype(int)
        inner = np.zeros_like(core)
        inner[16:-16, 16:-16] = True
        for d in D:
            m = (di == d) & inner & (body > 0.002)
            if not m.any():
                continue
            bm = body[m]
            for k, v in (('root', root), ('lin', lin), ('hyb', hyb), ('off', off)):
                acc[k][d].append(v[m] / bm)
            for k, v in (('root', root), ('lin', lin), ('hyb', hyb)):
                rel_off[k][d].append(v[m] / np.maximum(off[m], 1e-9))

res = {'cores': cores, 'by_distance_px': {}}
for d in D:
    row = {}
    for k in acc:
        a = np.concatenate(acc[k][d]) if acc[k][d] else np.array([np.nan])
        row[k] = {'n': int(a.size), 'median_v_over_body': round(float(np.median(a)), 3),
                  'share_under_0.3_body': round(float((a < 0.3).mean()), 4),
                  'share_under_0': round(float((a < 0).mean()), 4)}
        if k in rel_off:
            r = np.concatenate(rel_off[k][d])
            row[k]['median_v_over_unrestored'] = round(float(np.median(r)), 3)
            row[k]['share_under_half_unrestored'] = round(float((r < 0.5).mean()), 4)
    res['by_distance_px'][str(d)] = row
    print(d, ' '.join('%s %.3f/%.3f/%.4f' % (k, row[k]['median_v_over_body'], row[k].get('share_under_half_unrestored', 0),
                                              row[k]['share_under_0']) for k in acc), flush=True)

# R3's band (3-8 px), as the lane reported it, for the three arms
for k in ('root', 'lin', 'hyb'):
    r = np.concatenate([np.concatenate(rel_off[k][d]) for d in range(3, 9) if rel_off[k][d]])
    res['ring_3_8_' + k] = {'share_under_half_unrestored': round(float((r < 0.5).mean()), 4),
                            'median': round(float(np.median(r)), 3), 'p10': round(float(np.percentile(r, 10)), 3)}
    print(k, res['ring_3_8_' + k], flush=True)

# the level on qh-compute's tile classes, hybrid emulated per tile with its own distance map
cls = json.load(open(clsp))['class_tiles']
for c, tiles in cls.items():
    lv = {k: [] for k in ('root', 'lin', 'hyb')}
    for (y, x) in tiles:
        y0, x0 = max(y - 32, 0), max(x - 32, 0)
        off = np.asarray(OFF[y0:y + 288, x0:x + 288, :3], np.float64)
        g = off[..., 1]
        body = median_filter(g, size=31, mode='reflect')
        core = (g >= 16 * body) & (body > 0.002)
        dist = distance_transform_edt(~core) if core.any() else np.full(g.shape, 1e9)
        sl = (slice(y - y0, y - y0 + 256), slice(x - x0, x - x0 + 256))
        o = off[sl].reshape(-1, 3).mean(0)
        root = np.asarray(ROOT[y:y + 256, x:x + 256, :3], np.float64)
        lin = np.asarray(LIN[y:y + 256, x:x + 256, :3], np.float64)
        w = weight(dist[sl])[..., None]
        hyb = w * root + (1 - w) * lin
        for k, v in (('root', root), ('lin', lin), ('hyb', hyb)):
            lv[k].append(v.reshape(-1, 3).mean(0) / np.maximum(o, 1e-12))
    res.setdefault('level_by_class', {})[c] = {k: np.round(np.median(v, axis=0), 4).tolist() for k, v in lv.items()}
    res['level_by_class'][c]['n'] = len(tiles)
    print(c, res['level_by_class'][c], flush=True)
json.dump(res, open(outp, 'w'), indent=1)
