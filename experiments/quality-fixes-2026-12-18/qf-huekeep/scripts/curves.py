"""Lane qf-huekeep: numpy copies of today's curve, the candidate forms and the peak's gamut map
(float64), to try peak treatments offline. Checked against the dump's float32 light.
"""
import numpy as np

M709_2020 = np.array([[0.627404, 0.329283, 0.043313],
                      [0.069097, 0.919540, 0.011363],
                      [0.016391, 0.088013, 0.895596]])
Y2020 = np.array([0.2627, 0.6780, 0.0593])
BLUE2020 = 0.0593


def curve1(l, c=0.55):
    l = np.asarray(l, dtype=np.float64)
    x = np.where(l <= 0.0031308, l * 12.92, 1.055 * np.maximum(l, 0) ** (1 / 2.4) - 0.055)
    st = np.where(x <= 1, x + (x * x * (3 - 2 * x) - x) * c, 1 + (x - 1) * max(1 - c, 0.01))
    out = np.where(st <= 0.04045, st / 12.92, ((st + 0.055) / 1.055) ** 2.4)
    return np.where(l < 0, l, out)


def today(v, c=0.55):
    return curve1(v, c)


def hue_form(v, c=0.55, stops=1.0, lum=False):
    t0 = today(v, c)
    above = (v > 1).any(1)
    m = v.max(1)
    t = curve1(m, c)
    s = np.clip(np.log2(np.maximum(m, 1e-12)) / stops, 0, 1) if stops > 0 else np.zeros_like(m)
    w = s * s * (3 - 2 * s)
    u = v / m[:, None]
    look = curve1(u, c)
    look = np.where(v == m[:, None], 1.0, look)
    r = look + (u - look) * w[:, None]
    out = r * t[:, None]
    if lum:
        Y709 = np.array([0.2126, 0.7152, 0.0722])
        yt, yo = t0 @ Y709, out @ Y709
        k = np.where((yt > 0) & (yo > 0), yt / np.where(yo > 0, yo, 1), 1.0)
        out = out * k[:, None]
    return np.where(above[:, None], out, t0)


def to_light(dev, white=203.0):
    return (dev @ M709_2020.T) * white


def gamut_blend(lin, peak=1000.0):
    """The product's hdr_gamut (Rec.2020): blend toward the grey of the same luminance."""
    v = lin / peak
    inr = ((v >= 0) & (v <= 1)).all(1)
    y = v @ Y2020
    neg = (v < 0).any(1)
    y = np.where(neg, np.maximum(y, BLUE2020 * v.max(1)), y)
    y = np.clip(y, 0, 1)
    t = np.zeros(len(v))
    for k in range(3):
        c = v[:, k]
        lo = (c < 0) & (y - c > 1e-6)
        hi = (c > 1) & (c - y > 1e-6)
        t = np.where(lo, np.maximum(t, -c / np.where(lo, y - c, 1)), t)
        t = np.where(hi, np.maximum(t, (c - 1) / np.where(hi, c - y, 1)), t)
    out = np.clip(v + (y[:, None] - v) * np.clip(t, 0, 1)[:, None], 0, 1)
    return np.where(inr[:, None], v, out) * peak


def gamut_scale(lin, peak=1000.0):
    """Alternative at the peak: a colour over the peak with no negative channel is scaled down until
    its largest channel is the peak (chromaticity kept, light lost); everything else as the blend."""
    over = (lin.max(1) > peak) & (lin.min(1) >= 0)
    scaled = lin * (peak / np.maximum(lin.max(1), 1e-12))[:, None]
    return np.where(over[:, None], scaled, gamut_blend(lin, peak))
