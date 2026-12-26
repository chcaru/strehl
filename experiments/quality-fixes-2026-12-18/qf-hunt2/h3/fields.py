"""Why the chosen black jewel beetle has straight cuts that its master has not: the four fields of `clean.py` (agent-develop-sternocera/code), where grains
are found by colour and filled with skin moved by (23, 41) px and seven more shifts. The move is np.roll over the field's box, so it goes round the
box: skin from the far side comes in. If that is the cause, steps stand on the lines box edge + shift, and nowhere near by. Counted here, with lines
5 to 20 px aside as the control. Then the filled area, from the lane's own arrays before (`up`) and after (`clean-deep`)."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'scripts'))
import mat                                                                                                                      # noqa: E402

import numpy as np                                                                                                              # noqa: E402

mat.guard()
F = [[(5790, 4850), (6030, 4850), (6030, 5000), (6005, 5160), (5790, 5160)], [(5330, 4900), (5800, 4900), (5820, 5950), (5330, 5950)],
     [(4230, 7900), (4640, 7900), (4640, 8650), (4300, 8650)], [(600, 4850), (1100, 4850), (1100, 5500), (560, 5500)]]
SH = ((23, 41), (-29, 37), (31, -43), (-37, -31), (53, 7), (-59, 11), (13, 71), (-17, -79))
r = np.load('G:/strehl-work/qf-hunt2/h3/hand-beetle-runs.npy')
allr = np.load('G:/strehl-work/qf-hunt2/h3/final-beetle.npz')['runs']
gx, gy = np.where(r[:, 0] == 0, r[:, 2], r[:, 3]), np.where(r[:, 0] == 0, r[:, 3], r[:, 2])
G = mat.G / 'agent-develop-sternocera/m/hits'
up, cl = np.load(G / 'up.npy', mmap_mode='r'), np.load(G / 'clean-deep.npy', mmap_mode='r')
inside = np.zeros(len(r), bool)
for n, p in enumerate(F):
    p = np.array(p)
    (x0, y0), (x1, y1) = p.min(0), p.max(0)
    k = (gx >= x0) & (gx < x1) & (gy >= y0) & (gy < y1)
    inside |= k
    X = {x0 + d[1] if d[1] > 0 else x1 + d[1] for d in SH}
    Y = {y0 + d[0] if d[0] > 0 else y1 + d[0] for d in SH}

    def on(off):
        a = np.isin(r[:, 2] - off, list(X)) & (r[:, 0] == 0)
        b = np.isin(r[:, 2] - off, list(Y)) & (r[:, 0] == 1)
        return int(((a | b) & k).sum())
    a, b = np.array(up[y0:y1, x0:x1]), np.array(cl[y0:y1, x0:x1])
    d = np.abs(np.log2(np.maximum(b, 0) + 3e-4) - np.log2(np.maximum(a, 0) + 3e-4)).max(-1)
    red = lambda v: (v[..., 0] > 4 * v[..., 2]) & (v[..., 0] > 2 * v[..., 1]) & (v[..., 0] > 6e-3)                                  # orange skin
    print('field %d box %d,%d to %d,%d: new steps %d, on the wrap lines %d, on lines 5..20 px aside %.2f | changed by over half a stop %.1f %% of the box (%d px); orange before %d, after where there was none %d, gone %d'
          % (n + 1, x0, y0, x1, y1, k.sum(), on(0), np.mean([on(o) for o in [*range(-20, -4), *range(5, 21)]]), 100 * (d > .5).mean(), (d > .5).sum(), red(a).sum(), (red(b) & ~red(a)).sum(), (red(a) & ~red(b)).sum()), flush=True)
    q = r[k]
    v, c = np.unique(np.c_[q[:, 0], q[:, 2]], axis=0, return_counts=True)
    print('   steps by line:', [('xy'[int(v[i][0])], int(v[i][1]), int(c[i])) for i in np.argsort(-c)[:6]])
box = sum((max(a[0] for a in p) - min(a[0] for a in p)) * (max(a[1] for a in p) - min(a[1] for a in p)) for p in F)
print('new steps inside the four boxes %d of %d; the boxes are %.1f %% of the lit px' % (inside.sum(), len(r), 100 * box / 34.5e6))
