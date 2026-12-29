"""cut.py WINDOW GREEN.json OUT.npz : 33 px of every plane round each bar, and round like violet lights without a bar (seed 7, two a bar). Upright, DN of the window."""
import json, pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / 'scripts')); from bench import window
M = np.float32([[2.87, -.34, -.17], [-.26, 1.89, -.24], [-.8, -1.28, 3.86]])
R = 16; w = window(sys.argv[1]); w = getattr(w, 'wide', w); x0, y0 = w.where(0, 0); h, wd = w.shape
allbars = json.load(open(sys.argv[2])); b = [k for k in allbars if 12 < k['x'] - x0 < wd - 12 and 12 < k['y'] - y0 < h - 12]
W = np.asarray(w.whole, np.float32) @ M; v = np.maximum(W, 1); q = v[..., 1] / np.maximum(v[..., 2], 20); near = np.zeros((h, wd), bool)
s = np.zeros((h, wd), np.float32); s[1:-1, 1:-1] = np.maximum(q[1:-1, 1:-1] / np.maximum(np.maximum(q[1:-1, :-2], q[1:-1, 2:]), .02), q[1:-1, 1:-1] / np.maximum(np.maximum(q[:-2, 1:-1], q[2:, 1:-1]), .02))
bad = (s > 1.1) & (q > 1); grow = lambda m, r: np.array([m[max(i - r, 0):i + r + 1].any(0) for i in range(len(m))])
near = grow(grow(bad, 3).T, 3).T
for k in b: near[max(k['y'] - y0 - 20, 0):k['y'] - y0 + 21, max(k['x'] - x0 - 20, 0):k['x'] - x0 + 21] = True
B = v[..., 2]; top = np.zeros_like(near); top[1:-1, 1:-1] = np.all([B[1:-1, 1:-1] >= B[1 + a:h - 1 + a, 1 + c:wd - 1 + c] for a in (-1, 0, 1) for c in (-1, 0, 1)], 0)
ok = top & ~near & (q < 1); ok[:20] = ok[-20:] = ok[:, :20] = ok[:, -20:] = False; I, J = np.nonzero(ok); rng = np.random.default_rng(7); used = set(); like = []
for k in b:
    i, j = k['y'] - y0, k['x'] - x0; f = max(B[i, j - 1], B[i, j + 1]) if k['way'] == 'upright' else max(B[i - 1, j], B[i + 1, j]); c = [n for n in np.nonzero((B[I, J] > .75 * f) & (B[I, J] < 1.25 * f))[0] if n not in used]
    for n in rng.permutation(c)[:2]: used.add(int(n)); like.append(dict(x=int(J[n] + x0), y=int(I[n] + y0), way=k['way'], of=[k['x'], k['y']]))
P = b + like; print('bars', len(b), 'like lights', len(like), 'of', len(I)); S = np.zeros((len(w.numbers), len(P), 33, 33, 3), np.float32)
at = [(k['y'] - y0, k['x'] - x0) for k in P]; pad = lambda a, i, j: a[np.clip(np.arange(i - R, i + R + 1), 0, h - 1)][:, np.clip(np.arange(j - R, j + R + 1), 0, wd - 1)]
for n in range(len(S)):
    p = np.asarray(w.planes[n], np.float32)
    for m, (i, j) in enumerate(at): S[n, m] = pad(p, i, j)
    del p
np.savez(sys.argv[3], S=S, W=np.stack([pad(np.asarray(w.whole, np.float32), i, j) for i, j in at]), numbers=np.array(w.numbers)); json.dump(dict(bars=len(b), places=P), open(sys.argv[3].replace('.npz', '.json'), 'w'))
