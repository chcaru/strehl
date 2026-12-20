"""Review qf-review-huekeep: the lane's owner pairs. Same container settings on both sides? Where do
the two sides differ (above-white pixels of the window, per the dump), and by how much?

usage: python pairs.py <owner-pairs dir>
"""
import os
import re
import sys

import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-review-huekeep/scripts')
import col  # noqa: E402

D = sys.argv[1]
DUMP = 'C:/strehl-scratch/impl/qf-huekeep/dump/base-'


def boxes(b, want=(b'colr', b'clli', b'mdcv', b'av1C', b'pixi', b'ispe')):
    out = {}
    for w in want:
        i = b.find(w)
        if i >= 4:
            n = int.from_bytes(b[i - 4:i], 'big')
            out[w.decode()] = b[i - 4:i - 4 + n].hex()
    return out


files = sorted(os.listdir(D))
for f in files:
    m = re.match(r'(.+)-x(\d+)-y(\d+)-(\d+)-today\.avif$', f)
    if not m:
        continue
    pic, x0, y0, s = m.group(1), int(m.group(2)), int(m.group(3)), int(m.group(4))
    for other in ('hue', 'hue-lum'):
        g = f.replace('-today.avif', f'-{other}.avif')
        if not os.path.exists(os.path.join(D, g)):
            continue
        a, b = open(os.path.join(D, f), 'rb').read(), open(os.path.join(D, g), 'rb').read()
        ba, bb = boxes(a), boxes(b)
        same = {k: ba.get(k) == bb.get(k) for k in set(ba) | set(bb)}
        ca, cb = col.decode(os.path.join(D, f)), col.decode(os.path.join(D, g))
        diff = (ca != cb).any(2)
        dmax = np.abs(ca.astype(int) - cb.astype(int)).max(2)
        # above-white mask of the window from the lane's dump
        idx = np.fromfile(DUMP + pic + '.idx', dtype=np.uint32) if os.path.exists(DUMP + pic + '.idx') else None
        txt = ''
        if idx is not None:
            import json
            W = json.load(open(DUMP + pic + '.json'))['width']
            lin = (idx & 0x7FFFFFFF).astype(np.int64)
            ab = (idx & 0x80000000) != 0
            yy, xx = lin[ab] // W, lin[ab] % W
            k = (yy >= y0) & (yy < y0 + s) & (xx >= x0) & (xx < x0 + s)
            mask = np.zeros((s, s), bool)
            mask[yy[k] - y0, xx[k] - x0] = True
            txt = (f'above-white {mask.sum()} px ({100 * mask.mean():.1f} %); outside: differ {100 * diff[~mask].mean():.1f} %, '
                   f'max {dmax[~mask].max()} codes; inside: differ {100 * diff[mask].mean():.1f} %, '
                   f'p50/p95/max {np.percentile(dmax[mask], 50):.0f}/{np.percentile(dmax[mask], 95):.0f}/{dmax[mask].max()}')
        print(f'{f} vs {other}: sizes {len(a)} / {len(b)}; boxes equal {same}; {txt}')
