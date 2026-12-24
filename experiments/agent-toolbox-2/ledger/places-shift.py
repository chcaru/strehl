"""Two masters of one capture by two engines: is a place's difference a shift, a
light factor, or a change of the picture? Green, square root, 256 px places.
  python places-shift.py <old.tiff> <new.tiff>
For each place with light: the shift (phase correlation, subpixel), the light
factor, and the 99th percentile of the difference (means of 4 x 4 px, as a
share of the place's own range) before and after both are taken out."""
import sys

import numpy as np
import tifffile
from scipy import ndimage

SIDE, PAD = 256, 16


def window(path):
    t = tifffile.TiffFile(path)
    p = t.pages[0]
    f = open(path, "rb")
    h, w = p.shape[:2]
    rows = p.rowsperstrip

    def read(x, y, n):
        a = np.empty((n, n), np.float32)
        for r in range(n):
            s, inside = divmod(y + r, rows)
            f.seek(p.dataoffsets[s] + (inside * w + x) * 12)
            a[r] = np.frombuffer(f.read(n * 12), "<f4")[1::3]
        return np.sqrt(np.clip(a, 0, None))

    return read, w, h


def shift_of(a, b):
    win = np.outer(np.hanning(a.shape[0]), np.hanning(a.shape[1]))
    fa, fb = np.fft.fft2((a - a.mean()) * win), np.fft.fft2((b - b.mean()) * win)
    c = np.fft.fftshift(np.fft.ifft2(fa * np.conj(fb) / (np.abs(fa * fb) ** 0.5 + 1e-9)).real)
    m = c.shape[0] // 2
    near = c[m - 8 : m + 9, m - 8 : m + 9]
    y, x = np.unravel_index(near.argmax(), near.shape)
    if not (0 < y < 16 and 0 < x < 16):
        return None
    dy = 0.5 * (near[y - 1, x] - near[y + 1, x]) / (near[y - 1, x] - 2 * near[y, x] + near[y + 1, x])
    dx = 0.5 * (near[y, x - 1] - near[y, x + 1]) / (near[y, x - 1] - 2 * near[y, x] + near[y, x + 1])
    return y - 8 + dy, x - 8 + dx


def p99(a, b):
    d = (a - b)[: SIDE // 4 * 4, : SIDE // 4 * 4].reshape(SIDE // 4, 4, SIDE // 4, 4).mean((1, 3))
    return np.percentile(np.abs(d), 99)


ra, w, h = window(sys.argv[1])
rb, *_ = window(sys.argv[2])
# Control: a known shift and factor must be found and taken out.
t = ra(w // 2 // 2 * 2 - 600, h // 2, SIDE + 2 * PAD)
s = ndimage.shift(t, (1.3, -0.7), order=3, mode="nearest") * 1.05
print("control: planted shift (1.30, -0.70), found (%.2f, %.2f)" % tuple(-v for v in shift_of(t, s)))
rows = []
for y in range(SIDE, h - 2 * SIDE, 2 * SIDE):
    for x in range(SIDE, w - 2 * SIDE, 2 * SIDE):
        a = ra(x - PAD, y - PAD, SIDE + 2 * PAD)
        if np.median(a) < 0.08:
            continue
        b = rb(x - PAD, y - PAD, SIDE + 2 * PAD)
        s = shift_of(a, b)
        if s is None:
            continue
        c = ndimage.shift(b, s, order=3, mode="nearest")
        i = slice(PAD, -PAD)
        a, b, c = a[i, i], b[i, i], c[i, i]
        g = float((a * c).sum() / (c * c).sum())
        span = np.percentile(a, 99) - np.percentile(a, 1)
        rows.append((*s, g * g, 100 * p99(a, b) / span, 100 * p99(a, c * g) / span))
r = np.array(rows)
print(len(r), "places")
for i, name in enumerate(("shift down px", "shift across px", "light factor", "p99 as is, % of range", "p99 shift and light out")):
    print(f"  {name:26} 10/50/90 %: " + " ".join(f"{v:7.3f}" for v in np.percentile(r[:, i], (10, 50, 90))))
