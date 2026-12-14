"""Review of lane screen-rest, D3 (contrast and gamut at constant hue): a proxy that follows the specification.

The product's full-size SDR picture is display_finish(display_linear(master)): the recipe, the shoulder, the
knee and gamut map, then per channel sRGB coding and the display S-curve T(x) = x + (3x^2 - 2x^3 - x) c with the
baseline's c (0.55 in every master read here). T is monotone, so each channel of the 16-bit picture is inverted
exactly (to quantisation) to the colour D3 starts from: the post-knee linear colour, the owner's recipe in it.
Then D3's steps 2 to 5 (finish.md, D3): Y its luminance; Yd = srgb^-1(T(srgb(Y))); OKLab L and C scaled by
(Yd / Y)^(1/3), L limited to 1; C scaled by 1 + kappa (gamma - 1), gamma = x T'(x) / T(x) at x = srgb(Y),
kappa 1; chroma reduced at constant L and h into sRGB. Labelled DERIVED: it is the specification's arithmetic
outside the engine, on the SDR path only.

The lane's proxy (d3hue.py crop: today's OKLab L and C with the master's hue, negative master channels
clipped to zero) is reproduced beside it.

  python d3spec.py control
  python d3spec.py crop <tag> <x> <y> <s>
  python d3spec.py web <tag> <x> <y> <s>        a region of s full-size px, reduced as the Web preset
  python d3spec.py survey <tag>                 hue of the D3 proxy against today, every 6th subject pixel
"""
import json
import pathlib
import sys

import numpy as np
import tifffile

SCR = pathlib.Path('C:/strehl-scratch/impl/review-screen')
LIB = pathlib.Path('C:/Users/chris/Pictures/Strehl')
PICS = {
    'scarab': 'strehl-1796501579584-8236-0',
    'moth': 'strehl-1796662060204-26336-0',
    'harl': 'strehl-1795373067952-16708-0',
}
C = 0.55
M1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929],
               [0.2119034982, 0.6806995451, 0.1073969566],
               [0.0883024619, 0.2817188376, 0.6299787005]])
M2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468],
               [1.9779984951, -2.4285922050, 0.4505937099],
               [0.0259040371, 0.7827717662, -0.8086757660]])
M1i, M2i = np.linalg.inv(M1), np.linalg.inv(M2)


def T(x):
    return x + (x * x * (3 - 2 * x) - x) * C


def Tp(x):
    return 1 + (6 * x - 6 * x * x - 1) * C


_XS = np.linspace(0, 1, 1 << 18)
_TS = T(_XS)


def Tinv(y):
    return np.interp(y, _TS, _XS)


def dec(v):
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def enc(y):
    y = np.clip(y, 0, 1)
    return np.where(y <= 0.0031308, y * 12.92, 1.055 * y ** (1 / 2.4) - 0.055)


def oklab(lin, clip=True):
    v = np.maximum(lin, 0) if clip else lin
    return np.cbrt(v @ M1.T) @ M2.T


def lin_from_oklab(lab):
    return ((lab @ M2i.T) ** 3) @ M1i.T


def gamut_cut(lab):
    lo = np.zeros(lab.shape[:-1])
    hi = np.ones(lab.shape[:-1])
    for _ in range(20):
        mid = (lo + hi) / 2
        t = lab.copy()
        t[..., 1:] *= mid[..., None]
        rgb = lin_from_oklab(t)
        inside = np.all((rgb >= -1e-7) & (rgb <= 1 + 1e-7), axis=-1)
        lo = np.where(inside, mid, lo)
        hi = np.where(inside, hi, mid)
    t = lab.copy()
    t[..., 1:] *= lo[..., None]
    return np.clip(lin_from_oklab(t), 0, 1)


