"""python pairs.py OUT.png BEFORE.avif AFTER.avif x,y [x,y ...] [size=48] [scale=8] [white=203]
One row per place: before left, after right, the same pixels and the same display transform (finished.py's)."""
import sys
import numpy as np
from PIL import Image
from finished import cut, load
o = dict(a.split('=') for a in sys.argv[4:] if '=' in a)
at = [tuple(int(v) for v in a.split(',')) for a in sys.argv[4:] if '=' not in a]
n, k, w = int(o.get('size', 48)), int(o.get('scale', 8)), float(o.get('white', 203))
ims = [load(f) for f in sys.argv[2:4]]
Image.fromarray(np.concatenate([np.concatenate([cut(i, x, y, n, k, w) for i in ims], 1) for x, y in at], 0)).save(sys.argv[1])
