"""The cures as memberships (share of ground per pixel), all from the same master.

    today      the key as seeded
    x0.5 ...   the same key, the threshold times that factor
    outline    (a) black outside the focus outline, nothing keyed inside; outline+64 the same with the outline 64 px wider
    averaged   (b) the ground averaged first (a stand-in, see averaged()), then the key seeded anew on it
    both       (c) averaged, and nothing keyed inside the outline
    joined     (d) today's key only where a black piece holds measured ground
    guard      (e) today's key, given back inside the outline drawn in by 48 px, and in pieces that are skin: see release()
    pieces     (f) today's key, given back only in pieces that are skin: see pieces()
"""
import json

import cv2
import numpy as np

import common as K
import outline as O

LEAST = 60000      # px, 0.1 % of the frame: a black piece under this that joins no measured ground is not a gap to keep black
SEEN = .20         # share of a piece's depth cells with a peak of 4 or more: from here the piece is skin
INSET = 3          # cells of 16 px the outline is drawn in before it may free joined ground


def smooth(m, s):
    return cv2.GaussianBlur(np.asarray(m, np.float32), (0, 0), s)


def px(m):
    return cv2.resize(np.asarray(m, np.float32), (K.W, K.H), interpolation=cv2.INTER_LINEAR)


def parts(s, black):
    n, lab, st, _ = K.label(black, 4)
    reg = K.up(np.load(K.S / 'prep' / (s + '-inner.npy')), 32)
    j = np.zeros(n, bool)
    j[np.unique(lab[:reg.shape[0], :reg.shape[1]][reg])] = True
    j[0] = False
    return n, lab, st[:, 4], j


def release(s, m, inset=INSET, least=LEAST, seen=SEEN):
    """1 where the key is given back: unjoined pieces that are small or show focus, and the inside of the outline for the rest."""
    black = m >= 1
    n, lab, area, joined = parts(s, black)
    c = K.depthmap(s)[1]
    lc = lab[8::16, 8::16].ravel()
    tot = np.bincount(lc, minlength=n)
    ev = np.bincount(lc, (c >= O.SURE).ravel(), minlength=n) / np.maximum(tot, 1)
    skin = ~joined & ((area < least) | (ev >= seen))
    skin[0] = False
    gap = ~joined & ~skin
    gap[0] = False
    o = O.from_contrast(c)
    e = cv2.erode(o.astype(np.uint8), O.round_(inset), borderValue=1) > 0
    inside = px(e) > .5
    free = skin[lab] | (inside & ~gap[lab])
    hold = black & ~free
    r = smooth(cv2.dilate(free.astype(np.uint8), O.round_(16)), 6)
    r[hold] = 0
    # the ramp beside held ground keeps its shape: the release fades in over 16 px from it
    return np.minimum(r, np.clip(cv2.distanceTransform((~hold).astype(np.uint8), cv2.DIST_L2, 3) / 16 - 1, 0, 1)) if hold.any() else r


THICK = 80         # px, 0.0084 of the long edge: skin pieces hold a disc of 55 px at most, true gaps one of 117 or more (thick.py)
REACH = 64         # px: how far round a skin piece its ramp is given back. Without a limit the lit ground above the dragonfly's wing,
#                    whose nearest black piece is a wing cell, was given back too (ground at 5 codes or more: 6.1 -> 11.4 %)


def judge(s, black, thick=THICK):
    """labels of the black pieces, and which of them are skin: join no measured ground and hold no disc of radius `thick`"""
    n, lab, area, joined = parts(s, black)
    d = cv2.distanceTransform(cv2.copyMakeBorder(black.astype(np.uint8), 1, 1, 1, 1, cv2.BORDER_REPLICATE), cv2.DIST_L2, 5)[1:-1, 1:-1]
    ground = joined.copy()
    ground[np.unique(lab[d >= thick])] = True
    skin = ~ground
    skin[0] = False
    return lab, skin, area, joined


def pieces(s, m, reach=REACH, thick=THICK):
    """m given back round skin pieces. A pixel of the ramp goes with the black piece nearest to it, so the ramp beside the true ground
    stays as it is."""
    black = m >= 1
    lab, skin, *_ = judge(s, black, thick)
    free = skin[lab]
    a = cv2.distanceTransform((~free).astype(np.uint8), cv2.DIST_L2, 5)
    b = cv2.distanceTransform((~(black & ~free)).astype(np.uint8), cv2.DIST_L2, 5)
    return m * (1 - np.clip((b - a) / 24, 0, 1) * np.clip((reach + 24 - a) / 24, 0, 1))


def averaged(s):
    """Stand-in for a fold that averages where no plane is sharp: outside the outline (32 px clear of it) the light is a median of 5
    and a Gaussian of 6 px. It removes a dot better than an average of 200 planes could, so it flatters cure (b)."""
    y = np.asarray(K.luminance(s))
    o = O.from_contrast(K.depthmap(s)[1])
    f = smooth(px(cv2.dilate(o.astype(np.uint8), O.round_(2))) > .5, 4)
    return y * f + smooth(cv2.medianBlur(y, 5), 6) * (1 - f)


def outline(s, wider=0):
    o = px(O.from_contrast(K.depthmap(s)[1])) > .5
    if wider:
        o = cv2.dilate(o.astype(np.uint8), O.round_(wider)) > 0
    return np.clip(1 - smooth(o, 6) * 2, 0, 1)        # black from the line outwards, full light 12 px or so inside it


def every(s, only=()):
    for r in _every(s, only):
        if not only or r[0] in only:
            yield r


def _every(s, only=()):
    """yields name, membership, luminance it applies to"""
    d = json.loads((K.S / 'prep' / (s + '-key.json')).read_text())
    y = np.asarray(K.luminance(s))
    k = K.key(y, d['pedestal'])
    m = K.member(k, d['threshold'])
    yield 'today', m, y
    for f in (.7, .5, .35, .25):
        yield 'x%g' % f, K.member(k, d['threshold'] * f), y
    n, lab, area, j = parts(s, m >= 1)
    keep = cv2.dilate(j[lab].astype(np.uint8), O.round_(24)) > 0
    yield 'joined', np.where(keep, m, 0), y
    yield 'guard', m * (1 - release(s, m)), y
    yield 'pieces', pieces(s, m), y
    if only and not set(only) & {'outline', 'outline+64', 'averaged', 'both'}:
        return
    a, w = outline(s), outline(s, 64)
    yield 'outline', a, y
    yield 'outline+64', w, y
    z = averaged(s)
    r = K.seed(z)
    if r is None:
        print(s, 'averaged: not seeded')
        return
    q = K.member(K.key(z, r[0]['pedestal']), r[0]['threshold'])
    print(s, 'averaged: threshold %.3g for %.3g, pedestal %.3g' % (r[0]['threshold'], d['threshold'], r[0]['pedestal']))
    yield 'averaged', q, z
    yield 'both', q * (outline(s) > 0), z
