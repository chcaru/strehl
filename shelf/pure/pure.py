"""Bright metal keeps its colour. Each hue is purest on a screen at one lightness: blue at 32, rose at 58, green at 88, yellow at
97. Above it the screen can only show it paler. So the level of a part rises more slowly there, and the relief that stands on it
goes down with it. The hue is not touched, and grey is not touched at all.

    out = pure(light)             # lay it on mirrors and metal only

From the grade.py of the Cyphogastra, where it ran after the curve. White is 1.0; on a master set `white` to the light that
your curve will show as white.
"""
import cv2
import numpy as np
from bench.shelf import use

split = use('split', quiet=True)
LUMA = np.float32([.2126, .7152, .0722])


def _lightness(y):
    return np.where(y > .008856, 116 * np.cbrt(np.maximum(y, 1e-9)) - 16, y * 903.3)


def pure(p, hold=.95, over=0., peak=8., glints=.5, white=1.):
    """`hold`: how firmly a part is held at its purest lightness, 0 to 1. `over`: so many steps of lightness above it are
    allowed. `peak`, `glints`: single glints may stand `peak` steps higher, and beyond that keep a share of their height."""
    light = np.asarray(p.light if hasattr(p, 'light') else p.picture, np.float32) / np.float32(white)
    y = light @ LUMA
    lit = y > 1e-5                                                # some violet has a luminance below zero: left as it is
    far = np.where(lit, light.max(-1) / np.maximum(y, 1e-5), 1.)
    far = cv2.GaussianBlur(np.minimum(far, 12).astype(np.float32), (0, 0), 5, borderType=cv2.BORDER_REFLECT)
    best = _lightness(1 / np.maximum(far, 1))                     # above this lightness the hue pales
    part = np.maximum(_lightness(np.asarray(split(np.maximum(y, 0))[0])), 1)
    now = _lightness(np.maximum(y, 0))
    e = np.maximum(part - best - over, 0)
    new = now * (1 - np.minimum(hold * e * e / (e + 5) / part, .95))
    e = np.maximum(new - best - peak, 0)
    new = new - glints * e * e / (e + 6)
    held = np.where(new > 8, ((new + 16) / 116) ** 3, new / 903.3)
    gain = np.where(lit & (new < now), held / np.maximum(y, 1e-5), 1.).astype(np.float32)
    return light * gain[..., None] * np.float32(white)


class _P:
    def __init__(self, light):
        self.light = light


def _metal(colour, level):
    y, x = np.mgrid[0:500, 0:500].astype(np.float32)
    relief = 1 + .15 * np.sin(x / 11) * np.cos(y / 13)
    return (level * relief)[..., None] * np.float32(colour)


def small():
    """A blue mirror far over white comes down with its hue and its relief; grey stays as it was, to the bit."""
    blue = _metal([.10, .25, 1.], 2.)
    out, mid = pure(_P(blue)), np.s_[100:400, 100:400]
    assert out[mid].max() < .75 * blue[mid].max()
    assert np.abs(out[mid] / out[mid][..., 2:] - blue[mid] / blue[mid][..., 2:]).max() < 1e-4
    assert np.corrcoef(out[mid][..., 2].ravel(), blue[mid][..., 2].ravel())[0, 1] > .95
    grey = _metal([1., 1., 1.], .8)
    assert (pure(_P(grey)) == grey).all()


def harm():
    """Scales that live by their pale sparks: the sparks sink further than the scales, and what shone looks like paint."""
    light = _metal([1., .45, .05], .8)
    light[::20, ::20] *= 4
    out = pure(_P(light))
    spark, skin = np.s_[100:400:20, 100:400:20], np.s_[110:400:20, 110:400:20]
    assert out[spark].mean() / out[skin].mean() < .7 * light[spark].mean() / light[skin].mean()
