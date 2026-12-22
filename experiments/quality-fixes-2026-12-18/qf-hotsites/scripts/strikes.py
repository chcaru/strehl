"""qf-hotsites: what the ground's dots that lie on no hot site's track come from.

    python -X faulthandler strikes.py <capture folder> <warp map> <cover> <dots npz> <arm> <hot-sites txt> <seed> <n> <out npz>

n dots of the arm's master off every track, and n places of open ground at least 6 px from any dot (the null), drawn at
random. Each is followed into every base frame: the sensor places within 1 px of where shot m of plane p saw that spot. Kept
per spot: the largest excess over the ring's median (mapped sites left out), its plane, shot and sensor site, and the other
three shots' excess at that same sensor site. Classes, for a largest excess of 6 sigma of the dark noise or more (8 DN):
  strike   the other shots of the group show under a third of it at that site in the mean: one shot of four;
  blinking two or three shots of the four show at least half of it;
  fixed    all four do: a sensor site the map does not hold.
Below 6 sigma nothing in any single sample explains the dot: noise, or the fold's own work."""
import sys

import numba as nb
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import hs
import paths

nb.set_num_threads(10)
folder, wmap, cover, dots, arm, sites, seed, n, out = sys.argv[1:10]
cover, n = float(cover), int(n)
rng = np.random.default_rng(int(seed))
z = np.load(dots)
g = np.unpackbits(z['ground'], count=int(np.prod(z['shape']))).reshape(z['shape']).astype(bool)
xy, off = z[arm + '_xy'], ~z[arm + '_on']
D = xy[off][rng.choice(off.sum(), min(n, off.sum()), replace=False)]
free = g.copy()
for dy in range(-6, 7):
    for dx in range(-6, 7):
        free[np.clip(xy[:, 1] + dy, 0, g.shape[0] - 1), np.clip(xy[:, 0] + dx, 0, g.shape[1] - 1)] = False
fy, fx = np.nonzero(free)
i = rng.choice(len(fy), n, replace=False)
Q = np.r_[D, np.c_[fx[i], fy[i]]].astype(np.float64)
S = np.loadtxt(sites, skiprows=2, ndmin=2)[:, :2].astype(int)
P = paths.placements(wmap)
keys = sorted(P)
gs = [q for q in hs.groups(folder) if q['tier'] == 'base']
assert len(gs) == len(keys)
u, v = (Q[:, 0] + .5 - hs.W / 2) * cover, (Q[:, 1] + .5 - hs.H / 2) * cover
med, top = np.empty((hs.H, hs.W), np.int16), np.empty((hs.H, hs.W), np.int16)
best = np.full(len(Q), -1e9)
rec = np.zeros((len(Q), 8), np.float64)                     # plane, shot, sensor x, y, the four shots' excess there
it = hs.frames(folder, [f for q in gs for f in q['files']])
oy, ox = (a.ravel() for a in np.mgrid[-1:2, -1:2])
for k, p in enumerate(keys):
    ar, ai, bx, by = P[p]
    cx = np.rint(ar * u - ai * v + 2 * bx + hs.W / 2 - .5).astype(int)
    cy = np.rint(ai * u + ar * v + 2 * by + hs.H / 2 - .5).astype(int)
    E = []
    for m in range(4):
        a = next(it)
        hs.over(a, med, top)
        e = a - med
        e[S[:, 1], S[:, 0]] = -999
        E.append(e)
    for m in range(4):
        yy, xx = cy[:, None] - hs.SEQ[m][0] + oy, cx[:, None] - hs.SEQ[m][1] + ox
        ok = (yy >= 3) & (yy < hs.H - 3) & (xx >= 3) & (xx < hs.W - 3)
        yy, xx = np.where(ok, yy, 3), np.where(ok, xx, 3)
        e = np.where(ok, E[m][yy, xx], -999)
        j = e.argmax(1)
        r = np.arange(len(Q))
        b = e[r, j] > best
        best[b] = e[r, j][b]
        sy, sx = yy[r, j][b], xx[r, j][b]
        rec[b] = np.c_[np.full(b.sum(), k), np.full(b.sum(), m), sx, sy, *(E[q][sy, sx] for q in range(4))]
np.savez_compressed(out, xy=Q, dot=np.arange(len(Q)) < len(D), best=best, rec=rec)
others = np.array([np.delete(r[4:], int(r[1])) for r in rec])
lit = (others >= best[:, None] / 2).sum(1)
T = 6 * 1.334
for name, q in (('dots', np.arange(len(Q)) < len(D)), ('null places', np.arange(len(Q)) >= len(D))):
    b, hi = best[q], best[q] >= T
    st = hi & (others[q].mean(1) < b / 3) & (lit[q] == 0)
    fx_, bl = hi & (lit[q] == 3), hi & (lit[q] > 0) & (lit[q] < 3)
    print('%-12s %5d | largest excess: median %.1f, 90 %% %.1f DN | under 6 sigma %.1f %% | strike %.1f %% | two or three shots %.1f %% | all four %.1f %% | between %.1f %%'
          % (name, q.sum(), np.median(b), np.percentile(b, 90), 100 * (~hi).mean(), 100 * st.mean(), 100 * bl.mean(), 100 * fx_.mean(),
             100 * (hi & ~st & ~fx_ & ~bl).mean()))
    for t in (12, 20, 40, 80):
        w = b >= t
        print('      over %d DN: %.1f %%, of these strikes %.1f %%, all four %.1f %%' % (t, 100 * w.mean(), 100 * (st & w).sum() / max(w.sum(), 1),
                                                                                   100 * (fx_ & w).sum() / max(w.sum(), 1)))
