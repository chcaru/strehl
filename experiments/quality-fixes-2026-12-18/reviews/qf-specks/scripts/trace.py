"""qf-review-specks: what every shot of a stack saw at places of the finished picture.

    python -I trace.py <capture> <run with groups json and run.log> <warp map> <out npz> <x,y> [<x,y> ...]

For each master place, every plane and every shot (long and short): a 15 x 15 window round where that shot saw it.
Printed for each place: the shots whose largest sample within 3 sites stands highest over the window's own rim (same
colour, median of the ring 5 to 7 sites out), in DN, with the sensor site and its same-colour neighbours."""
import re
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np

sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import cap

folder = cap.CAPS.get(sys.argv[1], sys.argv[1])
OFFS, M = cap.offsets(sys.argv[2]), cap.read_map(sys.argv[3])
cover = float(re.findall(r'field of view scaled to ([0-9.]+)', open(sys.argv[2] + '/run.log', encoding='utf-8', errors='replace').read())[-1])
XY = np.array([[float(v) for v in a.split(',')] for a in sys.argv[5:]])
base, short = cap.tiers(folder)
order = sorted(base)
J = [(t, i, k) for i, p in enumerate(order) for t, g in ((0, base), (1, short)) if p in g for k in range(4)]


def site(i, k):
    a, b = M[i]
    z = a * cover * ((XY[:, 0] + .5 - cap.W / 2) + 1j * (XY[:, 1] + .5 - cap.H / 2)) / 2 + b
    o = (OFFS[i][0] or cap.OFF)[k]
    return np.round(2 * z.real + cap.W / 2 - .5 + o[0]).astype(int), np.round(2 * z.imag + cap.H / 2 - .5 + o[1]).astype(int)


yy, xx = np.mgrid[-7:8, -7:8]
D = np.maximum(abs(yy), abs(xx))


def one(j):
    t, i, k = j
    x, y = site(i, k)
    a = cap.decode(folder, (short if t else base)[order[i]]['files'][k])
    out = np.full((len(x), 15, 15), -32768, np.int16)
    for n, (u, v) in enumerate(zip(x, y)):
        if 7 <= u < cap.W - 7 and 7 <= v < cap.H - 7:
            out[n] = a[v - 7:v + 8, u - 7:u + 8]
    return out, np.c_[x, y]


with ThreadPoolExecutor(5) as ex:
    r = list(ex.map(one, J))
V, S = np.stack([a for a, _ in r]), np.stack([b for _, b in r])
np.savez(sys.argv[4], v=V, sites=S, jobs=np.array(J), xy=XY)
for n in range(len(XY)):
    L = []
    for q, (t, i, k) in enumerate(J):
        w = V[q, n]
        if w[7, 7] == -32768:
            continue
        best = (-1e9,)
        for c in range(3):
            col = cap.colour(S[q, n, 0] + xx, S[q, n, 1] + yy) == c
            rim = np.median(w[col & (D >= 5)])
            m = np.where(col & (D <= 3), w, -32768)
            b, a = np.unravel_index(np.argmax(m), m.shape)
            if m[b, a] - rim > best[0]:
                best = (float(m[b, a] - rim), int(S[q, n, 0] + a - 7), int(S[q, n, 1] + b - 7), 'RGB'[c], float(rim))
        L.append((best[0], 'short' if t else 'long', i, k + 1, *best[1:]))
    lo = sorted([q for q in L if q[1] == 'long'], reverse=True)
    v = np.array([q[0] for q in lo])
    print('place (%g, %g): long shots over 40 DN %d of %d, median %.0f; the highest:' % (*XY[n], (v > 40).sum(), len(v), np.median(v)))
    for q in lo[:4]:
        print('    %5.0f DN plane %d shot %d site (%d, %d) %s on %.0f' % (q[0], *q[2:]))
