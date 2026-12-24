"""Isolated dark pixels inside the brightest light of a master: how many, and four of them at eight times.

    python black-in-gold.py STACK OUT.png [STOPS_UNDER=3] [HOT=0]

A pixel counts when the median of its 5 x 5 neighbours is over 2**HOT times sensor white and the pixel itself, in green,
is STOPS_UNDER stops under that median. Control: the same count where the median lies 6 to 2 stops under white."""
import sys

import cv2
import numpy as np
from PIL import Image

stack, out = sys.argv[1:3]
under, hot = (float(v) for v in (sys.argv[3:] + ['3', '0'])[:2]) if len(sys.argv) > 4 else (3., 0.)
a = np.load(stack + '/rgb1.npy', mmap_mode='r')
H, W = a.shape[:2]
hits, n_hot, ctl, n_ctl = [], 0, 0, 0
for y in range(0, H, 1024):
    y0 = max(y - 4, 0)
    g = np.asarray(a[y0:min(y + 1028, H), :, 1], np.float32)
    m = cv2.medianBlur(g, 5)
    g, m = g[y - y0:y - y0 + 1024], m[y - y0:y - y0 + 1024]
    low = g < m * 2. ** -under
    h, c = m > 2. ** hot, (m > 2. ** -6) & (m < 2. ** -2)
    n_hot, n_ctl, ctl = n_hot + int(h.sum()), n_ctl + int(c.sum()), ctl + int((low & c).sum())
    Y, X = np.nonzero(low & h)
    hits += [(int(u), int(v) + y, float(m[v, u]), float(g[v, u])) for u, v in zip(X, Y)]
print('over white: %d of %d px (%.3f %%) lie %g stops or more under their neighbours; darker control %d of %d (%.4f %%)' % (
    len(hits), n_hot, 100. * len(hits) / max(n_hot, 1), under, ctl, n_ctl, 100. * ctl / max(n_ctl, 1)))
hits.sort(key=lambda t: -t[2])
tiles = []
for x, y, m, g in hits[::max(len(hits) // 8, 1)][:8]:
    print('  px %d, %d of the master as stored: %.4f among neighbours of %.2f' % (x, y, g, m))
    x0, y0 = min(max(x - 24, 0), W - 48), min(max(y - 24, 0), H - 48)
    c = np.asarray(a[y0:y0 + 48, x0:x0 + 48], np.float32) / m
    c = np.clip(c, 0, 1) ** (1 / 2.2) * 220
    tiles.append(np.asarray(Image.fromarray(c.astype(np.uint8)).resize((384, 384), Image.NEAREST)))
if tiles:
    while len(tiles) % 4:
        tiles.append(np.zeros_like(tiles[0]))
    Image.fromarray(np.vstack([np.hstack(tiles[i:i + 4]) for i in range(0, len(tiles), 4)])).save(out)
