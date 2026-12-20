"""qf-clidevelop: the display transforms of the pairs (the qf-restack review's rv.py, restated).

PQ codes (10 bit) -> nits; / 203 (reference white 1.0); Rec.2020 -> Rec.709 linear; times the gain (T1 x1,
T2 x16 = +4 stops, T3 x1/4 = -2 stops, T4 x4 = +2 stops); identity to 0.8, then 0.8 + 0.2 (1 - exp(-(x - 0.8) /
0.8)); sRGB-coded, in 0..1.
"""
import numpy as np

M1, M2 = 2610 / 16384, 2523 / 4096 * 128
C1, C2, C3 = 3424 / 4096, 2413 / 4096 * 32, 2392 / 4096 * 32
M2020_TO_709 = np.array([[1.6605, -0.5876, -0.0728], [-0.1246, 1.1329, -0.0083], [-0.0182, -0.1006, 1.1187]],
                        np.float32)
GAIN = {'T1': 1.0, 'T2': 16.0, 'T3': 0.25, 'T4': 4.0}
WORDS = {'T1': 'normal brightness', 'T2': '+4 stops', 'T3': '-2 stops', 'T4': '+2 stops'}
LUMA_2020 = np.array([0.2627, 0.6780, 0.0593], np.float32)


def nits(codes):
    e = np.clip(codes.astype(np.float32) / 1023.0, 0, 1)
    p = np.power(e, 1 / M2)
    return 10000 * np.power(np.maximum(p - C1, 0) / (C2 - C3 * p), 1 / M1)


def show(codes, t):
    x = (nits(codes) / 203.0) @ M2020_TO_709.T * GAIN[t]
    x = np.where(x <= 0.8, x, 0.8 + 0.2 * (1 - np.exp(-(x - 0.8) / 0.8)))
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(x, 1 / 2.4) - 0.055)
