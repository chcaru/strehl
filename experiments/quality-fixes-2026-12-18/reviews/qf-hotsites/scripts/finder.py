"""Question 3. The program's own finder (through the harness) on the program's eight groups of passes 1, 2 and 3, on runs of
consecutive planes of pass 1 (a stack whose picture hardly moves), and on dark frames. Saves every candidate list, and for every
candidate or mapped place its mean excess in the dark frames and in the three passes.

    python -B finder.py <out npz>"""
import sys

import numpy as np

import rv

out = sys.argv[1]
UM = rv.S / 'maps'
P = {n: rv.placements(UM / (n + '.warpmap.txt')) for n in ('p1', 'p2', 'p3')}
G = {'p1': rv.groups(rv.P1), 'p2': rv.groups(rv.P2), 'p3': rv.groups(rv.P3), 'dark': rv.groups(rv.DARK8)}
F = {'p1': rv.P1, 'p2': rv.P2, 'p3': rv.P3, 'dark': rv.DARK8}
for n in P:
    print(n, len(G[n]), 'groups', len(P[n]), 'placements')
n1 = len(P['p1'])
runs = {'p1': [('p1', i) for i in rv.spread(n1)], 'p2': [('p2', i) for i in rv.spread(len(P['p2']))], 'p3': [('p3', i) for i in rv.spread(len(P['p3']))],
        'dark': [('dark', i) for i in range(min(8, len(G['dark'])))]}
for a in (20, 50, 80):
    runs['near%d' % a] = [('p1', i) for i in range(a, a + 8)]
need = sorted({g for r in runs.values() for g in r})
lists, mean = {}, {k: [np.zeros((rv.H, rv.W), np.float32), np.zeros((rv.H, rv.W), np.uint8)] for k in ('dark',)}


def ring_median(a):
    """Median of the eight nearest of the colour, whole frame."""
    o = np.empty(a.shape, np.float32)
    a = a.astype(np.float32)
    for py in range(2):
        for px in range(2):
            off = rv.GR if (px + py) % 2 else rv.RB
            s = np.stack([np.roll(a, (-dy, -dx), (0, 1))[py::2, px::2] for dx, dy in off])
            s.partition((3, 4), 0)
            o[py::2, px::2] = (s[3] + s[4]) / 2
    return o


for k in need:
    fr = rv.group(F[k[0]], G[k[0]][k[1]])
    lists[k] = rv.stand_outs(fr)
    if k[0] == 'dark':
        m = np.mean([f.astype(np.float32) for f in fr], 0)
        mean['dark'][0] += m - ring_median(m)
    print(k, len(lists[k][0]), 'candidates', flush=True)
nd = sum(k[0] == 'dark' for k in need)
dark = mean['dark'][0] / nd
np.save(rv.S / 'work' / 'dark8-excess.npy', dark)
sav = {}
for r, ks in runs.items():
    pl = P[ks[0][0]][[i for _, i in ks]] if r != 'dark' else np.array([[1, 0, 9.0 * i, 0] for i in range(8)])
    xy, o, still = rv.recurring([lists[k] for k in ks], pl)
    s0 = rv.recurring([lists[k] for k in ks], pl, 0.0)
    print(r, 'planes', [i for _, i in ks], ':', len(xy), 'sites,', still, 'left as still; with the travel set to nothing', len(s0[0]), 'and', s0[2])
    sav.update({r + '_xy': xy, r + '_o': o, r + '_still0_xy': s0[0], r + '_still0_o': s0[1]})
    e = dark[xy[:, 1], xy[:, 0]]
    print('   dark excess at 8 s of its sites: 1/10/50 %%: %s; under 3 DN: %d' % (np.percentile(e, [1, 10, 50]).round(1), (e < 3).sum()))
for k, (a, b) in lists.items():
    sav['c_%s_%d_xy' % k], sav['c_%s_%d_es' % k] = a, b
np.savez_compressed(out, **sav)
