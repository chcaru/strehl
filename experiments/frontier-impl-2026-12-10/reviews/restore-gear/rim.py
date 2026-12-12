"""Review of lane restore-gear, third pass: the dark rim outside the subject's outline in one 400 px window, the
lane's round 5 measure (`findplace.py`'s band): the base's subject mask (luma over 0.08 of its 99th percentile,
holes under 4 px closed), the band 1-6 px outside it; per band pixel (arm - base) over the local subject level
(15 px mean inside). Prints band pixels, the count darkened by more than 5 %, and the 1st percentile.

  python rim.py <y> <x> <base tag> <arm tag> [<base tag> <arm tag> ...]
"""
import sys

import numpy as np
import tifffile
from scipy.ndimage import binary_dilation, binary_erosion, uniform_filter

sys.path.insert(0, __import__('pathlib').Path(__file__).resolve().parent.as_posix())
from measure import GROUND_FRAC, OUT  # noqa: E402

PX = 400
PAD = 64


def window(tag, y, x):
    m = tifffile.memmap(str(OUT / tag / 'master.tiff'))
    return np.asarray(m[y - PAD:y + PX + PAD, x - PAD:x + PX + PAD, :3], np.float32).mean(2)


def top(tag):
    m = tifffile.memmap(str(OUT / tag / 'master.tiff'))
    return float(np.percentile(np.asarray(m[::4, ::4, :3], np.float32).mean(2), 99))


def main(y, x, pairs):
    for i in range(0, len(pairs), 2):
        b, a = pairs[i], pairs[i + 1]
        U = window(b, y, x)
        s = U > GROUND_FRAC * top(b)
        s = binary_erosion(binary_dilation(s, iterations=4), iterations=4)
        band = binary_dilation(s, iterations=6) & ~binary_dilation(s, iterations=1)
        lvl = uniform_filter(np.where(s, U, 0), 15) / np.maximum(uniform_filter(s.astype(np.float32), 15), 1e-6)
        d = (window(a, y, x) - U) / np.maximum(lvl, 1e-6)
        core = np.zeros_like(band)
        core[PAD:PAD + PX, PAD:PAD + PX] = True
        v = d[band & core]
        print('%s over %s at y %d x %d: %d band pixels, %d darkened > 5 %%, 1st percentile %.3f' % (
            a, b, y, x, v.size, int((v < -0.05).sum()), float(np.percentile(v, 1))))


if __name__ == '__main__':
    main(int(sys.argv[1]), int(sys.argv[2]), sys.argv[3:])
