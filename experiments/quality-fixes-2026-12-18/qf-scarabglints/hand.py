"""Places where the mask is held back by hand, on the green scarab only: x, y of the upright master, the radius in px, the share of the one-exposure merge
that stays, and why. The rest is the cure. The rule sees two masters and cannot find such a place: it needs the shots (see floor.py)."""
import numpy as np

HELD = [(3240, 2706, 6, .7, 'pink: the one-exposure merge undershoots beside a green rim, and the last clamp holds its green alone')]


def less(m, x, y, held=HELD):
    """The mask with these places held back, with a soft edge of 4 px. x, y: the upright place of each px of m, as two arrays that fit it."""
    for X, Y, r, share, _ in held:
        m = m * (share + (1 - share) * np.clip((np.hypot(x - X, y - Y) - r) / 4 + .5, 0, 1)).astype(m.dtype)
    return m
