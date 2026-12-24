"""Where each wing is: two outlines drawn by eye on the unmixed layers, pulled onto the rib they follow. Upright rectangle, half-size px."""
import cv2
import numpy as np
from scipy import ndimage as nd

import look
import weave as W
import wings

# x, y on a 0.55 preview of the upright overlap (385 x 1459)
EDGE_B = [(128, 0), (103, 180), (90, 300), (84, 400), (79, 520), (78, 650), (80, 720), (92, 800), (108, 900), (122, 985), (137, 1040), (170, 1150), (200, 1245), (238, 1368)]
FOOT_B = [(238, 1375), (257, 1366), (301, 1350), (356, 1336), (376, 1313)]
EDGE_A = [(222, 0), (224, 150), (226, 300), (226, 420), (229, 520), (238, 700), (248, 860), (256, 1000), (262, 1150), (264, 1300), (264, 1459)]


def line(pts, h):
    p = np.array(pts, float) / .55
    return np.interp(np.arange(h), p[:, 1], p[:, 0])


def snap(img, x0, reach=14, smooth=40):
    """The rib: the path of the brightest ridge near the drawn line, found from top to bottom."""
    h = len(x0)
    g = cv2.GaussianBlur(img, (0, 0), 1.5) - cv2.GaussianBlur(img, (0, 0), 6)
    g = g / (cv2.GaussianBlur(np.abs(g), (0, 0), 20) + 1e-9)
    xs = np.arange(-reach, reach + 1)
    S = np.stack([nd.map_coordinates(g[i], [x0[i] + xs], order=1, mode='nearest') for i in range(h)]) - .02 * np.abs(xs)
    c, back = S[0].copy(), np.zeros((h, len(xs)), int)
    for i in range(1, h):
        o = np.stack([np.roll(c, k) - .6 * abs(k) for k in (-1, 0, 1)])
        o[0, -1], o[2, 0] = -1e9, -1e9
        b = o.argmax(0)
        back[i] = np.arange(len(xs)) - (b - 1)
        c = o.max(0) + np.clip(S[i], -2, 4)
    j = int(c.argmax())
    p = np.zeros(h)
    for i in range(h - 1, -1, -1):
        p[i] = x0[i] + xs[j]
        j = int(np.clip(back[i, j], 0, len(xs) - 1))
    return nd.gaussian_filter1d(p, 6)


def masks():
    """a, b: 1 inside the left (far) and the right (near) wing, on the upright overlap."""
    A, B = [look.up(np.load(W.ROOT / 'render' / ('dragonfly-%s0.npy' % k)))[..., 1] for k in 'AB']
    h, w = A.shape
    ea = snap(A, line(EDGE_A, h), reach=7)
    hb = int(1368 / .55)
    eb = np.r_[snap(B[:hb], line(EDGE_B, hb)), np.full(h - hb, 1e9)]
    xx = np.arange(w)[None]
    foot = np.array(FOOT_B, float) / .55
    fy = np.interp(np.arange(w), foot[:, 0], foot[:, 1], left=h, right=foot[-1, 1])[None]
    yy = np.arange(h)[:, None]
    soft = lambda d, t=2.5: np.clip(d / t + .5, 0, 1).astype(np.float32)      # noqa: E731
    a = soft(ea[:, None] + 7 - xx)
    b = soft(xx - eb[:, None] + 7)
    b[:, :] *= np.where(xx < foot[-1, 0], soft(fy + 4 - yy), 1)
    return a, b


if __name__ == '__main__':
    a, b = masks()
    np.savez_compressed(W.ROOT / 'render' / 'dragonfly-masks.npz', a=a, b=b)
    M = np.load(W.ROOT / 'weevil' / 'matrix.npy')
    x, y, w, h = wings.RECT
    E = look.show(look.up(np.array(look.master('dragonfly')[y:y + h, x:x + w])), None, 2., .0015)
    for m, c in ((a, (255, 120, 0)), (b, (0, 200, 255))):
        E[(np.abs(m - .5) < .3)] = c
    look.save('C:/strehl-scratch/impl/tb3-stack-space/masks.jpg', look.row([E[:1000], E[900:1900], E[1652:2652]]))
