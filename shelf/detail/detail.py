"""A round or square enlargement beside the animal, with a line to the place that it shows.

    got = detail(light, spot=(x, y))                     # the ground's emptiest corner takes it
    got = detail(light, spot=(x, y), to=(u, v), zoom=4)  # or the place that is named: the middle of the enlargement
    got['light'], got['marks']

From compose.py of the Cyphogastra's plate. It draws, so its picture says what is drawn: `marks` is 1 there. On a page in millimetres,
compose(S, name) of the bench does it with panes, words and sources.
"""
import cv2
import numpy as np


def _inside(shape, x, y, r, square):
    v, u = np.mgrid[:shape[0], :shape[1]].astype(np.float32)
    return r - (np.maximum(np.abs(u - x), np.abs(v - y)) if square else np.hypot(u - x, v - y))


def detail(light, spot, to=None, r=None, zoom=3, square=False, line=2, ink=.8):
    """`spot`: the place that is shown, (x, y) in pixels here. `to`: where the middle of the enlargement lies. `r`: how far round the spot
    is shown, a tenth of the shorter side over the zoom if nothing is said. `zoom`: how many times larger. `line`: px, `ink`: its light."""
    light = np.asarray(light, np.float32)
    h, w = light.shape[:2]
    x, y = (int(round(v)) for v in spot)
    r = int(r or max(min(h, w) / 7 / zoom, 6))
    large, gap = int(round(r * zoom)), 3 * line + 2
    if min(x - r, y - r, w - 1 - x - r, h - 1 - y - r) < 0 or 2 * (large + gap) >= min(h, w):
        raise ValueError(f'round {spot} there have to be {r} px on each side, and room for {2 * large} px beside it: take a smaller r= or zoom=')
    if to is None:                                                    # where the enlargement covers the least light
        near = cv2.blur(light.mean(-1), (2 * large, 2 * large), borderType=cv2.BORDER_REFLECT)
        v, u = np.mgrid[:h, :w]
        near[np.hypot(u - x, v - y) < 1.5 * (large + r) + gap] = np.inf
        near[:large + gap] = near[h - large - gap:] = np.inf
        near[:, :large + gap] = near[:, w - large - gap:] = np.inf
        if not np.isfinite(near).any():
            raise ValueError('no room for it beside the spot: take a smaller r= or zoom=')
        to = np.unravel_index(near.argmin(), near.shape)[::-1]
    u, v = (int(round(k)) for k in to)
    if min(u, v, w - 1 - u, h - 1 - v) < large:
        raise ValueError(f'the enlargement, {2 * large} px wide, does not lie whole in the picture at {(u, v)}')
    grid = np.arange(-large, large + 1, dtype=np.float32) / zoom
    shown = cv2.remap(light, np.tile(x + grid, (len(grid), 1)), np.tile(y + grid[:, None], (1, len(grid))), cv2.INTER_CUBIC)
    marks, out = np.zeros((h, w), np.float32), light.copy()
    there = _inside((h, w), u, v, large, square)
    tip = np.array([u - x, v - y], np.float64)
    far = float(np.hypot(*tip))
    start, end = (r + line) / far, 1 - (large + line) / far
    if square:                                                        # a ray leaves a square later than a circle
        side = far / np.abs(tip).max()
        start, end = (r + line) * side / far, 1 - (large + line) * side / far
    if end > start:
        a, b = (tuple(int(round(k * 8)) for k in np.array([x, y]) + tip * t) for t in (start, end))
        one = np.zeros((h, w), np.uint8)
        cv2.line(one, a, b, 255, line, cv2.LINE_AA, 3)
        marks = np.maximum(marks, one / np.float32(255))
    for m in (there, _inside((h, w), x, y, r, square)):
        marks = np.maximum(marks, np.clip(line / 2 + .5 - np.abs(m + line / 2), 0, 1))          # the rim lies outside of what is shown
    out = out + (ink * max(float(np.percentile(light, 99)), 1e-6) - out) * marks[..., None]
    box = np.s_[v - large:v + large + 1, u - large:u + large + 1]
    out[box] = np.where((there[box] >= 0)[..., None], np.maximum(shown, 0), out[box])
    marks[box] = np.where(there[box] >= 0, 1, marks[box])
    return {'light': out, 'marks': marks, 'shown at': [u, v], 'times': zoom, 'px round the spot': r}


SIZE = 600


def _made(seed=2):
    rng = np.random.default_rng(seed)
    light = (.1 * np.exp(cv2.GaussianBlur(rng.normal(size=(SIZE, SIZE)), (0, 0), 3) * 4)).astype(np.float32)[..., None] * np.float32([1, .8, .5])
    return light


def small():
    """What the enlargement shows is the place that its line points to, three times as large; every px outside the marks is untouched."""
    light, spot = _made(), (SIZE // 4, SIZE // 4)
    for square in (False, True):
        got = detail(light, spot, to=(SIZE * 3 // 4, SIZE * 2 // 3), zoom=3, square=square)
        out, (u, v), r = got['light'], got['shown at'], got['px round the spot']
        k = int(r * .6)
        seen = out[v - 3 * k:v + 3 * k + 1:3, u - 3 * k:u + 3 * k + 1:3]
        assert np.abs(seen - light[spot[1] - k:spot[1] + k + 1, spot[0] - k:spot[0] + k + 1]).max() < 1e-4
        assert (out[got['marks'] == 0] == light[got['marks'] == 0]).all() and .02 < got['marks'].mean() < .2
        ys, xs = np.nonzero((got['marks'] > .5) & (_inside(out.shape, u, v, r * 3 + 6, square) < 0) & (_inside(out.shape, *spot, r + 6, square) < 0))
        off = np.abs((xs - spot[0]) * (v - spot[1]) - (ys - spot[1]) * (u - spot[0])) / np.hypot(u - spot[0], v - spot[1])
        assert len(xs) > 40 and off.max() < 3                        # the line runs from the one to the other


def harm():
    """Where nothing is empty the enlargement covers a part of the subject."""
    light = _made()
    assert detail(light, (SIZE // 4, SIZE // 4))['marks'].mean() > .02
