"""One display transform for every arm of a picture, and the sheets.

fit(subject, fold) finds the 3 x 3 matrix that takes the prototype's own camera colours to the engine master's colours, once a subject.
show(v, m, ev, black) = matrix, exposure, black, one shoulder on the largest channel (hue kept), sRGB curve, 8 bits.
"""
import cv2
import numpy as np
import tifffile

import columns as C


def master(subject):
    f = C.ROOT / subject / 'master-half.npy'
    if not f.exists():
        m = tifffile.memmap(C.S[subject]['master'], mode='r')
        np.save(f, np.stack([cv2.resize(np.ascontiguousarray(m[..., i]), (4752, 3168), interpolation=cv2.INTER_AREA) for i in range(3)], -1))
    return np.load(f, mmap_mode='r')


def fit(subject, fold, rect=None):
    x, y, w, h = rect or (0, 0, fold.shape[1], fold.shape[0])
    a = cv2.GaussianBlur(fold, (0, 0), 6)[8::16, 8::16].reshape(-1, 3)
    b = cv2.GaussianBlur(np.array(master(subject)[y:y + h, x:x + w]), (0, 0), 6)[8::16, 8::16].reshape(-1, 3)
    ok = (a.max(1) < 9000) & (a.min(1) > 2)
    a, b = a[ok], b[ok]
    q = 1 / np.sqrt(np.maximum(a.mean(1), 0) + 20)[:, None]
    return np.linalg.lstsq(a * q, b * q, rcond=None)[0].T.astype(np.float32)


def show(v, m=None, ev=0., black=0., sat=1., knee=.6, gamma=1.):
    if m is not None:
        v = v @ m.T
    v = np.maximum(v * 2 ** ev - black, 0)
    if sat != 1:
        g = v @ np.array([.2126, .7152, .0722], np.float32)
        v = np.maximum(g[..., None] + (v - g[..., None]) * sat, 0)
    p = v.max(-1, keepdims=True)
    t = np.where(p > knee, knee + (1 - knee) * (1 - np.exp(-(p - knee) / (1 - knee))), p)
    v = v * (t / np.maximum(p, 1e-9))
    v = np.where(v < .0031308, 12.92 * v, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - .055) ** gamma
    return (np.clip(v, 0, 1) * 255 + .5).astype(np.uint8)


def up(v):
    return np.ascontiguousarray(np.rot90(v))


def save(path, rgb, q=92):
    cv2.imwrite(str(path), rgb[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, q] if str(path).endswith('jpg') else [])


def label(im, text, size=.6):
    im = im.copy()
    cv2.putText(im, text, (10, int(26 * size / .6)), cv2.FONT_HERSHEY_SIMPLEX, size, (0, 0, 0), 4, cv2.LINE_AA)
    cv2.putText(im, text, (10, int(26 * size / .6)), cv2.FONT_HERSHEY_SIMPLEX, size, (235, 235, 235), 1, cv2.LINE_AA)
    return im


def row(ims, gap=6):
    h = max(i.shape[0] for i in ims)
    out = []
    for i in ims:
        out += [np.pad(i, ((0, h - i.shape[0]), (0, 0), (0, 0)), constant_values=24), np.full((h, gap, 3), 24, np.uint8)]
    return np.concatenate(out[:-1], 1)


def grid(rows, gap=6):
    w = max(r.shape[1] for r in rows)
    out = []
    for r in rows:
        out += [np.pad(r, ((0, 0), (0, w - r.shape[1]), (0, 0)), constant_values=24), np.full((gap, w, 3), 24, np.uint8)]
    return np.concatenate(out[:-1], 0)


def fitin(v, long):
    s = long / max(v.shape[:2])
    return cv2.resize(v, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
