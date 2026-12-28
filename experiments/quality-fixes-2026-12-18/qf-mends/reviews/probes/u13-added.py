"""The search the other way: lights that the new file ADDS where the grid was taken out. Tops of one colour in the new file, 10 steps or more over the ring, where the newer final holds under half of it within 1 px, not as in the third candidate."""
from base3 import *
from scipy.ndimage import maximum_filter
a, b, c = (arr(q) for q in (NEWER, BOTH, THIRD))
gm = grid_mask(); ys, xs = np.nonzero(gm[::8, ::8]); cells = sorted({(int(y) * 8 // 160, int(x) * 8 // 160) for y, x in zip(ys, xs)}); hits = []
for i, j in cells:
    y0, x0 = i * 160, j * 160; s = np.s_[max(y0 - 12, 0):y0 + 172, max(x0 - 12, 0):x0 + 172]; A1, B1, C1 = (ff(np.array(v[s], np.float32) / 257) for v in (a, b, c)); m = cv2.dilate(np.uint8(gm[s]), np.ones((9, 9))) > 0
    for k in range(3):
        p = B1[..., k]; top = (p == maximum_filter(p, 5)) & (p >= 10) & (maximum_filter(A1[..., k], 3) < .5 * p) & (maximum_filter(C1[..., k], 3) < .5 * p) & m
        for r, q in zip(*np.nonzero(top)):
            Y, X = r + s[0].start, q + s[1].start
            if y0 <= Y < y0 + 160 and x0 <= X < x0 + 160: hits.append((int(X), int(Y + 181), 'rgb'[k], round(float(A1[r, q, k]), 1), round(float(p[r, q]), 1)))
P = []
for o in sorted(hits, key=lambda o: o[3] - o[4]):
    for p in P:
        if any(np.hypot(o[0] - q[0], o[1] - q[1]) < 6 for q in p): p.append(o); break
    else: P.append([o])
print(len(hits), 'added tops,', len(P), 'places'); [print(' '.join(map(str, p))) for p in P[:60]]; json.dump(P, open(O / 'added.json', 'w'))
