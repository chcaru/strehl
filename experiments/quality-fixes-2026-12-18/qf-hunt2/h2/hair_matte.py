"""h2: which step of the green scarab's matte drops the hairs? Its own arithmetic (matte.py), on a crop of 600 px round each hair.

    python hair_matte.py      s1 on the hair and on the ground, the two limits there (LO; the glow of the brightest within 45 px)
"""
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from hunt import K, OUT, mat                  # noqa: E402
import cv2                                    # noqa: E402
import numpy as np                            # noqa: E402
mat.guard()
D = 'G:/strehl-work/agent-develop-scarab/'
LO, GLOW, THIN = .00075, .030, 1.6
u, al = np.load(D + 'up.npy', mmap_mode='r'), np.load(D + 'alpha.npy', mmap_mode='r')
print('up', u.shape, 'alpha', al.shape)
for x, y in ((3694, 6550), (3602, 6634), (4790, 6806), (2402, 8178), (3870, 6390)):
    x0, y0, n = x - 300, y - 300, 600
    m = np.array(u[y0:y0 + n, x0:x0 + n]).astype('f4')
    s = np.minimum(np.clip(np.maximum(np.maximum(m[..., 0], (m[..., 1] - .0011) * .8), (m[..., 2] - .0024) * .6), -.001, None), .3)
    r = np.clip(np.maximum(m[..., 0], .3 * m[..., 1]), 0, 1)
    top = cv2.resize(cv2.GaussianBlur(r, (0, 0), 2.), (n // 8, n // 8), interpolation=cv2.INTER_AREA)
    f = cv2.GaussianBlur(np.clip(m[..., 0], -.0005, .006), (0, 0), 2.)
    g = cv2.GaussianBlur(np.clip(m, -.001, .05), (0, 0), 1.5)
    grey = cv2.morphologyEx(((g.min(-1) > .28 * g.max(-1)) & (g.min(-1) > .0004)).astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
    d = cv2.resize(f, (n // 4, n // 4), interpolation=cv2.INTER_AREA)
    d = cv2.GaussianBlur(cv2.erode(d, np.ones((11, 11), np.uint8)), (0, 0), 4)
    f -= cv2.resize(d, (n, n), interpolation=cv2.INTER_LINEAR)
    s = np.maximum(s, np.clip(f, 0, .003) * THIN * grey)
    s1 = cv2.GaussianBlur(s, (0, 0), 1.3)
    lim = cv2.GaussianBlur(cv2.dilate(top, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11))), (0, 0), 5.) * GLOW
    lim = np.clip(cv2.resize(lim, (n, n), interpolation=cv2.INTER_LINEAR), LO, .012)
    a = np.array(al[y0:y0 + n, x0:x0 + n]) / 255.
    c = slice(300 - 45, 300 + 45)
    light = cv2.GaussianBlur(m.max(-1), (0, 0), 1.3)
    fine = light - cv2.GaussianBlur(light, (0, 0), 8)
    hair = np.zeros((n, n), bool)
    hair[c, c] = (fine > .0006)[c, c]
    hair &= a < .1
    bare = np.zeros((n, n), bool)
    bare[c, c] = True
    bare &= (a < .02) & (cv2.dilate((fine > .0003).astype(np.uint8), np.ones((9, 9), np.uint8)) == 0)
    q = lambda v, t: np.round(np.percentile(v[t], [10, 50, 90]) * 14848, 1).tolist() if t.any() else None
    print((x, y), 'hair px dropped', int(hair.sum()), 's1 on it, DN', q(s1, hair), 'on bare ground', q(s1, bare), 'LO %.1f' % (LO * 14848), 'glow limit on it', q(lim, hair),
          'over LO %.2f' % (s1 > LO)[hair].mean(), 'over both %.2f' % (s1 > lim)[hair].mean(), 'bare over LO %.2f' % (s1 > LO)[bare].mean(), flush=True)
    cells = [mat.show(m[180:420, 180:420], 3), np.repeat((np.clip(s1 / LO / 4, 0, 1) * 255).astype(np.uint8)[180:420, 180:420, None], 3, 2), np.repeat((np.clip(s1 / lim / 2, 0, 1) * 255).astype(np.uint8)[180:420, 180:420, None], 3, 2), np.repeat((hair * 255).astype(np.uint8)[180:420, 180:420, None], 3, 2), np.repeat((a * 255).astype(np.uint8)[180:420, 180:420, None], 3, 2)]
    cv2.imwrite(str(OUT / 'look' / ('hm-%d.png' % x)), mat.row([v[..., ::-1] for v in cells], ['master %d,%d' % (x, y), 's1 over 4 LO', 's1 over 2 glow limits', 'hair px counted', 'the matte'], 2))
