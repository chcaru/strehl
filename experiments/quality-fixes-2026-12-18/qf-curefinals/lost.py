"""px lit in the chosen picture and black in the new one, over 8/255 there: places."""
from common import *
from view import pic
s = sys.argv[1]; A, B = pic(s, 'old'), pic(s, 'new'); ex, ey = OFF[s]; g = np.zeros(A.shape[:2], np.uint8); v = np.zeros(A.shape[:2], np.uint8)
for y in range(0, len(g), 512): a, b = np.asarray(A[y:y + 512]).max(-1), np.asarray(B[y:y + 512]).max(-1); g[y:y + 512] = (a > 257 * 2) & (b == 0); v[y:y + 512] = a // 257
n, l, st, mid = cv2.connectedComponentsWithStats(g); L = sorted([(int(st[i, 4]), int(mid[i][0]) - ex, int(mid[i][1]) - ey, int(v[l == i].max()) if st[i, 4] > 30 else 0) for i in range(1, n) if st[i, 4] > 30], reverse=True); print(s, g.sum(), len(L), L[:16]); json.dump([t[1:3] for t in L[:8]], open(Z / ('list-%s-lost.json' % s), 'w'))
