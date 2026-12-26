"""Q, added after S had shown a grid of 2 px: in every tile of 16 px, the mean step at the even gaps (between two blocks of 2 px) over the
mean step at the odd gaps (inside them). A picture without the grid has as many tiles one way as the other.

    python quad.py <name> [...]        names as in scan.py; writes <name>-quad.npz: E, O [tile y, tile x], upright and level gaps together

Printed: tiles with 3 codes or more of mean step, of them the share with E > 1.5 O (even), O > 1.5 E (odd: chance), and the whole ratio by
strength of the step and by the brightest px of the 48 px round it."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'scripts'))
import mat                                                                                                                      # noqa: E402

import numpy as np                                                                                                              # noqa: E402

import scan                                                                                                                     # noqa: E402

T = 1024


def tiles(p, x0, y0):
    """p starts at master px x0, y0, both whole multiples of 16, with one px more at the left and top."""
    h, w = (p.shape[0] - 1) // 16, (p.shape[1] - 1) // 16
    p = p[:h * 16 + 1, :w * 16 + 1]
    a = np.abs(np.diff(p, axis=1))[1:].max(2)                # gap before each px: even px first
    b = np.abs(np.diff(p, axis=0))[:, 1:].max(2)
    t = lambda q: q.reshape(h, 16, w, 16).mean((1, 3))       # noqa: E731
    X, Y = np.arange(w * 16) % 2 == 0, (np.arange(h * 16) % 2 == 0)[:, None]
    return t(a * X + b * Y), t(a * ~X + b * ~Y), p[1:, 1:].max(2).reshape(h, 16, w, 16).max((1, 3)), t(p[1:, 1:].mean(2))


def run(name):
    crop, (X, Y), (W, H) = scan.source(name)
    ax, ay = -X % 16 or 16, -Y % 16 or 16                    # first px of the picture on the master's grid of 16, with one before it
    nx, ny = (W - ax) // 16, (H - ay) // 16
    A = [np.zeros((ny, nx), 'f4') for _ in range(4)]
    for j in range(0, ny, T // 16):
        for i in range(0, nx, T // 16):
            w, h = min(T // 16, nx - i), min(T // 16, ny - j)
            p = crop(ax + i * 16 - 1, ay + j * 16 - 1, w * 16 + 1, h * 16 + 1)
            for q, t in zip(A, tiles(p, 0, 0)):
                q[j:j + h, i:i + w] = t
    E, O, top, lev = A
    np.savez(scan.OUT / (name + '-quad.npz'), E=E, O=O, top=top, level=lev, corner=(X + ax, Y + ay))
    from scipy import ndimage as nd
    near = nd.maximum_filter(top, 3)
    k = (E + O) / 2 >= 3
    s = '%-20s busy tiles %6d (%.0f %% of lit): even %.2f %%, odd %.2f %%, E/O %.3f |' % (
        name, k.sum(), 100 * k.sum() / max((lev > 8).sum(), 1), 100 * (E > 1.5 * O)[k].mean(), 100 * (O > 1.5 * E)[k].mean(), E[k].sum() / O[k].sum())
    for a, b in ((3, 5), (5, 8), (8, 14), (14, 99)):
        m = ((E + O) / 2 >= a) & ((E + O) / 2 < b)
        s += ' step %d+ %.3f' % (a, E[m].sum() / max(O[m].sum(), 1e-9))
    s += ' |'
    for a, b in ((0, 120), (120, 200), (200, 254), (254, 999)):
        m = k & (near >= a) & (near < b)
        s += ' top %d+ n %d %.3f' % (a, m.sum(), E[m].sum() / max(O[m].sum(), 1e-9))
    print(s, flush=True)


if __name__ == '__main__':
    mat.guard()
    for n in sys.argv[1:]:
        run(n)
