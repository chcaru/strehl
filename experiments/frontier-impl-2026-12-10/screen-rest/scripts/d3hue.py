"""D3 (hue held through the finish) on the owner's finished pictures (lane screen-rest).

  python d3hue.py survey <tag>                 hue drift of the developed picture against its master, by lightness
  python d3hue.py crop <tag> <x> <y> <s>       today's crop beside a re-hued crop (output OKLab L and C, the
                                               master's OKLab hue, chroma cut at constant L and h into sRGB)

The master is scene-linear BT.709 (its TIFF description), the developed picture sRGB with the same primaries, so
the hue of a pixel in the master is the scene's hue and the hue in the picture is what the finish made of it.
The re-hued crop is a correction outside the engine: it is not the specification's OKLab finish (it keeps the
product's lightness and chroma exactly, and its saturation) and only answers "what would held hue look like
here". Evidence label of anything read from it: DERIVED.
"""
import json
import sys

import numpy as np
import tifffile

import sr

M1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929],
               [0.2119034982, 0.6806995451, 0.1073969566],
               [0.0883024619, 0.2817188376, 0.6299787005]])
M2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468],
               [1.9779984951, -2.4285922050, 0.4505937099],
               [0.0259040371, 0.7827717662, -0.8086757660]])


def oklab(lin):
    lms = np.cbrt(np.maximum(lin, 0) @ M1.T)
    return lms @ M2.T


def lin_from_oklab(lab):
    lms = lab @ np.linalg.inv(M2).T
    return (lms ** 3) @ np.linalg.inv(M1).T


def master(tag):
    return tifffile.memmap(str(sr.SCR / 'dev' / tag / 'master.tiff')) if (sr.SCR / 'dev' / tag / 'master.tiff').exists() \
        else tifffile.memmap(str(sr.LIB / sr.PICS[tag] / 'master.tiff'))


def out_lin(u16):
    v = u16.astype(np.float64) / 65535.0
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def hue(lab):
    return np.degrees(np.arctan2(lab[..., 2], lab[..., 1]))


def chroma(lab):
    return np.hypot(lab[..., 1], lab[..., 2])


def survey(tag):
    m = master(tag)
    o = sr.load(tag, 'full')
    st = 6
    ms = np.asarray(m[::st, ::st], np.float64)
    os_ = out_lin(o[::st, ::st])
    a, b = oklab(ms), oklab(os_)
    ok = (chroma(a) / np.maximum(a[..., 0], 1e-6) > 0.08) & (chroma(b) > 0.02) & (b[..., 0] > 0.05)
    d = (hue(b) - hue(a) + 180) % 360 - 180
    res = {'tag': tag, 'pixels': int(ok.sum())}
    fam = {'orange-gold 45-100': (45, 100), 'yellow-green 100-140': (100, 140), 'green 140-170': (140, 170),
           'cyan-blue 190-280': (190, 280), 'red 0-45': (0, 45)}
    hs = hue(a) % 360
    for name, (lo, hi) in fam.items():
        sel = ok & (hs >= lo) & (hs < hi)
        rows = []
        for l0 in np.arange(0.05, 1.0, 0.1):
            s = sel & (b[..., 0] >= l0) & (b[..., 0] < l0 + 0.1)
            if s.sum() >= 200:
                rows.append([round(float(l0), 2), int(s.sum()), round(float(np.median(d[s])), 1),
                             round(float(np.percentile(d[s], 10)), 1), round(float(np.percentile(d[s], 90)), 1)])
        res[name] = rows
    print(json.dumps(res, indent=1))
    (sr.SCR / 'results').mkdir(exist_ok=True)
    (sr.SCR / 'results' / f'd3-survey-{tag}.json').write_text(json.dumps(res, indent=1))


def gamut_cut(lab):
    """Reduce chroma at constant L and h until the colour is inside [0, 1] linear sRGB."""
    lo = np.zeros(lab.shape[:-1])
    hi = np.ones(lab.shape[:-1])
    for _ in range(18):
        mid = (lo + hi) / 2
        t = lab.copy()
        t[..., 1:] *= mid[..., None]
        rgb = lin_from_oklab(t)
        inside = np.all((rgb >= -1e-6) & (rgb <= 1 + 1e-6), axis=-1)
        lo = np.where(inside, mid, lo)
        hi = np.where(inside, hi, mid)
    t = lab.copy()
    t[..., 1:] *= lo[..., None]
    return np.clip(lin_from_oklab(t), 0, 1)


def crop(tag, x, y, s):
    m = np.asarray(master(tag)[y:y + s, x:x + s], np.float64)
    o = sr.crop(sr.load(tag, 'full'), x, y, s)
    a, b = oklab(m), oklab(out_lin(o))
    c = chroma(b)
    h = np.radians(hue(a))
    keep = (chroma(a) / np.maximum(a[..., 0], 1e-6) > 0.02) & (c > 0.005)
    nb = b.copy()
    nb[..., 1] = np.where(keep, c * np.cos(h), b[..., 1])
    nb[..., 2] = np.where(keep, c * np.sin(h), b[..., 2])
    lin = gamut_cut(nb)
    enc = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - 0.055)
    new = np.round(enc * 65535).astype(np.uint16)
    d = (hue(b) - hue(a) + 180) % 360 - 180
    sel = keep & (c > 0.02)
    print(tag, x, y, s, 'drift median %.1f p10 %.1f p90 %.1f deg over %d px' % (
        np.median(d[sel]), np.percentile(d[sel], 10), np.percentile(d[sel], 90), sel.sum()))
    p = sr.panel(f'd3-{tag}-full-x{x}-y{y}-s{s}-today-vs-heldhue', [o, new], ['today', 'held hue (proxy)'])
    print(p)


if __name__ == '__main__':
    if sys.argv[1] == 'survey':
        survey(sys.argv[2])
    else:
        crop(sys.argv[2], *map(int, sys.argv[3:6]))
