from base import *
import json
r = json.load(open('g4.json')); K = list(r); r = {k: [x for x in v if np.isfinite(x[3])] for k, v in r.items()}
def near(a, b, d=12): b = np.array([x[:2] for x in b]); return sum(bool((np.abs(b - x[:2]).max(1) <= d).any()) for x in a)
for a in K: print(a, len(r[a]), {b: near(r[a], r[b]) for b in K if b != a})
m = np.zeros((9143 // 8 + 1, 6698 // 8 + 1), np.uint8)
def clusters(k):
    m[:] = 0
    for x in r[k]: m[x[1] // 8, x[0] // 8] = 1
    n, lab, st, mid = cv2.connectedComponentsWithStats(cv2.dilate(m, np.ones((5, 5), np.uint8)), connectivity=8); cnt = np.bincount(lab[m > 0], minlength=n)
    return sorted([(int(cnt[i]), int(mid[i][0] * 8), int(mid[i][1] * 8)) for i in range(1, n)], reverse=True)
for k in ('chosen', 'newer'): q = clusters(k); print(k, len(q), 'clusters', q[:24])
# which colour carries them and at what light, in the merge
m0 = up(M0); from collections import Counter; C = Counter(); L = []; L2 = []
for x, y, ax, d in r['chosen']:
    c = np.asarray(m0[y+181-8:y+181+8, x-44-8:x-44+8], np.float32)
    if c.shape[:2] != (16, 16): continue
    s = np.float32(1 - 2 * (np.arange(16) % 2)); s = s[None, :, None] if ax == 'columns' else s[:, None, None]; k = np.float32([-1, 2, -1]) / 4
    h = np.stack([cv2.filter2D(c[..., i], -1, k[None] if ax == 'columns' else k[:, None]) for i in range(3)], -1); A = np.abs((h * s)[3:13, 3:13].mean((0, 1))); C['RGB'[int(A.argmax())]] += 1; L.append(c.mean((0, 1))); L2.append(A / np.maximum(c.mean((0, 1)), 1e-6))
print('strongest colour', C, 'median light RGB, 1 = long exposure clips', np.median(L, 0).round(3), 'relative depth by colour', np.median(L2, 0).round(3))
