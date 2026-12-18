"""qh-ux: crop screenshots for the record. python -I crop.py SRC.png OUT.png X Y W H  (no resampling)."""
import sys

from PIL import Image

src, out, x, y, w, h = sys.argv[1], sys.argv[2], *map(int, sys.argv[3:7])
im = Image.open(src).convert('RGB')
im.crop((x, y, x + w, y + h)).save(out, optimize=True)
print(out, 'origin', x, y, 'size', w, h)
