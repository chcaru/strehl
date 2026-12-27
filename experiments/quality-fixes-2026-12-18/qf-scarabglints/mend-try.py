"""Ways to mend one place of the trial, previewed in merge light and mixed nowhere: python -B mend-try.py blue|seam <out.png> <times> <stops brighter>"""
from base import *
import mask as M
which, out, S, up = sys.argv[1], sys.argv[2], int(sys.argv[3]), 2 ** float(sys.argv[4]); new = next(G.glob('whole/green-scarab/*/master.tiff')); x, y, r = (1892, 7858, 34) if which == 'blue' else (4988, 6127, 40); R = r + 40
C, N = (strip(f, y - R, x - R, 2 * R, 2 * R) for f in (MASTER['cure'], new)); m = np.array(np.rot90(np.load(G / 'mixed-TRIAL-3/mask.npy', mmap_mode='r'), 1)[y - R:y + R, x - R:x + R], np.float32) / 255; Y, X = np.mgrid[y - R:y + R, x - R:x + R]
def back(some, share=0, soft=4):
    q = m.copy()
    for a, b, c in some: q *= share + (1 - share) * np.clip((np.hypot(X - a, Y - b) - c) / soft + .5, 0, 1)
    return q
def wider(px, soft, line=((5008, 6098), (5007, 6118), (5001, 6128), (4996, 6142), (4994, 6166)), reach=20):
    d = np.full(m.shape, 1e9)
    for (a, b), (c, e) in zip(line, line[1:]): t = np.clip(((X - a) * (c - a) + (Y - b) * (e - b)) / ((c - a) ** 2 + (e - b) ** 2), 0, 1); d = np.minimum(d, np.hypot(X - a - t * (c - a), Y - b - t * (e - b)))
    g = np.clip(1 - (cv2.distanceTransform((m < .5).astype(np.uint8), cv2.DIST_L2, 5) - px + soft / 2) / soft, 0, 1); return np.maximum(m, g * np.clip((reach - d) / 6, 0, 1))
if which == 'blue': ways = {'trial': m, 'r9': back([(1899, 7861, 9)]), 'r9 soft 10': back([(1899, 7861, 9)], 0, 10), 'left r8 s8': back([(1896, 7861, 8)], 0, 8), 'left r7 s6': back([(1895, 7861, 7)], 0, 6), 'half': back([(1899, 7861, 11)], .5, 8), 'cure': m * 0, 'new': m * 0 + 1}
else: ways = {'trial': m, '7 soft 6': wider(7, 6), '8 soft 8': wider(8, 8), '10 soft 8': wider(10, 8), '10 soft 12': wider(10, 12, reach=24), 'back': back([(5004, b, 16) for b in range(6095, 6172, 6)]), 'cure': m * 0, 'new': m * 0 + 1}
w = float(np.quantile(C.max(2), .98)) / up; t = []
for k, q in ways.items():
    v = M.mix(N, C, q)[40:-40, 40:-40]; im = cv2.resize((np.clip(np.maximum(v, 0) / w, 0, 1) ** (1 / 2.2) * 255).round().astype(np.uint8)[..., ::-1], None, fx=S, fy=S, interpolation=cv2.INTER_NEAREST); cv2.putText(im, k, (4, 14), 0, .45, (255, 255, 255), 1, cv2.LINE_AA); t.append(np.pad(im, ((0, 5), (0, 5), (0, 0))))
while len(t) % 4: t.append(t[0] * 0)
if which == 'blue':          # grain: the drawing of 1 to 2 px over the light, along the hollow; the band's own at the last two places
    for k, q in ways.items():
        g = np.sqrt(np.maximum(M.mix(N, C, q)[..., 2], 0)); d = (blur(g, .6) - blur(g, 1.6)) ** 2; print(f'{k:<11}', *(f'{a},{b}: {np.sqrt(d[s].mean()) / g[s].mean():.3f}' for a, b in ((1893, 7861), (1897, 7861), (1901, 7861), (1905, 7861), (1889, 7850), (1892, 7880)) for s in [np.s_[b - y + R - 5:b - y + R + 6, a - x + R - 2:a - x + R + 3]]))
cv2.imwrite(out, np.vstack([np.hstack(t[i:i + 4]) for i in range(0, len(t), 4)]))
