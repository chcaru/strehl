"""Are an arm's coloured edges in the single planes?   python fringeplanes.py <subject> <gain> <arm> [places a kind]

Takes places where fringe.py finds a cluster in <arm> and none in the default (NEW) and places where the default has one and the arm
none (GONE), drawn by lot. At each, three planes round the depth map's plane are read by place.py. The colour distance is the mean
over 5 px round the place of |red less green| and |blue less green| between an arm and a plane, on the display scale, for the plane
it is nearest to. Printed: the distances of every arm, the share of places where <arm> is nearer than the default, and the share
where a plane itself has a coloured cluster within 3 px (chance: the same planes 12 px to the side)."""
import contextlib
import io
import json
import sys

import numpy as np
import tifffile
from scipy import ndimage as nd

import fringe as F
import place

N = 48


def code(c, gain):
    v = np.clip(c * gain, 0, 1)
    return np.where(v <= .0031308, 12.92 * v, 1.055 * np.power(v, 1 / 2.4) - .055).astype(np.float32)


def main(name, gain, arm, most=30):
    s = json.load(open(F.G / 'scan' / (name + '.json')))
    f = [s['arms'][a] for a in ('default', arm)]
    where = np.concatenate([(F.shown(f[0], gain, slice(y, y + 256)) != F.shown(f[1], gain, slice(y, y + 256))).any(-1) for y in range(0, len(tifffile.memmap(f[0], mode='r')), 256)])
    mb, cb, _ = F.specks(F.shown(f[0], gain))
    mv, cv, _ = F.specks(F.shown(f[1], gain))
    H, W = where.shape
    pick = lambda c, other: [(int(x), int(y)) for y, x in np.round(c).astype(int) if where[y, x] and not other[y, x] and N < x < W - N and N < y < H - N]      # noqa: E731
    sets = {'NEW': pick(cv, nd.binary_dilation(mb, iterations=4)), 'GONE': pick(cb, nd.binary_dilation(mv, iterations=4))}
    rng = np.random.default_rng(7)
    oy, ox = np.mgrid[-N // 2:N // 2, -N // 2:N // 2]
    near = np.hypot(oy, ox) <= 5
    res = {}
    for kind, p in sets.items():
        rows, hit, chance = [], [], []
        for i in rng.permutation(len(p))[:int(most)]:
            t = F.G / 'work' / ('fp-%s.tiff' % name)
            say = io.StringIO()
            with contextlib.redirect_stdout(say):
                place.main(name, '%d,%d' % p[i], N, t, 3)
            a = code(tifffile.imread(t), float(gain))
            c = [a[:, k:k + N] for k in range(0, a.shape[1], N)]
            arms = [k for k in ('default', 'ring', 'off', 'rim', 'both') if "'%s'" % k in say.getvalue()]
            planes, c = c[:-len(arms)], dict(zip(arms, c[-len(arms):]))
            if not planes:
                continue
            chroma = lambda q: q[..., (0, 2)] - q[..., 1:2]      # noqa: E731
            rows.append([min(np.abs(chroma(c[k]) - chroma(q))[near].mean() for q in planes) for k in arms])
            m = [F.specks(q)[0] for q in planes]
            hit.append(any(q[N // 2 - 3:N // 2 + 4, N // 2 - 3:N // 2 + 4].any() for q in m))
            chance.append(np.mean([any(q[N // 2 - 3:N // 2 + 4, N // 2 + d - 3:N // 2 + d + 4].any() for q in m) for d in (-12, 12)]))
        r = np.array(rows)
        d, a = r[:, arms.index('default')], r[:, arms.index(arm)]
        res[kind] = dict(places=len(p), read=len(r), distance=dict(zip(arms, r.mean(0).round(4).tolist())), nearer=round(float((a < d).mean()), 3),
                         plane_has_it=round(float(np.mean(hit)), 3), chance=round(float(np.mean(chance)), 3))
        print(name, arm, kind, res[kind], flush=True)
    json.dump(res, open(F.G / 'measure' / ('fringeplanes-%s-%s.json' % (name, arm)), 'w'))


if __name__ == '__main__':
    main(*sys.argv[1:])
