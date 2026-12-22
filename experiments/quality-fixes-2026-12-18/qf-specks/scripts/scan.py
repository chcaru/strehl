"""qf-specks: every one-shot speck in a capture's four-shot groups (the test of sp.specks, 8 sigma and a 0.25 witness).

    python -I scan.py <stack name or folder> <out npz> [tier=base|all] [every=1]

Rows: plane ordinal, member, x, y, value, over the largest same-colour neighbour, median of the eight, witness share,
shutter, ISO, group index; and the 7 x 7 sites round each speck (its own frame), and per group the share of sites on
dark ground (9 x 9 mean under 20 DN) and the lone sites the clipping guard left. Groups are taken two at a time."""
import sys
import time
from concurrent.futures import ThreadPoolExecutor
import cv2
import numpy as np
sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import sp

folder = sp.STACKS.get(sys.argv[1], sys.argv[1])
kv = dict(a.split('=') for a in sys.argv[3:])
if kv.get('tier', 'base') == 'base':
    G = [g for _, g in sorted(sp.base(folder).items())]
else:
    G = [g for g in sp.groups(folder) if len(g['files']) == 4]
G = G[::int(kv.get('every', 1))]


def one(i):
    g = G[i]
    with ThreadPoolExecutor(2) as ex:
        A = list(ex.map(lambda f: sp.decode(folder, f), g['files']))
    r = sp.specks(A, g['iso'])
    t = sp.taken(r)
    p = np.stack([A[int(q[0])][int(q[2]) - 3:int(q[2]) + 4, int(q[1]) - 3:int(q[1]) + 4] for q in t]) if len(t) else np.zeros((0, 7, 7), np.int16)
    s = cv2.blur(A[0].astype(np.float32), (9, 9))
    row = np.c_[np.full(len(t), g['ordinal']), t[:, :7], np.full(len(t), g['shutter']), np.full(len(t), g['iso']), np.full(len(t), i)]
    return row, p, (g['ordinal'], g['shutter'], g['iso'], g['ms'], (s < 20).mean(), len(r), r[:, 7].sum(), len(t), (t[:, 4] > 129.3).sum(), np.mean([a.mean() for a in A]))


t0 = time.time()
R, P, M = [], [], []
with ThreadPoolExecutor(2) as ex:
    for i, (r, p, m) in enumerate(ex.map(one, range(len(G)))):
        R.append(r); P.append(p); M.append(m)
        if i % 10 == 0:
            print('%d/%d ordinal %d %.3g s dark %.2f lone %d clip-held %d specks %d, over 129 DN %d, mean %.0f DN; %.0f s' % (i, len(G), m[0], m[1], m[4], m[5], m[6], m[7], m[8], m[9], time.time() - t0), flush=True)
np.savez_compressed(sys.argv[2], rows=np.concatenate(R).astype(np.float64), patch=np.concatenate(P), meta=np.array(M, np.float64), folder=folder)
print('done', len(G), 'groups', time.time() - t0)
