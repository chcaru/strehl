"""qf-review-specks: the review's own detector of one-shot light.

    python -I detect.py <capture key or folder> <run folder with groups json> <warp map> <out npz> [first last]

It differs from the lane's detector and from the engine's test where it matters. A site is NOT compared with its own
neighbours in its own shot, so a track whose sites stand beside each other is not missed. It is compared with everything
else that saw the place:
  inside   the largest same-colour sample within 2 sites of the scene point in the other three shots of the group;
  beside   the same in all four shots of the planes before and after, through the warp map.
Kept: every site that stands over `inside` by more than 40 DN and by more than 8 sigma of the injected model there.
Columns: plane, shot, x, y, value, inside, beside before, beside after, largest own same-colour neighbour within 2,
median of its 5 x 5 (24 others), clipped nearby (own 5 x 5 or a witness window), the same site in the short group minus
its own ring median and scaled to the long shutter (nan without one), and the short group's scale.

With TIER=short the short groups are scanned instead (nominal offsets). With PLANT=1 in the environment, strikes are added to each plane just before it is scanned (probe.plants, seed 100 +
plane) and written beside the rows: the detector's own failing and passing inputs."""
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np

sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import cap

key, run, mp, out = sys.argv[1:5]
folder = cap.CAPS.get(key, key)
base, short = cap.tiers(folder)
full = {q: i for i, q in enumerate(sorted(base))}
OFFS = cap.offsets(run)
if os.environ.get('TIER') == 'short':         # the short groups by themselves: the same test at a tenth of the time
    base, short = short, {}
    OFFS = {}
order = sorted(base)
M = {i: cap.read_map(mp).get(full[q]) for i, q in enumerate(order)} if not OFFS else cap.read_map(mp)
lo, hi = (int(sys.argv[5]), int(sys.argv[6])) if len(sys.argv) > 6 else (0, len(order))
CLIP = int(.95 * (15360 - cap.BLACK))
MK = cap.masks()
T, K = 40, 8.0
pool = ThreadPoolExecutor(4)


def load(i):
    """Shots, their spreads by colour, and the plane's envelope on member 0's lattice."""
    if not 0 <= i < len(order):
        return None
    o = (OFFS.get(i) or [None])[0] or cap.OFF
    A = list(pool.map(lambda f: cap.decode(folder, f), base[order[i]]['files']))
    D = list(pool.map(lambda a: cap.spread(a, MK), A))
    env = [np.maximum.reduce([cap.shift(D[k][c], *o[k]) for k in range(4)]) for c in range(3)]
    del D                                     # made again when the plane is scanned: memory
    return dict(A=A, env=env, o=o)


def carry(P, i, j):
    """Plane j's envelope on plane i's member-0 lattice."""
    if P is None or i not in M or j not in M:
        return None
    a = cap.affine(M, i, j)
    return list(pool.map(lambda e: cv2.warpAffine(e, a, (cap.W, cap.H), flags=cv2.INTER_NEAREST | cv2.WARP_INVERSE_MAP,
                                                  borderMode=cv2.BORDER_CONSTANT, borderValue=-32768), P['env']))


def scan(i, cur, before, after):
    rows = []
    o = cur['o']
    cur['D'] = list(pool.map(lambda a: cap.spread(a, MK), cur['A']))
    s = short.get(order[i])
    S = list(pool.map(lambda f: cap.decode(folder, f), s['files'])) if s else None
    f = base[order[i]]['t'] / s['t'] if s else np.nan

    def one(m):
        a = cur['A'][m]
        ins = np.full_like(a, -32768)
        for k in range(4):
            if k != m:
                dx, dy = o[k][0] - o[m][0], o[k][1] - o[m][1]
                for c in range(3):
                    np.maximum(ins, cap.shift(cur['D'][k][c], dx, dy), out=ins, where=MK[c])
        e = a.astype(np.int32) - ins
        q = (e > T) & (ins > -32768)
        y, x = np.nonzero(q)
        n = ins[y, x].astype(np.float32)
        g = e[y, x] > K * cap.sigma(n)
        y, x = y[g], x[g]
        g = (x > 5) & (y > 5) & (x < cap.W - 6) & (y < cap.H - 6)
        y, x = y[g], x[g]
        if not len(y):
            return np.zeros((0, 13), np.float32)
        c = cap.colour(x, y)
        ring = np.stack([a[y + dy, x + dx] for dy in range(-2, 3) for dx in range(-2, 3) if dx or dy])
        rc = np.stack([cap.colour(x + dx, y + dy) for dy in range(-2, 3) for dx in range(-2, 3) if dx or dy])
        own = np.where(rc == c, ring, -32768).max(0)
        med = np.median(ring, 0)
        near = (ring >= CLIP).any(0)
        for k in range(4):
            if k != m:
                dx, dy = o[k][0] - o[m][0], o[k][1] - o[m][1]
                for cc in range(3):
                    yy, xx = np.clip(y + dy, 0, cap.H - 1), np.clip(x + dx, 0, cap.W - 1)
                    near |= cur['D'][k][cc][yy, xx] >= CLIP
        sx, sy = np.clip(x - o[m][0], 0, cap.W - 1), np.clip(y - o[m][1], 0, cap.H - 1)
        w = []
        for E in (before, after):
            w.append(np.full(len(y), np.nan, np.float32) if E is None else
                     np.choose(c, [E[cc][sy, sx] for cc in range(3)]).astype(np.float32))
        if S:
            sr = np.stack([S[m][y + dy, x + dx] for dy in (-4, -2, 0, 2, 4) for dx in (-4, -2, 0, 2, 4) if dx or dy])
            sh = (S[m][y, x] - np.median(sr, 0)) * f
        else:
            sh = np.full(len(y), np.nan)
        return np.c_[np.full(len(y), i), np.full(len(y), m), x, y, a[y, x], ins[y, x], w[0], w[1], own, med, near, sh, np.full(len(y), f)].astype(np.float32)

    for m in range(4):
        rows.append(one(m))
    dark = cv2.blur(cur['A'][0].astype(np.float32), (33, 33))[::8, ::8]
    return np.concatenate(rows), [i, order[i], base[order[i]]['t'], (dark < 10).mean(), (dark < 30).mean(), (dark < 129).mean()]


R, meta, PL = [], [], []
prev, cur = load(lo - 1), load(lo)
for i in range(lo, hi):
    nxt = load(i + 1)
    if os.environ.get('PLANT') == '1':
        import probe
        cur['A'], pr = probe.plants(cur['A'], 100 + i)
        PL.append(np.c_[np.full(len(pr), i), pr])
    r, m = scan(i, cur, carry(prev, i, i - 1), carry(nxt, i, i + 1))
    R.append(r)
    meta.append(m)
    print(i, order[i], len(r), ['%.3f' % v for v in m[3:]], flush=True)
    prev, cur = dict(env=cur['env']), nxt
np.savez(out, rows=np.concatenate(R), meta=np.array(meta), folder=folder, plants=np.concatenate(PL) if PL else np.zeros((0, 8)))
