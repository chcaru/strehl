"""Inspection strip: one small window of a region through focus (long frames, registered quads),
beside the renders, enlarged by pixel replication for viewing (not a 1:1 witness).

  python through-focus-strip.py <crops dir> <warpmap.txt> <regions.json> <region> <qy> <qx> <size quads>
                                <out.png> <zoom> <planes offsets, e.g. -12,-6,-3,0,3,6,12> [label=master ...]

Planes are offsets from the window's surface plane (veil-gate.py's tile estimate at the window's
centre). One display transform: white at the 99th percentile of the long frame at the surface plane,
linear, sRGB curve; the masters are matched to that frame by the window's median.
"""
import importlib.util
import json
import pathlib
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = pathlib.Path(__file__).resolve()
spec = importlib.util.spec_from_file_location('halo', HERE.with_name('halo.py'))
halo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(halo)
vg = halo.vg

d = pathlib.Path(sys.argv[1])
warp = vg.wm.load(sys.argv[2])
region = {r['name']: r for r in json.loads(pathlib.Path(sys.argv[3]).read_text())}[sys.argv[4]]
qy, qx, sz = int(sys.argv[5]), int(sys.argv[6]), int(sys.argv[7])
outp, zoom = sys.argv[8], int(sys.argv[9])
offs = [int(v) for v in sys.argv[10].split(',')]
masters = [a.split('=', 1) for a in sys.argv[11:]]
(L, LC, lp, lf), (Hs, HC, hp, hf) = vg.load_region(d, region, warp, None)
s_tile, _ = vg.surface_planes(L, LC)
s = int(s_tile[min((qy + sz // 2) // vg.TILE, s_tile.shape[0] - 1), min((qx + sz // 2) // vg.TILE, s_tile.shape[1] - 1)])
win = (slice(qy, qy + sz), slice(qx, qx + sz))
ref = L[s][win]
scale = 1.0 / float(np.percentile(ref, 99))
panels = []
if masters:
    mq0 = halo.master_quads(masters[0][1], region, (0.0, 0.0))
    d0 = halo.phase_shift(mq0, L[int(np.median(s_tile))])
    best = None
    for sgn in (-1, 1):
        o = (sgn * d0[0], sgn * d0[1])
        c = halo.phase_shift(halo.master_quads(masters[0][1], region, o), L[int(np.median(s_tile))])
        if best is None or np.hypot(*c) < np.hypot(*best[1]):
            best = (o, c)
    off = best[0]
    for lab, p in masters:
        a, _ = halo.master_native(p, region, off, qx, qy, 2 * sz)
        k = float(np.median(ref)) / max(float(np.median(a)), 1e-9)
        panels.append((lab, halo.disp(a * k, scale)))
for o in offs:
    k = s + o
    if 0 <= k < len(lp):
        a = np.repeat(np.repeat(L[k][win], 2, 0), 2, 1)
        panels.append((f'plane {int(lp[k])} ({o:+d})', halo.disp(a, scale)))
P = 2 * sz * zoom
img = Image.new('L', (len(panels) * (P + 4), P + 14), 0)
for i, (lab, p) in enumerate(panels):
    big = np.repeat(np.repeat(p, zoom, 0), zoom, 1)
    img.paste(Image.fromarray(big), (i * (P + 4), 14))
    ImageDraw.Draw(img).text((i * (P + 4) + 2, 1), lab, fill=255)
img.save(outp)
print('surface plane', int(lp[s]), 'window', qy, qx, sz)
