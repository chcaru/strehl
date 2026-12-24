"""Shared paths and the one display transform."""
import json
import os

os.environ.setdefault('OMP_NUM_THREADS', '1')
import cv2  # noqa: E402
import numpy as np  # noqa: E402

cv2.setNumThreads(1)
DATA = 'G:/strehl-work/tb3-form-and-light/data'
OUT = 'G:/strehl-work/tb3-form-and-light/out'
for _d in (DATA, OUT):
    os.makedirs(_d, exist_ok=True)
Y = np.array([.2126, .7152, .0722], np.float32)


def picture(name, level=4):
    """The captured scene light, upright."""
    r = json.load(open(f'{DATA}/{name}.json'))['rot']
    return np.ascontiguousarray(np.rot90(np.load(f'{DATA}/{name}-m{level}.npy'), r))


def show(lin, ev=0.0):
    """The one display transform of every arm: 2^ev, a shoulder on the largest channel from 0.7 up (hue kept), the sRGB curve."""
    x = np.maximum(lin * 2.0 ** ev, 0)
    m = x.max(-1, keepdims=True)
    t = np.where(m > .7, .7 + .3 * (1 - np.exp(-(m - .7) / .3 * .5)), m)
    x = x * (t / np.maximum(m, 1e-9))
    return np.where(x <= .0031308, 12.92 * x, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - .055)


def save(path, srgb, q=93):
    a = (np.clip(srgb, 0, 1) * 255 + .5).astype(np.uint8)
    if a.ndim == 3:
        a = a[..., ::-1]
    cv2.imwrite(path, a, [cv2.IMWRITE_JPEG_QUALITY, q] if path.endswith('.jpg') else [])


def small(a, long_edge):
    f = long_edge / max(a.shape[:2])
    return cv2.resize(a, None, fx=f, fy=f, interpolation=cv2.INTER_AREA) if f < 1 else a


def row(pics, gap=8, v=.35):
    h = max(p.shape[0] for p in pics)
    q = []
    for p in pics:
        p = p if p.ndim == 3 else np.repeat(p[..., None], 3, 2)
        q += [np.pad(p, ((0, h - p.shape[0]), (0, 0), (0, 0)), constant_values=0), np.full((h, gap, 3), v)]
    return np.concatenate(q[:-1], 1)
