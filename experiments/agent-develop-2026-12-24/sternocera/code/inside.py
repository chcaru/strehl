"""In the places where the OLD master had each fault on the shield: how far the place stands out in each version, old and new.
python inside.py : patches: L* of the place minus L* of the shell round it; crescents: min(red, blue) - green, of 255"""
import cv2, numpy as np
from count_faults import find
from measure_lib import L
from see import load
from hand import SHIELD
P, R, _ = find('ring'); y0, y1, x0, x1 = 1700, 4100, 1200, 5400
s = np.zeros((9504, 6336), np.uint8); cv2.fillPoly(s, [np.array(SHIELD, np.int32) * 4], 1); c = np.s_[y0:y1, x0:x1]; P, R, s = (P * s)[c] > 0, (R * s)[c] > 0, s[c] > 0
k = np.ones((41, 41), np.uint8); rp = (cv2.dilate(P.astype(np.uint8), k) > 0) & (cv2.dilate(P.astype(np.uint8), np.ones((9, 9), np.uint8)) == 0) & s
for n, o, w in (('A', 'a1.tiff', 'a-tone-only'), ('B', 'b1.tiff', 'b-showpiece'), ('C', 'c1.tiff', 'c-full-light')):
    for t, f in (('old', o), ('new', 'out/both/%s.tiff' % w)):
        a = np.asarray(load(f)[c]); l = L(a); v = a.astype(np.float32) / 257; r = np.minimum(v[..., 0], v[..., 2]) - v[..., 1]
        print(n, t, 'patch %.1f, round it %.1f, stands out %.1f L* | red excess %.1f' % (np.median(l[P]), np.median(l[rp]), np.median(l[P]) - np.median(l[rp]), r[R].mean()))
