"""Places where the mask is held back by hand, on the green scarab only: x, y of the upright master, the radius in px, the share of the one-exposure merge
that stays, and why. The rest is the cure. The rule sees two masters and cannot find such a place: the first needs the shots (see floor.py), the others were found when the
pieces of the trial were looked at one by one (judge-sheets.py, doubts.py, spots.py)."""
import numpy as np

FLAT, PALE, DARK = ('the one-exposure merge is flat here, and the cure holds drawing', 'a pale scale that the one-exposure merge makes darker, bluer and smoother',
                    'violet or dark px beside a glint: the one-exposure merge undershoots, and the cure has no such px')
HELD = [(3240, 2706, 6, .7, 'pink: the one-exposure merge undershoots beside a green rim, and the last clamp holds its green alone'),
        (1932, 7999, 20, 0, 'red px at the lower end of the blue band, where the cure hardly has any'),
        *[(x, y, r, 0, FLAT) for x, y, r in ((3508, 3706, 13), (3315, 4447, 9), (3285, 3884, 9), (3325, 4985, 12), (5065, 5845, 12))],
        *[(x, y, r, 0, PALE) for x, y, r in ((3145, 3481, 12), (3010, 3195, 10), (3515, 4604, 12), (2993, 4754, 8), (3480, 4797, 9))],
        *[(x, y, r, .3, DARK) for x, y, r in ((3106, 3941, 5), (3265, 4868, 6), (3109, 4357, 2), (3185, 4567, 3), (2688, 4377, 4), (3109, 3904, 3), (3257, 4860, 3), (2996, 5150, 3), (2900, 4723, 4),
                                              (3371, 4538, 3), (3028, 3211, 3), (2703, 5590, 2), (2976, 5026, 2), (2763, 5443, 2), (3241, 3971, 2), (2150, 4934, 2), (3536, 3244, 2), (3346, 4391, 3), (2792, 4752, 3))],
        *[(x, y, r, .3, DARK + '; found in the finished light, finished-faults.py') for x, y, r in ((3257, 4913, 4), (2351, 4111, 4), (3103, 4351, 3), (3115, 4361, 3), (3306, 3558, 4), (2889, 3205, 4),
                                                                                                (2742, 3398, 3), (2614, 3030, 3), (2446, 4039, 3))]]


def less(m, x, y, held=HELD):
    """The mask with these places held back, with a soft edge of 4 px. x, y: the upright place of each px of m, as two arrays that fit it."""
    for X, Y, r, share, _ in held:
        m = m * (share + (1 - share) * np.clip((np.hypot(x - X, y - Y) - r) / 4 + .5, 0, 1)).astype(m.dtype)
    return m
