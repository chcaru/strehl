"""The product's ground key as a matte: luminance of the key-on export over the key-off export (linear)."""
import numpy as np
import tifffile
import rl


class Matte:
    def __init__(self, key_on, key_off):
        self.on = tifffile.memmap(str(key_on), mode='r')
        self.off = tifffile.memmap(str(key_off), mode='r')

    def rows(self, y0, y1, x0=0, x1=None):
        a = rl.srgb_decode(np.asarray(self.on[y0:y1, x0:x1], np.float32) / 65535.0)
        b = rl.srgb_decode(np.asarray(self.off[y0:y1, x0:x1], np.float32) / 65535.0)
        ya, yb = rl.luma(a), rl.luma(b)
        with np.errstate(divide='ignore', invalid='ignore'):
            m = np.where(yb > 1e-7, ya / yb, np.where(ya > 0, 1.0, 0.0))
        return np.clip(m, 0, 1).astype(np.float32)


class Ones:
    def __init__(self, W):
        self.W = W

    def rows(self, y0, y1, x0=0, x1=None):
        x1 = self.W if x1 is None else x1
        return np.ones((y1 - y0, x1 - x0), np.float32)
