"""The reviewer's own glints: python sample.py <picture> <n per stratum> -> work/sample-<picture>.json

Not the lane's list. Every local maximum (9 x 9) of the linear master's largest channel over 4 x the local body level at
which the fix changes a sample within 6 px (elsewhere there is nothing to compare). Strata: thirds of the peak level by
thirds of the size (pixels over half the peak in 25 x 25, connected to it). The draw is by a fixed seed inside each stratum;
draws closer than 40 px to one already taken are skipped. How many of all glints the fix touches is printed too."""
import json, sys
import numpy as np
from scipy import ndimage as ndi
from rl import MASTERS, S, body, master
pic, per = sys.argv[1], int(sys.argv[2])
a, b = (master(p) for p in MASTERS[pic])
pk = np.maximum(np.nan_to_num(np.asarray(a[..., 0])), np.nan_to_num(np.asarray(a[..., 1])))
np.maximum(pk, np.nan_to_num(np.asarray(a[..., 2])), out=pk)
bod = np.maximum(body(pk), .01)
c = (pk == ndi.maximum_filter(pk, 9)) & (pk >= 4 * bod)
c[:40] = c[-40:] = False; c[:, :40] = c[:, -40:] = False
ys, xs = np.nonzero(c)
rows = []
for y, x in zip(ys, xs):
    A = np.asarray(a[y - 6:y + 7, x - 6:x + 7]); B = np.asarray(b[y - 6:y + 7, x - 6:x + 7])
    d = np.abs(A - B).max()
    if d == 0:
        continue
    w = pk[y - 12:y + 13, x - 12:x + 13]
    lab, _ = ndi.label(w > pk[y, x] / 2)
    rows.append((int(x), int(y), float(pk[y, x]), int((lab == lab[12, 12]).sum()), float(pk[y, x] / bod[y, x]), float(d)))
R = np.array(rows)
print(pic, 'glints over 4 x body', len(ys), 'changed by the fix within 6 px', len(R), 'over 8 x', int((R[:, 4] >= 8).sum()))
q = lambda v: np.searchsorted(np.quantile(v, [1 / 3, 2 / 3]), v, side='right')
sp, ss = q(R[:, 2]), q(R[:, 3])
rng = np.random.default_rng(20261221)
got = []
for i in range(3):
    for j in range(3):
        idx = np.flatnonzero((sp == i) & (ss == j)); rng.shuffle(idx); k = 0
        for t in idx:
            x, y = R[t, :2]
            if any(abs(x - g['x']) < 40 and abs(y - g['y']) < 40 for g in got):
                continue
            got.append(dict(x=int(x), y=int(y), peak=R[t, 2], size=int(R[t, 3]), times=R[t, 4], change=R[t, 5], bright=i, big=j, n_stratum=len(idx)))
            k += 1
            if k == per:
                break
json.dump(got, open(S / 'work' / ('sample-%s.json' % pic), 'w'), indent=0)
print('drawn', len(got), 'peak thirds', np.quantile(R[:, 2], [1 / 3, 2 / 3]), 'size thirds', np.quantile(R[:, 3], [1 / 3, 2 / 3]))
