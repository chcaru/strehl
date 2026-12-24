"""Shared: the beetle's shape from the stack's own depth map, on cells of 16 px, upright (head up).

SCALE: cells of height a plane. From discs.py: a glint's disc grows by 1.75 px of radius a plane, so a plane is 1.75 / NA px of height. NA = 0.059 at f/8 (0.056 to
0.064; from 15.1 measured near 2.83x by the light proposal, scaled to about 1.35x, DERIVED). 1.75 / 0.059 / 16 = 1.85 cells."""
import os

import numpy as np
from scipy import ndimage as nd

S = 'C:/strehl-scratch/impl/tb2-light-and-develop/'
SCALE = float(os.environ.get('SCALE', 1.85))
CELL_MM = 16 * .00376 / 1.35          # about 0.045 mm; the 1.35 is assumed


def load():
    d = np.rot90(np.load(S + 'depth.npy'), axes=(1, 2)).astype(np.float64)
    m = np.rot90(np.load(S + 'm8.npy')).astype(np.float64)
    m = m[:1188, :792].reshape(594, 2, 396, 2, 3)
    return d[0], d[1], m.mean((1, 3))


def smooth(z, w, s):
    """Weighted plane fit in a Gaussian window: height and both slopes, so that borders do not flatten the slope."""
    y, x = np.mgrid[:z.shape[0], :z.shape[1]].astype(float)
    G = lambda a, oy=0, ox=0: nd.correlate(a, K[(oy, ox)], mode='constant')      # noqa: E731
    r = int(3 * s)
    gy, gx = np.mgrid[-r:r + 1, -r:r + 1]
    g = np.exp(-.5 * (gy ** 2 + gx ** 2) / s ** 2)
    K = {(i, j): g * gy ** i * gx ** j for i in range(3) for j in range(3) if i + j < 3}
    A = np.empty(z.shape + (3, 3)); b = np.empty(z.shape + (3,))
    t = [(0, 0), (1, 0), (0, 1)]
    for i, p in enumerate(t):
        b[..., i] = G(w * z, *p)
        for j, q in enumerate(t):
            A[..., i, j] = G(w, p[0] + q[0], p[1] + q[1])
    A += np.eye(3) * 1e-6
    return np.linalg.solve(A, b[..., None])[..., 0]


def surface(s=5.0, scale=None):
    z, c, m = load()
    scale = scale or SCALE
    # the animal's broad body: the connected area nearer than plane 62 that holds the middle, smoothed; legs and antennae are cut off by an opening
    med = nd.median_filter(z, 9)
    b = nd.binary_opening((med > 58) & (med < 116), np.ones((25, 25)))
    yy, xx = np.mgrid[:z.shape[0], :z.shape[1]]
    lum = nd.gaussian_filter(m @ [.2126, .7152, .0722], 3)
    row = []
    body = np.zeros_like(b)
    # outline by hand, in cells (col left, col right) at rows, read off the lifted picture; between them straight lines
    R = [100, 110, 130, 160, 200, 240, 260, 300, 340, 400, 460, 520, 593]
    L = [165, 143, 122, 104, 80, 68, 60, 46, 38, 33, 31, 31, 34]
    Q = [238, 258, 280, 300, 325, 342, 350, 362, 374, 381, 384, 387, 389]
    l, q = np.interp(yy[:, 0], R, L), np.interp(yy[:, 0], R, Q)
    body = (xx > l[:, None] + 3) & (xx < q[:, None] - 3) & (yy > 100)
    w = body * np.where(c > 4, 1.0, .05)
    out = np.abs(z - nd.median_filter(z, 21)) > 5
    w[out] = 0
    p = smooth(z * scale, w, s)
    n = np.stack([-p[..., 2], -p[..., 1], np.ones(z.shape)], -1)      # x right, y down, z towards the lens
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    # rear edge of the thorax, in cells, by hand: the wing cases lie below it
    rear = np.interp(xx, [60, 100, 140, 180, 208, 236, 280, 320, 350], [258, 250, 247, 254, 268, 253, 247, 249, 256])
    return dict(z=p[..., 0], n=n, body=body, elytra=body & (yy > rear + 4), m=m, raw=z, contrast=c)


def mirror(n, dist_mm=180.):
    """Direction light must come from to be thrown into the lens by a mirror with normal n; the lens at dist_mm (assumed)."""
    h, w = n.shape[:2]
    yy, xx = np.mgrid[:h, :w]
    v = np.stack([(w / 2 - xx) * CELL_MM, (h / 2 - yy) * CELL_MM, np.full((h, w), dist_mm)], -1)
    v /= np.linalg.norm(v, axis=-1, keepdims=True)
    return 2 * (n * v).sum(-1, keepdims=True) * n - v
