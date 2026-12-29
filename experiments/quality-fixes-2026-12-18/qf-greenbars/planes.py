"""planes.py WINDOW GREEN.json : is the px of each bar greener against blue than both beside it by a tenth, and greener than blue, in the single planes? And 4 to 6 px beside the bar?
M leads the window's camera colour into the master's; it was fitted on 2026-12-28 between the kept merge of the window and the master."""
import json, pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / 'scripts')); from bench import window
M = np.float32([[2.87, -.34, -.17], [-.26, 1.89, -.24], [-.8, -1.28, 3.86]]); R = 8
w = window(sys.argv[1]); w = getattr(w, 'wide', w); x0, y0 = w.where(0, 0); h, wd = w.shape
b = [k for k in json.load(open(sys.argv[2])) if 12 < k['x'] - x0 < wd - 12 and 12 < k['y'] - y0 < h - 12]; S = np.empty((len(w.numbers), len(b), 17, 17, 3), np.float32)
for n in range(len(S)):
    p = w.planes[n]
    for i, k in enumerate(b): S[n, i] = p[k['y'] - y0 - R:k['y'] - y0 + R + 1, k['x'] - x0 - R:k['x'] - x0 + R + 1]
    del p
g = S[:, :, R - 2:R + 3, R - 2:R + 3, 1]; top = ((np.diff(g, axis=2) ** 2).sum((2, 3)) + (np.diff(g, axis=3) ** 2).sum((2, 3))).argmax(0)
def has(c, up, s, a):
    v = [np.maximum(c[(R + a, R + t + s) if up else (R + t + s, R + a)], 1) for t in (-1, 0, 1)]; r = [u[1] / max(u[2], 20) for u in v]
    return r[1] / max(r[0], r[2], .02) > 1.1 and r[1] > 1 and max(v[1]) > 150
def ask(s, a): return [sum(any(has(S[n, i] @ M, k['way'] == 'upright', s, a) for n in range(max(t - e, 0), min(t + e + 1, len(S)))) for i, (k, t) in enumerate(zip(b, top))) for e in (0, 2)]
c = np.array([ask(s, a) for s in (-6, -5, -4, 4, 5, 6) for a in (-4, 0, 4)])
print('bars in the window', len(b), '; at the bar: sharpest plane, any of five', ask(0, 0), '; beside it, mean', c.mean(0).round(1).tolist(), 'most', c.max(0).tolist())
