"""After the fact, no pass line: the seam round the mask over the whole window, in arcs of 16 px where the light is under 800 DN on both sides and changes little in the sharp plane of the cell. And a null: the same contour laid 40 px aside."""
import sys, numpy as np, replay as r
from scipy import ndimage as nd
base = np.load(r.G / 'out/my-rule.npy')[..., 1]; v = np.load(r.G / 'out/c2.npy')[..., 1]; A = np.load(r.G / 'out/pairs.npz')['A']; ok = np.load(r.G / 'out/foreign.npz')['ok']; m0 = np.load(r.G / 'out/c2-mask.npy') > .5
lit = nd.gaussian_filter(np.maximum(A, base), 3) < 800; good = np.kron(ok, np.ones((48, 48), bool)) & lit
for name, m in (('the contour', m0), ('laid 40 px aside', np.roll(m0, (40, 40), (0, 1)))):
    inn, out = nd.distance_transform_edt(m), nd.distance_transform_edt(~m); a, b = (inn > 0) & (inn <= 3) & good, (out > 0) & (out <= 3) & good
    lab = np.add.outer(np.arange(2592) // 16 * 1000, np.arange(2592) // 16); n = int(lab.max()) + 1; f = lambda s, u: np.bincount(lab[s], u[s], n); ca, cb = np.bincount(lab[a], minlength=n), np.bincount(lab[b], minlength=n); k = (ca >= 12) & (cb >= 12)
    st = lambda u: (f(a, u) / np.maximum(ca, 1) - f(b, u) / np.maximum(cb, 1))[k]
    for q, u in (('baseline', base), ('cure 2', v)): x = st(u) - st(A); print('%-18s %-9s %d arcs: step beyond the sharp plane, mean %.1f DN, median size %.1f, 90 %% %.1f, 99 %% %.1f' % (name, q, k.sum(), x.mean(), np.median(np.abs(x)), *np.quantile(np.abs(x), (.9, .99))))
