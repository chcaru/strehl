"""qf-hotsites: whole-sensor accumulators of one capture's four-shot groups of one tier.

    python -X faulthandler scan.py <capture folder> <tier: base or highlight or all> <out npz> [first last]

For every sensor site, over all groups: `sum_ex` the summed excess over the median of the eight nearest same-colour sites,
`sum_min` the sum over groups of the smallest of the group's four excesses, `n_top` the number of frames in which the site
stands over the SECOND LARGEST of the eight by 3 sigma of the injected model at that neighbour's level, `n_grp` the number of
groups in which all four members do, `sum_med` the summed surroundings. Single-shot frames: a group is one frame."""
import sys
import time
import numba as nb
import numpy as np
sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import hs

nb.set_num_threads(10)


@nb.njit(parallel=True)
def add(a, med, top, g2, r2, first, last, sum_ex, sum_med, n_top, n_grp, sum_min, gm, gt):
    h, w = a.shape
    for y in nb.prange(h):
        for x in range(w):
            e = a[y, x] - med[y, x]
            t = a[y, x] - top[y, x]
            lv = top[y, x] if top[y, x] > 0 else 0
            up = t > 0 and t * t > 9 * (g2 * lv + r2)
            sum_ex[y, x] += e
            sum_med[y, x] += med[y, x]
            n_top[y, x] += up
            if first or e < gm[y, x]:
                gm[y, x] = e
            gt[y, x] = up if first else (gt[y, x] and up)
            if last:
                sum_min[y, x] += gm[y, x]
                n_grp[y, x] += gt[y, x]


if __name__ == '__main__':
    folder, tier, out = sys.argv[1:4]
    gs = [g for g in hs.groups(folder) if tier in ('all', g['tier'])]
    if len(sys.argv) > 5:
        gs = gs[int(sys.argv[4]):int(sys.argv[5])]
    S = (hs.H, hs.W)
    sum_ex, sum_med, sum_min = (np.zeros(S, np.float32) for _ in range(3))
    n_top, n_grp = np.zeros(S, np.uint16), np.zeros(S, np.uint16)
    med, top, gm = (np.empty(S, np.int16) for _ in range(3))
    gt = np.empty(S, np.bool_)
    names = [(i, m, len(g['files']), f) for i, g in enumerate(gs) for m, f in enumerate(g['files'])]
    t0, lev = time.time(), []
    for (i, m, k, f), a in zip(names, hs.frames(folder, [n[3] for n in names])):
        hs.over(a, med, top)
        iso = gs[i]['iso']
        add(a, med, top, hs.GAIN100 * iso / 100, float(hs.sigma(0, iso)) ** 2, m == 0, m == k - 1, sum_ex, sum_med, n_top, n_grp,
            sum_min, gm, gt)
        lev.append(float(a[::7, ::7].mean()))
        if m == k - 1 and i % 10 == 0:
            print('%.0f s group %d of %d, shutter %s' % (time.time() - t0, i + 1, len(gs), gs[i]['shutter']), flush=True)
    np.savez(out, sum_ex=sum_ex, sum_med=sum_med, sum_min=sum_min, n_top=n_top, n_grp=n_grp, frames=len(names), groups=len(gs),
             shutter=np.array([g['shutter'] for g in gs]), iso=np.array([g['iso'] for g in gs]), ms=np.array([g['ms'] for g in gs]),
             level=np.array(lev))
    print('done', len(names), 'frames', len(gs), 'groups', round(time.time() - t0), 's')
