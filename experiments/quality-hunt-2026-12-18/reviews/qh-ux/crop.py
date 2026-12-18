"""Crop a screenshot without resampling. python -I crop.py SRC DST X Y W H"""
import sys
from PIL import Image

src, dst, x, y, w, h = sys.argv[1], sys.argv[2], *map(int, sys.argv[3:7])
Image.open(src).crop((x, y, x + w, y + h)).save(dst, optimize=True)
print(dst, (x, y, w, h))
