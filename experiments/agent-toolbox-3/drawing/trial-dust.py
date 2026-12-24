"""`trial` for the dust: the fibre's own mask laid where the shield is clean, so the truth is known. python trial-dust.py

Arms: quote; a chain of today's heals (crates/strehl-edit neighbourhood.rs: a clone disc with one gain a channel from a ring at
1.05 to 1.35 radii, feather 0.3), re-written here from its description; a smooth fill; and a wrong-place control."""
import cv2
import numpy as np

from clean import FIBRE, HT, P, WD, X, Y, depth, named, ox, oy, wh
from common import W, label, save, show
from quote import G, L, quote

dirt = named()
f = np.load(W / 'fibre.npy')
print('%-10s %-22s %6s %6s %8s %8s' % ('moved', 'arm', 'fine', 'mid', 'tone err', 'r'))
rows, table = [], {}
for sx, sy in ((-260, 330), (150, -420), (-150, 260), (-420, -300)):
    m = np.zeros((HT, WD), np.uint8)
    q = np.round(f + (sx, sy)).astype(np.int32)
    cv2.polylines(m, [q], False, 1, 27)
    if (q[:, 0].max() > WD - 60) or (q[:, 1].max() > HT - 60) or q.min() < 60:
        continue
    y0, y1, x0, x1 = q[:, 1].min() - 320, q[:, 1].max() + 320, q[:, 0].min() - 320, q[:, 0].max() + 320
    y0, x0 = max(y0, 0), max(x0, 0)
    c = np.s_[y0:y1, x0:x1]
    T, mm, dd = P[c], m[c], dirt[c]
    test = (cv2.erode(mm, np.ones((5, 5), np.uint8)) > 0) & (cv2.dilate(dd, np.ones((9, 9), np.uint8)) == 0)
    arms = {}
    hidden = T.copy()
    hidden[cv2.erode(mm, np.ones((9, 9), np.uint8)) > 0] = .25              # a bright fibre with the margin a mask is given
    arms['quote'] = quote(hidden, mm, depth[c], avoid=dd)[0]
    h = hidden.copy()
    qq = q - (x0, y0)
    d = qq[-1] - qq[0]
    nrm = np.array([-d[1], d[0]]) / np.hypot(*d) * 60
    R = 19
    yy, xx = np.mgrid[-R:R + 1, -R:R + 1]
    rr = np.hypot(yy, xx) / R
    a = np.clip((1 - rr) / .3, 0, 1)[..., None]
    for cx, cy in qq[::17]:
        s = hidden[cy + int(nrm[1]) - R:cy + int(nrm[1]) + R + 1, cx + int(nrm[0]) - R:cx + int(nrm[0]) + R + 1]
        t = h[cy - R:cy + R + 1, cx - R:cx + R + 1]
        ring = (rr > .8) & (mm[cy - R:cy + R + 1, cx - R:cx + R + 1] == 0)
        g = np.clip(t[ring].mean(0) / np.maximum(s[ring].mean(0), 1e-5), .25, 4) if ring.sum() > 9 else 1
        t[:] = t * (1 - a) + s * g * a
    arms["today's heal, in a chain"] = h
    t8 = show(hidden, wh)
    arms['smooth fill (Telea)'] = cv2.inpaint(t8, mm, 5, cv2.INPAINT_TELEA)
    e = lambda v: np.log((v.astype(np.float32) if v.dtype == np.uint8 else show(v, wh).astype(np.float32)) @ L + 6)        # noqa: E731
    B = lambda v, a, b: (G(e(v), a) - G(e(v), b))[test]                                             # noqa: E731
    for n, v in arms.items():
        r = (B(v, .7, 2).std() / B(T, .7, 2).std(), B(v, 3, 9).std() / B(T, 3, 9).std(), np.sqrt(np.mean((G(e(v), 12) - G(e(T), 12))[test] ** 2)), np.corrcoef(B(v, .8, 5), B(T, .8, 5))[0, 1])
        table.setdefault(n, []).append(r)
        print('%-10s %-22s %6.2f %6.2f %8.2f %8.2f' % (((sx, sy), n) + r) if False else '(%d,%d) %-26s %5.2f %5.2f %5.2f %5.2f' % ((sx, sy, n) + r))
    k = len(qq) // 2
    cy, cx = np.clip(qq[k][1], 200, T.shape[0] - 200), np.clip(qq[k][0], 200, T.shape[1] - 200)
    w = np.s_[cy - 200:cy + 200, cx - 200:cx + 200]
    p = [label(show(T, wh)[w], 'the truth (%d,%d)' % (X + x0 + cx - 200, Y + y0 + cy - 200)), label(show(hidden, wh)[w], 'hidden')]
    p += [label((v if v.dtype == np.uint8 else show(v, wh))[w], n) for n, v in arms.items()]
    rows.append(np.hstack(p))
for n, v in table.items():
    print('mean of %d  %-26s fine %.2f mid %.2f tone %.2f r %.2f' % ((len(v), n) + tuple(np.mean(v, 0))))
save(W / 'look/trial-dust.png', np.vstack(rows[:2]))
