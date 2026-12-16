"""Review of lane relief: native crops, today against Relief, one display transform (the SDR rendition's 16-bit
sRGB codes rounded to 8 bits), origin and size in the name.

  python crops.py <tag> full|web <x> <y> <size> <label> [strengths=1.00,1.25] [stretch]
With `stretch` k, a second panel multiplies the codes by k (clipped) to make near-black visible: inspection only,
named so.
"""
import sys

import numpy as np

import rr

tag, kind, x, y, s, label = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), sys.argv[6]
strengths = sys.argv[7].split(',') if len(sys.argv) > 7 else ['1.00', '1.25']
stretch = float(sys.argv[8]) if len(sys.argv) > 8 else None
sz = rr.sizes(tag)
size = sz['full'] if kind == 'full' else sz['web']
name = 'sdr-full' if kind == 'full' else 'sdr-web'
crops = [rr.to8(rr.u16(tag, f'{name}-{t}.u16', size)[y:y + s, x:x + s]) for t in ['0.00'] + strengths]
tail = '-vs-'.join(['today'] + [f'relief{t}' for t in strengths])
p = rr.panel(rr.PICS / f'{tag}-{kind}-{label}-x{x}-y{y}-s{s}-{tail}.png', crops)
print(p)
if stretch:
    st = [np.clip(c.astype(np.float32) * stretch, 0, 255).astype(np.uint8) for c in crops]
    print(rr.panel(rr.PICS / f'{tag}-{kind}-{label}-x{x}-y{y}-s{s}-{tail}-codesx{stretch:g}-inspection.png', st))
