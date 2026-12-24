"""compare.py OLD_FOLDER NEW_FOLDER [NAME]: the same picture from two masters, set over each other by the upright master's places.
Prints how much differs and where most (400 px tiles), and writes look/compare-NAME.jpg in the new folder: old left, new right."""
import sys, json, numpy as np, tifffile, cv2
import hands
O, N = [a.rstrip('/') + '/' for a in sys.argv[1:3]]; name = sys.argv[3] if len(sys.argv) > 3 else 'A'
def load(D):
    b = np.load(D + 'body.npy', mmap_mode='r'); r, c = np.flatnonzero(b.any(1)), np.flatnonzero(b.any(0)); m = hands.MARGIN
    y, x = hands.PORTRAIT[::2] if name == 'C' else (r[0] - m, c[0] - m)
    return tifffile.imread(D + 'out/scarab-%s.tif' % name), int(y), int(x), b
A, ay, ax, ab = load(O); B, by, bx, bb = load(N); H, W = ab.shape
Y0, X0 = max(ay, by, 0), max(ax, bx, 0); Y1 = min(ay + A.shape[0], by + B.shape[0], H); X1 = min(ax + A.shape[1], bx + B.shape[1], W)
a, b = A[Y0 - ay:Y1 - ay, X0 - ax:X1 - ax], B[Y0 - by:Y1 - by, X0 - bx:X1 - bx]
lin = lambda v: np.where(v < .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4)
def L(t):
    o = np.empty(t.shape[:2], np.float32)
    for y in range(0, len(t), 512): o[y:y + 512] = 116 * np.cbrt(np.maximum(lin(t[y:y + 512].astype(np.float32) / 65535) @ np.array([.2126, .7152, .0722], np.float32), 1e-6)) - 16
    return np.maximum(o, 0)
la, lb = L(a), L(b); d = lb - la; body = (ab[Y0:Y1, X0:X1] | bb[Y0:Y1, X0:X1]) > 0
print('outline: only in old %d px, only in new %d px' % ((ab > bb).sum(), (bb > ab).sum()))
print('%s: animal px with |dL*| over 2: %.2f %%, over 5: %.2f %%, over 10: %.2f %%; mean dL* %.2f' % (name, *(100 * (np.abs(d[body]) > t).mean() for t in (2, 5, 10)), d[body].mean()))
S = 400; sc = []
for kind, q in (('fine', np.abs(d)), ('wide', np.abs(cv2.GaussianBlur(d, (0, 0), 12)))):
    t = cv2.resize(q, (q.shape[1] // S * 2, q.shape[0] // S * 2), interpolation=cv2.INTER_AREA); seen = t.copy()
    for _ in range(4):
        i, j = np.unravel_index(seen.argmax(), t.shape); y, x = int(np.clip((i + .5) * q.shape[0] / t.shape[0] - S / 2, 0, q.shape[0] - S)), int(np.clip((j + .5) * q.shape[1] / t.shape[1] - S / 2, 0, q.shape[1] - S))
        sc.append((kind, y, x, t[i, j])); seen[max(i - 2, 0):i + 3, max(j - 2, 0):j + 3] = 0
rows = []
for k, y, x, v in sc:
    print(k, 'row', y + Y0, 'column', x + X0, 'mean |dL*| %.2f' % v)
    r = np.hstack([(q[y:y + S, x:x + S] >> 8).astype(np.uint8)[..., ::-1] for q in (a, b)]).copy(); cv2.putText(r, '%s %d,%d' % (k, y + Y0, x + X0), (6, 16), 0, .5, (255, 255, 255), 1, cv2.LINE_AA); rows.append(r)
cv2.imwrite(N + 'look/compare-%s.jpg' % name, np.vstack([np.hstack(rows[i:i + 2]) for i in range(0, 8, 2)]), [1, 94])
