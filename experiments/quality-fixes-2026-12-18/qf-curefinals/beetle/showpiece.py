"""Showpiece: the shell as lacquer. Dust quieted, punctures stay stars, the hues of the rims come up, the cut end sinks into the black.
Every number set by hand stands in hand.py; what is left here are the thresholds that find the merge's faults and the orange limbs."""
import cv2, numpy as np
from grade import curve, g, ss, disc

from hand import SHIELD, SHOWPIECE as H
TB = curve(H["T"])


def limbs(F):
    q = F['q']; h, w = F['m'].shape
    X, Y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    leg = ((q[..., 0] > 1.25 * np.maximum(q[..., 1], q[..., 2])) & (q[..., 0] > 14)).astype(np.float32)
    leg = g(cv2.morphologyEx(cv2.morphologyEx(leg, cv2.MORPH_OPEN, disc(9)), cv2.MORPH_CLOSE, disc(12)), 2)      # they are orange
    F['leg'] = leg * ((X < 330) | (X > 1290) | (Y < 420) | (Y < 560) & (abs(X - 800) > 200))
    import os; from where import D                                               # the threshold on colour may flip a whole piece on another merge, and the light with it by 1.6 stops: the chosen picture's map holds
    if os.environ['CURE'] == 'base': np.save(D + 'leg.npy', F['leg'])
    else:
        old = np.load(D.replace('-new', '-base') + 'leg.npy'); J = np.s_[305:365, 1015:1075]; old[J] = np.minimum(old[J], F['leg'][J]); F['leg'] = old      # but at one joint of a feeler, where the chosen map itself laid a dark patch
    s = np.zeros((h, w), np.uint8); cv2.fillPoly(s, [np.array(SHIELD, np.int32)], 1); F['shield'] = g(s.astype(np.float32), 8)
    return X, Y


def fields(F, H):
    F['cure'] = H['cure']
    X, Y = limbs(F); G = np.zeros(X.shape, np.float32)
    for x, y, a, b, s in H['dodge']: G += s * np.exp(-(((X - x) / a) ** 2 + ((Y - y) / b) ** 2) ** 1.5)
    F['gain'] = G * (1 - F['leg']) + H['leg'] * F['leg'] - H['sink'][2] * ss(Y, H['sink'][0], H['sink'][1]) ** 1.4
    F['quiet'] = (1 - H['quiet'] * ss(Y, H['sink'][0], H['sink'][1])).astype(np.float32)


def limb_colour(o, sat, v, n, l, up, F): return o, sat * (1 - .25 * up(F['leg']))


def soft_faults(o, sat, v, n, l, up, F):
    """The merge's faults on the shield by half: at full strength the cure left black holes that were worse than the fault."""
    o2, sat2 = faults(o, sat, v, n, l, up, F)
    k = F['cure']; return o + k * (o2 - o), limb_colour(o, sat, v, n, l, up, F)[1] * (1 - 1.2 * k) + 1.2 * k * sat2


def faults(o, sat, v, n, l, up, F, T=None):
    """The merge's flat green patches and red crescents on the shield, laid down to the level round them. Toned by a map; no shape is drawn."""
    leg = up(F['leg']); sat = sat * (1 - .25 * leg)
    sh = up(F['shield'])
    if sh.max() > 0:
        rough = g(np.abs(l - g(l, 2.5)), 5)                                       # the patches have no texture, the shell is dusty
        flat = 1 - ss(rough, .07, .16)
        r = np.stack([g(v[..., i], 2) for i in range(3)], -1)
        green = ss(r[..., 1] / np.maximum(r[..., 0], 1.5), 1.6, 2.4) * ss(r[..., 1], 7, 14)
        patch = g(cv2.dilate((flat * green > .45).astype(np.float32), disc(5)), 4) * sh * (1 - ss(n, 120, 300))
        red = ss(np.minimum(r[..., 0], r[..., 2]) / np.maximum(r[..., 1], 1.5), 1.05, 1.4) * sh
        o = o - patch * np.maximum(o - ((T or TB)(up(F['B'])) - .8), 0) - .8 * red; sat = sat * (1 - .7 * red)
        F.setdefault('notes', []).append((float((patch > .3).sum()), float((red > .3).sum())))
    return o, sat


p = dict(H['num'], source='clean.npy', fields=lambda F: fields(F, H), own=soft_faults, T=TB, tone=curve(H['tone']))
