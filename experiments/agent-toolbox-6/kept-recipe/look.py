"""One native crop of 300 px round the place that differs most: python -B look.py. Left to right: the pit cure alone, Python's mix, the
engine's from data, and the difference between the last two, 257 times (one step of 65,535 is one step of 255)."""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard                                                                 # noqa: E402
memguard.limit(2.5)
import pathlib                                                                  # noqa: E402
import numpy as np, tifffile                                                    # noqa: E401,E402
from PIL import Image                                                           # noqa: E402
G = pathlib.Path('G:/strehl-work/tb-kept-recipe/given'); HERE = pathlib.Path(__file__).resolve().parent
a, b, c = (tifffile.imread(G / f'{n}.tif') for n in ('no-layer', 'python', 'kept'))
d = np.abs(b.astype(np.int32) - c).max(2); y, x = np.unravel_index(d.argmax(), d.shape)
y, x = (int(np.clip(v - 150, 0, 2048 - 300)) for v in (y, x)); s = np.s_[y:y + 300, x:x + 300]
eight = lambda v: np.rint(v[s] / 257.).astype(np.uint8)
row = np.concatenate([eight(a), eight(b), eight(c), np.repeat(np.minimum(d[s], 255)[..., None], 3, 2).astype(np.uint8)], 1)
Image.fromarray(row).save(HERE / 'look.png'); print('crop at row', y, 'column', x, row.shape)
