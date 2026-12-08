"""Choose tiles and their own-focus frames by rule, from the off render's depth map.

  python tiles.py <depth.tif> <glint dump prefix> <nframes> <out.json> [--T=192] [--iqr=0.75]

Tiles of T master px on a grid. A tile is eligible when the mask covers at least 30 % of it and the
depth map's cells inside it (only cells with a measured peak, contrast > 0, at least half of them)
have an interquartile range of focus at most --iqr frames: one frame is then the whole tile's own
focus. Its frame is the rounded median focus. The <nframes> frames holding the most masked pixels of
eligible tiles are chosen, and every eligible tile of those frames is kept. Prints the frame list
(indices into the depth map's frame list, which is the fold's plane order) and the shares.
"""
import json
import sys

import numpy as np
import tifffile

dtif, dump, nfr, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
opt = {a[2:].split('=')[0]: a.split('=')[1] for a in sys.argv[5:] if a.startswith('--')}
T = int(opt.get('T', 192))
IQR = float(opt.get('iqr', 0.75))
side = json.load(open(dtif.replace('.depth.tif', '.depth.json')))
pages = tifffile.TiffFile(dtif).pages
depth, contrast = pages[0].asarray(), pages[1].asarray()
ox, oy = side['analysis_origin_plane_px']
cell = side['cell_plane_px']
meta = json.loads(open(dump + '.json').read())
mask = np.fromfile(dump + '-mask.f32', np.float32).reshape(meta['h'], meta['w'])
Hm, Wm = 2 * meta['h'], 2 * meta['w']
cands = []
for y in range(64, Hm - T - 64, T):
    for x in range(64, Wm - T - 64, T):
        m = mask[y // 2:(y + T) // 2, x // 2:(x + T) // 2]
        share = float((m > 0).mean())
        if share < 0.3:
            continue
        # cells (plane px) covering the tile
        c0x, c1x = (x // 2 - ox) // cell, ((x + T) // 2 - ox) // cell
        c0y, c1y = (y // 2 - oy) // cell, ((y + T) // 2 - oy) // cell
        if c0x < 0 or c0y < 0 or c1y > depth.shape[0] or c1x > depth.shape[1]:
            continue
        d = depth[c0y:c1y, c0x:c1x]
        c = contrast[c0y:c1y, c0x:c1x]
        ok = c > 0
        if ok.mean() < 0.5:
            continue
        q1, med, q3 = np.percentile(d[ok], [25, 50, 75])
        if q3 - q1 > IQR:
            continue
        cands.append((x, y, int(round(med)), share * T * T, float(q3 - q1)))
by = {}
for x, y, k, n, _ in cands:
    by[k] = by.get(k, 0) + n
chosen = sorted(by, key=lambda k: -by[k])[:nfr]
tiles = [[x, y, k] for x, y, k, _, _ in cands if k in chosen]
json.dump({'tiles': tiles, 'frames': sorted(chosen), 'frame_names': [side['frames'][k] for k in sorted(chosen)],
           'eligible': len(cands), 'T': T}, open(out, 'w'))
print('eligible tiles', len(cands), 'frames', len(by), 'chosen', sorted(chosen), 'tiles kept', len(tiles))
print('masked px of kept / eligible', sum(by[k] for k in chosen) / max(1, sum(by.values())))
for k in sorted(chosen):
    print(k, side['frames'][k], sum(1 for t in tiles if t[2] == k), 'tiles')
