"""Review of audit row 7 (ground not pure black) with a ground mask independent of the finish lane's.

  python ground_check.py <owner master folder> [...]

Mask: 64 px blocks of the master whose 99th percentile luma is under black + 1 % of (white - black) of
the master's DisplayBaseline, and that are at least 2 blocks (128 px) from any block whose max luma
exceeds black + 10 % of the range. The finish lane used a code-domain rule (48 px from code > 26, a 31
px mean below code 8) on the developed view; this one is defined on the linear master.

On that mask:
  * the engine photograph result.tiff (16 bit): share of pixels whose largest channel is 0, whose
    8-bit equivalent round(v / 257) is 0, 1-2, >= 3, and which channel carries the lift;
  * the desktop's baseline alone (no recipe): DisplayBaseline::place (the soft toe,
    image.rs), sRGB encode, display S-curve x + (smoothstep(x) - x) * contrast, 8-bit (v * 255 + 0.5)
    as u8 (display-region.rs). The recipe is not applied (the finish lane applied it through the
    product); this isolates the toe.
  * the luma level of the ground relative to the baseline black, in units of (white - black): where the
    toe puts the noise.
Control: a planted all-black block and a planted 1 % code-1 patch are counted correctly.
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


def place(v, b):
    l = np.maximum(luma(v), 0.0)
    s = 1.0 / (b['white'] - b['black'])
    y = (l - b['black']) * s
    soft = 0.5 * (y + np.sqrt(y * y + 0.004 ** 2))
    with np.errstate(divide='ignore', invalid='ignore'):
        gain = np.where(l > 0, np.minimum(soft / np.where(l > 0, l, 1), s) * b['exposure_gain'], 0.0)
    return v * gain[..., None]


def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * x ** (1 / 2.4) - 0.055)


def scurve(x, c):
    s = x * x * (3 - 2 * x)
    return x + (s - x) * c


def code8(v, b):
    return np.floor(np.clip(scurve(srgb(place(v, b)), b['contrast']), 0, 1) * 255 + 0.5).astype(np.uint8)


def share(c):
    m = c.max(axis=-1)
    return {'zero': float((m == 0).mean()), 'c1_2': float(((m >= 1) & (m <= 2)).mean()), 'ge3': float((m >= 3).mean())}


# control
ctl = np.zeros((300, 300, 3), np.uint8)
ctl[:30, :30, 2] = 1
s = share(ctl)
assert abs(s['zero'] - 0.99) < 1e-9 and abs(s['c1_2'] - 0.01) < 1e-9, s

out = {}
for folder in sys.argv[1:]:
    folder = pathlib.Path(folder)
    b = baseline(folder / 'master.tiff')
    m = tifffile.memmap(folder / 'master.tiff')
    H, W = m.shape[:2]
    ny, nx = H // B, W // B
    p99 = np.zeros((ny, nx))
    mx = np.zeros((ny, nx))
    for j in range(ny):
        rows = np.asarray(m[j * B:(j + 1) * B, :nx * B], np.float32)
        L = luma(rows).reshape(B, nx, B).transpose(1, 0, 2).reshape(nx, -1)
        p99[j] = np.percentile(L, 99, axis=1)
        mx[j] = L.max(axis=1)
    rng = b['white'] - b['black']
    bright = mx > b['black'] + 0.10 * rng
    far = ~ndimage.binary_dilation(bright, iterations=2)
    ground = (p99 < b['black'] + 0.01 * rng) & far
    idx = np.argwhere(ground)
    res = {'baseline': b, 'ground_blocks': int(ground.sum()), 'ground_share_of_image': float(ground.mean())}
    if len(idx) == 0:
        out[folder.name] = res
        print(folder.name, res)
        continue
    pick = idx[np.random.default_rng(1).choice(len(idx), min(400, len(idx)), replace=False)]
    r16 = tifffile.imread(folder / 'result.tiff')
    lin, res16 = [], []
    for j, i in pick:
        lin.append(np.asarray(m[j * B:(j + 1) * B, i * B:(i + 1) * B], np.float32))
        res16.append(np.asarray(r16[j * B:(j + 1) * B, i * B:(i + 1) * B]))
    lin = np.stack(lin)
    res16 = np.stack(res16).astype(np.int64)
    c8_photo = np.floor(res16 / 257.0 + 0.5).astype(np.int64)
    res['photograph_8bit'] = share(c8_photo)
    res['photograph_16bit_exact_zero'] = float((res16.max(axis=-1) == 0).mean())
    lifted = c8_photo.max(axis=-1) >= 1
    res['photograph_lift_channel_share_RGB'] = [float((c8_photo[..., k] >= 1)[lifted].mean()) if lifted.any() else 0.0 for k in range(3)]
    c8 = code8(lin, b)
    res['baseline_view_8bit'] = share(c8)
    y = (luma(lin) - b['black']) / rng
    res['ground_luma_in_range_units'] = {f'p{p}': float(np.percentile(y, p)) for p in (5, 25, 50, 75, 95)}
    res['ground_luma_below_black_share'] = float((y < 0).mean())
    res['ground_luma_below_minus_0.0115_share'] = float((y < -0.0115).mean())
    out[folder.name] = res
    print(folder.name, json.dumps(res, indent=None))
pathlib.Path(__file__).with_name('results').mkdir(exist_ok=True)
json.dump(out, open(pathlib.Path(__file__).with_name('results') / 'ground-check.json', 'w'), indent=1)
