"""Per subject: the luminance, the seeded key by the port, the share it takes, and an overview lifted far up for the eye.

    python prep.py [subject ...]          prints; writes prep/<s>-key.json, prep/<s>-reg.npy, pic/<s>-lift.png
"""
import json
import sys

import cv2
import numpy as np

import common as K

for s in sys.argv[1:] or K.SUBJ:
    y = K.luminance(s)
    r = K.seed(y)
    if r is None:
        print(s, 'no region: not seeded')
        continue
    d, reg, inner = r
    k = K.key(y, d['pedestal'])
    m = K.member(k, d['threshold'])
    d.update(black=float((m >= 1).mean()), touched=float((m > 0).mean()))
    print(s, json.dumps(d))
    (K.S / 'prep' / (s + '-key.json')).write_text(json.dumps(d))
    np.save(K.S / 'prep' / (s + '-reg.npy'), reg)
    np.save(K.S / 'prep' / (s + '-inner.npy'), inner)
    c = K.cells(np.maximum(np.asarray(y) - d['pedestal'], 0))
    v = np.clip(c / (d['threshold'] * 8), 0, 1) ** (1 / 2.2)
    im = np.dstack([v * 255] * 3).astype(np.uint8)
    e = cv2.morphologyEx((K.cells(m) >= .999).astype(np.uint8), cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)) > 0
    im[e] = (0, 0, 255)
    cv2.imwrite(str(K.S / 'pic' / (s + '-lift.png')), im)
