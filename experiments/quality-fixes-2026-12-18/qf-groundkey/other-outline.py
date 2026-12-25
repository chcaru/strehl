"""The outline and the rule "flat" read the same sign, so its ground line is judged again with outlines that do not: the depth record, and the
Sternocera's outline drawn by hand (both from outline-error.py, which this runs). tables/other-outline.txt"""
import importlib

import cv2
import numpy as np

import common as K
from measure import T, inside, squares

O = importlib.import_module('outline-error')
out = []
for s in K.SUBJ[:4]:
    on, f, off = K.top(s, 'on'), K.top(s, 'flat'), K.top(s, 'off')
    back = (on == 0) & (f > 0)
    for n, g in (('depth', O.from_depth), ('hand', lambda _: O.by_hand())):
        if n == 'hand' and s != 'sternocera':
            continue
        a = g(s)
        far = cv2.distanceTransform((~a).astype(np.uint8), cv2.DIST_L2, 5) > 15
        i = cv2.erode(a.astype(np.uint8), O.E(16), borderValue=1) > 0
        lit = (K.code(off) >= K.LIT) & i
        l = lit & (f == 0)
        out.append('%-11s %-5s given back outside it, over 15 px clear: %d px, the brightest at %d of 255 ; lost inside %.4f %%, worst square %d'
                   % (s, n, (back & far).sum(), K.code(f)[back & far].max(initial=0), 100 * l.sum() / lit.sum(), squares(l).max()))
        print(out[-1], flush=True)
(T / 'other-outline.txt').write_text('\n'.join(out) + '\n', 'utf-8', newline='\n')
