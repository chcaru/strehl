"""qf-specks: the smallest spot the lens can make, as a table (see optics.py), peak 1 at the centre."""
import numpy as np
from scipy.ndimage import uniform_filter
from scipy.special import j1

PITCH, STEP, HALF = 3.76, 0.05, 6.0
_ax = np.arange(-HALF, HALF + STEP / 2, STEP)
_X, _Y = np.meshgrid(_ax, _ax)


def spot(n, lam):
    v = np.maximum(np.pi * np.hypot(_X, _Y) * PITCH / (lam * n), 1e-9)
    e = uniform_filter((2 * j1(v) / v) ** 2, int(round(1 / STEP)), mode='nearest')
    return e / e.max()


def at(e, dx, dy):
    i = np.clip(np.round((np.asarray(dy) + HALF) / STEP).astype(int), 0, e.shape[0] - 1)
    j = np.clip(np.round((np.asarray(dx) + HALF) / STEP).astype(int), 0, e.shape[1] - 1)
    return e[i, j]
