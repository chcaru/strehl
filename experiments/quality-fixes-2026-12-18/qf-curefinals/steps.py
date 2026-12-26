"""Where the finished pictures differ in smooth light and the merges do not: a step of the finish that jumped. python steps.py beetle|scarab [PICTURE]"""
from common import *
from view import pic, dec
s = sys.argv[1]; ex, ey = OFF[s]; A = pic(s, 'old'); B = tifffile.memmap(sys.argv[2], mode='r') if len(sys.argv) > 2 else pic(s, 'new'); h, w = A.shape[:2]
def small(a, f=lambda v: v):
    o = np.empty((h // 8, w // 8), np.float32)
    for y in range(0, h // 8 * 8, 512): v = f(np.asarray(a[y:min(y + 512, h // 8 * 8), :w // 8 * 8]).astype(np.float32)).mean(-1); o[y // 8:y // 8 + v.shape[0] // 8] = v.reshape(v.shape[0] // 8, 8, w // 8, 8).mean((1, 3))
    return cv2.GaussianBlur(o, (0, 0), 2)
def lin(c):
    m = np.load(Z / ('data/%s-%s/%s' % (s, c, 'clean-deep.npy' if s == 'beetle' else 'up-clean.npy')), mmap_mode='r'); o = np.zeros((h // 8, w // 8), np.float32); q = m.shape[0]
    f = np.zeros((q // 8, m.shape[1] // 8), np.float32)
    for y in range(0, q, 528): v = np.asarray(m[y:y + 528]).astype(np.float32).mean(-1); f[y // 8:y // 8 + 66] = v.reshape(v.shape[0] // 8, 8, -1, 8).mean((1, 3))
    f = cv2.GaussianBlur(f, (0, 0), 2); M = np.float32([[1, 0, ex / 8], [0, 1, ey / 8]]); return cv2.warpAffine(f, M, (w // 8, h // 8))
p = np.log2((small(B, lambda v: dec(v / 65535)) + 2e-4) / (small(A, lambda v: dec(v / 65535)) + 2e-4)); m = np.log2((lin('new') + 4e-4) / (lin('base') + 4e-4)); q = np.abs(p - m) * (np.minimum(small(A), small(B)) > 900)
n, l, st, mid = cv2.connectedComponentsWithStats((q > .35).astype(np.uint8)); L = sorted([(round(float((p - m)[l == i][np.argmax(q[l == i])]), 2), int(mid[i][0] * 8) - ex, int(mid[i][1] * 8) - ey, int(st[i, 4]) * 64) for i in range(1, n) if st[i, 4] >= 6], key=lambda t: -abs(t[0]) * t[3] ** .5); print(s, 'light steps over .35 stops that the merges do not have:', len(L), '(stops, x, y, px)', L[:12]); json.dump([t[1:3] for t in L[:8]], open(Z / ('list-%s-steps.json' % s), 'w'))
