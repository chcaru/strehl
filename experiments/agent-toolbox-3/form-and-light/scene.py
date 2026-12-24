"""One open picture with its form: every field answers at any rectangle and any zoom, and every number that steers it is taken once, on the cells.

    s = Scene('st', lam=30)            the whole picture at 1/4 (level 4)
    s = s.at(level=1, rect=(x, y, w, h))   the same program, native pixels of a rectangle (upright master px)

Units: lengths in master px, light in the master's own scale, angles in degrees."""
import copy
import json

import numpy as np
import tifffile
from scipy import ndimage as nd

import form as fm
import light as lt
from kit import DATA, Y, cv2, picture

CELL = 16


class Scene:
    def __init__(self, name, lam=6.0, level=4, **kw):
        self.name, self.F = name, fm.form(name, lam=lam, **kw)
        self.m = self.F['m']
        self.small = picture(name, 4)
        self.at_(level, None)

    def at(self, level=4, rect=None):
        s = copy.copy(self)
        s.at_(level, rect)
        return s

    def at_(self, level, rect):
        h, w = self.m.shape[0] * CELL, self.m.shape[1] * CELL
        self.level, self.pad = level, 0 if rect is None else 160 // level * level
        if rect is None:
            self.rect = (0, 0, w, h)
            self.light = self.small if level == 4 else picture(self.name, level)
            self.cut = (slice(None), slice(None))
        else:
            x, y, rw, rh = rect
            x0, y0, x1, y1 = max(x - self.pad, 0), max(y - self.pad, 0), min(x + rw + self.pad, w), min(y + rh + self.pad, h)
            self.rect = (x0, y0, x1 - x0, y1 - y0)
            self.light = self.read(x0, y0, x1, y1)
            self.cut = (slice((y - y0) // level, (y - y0 + rh) // level), slice((x - x0) // level, (x - x0 + rw) // level))
        self.shape = self.light.shape[:2]

    def read(self, x0, y0, x1, y1):
        j = json.load(open(f'{DATA}/{self.name}.json'))
        a = np.rot90(tifffile.memmap(j['master'], mode='r'), j['rot'])[y0:y1, x0:x1]
        a = np.asarray(a, np.float32)
        n = self.level
        return a if n == 1 else a[:a.shape[0] // n * n, :a.shape[1] // n * n].reshape(a.shape[0] // n, n, a.shape[1] // n, n, 3).mean((1, 3))

    # fields of cells at the pixels asked for
    def up(self, q, carry=True):
        q = np.asarray(fm.fill(q, self.m) if carry else q, np.float32)
        x0, y0 = self.rect[:2]
        y, x = np.mgrid[:self.shape[0], :self.shape[1]].astype(np.float32)
        return cv2.remap(q, ((x + .5) * self.level + x0) / CELL - .5, ((y + .5) * self.level + y0) / CELL - .5, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)

    def blur(self, v, px):
        return cv2.GaussianBlur(v, (0, 0), px / self.level) if px / self.level > .3 else v

    # what is there
    def matte(self, core=2, halo=.25):
        if not hasattr(self, 'lo'):
            L = cv2.GaussianBlur((self.small @ Y).astype(np.float32), (0, 0), 1.2)
            g = L[fm.up(self.m.astype(np.float32), L.shape) < .01]
            self.lo = max(np.percentile(g, 99) * 1.3, 1e-5) if g.size else 1e-5
        L = self.blur((self.light @ Y).astype(np.float32), 4.8)
        inside = np.clip(self.up(nd.binary_erosion(self.m, iterations=core, border_value=1) * 1., False), 0, 1)
        cells = np.clip(self.up(nd.binary_dilation(self.m) * 1., False), 0, 1)
        # at the outline a pixel must stand over the ground AND over a share of the light beside it, or a strong gain shows the animal's own glow on the ground
        lo = np.log2(np.maximum(self.lo, halo * 2 ** self.up(self.present(3.0))))
        k = self.blur(lt.step(np.log2(np.maximum(L, 1e-7)), lo, lo + 1).astype(np.float32), 3.2)
        o = np.maximum(inside, k * cells)
        # outside the animal's cells nothing is let through, so the ground is exactly 0 and not nearly
        return np.where((o < .02) | (self.up(nd.binary_dilation(self.m, iterations=2) * 1., False) < .5), 0, o)[..., None]

    def present(self, s=9.0):
        return lt.present(self.small, self.F, s)

    def grain(self, px=36, limit=3.0):
        """The captured fine structure in stops against the light round it: what a new light keeps of the surface."""
        l = np.log2(np.maximum(self.light @ Y, 1e-6)).astype(np.float32)
        return np.clip(l - self.blur(l, px), -limit, limit)

    def facing(self, s=2.0, grain=0.0):
        """Which way each pixel faces. grain > 0 tilts it by the captured fine structure read as height: a guess at the relief, not a measurement."""
        n = self.up(lt.calm(self.F, s))
        n = n / np.maximum(n[..., 2:], .12)
        if grain:
            h = self.blur(self.grain(), 5)
            k = grain / self.level * 4
            g = [np.clip(cv2.Sobel(h, cv2.CV_32F, *d, ksize=3) / 8 * 1.0, -.6, .6) * k for d in ((1, 0), (0, 1))]
            n = np.stack([n[..., 0] - g[0], n[..., 1] - g[1], np.ones(self.shape, np.float32)], -1)
        return n / np.linalg.norm(n, axis=-1, keepdims=True)

    # what is wanted
    def even(self, level=1.0, s=9.0, over=.5, most=5.0):
        """A gain that takes the present light off, broad patches of the lamps too; the median place gains `level` stops."""
        P = self.present(s)
        g = np.clip(np.median(P[self.m]) + level - P, -most - 1, most) - lt.patches(self.small, self.F, P, over=over)
        return 2 ** self.up(nd.gaussian_filter(fm.fill(g, self.m), .7))[..., None]

    def lit(self, lamps, sky=.08, wrap=0.0, s=2.0):
        """A gain of mean 1 over the animal: chosen lamps with the animal's own shadows."""
        t = lt.lit(self.F, lamps, sky, wrap, s)
        return np.maximum(self.up(nd.gaussian_filter(fm.fill(t / t[self.m].mean(), self.m), .7)), 0)[..., None]

    def shine(self, surround, lobe=8.0, s=6.0, grain=0.5, law=None):
        """The light a mirror-like skin would send to the lens from a chosen surrounding (zenith down 0..180, azimuth across -180..180, 4 px a degree)."""
        r = lt.mirror(self.facing(s, grain))
        z = np.degrees(np.arccos(np.clip(r[..., 2], -1, 1)))
        a = np.degrees(np.arctan2(-r[..., 1], r[..., 0]))
        E = surround if surround.ndim == 3 else surround[..., None]
        W = E.shape[1]
        E = cv2.GaussianBlur(np.hstack([E, E, E]).astype(np.float32), (0, 0), lobe * 4)
        E = E.reshape(E.shape[0], 3 * W, -1)[:, W:2 * W]
        o = cv2.remap(E, ((a + 180) * 4).astype(np.float32), (z * 4).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        o = o.reshape(*self.shape, -1)
        return o if law is None else o * law(z / 2)


def law(angles, colours, white=.12, even=.8):
    """A skin's mirror colour by the angle of incidence, from places where it was read."""
    c = np.asarray(colours, float)

    def f(i):
        q = np.stack([np.interp(i, angles, c[:, k]) for k in range(3)], -1).astype(np.float32)
        q = (1 - white) * q + white
        return q / (q @ Y)[..., None] ** even
    return f


def around():
    """Zenith and azimuth of every place of a surrounding, and its direction."""
    Z, A = np.mgrid[0:720, 0:1440] / 4.
    A = A - 180
    d = np.stack([np.sin(np.radians(Z)) * np.cos(np.radians(A)), -np.sin(np.radians(Z)) * np.sin(np.radians(A)), np.cos(np.radians(Z))], -1)
    return Z, A, d


def glow(z, a, high, wide):
    """A light without an edge in the surrounding."""
    Z, A, _ = around()
    return np.exp(-.5 * ((Z - z) / high) ** 2 - .5 * (((A - a + 180) % 360 - 180) / wide) ** 2)
