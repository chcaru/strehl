"""Review of step-thin: T2 / T3 of several arms against one reference at named 64 px tiles.

  python -I probe.py <W tag> <roi> <y,x;y,x;...> <arm tag> [<arm tag> ...]
"""
import sys

import numpy as np

sys.path.insert(0, __import__('pathlib').Path(__file__).resolve().parent.as_posix())
from small_tiles import FX, FY, M2, M3, S, geom, load, spec  # noqa: E402
import tiles as TL  # noqa: E402


def main(wtag, roi, where, arms):
    roi = int(roi)
    pts = [tuple(int(v) for v in p.split(',')) for p in where.split(';')]
    W = load(wtag, roi)
    Wg = W[..., 1].astype(np.float64)
    print('tiles', pts)
    for tag in arms:
        X = load(tag, roi)
        g = geom(W, X)
        Xg = X[..., 1].astype(np.float64)
        out = []
        for y, x in pts:
            sy, sx = TL.shift_at(g, y + S / 2, x + S / 2)
            iy, ix = int(round(sy)), int(round(sx))
            F = spec(Wg[y:y + S, x:x + S])
            FXs = spec(Xg[y + iy:y + iy + S, x + ix:x + ix + S]) * np.exp(2j * np.pi * (FY * (sy - iy) + FX * (sx - ix)))
            C = (F * np.conj(FXs)).real
            out.append('%.2f/%.2f' % (C[M2].sum() / np.sum(np.abs(F[M2]) ** 2), C[M3].sum() / np.sum(np.abs(F[M3]) ** 2)))
        print('%-9s geom %.2f  T2/T3: %s' % (tag, g['rms'], '  '.join(out)))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:])
