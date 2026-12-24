"""form.py: hand-laid light, as stops on a grid of 16 px, and the light on the rounded back from the stack's own depth.

The depth file is far too rough and too often wrong on a shiny shell to be lit itself. A smooth surface of the fourth order
is fitted through it inside the wing cases' outline, robustly, and that surface is lit. Its steepness is ASSUMED (the
flank at the 97th percentile leans 48 degrees), since the height of a plane is not known.
"""
import numpy as np, cv2
from place import D
import hands


def mask(points, shape, soft):
    m = np.zeros(shape, np.float32); cv2.fillPoly(m, [np.round(np.array(points, float)[:, ::-1] / 16 * 16).astype(np.int32)], 1., shift=4); return cv2.GaussianBlur(m, (0, 0), soft)


def dome(lamp, shape, z, q):
    b = mask(hands.WINGS, shape, .5); r, c = np.mgrid[0:shape[0], 0:shape[1]].astype(float)
    r0, c0 = np.average(r, weights=b), np.average(c, weights=b); X = lambda r, c: np.stack([((c - c0) / 90) ** i * ((r - r0) / 120) ** j for i in range(5) for j in range(5 - i)], -1)
    ok = (b > .9) & (q > 8); A, t = X(r[ok], c[ok]), z[ok].astype(float); w = np.ones(len(t))
    for _ in range(12): k = np.linalg.lstsq(A * w[:, None], t * w, rcond=None)[0]; w = 1 / (1 + ((t - A @ k) / 4) ** 2)
    print('depth fit: %d cells, half of them within %.1f planes' % (ok.sum(), np.median(np.abs(t - A @ k))))
    gy, gx = np.gradient(X(r, c) @ k); s = np.tan(np.radians(48)) / np.percentile(np.hypot(gx, gy)[b > .5], 97)
    n = np.dstack([-gx * s, -gy * s, np.ones_like(gx)]); n /= np.linalg.norm(n, axis=-1, keepdims=True); l = np.array(lamp, float); l /= np.linalg.norm(l)
    return np.clip(n @ l, 0, 1), mask(hands.WINGS, shape, 3.)


def stops():
    """-> grid (594, 396) of stops"""
    d = np.load(D + 'depth-up.npy'); shape = d[0].shape; G = np.zeros(shape, np.float32)
    f, m = dome(hands.LAMP, shape, d[0], d[1]); G += (m * np.log2(hands.DOME_FLOOR + hands.DOME_TOP * f ** hands.DOME_POWER) + (1 - m) * hands.REST).astype(np.float32)
    r, c = np.mgrid[0:shape[0], 0:shape[1]].astype(np.float32) * 16 + 8
    for (y, x), (ry, rx), ev in hands.SPOTS.values(): G += (ev * np.exp(-(((r - y) / ry) ** 2 + ((c - x) / rx) ** 2))).astype(np.float32)
    return G


def gain(G=None):
    """for light.py: stops at any rows and columns of the full-size picture"""
    G = stops() if G is None else G

    def g(r, c):
        a = np.repeat(((c - 8) / 16)[None].astype(np.float32), len(r), 0); b = np.repeat(((r - 8) / 16)[:, None].astype(np.float32), len(c), 1)
        return cv2.remap(G, a, b, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    return g



def fall():
    """for the portrait: light falling away towards the lower edge"""
    a, b, ev = hands.FALL; r = np.arange(594, dtype=np.float32) * 16 + 8; t = np.clip((r - a) / (b - a), 0, 1)
    return gain(np.repeat((ev * t * t * (3 - 2 * t))[:, None], 396, 1).astype(np.float32))


def dodge():
    """for A3: a little more light on the head and on all that is not the wing cases. The back is not touched"""
    shape = (594, 396); m = mask(hands.WINGS, shape, 3.); r, c = np.mgrid[0:shape[0], 0:shape[1]].astype(np.float32) * 16 + 8; rest, ((y, x), (ry, rx), ev) = hands.DODGE
    return gain(((1 - m) * (rest + ev * np.exp(-(((r - y) / ry) ** 2 + ((c - x) / rx) ** 2)))).astype(np.float32))
