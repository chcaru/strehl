"""qf-review-fusion: controls for audit.py. From a crop of a real master, write A (the crop), A again (the
null: every measure must read no change) and B (planted faults every measure must catch):
  glints   every component's pixels over 2 scaled by 0.8 (peak and integrated ratios must fall)
  hue      red x 1.25 where the largest channel is over 0.5 in the left half (hue distances must rise)
  rims     Y in the 1-4 px ring around Y > 4 scaled by 0.85 (the first ring must read darker)
  ground   +0.001 on the darkest 256 px corner tile (the ground line must move)

    python -I auditctl.py <master> <x> <y> <size> <out dir>
"""
import pathlib
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)
src, x, y, s, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), pathlib.Path(sys.argv[5])
out.mkdir(parents=True, exist_ok=True)
a = np.asarray(tifffile.memmap(src, mode='r')[y:y + s, x:x + s]).astype(np.float32)
tifffile.imwrite(out / 'A.tiff', a)
tifffile.imwrite(out / 'A2.tiff', a.copy())
b = a.copy()
ya = a @ LUMA
b[ya > 2] *= 0.8
left = np.zeros(ya.shape, bool)
left[:, : s // 2] = True
m = (a.max(-1) > 0.5) & left
b[m, 0] *= 1.25
f = ya > 4
d = ndi.distance_transform_edt(~f)
ring = (d >= 1) & (d < 4)
b[ring] *= 0.85
corners = {(0, 0): ya[:256, :256], (0, s - 256): ya[:256, -256:], (s - 256, 0): ya[-256:, :256],
           (s - 256, s - 256): ya[-256:, -256:]}
cy, cx = min(corners, key=lambda k: np.percentile(corners[k], 99.9))
b[cy:cy + 256, cx:cx + 256] += 0.001
tifffile.imwrite(out / 'B.tiff', b)
print('planted: glint px', int((ya > 2).sum()), 'hue px', int(m.sum()), 'ring px', int(ring.sum()),
      'ground tile at', (cx, cy), 'p99.9', float(np.percentile(corners[(cy, cx)], 99.9)))
