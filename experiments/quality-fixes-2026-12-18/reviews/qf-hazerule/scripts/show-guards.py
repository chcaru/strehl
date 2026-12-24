"""The patches in the replay: default, the rule's slots, the slots with a contrast floor of 4 %, one plane as the fold took it in.   python -B show-guards.py <out png>      light

Green before restoration, half size, doubled; 150 replay px (300 picture px) round each place; white 400 DN, gamma 1/2.2 in every cell."""
import sys

import cv2
import numpy as np

import st as T
from st import S

O = str(T.G / 'out') + '/guardf-st0-'
x0, y0, w, h = S.RECTS['st'][0]
rows = [np.load(O + n + '.npy', mmap_mode='r') for n in ('default', 'slots', 'slots,_floor_0.04')]
last = S.notes('st')[1]
cols = []
for X, Y, k in ((4431, 3248, 114), (6559, 3552, 97), (5775, 2576, 103), (4239, 3088, 114)):
    x, y = min(X // 2 - x0 - 75, w - 150), Y // 2 - y0 - 75
    v = [r[y:y + 150, x:x + 150] for r in (*rows, S.green(S.frame('st', 0, k, last)[:12]))]
    print('%d,%d origin %d,%d size 300, plane %d; mean green of the rows %s DN' % (X, Y, 2 * (x + x0), 2 * (y + y0), k, [round(float(q.mean()), 1) for q in v]))
    cols.append(np.vstack([np.pad(cv2.resize((np.clip(q / 400, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8), (300, 300), interpolation=cv2.INTER_NEAREST), ((0, 4), (0, 4)), constant_values=255) for q in v]))
cv2.imwrite(sys.argv[1], np.hstack(cols))
