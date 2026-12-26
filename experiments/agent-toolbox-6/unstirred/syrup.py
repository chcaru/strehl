"""The law of the syrup, and a renderer that never resamples the picture twice.

Lengths are in heights of the animal's frame, origin at its middle, y down. A stir is one centre and one
curve: the angle through which the ring at each distance has turned. A thin layer of syrup between two
walls obeys  u'' + u'/r - u/r^2 - u/L^2 = 0  away from the driver (slow flow with the drag of the walls;
L is the gap over the root of twelve). A driver on the ring r = a gives I1(r/L) inside and K1(r/L)
outside. Turnings about one centre add up, whatever their radius, so a stir stays one exact formula.
"""

from concurrent.futures import ThreadPoolExecutor
import cv2, numpy as np
from scipy.special import i1e, k1e

TIP = 0.030  # half the width of the finger
N, RMAX = 512, 1.6  # the curve is kept at N distances up to RMAX
STEP = (N - 1) / RMAX


def ring(a, law):
    """Angle turned at each distance for one unit turned by the finger at distance a."""
    r = np.maximum(np.arange(N) / STEP, 1e-5)
    out = np.zeros(N)
    s = np.linspace(-1, 1, 13)
    for ds, w in zip(s, 1 - s * s):
        b = max(a + ds * TIP, 1e-3)
        lo, hi = np.minimum(r, b), np.maximum(r, b)
        out += w * i1e(lo / law) * k1e(hi / law) * np.exp((lo - hi) / law) / r
    return out / np.interp(a, r, out)


def slopes(p):
    g = np.zeros_like(p)
    g[1:-1] = (p[2:] - p[:-2]) / 2
    return g


def to_linear(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


_l = np.linspace(0, 1, 65536)
SHOW = (
    np.where(_l <= 0.0031308, _l * 12.92, 1.055 * np.maximum(_l, 1e-9) ** (1 / 2.4) - 0.055) * 255 + 0.5
).astype(np.uint8)


def show(linear16):
    return np.take(SHOW, linear16)


class Dish:
    """The picture as a pyramid in linear light (16 bit); `draw` runs each sample back to its source."""

    def __init__(s, level0, top, height, midx, card=None):
        s.top, s.H, s.midx, s.card = top, height, midx, card
        s.pyr = [level0]
        while min(s.pyr[-1].shape[:2]) > 8:
            h, w = s.pyr[-1].shape[:2]
            s.pyr.append(
                cv2.resize(s.pyr[-1], ((w + 1) // 2, (h + 1) // 2), interpolation=cv2.INTER_AREA)
            )
        s.sizes = [p.shape[:2] for p in s.pyr]
        if card:
            s.tex = [s._up(p) for p in s.pyr]
            s.pyr = s.pyr[:1]

    def _up(s, p):
        t = s.card.empty((1, 3) + p.shape[:2], device="cuda")
        for y in range(0, p.shape[0], 256):
            t[0, :, y : y + 256] = (
                s.card.from_numpy(p[y : y + 256].astype(np.float32)).cuda().permute(2, 0, 1)
            )
        return t

    def _band(s, y0, y1, W, H, stirs, step, cx, cy, ss):
        t = s.card
        if t:
            sin, cos, sqrt, log2, floor = t.sin, t.cos, t.sqrt, t.log2, t.floor
            ax = lambda a, b: t.arange(a, b, device="cuda", dtype=t.float32)
        else:
            sin, cos, sqrt, log2, floor = np.sin, np.cos, np.sqrt, np.log2, np.floor
            ax = lambda a, b: np.arange(a, b, dtype=np.float32)
        X, Y = ax(0, W)[None, :], ax(y0, y1)[:, None]
        acc = 0
        for k in range(ss * ss):
            u, v = (k % ss + (k // ss + 0.5) / ss) / ss, (k // ss + (k % ss + 0.5) / ss) / ss
            x = (X + u - W / 2) * step + cx + 0 * Y
            y = (Y + v - H / 2) * step + cy + 0 * X
            a, b, c, d = 1 + 0 * x, 0 * x, 0 * x, 1 + 0 * x
            for px, py, p, g in reversed(stirs):
                dx, dy = x - px, y - py
                r = sqrt(dx * dx + dy * dy) + 1e-7
                f = (r * STEP).clip(0, N - 1.01)
                i = f.long() if t else f.astype(np.int32)
                q = f - i
                p0, m0, m1 = p[i], g[i], g[i + 1]
                e = p[i + 1] - p0
                n1, n2 = 3 * e - 2 * m0 - m1, m0 + m1 - 2 * e
                th = -(p0 + q * (m0 + q * (n1 + q * n2)))
                dt = -(m0 + q * (2 * n1 + 3 * q * n2)) * STEP
                co, si = cos(th), sin(th)
                wx, wy = co * dx - si * dy, si * dx + co * dy
                x, y = px + wx, py + wy
                ga, gb = dt * dx / r, dt * dy / r
                m = co - wy * ga, -si - wy * gb, si + wx * ga, co + wx * gb
                a, b, c, d = (
                    m[0] * a + m[1] * c,
                    m[0] * b + m[1] * d,
                    m[2] * a + m[3] * c,
                    m[2] * b + m[3] * d,
                )
            q = (a * a + b * b + c * c + d * d) / 2
            big = sqrt(q + sqrt((q * q - 1).clip(0, None)))  # the longest stretch
            lod = log2(big * (step * s.H / ss)).clip(0, len(s.sizes) - 1.01)
            l0 = floor(lod)
            fr = lod - l0
            fx, fy = x * s.H + s.midx, y * s.H + s.top + s.H / 2
            for l in range(int(l0.min()), int(l0.max()) + 2):
                w = (l0 == l) * (1 - fr) + (l0 == l - 1) * fr
                if not (w > 0).any():
                    continue
                h_, w_ = s.sizes[l]
                z = 2.0**-l
                if t:
                    acc = (
                        acc
                        + w
                        * t.nn.functional.grid_sample(
                            s.tex[l],
                            t.stack([fx * z / w_ * 2 - 1, fy * z / h_ * 2 - 1], -1)[None],
                            align_corners=False,
                        )[0]
                    )
                else:
                    acc = acc + w[..., None] * cv2.remap(
                        s.pyr[l],
                        (fx * z - 0.5).astype(np.float32),
                        (fy * z - 0.5).astype(np.float32),
                        cv2.INTER_LINEAR,
                        borderMode=cv2.BORDER_CONSTANT,
                    )
        acc = acc / ss / ss + 0.5
        return (
            acc.permute(1, 2, 0).clamp(0, 65535).cpu().numpy().astype(np.uint16)
            if t
            else acc.clip(0, 65535).astype(np.uint16)
        )

    def draw(s, W, H, stirs, zoom=1.0, cx=0.0, cy=0.0, ss=4, band=128):
        """zoom: frame heights that fill the picture's height. ss x ss samples a pixel. Returns bytes to show."""
        o = np.empty((H, W, 3), np.uint8)
        f = lambda p: s.card.from_numpy(p.astype(np.float32)).cuda() if s.card else p.astype(np.float32)
        S = [(x, y, f(p), f(slopes(p))) for x, y, p in stirs]

        def one(y0):
            y1 = min(H, y0 + band)
            o[y0:y1] = show(s._band(y0, y1, W, H, S, zoom / H, cx, cy, ss))

        if s.card:
            band = max(64, 1500000 // W)
            [one(y) for y in range(0, H, band)]
        else:
            with ThreadPoolExecutor(4) as pool:
                list(pool.map(one, range(0, H, band)))
        return o
