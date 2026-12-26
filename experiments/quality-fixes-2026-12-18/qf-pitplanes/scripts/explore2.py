"""How fast a floor goes out of focus: likeness (2-8 px) of the shot d planes off to the shot at the coherence peak. 40 floors by lot. Single shots only."""
from common import *
w = win('low'); z = np.load(D/'through-low.npz'); L, sh, pw = z['light'], z['shared'], z['power']; N = len(L)
al = np.zeros_like(L); al[:-1] = sh[:-1] / np.sqrt(np.maximum(pw[:-1] * pw[1:], 1e-12)); a2 = np.zeros_like(L); a2[1:-1] = (al[:-2] + al[1:-1]) / 2
k = a2.argmax(0); I, J = np.indices(k.shape); lo = L.min(0); at = L[k, I, J]
sweep = np.array([L[max(0, q-30):q+31, i, j].max() for q, i, j in zip(k.ravel(), I.ravel(), J.ravel())]).reshape(k.shape)
floor = (a2.max(0) >= .9) & (at <= 1.25 * np.maximum(lo, 5)) & (sweep >= 2 * at) & (at > 20) & (z['fine'][k, I, J] >= 3)
print('cells', k.size, 'floor', floor.sum(), 'k of floor', np.percentile(k[floor], [5, 50, 95]), 'light', np.percentile(at[floor], [5, 50, 95]))
from scipy import ndimage as nd
med = nd.median_filter(k, 3); print('floor cells within 3 of the 3x3 middle', np.mean(np.abs(k - med)[floor] <= 3))
import tifffile
dep = np.rot90(tifffile.imread('G:/strehl-work/qf-pitcard/whole/scarab-cure3/result.depth.tif', key=0)); x0, y0 = z['corner']
ys = (y0 + 16*np.arange(k.shape[0]) + 8)//16; xs = (x0 + 16*np.arange(k.shape[1]) + 8)//16; d = dep[np.ix_(ys, xs)]
print('engine depth less rule, on floor: percentiles', np.round(np.percentile((d - k)[floor], [5, 25, 50, 75, 95]), 1), 'over 6 off', np.mean(np.abs(d-k)[floor] > 6))
rng = np.random.default_rng(5); c = np.argwhere(floor); c = c[(c > 4).all(1) & (c < np.array(k.shape) - 4).all(1)]; c = c[rng.permutation(len(c))[:40]]
R = np.arange(-14, 15); fine = lambda a: blur(a, .8) - blur(a, 3); need = {}
for n, (i, j) in enumerate(c):
    for m, e in enumerate(R): need.setdefault(int(np.clip(k[i, j] + e, 0, N-1)), []).append((n, m, i, j))
cut = np.zeros((40, len(R), 16, 16), 'f4')
for q in sorted(need):
    f = fine(np.ascontiguousarray(w.planes[q][..., 1]))
    for n, m, i, j in need[q]: cut[n, m] = f[i*16:i*16+16, j*16:j*16+16]
v = cut.reshape(40, len(R), -1); v = v - v.mean(-1, keepdims=True); o = v[:, 14:15]; r = (v * o).sum(-1) / np.sqrt((v*v).sum(-1) * (o**2).sum(-1)); s = (v * o).sum(-1) / (o**2).sum(-1)
print('d    ', R); print('alike', np.round(np.median(r, 0), 2)); print('slope', np.round(np.median(s, 0), 2))
