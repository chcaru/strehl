"""Line 1. python asked.py beetle|scarab : for every hand fill, stroke and cut: is its thing there in the new merge, and does the fill still cover it? Prints a table; must fail COVERED: each fill 12 px to the right."""
from common import *
os.environ['CURE'] = 'new'
g = lambda x, s: cv2.GaussianBlur(x, (0, 0), s); disc = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2)
def works(s):
    """[(name, x0, y0, mask)] , px of the upright master"""
    o = []
    if s == 'beetle':
        sys.path.insert(0, str(Z / 'code/beetle')); import hand as q; from clean_lib import shape
        for k in ('S', 'C', 'DEEP_S', 'DEEP_C', 'G'):
            for i, a in enumerate(getattr(q, k)): o.append(('%s %d' % (k, i), *shape('c' if k.endswith('C') else 's', a)))
        for k in ('GP', 'DEEP_GP'):
            for i, a in enumerate(getattr(q, k)): a = np.array(a, np.int32); p = np.maximum(a.min(0) - 34, 0); h = np.zeros((a.max(0) + 34 - p)[::-1], np.uint8); cv2.fillPoly(h, [a - p.astype(np.int32)], 1); o.append(('%s %d' % (k, i), int(p[0]), int(p[1]), h))
    else:
        for c in ('base', 'new'):
            d = np.load(Z / ('data/scarab-%s/drawn.npy' % c)); n, lab, st, _ = cv2.connectedComponentsWithStats(d)
            for i in range(1, n): x, y, w, h, _ = st[i]; o.append(('crumb %s %d' % (c, i), x - 34, y - 34, (lab[y - 34:y + h + 34, x - 34:x + w + 34] == i).astype(np.uint8)))
    return o
def measure(m, x0, y0, h):
    P = 60; X, Y = max(x0 - P, 0), max(y0 - P, 0); v = np.asarray(m[Y:y0 + h.shape[0] + P, X:x0 + h.shape[1] + P]).astype(np.float32) * DN; L = g(np.maximum(.5 * (v @ np.array([.2126, .7152, .0722], np.float32)) + .5 * v.max(-1), 0), 1)
    f = np.zeros(L.shape, np.uint8); f[y0 - Y:y0 - Y + h.shape[0], x0 - X:x0 - X + h.shape[1]] = h; r = np.median(L[(cv2.dilate(f, disc(30)) > 0) & (cv2.dilate(f, disc(14)) == 0)])
    def one(f):
        n, lab = cv2.connectedComponents((((L - r) > 4) & ((L - r) > r / 3) & (cv2.dilate(f, disc(12)) > 0)).astype(np.uint8)); k = np.unique(lab[f > 0]); return np.isin(lab, k[k > 0])
    t = one(f); w = np.where(t, L - r, 0); s = np.roll(f, 12, 1); t0 = np.where(t, 1., 0); return float(w.sum()), float((w * f).sum() / max(w.sum(), 1e-6)), float((w * s).sum() / max(w.sum(), 1e-6)), float(r), int(t.sum())
if __name__ == '__main__':
    s = sys.argv[1]; A, B = up(s, 'base'), up(s, 'new'); R = []
    print('%-14s %11s %9s %9s %7s %7s %7s  %s' % ('work', 'place', 'light old', 'new', 'ratio', 'cov old', 'new', 'verdict; the fill 12 px off'))
    for name, x0, y0, h in works(s):
        ys, xs = np.nonzero(h); c = (int(x0 + xs.mean()), int(y0 + ys.mean())); a, b = measure(A, x0, y0, h), measure(B, x0, y0, h); there = b[0] >= .5 * a[0]; cov = b[1] >= a[1] - .05
        print('%-14s %5d,%5d %9.0f %9.0f %7.2f %7.2f %7.2f  %s %s; %.2f %s' % (name, *c, a[0], b[0], b[0] / max(a[0], 1e-6), a[1], b[1], 'there' if there else 'GONE', 'covered' if cov else 'NOT COVERED', b[2], 'passes, should fail' if b[2] >= a[1] - .05 else 'fails')); R.append((name, *c, *a, *b))
    (Z / ('asked-%s.json' % s)).write_text(json.dumps(R))
