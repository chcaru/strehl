"""The answers of fooled.py's pit, without a run on the card."""
import cv2
import numpy as np
from scipy.ndimage import gaussian_filter

import made


def answers():
    rng = np.random.default_rng(3)
    N, L = made.N, made.LIGHT
    g = gaussian_filter(rng.standard_normal((N, N)), .7)
    skin = (L * (1 + .15 * g / g.std())).clip(0).astype(np.float32)
    ridge = np.zeros((N, N), np.float32)
    ridge[80:-80, 175:178] = made.BRIGHT * (np.convolve(np.random.default_rng(5).random(N), np.ones(9) / 9, 'same')[80:-80, None] > .5)
    blur = lambda a, d: cv2.filter2D(a, -1, made.disc(made.BETA * d, made.SOFT), borderType=cv2.BORDER_REFLECT)      # noqa: E731
    return (blur(skin, 0) + blur(ridge, 20)).astype(np.float64), blur(skin, 0).astype(np.float64)
