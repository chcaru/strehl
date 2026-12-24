"""Which part gives what the eye finds, replay arms on the kept windows.    python -B keep-parts.py      (light; after hold.py)
96 px, native x3, camera colour, white as in keep-true.py / keep-scarab.py. Columns: haze rule, part 1, parts 1 and 2, parts 1 and 3, form c 0.03. Rows: P1, beetle's pit i, a scarab place of keep-scarab.py.
Printed: grain of calm cells (the ten judged cells with least grain in the sharp plane) over the sharp plane's, median and most."""
import json
import cv2
import numpy as np
import own
N = ('rule cf', 'cf from 1', 'cf 1, sure', 'form .03, no part 2', 'form .03')
rows = []
for t, places in (('beetle', ((4963, 3598, 644), (4526, 3723, 832))), ('scarab', ((4280, 4430, 1294),))):
    x, y, w, h = json.load(open('G:/strehl-work/tb3-window/store2/%s/window.json' % t))['rect']
    z, q = np.load(own.OUT + 'keep/%s-replay.npz' % t), np.load(own.OUT + 'out/hold-%s.npz' % t)
    for ux, uy, wh in places:
        s = np.s_[ux - 2 * y - 48:ux - 2 * y + 48, 9503 - uy - 2 * x - 48:9503 - uy - 2 * x + 48]
        rows.append(np.hstack([np.pad((np.clip(np.rot90(np.moveaxis(z[n][::-1], 0, 2)[s]) / wh, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8).repeat(3, 0).repeat(3, 1), ((2, 2), (2, 2), (0, 0)), constant_values=255) for n in N]))
    G = lambda v, k: cv2.GaussianBlur(v.astype(np.float32), (0, 0), k)      # noqa: E731
    R, C = q['ok'].shape
    cell = lambda v: np.sqrt(((G(v, .8) - G(v, 3)) ** 2)[:R * 48, :C * 48].reshape(R, 48, C, 48).mean((1, 3)))      # noqa: E731
    lit = q['ok'] & (q['A'][:R * 48, :C * 48].reshape(R, 48, C, 48).mean((1, 3)) > 30)
    a = np.where(lit, cell(q['A']), 1e9)
    k = np.argsort(a.ravel())[:40]
    for n in N:
        e = cell(z[n][1]).ravel()[k] / a.ravel()[k]
        print('%s, 40 calmest lit cells, fine contrast over the single plane\'s, %-20s median %.2f, 90 %% %.2f, most %.2f' % (t, n, np.median(e), np.percentile(e, 90), e.max()))
cv2.imwrite('../crops/next-parts.png', np.vstack(rows))
