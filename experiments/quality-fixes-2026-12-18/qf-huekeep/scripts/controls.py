"""Lane qf-huekeep: the metric's controls (P9) on the synthetic dump.

usage: python controls.py synth
Patches (qf-huekeep-tests.rs synth_patches): A cyan above white x7, B the dragonfly's glint colour
x5, C under white x6, D grey above white x3. Prints each arm's turn and saturation per patch; then
the metric on planted inputs: a pure scaling of pre (turn must read 0), a planted 10-degree
rotation in u'v' (must read 10), and the under-white patches (every arm equal to today bit for bit).
"""
import sys

import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-huekeep/scripts')
from hk import ARMS, M709_2020, M709_XYZ, WP, load, sat, turn, uv709, uv2020  # noqa: E402

idx, pre, light, flg, meta = load(sys.argv[1])
up = uv709(pre)
labels = ['A'] * 7 + ['B'] * 5 + ['C'] * 6 + ['D'] * 3
print('patch, pre, then per arm: turn (deg) / saturation ratio / gamut map acted')
for i in range(len(pre)):
    cells = []
    for k, a in enumerate(ARMS[:6]):
        c = uv2020(light[k][i:i + 1])
        if sat(up[i:i + 1])[0] < 0.005:
            cells.append(f'{a} grey L={light[k][i].round(2)}')
            continue
        cells.append(f'{a} {turn(c, up[i:i + 1])[0]:+6.2f}/{(sat(c) / sat(up[i:i + 1]))[0]:.3f}/'
                     f'{(flg[i] >> k) & 1}')
    print(f'{labels[i]} pre {np.round(pre[i], 3)}: ' + ' | '.join(cells))

# Planted inputs through the same measure.
ok = True
scale = pre * 3.7
c = uv2020(scale @ M709_2020.T * 203)
t = turn(c, up)
col = sat(up) > 0.005
print(f'pure scaling of pre, carried to Rec.2020 nits: max |turn| {np.nanmax(np.abs(t[col])):.2e} '
      f'deg (must be ~0)')
ok &= np.nanmax(np.abs(t[col])) < 1e-3
# A 10-degree rotation of the u'v' offset at the same Y, back to XYZ, then to Rec.2020.
xyz = pre @ M709_XYZ.T
u0 = uv709(pre)
th = np.radians(10.0)
rot = np.stack([u0[:, 0] * np.cos(th) - u0[:, 1] * np.sin(th),
                u0[:, 0] * np.sin(th) + u0[:, 1] * np.cos(th)], axis=1) + WP
Y = xyz[:, 1]
X = Y * 9 * rot[:, 0] / (4 * rot[:, 1])
Z = Y * (12 - 3 * rot[:, 0] - 20 * rot[:, 1]) / (4 * rot[:, 1])
rgb2020 = (np.stack([X, Y, Z], axis=1) @ np.linalg.inv(M709_XYZ).T) @ M709_2020.T
t = turn(uv2020(rgb2020), up)
good = (sat(up) > 0.005) & (Y > 0)
print(f'planted +10 degree rotation reads: min {t[good].min():.4f} max {t[good].max():.4f} (must be 10)')
ok &= np.allclose(t[good], 10.0, atol=1e-3)
under = (idx & 0x80000000) == 0
same = all(np.array_equal(light[0][under], light[k][under]) for k in range(1, 5))
print(f'under white: {under.sum()} patches; arms max0, hue1, hue2, lum1 equal today bit for bit: {same}')
ok &= same
print('controls', 'PASS' if ok else 'FAIL')
