"""Structural colour: a layered or thin film reflects one wavelength band, and that band slides towards blue as the light comes in steeper:
lambda(a) = lambda(0) sqrt(1 - (sin a / n)^2). So tilting the animal is one number applied to every place's own dominant wavelength.

    dominant(rgb)            nanometres (nan in the purples) and purity, in the plane of CIE x, y about D65
    tilt(rgb, f)             every colour with its dominant wavelength multiplied by f, purity kept
    film(nm, angle, n)       the colour of a free film of chitin that thick, relative to a white sheet
"""
import numpy as np

# Wyman, Sloan and Shirley's fits to the CIE 1931 functions (JCGT 2013, public formulae)
WL = np.arange(400., 681., 1.)


def cmf(w):
    g = lambda m, a, b: np.exp(-.5 * ((w - m) * np.where(w < m, a, b)) ** 2)      # noqa: E731
    x = .362 * g(442.0, .0624, .0374) + 1.056 * g(599.8, .0264, .0323) - .065 * g(501.1, .0490, .0382)
    y = .821 * g(568.8, .0213, .0247) + .286 * g(530.9, .0613, .0322)
    z = 1.217 * g(437.0, .0845, .0278) + .681 * g(459.0, .0385, .0725)
    return np.stack([x, y, z], -1)


M = np.array([[.4124564, .3575761, .1804375], [.2126729, .7151522, .0721750], [.0193339, .1191920, .9503041]])
MI = np.linalg.inv(M)
D65 = np.array([.31271, .32902])
_c = cmf(WL)
LOC = _c[:, :2] / _c.sum(1, keepdims=True) - D65
ANG = np.unwrap(np.arctan2(LOC[:, 1], LOC[:, 0]))          # falls from the blue end to the red end
RAD = np.hypot(LOC[:, 0], LOC[:, 1])
LO, HI = 440., 640.                                         # past these the angle hardly moves


def dominant(rgb):
    X = np.maximum(rgb, 0) @ M.T
    s = np.maximum(X.sum(-1), 1e-12)
    d = X[..., :2] / s[..., None] - D65
    a = np.arctan2(d[..., 1], d[..., 0])
    lo, hi = ANG.min(), ANG.max()
    a = np.where(a < lo, a + 2 * np.pi, a)
    a = np.where(a > hi, a - 2 * np.pi, a)
    i = np.argsort(ANG)
    w = np.interp(a, ANG[i], WL[i], left=np.nan, right=np.nan)
    r = np.interp(np.nan_to_num(w, nan=550), WL, RAD)
    return w, np.clip(np.hypot(d[..., 0], d[..., 1]) / r, 0, 1)


def tilt(rgb, f, amount=1.0, energy=.5):
    """f may be a field. Purples (no dominant wavelength) keep their colour.
    energy: 0 keeps the luminance, 1 the energy (blue light of one energy is far darker than green); a real band lies between."""
    w, p = dominant(rgb)
    ok = np.isfinite(w)
    v = np.clip(np.where(ok, w, 550) * f, LO, HI)
    k = WL.searchsorted(v).clip(0, len(WL) - 1)
    xy = LOC[k] * p[..., None] + D65
    Y = np.maximum(rgb, 0) @ M[1]
    V = lambda q: np.interp(q, WL, _c[:, 1])      # noqa: E731
    Y0, Y = Y, Y * (1 - p + p * (V(v) / np.maximum(V(np.where(ok, w, 550)), 1e-3)) ** energy).clip(.1, 3)
    X = np.stack([xy[..., 0] / xy[..., 1] * Y, Y, (1 - xy.sum(-1)) / xy[..., 1] * Y], -1)
    o = X @ MI.T
    lo = np.minimum(o.min(-1), 0)[..., None]                # into the screen's gamut, by mixing white: luminance kept
    t = np.where(lo < 0, -lo / np.maximum(Y[..., None] - lo, 1e-12), 0)
    o = o + (Y[..., None] - o) * t
    a = (ok * amount)[..., None]
    return rgb * (1 - a) + o * a


def film(nm, angle=0., n=1.56):
    c = np.sqrt(1 - (np.sin(np.radians(angle)) / n) ** 2)
    r = ((n - 1) / (n + 1)) ** 2
    d = 4 * np.pi * n * c * np.asarray(nm)[..., None] / WL
    R = 4 * r * np.sin(d / 2) ** 2 / ((1 - r) ** 2 + 4 * r * np.sin(d / 2) ** 2)
    S = np.ones_like(WL)
    X = (R * S) @ _c / (_c.sum(0) * np.array([1, 1, 1]))
    return X @ np.diag((M.sum(1))) @ MI.T                    # equal energy white put on the screen's white
