"""Lane step-thin: choose a stack's two measurement ROIs by rule on its whole render (before any arm is measured):
the windows with the most fine detail. Fine detail = the band-pass energy of sqrt(luminance) (0.15-0.41 cycles/px,
a difference of Gaussians, sigma 0.6 and 1.6 px; the square root makes photon noise about level-independent) in
64 px blocks, averaged over the window. ROI 0: 3072 x 3072; ROI 1: 2048 x 4096 not overlapping ROI 0. Writes a
preview with both windows, prints the ROI string for render.py / extract.py, and the focus range (plane indices,
p5..p95 of the depth map's cells) inside each ROI.

  python -I pick_roi_energy.py <render out dir> <preview.jpg>
"""
import json
import pathlib
import sys

import numpy as np
import tifffile
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter

d = pathlib.Path(sys.argv[1])
m = tifffile.imread(str(d / 'master.tiff'))[..., :3].astype(np.float32)
Y = np.sqrt(np.clip(m @ np.array([0.2126, 0.7152, 0.0722], np.float32), 0, None))
del m
bp = gaussian_filter(Y, 0.6) - gaussian_filter(Y, 1.6)
B = 64
H, W = Y.shape
e = (bp[:H // B * B, :W // B * B] ** 2).reshape(H // B, B, W // B, B).mean((1, 3))
S = np.pad(e.cumsum(0).cumsum(1), ((1, 0), (1, 0)))


def best(h, w, avoid=None):
    hb, wb = h // B, w // B
    top = (-1, 0, 0)
    for y in range(0, e.shape[0] - hb + 1):
        for x in range(0, e.shape[1] - wb + 1):
            if avoid is not None:
                ay, ax, ah, aw = avoid
                if y * B < ay + ah and ay < y * B + h and x * B < ax + aw and ax < x * B + w:
                    continue
            v = S[y + hb, x + wb] - S[y, x + wb] - S[y + hb, x] + S[y, x]
            if v > top[0]:
                top = (v, y, x)
    return [top[1] * B, top[2] * B, h, w]


r0 = best(3072, 3072)
r1 = best(2048, 4096, r0)
dm = tifffile.TiffFile(str(d / 'result.depth.tif')).pages[0].asarray().astype(np.float64)
meta = json.loads((d / 'result.depth.json').read_text())
cell = meta['cell_plane_px'] * 2
for r in (r0, r1):
    c = dm[r[0] // cell:(r[0] + r[2]) // cell, r[1] // cell:(r[1] + r[3]) // cell]
    c = c[np.isfinite(c) & (c >= 0)]
    print('roi', r, 'focus index p5 %.1f p50 %.1f p95 %.1f' % tuple(np.percentile(c, [5, 50, 95])))
print('ROIS %s' % ';'.join(','.join(str(v) for v in r) for r in (r0, r1)))
im = Image.open(sys.argv[2]).convert('RGB')
f = im.width / W
dr = ImageDraw.Draw(im)
for r in (r0, r1):
    dr.rectangle([r[1] * f, r[0] * f, (r[1] + r[3]) * f, (r[0] + r[2]) * f], outline=(255, 255, 255), width=3)
im.save(d / 'roi-choice.png')
