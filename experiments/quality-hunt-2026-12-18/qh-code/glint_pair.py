"""qh-code-07, render pair: the glint layer's weight scale 2^-10 (today) against 2^-24 (the prototype),
same branch build, same capture, same environment.

    python -I glint_pair.py <master today> <master scale 2^-24> <out prefix>

1. Where the two masters differ at all (share of samples, by luminance), as a control: the layer's mask
   only.
2. The brightest glints: local maxima of today's luminance over 32 x the frame's median visible light,
   at least 16 px apart; per glint, the peak and the area over half the peak in each arm, and the
   share of each glint's light within 1 px of its peak (a sharpness measure that cannot be fooled by a
   uniform scale).
3. Crops, 200 x 200 at native scale around the three glints that change most, the same display transform
   for both arms (luminance / the crop's 99.9th percentile of today, clipped, sRGB-coded).
"""
import sys

import imagecodecs
import numpy as np
import tifffile

a_path, b_path, prefix = sys.argv[1], sys.argv[2], sys.argv[3]
Y = np.array([0.2126, 0.7152, 0.0722], np.float32)
ma = tifffile.memmap(a_path, mode='r')
mb = tifffile.memmap(b_path, mode='r')
h, w, _ = ma.shape
la = np.empty((h, w), np.float32)
lb = np.empty((h, w), np.float32)
diff = 0
for y0 in range(0, h, 512):
    a = np.asarray(ma[y0:y0 + 512], np.float32)
    b = np.asarray(mb[y0:y0 + 512], np.float32)
    la[y0:y0 + 512] = a @ Y
    lb[y0:y0 + 512] = b @ Y
    diff += int((a != b).any(axis=2).sum())
print(f'samples that differ: {diff} of {h * w} ({100 * diff / (h * w):.3f} %)')
vis = la > np.percentile(la, 50)
med = float(np.median(la[vis]))
thr = 32 * med
print(f'median visible luminance {med:.4f}; glint threshold {thr:.3f}')
# local maxima over a 33 px window, coarse: blocks of 16 px
cand = []
B = 16
for by in range(1, h // B - 1):
    for bx in range(1, w // B - 1):
        blk = la[by * B:(by + 1) * B, bx * B:(bx + 1) * B]
        v = float(blk.max())
        if v < thr:
            continue
        iy, ix = np.unravel_index(int(blk.argmax()), blk.shape)
        cand.append((v, by * B + iy, bx * B + ix))
cand.sort(reverse=True)
peaks = []
for v, y, x in cand:
    if all(abs(y - py) > 16 or abs(x - px) > 16 for _, py, px in peaks):
        peaks.append((v, y, x))
print(f'glints over the threshold, at least 16 px apart: {len(peaks)}')
rows = []
for v, y, x in peaks:
    if y < 8 or x < 8 or y > h - 9 or x > w - 9:
        continue
    pa, pb = la[y - 7:y + 8, x - 7:x + 8], lb[y - 7:y + 8, x - 7:x + 8]
    base_a, base_b = np.percentile(pa, 10), np.percentile(pb, 10)
    core_a = (pa[6:9, 6:9] - base_a).sum() / max((pa - base_a).sum(), 1e-9)
    core_b = (pb[6:9, 6:9] - base_b).sum() / max((pb - base_b).sum(), 1e-9)
    area_a = int((pa > 0.5 * pa.max()).sum())
    area_b = int((pb > 0.5 * pb.max()).sum())
    rows.append((y, x, float(pa.max()), float(pb.max()), area_a, area_b, core_a, core_b))
rows = np.array(rows)
if len(rows):
    changed = np.abs(rows[:, 3] / rows[:, 2] - 1) > 1e-6
    print(f'glints changed by the prototype: {int(changed.sum())} of {len(rows)}')
    for name, sel in (('all glints', np.ones(len(rows), bool)), ('changed glints', changed)):
        r = rows[sel]
        if not len(r):
            continue
        print(f'{name} ({len(r)}): peak ratio proto/today median {np.median(r[:, 3] / r[:, 2]):.3f} '
              f'(p10 {np.percentile(r[:, 3] / r[:, 2], 10):.3f}, p90 {np.percentile(r[:, 3] / r[:, 2], 90):.3f}); '
              f'area over half peak median {np.median(r[:, 4]):.0f} -> {np.median(r[:, 5]):.0f} px; '
              f'share of light within 1 px of the peak median {np.median(r[:, 6]):.3f} -> {np.median(r[:, 7]):.3f}')
    order = np.argsort(-np.abs(np.log(np.maximum(rows[:, 3], 1e-9) / np.maximum(rows[:, 2], 1e-9))))
    enc = lambda v: np.where(v <= 0.0031308, 12.92 * v, 1.055 * np.maximum(v, 0) ** (1 / 2.4) - 0.055)
    for k in order[:3]:
        y, x = int(rows[k, 0]), int(rows[k, 1])
        y0, x0 = max(0, y - 100), max(0, x - 100)
        ca = np.asarray(ma[y0:y0 + 200, x0:x0 + 200], np.float32)
        cb = np.asarray(mb[y0:y0 + 200, x0:x0 + 200], np.float32)
        top = np.percentile(ca @ Y, 99.9)
        for name, c in (('today', ca), ('scale24', cb)):
            imagecodecs.imwrite(f'{prefix}-x{x0}-y{y0}-s200-{name}.png',
                                (enc(np.clip(c / top, 0, 1)) * 255 + 0.5).astype(np.uint8))
        print(f'crop origin ({x0}, {y0}) 200 px: glint peak {rows[k, 2]:.2f} -> {rows[k, 3]:.2f}, '
              f'core share {rows[k, 6]:.3f} -> {rows[k, 7]:.3f}, display white {top:.2f}')
