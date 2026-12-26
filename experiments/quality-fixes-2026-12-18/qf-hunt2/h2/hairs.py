"""h2, test G of measure.md: fine things at the outline that the best single shot holds and the merge has lost. Windows only.

    python hairs.py SUBJECT      cells of 16 px at the outline: within 60 px of the ground whose best shot has structure (energy over noise 25 or more);
                                 the merge's fine amplitude over that shot's, both in the merge's green. Under a third: lost.
    python hairs.py SUBJECT look the worst cells: the shot, the merge, the same as developed with the key
"""
import json
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import hunt                                   # noqa: E402
from hunt import K, OUT, mat                  # noqa: E402
import cv2                                    # noqa: E402
import numpy as np                            # noqa: E402


def fine(g):
    d = g - cv2.GaussianBlur(g, (0, 0), 2)
    h, w = (np.array(d.shape) // 16)
    return np.sqrt((d[:h * 16, :w * 16]**2).reshape(h, 16, w, 16).mean((1, 3)))


def run(s):
    X, Y = mat.corner(s)
    H, W = mat.shape(s)
    e = mat.energy(s)
    d = hunt.load('key-' + s)
    g = K.up(hunt.open_ground(d).astype(np.uint8), 4)[Y:Y + H, X:X + W]
    del d
    h, w = H // 16, W // 16
    near = g[:h * 16, :w * 16].reshape(h, 16, w, 16).max((1, 3))
    near = cv2.dilate(near, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (21, 21))) > 0       # 160 px from ground that itself begins 100 px off the animal
    k, top = e.argmax(0), e.max(0)
    ask = near & (top >= 25)
    ask[:3] = ask[-3:] = False
    ask[:, :3] = ask[:, -3:] = False
    m = fine(np.ascontiguousarray(mat.finished(s)[..., 1]).astype('f4'))
    a = np.zeros((h, w), 'f4')
    M = np.array(mat.MATRIX[s], 'f4')[1]
    for q in np.unique(k[ask]):
        p = mat.plane(s, int(q))
        f = fine((p @ M / mat.WHITE).astype('f4'))
        t = ask & (k == q)
        a[t] = f[t]
        del p
    r = np.where(ask, m / np.maximum(a, 1e-9), np.nan)
    mid = float(np.nanmedian(r))
    bad = ask & (r < mid / 3)
    i, j = np.nonzero(bad)
    o = np.argsort(-a[i, j] * (1 - r[i, j] / mid))
    pl = [dict(x=int(X + j[u] * 16 + 8), y=int(Y + i[u] * 16 + 8), k=int(k[i[u], j[u]]), ratio=round(float(r[i[u], j[u]] / mid), 2), e=round(float(top[i[u], j[u]]), 0)) for u in o]
    (OUT / ('hairs-' + s + '.json')).write_text(json.dumps(pl))
    print(s, 'cells asked', int(ask.sum()), 'middle ratio %.2f' % mid, 'under a third', int(bad.sum()), 'under a half', int((ask & (r < mid / 2)).sum()), pl[:12], flush=True)


def look(s, n=96):
    pl = json.loads((OUT / ('hairs-' + s + '.json')).read_text())
    got = []
    for p in pl:
        if all(abs(p['x'] - q['x']) + abs(p['y'] - q['y']) > 60 for q in got) and len(got) < 12:
            got.append(p)
    X, Y = mat.corner(s)
    H, W = mat.shape(s)
    rows = []
    import look as L
    for a in range(0, len(got), 6):
        c, t = [], []
        for p in got[a:a + 6]:
            x, y = min(max(p['x'] - n // 2, X), X + W - n), min(max(p['y'] - n // 2, Y), Y + H - n)
            b = L.STOPS[s] + 1
            c.append(np.vstack([mat.show(mat.shot(s, p['k'], x, y, n, n), b), mat.show(np.array(mat.finished(s)[y - Y:y - Y + n, x - X:x - X + n]), b)])[..., ::-1])
            t.append('%d,%d %.2f' % (p['x'], p['y'], p['ratio']))
        while len(c) < 6:
            c.append(np.zeros_like(c[0]))
            t.append('')
        rows.append(mat.row(c, t, 3))
    cv2.imwrite(str(OUT / 'look' / ('hairs-' + s + '.png')), np.vstack(rows))


if __name__ == '__main__':
    mat.guard()
    look(sys.argv[1]) if sys.argv[2:] else run(sys.argv[1])
