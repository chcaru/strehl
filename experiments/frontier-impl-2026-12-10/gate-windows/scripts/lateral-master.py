"""The review of lane gate-windows's estimator (reviews/gate-windows/lateral_master.py, commit d317dd7b8), copied
unchanged but for an import guard so camspace.py can use it.
"""
"""Review of gate-windows, question 3: lateral colour LEFT in a finished linear master (after the refinement's
correction), red and blue against green, per 256 px tile with detail (band 0.02-0.20 cycles/px, phase
correlation 1/100 px), one isotropic scale and a translation about the frame centre, trimmed least squares; ppm of
the radius. Control: the same master with red resampled by a known +300 ppm about the centre must read 300 more.

  python lateral_master.py <master.tiff> [<master.tiff> ...]
"""
import sys

import numpy as np
import tifffile
from scipy.ndimage import map_coordinates
from skimage.registration import phase_cross_correlation

T = 256
f = np.fft.fftfreq(T)
FR = np.hypot(f[:, None], f[None, :])
BP = ((FR > 0.02) & (FR < 0.20)).astype(float)
HANN = np.hanning(T)[:, None] * np.hanning(T)[None, :]


def bp(t):
    # Sobel gradient magnitude (as the refinement: a hue difference does not read as a shift), then the band
    gy = np.zeros_like(t)
    gx = np.zeros_like(t)
    gx[1:-1, 1:-1] = (t[:-2, 2:] + 2 * t[1:-1, 2:] + t[2:, 2:]) - (t[:-2, :-2] + 2 * t[1:-1, :-2] + t[2:, :-2])
    gy[1:-1, 1:-1] = (t[2:, :-2] + 2 * t[2:, 1:-1] + t[2:, 2:]) - (t[:-2, :-2] + 2 * t[:-2, 1:-1] + t[:-2, 2:])
    m = np.hypot(gx, gy)
    return np.fft.ifft2(np.fft.fft2((m - m.mean()) * HANN) * BP).real


def fit(A):
    keep = np.ones(len(A), bool)
    for _ in range(4):
        a = A[keep]
        X = np.zeros((2 * len(a), 3))
        Y = np.zeros(2 * len(a))
        X[0::2, 0], X[0::2, 1], X[1::2, 0], X[1::2, 2] = a[:, 0], 1, a[:, 1], 1
        Y[0::2], Y[1::2] = a[:, 2], a[:, 3]
        sol, *_ = np.linalg.lstsq(X, Y, rcond=None)
        resid = np.hypot(A[:, 2] - sol[0] * A[:, 0] - sol[1], A[:, 3] - sol[0] * A[:, 1] - sol[2])
        keep = resid < max(3 * np.median(resid), 0.05)
    idx = np.flatnonzero(keep)
    rng = np.random.default_rng(1)
    boots = []
    for _ in range(200):
        a = A[rng.choice(idx, len(idx))]
        X = np.zeros((2 * len(a), 3))
        Y = np.zeros(2 * len(a))
        X[0::2, 0], X[0::2, 1], X[1::2, 0], X[1::2, 2] = a[:, 0], 1, a[:, 1], 1
        Y[0::2], Y[1::2] = a[:, 2], a[:, 3]
        boots.append(np.linalg.lstsq(X, Y, rcond=None)[0][0])
    sol = list(sol) + [np.percentile(boots, 2.5), np.percentile(boots, 97.5)]
    return sol, keep.sum(), float(np.sqrt((resid[keep] ** 2).mean()))


def measure(M, tiles):
    h, w = M.shape[:2]
    out = {'R': [], 'B': []}
    for y, x in tiles:
        g = bp(M[y:y + T, x:x + T, 1])
        for ch, ci in (('R', 0), ('B', 2)):
            s, _, _ = phase_cross_correlation(g, bp(M[y:y + T, x:x + T, ci]), upsample_factor=100, normalization=None)
            out[ch].append((x + T / 2 - w / 2, y + T / 2 - h / 2, -s[1], -s[0]))
    return {k: fit(np.array(v)) for k, v in out.items()}


def choose(M):
    lum = M[..., 1]
    h, w = lum.shape
    top = np.percentile(lum, 99.9)
    cand = []
    for y in range(64, h - T - 64, T // 2):
        for x in range(64, w - T - 64, T // 2):
            t = lum[y:y + T, x:x + T]
            lvl = float(t.mean())
            if not (0.05 * top <= lvl <= 0.6 * top) or M[y:y + T, x:x + T, 0].mean() < 0.02 * top or M[y:y + T, x:x + T, 2].mean() < 0.02 * top:
                continue
            hp = t[1:-1, 1:-1] - 0.25 * (t[:-2, 1:-1] + t[2:, 1:-1] + t[1:-1, :-2] + t[1:-1, 2:])
            cand.append(((hp ** 2).mean() / lvl, y, x))
    cand.sort(reverse=True)
    return [(y, x) for _, y, x in cand[:300]]


if __name__ == '__main__':
    for p in sys.argv[1:]:
        M = tifffile.imread(p).astype(np.float32)[..., :3]
        tiles = choose(M)
        r = measure(M, tiles)
        line = '%s: tiles %d | ' % (p, len(tiles)) + ' | '.join('%s %+7.1f ppm [%+.0f, %+.0f], t (%+.3f, %+.3f) px, kept %d, rms %.3f' % (
            k, v[0][0] * 1e6, v[0][3] * 1e6, v[0][4] * 1e6, v[0][1], v[0][2], v[1], v[2]) for k, v in r.items())
        print(line, flush=True)
        if p == sys.argv[1]:
            h, w = M.shape[:2]
            yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
            s = 300e-6
            cy, cx = (h - 1) / 2, (w - 1) / 2
            # red image magnified by s: the red value at p is the old red at c + (p - c) / (1 + s)
            Mp = M.copy()
            Mp[..., 0] = map_coordinates(M[..., 0], [cy + (yy - cy) / (1 + s), cx + (xx - cx) / (1 + s)], order=3, mode='nearest')
            rp = measure(Mp, tiles)
            print('  control, red magnified +300 ppm: R %+7.1f ppm (was %+7.1f)' % (rp['R'][0][0] * 1e6, r['R'][0][0] * 1e6), flush=True)
