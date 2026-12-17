"""Self-tests of detail.py's parts on synthetic images (no capture data).

    python -I selftest.py

1. The halves' shift correction: a planted sub-pixel shift between two noisy copies of one texture must be found
   with the right sign, and the corrected cross-spectrum must keep the high-frequency signal the uncorrected loses.
2. The estimator's invariances and failures on a synthetic pair with known transfer: level x0.5 unchanged; a linear
   filter on both halves unchanged; a blur of the signal before the noise lowers f10 as predicted; added noise lowers it.
3. The registration: a synthetic "close" picture made from a "wide" texture enlarged 2.8 times, rotated 0.5 degrees
   and shifted, must be recovered.
"""
import numpy as np
import cv2

import detail as D

rng = np.random.default_rng(3)


def texture(n, slope=1.4, seed=1):
    r = np.random.default_rng(seed)
    f = np.hypot(np.fft.fftfreq(n)[:, None], np.fft.fftfreq(n)[None, :])
    spec = (r.normal(size=(n, n)) + 1j * r.normal(size=(n, n))) / np.maximum(f, 1.0 / n) ** slope
    t = np.fft.ifft2(spec).real
    t = (t - t.min()) / (t.max() - t.min())
    return (0.2 + t).astype(np.float32)


# 1. shift sign
T = 512
sig = texture(T + 16)
fy = np.fft.fftfreq(T + 16)[:, None]
fx = np.fft.fftfreq(T + 16)[None, :]
d = (0.37, -0.21)
shifted = np.fft.ifft2(np.fft.fft2(sig) * np.exp(-2j * np.pi * (fx * d[0] + fy * d[1]))).real.astype(np.float32)
a = sig[8:8 + T, 8:8 + T] + rng.normal(0, 0.01, (T, T)).astype(np.float32)
b = shifted[8:8 + T, 8:8 + T] + rng.normal(0, 0.01, (T, T)).astype(np.float32)
S1, N1, sh, _ = D.tile_spectra(a, b, 1.0, True)
S0, N0, _, _ = D.tile_spectra(a, b, 1.0, False)
print('1. planted shift of b relative to a (content moved by) %s; found (tb -> ta) %s' % (d, tuple(round(v, 3) for v in sh)))
j = np.argmin(np.abs(D.MID - 0.4))
print('   S/N at 0.4 cycles/px: corrected %.2f, uncorrected %.2f' % (S1[j] / N1[j], S0[j] / N0[j]))

# 2. invariances on a pair with known noise
sig = texture(2048, seed=5)
n1 = rng.normal(0, 0.02, sig.shape).astype(np.float32)
n2 = rng.normal(0, 0.02, sig.shape).astype(np.float32)
A, B = sig + n1, sig + n2


def f10(a, b):
    Ss, Ns = [], []
    for y in range(0, 2048 - T + 1, 256):
        for x in range(0, 2048 - T + 1, 256):
            s, n, _, _ = D.tile_spectra(a[y:y + T, x:x + T], b[y:y + T, x:x + T], 1.0, True)
            Ss.append(s), Ns.append(n)
    snr = np.median(Ss, 0) / np.median(Ns, 0)
    return D.crossing(snr, 0.5), snr


base, snr0 = f10(A, B)
print('2. base f10 %.4f (%s)' % base)
for name in ('level:0.5', 'post-blur:1.0', 'sharpen:1.0', 'blur-signal:1.0', 'noise:0.05'):
    pa, pb = D.apply_plant(name, A, B, 2.8)
    r, snr = f10(pa, pb)
    extra = ''
    if name.startswith('blur-signal'):
        g2 = np.exp(-4 * np.pi ** 2 * 1.0 ** 2 * D.MID ** 2)
        pred = D.crossing(snr0 * g2, 0.5)
        extra = '; predicted from the base curve x the Gaussian squared: %.4f' % pred[0]
    print('   %-16s f10 %.4f (%s), ratio to base %.3f%s' % (name, r[0], r[1], r[0] / base[0], extra))

# 3. registration
wide = texture(3000, seed=9) * 0.3
r3 = np.random.default_rng(21)
for _ in range(1500):
    x, y, rad = r3.integers(0, 3000), r3.integers(0, 3000), int(r3.integers(3, 25))
    cv2.circle(wide, (int(x), int(y)), rad, float(r3.uniform(0.2, 1.0)), -1, lineType=cv2.LINE_AA)
wide = cv2.GaussianBlur(wide, (0, 0), 0.7)
m, rot, t = 2.8, 0.5, (37.0, -21.0)
Mw2c = cv2.getRotationMatrix2D((0, 0), rot, m)
Mw2c[:, 2] = (-1500 * m + 4000 + t[0], -1500 * m + 3000 + t[1])
close = cv2.warpAffine(wide, Mw2c, (8000, 6000), flags=cv2.INTER_CUBIC)
Mr, mm, reg = D.register(close, wide, 2.83, print)
inv = cv2.invertAffineTransform(Mw2c)
print('3. true close->wide', np.round(inv, 4).tolist())
print('   fitted           ', np.round(Mr, 4).tolist())
