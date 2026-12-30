"""Which specks on a shiny shell are dirt? Two passes under two lights tell: dirt is matte and pale in both, a glint goes when the light is crossed.

    got = crumbs_two_lights(light, crossed)       # light: the plain pass, crossed: the other, of the same framing
    got['crumbs']                                 # (x, y, radius) each: what dust-list and the bench's cover() take
    got['mask'], got['glints']

From dust.py of the Cyphogastra. About three marks of four were dirt there; the orange skin of the seam was taken with them, so look at each before
it is covered. crumbs(S) of the bench finds places in one picture alone.
"""
import cv2
import numpy as np


def _soft(a, r):
    return cv2.GaussianBlur(np.asarray(a, np.float32), (0, 0), float(r), borderType=cv2.BORDER_REFLECT)


def _stands(v, wide):
    """How many stops a place stands over the skin round it."""
    n = np.maximum(_soft(v.mean(-1), 1), 0) + 1e-3
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * wide + 1,) * 2)
    return np.log2(n / np.maximum(cv2.morphologyEx(n, cv2.MORPH_OPEN, k), 1e-6))


def crumbs_two_lights(light, crossed, over=.8, grey=.55, least=6, largest=14):
    """`over`: how many stops a speck stands over its skin, in both. `grey`: how much colour it may have, 0 none and 1 all. `least`: its pixels,
    `largest`: its radius in pixels."""
    a, b = (np.maximum(np.asarray(v, np.float32), 0) for v in (light, crossed))
    if a.shape != b.shape:
        raise ValueError(f'the two passes have to be of one framing and one size: {a.shape[1::-1]} and {b.shape[1::-1]}')
    sa, sb = _stands(a, largest), _stands(b, largest)
    fine = np.stack([_soft(b[..., c], 1) for c in range(3)], -1)
    pale = 1 - fine.min(-1) / np.maximum(fine.max(-1), 1e-6) < grey
    both = ((sb > over) & (sa > over / 2) & pale).astype(np.uint8)
    n, which, about, mid = cv2.connectedComponentsWithStats(both, connectivity=8)
    good = (about[:, 4] >= least) & (about[:, 2:4].max(1) <= 2 * largest + 1)
    good[0] = False
    places = [(int(round(mid[k][0])), int(round(mid[k][1])), int(np.ceil(about[k, 2:4].max() / 2)) + 2) for k in np.nonzero(good)[0]]
    glints = cv2.connectedComponents(((sa > over) & (sb < over / 2)).astype(np.uint8))[0] - 1
    out = {'crumbs': places, 'how many': len(places), 'glints': int(glints), 'mask': good[which].astype(np.float32)}
    return out | ({} if places else {'nothing': 'no speck stands out in both lights'})


SIZE = 400


def _pair(seed=2):
    """(Plain, crossed, where twelve crumbs are, where twelve glints are.)"""
    rng = np.random.default_rng(seed)
    grain = np.exp(_soft(rng.normal(size=(SIZE, SIZE)), 1.4) * .5)[..., None]
    a, b = np.float32([.05, .04, .02]) * grain, np.float32([.04, .03, .012]) * grain
    dirt, glint = np.zeros((2, SIZE, SIZE), np.uint8)
    for k, p in enumerate(rng.permutation(36)[:24]):
        at = 35 + 65 * int(p % 6), 35 + 65 * int(p // 6)
        cv2.circle(dirt if k < 12 else glint, at, 3 + k % 4, 1, -1)
    a[dirt > 0], b[dirt > 0], a[glint > 0] = (.35, .33, .28), (.25, .23, .2), (.9, .85, .8)
    return a.astype(np.float32), b.astype(np.float32), dirt, glint


def small():
    """Of twelve crumbs and twelve glints eleven or more crumbs are named, and one glint at most."""
    for seed in (2, 3, 4):
        a, b, dirt, glint = _pair(seed)
        got = crumbs_two_lights(a, b)
        on = [(dirt[y, x], glint[y, x]) for x, y, _ in got['crumbs']]
        assert sum(d for d, _ in on) >= 11 and sum(g for _, g in on) <= 1 and len(on) <= 13, (len(on), on)
        assert got['glints'] >= 11


def harm():
    """A pale scale or a wax spot of the animal itself is matte in both lights, and is called dirt."""
    a, b, _, _ = _pair()
    for v in (a, b):
        cv2.circle(v, (68, 68), 6, (.3, .28, .24), -1)
    assert any(abs(x - 68) < 4 and abs(y - 68) < 4 for x, y, _ in crumbs_two_lights(a, b)['crumbs'])
