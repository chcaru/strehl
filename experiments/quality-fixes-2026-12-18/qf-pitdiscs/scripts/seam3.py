"""After the fact, no pass line: which arcs carry the seam at the first pit?"""
import numpy as np, replay as r, measure as M
from scipy import ndimage as nd
b = np.load(r.G / 'out/my-rule.npy', mmap_mode='r')[..., 1]; v = np.load(r.G / 'out/c2.npy', mmap_mode='r')[..., 1]; s = M.at(M.BOX['P1'], 60); m = np.load(r.G / 'out/c2-mask.npy')[s] > .5; z = r.window().planes[84][..., 1][s]
i, o = nd.distance_transform_edt(m), nd.distance_transform_edt(~m); A, B = (i > 0) & (i <= 3), (o > 0) & (o <= 3); ii, jj = np.indices(m.shape); t = (ii // 16) * 100 + jj // 16; R = []
for q in np.unique(t):
    a, e = A & (t == q), B & (t == q)
    if a.sum() >= 12 and e.sum() >= 12: f = lambda u: u[a].mean() - u[e].mean(); R.append((f(v[s]) - f(z), f(b[s]) - f(z), max(v[s][a | e].max(), z[a | e].max())))
R = np.array(R); dim = R[:, 2] < 3000
for n, k in (('all', dim | True), ('no px over 3000 DN', dim), ('with glint', ~dim)): print('%-20s %d arcs: beyond the sharp plane, cure 2 mean %.1f worst %.1f | baseline mean %.1f worst %.1f' % (n, k.sum(), R[k, 0].mean(), np.abs(R[k, 0]).max(), R[k, 1].mean(), np.abs(R[k, 1]).max()))
