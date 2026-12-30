"""Where the head and main part when a part is laid by another part: px from the nearest rim of the masks. After rims.py of both trees. And main's own tags of a TIFF without words: REVIEW_TREE=<main> where.py tags."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'probes-retouch'))
import cv2
import numpy as np
import tifffile

import made as M
from made import retouch

if sys.argv[1:] == ['tags']:
    f, out = M.OUT / 'marks/bare.tif', M.OUT / 'bare-main.tif'
    for q in M.OUT.glob('bare-main*'):
        q.unlink()
    retouch(f, (430, 330, 8), out=out, why='x')
    with tifffile.TiffFile(out) as t:
        sys.exit(print({v.name: str(v.value)[:40] for v in t.pages[0].tags.values() if v.count < 50}))
a, b = (dict(np.load(M.OUT / f'rims-{t}/all.npz')) for t in ('main', 'head'))
edge = lambda p, h: M.limb(p, h + 1)                                            # noqa: E731
far = lambda ms: np.min([cv2.distanceTransform(np.uint8((m <= 0) | (m >= 1)), cv2.DIST_L2, 5) for m in ms], 0)      # noqa: E731
for k, ms in {'another part, laid at a new place': [edge(M.B[1:] + (0, 200), 11), edge(M.B[1:], 11)], 'another part, in the place of a broad one': [edge(M.A[1:3], 14), edge(M.A[1:3], 12)]}.items():
    d = (a[k] != b[k]).any(-1)
    n = far(ms)[d]
    print(k, ':', int(d.sum()), 'px; from a rim, middle, 90 and 100 px in 100:', np.percentile(n, (50, 90, 100)).round(1).tolist())
k = 'itself, a limb turned under another, no body'
d = (a[k] != b[k]).any(-1)
print(k, ':', int(d.sum()), 'px, in', cv2.boundingRect(np.uint8(d)), '; median main, head:', (np.median(a[k][d], 0) // 257).tolist(), (np.median(b[k][d], 0) // 257).tolist())
