"""qf-restack: does a heal change anything outside its own footprint? Decodes two HDR exports (PQ codes) and
reports the pixels that differ: how many, their bounding box, and how many fall outside the heals' boxes
(each heal's centre +- radius, as neighbourhood.rs bounds it) grown by `margin` px. Control: an export
against itself reads 0.

    python -I dustcmp.py <a.avif> <b.avif> <recipe with heals> [margin]
"""
import json
import pathlib
import sys

import imagecodecs
import numpy as np

W, H = 9504, 6336
a = imagecodecs.avif_decode(pathlib.Path(sys.argv[1]).read_bytes()).astype(np.int32)
b = imagecodecs.avif_decode(pathlib.Path(sys.argv[2]).read_bytes()).astype(np.int32)
heals = json.loads(pathlib.Path(sys.argv[3]).read_text(encoding='utf-8')).get('heals') or []
margin = int(sys.argv[4]) if len(sys.argv) > 4 else 0
d = np.abs(a - b).max(-1)
diff = d > 0
inside = np.zeros_like(diff)
for h in heals:
    cx, cy = h['center'][0] * W, h['center'][1] * H
    rx, ry = h['radius'][0] * W, h['radius'][1] * H
    x0, x1 = int(np.floor(cx - rx)) - margin, int(np.ceil(cx + rx)) + margin
    y0, y1 = int(np.floor(cy - ry)) - margin, int(np.ceil(cy + ry)) + margin
    inside[max(y0, 0):y1 + 1, max(x0, 0):x1 + 1] = True
ys, xs = np.nonzero(diff)
box = (xs.min(), xs.max(), ys.min(), ys.max()) if len(xs) else None
out = diff & ~inside
oys, oxs = np.nonzero(out)
print('%s vs %s: differing pixels %d, bounding box x %s; outside the heals (+%d px) %d, largest code step '
      'there %d, their box %s' % (pathlib.Path(sys.argv[1]).name, pathlib.Path(sys.argv[2]).name, int(diff.sum()),
                                  box, margin, int(out.sum()), int(d[out].max()) if out.any() else 0,
                                  (oxs.min(), oxs.max(), oys.min(), oys.max()) if len(oxs) else None))
