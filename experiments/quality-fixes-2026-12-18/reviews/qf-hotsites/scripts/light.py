"""Question 2. Does the repair take real light? Two tests that share the frames.

A, witnesses. Each repaired sample of pass 1 against passes 2 and 3 (the planes just before and just after it in focus). The same
spot of the picture falls on other photosites there. Every witness shot is registered on its own to the sample's surroundings
(41 px of the 2 x 2 mean, which holds all four colours at every place), and the nearest sample of the same colour is read.
Decoys: unmapped sites 6 to 30 px away, never repaired, the same procedure.
B, plants. Unmapped sites, whose true value is known, get a hot site's excess and the program's own repair.

    python -B light.py <map p1> <map p2> <map p3> <out npz> [every, or planes as 56,64,]"""
import os
import sys

import numba as nb
import numpy as np

import rv

m1, m2, m3, out = sys.argv[1:5]
every = sys.argv[5] if len(sys.argv) > 5 else '3'
wanted = [int(q) for q in every.split(',') if q] if ',' in every else range(0, 999, int(every))
rng = np.random.default_rng(20261222)
SEQ = [(0, 0), (1, 0), (1, -1), (0, -1)]                 # (sy, sx): member m's site q sees member 0's site q + s
U = rv.placements(rv.S / 'maps' / 'u.warpmap.txt')
ug = rv.groups(rv.UNION)
caps = {'p1': rv.P1, 'p2': rv.P2, 'p3': rv.P3}
gs = {n: rv.groups(f) for n, f in caps.items()}
ino = {os.stat(f / (g[0] + '.straw')).st_ino: (n, k) for n, f in caps.items() for k, g in enumerate(gs[n])}
order = [ino[os.stat(rv.UNION / (g[0] + '.straw')).st_ino] for g in ug]
assert len(order) == len(U) == 321
print('union order starts', order[:7])
maps = {n: rv.read_map(m)[:2] for n, m in (('p1', m1), ('p2', m2), ('p3', m3))}
XY, LH = maps['p1']
N = len(XY)
hot = np.zeros((rv.H, rv.W), bool)
for xy, _ in maps.values():
    hot[xy[:, 1], xy[:, 0]] = True
near = hot.copy()
for d in range(1, 4):
    for a in ((d, 0), (-d, 0), (0, d), (0, -d), (d, d), (-d, -d), (d, -d), (-d, d)):
        near |= np.roll(hot, a, (0, 1))


@nb.njit(parallel=True, cache=False)
def box(a):
    h, w = a.shape
    o = np.empty((h, w), np.float32)
    for y in nb.prange(h - 1):
        for x in range(w - 1):
            o[y, x] = (float(a[y, x]) + a[y, x + 1] + a[y + 1, x] + a[y + 1, x + 1]) / 4 - 512
        o[y, w - 1] = o[y, w - 2]
    o[h - 1] = o[h - 2]
    return o


R, K = 20, 5


@nb.njit(parallel=True, cache=False)
def register(A, B, ax, ay, bx, by):
    """The shift to add to (bx, by) so that B there looks like A at (ax, ay); second and third columns: correlation, texture."""
    n = len(ax)
    o = np.zeros((n, 4), np.float32)
    h, w = A.shape
    for i in nb.prange(n):
        x, y, u, v = ax[i], ay[i], bx[i], by[i]
        if min(x, y) < R + 1 or x > w - R - 2 or y > h - R - 2 or min(u, v) < R + K + 1 or u > w - R - K - 2 or v > h - R - K - 2:
            continue
        p = A[y - R:y + R + 1, x - R:x + R + 1]
        q = p - p.mean()
        sp = np.sqrt((q * q).mean())
        o[i, 3] = sp
        c = np.full((2 * K + 1, 2 * K + 1), -1.0, np.float32)
        for dy in range(-K, K + 1):
            for dx in range(-K, K + 1):
                r = B[v + dy - R:v + dy + R + 1, u + dx - R:u + dx + R + 1]
                m = r.mean()
                s = 0.0
                t = 0.0
                for yy in range(2 * R + 1):
                    for xx in range(2 * R + 1):
                        z = r[yy, xx] - m
                        s += z * q[yy, xx]
                        t += z * z
                c[dy + K, dx + K] = s / np.sqrt(t * sp * sp * (2 * R + 1) ** 2 + 1e-6)
        k = c.argmax()
        j, e = k // (2 * K + 1), k % (2 * K + 1)
        o[i, 2] = c[j, e]
        if 0 < j < 2 * K and 0 < e < 2 * K:
            a0, a1, a2 = c[j - 1, e], c[j, e], c[j + 1, e]
            b0, b1, b2 = c[j, e - 1], c[j, e], c[j, e + 1]
            o[i, 1] = j - K + 0.5 * (a0 - a2) / (a0 - 2 * a1 + a2 - 1e-9)
            o[i, 0] = e - K + 0.5 * (b0 - b2) / (b0 - 2 * b1 + b2 - 1e-9)
        else:
            o[i, 2] = -1
    return o


