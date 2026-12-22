"""python pairb.py SINGLE.tiff FOURSHOT.tiff COUNTS.json OUT.png
The single-shot stack's outlined glints (top) and the same places in the four-shot stack of the same subject (below).
Places are matched on log green, 120 px, within 60 px; an affine fitted on the matches over 0.9 predicts the others,
which are then searched again within 14 px with a 60 px template. 40 px at x6, one gain."""
import json, sys, cv2, numpy as np, tifffile
from PIL import Image
from crop import show
a, b = (np.nan_to_num(tifffile.imread(f)[..., :3]) for f in sys.argv[1:3])
L = [(d['x'], d['y']) for d in json.load(open(sys.argv[3]))['list']]
hp = lambda v: np.float32(np.log(np.maximum(v[..., 1], 0) + .02))


def match(x, y, px, py, t, s):
    r = cv2.matchTemplate(hp(b[py - t - s:py + t + s, px - t - s:px + t + s]), hp(a[y - t:y + t, x - t:x + t]),
                          cv2.TM_CCOEFF_NORMED)
    _, v, _, (lx, ly) = cv2.minMaxLoc(r)
    return px - s + lx, py - s + ly, v


M = {p: match(*p, *p, 60, 60) for p in L}
G = [p for p in L if M[p][2] > .9]
A = np.array([[x, y, 1] for x, y in G], float)
C = np.linalg.lstsq(A, np.array([M[p][:2] for p in G], float), rcond=None)[0]
cells = []
for p in L:
    if M[p][2] <= .9:
        q = np.round(np.array([*p, 1]) @ C).astype(int)
        M[p] = match(*p, *map(int, q), 30, 14)
    X, Y, v = M[p]
    q = b[Y - 6:Y + 7, X - 6:X + 7]
    neu = int(((q.max(2) - q.min(2) < .02 * q.max(2)) & (q.max(2) > .05)).sum())
    print(p, '->', (X, Y), 'corr %.2f' % v, 'four-shot peak RGB', np.round(q.max((0, 1)), 2), 'neutral px', neu)
    cells.append(np.concatenate([np.pad(show(c, .45).repeat(6, 0).repeat(6, 1), ((0, 4), (0, 4), (0, 0)), constant_values=128)
                                 for c in (a[p[1] - 20:p[1] + 20, p[0] - 20:p[0] + 20], b[Y - 20:Y + 20, X - 20:X + 20])], 0))
Image.fromarray(np.concatenate(cells, 1)).save(sys.argv[4])
