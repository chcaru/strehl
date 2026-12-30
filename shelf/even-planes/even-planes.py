"""Scratches on a black shell, lost in the glare of a bright ridge beside them: every shot is evened by its own light before they are mixed.

    got = even_planes(w)
    got['light']

From even.wgsl of the black jewel beetle, a rule for an engine that is gone. A blurred glint lays its glare over the shots far from it, and in
them alone. Divided by its own wide light no shot outshines another, so the one that holds the scratch gives it. Then the wide light of the
merge is put back. The haze switch of the engine does nearly as well, and for a whole photograph: use('haze').
"""
import cv2
import numpy as np


def _soft(a, r):
    return cv2.GaussianBlur(np.asarray(a, np.float32), (0, 0), float(r), borderType=cv2.BORDER_REFLECT)


def even_planes(w, wide=12, least=30., power=3., dark=20.):
    """`wide`: over how many pixels a shot is evened. `least`: DN that are added to a shot's own light first, so that noise on black is not made
    large. `power`: how much more the sharper shot counts. `dark`: under so many DN of the merge the ground stays as it is."""
    top = np.asarray(w.whole, np.float32)
    total, weight = np.zeros_like(top), np.zeros(top.shape[:2], np.float32)
    for k in range(len(w.planes)):
        light = np.asarray(w.planes[k], np.float32)
        own = np.maximum(_soft(light.mean(-1), wide), 0) + least
        even = light / own[..., None]
        g = even[..., 1]
        fine = _soft((_soft(g, .8) - _soft(g, 3)) ** 2, 4) * own              # over the noise that such light has
        share = (fine + 1e-9) ** power
        total += even * share[..., None]
        weight += share
    even = total / np.maximum(weight, 1e-30)[..., None]
    n = top.mean(-1)
    base = _soft(n, wide)
    even *= ((base + least) / np.maximum(_soft(even.mean(-1), wide), 1e-6) / (base + least) * base)[..., None]
    share = np.clip(_soft(n, 3) / dark - 1, 0, 1)[..., None]                    # the black ground is left alone: the first form stained it
    return {'light': top + (even - top) * share, 'evened': share[..., 0]}


def _window(seed=2, size=160, glare=7000., n=9):
    """A dark shell with scratches, sharp in shot 2; a bright ridge, sharp in shot 3, that throws its blur over it in the shots far off."""
    import types
    rng = np.random.default_rng(seed)
    shell = np.full((size, size), 60, np.float32) * np.exp(_soft(rng.normal(size=(size, size)), 1.2) * .3)
    for x in range(20, size - 50, 18):
        cv2.line(shell, (x, 20), (x + 14, size - 20), 150, 2)
    ridge = np.zeros((size, size), np.float32)
    ridge[:, size - 26:size - 14] = glare
    planes = []
    for k in range(n):
        a = _soft(shell, .8 * abs(k - 2)) if k != 2 else shell
        b = _soft(ridge, 8. * abs(k - 3)) if k != 3 else ridge
        planes.append(((a + b)[..., None] * np.float32([.8, 1, .7]) + rng.normal(0, 3, (size, size, 3))).astype(np.float32))
    share = [float(_soft(p[..., 1], 1)[:, size // 2:].std()) for p in planes]
    whole = np.mean(planes, 0, dtype=np.float32) if glare else planes[2]
    return types.SimpleNamespace(planes=planes, numbers=list(range(n)), shape=(size, size), whole=whole), shell, share


def _contrast(light, shell):
    """How much of the scratches a picture holds, against its own light there."""
    box = np.s_[24:-24, 24:90]
    fine = lambda v: _soft(v, .8) - _soft(v, 5)
    a, b = light.mean(-1) if light.ndim == 3 else light, shell
    return float((fine(a)[box] * fine(b)[box]).sum() / (fine(b)[box] ** 2).sum() * b[box].mean() / a[box].mean())


def small():
    """Beside the glare of a ridge the scratches stand out twice as strongly or more; without a glare they stay as they are to a tenth."""
    for seed in (2, 3, 4):
        w, shell, _ = _window(seed)
        before, after = (_contrast(v, shell) for v in (w.whole, even_planes(w)['light']))
        assert after > 2 * before > 0, (before, after)
        w, shell, _ = _window(seed, glare=0.)
        before, after = (_contrast(v, shell) for v in (w.whole, even_planes(w)['light']))
        assert abs(after / before - 1) < .1, (before, after)


def harm():
    """Where one shot holds all the light of a soft thing, its true soft slope is taken for glare and flattened."""
    import types
    y, x = np.mgrid[:160, :160].astype(np.float32)
    lamp = (3000 * np.exp(-((x - 80) ** 2 + (y - 80) ** 2) / 2 / 6 ** 2) + 40)[..., None] * np.ones(3, np.float32)
    w = types.SimpleNamespace(planes=[_soft(lamp, 6 * (2 - k) + .1) if k < 2 else lamp for k in range(3)], numbers=[0, 1, 2], shape=lamp.shape[:2], whole=lamp)
    out = even_planes(w)['light']
    assert out[80, 80].mean() < .98 * lamp[80, 80].mean()
