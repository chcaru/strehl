"""Dark holes inside clipped glare: how much of the display fine-band change they carry, and whether
any single frame shows them.

  python holes.py split <off> <off log> <dump> <out.json> label=master [...]
  python holes.py frames <off> <off log> <dump> <out.json> <blocks.json> <frames dir glob prefix> label=master [...]

A hole (green, linear, per image): v < 0.3 x white while at least 40 % of the surrounding
Gaussian (sigma 2 px) is at or above white. The display domain, band and mask classes are
fine-display.py's. `near` = within 3 px of a hole of the off render.

split: whole-frame core and ring fine band, each arm over off, split into `near` off's holes and
the rest, with each part's share of the class's change.
frames: for each block (x, y, size) of blocks.json, the hole pixels of each arm and of every frame
`<prefix><k>/master.tiff` (registered to off on the block's band by phase correlation, global
offset first), and the largest count over the frames.
"""
import glob
import json
import re
import sys

import numpy as np
import tifffile
from scipy import ndimage

mode, off_p, log_p, dump, out_p = sys.argv[1:6]
white = float(re.search(r'^tone +: black \S+, white ([0-9.]+) \(linear\)', open(log_p).read(), re.M).group(1))
meta = json.loads(open(dump + '.json').read())
mask = np.fromfile(dump + '-mask.f32', np.float32).reshape(meta['h'], meta['w'])
A = tifffile.memmap(off_p)
H, W = A.shape[:2]
band = lambda f: ndimage.gaussian_filter(f, 0.7) - ndimage.gaussian_filter(f, 1.6)


def disp(g):
    v = np.clip(g / white, 0, 1)
    return np.where(v <= 0.0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - 0.055)


def holes(g):
    return (g < 0.3 * white) & (ndimage.gaussian_filter((g >= white).astype(np.float64), 2.0) >= 0.4)


def phase(a, b):
    Fa = np.fft.fft2(a - a.mean())
    Fb = np.fft.fft2(b - b.mean())
    r = np.fft.ifft2(np.conj(Fa) * Fb / (np.abs(Fa * np.conj(Fb)) + 1e-12)).real
    y, x = np.unravel_index(np.argmax(r), r.shape)
    n, m = r.shape
    return int(y if y < n // 2 else y - n), int(x if x < m // 2 else x - m)


if mode == 'split':
    arms = [(l, tifffile.memmap(p)) for l, p in (a.split('=', 1) for a in sys.argv[6:])]
    S = 128
    Hc, Wc = H - H % S, W - W % S
    acc = {}
    for y0 in range(0, Hc, 1024):
        y1 = min(y0 + 1024, Hc)
        ya, yb = max(0, y0 - 16), min(H, y1 + 16)
        go = np.asarray(A[ya:yb, :, 1], np.float64)
        near = ndimage.distance_transform_edt(~holes(go)) <= 3
        es = {'off': band(disp(go))}
        for l, B in arms:
            es[l] = band(disp(np.asarray(B[ya:yb, :, 1], np.float64)))
        sl = slice(y0 - ya, y0 - ya + y1 - y0)
        m = np.repeat(np.repeat(mask[y0 // 2:y1 // 2], 2, 0), 2, 1)[:, :Wc]
        nr = near[sl, :Wc]
        for c, s in (('core', m >= 0.99), ('ring', (m > 0) & (m < 0.99))):
            for part, ps in (('all', s), ('near', s & nr), ('rest', s & ~nr)):
                a = acc.setdefault(f'{c}_{part}', {'n': 0})
                a['n'] += int(ps.sum())
                for k, e in es.items():
                    a[k] = a.get(k, 0.0) + float((e[sl, :Wc][ps] ** 2).sum())
        print('rows', y0, flush=True)
    res = {'white': white}
    for k, a in acc.items():
        c = k.split('_')[0]
        tot = acc[f'{c}_all']
        res[k] = {'px': a['n'], 'off_energy_share': round(a['off'] / tot['off'], 4),
                  **{l: round(a[l] / a['off'], 4) for l, _ in arms},
                  **{f'{l}_part_of_class_change': round((a[l] - a['off']) / tot['off'], 4) for l, _ in arms}}
    json.dump(res, open(out_p, 'w'), indent=1)
    print(json.dumps(res, indent=1))
else:
    blocks_p, prefix = sys.argv[6:8]
    arms = [(l, tifffile.memmap(p)) for l, p in (a.split('=', 1) for a in sys.argv[8:])]
    blocks = json.load(open(blocks_p))
    frames = {int(re.search(r'f(\d+)[\\/]master', p).group(1)): tifffile.memmap(p)
              for p in glob.glob(prefix + '*/master.tiff')}
    G = 64
    # global offsets of each frame against off, on the band of a 1024 px window at the frame centre
    gl = {}
    cy, cx = H // 2 - 512, W // 2 - 512
    if blocks:
        cy = min(max(0, int(np.median([b[1] for b in blocks])) - 512), H - 1024)
        cx = min(max(0, int(np.median([b[0] for b in blocks])) - 512), W - 1024)
    ref = band(disp(np.asarray(A[cy:cy + 1024, cx:cx + 1024, 1], np.float64)))
    for k, F in frames.items():
        gl[k] = phase(ref, band(disp(np.asarray(F[cy:cy + 1024, cx:cx + 1024, 1], np.float64))))
    res = {'white': white, 'frames': sorted(frames), 'blocks': []}
    for x, y, s in blocks:
        g = np.asarray(A[y:y + s, x:x + s, 1], np.float64)
        m = np.repeat(np.repeat(mask[y // 2:(y + s) // 2 + 1, x // 2:(x + s) // 2 + 1], 2, 0), 2, 1)[y % 2:y % 2 + s, x % 2:x % 2 + s] > 0
        row = {'x': x, 'y': y, 's': s, 'off': int((holes(g) & m).sum())}
        for l, B in arms:
            row[l] = int((holes(np.asarray(B[y:y + s, x:x + s, 1], np.float64)) & m).sum())
        ob = band(disp(g))
        fc = {}
        for k, F in sorted(frames.items()):
            dy, dx = gl[k]
            yy, xx = y + dy - G, x + dx - G
            if yy < 0 or xx < 0 or yy + s + 2 * G > H or xx + s + 2 * G > W:
                continue
            fw = np.asarray(F[yy:yy + s + 2 * G, xx:xx + s + 2 * G, 1], np.float64)
            ly, lx = phase(ob, band(disp(fw[G:G + s, G:G + s])))
            if max(abs(ly), abs(lx)) > 12:
                ly = lx = 0
            f = fw[G + ly:G + ly + s, G + lx:G + lx + s]
            fc[k] = int((holes(f) & m).sum())
        row['frames_max'] = max(fc.values()) if fc else None
        row['frames_argmax'] = max(fc, key=fc.get) if fc else None
        row['frames_with_any'] = sum(1 for v in fc.values() if v > 0)
        row['frames_scored'] = len(fc)
        res['blocks'].append(row)
        print(row, flush=True)
    json.dump(res, open(out_p, 'w'), indent=1)
