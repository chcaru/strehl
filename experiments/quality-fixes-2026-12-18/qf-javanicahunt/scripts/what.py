"""What the finished picture holds at a hazy spot: the plane that is sharp there, the plane the depth map names, or the darkest of all planes.

    python what.py <raw folder> <size of the spot in px> <x,y> [<x,y> ...]
Each spot must lie in one of the raw crops (raws.py). Light is compared in the raws' unit: the master is divided by one factor for each
colour, fitted where the crop's blocks hold their texture. Detail = blur 1 less blur 4 (half-size px). "Amount" is the master's detail
projected on that plane's detail (1 = all of it there, 0 = none); it needs no noise correction.
"""
import pathlib
import sys

import cv2
import numpy as np
import tifffile

R = pathlib.Path(sys.argv[1])
F = pathlib.Path('C:/strehl-scratch/impl/qf-javanicafinish/runs/p1')
z, H = np.load(R / 'crops.npz'), np.load(R / 'haze.npz')
C, planes, places = z['base'], z['planes'], z['places']
o = np.argsort(planes)
m = tifffile.memmap(F / 'master.tiff', mode='r')
D = tifffile.imread(F / 'result.depth.tif', key=0)
G = lambda q, s: cv2.GaussianBlur(q, (0, 0), s)  # noqa: E731
det = lambda q: G(q, 1) - G(q, 4)  # noqa: E731
r = None


def half(x0, y0, n):
    return np.asarray(m[2 * y0:2 * (y0 + n), 2 * x0:2 * (x0 + n), :3], np.float32).reshape(n, 2, n, 2, 3).mean((1, 3))


rat = []
for i, (x, y) in enumerate(places):
    x0, y0 = min(max(x // 2 - 64, 0), 4752 - 128), min(max(y // 2 - 64, 0), 3168 - 128)
    M = half(x0, y0, 128)
    by, bx = (y0 + 63) // 32, (x0 + 63) // 32
    if by >= H['b'].shape[0] or bx >= H['b'].shape[1] or not H['tex'][by, bx] or H['veil'][by, bx]:
        continue
    s = np.s_[by * 32 - y0:by * 32 - y0 + 32, bx * 32 - x0:bx * 32 - x0 + 32]
    if by * 32 < y0 or bx * 32 < x0 or s[0].stop > 128 or s[1].stop > 128:
        continue
    rat.append(M[s].mean((0, 1)) / C[o[H['b'][by, bx]], :, i][:, s[0], s[1]].astype(np.float32).mean((0, 1, 2)))
rat = np.array(rat)
r = np.median(rat, 0)
print('master per DN, R G B', r, 'from', len(rat), 'crops, spread', np.round(np.percentile(rat / r, (25, 75), 0), 2).tolist())

n = int(sys.argv[2]) // 2
for a in sys.argv[3:]:
    x, y = (int(v) for v in a.split(','))
    X, Y = x // 2 - n // 2, y // 2 - n // 2
    for i, (px, py) in enumerate(places):
        x0, y0 = min(max(px // 2 - 64, 0), 4752 - 128), min(max(py // 2 - 64, 0), 3168 - 128)
        if x0 <= X and y0 <= Y and X + n <= x0 + 128 and Y + n <= y0 + 128:
            break
    else:
        print(a, 'in no crop')
        continue
    s = np.s_[Y - y0:Y - y0 + n, X - x0:X - x0 + n]
    A = C[o][:, :, i].astype(np.float32)
    M = half(x0, y0, 128) / r
    dm = det(M[..., 1])[s]
    d0, d1 = (np.stack([det(q[..., 1])[s] for q in A[:, h]]) for h in (0, 1))
    T = np.maximum((d0 * d1).mean((1, 2)), 0)
    S = np.convolve(T, np.ones(3) / 3, 'same')
    b = int(S[1:-1].argmax()) + 1
    amt = ((d0 + d1) / 2 * dm).mean((1, 2)) / np.maximum(T, 1e-6)
    lit = A.mean(1)[:, s[0], s[1]].mean((1, 2))
    mn = np.sort(np.stack([G(q, 2) for q in A.mean(1)]), 0)
    M2 = G(M, 2)[s].mean((0, 1))
    k = int(np.median(D[(Y * 2) // 16:(Y + n) * 2 // 16, (X * 2) // 16:(X + n) * 2 // 16]))
    c = lambda v: '/'.join('%.1f' % q for q in v)  # noqa: E731
    print(f'\n({x},{y}) {2 * n} px: sharpest plane {b}, detail there {T[b] ** .5:.2f} DN rms, map says {k}, detail there {T[min(k, len(T) - 1)] ** .5:.2f}; finish {dm.std():.2f} DN')
    print('  amount of the sharp plane in the finish %.2f; of the map\'s plane %.2f' % (amt[b], amt[min(k, len(T) - 1)]))
    print('  light R/G/B in DN: finish', c(M2), '| sharp plane', c(lit[b]), '| map\'s plane', c(lit[min(k, len(T) - 1)]),
          '| darkest plane at each pixel', c(mn[0][s].mean((0, 1))), '| middle', c(np.median(lit, 0)), '| brightest', c(lit.max(0)))
    print('  detail by plane, every 6th:', ' '.join('%.1f' % (v ** .5) for v in S[::6]))
    print('  green light by plane, every 6th:', ' '.join('%.0f' % v for v in lit[::6, 1]))
