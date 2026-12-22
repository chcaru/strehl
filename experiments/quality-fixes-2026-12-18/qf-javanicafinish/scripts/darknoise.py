"""Fine noise in the dark body of finished pictures, at the developed exposure, by brightness.

    python darknoise.py <HDR export avif or its decoded .npy> [...]

The luminance in nits less its blur of 1 px, in blocks of 32 px; per block the robust deviation over the block's median light. The
10th percentile of the blocks of one brightness band is given: the flattest blocks, where structure adds least. It is an
upper limit for noise (fine structure counts as noise), and it is fooled the other way by a denoised or blurred picture.
Control: the first picture again with 5 % noise of its own light added must read higher by about that much.
"""
import sys

import cv2
import numpy as np

import pairs as P

BANDS = ((.05, .15), (.15, .4), (.4, 1), (1, 3), (3, 10), (10, 30))


def table(name, a):
    y = (np.asarray(a) @ P.LUM).astype(np.float32)
    h = y - cv2.GaussianBlur(y, (0, 0), 1.0)
    H, W = (s // 32 * 32 for s in y.shape)

    def blocks(v):
        return v[:H, :W].reshape(H // 32, 32, W // 32, 32).transpose(0, 2, 1, 3).reshape(-1, 1024)
    b, m = blocks(h), blocks(y)
    ok = (m > 0).all(1)
    b, m = b[ok], np.median(m[ok], 1)               # the median: a block's few glints would lift its mean
    s = 1.4826 * np.median(np.abs(b - np.median(b, 1, keepdims=True)), 1)
    print(name)
    for lo, hi in BANDS:
        k = (m >= lo) & (m < hi)
        if k.sum() > 30:
            r = s[k] / m[k]
            print('  %5.2f to %5.2f nits: %6d blocks, noise over light 10 %% %.3f, 25 %% %.3f, median %.3f' % (lo, hi, k.sum(), *np.percentile(r, (10, 25, 50))))
    return y


for i, f in enumerate(sys.argv[1:]):
    a = np.load(f) if f.endswith('.npy') else P.load(f)
    table(f, a)
    if i == 0:
        table('control: the same with 5 % noise added', a * (1 + .05 * np.random.default_rng(0).standard_normal(a.shape[:2], np.float32))[..., None])
