"""Choose subject tiles (by focus pair) and ground tiles from the default render's depth map.

  python tiles.py <result.depth.tif> <master.tiff> <npairs> <out.json> [--T=256] [--iqr=1.5] [--sep=4]

Tiles on the capture lane's grid (T x T from the origin). Mapping as experiments/round-2026-12-08/rims/tiles.py: master px x -> plane px x // 2, minus the
depth map's analysis origin, then cells of `cell_plane_px`.
Subject tile: at least 80 % of its cells carry a measured peak (contrast > 0) and their focus has an
interquartile range of at most --iqr planes, and its green mean is over 0.05 x the 90th percentile of
all tile means (off the ground). --peaks sets the share of cells with a peak (default 0.8). Its pair is a = floor(median focus), a + 1. Pairs are
taken by tile count, at least --sep planes apart, so the tiles spread through depth. A control
plane a - 3 is added for the largest pair.
Ground tile: master green mean at most 0.005 x the 90th percentile of all tile means (the dark
ground; the depth map finds noise peaks there too, so it is not used); scored against the largest
pair (any pair serves on flat ground).
Prints the planes to render (indices into the depth map's frame list = the fold's plane order).
"""
import json
import sys

import numpy as np
import tifffile

dtif, mpath, npairs, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
opt = {a[2:].split('=')[0]: a.split('=')[1] for a in sys.argv[5:] if a.startswith('--')}
T = int(opt.get('T', 256))
IQR = float(opt.get('iqr', 1.5))
SEP = int(opt.get('sep', 4))
side = json.load(open(dtif.replace('.depth.tif', '.depth.json')))
pages = tifffile.TiffFile(dtif).pages
depth, contrast = pages[0].asarray(), pages[1].asarray()
ox, oy = side['analysis_origin_plane_px']
cell = side['cell_plane_px']
mm = tifffile.memmap(mpath)
Hm, Wm = mm.shape[:2]
subj, flat = [], []
# the capture lane's grid (capture/bands.py): tile (j, i) at rows T j, columns T i of the active area
for y in range(0, Hm - T + 1, T):
    for x in range(0, Wm - T + 1, T):
        c0x, c1x = (x // 2 - ox) // cell, ((x + T) // 2 - ox) // cell
        c0y, c1y = (y // 2 - oy) // cell, ((y + T) // 2 - oy) // cell
        if c0x < 0 or c0y < 0 or c1y > depth.shape[0] or c1x > depth.shape[1] or c1x <= c0x or c1y <= c0y:
            continue
        d = depth[c0y:c1y, c0x:c1x]
        ok = contrast[c0y:c1y, c0x:c1x] > 0
        g = float(np.asarray(mm[y:y + T:4, x:x + T:4, 1], np.float64).mean())
        flat.append((x, y, g))
        if ok.mean() < float(opt.get('peaks', 0.8)):
            continue
        q1, med, q3 = np.percentile(d[ok], [25, 50, 75])
        if q3 - q1 > IQR:
            continue
        subj.append((x, y, int(np.floor(med)), g, float(med)))
# a subject tile must be well above the ground (noise peaks on the ground pass the depth test)
g90 = np.percentile([g for _, _, g in flat], 90)
subj = [t for t in subj if t[3] > 0.05 * g90]
by = {}
for x, y, a, _, _ in subj:
    by[a] = by.get(a, 0) + 1
chosen = []
for a in sorted(by, key=lambda k: -by[k]):
    if all(abs(a - c) >= SEP for c in chosen):
        chosen.append(a)
    if len(chosen) == npairs:
        break
tiles = [[x, y, a] for x, y, a, _, _ in subj if a in chosen]
if not chosen:
    sys.exit('no eligible subject tile')
top = chosen[0]
# the depth map finds noise peaks on dark ground too, so ground is chosen by level: tiles whose mean is
# at most 0.005 of the 90th percentile of all tile means, whatever their depth cells
ground = [[x, y, top] for x, y, g in flat if g <= 0.005 * g90]
planes = sorted({p for a in chosen for p in (a, a + 1)} | {top - 3})
json.dump({'tiles': tiles, 'ground': ground, 'pairs': sorted(chosen), 'planes': planes, 'control_defocus': top - 3,
           'eligible': len(subj), 'T': T, 'iqr': IQR,
           'plane_names': {p: side['frames'][p] for p in planes}}, open(out, 'w'), indent=1)
print('eligible subject tiles', len(subj), 'pairs', len(by), 'chosen', sorted(chosen), 'tiles kept', len(tiles),
      'ground tiles', len(ground))
print('planes', ' '.join(map(str, planes)))
for a in sorted(chosen):
    print(a, side['frames'][a], sum(1 for t in tiles if t[2] == a), 'tiles')
