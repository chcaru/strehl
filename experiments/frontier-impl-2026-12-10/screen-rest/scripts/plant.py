"""Planted controls for the items whose claimed defect is a small change of contrast or a faint pattern
(lane screen-rest). Each plant is made on a native crop of the owner's developed picture, in display-linear
light, at the size the record claims and at a larger size, and written beside today's crop with one
transform (the developed picture's own sRGB coding).

  python plant.py p3 <tag> <x> <y> <s>    finest band (0.25-0.5 cycles/px) lowered 7 % / 21 % in amplitude in
                                          patches with a 150 px period (the gather's phase pattern, P3)
  python plant.py f5 <tag> <x> <y> <s>    detail under 0.25 cycles/px lowered 3 % / 10 % in a 24 px diagonal band
                                          (the veil behind a defocused hair, F5: 6 % of a hair's contrast, the
                                          master keeps half)
  python plant.py p5 <tag> <x> <y> <s>    a fixed white pattern added at the size DERIVED for the master and at 5x
                                          (the shared dark pattern, P5: 0.30-0.36 DN rms)
"""
import json
import sys

import numpy as np
import scipy.ndimage as ndi

import sr


def dec(u16):
    v = u16.astype(np.float64) / 65535.0
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def enc(lin):
    lin = np.clip(lin, 0, 1)
    v = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - 0.055)
    return np.round(v * 65535).astype(np.uint16)


def bands(lin, s_lo, s_hi):
    """Band between Gaussian scales s_lo < s_hi (pixels): blur(s_lo) - blur(s_hi)."""
    b1 = ndi.gaussian_filter(lin, (s_lo, s_lo, 0)) if s_lo > 0 else lin
    b2 = ndi.gaussian_filter(lin, (s_hi, s_hi, 0))
    return b1 - b2


def p3(a, x, y, s):
    lin = dec(a)
    fine = bands(lin, 0, 0.9)          # about 0.25-0.5 cycles/px
    yy, xx = np.mgrid[0:s, 0:s] + np.array([y, x])[:, None, None]
    # phase distance from 0 along each axis, 0..0.5, period 150 px; modulation 1 at phase 0, deepest at (1/2, 1/2)
    px = np.abs(((xx / 150.0) % 1.0) - 0.5)
    py = np.abs(((yy / 150.0) % 1.0) - 0.5)
    m = (1 - 2 * px) * (1 - 2 * py)     # 1 at half phase on both axes, 0 at phase 0
    out = []
    for depth in (0.07, 0.21, 0.5):
        out.append(enc(lin - depth * m[..., None] * fine))
    return out, {'fine_rms_codes': float(np.std(fine) * 255), 'depths': [0.07, 0.21, 0.5]}


def f5(a, x, y, s):
    lin = dec(a)
    detail = lin - ndi.gaussian_filter(lin, (2.0, 2.0, 0))   # under about 0.25 cycles/px
    yy, xx = np.mgrid[0:s, 0:s]
    dist = np.abs((xx - yy)) / np.sqrt(2)
    band = np.clip(1 - np.maximum(dist - 12, 0) / 4, 0, 1)
    out = []
    for depth in (0.03, 0.10, 0.4):
        out.append(enc(lin - depth * band[..., None] * detail))
    return out, {'depths': [0.03, 0.10, 0.4], 'band_px': 24}


def p5(a, x, y, s, tag):
    lin = dec(a)
    import d3hue
    m = np.asarray(d3hue.master(tag)[y:y + s, x:x + s], np.float64)
    ym = 0.2126 * m[..., 0] + 0.7152 * m[..., 1] + 0.0722 * m[..., 2]
    yo = 0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2]
    sel = (ym > 0) & (yo > 0) & (yo < 0.2)
    slope = float(np.median(yo[sel] / ym[sel]))      # display-linear per master unit, local
    dn = 1.0 / 15871.0                               # ASSUMED: master 1.0 = white minus black of a 14-bit RAW
    rms_master = 0.36 * dn                           # the record's largest dark pattern, before any averaging
    rng = np.random.default_rng(5)
    pat = rng.standard_normal((s, s))
    out = []
    for k in (1.0, 5.0):
        out.append(enc(lin + (k * rms_master * slope) * pat[..., None]))
    dark = yo < np.percentile(yo, 30)
    code_rms = float(np.std((enc(lin + rms_master * slope * pat[..., None]).astype(float) - a.astype(float))[dark]) / 257)
    return out, {'slope_display_per_master': slope, 'rms_master': rms_master,
                 'added_rms_8bit_codes_darkest_30pct': code_rms, 'multiples': [1, 5]}


if __name__ == '__main__':
    kind, tag = sys.argv[1], sys.argv[2]
    x, y, s = map(int, sys.argv[3:6])
    a = sr.crop(sr.load(tag, 'full'), x, y, s)
    if kind == 'p3':
        parts, info = p3(a, x, y, s)
        labels = ['today', 'planted 7 %', 'planted 21 %', 'planted 50 %']
    elif kind == 'f5':
        parts, info = f5(a, x, y, s)
        labels = ['today', 'veil 3 %', 'veil 10 %', 'veil 40 %']
    else:
        parts, info = p5(a, x, y, s, tag)
        labels = ['today', 'pattern x1', 'pattern x5']
    p = sr.panel(f'{kind}-plant-{tag}-full-x{x}-y{y}-s{s}', [a] + parts, labels)
    info.update({'kind': kind, 'tag': tag, 'x': x, 'y': y, 's': s, 'panel': str(p)})
    print(json.dumps(info))
    (sr.SCR / 'results').mkdir(exist_ok=True)
    with open(sr.SCR / 'results' / 'plants.jsonl', 'a') as f:
        f.write(json.dumps(info) + '\n')
