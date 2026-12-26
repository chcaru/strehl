"""Lines A and B in full px: python lineab.py <window> <name>=<file> ...   Area of a glint over its own plane's (width.py's count), and its top (greatest 3 x 3 mean within 5 px) over today's."""
import sys, json, numpy as np, cv2
from common import OUT, window
def tops(v, P): m = cv2.blur(np.ascontiguousarray(v[..., 1]).astype(np.float32), (3, 3)); return np.array([m[p['i'] - 5:p['i'] + 6, p['j'] - 5:p['j'] + 6].max() for p in P])
def area(v, i, j, third=None): c = np.asarray(v[i - 16:i + 16, j - 16:j + 16, 1]); return int((c > (np.percentile(c, 99) if third is None else third) / 3).sum())
def told(W, files):
    P = json.load(open(OUT / f'ref/{W}-glints.json')); w = window(W); X, Y = w.where(0, 0); S = np.array([p['area'] for p in P]); T0 = None; t13 = json.load(open(OUT / 'ref/thirteen.json')) if W == 'scarab' else []; third = {}
    if t13:
        f = OUT / 'ref/thirds.json'
        if not f.exists(): json.dump([float(np.percentile(np.asarray(w.planes[o['plane']][..., 1])[o['y'] - Y - 16:o['y'] - Y + 16, o['x'] - X - 16:o['x'] - X + 16], 99)) for o in t13], open(f, 'w'))
        third = json.load(open(f))
    for n, f in {'today': OUT / W / 'today.npy', **files}.items():
        v = np.load(f); t = tops(v, P); T0 = t if T0 is None else T0; q = t / T0; a = np.array([area(v, p['i'], p['j']) for p in P]) / S; low = np.flatnonzero(q < .9)
        print('%-9s %-14s all %d glints: area over own %.2f %.2f %.2f, over 1.5: %.2f | top over today: least %.2f, middle %.2f, under 0.9: %d %s | top over own plane, middle %.2f' % (W, n, len(P), *np.quantile(a, (.1, .5, .9)), (a > 1.5).mean(), q.min(), np.median(q), len(low), [(P[k]['x'], P[k]['y'], round(float(q[k]), 2)) for k in low[:6]], np.median(t / np.array([p['top'] for p in P]))))
        if t13: r = [area(v, o['y'] - Y, o['x'] - X) / o['sharp'] for o in t13]; r2 = [area(v, o['y'] - Y, o['x'] - X, h) / o['sharp'] for o, h in zip(t13, third)]; print('    A thirteen: %s greatest %.2f %s | at a third of the own plane\'s top: %s' % (np.round(r, 2), max(r), 'PASS' if max(r) <= 1.5 else 'FAIL', np.round(r2, 2)), flush=True)
if __name__ == '__main__': told(sys.argv[1], dict(a.split('=') for a in sys.argv[2:]))
