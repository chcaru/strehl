"""Orientation thumbnails of the owner's Web exports (read only). python -I thumbs.py <out_dir> <avif>..."""
import pathlib
import sys

import pillow_avif  # noqa: F401
from PIL import Image

out = pathlib.Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
for p in sys.argv[2:]:
    im = Image.open(p)
    print(p, im.mode, im.size, im.info.keys())
    im = im.convert('RGB')
    im.thumbnail((900, 900))
    im.save(out / (pathlib.Path(p).stem + '.png'))
