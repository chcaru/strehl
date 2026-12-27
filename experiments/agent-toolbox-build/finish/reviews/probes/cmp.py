import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
# cmp.py A.tif B.tif [fx fy]: px that differ, as blobs, in px of the merge (file + 44.. offset given by frame of B)
import numpy as np, cv2, tifffile
cv2.setNumThreads(4)
A, B = sys.argv[1:3]; ox, oy = (int(v) for v in sys.argv[3:5]) if len(sys.argv) > 4 else (-44, 181)
def lum(f):
    return tifffile.imread(f)
a = lum(A); b = lum(B)
if a.shape != b.shape: print('SHAPE', a.shape, b.shape); sys.exit()
d = np.empty(a.shape[:2], np.uint16)
for y in range(0, len(a), 256): d[y:y+256] = np.abs(a[y:y+256].astype(np.int32) - b[y:y+256]).max(-1)
del a, b
print(A[-40:], B[-40:], 'px differing', int((d > 0).sum()), 'over 1/255', int((d > 257).sum()), 'most', int(d.max()) / 257)
m = cv2.dilate((d > 0).astype(np.uint8), np.ones((25, 25), np.uint8)); n, l, st, c = cv2.connectedComponentsWithStats(m)
out = []
for i in range(1, n):
    x, y, w, h, _ = st[i]; q = d[y:y+h, x:x+w][l[y:y+h, x:x+w] == i]; out.append((int((q > 0).sum()), x + w // 2 + ox, y + h // 2 + oy, w - 24, h - 24, round(int(q.max()) / 257, 1), int((q > 257).sum())))
for t in sorted(out, reverse=True)[:30]: print('  px %d at %d,%d  %dx%d  most %.1f/255, %d px over 1/255' % t)
print('  blobs', len(out))
