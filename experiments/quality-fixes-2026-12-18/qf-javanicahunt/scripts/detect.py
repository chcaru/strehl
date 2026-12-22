"""Machine help for what the eye missed in the commissioning: lone points, dark rings round points, pixel-scale patterns, dots on the ground.

ring   a local peak of light, over 4 times the median of its surround (8 to 14 px) and 2 nits; core radius = where the mean profile falls to
       half; the darkest mean light among the circles 1 px wide out to 7 px beyond that, over the surround's median. Under 0.5: a dark ring.
lone   a peak whose eight neighbours reach under 0.25 of it (a real point is wider: at f/8 the neighbours hold more), over 1 nit.
nyq    energy at the four corners of the spectrum (checkerboard, columns, rows) over the energy at 0.35 to 0.45 cycles, per 400 px tile.
Self test (python detect.py): plants of each kind and their failing twins.
"""
import cv2
import numpy as np

LUM = np.array([0.2627, 0.6780, 0.0593], np.float32)
yy, xx = np.mgrid[-14:15, -14:15]
RR = np.hypot(yy, xx)
BIN = np.minimum(np.round(RR).astype(int), 15)
CNT = np.bincount(BIN.ravel(), minlength=16)
SUR = (RR >= 8) & (RR <= 14)


def peaks(y):
    """[(x, y, light, surround, half width, dark ring over surround, radius of the ring)]"""
    d = cv2.dilate(y, np.ones((5, 5), np.uint8))
    m = cv2.medianBlur(np.log2(np.maximum(y, 1e-3)).astype(np.float32), 5)
    m = 2 ** cv2.blur(m, (21, 21))
    out = []
    for j, i in np.argwhere((y == d) & (y > 2) & (y > 4 * m)):
        if 14 <= j < y.shape[0] - 14 and 14 <= i < y.shape[1] - 14:
            b = y[j - 14:j + 15, i - 14:i + 15]
            s = float(np.median(b[SUR]))
            if y[j, i] < 4 * s:
                continue
            p = np.bincount(BIN.ravel(), b.ravel(), minlength=16) / CNT
            h = int(np.argmax(p < .5 * p[0])) or 15
            k = min(h + 8, 13)
            if h > 6:
                continue
            q = p[h:k]
            r = int(np.argmin(q)) + h
            out.append((int(i), int(j), float(y[j, i]), s, h, float(q.min() / max(s, 1e-4)), r))
    return out


def lone(y):
    n = cv2.dilate(y, np.array([[1, 1, 1], [1, 0, 1], [1, 1, 1]], np.uint8))
    return [(int(i), int(j), float(y[j, i]), float(n[j, i])) for j, i in np.argwhere((y > 1) & (n < .25 * y))]


def nyq(y):
    v = np.log2(np.maximum(y, 1e-2))[:400, :400]
    v = v - cv2.GaussianBlur(v, (0, 0), 4)
    w = np.hanning(v.shape[0])[:, None] * np.hanning(v.shape[1])[None]
    f = np.abs(np.fft.fft2(v * w)) ** 2
    u, t = np.meshgrid(np.abs(np.fft.fftfreq(v.shape[1])), np.abs(np.fft.fftfreq(v.shape[0])))
    r = np.hypot(u, t)
    base = f[(r > .35) & (r < .45)].mean() + 1e-12
    return [float(f[k].mean() / base) for k in ((u > .48) & (t > .48), (u > .48) & (t < .02), (t > .48) & (u < .02))]


if __name__ == '__main__':
    g = np.random.default_rng(0)
    a = (1 + .1 * g.standard_normal((400, 400))).astype(np.float32)
    a = cv2.GaussianBlur(a, (0, 0), 1)
    Y, X = np.mgrid[0:400, 0:400]
    r1, r2 = np.hypot(X - 100, Y - 100), np.hypot(X - 200, Y - 100)
    a = a + 60 * np.exp(-r1 ** 2 / 4) + 60 * np.exp(-r2 ** 2 / 4)
    a[(r1 > 4) & (r1 < 6)] *= .1
    a[300, 300] = 20
    print('peaks (first with a ring, second without):', [tuple(round(v, 2) for v in p) for p in peaks(a.astype(np.float32))])
    print('lone (one planted at 300, 300):', lone(a.astype(np.float32)))
    print('nyq plain', nyq(a), 'with a 5 % checkerboard', nyq(a * (1 + .05 * (-1.) ** (X + Y))), 'columns', nyq(a * (1 + .05 * (-1.) ** X)))
