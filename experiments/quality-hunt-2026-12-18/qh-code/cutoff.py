"""Second pass, the restoration's blue cutoff: two renders of one capture that differ only in the cutoffs
given to the restoration (`STREHL_OPTICAL_RESTORE_CUTOFF=r,g,b`): blue at 535/465 x green's (today's rule,
`from_green`, optical-restore.rs:3240-3242) against blue at green's.

    python -I cutoff.py <master today> <master blue=green> <render log> <x> <y> <size>

Camera RGB (the inverse of the render's matrix) of a crop; per channel, the radial power spectrum of the
channel minus its mean (Hann window), by band; reported as blue's power over green's in each arm, and the
second arm over the first for blue. Flat control: the same on the crop's flattest 64 x 64 window (noise).
"""
import sys

import numpy as np

sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
from chroma import cam_from_srgb, read_crop  # noqa: E402

a_path, b_path, log, x, y, s = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6])
c = cam_from_srgb(log)
A = read_crop(a_path, x, y, s) @ c.T
B = read_crop(b_path, x, y, s) @ c.T
bands = [(0.05, 0.15), (0.15, 0.25), (0.25, 0.35), (0.35, 0.45)]


def spectrum(plane):
    n = plane.shape[0]
    p = plane - plane.mean()
    win = np.outer(np.hanning(n), np.hanning(n))
    f = np.abs(np.fft.fftshift(np.fft.fft2(p * win))) ** 2
    yy, xx = np.indices(f.shape) - n // 2
    r = np.hypot(xx, yy) / n
    return [f[(r >= lo) & (r < hi)].sum() for lo, hi in bands]


print(f'crop ({x}, {y}) {s} px')
print('band (cycles/px)        | ' + ' | '.join(f'{lo:.2f}-{hi:.2f}' for lo, hi in bands))
for name, img in (('today', A), ('blue = green', B)):
    g, b = spectrum(img[..., 1]), spectrum(img[..., 2])
    print(f'B/G power, {name:12s} | ' + ' | '.join(f'{bb / gg:.3f}' for bb, gg in zip(b, g)))
gb_a, gb_b = spectrum(A[..., 2]), spectrum(B[..., 2])
gg_a, gg_b = spectrum(A[..., 1]), spectrum(B[..., 1])
print('blue, second / first    | ' + ' | '.join(f'{q / p:.3f}' for p, q in zip(gb_a, gb_b)))
print('green, second / first   | ' + ' | '.join(f'{q / p:.3f}' for p, q in zip(gg_a, gg_b)))
# Flat control: the 64 x 64 window with the least green gradient energy above a visible level.
G = A[..., 1]
best = None
for yy in range(0, s - 64, 32):
    for xx in range(0, s - 64, 32):
        w = G[yy:yy + 64, xx:xx + 64]
        if w.mean() < 0.02:
            continue
        e = np.mean(np.diff(w, axis=0) ** 2) + np.mean(np.diff(w, axis=1) ** 2)
        e /= w.mean() ** 2
        if best is None or e < best[0]:
            best = (e, xx, yy)
if best:
    _, xx, yy = best
    hp = lambda p: p - (np.roll(p, 1, 0) + np.roll(p, -1, 0) + np.roll(p, 1, 1) + np.roll(p, -1, 1)) / 4
    na = hp(A[yy:yy + 64, xx:xx + 64, 2])[2:-2, 2:-2].std()
    nb = hp(B[yy:yy + 64, xx:xx + 64, 2])[2:-2, 2:-2].std()
    print(f'flat control at crop ({xx}, {yy}) 64 px: blue high-pass sd today {na:.6f}, blue = green {nb:.6f} '
          f'({nb / na:.3f}x)')
