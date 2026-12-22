"""qf-fringes: shared code. Masters back to camera colour, tile offsets of red and blue against green, one display transform.

The master is BT.709 linear, made from white-balanced camera colour by a matrix whose red row is about
1.5 R - 0.3 G - 0.2 B: an offset read there mixes the channels (SYNTHESIS fact 1568, lane gate-windows round 3).
cam() takes the master back through the inverse, the row-normalised `cam_from_srgb` of color.rs camera_to_srgb.
"""
from concurrent.futures import ThreadPoolExecutor
import cv2, numpy as np, tifffile
from PIL import Image, ImageDraw

XYZ2CAM = np.array([[.8200, -.2976, -.0719], [-.4296, 1.2053, .2532], [-.0429, .1282, .5774]])  # the render log's rows
S2X = np.array([[.4124564, .3575761, .1804375], [.2126729, .7151522, .0721750], [.0193339, .1191920, .9503041]])
C709 = XYZ2CAM @ S2X
C709 = (C709 / C709.sum(1, keepdims=True)).astype(np.float32)   # BT.709 linear -> white-balanced camera colour
M2020 = np.array([[1.6605, -.5876, -.0728], [-.1246, 1.1329, -.0083], [-.0182, -.1006, 1.1187]], np.float32)
W, H, T = 9504, 6336, 256


def master(p):
    try: return tifffile.memmap(p, mode='r')
    except ValueError: return tifffile.imread(p)


def cam(a): return np.ascontiguousarray(a).astype(np.float32) @ C709.T


def avif(p):
    """PQ-coded AVIF to light in nits, Rec.2020, float32."""
    import imagecodecs
    a = imagecodecs.avif_decode(open(p, 'rb').read())
    v = np.arange(1024) / 1023.
    q = v ** (1 / (2523 / 32)); y = 1e4 * (np.maximum(q - 3424 / 4096, 0) / (2413 / 128 - 2392 / 128 * q)) ** (1 / (2610 / 16384))
    return y.astype(np.float32)[a]


def srgb8(v):
    v = np.clip(v, 0, 1); return (np.where(v <= .0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - .055) * 255 + .5).astype(np.uint8)


def show_nits(a): return srgb8(a @ M2020.T / 203.)