def d3(o16, kappa=1.0):
    """o16: today's 16-bit sRGB picture (HxWx3). Returns the D3 proxy, 16-bit."""
    y = o16.astype(np.float64) / 65535.0
    v = dec(Tinv(y))                       # post-knee linear colour, what D3 starts from
    Y = v @ np.array([0.2126, 0.7152, 0.0722])
    xY = enc(Y)
    Yd = dec(T(xY))
    with np.errstate(divide='ignore', invalid='ignore'):
        s = np.where(Y > 1e-9, np.cbrt(Yd / Y), 1.0)
        gam = np.where(xY > 1e-6, xY * Tp(xY) / T(xY), 1.0)
    lab = oklab(v)
    lab = lab * s[..., None]
    lab[..., 0] = np.minimum(lab[..., 0], 1.0)
    lab[..., 1:] *= (1 + kappa * (gam - 1))[..., None]
    out = gamut_cut(lab)
    return np.round(enc(out) * 65535).astype(np.uint16), v


def lane_proxy(o16, m):
    """The lane's d3hue.py crop, reproduced: today's OKLab L and C, the master's hue (negatives clipped)."""
    a, b = oklab(m), oklab(dec(o16.astype(np.float64) / 65535.0))
    c = np.hypot(b[..., 1], b[..., 2])
    h = np.arctan2(a[..., 2], a[..., 1])
    keep = (np.hypot(a[..., 1], a[..., 2]) / np.maximum(a[..., 0], 1e-6) > 0.02) & (c > 0.005)
    nb = b.copy()
    nb[..., 1] = np.where(keep, c * np.cos(h), b[..., 1])
    nb[..., 2] = np.where(keep, c * np.sin(h), b[..., 2])
    return np.round(enc(gamut_cut(nb)) * 65535).astype(np.uint16)


def hue(lab):
    return np.degrees(np.arctan2(lab[..., 2], lab[..., 1]))


def load(tag):
    return tifffile.memmap(str(SCR / 'dev' / tag / 'full.tiff'))


def master(tag):
    return tifffile.memmap(str(LIB / PICS[tag] / 'master.tiff'))


def panel(name, parts, labels):
    from PIL import Image, ImageDraw
    parts = [np.clip(np.round(p.astype(np.float64) / 257.0), 0, 255).astype(np.uint8) for p in parts]
    h = max(p.shape[0] for p in parts)
    w = sum(p.shape[1] for p in parts) + 6 * (len(parts) - 1)
    canvas = Image.new('RGB', (w, h + 16), (90, 90, 90))
    d = ImageDraw.Draw(canvas)
    x = 0
    for p, lab in zip(parts, labels):
        canvas.paste(Image.fromarray(np.ascontiguousarray(p)), (x, 0))
        d.text((x + 2, h + 2), lab, fill=(255, 255, 0))
        x += p.shape[1] + 6
    path = SCR / 'crops' / f'{name}.png'
    canvas.save(path)
    return path


def control():
    ramp = np.linspace(0, 1, 4096)
    o = np.repeat(np.round(T(enc(ramp)) * 65535)[:, None], 3, axis=1).astype(np.uint16)[None]
    new, _ = d3(o)
    print('neutral ramp: largest change %d of 65535 (%.3f 8-bit codes)' % (
        np.abs(new.astype(int) - o.astype(int)).max(), np.abs(new.astype(int) - o.astype(int)).max() / 257))
    # a colour swept over exposure: hue of the D3 output stays put, today's turns
    base = np.array([1.0, 0.55, 0.12])  # a gold
    rows = []
    for ev in np.arange(-6, 1.01, 1.0):
        v = np.clip(base * 2.0 ** ev, 0, 1)
        today = T(enc(v))
        o16 = np.round(today * 65535).astype(np.uint16)[None, None]
        nd, _ = d3(o16)
        h_in = hue(oklab(v[None, None]))[0, 0]
        h_today = hue(oklab(dec(today)[None, None]))[0, 0]
        h_d3 = hue(oklab(dec(nd / 65535.0)))[0, 0]
        rows.append((ev, round(h_today - h_in, 1), round(float(h_d3 - h_in), 1)))
    print('gold over exposure (ev, today - scene hue, D3 - scene hue):', rows)


