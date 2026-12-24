"""Shows the planes that raws.py kept, on the master's grid, upright, beside the master.

    python -B sheet.py scan <animal> <place> <planes> <out.png> [half] [times] [columns]    green of shot 1, one gain for all planes; the number of the plane on each
    python -B sheet.py colour <animal> <place> <planes> <out.png> [half] [times] [columns]  all four shots, camera colour to sRGB as the program's log gives it
"""
import sys

import cv2
import numpy as np

import look
import raws
from raws import C, EDGE, G, HALF, PLACES, W, Stack  # noqa: F401

WB = np.array([1.7842, 1., 2.5732])
XC = np.array([[.8200, -.2976, -.0719], [-.4296, 1.2053, .2532], [-.0429, .1282, .5774]])
SX = np.array([[.4124564, .3575761, .1804375], [.2126729, .7151522, .0721750], [.0193339, .1191920, .9503041]])
M = XC @ SX
M = np.linalg.inv(M / M.sum(1, keepdims=True))          # white-balanced camera colour to linear sRGB
FULL = 15360 - 512


def mosaic(S, a, i, m, place):
    """Shot m's window (black off) and the active photosite of its first sample."""
    _, n, _ = S.files(i, [m])[0]
    v = np.load(G / 'raw' / a / ('f%06d.npz' % n))[place].astype(np.float32) - 512
    x, y = raws.corner(S, i, PLACES[a][place])
    return v, x - 2, y - 2


def green(v, x0, y0):
    """One shot: green measured or the mean of its four neighbours."""
    h, w = v.shape
    yy, xx = np.mgrid[0:h, 0:w]
    g = ((xx + x0 + yy + y0) % 2 == 1).astype(np.float32)
    k = np.array([[0, .25, 0], [.25, 0, .25], [0, .25, 0]], np.float32)
    return np.where(g > 0, v, cv2.filter2D(v * g, -1, k, borderType=cv2.BORDER_REFLECT_101))


def four(S, a, i, place):
    """All four shots: red, green, blue measured at every photosite of shot 1."""
    acc, cnt = None, None
    for m in (1, 2, 3, 4):
        v, x0, y0 = mosaic(S, a, i, m, place)
        ox, oy, gain = (0, 0, 1.) if m == 1 else (*S.G[i]['members'][m - 2]['offset'], S.G[i]['members'][m - 2]['gain'])
        h, w = v.shape
        if acc is None:
            acc, cnt = np.zeros((h - 4, w - 4, 3), np.float32), np.zeros((h - 4, w - 4, 3), np.float32)
        u = v[2 + oy:h - 2 + oy, 2 + ox:w - 2 + ox] / gain
        yy, xx = np.mgrid[2 + oy + y0:h - 2 + oy + y0, 2 + ox + x0:w - 2 + ox + x0]
        c = np.where((xx + yy) % 2 == 1, 1, np.where(yy % 2 == 0, 0, 2))
        for q in range(3):
            acc[..., q] += u * (c == q)
            cnt[..., q] += c == q
    assert (cnt >= 1).all()
    return acc / cnt, x0 + 2, y0 + 2


def to_master(S, i, img, x0, y0, place_xy, half):
    """Catmull-Rom like cubic pull on the master's grid, then upright, 2 half square."""
    ux, uy = place_xy
    y, x = np.mgrid[ux - half:ux + half, W - 1 - uy - half + 1:W - 1 - uy + half + 1]
    z = S.at(i, x + 1j * y)
    r = cv2.remap(img, (z.real - x0).astype(np.float32), (z.imag - y0).astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101)
    return np.rot90(r)


def plane_green(S, a, i, place, half):
    v, x0, y0 = mosaic(S, a, i, 1, place)
    return to_master(S, i, green(v, x0, y0), x0, y0, PLACES[a][place], half) / FULL


def plane_rgb(S, a, i, place, half):
    v, x0, y0 = four(S, a, i, place)
    return to_master(S, i, v, x0, y0, PLACES[a][place], half) / FULL * WB @ M.T


def tile(v, gain, t, text):
    u = look.show(v, gain)
    u = np.dstack([u] * 3) if u.ndim == 2 else u[..., ::-1]
    u = cv2.resize(u, None, fx=t, fy=t, interpolation=cv2.INTER_NEAREST).copy()
    cv2.putText(u, text, (4, 13), 0, .45, (0, 0, 0), 3, cv2.LINE_AA)
    cv2.putText(u, text, (4, 13), 0, .45, (255, 255, 255), 1, cv2.LINE_AA)
    return np.pad(u, ((1, 1), (1, 1), (0, 0)), constant_values=90)


def main():
    kind, a, place, t, out = sys.argv[1:6]
    half, times, cols = (int(v) for v in (sys.argv[6:9] + ['100', '2', '6'][len(sys.argv[6:9]):]))
    S = Stack(a)
    ps = raws.planes(t)
    v = [(plane_green if kind == 'scan' else plane_rgb)(S, a, i, place, half) for i in ps]
    arms = {'cy': ('ci', 'cf'), 'be': ('bi', 'bf')}[a]
    ma = [look.crop(look.path(q), *PLACES[a][place], half) for q in arms]
    if kind == 'scan':
        ma = [q[..., 1] for q in ma]
    zone = np.s_[:, half - 20:half + 20, half - 20:half + 20]          # the gain is set on the 40 px round the place, in the plane where they are darkest
    gain = .5 / np.median(np.stack(v)[zone].reshape(len(v), -1), 1).min()
    ratio = float(np.median(np.median(np.stack(v), 0)) / np.median(ma[0]))
    tiles = [tile(q, gain * (ratio if kind == 'scan' else 1), times, n) for q, n in zip(ma, arms)] + [tile(q, gain, times, str(i)) for q, i in zip(v, ps)]
    while len(tiles) % cols:
        tiles.append(np.zeros_like(tiles[0]))
    cv2.imwrite(out, np.vstack([np.hstack(tiles[r:r + cols]) for r in range(0, len(tiles), cols)]))
    print(place, 'gain %.1f, master shown at %.2f of its own scale' % (gain, ratio))


if __name__ == '__main__':
    main()
