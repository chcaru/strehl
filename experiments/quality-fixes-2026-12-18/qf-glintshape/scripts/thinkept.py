"""Line C3: what a picture keeps of the review's REAL thin lines beside glints (its thin.py finds them, its thin2.py measures them; both are read from the review of round 4). python thinkept.py <window> <name> ...  (v-<name>.npy)"""
import sys, json, numpy as np, cv2
from common import OUT, REF, window
sys.path.insert(0, str(OUT / 'r4')); import thin_k as t
W, names = sys.argv[1], sys.argv[2:]; T = json.load(open(OUT / f'r4/out/{W}-thin.json')); w = window(W); X, Y = w.where(0, 0); P = {'today': np.load(REF / f'{W}-today.npy', mmap_mode='r'), 'round 4': np.load(REF / f'{W}-q3-r4.npy', mmap_mode='r')} | {n: np.load(OUT / W / f'v-{n}.npy', mmap_mode='r') for n in names}
def con(v, o):
    a = np.array(o['px']); y0, x0 = np.maximum(a.min(0) - 12, 0); y1, x1 = a.max(0) + 13; c = np.ascontiguousarray(v[y0:y1, x0:x1, 1]).astype(np.float32); a = a - [y0, x0]; r = o['sign'] * np.stack([cv2.filter2D(c, -1, k) for k in t.K]); k = np.array(o['way']); g = lambda dy, dx: np.median(r[k, np.clip(a[:, 0] + dy, 0, c.shape[0] - 1), np.clip(a[:, 1] + dx, 0, c.shape[1] - 1)]); return max(g(dy, dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1))
S = np.array([con(w.planes[o['plane']], o) for o in T]); K = {n: np.array([con(v, o) for o in T]) / S for n, v in P.items()}; held = K['today'] >= .5; print(W, len(T), 'thin lines, held by today', held.sum())
for n, v in K.items(): r = v[held] / K['today'][held]; print('  %-10s of the sharp plane 5 25 50 75 95 %%: %s | of today: %s | under .9 %.1f %%, under .7 %.1f %% (%d), under half %d | lost today, held now %d of %d' % (n, np.round(np.quantile(v, (.05, .25, .5, .75, .95)), 2), np.round(np.quantile(r, (.05, .25, .5)), 2), 100 * (r < .9).mean(), 100 * (r < .7).mean(), (r < .7).sum(), (r < .5).sum(), (v[~held] >= .5).sum(), (~held).sum()), flush=True)
for n in names:
    r = np.where(held, K[n] / np.maximum(K['today'], .01), 9)
    for i in np.argsort(r)[:8]: a = np.median(np.array(T[i]['px']), 0).astype(int); print('    %s worst: %d,%d plane %d %s %d px, %.0f DN | today %.2f, round 4 %.2f, %s %.2f' % (n, X + a[1], Y + a[0], T[i]['plane'], 'bright' if T[i]['sign'] > 0 else 'dark', len(T[i]['px']), S[i], K['today'][i], K['round 4'][i], n, K[n][i]))
