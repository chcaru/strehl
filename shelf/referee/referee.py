"""How much of the captured grain is still in the merge: every cell of the place is held against the shot that is sharp there.

    got = referee(w)                     # w: an opened window. The merge that the photograph has is judged
    got = referee(w, light)              # or another merge of the same place, as fold(w, ...).light
    got['held']                          # 1: all of the sharp shot's fine drawing is there, 0: none of it
    got['map']                           # the same for each cell; 0 as well where no shot was found to be sharp

From the referee of the pit floors, which had one beetle's numbers in it. What it measures is texture(w, light) of the bench: the strength
of the fine drawing times how far it is the same drawing. For one patch, or to name the plane, ask texture itself.
"""
import numpy as np


def referee(w, light=None, cell=24):
    """`light`: a merge of this place in the camera's own colours; without it the one that the photograph has. `cell`: px."""
    from bench import texture
    t = texture(w, w.whole if light is None else light, cell=cell)
    held = np.clip(t.strength * t.alike, 0, 2)
    if not t.sure.any():
        return {'nothing': 'in no cell is one shot surely the sharp one', 'cells': int(t.sure.size)}
    here = np.repeat(np.repeat(np.where(t.sure, held, 0), cell, 0), cell, 1)
    return {'held': round(float(np.median(held[t.sure])), 3), 'cells that hold under a half': int((held[t.sure] < .5).sum()),
            'cells judged': int(t.sure.sum()), 'cells': int(t.sure.size), 'map': here.astype(np.float32)}


def _window(seed=2, size=192, n=9):
    """(A window as `referee` sees one, its sharp drawing, the same without its grain.) Plane 4 is sharp, the others are blurred."""
    import types

    import cv2
    rng = np.random.default_rng(seed)
    grain = np.exp(cv2.GaussianBlur(rng.normal(size=(size, size)), (0, 0), 1.6) * 1.2)
    sharp = (np.float32([300, 400, 200]) * grain[..., None]).astype(np.float32)
    planes = [cv2.GaussianBlur(sharp, (0, 0), 1.3 * abs(k - 4)) if k != 4 else sharp for k in range(n)]
    planes = [p + rng.normal(0, 1, p.shape).astype(np.float32) for p in planes]
    w = types.SimpleNamespace(planes=planes, numbers=list(range(n)), shape=(size, size), whole=sharp, where=lambda i, j: (j, i))
    return w, sharp, cv2.GaussianBlur(sharp, (0, 0), 8)


def small():
    """None, a quarter, a half, three quarters and all of the grain come out in this order; two equal merges read the same."""
    for seed in (2, 3):
        w, sharp, bare = _window(seed)
        held = [referee(w, bare + k * (sharp - bare))['held'] for k in (0, .25, .5, .75, 1)]
        assert all(a < b for a, b in zip(held, held[1:])) and held[0] < .1 and held[4] > .9, held
        assert referee(w, sharp.copy())['held'] == referee(w, sharp)['held']


def harm():
    """A merge that was only sharpened gets more than full marks, and a copy of one plane gets full ones."""
    import cv2
    w, sharp, _ = _window()
    more = sharp + (sharp - cv2.GaussianBlur(sharp, (0, 0), 1.5))
    assert referee(w, more)['held'] > 1.15 and referee(w, w.planes[4])['held'] > .9
