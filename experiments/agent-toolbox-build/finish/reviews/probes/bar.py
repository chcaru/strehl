import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import numpy as np, cv2, tifffile
a = tifffile.imread('out/ra/again.tif'); x0, y0 = 4300 + 44, 700 - 181; w, h = 380, 300; pa = a[y0:y0+h, x0:x0+w].copy(); del a
b = tifffile.imread('out/rp4let/again.tif'); pb = b[y0:y0+h, x0:x0+w].copy(); del b
d = np.abs(pa.astype(int) - pb).max(-1) / 257; ys, xs = np.nonzero(d > 4); print('px over 4/255', len(xs)); n, l, st, c = cv2.connectedComponentsWithStats((d > 4).astype(np.uint8), connectivity=8)
for i in range(1, n): print('  at', st[i][0] + 4300, st[i][1] + 700, 'size', st[i][2:], 'most', d[l == i].max().round(1))
cv2.imwrite('keep/second-bar.png', cv2.resize(np.vstack([pa, pb])[..., ::-1] >> 8, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST).astype(np.uint8))
