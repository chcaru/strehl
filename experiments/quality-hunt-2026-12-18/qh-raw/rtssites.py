"""Swinging (noisy) sites from a dark set: per-site temporal sd over all frames, active area, saved for sd at or
over T (DN) with their colour, as `<out>-noisy.npz` (fields x, y, c, ex = sd, as specks.py reads them).
Usage: python rtssites.py DIR OUT.npz T"""
import os, sys
import numpy as np
import rawio
d, out, T = sys.argv[1], sys.argv[2], float(sys.argv[3])
fi = rawio.frame_index(d); names = sorted(fi)
acc = acc2 = None
for n in names:
    p = rawio.restore(os.path.join(d, n + ".straw"), os.path.join(rawio.TMP, "rts"))
    a, info = rawio.read_tiff(p); os.remove(p)
    act, _ = rawio.active(a, info)
    x = act.astype(np.float32) - 512
    if acc is None: acc = np.zeros_like(x); acc2 = np.zeros_like(x)
    acc += x; acc2 += x * x
k = len(names); m = acc / k; sd = np.sqrt(np.maximum(acc2 / k - m * m, 0) * k / (k - 1))
for t in (4, 6, 8, 12, 20):
    print(f"sd >= {t} DN: {(sd >= t).sum()} sites ({100 * (sd >= t).mean():.4f} %)")
ys, xs = np.nonzero(sd >= T)
np.savez_compressed(out, x=xs, y=ys, c=(ys % 2) * 2 + (xs % 2), ex=sd[ys, xs], mean=m[ys, xs])
print("saved", len(xs))
