"""Reviewer qf-review-gate, attack 3, the metric's control: plant group 10's assembled weave into a clean master.

    python -I nyq-control.py <master.tiff> <scale>

Multiplies the master's red and blue by group 10's measured pre-fold parity pattern (red [-0.734 -0.222 +0.393
+0.563] %, blue [-0.505 -0.249 +0.071 +0.683] % at parities (0,0), (1,0), (0,1), (1,1)) times `scale`, on the
master's own pixel grid (the fold's resampling and colour carry left out: what the master would show if they did not
touch it), then prints nyq.py's red and blue E / E_ref against the master itself.
"""
import sys

import numpy as np
import tifffile

sys.path.insert(0, __file__.rsplit('\\', 1)[0].rsplit('/', 1)[0])
from nyq import B, comps  # noqa: E402

R = np.array([-0.734, -0.222, 0.393, 0.563]) / 100
BL = np.array([-0.505, -0.249, 0.071, 0.683]) / 100


def main(path, scale):
    scale = float(scale)
    m = tifffile.memmap(path, mode='r')
    H, W, _ = m.shape
    y0, y1, x0, x1 = H // 16, H - H // 16, W // 16, W - W // 16
    for ch, pat, name in ((0, R, 'R'), (2, BL, 'B')):
        a = np.asarray(m[y0:y1, x0:x1, ch], dtype=np.float64)
        par = (np.arange(y1 - y0)[:, None] % 2) * 2 + (np.arange(x1 - x0)[None, :] % 2)
        planted = a * (1 + scale * pat[par])
        mean_r, mx_r, e_r = comps(a[..., None].repeat(1, 2), 0, 0, a.shape[0], 0, a.shape[1])
        mean, mx, e = comps(planted[..., None], 0, 0, a.shape[0], 0, a.shape[1])
        keep = (mean_r > 0.02) & (mx_r < 0.8)
        ratio = e[keep] / np.maximum(e_r[keep], 1e-12)
        print('%s planted x%.2f: n %d E p50 %.5f (ref %.5f) | E/Eref p50 %.3f p90 %.3f' % (
            name, scale, keep.sum(), np.median(e[keep]), np.median(e_r[keep]), np.median(ratio),
            np.percentile(ratio, 90)))


if __name__ == '__main__':
    main(*sys.argv[1:])
