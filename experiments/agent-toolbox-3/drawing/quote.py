"""`quote`: fill a mask with the animal's own grain from near by, on the light this place has.

    light  = smooth(M, without the mask)                     what the place is lit like, carried across the mask
    grain  = M / light                                       what the surface is made of
    out    = light(here) * grain(there)                      there = the shift whose grain agrees best round the rim
The search is told where it may look: the same depth (in planes), the same light level, never another mask."""
import cv2
import numpy as np

L = np.array([.25, .6, .15], np.float32)
G = lambda v, s: cv2.GaussianBlur(v, (0, 0), s)                                                     # noqa: E731


def light(P, mask, s):
    w = (mask == 0).astype(np.float32)
    n, d = G(np.maximum(P, 0) * w[..., None], s), G(w, s)
    n2, d2 = G(np.maximum(P, 0) * w[..., None], 3 * s), G(w, 3 * s)
    a = np.clip(d / .15, 0, 1)[..., None]
    return a * n / np.maximum(d, 1e-4)[..., None] + (1 - a) * n2 / np.maximum(d2, 1e-4)[..., None]


def quote(P, mask, depth=None, tile=56, reach=260, s=14, eps=.0015, seed=1, avoid=None):
    """P linear picture, mask uint8. Returns the filled picture and the share of drawn light."""
    h, w = mask.shape
    rng = np.random.default_rng(seed)
    base = light(P, mask, s)
    grain = np.maximum(P, 0) / (base + eps)
    lg = np.log(grain @ L + .15)
    bl = np.log(base @ L + eps)
    bad = mask if avoid is None else np.maximum(mask, avoid)
    allow = cv2.integral((bad > 0).astype(np.uint8))
    out, wt = np.zeros_like(P), np.zeros((h, w), np.float32)
    done = []
    for ty in range(0, h, tile):
        for tx in range(0, w, tile):
            m = mask[ty:ty + tile, tx:tx + tile]
            if not m.any():
                continue
            ys, xs = np.where(m)
            y0, y1, x0, x1 = ty + ys.min(), ty + ys.max() + 1, tx + xs.min(), tx + xs.max() + 1
            p = 7
            Y0, Y1, X0, X1 = max(0, y0 - p), min(h, y1 + p), max(0, x0 - p), min(w, x1 + p)
            rim = mask[Y0:Y1, X0:X1] == 0
            best = None
            for k in range(420):
                r = reach * (.25 + .75 * rng.random()) if k < 300 else reach * 1.8
                a = rng.random() * 2 * np.pi
                dy, dx = int(r * np.sin(a)), int(r * np.cos(a))
                a0, a1, b0, b1 = Y0 + dy, Y1 + dy, X0 + dx, X1 + dx
                if a0 < 0 or b0 < 0 or a1 > h or b1 > w:
                    continue
                if allow[a1, b1] - allow[a0, b1] - allow[a1, b0] + allow[a0, b0]:
                    continue
                c = 0.0
                if rim.sum() > 20:
                    c += np.abs(lg[Y0:Y1, X0:X1][rim] - lg[a0:a1, b0:b1][rim]).mean()
                c += .35 * abs(bl[(Y0 + Y1) // 2, (X0 + X1) // 2] - bl[(a0 + a1) // 2, (b0 + b1) // 2])
                if depth is not None:
                    c += .03 * abs(float(depth[(Y0 + Y1) // 2, (X0 + X1) // 2]) - float(depth[(a0 + a1) // 2, (b0 + b1) // 2]))
                if best is None or c < best[0]:
                    best = (c, dy, dx)
            if best is None:
                continue
            c, dy, dx = best
            f = np.minimum.outer(np.minimum(np.arange(Y1 - Y0), np.arange(Y1 - Y0)[::-1]) + 1, np.minimum(np.arange(X1 - X0), np.arange(X1 - X0)[::-1]) + 1)
            f = np.clip(f / 6, .05, 1).astype(np.float32)
            out[Y0:Y1, X0:X1] += grain[Y0 + dy:Y1 + dy, X0 + dx:X1 + dx] * f[..., None]
            wt[Y0:Y1, X0:X1] += f
            done.append(c)
    fill = (base + eps) * out / np.maximum(wt, 1e-6)[..., None]
    a = np.clip(G(cv2.dilate(mask, np.ones((3, 3), np.uint8)).astype(np.float32), 1.5), 0, 1) * (wt > 0)
    return P * (1 - a[..., None]) + fill * a[..., None], a, done
