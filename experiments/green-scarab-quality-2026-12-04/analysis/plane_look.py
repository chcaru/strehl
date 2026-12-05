"""Look at one plane's base and highlight frames: overviews, clip census, ratio.

usage: plane_look.py <raw_dir> <out_dir> <tag> <base_frame> <hl_frame>
"""
import sys
import numpy as np
from PIL import Image
import gsraw

raw, out, tag, fb, fh = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5])
b, idx, white, wb = gsraw.load(f"{raw}/frame-{fb:06d}.ARW")
h, _, white_h, _ = gsraw.load(f"{raw}/frame-{fh:06d}.ARW")
print("white-black", white, "wb", wb, "pattern", idx.tolist(), "shape", b.shape)
print("base max", b.max(), "hl max", h.max())
pin = 0.95 * white
for name, a in (("base", b), ("hl", h)):
    line = []
    for (dy, dx), (c, p) in gsraw.planes(a, idx).items():
        line.append(f"{'RGB'[c]}{dy}{dx}: pinned {100.0 * (p >= pin).mean():.4f}% p99.9 {np.percentile(p, 99.9) / white:.4f} median {np.median(p) / white:.5f}")
    print(name, " | ".join(line))
# ratio where both are well exposed: base in [0.05, 0.8] of white and highlight above 40 DN
m = (b > 0.05 * white) & (b < 0.8 * white) & (h > 40)
print("ratio base/hl median", float(np.median(b[m] / h[m])), "sites", int(m.sum()))
rb = gsraw.half_rgb(b, idx)
rh = gsraw.half_rgb(h, idx)
ratio = float(np.median(b[m] / h[m])) if m.sum() > 100 else 80.0
# how far above the base pin does the highlight frame say the scene goes
est = rh * ratio / white
mx = est.max(axis=2)
for t in (1, 2, 4, 8, 16, 32, 64):
    print(f"scene (from the short frame) >= {t:2d} x base full scale: {100.0 * (mx >= t).mean():.4f} % of quads")
print("short frame own pin: ", 100.0 * (rh.max(axis=2) >= pin).mean(), "% of quads")


def ov(rgb, gain, name):
    a = gsraw.show(rgb, white, wb, gain)
    im = Image.fromarray(a)
    im = im.resize((1584, int(1584 * a.shape[0] / a.shape[1])), Image.BILINEAR)
    im.save(f"{out}/{tag}-{name}.jpg", quality=90)


ov(rb, 1.0, "base-g1")
ov(rb, 16.0, "base-g16")
ov(rh, ratio, "hl-as-base-g1")
ov(rh, ratio / 16.0, "hl-g1over16")
np.save(f"{out}/{tag}-ratio.npy", np.array([ratio]))
