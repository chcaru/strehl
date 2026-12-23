"""Keyed pieces that do not join the measured ground: is there focus evidence in them? Skin or a gap between legs?

    python pieces.py       the 8 largest per subject: size, place, share of the depth map's cells with a peak of 4 or more, share with none
"""
import numpy as np

import common as K
import outline as O

for s in K.SUBJ:
    b = np.load(K.S / 'prep' / (s + '-m.npy')) >= 1
    n, lab, st, cen = K.label(b, 4)
    reg = K.up(np.load(K.S / 'prep' / (s + '-inner.npy')), 32)
    joined = np.unique(lab[:reg.shape[0], :reg.shape[1]][reg])
    c = K.depthmap(s)[1]
    o = O.from_contrast(c)
    if s in ('stern', 'jav'):
        h = np.load(K.S / 'prep' / (s + '-hand.npy')).reshape(396, 2, 594, 2).mean((1, 3)) >= .5
    else:
        h = None
    lc = lab[8::16, 8::16]
    todo = [i for i in np.argsort(-st[:, 4]) if i and i not in joined][:8]
    for i in todo:
        q = lc == i
        if not q.any():
            continue
        print('%-5s %7d px at %4d %4d  peak>=4 %.2f  none %.2f  in outline %.2f' % (s, st[i, 4], *cen[i], (c[q] >= 4).mean(), (c[q] == 0).mean(), o[q].mean()),
              '' if h is None else ' in hand outline %.2f' % h[q].mean())
    g = np.isin(lc, joined) & (lc > 0)
    print('%-5s joined ground: peak>=4 %.3f none %.2f' % (s, (c[g] >= 4).mean(), (c[g] == 0).mean()))
