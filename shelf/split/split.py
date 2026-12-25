"""Light in three: how bright a part is, the shapes on it, and the fine grain. Each can be given its own gain, with no glow
round a bright speck, since every step keeps the picture's own edges.

    level, shapes, grain = split(light)                          # level * shapes * grain is the light again
    out = split.join(numpy.minimum(level, .8), shapes, grain)    # mirrors stop burning and keep their relief

`level` is linear light; `shapes` and `grain` are factors round 1, so stronger shapes are `shapes ** 1.25`. From the grade.py of
the Cyphogastra, where the level was found once on a small copy of the whole. Here each place finds its own, from 400 pixels
round it.
"""
import cv2
import numpy as np


class Part(np.ndarray):
    """An array that remembers which light it was taken from, so that `join` can give the colours back."""

    def __array_finalize__(self, other):
        self.of = getattr(other, 'of', None)


def _amount(light):
    """How much light, for any hue: half luminance, half the largest colour, so that deep blue counts too."""
    if light.ndim == 2:
        return np.maximum(light, 0)
    return np.maximum(.5 * (light @ np.float32([.2126, .7152, .0722])) + .5 * light.max(-1), 0)


def _quarter(a):
    """A quarter of the size, by areas."""
    h, w = a.shape
    a = np.pad(a, ((0, -h % 4), (0, -w % 4)), mode='edge')
    return a.reshape(a.shape[0] // 4, 4, a.shape[1] // 4, 4).mean((1, 3), dtype=np.float32)


def _full(q, h, w):
    """A quarter-size field at every pixel again."""
    x, y = ((np.arange(n, dtype=np.float32) + .5) / 4 - .5 for n in (w, h))
    return cv2.remap(q, np.broadcast_to(x, (h, w)).copy(), np.broadcast_to(y[:, None], (h, w)).copy(), cv2.INTER_LINEAR,
                     borderMode=cv2.BORDER_REPLICATE)


def _guided(a, r, e):
    box = lambda v: cv2.blur(v, (2 * r + 1,) * 2, borderType=cv2.BORDER_REFLECT)
    m = box(a)
    v = np.maximum(box(a * a) - m * m, 0)
    k = v / (v + e)
    return box(k) * a + box(m - k * m)


def _opened(a, r):
    """`a` without its bright things narrower than 2 r + 1 pixels; every larger shape keeps its exact edge."""
    disc = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2)
    out, ones = cv2.erode(a, disc), np.ones((3, 3), np.uint8)
    for _ in range(5 * r):
        out = np.minimum(cv2.dilate(out, ones), a)
    return out


def split(light, part=48, edge=1.2, fine=3, floor=2e-4):
    """`part`: how wide a part is, in pixels of a quarter-size copy. `edge`: how many stops make an edge. `fine`: bright things
    up to that many pixels from their middle are grain. `floor`: light below it is noise."""
    light = np.asarray(light, np.float32)
    n = _amount(light) + np.float32(floor)
    stops = np.log2(n)
    q = cv2.medianBlur(np.log2(_quarter(n)), 5)                   # specks do not carry the level of the skin
    level = _full(_guided(q, part, edge ** 2), *n.shape)
    big = _opened(stops, fine)
    out = []
    for a in (level, big - level, stops - big):
        a = np.exp2(a).view(Part)
        a.of = (light, n)
        out.append(a)
    return tuple(out)


def _join(level, shapes, grain, light=None, floor=2e-4):
    """The light again, with its own colours, after the three were changed."""
    of = next((a.of for a in (level, shapes, grain) if getattr(a, 'of', None)), None)
    if light is not None:
        light = np.asarray(light, np.float32)
        of = (light, _amount(light) + np.float32(floor))
    if of is None:
        raise ValueError('join has lost the light that these came from: split.join(level, shapes, grain, light=light)')
    gain = np.asarray(level) * np.asarray(shapes) * np.asarray(grain) / of[1]
    return of[0] * (gain[..., None] if of[0].ndim == 3 else gain)


split.join = _join
WIDE = 600                                                        # of the made pictures below


def small():
    """The three are the light again; a dark skin is lifted and no dark ring stands round a bright speck."""
    rng = np.random.default_rng(3)
    light = np.full((WIDE, WIDE, 3), .01, np.float32) * rng.normal(1, .03, (WIDE, WIDE, 1)).astype(np.float32)
    light[298:302, 298:302] = 1.
    level, shapes, grain = split(light)
    assert np.abs(_join(level, shapes, grain) - light).max() < 1e-5
    ring, far = np.s_[310:320, 295:305], np.s_[100:200, 100:200]
    even = _join(level ** .5, shapes, grain)                      # dark parts lifted by half their distance to white
    assert abs(even[ring].mean() / even[far].mean() - 1) < .03
    blur = cv2.GaussianBlur(light[..., 0], (0, 0), 8)             # with a plain blur for the level, there is a ring
    bad = light[..., 0] / blur * blur ** .5
    assert bad[ring].mean() / bad[far].mean() < .8


def harm():
    """Two parts that lie half a stop apart are taken for one: evening the level leaves a soft shade along their border."""
    light = np.full((WIDE, 2 * WIDE, 3), .1, np.float32)
    light[:, WIDE:] = .14
    level, shapes, grain = split(light)
    even = _join(level * 0 + .12, shapes, grain)
    assert even[300, 610].mean() / even[300, 1100].mean() > 1.05
    assert even[300, 590].mean() / even[300, 100].mean() < .95
