"""Native crops for the review of qh-capture: side by side panels from developed renders (result.tiff,
sRGB 16-bit, top byte, no other transform) and optionally a linear master view (max-normalised by a stated
divisor, then sRGB gamma 2.2: a highlight view to see glints' colour above the develop's white), with a
4 px white gap. Each panel may be offset (dy, dx) to register an arm to the reference.

Usage: python -I crop.py <out.png> <y> <x> <size> <panel> [<panel> ...]
  panel = result:<dir>[@dy,dx] | linear:<dir>:<divisor>[@dy,dx] | depth:<dir>
"""
import sys
from pathlib import Path

import numpy as np
import tifffile
from PIL import Image

out, y, x, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
panels = []
for spec in sys.argv[5:]:
    off = (0, 0)
    if "@" in spec:
        spec, o = spec.split("@")
        off = tuple(int(v) for v in o.split(","))
    kind, rest = spec.split(":", 1)
    yy, xx = y + off[0], x + off[1]
    if kind == "result":
        a = tifffile.memmap(Path(rest) / "result.tiff") if False else None
        try:
            a = tifffile.memmap(str(Path(rest) / "result.tiff"))
        except Exception:
            a = tifffile.imread(str(Path(rest) / "result.tiff"))
        p = (np.asarray(a[yy:yy + n, xx:xx + n, :3]) >> 8).astype(np.uint8)
    elif kind == "linear":
        dd, div = rest.rsplit(":", 1)
        a = tifffile.memmap(str(Path(dd) / "master.tiff"))
        v = np.clip(np.asarray(a[yy:yy + n, xx:xx + n, :3]) / float(div), 0, 1)
        p = (255 * v ** (1 / 2.2)).astype(np.uint8)
    elif kind == "depth":
        dep = tifffile.imread(str(Path(rest) / "result.depth.tif"))[0]
        cy, cx = yy // 16, xx // 16
        blk = dep[cy:cy + n // 16, cx:cx + n // 16]
        blk = np.kron(blk, np.ones((16, 16)))
        g = (255 * np.clip(blk / 63.0, 0, 1)).astype(np.uint8)
        p = np.stack([g, g, g], axis=2)
        # mark planes 6 and 7 (0-based) in red
        m = np.kron((np.rint(dep[cy:cy + n // 16, cx:cx + n // 16]) >= 6) & (np.rint(dep[cy:cy + n // 16, cx:cx + n // 16]) <= 7),
                    np.ones((16, 16))).astype(bool)
        p[m] = [220, 40, 40]
    panels.append(p)
gap = np.full((n, 4, 3), 255, np.uint8)
row = [panels[0]]
for p in panels[1:]:
    row += [gap, p]
Image.fromarray(np.concatenate(row, axis=1)).save(out)
print("wrote", out)
