"""Does any choice of its numbers let the rule "flat" pass? One number changed at a time, by the key's share alone, with no develop. tables/numbers-of-flat.txt

given back   px that the program has at 0 today, over 15 px outside the outline, where the rule takes the key off: must be none
lost, worst  the animal's line as in measure.py: under 0.05 % and at most 40
"""
import cv2
import numpy as np

import common as K
import cure
import outline as O
from measure import T, inside, squares

ARMS = [{}, dict(px=6000), dict(px=9000), dict(px=17000), dict(px=21000), dict(px=30000), dict(close=3), dict(close=8), dict(go=4), dict(go=20), dict(cut=.7), dict(cut=1.4)]
text = []
for s in K.SUBJ:
    st = O.structure(s)
    _, base = cure.flat_ground(s, st)
    m, zero = cure.share(s), K.top(s, 'on') == 0
    lit = (K.code(K.top(s, 'off')) >= K.LIT) & inside(s)
    far = cv2.distanceTransform((~inside(s, 0)).astype(np.uint8), cv2.DIST_L2, 5) > 15
    dark = cure.any_cell(m >= 1)
    for a in ARMS:
        cure.FLAT_PX, cure.CLOSE, go = a.get('px', 13000), a.get('close', 5), a.get('go', 10)
        r = cure.flat_ground(s, st, base * a.get('cut', 1))[0]
        for _ in range(go):
            r |= (cv2.dilate(r.astype(np.uint8), cure.E(1)) > 0) & dark
        stays = zero & (cure.soft(r) >= 1)
        l = lit & stays
        text.append('%-11s %-15s given back %7d ; lost %.4f %%, worst %4d' % (s, ' '.join('%s %s' % i for i in a.items()) or 'as tried',
                    (zero & ~stays & far).sum(), 100 * l.sum() / lit.sum(), squares(l).max()))
        print(text[-1], flush=True)
(T / 'numbers-of-flat.txt').write_text('\n'.join(text) + '\n', 'utf-8', newline='\n')
