"""D2 measured on existing masters, nothing built (lane finish-export).

  python d2.py <name> <dir> <crop-dir> <out.json> [glint x,y] [band x,y]

<dir> holds `master.tiff` and four 16-bit sRGB TIFF exports of the product, default recipe with the
measured ground key: `key-on-e0.tiff`, `key-off-e0.tiff` (Exposure 0) and `key-on-e34.tiff` (Exposure
+3.4 stops, the prototype's body level on the scarab).

1. Twin control: the frontier round's Python twin of the product's SDR path (`rendering/rl.py`) against
   the product's key-off export at Exposure 0, on every subject tile: the largest difference in 16-bit
   codes and the share of pixels over 1 code. The twin's placement is brought to D1's rule here.
2. The band beside the silhouette, as `rendering/rim.py` defines it (3 to 24 px outside the solid
   subject where the key's matte is over 0.5; solid subject: luminance less the ground's pedestal over
   12 sigma of the ground's noise, opened by 2 px), read on the product's key-on exports at Exposure 0
   and +3.4: median, p90 and share over 4 codes of coded luma (0-255). The failing input of D2
   acceptance step 4.
3. The roll-off without a lift: on subject pixels (matte over 0.5), the twin with today's shoulder
   against the proposed logarithmic shoulder on luminance (`rendering/pipe.py` `log_shoulder`, as
   `finish_lum` with the display contrast per channel as today, so only the shoulder differs), knee 0.8
   and 0.5, T the brightest subject luminance after placement (floor 1). Reported per tone zone of the
   placed luminance (dark < 0.02, mid < 0.25, bright < 1, glint): codes per stop (the slope of coded
   luma against the pixel's exposure, +-1/8 stop), and the share of subject pixels that move by one
   8-bit code or more and by five or more; samples at code 255. The same at Exposure +3.4 (acceptance
   step 1).
"""
import json
import pathlib
import sys

import numpy as np
from scipy import ndimage as ndi

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'frontier-2026-12-10' / 'rendering'))
import matte  # noqa: E402
import pipe  # noqa: E402
import rl  # noqa: E402
import tifffile  # noqa: E402

name, d, crops, out = sys.argv[1], pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3]), pathlib.Path(sys.argv[4])
glint_at = [int(t) for t in sys.argv[5].split(',')] if len(sys.argv) > 5 else None
band_at = [int(t) for t in sys.argv[6].split(',')] if len(sys.argv) > 6 else None
m = rl.Master(d / 'master.tiff')


def place_d1(v, m=m):
    """The product's placement since D1 (image.rs `place`): the norm is the luminance floored at 0.0722
    times the largest channel; the round's twin predates D1 and floors at zero."""
    n = np.maximum(rl.luma(v), 0.0722 * v.max(-1))
    s_ = 1.0 / (m.white - m.black)
    y = (n - m.black) * s_
    soft = 0.5 * (y + np.sqrt(y * y + 0.004 ** 2))
    with np.errstate(divide='ignore', invalid='ignore'):
        g = np.where(n > 0, np.minimum(soft / n, s_) * m.egain, 0)
    return v * g[..., None].astype(np.float32)


m.place = place_d1
mt = matte.Matte(d / 'key-on-e0.tiff', d / 'key-off-e0.tiff')
off0 = tifffile.memmap(str(d / 'key-off-e0.tiff'), mode='r')
on0 = tifffile.memmap(str(d / 'key-on-e0.tiff'), mode='r')
on34 = tifffile.memmap(str(d / 'key-on-e34.tiff'), mode='r')
LIFT = 2.0 ** 3.4
ZONES = [('dark', 0, 0.02), ('mid', 0.02, 0.25), ('bright', 0.25, 1.0), ('glint', 1.0, 1e9)]
ped, _, sy, n_ground = pipe.ground_stats(m, mt)
T = 1024

# T: the brightest subject luminance after placement (floor 1), Exposure 0 and +3.4.
top = 0.0
for y0 in range(0, m.H, 512):
    y1 = min(m.H, y0 + 512)
    k = mt.rows(y0, y1)
    p = m.place(np.asarray(m.px[y0:y1], np.float32))
    yl = rl.luma(p)
    if (k > 0.5).any():
        top = max(top, float(yl[k > 0.5].max()))
tops = {0: max(top, 1.0), 34: max(top * LIFT, 1.0)}


def coded_luma(c):
    return rl.luma(c) * 255.0


def today(p):
    return m.display(p, placed=True)


def rolloff(p, knee, top_):
    return pipe.finish_lum(p, knee, top_, m.limit(), m.contrast, shoulder='log', white_mix=1.0,
                           style_on='channel')


def slope(fn, p, dstop=0.125):
    up, dn = 2.0 ** dstop, 2.0 ** -dstop
    return (coded_luma(fn(p * np.float32(up))) - coded_luma(fn(p * np.float32(dn)))) / (2 * dstop)


