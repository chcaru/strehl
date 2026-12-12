"""Native side-by-side crops of two linear masters: A (left) and B (right), the same places, one display
transform (A's green 99.5th percentile of the chosen region set to 0.9, sRGB curve, 8 bit), no resampling. Places:
the `count` 384 px windows with the most fine detail over level on the mean of both masters (chosen before looking),
or given origins. Also each place's red-vs-green and blue-vs-green shift (Sobel magnitude, phase correlation) per
arm, and a 4x nearest-neighbour enlargement of the centre 96 px for the reviewer's eye (marked as enlarged).

  python pair_crops.py <A master> <B master> <prefix> [count=3] [x,y ...]
"""
import json
import sys

import numpy as np
import tifffile
from PIL import Image, ImageDraw
from skimage.registration import phase_cross_correlation


def srgb(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055)


def sob(t):
    gx = np.zeros_like(t)
    gy = np.zeros_like(t)
    gx[1:-1, 1:-1] = (t[:-2, 2:] + 2 * t[1:-1, 2:] + t[2:, 2:]) - (t[:-2, :-2] + 2 * t[1:-1, :-2] + t[2:, :-2])
    gy[1:-1, 1:-1] = (t[2:, :-2] + 2 * t[2:, 1:-1] + t[2:, 2:]) - (t[:-2, :-2] + 2 * t[:-2, 1:-1] + t[:-2, 2:])
    m = np.hypot(gx, gy)
    return m - m.mean()


a_p, b_p, prefix = sys.argv[1], sys.argv[2], sys.argv[3]
count = int(sys.argv[4]) if len(sys.argv) > 4 else 3
given = [tuple(int(v) for v in s.split(',')) for s in sys.argv[5:]]
A = tifffile.imread(a_p).astype(np.float32)[..., :3]
B = tifffile.imread(b_p).astype(np.float32)[..., :3]
n = 384
lum = 0.5 * (A.mean(2) + B.mean(2))
h, w = lum.shape
top = np.percentile(lum, 99.9)
if given:
    chosen = [(y, x) for x, y in given]
else:
    cand = []
    for y in range(64, h - n - 64, n // 2):
        for x in range(64, w - n - 64, n // 2):
            t = lum[y:y + n, x:x + n]
            lvl = float(t.mean())
            if not (0.05 * top <= lvl <= 0.7 * top):
                continue
            hp = t[1:-1, 1:-1] - 0.25 * (t[:-2, 1:-1] + t[2:, 1:-1] + t[1:-1, :-2] + t[1:-1, 2:])
            cand.append(((hp ** 2).mean() / lvl, y, x))
    cand.sort(reverse=True)
    chosen = []
    for _, y, x in cand:
        if all(abs(y - cy) >= n or abs(x - cx) >= n for cy, cx in chosen):
            chosen.append((y, x))
        if len(chosen) == count:
            break
gain = 0.9 / np.percentile(np.concatenate([A[y:y + n, x:x + n, 1].ravel() for y, x in chosen]), 99.5)
info = {'A': a_p, 'B': b_p, 'size': n, 'origins_xy': [[x, y] for y, x in chosen], 'gain': float(gain),
        'transform': "each channel x gain (A's green 99.5th pct over the places to 0.9), clip, sRGB curve, 8 bit; no resampling",
        'shifts': []}
for i, (y, x) in enumerate(chosen):
    tiles = []
    for name, M in (('A', A), ('B', B)):
        tiles.append((srgb(M[y:y + n, x:x + n] * gain) * 255 + 0.5).astype(np.uint8))
        g = sob(M[y:y + n, x:x + n, 1])
        sh = {}
        for ch, ci in (('R', 0), ('B', 2)):
            s, _, _ = phase_cross_correlation(g, sob(M[y:y + n, x:x + n, ci]), upsample_factor=50, normalization=None)
            sh[ch] = [float(-s[1]), float(-s[0])]
        info['shifts'].append({'place': i, 'arm': name, 'red_vs_green_px': sh['R'], 'blue_vs_green_px': sh['B']})
    canvas = Image.new('RGB', (2 * n + 8, n), (0, 0, 0))
    for j, t in enumerate(tiles):
        canvas.paste(Image.fromarray(t), (j * (n + 8), 0))
    d = ImageDraw.Draw(canvas)
    d.text((6, 4), 'A', fill=(255, 255, 255))
    d.text((n + 14, 4), 'B', fill=(255, 255, 255))
    canvas.save('%s-%d.png' % (prefix, i))
    c0 = n // 2 - 48
    big = Image.new('RGB', (2 * 384 + 8, 384))
    for j, t in enumerate(tiles):
        big.paste(Image.fromarray(t[c0:c0 + 96, c0:c0 + 96]).resize((384, 384), Image.NEAREST), (j * 392, 0))
    big.save('%s-%d-x4-view.png' % (prefix, i))
json.dump(info, open(prefix + '-crops.json', 'w'), indent=1)
for s in info['shifts']:
    print(s)
print('origins', info['origins_xy'])
