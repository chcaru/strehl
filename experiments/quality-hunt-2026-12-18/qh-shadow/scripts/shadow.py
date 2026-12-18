"""Lane qh-shadow: shared helpers (masters, depth map, crops, developed views, spectra).

Masters are Strehl RGB32-float scene-linear TIFFs (BT.709 linear), 9504 x 6336, read by memmap. The depth map
(result.depth.tif) has two pages on a 594 x 396 grid of 16 master px cells: the focus as a fractional index into
the render's frames, and the peak's contrast (0 where filled from neighbours). Frequencies are in cycles per
master px. No product code; no capture is read here.
"""
import os

import numpy as np
import tifffile
from PIL import Image

Y709 = np.array([0.2126, 0.7152, 0.0722])
CELL = 16


def master(path):
    m = tifffile.memmap(path)
    assert m.ndim == 3 and m.shape[2] >= 3, m.shape
    return m


def crop(m, y, x, s, sx=None):
    sx = s if sx is None else sx
    return np.asarray(m[y:y + s, x:x + sx, :3], dtype=np.float64)


def lum(rgb):
    return rgb @ Y709


def depth(path):
    with tifffile.TiffFile(path) as t:
        pages = [p.asarray() for p in t.pages]
    return pages[0].astype(np.float64), pages[1].astype(np.float64)


