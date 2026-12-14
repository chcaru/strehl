"""Review of lane expose-long: native crops (no resampling) at one place in several renders.

  python crops.py <name> <cy> <cx> <src> <tag> [<tag> ...] [gain=<g>]

<cy>, <cx>: crop centre on the reference render's grid (B6-d). Each render's crop is cut at the centre moved by its
fitted affine shift (tiles/<tag>.geom.json from measure.py) rounded to whole pixels.
<src>:
- result: the product's own display rendering (the --srgb result.tiff the desktop shows), exactly as written, no
  normalisation: what the owner sees at 1:1.
- master: the linear master divided per channel by its exposure scale (1 s units), then ONE transform for all:
  value x gain / 0.12, clipped, gamma 1/2.2 (the lane's transform, for comparison).
Writes pictures/<name>.png (crops joined left to right with a 4 px black gap, unresized) and <name>.json (origins,
sizes, and per crop: the share of pixels with a channel at the top code, and the mean saturation of the brightest
0.5 % of pixels by luma).
"""
import json
import pathlib
import sys

import numpy as np
import tifffile
from PIL import Image

SCR = pathlib.Path('C:/strehl-scratch/impl/review-expose')
PIC = pathlib.Path(__file__).resolve().parent.parent / 'pictures'
WHITE = 0.12


def shift_at(g, y, x):
    p = np.array([1.0, y, x])
    return float(p @ g['cy']), float(p @ g['cx'])


def main(name, cy, cx, src, tags, gain):
    PIC.mkdir(parents=True, exist_ok=True)
    meta = dict(name=name, centre_ref=[cy, cx], size=384, src=src, gain=gain, crops={})
    ims = []
    S = 384
    for t in tags:
        g = json.loads((SCR / 'tiles' / ('%s.geom.json' % t)).read_text())
        sy, sx = shift_at(g, cy, cx)
        y0, x0 = cy - S // 2 + int(round(sy)), cx - S // 2 + int(round(sx))
        if src == 'result':
            m = tifffile.imread(str(SCR / 'out' / t / 'result.tiff'))
            c = m[y0:y0 + S, x0:x0 + S, :3]
            top = np.iinfo(c.dtype).max
            v = c.astype(np.float64) / top
            im = (v * 255 + 0.5).astype(np.uint8)
            at_top = float((c >= top).any(-1).mean())
        else:
            p = SCR / 'out' / t / 'master16.npy'
            m = np.load(p, mmap_mode='r') if p.exists() else tifffile.imread(str(SCR / 'out' / t / 'master.tiff'))
            c = np.asarray(m[y0:y0 + S, x0:x0 + S, :3], np.float64) / np.array(g['scale'])
            v = np.clip(c * gain / WHITE, 0, 1) ** (1 / 2.2)
            im = (v * 255 + 0.5).astype(np.uint8)
            at_top = float((c * gain / WHITE >= 1).any(-1).mean())
        lum = v.mean(-1)
        sel = lum >= np.percentile(lum, 99.5)
        mx, mn = v[sel].max(-1), v[sel].min(-1)
        sat = float(np.mean((mx - mn) / np.maximum(mx, 1e-9)))
        Image.fromarray(im).save(PIC / ('%s-%s.png' % (name, t)))
        ims.append(im)
        meta['crops'][t] = dict(origin_yx=[y0, x0], size=S, scale=g['scale'], share_at_top=at_top,
                                brightest_half_percent_saturation=sat,
                                brightest_half_percent_mean=float(lum[sel].mean()))
        print(name, t, meta['crops'][t], flush=True)
    gap = np.zeros((S, 4, 3), np.uint8)
    strip = np.concatenate(sum([[im, gap] for im in ims], [])[:-1], 1)
    Image.fromarray(strip).save(PIC / ('%s.png' % name))
    for t in tags:
        (PIC / ('%s-%s.png' % (name, t))).unlink()
    (PIC / ('%s.json' % name)).write_text(json.dumps(meta, indent=1) + '\n')


if __name__ == '__main__':
    a = sys.argv[1:]
    gain = 1.0
    if a[-1].startswith('gain='):
        gain = float(a[-1][5:])
        a = a[:-1]
    main(a[0], int(a[1]), int(a[2]), a[3], a[4:], gain)
