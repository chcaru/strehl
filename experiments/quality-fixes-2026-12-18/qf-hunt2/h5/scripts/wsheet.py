"""Rows for the whole masters: merge plain | two stops lighter | depth | chosen.  python wsheet.py <subject> <out.jpg> <side> <zoom> x,y,label ..."""
import mat  # first: it sets the thread limits
import pathlib
import sys
import cv2
import numpy as np
import tifffile

mat.guard()
s, out, side, zoom = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
dep = np.rot90(tifffile.imread(pathlib.Path(mat.MASTER[s]).with_name('result.depth.tif'))[0], 1)
rows = []
for a in sys.argv[5:]:
    x, y, name = a.split(',', 2)
    x, y = int(x), int(y)
    l, t = np.clip(x - side // 2, 0, 6336 - side), np.clip(y - side // 2, 0, 9504 - side)
    v = mat.linear(s, l, t, side, side)
    d = dep[np.ix_((np.arange(t, t + side) // 16), (np.arange(l, l + side) // 16))]
    d8 = np.clip((d - d.min()) / max(d.max() - d.min(), 1) * 255, 0, 255).astype('u1')
    cells = [mat.show(v), mat.show(v, 2), cv2.applyColorMap(d8, cv2.COLORMAP_TURBO)[..., ::-1]]
    names = [f'{name} merge {x},{y}', '2 stops up', f'plane {d.min():.0f}..{d.max():.0f}']
    if s in mat.FINAL:
        fx, fy = mat.frame(s)
        H, W = mat.final_shape(s)
        c = np.zeros((side, side, 3), 'u1')
        x0, y0 = l - fx, t - fy
        if 0 <= x0 and 0 <= y0 and x0 + side <= W and y0 + side <= H:
            f = mat.final(s, x0, y0, side, side)[..., :3]
            c = (f / 257 + .5).astype('u1') if f.dtype == np.uint16 else f
        cells.append(c)
        names.append('chosen')
    rows.append(mat.row(cells, names, zoom))
cv2.imwrite(out, np.vstack(rows)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 90])
