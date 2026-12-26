"""Pale grey crumbs sink into the coloured skin under them. Nothing is covered and nothing is drawn: a crumb keeps its shape
and its relief, and only its light goes down, towards that of the coloured skin beside it.

    out = chalk(light)            # linear light, before the curve
"""
import cv2
import numpy as np

LUMA, TINY = np.float32([.2126, .7152, .0722]), 1e-6


def chalk(light, much=.85, grey=.55, least=.004, reach=24., clip=.1, clip_is=.2, clip_is_2=.5, skin_is=1e-4, soft_is=4, soft_is_2=4, maximum=1e-4, clip_is_3=3):
    """`much`: how far a crumb goes down to the skin's light, 0 to 1. `grey`: what counts as grey, as the share by which the
    weakest colour lies under the strongest: skin of a stronger colour is left alone. `least`: light under this is ground and
    stays. `reach`: how far round a crumb its skin is looked for, in pixels."""
    light = np.asarray(light, np.float32)
    soft = lambda a, s: cv2.GaussianBlur(np.asarray(a, np.float32), (0, 0), float(s), borderType=cv2.BORDER_REFLECT)
    near = np.maximum(soft(light, 1), 0)
    top = np.maximum(near.max(-1), TINY)
    colour = 1 - near.min(-1) / top
    pale = np.clip((grey + clip - colour) / clip_is, 0, 1) * np.clip(top / least - 1, 0, 1)
    pale = soft(pale, 1)
    y = np.log(np.maximum(near @ LUMA, TINY))
    skin = (1 - np.clip(2 * pale, 0, 1)) * np.clip(top / least - clip_is_2, 0, 1) + skin_is
    under = -np.log(soft(np.exp(-y) * skin, reach) / soft(skin, reach))      # leans to the darker skin
    crumb = soft(y * pale, soft_is) / np.maximum(soft(pale, soft_is_2), maximum)       # one level for a crumb, so its relief stays
    down = np.clip(under - crumb, -clip_is_3, 0) * pale * much
    return light * np.exp(down)[..., None]


def small():
    """A grey crumb on a green skin goes down, with its relief; the skin and the black ground stay as they were."""
    light = np.zeros((300, 300, 3), np.float32) + np.float32([.02, .06, .01])
    light[:, 200:] = .001
    light[80:110, 80:110] = .3
    light[95:97, 80:110] = .15
    out = chalk(light)
    assert out[90, 90].max() < .5 * light[90, 90].max()
    assert abs(out[95, 95, 1] / out[90, 95, 1] - .5) < .1
    assert np.abs(out[20:50, 20:180] / light[20:50, 20:180] - 1).max() < .02
    assert np.abs(out[:, 250:] - light[:, 250:]).max() < 1e-4


def harm():
    """A pale eye or a thick white hair is grey too: it goes down like a crumb."""
    light = np.zeros((300, 300, 3), np.float32) + np.float32([.02, .06, .01])
    light[:, 140:152] = np.float32([.3, .28, .25])
    assert chalk(light)[150, 146, 1] < .5 * light[150, 146, 1]
