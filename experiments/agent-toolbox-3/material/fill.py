import cv2
import numpy as np


def fill(v, hole, good=None, steps=7):
    """Light for `hole` from the nearest places that are not in it: a pyramid of masked means, read smoothly. No grain of its own."""
    good = ~hole if good is None else good & ~hole
    w = good.astype(np.float32)
    a = [(v * w[..., None], w)]
    for _ in range(steps):
        p, m = a[-1]
        d = cv2.pyrDown(p)
        a.append((d.reshape(*d.shape[:2], -1), cv2.pyrDown(m)))
    out = None
    for p, m in a[::-1]:
        q = p / np.maximum(m, 1e-6)[..., None]
        c = np.clip(m * 4, 0, 1)[..., None]
        out = q if out is None else q * c + cv2.pyrUp(out, dstsize=(p.shape[1], p.shape[0])).reshape(p.shape) * (1 - c)
    return np.where(hole[..., None], out, v)
