"""qf-review-fusion: native crops of exported pictures (PQ codes), side by side, one display transform for all:
the 10-bit PQ code scaled to 8 bit (code / 1023 x 255), no tone mapping. Inputs: an HDR AVIF or web.py's PNG.

    python -I codecrop.py <out.png> <x> <y> <size> <zoom> <file> [...]
    python -I codecrop.py --stats <x> <y> <w> <h> <file> [...]      per-channel code quantiles and the local
                                                                     point count (code over its 5 x 5 median + 12)
"""
import sys

import numpy as np
from scipy import ndimage as ndi

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-review-fusion/ref')
from atlas import load_avif  # noqa: E402

if sys.argv[1] == '--stats':
    x, y, w, h = (int(v) for v in sys.argv[2:6])
    for p in sys.argv[6:]:
        a = load_avif(p).astype(np.float32)[y:y + h, x:x + w]
        g = a[..., 1]
        pts = (g > ndi.median_filter(g, 5) + 12)[2:-2, 2:-2]
        q = np.percentile(a.reshape(-1, 3), [5, 50, 95, 99.9], axis=0)
        print('%s (%d,%d %dx%d): G codes p5 %.0f p50 %.0f p95 %.0f p99.9 %.0f; points (G > 5x5 median + 12) per '
              '10 000 px %.1f' % (p, x, y, w, h, q[0, 1], q[1, 1], q[2, 1], q[3, 1], 1e4 * pts.mean()))
    sys.exit()
from PIL import Image  # noqa: E402

out = sys.argv[1]
x, y, s, z = (int(v) for v in sys.argv[2:6])
parts = []
for p in sys.argv[6:]:
    a = load_avif(p)[y:y + s, x:x + s].astype(np.float32)
    d = (np.clip(a / 1023.0, 0, 1) * 255 + 0.5).astype(np.uint8)
    d = d.repeat(z, 0).repeat(z, 1)
    parts += [d, np.full((d.shape[0], 6, 3), 255, np.uint8)]
Image.fromarray(np.concatenate(parts[:-1], axis=1)).save(out)
print(out, 'origin', x, y, 'size', s, 'zoom', z)
