"""posterise.py: does the first agent's anchor curve for the gold flatten the net at full size?

The same crop of the same master through three curves, all else equal (the same stops in, the same colour):
  anchors    nine typed points, light -> lightness (points as in the first agent's program), wide light as he had it
  no relief  this program's smooth curve alone
  A          the smooth curve with the fine relief laid back
Numbers over the brightest 15 % of the crop: the spread of fine lightness (L*, against a 6 px mean), and the share of pixels
that stand where the curve gives less than 1 L* per third of a stop."""
import numpy as np, cv2
from scipy.interpolate import PchipInterpolator
from light import *
from finals import A
G = np.array([(.0008, .0), (.002, .08), (.008, .22), (.03, .36), (.1, .50), (.3, .685), (.8, .86), (2.5, .97), (9, .99)])
curve = PchipInterpolator(np.log2(G[:, 0]), G[:, 1]); M = Master(); S = 400; base = M.coarse(90.); panels = []


def anchors(y, x):
    P = 60; v = np.asarray(M.v[y - P:y + S + P, x - P:x + S + P]) - VEIL; N = norm(v); a = np.ones_like(N); E = np.log2(N + .0006)
    slow, mid = nblur(E, a, 42), nblur(E, a, 10.5); e = slow + (mid - slow) * 1.25 + (E - mid) * 1.2 + 1.35 + SHIFT
    e = np.clip(e, np.log2(G[0, 0]), np.log2(G[-1, 0])); L = curve(e); slope = curve.derivative()(e) * 100 / 3
    # colour exactly as in light.py
    p = A; m = np.maximum(v.max(-1), 1e-6); d = (m[..., None] - v) / m[..., None] * p['chroma']; k = p['knee']; o = np.maximum(d - k, 0) / (.998 - k)
    d = np.where(d > k, k + (.998 - k) * o / (1 + o ** 4) ** .25, d); r = 1 - d; n = .7 * r.max(-1) + .1 * r.sum(-1); q = np.clip(r * (L ** 3 / np.maximum(n, 1e-4))[..., None], 0, 1)
    f = np.where(q < .0031308, 12.92 * q, 1.055 * np.maximum(q, 1e-9) ** (1 / 2.4) - .055).astype(np.float32); s = slice(P, P + S); return f[s, s], slope[s, s]


def Lstar(c):
    l = np.where(c < .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4) @ np.array([.2126, .7152, .0722]); return (116 * np.cbrt(np.maximum(l, 1e-6)) - 16).astype(np.float32)


for y, x in ((3700, 3050), (4000, 2900), (5000, 3050)):
    m = cv2.GaussianBlur(np.asarray(M.v[y:y + S, x:x + S]).max(-1), (0, 0), 4); hot = m > np.percentile(m, 85)
    mine = M.window(y, y + S, x, x + S, A); flat = M.window(y, y + S, x, x + S, {**A, 'relief': 0.}); SHIFT = 0.
    an, sl = anchors(y, x); L = Lstar(an); print('%d,%d anchors at the light as typed: fine spread %.2f L*, median %.1f, flat part %.0f %%' % (y, x, (L - cv2.GaussianBlur(L, (0, 0), 6))[hot].std(), np.median(L), 100 * (sl[hot] < 1).mean()))
    for _ in range(12):                                            # his light on the back brought to the same middle lightness as A
        an, sl = anchors(y, x); SHIFT += float(np.median(Lstar(mine)) - np.median(Lstar(an))) / 12
    for n, c in (('anchors', an), ('no relief', flat), ('A', mine)):
        L = Lstar(c); print('%d,%d %-10s fine spread in the gold %.2f L*; median %.1f' % (y, x, n, (L - cv2.GaussianBlur(L, (0, 0), 6))[hot].std(), np.median(L)),
                            '; flat part of the curve %.0f %% (shift %.2f)' % (100 * (sl[hot] < 1).mean(), SHIFT) if n == 'anchors' else '')
    q = np.hstack([show(np.clip(c, 0, 1)) for c in (an, flat, mine)]); [cv2.putText(q, t, (8 + 400 * i, 18), 0, .5, (255, 255, 255), 1, cv2.LINE_AA) for i, t in enumerate(('anchor curve', 'smooth curve', 'smooth curve + relief (A)'))]; panels.append(q)
cv2.imwrite(D + 'look/posterise.jpg', np.vstack(panels), [1, 93])

