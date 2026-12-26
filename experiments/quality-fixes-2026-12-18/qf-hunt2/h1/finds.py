"""The crop rows of the finds.   python -B finds.py"""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[1] / 'scripts'))
import mat
from whole import *
import wsheet

HERE = pathlib.Path(__file__).resolve().parent


def put(name, rows, across=2):
    rows = rows + [np.zeros_like(rows[0])] * (-len(rows) % across)
    a = np.vstack([np.hstack(rows[k:k + across]) for k in range(0, len(rows), across)])
    cv2.imwrite(str(HERE / name), a[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 90])
    print(name, a.shape, (HERE / name).stat().st_size // 1024, 'KB')


def dragon(x, y, n=48, zoom=4):
    s = 'dragonfly'
    X, Y = mat.corner(s)
    x0, y0 = x - n // 2, y - n // 2
    cut = lambda a: np.array(a[y0 - Y:y0 - Y + n, x0 - X:x0 - X + n])
    k = mat.sharp(s, x, y)
    return mat.row([mat.show(mat.shot(s, k, x0, y0, n, n)), mat.show(cut(mat.finished(s))), cut(mat.seen(s)), mat.show(cut(mat.finished(s, 'rule-no-layer')))],
                   [f'shot {k}', f'merge {x},{y}', 'as developed', 'merge, new rule'], zoom)


if __name__ == '__main__':
    mat.guard(1.6)
    put('find-1-cut-outs.jpg', [wsheet.line('beetle', x, y, zoom=4) for x, y in ((5663, 5714), (5664, 5340), (593, 5198), (5631, 5695), (4390, 7919), (5466, 5380), (594, 5250), (4596, 8179))])
    put('find-2-red-beetle.jpg', [wsheet.line('beetle', x, y, zoom=4) for x, y in ((3603, 3811), (4914, 2962), (4904, 3229), (3760, 3371), (4549, 4553), (3756, 3065))])
    put('find-2-red-dragonfly.jpg', [dragon(x, y) for x, y in ((2778, 3037), (2781, 2924), (2796, 3126), (2870, 3056), (2896, 3204), (2753, 3726))], 1)
    put('find-3-violet-edge.jpg', [wsheet.line('scarab', x, y, zoom=4) for x, y in ((2019, 5255), (2921, 1758), (3574, 1871), (3207, 1671))] + [wsheet.line('beetle', x, y, zoom=4) for x, y in ((5276, 4641), (5295, 4811))])
