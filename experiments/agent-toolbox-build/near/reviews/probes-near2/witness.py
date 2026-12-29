"""Where `fallen` says of its own reference, the sharpest shots, that a light "fell and is real", and names a plane within two of the very shot that was laid in: who is right? python -B witness.py beetle | three
The height of each such light is measured in the plane that it names, in that plane's neighbours and in the shot that was laid in, each a single shot; and in the merge."""
import sys
from base import COL, high, load, np, root
from bench import fallen, sharpest
which = sys.argv[1]
w, v, _, some = load(which)
some = some[:40]
(x0, y0), s = w.where(0, 0), sharpest(w, at=some, into=v)
f = fallen(v, s, shots=w)
own, d_ = np.full(w.shape, -1), np.full(w.shape, np.inf)
for x, y, r, plane in s.places:
    i, j = np.ogrid[:w.shape[0], :w.shape[1]]
    d = np.hypot(i + y0 - y, j + x0 - x) - r
    m = (d < d_) & (d < 34)
    own[m], d_ = plane, np.minimum(d_, d)
real = [p for p in f.all if p.says == 'fell and is real' and not p.long and own[p.y - y0, p.x - x0] >= 0 and abs(p.plane - own[p.y - y0, p.x - x0]) <= 2]
print(which, f.counts, 'asked here:', len(real))
at, tall = {}, {}
for n, p in enumerate(real):
    for q in {p.plane - 1, p.plane, p.plane + 1, int(own[p.y - y0, p.x - x0])}:
        if q in w.numbers:
            at.setdefault(q, []).append(n)
for q, ns in at.items():
    v_ = w.planes[w.numbers.index(q)]
    for n in ns:
        p = real[n]
        i, j = p.y - y0, p.x - x0
        tall[n, q] = float(high(root(v_[i - 8:i + 9, j - 8:j + 9]))[7:10, 7:10, COL.index(p.colour)].max())
for off in (0, 1, 2):
    ns = [n for n, p in enumerate(real) if abs(p.plane - own[p.y - y0, p.x - x0]) == off]
    if ns:
        a = np.array([(real[n].before, tall[n, int(own[real[n].y - y0, real[n].x - x0])], tall[n, real[n].plane], max(tall.get((n, real[n].plane + k), 0) for k in (-1, 0, 1))) for n in ns])
        print(f'{off} planes from the shot: {len(ns)}; the shot has of the merge\'s height {np.median(a[:, 1] / a[:, 0]):.2f}, the plane that it names {np.median(a[:, 2] / a[:, 0]):.2f}, the best of that plane and its two neighbours '
              f'{np.median(a[:, 3] / a[:, 0]):.2f}; no single shot of these has four fifths of what the merge has: {int((a[:, 3] < .8 * a[:, 0]).sum())}')
