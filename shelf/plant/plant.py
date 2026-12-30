"""If a hair or a speck were here, would I have seen it? The least that stands out of the grain of this very picture, place by place.

    got = plant(light)
    got['hair'], got['speck']            # the least one that stands out five times over the grain, as a share of the light there
    got['hair map'], got['speck map']    # the same for each pixel: pale is where even a strong one would be lost

From plant.py of the Cyphogastra, which hid faults for a person to find. Here a program looks: a line and a dot are laid over each pixel, and
what the grain alone answers says how strong a real one has to be. Then it hides some, and says how many it found again. To hide faults
from a person in a whole finished picture: look(S, at='all', plant=24).
"""
import cv2
import numpy as np

LONG, WIDE, DOT, SURE = 31, 1.2, 1.6, 5.


def _shapes():
    """A line in eight directions and a dot, each with no light in sum and an answer of 1 to one of strength 1."""
    y, x = np.mgrid[-24:25, -24:25].astype(np.float32)
    out = []
    for turn in np.arange(8) * np.pi / 8:
        along, off = x * np.cos(turn) + y * np.sin(turn), -x * np.sin(turn) + y * np.cos(turn)
        ends = np.clip(LONG / 2 - np.abs(along) + .5, 0, 1)
        out.append((np.exp(-off ** 2 / 2 / WIDE ** 2) * ends, np.exp(-off ** 2 / 2 / (4 * WIDE) ** 2) * ends))
    far = x ** 2 + y ** 2
    out.append((np.exp(-far / 2 / DOT ** 2), np.exp(-far / 2 / (3 * DOT) ** 2)))
    shapes = []
    for it, round_it in out:
        k = it / it.sum() - round_it / round_it.sum()
        shapes.append((it, (k / (k * it).sum()).astype(np.float32)))
    return shapes


def _answers(n):
    """What each shape answers at each pixel, and how far the grain alone makes it stray there."""
    base = cv2.GaussianBlur(n, (0, 0), 12, borderType=cv2.BORDER_REFLECT)
    flat = n / np.maximum(base, 1e-6)
    got = []
    for it, k in _shapes():
        a = cv2.filter2D(flat, -1, k, borderType=cv2.BORDER_REFLECT)
        small = cv2.resize(np.abs(a), None, fx=.25, fy=.25, interpolation=cv2.INTER_NEAREST)
        near = cv2.medianBlur(np.clip(small * 1000, 0, 65535).astype(np.uint16), 5)           # the middle value, twice, over some 60 px
        near = cv2.GaussianBlur(near.astype(np.float32), (0, 0), 5, borderType=cv2.BORDER_REFLECT) / 1000
        got.append((a, 1.4826 * cv2.resize(near, a.shape[::-1], interpolation=cv2.INTER_LINEAR) + 1e-6))
    return got, base


def _found(n, y, x, kind):
    got, _ = _answers(n)
    some = got[:8] if kind == 'hair' else got[8:]
    part = np.s_[max(y - 2, 0):y + 3, max(x - 2, 0):x + 3]
    return max(float((a / s)[part].max()) for a, s in some) > SURE


def plant(light, tries=10, seed=0):
    """`tries`: how many hairs and how many specks are hidden and looked for."""
    n = np.maximum(np.asarray(light, np.float32).mean(-1), 0)
    got, base = _answers(n)
    hair, speck = SURE * np.min([s for _, s in got[:8]], 0), SURE * got[8][1]
    rng, shapes, told = np.random.default_rng(seed), _shapes(), {}
    lit = base > .1 * np.median(base)
    lit[:30] = lit[-30:] = False
    lit[:, :30] = lit[:, -30:] = False
    ys, xs = np.nonzero(lit)
    if not len(ys):
        return {'nothing': 'no lit skin here, or a picture under 61 px'}
    planted = n.copy()
    for times, name in ((3., 'found again, three times as strong'), (1 / 3, 'found, a third as strong')):
        for kind, least in (('hair', hair), ('speck', speck)):
            found = 0
            for i in rng.integers(len(ys), size=tries):
                y, x = int(ys[i]), int(xs[i])
                it = shapes[int(rng.integers(8)) if kind == 'hair' else 8][0]
                box = np.s_[y - 24:y + 25, x - 24:x + 25]
                m = (slice(24 - min(y, 24), 24 + min(n.shape[0] - y, 25)), slice(24 - min(x, 24), 24 + min(n.shape[1] - x, 25)))
                box = np.s_[max(y - 24, 0):y + 25, max(x - 24, 0):x + 25]
                wide = np.s_[max(y - 120, 0):y + 121, max(x - 120, 0):x + 121]
                one = n.copy()
                one[box] += times * least[y, x] * base[y, x] * it[m]
                found += _found(one[wide], y - max(y - 120, 0), x - max(x - 120, 0), kind)
                if times > 1:
                    planted[box] = one[box]
            told[f'{kind}s {name}'] = f'{found} of {tries}'
    return {'hair': round(float(np.median(hair[lit])), 3), 'speck': round(float(np.median(speck[lit])), 3), **told,
            'hair map': np.clip(hair, 0, 2), 'speck map': np.clip(speck, 0, 2), 'with them planted': np.repeat(planted[..., None], 3, 2)}


def _made(grain, seed=2, size=360):
    rng = np.random.default_rng(seed)
    return (.05 * np.exp(cv2.GaussianBlur(rng.normal(size=(size, size)), (0, 0), 1.1) * grain)).astype(np.float32)[..., None] * np.ones(3, np.float32)


def small():
    """The rougher the skin, the stronger a hair has to be, five in order; the strong ones are found and the weak ones are not."""
    got = [plant(_made(g)) for g in (.1, .2, .4, .7, 1.)]
    for what in ('hair', 'speck'):
        least = [g[what] for g in got]
        assert all(a < b for a, b in zip(least, least[1:])), least
    for g in got:
        for k, v in g.items():
            if 'three times' in k:
                assert int(v.split()[0]) >= 9, (k, v)
            if 'a third' in k:
                assert int(v.split()[0]) <= 2, (k, v)
    assert plant(_made(.4))['hair'] == plant(_made(.4))['hair']


def harm():
    """A real net of hairs counts as grain, so it says that a speck between them would be lost, though an eye would see it."""
    bare, hairy = _made(.1), _made(.1)
    hairy[::9] *= 3
    assert plant(hairy)['speck'] > 2 * plant(bare)['speck']
