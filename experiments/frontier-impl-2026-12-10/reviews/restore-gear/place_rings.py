"""Review of lane restore-gear, beetle pass: the masters' ring power at one place (the lane's picture origin),
the 512 px tile at (x, y), stack against stack, and the shift of each master against the first by phase
correlation (so a reader can tell drift from blur).

  python place_rings.py <x> <y> <tag> <tag> ...
"""
import sys

import numpy as np
import tifffile

sys.path.insert(0, __import__('pathlib').Path(__file__).resolve().parent.as_posix())
from frames import phase_shift  # noqa: E402
from measure import OUT  # noqa: E402

T = 512
f = np.fft.fftfreq(T)
FR = np.hypot(f[:, None], f[None, :])
H = np.outer(np.hanning(T), np.hanning(T)).astype(np.float32)
RINGS = [(FR >= lo) & (FR < hi) for lo, hi in ((0.05, 0.15), (0.15, 0.25), (0.25, 0.35))]


def main(x, y, tags):
    tiles = []
    for t in tags:
        m = tifffile.memmap(str(OUT / t / 'master.tiff'))
        tiles.append(np.asarray(m[y:y + T, x:x + T, 1], np.float32))
    p0 = None
    for t, a in zip(tags, tiles):
        mu = float(a.mean())
        p = np.abs(np.fft.fft2((a - mu) * H)) ** 2
        r = np.array([float(p[k].sum()) / mu ** 2 for k in RINGS])
        if p0 is None:
            p0 = r
        sx, sy = phase_shift((a - mu) * H, (tiles[0] - tiles[0].mean()) * H)
        print('%-8s ring amplitude over %s: %s; shift %+.2f %+.2f px' % (
            t, tags[0], ' '.join('%.3f' % v for v in np.sqrt(r / p0)), sx, sy))


if __name__ == '__main__':
    main(int(sys.argv[1]), int(sys.argv[2]), sys.argv[3:])
