"""Tiles of a lifted overview with a ruler in cells (8 px), for drawing an outline by hand.   python tiles.py <s> [scale of light]"""
import json
import sys

import cv2
import numpy as np

import common as K

s, gain = sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 4
d = json.loads((K.S / 'prep' / (s + '-key.json')).read_text())
c = K.cells(np.asarray(K.luminance(s)))
v = (np.clip(c / (d['threshold'] * gain), 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)
for j, y in enumerate((0, 392)):
    for i, x in enumerate((0, 394, 788)):
        t = cv2.cvtColor(cv2.resize(v[y:y + 400, x:x + 400], None, fx=2.5, fy=2.5, interpolation=cv2.INTER_LINEAR), cv2.COLOR_GRAY2BGR)
        for g in range(0, 1200, 50):
            if x <= g < x + 400:
                a = int((g - x) * 2.5)
                cv2.line(t, (a, 0), (a, 999), (0, 160, 255) if g % 100 == 0 else (120, 90, 0), 1)
                cv2.putText(t, str(g), (a + 2, 12), 0, .42, (0, 255, 255), 1)
            if y <= g < y + 400:
                a = int((g - y) * 2.5)
                cv2.line(t, (0, a), (999, a), (0, 160, 255) if g % 100 == 0 else (120, 90, 0), 1)
                cv2.putText(t, str(g), (2, a + 12), 0, .42, (0, 255, 255), 1)
        cv2.imwrite(str(K.S / 'pic' / ('tile-%s-%d%d.png' % (s, j, i))), t)
