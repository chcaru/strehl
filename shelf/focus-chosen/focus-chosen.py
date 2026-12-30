"""Sharp where I want it, and the rest melting into its own blur: a few neighbouring shots alone, each at the share of a bell.

    got = focus_chosen(w, spot=(x, y))          # the shot that is sharpest there is the middle
    got = focus_chosen(w, plane=40, deep=6)     # or a shot by its number, and how many shots deep the sharp part is
    got['light'], got['plane']

From focus.wgsl of the weevil, a rule for an engine that is gone. The blur is the lens's own and none is drawn, so a hair that is out of focus
is as soft as in the shot. A mean of few shots has more noise than a merge. A whole photograph takes a rule: fold(w, rule=...) tells how.
"""
import cv2
import numpy as np


def _fine(v):
    g = np.asarray(v, np.float32)
    g = g[..., 1] if g.ndim == 3 else g
    return cv2.GaussianBlur(g, (0, 0), 1) - cv2.GaussianBlur(g, (0, 0), 3)


def focus_chosen(w, spot=None, plane=None, deep=1., near=20):
    """`spot`: (x, y) in pixels of this window, its middle if nothing is said. `plane`: a shot's number in place of it. `deep`: how many shots
    deep the bell is, to each side. `near`: how far round the spot it looks for the sharp shot, px."""
    n, (h, wide) = len(w.planes), w.shape
    if plane is None:
        x, y = (int(round(v)) for v in (spot or (wide // 2, h // 2)))
        if not (0 <= x < wide and 0 <= y < h):
            raise ValueError(f'the spot {(x, y)} lies outside of this window, which is {wide} x {h} px')
        box = np.s_[max(y - near, 0):y + near + 1, max(x - near, 0):x + near + 1]
        power = []
        for k in range(n):
            part = np.asarray(w.planes[k])[box]
            light = max(float(part[..., 1].mean()), 1.)
            power.append(float(_fine(part).std()) / light ** .5)     # by its own noise, so that a glint's glare does not win
        at = int(np.argmax(np.convolve(power, (.25, .5, .25), 'same') if n > 2 else power))
    else:
        if plane not in w.numbers:
            raise ValueError(f'this window has the shots {w.numbers[0]} to {w.numbers[-1]}, and not {plane}')
        at = list(w.numbers).index(plane)
    out, total = None, 0.
    for k in range(n):
        share = float(np.exp(-.5 * ((k - at) / max(deep, 1e-3)) ** 2))
        if share < .01:
            continue
        light = np.asarray(w.planes[k], np.float32)
        out = light * share if out is None else out + light * share
        total += share
    return {'light': out / total, 'plane': int(w.numbers[at]), 'shots': n}


def _window(seed=2, size=160, n=13):
    """A window whose upper half is sharp at a third of the way, and its lower half at two thirds."""
    import types
    rng = np.random.default_rng(seed)
    grain = np.exp(cv2.GaussianBlur(rng.normal(size=(size, size)), (0, 0), 1.6) * 1.2)
    sharp = (np.float32([300, 400, 200]) * grain[..., None]).astype(np.float32)
    soft = lambda r: cv2.GaussianBlur(sharp, (0, 0), r) if r > 0 else sharp
    upper = np.arange(size)[:, None, None] < size // 2
    planes = [np.where(upper, soft(.6 * abs(k - 4)), soft(.6 * abs(k - 8))).astype(np.float32) for k in range(n)]
    return types.SimpleNamespace(planes=planes, numbers=list(range(n)), shape=(size, size)), sharp


def small():
    """The half that was chosen keeps more than eight tenths of its drawing, the other has less than four; one shot alone comes back whole."""
    for seed in (2, 3, 4):
        w, sharp = _window(seed)
        mine, other = np.s_[20:60, 20:-20], np.s_[100:140, 20:-20]
        got = focus_chosen(w, spot=(80, 40))
        a, b = _fine(got['light']), _fine(sharp)
        share = lambda box: float((a[box] * b[box]).sum() / (b[box] ** 2).sum())
        assert abs(got['plane'] - 4) <= 1 and share(mine) > .8 and share(other) < .4, (got['plane'], share(mine), share(other))
        assert np.allclose(focus_chosen(w, plane=8, deep=.1)['light'], w.planes[8])


def harm():
    """Beside a blurred glint in front nothing helps: its disc stands in the chosen shots too, and covers what was sharp."""
    w, _ = _window()
    for k, p in enumerate(w.planes):
        cv2.circle(p, (80, 40), 4 + 2 * abs(k - 12), tuple(9000 / (1 + abs(k - 12)) ** 2 + p[40, 80].astype(float)), -1)
    got = focus_chosen(w, plane=4)['light']
    assert _fine(got)[30:50, 70:90].std() < .5 * _fine(_window()[1])[30:50, 70:90].std()
