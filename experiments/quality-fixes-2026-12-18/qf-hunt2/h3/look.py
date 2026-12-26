"""Rows of native crops at places.   python look.py <out.png> <subject> <size> <zoom> <stops> <x,y> [...]     (x, y in master px)

Columns: the single sharp shot (inside a window), the master without the glint layer where there is one, the master, as developed (inside
a window), as chosen (where there is one). The linear ones all through one plain display at <stops>. Ticks show the place's middle."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'scripts'))
import mat                                                                                                                      # noqa: E402

import numpy as np                                                                                                              # noqa: E402
import tifffile                                                                                                                 # noqa: E402

NOLAYER = {'scarab': 'off-gs', 'dragonfly': 'off-dfly'}                 # off-jav is another picture, not the second beetle


def cells(s, x, y, n, stops):
    x0, y0 = max(x - n // 2, 0), max(y - n // 2, 0)
    out = []
    if s in mat.SUBJECTS:
        X, Y = mat.corner(s)
        H, W = mat.shape(s)
        inside = X <= x0 and Y <= y0 and x0 + n <= X + W and y0 + n <= Y + H
    else:
        inside = False
    if inside:
        k = mat.sharp(s, x, y)
        out.append(('shot %d' % k, mat.show(mat.shot(s, k, x0, y0, n, n), stops)))
        out.append(('no layer', mat.show(mat.finished(s, 'today-no-layer')[y0 - Y:y0 - Y + n, x0 - X:x0 - X + n], stops)))
    elif s in NOLAYER:
        a = tifffile.memmap(mat.G / 'qf-glintring/out' / NOLAYER[s] / 'master.tiff', mode='r')
        out.append(('no layer', mat.show(np.rot90(np.array(a[x0:x0 + n, a.shape[1] - y0 - n:a.shape[1] - y0]), 1), stops)))
    out.append(('master', mat.show(mat.linear(s, x0, y0, n, n), stops)))
    if inside:
        out.append(('developed', np.array(mat.seen(s)[y0 - Y:y0 - Y + n, x0 - X:x0 - X + n])))
    if s in mat.FINAL:
        fx, fy = mat.frame(s)
        H, W = mat.final_shape(s)
        a, b = x0 - fx, y0 - fy
        if a >= 0 and b >= 0 and a + n <= W and b + n <= H:
            out.append(('chosen', (mat.final(s, a, b, n, n) / 257 + .5).astype('u1')))
    return out


def page(path, s, n, zoom, stops, places, labels=None):
    import cv2
    rows = []
    for i, (x, y) in enumerate(places):
        c = cells(s, int(x), int(y), n, stops)
        c = [(t, a) for t, a in c if a.shape[:2] == (n, n)]
        t = [t for t, _ in c]
        t[0] = '%s %d,%d %s' % (labels[i] if labels else i + 1, x, y, t[0])
        r = mat.row([a for _, a in c], t, zoom)
        rows.append(r)
    w = max(r.shape[1] for r in rows)
    rows = [np.pad(r, ((0, 0), (0, w - r.shape[1]), (0, 0))) for r in rows]
    cv2.imwrite(path, np.vstack(rows)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 90])


if __name__ == '__main__':
    mat.guard()
    path, s, n, zoom, stops = sys.argv[1:6]
    page(path, s, int(n), int(zoom), float(stops), [tuple(map(int, a.split(','))) for a in sys.argv[6:]])
