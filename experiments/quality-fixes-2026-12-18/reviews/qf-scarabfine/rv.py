"""The reviewer's own ground: guard, kept windows (read only), my store, and my own form of the measure.

The measure here is not the lane's. It is a ratio of cross spectra in 64 px Hann windows, by frequency:
    T(f) = Re[ P* (A + B) ] / 2 / Re[ A* B ]        P the picture, A and B the two neighbouring sharp shots, steady green
A and B do not share noise. The pair is chosen on the 2 to 4 px band alone, so that the sizes that are judged did not choose it."""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard                                                                 # noqa: E402
if not getattr(memguard.limit, 'job', None):
    memguard.limit(6)
import json, os, pathlib                                                        # noqa: E401,E402
R = pathlib.Path('G:/strehl-work/qf-review-scarabfine')
KEPT = pathlib.Path('G:/strehl-work/tb3-window/store3')                         # read only
BIN = 'G:/strehl-work/help-run/bin/strehl-main-016109183.exe'
for d in ('store', 'home', 'local', 'tmp', 'out'):
    (R / d).mkdir(parents=True, exist_ok=True)
os.environ.update(BENCH_PROGRAM=BIN, BENCH_STORE=str(R / 'store'), BENCH_HOME=str(R / 'home'), BENCH_LANE='qf-review-scarabfine',
                  BENCH_LOCKS=r'C:\strehl-scratch\impl\locks', LOCALAPPDATA=str(R / 'local'), APPDATA=str(R / 'local'),
                  TEMP=str(R / 'tmp'), TMP=str(R / 'tmp'), STREHL_DECODE_THREADS='4', STREHL_READ_AHEAD_MB='2048',
                  STREHL_PYRAMID_WORKERS='2', PYTHONDONTWRITEBYTECODE='1')
sys.path.insert(0, r'C:\strehl-scratch\impl\wt\qf-review-scarabfine\scripts')
import cv2, numpy as np                                                         # noqa: E401,E402
import bench                                                                    # noqa: E402
from bench import render                                                        # noqa: E402
J = sys.modules['bench.judge']
cv2.setNumThreads(4)

FOLDER = {'scarab-1': 'scarab', 'scarab-2': '300be2a2eb35247acef07706', 'scarab-3': '0d51e8906c6fe35784abf9c0', 'beetle': 'beetle',
          'dragonfly': 'dragonfly'}
HAZE = {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}
RECIPE = {n: ({} if n == 'dragonfly' else HAZE) for n in FOLDER}
CELL, HALF = 40, 32
F = np.array([.03, .06, .09, .12, .16, .22, .30, .40, .50])
blur = lambda a, s: cv2.GaussianBlur(a, (0, 0), s)


def wide(name):
    return bench.Window(KEPT / FOLDER[name], pathlib.Path(BIN), R / 'store', 1).wide


def inner(name, off=256):
    """The window less `off` px at each cut side."""
    w = wide(name)
    x, y, a, b = w._rect
    W, H = w._size
    l, t = (off if x else 0), (off if y else 0)
    r, q = (off if x + a < W else 0), (off if y + b < H else 0)
    w._place = [x + l, y + t, a - l - r, b - t - q]
    return w


def over(name, a, w):
    """Laid over the whole window, NaN outside."""
    v = wide(name)
    (x0, y0), (x, y) = v.where(0, 0), w.where(0, 0)
    out = np.full((*v.shape, *a.shape[2:]), np.nan, np.float32)
    out[y - y0:y - y0 + a.shape[0], x - x0:x - x0 + a.shape[1]] = a
    return out


class Grid:
    """Cell middles on the picture's multiples of 40."""
    def __init__(self, name, edge=512):
        w = wide(name)
        self.name, (x0, y0), (h, wd) = name, w.where(0, 0), w.shape
        W, H = w._size[::-1]
        L, T, Rr, B = (32 if x0 == 0 else edge), (32 if y0 == 0 else edge), wd - (32 if x0 + wd >= W else edge), h - (32 if y0 + h >= H else edge)
        self.at = [(i, j) for i in range(T, B) for j in ()]
        ys = [y for y in range(20 - y0 % 40 + (40 if y0 % 40 > 20 else 0), h, 40) if T <= y < B]
        xs = [x for x in range(20 - x0 % 40 + (40 if x0 % 40 > 20 else 0), wd, 40) if L <= x < Rr]
        self.ys, self.xs = np.array(ys), np.array(xs)
        self.y, self.x = (v.ravel() for v in np.meshgrid(ys, xs, indexing='ij'))
        self.X, self.Y = self.x + x0, self.y + y0
        self.n = len(self.y)

    def cut(self, a, which=None):
        """64 px squares round the cells."""
        which = range(self.n) if which is None else which
        return np.stack([a[self.y[k] - HALF:self.y[k] + HALF, self.x[k] - HALF:self.x[k] + HALF] for k in which])


_h = np.hanning(2 * HALF + 1)[:-1]
HANN = np.outer(_h, _h).astype(np.float32)
_f = np.hypot(np.fft.fftfreq(2 * HALF)[:, None], np.fft.rfftfreq(2 * HALF)[None])
BIN_OF = np.digitize(_f, F) - 1
W2 = np.where((np.arange(HALF + 1) == 0) | (np.arange(HALF + 1) == HALF), 1, 2)[None]


def spectra(p):
    m = (p * HANN).sum((1, 2), keepdims=True) / HANN.sum()
    return np.fft.rfft2((p - m) * HANN).astype(np.complex64)


def rings(z):
    """Sum over each ring of frequency: [cells, bins]."""
    v = z.real * W2
    return np.stack([v[:, BIN_OF == b].sum(1) for b in range(len(F) - 1)], 1)


def strength(P, A, B, use):
    """T(f) at the middle cell and over all together. P, A, B are spectra."""
    both, mine = rings(A * B.conj())[use], rings(P * (A + B).conj())[use] / 2
    ok = both > 0
    r = np.where(ok, mine / np.maximum(both, 1e-9), np.nan)
    return np.nanmedian(r, 0), mine.sum(0) / both.sum(0), r
