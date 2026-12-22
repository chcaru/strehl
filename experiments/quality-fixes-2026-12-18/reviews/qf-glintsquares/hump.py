"""desaturate() of highlight.rs on a blue glint whose blue climbs to its ceiling: python hump.py <ceiling blue> <top>"""
import sys
import numpy as np
from rl import OUT_FROM_CAM as M
C, top, knee = float(sys.argv[1]), float(sys.argv[2]), .6
u = np.linspace(.3, 1, 141); best = []
for g in (.05, .1, .2, .3):                      # green and red as a share of blue
    v = np.stack([g * .5 * u * C, g * u * C, u * C], -1)
    x = np.clip((u - knee) / (top - knee), 0, 1); t = x * x * (3 - 2 * x)
    n = (v @ M.T) @ [.2126, .7152, .0722]
    o = v + t[:, None] * (n[:, None] - v)
    i = o[:, 2].argmax(); print('green %.2f x blue: camera blue rises to %.3f at u %.2f, then falls to %.3f, neutral, at u %.2f and over' % (g, o[i, 2], u[i], o[-1, 2], top))
