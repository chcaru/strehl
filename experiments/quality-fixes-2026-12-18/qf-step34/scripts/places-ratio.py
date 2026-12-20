"""qf-step34: detail of each arm against step 17 at the chosen places (384 px squares read from the masters; a
crop-sized script). Cube root of linear luma; pixels within 3 px of a reference pixel over 0.8 linear (glints) are
left out; band powers B0 (DoG 0.5/1 px), B1 (1/2), B2 (2/4) summed over the square's inner 352 px. Also a
high-pass view of the smooth square for the eye: B0 + B1 of the cube-root luma, x HP_GAIN (12 unless set) around mid-grey, the same for
every panel.

    python -I places-ratio.py <places.txt> <out.txt> <noise png> <ref master> <label>=<master> ...
"""
import sys

import numpy as np
import tifffile
from PIL import Image
from scipy import ndimage as ndi

places, out, noisepng, refp = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
arms = [a.split('=', 1) for a in sys.argv[5:]]
S = 384
HP = float(__import__("os").environ.get("HP_GAIN", "12"))
W = np.array([0.2126, 0.7152, 0.0722], np.float32)


def region(p, x, y):
    return np.asarray(tifffile.memmap(p)[y:y + S, x:x + S]).astype(np.float32) @ W


def bands(y):
    c = np.cbrt(np.maximum(y, 0))
    g = [ndi.gaussian_filter(c, s) for s in (0.5, 1, 2, 4)]
    return [g[0] - g[1], g[1] - g[2], g[2] - g[3]]


lines = ['place, arm: power ratio over step 17 in B0 / B1 / B2 (cube-root luma, glints left out)']
pl = []
for line in open(places, encoding='utf-8'):
    f = line.split()
    if len(f) >= 3 and f[0] in ('club-a', 'club-b', 'edge-p99', 'edge-p90', 'smooth'):
        pl.append((f[0], int(f[1]), int(f[2])))
panels = []
for name, x, y in pl:
    r = region(refp, x, y)
    keep = ~ndi.binary_dilation(r > 0.8, iterations=3)
    keep[:16] = keep[-16:] = False
    keep[:, :16] = keep[:, -16:] = False
    rb = bands(r)
    for lab, p in arms:
        ab = bands(region(p, x, y))
        q = [float((ab[i][keep] ** 2).sum() / (rb[i][keep] ** 2).sum()) for i in range(3)]
        lines.append('%-9s (%d, %d) %-8s %.3f / %.3f / %.3f   (kept %.0f %% of pixels)' % (
            name, x, y, lab, q[0], q[1], q[2], 100 * keep.mean()))
    if name == 'smooth':
        views = [rb] + [bands(region(p, x, y)) for _, p in arms]
        for b in views:
            v = np.clip(0.5 + HP * (b[0] + b[1]), 0, 1)
            panels += [(v * 255).astype(np.uint8), np.full((S, 4), 255, np.uint8)]
if panels:
    Image.fromarray(np.concatenate(panels[:-1], axis=1)).save(noisepng)
open(out, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')
print('\n'.join(lines))
