"""Statistics of the linear master: how much sits at or above the base exposure's pin."""
import sys
import numpy as np
import tifffile

src = sys.argv[1]
m = tifffile.memmap(src)
print("shape", m.shape, m.dtype)
# sample every 2nd pixel to keep memory modest
s = np.asarray(m[::2, ::2, :3]).astype(np.float32)
for c, n in enumerate("RGB"):
    v = s[..., c]
    qs = [50, 90, 99, 99.9, 99.99, 99.999, 100]
    print(n, " ".join(f"p{q}={np.percentile(v, q):.4f}" for q in qs), "min", float(v.min()))
mx = s.max(axis=2)
for t in [0.5, 0.8, 0.9, 0.95, 1.0, 1.05, 1.2, 1.5, 2, 4, 8, 16, 32, 64]:
    print(f"max-channel >= {t:5.2f}: {100.0 * (mx >= t).mean():8.4f} % of frame")
# histogram of the max channel around 1.0 (the pin, in the master's units?)
h, e = np.histogram(mx, bins=np.linspace(0.5, 2.0, 61))
for i in range(len(h)):
    print(f"{e[i]:.3f}-{e[i+1]:.3f} {h[i]}")
