"""Review: today | the lane's D4 proxy (d4relief.py, reproduced: llf on the developed picture's display-linear
luminance, pivot the 1600 px window's own median) | the specification-stage proxy (d4spec.py's saved crop).

  python d4panel.py <tag> <x> <y> <s> [beta]
"""
import sys

import numpy as np
import tifffile

sys.path.insert(0, 'C:/strehl-scratch/impl/review-screen/scripts')
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/review-screen/experiments/frontier-2026-12-10/rendering')
import d3spec  # noqa: E402
import llf  # noqa: E402

tag = sys.argv[1]
x, y, s = map(int, sys.argv[2:5])
beta = float(sys.argv[5]) if len(sys.argv) > 5 else 0.6
beta_tag = f'{beta}m' if len(sys.argv) > 6 and sys.argv[6] == 'match' else f'{beta}'
full = tifffile.memmap(str(d3spec.SCR / 'dev' / tag / 'full.tiff'))
H, W, _ = full.shape
pad = 600
x0, y0 = max(0, x - pad), max(0, y - pad)
x1, y1 = min(W, x + s + pad), min(H, y + s + pad)
win = np.asarray(full[y0:y1, x0:x1]).astype(np.float64) / 65535.0
lin = np.where(win <= 0.04045, win / 12.92, ((win + 0.055) / 1.055) ** 2.4)
Y = 0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2]
mask = Y > 1e-3
l = np.log2(np.maximum(Y, 1e-5)).astype(np.float32)
piv = float(np.median(l[mask]))
out = llf.llf(l, sigma=1.0, alpha=1.0, beta=beta, pivot=piv, mask=mask)
gain = np.where(mask, 2.0 ** (out - l), 1.0)
new = np.clip(lin * gain[..., None], 0, 1)
enc = np.where(new <= 0.0031308, new * 12.92, 1.055 * new ** (1 / 2.4) - 0.055)
lane = np.round(enc * 65535).astype(np.uint16)[y - y0:y - y0 + s, x - x0:x - x0 + s]
today = np.asarray(full[y:y + s, x:x + s])
spec = np.load(d3spec.SCR / 'd4' / tag / f'crop-x{x}-y{y}-s{s}-relief{beta_tag}.npy')
g = gain[y - y0:y - y0 + s, x - x0:x - x0 + s]
gm = mask[y - y0:y - y0 + s, x - x0:x - x0 + s]
print(tag, 'lane proxy: window pivot log2 %.2f, gain stops p5/p50/p95 %s' % (
    piv, np.round(np.percentile(np.log2(g[gm]), [5, 50, 95]), 2)))
for name, p in (('lane', lane), ('spec', spec)):
    yo = d3spec.dec(today / 65535.0) @ np.array([0.2126, 0.7152, 0.0722])
    yp = d3spec.dec(p / 65535.0) @ np.array([0.2126, 0.7152, 0.0722])
    sel = yo > 1e-3
    r = np.log2(np.maximum(yp[sel], 1e-6) / np.maximum(yo[sel], 1e-6))
    print('  %s: display luminance change, stops p5/p50/p95 %s; mean display luminance x%.2f' % (
        name, np.round(np.percentile(r, [5, 50, 95]), 2), yp.mean() / yo.mean()))
print(d3spec.panel(f'd4-{tag}-full-x{x}-y{y}-s{s}-today-laneproxy-specstage-relief{beta_tag}', [today, lane, spec],
                   ['today', 'lane proxy (after the finish)', 'relief on the master (spec stage)']))
