"""qf-hotsites: is the repaired sample right? Every mapped site in every base frame, against other sites that saw the same spot.

    python -X faulthandler truth.py <capture folder> <hot-sites.txt> <warp map> <out npz>

The repair is strehl-core's HotSites (factor, repaired, ring_of) written again here; float32 as there. Witnesses of the
spot a hot site saw in shot m of plane p:
  twin   the other green shot of the same group, which saw that spot with another site (greens only);
  next   planes p-1 and p+1: the nearest sample of the same colour in their groups (up to 0.7 px off, focus one step away).
The null: the same differences for the unmapped site (6, 10) px away, never repaired."""
import sys

import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import hs
import paths

folder, sites, wmap, out = sys.argv[1:5]
S = np.loadtxt(sites, skiprows=2, ndmin=2)
x, y, low, high = S[:, 0].astype(int), S[:, 1].astype(int), S[:, 2].astype(np.float32), S[:, 3].astype(np.float32)
N = len(x)
RB = np.array([(-2, -2), (0, -2), (2, -2), (-2, 0), (2, 0), (-2, 2), (0, 2), (2, 2)])
GREEN = np.array([(-1, -1), (1, -1), (-1, 1), (1, 1), (0, -2), (0, 2), (-2, 0), (2, 0)])
O = np.where(((x + y) % 2 == 1)[:, None, None], GREEN[None], RB[None])          # sites, 8, (dx, dy)
RX, RY = x[:, None] + O[..., 0], y[:, None] + O[..., 1]
here = np.zeros((hs.H, hs.W), bool)
here[y, x] = True
HOT = here[np.clip(RY, 0, hs.H - 1), np.clip(RX, 0, hs.W - 1)]
WHITE = 15360 - 512
var = lambda v: hs.GAIN100 * np.maximum(v, 0) + hs.READ_LOW ** 2                                                    # noqa: E731


def ring(a, xx=RX, yy=RY, hot=HOT):
    r = np.where(hot, np.nan, a[np.clip(yy, 0, hs.H - 1), np.clip(xx, 0, hs.W - 1)].astype(np.float32))
    return np.nanmedian(r, 1), np.nanvar(r, 1, ddof=1)


def repair(a):
    v = a[y, x].astype(np.float32)
    med, sc = ring(a)
    mid = (low + high) / 2
    q = (mid ** 2 >= 100 * var(med)) & (sc <= 3 * var(med)) & (v < WHITE)
    f = float(np.median((v - med)[q] / mid[q])) if q.sum() >= 8 else 1.0
    lo, hi = low * f, high * f
    mid = (lo + hi) / 2
    s = np.sqrt(var(np.maximum(med, 0) + hi))
    shown = np.maximum(np.clip(v - med, lo - 3 * s, hi + 3 * s), 0)
    detail = np.maximum(sc - 2 * var(med), 0)
    un = ((hi - lo) / 2) ** 2
    t = un / (un + detail)
    new = np.where(v >= WHITE, v, np.maximum(np.rint(v - (mid + t * (shown - mid))), -512))
    return v, new, med, sc, f, t


gs = [g for g in hs.groups(folder) if g['tier'] == 'base']
P = paths.placements(wmap)
keys = sorted(P)
assert len(keys) == len(gs), (len(keys), len(gs))
SEQ = np.array(hs.SEQ)                                                           # (sy, sx)
G = len(gs)
z = {k: np.full((N, G, 4), np.nan, np.float32) for k in ('v', 'new', 'med', 'scatter', 'trust', 'twin', 'before', 'after', 'p_v', 'p_twin', 'p_before',
                                                        'p_after')}
factor = np.zeros((G, 4))


def green(yy, xx):
    return (xx + yy) % 2 == 1


def at(a, yy, xx):
    ok = (yy >= 0) & (yy < hs.H) & (xx >= 0) & (xx < hs.W)
    v = a[np.clip(yy, 0, hs.H - 1), np.clip(xx, 0, hs.W - 1)].astype(np.float32)
    bad = here[np.clip(yy, 0, hs.H - 1), np.clip(xx, 0, hs.W - 1)]
    return np.where(ok & ~bad, v, np.nan)


