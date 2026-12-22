"""qf-hotsites: where two linear masters of one capture differ, away from the hot sites' paths and on them.

    python masters.py <off master.tiff> <on master.tiff> <hot-sites.txt> <warp map> <cover> <out json> [<control master>]

Per pixel: the largest difference of a channel, over the pixel's brightest channel plus 1e-4 (the size of the ground's
own light; a channel can be negative). Zones: within 3 px of a mapped site's path, within 40 px, and beyond."""
import json
import pathlib
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import paths

A, B = (tifffile.imread(f) for f in sys.argv[1:3])
print(A.shape, A.dtype, 'metadata difference in pixels only; max', A.max())
scale = np.iinfo(A.dtype).max if A.dtype.kind == 'u' else 1.0
A, B = A[..., :3].astype(np.float32) / scale, B[..., :3].astype(np.float32) / scale
S = np.loadtxt(sys.argv[3], skiprows=2, ndmin=2)
X, Y = paths.forward(S[:, 0], S[:, 1], paths.placements(sys.argv[4]), float(sys.argv[5]))
H, W = A.shape[:2]
m = np.ones((H, W), bool)
x, y = np.rint(X).astype(int).ravel(), np.rint(Y).astype(int).ravel()
ok = (x >= 0) & (x < W) & (y >= 0) & (y < H)
m[y[ok], x[ok]] = False
far = ndi.distance_transform_cdt(m, 'chessboard')
d = np.abs(A - B)
r = d.max(-1) / (np.maximum(np.abs(A), np.abs(B)).max(-1) + 1e-4)
rec = dict(pixels=H * W, same=int((d.max(-1) == 0).sum()), sites=len(S))
for name, z in (('within 3 px of a path', far <= 3), ('3 to 40 px', (far > 3) & (far <= 40)), ('beyond 40 px', far > 40)):
    q = r[z]
    rec[name] = dict(pixels=int(z.sum()), differ=int((q > 0).sum()), over_01_percent=int((q > .001).sum()), over_1_percent=int((q > .01).sum()), over_5_percent=int((q > .05).sum()),
                     over_20_percent=int((q > .2).sum()), median_of_differing=float(np.median(q[q > 0])) if (q > 0).any() else 0,
                     largest=round(float(q.max()), 4) if len(q) else None)
v = np.where(far > 40, r, 0)
top = []
for _ in range(12):
    i = np.unravel_index(v.argmax(), v.shape)
    if v[i] <= .01:
        break
    top.append([int(i[1]), int(i[0]), round(float(v[i]), 3), [round(float(c), 6) for c in A[i]], [round(float(c), 6) for c in B[i]]])
    v[max(i[0] - 60, 0):i[0] + 61, max(i[1] - 60, 0):i[1] + 61] = 0
rec['largest beyond 40 px'] = top
print(json.dumps(rec, indent=1))
json.dump(rec, open(sys.argv[6], 'w', newline='\n'), indent=1)
