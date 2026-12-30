"""The glow that a bright rim or pad throws on the dark ground beside it, worked out from the bright part itself and taken off.

    got = peel_glow(light)
    got['light'], got['glow']

From matte.py of the Cyphogastra. The glow is taken for the bright part, blurred: how much of each blur lies on the ground is fitted there,
never less than nothing, and that sum comes off the ground alone. A whole picture cut out with outline() needs no such thing.
"""
import cv2
import numpy as np
from scipy.optimize import nnls


def _soft(a, r):
    return cv2.GaussianBlur(np.asarray(a, np.float32), (0, 0), float(r), borderType=cv2.BORDER_REFLECT)


def peel_glow(light, bright=.25, dark=.12, reach=(3, 8, 20, 50), least=.02):
    """`bright`: from which share of the brightest light on a part throws a glow. `dark`: up to which share something is ground, or a glow
    on it, if it is smooth. `reach`: how far each blur goes. `least`: the share of the picture that has to be ground, or nothing is done."""
    light = np.asarray(light, np.float32)
    top = light.max(-1)
    most = max(float(np.percentile(top, 99.5)), 1e-6)
    throws = np.minimum(light, 4 * most) * (top > bright * most)[..., None]
    dim = cv2.erode((_soft(top, 1) <= dark * most).astype(np.uint8), np.ones((3, 3), np.uint8)).astype(np.float32)
    even = np.where(dim > 0, top, _soft(top * dim, 4) / np.maximum(_soft(dim, 4), 1e-3))
    drawn = _soft(np.abs(even - _soft(even, 2)), 4) > .04 * (_soft(even, 4) + .01 * most)          # a glow is smooth, and dark skin is not
    thing = cv2.morphologyEx(((dim == 0) | drawn).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    off = cv2.distanceTransform(1 - thing, cv2.DIST_L2, 5)
    ground = off > 2
    if ground.mean() < least or not throws.any():
        return {'light': light.copy(), 'nothing': 'no dark ground beside something bright here'}
    glow, ys = np.zeros_like(light), np.nonzero(ground.ravel())[0]
    ys = ys[::max(1, len(ys) // 40000)]
    for c in range(3):
        some = [_soft(throws[..., c], r) for r in reach]
        a = np.stack([s.ravel()[ys] for s in some] + [np.ones(len(ys), np.float32)], 1)
        size = np.maximum(a.max(0), 1e-12)
        share, _ = nnls(a / size, np.maximum(light[..., c].ravel()[ys], 0))
        glow[..., c] = sum(s * (k / z) for s, k, z in zip(some, share, size))                    # the even rest of the ground stays
    glow = np.minimum(glow, np.maximum(light, 0)) * np.clip(off - .5, 0, 1)[..., None]
    return {'light': light - glow, 'glow': glow, 'its light on the ground': float(glow[ground].mean())}


SIZE, MID = 400, (200,) * 2


def _made(seed=2):
    """(A pad on black with its glow, the pad alone, where it is.)"""
    rng = np.random.default_rng(seed)
    pad = cv2.circle(np.zeros((SIZE, SIZE), np.uint8), MID, 60, 1, -1) > 0
    clean = np.where(pad[..., None], np.float32([.5, .25, .05]), 0) * np.exp(rng.normal(0, .05, (SIZE, SIZE, 1)))
    glow = np.stack([_soft(clean[..., c], 12) + .5 * _soft(clean[..., c], 30) for c in range(3)], -1)
    edge = glow[MID[0], MID[1] + 63].max()
    light = clean + np.where(pad[..., None], 0, glow * (.02 / edge)) + rng.normal(0, .0002, (SIZE, SIZE, 3))
    return light.astype(np.float32), clean.astype(np.float32), pad


def small():
    """The glow of a pad on black falls by more than seven tenths, and the pad keeps its light."""
    for seed in (2, 3, 4):
        light, clean, pad = _made(seed)
        out = peel_glow(light)['light']
        round_it = (cv2.dilate(pad.astype(np.uint8), np.ones((41, 41), np.uint8)) > 0) & (cv2.dilate(pad.astype(np.uint8), np.ones((5, 5), np.uint8)) == 0)
        assert out[round_it].mean() < .3 * light[round_it].mean(), (out[round_it].mean(), light[round_it].mean())
        assert np.abs(out[pad] / light[pad] - 1).max() < .01
    black = np.zeros((SIZE, SIZE, 3), np.float32)
    assert (peel_glow(black)['light'] == black).all()


def harm():
    """A leg out of focus that follows the rim of a bright pad looks like its glow, and loses light with it."""
    light, _, pad = _made()
    leg = _soft((cv2.circle(np.zeros((SIZE, SIZE), np.uint8), MID, 76, 1, 10) > 0).astype(np.float32), 5)
    light += leg[..., None] * np.float32([.02, .01, .002])
    out, there = peel_glow(light)['light'], leg > .6
    assert out[there].mean() < .7 * light[there].mean()
