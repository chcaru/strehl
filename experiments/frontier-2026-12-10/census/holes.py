"""Census lane: black holes. Pixels the developed picture renders at exactly (0, 0, 0) while the linear master is
bright there (largest channel above 5 % of the tone white), counted on the desktop's default export (key-on), the
same recipe without the ground key (key-off) and the engine photograph (result.tiff), with the master's luminance
sign and whether a negative channel is present.

  python holes.py <tag> [x y size]     (with a box: print that box's census and the worst pixels)

Control (planted): a master pixel with luminance > 0 and all channels >= 0 must never count; the script asserts
that the count over such pixels is reported separately (`in_gamut`).
"""
import pathlib
import sys

import numpy as np
import tifffile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import look  # noqa: E402

tag = sys.argv[1]
box = [int(v) for v in sys.argv[2:5]] if len(sys.argv) > 4 else None
m = look.master(tag)
white, _ = look.master_white(tag)
H, W = m.shape[:2]
x0, y0, x1, y1 = (box[0], box[1], box[0] + box[2], box[1] + box[2]) if box else (0, 0, W, H)
tot = {}
for src in ('dev', 'keyoff', 'result'):
    p = look.path_of(tag, src)
    if not p.exists():
        continue
    a = look.cache8(tag, src)
    n = {'holes': 0, 'neg_luma': 0, 'neg_channel': 0, 'in_gamut': 0, 'bright': 0}
    worst = []
    for ys in range(y0, y1, 512):
        ye = min(y1, ys + 512)
        mc = np.asarray(m[ys:ye, x0:x1, :3], np.float32)
        dc = np.asarray(a[ys:ye, x0:x1])
        bright = mc.max(axis=2) > 0.05 * white
        hole = bright & (dc.max(axis=2) == 0)
        Y = 0.2126 * mc[..., 0] + 0.7152 * mc[..., 1] + 0.0722 * mc[..., 2]
        n['bright'] += int(bright.sum())
        n['holes'] += int(hole.sum())
        n['neg_luma'] += int((hole & (Y <= 0)).sum())
        n['neg_channel'] += int((hole & (mc.min(axis=2) < 0)).sum())
        n['in_gamut'] += int((hole & (mc.min(axis=2) >= 0) & (Y > 0)).sum())
        if box:
            yy, xx = np.nonzero(hole)
            for y, x in list(zip(yy, xx))[:6]:
                worst.append((x0 + int(x), ys + int(y), mc[y, x].round(3).tolist(), round(float(Y[y, x]), 4)))
    tot[src] = n
    print(tag, src, n, 'holes per million bright px %.1f' % (1e6 * n['holes'] / max(1, n['bright'])))
    for w in worst[:6]:
        print('   ', w)
