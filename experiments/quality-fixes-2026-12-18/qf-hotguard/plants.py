"""The opposite error: real hot sites under light.   python plants.py NAME=CUT.npz [...] [LIMIT]

A known excess is put on 3,000 places drawn at random (patches.py), in every shot of the pass's eight sampled groups, with its own shot noise.
The finder's rule then runs on them (3 sigma over the second largest neighbour in all four shots, in five of the eight groups), without the
guard and with it (light.py's share, its median over the groups whose neighbours can be read, at most LIMIT; five such groups). By the level
of the surroundings, in the median group: how many plants are found, and how many of those the guard then refuses."""
import sys

import numpy as np

import light

LIMIT = float(sys.argv[-1]) if '=' not in sys.argv[-1] else .25
rng = np.random.default_rng(20261224)
for a in sys.argv[1:]:
    if '=' not in a:
        continue
    name, f = a.split('=')
    c = np.load(f)
    k = np.flatnonzero(c['n'] == 0)
    g = np.asarray(c['groups'], int)
    P = c['p'][g][:, :, k].astype(np.float32)                 # 8, 4, places, 9, 9
    x, y = c['x'][k], c['y'][k]
    green = (x + y) % 2 == 1
    ring = np.where(green[:, None, None], np.array(light.GR)[None], np.array(light.RB)[None])
    level = np.median(P[:, :, np.arange(len(k))[:, None], 4 + ring[..., 0], 4 + ring[..., 1]].mean(1), (0, 2))
    print('==', name)
    for lo, hi in ((-9, 30), (30, 100), (100, 300), (300, 1000), (1000, 3000), (3000, 14000)):
        w = (level >= lo) & (level < hi)
        for e in (0, 15, 30, 60, 130, 300, 1000):
            Q = P[:, :, w].copy()
            Q[..., 4, 4] = np.minimum(Q[..., 4, 4] + np.round(e + rng.normal(size=Q.shape[:3]) * np.sqrt(light.G * e)), 15360 - 512)
            n = Q.shape[2]
            r = np.sort(Q[:, :, np.arange(n)[:, None], 4 + ring[w][..., 0], 4 + ring[w][..., 1]], -1)
            up = (Q[..., 4, 4] - r[..., 6] > 3 * np.sqrt(light.var(r[..., 6]))).all(1)             # groups, places
            found = up.sum(0) >= 5
            if not found.any():
                continue
            share, clip = np.full((8, n), np.nan), np.zeros((8, n), bool)
            for j in range(8):
                own, _, b, _, cl, _, _ = light.both(Q[j].transpose(1, 0, 2, 3)[:, :], x[w], y[w])
                share[j], clip[j] = b / np.where(own == 0, 1, own), cl
            good = up & ~clip
            med = np.nanmedian(np.where(good, share, np.nan), 0)
            keep = found & (good.sum(0) >= 5) & (med <= LIMIT)
            print('level %5d to %5d  plant %4d DN: of %4d found %4d, with the guard %4d; refused as clipped %d, as light %d' % (
                max(lo, 0), hi, e, n, found.sum(), keep.sum(), (found & (good.sum(0) < 5)).sum(), (found & (good.sum(0) >= 5) & (med > LIMIT)).sum()))
