"""Truly flat places: bare ground, where the finest detail of every shot is that of white noise. Nine planes against all 182, each by its even and odd planes. No pit's mask holds such a place: this is the worst that fewer planes can do."""
from common import *
import folds
from bench import render
n = 'six'; w = folds.inner(n); O = D / n; z = np.load(D / 'through-six.npz'); f = np.percentile(z['fine'], 95, 0); L = np.median(z['light'], 0); x0, y0 = w.where(0, 0); off = 16
ok = cv2.erode(((f < 1.25) & (L < 40)).astype('u1'), np.ones((9, 9), 'u1')) > 0; ok[:off + 2] = ok[-off - 2:] = False; ok[:, :off + 2] = ok[:, -off - 2:] = False
c = np.argwhere(ok); print('flat cells far from anything', len(c)); c = c[np.random.default_rng(3).permutation(len(c))[:60]]
folds.quiet()
with render.held('pit planes, flat ground', need=14): h = [bench.fold(w, folds.HAZE, planes=range(138 + k, 147, 2)).light[..., 1] for k in (0, 1)]
band = lambda a: blur(a, .6) - blur(a, 1.2); u = float(np.median(np.abs(band(np.random.default_rng(1).standard_normal((400, 400)).astype('f4'))))) * 1.4826
def spread(d): b = band(np.ascontiguousarray(d)); return np.array([1.4826 * np.median(np.abs(b[(i - off) * 16:(i - off) * 16 + 16, (j - off) * 16:(j - off) * 16 + 16])) / u for i, j in c])
v = w.variance[142]; one = np.sqrt([np.median(v[(i - off) * 16:(i - off) * 16 + 16, (j - off) * 16:(j - off) * 16 + 16]) for i, j in c]); nine = spread(h[0] - h[1]) * np.sqrt(20) / 9
H = {a: spread(np.load(O / f'{a}-half0.npy', mmap_mode='r')[..., 1] - np.load(O / f'{a}-half1.npy', mmap_mode='r')[..., 1]) / 2 for a in ('chosen', 'cure')}
print('one shot by the model %.2f DN; nine planes %.3f; all planes: chosen %.3f, cure %.3f; nine over the cure %.1f, foretold %.1f; nine over one %.2f, foretold %.2f' % (np.median(one), np.median(nine), *(np.median(q) for q in H.values()), np.median(nine) / np.median(H['cure']), np.sqrt(182 / 9), np.median(nine / one), 1 / 3))
