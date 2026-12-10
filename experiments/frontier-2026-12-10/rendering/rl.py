"""Rendering lab (frontier-rendering-2026-12-10): a Python twin of the desktop's SDR display path and the
shared helpers of this lane's prototypes.

The product path (crates/strehl-edit/src/image.rs, gamut.rs), per pixel, linear BT.709:
  place      luminance (l - black) / (white - black) with a soft toe, one gain for the three channels
  recipe     (neutral here)
  shoulder   above the knee k the largest channel m goes to k + (1-k)(1 - exp(-(m-k)/(1-k))), others scaled
  knee       gamut knee: channel distances below the largest compressed above 0.8 toward the picture's limit
  gamut_map  blend toward the grey of equal luminance until every channel is in 0..1
  encode     sRGB transfer per channel, then the display contrast x + (x^2 (3 - 2x) - x) c per channel

`python rl.py twin <master.tiff> <product 16-bit sRGB tiff>` checks the twin against a product export.
"""
import json
import pathlib
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

KR, KG, KB = 0.2126, 0.7152, 0.0722
SCRATCH = pathlib.Path('C:/strehl-scratch/frontier/rendering')
SHARED = pathlib.Path('C:/strehl-scratch/frontier/shared/rendering')


def luma(v):
    return KR * v[..., 0] + KG * v[..., 1] + KB * v[..., 2]


def srgb_encode(v):
    v = np.clip(v, 0.0, 1.0)
    return np.where(v <= 0.0031308, v * 12.92, 1.055 * np.power(v, 1 / 2.4) - 0.055)


def srgb_decode(v):
    return np.where(v <= 0.04045, v / 12.92, np.power((v + 0.055) / 1.055, 2.4))


class Master:
    def __init__(self, path):
        self.path = str(path)
        with tifffile.TiffFile(self.path) as t:
            d = t.pages[0].tags['ImageDescription'].value
        self.baseline = None
        for line in d.splitlines():
            if line.startswith('DisplayBaseline: '):
                self.baseline = json.loads(line[len('DisplayBaseline: '):])
        self.px = tifffile.memmap(self.path, mode='r')
        self.H, self.W = self.px.shape[:2]
        b = self.baseline
        self.black, self.white, self.contrast = b['black'], b['white'], b['contrast']
        self.egain = b.get('exposure_gain', 1.0)
        self.shoulder = b.get('shoulder')
        self._limit = None

    def crop(self, x, y, w, h):
        return np.asarray(self.px[y:y + h, x:x + w], np.float32)

    def place(self, v):
        l = np.maximum(luma(v), 0)
        s = 1.0 / (self.white - self.black)
        y = (l - self.black) * s
        soft = 0.5 * (y + np.sqrt(y * y + 0.004 ** 2))
        with np.errstate(divide='ignore', invalid='ignore'):
            g = np.where(l > 0, np.minimum(soft / l, s) * self.egain, 0)
        return v * g[..., None].astype(np.float32)

    def limit(self):
        """The picture's 99.9th-percentile channel distance on the product's lattice (gamut.rs)."""
        if self._limit is None:
            step = max(1, int(np.ceil(np.sqrt(self.W * self.H / float(1 << 20)))))
            s = np.asarray(self.px[::step, ::step], np.float32)
            p = self.place(s).reshape(-1, 3)
            vis = luma(p) >= 1.0 / 512.0
            p = p[vis]
            m, lo = p.max(-1), p.min(-1)
            d = ((m - lo) / m)[m > 0]
            k = int(round(0.999 * (len(d) - 1)))
            self._limit = float(np.partition(d, k)[k]) if len(d) >= 100 else 1.0
        return self._limit

    def display(self, v, placed=False, **kw):
        """Product SDR display codes (float 0..1) of linear master samples `v`."""
        p = v if placed else self.place(v)
        return finish(p, self.shoulder, self.limit(), self.contrast, **kw)


def shoulder_fn(v, k):
    m = v.max(-1)
    room = 1 - k
    with np.errstate(over='ignore'):
        rolled = k + room * (1 - np.exp(-(m - k) / room))
    with np.errstate(divide='ignore', invalid='ignore'):
        sc = np.where(m > k, rolled / m, 1.0)
    return v * sc[..., None].astype(np.float32)


def knee_fn(v, limit, T=0.8, P=1.2):
    if not (limit > 1.0):
        return v
    lim = min(limit, 4.0)
    scale = (lim - T) / (((1 - T) / (lim - T)) ** (-P) - 1) ** (1 / P)
    m, lo = v.max(-1), v.min(-1)
    with np.errstate(divide='ignore', invalid='ignore'):
        dd = (m - lo) / m
        x = np.maximum(dd - T, 0) / scale
        comp = T + (dd - T) / np.power(1 + np.power(x, P), 1 / P)
        ratio = np.where((m > 0) & (dd > T), comp / dd, 1.0)
    return m[..., None] - (m[..., None] - v) * ratio[..., None]


