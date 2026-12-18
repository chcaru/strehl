"""qh-ux pass 2: is Develop at 100 % the export's pixels? Compare an offscreen Develop screenshot at
--photo-scale 1 with the engine's sRGB result.tiff (16-bit, reduced to 8-bit) by locating the patch.

python -I pix.py SHOT.png RESULT.tiff CX CY   (CX, CY: normalised photograph centre given to the shot)
"""
import sys

import numpy as np
import tifffile
from PIL import Image

shot = np.asarray(Image.open(sys.argv[1]).convert('RGB')).astype(np.int32)
res = tifffile.imread(sys.argv[2])
cx, cy = float(sys.argv[3]), float(sys.argv[4])
h, w = res.shape[:2]
if res.dtype == np.uint16:
    res8 = ((res.astype(np.int64) + 128) // 257).astype(np.int32)
else:
    res8 = res.astype(np.int32)
# A patch from the middle of the canvas (canvas centre found from the photo area: rows 100-860).
sy0, sx0 = 400, 500
patch = shot[sy0:sy0 + 160, sx0:sx0 + 160]
px, py = int(cx * w), int(cy * h)
best = None
win = 700
region = res8[max(0, py - win):py + win, max(0, px - win):px + win]
g = region.mean(axis=2)
pg = patch.mean(axis=2)
pgz = (pg - pg.mean()) / (pg.std() + 1e-6)
# Coarse search by normalised correlation on a 2 px grid, then refine.
H, W = g.shape
for step, rng in ((4, None), (1, 6)):
    cand = [(y, x) for y in range(0, H - 160, step) for x in range(0, W - 160, step)] if rng is None else \
        [(by + dy, bx + dx) for dy in range(-rng, rng + 1) for dx in range(-rng, rng + 1)
         if 0 <= by + dy < H - 160 and 0 <= bx + dx < W - 160]
    for y, x in cand:
        q = g[y:y + 160, x:x + 160]
        c = float(((q - q.mean()) / (q.std() + 1e-6) * pgz).mean())
        if best is None or c > best[0]:
            best = (c, y, x)
    _, by, bx = best
c, y, x = best
ref = region[y:y + 160, x:x + 160]
d = np.abs(ref - patch)
print('corr %.4f  patch at result px (%d, %d)' % (c, x + max(0, px - win), y + max(0, py - win)))
print('abs diff per channel: mean %.3f  p99 %d  max %d  share exact %.3f  share within 1 %.3f' % (
    d.mean(), np.percentile(d, 99), d.max(), (d == 0).mean(), (d <= 1).mean()))
