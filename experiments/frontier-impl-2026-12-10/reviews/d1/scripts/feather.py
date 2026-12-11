"""Bright pixels black in 8 bits in an export but not fully keyed: their 16-bit codes, master, distance to keyed.
  python feather.py <master> <key-on.tiff> <keyed.u8> [<key-off.tiff>]"""
import re, sys
import numpy as np, tifffile
from scipy import ndimage
mp, op, kp = sys.argv[1:4]
offp = sys.argv[4] if len(sys.argv) > 4 else None
with tifffile.TiffFile(mp) as t:
    white = float(re.search(r'"white"\s*:\s*([0-9.eE+-]+)', t.pages[0].description).group(1))
m = tifffile.memmap(mp, mode='r'); o = tifffile.memmap(op, mode='r')
off = tifffile.memmap(offp, mode='r') if offp else None
H, W = m.shape[:2]
k = np.fromfile(kp, np.uint8).reshape(H, W) == 1
dist = None
for ys in range(0, H, 512):
    mc = np.asarray(m[ys:ys+512, :, :3], np.float32); oc = np.asarray(o[ys:ys+512, :, :3]).astype(np.uint32)
    bright = mc.max(axis=2) > 0.05 * white
    black = (((oc + 128) // 257) == 0).all(axis=2)
    sel = bright & black & ~k[ys:ys+512]
    for y, x in zip(*np.nonzero(sel)):
        Y = ys + y
        win = k[max(0, Y-20):Y+21, max(0, x-20):x+21]
        d = ndimage.distance_transform_edt(~win)
        cy, cx = min(Y, 20), min(x, 20)
        print('x %d y %d master %s code16 %s key-off code16 %s dist to keyed %.1f' % (
            x, Y, np.round(mc[y, x], 4).tolist(), oc[y, x].tolist(),
            None if off is None else np.asarray(off[Y, x, :3]).tolist(), d[cy, cx]))
