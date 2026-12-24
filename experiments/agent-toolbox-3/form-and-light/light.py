"""Light as something laid on a form: what is there now, what is wanted, and the two ways to get from one to the other.

present(a, F)     the light the animal shows now, smoothed along the animal and never across its outline (cells)
lamp(n, ...)      a chosen light as a function of facing
mirror(n)         where a mirror with that facing looks
matte(a, F)       the animal at the picture's own pixels, 0..1; the ground is exactly 0"""
import numpy as np
from scipy import ndimage as nd

from form import up, way
from kit import Y, cv2


def soft(m, s, *v):
    """Gaussian means within the mask m."""
    g = lambda q: nd.gaussian_filter(q, s, mode='constant')      # noqa: E731
    d = g(m.astype(float))
    return [np.where(m > 0, g(q * m) / np.maximum(d, 1e-6), 0) for q in v]


def present(a, F, s=9.0, floor=1e-5):
    """Local light in stops (the mean of the logarithm, so a glint counts for its place and not for its power)."""
    L = cv2.resize(np.log2(np.maximum(a @ Y, floor)).astype(np.float32), F['m'].shape[::-1], interpolation=cv2.INTER_AREA)
    m = nd.binary_erosion(F['m'], iterations=1) | False
    p, = soft(m, s, L)
    i = nd.distance_transform_edt(~m, return_distances=False, return_indices=True)
    return p[tuple(i)]


def step(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def matte(a, F, lo=None, core=5):
    """Soft edge at the picture's pixels: lit pixels inside the form's cells, and everything well inside it."""
    L = cv2.GaussianBlur((a @ Y).astype(np.float32), (0, 0), 1.2)
    g = L[up(F['m'].astype(np.float32), L.shape) < .01]
    lo = lo or max(np.percentile(g, 99) * 1.3, 1e-5)
    inside = np.clip(up(nd.binary_erosion(F['m'], iterations=core, border_value=1).astype(np.float32), L.shape), 0, 1)
    cells = np.clip(up(nd.binary_dilation(F['m'], iterations=1).astype(np.float32), L.shape), 0, 1)
    k = cv2.GaussianBlur(step(np.log2(np.maximum(L, 1e-7)), np.log2(lo), np.log2(lo) + 1.0).astype(np.float32), (0, 0), .8)
    o = np.maximum(inside, k * cells)
    return np.where(o < .02, 0, o)


def mirror(n):
    """The direction a mirror sends into a lens straight above."""
    return 2 * n[..., 2:] * n - np.array([0, 0, 1.0])


def panel(r, zenith, azimuth, wide, high, edge=6):
    """A soft-edged panel seen in direction r: 1 inside. Angles in degrees."""
    c = way(zenith, azimuth)
    u = np.cross([0, 0, 1.0], c)
    u /= np.linalg.norm(u) + 1e-9
    v = np.cross(c, u)
    f = r @ c
    x, y = np.degrees(np.arctan2(r @ u, f)), np.degrees(np.arctan2(r @ v, f))
    return step(wide / 2 - np.abs(x), -edge / 2, edge / 2) * step(high / 2 - np.abs(y), -edge / 2, edge / 2) * (f > 0)


def patches(a, F, P, s=1.8, over=1.0):
    """How many stops the lamps' own broad reflections stand over the light round them; a glint is too small to count."""
    return np.maximum(present(a, F, s) - P - over, 0)


def calm(F, s=2.0):
    """Facing averaged over s cells: what a light may follow without showing the depth page's grain."""
    m = F['m']
    n = np.zeros(F['n'].shape)
    for p in np.unique(F['part']) if 'part' in F else [0]:      # never across a seam
        q = m & (F['part'] == p) if 'part' in F else m
        n[q] = np.stack([soft(q, s, F['n'][..., i])[0] for i in range(3)], -1)[q]
    n = n[tuple(nd.distance_transform_edt(~m, return_distances=False, return_indices=True))]
    return n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-6)


def lit(F, lamps, sky=.08, wrap=.0, s=2.0):
    """Light that falls on each place: (zenith, azimuth, strength, softness of the shadow) each, with the animal's own shadow; sky: light from all round, less in the clefts."""
    from form import reach, shelter
    n = calm(F, s)
    t = sky * shelter(F['z'], F['m'])
    for ze, az, p, w in lamps:
        d = way(ze, az)
        t = t + p * np.clip((n @ d + wrap) / (1 + wrap), 0, 1) * nd.gaussian_filter(reach(F['z'], F['m'], d, soft=w), 1.0)
    return t
