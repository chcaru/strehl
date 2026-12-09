"""DERIVED transfers per band for the loss budget's bookkeeping (merge lane, audit 2026-12-08).

  python derived.py

Band-mean amplitude transfer (uniform in radial frequency over the band, on the capture lane's
bands) of:
  * diffraction for a circular pupil at the restoration's fitted green cutoff fc (cycles/px), the
    optics the merge cannot exceed without restoration (context only; the capture lane owns it);
  * a Gaussian placement jitter of rms r px per axis between blended planes: exp(-2 pi^2 r^2 f^2),
    the loss a blend of planes misplaced by r suffers against one plane;
  * the Catmull-Rom gather (phase-averaged |h|, from kernel-mtf.py), applied once to every plane.
"""
import numpy as np

BANDS = {'B1': (0.06, 0.15), 'B2': (0.15, 0.30), 'B3': (0.30, 0.50)}


def band_mean(fn, lo, hi):
    f = np.linspace(lo, hi, 201)
    return float(np.mean(fn(f)))


def diffraction(fc):
    def h(f):
        v = np.clip(f / fc, 0, 1)
        return 2 / np.pi * (np.arccos(v) - v * np.sqrt(1 - v * v))
    return h


def jitter(r):
    return lambda f: np.exp(-2 * np.pi ** 2 * r ** 2 * f ** 2)


def catmull(f):
    out = []
    for fi in np.atleast_1d(f):
        acc = 0
        for phi in (np.arange(100) + 0.5) / 100:
            t = np.array([-1, 0, 1, 2], float)
            d = np.abs(t - phi)
            w = np.where(d < 1, 1.5 * d ** 3 - 2.5 * d ** 2 + 1, np.where(d < 2, -0.5 * d ** 3 + 2.5 * d ** 2 - 4 * d + 2, 0))
            acc += abs((w * np.exp(-2j * np.pi * fi * (t - phi))).sum())
        out.append(acc / 100)
    return np.array(out)


rows = [('diffraction fc 0.632 (butterfly G)', diffraction(0.632)),
        ('diffraction fc 0.564 (weevil 2.83x G)', diffraction(0.564)),
        ('diffraction fc 0.768 (scarab G, fit)', diffraction(0.768)),
        ('jitter 0.05 px rms', jitter(0.05)), ('jitter 0.10 px rms', jitter(0.10)),
        ('jitter 0.20 px rms', jitter(0.20)), ('jitter 0.30 px rms', jitter(0.30)),
        ('Catmull-Rom gather (phase mean)', catmull)]
print('%-40s %s' % ('', '  '.join('%-6s' % b for b in BANDS)))
for name, fn in rows:
    print('%-40s %s' % (name, '  '.join('%.3f ' % band_mean(fn, lo, hi) for lo, hi in BANDS.values())))
