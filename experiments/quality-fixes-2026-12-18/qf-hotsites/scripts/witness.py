"""qf-hotsites: the sites of pass 1's own map, read again in other captures of the same sensor.

    python witness.py <hot-sites.txt> <groups per capture> <out json> <name>=<capture folder>:<tier> [...]

In each capture that many groups spread over it are decoded (four shots a group). For each mapped site: the mean excess over
the ring's median (hs.over's neighbours) in each group, and whether it stands out by the rule's 3 sigma in all four shots.
A site counts as found again when it does so in at least five of eight of the groups. The placebo is the same count at the
sites moved by (6, 10) px, same colour. The median over groups is the site's level in that capture."""
import json
import sys

import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import hs

S = np.loadtxt(sys.argv[1], skiprows=2, ndmin=2)
x, y, mid = S[:, 0].astype(int), S[:, 1].astype(int), (S[:, 2] + S[:, 3]) / 2
n = int(sys.argv[2])
RB = np.array([(-2, -2), (0, -2), (2, -2), (-2, 0), (2, 0), (-2, 2), (0, 2), (2, 2)])
GREEN = np.array([(-1, -1), (1, -1), (-1, 1), (1, 1), (0, -2), (0, 2), (-2, 0), (2, 0)])
out = dict(x=x.tolist(), y=y.tolist(), mapped=mid.round(1).tolist())


def read(a, x, y, iso):
    v = a[y, x].astype(np.float32)
    o = np.where(((x + y) % 2 == 1)[None, :, None], GREEN[:, None], RB[:, None])
    r = np.sort(a[y + o[..., 1], x + o[..., 0]].astype(np.float32), 0)
    s2 = hs.GAIN100 * iso / 100 * np.maximum(r[6], 0) + float(hs.sigma(0, iso)) ** 2
    return v - (r[3] + r[4]) / 2, (v - r[6] > 0) & ((v - r[6]) ** 2 > 9 * s2), (r[3] + r[4]) / 2, r[6] - r[1]


for spec in sys.argv[4:]:
    name, rest = spec.split('=', 1)
    folder, tier = rest.rsplit(':', 1)
    gs = [g for g in hs.groups(folder) if tier in ('all', g['tier']) and len(g['files']) == 4]
    pick = np.unique(np.rint(np.linspace(0, len(gs) - 1, min(n, len(gs)))).astype(int))
    names = [(i, f) for i in pick for f in gs[i]['files']]
    E, U, P, M, Q = ({i: [] for i in pick} for _ in range(5))
    xp, yp = np.clip(x + 6, 2, hs.W - 3), np.clip(y + 10, 2, hs.H - 3)
    for (i, f), a in zip(names, hs.frames(folder, [v[1] for v in names])):
        e, u, m, q = read(a, x, y, gs[i]['iso'])
        E[i].append(e), U[i].append(u), M[i].append(m), Q[i].append(q)
        P[i].append(read(a, xp, yp, gs[i]['iso'])[1])
    e = np.stack([np.mean(E[i], 0) for i in pick])
    need = int(np.ceil(5 * len(pick) / 8))
    found = np.stack([np.all(U[i], 0) for i in pick]).sum(0) >= need
    fake = np.stack([np.all(P[i], 0) for i in pick]).sum(0) >= need
    level = np.median(e, 0)
    out[name] = dict(groups=[int(i) for i in pick], shutter=float(gs[pick[0]]['shutter']), found=found.astype(int).tolist(),
                     placebo=int(fake.sum()), level=level.round(1).tolist(), by_group=e.round(1).tolist(),
                     around=np.median([np.mean(M[i], 0) for i in pick], 0).round(1).tolist())
    line = ['%s shutter %s, %d groups' % (name, gs[pick[0]]['shutter'], len(pick))]
    for lo, hi in ((0, 10), (10, 12), (12, 15), (15, 20), (20, 40), (40, 1e9)):
        k = (mid >= lo) & (mid < hi)
        if k.any():
            line.append('  mapped %g to %g DN: %d sites, found again %d, level over mapped: median %.2f (10-90 %%: %.2f to %.2f)' % (
                lo, hi, k.sum(), found[k].sum(), np.median(level[k] / mid[k]), *np.percentile(level[k] / mid[k], [10, 90])))
    line.append('  placebo places found: %d of %d' % (fake.sum(), len(x)))
    print('\n'.join(line), flush=True)
json.dump(out, open(sys.argv[3], 'w', newline='\n'))
