"""The places of hand.py as masks: what is filled, and what is cut at the outline."""
import cv2, numpy as np
import hand
H, W = 9504, 6336


def shape(kind, a):
    if kind == 's': p = np.array(a[0]); pad = a[1] + 34; x0, y0 = p.min(0) - pad; x1, y1 = p.max(0) + pad
    else: x, y, rx, ry = a; x0, y0, x1, y1 = x - rx - 34, y - ry - 34, x + rx + 34, y + ry + 34
    x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, W), min(y1, H)
    h = np.zeros((y1 - y0, x1 - x0), np.uint8)
    if kind == 's': cv2.polylines(h, [np.array(a[0], np.int32) - [x0, y0]], False, 1, a[1])
    else: cv2.ellipse(h, (x - x0, y - y0), (rx, ry), 0, 0, 360, 1, -1)
    return x0, y0, h



def own(kind, a):
    """The place that names it: on the stroke, half way along what the hand typed; the middle of a crumb."""
    if kind == 'c': return a[0], a[1]
    p = a[0]; n = len(p) // 2
    return p[n] if len(p) % 2 else tuple((u + v) // 2 for u, v in zip(p[n - 1], p[n]))


def fills(turn):
    """[(name, its place, (x0, y0, mask))], in the order in which they are laid. Turn 1 before the loose grains are covered, turn 2 after,
    turn 3 on another merge alone."""
    S, C, s, c = {1: (hand.S, hand.C, 0, 0), 2: (hand.DEEP_S, hand.DEEP_C, len(hand.S), len(hand.C)), 3: ([], hand.NEW_C, 0, len(hand.C + hand.DEEP_C))}[turn]
    return [(f'stroke {s + k}', own('s', a), shape('s', a)) for k, a in enumerate(S, 1)] + [(f'crumb {c + k}', own('c', a), shape('c', a)) for k, a in enumerate(C, 1)]


def cuts():
    """[(name, its place, box)], and the mask of them all: these places at the outline become ground. The last stroke of G stays in the mask,
    as in the old rule, and is no cut any more: GONE leaves it out, and the thing there is whole."""
    gone = [k for some, _, _ in hand.GONE for k in some]
    out, m = [], np.zeros((H, W), np.uint8)
    for a in hand.GP + hand.DEEP_GP: cv2.fillPoly(m, [np.array(a, np.int32)], 1); x, y, w, h = cv2.boundingRect(np.array(a, np.int32)); out.append(((x + w // 2, y + h // 2), (x, y, w, h)))
    for i, a in enumerate(hand.G):
        x, y, h = shape('s', a); m[y:y + h.shape[0], x:x + h.shape[1]] |= h
        if i in gone: out.append((own('s', a), box(x, y, h)))
    return [(f'cut {k}', at, b) for k, (at, b) in enumerate(out, 1)], m


def box(x0, y0, h):
    y, x = np.nonzero(h); return int(x0 + x.min()), int(y0 + y.min()), int(np.ptp(x)) + 1, int(np.ptp(y)) + 1