def ring(f, x, y):
    rx, ry = rv.ring_xy(x, y)
    r = f[ry, rx].astype(np.float32) - 512
    r[hot[ry, rx]] = np.nan
    return np.nanmedian(r, 1), np.nanvar(r, 1, ddof=1), np.nanmax(r, 1)


rows, plants = [], []
for u, (n, k) in enumerate(order):
    if n != 'p1' or k not in wanted or u == 0 or u == len(order) - 1:
        continue
    fr = rv.group(caps['p1'], gs['p1'][k])
    wit = []
    for j in (u - 1, u + 1):
        nn, kk = order[j]
        g = rv.group(caps[nn], gs[nn][kk])
        for f in g:
            rv.repair(f, *maps[nn])
        wit.append([(f, box(f), j) for f in g])
    for m in range(4):
        f0 = fr[m]
        f = f0.copy()
        fac, ch = rv.repair(f, XY, LH)
        L = box(f)
        dx, dy = rng.integers(3, 16, (2, 2 * N)) * 2 * rng.choice([-1, 1], (2, 2 * N))
        x = np.concatenate([XY[:, 0].astype(int), np.repeat(XY[:, 0].astype(int), 2) + dx])
        y = np.concatenate([XY[:, 1].astype(int), np.repeat(XY[:, 1].astype(int), 2) + dy])
        kind = np.r_[np.zeros(N, int), np.ones(2 * N, int)]
        idx = np.r_[np.arange(N), np.repeat(np.arange(N), 2)]
        ok = (x > 30) & (x < rv.W - 31) & (y > 30) & (y < rv.H - 31) & ((kind == 0) | ~near[np.clip(y, 0, rv.H - 1), np.clip(x, 0, rv.W - 1)])
        x, y, kind, idx = x[ok], y[ok], kind[ok], idx[ok]
        med, sc, top = ring(f, x, y)
        # only places that can hold light: the surroundings lit, or the picture's own spots near by in a witness
        X, Y = rv.to_ref(U[u], x + SEQ[m][1], y + SEQ[m][0])
        rec = np.full((len(x), 2, 4), np.nan, np.float32)            # per witness pass: value, its ring median, distance, correlation
        for wi, w in enumerate(wit):
            best = np.full(len(x), 9.0, np.float32)
            for q, (g, B, j) in enumerate(w):
                gx, gy = rv.from_ref(U[j], X, Y)
                gx, gy = gx - SEQ[q][1], gy - SEQ[q][0]
                bx, by = np.rint(gx).astype(int), np.rint(gy).astype(int)
                r = register(L, B, x, y, bx, by)
                good = (r[:, 2] > 0.5) & (r[:, 3] > 2.0)
                tx, ty = np.where(good, bx + r[:, 0], gx), np.where(good, by + r[:, 1], gy)
                # the nearest site of the same colour
                for ox in (-1, 0, 1):
                    for oy in (-1, 0, 1):
                        sx, sy = np.rint(tx).astype(int) + ox, np.rint(ty).astype(int) + oy
                        gr = (x + y) % 2 == 1
                        same = np.where(gr, (sx + sy) % 2 == 1, (sx % 2 == x % 2) & (sy % 2 == y % 2))
                        d = np.hypot(sx - tx, sy - ty)
                        inn = (sx > 3) & (sx < rv.W - 4) & (sy > 3) & (sy < rv.H - 4)
                        sx, sy = np.clip(sx, 3, rv.W - 4), np.clip(sy, 3, rv.H - 4)
                        t = same & inn & (d < best) & ~hot[sy, sx]
                        if t.any():
                            best[t] = d[t]
                            rec[t, wi, 0] = g[sy[t], sx[t]].astype(np.float32) - 512
                            rec[t, wi, 1] = ring(g, sx[t], sy[t])[0]
                            rec[t, wi, 2] = d[t]
                            rec[t, wi, 3] = np.where(good, r[:, 2], 0)[t]
        rows.append(np.c_[np.full(len(x), k), np.full(len(x), m), x, y, kind, idx, f0[y, x].astype(np.float32) - 512, f[y, x].astype(np.float32) - 512, med, sc, top,
                          rec.reshape(len(x), 8), np.full(len(x), fac)].astype(np.float32))
        # B: plants. Random places; spots of light on dark surroundings; spots on lit ones.
        px, py = rng.integers(8, rv.W - 8, 400000), rng.integers(8, rv.H - 8, 400000)
        t = ~near[py, px]
        px, py = px[t], py[t]
        pm, ps, pt = ring(f0, px, py)
        v = f0[py, px].astype(np.float32) - 512
        spot = v - pt > 3 * np.sqrt(.404 * np.maximum(pt, 0) + 1.78)
        spot &= v - pm >= 10
        sel = [np.flatnonzero(~spot)[:1200], np.flatnonzero(spot & (pm < 30))[:600], np.flatnonzero(spot & (pm >= 30))[:600]]
        for strong in (0, 1):
            s = np.concatenate(sel)
            cl = np.concatenate([np.full(len(a), c) for c, a in enumerate(sel)])
            mid = LH.mean(1)
            pool = np.flatnonzero(mid >= 20) if strong else np.arange(N)
            e = LH[rng.choice(pool, len(s))]
            # places that touch are dropped, so no plant sits in another's ring
            occ, keep = set(), []
            for i, (a, b) in enumerate(zip(px[s] // 6, py[s] // 6)):
                if (a, b) not in occ:
                    occ.add((a, b))
                    keep.append(i)
            s, cl, e = s[keep], cl[keep], e[keep]
            ex = e.mean(1) * fac * (1 + .10 * rng.standard_normal(len(s)))
            ex = np.maximum(ex + np.sqrt(.404 * ex) * rng.standard_normal(len(s)), 0)
            g = f0.copy()
            xy = np.c_[px[s], py[s]].astype(np.uint32)
            truth = g[py[s], px[s]].astype(np.float32)
            g[py[s], px[s]] = np.clip(np.rint(truth + ex), 0, 16383)
            fp, _ = rv.repair(g, xy, e)
            plants.append(np.c_[np.full(len(s), k), np.full(len(s), m), px[s], py[s], cl, np.full(len(s), strong), truth - 512, g[py[s], px[s]].astype(np.float32) - 512, pm[s],
                                ps[s], pt[s], ex, e, np.full(len(s), fp)].astype(np.float32))
    print('plane', k, 'between', order[u - 1], order[u + 1], 'factor %.2f' % fac, 'plants\' factor %.2f' % fp, flush=True)
np.savez_compressed(out, rows=np.concatenate(rows), plants=np.concatenate(plants),
                    row_cols='plane shot x y kind(0 mapped,1 decoy) site before after ring_median ring_var ring_max a_v a_med a_dist a_corr b_v b_med b_dist b_corr factor',
                    plant_cols='plane shot x y class(0 any,1 spot on dark,2 spot on lit) strong truth repaired ring_median ring_var ring_max excess low high factor')
