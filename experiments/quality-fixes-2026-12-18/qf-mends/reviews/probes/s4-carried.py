"""The five carried parts, by a measure that shares nothing with the lane's finish: the sharpest shot near (energy at .7 to 1.4 px over the ADDED px, planes within 8 of the mend's, middle of three), drawn to
the finished codes by r15's plain map, fitted on px near that no part of the round touches. Distance over the added px that moved, off the glints: newer, first, second, and the newer blurred by 2 px, which
must not come out nearer by much. Then the step across the new outline (r18's), and the sheet at 5 times: newer, first, second, shot through the finish, second with the added px' border."""
from base import *
who, mends, new, ch = parts_two(True); N, B, C, S = (pic(q) for q in ('newer', 'first', 'candidate', 'shots-whole')); print('window mend place | added px | plane | newer first second soft | fine likeness'); tiles = []
def feats(r): g = cv2.GaussianBlur(r, (0, 0), .4); a = g.reshape(-1, 3) / 100; return np.hstack([a, a ** 2, np.ones((len(a), 1), np.float32)])
fine = lambda v: cv2.GaussianBlur(v, (0, 0), .7) - cv2.GaussianBlur(v, (0, 0), 3); n_, lab, st, _ = cv2.connectedComponentsWithStats(cv2.dilate(new, np.ones((9, 9), np.uint8)))
for n in ch.CUT:
    if not ch.CUT[n]: continue
    w = win(n); x0, y0 = w.where(0, 0); job = []
    for (cx, cy), at in ch.CUT[n].items():
        p = np.int32(ch.CARRY[cx, cy]) + [cx, cy]; a, b = p.min(0) - 26, p.max(0) + 27; s = np.s_[a[1] - Y:b[1] - Y, a[0]:b[0]]; on = (new[s] > 0); k0 = next(m['shot'] for m in mends if (m['x'], m['y']) == at and m['window'] == n); job.append([(cx, cy), at, a, b, s, on, k0, {}])
    for k in range(len(w.numbers)):
        if any(abs(k - j[6]) <= 9 for j in job):
            p = w.planes[k]
            for j in job:
                if abs(k - j[6]) <= 9: a, b = j[2], j[3]; j[7][k] = np.array(p[a[1] - y0:b[1] - y0, a[0] - x0:b[0] - x0], np.float32)
    top = 16000
    for c, at, a_, b_, s, on, k0, pl in job:
        e = {}
        for k, v in pl.items(): g = np.sqrt(np.maximum(v[..., 1], 0)); f = cv2.GaussianBlur(g, (0, 0), .7) - cv2.GaussianBlur(g, (0, 0), 1.4); e[k] = float((f[on] ** 2).sum())
        k = max([k for k in pl if k - 1 in pl and k + 1 in pl], key=lambda k: np.median([e[k - 1], e[k], e[k + 1]])); r0 = pl[k]; r = np.sqrt(np.maximum(r0, 0)); v = [np.float32(q[s]) / 257 for q in (N, B, C)]; v.append(cv2.GaussianBlur(v[0], (0, 0), 2)); dark = (cv2.dilate((r0.max(2) > .7 * top).astype(np.uint8), np.ones((5, 5), np.uint8)) == 0) & (np.maximum(v[0], v[2]).max(2) < 215); far = cv2.distanceTransform((who[s] < 0).astype(np.uint8), cv2.DIST_L2, 5); far_new = cv2.distanceTransform((~on).astype(np.uint8), cv2.DIST_L2, 5); ring = (who[s] < 0) & (far > 2) & (far_new < 25) & dark; me = on & dark & (np.abs(v[0] - v[2]).max(2) > 2); X = feats(r); t = ring.ravel(); W = np.ones(t.sum(), np.float32); Yv = v[0].reshape(-1, 3)
        for _ in range(12): U = X[t] * W[:, None]; co = np.linalg.solve(U.T @ X[t] + 1e-2 * np.eye(X.shape[1]), U.T @ Yv[t]); res = np.abs(X[t] @ co - Yv[t]).max(1); W = 1 / np.maximum(res / (np.median(res) + .5), 1) ** 2
        g = np.clip(X @ co, 0, 255).reshape(v[0].shape); fd = fine(g)[me].ravel(); print(n, at, c, '|', int(on.sum()), 'moved off glints', int(me.sum()), '| plane', k, 'his', k0, 'fit', round(float(np.median(res)), 1), '|', [round(float(np.sqrt(((q - g)[me] ** 2).mean())), 1) for q in v], '|', [round(float(np.corrcoef(fine(q)[me].ravel(), fd)[0, 1]), 2) for q in v], '| through the finish', [round(float(np.sqrt(((q - np.float32(S[s]) / 257)[on] ** 2).mean())), 1) for q in v[:3]])
        o8 = on.astype(np.uint8); rim = ((cv2.dilate(o8, np.ones((3, 3), np.uint8)) - cv2.erode(o8, np.ones((3, 3), np.uint8))) > 0) & (far > 0); rim = ((cv2.dilate(o8, np.ones((3, 3), np.uint8)) - cv2.erode(o8, np.ones((3, 3), np.uint8))) > 0) & (cv2.dilate(((who[s] < 0)).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0)
        sl = lambda q: (lambda z: np.sqrt(cv2.Sobel(z, cv2.CV_32F, 1, 0, ksize=3) ** 2 + cv2.Sobel(z, cv2.CV_32F, 0, 1, ksize=3) ** 2).max(2) / 8)(cv2.GaussianBlur(q, (0, 0), .6)); G = sl(v[2]) - sl(v[0]); m, l, q, mid = cv2.connectedComponentsWithStats((rim & (G > 4)).astype(np.uint8), connectivity=8); print('   new steps over 4 a px on the outline (px, mean, place, the shot there has):', sorted([(int(q[i, 4]), round(float(G[l == i].mean()), 1), (int(mid[i][0] + a_[0]), int(mid[i][1] + a_[1])), round(float((sl(np.float32(S[s]) / 257) - sl(v[0]))[l == i].mean()), 1)) for i in range(1, m) if q[i, 4] >= 3], reverse=True)[:5])
        ed = cv2.morphologyEx(o8.repeat(5, 0).repeat(5, 1), cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)) > 0; six = [np.uint8(np.asarray(q[s]) // 257).repeat(5, 0).repeat(5, 1) for q in (N, B, C, S)]; six.append(six[2].copy()); six[4][ed] = 255; im = np.hstack([np.pad(q, ((16, 2), (1, 1), (0, 0))) for q in six]); cv2.putText(im, f'{c} newer | first | second | shot | second, outline', (3, 12), 0, .42, (255,) * 3, 1); tiles.append(im)
for i, im in enumerate(tiles): cv2.imwrite(str(O / f's4-{i}.png'), im[..., ::-1]); print(im.shape)
