"""Crop rows of places. python rows_of.py <list.npy> <subject> <out.jpg> <n> [size] [zoom] [first]
Each row: the sharp single shot, the merge without and with the glint layer, as developed (inside a window), the whole
linear master, the chosen picture. One framing (master px), one plain display for the linear cells."""
import sys

import lines as L
from lines import mat
import cv2
import numpy as np


def cells(s, x, y, n):
    """[(title, picture)] of the n px round x, y in master px."""
    x, y = int(round(x)) - n // 2, int(round(y)) - n // 2
    out = []
    if s in mat.SUBJECTS:
        X, Y = mat.corner(s)
        H, W = mat.shape(s)
        i, j = y - Y, x - X
        if i >= 0 and j >= 0 and i + n <= H and j + n <= W:
            k = mat.sharp(s, x + n // 2, y + n // 2)
            out.append((f'plane {k}', mat.show(mat.shot(s, k, x, y, n, n))))
            q = np.s_[i:i + n, j:j + n]
            out.append(('no layer', mat.show(mat.finished(s, 'today-no-layer')[q])))
            out.append(('merge', mat.show(mat.finished(s)[q])))
            out.append(('developed', np.array(mat.seen(s)[q])))
    if not out:
        out.append(('master', mat.show(mat.linear(s, x, y, n, n))))
    if s in mat.FINAL:
        fx, fy = mat.frame(s)
        H, W = mat.final_shape(s)
        c = mat.final(s, max(x - fx, 0), max(y - fy, 0), n, n)
        if c.shape[:2] == (n, n):
            out.append(('chosen', (c / 257. + .5).astype('u1')))
    return out


def sheet(s, at, path, n=64, zoom=4, words=None):
    rows = []
    for i, (x, y) in enumerate(at):
        c = cells(s, x, y, n)
        t = [f'{i + 1}: {int(x)},{int(y)} ' + (words[i] if words else '')] + [None] * (len(c) - 1)
        rows.append(mat.row([q for _, q in c], [f'{a or ""} {b}' for a, (b, _) in zip(t, c)], zoom))
    w = max(r.shape[1] for r in rows)
    rows = [np.pad(r, ((0, 0), (0, w - r.shape[1]), (0, 0))) for r in rows]
    cv2.imwrite(path, np.vstack(rows)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 90])


if __name__ == '__main__':
    mat.guard()
    q = np.load(sys.argv[1])
    s, path, n = sys.argv[2], sys.argv[3], int(sys.argv[4])
    size, zoom, first = (int(v) for v in (sys.argv[5:] + ['64', '4', '0'][len(sys.argv) - 5:]))
    q = q[first:first + n]
    z = '-z' in sys.argv[1]
    w = [('RGBY'[int(p[8])] + ' ' + ('col', 'row', 'chk')[int(p[9])] if z else f'{"RGB"[int(p[8])]}{"xyc"[int(p[9])]}' if '-k' in sys.argv[1] else f'{"RB"[int(p[8])]} {p[9]:.1f}px') for p in q]
    sheet(s, q[:, 1:3], path, size, zoom, w)
