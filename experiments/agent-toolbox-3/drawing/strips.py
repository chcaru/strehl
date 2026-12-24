"""Two primitives for things that run along a line: `trace` finds the line, `Sheet` is the piece of the animal between two lines.

A sheet has its own coordinates: s, the distance along (px, from a stated end), and t, 0 on one line and 1 on the other. What is
captured in one sheet can be laid into another; scale along is kept, scale across follows the two lines."""
import cv2
import numpy as np
from scipy.interpolate import LinearNDInterpolator


def even(p, step=1.0):
    p = np.asarray(p, float)
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    n = np.arange(0, d[-1], step)
    return np.stack([np.interp(n, d, p[:, 0]), np.interp(n, d, p[:, 1])], 1)


def smooth(p, s):
    k = np.exp(-.5 * (np.arange(-3 * s, 3 * s + 1) / s) ** 2)
    k /= k.sum()
    n = len(k) // 2
    q = np.vstack([2 * p[0] - p[n:0:-1], p, 2 * p[-1] - p[-2:-n - 2:-1]])
    return np.stack([np.convolve(q[:, i], k, 'valid') for i in (0, 1)], 1)


def trace(lum, hint, reach=14, stiff=3.0, sm=12):
    """The bright ridge nearest a rough line: the best path across the normals, by dynamic programming. Fitted once, then kept."""
    p = smooth(even(hint, 2), 20)
    t = np.gradient(p, axis=0)
    t /= np.hypot(*t.T)[:, None]
    n = np.stack([-t[:, 1], t[:, 0]], 1)
    o = np.arange(-reach, reach + 1)
    q = p[:, None] + n[:, None] * o[None, :, None]
    g = cv2.GaussianBlur(np.log(np.maximum(lum, 0) + 1e-3), (0, 0), 1.5)
    v = cv2.remap(g, q[..., 0].astype(np.float32), q[..., 1].astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    cost, back = v[0].copy(), np.zeros(v.shape, int)
    for i in range(1, len(v)):
        c = np.stack([np.where((o + k >= -reach) & (o + k <= reach), np.roll(cost, -k), -1e9) - stiff * .05 * abs(k) for k in (-1, 0, 1)])
        back[i] = c.argmax(0) - 1
        cost = c.max(0) + v[i]
    j = [int(cost.argmax())]
    for i in range(len(v) - 1, 0, -1):
        j.append(j[-1] + back[i][j[-1]])
    return even(smooth(q[np.arange(len(v)), j[::-1]], max(sm // 2, 1)), 1)


class Sheet:
    def __init__(self, a, b, before=0):
        """Between lines a (t = 0) and b (t = 1), both starting at the same end. `before` px are added ahead of that end."""
        def ahead(p):
            d = p[0] - p[min(30, len(p) - 1)]
            return np.vstack([p[0] + d / np.linalg.norm(d) * np.arange(before, 0, -1)[:, None], p]) if before else p
        self.a, self.b, self.before = ahead(a), ahead(b), before
        self.n = min(len(self.a), len(self.b))

    def at(self, s, t):
        i = np.clip(np.asarray(s, float) + self.before, 0, None)
        f = lambda p: np.stack([np.interp(i, np.arange(len(p)), p[:, k]) for k in (0, 1)], -1)      # noqa: E731
        return f(self.a) * (1 - np.asarray(t)[..., None]) + f(self.b) * np.asarray(t)[..., None]

    def coords(self, w, h, step=6):
        """s and t at every pixel of a w x h picture; nan outside."""
        s = np.arange(-self.before, self.n - self.before, step)
        t = np.linspace(-.06, 1.06, 40)
        S, T = np.meshgrid(s, t)
        q = self.at(S.ravel(), T.ravel())
        yy, xx = np.mgrid[0:h, 0:w]
        r = LinearNDInterpolator(q, np.stack([S.ravel(), T.ravel()], 1))(np.stack([xx.ravel(), yy.ravel()], 1))
        m = np.zeros((h, w), np.uint8)                       # the triangles also span the hollow side of a bend: keep the sheet only
        rim = np.vstack([self.at(s, np.full(len(s), -.05)), self.at(s[::-1], np.full(len(s), 1.05))])
        cv2.fillPoly(m, [np.round(rim).astype(np.int32)], 1)
        r[m.ravel() == 0] = np.nan
        return r[:, 0].reshape(h, w), r[:, 1].reshape(h, w)


def lay(src, donor, target, w, h):
    """What `donor` holds of picture `src`, in the place of `target`, on a w x h picture; and where it holds anything."""
    s, t = target.coords(w, h)
    ok = np.isfinite(s) & (s < donor.n - donor.before - 1)
    q = donor.at(np.where(ok, s, 0), np.where(ok, t, 0)).astype(np.float32)
    v = cv2.remap(src, q[..., 0], q[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    return np.where(ok[..., None], v, 0), ok, s, t
