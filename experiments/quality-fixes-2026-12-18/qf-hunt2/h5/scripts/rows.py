"""Rows of crops for the eye: own shot | the shot across the step | merge in the window | whole master | rule | developed | chosen.
    python sheet.py <subject> <folder> <out.jpg> <side px> <zoom> x,y,label ..."""
import mat  # first: it sets the thread limits
import sys
import cv2
import numpy as np

mat.guard()
s, d, out, side, zoom = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5])
own, sure = np.load(d + '/own.npy', mmap_mode='r'), np.load(d + '/sure.npy', mmap_mode='r')
X0, Y0 = mat.corner(s)
W = {'beetle': 4, 'scarab': 9, 'dragonfly': 7}[s]
fin, bare, dev = mat.finished(s), mat.finished(s, 'today-no-layer'), mat.seen(s)
if s in mat.FINAL:
    fx, fy = mat.frame(s)
rows = []
rule = mat.finished(s, 'rule')
for a in sys.argv[6:]:                                      # x,y,label or x,y,label,own plane,plane across
    x, y, name, *given = a.split(',')
    x, y = int(x), int(y)
    l, t = x - side // 2, y - side // 2
    c = np.s_[t - Y0:t - Y0 + side, l - X0:l - X0 + side]
    o, q = np.array(own[c]), np.array(sure[c]) > 10
    m = side // 2
    k = int(np.median(o[m - 5:m + 6, m - 5:m + 6]))
    far = o[q & (np.abs(o - k) >= 3 * W)]
    j = int(np.median(far)) if len(far) else k
    if given:
        k, j = map(int, given)
    cells = [mat.show(mat.shot(s, k, l, t, side, side)), mat.show(mat.shot(s, j, l, t, side, side)),
             mat.show(np.array(fin[c])), mat.show(mat.linear(s, l, t, side, side)), mat.show(np.array(rule[c])), np.array(dev[c])]
    names = [f'{name} own {k}', f'across {j}', f'merge {x},{y}', 'whole master', 'one-exposure rule', 'developed']
    if s in mat.FINAL:
        f = mat.final(s, l - fx, t - fy, side, side)[..., :3]
        cells.append((f / 257 + .5).astype('u1') if f.dtype == np.uint16 else f)
        names.append('chosen')
    cells = [v.copy() for v in cells]
    for v in cells:
        for i in (0, -1):
            v[m, 0 if i == 0 else -4:4 if i == 0 else None] = 255
            v[0 if i == 0 else -4:4 if i == 0 else None, m] = 255
    rows.append(mat.row(cells, names, zoom))
cv2.imwrite(out, np.vstack(rows)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92])
