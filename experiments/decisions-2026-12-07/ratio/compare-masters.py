"""Linear masters of two arms at the highlights: are the fused glints on one scale?

  python compare_masters.py <master A> <master B> <out dir> [plant factor for A, default 1]

Both masters are the CLI's pre-tone linear RGB32-float TIFFs of one capture with one pinned alignment.
Luminance Y (BT.709). Bins by B's Y in multiples of the body level (B's subject median); per bin,
the median of A / B. A mis-scaled ladder in A would read its scale error in the bright bins and
1 in the body. `plant` multiplies A where B's Y is above 4x the 99th percentile (the fused
highlights, an analysis-side planted mis-scaling) to show the measure catches a 5 % error.

Also writes native crops (<= 400 px, no resampling) of the brightest glint region of B from both
arms with one display transform: linear / white, white = B's 99.9th percentile in the crop, then the
sRGB curve; plus a ratio panel A / B (grey 1, black 0.5, white 2, log scale).
"""
import pathlib
import sys

import numpy as np
import tifffile
from PIL import Image

a_path, b_path, out = sys.argv[1], sys.argv[2], pathlib.Path(sys.argv[3])
plant = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
out.mkdir(parents=True, exist_ok=True)
A = tifffile.memmap(a_path)
B = tifffile.memmap(b_path)
assert A.shape == B.shape, (A.shape, B.shape)
W = np.array([0.2126, 0.7152, 0.0722], np.float32)
step = 1  # full resolution: a glint is a few pixels
ya = np.empty(A.shape[:2], np.float32)
yb = np.empty(B.shape[:2], np.float32)
for r0 in range(0, A.shape[0], 512):
    ya[r0:r0 + 512] = A[r0:r0 + 512, :, :3] @ W
    yb[r0:r0 + 512] = B[r0:r0 + 512, :, :3] @ W
body = float(np.median(yb[yb > 0]))
p99 = float(np.percentile(yb, 99))
if plant != 1.0:
    ya = np.where(yb > 4 * p99, ya * plant, ya)
print(f'body (median Y of B) {body:.5f}; B p99 {p99:.5f} ({p99 / body:.1f} x body); B max {yb.max():.3f} '
      f'({yb.max() / body:.0f} x body); plant {plant}')
edges = [0.5, 2, 8, 32, 128, 512, 2048, 1e9]
ok = (yb > 0) & (ya > 0)
for lo, hi in zip(edges[:-1], edges[1:]):
    m = ok & (yb >= lo * body) & (yb < hi * body)
    n = int(m.sum())
    if n < 50:
        print(f'  Y/body {lo:>6g}-{hi:<6g}: {n} px')
        continue
    r = ya[m] / yb[m]
    q = np.percentile(r, [25, 50, 75])
    print(f'  Y/body {lo:>6g}-{hi:<6g}: {n:>9} px  A/B median {q[1]:.4f} (IQR {q[0]:.4f}-{q[2]:.4f})')

if plant == 1.0:
    # The brightest glint: the 200 px window of B with the largest sum of Y above 32 x body.
    S = 200
    hot = np.where(yb > 32 * body, yb, 0).astype(np.float64)
    c = hot.cumsum(0).cumsum(1)
    best, at = -1.0, (0, 0)
    for y in range(0, yb.shape[0] - S, 50):
        for x in range(0, yb.shape[1] - S, 50):
            s = c[y + S - 1, x + S - 1] - (c[y - 1, x + S - 1] if y else 0) - (c[y + S - 1, x - 1] if x else 0) \
                + (c[y - 1, x - 1] if x and y else 0)
            if s > best:
                best, at = s, (y, x)
    y0, x0 = at
    ca = np.asarray(A[y0:y0 + S, x0:x0 + S, :3], np.float32)
    cb = np.asarray(B[y0:y0 + S, x0:x0 + S, :3], np.float32)
    white = float(np.percentile(cb @ W, 99.9))

    def srgb(v):
        v = np.clip(v / white, 0, 1)
        return np.where(v <= 0.0031308, 12.92 * v, 1.055 * np.power(v, 1 / 2.4) - 0.055)

    ra = np.clip(np.log2(np.maximum(ca @ W, 1e-9) / np.maximum(cb @ W, 1e-9)), -1, 1)
    ratio = np.repeat(((ra + 1) / 2)[..., None], 3, axis=2)
    gap = np.ones((S, 4, 3))
    panel = np.concatenate([srgb(ca), gap, srgb(cb), gap, ratio], axis=1)
    name = f'butterfly-glint-x{x0}-y{y0}-{S}px-ladder-on-off-ratio.png'
    Image.fromarray((panel * 255 + 0.5).astype(np.uint8)).save(out / name)
    yy, xx = np.unravel_index(np.argmax(cb @ W), (S, S))
    print(f'crop {name}: origin x {x0} y {y0}, {S} px native; white {white:.3f} ({white / body:.0f} x body); '
          f'peak Y A {float((ca @ W)[yy, xx]):.3f} B {float((cb @ W)[yy, xx]):.3f} at ({x0 + xx}, {y0 + yy}); '
          f'crop Y>32 x body: A/B median {float(np.median((ca @ W)[(cb @ W) > 32 * body] / (cb @ W)[(cb @ W) > 32 * body])):.4f}')
