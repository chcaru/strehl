"""How wrong the outline can be: the count again with other outlines. tables/outline-error.txt

depth   the merge's own depth record (page 2 of result.depth.tif: the height of the focus peak, cells of 16 px), made an outline by lane
        qf-darkskin's rule and numbers (../qf-darkskin/outline.py). It reads the captured planes and not the finished light. The
        lanternfly's master has none beside it. It closes over forks between limbs, so its count holds more true ground.
hand    the Sternocera drawn by hand by that lane (../qf-darkskin/hand.py), from another stack of the same framing.
"""
import ast
import pathlib

import cv2
import numpy as np
import tifffile

import common as K
from develop import MASTER
from measure import T, inside, squares

D = pathlib.Path(__file__).parent.parent / 'qf-darkskin'
E = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2)


def drop(m, n):
    _, lab, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), connectivity=8)
    keep = st[:, 4] >= n
    keep[0] = False
    return keep[lab]


def from_depth(s):
    c = tifffile.TiffFile(MASTER[s].parent / 'result.depth.tif').pages[1].asarray()
    k = E(2).astype(np.float32)
    m = drop(cv2.filter2D((c >= 4).astype(np.float32), -1, k / k.sum(), borderType=cv2.BORDER_REFLECT) >= .3, 60)
    e = cv2.copyMakeBorder(m.astype(np.uint8), 9, 9, 9, 9, cv2.BORDER_REPLICATE)
    m = cv2.morphologyEx(e, cv2.MORPH_CLOSE, E(7))[9:-9, 9:-9] > 0
    return K.up(~drop(~m, 20), 16)


def by_hand():
    t = (D / 'hand.py').read_text('utf-8')
    p = ast.literal_eval(t[t.index('P = ') + 4:t.index('for s, polys')])['stern']
    m = np.zeros((K.HT, K.WD), np.uint8)
    for q in p:
        cv2.fillPoly(m, [np.array(q, np.int32) * 8], 1)
    return m > 0


out = []
for s in K.SUBJ:
    off, on = K.top(s, 'off'), K.top(s, 'on')
    lit = K.code(off) >= K.LIT
    lost = lit & (on == 0)
    line = lambda n, a: '  %-22s lost %.4f %% of the lit animal, worst square %d' % (n, 100 * (lost & a).sum() / (lit & a).sum(), squares(lost & a).max())
    out.append(s)
    for d in (0, 3, 6, 12):
        out.append(line('drawn in by %d px' % (4 * d), inside(s, d)))
    drawn = inside(s, 0)
    for n, f in (('depth', from_depth), ('hand', lambda _: by_hand())):
        if (n == 'depth' and s == 'lanternfly') or (n == 'hand' and s != 'sternocera'):
            continue
        a = f(s)
        i = cv2.erode(a.astype(np.uint8), E(16), borderValue=1) > 0
        out += [line(n + ', in by 16 px', i), '  %-22s %.2f %% of this outline is outside mine ; %.2f %% of mine is outside it'
                % ('', 100 * (a & ~drawn).sum() / a.sum(), 100 * (drawn & ~a).sum() / drawn.sum())]
    print('\n'.join(out[-8:]), flush=True)
(T / 'outline-error.txt').write_text('\n'.join(out) + '\n', 'utf-8', newline='\n')
