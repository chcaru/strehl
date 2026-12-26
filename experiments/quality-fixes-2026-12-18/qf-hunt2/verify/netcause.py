"""Which cause of the net holds: planes far apart, or two exposures?   python netcause.py gather | table

gather: for the merge `haze` of the green scarab's window, whose winning plane at each px was kept (win-0 the finest size, win-1 the next): the
green light of the winner there, and its noise over the injected model's (over 1.5: that light came from a shorter exposure).
table: per tile of 8 px, is there a net (net.py, 2 codes at +2 stops)? Against three predictors of the tile:
    planes   how many planes the winner jumps between neighbouring blocks of 2 px (mean, cut at 20)
    light    how far the winners' light jumps there, as a share of their light (mean of |a - b| / (a + b))
    mixed    the share of px whose winner is a filled one, when it is neither under .1 nor over .9
A predictor that is only a stand-in for another loses its force when the other is held fixed.
"""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import net
from net import mat, np, cv2, ARR, OUT


def tiles(a, f=np.mean, n=8):
    h, w = a.shape[0] // n * n, a.shape[1] // n * n
    return f(a[:h, :w].reshape(h // n, n, w // n, n), axis=(1, 3))


def jump(a, cut=None, rel=False):
    a = a.astype('f4'); b = a[::2, ::2]                              # one value for each block of 2 px
    def d(u, v):
        e = np.abs(u - v)
        return e / np.maximum(u + v, 1) if rel else np.minimum(e, cut)
    j = np.zeros_like(b)
    j[:, 1:] += d(b[:, 1:], b[:, :-1]); j[1:] += d(b[1:], b[:-1])
    return np.repeat(np.repeat(j / 2, 2, 0), 2, 1)


if __name__ == '__main__':
    mat.guard(2.4)
    if sys.argv[1] == 'gather':
        w = [np.load(ARR / f'win-{i}.npy') for i in (0, 1, 2)]
        print('winner range', w[0].min(), w[0].max(), 'planes', mat.count('scarab'))
        g = [np.zeros(w[0].shape, 'f4') for _ in w]; v = [np.zeros(w[0].shape, 'f4') for _ in w]
        # the model's own line: noise against light where nothing was filled: the least noise at a light
        for k in range(mat.count('scarab')):
            P = mat.plane('scarab', k)[..., 1]; V = np.asarray(mat.variance('scarab', k)); V = V if V.ndim == 2 else V[..., 1]
            L = cv2.blur(P, (2, 2))
            for i in range(3):
                m = w[i] == k; g[i][m] = L[m]; v[i][m] = V[m]
        np.savez(OUT / 'winners.npz', g=np.stack(g), v=np.stack(v), w=np.stack(w).astype('i2'))
        L, U = g[0].ravel(), v[0].ravel()
        for a in (0, 100, 300, 1000, 3000, 10000, 20000, 60000):
            m = (L >= a) & (L < a * 3 + 100)
            if m.any(): print(a, 'noise power: 5 %%, middle, 95 %%: %s' % np.percentile(U[m], [5, 50, 95]).round(1), m.sum())
    else:
        z = np.load(OUT / 'winners.npz'); g, v, w = z['g'], z['v'], z['w'].astype('i4')
        M = np.array(mat.MATRIX['scarab'], 'f4').T
        c = net.codes(np.load(ARR / 'fold-haze.npy').astype('f4') * (mat.WHITE if '-unit' in sys.argv else 1) / mat.WHITE @ M, 2.)
        s, o, lit = net.score(c, 2)
        # the injected model as the least noise power for the light, a straight line through bins
        L = np.maximum(g, 0); m = (L[0] > 300) & (L[0] < 3000); k = np.median(v[0][m] / L[0][m]); print('noise power over light where nothing is filled: %.3f' % k)
        filled = v > 3 * (k * L + 8)                                 # a shorter exposure has many times the noise; the least of them here has 5 times
        print('px with a filled winner, sizes 0 to 2: ', filled.mean((1, 2)).round(4))
        y = tiles(s) > 0; yo = tiles(o) > 0; q = tiles(lit) > .5
        for i in (0, 1):
            pj = tiles(jump(w[i], 20)); lj = tiles(jump(g[i], rel=True)); f = tiles(filled[i]); mx = (f > .1) & (f < .9)
            print('size', i, ': tiles lit %d, with a net %d, by chance %d' % (q.sum(), (y & q).sum(), (yo & q).sum()))
            r = lambda m: '%6.2f %% of %5d' % (100 * (y[m & q].mean() - yo[m & q].mean()) if (m & q).any() else np.nan, (m & q).sum())       # less what chance gives there
            pe, le = np.quantile(pj[q], [0, .5, .8, .95, 1]), np.quantile(lj[q], [0, .5, .8, .95, 1])
            print('  planes jump by    ' + ' | '.join('%.1f to %.1f: %s' % (pe[j], pe[j + 1], r((pj >= pe[j]) & (pj <= pe[j + 1]))) for j in range(4)))
            print('  light jumps by    ' + ' | '.join('%.2f to %.2f: %s' % (le[j], le[j + 1], r((lj >= le[j]) & (lj <= le[j + 1]))) for j in range(4)))
            print('  exposures mixed   ' + r(mx) + ' | not mixed ' + r(~mx) + ' | all filled ' + r(f >= .9))
            print('  share of all nets less chance that lies where exposures mix or all are filled: %.0f %%' % (100 * (y[q & (f > .1)].sum() - yo[q & (f > .1)].sum()) / (y[q].sum() - yo[q].sum())))
            print('  within one light jump: mixed against not')
            for j in range(4):
                m = (lj >= le[j]) & (lj <= le[j + 1]); print('     %.2f to %.2f:  mixed %s | not %s' % (le[j], le[j + 1], r(m & mx), r(m & ~mx)))
            print('  within one light jump: planes far (upper half of that bin) against near')
            for j in range(4):
                m = (lj >= le[j]) & (lj <= le[j + 1]); h = np.median(pj[m & q]); print('     %.2f to %.2f:  far %s | near %s' % (le[j], le[j + 1], r(m & (pj > h)), r(m & (pj <= h))))
            print('  within one plane jump: light far against near')
            for j in range(4):
                m = (pj >= pe[j]) & (pj <= pe[j + 1]); h = np.median(lj[m & q]); print('     %.1f to %.1f:  far %s | near %s' % (pe[j], pe[j + 1], r(m & (lj > h)), r(m & (lj <= h))))
