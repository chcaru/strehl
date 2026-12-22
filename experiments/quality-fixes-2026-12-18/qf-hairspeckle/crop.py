"""Native crops with one display transform per sheet; nearest-neighbour enlargement only.

    python crop.py OUT.png [size=400] [scale=1] [white=1.0] [cols=files|places] x,y [x,y ...] FILE [FILE ...]

x,y is the crop's top left corner in full-size pixels (masters and full-size exports), scaled for a Web export.
Rows are places, columns are files. A master (float TIFF, linear BT.709) shows value / white; a finished AVIF (Rec.2020,
PQ) shows nits / (203 * white) turned to BT.709. Both are then clipped at 0 and 1 and sRGB coded.
"""
import pathlib
import sys

import imagecodecs
import numpy as np
import tifffile
from PIL import Image

M709 = np.array([[1.6605, -0.5876, -0.0728], [-0.1246, 1.1329, -0.0083], [-0.0182, -0.1006, 1.1187]], np.float32)
m1, m2, c1, c2, c3 = 2610 / 16384, 2523 / 4096 * 128, 3424 / 4096, 2413 / 4096 * 32, 2392 / 4096 * 32
W = 9504


class Picture:
    """Linear BT.709, 1.0 = display white (master: reference white; finished: 203 nits)."""

    def __init__(self, path):
        self.web = 1.0
        if str(path).lower().endswith('.avif'):
            self.a = imagecodecs.avif_decode(pathlib.Path(path).read_bytes())
            p = np.power(np.arange(1024) / 1023.0, 1 / m2)
            self.lut = (10000 / 203 * np.power(np.maximum(p - c1, 0) / (c2 - c3 * p), 1 / m1)).astype(np.float32)
            self.web = self.a.shape[1] / W
        else:
            self.a, self.lut = tifffile.memmap(path, mode='r'), None

    def cut(self, x, y, w, h):
        x, y = int(round(x * self.web)), int(round(y * self.web))
        c = np.asarray(self.a[y:y + h, x:x + w, :3])
        return self.lut[c] @ M709.T if self.lut is not None else np.nan_to_num(c.astype(np.float32))


def code(v, white=1.0):
    v = np.clip(v / white, 0, 1)
    return (np.where(v <= .0031308, 12.92 * v, 1.055 * np.power(v, 1 / 2.4) - .055) * 255 + .5).astype(np.uint8)


if __name__ == '__main__':
    o = dict(a.split('=', 1) for a in sys.argv[2:] if '=' in a)
    rest = [a for a in sys.argv[2:] if '=' not in a]
    at = [tuple(int(v) for v in a.split(',')) for a in rest if not a.lower().endswith(('.tiff', '.avif'))]
    pics = [Picture(a) for a in rest if a.lower().endswith(('.tiff', '.avif'))]
    n, k, white = int(o.get('size', 400)), int(o.get('scale', 1)), float(o.get('white', 1))
    rows = [np.concatenate([np.pad(code(p.cut(x, y, n, n), white).repeat(k, 0).repeat(k, 1),
                                   ((0, 4), (0, 4), (0, 0)), constant_values=128) for p in pics], 1) for x, y in at]
    Image.fromarray(np.concatenate(rows, int(o.get('across', 0)))).save(sys.argv[1])
