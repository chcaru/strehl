"""qf-review-fusion: the depth window's measures on a windowed master, registered to the all-plane master.

    python -I window-measure.py <ref master> <master> [...]

Each windowed render solved its own alignment, so its framing can differ from the reference's by a shift. The
shift is measured by phase correlation of log green over the region (4600..5900, 4300..5300) and the boxes are
read at the shifted place. Per master: the shift; the any-colour and green speckle counts (wfspeckle rule) per
10 000 px in the band edge (5500, 4760, 80 x 230), beside the leg (5130, 4610, 200 x 60), the stripe body (5340,
4770, 128 x 128) and four flat dim boxes away from any stripe; the stripe's level (median luma of the stripe body
box and of (4880, 4530, 128 x 128)); the pink patch: magenta px (patchvals rule) in r 20 about (4849, 4809).
"""
import sys

import numpy as np
import tifffile

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-review-fusion/scripts')
from wfspeckle import detect, read  # noqa: E402

LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)
BOXES = {'edge': (5500, 4760, 80, 230), 'leg': (5130, 4610, 200, 60), 'stripe': (5340, 4770, 128, 128),
         'flat1': (4080, 5320, 80, 230), 'flat2': (6400, 4040, 80, 230), 'flat3': (3880, 5120, 80, 230),
         'flat4': (3520, 4400, 80, 230)}
REG = (4600, 4300, 1300, 1000)


def shift(ref, m):
    x, y, w, h = REG
    a = np.log(np.maximum(np.asarray(ref[y:y + h, x:x + w, 1]).astype(np.float64), 1e-4))
    b = np.log(np.maximum(np.asarray(m[y:y + h, x:x + w, 1]).astype(np.float64), 1e-4))
    a -= a.mean()
    b -= b.mean()
    win = np.outer(np.hanning(h), np.hanning(w))
    fa, fb = np.fft.fft2(a * win), np.fft.fft2(b * win)
    r = fb * np.conj(fa)
    c = np.real(np.fft.ifft2(r / np.maximum(np.abs(r), 1e-12)))
    iy, ix = np.unravel_index(np.argmax(c), c.shape)
    dy = iy if iy < h // 2 else iy - h
    dx = ix if ix < w // 2 else ix - w
    return int(dx), int(dy), float(c.max())


ref = tifffile.memmap(sys.argv[1], mode='r')
for p in sys.argv[1:]:
    m = tifffile.memmap(p, mode='r')
    dx, dy, peak = shift(ref, m)
    out = []
    for name, (x, y, w, h) in BOXES.items():
        sa, sg = detect(read(m, x + dx, y + dy, w, h))
        out.append('%s %.0f/%.0f' % (name, 1e4 * sa.mean(), 1e4 * sg.mean()))
    lv = []
    for (x, y) in ((5340, 4770), (4880, 4530)):
        a = np.asarray(m[y + dy:y + dy + 128, x + dx:x + dx + 128]).astype(np.float32)
        lv.append(float(np.median(a @ LUMA)))
    cx, cy, r = 4849 + dx, 4809 + dy, 20
    a = np.asarray(m[cy - r:cy + r + 1, cx - r:cx + r + 1]).astype(np.float64)
    R, G, B = a[..., 0], a[..., 1], a[..., 2]
    mx = a.max(-1)
    plateau = (np.abs(R - G) < 1e-3) & (np.abs(B - G) < 1e-3) & (mx > 1)
    mag = (mx > 1) & ~plateau & (G < 0.85 * (R + B) / 2)
    print('%s\n  shift (%+d, %+d) peak %.2f | any/green per 10 000 px: %s | stripe level %.2f, %.2f | pink patch '
          'magenta px %d, max %.1f' % (p, dx, dy, peak, '  '.join(out), lv[0], lv[1], int(mag.sum()), mx.max()))
