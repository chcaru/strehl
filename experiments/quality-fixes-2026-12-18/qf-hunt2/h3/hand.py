"""Straight steps of a chosen picture that its own master does not hold: made by the finishing hand.   python hand.py beetle|scarab|second

For each run of final-<s>: the step in stops across the gap (3 px each side, the run's rows) in the chosen picture, and in the master it was made from.
Flagged: 0.35 stops or more in the picture and under a quarter of that in the master. Control: the same with the master read 40 px aside, which
must flag most runs (it does not hold them); and the master's own runs read back from the master, which must flag none."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'scripts'))
import mat                                                                                                                      # noqa: E402

import numpy as np                                                                                                              # noqa: E402
import tifffile                                                                                                                 # noqa: E402

import steps as S                                                                                                               # noqa: E402

mat.guard()
s = sys.argv[1]
if s == 'scarab':                                            # A2 was made from a master of its own
    a2 = tifffile.memmap(mat.G / 'agent-develop-scarab/master.tiff', mode='r')
    lin = lambda x, y, w, h: np.rot90(np.array(a2[x:x + w, a2.shape[1] - y - h:a2.shape[1] - y]), 1)                                # noqa: E731
else:
    lin = lambda x, y, w, h: mat.linear(s, x, y, w, h)                                                                          # noqa: E731
fx, fy = mat.frame(s)
z = np.load('G:/strehl-work/qf-hunt2/h3/final-%s.npz' % s)
r = z['runs']


def pic(x, y, w, h):
    v = mat.final(s, x - fx, y - fy, w, h).astype('f4') / 65535
    return np.where(v < .04045, v / 12.92, ((v + .055) / 1.055)**2.4)


def step(f, q, off=0):
    d, c, g, a, n = int(q[0]), int(q[1]), int(q[2]), int(q[3]), int(q[4])
    p = f(g - 3 + off, a, 6, n) if d == 0 else f(a, g - 3 + off, n, 6).transpose(1, 0, 2)
    if p.shape[:2] != (n, 6):
        return np.nan
    p = np.log2(np.maximum(p[..., c].mean(0), 0) + 2e-4)
    return p[3:].mean() - p[:3].mean()


out = np.array([(step(pic, q), step(lin, q), step(lin, q, 40)) for q in r])
big = np.abs(out[:, 0]) >= .35
flag = big & (out[:, 1] * np.sign(out[:, 0]) < .25 * np.abs(out[:, 0]))
con = big & (out[:, 2] * np.sign(out[:, 0]) < .25 * np.abs(out[:, 0]))
print(s, 'runs', len(r), 'over 0.35 stops', big.sum(), '| not in the master', flag.sum(), '| control, master 40 px aside', con.sum())
np.save('G:/strehl-work/qf-hunt2/h3/hand-%s-runs.npy' % s, r[flag])
m = S.merged(r[flag], 40)
np.save('G:/strehl-work/qf-hunt2/h3/hand-%s.npy' % s, m)
print('places', len(m), [(int(a[0]), int(a[1]), '%s%dx%d' % ('ul'[int(a[4])], a[5], a[6])) for a in m[:24]])
