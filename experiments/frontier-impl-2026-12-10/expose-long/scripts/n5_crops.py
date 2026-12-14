"""Lane expose-long, night 5: crops.py with the scratch path n5/ and geometries in n5/geom/.

Lane pair: native crops (no resampling), the same places in every render, one display transform for all.

  python crops.py <outdir> <name> <cy> <cx> <size> <tag> [<tag> ...]

<cy>, <cx>: crop centre in the reference render's (B5 default) pixel grid. Each render's crop is cut at the reference
point moved by that render's fitted affine shift rounded to whole pixels (no interpolation), divided per channel by the
render's exposure scale (tiles/<tag>.geom.json), so every crop is in the reference's 1 s units; then ONE transform for
all crops: value / WHITE, clipped to [0, 1], sRGB-like gamma 1/2.2, 8-bit. WHITE is fixed (constant below), not taken
from any crop. Writes <name>-<tag>.png, a side-by-side strip <name>.png (crops joined with a 4 px black gap, unresized)
and <name>.json with origins and sizes.
"""
import json
import pathlib
import sys

import numpy as np
import tifffile
from PIL import Image

SCR = pathlib.Path('C:/strehl-scratch/impl/expose-long/n5')
WHITE = 0.12  # linear master units at 1 s: about the 99.9th percentile of the reference render's luma (0.126)


def shift_at(g, y, x):
    p = np.array([1.0, y, x])
    return float(p @ g['cy']), float(p @ g['cx'])


def main(outdir, name, cy, cx, size, tags, gain=1.0):
    outdir = pathlib.Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    cy, cx, size = int(cy), int(cx), int(size)
    meta = dict(name=name, centre_ref=[cy, cx], size=size, white=WHITE, gain=gain, gamma=2.2, crops={})
    ims = []
    for t in tags:
        g = json.loads((SCR / 'geom' / ('%s.geom.json' % t)).read_text())
        sy, sx = shift_at(g, cy, cx)
        y0 = cy - size // 2 + int(round(sy))
        x0 = cx - size // 2 + int(round(sx))
        m = tifffile.imread(str(SCR / 'out' / t / 'master.tiff'), maxworkers=4)
        c = m[y0:y0 + size, x0:x0 + size, :3].astype(np.float32) / np.array(g['scale'], np.float32)
        v = np.clip(c * gain / WHITE, 0, 1) ** (1 / 2.2)
        im = (v * 255 + 0.5).astype(np.uint8)
        Image.fromarray(im).save(outdir / ('%s-%s.png' % (name, t)))
        ims.append(im)
        meta['crops'][t] = dict(origin_yx=[y0, x0], size=size, scale=g['scale'], subpixel_left=[sy - round(sy), sx - round(sx)])
    gap = np.zeros((size, 4, 3), np.uint8)
    strip = np.concatenate(sum([[im, gap] for im in ims], [])[:-1], 1)
    Image.fromarray(strip).save(outdir / ('%s.png' % name))
    (outdir / ('%s.json' % name)).write_text(json.dumps(meta, indent=1))
    print(name, 'written', [meta['crops'][t]['origin_yx'] for t in tags])


if __name__ == '__main__':
    a = sys.argv
    gain = 1.0
    if a[-1].startswith('gain='):
        gain = float(a[-1][5:])
        a = a[:-1]
    main(a[1], a[2], a[3], a[4], a[5], a[6:], gain)
