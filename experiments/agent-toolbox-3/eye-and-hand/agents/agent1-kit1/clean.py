"""Dust: finds grey and tan crumbs over the whole picture, spares hairs, eyes and the fringe, fills from what lies round them."""
import numpy as np, cv2, hand
from ops import *

ELYTRA = [(3200, 3280), (3330, 2620), (3560, 2250), (4100, 1960), (4800, 1790), (5500, 1730), (6300, 1800), (6870, 1880),
          (7050, 2250), (7090, 2900), (6800, 3080), (6780, 3230), (6850, 3400), (7060, 3520), (7090, 4000), (6990, 4480),
          (6400, 4700), (5600, 4780), (4800, 4730), (4100, 4530), (3640, 4250), (3380, 3800)]


def hue_of(a):
    b = hand.oklab(np.maximum(a, 0) / np.maximum(a.max(-1, keepdims=True), 1e-6) * .5)
    return np.degrees(np.arctan2(b[..., 2], b[..., 1])) % 360


def clean(p, fine=.5, clump=.68):
    W = Win(0, 0, 9504, 6336, 2)
    a = np.maximum(p.rgb.at(W), EPS)
    body = p.body.at(W)[..., 0]
    ely = p.shape(ELYTRA, 10).at(W)[..., 0]

    def med(x, r):
        q = np.clip((np.log2(x) + 16) * 14, 0, 255).astype(np.uint8)
        return 2. ** (np.dstack([cv2.medianBlur(q[..., i], 2 * r + 1) for i in range(3)]).astype(np.float32) / 14 - 16)
    B = med(a, 17)
    s = cv2.GaussianBlur(a, (0, 0), 1.)
    m = s.max(-1)
    sat = (m - s.min(-1)) / m
    over = np.log2(np.maximum(s @ LUM, EPS)) - np.log2(np.maximum(B @ LUM, EPS))
    grey = 1 - step(sat, .45, .7)
    h = hue_of(s)
    tan = (1 - step(sat, .72, .86)) * step(h, 48, 58) * (1 - step(h, 92, 102)) * (1 - ely)
    legs = np.ones_like(sat)
    legs[:, 6700 // 2:7300 // 2] = 0                                    # the fringe between thorax and elytra keeps its hair
    legs[1700 // 2:2250 // 2, 6700 // 2:] = 1
    legs[4500 // 2:, 6700 // 2:] = 1
    # the eyes and the tuft of hair before them
    eyes = (p.shape([(7760, 2560), (7850, 2525), (7960, 2525), (8060, 2590), (8080, 2690), (8020, 2715), (7940, 2680), (7830, 2610)], 4)
            | p.shape([(8020, 2590), (8010, 2470), (8110, 2440), (8130, 2560), (8060, 2620)], 4) | p.ellipse(8000, 3800, 150, 110, soft=.15))
    legs = np.minimum(legs, 1 - eyes.at(W)[..., 0])
    fringe = p.shape([(7040, 2150), (7230, 2150), (7215, 4450), (7060, 4450), (7090, 3300)], 8).at(W)[..., 0]
    d = step(over, .45, 1.) * np.maximum(grey, tan) * (body > .3) * np.minimum(legs + (1 - fringe) * (p.shape([(6700, 2200), (7300, 2200), (7300, 4500), (6700, 4500)], 4).at(W)[..., 0]), 1)
    d *= 1 - ely                                                          # the pits have their own treatment
    # what lies under the crumbs, without the crumbs' own veil
    B = med(np.where((d * (d > .25))[..., None] > 0, np.minimum(B, a), a), 17)
    # hairs stay: thin pieces standing out from the thick body
    core = cv2.morphologyEx((body > .5).astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (37, 37)))
    n, lab, st, ce = cv2.connectedComponentsWithStats((d > .4).astype(np.uint8))
    keep = np.zeros(n, np.float32)
    dist_in = cv2.distanceTransform(core, cv2.DIST_L2, 3)
    for i in range(1, n):
        x, y, w, hh, A = st[i]
        cx, cy = ce[i]
        head = cx > 3560 and 1100 < cy < 2150
        if A < 14:
            keep[i] = fine if head else .85            # fine punctures of thorax and head stay, quieter
            continue
        q = lab[y:y + hh, x:x + w] == i
        pts = np.argwhere(q)[:, ::-1].astype(np.float32)
        (_, _), (u, v), _ = cv2.minAreaRect(pts)
        u, v = max(u, v) + 1, min(u, v) + 1
        rim = dist_in[y:y + hh, x:x + w][q].min()
        full = A / (u * v)
        if u / v > 2.4 and rim < 3 and v < 16:
            keep[i] = 0                                # a hair
        elif A < 260 and u / v < 2.4 and full > .4:
            keep[i] = .93                              # a crumb
        else:
            keep[i] = clump                            # a crust, a joint: quieter, its structure stays
    weight = keep[lab]
    weight[lab == 0] = 0
    g = cv2.dilate(weight, np.ones((3, 3), np.uint8))
    g = cv2.GaussianBlur(g, (0, 0), 1.2)
    fill = cv2.GaussianBlur(B, (0, 0), 3)
    print('dust: %d pieces, %.2f %% of the animal' % (n - 1, 100 * (g > .5).sum() / (body > .5).sum()))
    q = p._new(p.rgb.point(lambda a, f, m: np.where(m > .01, np.maximum(a, EPS) ** (1 - m) * np.maximum(f, EPS) ** m, a), baked(fill, 2, 'fill'), baked(g, 2, 'dust')), 'dust')
    # the pits: grey deposit goes darker and takes the pit's own tint
    pit = grey * step(sat.clip(0, 1) * 0 + np.log2(np.maximum(s @ LUM, EPS)), -8, -6.5) * ely
    pit = cv2.GaussianBlur(pit.astype(np.float32), (0, 0), 1.2)
    return q, baked(g, 2), baked(pit, 2)
