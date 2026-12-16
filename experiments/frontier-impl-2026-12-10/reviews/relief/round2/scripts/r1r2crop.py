"""Native crops: today / round 1 at 1.00 / round 2 at 1.00, one display transform (16-bit sRGB codes rounded to
8 bits). Round 1 is its `relief-exports` full TIFF (the same SDR rendition as an export); round 2 is the dump's.
Optional `stretch` k writes a second, inspection-only panel with codes x k.

  python r1r2crop.py <tag> <x> <y> <size> <label> [stretch]
"""
import sys

import numpy as np
import tifffile

import rr

tag, x, y, s, label = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
stretch = float(sys.argv[6]) if len(sys.argv) > 6 else None
sz = rr.sizes(tag)
today = rr.to8(rr.u16(tag, 'sdr-full-0.00.u16', sz['full'])[y:y + s, x:x + s])
r2 = rr.to8(rr.u16(tag, 'sdr-full-1.00.u16', sz['full'])[y:y + s, x:x + s])
r1 = rr.to8(tifffile.memmap(str(rr.SCR / 'r1' / tag / 'export.tiff'))[y:y + s, x:x + s])
crops = [today, r1, r2]
p = rr.panel(rr.PICS / f'{tag}-full-{label}-x{x}-y{y}-s{s}-today-round1-round2-relief1.00.png', crops)
print(p)
d = {'r1_vs_r2_codes_mean_max': [float(np.abs(r1.astype(int) - r2).max(-1).mean()), int(np.abs(r1.astype(int) - r2).max())],
     'today_vs_r2_mean': float(np.abs(today.astype(int) - r2).max(-1).mean())}
print(d)
if stretch:
    print(rr.panel(rr.PICS / f'{tag}-full-{label}-x{x}-y{y}-s{s}-today-round1-round2-relief1.00-codesx{stretch:g}-inspection.png',
                   [np.clip(c.astype(np.float32) * stretch, 0, 255).astype(np.uint8) for c in crops]))
