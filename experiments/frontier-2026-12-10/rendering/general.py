"""The proposed default on further subjects, from the master alone (no product key export at hand).

  python general.py <master.tiff> <tag> [target]

The ground key is emulated (crates/strehl-edit/src/ground-key.rs, in outline): ground blocks are 32 px blocks
whose median luminance is at most twice the frame's 5th percentile of block medians and whose 95th
percentile is at most 1.5 times their median; the key is the master's luminance less the ground's median,
Gaussian 2 px, maximum over a disc of 8 px; its threshold is one stop over the key's 99.9th percentile on
ground blocks whose eight neighbours are ground, with a one-stop feather. If the ground blocks cover under 5 % of the frame there is no
ground: pedestal 0, matte 1. An emulation for overviews, not the product's key.

Writes box-6 overviews: A the product default (keyed), P the proposed chain (de-veil, Body on the target,
luminance shoulder, OKLab finish), and prints the numbers the automatic placement used.
"""
import json
import pathlib
import sys

import numpy as np
from scipy import ndimage as ndi

import rl
import pipe

m = rl.Master(sys.argv[1])
tag = sys.argv[2]
target = float(sys.argv[3]) if len(sys.argv) > 3 else 0.08
f = 6
H, W = m.H // f * f, m.W // f * f
small = np.zeros((H // f, W // f, 3), np.float32)
B = 32
bh, bw = m.H // B, m.W // B
med = np.zeros((bh, bw), np.float32)
p95 = np.zeros((bh, bw), np.float32)
for y0 in range(0, bh * B, B * 16):
    blk = np.asarray(m.px[y0:y0 + B * 16], np.float32)
    n = blk.shape[0] // B
    y = rl.luma(blk[:n * B, :bw * B]).reshape(n, B, bw, B).transpose(0, 2, 1, 3).reshape(n, bw, B * B)
    med[y0 // B:y0 // B + n] = np.median(y, -1)
    p95[y0 // B:y0 // B + n] = np.percentile(y, 95, -1)
floor = np.percentile(med, 5)
ground = (med <= 2.0 * max(floor, 1e-9)) & (p95 <= 1.5 * np.maximum(med, 1e-9)) & (med <= (m.white - m.black) / 128.0)
share = float(ground.mean())
interior = ndi.binary_erosion(ground, structure=np.ones((3, 3), bool))   # ground blocks whose eight neighbours are ground
has_ground = share >= 0.05
ped = np.zeros(3, np.float32)
sy = 0.0
if has_ground:
    vals = []
    gy, gx = np.nonzero(ground)
    pick = np.random.default_rng(0).choice(len(gy), min(len(gy), 600), replace=False)
    for i in pick:
        vals.append(np.asarray(m.px[gy[i] * B:(gy[i] + 1) * B, gx[i] * B:(gx[i] + 1) * B], np.float32).reshape(-1, 3))
    g = np.concatenate(vals)
    ped = np.median(g, 0).astype(np.float32)
    yl = rl.luma(g - ped)
    sy = float(1.4826 * np.median(np.abs(yl - np.median(yl))))
ped_y = float(rl.luma(ped[None, :])[0])
# the key at native size, reduced to the overview by the mean
matte_small = np.ones(small.shape[:2], np.float32)
keys_ground = []
ys, tops = [], []
ground_up = None
for y0 in range(0, H, f * 128):
    y1 = min(H, y0 + f * 128)
    a, b = max(0, y0 - 16), min(m.H, y1 + 16)
    v = np.asarray(m.px[a:b, :W], np.float32)
    if has_ground:
        k = ndi.maximum_filter(ndi.gaussian_filter(rl.luma(v) - ped_y, 2), footprint=np.hypot(*np.mgrid[-8:9, -8:9]) <= 8)
        k = k[y0 - a:y0 - a + (y1 - y0)]
        gb = np.repeat(np.repeat(interior[y0 // B:-(-y1 // B)], B, 0), B, 1)[(y0 % B):(y0 % B) + (y1 - y0), :W]
        if gb.shape == k.shape and gb.any():
            keys_ground.append(k[gb][::7])
    v = v[y0 - a:y0 - a + (y1 - y0)]
    hh = v.shape[0] // f
    small[y0 // f:y0 // f + hh] = v[:hh * f].reshape(hh, f, W // f, f, 3).mean((1, 3))
thr = 2.0 * float(np.percentile(np.concatenate(keys_ground), 99.9)) if has_ground else 0.0
if has_ground:
    for y0 in range(0, H, f * 128):
        y1 = min(H, y0 + f * 128)
        a, b = max(0, y0 - 16), min(m.H, y1 + 16)
        v = np.asarray(m.px[a:b, :W], np.float32)
        k = ndi.maximum_filter(ndi.gaussian_filter(rl.luma(v) - ped_y, 2), footprint=np.hypot(*np.mgrid[-8:9, -8:9]) <= 8)[y0 - a:y0 - a + (y1 - y0)]
        t = np.clip(np.log2(np.maximum(k, 1e-12) / thr), 0, 1)
        mt = t * t * (3 - 2 * t)
        hh = mt.shape[0] // f
        matte_small[y0 // f:y0 // f + hh] = mt[:hh * f].reshape(hh, f, W // f, f).mean((1, 3))
        dv = pipe.deveil(v[y0 - a:y0 - a + (y1 - y0)][::3, ::3], ped, sy)
        yy = rl.luma(dv)
        ys.append(yy[mt[::3, ::3] > 0.5])
        tops.append(float(yy.max()))
else:
    for y0 in range(0, H, 512):
        yy = rl.luma(np.asarray(m.px[y0:y0 + 512:3, ::3], np.float32))
        ys.append(yy.ravel())
        tops.append(float(yy.max()))
ys = np.concatenate(ys)
median = float(np.median(ys))
gain = target / median
gain = float(np.clip(gain, 0.5, 2.0 ** 4.5))
top = max(tops) * gain
prod_median = (median + ped_y - m.black) / (m.white - m.black)
print('%s: baseline %s' % (tag, m.baseline))
print('  ground blocks %.3f of the frame (%s); pedestal %s, ground luma sigma %.3g; key threshold %.3g'
      % (share, 'keyed' if has_ground else 'no ground', np.round(ped, 6), sy, thr))
print('  subject median %.5f master (%.4f placed by the product); Body moves it %+.2f stops from the product placement; brightest sample %.0f x the body target'
      % (median, prod_median, np.log2(target / prod_median), top / target))
A = m.display(small) * matte_small[..., None]
pb = pipe.deveil(small, ped, sy) * np.float32(gain)
P = pipe.finish_ok(pb, 0.5, top, m.contrast) * matte_small[..., None]
rl.png(rl.SHARED / ('%s-default-overview-box6.png' % tag), A)
rl.png(rl.SHARED / ('%s-t%.2f-P-proposed-overview-box6.png' % (tag, target)), P)
ya, yp = rl.luma(rl.srgb_decode(np.clip(A, 0, 1))), rl.luma(rl.srgb_decode(np.clip(P, 0, 1)))
s = matte_small > 0.5
row = {'tag': tag, 'ground_share': share, 'pedestal': ped.tolist(), 'ground_sigma': sy, 'median_master': median, 'median_placed_product': prod_median,
       'body_gain_stops': float(np.log2(gain)), 'stops_from_product_placement': float(np.log2(target / prod_median)), 'top_over_target': float(top / target),
       'display_median_default': float(np.median(ya[s])), 'display_median_proposed': float(np.median(yp[s])),
       'share_over_0.9_default': float((ya[s] > 0.9).mean()), 'share_over_0.9_proposed': float((yp[s] > 0.9).mean())}
print('  display luminance of the subject, median: default %.4f, proposed %.4f; over 0.9: default %.4f, proposed %.4f'
      % (row['display_median_default'], row['display_median_proposed'], row['share_over_0.9_default'], row['share_over_0.9_proposed']))
out = pathlib.Path(__file__).resolve().parent / 'results' / 'general.json'
j = json.loads(out.read_text()) if out.exists() else {}
j[tag] = row
out.write_text(json.dumps(j, indent=1))
