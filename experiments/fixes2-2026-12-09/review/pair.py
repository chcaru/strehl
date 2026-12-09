"""Review lane: two of crops.py's panels side by side at native scale (A main | B main by default).

  python pair.py <crops.py png> [left index] [right index]   (0 A off, 1 A main, 2 B off, 3 B main)
"""
import pathlib
import sys

import numpy as np
from PIL import Image

src = pathlib.Path(sys.argv[1])
left, right = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (1, 3)
a = np.asarray(Image.open(src))
S = 400
panel = lambda i: a[:, i * (S + 6):i * (S + 6) + S]
gap = np.full((S, 6, 3), 255, np.uint8)
out = src.with_name(src.stem.split('-a-off')[0] + f'-pair-{left}-{right}.png')
Image.fromarray(np.concatenate([panel(left), gap, panel(right)], axis=1)).save(out)
print(out)
