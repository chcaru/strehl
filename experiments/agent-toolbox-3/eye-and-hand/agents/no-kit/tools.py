"""tools.py: colour and tone helpers, all float32."""
import numpy as np, cv2
cv2.setNumThreads(1)

M1 = np.array([[.4122214708, .5363325363, .0514459929], [.2119034982, .6806995451, .1073969566], [.0883024619, .2817188376, .6299787005]], np.float32)
M2 = np.array([[.2104542553, .7936177850, -.0040720468], [1.9779984951, -2.4285922050, .4505937099], [.0259040371, .7827717662, -.8086757660]], np.float32)
M1i, M2i = np.linalg.inv(M1).astype(np.float32), np.linalg.inv(M2).astype(np.float32)
TO2020 = np.array([[.6274, .3293, .0433], [.0691, .9195, .0114], [.0164, .0880, .8956]], np.float32)


def lab(x): return np.cbrt(x @ M1.T) @ M2.T
def unlab(L): return (L @ M2i.T) ** 3 @ M1i.T


def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x < .0031308, 12.92 * x, 1.055 * x ** (1 / 2.4) - .055)


def ss(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def guided(I, r, eps):
    k = (2 * r + 1, 2 * r + 1)
    m = cv2.blur(I, k); v = cv2.blur(I * I, k) - m * m
    a = v / (v + eps)
    return cv2.blur(a, k) * I + cv2.blur(m * (1 - a), k)


def nblur(x, w, s):
    """blur of x that only listens to places with weight w (no bleeding from the black ground)"""
    d = cv2.GaussianBlur(w, (0, 0), s)
    if x.ndim == 3: return cv2.GaussianBlur(x * w[..., None], (0, 0), s) / np.maximum(d, 1e-4)[..., None]
    return cv2.GaussianBlur(x * w, (0, 0), s) / np.maximum(d, 1e-4)


def gamut(L, knee=.75):
    """bring an oklab picture into sRGB: hue and lightness kept, chroma pressed in softly (the last quarter of the way).
    Very light strong colour also gives up a little lightness, so gold stays gold and not cream."""
    C = np.hypot(L[..., 1], L[..., 2]); ok = C > 1e-4
    lo = np.zeros_like(C); hi = np.full_like(C, .40)
    u = L[..., 1:] / np.maximum(C, 1e-4)[..., None]
    for _ in range(9):
        mid = (lo + hi) / 2
        t = unlab(np.concatenate([L[..., :1], u * mid[..., None]], -1))
        inn = (t.min(-1) > -.0005) & (t.max(-1) < 1.0005)
        lo = np.where(inn, mid, lo); hi = np.where(inn, hi, mid)
    q = C / np.maximum(lo, 1e-4)
    q2 = np.where(q < knee, q, knee + (1 - knee) * (1 - np.exp(-(q - knee) / (1 - knee))))
    out = L.copy(); out[..., 1:] = u * (q2 * lo * ok)[..., None]
    return unlab(out)
