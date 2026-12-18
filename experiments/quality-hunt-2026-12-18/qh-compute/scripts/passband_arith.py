"""Lane qh-compute, leads 1 and 5: arithmetic from the measured cutoffs (DERIVED, no data read).

    python -I passband_arith.py

Cutoffs (green, f/8, cycles per photosite) are the records' measured values:
- closest focus 62 700: 0.38 to 0.40 (restoration.md R1, the print sweeps and the review)
- 56 300 (the scarab product stack): 0.41 to 0.43 DERIVED; green's own fit 0.434 to 0.454 at 56 360
  (restore-gear.md round 3)
- the close-up tile 58 197 to 60 220: 0.452 used, 0.440 fitted (tiled-step0 README)
- mid focus 22 657 (butterfly): 0.60 to 0.63 (restoration.md R1 table)
Red and blue scale by wavelength 600 / 535 / 465 nm, as the engine does.
"""
import numpy as np


def mtf_diff(nu):
    nu = np.clip(nu, 0, 1)
    return (2 / np.pi) * (np.arccos(nu) - nu * np.sqrt(1 - nu * nu))


def share_outside(fc, n=2001):
    """Share of the area of the square |fx|,|fy| <= 0.5 (one photosite's Nyquist square) outside |f| = fc."""
    f = np.linspace(-0.5, 0.5, n)
    fx, fy = np.meshgrid(f, f)
    return float(np.mean(np.hypot(fx, fy) > fc))


def share_outside_shaped(fc, n=1001):
    """The same for noise shaped by the separable Catmull-Rom gather (phase-averaged |H|^2 per axis,
    approximated by the cubic's response at phase 0.5, the worst case, and 1 at phase 0: their mean)."""
    f = np.linspace(-0.5, 0.5, n)
    # Catmull-Rom at phase t: taps for offsets -1..2
    def taps(t):
        return np.array([(-t ** 3 + 2 * t ** 2 - t) / 2, (3 * t ** 3 - 5 * t ** 2 + 2) / 2,
                         (-3 * t ** 3 + 4 * t ** 2 + t) / 2, (t ** 3 - t ** 2) / 2])
    p = np.zeros_like(f)
    phases = np.linspace(0, 1, 16, endpoint=False)
    for t in phases:
        k = taps(t)
        h = sum(k[i] * np.exp(-2j * np.pi * f * (i - 1)) for i in range(4))
        p += np.abs(h) ** 2
    p /= len(phases)
    fx, fy = np.meshgrid(f, f)
    w = np.outer(p, p)
    out = np.hypot(fx, fy) > fc
    return float((w * out).sum() / w.sum())


rows = [('closest 62 700', 0.38, 0.40), ('scarab 56 300', 0.41, 0.454), ('close-up tile ~59 200', 0.44, 0.452),
        ('mid 22 657', 0.60, 0.63)]
print('lens state | green fc | red fc | blue fc | white-noise share past green fc | gather-shaped share | '
      'max photosite scale-down k for green (area saved) | for blue')
for name, lo, hi in rows:
    for fc in (lo, hi):
        r, b = fc * 535 / 600, fc * 535 / 465
        k_g, k_b = 0.5 / fc, 0.5 / b
        print('%s | %.3f | %.3f | %.3f | %.2f | %.2f | %.2f (%.0f %%) | %.2f (%.0f %%)' % (
            name, fc, r, b, share_outside(fc), share_outside_shaped(fc), k_g, 100 * max(0, 1 - 1 / k_g ** 2),
            k_b, 100 * max(0, 1 - 1 / k_b ** 2)))

print()
print('Lead 5: optical contrast above the four-shot Nyquist (0.5 cycles/px), diffraction x photosite aperture')
for name, fc in (('close-up green', 0.452), ('close-up blue', 0.452 * 535 / 465), ('mid green', 0.60),
                 ('mid green', 0.63), ('mid blue', 0.63 * 535 / 465)):
    for f in (0.5, 0.55, 0.6):
        print('%s fc %.3f: f %.2f MTF %.4f' % (name, fc, f, mtf_diff(f / fc) * abs(np.sinc(f))))
