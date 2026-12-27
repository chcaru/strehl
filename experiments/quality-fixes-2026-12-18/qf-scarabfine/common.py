"""Shared by this lane: the guard, the kept windows (read only), the two sharp shots of every cell, and the measure.

Light is in sensor steps (DN) above black, in the camera's own colours, upright, green unless said. The measure works in
`steady` light, where the noise of one photosite is 1 everywhere."""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard                                                                 # noqa: E402
if not getattr(memguard.limit, "job", None):
    memguard.limit(4)
import json, os, pathlib                                                        # noqa: E401,E402
G = pathlib.Path('G:/strehl-work/qf-scarabfine')
KEPT = pathlib.Path('G:/strehl-work/tb3-window/store3')                         # read only
WHOLE = pathlib.Path('G:/strehl-work/qf-pitcard/whole')                         # read only: whole renders of 2026-12-26
BIN = 'G:/strehl-work/help-run/bin/strehl-main-016109183.exe'
os.environ.update(BENCH_PROGRAM=BIN, BENCH_STORE=str(G / 'store'), BENCH_HOME=str(G / 'home'), BENCH_LANE='qf-scarabfine',
                  BENCH_LOCKS=r'C:\strehl-scratch\impl\locks', LOCALAPPDATA=str(G / 'local'), APPDATA=str(G / 'local'),
                  TEMP=str(G / 'tmp'), TMP=str(G / 'tmp'), STREHL_DECODE_THREADS='4', STREHL_READ_AHEAD_MB='2048',
                  STREHL_PYRAMID_WORKERS='2', PYTHONDONTWRITEBYTECODE='1')
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / 'scripts'))
import cv2, numpy as np                                                         # noqa: E401,E402
import bench                                                                    # noqa: E402
J = sys.modules['bench.judge']

# name: folder of the kept window, the whole render whose master it is held against, the older name of the arms
WINDOWS = {'scarab-1': ('scarab', 'scarab-unset'), 'scarab-2': ('300be2a2eb35247acef07706', 'scarab-unset'),
           'scarab-3': ('0d51e8906c6fe35784abf9c0', 'scarab-unset'), 'beetle': ('beetle', 'beetle-unset'),
           'dragonfly': ('dragonfly', 'dragonfly-unset')}
CELL, EDGE = 40, 512
blur = lambda a, s: cv2.GaussianBlur(a, (0, 0), s)
# Sizes of detail, by the blur that takes them away. '1 to 2' peaks at a wave of 5 px, '2 to 4' at 10; 'under 1' is all that is finer, half of its
# shared power over 4.5 px a wave. 'review' is the "finest band" of the review of `judge`: it peaks at 6.9 px (0.146 cycles/px).
SIZES = {'under 1': (0, .8), '1 to 2': (.8, 1.6), '2 to 4': (1.6, 3.2), 'review': (1.2, float(np.hypot(1.2, 1.5)))}


def window(name):
    """All that was kept, with my own store beside it."""
    return bench.Window(KEPT / WINDOWS[name][0], pathlib.Path(BIN), G / 'store', 1).wide


def bands(v):
    b = {s: blur(v, s) for s in {q for p in SIZES.values() for q in p} if s}
    b[0] = v
    return {n: b[lo] - b[hi] for n, (lo, hi) in SIZES.items()}


class Cells:
    """The grid of 40 px cells of a window, on the picture's own multiples of 40 as `judge` has them."""

    def __init__(self, w):
        x0, y0 = w.where(0, 0)
        h, wide = w.shape
        self.i0, self.j0 = -(-y0 // CELL), -(-x0 // CELL)
        self.ny, self.nx = (y0 + h) // CELL - self.i0, (x0 + wide) // CELL - self.j0
        self.on = np.s_[self.i0 * CELL - y0:(self.i0 + self.ny) * CELL - y0, self.j0 * CELL - x0:(self.j0 + self.nx) * CELL - x0]
        y, x = (np.arange(n) * CELL + CELL // 2 + s.start for n, s in zip((self.ny, self.nx), self.on))
        W, H = w._size[::-1]
        L, T, R, B = (0 if x0 == 0 else EDGE), (0 if y0 == 0 else EDGE), wide - (0 if x0 + wide >= W else EDGE), h - (0 if y0 + h >= H else EDGE)
        self.inside = ((y >= T) & (y < B))[:, None] & ((x >= L) & (x < R))[None]

    def mean(self, a):
        return a[self.on].reshape(self.ny, CELL, self.nx, CELL).mean((1, 3))

    def spread(self, a):
        return a.repeat(CELL, 0).repeat(CELL, 1)

    def where(self, i, j):
        """The middle of a cell in the whole upright picture."""
        return int((j + self.j0) * CELL + CELL // 2), int((i + self.i0) * CELL + CELL // 2)


def shots(name):
    """The two planes of each cell that share most drawing (as `judge` chooses them), and the planes before and behind these two:
    their steady green, laid together cell by cell. Made once by shots.py."""
    d = {k: np.load(G / 'out' / f'shots-{name}-{k}.npy', mmap_mode='r') for k in ('a', 'b', 'before', 'behind')}
    return d | dict(np.load(G / 'out' / f'shots-{name}.npz'))


def strength(picture, a, b, cells):
    """For each cell and size: `kept`, how strongly the picture draws what the two shots share (1: as they do), `share`, the drawing that
    the two share, in noises squared, `alone`, the part of the picture's own power there that goes with neither."""
    P, A, B = bands(picture), bands(a), bands(b)
    out = {}
    for n in SIZES:
        both, mine, own = cells.mean(A[n] * B[n]), cells.mean(P[n] * (A[n] + B[n])) / 2, cells.mean(P[n] ** 2)
        out[n] = {'both': both, 'mine': mine, 'own': own}
    return out


def kept(s, use, n):
    """Over the cells `use`: the middle cell, the ratio of sums (each cell by its drawing: the strongest rule), and
    the share of the picture's power that goes with no shot at the middle cell."""
    both, mine, own = (s[n][k][use] for k in ('both', 'mine', 'own'))
    r = mine / np.maximum(both, 1e-9)
    alone = 1 - mine ** 2 / np.maximum(both * own, 1e-9)
    return float(np.median(r)), float(mine.sum() / both.sum()), float(np.median(alone))
