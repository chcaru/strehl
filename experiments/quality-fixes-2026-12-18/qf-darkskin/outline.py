"""The subject's outline from the evidence of focus alone. No brightness enters.

from_contrast(c): c is page 2 of a render's result.depth.tif (cells of 16 x 16 master pixels; the through-focus peak's height over its floor, 0
where there is no peak). Noise gives peaks too, about 1 to 2, scattered; the animal gives high ones side by side. So a cell is counted when it
stands at SURE or more, the count is averaged over a disc, and the area where enough of them stand together is closed over the gaps that skin
without texture leaves. Areas under SMALL cells are dropped (dust, hot sites); holes are kept when they are wider than the closing.
The constants were set on the two jewel beetles against the outlines drawn by hand (hand.py); the other subjects were not looked at first.

    python outline.py        the two hand outlines: how the constants were chosen; then every subject's outline as a picture
"""
import cv2
import numpy as np

import common as K

SURE, DISC, SHARE, CLOSE, SMALL = 4.0, 2, .30, 7, 60


def round_(r):
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))


def drop(m, n):
    k, lab, st, _ = K.label(m)
    keep = st[:, 4] >= n
    keep[0] = False
    return keep[lab]


def from_contrast(c, sure=SURE, disc=DISC, share=SHARE, close=CLOSE, small=SMALL):
    k = round_(disc).astype(np.float32)
    d = cv2.filter2D((c >= sure).astype(np.float32), -1, k / k.sum(), borderType=cv2.BORDER_REFLECT)
    m = drop(d >= share, small)
    p = close + 2
    e = cv2.copyMakeBorder(m.astype(np.uint8), p, p, p, p, cv2.BORDER_REPLICATE)
    m = cv2.morphologyEx(e, cv2.MORPH_CLOSE, round_(close))[p:-p, p:-p] > 0
    return ~drop(~m, 20)       # a hole of fewer than 20 cells (72 px across) is filled


def score(m, h):
    return (m & ~h).sum() / h.sum(), (h & ~m).sum() / h.sum()


if __name__ == '__main__':
    hand = {s: np.load(K.S / 'prep' / (s + '-hand.npy')).reshape(396, 2, 594, 2).mean((1, 3)) >= .5 for s in ('stern', 'jav')}
    con = {s: K.depthmap(s)[1] for s in K.SUBJ}
    for kw in ({}, dict(sure=3), dict(sure=6), dict(share=.2), dict(share=.4), dict(disc=1), dict(disc=3), dict(close=4), dict(close=10), dict(close=14)):
        print(kw, ' '.join('%s: outside the hand outline %.4f, missing %.4f;' % (s, *score(from_contrast(con[s], **kw), hand[s])) for s in hand))
    from maskview import view
    for s in K.SUBJ:
        m = from_contrast(con[s])
        print(s, 'outline %.3f of the frame' % m.mean(), 'pieces', K.label(m)[0] - 1, 'holes', K.label(~m)[0] - 1)
        view(s, [(K.up(m, 2), (255, 160, 0))], K.S / 'pic' / (s + '-outline.png'), tint=False)
