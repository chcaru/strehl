"""python worst.py OUT.png [FULL.avif] FILE.tiff x,y,w,h [...] -- counts over hair boxes together, and the worst places.

The strongest departures from the 3 x 3 median on hair pixels, at most one per 100 px: 60 px at x5 round each (white 0.3
of display white for a master, so dark hairs show), with the finished picture beside it when given. Glints are kept."""
import sys

import numpy as np
from PIL import Image

from crop import Picture, code
from detect import detect, hair, white

files = [a for a in sys.argv[2:] if a.endswith(('.tiff', '.avif'))]
pics = [(Picture(f), white(f) if f.endswith('.tiff') else 1.) for f in files]
m, w = next(p for p, f in zip(pics, files) if f.endswith('.tiff'))
N, K, L, J, best = 0, 0, 0, 0, []
for a in [a for a in sys.argv[2:] if a not in files]:
    x, y, ww, hh = (int(v) for v in a.split(','))
    v = m.cut(x, y, ww, hh) / w
    h = hair(v)
    d, k, l = detect(v)
    N, K, L, J = N + h.sum(), K + (k & h).sum(), L + (l & h).sum(), J + ((d >= 2) & h).sum()
    s = np.where(h, d, 0)
    for i in np.argsort(s.ravel())[::-1][:4000]:
        yy, xx = divmod(int(i), ww)
        best.append((float(s[yy, xx]), x + xx, y + yy, bool(l[yy, xx])))
print('hair px %d; over 4: %.2f, lone %.3f, over 2: %.2f per 1000' % (N, 1000 * K / N, 1000 * L / N, 1000 * J / N))
out = []
for b in sorted(best, reverse=True):
    if all(abs(b[1] - c[1]) > 100 or abs(b[2] - c[2]) > 100 for c in out):
        out.append(b)
    if len(out) == 6:
        break
for b in out:
    print('  %.1f at (%d, %d)%s' % (b[0], b[1], b[2], ' lone' if b[3] else ''))
rows = [np.concatenate([np.pad(code(p.cut(x - 30, y - 30, 60, 60), pw * (.3 if pw != 1 else .6)).repeat(5, 0).repeat(5, 1),
                               ((0, 4), (0, 4), (0, 0)), constant_values=128) for _, x, y, _ in out], 1) for p, pw in pics]
Image.fromarray(np.concatenate(rows, 0)).save(sys.argv[1])
