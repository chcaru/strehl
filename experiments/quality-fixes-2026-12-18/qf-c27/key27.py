"""How much of the animal the seeded ground key turns black: the same recipe with and without the key, 2,400 px."""
import cv2, numpy as np      # noqa: E401
for n, k, o in (('harsh', 'night/t2.jpg', 'crossed/harsh-nokey.jpg'), ('crossed', 'crossed/bar.jpg', 'crossed/nokey.jpg')):
    a, b = (cv2.imread(p).max(2) for p in (k, o))
    fill = cv2.morphologyEx((a > 12).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8)); c, l, s, _ = cv2.connectedComponentsWithStats(fill); body = l == 1 + s[1:, 4].argmax()      # noqa: E702
    q = body & (a <= 4) & (b > 12); r = q[1700:2100:1]; print(n, 'animal %d px, turned black by the key %.2f %%, in the wing cases\' dark middle (640..960, 820..1700) %.1f %%' % (body.sum(), 100 * q.sum() / body.sum(), 100 * q[820:1700, 640:960].mean()))      # noqa: E702
