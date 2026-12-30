"""Diagnosis, for no line: how far were the plants from the limit, and is the program sound on a plain field?"""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\wt\qf-k1\experiments\quality-fixes-2026-12-18\qf-k1')
import floor as F, faults as Q, numpy as np
flat = np.full((200, 200, 3), 100, np.float32); may = Q.Allowed((200, 200)); may.see(flat, 2.)
for kind, sg in (('round', 1), ('round', -1), ('ring', 1), ('pink', -1), ('greenish', 1)):
    v = flat.copy(); v[60:140, 60:140] *= np.float32(Q.shape(kind, sg, 1.)); f = Q.faults(v, may)
    print('plain field', kind, sg, Q.near(f, 100, 100, 30), 'steepest over light', round(float((Q.steep(v[..., 1]) / np.maximum(Q.blur(v[..., 1], 6.), 4)).max()), 3))
z = np.load(Q.OUT / 'allowed.npz'); light = np.load(F.FOLDS / 'arm-1.npz')['light'][..., 1]
broad = np.maximum(Q.blur(light, 6.), 4); r = z['top'] / broad
fin = np.load(Q.OUT / 'allowed-finished.npz'); s = Q.finished('second')[..., 1]; b2 = np.maximum(Q.blur(s, 6.), 12); r2 = fin['top'] / b2
for word, a, l, v in (('merge, ten planes', r, broad, light), ('finished, two shots', r2, b2, s)):
    print(word, 'slope the shots allow, over the light, at 10 50 90 in 100, whole part', np.percentile(a, (10, 50, 90)).round(3))
    st = Q.steep(v) / l
    for n, (x, y, k) in Q.ROWS.items():
        c = np.s_[y - 2816 - 30:y - 2816 + 30, x - 3328 - 30:x - 3328 + 30]
        print('   row', n, 'light', round(float(np.median(l[c])), 1), 'allowed', np.percentile(a[c], (10, 50, 90)).round(3), 'the picture\'s own', np.percentile(st[c], (50, 90, 99)).round(3), 'most over the allowed', round(float((st[c] - a[c]).max()), 3))
h = fin['high'] - fin['low']; h1 = z['high'] - z['low']
print('hue the shots leave free, finished', np.percentile(h, (10, 50, 90)).round(3), 'merge', np.percentile(h1, (10, 50, 90)).round(3))
