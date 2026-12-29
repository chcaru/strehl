"""Places met on the seam sheet, through depth: newer, candidate, then the mean of three planes at eight depths about the mend's shot (own tint), 44 px at 5 times.
python r20-depth.py <window> x,y ..."""
from base import *
n = sys.argv[1]; Q = [tuple(int(v) for v in q.split(',')) for q in sys.argv[2:]]; N, C = pic('newer'), pic('candidate'); who, mends = parts(); w = win(n); x0, y0 = w.where(0, 0); h = 22; t = []
for x, y in Q:
    near = [i for i, m in enumerate(mends) if m['window'] == n]; j, k = np.nonzero(who[y - Y - 15:y - Y + 16, x - 15:x + 16] >= 0); i = int(np.bincount(who[y - Y - 15:y - Y + 16, x - 15:x + 16][j, k]).argmax()); k0 = mends[i]['shot']; a, c = (np.float32(v[y - Y - h:y - Y + h, x - h:x + h]) / 257 for v in (N, C)); edge = (who[y - Y - h:y - Y + h, x - h:x + h] >= 0).astype(np.uint8); row = [a, c]; marks = c.copy(); marks[(edge - cv2.erode(edge, np.ones((3, 3), np.uint8))) > 0] = 255; row.append(marks)
    for d in (-24, -16, -8, -4, 0, 4, 8, 16, 24):
        z = [np.asarray(w.planes[q][y - y0 - h:y - y0 + h, x - x0 - h:x - x0 + h], np.float32) for q in range(k0 + d - 1, k0 + d + 2) if 0 <= q < len(w.numbers)]; p = np.sqrt(np.maximum(np.mean(z, 0), 0)) if z else np.zeros_like(a) + 1; off = np.sort(p.max(2).ravel())[int(.6 * p.shape[0] * p.shape[1])]; m = p.max(2) <= off; row.append(p * (c[m].mean(0) / np.maximum(p[m].mean(0), 1e-6)))
    g = np.hstack([np.pad(np.uint8(np.clip(q, 0, 255)).repeat(4, 0).repeat(4, 1), ((16, 2), (1, 1), (0, 0))) for q in row]); cv2.putText(g, f'{x},{y} newer | candidate | the part | planes {k0} -24 -16 -8 -4 0 +4 +8 +16 +24', (3, 12), 0, .42, (255,) * 3, 1); t.append(g); print((x, y), 'mend', (mends[i]['x'], mends[i]['y']), 'shot', k0, 'planes', mends[i]['planes'])
cv2.imwrite(str(O / f'r20-{n}.png'), np.vstack(t)[..., ::-1])
