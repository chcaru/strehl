"""python lies.py SUBJECT : does each hand-worked thing lie in the new merge where it lay in the old? Light of the box of the fill and 14 px round it, old against new: best shift, likeness, and what differs as a share of the thing's light. Must fail: the new merge moved by 12 px."""
from asked import *
s = sys.argv[1]; A, B = up(s, 'base'), up(s, 'new'); bad = low = 0
for name, x0, y0, h in works(s):
    if name.startswith('crumb base'): continue
    ys, xs = np.nonzero(h); a, b, c, d = y0 + ys.min() - 14, y0 + ys.max() + 15, x0 + xs.min() - 14, x0 + xs.max() + 15; P = 20; q = lambda m: g(np.log2(np.maximum(np.asarray(m[max(a - P, 0):b + P, max(c - P, 0):d + P]).astype(np.float32).mean(-1) * DN, 0) + 4), 1); u, v = q(A), q(B); r = []
    for w in (v, np.roll(v, 12, 1)):
        t = cv2.matchTemplate(u, w[P:-P, P:-P], cv2.TM_CCOEFF_NORMED); _, m, _, (i, j) = cv2.minMaxLoc(t); r.append((i - P, j - P, m, t[min(P, t.shape[0] - 1), min(P, t.shape[1] - 1)]))
    ok = lambda z: max(abs(z[0]), abs(z[1])) <= 1 and z[3] > .97; bad += not ok(r[0]); low += ok(r[1]); print('%-14s shift %d,%d likeness %.3f %s | 12 px off: %d,%d %.3f %s' % (name, *r[0][:2], r[0][3], 'PASS' if ok(r[0]) else 'FAIL', *r[1][:2], r[1][3], 'passes' if ok(r[1]) else 'fails'))
print(s, 'failed', bad, '; moved ones that pass', low)