def sheet(panels, labels, out, zoom=1, cols=None):
    """Panels of one size in a grid, each shown `zoom` times larger by nearest neighbour, with a line of text over it."""
    cols = cols or len(panels); h, w = panels[0].shape[:2]; h, w = h * zoom, w * zoom; rows = -(-len(panels) // cols)
    im = Image.new('RGB', (cols * (w + 6) - 6, rows * (h + 18))); d = ImageDraw.Draw(im)
    for i, (p, l) in enumerate(zip(panels, labels)):
        x, y = (i % cols) * (w + 6), (i // cols) * (h + 18)
        im.paste(Image.fromarray(p).resize((w, h), Image.NEAREST), (x, y + 18)); d.text((x + 3, y + 3), l, fill=(255, 255, 255))
    im.save(out)


# --- the measure -------------------------------------------------------------------------------------------------
_w = (np.hanning(T)[:, None] * np.hanning(T)[None]).astype(np.float32)
_fy, _fx = np.fft.fftfreq(T)[:, None], np.fft.rfftfreq(T)[None]


def band(p, fine=1., coarse=8.):
    """A difference of Gaussians, about 0.02 to 0.2 cycles/px, where rims live, over the colour's own light at 24 px. It is
    linear at the scale of the rims on purpose: after a square root a colour that is only softer reads as moved, up to
    0.3 px, wherever scales are lit from one side (controls.py)."""
    s = p.astype(np.float32); m = cv2.GaussianBlur(s, (0, 0), 24)
    return (cv2.GaussianBlur(s, (0, 0), fine) - cv2.GaussianBlur(s, (0, 0), coarse)) / (np.maximum(m, 0) + 1e-3 * max(float(s.mean()), 1e-6) + .1 * np.maximum(m, 0).mean())


def _peak(g, c, w):
    a, b = (np.fft.rfft2((t - t.mean()) * w) for t in (g, c)); x = np.conj(a) * b
    n = np.sqrt(_e(a) * _e(b)); r = np.fft.irfft2(x, (T, T)) * T * T
    m = 4; k = np.r_[0:m + 1, -m:0]; q = r[np.ix_(k, k)]; i, j = np.unravel_index(q.argmax(), q.shape); d = np.array([k[j], k[i]], float)
    ww = np.where((_fx == 0) | (_fx == .5), 1, 2) * x
    for _ in range(8):                      # Newton steps on the cross-correlation itself
        e = ww * np.exp(2j * np.pi * (_fx * d[0] + _fy * d[1])); u, v = 2 * np.pi * _fx, 2 * np.pi * _fy
        gx, gy = -(e.imag * u).sum(), -(e.imag * v).sum(); hxx, hxy, hyy = -(e.real * u * u).sum(), -(e.real * u * v).sum(), -(e.real * v * v).sum()
        D = hxx * hyy - hxy * hxy
        if D <= 0 or hxx >= 0: return np.array([np.nan, np.nan]), 0.
        s = np.array([hyy * gx - hxy * gy, hxx * gy - hxy * gx]) / D
        d -= np.clip(s, -.5, .5)
    e = (ww * np.exp(2j * np.pi * (_fx * d[0] + _fy * d[1]))).real.sum()
    return (d if np.abs(d).max() < 3.5 else d * np.nan), float(e / max(n, 1e-30))


def _e(a): return float((np.where((_fx == 0) | (_fx == .5), 1, 2) * np.abs(a) ** 2).sum())


_half = [_w * m for m in (np.arange(T)[:, None] < T / 2, np.arange(T)[:, None] >= T / 2, np.arange(T)[None] < T / 2, np.arange(T)[None] >= T / 2)]


def tile(g, c, rho=.8, agree=.25):
    """Offset (x, y) of channel c against g in px (positive: c lies right / below), the correlation at the peak, and
    whether it counts: correlation of at least rho, and the four half tiles within `agree` of the whole (their median)."""
    d, r = _peak(g, c, _w)
    if not np.isfinite(d[0]): return np.array([0., 0.]), 0., False
    if r < rho: return d, r, False
    h = [_peak(g, c, m)[0] for m in _half]; s = [np.hypot(*(x - d)) if np.isfinite(x[0]) else 9 for x in h]
    return d, r, bool(np.median(s) < agree)


def tiles(rgb, dark=None, top=None, step=T, fine=1., coarse=8.):
    """Every lit, structured tile of a camera-colour image. Rows: x, y (centre), light, structure, red dx dy r ok, blue dx dy r ok, mean red, mean blue."""
    b = [band(rgb[..., c], fine, coarse) for c in range(3)]; g = rgb[..., 1]
    dark = np.percentile(g[::8, ::8], 60) if dark is None else dark

    def one(p):
        x, y = p; s = np.s_[y:y + T, x:x + T]; m = float(g[s].mean())
        if m < dark: return None
        R = [tile(b[1][s], b[c][s]) for c in (0, 2)]
        return [x + T / 2, y + T / 2, m, float(b[1][s].std() * m), *R[0][0], R[0][1], R[0][2], *R[1][0], R[1][1], R[1][2], float(rgb[..., 0][s].mean()), float(rgb[..., 2][s].mean())]
    with ThreadPoolExecutor(8) as ex:
        out = [r for r in ex.map(one, [(x, y) for y in range(0, rgb.shape[0] - T + 1, step) for x in range(0, rgb.shape[1] - T + 1, step)]) if r]
    return np.array(out, float)


def summary(t, name, sharp=50):
    """Text lines: the count, the size of the offset, the fitted shift and growth. `sharp`: tiles over this percentile of structure."""
    t = t[t[:, 3] >= np.percentile(t[:, 3], sharp)]; L = []
    for c, k in ((4, 'red'), (8, 'blue')):
        ok = t[:, c + 3] > 0; d = t[ok, c:c + 2]
        if ok.sum() < 8: L.append('%-26s %-4s %3d of %3d tiles count: too few' % (name, k, ok.sum(), len(t))); continue
        A = np.c_[t[ok, 0] - W / 2, t[ok, 1] - H / 2]; n = ok.sum()
        D = np.r_[np.c_[A[:, 0], np.ones(n), np.zeros(n)], np.c_[A[:, 1], np.zeros(n), np.ones(n)]]; v = np.r_[d[:, 0], d[:, 1]]; wt = np.ones(2 * n)
        for _ in range(20):
            f = np.linalg.lstsq(D * wt[:, None], v * wt, rcond=None)[0]; e = np.abs(v - D @ f); wt = np.sqrt(1 / np.maximum(1, e / .1))
        e = (v - D @ f).reshape(2, -1); z = np.hypot(*d.T)
        L.append('%-26s %-4s %3d of %3d tiles count; size median %.2f, 90 %% %.2f px; shift (%+.2f, %+.2f) px, scale %+5.0f ppm; left after that: median %.2f, 90 %% %.2f px'
                 % (name, k, n, len(t), np.median(z), np.percentile(z, 90), f[1], f[2], f[0] * 1e6, np.median(np.hypot(*e)), np.percentile(np.hypot(*e), 90)))
    return L
