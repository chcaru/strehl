"""Composition 'the shield without its dust': Cyphogastra pronotum. python clean.py

The dirt is named: the fibre by a line, crumbs by a point each, specks by what they are (small, bright, without colour, not a hair in its
pit). Every named thing goes; nothing else is touched."""
import cv2
import numpy as np
import tifffile

from common import DEPTHS, W, fit, label, marked, master, save, show
from quote import G, L, quote
from strips import trace

X, Y, WD, HT, wh = 2500, 2200, 2700, 2900, .2
P = np.array(master('cyphogastra')[Y:Y + HT, X:X + WD], np.float32)
d = tifffile.imread(DEPTHS['cyphogastra'])[0]
depth = cv2.resize(d, None, fx=16, fy=16, interpolation=cv2.INTER_LINEAR)[Y:Y + HT, X:X + WD]
lum = P @ L
ox, oy = 3300 - X, 3300 - Y
FIBRE = [(768, 758), (880, 755), (1000, 780), (1100, 808), (1170, 850), (1235, 930), (1300, 1000), (1370, 1085), (1440, 1190), (1490, 1270), (1528, 1335)]
CRUMBS = [(1060, 632), (1155, 770), (1212, 1165), (445, 1015), (400, 680), (470, 735), (955, 925), (1218, 965), (835, 415), (850, 450), (1470, 245), (1285, 355), (1296, 398),
          (1007, 153), (768, 758), (130, 1330), (1388, 595), (560, 15), (940, 300), (240, -725), (243, -640), (236, -800), (30, -996), (-42, 1714)]


def named():
    m = np.zeros((HT, WD), np.uint8)
    f = trace(lum, np.array(FIBRE, float) + (ox, oy), reach=10)
    np.save(W / 'fibre.npy', f)
    cv2.polylines(m, [np.round(f).astype(np.int32)], False, 1, 19)
    base = cv2.medianBlur((np.clip(lum / .3, 0, 1) * 255).astype(np.uint8), 61).astype(np.float32) / 255 * .3
    g = G(lum, 1.5)
    g3 = G(lum, 3)
    for x, y in CRUMBS:                                        # a crumb: all that joins its point and is far lighter than the ground round it
        r = 230 if y < -500 else 150
        ya, xa = max(0, oy + y - r), ox + x - r
        q = g3[ya:oy + y + r, xa:ox + x + r]
        cy, cx = oy + y - ya, r
        top = np.median(q[cy - 4:cy + 5, cx - 4:cx + 5])
        low = np.percentile(q, 40)
        up = cv2.morphologyEx((q > low + .28 * (top - low)).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((11, 11), np.uint8))
        _, lab = cv2.connectedComponents(up)
        if lab[cy, cx]:
            hit = lab == lab[cy, cx]
            if hit.sum() < 26000:
                m[ya:oy + y + r, xa:ox + x + r][hit] = 1
            else:
                print('crumb', x, y, 'runs into the surface', int(hit.sum()))
    # specks: small, bright and colourless; hairs are long and thin and stay
    hi = (g > base * 2 + .025).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(hi)
    sat = (P.max(2) - P.min(2)) / np.maximum(P.max(2), 1e-6)
    k = 0
    for i in range(1, n):
        x, y, w, h, a = st[i]
        if not 12 < a < 900 or max(w, h) > 42:
            continue
        q = lab[y:y + h, x:x + w] == i
        pts = np.stack(np.where(q), 1).astype(np.float32)
        (_, _), (r1, r2), _ = cv2.minAreaRect(pts)
        if max(r1, r2) > 2.1 * max(min(r1, r2), 2) or np.median(sat[y:y + h, x:x + w][q]) > .3:
            continue
        m[y:y + h, x:x + w][q] = 1
        k += 1
    print('specks', k)
    return cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13)))


if __name__ == '__main__':
    m = named()
    out, share, c = quote(P, m, depth)
    print('tiles', len(c), 'median misfit %.2f' % np.median(c), 'masked px', int((m > 0).sum()), '%.2f %% of the rectangle' % (100 * (m > 0).mean()))
    np.savez(W / 'clean.npz', out=out, share=share, mask=m)
    a, b = show(P, wh), show(out, wh)
    r = np.s_[oy:oy + 1500, ox + 150:ox + 1650]
    save(W / 'look/clean-place.jpg', np.vstack([a[r], b[r]]))
    save(W / 'look/clean-mark.jpg', fit(marked(b, share), 1350))
    save(W / 'look/clean-all.jpg', np.hstack([fit(a, 1300), fit(b, 1300)]))
