"""Every unjoined black piece over 5000 px of a picture, for the eye first and the ruler second.

    python survey.py <subject> ...    writes prep/<s>-m.npy, prep/<s>-pieces.json, pic/<s>-pieces.png (each piece numbered, on the lifted picture)

The picture carries numbers only. thickness goes to the json, to be read after each piece has been called skin or gap (calls.json).
"""
import json
import subprocess
import sys

import cv2
import numpy as np

import arms as A
import common as K

for s in sys.argv[1:]:
    if not (K.S / 'prep' / (s + '-key.json')).exists():
        subprocess.run([sys.executable, 'prep.py', s], check=True)
    if not (K.S / 'prep' / (s + '-key.json')).exists():
        print(s, 'has no key: no verdict')
        continue
    d = json.loads((K.S / 'prep' / (s + '-key.json')).read_text())
    m = K.member(K.key(K.luminance(s), d['pedestal']), d['threshold'])
    np.save(K.S / 'prep' / (s + '-m.npy'), m.astype(np.float16))
    b = m >= 1
    n, lab, area, j = A.parts(s, b)
    t = cv2.distanceTransform(cv2.copyMakeBorder(b.astype(np.uint8), 1, 1, 1, 1, cv2.BORDER_REPLICATE), cv2.DIST_L2, 5)[1:-1, 1:-1]
    r = np.zeros(n)
    o = np.argsort(t.ravel())
    r[lab.ravel()[o]] = t.ravel()[o]
    edge = np.zeros(n, bool)
    for e in (lab[0], lab[-1], lab[:, 0], lab[:, -1]):
        edge[np.unique(e)] = True
    im = cv2.imread(str(K.S / 'pic' / (s + '-lift.png')))
    red = (im[..., 2] == 255) & (im[..., 0] == 0)
    im[red] = 60
    im //= 2
    big = [int(i) for i in np.argsort(-area) if i and area[i] > 5000]
    q = lab[4::8, 4::8]
    out = []
    for k, i in enumerate(big):
        c = q == i
        e = cv2.morphologyEx(c.astype(np.uint8), cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)) > 0
        im[e] = (255, 160, 0) if j[i] else (0, 255, 255)
        p = np.unravel_index(np.argmax(np.where(lab == i, t, 0)), t.shape)
        out.append(dict(n=k, area=int(area[i]), at=[int(p[1]), int(p[0])], thick=round(float(r[i]), 1), joined=bool(j[i]), border=bool(edge[i])))
        if not j[i]:
            cv2.putText(im, str(k), (min(p[1] // 8 + 4, 1150), max(p[0] // 8, 14)), 0, .45, (80, 80, 255), 1, cv2.LINE_AA)
    cv2.imwrite(str(K.S / 'pic' / (s + '-pieces.png')), im)
    small = (area <= 5000) & (np.arange(n) > 0)
    (K.S / 'prep' / (s + '-pieces.json')).write_text(json.dumps(dict(pieces=out, small=int(small.sum()), small_area=int(area[small].sum()),
                                                                     small_thick=float(r[small].max(initial=0)))))
    print(s, 'pieces over 5000 px', len(big), 'of them joined to measured ground', sum(o['joined'] for o in out), 'smaller ones', small.sum(), flush=True)
