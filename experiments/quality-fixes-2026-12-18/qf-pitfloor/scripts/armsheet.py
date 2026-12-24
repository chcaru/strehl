"""Crops of the replay's arms, upright, one gain.   python -B armsheet.py <tag>-<set> <place> <out.png> <half> <times> <arm,arm,...|all> [g]     g: green alone
The right plane, from the RAWs where sheet.py has all its shots, else its green, comes last."""
import json
import sys

import cv2
import numpy as np

import look
import raws
import sheet

f, place, out, half, times, arms = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]), sys.argv[6]
grey = len(sys.argv) > 7
D = 'G:/strehl-work/qf-pitfloor/stage/'
z, r = np.load(D + f + '.npz'), json.load(open(D + f + '.json'))
y, x = r['here'][place]
names = z.files if arms == 'all' else arms.split(',')
v = {n: np.rot90(z[n][:, y - half:y + half, x - half + 1:x + half + 1], axes=(1, 2)).transpose(1, 2, 0) for n in names}
c = np.s_[half - 20:half + 20, half - 20:half + 20]
lit = lambda q: np.median(q[c][..., 1])      # noqa: E731
a = f[:2]
S = raws.Stack(a)
b = r['best'][place]
p = sheet.plane_green(S, a, b, place, half) * sheet.FULL
v = {n: (q[..., 1] if grey else (q * sheet.WB) @ sheet.M.T) for n, q in v.items()}
if grey:
    v['plane %d' % b] = p
g = .5 / lit(z['truth all'][:, y - half:y + half, x - half + 1:x + half + 1].transpose(1, 2, 0)) if 'truth all' in z.files else .5 / np.median(p[c])
t = [sheet.tile(q, g, times, n) for n, q in v.items()]
cols = min(len(t), 1800 // t[0].shape[1])
while len(t) % cols:
    t.append(np.zeros_like(t[0]))
cv2.imwrite(out, np.vstack([np.hstack(t[i:i + cols]) for i in range(0, len(t), cols)]))
