# python overview.py <master.tiff> <glint dump prefix> <out.png> [step]
"""Orientation only (resized): the master's luminance (white at its 99.5th percentile, sRGB curve)
beside the glint layer's mask, both averaged over step x step master px. Prints the mask's share
of the picture and, for choosing native witnesses, the 12 densest 400 px windows of the mask
(master px origins), at least 800 px apart."""
import json, sys
import numpy as np, tifffile
from PIL import Image

mp, dump, out = sys.argv[1], sys.argv[2], sys.argv[3]
step = int(sys.argv[4]) if len(sys.argv) > 4 else 8
M = tifffile.memmap(mp)
H, W = M.shape[:2]
LW = np.array([0.2126, 0.7152, 0.0722], np.float32)
lum = np.asarray(M[::step, ::step, :3]).astype(np.float32) @ LW
white = float(np.percentile(lum, 99.5))
v = np.clip(lum / white, 0, 1)
v = np.where(v <= 0.0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - 0.055)
meta = json.loads(open(dump + '.json').read())
mask = np.fromfile(dump + '-mask.f32', np.float32).reshape(meta['h'], meta['w'])
s2 = step // 2
mh, mw = mask.shape[0] // s2 * s2, mask.shape[1] // s2 * s2
md = mask[:mh, :mw].reshape(mh // s2, s2, mw // s2, s2).mean(axis=(1, 3))
h = min(md.shape[0], v.shape[0]); w = min(md.shape[1], v.shape[1])
img = np.concatenate([(v[:h, :w] * 255).astype(np.uint8), np.zeros((h, 8), np.uint8),
                      (np.clip(md[:h, :w], 0, 1) * 255).astype(np.uint8)], axis=1)
Image.fromarray(img).save(out)
print('mask share positive', float((mask > 0).mean()), 'mean', float(mask.mean()), 'meta', meta)
# densest 400 px windows (200 plane px)
from scipy import ndimage
dens = ndimage.uniform_filter((mask > 0).astype(np.float32), 200)
picks = []
d = dens.copy()
for _ in range(12):
    i = int(np.argmax(d)); y, x = divmod(i, d.shape[1])
    if d[y, x] <= 0:
        break
    picks.append((2 * max(0, x - 100), 2 * max(0, y - 100), float(d[y, x])))
    d[max(0, y - 400):y + 400, max(0, x - 400):x + 400] = 0
for p in picks:
    print('window x %d y %d density %.3f' % p)
