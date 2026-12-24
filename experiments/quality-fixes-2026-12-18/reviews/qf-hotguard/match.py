"""Question 1: the program's maps against the dark sets, the reviewer's own matching.   python match.py OUT.npz

The dark truth is made here, not taken from the author's scan: for every frame of a dark set the excess of every photosite over the mean of its four nearest of a colour; per exposure time, the
median over the set's groups of the group's mean of four shots. A place is dark-hot when that is over 5 sigma of such a mean at 6 s or at 25 s. Pass A is judged by both sets (one was taken before
it, one after pass B), pass B by the later one, as the capture lane did. The excess at 2.5 s is that at 6 s times 2.5/6. Placebo: the map moved by (10, 6)."""
import sys

import numpy as np

from common import A, B, D1, D2, OUT, hs, peak, ring4, sites

G = 'G:/strehl-work/qf-review-hotguard/'
if sys.argv[1] in ('D1', 'D2'):          # one dark set and one exposure time a process, for the memory: python match.py D1 6
    d, t = {'D1': D1, 'D2': D2}[sys.argv[1]], int(sys.argv[2])
    v = []
    for g in hs.groups(d):
        if round(g['shutter']) != t:
            continue
        m = np.zeros((hs.H, hs.W), np.float32)
        for f in hs.frames(d, g['files'], workers=1):
            e = ring4(f)
            np.subtract(f, e, out=e)
            m += e / 4
        v.append(np.clip(m * 8, -32000, 32000).astype(np.int16))
    o = np.empty(v[0].shape, np.float32)
    for y in range(0, len(o), 64):
        o[y:y + 64] = np.median(np.stack([w[y:y + 64] for w in v]), 0) / 8
    np.save(G + 'dark-%s-%d.npy' % (sys.argv[1], t), o)
    print(sys.argv[1:], len(v), 'groups; peak GB %.1f' % peak[0])
    raise SystemExit
truth = {(d, float(t)): np.load(G + 'dark-%s-%d.npy' % (d, t), mmap_mode='r') for d in ('D1', 'D2') for t in (6, 25)}
print({k: v.shape for k, v in truth.items()})
s = 5 * float(hs.sigma(0)) * np.sqrt(1.25) / 2
hot = {d: np.any([truth[k] > s for k in truth if k[0] == d], 0) for d in ('D1', 'D2')}
six = {d: min((k for k in truth if k[0] == d), key=lambda k: k[1]) for d in ('D1', 'D2')}
print('limit %.2f DN; dark-hot photosites' % s, {d: int(h.sum()) for d, h in hot.items()}, six)
keep = {}
for pas, new, today, ds in (('B', 'Bnew', 'C:/strehl-scratch/impl/qf-sternocera/stage-c/out/Bhot/', ('D2',)), ('A', 'Anew', 'C:/strehl-scratch/impl/qf-sternocera/stage-c/out/Ahot/', ('D1', 'D2'))):
    N, T = (sites(f + 'result.tiff.hot-sites.txt') for f in (OUT + new + '/', today))
    h = np.any([hot[d] for d in ds], 0)
    for n, m in (('new', N), ('today', T)):
        x, y = m[:2]
        k = h[y, x]
        print('pass', pas, n, 'sites', len(x), 'real', int(k.sum()), 'false', int((~k).sum()), 'placebo', int(h[np.clip(y + 6, 0, 6335), np.clip(x + 10, 0, 9503)].sum()), 'false at', list(zip(x[~k].tolist(), y[~k].tolist()))[:4])
    a, b = set(zip(*(v.tolist() for v in N[:2]))), set(zip(*(v.tolist() for v in T[:2])))
    print('   in today and not in the new one: %d, of them real %d' % (len(b - a), sum(bool(h[y, x]) for x, y in b - a)))
    e = truth[six[ds[-1] if pas == 'B' else ds[0]]] * 2.5 / six[ds[-1] if pas == 'B' else ds[0]][1]
    for t in (5, 10, 20, 40, 80):
        yy, xx = np.nonzero(e > t)
        q = [(x, y) in a for x, y in zip(xx.tolist(), yy.tolist())]
        print('   dark excess over %3d DN at 2.5 s: %5d places, in the new map %4d' % (t, len(q), sum(q)))
    yy, xx = np.nonzero(e > 5)
    keep.update({pas + '_x': xx, pas + '_y': yy, pas + '_e': e[yy, xx], pas + '_in': np.array([(x, y) in a for x, y in zip(xx.tolist(), yy.tolist())])})
np.savez_compressed(sys.argv[1], **keep)
print('peak GB %.1f' % peak[0])
