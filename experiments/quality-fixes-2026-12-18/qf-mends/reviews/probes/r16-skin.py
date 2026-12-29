"""r15 again without the glints: r15's distance is ruled by the glints, which the finish draws from other exposures and a plain map cannot. Asked now of the px of a part that moved by over
2 steps and lie off the glints (no colour of the shot over .7 of its white, 2 px wider; both pictures under 215). The map is fitted on such px of the ring too. Controls on the same px."""
from base import *
N, C, FAR, SOFT = pic('newer'), pic('candidate'), pic('far'), pic('soft'); who, mends = parts(); out = []; fine = lambda v: cv2.GaussianBlur(v, (0, 0), .7) - cv2.GaussianBlur(v, (0, 0), 3)
def feats(r): g = cv2.GaussianBlur(r, (0, 0), .4); a = g.reshape(-1, 3) / 100; return np.hstack([a, a ** 2, np.ones((len(a), 1), np.float32)])
WHITE = {}
for name in WINDOWS:
    z = np.load(O / f'crops-{name}.npz'); info = {o['i']: o for o in json.loads((O / f'nearer-{name}.json').read_text())}; x0, y0 = CORNER[name]; H, W_ = np.load(A / f'out/base-{name}.npy', mmap_mode='r').shape[:2]; top = max(float(np.quantile(z[k], .9995)) for k in z.files)
    for i in info:
        r0 = z[str(i)]; j, k = np.nonzero(who == i); s = np.s_[max(j.min() - 18, y0 - Y):min(j.max() + 19, y0 - Y + H), max(k.min() - 18, x0):min(k.max() + 19, x0 + W_)]; r = np.sqrt(np.maximum(r0, 0)); a, b, far = (np.float32(v[s]) / 257 for v in (N, C, FAR)); soft = cv2.GaussianBlur(a, (0, 0), 2)
        lit = cv2.dilate((r0.max(2) > .7 * min(top, 16000)).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0; dark = ~lit & (np.maximum(a, b).max(2) < 215); on = (who[s] == i) & dark & (np.abs(a - b).max(2) > 2); d = cv2.distanceTransform((who[s] != i).astype(np.uint8), cv2.DIST_L2, 5); ring = (d > 2) & (d < 17) & (who[s] < 0) & dark
        if on.sum() < 20 or ring.sum() < 120: out.append({'i': i, 'px': int(on.sum()), 'none': True}); continue
        X = feats(r); t = ring.ravel(); W = np.ones(t.sum(), np.float32); Yv = a.reshape(-1, 3)
        for _ in range(12): U = X[t] * W[:, None]; co = np.linalg.solve(U.T @ X[t] + 1e-2 * np.eye(X.shape[1]), U.T @ Yv[t]); res = np.abs(X[t] @ co - Yv[t]).max(1); W = 1 / np.maximum(res / (np.median(res) + .5), 1) ** 2
        g = np.clip(X @ co, 0, 255).reshape(a.shape); dist = lambda v: float(np.sqrt(((v - g)[on] ** 2).mean())); fd = fine(g)[on].ravel(); lk = lambda v: float(np.corrcoef(fine(v)[on].ravel(), fd)[0, 1]); out.append({'i': i, 'window': name, 'x': mends[i]['x'], 'y': mends[i]['y'], 'px': int(on.sum()), 'fit': round(float(np.median(res)), 1), 'd': [round(dist(v), 2) for v in (a, b, far, soft)], 'like': [round(lk(v), 3) for v in (a, b, far, soft)]})
json.dump(out, open(O / 'skin.json', 'w')); ok = [o for o in out if 'none' not in o]; d = np.array([o['d'] for o in ok]); l = np.array([o['like'] for o in ok]); q = d / d[:, :1]; print(len(ok), 'of', len(out), 'mends have enough px; the fit at the ring, middle', np.median([o['fit'] for o in ok]))
for k, n in ((1, 'candidate'), (2, 'twelve planes off'), (3, 'newer blurred 2 px')): print(f'{n}: nearer {(q[:, k] < 1).sum()}, q middle {np.median(q[:, k]):.2f}, at .9 or less {(q[:, k] <= .9).sum()}; more alike {(l[:, k] > l[:, 0]).sum()}, likeness middle {np.median(l[:, 0]):.2f} > {np.median(l[:, k]):.2f}')
print('NOT nearer, or not more alike:'); [print(o) for o in ok if o['d'][1] >= o['d'][0] or o['like'][1] <= o['like'][0]]; print('no px enough:', [(mends[o['i']]['x'], mends[o['i']]['y'], o['px']) for o in out if 'none' in o])
