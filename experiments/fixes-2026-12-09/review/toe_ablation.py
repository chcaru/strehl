"""Ablation of the toe in DisplayBaseline::place on owner masters' ground (same mask as ground_check.py).

  python toe_ablation.py <owner master folder> [...]

Arms on the same ground pixels, baseline only (no recipe), 8-bit view codes:
  product   soft toe, gain = min(soft / l, s) * exposure_gain  (image.rs DisplayBaseline::place)
  no-toe    gain = s: straight linear placement, clip at 0
  toe-only  gain = soft / l, no cap: what the toe alone would do
  black+    black raised to the ground's 99th-percentile luma, product formula otherwise
Plus the ground's per-channel linear level in units of (white - black), and B/G.
Prints, per arm, the share of ground pixels whose largest channel code is 0 / 1-2 / >= 3.
"""
import json
import pathlib
import re
import sys

import numpy as np
import tifffile
from scipy import ndimage

B = 64


def baseline(path):
    d = tifffile.TiffFile(path).pages[0].description
    return json.loads(re.search(r'DisplayBaseline: (\{.*?\})', d).group(1))


def luma(v):
    return 0.2126 * v[..., 0] + 0.7152 * v[..., 1] + 0.0722 * v[..., 2]


def place(v, b, arm):
    l = np.maximum(luma(v), 0.0)
    s = 1.0 / (b['white'] - b['black'])
    y = (l - b['black']) * s
    soft = 0.5 * (y + np.sqrt(y * y + 0.004 ** 2))
    lz = np.where(l > 0, l, 1.0)
    if arm == 'no-toe':
        g = np.full_like(l, s)
    elif arm == 'toe-only':
        g = soft / lz
    else:
        g = np.minimum(soft / lz, s)
    g = np.where(l > 0, g, 0.0) * b['exposure_gain']
    return v * g[..., None]


def view(v, b, arm):
    x = np.clip(place(v, b, arm), 0, 1)
    x = np.where(x <= 0.0031308, 12.92 * x, 1.055 * x ** (1 / 2.4) - 0.055)
    x = x + (x * x * (3 - 2 * x) - x) * b['contrast']
    return np.floor(np.clip(x, 0, 1) * 255 + 0.5).astype(np.int64)


def share(c):
    m = c.max(axis=-1)
    return [round(float((m == 0).mean()), 4), round(float(((m >= 1) & (m <= 2)).mean()), 4), round(float((m >= 3).mean()), 4)]


out = {}
for folder in map(pathlib.Path, sys.argv[1:]):
    b = baseline(folder / 'master.tiff')
    m = tifffile.memmap(folder / 'master.tiff')
    H, W = m.shape[:2]
    ny, nx = H // B, W // B
    p99 = np.zeros((ny, nx))
    mx = np.zeros((ny, nx))
    for j in range(ny):
        L = luma(np.asarray(m[j * B:(j + 1) * B, :nx * B], np.float32)).reshape(B, nx, B).transpose(1, 0, 2).reshape(nx, -1)
        p99[j] = np.percentile(L, 99, axis=1)
        mx[j] = L.max(axis=1)
    rng = b['white'] - b['black']
    ground = (p99 < b['black'] + 0.01 * rng) & ~ndimage.binary_dilation(mx > b['black'] + 0.10 * rng, iterations=2)
    idx = np.argwhere(ground)
    pick = idx[np.random.default_rng(1).choice(len(idx), min(400, len(idx)), replace=False)]
    lin = np.stack([np.asarray(m[j * B:(j + 1) * B, i * B:(i + 1) * B], np.float32) for j, i in pick])
    res = {'baseline': b}
    for arm in ('product', 'no-toe', 'toe-only'):
        res[arm] = share(view(lin, b, arm))
    b2 = dict(b, black=float(np.percentile(luma(lin), 99)))
    res['black+'] = share(view(lin, b2, 'product'))
    lvl = (lin - b['black']) / rng
    res['ground_level_range_units_p50_RGB'] = [float(np.median(lvl[..., k])) for k in range(3)]
    res['B_over_G_median'] = float(np.median(lin[..., 2]) / max(np.median(lin[..., 1]), 1e-12))
    out[folder.name] = res
    print(folder.name, json.dumps(res))
pathlib.Path(__file__).with_name('results').mkdir(exist_ok=True)
json.dump(out, open(pathlib.Path(__file__).with_name('results') / 'toe-ablation.json', 'w'), indent=1)
