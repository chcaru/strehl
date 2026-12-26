"""Third way to ask the net's cause: does it stand where the SHARP shot's light came from the shorter exposure (and so loses the vote, which is what the rule changes)?

For each px: does any plane within one depth of field of the sharp one hold filled light there (noise over 3 times the model's)? Then the distance to the nearest such px. Per tile of
8 px: nets less chance (net.py) by that distance, and by the winners' light jump inside each distance. If two exposures are the cause, nets are at a small distance only, at any light jump.
Then: of the nets that the exposure rule removes, and of those that it leaves, how many lie near.
"""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import net
from net import mat, np, cv2, ARR, OUT
from netcause import tiles, jump

if __name__ == '__main__':
    mat.guard(2.4)
    s = 'scarab'; near = np.load(OUT / f'{s}-stream.npz')['near']; H, W = mat.shape(s)
    K = near[np.minimum(np.arange(H) // 16, near.shape[0] - 1)[:, None], np.minimum(np.arange(W) // 16, near.shape[1] - 1)[None]]
    f = np.zeros((H, W), bool); lost = np.load(OUT / 'winners.npz'); w = lost['w'][0]; g = lost['g'][0]
    for k in range(mat.count(s)):
        m = np.abs(K - k) <= 9
        if not m.any(): continue
        P = mat.plane(s, k)[..., 1]; V = np.asarray(mat.variance(s, k)); V = V if V.ndim == 2 else V[..., 1]
        f |= m & (V > 3 * (.202 * np.maximum(cv2.blur(P, (2, 2)), 0) + 8))
    print('px where a plane near the sharp one is filled: %.2f %%' % (100 * f.mean()))
    d = tiles(cv2.distanceTransform(1 - f.astype('u1'), cv2.DIST_L2, 5)); lj = tiles(jump(g, rel=True))
    M = np.array(mat.MATRIX[s], 'f4').T
    fold = net.codes(np.load(ARR / 'fold-unset.npy').astype('f4') / mat.WHITE @ M, 2.)
    arms = {'fold': fold, 'finished today, no layer': net.codes(np.array(mat.finished(s, 'today-no-layer')), 2.), 'finished with the exposure rule, no layer': net.codes(np.array(mat.finished(s, 'rule-no-layer')), 2.)}
    for n, c in arms.items():
        a, b, lit = net.score(c, 2); y, yo, q = tiles(a) > 0, tiles(b) > 0, tiles(lit) > .5
        r = lambda m: '%6.2f %% of %5d (%4d nets less %4d)' % (100 * (y[m].mean() - yo[m].mean()) if m.any() else np.nan, m.sum(), y[m].sum(), yo[m].sum())
        print(n)
        for lo, hi in ((0, 4), (4, 12), (12, 24), (24, 48), (48, 1e9)):
            m = q & (d >= lo) & (d < hi); t = np.quantile(lj[q], .8)
            print('   %3d to %4.0f px from filled light: %s | light jumps much: %s | little: %s' % (lo, min(hi, 9999), r(m), r(m & (lj > t)), r(m & (lj <= t))))
