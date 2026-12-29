"""One part shown as it is, and the rest of the picture dimmed.

    got = spotlight(light, spot=(x, y, radius))
    got = spotlight(light, box=(x0, y0, x1, y1), rest=.4)
    got['light'], got['shown']

From ten.py of the Cyphogastra, one of ten ways to lead an eye. Two versions side by side are look(S, versions) of the bench.
"""
import cv2
import numpy as np


def spotlight(light, spot=None, box=None, rest=.25, soft=.35):
    """`spot`: (x, y, radius) in pixels here, or `box`: (x0, y0, x1, y1). `rest`: how much light the rest keeps. `soft`: how wide the way from
    one to the other is, as a share of the part's own size. What is shown is not touched."""
    light = np.asarray(light, np.float32)
    h, w = light.shape[:2]
    part = np.zeros((h, w), np.uint8)
    if box is not None:
        x0, y0, x1, y1 = (int(round(v)) for v in box)
        part[max(y0, 0):max(y1, 0), max(x0, 0):max(x1, 0)] = 1
    elif spot is not None and len(spot) == 3:
        cv2.circle(part, tuple(int(round(v)) for v in spot[:2]), int(round(spot[2])), 1, -1)
    else:
        raise ValueError('spotlight asks for the part that is shown: spot=(x, y, radius) or box=(x0, y0, x1, y1)')
    if not part.any() or part.all():
        raise ValueError('that part holds nothing of this picture, or all of it')
    wide = max(soft * float(part.sum()) ** .5, 1)
    far = np.clip(cv2.distanceTransform(1 - part, cv2.DIST_L2, 5) / wide, 0, 1)
    share = 1 - (1 - np.float32(rest)) * far * far * (3 - 2 * far)
    share[part > 0] = 1
    return {'light': light * share[..., None], 'shown': part.astype(np.float32)}


def small():
    """The part keeps its light to the last code, and what is far from it falls to a quarter."""
    light = np.random.default_rng(2).uniform(.01, 1, (300, 400, 3)).astype(np.float32)
    h = 300
    for given in ({'spot': (h // 2, h // 3, 40)}, {'box': (100, 60, 180, 140)}):
        got = spotlight(light, **given)
        assert (got['light'][got['shown'] > 0] == light[got['shown'] > 0]).all() and .02 < got['shown'].mean() < .1
        assert np.abs(got['light'][200:, 300:] / light[200:, 300:] - .25).max() < 1e-5


def harm():
    """Dark skin beside the part goes black, and with it whatever somebody might have wanted to see there."""
    light = np.full((300, 400, 3), .004, np.float32)
    assert spotlight(light, spot=(*[100] * 2, 30))['light'][290, 390].max() < .0011
