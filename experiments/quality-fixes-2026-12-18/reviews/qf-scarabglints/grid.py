"""The reviewed measure of reviews/qf-scarabfine (rv.py there), over my own ground. Not mine: taken over as it stands."""
from rv import *

CELL, HALF = 40, 32
F = np.array([.03, .06, .09, .12, .16, .22, .30, .40, .50])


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
