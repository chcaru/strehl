"""Lane step0-analysis: the owner's Web size (rule 57's export size), the close-up against the whole-body picture.

    python -I web.py <crop config json> <cx> <cy> <out png>

The owner's Web preset is 2 546 px wide for the whole picture (c4-pair.md, section 7). At that size the 1x picture is
reduced 9 504 / 2 546 = 3.73 times; the close-up, at the same subject scale, m x 3.73 times. Both finished pictures
(`result.tiff`, the product's own tone) are cut around the close-up point (cx, cy): the 1x picture is first brought
onto the close-up's grid (Lanczos, through the fitted similarity, as the crops), then both are reduced to the Web
scale with PIL's Lanczos (area-correct on reduction). Panels 384 px of the Web picture.
"""
import json
import pathlib
import sys

import numpy as np
import tifffile
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import crops as K  # noqa: E402

cfg = json.loads(pathlib.Path(sys.argv[1]).read_text())
cx, cy = int(sys.argv[2]), int(sys.argv[3])
o = cfg['others'][0]
M = np.asarray(o['M_ref_to_this'])
m = 1.0 / abs(np.linalg.det(M[:, :2])) ** 0.5
web = 2546.0 / 9504.0
P = 384
size = int(round(P / (web / m)))
ref = tifffile.imread(cfg['ref']['photo']).astype(np.float32)
oth = tifffile.imread(o['photo']).astype(np.float32)
x0, y0 = cx - size // 2, cy - size // 2
assert x0 >= 0 and y0 >= 0 and x0 + size <= ref.shape[1] and y0 + size <= ref.shape[0], (x0, y0, size)
a = ref[y0:y0 + size, x0:x0 + size]
b = K.bring(oth, M, cy, cx, size)
scale = 255.0 / 65535.0
panels = []
for p, lab in ((a, 'close-up at Web size'), (b, '1x (F1) at Web size')):
    chans = [np.asarray(Image.fromarray(np.ascontiguousarray(p[..., c] * scale), mode='F').resize((P, P), Image.LANCZOS))
             for c in range(3)]
    q = np.clip(np.stack(chans, -1) + 0.5, 0, 255).astype(np.uint8)
    panels.append(K.label(q, lab))
sep = np.full((P, 4, 3), 255, np.uint8)
Image.fromarray(np.concatenate([panels[0], sep, panels[1]], 1)).save(sys.argv[4])
print('m %.4f; close-up region %d px at (%d, %d) reduced to %d px (x %.4f)' % (m, size, x0, y0, P, P / size))
