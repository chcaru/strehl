"""Questions 2 and 4 in the linear master: switch off against on.

    python -B pict.py <off run> <on run> <out json>          run names of lane.py

1. Lines. Along each site's path (one place a plane): the mean of 3 x 3 px there less the mean of the two places 7 px to either side
   ACROSS the path, averaged over the planes (a bright dot counts at most 3 times the 80th percentile, so that one glint is no line).
   24 decoys: the path moved 9 to 32 px across itself. z is the distance from the decoys' median in units of 1.48 MAD.
   The unset arm must show the known lines, or the measure is worthless.
2. Holes. At each path place: the centre 3 x 3 mean under 0.8 of the darker side, and by 3 thousandths of white. Counted in both arms and
   at the decoys.
3. Changes. Where the brightest channel moves by over 1 % and 0.1 thousandths of white: on a path (within 7 px) or off every path."""
import json
import re
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

import rv

ro, rn = rv.S / 'runs' / sys.argv[1], rv.S / 'runs' / sys.argv[2]
out = sys.argv[3]
fo, fn, sites, wmap = ro / 'master.tiff', rn / 'master.tiff', rn / 'result.tiff.hot-sites.txt', rv.solved(ro.name)
cover = float(re.findall(r'field of view scaled to ([0-9.]+)', open(ro / 'render.log', encoding='utf-8', errors='replace').read())[-1])
print(ro.name, rn.name, 'map', wmap.name, 'cover', cover)
xy, lh, seen = rv.read_map(sites)
mid = lh.mean(1)
P = rv.placements(wmap)
A, B = (1000 * tifffile.imread(f)[..., :3].max(-1).astype(np.float32) for f in (fo, fn))
print('identical pixels %.4f' % (A == B).mean())
X, Y = np.array([rv.to_ref(p, xy[:, 0], xy[:, 1]) for p in P]).transpose(1, 0, 2)
X, Y = (X - rv.W / 2 + .5) / cover + rv.W / 2 - .5, (Y - rv.H / 2 + .5) / cover + rv.H / 2 - .5
# direction of travel, smoothed over nine planes
k = np.arange(len(P))
tx, ty = (np.array([np.interp(k + 5, k, v) - np.interp(k - 5, k, v) for v in Z.T]).T for Z in (X, Y))
nrm = np.hypot(tx, ty) + 1e-6
nx, ny = -ty / nrm, tx / nrm
SA, SB = ndi.uniform_filter(A, 3), ndi.uniform_filter(B, 3)


def at(S, x, y):
    u, v = np.rint(x).astype(int), np.rint(y).astype(int)
    ok = (u > 1) & (u < rv.W - 2) & (v > 1) & (v < rv.H - 2)
    return np.where(ok, S[np.clip(v, 0, rv.H - 1), np.clip(u, 0, rv.W - 1)], np.nan)


off = np.r_[0, [s * d for d in range(9, 33, 2) for s in (-1, 1)]]
res = {}
for name, S in (('off', SA), ('on', SB)):
    st, holes = [], []
    for o in off:
        c, l, r = at(S, X + o * nx, Y + o * ny), at(S, X + (o - 7) * nx, Y + (o - 7) * ny), at(S, X + (o + 7) * nx, Y + (o + 7) * ny)
        d = c - (l + r) / 2
        cap = 3 * np.nanpercentile(np.abs(d), 80, axis=0) + 1e-3
        st.append(np.nanmean(np.clip(d, -cap, cap), 0))
        lo = np.minimum(l, r)
        holes.append(np.nansum((c < .8 * lo) & (lo - c > 3), 0))
    st, holes = np.array(st), np.array(holes)
    dec = np.nanmedian(st[1:], 0)
    mad = np.maximum(1.4826 * np.nanmedian(np.abs(st[1:] - dec), 0), 1e-3)
    res[name] = dict(s=st[0], z=(st[0] - dec) / mad, beats=(st[0] > st[1:]).sum(0), holes=holes[0], dholes=holes[1:].mean(0))
