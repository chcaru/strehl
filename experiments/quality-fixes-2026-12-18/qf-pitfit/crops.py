"""Crops for the owner from the engine's folds: the plane that is sharp there, today (haze rule on), the form. Native px in the upper row, doubled in the lower; one display for a sheet.
WIN=<window> NP=<planes> python crops.py     -> crops/<window>-<x>-<y>.png    x, y: centre, upright master px. The sharp planes are the pit lane's (measure.py; twelve.py, by eye before any form)."""
import cv2
import numpy as np
import replay as r
import twelve_pick as t
from bench.detail import picture

PLACES = {'beetle': {(4945, 3577): 84, (4587, 3807): 95}, 'scarab': {(4276, 4444): 134, (4190, 5240): 138, (4137, 4517): 140, (4500, 4720): 126}}[r.W]
OUT = 'C:/strehl-scratch/impl/wt/qf-pitfit/experiments/quality-fixes-2026-12-18/qf-pitfit/crops'
TINT, H, GAP = np.array([2, 1, 1.6]), 80, 8                       # half the crop's side, px
w = r.window()
X, Y = w.where(0, 0)
arms = [np.load(r.G / f'out/{n}.npy', mmap_mode='r') for n in ('my-rule', 'v-Q3')]
for (x, y), plane in PLACES.items():
    v = [np.asarray(t.cut(a, x, y, H, X, Y)) * TINT for a in (w.planes[plane], *arms)]
    white = float(np.clip(5 * np.median(v[1][..., 1]), 150, 6000))
    small = [picture(a, 0, white) for a in v]
    rows = []
    for big in (1, 2):
        pad = np.full((2 * H * big, GAP, 3), 90, np.uint8)
        rows.append(np.concatenate([q for a in small for q in (a.repeat(big, 0).repeat(big, 1), pad)][:-1], 1))
    wide = rows[1].shape[1]
    upper = np.full((2 * H + 22, wide, 3), 90, np.uint8)
    upper[22:, :rows[0].shape[1]] = rows[0]
    upper = upper.copy()
    for k, word in enumerate(('plane %d' % plane, 'today', 'the form')):
        cv2.putText(upper, word, (k * (2 * H + GAP) + 4, 15), 0, .42, (255, 255, 255), 1, cv2.LINE_AA)
    cv2.putText(upper, '%s %d,%d' % (r.W, x, y), (rows[0].shape[1] + 24, 15), 0, .42, (255, 255, 255), 1, cv2.LINE_AA)
    cv2.imwrite(f'{OUT}/{r.W}-{x}-{y}.png', np.concatenate([upper, np.full((GAP, wide, 3), 90, np.uint8), rows[1]])[..., ::-1])
    print(r.W, x, y, 'plane', plane, 'white %.0f DN' % white)
