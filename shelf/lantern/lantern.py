"""Light from behind or below, by depth: what lies deep in the stack is lit, what lies near the lens is not. A WARNING stands on its card.

    got = lantern(w, lift=4.)
    got['light'], got['how deep']

From lantern.wgsl of the Cyphogastra. There the deep shots themselves were made brighter, their blurred glints with them, and the legs got a
halo and turned red. Here each place is lit by the depth at which it is sharp, and no blur is lit for itself. It stays a drawn light: the
subject never stood in it. Look at a dark leg against the ground first.
"""
import cv2
import numpy as np


def _soft(a, r):
    return cv2.GaussianBlur(np.asarray(a, np.float32), (0, 0), float(r), borderType=cv2.BORDER_REFLECT)


def lantern(w, lift=4., near=.45, far=.75, flip=False, soft=6):
    """`lift`: how many times brighter the deepest is. `near`, `far`: between which shares of the way through the shots the light comes on.
    `flip`: from the other end, for a stack that was shot from the back to the front. `soft`: over how many px the depth is evened."""
    top, n = np.asarray(w.whole, np.float32), len(w.planes)
    total, weight = np.zeros(top.shape[:2], np.float32), np.full(top.shape[:2], 1e-12, np.float32)
    for k in range(n):
        g = np.asarray(w.planes[k], np.float32)[..., 1]
        fine = _soft((_soft(g, .8) - _soft(g, 3)) ** 2, 3) / np.maximum(_soft(g, 8), 20)
        share = fine ** 3
        total += share * k
        weight += share
    deep = _soft(total, soft) / _soft(weight, soft) / max(n - 1, 1)
    deep = 1 - deep if flip else deep
    t = np.clip((deep - near) / (far - near), 0, 1)
    gain = 1 + (lift - 1) * t * t * (3 - 2 * t)
    return {'light': top * gain[..., None], 'how deep': deep}


def _window(seed=2, size=160, n=11):
    """A near thing at the left and a deep one at the right, both of the same skin."""
    import types
    rng = np.random.default_rng(seed)
    grain = np.exp(_soft(rng.normal(size=(size, size)), 1.6) * 1.2)
    sharp = (np.float32([300, 400, 200]) * grain[..., None]).astype(np.float32)
    left = np.arange(size)[None, :, None] < size // 2
    planes = [np.where(left, _soft(sharp, .9 * abs(k - 1) + .1), _soft(sharp, .9 * abs(k - 9) + .1)).astype(np.float32) for k in range(n)]
    return types.SimpleNamespace(planes=planes, numbers=list(range(n)), shape=(size, size), whole=sharp)


def small():
    """The deep one of two alike things is lit three times or more, and the near one keeps its light to a tenth."""
    for seed in (2, 3, 4):
        w = _window(seed)
        got = lantern(w)['light']
        share = lambda box: float(got[box].mean() / w.whole[box].mean())
        assert share(np.s_[:, :60]) < 1.1 and share(np.s_[:, 100:]) > 3, (share(np.s_[:, :60]), share(np.s_[:, 100:]))
        turned = lantern(w, flip=True)['light']
        assert turned[:, :60].mean() > 3 * w.whole[:, :60].mean()


def harm():
    """Beside a near leg the light stops short: the deep skin within some pixels of it stays dark, as in a halo turned round."""
    w = _window()
    got = lantern(w)['light'] / np.maximum(w.whole, 1e-6)
    assert got[:, 82:86].mean() < .8 * got[:, 120:].mean()
