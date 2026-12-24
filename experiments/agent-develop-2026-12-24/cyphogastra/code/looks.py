"""Turns a block of numbers of hand.py into the program grade.py runs. python grade.py lacquer ... reads lacquer.py, one line."""
import cv2, numpy as np
from grade import curve, ss, g
from hand import AXIS, EYES, MILD


def look(H):
    H = dict(H, T=curve(H['T']), AXIS=AXIS)
    def fields(F):
        m = F['m']; h, w = m.shape; X, Y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32)); G = np.zeros((h, w), np.float32)
        for x, y, a, b, s in H['dodge']: G += s * np.exp(-(((X - x) / a) ** 2 + ((Y - y) / b) ** 2) ** 1.5)
        body = np.load(__import__('where').D + 'body4.npy').astype(np.uint8); limb = g((1 - cv2.dilate(body, np.ones((13, 13), np.uint8))).astype(np.float32), 3)
        far = cv2.distanceTransform((m > .5).astype(np.uint8), cv2.DIST_L2, 5)
        F['gain'] = (G + H['rim'][0] * np.exp(-(far / H['rim'][1]) ** 2) * (1 - limb) + H['leg'] * limb).astype(np.float32); e = np.zeros((h, w), np.float32)
        for x, y, a, b in EYES: cv2.ellipse(e, (x, y), (a, b), 0, 0, 360, 1., -1)
        F['mild'] = np.maximum(g(e, 3), limb)
        if 'match' in H:                                                       # each half is laid towards the mean of the two: a map computed from this stack's own light
            k, r, top = H['match']; (xa, ya), (xb, yb) = H['AXIS']; c = (xa + (Y * 4 - ya) * (xb - xa) / (yb - ya)) / 4
            sh = H['T'](F['B']).astype(np.float32); w = cv2.erode(body, np.ones((9, 9), np.uint8)).astype(np.float32)
            wide = g(np.maximum(sh, 1.5) * w, r) / np.maximum(g(w, r), 1e-3)
            other = cv2.remap(wide, 2 * c - X, Y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            d = k * .5 * (other - wide); d = top * np.tanh(d / top) * g(cv2.dilate(body, np.ones((13, 13), np.uint8)).astype(np.float32), 4)
            if 'own' in H: a, b, low = H['own']; d = np.where(d > 0, d * (low + (1 - low) * ss(H['T'](F['B']), a, b)), d)   # finished C: skin that is dark by itself is lifted less than the band beside it
            d = d.astype(np.float32); F['matched'] = d
            F['gain'] = F['gain'] + d.astype(np.float32); print('matched, stops: 1 to 99 %', np.percentile(d[body > 0], [1, 25, 50, 75, 99]).round(2))
    p = dict(H['num'], source=H['source'], fields=fields, T=H['T'], tone=curve(H['tone']))
    p['own'] = lambda o, sat, v, n, l, up, F: (o, sat - np.maximum(sat - MILD, 0) * up(F['mild']) * ss(v[..., 0] / np.maximum(v[..., 2], 1), 1.5, 3))
    return p