def crop(tag, x, y, s):
    o = np.asarray(load(tag)[y:y + s, x:x + s])
    m = np.asarray(master(tag)[y:y + s, x:x + s], np.float64)
    new, v = d3(o)
    lane = lane_proxy(o, m)
    ho = hue(oklab(dec(o / 65535.0)))
    hn = hue(oklab(dec(new / 65535.0)))
    hl = hue(oklab(dec(lane / 65535.0)))
    hm_clip = hue(oklab(m))
    hm_true = hue(np.cbrt(m @ M1.T) @ M2.T)
    lab = oklab(dec(o / 65535.0))
    sel = (np.hypot(lab[..., 1], lab[..., 2]) > 0.02) & (lab[..., 0] > 0.2)
    w = lambda a: float(np.median(((a + 180) % 360 - 180)[sel]))
    info = {'tag': tag, 'x': x, 'y': y, 's': s, 'px': int(sel.sum()),
            'd3_minus_today_deg_median': w(hn - ho), 'lane_minus_today_deg_median': w(hl - ho),
            'master_hue_negatives_clipped_minus_unclipped_deg_median': w(hm_clip - hm_true),
            'master_hue_negatives_clipped_minus_unclipped_deg_p90abs': float(np.percentile(
                np.abs((hm_clip - hm_true + 180) % 360 - 180)[sel], 90)),
            'master_px_with_negative_channel_pct': float(100 * (m < 0).any(-1)[sel].mean())}
    print(json.dumps(info))
    p = panel(f'd3-{tag}-full-x{x}-y{y}-s{s}-today-laneproxy-specproxy', [o, lane, new],
              ['today', 'lane proxy (master hue)', 'D3 as specified (proxy)'])
    print(p)
    with open(SCR / 'results-d3.jsonl', 'a') as f:
        f.write(json.dumps(info) + '\n')


def web(tag, x, y, s):
    sys.path.insert(0, str(SCR / 'scripts'))
    import webcopy
    o = np.asarray(load(tag)[y:y + s, x:x + s])
    new, _ = d3(o)
    a, b = webcopy.web_region(o), webcopy.web_region(new)
    p = panel(f'd3-{tag}-webregion-x{x}-y{y}-s{s}-to{a.shape[1]}-today-specproxy', [a, b],
              ['today, Web emulation', 'D3 as specified (proxy), Web emulation'])
    print(p)


def survey(tag):
    o = load(tag)
    rows = {}
    H = o.shape[0]
    acc = []
    for y0 in range(0, H, 600):
        blk = np.asarray(o[y0:y0 + 600:6, ::6])
        new, v = d3(blk)
        lo = oklab(dec(blk / 65535.0))
        ln = oklab(dec(new / 65535.0))
        c = np.hypot(lo[..., 1], lo[..., 2])
        ok = (c > 0.02) & (lo[..., 0] > 0.05)
        d = ((hue(ln) - hue(lo) + 180) % 360 - 180)[ok]
        acc.append(np.stack([hue(lo)[ok] % 360, lo[..., 0][ok], d], -1))
    a = np.concatenate(acc)
    fam = {'red 0-45': (0, 45), 'orange-gold 45-100': (45, 100), 'yellow-green 100-140': (100, 140),
           'green 140-170': (140, 170), 'cyan-blue 190-280': (190, 280)}
    res = {'tag': tag, 'pixels': int(len(a))}
    for name, (lo_, hi_) in fam.items():
        sel = (a[:, 0] >= lo_) & (a[:, 0] < hi_)
        rr = []
        for l0 in np.arange(0.05, 1.0, 0.1):
            s = sel & (a[:, 1] >= l0) & (a[:, 1] < l0 + 0.1)
            if s.sum() >= 2000:
                rr.append([round(float(l0), 2), int(s.sum()), round(float(np.median(a[s, 2])), 1)])
        res[name] = rr
    print(json.dumps(res))
    with open(SCR / 'results-d3.jsonl', 'a') as f:
        f.write(json.dumps(res) + '\n')


if __name__ == '__main__':
    k = sys.argv[1]
    if k == 'control':
        control()
    elif k == 'crop':
        crop(sys.argv[2], *map(int, sys.argv[3:6]))
    elif k == 'web':
        web(sys.argv[2], *map(int, sys.argv[3:6]))
    else:
        survey(sys.argv[2])
