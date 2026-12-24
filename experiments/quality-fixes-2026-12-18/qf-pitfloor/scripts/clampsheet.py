"""Where the last clamp wrote the pixel.   python -B clampsheet.py <tag>-<set> <place> <out.png> <half> <times>
Rows: today; the same fold without its last clamp (black where the sum is under zero, one gain); the least value of any plane at each px, as the clamp has it."""
import sys

import cv2
import numpy as np

import json
import sheet

f, place, out, half, times = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5])
D = 'G:/strehl-work/qf-pitfloor/stage/'
z, r = np.load(D + f + '.npz'), json.load(open(D + f + '.json'))
y, x = r['here'][place]
cut = lambda n: np.rot90(z[n][1, y - half:y + half, x - half + 1:x + half + 1])      # noqa: E731
a, b = cut('today'), cut('clamp off')
g = .5 / np.median(a)
d = a - b
print(place, 'today median %.1f DN; without the clamp: median %.1f, least %.1f, under zero %.2f of px; the clamp raised %.2f of px, by a median of %.1f DN, lowered %.2f' % (
    np.median(a), np.median(b), b.min(), (b < 0).mean(), (d > .5).mean(), np.median(d[d > .5]), (d < -.5).mean()))
m = np.where(d > .5, .5 / g, 0)
t = [sheet.tile(q, g, times, n) for n, q in (('today', a), ('no last clamp', b.clip(0)), ('px the clamp raised', m))]
cv2.imwrite(out, np.hstack(t))
