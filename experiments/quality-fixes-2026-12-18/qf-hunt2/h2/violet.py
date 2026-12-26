"""h2, find: hairs at the outline whose green is gone in the merge (they turn violet or blue).

    python violet.py window SUBJECT   against the sharp shot, px by px, for the arms that exist; a shot two planes on is the placebo
    python violet.py whole            whole masters: px at the outline with green under half of both red and blue, today and with the rule

A px counts in the window if it is near the ground, its cell of 16 px has a sharp shot (energy 25 or more), the shot's green there
is 40 DN or more and no less than the smaller of its red and blue, and the merge's green is under half of the smaller of its red and blue.
"""
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import hunt                                   # noqa: E402
from hunt import K, mat                       # noqa: E402
import cv2                                    # noqa: E402
import numpy as np                            # noqa: E402
import tifffile                               # noqa: E402
ARMS = 'today', 'today-no-layer', 'today-guard', 'rule', 'rule-no-layer'


def window(s):
    X, Y = mat.corner(s)
    H, W = mat.shape(s)
    e = mat.energy(s)
    k, top = e.argmax(0), e.max(0)
    d = hunt.load('key-' + s)
    g = K.up(hunt.open_ground(d).astype(np.uint8), 4)[Y:Y + H, X:X + W]
    del d
    h, w = H // 16, W // 16
    near = g[:h * 16, :w * 16].reshape(h, 16, w, 16).max((1, 3))
    near = cv2.dilate(near, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (21, 21))) > 0
    M = np.array(mat.MATRIX[s], 'f4')
    for name, ask in (('at the outline', near & (top >= 25)), ('all the rest', ~near & (top >= 25))):
        n = dict.fromkeys(ARMS + ('placebo',), 0)
        asked, where = 0, []
        for q in np.unique(k[ask]):
            t = ask & (k == q)
            i, j = np.nonzero(t)
            p = mat.plane(s, int(q))
            z = mat.plane(s, int(min(q + 2, e.shape[0] - 1)))
            for a, b in zip(i * 16, j * 16):
                f = p[a:a + 16, b:b + 16].astype('f4') @ M.T / mat.WHITE
                lit = (f[..., 1] > 40 / 14848) & (f.max(-1) < .8) & (f[..., 1] >= np.minimum(f[..., 0], f[..., 2]))
                asked += int(lit.sum())
                def bad(m):
                    return lit & (m[..., 1] < .5 * np.minimum(m[..., 0], m[..., 2]))
                for arm in ARMS:
                    c = int(bad(np.array(mat.finished(s, arm)[a:a + 16, b:b + 16]).astype('f4')).sum())
                    n[arm] += c
                    if arm == 'today' and c > 15:
                        where.append((c, int(X + b + 8), int(Y + a + 8), int(q)))
                n['placebo'] += int(bad(z[a:a + 16, b:b + 16].astype('f4') @ M.T / mat.WHITE).sum())
            del p, z
        print(s, name, 'cells', int(ask.sum()), 'lit px asked', asked, n, 'worst', sorted(where)[::-1][:12], flush=True)


def whole():
    C = 'G:/strehl-work/qf-c27/masters/'
    for s, key, arms in (('scarab', 'key-scarab', (mat.MASTER['scarab'], C + 'green-scarab/ring-floor/master.tiff')),
                         ('beetle', 'key-beetle', (mat.MASTER['beetle'], C + 'black-jewel-beetle/ring-floor/master.tiff')),
                         ('crossed', 'key-crossed', (C + 'cyphogastra-crossed/installed/master.tiff', C + 'cyphogastra-crossed/ring-floor-hits/master.tiff')),
                         ('night', None, (C + 'cyphogastra-night/installed/master.tiff', C + 'cyphogastra-night/ring-floor-hits/master.tiff'))):
        if key is None:
            continue
        d = hunt.load(key)
        g = hunt.open_ground(d).astype(np.uint8)
        del d
        near = K.up((cv2.dilate(g, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (81, 81))) > 0).astype(np.uint8), 4)
        for p in arms:
            a = tifffile.memmap(p, mode='r')
            W, H = a.shape[0], a.shape[1]
            tot, clear = 0, 0
            keep = np.zeros((H // 16 + 1, W // 16 + 1), np.int32)
            for y in range(0, H - 255, 256):
                q = np.rot90(np.array(a[:, H - y - 256:H - y]), 1).astype('f4') * (14848 if a.dtype.kind == 'f' else 14848 / 65535)
                v = (q[..., 1] < .5 * np.minimum(q[..., 0], q[..., 2])) & (q.max(-1) > 40) & (near[y:y + 256, :W] > 0)
                tot += int(v.sum())
                h, w = 16, W // 16
                keep[y // 16:y // 16 + 16, :w] = v[:, :w * 16].reshape(h, 16, w, 16).sum((1, 3))
            i, j = np.nonzero(keep >= 40)
            o = np.argsort(-keep[i, j])[:14]
            print(s, pathlib.Path(p).parent.name, 'px', tot, 'cells of 40 px or more', len(i), [(int(j[u] * 16 + 8), int(i[u] * 16 + 8), int(keep[i[u], j[u]])) for u in o], flush=True)


if __name__ == '__main__':
    mat.guard()
    whole() if sys.argv[1] == 'whole' else window(sys.argv[2])
