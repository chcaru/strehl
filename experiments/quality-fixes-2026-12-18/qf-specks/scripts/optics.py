"""qf-specks: how much of a point of light's peak its neighbours must see (the bound the speck test rests on).

    python -I optics.py <out txt>

An aberration-free lens gives the smallest spot there is; real optics only widen it. The spot is the Airy pattern
at the working aperture, averaged over a photosite 3.76 um wide (full fill, which understates the spread of light).
The point of light is one narrow band of colour at the short end of each filter, so only sites of its own colour are
counted as witnesses: the worst case for telling a glint from a speck.

For a point at every place d within a photosite's reach, where a site at the origin is the brightest of its colour:
  own       the largest of its eight nearest same-colour sites in the SAME frame
  group     the largest same-colour site within 2 photosites of the same scene point in the other three shots
  another   the largest same-colour site in ANOTHER plane's frame, at the worst registration there is (single shots)
each over the site's own reading; the smallest value over d is the bound: a point of light cannot show less.
"""
import sys
import numpy as np
from scipy.special import j1
from scipy.ndimage import uniform_filter, map_coordinates

PITCH, STEP, HALF = 3.76, 0.05, 6.0
SEQ = [(0, 0), (1, 0), (1, -1), (0, -1)]                # (sy, sx): member m's site q sees member 0's q + s
ax = np.arange(-HALF, HALF + STEP / 2, STEP)
X, Y = np.meshgrid(ax, ax)


def spot(n, lam):
    v = np.pi * np.hypot(X, Y) * PITCH / (lam * n)
    a = np.where(v < 1e-9, 1.0, 2 * j1(np.maximum(v, 1e-9)) / np.maximum(v, 1e-9)) ** 2
    k = int(round(1 / STEP))
    return uniform_filter(a, k, mode='nearest')


def bound(E, green, jitter):
    def at(dx, dy):
        return map_coordinates(E, [[(dy + HALF) / STEP], [(dx + HALF) / STEP]], order=1)[0]
    # same-colour offsets from a site: every (2i, 2j), and for green also the other green (odd, odd)
    lat = [(2 * i, 2 * j) for i in range(-3, 4) for j in range(-3, 4)]
    if green:
        lat += [(2 * i + 1, 2 * j + 1) for i in range(-3, 3) for j in range(-3, 3)]
    near = sorted((p for p in lat if p != (0, 0)), key=lambda p: p[0] ** 2 + p[1] ** 2)[:8]
    own, grp = 9.0, 9.0
    ds = np.arange(-1, 1.001, 0.1)
    for dx in ds:
        for dy in ds:
            me = at(dx, dy)
            nb = max(at(dx + a, dy + b) for a, b in near)
            if nb >= me:                                # another site of this frame is the brightest
                continue
            own = min(own, nb / me)
            for m in range(4):                          # the speck sits in member m
                best = 0.0
                for n in range(4):
                    if n == m:
                        continue
                    # the scene point under member m's site seen from member n: its sites are offset by s_n - s_m
                    oy, ox = SEQ[n][0] - SEQ[m][0], SEQ[n][1] - SEQ[m][1]
                    w = [at(dx + a + ox, dy + b + oy) for a, b in lat if abs(a + ox) <= 2 and abs(b + oy) <= 2]
                    best = max(best, max(w))
                grp = min(grp, best / me)
    # single shots: another frame's lattice at any registration; the point sits as far from every site as it can
    worst = 9.0
    for rx in np.arange(0, 2.001, 0.1):
        for ry in np.arange(0, 2.001, 0.1):
            worst = min(worst, max(at(a + rx, b + ry) for a, b in lat if abs(a) <= 4 and abs(b) <= 4))
    return own, grp, worst / at(0, 0)


L = ['PSF: Airy over a 3.76 um photosite; smallest share of the peak a witness must see']
for n, what in ((11.8, 'wide open at the close-up (the smallest working number used)'), (13.1, 'wide open, measured on this camera and lens'),
                (18.5, 'f/8 (13.1 x 8 / 5.66)')):
    for c, lam in (('red', 0.59), ('green', 0.50), ('blue', 0.44)):
        o, g, w = bound(spot(n, lam), c == 'green', 0)
        L.append('N %4.1f %-5s %.2f um: own frame %.3f, the other three shots %.3f, one frame of another plane at the worst registration %.3f   (%s)' % (n, c, lam, o, g, w, what))
print('\n'.join(L))
open(sys.argv[1], 'w', newline='\n').write('\n'.join(L) + '\n')
