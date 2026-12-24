"""Composition 'the torn wing made whole': the neighbouring field of the same wing, with its veins, cells and scratches, laid between
the two veins that bound the hole. python wing.py"""
import cv2
import numpy as np

from common import W, master, save, show
from strips import Sheet, lay, trace

X, Y, WD, HT = 2700, 3100, 2700, 1400                       # working rectangle, picture px
L = np.array([.25, .6, .15], np.float32)
P = np.array(master('dragonfly')[Y:Y + HT, X:X + WD], np.float32)
lum = P @ L
o = lambda pts, ox, oy: np.array(pts, float) + (ox - X, oy - Y)                                    # noqa: E731
A, B = (3800, 3200), (2700, 3300)
# lines as an agent would click them, from the margin inwards; `trace` puts them on the vein
V2 = trace(lum, o([(705, 60), (735, 130), (790, 190), (860, 235), (950, 290), (1060, 345), (1160, 375), (1400, 430)], *A))
V1 = trace(lum, o([(1386, 58), (1398, 80), (1440, 145), (1500, 215), (1570, 272), (1640, 305), (1800, 370), (1905, 415), (2010, 450), (2190, 452)], *B))
V0 = trace(lum, o([(1250, 120), (1285, 205), (1360, 285), (1450, 350), (1550, 415), (1700, 490), (1880, 518), (2000, 525), (2200, 580)], *B))
Vm = trace(lum, o([(900, 255), (950, 365), (1060, 470), (1200, 555), (1400, 625), (1600, 680), (1800, 720), (2200, 775)], *B))
if __name__ == '__main__':
    v = show(P, .12).copy()
    for p, c in ((V2, (255, 80, 80)), (V1, (255, 200, 60)), (V0, (80, 255, 120)), (Vm, (90, 160, 255))):
        cv2.polylines(v, [np.round(p).astype(np.int32)], False, c, 2, cv2.LINE_AA)
    save(W / 'look/wing-lines.jpg', v)
    donor, hole = Sheet(V0, Vm, 40), Sheet(V2, V1, 40)
    D, ok, s, t = lay(P, donor, hole, WD, HT)
    save(W / 'look/wing-donor.jpg', np.vstack([show(P, .12), show(D, .12)]))
    np.savez(W / 'wing.npz', D=D, ok=ok, s=s, t=t)
