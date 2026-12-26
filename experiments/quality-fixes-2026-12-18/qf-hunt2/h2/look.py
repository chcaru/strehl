"""h2: the worst places of a case as native crops, one framing in a row.

    python look.py CASE [SIZE]        G:/strehl-work/qf-hunt2/h2/look/CASE-n.png, four places a sheet, and CASE-list.txt
    python look.py many CASE FROM TO  test A's places by rank, small: the master above, the picture under it
    python look.py at CASE x,y[,note] ...   the same for places given by hand

Columns: the linear master (one brightness for the whole case), the same lifted, Develop without a key, the picture
(chosen, or with the key), the same four times lighter. A red tick on the first column's edge stands at the place.
"""
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from hunt import K, OUT, H, W, mat, name      # noqa: E402
import cv2                                    # noqa: E402
import numpy as np                            # noqa: E402

STOPS = {'beetle': 3., 'sternocera': 3., 'scarab': 2., 'second': 3., 'dragonfly': 1., 'lanternfly': 1., 'crossed': 3.}
LOOK = OUT / 'look'


def lying(a, x, y, n):
    """n px square round x, y (upright) out of a picture kept lying."""
    q = np.zeros((n, n, 3), a.dtype)
    x0, y0 = x - n // 2, y - n // 2
    X0, X1, Y0, Y1 = max(x0, 0), min(x0 + n, W), max(y0, 0), min(y0 + n, H)
    q[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0] = np.rot90(np.array(a[X0:X1, H - Y1:H - Y0]), 1)
    return q


def chosen(s, x, y, n):
    fx, fy = mat.frame(s)
    h, w = mat.final_shape(s)
    q = np.zeros((n, n, 3), np.uint16)
    x0, y0 = x - n // 2 - fx, y - n // 2 - fy
    X0, X1, Y0, Y1 = max(x0, 0), min(x0 + n, w), max(y0, 0), min(y0 + n, h)
    q[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0] = mat.final(s, X0, Y0, X1 - X0, Y1 - Y0)
    return q


def line(case, x, y, n, note='', zoom=2):
    s = case.split('-', 1)[1]
    m = lying(K.master(name(case)), x, y, n)
    c = [mat.show(m, STOPS[s]), mat.show(m, STOPS[s] + 3)]
    t = ['%s %d,%d' % (note, x, y), 'master +3 stops more']
    if name(case) != 'night':
        c.append(K.code(lying(K.dev(name(case), 'off'), x, y, n)))
        t.append('Develop, no key')
    p = K.code(chosen(s, x, y, n) if case.startswith('final') else lying(K.dev(name(case), 'on'), x, y, n))
    c += [p, K.lift(p, 4)]
    t += ['chosen' if case.startswith('final') else 'with the key', 'the same x4']
    return mat.row([q[..., ::-1] for q in c], t, zoom)


def sheets(case, pl, n, tag=''):
    LOOK.mkdir(exist_ok=True)
    for i in range(0, len(pl), 3):
        cv2.imwrite(str(LOOK / ('%s%s-%d.png' % (case, tag, i // 3))), np.vstack([line(case, p['x'], p['y'], n, p['note']) for p in pl[i:i + 3]]))


def many(case, first, last, n=96):
    """Test A's places by rank: Develop without a key (the master for the second beetle) over the picture; twelve to a sheet."""
    o = json.loads((OUT / (case + '.json')).read_text())['A'][first:last]
    s = case.split('-', 1)[1]
    for i in range(0, len(o), 12):
        rows = []
        for a in range(i, min(i + 12, len(o)), 6):
            c, t = [], []
            for k, p in enumerate(o[a:min(a + 6, i + 12)]):
                x, y = p['x'], p['y']
                u = mat.show(lying(K.master(name(case)), x, y, n), STOPS[s] + 1)
                v = K.code(chosen(s, x, y, n) if case.startswith('final') else lying(K.dev(name(case), 'on'), x, y, n))
                c.append(np.vstack([u, v])[..., ::-1])
                t.append('%d: %d,%d' % (first + a + k + 1, x, y))
            while len(c) < 6:
                c.append(np.zeros_like(c[0]))
                t.append('')
            rows.append(mat.row(c, t, 3))
        LOOK.mkdir(exist_ok=True)
        cv2.imwrite(str(LOOK / ('%s-many-%d.png' % (case, (first + i) // 12))), np.vstack(rows))


if __name__ == '__main__':
    mat.guard()
    if sys.argv[1] == 'many':
        many(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
        sys.exit()
    if sys.argv[1] == 'at':
        pl = [(q.split(',') + [''])[:3] for q in sys.argv[3:]]
        sheets(sys.argv[2], [dict(x=int(a), y=int(b), note=c) for a, b, c in pl], 160, '-at')
        sys.exit()
    case, n = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 160
    o = json.loads((OUT / (case + '.json')).read_text())
    got, want = [], dict(A=7, B=7, C=6)
    for more in (0, 20):
        for k in 'ABC':
            have = sum(p['note'][0] == k for p in got)
            for p in o[k][have:want[k] + more]:
                if len(got) < 20 and all(abs(p['x'] - q['x']) + abs(p['y'] - q['y']) > 60 for q in got):
                    got.append(dict(p, note='%s %d' % (k, o[k].index(p) + 1)))
    sheets(case, got, n)
    for p in got:
        print(p['note'], p['x'], p['y'], 'px', p['px'], 'box', p['w'], p['h'], 'score', p['score'])
