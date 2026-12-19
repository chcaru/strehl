"""qf-review-fusion: an overview of where two exports differ: green code B - A, averaged over n x n blocks, shown
grey at 0, white at +r codes or more, black at -r or less; beside A's own overview (codes / 1023).

    python -I diffview.py <A> <B> <out.png> <n> <r>
"""
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-review-fusion/ref')
from atlas import load_avif  # noqa: E402

a = load_avif(sys.argv[1]).astype(np.float32)
b = load_avif(sys.argv[2]).astype(np.float32)
n, r = int(sys.argv[4]), float(sys.argv[5])
H, W = a.shape[0] // n * n, a.shape[1] // n * n
d = (b - a)[:H, :W, 1].reshape(H // n, n, W // n, n).mean(axis=(1, 3))
ov = a[:H, :W].reshape(H // n, n, W // n, n, 3).mean(axis=(1, 3))
dv = (np.clip(0.5 + 0.5 * d / r, 0, 1) * 255).astype(np.uint8)
dv = np.repeat(dv[..., None], 3, -1)
ov = (np.clip(ov / 1023.0, 0, 1) * 255).astype(np.uint8)
img = np.concatenate([ov, np.full((ov.shape[0], 4, 3), 255, np.uint8), dv], axis=1)
Image.fromarray(img).save(sys.argv[3])
print(sys.argv[3], img.shape, 'block', n, 'range +-', r)
