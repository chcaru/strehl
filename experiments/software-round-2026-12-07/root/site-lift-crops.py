"""Matched site-lift off/on crops of smooth butterfly body (root, 2026-12-08).

python root-crops.py <off dir> <on dir> <out dir>
Picks 256 px tiles on the OFF sRGB result: subject level (luma 0.12..0.85 of max), lowest
gradient energy relative to level, not touching. Writes per tile: off | on at native scale, and the
same pair with an identical local contrast stretch (x4 about the tile mean) so mid-band noise is
visible. Prints per-tile band power ratio on/off at 0.05..0.25 cycles/px (luma, 8-bit sRGB).
"""
import pathlib
import sys

import numpy as np
import tifffile
from PIL import Image

off_dir, on_dir, out = map(pathlib.Path, sys.argv[1:4])
out.mkdir(parents=True, exist_ok=True)


def load(d):
    a = tifffile.imread(d / 'result.tiff').astype(np.float32)
    return a / (65535.0 if a.max() > 255 else 255.0)


off, on = load(off_dir), load(on_dir)
assert off.shape == on.shape, (off.shape, on.shape)
H, W = off.shape[:2]
luma = off[..., :3] @ np.array([0.2126, 0.7152, 0.0722], np.float32)
T = 256
gy, gx = np.gradient(luma)
g2 = gy * gy + gx * gx
cands = []
for y in range(T, H - 2 * T, T // 2):
    for x in range(T, W - 2 * T, T // 2):
        L = luma[y:y + T, x:x + T]
        m = float(L.mean())
        if not (0.12 < m < 0.85) or float(L.min()) < 0.05:
            continue
        cands.append((float(g2[y:y + T, x:x + T].mean()) / (m * m), x, y, m))
cands.sort()
picked = []
for e, x, y, m in cands:
    if all(abs(x - px) >= T or abs(y - py) >= T for _, px, py, _ in picked):
        picked.append((e, x, y, m))
    if len(picked) == 6:
        break


def band(img):
    f = np.fft.fftshift(np.abs(np.fft.fft2(img - img.mean())) ** 2)
    fy = np.fft.fftshift(np.fft.fftfreq(img.shape[0]))[:, None]
    fx = np.fft.fftshift(np.fft.fftfreq(img.shape[1]))[None, :]
    r = np.hypot(fy, fx)
    return float(f[(r >= 0.05) & (r < 0.25)].sum()), float(f[r >= 0.25].sum())


to8 = lambda a: Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))
for e, x, y, m in picked:
    a, b = off[y:y + T, x:x + T, :3], on[y:y + T, x:x + T, :3]
    la, lb = luma[y:y + T, x:x + T], b @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    (ma, ha), (mb, hb) = band(la), band(lb)
    mu = a.mean(axis=(0, 1))
    sa, sb = (a - mu) * 4 + 0.5, (b - mu) * 4 + 0.5
    gap = np.ones((T, 8, 3), np.float32)
    pair = np.concatenate([a, gap, b], 1)
    pair_s = np.concatenate([sa, gap, sb], 1)
    name = f's2-body-x{x}-y{y}-{T}px'
    to8(pair).save(out / f'{name}-off-on.png')
    to8(pair_s).save(out / f'{name}-off-on-stretch4.png')
    print(f'{name}: level {m:.3f}, mid band on/off {mb / ma:.3f}, high band on/off {hb / ha:.3f}')
