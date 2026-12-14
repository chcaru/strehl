"""D4 (Relief, a local Laplacian step) as a proxy on the owner's developed pictures (lane screen-rest).

  python d4relief.py <tag> <x> <y> <s> [beta]

The research round's operator (experiments/frontier-2026-12-10/rendering/llf.py: log2 luminance, sigma 1 stop,
alpha 1, beta 0.6, levels to the coarsest, residual about the subject's median level, matte-normalised pyramids)
is run on the display-linear luminance of the developed picture over a 1600 px window around the crop, and its
gain is applied to the three channels; the ground (luminance at or under 1e-3, about 3 sRGB codes) carries no weight and keeps its
value. The specification runs it on the scene-linear master before the finish, so this is a proxy for the look,
not the item: anything read from it is DERIVED.
"""
import sys

import numpy as np

import sr

sys.path.insert(0, 'C:/strehl-scratch/impl/wt/screen-rest/experiments/frontier-2026-12-10/rendering')
import llf  # noqa: E402

tag = sys.argv[1]
x, y, s = map(int, sys.argv[2:5])
beta = float(sys.argv[5]) if len(sys.argv) > 5 else 0.6
full = sr.load(tag, 'full')
H, W, _ = full.shape
pad = 600
x0, y0 = max(0, x - pad), max(0, y - pad)
x1, y1 = min(W, x + s + pad), min(H, y + s + pad)
win = full[y0:y1, x0:x1].astype(np.float64) / 65535.0
lin = np.where(win <= 0.04045, win / 12.92, ((win + 0.055) / 1.055) ** 2.4)
Y = 0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2]
mask = Y > 1e-3
l = np.log2(np.maximum(Y, 1e-5)).astype(np.float32)
piv = float(np.median(l[mask])) if mask.any() else None
out = llf.llf(l, sigma=1.0, alpha=1.0, beta=beta, pivot=piv, mask=mask)
gain = np.where(mask, 2.0 ** (out - l), 1.0)
new = np.clip(lin * gain[..., None], 0, 1)
enc = np.where(new <= 0.0031308, new * 12.92, 1.055 * new ** (1 / 2.4) - 0.055)
new16 = np.round(enc * 65535).astype(np.uint16)
cy, cx = y - y0, x - x0
a = full[y:y + s, x:x + s]
b = new16[cy:cy + s, cx:cx + s]
ground = ~mask[cy:cy + s, cx:cx + s]
print(tag, x, y, s, 'beta', beta, 'pivot log2', round(piv, 2), 'ground px', int(ground.sum()),
      'ground changed', int((b[ground] != a[ground]).any(axis=-1).sum()))
print(sr.panel(f'd4-{tag}-full-x{x}-y{y}-s{s}-today-vs-relief{beta}', [a, b], ['today', f'relief beta {beta} (proxy)']))
