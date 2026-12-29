"""The closest call by the light itself, beside two of the specks that were held for the same reason. Height of the green (and blue) over its ring in the root of the camera's light: each single plane near, the
best mean of three, the merge under the newer final, the mend, all relative to the ground so that a smear cannot lift them (height over the ring's own level too). Then where the merge's top stands, px by px."""
from base import *
yy, xx = np.mgrid[-6:7, -6:7]; rr = np.hypot(yy, xx); K = ((rr < 1.3) / (rr < 1.3).sum() - ((rr > 2.8) & (rr < 5.6)) / ((rr > 2.8) & (rr < 5.6)).sum()).astype(np.float32); Q = {'one': [(4261, 4881)], 'three': [(3184, 1486), (3166, 1486), (3642, 2225)]}
if len(sys.argv) > 1: Q = {sys.argv[1]: Q[sys.argv[1]]}
who, mends = parts_two(); h = 12
for n, some in Q.items():
    w = win(n); x0, y0 = w.where(0, 0); q = np.load(A / f'out/mends-{n}-chosen.npz'); light = q['light']; b = np.load(A / f'out/base-{n}.npy', mmap_mode='r'); cut = {}; ks = {}
    for x, y in some: c = who[y - Y - 16:y - Y + 17, x - 16:x + 17]; ks[x, y] = mends[int(np.bincount(c[c >= 0]).argmax())]['shot']
    for k in range(len(w.numbers)):
        want = [p for p in some if abs(k - ks[p]) <= 9]
        if want:
            p = w.planes[k]
            for x, y in want: cut[x, y, k] = np.array(p[y - y0 - h:y - y0 + h + 1, x - x0 - h:x - x0 + h + 1], np.float32)
    for x, y in some:
        f = lambda a: cv2.filter2D(np.sqrt(np.maximum(np.array(a, np.float32), 0)), cv2.CV_32F, K); k0 = ks[x, y]; s = np.s_[y - y0 - h:y - y0 + h + 1, x - x0 - h:x - x0 + h + 1]; P = np.array([cut[x, y, k] for k in range(k0 - 9, k0 + 10)]); m3 = f(P[7:12].mean(0))[..., 1]; j, i = np.unravel_index(m3[h - 1:h + 2, h - 1:h + 2].argmax(), (3, 3)); j, i = j + h - 1, i + h - 1
        one = [float(f(p)[j, i, 1]) for p in P]; tri = [float(f(P[k - 1:k + 2].mean(0))[j, i, 1]) for k in range(1, 18)]; g = [f(v)[j, i] for v in (b[s], light[s])]; lvl = [float(np.sqrt(np.maximum(np.array(v, np.float32), 0))[..., 1][(np.hypot(*np.mgrid[-h:h + 1, -h:h + 1]) > 2.8) & (np.hypot(*np.mgrid[-h:h + 1, -h:h + 1]) < 5.6)].mean()) for v in (b[s], light[s], P[int(np.argmax(tri)) + 1])]
        near = np.array(one)[5:14]; print((x, y), 'top at', (x + i - h, y + j - h), '| single planes', np.round(one, 1).tolist(), '| best of three', round(max(tri), 2), 'at', int(np.argmax(tri)) - 8, '| merge', np.round(g[0], 2).tolist(), 'mend', np.round(g[1], 2).tolist(), '| ground of merge, mend, plane', np.round(lvl, 1).tolist(), '| plane-to-plane scatter', round(float(np.std(np.diff(near)) / 2 ** .5), 2)); print('   merge green round it, less its middle:'); v = np.sqrt(np.maximum(np.array(b[s], np.float32), 0))[h - 4:h + 5, h - 4:h + 5, 1]; print(np.round(v - np.median(v), 1)); v = np.sqrt(np.maximum(np.array(light[s], np.float32), 0))[h - 4:h + 5, h - 4:h + 5, 1]; print('   mend:'); print(np.round(v - np.median(v), 1))
