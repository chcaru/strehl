"""Crops: today, held, haze rule, haze rule and held, the captured plane. Green, one transform a row: (v / s) ^ (1 / 2.2), s = 5 times the median of the captured plane's middle 40 px, so every arm of a row is shown alike.
    python -B sheet.py      writes crops/pits-native.png (200 px, px as they are) and crops/pits-x4.png (72 px, px repeated)"""
import pathlib
import cv2
import numpy as np
import own
ROWS = [('cy/w0', 'cyA', 'P1', 3970, 3936), ('cy/w0', 'cyA', 'R1', 3842, 4094), ('cy/w0', 'cyA', 'R2', 3180, 4470), ('be/w0', 'beP', 'P1', 4950, 3580), ('be/w0', 'beP', 'R3', 5276, 3958)]
O = pathlib.Path(__file__).parents[1] / 'crops'
O.mkdir(exist_ok=True)
for half, times, out in ((100, 1, 'pits-native.png'), (36, 4, 'pits-x4.png')):
    rows = []
    for name, tag, k, ux, uy in ROWS:
        W = own.Win(name)
        r, c = W.at(ux, uy)
        z = np.load(own.OUT + 'out/least-%s.npz' % name.replace('/', '-'))
        A = int(z['cell_pair'][min(r // 48, z['cell_pair'].shape[0] - 1), min(c // 48, z['cell_pair'].shape[1] - 1)])
        L = np.load('G:/strehl-work/qf-pitfloor/stage/cells-%s.npz' % tag)
        haze = own.pic(own.Win('cyR/w0').fold) if tag == 'cyA' else L['rule cf']
        v = [own.pic(W.fold), L['least held'], haze, L['cf, least held'], own.pic(W.plane(A))]
        s = np.s_[max(r - half, 0):r + half, max(c - half, 0):c + half]
        v = [own.upright(q[s]) for q in v]
        m = 5 * np.median(v[-1][half - 20:half + 20, half - 20:half + 20])
        im = np.hstack([np.pad((np.clip(q / m, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8).repeat(times, 0).repeat(times, 1), 2, constant_values=255) for q in v])
        rows.append(im)
        print(out, name, k, 'upright origin (%d, %d), side %d, plane %d, white at %.0f DN' % (ux - half, uy - half, 2 * half, A, m))
    w = max(q.shape[1] for q in rows)
    cv2.imwrite(str(O / out), np.vstack([np.pad(q, ((0, 0), (0, w - q.shape[1]))) for q in rows]))
