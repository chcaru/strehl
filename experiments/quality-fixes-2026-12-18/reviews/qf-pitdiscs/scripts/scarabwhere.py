import numpy as np, replay as r, blocks as b, evaluate as e, crops
from scipy import ndimage as nd
import cv2
base, c = (np.load(r.G / f'out/{n}.npy') for n in ('my-rule', 'v-c2')); z = e.get(); q = np.load(r.G / 'out/blocks.npz'); fo = lambda v: (b.Gs(v[..., 1].astype(np.float32), 1.5) > np.maximum(1.2 * z['top'], z['top'] + 3)) & z['skin']
f0, f1 = fo(base), fo(c); new = f1 & ~f0; gone = f0 & ~f1; print('foreign px: today %d, cure %d; new %d, gone %d' % (f0.sum(), f1.sum(), new.sum(), gone.sum()))
lab, n = nd.label(cv2.dilate(new.astype(np.uint8), np.ones((9, 9)))); a = nd.sum(new, lab, range(1, n + 1)); o = np.argsort(-a)[:12]; com = nd.center_of_mass(new, lab, o + 1); w = crops.win(); x0, y0 = w.where(0, 0); P = []
wn = np.load(r.G / 'engine-rule.npz')['winner'][4]
for k, (i, j) in zip(o, com):
    i, j = int(i), int(j); bi, bj = min(i // 24, q['s1'].shape[0] - 1), min(j // 24, q['s1'].shape[1] - 1); p2 = int(q['s2'][bi, bj]); p1 = int(wn[i, j]); print((x0 + j, y0 + i), int(a[k]), 'px; 32 px names', p1, 'contrast names', p2, 'pair of the count', int(z['pair'][min(i // 48, z['pair'].shape[0] - 1), min(j // 48, z['pair'].shape[1] - 1)]), 'light: today %.0f cure %.0f top %.0f' % (base[i, j, 1], c[i, j, 1], z['top'][i, j])); P.append((x0 + j, y0 + i, [p1, p2]))
f = [p for p in P if min(p[0] - x0, p[1] - y0, x0 + base.shape[1] - p[0], y0 + base.shape[0] - p[1]) > 50][:4]; crops.sheet(f, r.G / 'foreign.png', arms=('my-rule', 'v-c2'))
s0, a0 = b.judge(base); s1, a1 = b.judge(c); ok = b.usable(q) & (np.abs(q['s1'] - q['s2']) <= 5); bad = ok & (s0 >= .5) & (a0 >= .5) & ((s1 < .5) | (a1 < .5)); print('blocks that fall', bad.sum(), [(x0 + int(j) * 24 + 12, y0 + int(i) * 24 + 12, int(q['s1'][i, j]), int(q['s2'][i, j]), round(float(s1[i, j]), 2), round(float(a1[i, j]), 2)) for i, j in np.argwhere(bad)][:16])
