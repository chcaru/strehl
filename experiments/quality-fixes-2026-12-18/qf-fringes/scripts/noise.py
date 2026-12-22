"""qf-fringes stage 1: the measure's noise floor, from frames of one focal plane shot again and again.
python -I noise.py <capture folder> <groups> : member 1 of each group (night 11 'C', focus 60,680), own sites only.
A tile's red (blue) offset against green should come out the same in every repeat; its spread over the repeats is the floor."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
import numpy as np, fr, raws
d = pathlib.Path(sys.argv[1]); n = int(sys.argv[2])
L = [fr.tiles(raws.own(raws.raw(d / ('frame-%06d.ARW.straw' % (4 * i + 1))))) for i in range(n)]
K = set.intersection(*[{(r[0], r[1]) for r in t} for t in L])       # tiles lit in every repeat
T = np.stack([np.array([r for r in t if (r[0], r[1]) in K]) for t in L])
np.save('C:/strehl-scratch/impl/qf-fringes/out/noise-%s.npy' % d.name[-6:], T)
s = T[:, :, 3].mean(0); half = s >= np.percentile(s, 50)
for c, k in ((4, 'red'), (8, 'blue')):
    ok = T[:, :, c + 3] > 0
    for need, what in ((n, 'tiles counting in every repeat'), ((n + 1) // 2, 'in at least half')):
        q = half & (ok.sum(0) >= need)
        if q.sum() < 3: print(k, what, q.sum()); continue
        D = np.where(ok[:, q, None], T[:, q, c:c + 2], np.nan); e = np.linalg.norm(D - np.nanmedian(D, 0), axis=2); e = e[np.isfinite(e)]
        m = np.linalg.norm(np.nanmedian(D, 0), axis=1)
        print('%s %s: %d of %d; scatter about the tile\'s own median %.3f px median, %.3f px 90 %%; the offset itself %.2f px median' % (k, what, q.sum(), half.sum(), np.median(e), np.percentile(e, 90), np.median(m)))
