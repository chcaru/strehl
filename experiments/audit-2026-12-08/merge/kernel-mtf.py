"""DERIVED: the gather's resampling transfer per band for the kernels in strehl-core align.rs.

  python kernel-mtf.py

For a sub-pixel phase phi the 1-D interpolator is h_phi(f) = sum_i w_i(phi) exp(-2 pi i f (t_i - phi)),
t_i the tap offsets. Its modulus is the contrast a sinusoid of frequency f keeps after one gather at
that phase (the phase term is the placement, which the warp intends). A warped frame (breathing scale,
rotation) samples every phase, so the per-location transfer is |h_phi(f)| with phi uniform; in 2-D a
pattern along x keeps |h_phix(fx)| |h_phiy(0)| = |h_phix(fx)| (unit DC). Reported per band: the
mean over phi and over f within the band (uniform in f), and the phase-0.5 worst case at the band's
upper edge. Weights: Catmull-Rom (a = -0.5), Lanczos-2 and -3 normalised to unit sum as in align.rs.
"""
import numpy as np

BANDS = {'F': (0.25, 0.5), 'M1': (0.125, 0.25), 'M2': (0.0625, 0.125), 'C': (0.03125, 0.0625)}


def catmull(phi):
    t = np.array([-1, 0, 1, 2], float)
    d = np.abs(t - phi)
    w = np.where(d < 1, 1.5 * d ** 3 - 2.5 * d ** 2 + 1, np.where(d < 2, -0.5 * d ** 3 + 2.5 * d ** 2 - 4 * d + 2, 0))
    return t, w


def lanczos(a):
    def k(phi):
        t = np.arange(-a + 1, a + 1, dtype=float)
        x = t - phi
        w = np.sinc(x) * np.sinc(x / a)
        return t, w / w.sum()
    return k


def bilinear(phi):
    t = np.array([0, 1], float)
    return t, np.array([1 - phi, phi])


def resp(kern, phi, f):
    t, w = kern(phi)
    return np.abs((w[None, :] * np.exp(-2j * np.pi * f[:, None] * (t[None, :] - phi))).sum(1))


phis = (np.arange(200) + 0.5) / 200
print('%-11s %s' % ('kernel', '  '.join('%-24s' % ('%s %.3g-%.3g' % (b, lo, hi)) for b, (lo, hi) in BANDS.items())))
print('%-11s %s' % ('', '  '.join('%-24s' % 'mean |h|  mean|h|^2  worst' for _ in BANDS)))
for name, kern in [('bilinear', bilinear), ('catmull-rom', catmull), ('lanczos2', lanczos(2)), ('lanczos3', lanczos(3))]:
    cells = []
    for b, (lo, hi) in BANDS.items():
        f = np.linspace(lo, hi, 101)
        H = np.array([resp(kern, p, f) for p in phis])
        worst = resp(kern, 0.5, np.array([hi]))[0]
        cells.append('%-24s' % ('%.3f     %.3f      %.3f' % (H.mean(), (H ** 2).mean(), worst)))
    print('%-11s %s' % (name, '  '.join(cells)))
