"""A ground that is nearly black, without an outline, so that hairs stay whole. The ground's own light comes off everywhere;
then whatever has nothing brighter near it sinks softly. An outline would cut the tips of the hairs off.

It does not promise pure black. An even ground, as in the made picture below, comes to exactly 0. A real one did not: on a
dragonfly 0.0 % of the pixels came to 0, and the darkest fifth of the picture ended at 1.4 of 255.

    out = soft_floor(light)           # the ground is measured, once, on a small copy of the whole

From the grade.py of the butterfly's trial. `low` and `high` are the numbers of that one ground. Before you use it, try Strehl's own
ground key: a lanternfly needed nothing else.
"""
import cv2
import numpy as np


def _ground(whole):
    """The light of the ground: the middle of the darkest twentieth of the picture, colour by colour."""
    s = np.asarray(whole, np.float32).reshape(-1, 3)
    top = s.max(-1)
    return np.maximum(np.median(s[top <= np.percentile(top, 5)], 0), 0)


def soft_floor(p, ground=None, low=1.6, high=6.7, reach=2.):
    """`ground`: its light, three numbers, or None to measure it. Where the brightest thing near by is under `low` times the
    ground, it sinks to black; from `high` times on, nothing is cut. `reach`: how near, in pixels of a quarter-size copy."""
    light = np.asarray(p.light, np.float32)
    ground = np.float32(_ground(p.whole) if ground is None else ground)
    h, w = light.shape[:2]
    top = np.pad(light.max(-1), ((0, -h % 4), (0, -w % 4)), mode='edge')
    near = top.reshape(top.shape[0] // 4, 4, top.shape[1] // 4, 4).mean((1, 3), dtype=np.float32)
    near = cv2.GaussianBlur(cv2.dilate(near, np.ones((3, 3), np.uint8)), (0, 0), reach)
    x, y = ((np.arange(n, dtype=np.float32) + .5) / 4 - .5 for n in (w, h))
    near = cv2.remap(near, np.broadcast_to(x, (h, w)).copy(), np.broadcast_to(y[:, None], (h, w)).copy(), cv2.INTER_LINEAR,
                     borderMode=cv2.BORDER_REPLICATE)
    g = max(float(ground.max()), 1e-5)
    t = np.clip((near / g - low) / (high - low), 0, 1)
    return (light - ground) * (t * t * (3 - 2 * t))[..., None]


class _P:
    def __init__(self, light):
        self.light = self.whole = light


SIZE = 400, 400, 3


def _made(thing):
    rng = np.random.default_rng(5)
    return thing(np.float32([.8, 1., 1.05]) * .0009 + rng.normal(0, .00005, SIZE).astype(np.float32))


def small():
    """A hair two pixels wide stays whole to its tip, and the ground is exactly 0."""
    def hair(a):
        a[50:350, 200:202] = .05
        return a
    light = _made(hair)
    out = soft_floor(_P(light))
    assert (out[:, :150] == 0).all() and (out[:, 260:] == 0).all()
    assert (out[52:348, 200:202] > .9 * light[52:348, 200:202]).all()


def harm():
    """The clear cells of a wing are nearly as dark as the ground: they go to black with it."""
    def pane(a):
        a[100:300, 100:300] += .0005
        return a
    light, at = _made(pane), np.s_[120:280, 120:280]
    assert soft_floor(_P(light))[at].mean() < .05 * .0005
