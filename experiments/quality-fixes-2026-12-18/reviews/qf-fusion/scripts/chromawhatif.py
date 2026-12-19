"""qf-review-fusion: an offline prototype of a narrow repair for multicoloured clusters inside fused glints.

Inside the glints only (pixels whose largest channel is over `lit` x white, grown by 3 px, with a 2 px
feather), red and blue are replaced by green plus their difference from green smoothed by a Gaussian of
`sigma` px: the engine's colour-carry smoothing (`smooth_chroma`, sigma 1 px everywhere today), wider where the
fused glints are. Outside the mask every sample keeps its value bit for bit. A linear master in, a linear master
out (float32 TIFF, the same shape), by strips with a margin.

    python -I chromawhatif.py <master.tiff> <out.tiff> <sigma> [lit] [diff|ratio]

`diff` (the engine's form) smooths R - G and B - G; `ratio` takes red = green x blur(red) / blur(green), which
cannot go negative beside a glint many times brighter than its surround.
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

src, dst, sigma = sys.argv[1], sys.argv[2], float(sys.argv[3])
lit = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
MODE = sys.argv[5] if len(sys.argv) > 5 else 'diff'
m = tifffile.memmap(src, mode='r')
H, W, _ = m.shape
out = tifffile.memmap(dst, shape=(H, W, 3), dtype=np.float32, photometric='rgb')
S, M = 512, int(4 * sigma) + 8
changed = 0
for y in range(0, H, S):
    y0, y1 = max(y - M, 0), min(y + S + M, H)
    a = np.asarray(m[y0:y1]).astype(np.float32)
    mask = ndi.binary_dilation(a.max(-1) > lit, iterations=3)
    if mask.any():
        wgt = ndi.gaussian_filter(mask.astype(np.float32), 1.0)
        wgt = np.clip(wgt * 1.5, 0, 1) * ndi.binary_dilation(mask, iterations=2)
        b = a.copy()
        if MODE == 'diff':
            for c in (0, 2):
                d = ndi.gaussian_filter(a[..., c] - a[..., 1], sigma)
                b[..., c] = a[..., c] * (1 - wgt) + (a[..., 1] + d) * wgt
        else:  # ratio: red = green x blur(red) / blur(green), the same for blue (no negative, HDR-safe)
            gb = np.maximum(ndi.gaussian_filter(a[..., 1], sigma), 1e-6)
            for c in (0, 2):
                r = ndi.gaussian_filter(a[..., c], sigma) / gb
                b[..., c] = a[..., c] * (1 - wgt) + (a[..., 1] * r) * wgt
        a = np.where(wgt[..., None] > 0, b, a)
        changed += int((wgt[y - y0:y - y0 + min(S, H - y)] > 0).sum())
    out[y:min(y + S, H)] = a[y - y0:y - y0 + min(S, H - y)]
out.flush()
del out
print(dst, 'sigma', sigma, 'lit', lit, 'pixels in the mask', changed, 'of', H * W)
