"""Line A, second half: the 22 lines on the dragonfly that the reader of the first round chose by eye, each wiped over 30 px as he wiped them (light carried across
from 7 px on both sides). How many are named, and where do they stand in the list? No card.    python -B lines.py dragonfly"""
from setup import *                                                             # noqa: F403
import cv2
from scipy.ndimage import map_coordinates

LINES = [(2243, 4290, 2240, 4345), (2225, 4165, 2231, 4185), (2260, 4017, 2330, 4037), (2370, 4062, 2440, 4073), (2250, 4103, 2310, 4120), (2360, 4134, 2420, 4145),
         (2250, 4187, 2310, 4207), (2330, 4213, 2390, 4221), (2190, 4252, 2240, 4275), (2095, 4277, 2160, 4275), (2110, 3970, 2150, 3990), (2822, 4420, 2814, 4500),
         (2810, 4690, 2840, 4695), (2760, 4407, 2850, 4402), (2880, 4495, 2980, 4480), (2745, 4606, 2870, 4616), (2885, 4665, 2980, 4655), (3045, 4660, 3065, 4662),
         (2760, 4708, 2860, 4710), (2874, 4340, 2874, 4395), (3010, 4750, 3070, 4728), (2975, 4568, 3060, 4555)]
w = opened('dragonfly', 500)
whole, (x0, y0) = np.asarray(w.whole).copy(), w.where(0, 0)


def wiped(light, lines):
    out = light.copy()
    for a, b, c, d in lines:
        n = np.hypot(c - a, d - b)
        u, q = np.array([c - a, d - b]) / n, np.array([b - d, c - a]) / n
        mx, my = (a + c) / 2 - x0, (b + d) / 2 - y0
        s = np.s_[int(my) - 24:int(my) + 25, int(mx) - 24:int(mx) + 25]
        i, j = np.mgrid[s]
        along, across = (j - mx) * u[0] + (i - my) * u[1], (j - mx) * q[0] + (i - my) * q[1]
        m = np.clip(5 - np.abs(across), 0, 1) * np.clip(16 - np.abs(along), 0, 1)
        t = np.clip((across + 7) / 14, 0, 1)[..., None]
        side = lambda e: np.stack([map_coordinates(cv2.GaussianBlur(light[..., k], (0, 0), 1.), [my + along * u[1] + e * q[1], mx + along * u[0] + e * q[0]], order=1)
                                   for k in range(3)], -1)
        out[s] += m[..., None] * (side(-7) * (1 - t) + side(7) * t - light[s])
    return out


def stands(g):
    """Where each line stands in the whole list, None where it is not named."""
    return [next((k for k, p in enumerate(g.all) if np.hypot(p.x - (a + c) / 2, p.y - (b + d) / 2) <= p.r), None) for a, b, c, d in LINES]


before = lost(w, at='grid')
g = lost(w, at='grid', master=wiped(whole, LINES))
s, t = stands(before), stands(g)
print(f'{sum(v is not None for v in s)} of {len(LINES)} lines named before, in a list of {len(before.all)}')
print(f'{sum(v is not None for v in t)} of {len(LINES)} named once they are wiped, in a list of {len(g.all)}; not soft: '
      f'{sum(v is not None and g.all[v].crisp >= .12 for v in t)}; among the first hundred: {sum(v is not None and v < 100 for v in t)}')
print('where they stand:', t)
print('how crisp:', [None if v is None else g.all[v].crisp for v in t])
print(g)