def gamut_map(v):
    y = np.clip(luma(v), 0, 1)[..., None]
    with np.errstate(divide='ignore', invalid='ignore'):
        neg = np.where((v < 0) & (y - v > 1e-6), -v / (y - v), 0)
        pos = np.where((v > 1) & (v - y > 1e-6), (v - 1) / (v - y), 0)
    t = np.clip(np.maximum(neg.max(-1, keepdims=True), pos.max(-1, keepdims=True)), 0, 1)
    inside = np.all((v >= 0) & (v <= 1), -1, keepdims=True)
    return np.where(inside, v, np.clip(v + (y - v) * t, 0, 1))


def style(x, c):
    return x + (x * x * (3 - 2 * x) - x) * c


def finish(p, shoulder, limit, contrast, use_shoulder=True, use_style=True):
    v = shoulder_fn(p, shoulder) if (shoulder and use_shoulder) else p
    v = gamut_map(knee_fn(v, limit))
    e = srgb_encode(v)
    return style(e, contrast) if use_style else e


# ---------------------------------------------------------------- OKLab (Ottosson 2020), linear sRGB in
_M1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929],
                [0.2119034982, 0.6806995451, 0.1073969566],
                [0.0883024619, 0.2817188376, 0.6299787005]])
_M2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468],
                [1.9779984951, -2.4285922050, 0.4505937099],
                [0.0259040371, 0.7827717662, -0.8086757660]])


def oklab(rgb_linear):
    lms = np.cbrt(np.maximum(rgb_linear @ _M1.T, 0))
    return lms @ _M2.T


def oklab_inv(lab):
    lms = (lab @ np.linalg.inv(_M2).T) ** 3
    return lms @ np.linalg.inv(_M1).T


def hue_chroma(rgb_linear):
    lab = oklab(rgb_linear)
    return np.degrees(np.arctan2(lab[..., 2], lab[..., 1])), np.hypot(lab[..., 1], lab[..., 2]), lab[..., 0]


# ---------------------------------------------------------------- bands (the audit's finish measure)
SIGMAS = [1, 2, 4, 8, 16]


def bands(img, sigmas=SIGMAS):
    img = img.astype(np.float32)
    prev = img
    out = []
    for s in sigmas:
        g = ndi.gaussian_filter(img, s, mode='nearest')
        out.append(prev - g)
        prev = g
    return out


def transfer(a, b, mask=None, sigmas=SIGMAS):
    rows = []
    for ba, bb in zip(bands(a, sigmas), bands(b, sigmas)):
        if mask is not None:
            ba, bb = ba[mask], bb[mask]
        aa = float(np.sum(ba.astype(np.float64) ** 2))
        ab = float(np.sum(ba.astype(np.float64) * bb))
        g = ab / aa if aa > 0 else float('nan')
        r = float(np.sum((bb - g * ba).astype(np.float64) ** 2)) / aa if aa > 0 else float('nan')
        rows.append({'gain': g, 'nsr': r})
    return rows


def png(path, coded):
    from PIL import Image
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray((np.clip(coded, 0, 1) * 255 + 0.5).astype(np.uint8)).save(path)


def strip(path, tiles, gap=6, scale=1):
    """Side-by-side strip of coded tiles (same size), nearest-neighbour `scale`."""
    h = tiles[0].shape[0]
    cols = []
    for i, t in enumerate(tiles):
        if scale > 1:
            t = np.repeat(np.repeat(t, scale, 0), scale, 1)
        cols.append(t)
        if i < len(tiles) - 1:
            cols.append(np.full((h * scale, gap, 3), 0.5, np.float32))
    png(path, np.concatenate(cols, 1))


def twin(master_path, product_path):
    m = Master(master_path)
    prod = tifffile.memmap(product_path, mode='r')
    print('baseline', m.baseline, 'limit', m.limit())
    worst, mism, n = 0.0, 0, 0
    for y0 in range(0, m.H, 512):
        v = np.asarray(m.px[y0:y0 + 512], np.float32)
        d = m.display(v)
        q = (np.clip(d, 0, 1) * 65535 + 0.5).astype(np.uint16)
        p = np.asarray(prod[y0:y0 + 512])
        diff = np.abs(q.astype(np.int32) - p.astype(np.int32))
        worst = max(worst, int(diff.max()))
        mism += int(np.count_nonzero(diff > 2))
        n += diff.size
    print('twin against', product_path, ': largest code difference (16-bit)', worst, 'samples over 2 codes', mism, 'of', n)


if __name__ == '__main__':
    if sys.argv[1] == 'twin':
        twin(sys.argv[2], sys.argv[3])
