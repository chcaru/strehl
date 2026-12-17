"""Check of extra.py's contrast-transfer normalisation on a synthetic pair with known equal content: a texture at
1/2.85 scale and the same texture enlarged 2.85x with Lanczos4 (no noise). The transfer must read 1.0 below the small
picture's Nyquist, apart from the interpolator's own response near it.

    python -I transfer_check.py
"""
import pathlib
import sys

import cv2
import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import review_detail as R  # noqa: E402

rng = np.random.default_rng(4)
m = 2.85
n = 900
f = np.hypot(np.fft.fftfreq(n)[:, None], np.fft.fftfreq(n)[None, :])
tex = np.fft.ifft2(np.fft.fft2(rng.standard_normal((n, n))) / np.maximum(f, 1.0 / n)).real
small = (1.0 + 0.25 * tex / tex.std()).astype(np.float32)
N = int(round(n * m))
big = cv2.resize(small, (N, N), interpolation=cv2.INTER_LANCZOS4)
T, Tw = 512, int(round(512 / m))
Sc, Sw = [], []
for cy in range(400, N - 400, 256):
    for cx in range(400, N - 400, 256):
        s, _ = R.tile_SN(big, big, cy, cx, T, 1.0, None)
        Sc.append(s)
        s, _ = R.tile_SN(small, small, (cy + 0.5) / m - 0.5, (cx + 0.5) / m - 0.5, Tw, m, None)
        Sw.append(s)


def wsum(t):
    return float((np.hanning(t) ** 2).sum()) ** 2


tr = np.sqrt(np.mean(Sc, 0) / wsum(T) / (np.mean(Sw, 0) / wsum(Tw) * m * m))
print('transfer (should be 1.0):', ', '.join('%.3f: %.2f' % (R.MID[j], tr[j]) for j in (1, 4, 6, 9, 11, 14, 17)))
