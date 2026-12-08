"""The display fine-band gate with the election's own artefacts left out (a screening proxy for the
frame-anchored gate in anchor.py; needs no single-frame renders).

  python cheapgate.py <off master> <off log> <glint dump prefix> <out.json> label=master [...]

Domain, band and classes as gs3b/fine-display.py. Excluded from core and ring: pixels within 2 px
of the edge of the off render's discs (D = gauss_1.5(off) - gauss_1.5(arm1) > 0.02 on display green:
the light the layer took away; its boundary is the disc's rim) and within 3 px of the off render's
dark holes in clipped glare (holes.py's definition). What is left is `kept`; the gate is arm over
off on `kept`, core and ring, at least 0.98.

Plants (display domain), scored as extra arms against off:
  off+blur0.1:  off + 0.1 m (gauss_1.0(off) - off) in the soft mask: a detail loss the gate must fail.
  arm1+blur0.1: the same on the first arm.
  off+rims-rand / arm1+rims-rand: annuli (radius 8 px, sigma 0.8, peak 0.08) at random mask points,
                one per core component: artefact energy that is not detail.
"""
import json
import re
import sys

import numpy as np
import tifffile
from scipy import ndimage

off_p, log_p, dump, out_p = sys.argv[1:5]
arms = [a.split('=', 1) for a in sys.argv[5:]]
white = float(re.search(r'^tone +: black \S+, white ([0-9.]+) \(linear\)', open(log_p).read(), re.M).group(1))
meta = json.loads(open(dump + '.json').read())
mask = np.fromfile(dump + '-mask.f32', np.float32).reshape(meta['h'], meta['w'])
core = np.fromfile(dump + '-core.f32', np.float32).reshape(meta['h'], meta['w'])
A = tifffile.memmap(off_p)
Bs = [(l, tifffile.memmap(p)) for l, p in arms]
a1n = Bs[0][0]
H, W = A.shape[:2]
S = 128
Hc, Wc = H - H % S, W - W % S
band = lambda f: ndimage.gaussian_filter(f, 0.7) - ndimage.gaussian_filter(f, 1.6)
ncomp = ndimage.label(core > 0.5)[1]
# random annulus centres over the mask (master px), as many as core components
rng = np.random.default_rng(20261208)
mp = np.argwhere(mask > 0)
cents = (mp[rng.integers(0, len(mp), ncomp)] * 2 + rng.integers(0, 2, (ncomp, 2))) if len(mp) else np.zeros((0, 2), int)
R = 12
gy, gx = np.mgrid[-R:R + 1, -R:R + 1]
ann = 0.08 * np.exp(-0.5 * ((np.hypot(gy, gx) - 8.0) / 0.8) ** 2)


def disp(g):
    v = np.clip(g / white, 0, 1)
    return np.where(v <= 0.0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - 0.055)


def holes(g):
    return (g < 0.3 * white) & (ndimage.gaussian_filter((g >= white).astype(np.float64), 2.0) >= 0.4)


def rims_strip(ya, yb):
    out = np.zeros((yb - ya, W))
    for cy, cx in cents[(cents[:, 0] >= ya - R) & (cents[:, 0] < yb + R)]:
        iy = cy - ya
        y0, x0 = iy - R, cx - R
        y0c, y1c, x0c, x1c = max(0, y0), min(yb - ya, y0 + 2 * R + 1), max(0, x0), min(W, x0 + 2 * R + 1)
        if y1c <= y0c or x1c <= x0c:
            continue
        sub = ann[y0c - y0:y1c - y0, x0c - x0:x1c - x0]
        np.maximum(out[y0c:y1c, x0c:x1c], sub, out=out[y0c:y1c, x0c:x1c])
    return out


names = ['off'] + [l for l, _ in Bs] + ['off+blur0.1', a1n + '+blur0.1', 'off+rims-rand', a1n + '+rims-rand']
acc = {}
G = 24
for y0 in range(0, Hc, 1024):
    y1 = min(y0 + 1024, Hc)
    ya, yb = max(0, y0 - G), min(H, y1 + G)
    go = np.asarray(A[ya:yb, :, 1], np.float64)
    gs = {'off': disp(go)}
    for l, B in Bs:
        gs[l] = disp(np.asarray(B[ya:yb, :, 1], np.float64))
    a1 = gs[a1n]
    soft = np.clip(np.repeat(np.repeat(mask[ya // 2:(yb + 1) // 2], 2, 0), 2, 1)[ya % 2:ya % 2 + yb - ya, :W], 0, 1)
    D = ndimage.gaussian_filter(gs['off'], 1.5) - ndimage.gaussian_filter(a1, 1.5)
    Sd = D > 0.02
    edge = (Sd & (ndimage.distance_transform_edt(Sd) <= 2)) | (~Sd & (ndimage.distance_transform_edt(~Sd) <= 2))
    near = ndimage.distance_transform_edt(~holes(go)) <= 3
    of = gs['off']
    gs['off+blur0.1'] = of + 0.1 * soft * (ndimage.gaussian_filter(of, 1.0) - of)
    gs[a1n + '+blur0.1'] = a1 + 0.1 * soft * (ndimage.gaussian_filter(a1, 1.0) - a1)
    rp = rims_strip(ya, yb)
    gs['off+rims-rand'] = of + rp
    gs[a1n + '+rims-rand'] = a1 + rp
    sl = slice(y0 - ya, y0 - ya + y1 - y0)
    es = {k: band(v)[sl, :Wc] ** 2 for k, v in gs.items()}
    m = soft[sl, :Wc]
    ex = (edge | near)[sl, :Wc]
    for c, s in (('core', m >= 0.99), ('ring', (m > 0) & (m < 0.99))):
        for part, ps in (('all', s), ('kept', s & ~ex), ('excluded', s & ex)):
            a = acc.setdefault(f'{c}_{part}', {'n': 0})
            a['n'] += int(ps.sum())
            for k in names:
                a[k] = a.get(k, 0.0) + float(es[k][ps].sum())
    print('rows', y0, flush=True)
res = {'white': white, 'components': int(ncomp)}
for k, a in acc.items():
    c = k.split('_')[0]
    res[k] = {'px_share_of_class': round(a['n'] / max(1, acc[f'{c}_all']['n']), 4),
              'off_energy_share_of_class': round(a['off'] / acc[f'{c}_all']['off'], 4) if acc[f'{c}_all']['off'] else None,
              **{n: round(a[n] / a['off'], 4) if a['off'] else None for n in names if n != 'off'}}
json.dump(res, open(out_p, 'w'), indent=1)
print(json.dumps(res, indent=1))
