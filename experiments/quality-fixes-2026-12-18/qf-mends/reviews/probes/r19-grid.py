"""The two px grid, newer against candidate, by the first reader's rule (the reviewer's own writing of it: 9 px boxes, purity .75, over 2 % of the light; and in each colour) and by
the call. First without the look's cut at bright px: the rule as in the review of `qf-stripes`. Then the cells that are new in the candidate, each with both pictures' strength."""
from base import *
from bench import stripes; T = sys.modules['bench.stripes']; k3 = np.float32([-1, 2, -1]) / 4
def rule(name, each):
    a = pic(name); q = np.asarray(a[::23, ::23], np.float32); sc = float(np.percentile(((q / 65535) ** 1.1).mean(-1), 95)); got = {}; H = len(a)
    for y in range(0, H, 512):
        lo, hi = max(y - 8, 0), min(y + 520, H); v = (np.asarray(a[lo:hi], np.float32) / 65535) ** 1.1; L0 = cv2.blur(v.mean(-1), (9, 9))
        for c in [v.mean(-1)] + ([v[..., i] for i in range(3)] if each else []):
            for ax in (1, 0):
                h = cv2.filter2D(c, -1, k3[None] if ax else k3[:, None], borderType=cv2.BORDER_REFLECT_101); s = np.float32(1 - 2 * (np.arange(c.shape[ax]) % 2)); s = s[None] if ax else s[:, None]; A_ = np.abs(cv2.blur(h * s, (9, 9))); Q = np.sqrt(np.maximum(cv2.blur(h * h, (9, 9)), 1e-12)); L = cv2.blur(c, (9, 9))
                i, j = np.nonzero(((A_ > .02 * np.maximum(L, 1e-4)) & (A_ > .75 * Q) & (L0 > .12 * sc))[4::8, 4::8])
                for m, n in zip(i, j): p = (int(n * 8 + 4), int(m * 8 + 4 + lo + Y)); got[p] = max(got.get(p, 0), float(A_[m * 8 + 4, n * 8 + 4] / max(L[m * 8 + 4, n * 8 + 4], 1e-4)) * 100)
    return got
D = np.load(O / 'moved.npy', mmap_mode='r'); near = lambda p, b: any((p[0] + i, p[1] + j) in b for i in (-8, 0, 8) for j in (-8, 0, 8))
for each in (False, True):
    a, b = rule('newer', each), rule('candidate', each); print('each colour' if each else 'mean', 'newer', len(a), 'candidate', len(b), '; gone', len([p for p in a if not near(p, b)]), 'new', [(p, round(v, 1), float(np.asarray(D[p[1] - Y - 4:p[1] - Y + 5, p[0] - 4:p[0] + 5]).max().round(1))) for p, v in b.items() if not near(p, a)])
a = {(c['x'], c['y'] + Y): c for c in stripes(np.asarray(pic('newer'))).cells}; b = {(c['x'], c['y'] + Y): c for c in stripes(np.asarray(pic('candidate'))).cells}; print('call: newer', len(a), 'candidate', len(b), 'new', [p for p in b if not near(p, a)])
