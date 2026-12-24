import numpy as np
from see import dec
def L(a):
    y = dec(a.astype(np.float32) / 65535) @ np.array([.2126, .7152, .0722], np.float32)
    return np.where(y > .008856, 116 * np.cbrt(y) - 16, 903.3 * y)
