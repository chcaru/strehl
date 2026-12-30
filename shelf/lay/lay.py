"""A torn, bent or badly posed part laid anew along its joints: a leg, a feeler, a claw. The old place is closed with what lies round it.

    got = lay(light, joints=[(x, y), (x2, y2), (x3, y3)], to=[(u, v), (u2, v2), (u3, v3)], width=40)
    got['light'], got['taken from'], got['laid on']

From lay.py of the Cyphogastra, whose six legs and one foot were laid so. Each joint goes to the place that is named for it, and between
them the part bends as its nearest bone does. It moves what was photographed and draws nothing new; but the picture then shows a pose that the
animal had not. Say so where it is shown. A part that is missing can be laid from the other side with mirror=True.
"""
import cv2
import numpy as np


def _soft(a, r):
    return cv2.GaussianBlur(np.asarray(a, np.float32), (0, 0), float(r), borderType=cv2.BORDER_REFLECT)


def _bones(p, like, step=6.):
    """Points along a chain, as many as `like` needs, so that both chains have the same number."""
    out = []
    for k in range(len(p) - 1):
        n = max(2, int(np.hypot(*(like[k + 1] - like[k])) / step))
        out += [p[k] + (p[k + 1] - p[k]) * i / n for i in range(n)]
    return np.array(out + [p[-1]])


def _along(shape, p, wide):
    """How far each pixel lies inside the chain with this width: over 0 inside, in pixels."""
    off = np.ones(shape, np.uint8)
    cv2.polylines(off, [np.int32(np.round(p)).reshape(-1, 1, 2)], False, 0, 1)
    return wide / 2 - cv2.distanceTransform(off, cv2.DIST_L2, 5)


def lay(light, joints, to, width=40, mirror=False, close=True):
    """`joints`: (x, y) of each joint of the part as it lies, from its root to its tip. `to`: where each of them goes, as many. `width`: how
    wide the part is, with its hairs. `mirror`: turned over, for a part fetched from the other side. `close`: whether its old place is
    filled from beside it, or stays."""
    light = np.asarray(light, np.float32)
    a, b = (np.asarray(v, np.float64).reshape(-1, 2) for v in (joints, to))
    if len(a) != len(b) or len(a) < 2:
        raise ValueError('lay asks for joints=[(x, y), ...] and to=[(x, y), ...]: two or more, and as many of the one as of the other')
    q, p = _bones(b, b), _bones(a, b)                                       # from the new place back to the old one
    old, new = (_along(light.shape[:2], v, width) for v in (a, b))
    ys, xs = np.nonzero(new > -2)
    z, zq, zp = xs + 1j * ys, q[:, 0] + 1j * q[:, 1], p[:, 0] + 1j * p[:, 1]
    if mirror:
        z, zq = np.conj(z), np.conj(zq)
    at = np.empty(len(z), complex)
    for i in range(0, len(z), 20_000):                                      # each place turned and scaled as the bones near it are
        v = z[i:i + 20_000, None]
        w = 1 / (np.abs(v - zq) ** 2 + 30.) ** 2
        all_ = w.sum(1)
        mq, mp = (w * zq).sum(1) / all_, (w * zp).sum(1) / all_
        d = zq - mq[:, None]
        turn = (w * (zp - mp[:, None]) * np.conj(d)).sum(1) / np.maximum((w * np.abs(d) ** 2).sum(1), 1e-9)
        at[i:i + 20_000] = turn * (v[:, 0] - mq) + mp
    mx, my = (np.full(light.shape[:2], -9, np.float32) for _ in range(2))
    mx[ys, xs], my[ys, xs] = at.real, at.imag
    moved = np.maximum(cv2.remap(light, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=0), 0)
    out = light.copy()
    if close:
        hole = (old > 0).astype(np.uint8)
        fill, left, known = np.zeros_like(light), np.ones(hole.shape, np.float32), (1 - cv2.dilate(hole, np.ones((3, 3), np.uint8))).astype(np.float32)
        for r in (3, 8, 20, max(width, 40)):
            have = _soft(known, r)
            share = left * np.clip(have / .15, 0, 1)
            fill += share[..., None] * np.stack([_soft(light[..., c] * known, r) for c in range(3)], -1) / np.maximum(have, 1e-4)[..., None]
            left = left - share
        out = out + (fill - out) * np.clip(old / 2 + .5, 0, 1)[..., None]
    from_old = cv2.remap(np.clip(old / 2 + .5, 0, 1).astype(np.float32), mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    laid = np.clip(new / 2 + .5, 0, 1) * from_old
    out = out + (moved - out) * laid[..., None]
    return {'light': out.astype(np.float32), 'taken from': np.clip(old / 2 + .5, 0, 1).astype(np.float32), 'laid on': laid.astype(np.float32)}


SIZE = 400


def _made():
    """(A bar with a bend on black, its joints.)"""
    joints = [(60, 60), (60 + 100, 60 + 30), (60 + 190, 60)]
    light = np.zeros((SIZE, SIZE, 3), np.float32)
    cv2.polylines(light, [np.int32(joints).reshape(-1, 1, 2)], False, (.3, .25, .1), 14)
    return light * np.random.default_rng(2).normal(1, .05, light.shape).astype(np.float32), joints


def small():
    """A bar with three joints: more than nine tenths of it lie on the new line, its old place is dark, and the rest stays."""
    light, joints = _made()
    to = [(80, 300), (80 + 80, 300 - 70), (80 + 150, 300 + 30)]
    out = lay(light, joints, to, width=24)['light']
    line, was = np.zeros((2, SIZE, SIZE), np.uint8)
    cv2.polylines(line, [np.int32(to).reshape(-1, 1, 2)], False, 1, 14)
    cv2.polylines(was, [np.int32(joints).reshape(-1, 1, 2)], False, 1, 14)
    assert (out[line > 0].mean(-1) > .1).mean() > .9
    assert out[was > 0].mean() < .05 * light[was > 0].mean()
    far = cv2.dilate(line | was, np.ones((21, 21), np.uint8)) == 0
    assert (out[far] == light[far]).all()


def harm():
    """What lies under the part or crosses it is torn: a line across the old place ends at it."""
    light, joints = _made()
    light[:, 100:104] = .2
    out = lay(light, joints, [(x, y + 200) for x, y in joints], width=24)['light']
    assert out[60 + 12, 101].mean() < .5 * light[200, 101].mean()