def block_mean_lum(m, cell=CELL, rows=256):
    """Mean luminance per cell x cell block of a master, read in row chunks (memory: one chunk)."""
    H, W = m.shape[:2]
    out = np.zeros((H // cell, W // cell))
    for y0 in range(0, (H // cell) * cell, rows):
        y1 = min(y0 + rows, (H // cell) * cell)
        a = lum(np.asarray(m[y0:y1, :(W // cell) * cell, :3], dtype=np.float64))
        out[y0 // cell:y1 // cell] = a.reshape((y1 - y0) // cell, cell, W // cell, cell).mean(axis=(1, 3))
    return out


# ---------------------------------------------------------------- display
def srgb_enc(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * np.power(v, 1 / 2.4) - 0.055)


def srgb_dec(e):
    e = np.asarray(e, dtype=np.float64)
    return np.where(e <= 0.04045, e / 12.92, ((e + 0.055) / 1.055) ** 2.4)


def save_png(arr01, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.fromarray((np.clip(arr01, 0, 1) * 255 + 0.5).astype(np.uint8)).save(path)
    return path


def row(panels, gap=6):
    out = []
    for i, p in enumerate(panels):
        if i:
            out.append(np.ones((p.shape[0], gap, 3)))
        out.append(p)
    return np.concatenate(out, 1)


def lin_view(rgb, black, white, lift=1.0):
    """One fixed display transform for linear crops: (v - black) / (white - black) x lift, sRGB curve."""
    return srgb_enc(lift * (rgb - black) / (white - black))


# ---------------------------------------------------------------- Web size (DERIVED emulation)
def mitchell(x):
    x = np.abs(x)
    b = c = 1 / 3
    out = np.zeros_like(x)
    m1 = x < 1
    m2 = (x >= 1) & (x < 2)
    out[m1] = ((12 - 9 * b - 6 * c) * x[m1] ** 3 + (-18 + 12 * b + 6 * c) * x[m1] ** 2 + (6 - 2 * b)) / 6
    out[m2] = ((-b - 6 * c) * x[m2] ** 3 + (6 * b + 30 * c) * x[m2] ** 2 + (-12 * b - 48 * c) * x[m2]
               + (8 * b + 24 * c)) / 6
    return out


def resize_matrix(src, ratio, dst):
    """Rows of the separable Mitchell reduction by `ratio` (src px per output px), pixel-centre aligned, for an
    output of `dst` samples whose first centre is at 0.5 * ratio (as qh-atlas web.py / resample.rs)."""
    scale = max(ratio, 1.0)
    support = 2.0 * scale
    M = np.zeros((dst, src))
    for o in range(dst):
        centre = (o + 0.5) * ratio
        left = min(max(int(np.floor(centre - support)), 0), src - 1)
        right = min(max(int(np.ceil(centre + support)), left + 1), src)
        i = np.arange(left, right)
        w = mitchell((i + 0.5 - centre) / scale)
        M[o, left:right] = w / w.sum()
    return M


WEB_RATIO = 9504 / 2546


def web_lin(rgb):
    """A linear crop reduced as the Web preset reduces (Mitchell, ratio 9504 / 2546). Crop origins should be
    multiples of the ratio's period for exact phase; here the phase is the crop's own (DERIVED)."""
    h, w = rgb.shape[:2]
    th, tw = int(h / WEB_RATIO), int(w / WEB_RATIO)
    mh, mw = resize_matrix(h, WEB_RATIO, th), resize_matrix(w, WEB_RATIO, tw)
    return np.stack([mh @ rgb[..., c] @ mw.T for c in range(3)], -1)


def web_sharpen_srgb(e):
    """The Web preset's output sharpening on an sRGB-encoded image (amount 0.5, sigma 0.8 px, threshold 0.016),
    on luminance, one gain per pixel (as sharpen.rs on PQ; here on sRGB codes: DERIVED stand-in)."""
    from scipy import ndimage as ndi
    y = e @ Y709
    bl = ndi.gaussian_filter(y, 0.8, mode='nearest')
    d = y - bl
    cored = np.sign(d) * np.maximum(np.abs(d) - 0.016, 0)
    tgt = np.clip(y + 0.5 * cored, 0, 1)
    g = np.where((cored != 0) & (y > 1e-4), np.clip(tgt / np.maximum(y, 1e-4), 0.5, 2.0), 1.0)
    return np.clip(e * g[..., None], 0, 1)


# ---------------------------------------------------------------- spectra
def hann2(h, w=None):
    w = h if w is None else w
    return np.outer(np.hanning(h), np.hanning(w))


def freq_grid(h, w):
    return np.hypot(np.fft.fftfreq(h)[:, None], np.fft.fftfreq(w)[None, :])


def band_power(t, lo, hi):
    """Power per coefficient of a tile in lo <= |f| < hi (Hann window, mean removed); white noise of variance v
    reads v."""
    t = t - t.mean()
    win = hann2(*t.shape)
    p = np.abs(np.fft.fft2(t * win)) ** 2 / (win ** 2).sum()
    f = freq_grid(*t.shape)
    m = (f >= lo) & (f < hi)
    return float(p[m].mean())


def band_cross(a, b, lo, hi):
    win = hann2(*a.shape)
    fa = np.fft.fft2((a - a.mean()) * win)
    fb = np.fft.fft2((b - b.mean()) * win)
    p = np.real(fa * np.conj(fb)) / (win ** 2).sum()
    f = freq_grid(*a.shape)
    m = (f >= lo) & (f < hi)
    return float(p[m].mean())


BANDS = [(0.02, 0.06), (0.06, 0.15), (0.15, 0.30), (0.30, 0.43), (0.43, 0.50)]


def phase_corr(a, b, up=20):
    """(dy, dx) that moves b onto a; integer peak then a fine search by direct DFT on the cross-power."""
    win = hann2(*a.shape)
    fa = np.fft.fft2((a - a.mean()) * win)
    fb = np.fft.fft2((b - b.mean()) * win)
    r0 = fa * np.conj(fb)
    c = np.real(np.fft.ifft2(r0 / (np.abs(r0) + 1e-12)))
    iy, ix = np.unravel_index(np.argmax(c), c.shape)
    h, w = c.shape
    dy0 = iy if iy <= h // 2 else iy - h
    dx0 = ix if ix <= w // 2 else ix - w
    fy = np.fft.fftfreq(h)[:, None]
    fx = np.fft.fftfreq(w)[None, :]
    best = (-1e300, dy0, dx0)
    for sy in np.arange(-1, 1 + 1e-9, 1.0 / up):
        for sx in np.arange(-1, 1 + 1e-9, 1.0 / up):
            v = np.real((r0 * np.exp(2j * np.pi * (fy * (dy0 + sy) + fx * (dx0 + sx)))).sum())
            if v > best[0]:
                best = (v, dy0 + sy, dx0 + sx)
    return best[1], best[2]


def fshift(img, dy, dx):
    """Fourier shift (unitary: keeps noise power); mirror padded to limit wrap."""
    pad = 16
    p = np.pad(img, pad, mode='reflect')
    h, w = p.shape
    fy = np.fft.fftfreq(h)[:, None]
    fx = np.fft.fftfreq(w)[None, :]
    out = np.real(np.fft.ifft2(np.fft.fft2(p) * np.exp(-2j * np.pi * (fy * dy + fx * dx))))
    return out[pad:-pad, pad:-pad]


# ---------------------------------------------------------------- the engine's resampler, emulated
def cr_weights(t):
    """Catmull-Rom (a = -0.5) taps at distances (1 + t, t, 1 - t, 2 - t)."""
    a = -0.5
    x = np.array([1 + t, t, 1 - t, 2 - t])
    w = np.where(x <= 1, (a + 2) * x ** 3 - (a + 3) * x ** 2 + 1, a * x ** 3 - 5 * a * x ** 2 + 8 * a * x - 4 * a)
    return w / w.sum()


def cr_shift(img, dy, dx):
    """Content moved by (dy, dx): integer roll plus separable Catmull-Rom at the fractional phase (finest.py's)."""
    iy, ix = int(np.floor(dy)), int(np.floor(dx))
    fy, fx = dy - iy, dx - ix
    out = np.roll(np.roll(img, iy, 0), ix, 1)
    if fy:
        out = sum(w * np.roll(out, k, 0) for w, k in zip(cr_weights(1 - fy), (2, 1, 0, -1)))
    if fx:
        out = sum(w * np.roll(out, k, 1) for w, k in zip(cr_weights(1 - fx), (2, 1, 0, -1)))
    return out
