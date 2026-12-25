"""The animal's outline, from fine structure in units of the noise. How light or dark a place is does not enter.

    python outline.py [SUBJECT ...]     writes prep/SUBJECT-animal.npy (full size, bool), and look/SUBJECT-outline.png to check by eye

1. Fine structure: what a blur of 1.2 px keeps and one of 4 px does not, divided by the noise that light of that level has (the ground's own,
   grown with the root of the light, as shot noise grows). Ground of any brightness reads 1; an edge, a scale, a crumb, a hair reads 20 and more.
2. A cell of 4 px is structure when its root mean square passes CUT. Single cells that touch nothing are dust on the ground and are dropped.
3. The cells are closed over CLOSE cells and every hole that they enclose is filled, but for the holes named in GAPS: true gaps between limbs
   or wings, found by eye on lifted native crops (gaps.py shows every hole of 2,000 px or more).
4. ADD: places of bare skin at the rim that the structure leaves out, given by hand, from the same crops.
"""
import sys

import cv2
import numpy as np

import common as K
from common import HT, W, WD

C = 4
CUT = {'dragonfly': 24, 'crossed': 18, 'sternocera': 18, 'scarab': 20, 'lanternfly': 8}
CLOSE = {'dragonfly': 4, 'crossed': 5, 'sternocera': 6, 'scarab': 3, 'lanternfly': 4}
SMALL = 400                         # cells of a piece that is kept
GAPS = {'dragonfly': [(4450, 3510)], 'scarab': [(1806, 3150)],
        'lanternfly': [(6458, 958), (6310, 4654), (4350, 614), (7266, 1358), (4106, 5666)]}
ADD = {'scarab': [[(4250, 1080), (4350, 1100), (4500, 1135), (4650, 1165), (4800, 1205), (4950, 1255), (5050, 1295), (5120, 1330), (5190, 1370), (5200, 1430),
                   (4250, 1250)],
                  [(3200, 5235), (3400, 5285), (3600, 5308), (3900, 5316), (4100, 5305), (4300, 5278), (4500, 5240), (4700, 5200), (4850, 5158), (4850, 5080),
                   (3200, 5100)]],
       'sternocera': [[(170, 0), (300, 90), (410, 135), (520, 175), (640, 235), (760, 285), (860, 300), (930, 360), (950, 380), (1000, 350), (900, 100), (600, 0)],
                      [(6040, 5490), (6045, 5600), (6060, 5700), (6080, 5800), (6100, 5870), (6110, 5900), (6250, 5880), (6200, 5480)],
                      [(6270, 6280), (6290, 6335), (6390, 6335), (6380, 6290)], [(1120, 6335), (1200, 6300), (1260, 6335)]]}


def structure(s):
    """Per cell of 4 px, the fine structure over the noise."""
    y, k = K.lum(s), K.key_of(s)
    reg = K.up(K.seed(y)[1], 32)
    g = np.zeros(y.shape, np.uint8)
    g[:reg.shape[0], :reg.shape[1]] = reg
    g = cv2.erode(g, np.ones((65, 65), np.uint8)) > 0
    wide = cv2.GaussianBlur(y, (0, 0), 4)
    b = cv2.GaussianBlur(y, (0, 0), 1.2) - wide
    wide = np.maximum(wide, k['pedestal'] * .3)
    sigma, level = 1.4826 * np.median(np.abs(b[g][::7])), np.median(wide[g][::7])
    r = b * b / (sigma * sigma * wide / level)
    return np.sqrt(r.reshape(HT // C, C, WD // C, C).mean((1, 3)))


def pieces(m, conn=8):
    return cv2.connectedComponentsWithStats(m.astype(np.uint8), connectivity=conn)


def animal(s, keep_all=False):
    m = structure(s) >= CUT[s]
    c = CLOSE[s]
    e = cv2.copyMakeBorder(m.astype(np.uint8), c + 2, c + 2, c + 2, c + 2, cv2.BORDER_REPLICATE)
    m = cv2.morphologyEx(e, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * c + 1,) * 2))[c + 2:-c - 2, c + 2:-c - 2] > 0
    _, lab, st, _ = pieces(m)
    big = st[:, 4] >= SMALL
    big[0] = False
    m = big[lab]
    for poly in ADD.get(s, []):
        a = np.zeros(m.shape, np.uint8)
        cv2.fillPoly(a, [np.array(poly, np.int32) // C], 1)
        m |= a > 0
    n, lab, st, _ = pieces(~m, 4)
    rim = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    open_ = np.zeros(n, bool)
    open_[rim] = True
    open_[0] = False
    open_ &= st[:, 4] * C * C >= 5000                  # a wing cell or a patch of skin that the frame cuts open
    for x, y in GAPS.get(s, []):
        assert lab[y // C, x // C] and st[lab[y // C, x // C], 4] < 1000000, (s, x, y)
        open_[lab[y // C, x // C]] = True
    holes = [(int(st[i, 4]) * C * C, i) for i in range(1, n) if not open_[i]]
    full = ~open_[lab]
    if keep_all:
        return full, m, lab, st, sorted(holes, reverse=True), [(int(st[i, 4]) * C * C, st[i, :4] * C) for i in rim if i]
    return full


if __name__ == '__main__':
    for s in sys.argv[1:] or K.SUBJ:
        a, _, _, _, holes, rims = animal(s, True)
        np.save(W / 'prep' / (s + '-animal.npy'), a)
        print(s, 'animal %.2f %% of the frame, %d holes filled, largest %s; ground pieces at the border %s'
              % (100 * a.mean(), len(holes), [h[0] for h in holes[:6]], [r[0] for r in rims]), flush=True)
        q = cv2.imread(str(W / 'look' / (s + '-ov.png')))
        q = cv2.resize(q, None, fx=2, fy=2, interpolation=cv2.INTER_LINEAR)
        cs, _ = cv2.findContours(a.astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
        cv2.drawContours(q, cs, -1, (0, 0, 255), 1)
        cv2.imwrite(str(W / 'look' / (s + '-outline.png')), q)
