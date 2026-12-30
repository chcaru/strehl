"""One half of an animal evened towards the other: the darker side gets the wide light of the place across the seam.

    got = light_map(light, seam=[(x, 0), (x2, height)])  # two points on the line of symmetry, or more, in pixels here
    got['light'], got['stops']                                # how many stops were given where: the map to look at

From looks.py of the Cyphogastra, whose wing cases were evened so. Only the wide light moves, so grain, scratches and colour stay.
It takes the brighter side for the right one, and takes no light away.
"""
import cv2
import numpy as np


def _soft(a, r):
    return cv2.GaussianBlur(np.asarray(a, np.float32), (0, 0), float(r), borderType=cv2.BORDER_REFLECT)


def light_map(light, seam=None, strength=1., wide=30, most=1.5):
    """`seam`: points along the middle of the animal, straight between the first and the last. `strength`: 1 brings the darker side all
    the way. `wide`: over how many pixels light is wide. `most`: the most stops that are given anywhere."""
    if seam is None or len(seam) < 2:
        raise ValueError('light_map asks for the seam: two points on the line of symmetry, seam=[(x, y), (x, y)]')
    light = np.asarray(light, np.float32)
    h, w = light.shape[:2]
    a, b = np.float32(seam[0]), np.float32(seam[-1])
    along = (b - a) / max(float(np.hypot(*(b - a))), 1e-6)
    y, x = np.mgrid[:h, :w].astype(np.float32)
    off = (x - a[0]) * -along[1] + (y - a[1]) * along[0]                  # px from the seam, minus on one side
    n = np.maximum(light.mean(-1), 0)
    lit = (n > .05 * np.median(n[n > np.percentile(n, 50)])).astype(np.float32)
    have = _soft(lit, wide)
    level = np.log2(_soft(n * lit, wide) / np.maximum(have, 1e-3) + 1e-6)
    mirror = lambda v: cv2.remap(v, x + 2 * off * along[1], y - 2 * off * along[0], cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    sure = np.clip(np.minimum(have, mirror(have)) * 2 - .5, 0, 1)         # where both sides are skin
    stops = np.clip((mirror(level) - level) * strength, 0, most) * sure
    stops = _soft(stops, wide / 2) * np.clip(np.abs(off) / wide, 0, 1)    # nothing on the seam itself
    return {'light': light * np.exp2(stops)[..., None], 'stops': stops}


SIZE, SEAM = 400, [(200, 0), (200, 0 + 399)]


def _made(seed=6):
    rng = np.random.default_rng(seed)
    grain = np.exp(cv2.GaussianBlur(rng.normal(size=(SIZE, SIZE)), (0, 0), 1.2) * .4).astype(np.float32)
    light = np.float32([.04, .05, .03]) * grain[..., None]
    light[:, :200] *= .5
    return light


def small():
    """A side one stop darker comes up to the other, the brighter side stays, and so does an animal that is even already."""
    for seed in range(2, 12):
        light = _made(seed)
        out = light_map(light, seam=SEAM)['light']
        left, right = np.s_[100:300, 40:140], np.s_[100:300, 260:360]
        assert abs(np.log2(light[right].mean() / light[left].mean()) - 1) < .1
        assert abs(np.log2(out[right].mean() / out[left].mean())) < .15
        assert np.abs(out[right] / light[right] - 1).max() < .01
        even = light.copy()
        even[:, :200] *= 2
        assert np.abs(light_map(even, seam=SEAM)['light'] / even - 1).max() < .08


def harm():
    """A dark marking that only one side has is lifted as if it lay in shadow."""
    light = _made()
    light[:, :200] *= 2
    light[150:250, 50:150] *= .2
    out = light_map(light, seam=SEAM)['light']
    assert out[200, 100].mean() > 1.8 * light[200, 100].mean()
