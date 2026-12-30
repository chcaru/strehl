"""Counts bright glints with a thin outline of four straight sides round them: a fault of the merge, not a shape of the animal.

    got = square_count(light)
    got['squares'], got['glints'], got['places']          # places: x, y of each, in pixels of this picture

From detect.py of the lane that mended the glint layer. A pixel's height as a line is what it stands over the brighter of the pixels
2 before and 2 behind, as a share of itself. A glint is square when a box of 6 to 14 px round it has four sides that are lines, in one
colour. The measure is of ratios, so the exposure plays no part. Hold it beside the same count of the shot that is sharp there.
"""
import numpy as np
from scipy import ndimage as ndi

R, SIDES = 18, range(6, 15)


def _heights(v):
    return [np.clip((v - np.maximum(np.roll(v, 2, ax), np.roll(v, -2, ax))) / v, -.5, .5) for ax in (0, 1)]


def _body(top):
    """The usual light round a place: the middle value of 32 px blocks, the largest of nine."""
    h, w = (n // 32 * 32 for n in top.shape)
    b = np.median(top[:h, :w].reshape(h // 32, 32, w // 32, 32).swapaxes(1, 2).reshape(h // 32, w // 32, -1), -1)
    b = np.repeat(np.repeat(ndi.maximum_filter(b, 3), 32, 0), 32, 1)
    return np.pad(b, ((0, top.shape[0] - h), (0, top.shape[1] - w)), mode='edge')


def _best(across, down, full):
    """(score, y0, x0, y1, x1) of the best box round the middle of a crop; score 0 where none counts."""
    n = across.shape[0]

    def sums(a, axis):
        z = np.zeros((n, n + 1) if axis else (n + 1, n), np.float32)
        z[(slice(None), slice(1, None)) if axis else (slice(1, None),)] = np.cumsum(a, axis)
        return z
    ch, fh, cv, fv = sums(across, 1), sums(across > .03, 1), sums(down, 0), sums(down > .03, 0)
    best = (0., 0, 0, 0, 0)
    for wide in SIDES:
        for high in SIDES:
            y0, x0 = np.arange(R - high + 2, R)[:, None], np.arange(R - wide + 2, R)[None]
            y1, x1 = y0 + high - 1, x0 + wide - 1

            def least(h, v):
                return np.minimum.reduce([(h[y0, x1] - h[y0, x0 + 1]) / (wide - 2), (h[y1, x1] - h[y1, x0 + 1]) / (wide - 2),
                                          (v[y1, x0] - v[y0 + 1, x0]) / (high - 2), (v[y1, x1] - v[y0 + 1, x1]) / (high - 2)])
            s = np.where(least(fh, fv) >= full, least(ch, cv), 0)
            if s.max() > best[0]:
                i, j = np.unravel_index(s.argmax(), s.shape)
                best = float(s.max()), int(y0[i, 0]), int(x0[0, j]), int(y1[i, 0]), int(x1[0, j])
    return best


def square_count(light, times=8., high=.1, full=.75):
    """`times`: how many times brighter than its surroundings a glint is. `high`: how far each side stands out, as a share of its light.
    `full`: how much of each side has to be a line."""
    light = np.maximum(np.asarray(light, np.float32), 0)
    top = light.max(2)
    unit = max(float(np.median(top)), 1e-6)                                # the picture's own exposure is taken out
    v, top = np.sqrt(light / unit * .08 + .01), top / unit * .08
    body = np.maximum(_body(top), .01)
    peak = (top == ndi.maximum_filter(top, 9)) & (top >= times * body)
    peak[:R + 3] = peak[-R - 3:] = False
    peak[:, :R + 3] = peak[:, -R - 3:] = False
    places = []
    for y, x in zip(*np.nonzero(peak)):
        crop = v[y - R - 2:y + R + 3, x - R - 2:x + R + 3]
        if max(_best(*(a[2:-2, 2:-2] for a in _heights(crop[..., c])), full)[0] for c in range(3)) >= high:
            places.append([int(x), int(y)])
    return {'squares': len(places), 'glints': int(peak.sum()), 'places': places}


def _scene(kind, k=1., seed=1):
    rng = np.random.default_rng(seed)
    im = np.full((160, 160, 3), .08, np.float32) * np.float32([.8, 1, .9]) * (1 + rng.normal(0, .03, (160, 160, 3))).astype(np.float32)
    y, x = np.mgrid[:160, :160]
    im += (6 * np.exp(-((y - 80) ** 2 + (x - 80) ** 2) / 9.7))[..., None].astype(np.float32)
    far = np.maximum(np.abs(y - 80), np.abs(x - 80)) if kind == 'square' else np.abs(np.hypot(y - 80, x - 80))
    if kind != 'round':                                            # a pale line round it, and red taken out inside
        line, inside = (far == 4) if kind == 'square' else (np.abs(far - 7) < .6), far < 4
        im[line, 0] = np.minimum(im.max(2), 1)[line] + .9
        im[inside, 0] *= .2
    return im * k


def _many(squares, round_ones=200, seed=2, apart=52):
    """One picture of round glints with some square ones among them, at places by lot."""
    rng = np.random.default_rng(seed)
    side = int(np.ceil((squares + round_ones) ** .5))
    kinds = np.array([1] * squares + [0] * (side * side - squares))
    kinds[squares + round_ones:] = 2                                # no glint there
    rng.shuffle(kinds)
    tiles = {1: _scene('square', 1., seed), 0: _scene('round', 1., seed), 2: _scene('round', 1., seed)[:apart, :apart]}
    cut = slice(80 - apart // 2, 80 + apart // 2)
    rows = [np.concatenate([tiles[k] if k == 2 else tiles[k][cut, cut] for k in kinds[i * side:(i + 1) * side]], 1) for i in range(side)]
    return np.pad(np.concatenate(rows), ((30, 30), (30, 30), (0, 0)), mode='reflect')


def small(seeds=(2,)):
    """A glint with four sides counts, a round one and one with a round ring do not, whatever the exposure. And 0, 5 and 40 square
    ones among 200 round ones are counted to within one."""
    for seed in seeds:
        for k in (1., .05):
            assert square_count(_scene('square', k, seed))['squares'] == 1
            assert square_count(_scene('round', k, seed)) == {'squares': 0, 'glints': 1, 'places': []}
            assert square_count(_scene('ring', k, seed))['squares'] == 0
        for n in (0, 5, 40):
            got = square_count(_many(n, seed=seed))
            assert abs(got['squares'] - n) <= 1, (seed, n, got['squares'], got['glints'])


def harm():
    """Real straight hairs that cross round a glint are counted as a square."""
    im = _scene('round')
    im[77:84, 77:84, 0] *= .2
    for v in (76, 84):
        im[v, 60:100, 0] = im[60:100, v, 0] = 1.6
    assert square_count(im)['squares'] == 1
