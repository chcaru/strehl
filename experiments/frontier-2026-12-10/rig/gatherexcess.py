"""Root, P4 / P3: how much two planes of one still scene differ because the Catmull-Rom gather resampled
each at its own sub-pixel phase (DERIVED; no pixels).

  python gatherexcess.py

The transfer of a 4-tap cubic (Keys a = -0.5) pulled at fractional phase p is
H(f, p) = sum_k w_k(p) exp(-2 pi i f (k - p)), 1 for an ideal interpolator. Two planes pulled at independent
uniform phases in x and y differ by |H1 - H2|^2 of the signal power. Printed: that share averaged over the
phases and over each ring, beside the share fusion.md 3.9 measured on gate-assembled engine planes
(0.0004 / 0.0012 / 0.005 / 0.016 over 0.15-0.20 / 0.20-0.25 / 0.25-0.30 / 0.30-0.35 cycles/px).
Control: an ideal interpolator (a long windowed sinc) must read 0.
"""
import numpy as np


def keys(p, a=-0.5):
    t = np.array([1 + p, p, 1 - p, 2 - p])
    w = np.where(t <= 1, (a + 2) * t ** 3 - (a + 3) * t ** 2 + 1, a * t ** 3 - 5 * a * t ** 2 + 8 * a * t - 4 * a)
    return np.array([-1, 0, 1, 2]), w


def sinc16(p):
    k = np.arange(-15, 17)
    x = k - p
    w = np.sinc(x) * np.cos(np.pi * x / 34) ** 2
    return k, w / w.sum()


def H(f, p, kern):
    k, w = kern(p)
    return (w[None, :] * np.exp(-2j * np.pi * f[:, None] * (k[None, :] - p))).sum(1)


rings = [(0.05, 0.15), (0.15, 0.20), (0.20, 0.25), (0.25, 0.30), (0.30, 0.35)]
ph = (np.arange(16) + 0.5) / 16
fy, fx = np.meshgrid(np.fft.fftfreq(128), np.fft.fftfreq(128), indexing='ij')
fr = np.hypot(fy, fx)
for name, kern in (('Catmull-Rom', keys), ('control: windowed sinc, 32 taps', sinc16)):
    out = []
    for lo, hi in rings:
        m = (fr >= lo) & (fr < hi)
        gy = np.array([H(fy[m], p, kern) for p in ph])            # phases x points
        gx = np.array([H(fx[m], p, kern) for p in ph])
        # 2-D transfer for phases (py, px): gy[py] * gx[px]; mean over independent pairs of |H1 - H2|^2
        T = gy[:, None, :] * gx[None, :, :]
        T = T.reshape(-1, T.shape[-1])
        mean = T.mean(0)
        var = (np.abs(T) ** 2).mean(0) - np.abs(mean) ** 2        # E|H - EH|^2; E|H1 - H2|^2 = 2 var
        out.append(float((2 * var).mean() / (np.abs(mean) ** 2).mean()))
    print('%-32s share of signal power by ring: %s' % (name, ' / '.join('%.4f' % v for v in out)))
print('%-32s share of signal power by ring: n/a / 0.0004 / 0.0012 / 0.0050 / 0.0160' % 'measured, fusion.md 3.9')
