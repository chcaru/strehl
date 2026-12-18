"""Review of qh-shadow: is there a pixel-tied pattern that a fine-band cross between repeat groups can read as detail?

    python -I pattern_test.py <out.json> x,y,label ...

Single-group renders of the repeat set (restoration off) are unaligned: each sits on its own sensor grid, and the scene
drifts 1.2-2.2 px between the first and the last group. For a 192 px window and pairs of groups far apart in time
(g1-g16, g2-g15, g3-g14), the fine-band cross-spectrum (green, 0.25-0.40 cycles/px, Hann window) is read twice:
  - SENSOR-aligned: the two windows cut at the same pixel coordinates (a pattern tied to the sensor lines up; the
    scene is 1-2 px off);
  - SCENE-aligned: the second window moved by the scene's shift (shadow.phase_corr on 0.02-0.15 cycles/px content of
    a 384 px window, green clipped at 0.5), Fourier-shifted (the scene lines up; the pattern is 1-2 px off).
Each is divided by the geometric mean of the two windows' own band power (a correlation coefficient in the band).
Detail (scene) gives SCENE > SENSOR; a sensor pattern gives SENSOR > SCENE. In-focus and defocused windows are named
by the caller.
"""
import json
import sys

import numpy as np
import tifffile

sys.path.insert(0, r'C:\strehl-scratch\impl\wt\qh-review-shadow\experiments\quality-hunt-2026-12-18\qh-shadow\scripts')
import shadow as S  # noqa: E402

Q = r'C:\strehl-scratch\impl\qh-shadow\render'
R = r'C:\strehl-scratch\impl\qh-review-shadow\render'
G = {1: Q + r'\g1-off', 2: R + r'\g2-off', 3: R + r'\g3-off', 14: Q + r'\g14-off', 15: Q + r'\g15-off',
     16: Q + r'\g16-off'}
M = {k: tifffile.memmap(v + r'\master.tiff') for k, v in G.items()}
s = 192


def coh(a, b, lo, hi):
    return S.band_cross(a, b, lo, hi) / np.sqrt(S.band_power(a, lo, hi) * S.band_power(b, lo, hi))


def lowpass_band(img):
    f = S.freq_grid(*img.shape)
    F = np.fft.fft2(img - img.mean())
    return np.real(np.fft.ifft2(F * ((f > 0.02) & (f < 0.15))))


out = {}
for arg in sys.argv[2:]:
    x, y, lab = arg.split(',', 2)
    x, y = int(x), int(y)
    row = {}
    for a, b in ((1, 16), (2, 15), (3, 14)):
        A = np.asarray(M[a][y:y + s, x:x + s, 1], np.float64)
        Bs = np.asarray(M[b][y:y + s, x:x + s, 1], np.float64)
        bigA = np.minimum(np.asarray(M[a][y - 96:y + s + 96, x - 96:x + s + 96, 1], np.float64), 0.5)
        bigB = np.minimum(np.asarray(M[b][y - 96:y + s + 96, x - 96:x + s + 96, 1], np.float64), 0.5)
        dy, dx = S.phase_corr(lowpass_band(bigA), lowpass_band(bigB), up=10)
        Bp = np.asarray(M[b][y - 32:y + s + 32, x - 32:x + s + 32, 1], np.float64)
        Bsc = S.fshift(Bp, dy, dx)[32:-32, 32:-32]
        row['g%d-g%d' % (a, b)] = {
            'scene_shift_yx': [round(dy, 2), round(dx, 2)],
            'sensor_aligned_0.25-0.40': round(coh(A, Bs, 0.25, 0.40), 3),
            'scene_aligned_0.25-0.40': round(coh(A, Bsc, 0.25, 0.40), 3),
            'sensor_aligned_0.10-0.20': round(coh(A, Bs, 0.10, 0.20), 3),
            'scene_aligned_0.10-0.20': round(coh(A, Bsc, 0.10, 0.20), 3),
            'level': round(float(A.mean()), 4)}
    out[lab] = row
    print(lab, json.dumps(row), flush=True)
json.dump(out, open(sys.argv[1], 'w'), indent=1)
