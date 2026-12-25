"""B2 (b): what the ENGINE made of the planted window, floor by floor, against the same floors unplanted."""
import json, numpy as np, replay as r, blocks as b
H = r.HOME / 'run'; P = json.load(open(H / 'plant.json')); w0 = r.bench.Window(r.HOME / 'store/beetle').wide; w1 = r.bench.Window(r.HOME / 'store/planted').wide; A = np.load(H / 'beetle/engine-rule.npz'); B = np.load(H / 'planted/engine-rule.npz'); a, c = A['light'][..., 1], B['light'][..., 1]; un = np.load(H / 'planted/engine-rule-unclamped.npz')['light'][..., 1]; WN = B['winner']; lo = None
for k in range(131): v = w1.planes[k][..., 1]; lo = v.copy() if lo is None else np.minimum(lo, v)
def tm(v, q, m): f, g = b.fine(np.ascontiguousarray(v))[m], b.fine(np.ascontiguousarray(q))[m]; return f.std() / g.std(), np.corrcoef(f, g)[0, 1]
for x in P:
    if x['kind'] == 'hair': continue
    i, j = x['floor']; h = 14; s = np.s_[i - 40:i + 40, j - 40:j + 40]; yy, xx = np.ogrid[-40:40, -40:40]; m = np.hypot(yy, xx) < h; p = w0.planes[x['plane']][..., 1][s]; most = max(w1.planes[k][..., 1][i - 4:i + 4, j - 4:j + 4].mean() for k in range(0, 131, 3))
    print('%s at plane %3d, light %3.0f, brightest planted light there %5.0f | before: strength %.2f alike %.2f | after: %.2f %.2f %s light %.0f, clamped %.2f, sum before the clamp %.0f | share of the floor whose winner at 2, 4, 8, 16, 32 px is over 8 planes off: %s' % (x['kind'], x['plane'], p[m].mean(), most, *tm(a[s], p, m), *tm(c[s], p, m), 'DISC' if min(tm(c[s], p, m)) < .5 else 'holds', c[s][m].mean(), (np.abs(c[s] - lo[s]) < 1e-3)[m].mean(), un[s][m].mean(), np.round([(np.abs(WN[k][s][m] - x['plane']) > 8).mean() for k in range(5)], 2)))
