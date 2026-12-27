"""Light to the screen's numbers and back, and a small copy, averaged in linear light."""
import cv2, numpy as np


def dec(x): return np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4).astype(np.float32)
def enc(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= .0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - .055)


def small(a, long):
    k = max(1, max(a.shape[:2]) // (long * 2)); mx = np.iinfo(a.dtype).max
    h, w = a.shape[0] // k * k, a.shape[1] // k * k
    o = np.concatenate([dec(a[y:y + 64 * k][:h - y, :w].astype(np.float32) / mx).reshape(-1, k, w // k, k, 3).mean((1, 3)) for y in range(0, h, 64 * k)])
    s = long / max(o.shape[:2])
    return enc(cv2.resize(o, None, fx=s, fy=s, interpolation=cv2.INTER_AREA))
