"""Where the candidate moves px that no part of the mask explains, and which cell is nearest.   python where.py"""
from candidate import *
P, Q = T.ph.opened(FINISHED['scarab newer'][0]), T.ph.opened(TIF)
h, w = P.shape[:2]
bad, lit, most = np.zeros((h, w), np.uint8), np.zeros((h, w), np.uint8), np.zeros((h, w), np.float32)
for r in range(0, h, 512):
    p, q = np.asarray(P[r:r + 512]), np.asarray(Q[r:r + 512])
    most[r:r + 512] = np.abs(p.astype(np.float32) - q).max(2) / 257
    lit[r:r + 512] = (p.max(2) == 0) & (q.max(2) > 0)
m = area(json.loads(PLACES.read_text()))
part = np.zeros((h, w), np.uint8)
part[:, 44:44 + 6336] = (m[181:181 + h] > 0)[:, :w - 44]
bad = ((cv2.distanceTransform(1 - part, cv2.DIST_L2, 5) > 12) & (most > 1)).astype(np.uint8)
cells = [(x + 44, y - 181) for x, y, _ in json.loads(PLACES.read_text())]
for name, b in (('over 1 of 255 outside', bad), ('black before and lit now', lit)):
    n, l, s, c = cv2.connectedComponentsWithStats(cv2.dilate(b, np.ones((15, 15), np.uint8)))
    print(name, int(b.sum()), 'px in', n - 1, 'places')
    for i in range(1, n):
        x, y, a, z = s[i][:4]
        q = b[y:y + z, x:x + a] > 0
        near = min(cells, key=lambda k: np.hypot(k[0] - x - a / 2, k[1] - y - z / 2))
        print('   finished', (int(x), int(y), int(a), int(z)), int(q.sum()), 'px, most', round(float(most[y:y + z, x:x + a][q].max()), 1), '| nearest cell', near, round(float(np.hypot(near[0] - x - a / 2, near[1] - y - z / 2)), 0), 'px')
