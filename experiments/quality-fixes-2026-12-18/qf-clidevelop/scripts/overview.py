"""qf-clidevelop: a box-downscaled overview of an HDR AVIF export (orientation only), with a grid every 512 px.

    python -I overview.py <in.avif> <out.png> <factor> <T>

The transform is pairs.py's (T1 normal, T2 +4 stops, T3 -2 stops, T4 +2 stops); the grid lines are drawn every
512 export pixels and labelled nowhere: line k is at k x 512.
"""
import pathlib
import sys

import imagecodecs
import numpy as np
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from pairs_lib import show  # noqa: E402

src, out, f, t = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
a = imagecodecs.avif_decode(pathlib.Path(src).read_bytes())
h, w = a.shape[0] // f * f, a.shape[1] // f * f
v = show(a[:h, :w, :3], t)
v = v.reshape(h // f, f, w // f, f, 3).mean((1, 3))
img = (v * 255 + 0.5).astype(np.uint8)
for k in range(0, w, 512):
    img[:, k // f] = [255, 0, 0]
for k in range(0, h, 512):
    img[k // f, :] = [255, 0, 0]
Image.fromarray(img).save(out)
print(out, img.shape)
