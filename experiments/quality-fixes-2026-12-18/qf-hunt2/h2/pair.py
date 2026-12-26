"""h2: how wide are the hairs without green? Whole masters: today against the rule of relative evidence with its floor (qf-c27's arms).

    python pair.py CASE          px where one master is violet (green under half of the smaller of red and blue) and under half the
                                 other's green, while the other is not violet; both ways round. At the outline and everywhere.
"""
import json
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import hunt                                   # noqa: E402
from hunt import K, OUT, mat                  # noqa: E402
import cv2                                    # noqa: E402
import numpy as np                            # noqa: E402
import tifffile                               # noqa: E402
C = 'G:/strehl-work/qf-c27/masters/'
PAIR = {'scarab': (mat.MASTER['scarab'], C + 'green-scarab/ring-floor/master.tiff'),
        'beetle': (mat.MASTER['beetle'], C + 'black-jewel-beetle/ring-floor/master.tiff'),
        'crossed': (C + 'cyphogastra-crossed/installed/master.tiff', C + 'cyphogastra-crossed/ring-floor-hits/master.tiff'),
        'second': (C + 'cyphogastra-night/installed/master.tiff', C + 'cyphogastra-night/ring-floor-hits/master.tiff')}

mat.guard()
s = sys.argv[1]
a, b = (tifffile.memmap(p, mode='r') for p in PAIR[s])
W, H = a.shape[:2]
near = None
if s != 'second':
    d = hunt.load('key-' + s)
    g = hunt.open_ground(d).astype(np.uint8)
    del d
    near = K.up((cv2.dilate(g, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (81, 81))) > 0).astype(np.uint8), 4)
one = [np.zeros((H, W), np.uint8), np.zeros((H, W), np.uint8)]
for y in range(0, H, 256):
    n = min(256, H - y)
    p, q = (np.rot90(np.array(m[:, H - y - n:H - y]), 1).astype('f4') * (14848 if m.dtype.kind == 'f' else 14848 / 65535) for m in (a, b))
    v = [(u[..., 1] < .5 * np.minimum(u[..., 0], u[..., 2])) & (u.max(-1) > 30) for u in (p, q)]
    one[0][y:y + n] = v[0] & ~v[1] & (q[..., 1] > 60) & (p[..., 1] < .5 * q[..., 1])
    one[1][y:y + n] = v[1] & ~v[0] & (p[..., 1] > 60) & (q[..., 1] < .5 * p[..., 1])
for name, m in (('violet today only', one[0]), ('violet with the rule only', one[1])):
    for w, t in (('at the outline', None if near is None else m * near[:H, :W]), ('everywhere', m)):
        if t is None:
            continue
        c = cv2.dilate(t, np.ones((5, 5), np.uint8))
        n, _, st, ce = cv2.connectedComponentsWithStats(c)
        px = np.array([t[r[1]:r[1] + r[3], r[0]:r[0] + r[2]].sum() for r in st[1:]]) if n > 1 else np.zeros(0)
        o = np.argsort(-px)
        pl = [dict(x=int(ce[i + 1][0]), y=int(ce[i + 1][1]), w=int(st[i + 1][2]), h=int(st[i + 1][3]), px=int(px[i])) for i in o if px[i] >= 20]
        print(s, name, w, 'px', int(t.sum()), 'places of 20 px or more', len(pl), [(q['x'], q['y'], q['px']) for q in pl[:12]], flush=True)
        (OUT / ('pair-%s-%s-%s.json' % (s, 'today' if 'today' in name else 'rule', w.split()[-1]))).write_text(json.dumps(pl))
