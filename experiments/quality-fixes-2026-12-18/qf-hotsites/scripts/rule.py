"""qf-hotsites: the map a stack can give of itself, from N groups spread over it.

    python -X faulthandler rule.py <capture folder> <tier> <groups: how many, spread evenly> <out npz>

For each sampled group: every site that stands over the second largest of its eight same-colour neighbours by K sigma of the injected
model (at that neighbour's level) in ALL FOUR members. Saved: group, x, y, the smallest and the mean excess over the
median of the eight, the surroundings, the largest excess, and the most the second largest neighbour stands over that median. The rule itself (in how many sampled groups) is read off afterwards."""
import sys
import numba as nb
import numpy as np
sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import hs

K = 3.0
nb.set_num_threads(10)


@nb.njit(parallel=True)
def step(a, med, top, g2, r2, first, ok, lo, su, md, hi, nb2):
    h, w = a.shape
    for y in nb.prange(h):
        for x in range(w):
            t = a[y, x] - top[y, x]
            lv = max(top[y, x], 0)
            up = t > 0 and t * t > K * K * (g2 * lv + r2)
            e = a[y, x] - med[y, x]
            if first:
                ok[y, x], lo[y, x], su[y, x], md[y, x], hi[y, x], nb2[y, x] = up, e, e, med[y, x], e, top[y, x] - med[y, x]
            else:
                ok[y, x] &= up
                lo[y, x] = min(lo[y, x], e)
                su[y, x] += e
                md[y, x] += med[y, x]
                hi[y, x] = max(hi[y, x], e)
                nb2[y, x] = max(nb2[y, x], top[y, x] - med[y, x])


def lists(members, iso=100):
    S = (hs.H, hs.W)
    med, top, lo, hi, nb2 = (np.empty(S, np.int16) for _ in range(5))
    ok, su, md = np.empty(S, np.bool_), np.empty(S, np.int32), np.empty(S, np.int32)
    n = 0
    for m, a in enumerate(members):
        hs.over(a, med, top)
        step(a, med, top, hs.GAIN100 * iso / 100, float(hs.sigma(0, iso)) ** 2, m == 0, ok, lo, su, md, hi, nb2)
        n += 1
    ok[:2] = ok[-2:] = False
    ok[:, :2] = ok[:, -2:] = False
    y, x = np.nonzero(ok)
    return x, y, lo[y, x], su[y, x] / n, md[y, x] / n, hi[y, x], nb2[y, x]


if __name__ == '__main__':
    folder, tier, n, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
    gs = [g for g in hs.groups(folder) if g['tier'] == tier or tier == 'all']
    pick = sorted({round(i * (len(gs) - 1) / max(n - 1, 1)) for i in range(n)})
    rows = []
    for i in pick:
        x, y, lo, mean, md, hi, nb2 = lists(hs.frames(folder, gs[i]['files']), gs[i]['iso'])
        rows.append(np.c_[np.full(len(x), i), x, y, lo, mean, md, hi, nb2].astype(np.float32))
        print('group %d: %d sites stand out in all of its shots, %d of them over 20 DN in each, %d over 60' % (i, len(x), (lo > 20).sum(), (lo > 60).sum()), flush=True)
    r = np.concatenate(rows)
    np.savez_compressed(out, rows=r, groups=pick)
    key = r[:, 2].astype(np.int64) * hs.W + r[:, 1].astype(np.int64)
    u, c = np.unique(key, return_counts=True)
    print('sites by the number of sampled groups they stand out in:', {int(k): int((c == k).sum()) for k in np.unique(c)})
