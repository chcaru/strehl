"""Line 1 by the reviewer's own measure. No finish of the bench: at each mend the shot itself (root of the light) is drawn to the finished picture's codes by a plain map (three colours
in, three out, a square term), fitted at the px 3 to 16 px round the part, where both pictures are the same; px that fit badly there are weighed down. Then over the part: the distance
from the drawn shot of the newer and of the candidate (steps), q; and of the fine band (.7 less 3 px) the likeness. The shot: sharpest by the reviewer's own rule, which the author's numbers do
not enter: the plane, of all, with the most energy at .7 to 1.4 px over the root of its light inside the part, middle of three planes.
Must fail: the lane's merges twelve planes off, the newer blurred by 2 px, and the discs laid on purpose. python r15-nearer.py <window>"""
from base import *
name = sys.argv[1]; N, C, FAR = pic('newer'), pic('candidate'), pic('far'); who, mends = parts(); w = win(name); x0, y0 = w.where(0, 0); mine = [i for i, m in enumerate(mends) if m['window'] == name]; out = []
box = {}
for i in mine: j, k = np.nonzero(who == i); box[i] = np.s_[max(j.min() - 18, y0 - Y):min(j.max() + 19, y0 - Y + w.shape[0]), max(k.min() - 18, x0):min(k.max() + 19, x0 + w.shape[1])]
E = np.zeros((len(mine), len(w.numbers)), np.float32); keep = {}
def en(p, on): g = np.sqrt(np.maximum(p[..., 1], 0)); f = cv2.GaussianBlur(g, (0, 0), .7) - cv2.GaussianBlur(g, (0, 0), 1.4); return float((f[on] ** 2).sum())
for k in range(len(w.numbers)):
    p = w.planes[k]
    for q, i in enumerate(mine): s = box[i]; c = p[s[0].start - y0 + Y:s[0].stop - y0 + Y, s[1].start - x0:s[1].stop - x0]; E[q, k] = en(np.asarray(c, np.float32), who[s] == i); keep[q, k] = np.array(c, np.float16 if False else np.float32) if abs(k - mends[i]['shot']) <= 8 else None
def feats(r): g = cv2.GaussianBlur(r, (0, 0), .4); a = g.reshape(-1, 3) / 100; return np.hstack([a, a ** 2, np.ones((len(a), 1), np.float32)])
fine = lambda v: cv2.GaussianBlur(v, (0, 0), .7) - cv2.GaussianBlur(v, (0, 0), 3)
for q, i in enumerate(mine):
    s = box[i]; on = who[s] == i; e = np.array([np.median(E[q, max(k - 1, 0):k + 2]) for k in range(E.shape[1])]); near = [k for k in range(E.shape[1]) if keep[q, k] is not None]; best_all = int(e.argmax()); k = max(near, key=lambda k: e[k]); r = np.sqrt(np.maximum(keep[q, k], 0)); a, b, far = (np.float32(v[s]) / 257 for v in (N, C, FAR)); d = cv2.distanceTransform((~on).astype(np.uint8), cv2.DIST_L2, 5); ring = (d > 3) & (d < 16) & (who[s] < 0); X = feats(r); t = ring.ravel(); W = np.ones(t.sum(), np.float32); Yv = a.reshape(-1, 3)
    for _ in range(12): U = X[t] * W[:, None]; co = np.linalg.solve(U.T @ X[t] + 1e-3 * np.eye(X.shape[1]), U.T @ Yv[t]); res = np.abs(X[t] @ co - Yv[t]).max(1); W = 1 / np.maximum(res / (np.median(res) + .5), 1) ** 2
    drawn = np.clip(X @ co, 0, 255).reshape(a.shape); dist = lambda v: float(np.sqrt(((v - drawn)[on] ** 2).mean())); soft = cv2.GaussianBlur(a, (0, 0), 2); fd = fine(drawn)[on].ravel(); lk = lambda v: float(np.corrcoef(fine(v)[on].ravel(), fd)[0, 1]); m = mends[i]
    out.append({'i': i, 'x': m['x'], 'y': m['y'], 'plane': k, 'sharpest of all': best_all, 'his': m['shot'], 'fit': round(float(np.median(res)), 1), 'd': [round(dist(v), 2) for v in (a, b, far, soft)], 'like': [round(lk(v), 3) for v in (a, b, far, soft)]})
json.dump(out, open(O / f'nearer-{name}.json', 'w')); np.savez(O / f'crops-{name}.npz', **{f'{i}': keep[q, o['plane']] for q, (i, o) in enumerate(zip(mine, out))}); d = np.array([o['d'] for o in out]); l = np.array([o['like'] for o in out]); print(name, len(out), 'mends; nearer', int((d[:, 1] < d[:, 0]).sum()), 'q middle', round(float(np.median(d[:, 1] / d[:, 0])), 2), 'at .9 or less', int((d[:, 1] <= .9 * d[:, 0]).sum()), '; more alike in the fine band', int((l[:, 1] > l[:, 0]).sum()), np.median(l, 0).round(2), '; twelve off nearer', int((d[:, 2] < d[:, 0]).sum()), 'more alike', int((l[:, 2] > l[:, 0]).sum()), '; blurred nearer', int((d[:, 3] < d[:, 0]).sum()), 'more alike', int((l[:, 3] > l[:, 0]).sum()))
for o in out:
    if o['d'][1] >= o['d'][0] or o['like'][1] <= o['like'][0]: print(o)
