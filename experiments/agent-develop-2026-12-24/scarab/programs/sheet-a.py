"""sheet-a.py: A1, A2, A3 at five places at full size (look/a1-a2-a3.jpg), and what differs between the finished files."""
import numpy as np, cv2, tifffile
from place import D
from make import frame
y0, y1, x0, x1 = frame(); N = ('A1', 'A2', 'A3'); J = [cv2.imread(D + 'out/scarab-%s.jpg' % n) for n in N]; S = 420; R = []
for k, y, x in (('head', 1290, 2480), ('claw', 8420, 2700), ('gold', 5180, 3000), ('fill', 1820, 1730), ('rim', 5200, 4270)):
    r = []
    for n, im in zip(N, J):
        q = im[y - y0:y - y0 + S, x - x0:x - x0 + S].copy(); cv2.putText(q, '%s  %s %d,%d' % (n, k, y, x), (8, 18), 0, .5, (255, 255, 255), 1, cv2.LINE_AA); r.append(np.pad(q, ((0, 4), (0, 4), (0, 0)), constant_values=70))
    R.append(np.hstack(r))
cv2.imwrite(D + 'look/a1-a2-a3.jpg', np.vstack(R), [1, 93])
T = [tifffile.imread(D + 'out/scarab-%s.tif' % n) for n in N]; b = np.load(D + 'body-matte.npy'); a, e, c, f = max(y0, 0), min(y1, b.shape[0]), max(x0, 0), min(x1, b.shape[1]); B = np.zeros(T[0].shape[:2], bool); B[a - y0:e - y0, c - x0:f - x0] = b[a:e, c:f] > 0
G = cv2.dilate(B.astype(np.uint8), np.ones((25, 25), np.uint8)) > 0; dr = np.zeros_like(B); dr[a - y0:e - y0, c - x0:f - x0] = np.load(D + 'drawn.npy')[a:e, c:f] > 0; near = cv2.dilate(dr.astype(np.uint8), np.ones((81, 81), np.uint8)) > 0
lin = lambda v: np.where(v < .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4); L = lambda t: 116 * np.cbrt(np.maximum(lin(t.astype(np.float32) / 65535) @ np.array([.2126, .7152, .0722]), 1e-6)) - 16
head = np.zeros_like(B); head[1165 - y0:1900 - y0, 2450 - x0:3950 - x0] = True; import form, hands
w = cv2.resize(form.mask(hands.WINGS, (594, 396), .5), (b.shape[1], b.shape[0])) > .99; W = np.zeros_like(B); W[a - y0:e - y0, c - x0:f - x0] = w[a:e, c:f]
for n, t in zip(N, T): print(n, 'median L*: animal %.1f, head %.1f, wing cases %.1f, all but the wing cases %.1f; a channel at 254.5+ %.3f %%' % (*(np.median(np.maximum(L(t[q][::5]), 0)) for q in (B, B & head, B & W, B & ~W)), 100 * (t[B].max(-1) >= 65407).mean()))
d = (T[0] != T[1]).any(-1); print('A1 to A2: %.2f %% of the animal differs, of it near a fill %.2f %%, drawn %.3f %% of the animal; largest value more than 12 px outside the outline: %s' % (100 * d[B].mean(), 100 * (d & near & B).sum() / B.sum(), 100 * dr[B].mean(), [int(t[~G].max()) for t in T]))
d = (T[1] != T[2]).any(-1); print('A2 to A3: on the wing cases differ %.3f %%, largest step there %d of 65535' % (100 * d[B & W].mean(), np.abs(T[1].astype(int) - T[2])[B & W].max()))
