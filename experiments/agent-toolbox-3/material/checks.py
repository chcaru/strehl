"""Controls for the tree of light, the tilt and the pick.   python checks.py"""
import math

import numpy as np

import kit
from colour import dominant, tilt
from tree import FULL, READ, Tree, unlevel

rng = np.random.default_rng(1)
print('1 gain one gives the picture back:')
q = kit.small('stern', 2)[1200:2000, 1500:2500]
y = kit.lum(q)
T = Tree(y, shots=8)
print('   largest difference', float(np.abs(T.regain(np.ones(T.L.size, np.float32)) - y).max()), 'of', float(y.max()))


def things(y, shots):
    T = Tree(y, shots=shots)
    h = T.top.astype(np.int32) - T.base.astype(np.int32)
    r = unlevel(T.top.astype(np.float32), shots) / np.maximum(unlevel(T.base.astype(np.float32), shots), 1e-6)
    return [len(T.pick((T.area < 1500) & (h > s) & (r > 1.25))[1]) for s in (3, 6, 10)]


print('2 things found in a flat field of noise alone, 800 x 1000 px, by height in sigmas over 3, 6, 10:')
for lev in (1e-3, 1e-2, 1e-1):
    e = lev * FULL * 8
    n = rng.normal(e, math.sqrt(e + READ ** 2 * 8), (800, 1000)) / (FULL * 8)
    print(f'   level {lev:g}:', things(n.astype(np.float32), 8))
print('   the beetle, same size:', things(np.maximum(y, 0), 8))
print('3 a plant: 200 discs of 4 px radius, 30 % and 100 % over a flat field at 1e-2, same noise:')
for a in (.3, 1.):
    v = np.full((800, 1000), 1e-2)
    yy, xx = np.mgrid[:800, :1000]
    for i in range(200):
        v[(yy - (20 + 40 * (i // 25) * 2.4)) ** 2 + (xx - (20 + 39 * (i % 25))) ** 2 <= 16] *= 1 + a
    e = v * FULL * 8
    n = (rng.normal(e, np.sqrt(e + READ ** 2 * 8)) / (FULL * 8)).astype(np.float32)
    print(f'   +{a:.0%}:', things(n, 8))
print('4 tilt by one gives the colour back; grey does not move:')
g = kit.small('gs', 4)[600:800, 900:1100]
ok = np.isfinite(dominant(g)[0]) & (g.min(-1) > 0)
d = np.abs(tilt(g, 1.0) - g)[ok] / np.maximum(kit.lum(g)[ok][:, None], 1e-9)
print('   relative difference, median and 99 %:', np.percentile(d, [50, 99]).round(4))
grey = np.full((1, 1, 3), .2)
print('   grey at 45 degrees:', tilt(grey, .897).ravel().round(4))
print('5 the law against the one animal with two known mirrors:')
s = kit.small('stern', 4)
s = np.maximum(s - 2.9e-4, 0)
Y = kit.lum(s)
w, p = dominant(s)
for b, inc in (((850, 440, 1100, 640), 18.5), ((1040, 1090, 1270, 1290), 29.2)):
    c = np.s_[b[1]:b[3], b[0]:b[2]]
    o = (Y[c] > .1) & (p[c] > .2) & np.isfinite(w[c])
    print(f'   incidence {inc}: {int(o.sum())} px, dominant wavelength 25/50/75 %', np.percentile(w[c][o], [25, 50, 75]).round(1))
f = lambda t, n: math.sqrt(1 - (math.sin(math.radians(t)) / n) ** 2)      # noqa: E731
print('   the law says a ratio of', *(f'{f(29.2, n) / f(18.5, n):.3f} (n {n})' for n in (1.4, 1.6, 1.8)))
