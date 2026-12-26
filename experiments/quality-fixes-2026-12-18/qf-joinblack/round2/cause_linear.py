import numpy as np


def linear(a, x, y):
    fx, fy = np.floor(x).astype(int), np.floor(y).astype(int)
    return sum(abs(1 - j - (y - fy)) * abs(1 - i - (x - fx)) * a[fy + j, fx + i] for j in (0, 1) for i in (0, 1))
