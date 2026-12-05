"""Where, if anywhere, do the two green photosite types disagree? Largest local (G1 - G2) / (G1 + G2) over 8x8 quad blocks.

usage: green_split2.py <tile> <kind> <plane> ...
Blocks kept: mean green sum above 300 DN, no sample above 0.8 pin, and the SUM g1+g2 smooth (so scene detail is excluded).
Prints the distribution of block imbalance and the 5 worst blocks with their brightness.
"""
import sys
import numpy as np
import tilelib as tl

name, kind = sys.argv[1], sys.argv[2]
cube = tl.cube(name, kind)
Bq = 8
for k in (int(a) for a in sys.argv[3:]):
    c = np.asarray(cube[k]).astype(np.float32) - tl.BLACK
    g1, g2 = c[0::2, 1::2], c[1::2, 0::2]
    r, b = c[0::2, 0::2], c[1::2, 1::2]
    h, w = (g1.shape[0] // Bq) * Bq, (g1.shape[1] // Bq) * Bq

    def blk(a, f=np.mean):
        return f(a[:h, :w].reshape(h // Bq, Bq, w // Bq, Bq), axis=(1, 3))

    s = blk(g1 + g2)
    d = blk(g1 - g2) / np.maximum(s, 1)
    mx = np.maximum(blk(g1, np.max), blk(g2, np.max))
    # smoothness of the sum on the block grid: neighbours within 15 %
    sm = np.ones_like(s, bool)
    sm[1:-1, 1:-1] = (np.abs(s[1:-1, 1:-1] - s[:-2, 1:-1]) < 0.15 * s[1:-1, 1:-1]) & (np.abs(s[1:-1, 1:-1] - s[2:, 1:-1]) < 0.15 * s[1:-1, 1:-1]) & \
                     (np.abs(s[1:-1, 1:-1] - s[1:-1, :-2]) < 0.15 * s[1:-1, 1:-1]) & (np.abs(s[1:-1, 1:-1] - s[1:-1, 2:]) < 0.15 * s[1:-1, 1:-1])
    ok = (s > 300) & (mx < 0.8 * tl.PIN) & sm
    if ok.sum() < 20:
        print(f"plane {k}: {int(ok.sum())} blocks")
        continue
    dd = d[ok]
    noise = np.sqrt(2 * (0.5 * s[ok] / 2.2 + 3) / Bq ** 2) / s[ok]  # rough shot-noise sd of the block imbalance (gain about 2.2 e-/DN assumed)
    z = dd / noise
    order = np.argsort(-np.abs(dd))[:5]
    ys, xs = np.nonzero(ok)
    worst = "; ".join(f"{dd[o] * 100:+.1f}% at quad ({xs[o] * Bq},{ys[o] * Bq}) sum {s[ok][o]:.0f}" for o in order)
    print(f"plane {k}: {int(ok.sum())} blocks  imbalance p1/p50/p99 {np.percentile(dd, 1) * 100:+.2f}/{np.median(dd) * 100:+.2f}/{np.percentile(dd, 99) * 100:+.2f}%  "
          f"share beyond 3% {(np.abs(dd) > 0.03).mean() * 100:.2f}%  |z| p99 {np.percentile(np.abs(z), 99):.1f}  worst: {worst}")
