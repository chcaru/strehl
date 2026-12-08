"""Whole-frame display fine band by mask class, with the ring and core split at the election's disc
edges, and planted controls.

  python rimgate.py <off master> <off log> <glint dump prefix> <out.json> label=master [...]

Domain and band exactly as gs3b/fine-display.py: display green (clip(green / white, 0, 1), sRGB
curve, white the off render's tone white), DoG 0.7 - 1.6 px, squared; classes core m >= 0.99, ring
0 < m < 0.99 of the dump's mask (plane grid, 2 x 2). Rows to H - H % 128, columns to W - W % 128,
as fine-display.py, so `core`/`ring` here reproduce its figures.

Disc split (from the off render and the FIRST arm): D = gauss_1.5(off) - gauss_1.5(arm1) on display
green, the disc S = D > 0.02 (light the layer took away). edge = within 2 px of S's boundary (the
disc's rim), disc = inside S farther than 2 px, clear = outside S farther than 2 px.

Plants on the first arm (display domain, before the band), scored as extra arms:
  +blur<a>: arm1 + a * m * (gauss_1.0(arm1) - arm1), m the soft mask: a texture blur in the mask.
  +rims:    arm1 + an annulus (radius 8 px, sigma 0.8 px, peak 0.08) at each core component's
            centroid: a fine-band artefact.
  +blurring-clear0.3: the blur at 0.3 applied only where the pixel is in the ring's clear subclass
            (texture away from any disc): a detail loss confined to texture pixels.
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
Bs = [(lab, tifffile.memmap(p)) for lab, p in arms]
H, W = A.shape[:2]
S = 128
Hc, Wc = H - H % S, W - W % S
band = lambda f: ndimage.gaussian_filter(f, 0.7) - ndimage.gaussian_filter(f, 1.6)

lab, n = ndimage.label(core > 0.5)
cents = np.array(ndimage.center_of_mass(core > 0.5, lab, range(1, n + 1))) * 2 + 0.5 if n else np.zeros((0, 2))
R = 12
gy, gx = np.mgrid[-R:R + 1, -R:R + 1]
ann = 0.08 * np.exp(-0.5 * ((np.hypot(gy, gx) - 8.0) / 0.8) ** 2)


def disp(g):
    v = np.clip(g / white, 0, 1)
    return np.where(v <= 0.0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - 0.055)


def rims_strip(ya, yb):
    out = np.zeros((yb - ya, W))
    sel = (cents[:, 0] >= ya - R) & (cents[:, 0] < yb + R)
    for cy, cx in cents[sel]:
        iy, ix = int(round(cy)) - ya, int(round(cx))
        y0, y1, x0, x1 = iy - R, iy + R + 1, ix - R, ix + R + 1
        sy0, sx0 = max(0, -y0), max(0, -x0)
        y0c, y1c, x0c, x1c = max(0, y0), min(yb - ya, y1), max(0, x0), min(W, x1)
        if y1c <= y0c or x1c <= x0c:
            continue
        sub = ann[sy0:sy0 + y1c - y0c, sx0:sx0 + x1c - x0c]
        np.maximum(out[y0c:y1c, x0c:x1c], sub, out=out[y0c:y1c, x0c:x1c])
    return out


names = ['off'] + [l for l, _ in Bs] + [Bs[0][0] + p for p in ('+blur0.15', '+blur0.3', '+rims', '+blur-clear0.3')]
CL = ['core', 'ring', 'outside', 'ring_edge', 'ring_disc', 'ring_clear', 'core_edge', 'core_disc', 'core_clear']
acc = {c: {'n': 0, **{a: 0.0 for a in names}} for c in CL}
G = 24
for y0 in range(0, Hc, 1024):
    y1 = min(y0 + 1024, Hc)
    ya, yb = max(0, y0 - G), min(H, y1 + G)
    gs = {'off': disp(np.asarray(A[ya:yb, :, 1], np.float64))}
    for l, B in Bs:
        gs[l] = disp(np.asarray(B[ya:yb, :, 1], np.float64))
    a1 = gs[Bs[0][0]]
    m_full = np.clip(np.repeat(np.repeat(mask[ya // 2:(yb + 1) // 2], 2, 0), 2, 1)[ya % 2:ya % 2 + yb - ya, :W], 0, 1)
    D = ndimage.gaussian_filter(gs['off'], 1.5) - ndimage.gaussian_filter(a1, 1.5)
    Sd = D > 0.02
    din = ndimage.distance_transform_edt(Sd)
    dout = ndimage.distance_transform_edt(~Sd)
    edge = (Sd & (din <= 2)) | (~Sd & (dout <= 2))
    clear_full = (~Sd) & (~edge)
    blur1 = ndimage.gaussian_filter(a1, 1.0) - a1
    p = Bs[0][0]
    gs[p + '+blur0.15'] = a1 + 0.15 * m_full * blur1
    gs[p + '+blur0.3'] = a1 + 0.3 * m_full * blur1
    gs[p + '+rims'] = a1 + rims_strip(ya, yb)
    gs[p + '+blur-clear0.3'] = a1 + 0.3 * m_full * clear_full * blur1
    sl = slice(y0 - ya, y0 - ya + y1 - y0)
    es = {k: band(v)[sl, :Wc] ** 2 for k, v in gs.items()}
    m = m_full[sl, :Wc]
    e, sd = edge[sl, :Wc], Sd[sl, :Wc]
    base = {'core': m >= 0.99, 'ring': (m > 0) & (m < 0.99), 'outside': m <= 0}
    sub = {'edge': e, 'disc': sd & ~e, 'clear': ~sd & ~e}
    cls = dict(base)
    for b in ('ring', 'core'):
        for s, v in sub.items():
            cls[f'{b}_{s}'] = base[b] & v
    for c, s in cls.items():
        acc[c]['n'] += int(s.sum())
        for k in names:
            acc[c][k] += float(es[k][s].sum())
    print('rows', y0, y1, flush=True)
tot = sum(acc[c]['n'] for c in ('core', 'ring', 'outside'))
res = {'white': white, 'cores': int(n)}
for c in CL:
    v = acc[c]
    res[c] = {'share': round(v['n'] / tot, 5), 'off_energy_share_of_class': None,
              **{k: round(v[k] / v['off'], 4) if v['off'] else None for k in names if k != 'off'}}
for b in ('ring', 'core'):
    for s in ('edge', 'disc', 'clear'):
        c = f'{b}_{s}'
        res[c]['off_energy_share_of_class'] = round(acc[c]['off'] / acc[b]['off'], 4) if acc[b]['off'] else None
        # the class's part of the parent's change (arm1 - off), as a fraction of the parent's off energy
        res[c]['part_of_parent_change'] = round((acc[c][Bs[0][0]] - acc[c]['off']) / acc[b]['off'], 4) if acc[b]['off'] else None
json.dump(res, open(out_p, 'w'), indent=1)
print(json.dumps(res, indent=1))
