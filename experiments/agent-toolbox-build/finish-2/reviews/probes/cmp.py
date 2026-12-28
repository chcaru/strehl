import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
# cmp.py A B [ox oy] [mask.npy]: px that differ, over 1 %, over 8 codes, lit px, and the largest pieces, in px of the picture (minus ox, oy)
import numpy as np, cv2, tifffile
cv2.setNumThreads(4)
def rd(f):
    if f.endswith('.jpg'): return cv2.imread(f)[..., ::-1].astype(np.uint16) * 257
    try: return tifffile.memmap(f, mode='r')
    except ValueError: return tifffile.imread(f)
A, B = (rd(f) for f in sys.argv[1:3]); H, W = A.shape[:2]; print(A.shape, B.shape); d = np.empty((H, W), np.uint16); lit = [0, 0, 0, 0]
for y in range(0, H, 256):
    a, b = np.asarray(A[y:y+256]).astype(np.int32), np.asarray(B[y:y+256]).astype(np.int32); d[y:y+256] = np.abs(a - b).max(-1); p, q = a.max(-1) > 0, b.max(-1) > 0
    lit[0] += int(p.sum()); lit[1] += int(q.sum()); lit[2] += int((p & ~q).sum()); lit[3] += int((q & ~p).sum())
print('differ', int((d > 0).sum()), 'over 1 %', int((d > 655).sum()), 'over 8 codes', int((d > 2056).sum()), 'most', int(d.max()) / 257); print('lit A, B, only A, only B', lit)
if '-n' not in sys.argv and (d > 655).any():
    m = cv2.dilate((d > 655).astype(np.uint8), np.ones((9, 9), np.uint8)); n, l, st, c = cv2.connectedComponentsWithStats(m); k = np.argsort(-st[1:, 4])[:25] + 1; print('pieces', n - 1)
    for i in k:
        x, y, w, h, _ = st[i]; v = d[y:y+h, x:x+w][l[y:y+h, x:x+w] == i]; print('  ', int((v > 655).sum()), 'px over 1 % at', int(c[i][0]), int(c[i][1]), 'box', w, h, 'most', round(int(v.max()) / 257, 1))