arms = {
    'today': lambda p, lift: today(p),
    'log 0.8': lambda p, lift: rolloff(p, 0.8, tops[lift]),
    'log 0.5': lambda p, lift: rolloff(p, 0.5, tops[lift]),
}
acc = {}
band = {'e0': [], 'e34': []}
twin_worst = 0.0
twin_over1 = 0
twin_n = 0
tiles = 0
for y in range(0, m.H - T + 1, T):
    for x in range(0, m.W - T + 1, T):
        k = mt.rows(y, y + T, x, x + T)
        subj = k > 0.5
        if subj.mean() < 0.02:
            continue
        tiles += 1
        v = m.crop(x, y, T, T)
        p0 = m.place(v)
        # 1. twin control on the key-off export
        prod = np.asarray(off0[y:y + T, x:x + T], np.float32) / 65535.0
        err = np.abs(today(p0) - prod).max(-1) * 65535.0
        twin_worst = max(twin_worst, float(err.max()))
        twin_over1 += int((err > 1.5).sum())
        twin_n += err.size
        # 2. the band
        if subj.mean() < 0.98:
            yl = rl.luma(v - ped)
            solid = ndi.binary_opening(yl > 12 * sy, iterations=2)
            dist = ndi.distance_transform_edt(~solid)
            b = (dist >= 3) & (dist <= 24) & subj
            if b.sum() >= 500:
                band['e0'].append(coded_luma(rl.srgb_decode(np.asarray(on0[y:y + T, x:x + T], np.float32) / 65535.0))[b])
                band['e34'].append(coded_luma(rl.srgb_decode(np.asarray(on34[y:y + T, x:x + T], np.float32) / 65535.0))[b])
        # 3. the roll-off, at Exposure 0 and +3.4, on subject pixels
        for lift, p in ((0, p0), (34, p0 * np.float32(LIFT))):
            ylp = rl.luma(p)[subj]
            ps = p[subj][None]  # 1 x n x 3
            ref = None
            for arm, fn in arms.items():
                img = fn(ps, lift)
                s = slope(lambda q: fn(q, lift), ps)[0]
                c8 = np.round(img[0] * 255.0)
                a = acc.setdefault((lift, arm), {'n': 0, 'moved1': 0, 'moved5': 0, 'at255': 0, 'white': 0,
                                                 'zones': {z: [0.0, 0] for z, _, _ in ZONES}})
                a['n'] += c8.shape[0]
                a['at255'] += int((c8 >= 255).any(-1).sum())
                a['white'] += int((c8 >= 255).all(-1).sum())
                if ref is None:
                    ref = c8
                else:
                    diff = np.abs(c8 - ref).max(-1)
                    a['moved1'] += int((diff >= 1).sum())
                    a['moved5'] += int((diff >= 5).sum())
                for z, lo, hi in ZONES:
                    sel = (ylp / LIFT ** (lift == 34) >= lo) & (ylp / LIFT ** (lift == 34) < hi)
                    a['zones'][z][0] += float(s[sel].sum())
                    a['zones'][z][1] += int(sel.sum())

res = {'name': name, 'tiles': tiles, 'twin_worst_code16': twin_worst,
       'twin_share_over_1_code16': twin_over1 / max(twin_n, 1), 'top_placed': top,
       'ground_pedestal': ped.tolist(), 'ground_sigma_luma': sy, 'ground_samples': n_ground}
for key, vals in band.items():
    if vals:
        a = np.concatenate(vals)
        res['band ' + key] = {'median': float(np.median(a)), 'p90': float(np.percentile(a, 90)),
                              'share_over_4': float((a > 4).mean()), 'n': int(a.size)}
for (lift, arm), a in acc.items():
    r = {'subject_px': a['n'], 'share_moved_1_code': a['moved1'] / a['n'],
         'share_moved_5_codes': a['moved5'] / a['n'], 'share_a_channel_at_255': a['at255'] / a['n'],
         'share_white_255': a['white'] / a['n']}
    for z, (s, n) in a['zones'].items():
        r['codes_per_stop ' + z] = s / n if n else None
        r['share ' + z] = n / a['n']
    res['exposure %s %s' % ('+3.4' if lift == 34 else '0', arm)] = r
print(json.dumps(res, indent=1))
out.write_text(json.dumps(res, indent=1))

# Crops, native pixels, one display transform (the 8-bit sRGB codes as rendered).
crops.mkdir(parents=True, exist_ok=True)
S = 380
if glint_at:
    x, y = glint_at
    v = m.crop(x, y, S, S)
    p = m.place(v)
    rl.png(crops / ('d2-%s-x%d-y%d-s%d-today-e0.png' % (name, x, y, S)), today(p))
    rl.png(crops / ('d2-%s-x%d-y%d-s%d-log08-e0.png' % (name, x, y, S)), rolloff(p, 0.8, tops[0]))
if band_at:
    x, y = band_at
    rl.png(crops / ('d2-%s-x%d-y%d-s%d-band-e0.png' % (name, x, y, S)),
           np.asarray(on0[y:y + S, x:x + S], np.float32) / 65535.0)
    rl.png(crops / ('d2-%s-x%d-y%d-s%d-band-e34.png' % (name, x, y, S)),
           np.asarray(on34[y:y + S, x:x + S], np.float32) / 65535.0)