strong = mid >= 20
for nm, m in (('20 DN or more', strong), ('weaker', ~strong)):
    print(nm, m.sum(), 'sites')
    for a in ('off', 'on'):
        r = res[a]
        print('  %-3s z over 4: %d, over 6: %d; beats all 24: %d (chance %.0f); median step %.4f; holes %d, at decoys %.1f' % (
            a, (r['z'][m] > 4).sum(), (r['z'][m] > 6).sum(), (r['beats'][m] == 24).sum(), m.sum() / 25, np.nanmedian(r['s'][m]), r['holes'][m].sum(), r['dholes'][m].sum()))
order = np.argsort(-mid)
print('strongest sites: x y DN | off step z beats | on step z beats')
for i in order[:40]:
    print('  %5d %5d %6.1f | %8.3f %6.1f %2d | %8.3f %6.1f %2d' % (*xy[i], mid[i], *(res[a][q][i] for a in ('off', 'on') for q in ('s', 'z', 'beats'))))
mask = np.zeros(A.shape, bool)
u, v = np.rint(X).astype(int), np.rint(Y).astype(int)
ok = (u >= 0) & (u < rv.W) & (v >= 0) & (v < rv.H)
mask[v[ok], u[ok]] = True
mask = ndi.binary_dilation(mask, np.hypot(*np.mgrid[-7:8, -7:8]) <= 7)
D = np.abs(B - A)
ch = (D > .1) & (D > .01 * np.maximum(A, B))
print('share of frame within 7 px of a path %.3f; changed pixels %d, of them off every path %d' % (mask.mean(), ch.sum(), (ch & ~mask).sum()))
lab, n = ndi.label(ndi.binary_dilation(ch & ~mask, iterations=3))
big = []
if n:
    sz = ndi.sum_labels(ch & ~mask, lab, np.arange(1, n + 1))
    mx = ndi.maximum(np.where(ch & ~mask, D, 0), lab, np.arange(1, n + 1))
    pos = ndi.maximum_position(np.where(ch & ~mask, D, 0), lab, np.arange(1, n + 1))
    for i in np.argsort(-mx)[:60]:
        y, x = pos[i]
        big.append(dict(x=int(x), y=int(y), px=int(sz[i]), off=float(A[y, x]), on=float(B[y, x])))
    print('patches off every path', n, 'largest changes:')
    for b in big[:15]:
        print('  ', b)
# on a path: how the light moved, on lit and on dark surroundings
back = ndi.median_filter(SB[::4, ::4], 9)
lit = np.kron(back > 2, np.ones((4, 4), bool))[:rv.H, :rv.W]
for nm, m in (('lit surroundings', lit), ('dark', ~lit)):
    q = ch & mask & m
    print(nm, 'changed on paths', q.sum(), 'darker %.3f' % (B < A)[q].mean(), 'brighter by over 1 thousandth', int(((B - A) > 1)[q].sum()), 'darker by over 1', int(((A - B) > 1)[q].sum()))
# for the pairs: the middle of each site's path inside the frame, and the light round it
MX, MY, BK = (np.full(len(xy), np.nan) for _ in range(3))
ins = (X > 210) & (X < rv.W - 210) & (Y > 210) & (Y < rv.H - 210)
for i in range(len(xy)):
    q = np.flatnonzero(ins[:, i])
    if len(q):
        d = np.array([SA[int(Y[k, i]), int(X[k, i])] for k in q])
        near = np.convolve(d, np.ones(9), 'same').argmax()              # where the path is brightest: that is where a line would show
        MX[i], MY[i], BK[i] = X[q[near], i], Y[q[near], i], back[int(Y[q[near], i]) // 4 - 1, int(X[q[near], i]) // 4 - 1]
json.dump(dict(big=big, sites=[dict(x=int(a), y=int(b), dn=float(m), **(dict(mx=MX[i], my=MY[i], back=BK[i]) if MX[i] == MX[i] else {}), **{'%s_%s' % (k, q): float(res[k][q][i]) for k in ('off', 'on') for q in ('s', 'z', 'beats', 'holes')})
                               for i, ((a, b), m) in enumerate(zip(xy, mid))]), open(out, 'w'))
