"""Small previews of the owner's finished pictures (read only), to name the subjects.

  python -I peek.py <out dir> <result.tiff> ...
"""
import pathlib
import sys

import numpy as np
import tifffile
from PIL import Image

out = pathlib.Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
for p in sys.argv[2:]:
    p = pathlib.Path(p)
    a = tifffile.imread(str(p))
    print(p.parent.name, a.shape, a.dtype, flush=True)
    a = a[..., :3]
    if a.dtype == np.uint16:
        a = (a / 257).astype(np.uint8)
    im = Image.fromarray(a)
    im.thumbnail((1200, 1200))
    im.save(out / (p.parent.name + '.jpg'), quality=90)
    del a
