"""Reviewer qf-review-hdrneg: pixels whose export light is black today (all
three channels 0 after hdr_gamut) and not black with odd. Where are they, how
bright, and are they in the open ground? usage: blacks.py <name> ...
"""
import sys

import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-review-hdrneg/scripts')
from analyse import load  # noqa: E402

Y = np.array([0.2627, 0.6780, 0.0593])
for name in sys.argv[1:]:
    idx, rec, meta = load(name)
    W = meta['width']
    neg = (idx & 0x80000000) != 0
    i = (idx & 0x7FFFFFFF).astype(np.int64)
    pre, lp, lo = rec[:, 3:6], rec[:, 6:9], rec[:, 9:12]
    pb, ob = (lp == 0).all(1), (lo == 0).all(1)
    m = neg & pb & ~ob
    lit = (lp @ Y) > 0.5  # recorded pixels over 0.5 nit today
    lx, ly_ = i[lit] % W, i[lit] // W
    print(f'{name}: black today, not with odd: {m.sum()}; black with odd, not today: {(neg & ob & ~pb).sum()}')
    if m.sum():
        L = lo[m] @ Y
        print(f'   odd light of these: max {L.max():.3g} nits, p50 {np.median(L):.3g}; max channel {lo[m].max():.3g} nits;'
              '')
        print(f'   pre of the first five: {np.round(pre[m][:5], 5).tolist()}')
        print(f'   odd light of the first five: {np.round(lo[m][:5], 4).tolist()}')
        xs, ys = i[m] % W, i[m] // W
        # distance to the nearest recorded lit pixel (lit pixels are only those
        # recorded: every negative one and 1 in 16 of the rest)
        from scipy.spatial import cKDTree  # noqa: E402
        t = cKDTree(np.stack([lx, ly_], 1))
        d, _ = t.query(np.stack([xs, ys], 1))
        print(f'   distance to the nearest lit (recorded) pixel: p50 {np.median(d):.1f} px, max {d.max():.1f} px;'
              f' bbox x {xs.min()}..{xs.max()} y {ys.min()}..{ys.max()}')
        sys.path.insert(0, 'C:/strehl-scratch/impl/qf-review-hdrneg/scripts')
        from analyse import pq  # noqa: E402
        code = np.round(1023 * pq(lo[m].max(1)))
        far = d > 20
        print(f'   PQ 10-bit code of the brightest channel (full range): max {code.max():.0f}, p50 {np.median(code):.0f};'
              f' more than 20 px from a recorded lit pixel: {far.sum()} (codes {sorted(set(code[far].astype(int).tolist()))})')
