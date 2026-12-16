"""Review of lane relief, point 3: the body's darks, worst place first.

Per 400 px tile (stride 200) over the subject's darkest fifth (today's grey in the two darkest tenths of the whole
subject): fine noise (grey less its 1 px Gaussian), blotches (Gaussian 1.5 px less Gaussian 6 px), colour noise
(R'-G' and B'-G' less their 1 px Gaussian), all rms in 8-bit codes, today and with Relief. The tiles are ranked by
each measure's rise; the lane's worst tiles are placed in those rankings.

Also, by bands of today's shown light, the lift and the "log contrast gain": rms of (log2 light less its 1 px
Gaussian) with Relief over today. A pure gain leaves it at 1; a curve that steepens raises it.

  python darks.py <tag> <lane_worst_x> <lane_worst_y>
"""
import json
import sys

import numpy as np
from scipy import ndimage as ndi

import rr

tag = sys.argv[1]
lane = (int(sys.argv[2]), int(sys.argv[3]))
sz = rr.sizes(tag)
W, H = sz['full']
C = 200
HC, WC = H // C, W // C
res = {'tag': tag, 'lane_worst': lane}


def grey_of(a16):
    a = np.asarray(a16).astype(np.float32) / 257.0
    return a @ rr.W8, a


off16 = np.asarray(rr.u16(tag, 'sdr-full-0.00.u16', (W, H)))
L0 = rr.light16(off16)
matte = L0 > 1e-3
g0, a0 = grey_of(off16)
del off16
cut = np.quantile(g0[matte][::7], 0.2)
dark = matte & (g0 <= cut)
res['dark_cut_grey'] = float(cut)


def cells(v):
    v = v[:HC * C, :WC * C]
    return v.reshape(HC, C, WC, C).sum((1, 3), dtype=np.float64)


def tiles(v):
    c = cells(v)
    return c[:-1, :-1] + c[1:, :-1] + c[:-1, 1:] + c[1:, 1:]


n = tiles(dark.astype(np.float32))


def maps(g, a):
    fine = g - ndi.gaussian_filter(g, 1.0)
    blot = ndi.gaussian_filter(g, 1.5) - ndi.gaussian_filter(g, 6.0)
    c1 = a[..., 0] - a[..., 1]
    c2 = a[..., 2] - a[..., 1]
    chroma = (c1 - ndi.gaussian_filter(c1, 1.0)) ** 2 + (c2 - ndi.gaussian_filter(c2, 1.0)) ** 2
    out = {}
    for k, v in (('fine', fine ** 2), ('blotch', blot ** 2), ('chroma', chroma)):
        out[k] = np.sqrt(tiles(np.where(dark, v, 0).astype(np.float32)) / np.maximum(n, 1))
    out['mean'] = tiles(np.where(dark, g, 0).astype(np.float32)) / np.maximum(n, 1)
    return out


m0 = maps(g0, a0)
del a0
ok = n >= 4000
logL0 = np.log2(np.maximum(L0, 1e-6))
hp0 = logL0 - ndi.gaussian_filter(logL0, 1.0)
bands = [1e-3 * 2 ** i for i in range(0, 11)]
for s in ('1.00', '1.25'):
    a16 = np.asarray(rr.u16(tag, f'sdr-full-{s}.u16', (W, H)))
    L1 = rr.light16(a16)
    g1, a1 = grey_of(a16)
    del a16
    m1 = maps(g1, a1)
    del a1
    rank = {}
    for k in ('fine', 'blotch', 'chroma'):
        rise = np.where(ok, m1[k] - m0[k], -np.inf)
        order = np.argsort(rise, axis=None)[::-1]
        top = []
        for idx in order[:6]:
            i, j = np.unravel_index(idx, rise.shape)
            top.append({'x': int(j * C), 'y': int(i * C), 'dark_px': int(n[i, j]),
                        'today': round(float(m0[k][i, j]), 2), 'relief': round(float(m1[k][i, j]), 2),
                        'grey_today_relief': [round(float(m0['mean'][i, j]), 1), round(float(m1['mean'][i, j]), 1)]})
        li, lj = lane[1] // C, lane[0] // C
        lane_rank = int((rise > rise[li, lj]).sum()) + 1 if ok[li, lj] else None
        rank[k] = {'top': top, 'lane_tile_rank': lane_rank, 'tiles': int(ok.sum()),
                   'lane_tile': [round(float(m0[k][li, lj]), 2), round(float(m1[k][li, lj]), 2)]}
    # Absolute: where the lifted darks are noisiest.
    absn = np.where(ok, m1['fine'], -np.inf)
    i, j = np.unravel_index(np.argmax(absn), absn.shape)
    rank['noisiest_after'] = {'x': int(j * C), 'y': int(i * C), 'fine_today_relief': [round(float(m0['fine'][i, j]), 2),
                                                                                       round(float(m1['fine'][i, j]), 2)]}
    res[s] = rank
    # Bands of today's light: lift and log contrast gain.
    logL1 = np.log2(np.maximum(L1, 1e-6))
    hp1 = logL1 - ndi.gaussian_filter(logL1, 1.0)
    rows = []
    for lo, hi in zip(bands[:-1], bands[1:]):
        sel = matte & (L0 >= lo) & (L0 < hi)
        if sel.sum() < 1000:
            continue
        rows.append({'light': [lo, hi], 'px': int(sel.sum()),
                     'lift_stops_median': round(float(np.median((logL1 - logL0)[sel])), 3),
                     'log_contrast_gain': round(float(np.sqrt((hp1[sel] ** 2).mean() / (hp0[sel] ** 2).mean())), 3)})
    res[f'bands_{s}'] = rows
    del L1, g1, logL1, hp1
print(json.dumps(res, indent=1))
(rr.RES / f'darks-{tag}.json').write_text(json.dumps(res, indent=1))
