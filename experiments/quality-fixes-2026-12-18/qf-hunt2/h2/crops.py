"""h2: the crop rows of the finds, native px drawn 2 or 3 times, one framing in a row. python crops.py

`Develop` is qf-groundkey's picture: its masters of the scarab and both beetles carry the relative rule with its floor. The picture of
today's merge as developed is mat.seen, and only the kept windows have it.
"""
import pathlib
import sys
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from hunt import K, mat                       # noqa: E402
from look import chosen, lying                # noqa: E402
import cv2                                    # noqa: E402
import numpy as np                            # noqa: E402
import tifffile                               # noqa: E402
mat.guard()
C = 'G:/strehl-work/qf-c27/masters/green-scarab/ring-floor/master.tiff'
(HERE / 'crops').mkdir(exist_ok=True)


def save(name, rows):
    w = max(r.shape[1] for r in rows)
    rows = [np.pad(r, ((0, 0), (0, w - r.shape[1]), (0, 0))) for r in rows]
    cv2.imwrite(str(HERE / 'crops' / (name + '.jpg')), np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 90])


def dev(s, x, y, n):
    return K.code(lying(K.dev(s, 'off'), x, y, n))


rows = []
s = 'scarab'
X, Y = mat.corner(s)
for x, y in ((4984, 5620), (5000, 5830), (5020, 5380)):
    n, a, b = 120, x - 60, y - 60
    k = mat.sharp(s, x, y, 1)
    now, rule = (lying(tifffile.memmap(p, mode='r'), x, y, n) for p in (mat.MASTER[s], C))
    rows.append(mat.row([q[..., ::-1] for q in (mat.show(mat.shot(s, k, a, b, n, n), 3), mat.show(now, 3), mat.show(rule, 3), np.array(mat.seen(s)[b - Y:b - Y + n, a - X:a - X + n]), dev(s, x, y, n), K.code(chosen(s, x, y, n)))],
                        ['shot %d, %d,%d' % (k, x, y), 'merge today', 'relative rule + floor', 'today, developed', 'rule + floor, developed', 'chosen'], 2))
save('2-violet-outline-scarab', rows)

rows = []
for x, y in ((2050, 5560), (2050, 6060)):
    n = 300
    m = lying(K.master('night'), x, y, n)
    p = K.code(chosen('second', x, y, n))
    rows.append(mat.row([q[..., ::-1] for q in (mat.show(m, 3), mat.show(m, 5), p, K.lift(p, 4))], ['second beetle, master %d,%d' % (x, y), 'master, 4 times lighter', 'chosen', 'chosen x4'], 1))
save('1-torn-rim-second', rows)

for name, s, k, st, n, pl in (('3-hairs-gone-scarab', 'scarab', 'scarab', 3, 120, ((3694, 6550), (3602, 6634), (2402, 8178))),
                              ('4-orange-lobes-beetle', 'beetle', 'sternocera', 3, 240, ((6082, 5065), (564, 5192), (4507, 2066))),
                              ('5-half-removed-beetle', 'beetle', 'sternocera', 3, 120, ((2334, 1630), (1910, 2306), (474, 6454), (918, 3970)))):
    rows = []
    for x, y in pl:
        m = lying(K.master(k), x, y, n)
        rows.append(mat.row([q[..., ::-1] for q in (mat.show(m, st), dev(k, x, y, n), K.code(chosen(s, x, y, n)))], ['master %d,%d' % (x, y), 'Develop, no key', 'chosen'], 2 if n < 200 else 1))
    save(name, rows)
