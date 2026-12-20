"""Review of qf-step34: dark smooth tones in the owner's develop with its Adaptive part (SDR TIFF exports).

    python -I darkcrops.py <out prefix> <s17 tiff> <s34 tiff> <s68 tiff>

Chooses, on the step-17 export alone, the 192 px square holding the most dark smooth cells (display luminance
0.5 % to 3.5 % of white, lowest 30 % of high-pass grain at that level; ground cells, below 0.2 %, left out),
then writes two strips, step 17 | step 34 | step 68: as exported (8-bit, the export's own sRGB codes, x2 zoom)
and the same pixels lifted 2 stops in linear light (to see grain the owner would not see; orientation only).
"""
import sys

import numpy as np
import tifffile
from PIL import Image
from scipy import ndimage as ndi

pre, paths = sys.argv[1], sys.argv[2:5]
a = tifffile.memmap(paths[0])
g = np.asarray(a[..., 1], dtype=np.float32) / 65535
lin = np.where(g <= 0.04045, g / 12.92, ((g + 0.055) / 1.055) ** 2.4)
hp = g - ndi.gaussian_filter(g, 1.5)
C = 16
h, w = lin.shape[0] // C, lin.shape[1] // C
lev = lin[: h * C, : w * C].reshape(h, C, w, C).mean(axis=(1, 3))
pk = lin[: h * C, : w * C].reshape(h, C, w, C).max(axis=(1, 3))
gr = hp[: h * C, : w * C].reshape(h, C, w, C).std(axis=(1, 3))
m = (lev >= 0.005) & (lev < 0.035) & (pk > 0.002)
m &= gr <= np.percentile(gr[m], 30)
score = ndi.uniform_filter(m.astype(float), 12, mode='constant')
cy, cx = np.unravel_index(np.argmax(score), score.shape)
y0, x0 = max(0, (cy - 6) * C), max(0, (cx - 6) * C)
S = 192
print('square origin x %d y %d size %d: %d dark smooth cells of 144, median level %.4f' % (
    x0, y0, S, int(m[y0 // C:y0 // C + 12, x0 // C:x0 // C + 12].sum()),
    np.median(lev[y0 // C:y0 // C + 12, x0 // C:x0 // C + 12])))
for tag, lift in (('as-exported', 1.0), ('lift2', 4.0)):
    panels = []
    for p in paths:
        c = np.asarray(tifffile.memmap(p)[y0:y0 + S, x0:x0 + S], dtype=np.float32) / 65535
        if lift != 1.0:
            L = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4) * lift
            c = np.where(L <= 0.0031308, 12.92 * L, 1.055 * np.power(np.clip(L, 0, 1), 1 / 2.4) - 0.055)
        d = (np.clip(c, 0, 1) * 255 + 0.5).astype(np.uint8).repeat(2, 0).repeat(2, 1)
        panels += [d, np.full((d.shape[0], 4, 3), 255, np.uint8)]
    out = '%s-%s-x%d-y%d-s%d-z2.png' % (pre, tag, x0, y0, S)
    Image.fromarray(np.concatenate(panels[:-1], axis=1)).save(out)
    print(out)
