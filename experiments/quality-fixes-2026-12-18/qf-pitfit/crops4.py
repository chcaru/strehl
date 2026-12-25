"""Crops from the engine's own folds: the plane that is sharp there, today (haze rule on), round 3, round 4. Native px in the upper row, doubled in the lower; one framing and one display for a sheet.
WIN=<window> NP=<planes> python crops4.py     -> crops-4/<window>-<x>-<y>.png    x, y: centre, upright master px. The sharp planes are the pit lane's, picked by eye before any form."""
import cv2
import numpy as np
import replay as r
import twelve_pick as t
from bench.detail import picture

PLACES = {'beetle': {(4945, 3577): 84, (4587, 3807): 95}, 'scarab': {(3950, 3940): 142, (4484, 5320): 124, (4371, 4937): 131, (4290, 4640): 134, (4500, 4720): 126}}[r.W]
OUT = 'C:/strehl-scratch/impl/wt/qf-pitfit/experiments/quality-fixes-2026-12-18/qf-pitfit/crops-4'
TINT, H, GAP = np.array([2, 1, 1.6]), 64, 6                       # half the crop's side, px
w = r.window()
X, Y = w.where(0, 0)
arms = [np.load(r.G / f'out/{n}.npy', mmap_mode='r') for n in ('my-rule', 'v-r3', 'v-r4')]
for (x, y), plane in PLACES.items():
    high = min(H, y - Y, Y + arms[0].shape[0] - y)                # a place near the window's edge: no more rows than there are, above and below alike
    cut = lambda a: np.asarray(a[y - Y - high:y - Y + high, x - X - H:x - X + H]) * TINT
    v = [cut(a) for a in (w.planes[plane], *arms)]
    white = float(np.clip(5 * np.median(v[1][..., 1]), 150, 6000))
    small = [picture(a, 0, white) for a in v]
    rows = []
    for big in (1, 2):
        pad = np.full((2 * high * big, GAP, 3), 90, np.uint8)
        rows.append(np.concatenate([q for a in small for q in (a.repeat(big, 0).repeat(big, 1), pad)][:-1], 1))
    wide = rows[1].shape[1]
    upper = np.full((2 * high + 20, wide, 3), 90, np.uint8)
    upper[20:, :rows[0].shape[1]] = rows[0]
    upper = upper.copy()
    for k, word in enumerate(('plane %d' % plane, 'today', 'round 3', 'round 4')):
        cv2.putText(upper, word, (k * (2 * H + GAP) + 4, 14), 0, .42, (255, 255, 255), 1, cv2.LINE_AA)
    cv2.putText(upper, '%s %d,%d' % (r.W, x, y), (rows[0].shape[1] + 24, 14), 0, .42, (255, 255, 255), 1, cv2.LINE_AA)
    cv2.imwrite(f'{OUT}/{r.W}-{x}-{y}.png', np.concatenate([upper, np.full((GAP, wide, 3), 90, np.uint8), rows[1]])[..., ::-1])
    print(r.W, x, y, 'plane', plane, 'white %.0f DN, corner %d,%d, %d x %d px' % (white, x - H, y - high, 2 * H, 2 * high))