def same_colour(fr, qy, qx, cy, cx, skip=None):
    """The mean of the samples of colour site (cy, cx) that the group's shots hold at member-0 places (qy, qx)."""
    s, n = np.zeros(len(qy)), np.zeros(len(qy))
    for m in range(4):
        if m == skip:
            continue
        yy, xx = qy - SEQ[m][0], qx - SEQ[m][1]
        k = np.where(green(cy, cx), green(yy, xx), (yy % 2 == cy % 2) & (xx % 2 == cx % 2))
        v = at(fr[m], yy, xx)
        k = k & np.isfinite(v)
        s += np.where(k, np.nan_to_num(v), 0)
        n += k
    return np.where(n > 0, s / np.maximum(n, 1), np.nan)


def moved(qy, qx, p, r):
    X, Y = paths.forward(qx, qy, {p: P[p]}, 1.0)
    ar, ai, bx, by = P[r]
    u, w = X[0] - hs.W / 2 + .5, Y[0] - hs.H / 2 + .5
    sx, sy = ar * u - ai * w, ai * u + ar * w
    return np.rint(sy + 2 * by + hs.H / 2 - .5).astype(int), np.rint(sx + 2 * bx + hs.W / 2 - .5).astype(int)


names = [f for g in gs for f in g['files']]
it = hs.frames(folder, names)
held = {}


def group(i):
    if i not in held:
        held[i] = [next(it) for _ in range(4)]
        held.pop(i - 3, None)
    return held[i]


for i in range(G):
    fr = group(i)
    if i + 1 < G:
        group(i + 1)
    fr = held[i]
    for m in range(4):
        v, new, med, sc, f, t = repair(fr[m])
        factor[i, m] = f
        for k, w in (('v', v), ('new', new), ('med', med), ('scatter', sc), ('trust', t)):
            z[k][:, i, m] = w
        for pre, (dy, dx) in (('', (0, 0)), ('p_', (10, 6))):
            cy, cx = y + dy, x + dx
            if pre:
                z['p_v'][:, i, m] = at(fr[m], cy, cx)
            qy, qx = cy + SEQ[m][0], cx + SEQ[m][1]
            w = same_colour(fr, qy, qx, cy, cx, m)
            z[pre + 'twin'][:, i, m] = np.where(green(cy, cx), w, np.nan)
            for k, j in (('before', i - 1), ('after', i + 1)):
                if 0 <= j < G:
                    ry, rx = moved(qy, qx, keys[i], keys[j])
                    z[pre + k][:, i, m] = same_colour(held[j], ry, rx, cy, cx)
np.savez_compressed(out, x=x, y=y, low=low, high=high, factor=factor, **z)
sig = np.sqrt(var(z['med']) * 1.0)
lit = z['med'] >= 30
print('factors %.2f to %.2f; samples changed %d of %d' % (factor.min(), factor.max(), int((z['new'] != z['v']).sum()), z['v'].size))
for name, k in (('dark', ~lit), ('lit', lit)):
    for w in ('twin', 'next'):
        T, Tp = (z['twin'], z['p_twin']) if w == 'twin' else ((z['before'] + z['after']) / 2, (z['p_before'] + z['p_after']) / 2)
        a, b, c = ((q)[k & np.isfinite(T) & np.isfinite(Tp) & np.isfinite(z['p_v'])] for q in (z['v'] - T, z['new'] - T, z['p_v'] - Tp))
        if len(a):
            q = lambda v: 'median %.1f, |.| 50/90/99 %%: %.1f %.1f %.1f' % (np.median(v), *np.percentile(np.abs(v), [50, 90, 99]))   # noqa: E731
            print(name, w, len(a), '\n   before repair', q(a), '\n   after repair ', q(b), '\n   null (unmapped)', q(c))
