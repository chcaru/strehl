"""Six places a subject at native pixels, 200 px square, without the key and with it, both shown twice: as they are, and with all codes times 4.

    python crops.py        crops/SUBJECT-worst.png
"""
import json
import pathlib

import cv2
import numpy as np

import common as K
from measure import T, inside, worst

out = pathlib.Path(__file__).parent / 'crops'
out.mkdir(exist_ok=True)
r = json.loads((T / 'measure-on.json').read_text())
for s in K.SUBJ:
    p = r[s]['worst'][:6]
    if not p:                        # nothing lost: the six places that the key's ramp or the dark comes nearest to
        d = K.spread(K.light(K.lum(s), K.key_of(s)['pedestal'])) / K.key_of(s)['threshold']
        a = cv2.erode(inside(s).astype(np.uint8), np.ones((25, 25), np.uint8)) > 0
        d[~a] = 99
        p = worst(np.maximum(0, 8 - d), 6)
    rows = []
    for x, y, n in p:
        a, b = int(np.clip(x - 68, 0, K.WD - 200)), int(np.clip(y - 68, 0, K.HT - 200))
        u, v = K.crop8(s, 'off', a, b, 200), K.crop8(s, 'on', a, b, 200)
        rows += [('%d,%d no key' % (a, b), u), ('with key', v), ('no key x4', K.lift(u)), ('with key x4', K.lift(v))]
    K.sheet([rows[i:i + 8] for i in range(0, len(rows), 8)], out / (s + '-worst.png'))
    print(s, p)
