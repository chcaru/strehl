"""python pits.py : how well the pits stand out. Pits: dark round spots (band 4 to 12 px at least .35 stops under its surroundings) on shield and wing cases, found once in each master, so neither light is favoured.
Per pit: L* of the ring (11 to 17 px out) less L* of its middle (5 px). Also the places where the crossed picture shows most middle detail (3 to 12 px) that the mix lacks, on shield and wing cases."""
import cv2, numpy as np, tifffile
from hand import TRUNK
from reg import warp
from where import W
from where_lost import G, level, light
cv2.setNumThreads(4); P = {'C finished': 'look/finished.tiff', 'crossed': 'look/y/crossed-reg.tiff', 'mix': 'look/x/mix2.tiff', 'mended': 'look/y/mend3.tiff'}
z = np.zeros((9504, 6336), np.uint8); cv2.fillPoly(z, [np.array(TRUNK, np.int32)], 1); z = cv2.erode(z, np.ones((41, 41), np.uint8)); L = {n: light(tifffile.imread(W + f)) for n, f in P.items()}
disc = lambda r: (np.hypot(*np.mgrid[-17:18, -17:18]) <= r).astype(np.float32); core = disc(5) / disc(5).sum(); ring = disc(17) - disc(10); ring /= ring.sum(); C = {n: cv2.filter2D(v, -1, ring) - cv2.filter2D(v, -1, core) for n, v in L.items()}
for n, m in (('harsh', np.load(W + 'm/floor/up.npy', mmap_mode='r')), ('crossed', warp(np.load(W + 'm/crossed/up.npy')))):
    v = level(m); d = G(v, 4) - G(v, 12); at = (d == cv2.erode(d, np.ones((31, 31), np.uint8))) & (d < -.35) & (z > 0); print('pits found in the %s master: %d; ring less middle, median L*: ' % (n, at.sum()) + ', '.join('%s %.1f' % (k, np.median(c[at])) for k, c in C.items()))
S = {n: np.sqrt(cv2.resize(G((G(L[n], 3) - G(L[n], 12)) ** 2, 40), None, fx=.05, fy=.05, interpolation=cv2.INTER_AREA)) for n in ('crossed', 'mix', 'mended')}; q = cv2.resize(z, S['mix'].shape[::-1], interpolation=0) > 0; e = np.where(q, S['crossed'] - S['mix'], -9)
for _ in range(6): y, x = np.unravel_index(e.argmax(), e.shape); print('lack at', x * 20, y * 20, *('%s %.1f' % (n, s[y, x]) for n, s in S.items())); e[max(y - 25, 0):y + 26, max(x - 25, 0):x + 26] = -9
