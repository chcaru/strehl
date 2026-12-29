"""Two finished pictures of one subject under two lights, in one: the crossed light goes where the harsh one is greyed by glare or is dark.

    got = mix(light, crossed)            # light: the harsh or plain one, which the result starts from; crossed: the other, of the same framing
    got['light'], got['share']           # share: how much of the crossed one stands at each place

From mix.py of the Cyphogastra, the chosen picture of that beetle. Its first form dimmed hairs and pits: so where the harsh picture has fine
bright drawing that the crossed one lacks, the harsh one stays. The two have to lie on each other to a pixel: it looks, and moves by whole
pixels. For whole photographs with a kept history: mix(S, T, where) of the bench, which lies_on(S, T) places first.
"""
import cv2
import numpy as np


def _soft(a, r):
    return cv2.GaussianBlur(np.asarray(a, np.float32), (0, 0), float(r), borderType=cv2.BORDER_REFLECT)


def _way(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def _by_whole_px(a, b, most=12):
    """How far b has to be moved to lie on a, in whole pixels, by the drawing that both have."""
    fine = lambda v: (lambda g: g - _soft(g, 6))(np.log2(np.maximum(_soft(v.mean(-1), 1.5), 0) + 1e-3))
    (dx, dy), sure = cv2.phaseCorrelate(fine(b).astype(np.float64), fine(a).astype(np.float64), cv2.createHanningWindow(a.shape[1::-1], cv2.CV_64F))
    return (int(round(dx)), int(round(dy)), float(sure)) if max(abs(dx), abs(dy)) <= most else (0, 0, 0.)


def mix(light, crossed, wide=28, hairs=2.):
    """`wide`: over how many pixels a place is judged. `hairs`: how many times brighter than its surroundings fine drawing of the first
    picture has to be to stay, with none of it in the second."""
    a, b = (np.maximum(np.asarray(v, np.float32), 0) for v in (light, crossed))
    if a.shape != b.shape:
        raise ValueError(f'the two have to be of one framing and one size: {a.shape[1::-1]} and {b.shape[1::-1]}')
    dx, dy, sure = _by_whole_px(a, b)
    b = np.roll(b, (dy, dx), (0, 1))
    pa, pb = (np.stack([_soft(v[..., c], wide) for c in range(3)], -1) for v in (a, b))
    pure = lambda v: 1 - v.min(-1) / (v.max(-1) + .004)
    d, la = pure(pb) - pure(pa), pa.max(-1) / max(float(np.percentile(a, 99)), 1e-6)
    share = np.maximum.reduce([_way(d, .02, .22), 1 - _way(la, .02, .07), _way(d, -.03, .07) * (1 - _way(la, .08, .16))])
    share = _soft(share, wide / 2)
    na, nb = a.mean(-1), b.mean(-1)
    stands = lambda v: _soft(v, .7) / np.maximum(_soft(v, 5), 1e-5)
    keep = _soft(_way(stands(na), .75 * hairs, hairs) * (1 - _way(stands(nb), .75 * hairs, hairs)), 1.2)
    share = share * (1 - np.clip(2 * keep, 0, 1))
    return {'light': a + (b - a) * share[..., None], 'share': share.astype(np.float32), 'moved by': [dx, dy], 'how sure': round(sure, 2)}


SIZE = 400


def _pair(seed=2):
    """(The harsh picture, the crossed one three pixels aside, where the harsh one has glare.)"""
    rng = np.random.default_rng(seed)
    grain = np.exp(_soft(rng.normal(size=(SIZE, SIZE)), 1.4) * .8)[..., None]
    skin = np.float32([.3, .12, .04]) * grain
    glare = np.zeros((SIZE, SIZE), bool)
    glare[:, SIZE // 2:] = True
    harsh = skin + np.where(glare, .25, 0)[..., None] * (grain * .5 + .5)
    harsh[60:340, 299:301] = 1.5                                          # a hair that shows in the harsh light alone
    return harsh.astype(np.float32), np.roll(skin * .8, (0, 3), (0, 1)).astype(np.float32), glare


def small():
    """Glare gives way to the crossed picture, which is laid on the harsh one first; where there is none the harsh one stays, and a hair too."""
    for seed in (2, 3, 4):
        a, b, glare = _pair(seed)
        got = mix(a, b)
        assert got['moved by'] == [-3, 0], got['moved by']
        there, not_there = np.s_[40:360, 320:370], np.s_[40:360, 20:120]
        truth = np.roll(b, -3, 1)
        assert np.abs(got['light'][there] - truth[there]).mean() < .1 * np.abs(a[there] - truth[there]).mean()
        assert np.abs(got['light'][not_there] - a[not_there]).mean() < .1 * a[not_there].mean()
        assert got['light'][100:300, 299:301].mean() > .7 * a[100:300, 299:301].mean()


def harm():
    """Real grey skin looks like glare to it, and takes the crossed picture's light though nothing was wrong."""
    a, b, _ = _pair()
    grey = a.copy()
    grey[:, :200] = grey[:, :200].mean(-1, keepdims=True)
    assert mix(grey, b)['share'][40:360, 40:160].mean() > .5
