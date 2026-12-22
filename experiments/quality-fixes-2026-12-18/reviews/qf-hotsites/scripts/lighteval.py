"""Question 2, the judgement. The rule was written before light.npz existed.

    python -B lighteval.py <light npz>

A. L = the smaller of the two passes' light on the spot, over the median of its ring. Real light lies on the site when L is at least
   T = max(10 DN, 4 sigma, a tenth of the level). The sample after the repair keeps K, its own light over its ring.
   LOST: L - K >= T. MARK LEFT: K - (the larger of the two passes) >= T. The null is the same at the decoys, never repaired.
   Dark: ring median under 30 DN.
B. The planted sites' true value is known. Error = repaired - true. LOST and LEFT use the same T. Unlike A, nothing here can be a fault of the
   witness; what is assumed is the size of the plant's own scatter (10 % and shot noise)."""
import sys

import numpy as np

z = np.load(sys.argv[1])
r, p = z['rows'].astype(np.float64), z['plants'].astype(np.float64)
kind, before, after, med = r[:, 4], r[:, 6], r[:, 7], r[:, 8]
av, am, ad, bv, bm, bd = r[:, 11], r[:, 12], r[:, 13], r[:, 15], r[:, 16], r[:, 17]
sig = lambda v: np.sqrt(.404 * np.maximum(v, 0) + 1.334 ** 2)                       # noqa: E731
ok = np.isfinite(av) & np.isfinite(bv) & np.isfinite(med) & (ad < .75) & (bd < .75)
print('samples %d, with two witnesses within 0.75 px %d' % (len(r), ok.sum()))
lo, hi = np.minimum(av - am, bv - bm), np.maximum(av - am, bv - bm)
K = after - med
lev = np.maximum.reduce([av, bv, after, med])
T = np.maximum.reduce([np.full(len(r), 10.0), 4 * sig(lev), .1 * lev])
light = lo >= T
for nm, m in (('dark surroundings', med < 30), ('lit', med >= 30)):
    for kn, k in (('mapped, repaired', 0), ('decoys, null', 1)):
        q = ok & m & (kind == k)
        e = (after - med) - (lo + hi) / 2
        print('%s, %s: n %d; real light on the site %d; of those LOST %d (%.1f %%); lost of all %.4f %%; mark left %d (%.4f %%); error over the witnesses 50/90/99/99.9 %%: %s' % (
            nm, kn, q.sum(), (q & light).sum(), (q & light & (lo - K >= T)).sum(), 100 * (q & light & (lo - K >= T)).sum() / max((q & light).sum(), 1),
            100 * (q & (lo - K >= T)).mean() * len(q) / q.sum(), (q & (K - hi >= T)).sum(), 100 * (q & (K - hi >= T)).sum() / q.sum(),
            np.percentile(np.abs(e[q]), [50, 90, 99, 99.9]).round(1)))
q = ok & (kind == 0) & light & (lo - K >= T)
print('the repairs that lost light: plane shot x y | before after ring | pass a, pass b over their rings | lost')
for i in np.flatnonzero(q)[np.argsort(-(lo - K)[q])][:40]:
    print('  %3d %d %5d %5d | %6.0f %6.0f %6.0f | %6.0f %6.0f | %5.0f' % (*r[i, :4], before[i], after[i], med[i], av[i] - am[i], bv[i] - bm[i], lo[i] - K[i]))
s = np.flatnonzero(q)
if len(s):
    print('on %d sites; loss 50/90/100 %%: %s DN of a white of 14848' % (len(np.unique(r[s, 5])), np.percentile((lo - K)[s], [50, 90, 100]).round(0)))
print('B')
c, strong, truth, rep, pm, ex = p[:, 4], p[:, 5], p[:, 6], p[:, 7], p[:, 8], p[:, 11]
e = rep - truth
lev = np.maximum.reduce([truth, rep, pm])
T = np.maximum.reduce([np.full(len(p), 10.0), 4 * sig(lev), .1 * lev])
print('plants\' own factor over the frame\'s: %.2f to %.2f' % (np.nanmin(p[:, 14]), np.nanmax(p[:, 14])))
for st in (0, 1):
    for k, nm in enumerate(('any place, dark', 'any place, lit', 'spot of light on dark', 'spot of light on lit')):
        m = (strong == st) & ((c == 0) & ((pm < 30) if k == 0 else (pm >= 30)) if k < 2 else c == k - 1)
        if not m.any():
            continue
        L = truth - pm
        print('%-7s %-22s n %6d; excess median %4.0f; error rms %5.1f, unrepaired %5.1f; 1/50/99 %%: %s; LOST %.3f %%; LEFT %.3f %%; light on the spot %.0f DN median, share kept %.2f median, %.2f at the 5th percentile' % (
            'strong' if st else 'usual', nm, m.sum(), np.median(ex[m]), np.sqrt((e[m] ** 2).mean()), np.sqrt((ex[m] ** 2).mean()), np.percentile(e[m], [1, 50, 99]).round(0),
            100 * (e[m] <= -T[m]).mean(), 100 * (e[m] >= T[m]).mean(), np.median(L[m]), *np.percentile((rep - pm)[m] / np.maximum(L[m], 10), [50, 5])))
