"""Two renders of one subject: how far apart they sit, and native crops at matched coordinates.

  python aperture-crops.py <render dir A> <render dir B> <out dir> [count=6]

Offset: phase correlation of the two linear masters' luma at full resolution on the central 4096 px
(px of the master, B's content relative to A's). Crops: 384 px at 1:1 from result.tiff (the sRGB render,
the same display transform for both), centred on the `count` most detailed 384 px cells of A (band
energy of luma) inside the subject, spread apart; B's crop is taken at the same coordinates plus the
measured offset rounded to whole px. Writes crops-<i>.png (A left, B right) and crops.json.
"""
import json
import pathlib
import sys

import numpy as np
import tifffile
from PIL import Image
from scipy import ndimage

a_dir, b_dir, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
count = int(sys.argv[4]) if len(sys.argv) > 4 else 6
out.mkdir(parents=True, exist_ok=True)


def luma(path):
    m = tifffile.memmap(str(path))
    return (np.asarray(m[..., 0], np.float32) * 0.25 + np.asarray(m[..., 1], np.float32) * 0.5
            + np.asarray(m[..., 2], np.float32) * 0.25)


A = luma(a_dir / 'master.tiff')
B = luma(b_dir / 'master.tiff')
H, W = A.shape
S = 4096
y0, x0 = (H - S) // 2, (W - S) // 2
win = np.outer(np.hanning(S), np.hanning(S)).astype(np.float32)
fa = np.fft.fft2((A[y0:y0 + S, x0:x0 + S] - A[y0:y0 + S, x0:x0 + S].mean()) * win)
fb = np.fft.fft2((B[y0:y0 + S, x0:x0 + S] - B[y0:y0 + S, x0:x0 + S].mean()) * win)
c = np.fft.ifft2(fb * np.conj(fa) / (np.abs(fa * np.conj(fb)) + 1e-9)).real
py, px = np.unravel_index(np.argmax(c), c.shape)
py = py - S if py > S // 2 else py
px = px - S if px > S // 2 else px
offset = (int(py), int(px))
print('offset of B against A (px):', offset, flush=True)
C = 384
energy = np.abs(ndimage.gaussian_filter(A, 1.0) - ndimage.gaussian_filter(A, 3.0))
level = ndimage.uniform_filter(A, C)
top = np.percentile(A, 99.5)
cells = []
for y in range(C, H - 2 * C, C // 2):
    for x in range(C, W - 2 * C, C // 2):
        if level[y + C // 2, x + C // 2] > 0.05 * top:
            cells.append((float(energy[y:y + C, x:x + C].mean() / max(level[y + C // 2, x + C // 2], 1e-6)), y, x))
cells.sort(reverse=True)
picked = []
for e, y, x in cells:
    if all(abs(y - q[1]) > 2 * C or abs(x - q[2]) > 2 * C for q in picked):
        picked.append((e, y, x))
    if len(picked) == count:
        break
del A, B, energy, level
ra = tifffile.memmap(str(a_dir / 'result.tiff'))
rb = tifffile.memmap(str(b_dir / 'result.tiff'))


def to8(a):
    a = np.asarray(a)
    if a.dtype == np.uint16:
        a = (a >> 8).astype(np.uint8)
    return a[..., :3]


rec = {'offset_b_minus_a_px': offset, 'crops': []}
for i, (e, y, x) in enumerate(picked):
    ca = to8(ra[y:y + C, x:x + C])
    cb = to8(rb[y + offset[0]:y + offset[0] + C, x + offset[1]:x + offset[1] + C])
    pair = np.concatenate([ca, np.full((C, 8, 3), 255, np.uint8), cb], 1)
    Image.fromarray(pair).save(out / ('crops-%d.png' % i))
    rec['crops'].append({'i': i, 'y': int(y), 'x': int(x), 'size': C})
(out / 'crops.json').write_text(json.dumps(rec, indent=1))
print(json.dumps(rec), flush=True)
