"""qf-review-specks: what looser limits on the surrounding light take on the planes not used to find them.

    python -I odd.py <patches npz> <other-pass npz (pass 3)> <ratio>"""
import sys
import numpy as np
sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import cap
import classify
import sites
z, o, ratio = np.load(sys.argv[1]), np.load(sys.argv[2]), float(sys.argv[3])
S, W = z['sites'], classify.read(z)
v = classify.verdict(W)
yy, xx = np.mgrid[-10:11, -10:11]
R = np.maximum(abs(yy), abs(xx))
c3 = np.full((len(S), 2), np.nan)
for i, s in enumerate(S):
    m = (yy + xx) % 2 == 0 if cap.colour(s[2], s[3]) == 1 else (yy % 2 == 0) & (xx % 2 == 0)
    w = o['v'][i].astype(np.float32).reshape(8, 21, 21)
    w = w[w[:, 10, 10] > -32768]
    if len(w):
        far = np.median(w[:, m & (R >= 5)], 1)
        k = np.argmax(w[:, m & (R <= 2)].max(1) - far)
        c3[i] = (w[k][m & (R <= 2)].max() - far[k]) / W[i, 0] / ratio, 4 * cap.sigma(far[k]) / W[i, 0] / ratio
p = np.where(np.isnan(c3[:, 0]), 'unread', np.where((c3[:, 0] >= .35) & (c3[:, 0] >= c3[:, 1]), 'real', np.where((c3[:, 0] < .2) | (c3[:, 0] < c3[:, 1]), 'strike', 'open')))
f = lambda a: ' '.join('%s %d' % (k, (a == k).sum()) for k in ('strike', 'real', 'open', 'unread'))
for lim, codes in (('0.2', (12,)), ('0.4', (12, 14)), ('none', (12, 14, 19))):
    q = np.isin(S[:, 4], codes)
    e = sites.events(S[q]).max() + 1
    print('limit %-4s: %3d more sites in %d events; witnesses of pass 1: %s; pass 3: %s' % (lim, q.sum(), e, f(v[q]), f(p[q])))
for i in np.nonzero((v != 'strike') | (p != 'strike'))[0]:
    print('  ', S[i, :5].tolist(), 'rise %.0f on %.0f' % tuple(W[i, :2]), v[i], np.round(W[i, 2:7], 2).tolist(), 'pass 3', p[i], np.round(c3[i], 2).tolist())
