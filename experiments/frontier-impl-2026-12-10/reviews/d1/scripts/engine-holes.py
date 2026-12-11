"""Bright black pixels of an engine photograph: exact 16-bit zeros, overlap with the desktop key's mask, positions.
  python eng_holes.py <master> <result.tiff> <keyed.u8> <out.json>"""
import json, re, sys
import numpy as np, tifffile
mp, rp, kp, op = sys.argv[1:5]
with tifffile.TiffFile(mp) as t:
    white = float(re.search(r'"white"\s*:\s*([0-9.eE+-]+)', t.pages[0].description).group(1))
m = tifffile.memmap(mp, mode='r'); r = tifffile.memmap(rp, mode='r')
H, W = m.shape[:2]
k = np.fromfile(kp, np.uint8).reshape(H, W) == 1
pts = []
z16 = 0
for ys in range(0, H, 512):
    mc = np.asarray(m[ys:ys+512, :, :3], np.float32); rc = np.asarray(r[ys:ys+512, :, :3]).astype(np.uint32)
    bright = mc.max(axis=2) > 0.05 * white
    black = (((rc + 128) // 257) == 0).all(axis=2)
    yy, xx = np.nonzero(bright & black)
    z16 += int((bright & black & (rc == 0).all(axis=2)).sum())
    for y, x in zip(yy, xx):
        pts.append((int(x), int(ys + y)))
ink = sum(k[y, x] for x, y in pts)
print('holes', len(pts), 'exact 16-bit zero', z16, 'inside the desktop key mask', int(ink))
json.dump(pts, open(op, 'w'))
