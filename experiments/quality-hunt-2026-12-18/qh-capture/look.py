"""Quick look: a gamma-encoded, 8x binned green view of one ARW, with its level statistics.
Usage: python -I look.py <raw.ARW> <out.png> <gain_dn_per_e> <exposure_s>"""
import sys, numpy as np, rawpy
from PIL import Image
path, out, gain, t = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
with rawpy.imread(path) as r:
    a = r.raw_image_visible.astype(np.float32).copy()
    pat = r.raw_pattern.copy()
    black = np.array(r.black_level_per_channel, dtype=np.float32)
h, w = a.shape
h2, w2 = h // 2 * 2, w // 2 * 2
a = a[:h2, :w2]
planes = {}
for (dy, dx) in [(0, 0), (0, 1), (1, 0), (1, 1)]:
    c = int(pat[dy, dx])
    planes.setdefault(c, []).append(a[dy::2, dx::2] - black[c])
R = planes[0][0]; G = 0.5 * (planes[1][0] + planes[3][0] if 3 in planes else planes[1][0] + planes[1][1]); B = planes[2][0]
for name, p in (("R", R), ("G", G), ("B", B)):
    q = np.percentile(p, [1, 5, 25, 50, 75, 95, 99, 99.9])
    print(name, "DN pct 1,5,25,50,75,95,99,99.9:", np.round(q, 1), " e-/s:", np.round(q / gain / t, 1))
g = G[: G.shape[0] // 4 * 4, : G.shape[1] // 4 * 4].reshape(G.shape[0] // 4, 4, G.shape[1] // 4, 4).mean(axis=(1, 3))
v = np.clip(g / np.percentile(g, 99.5), 0, 1) ** (1 / 2.2)
Image.fromarray((v * 255).astype(np.uint8)).save(out)
print("view", out, g.shape)
