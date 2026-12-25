"""Does the fade to white pale a rose mirror? 1. made light, no animal. 2. the rosiest bright squares of the Cyphogastra.

    python -B fade.py MASTER.tiff OUT.png
"""
import importlib.util
import pathlib
import sys

import cv2
import numpy as np
import tifffile

HERE = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('harm', HERE.parent / 'roll-off-harm.py')
H = importlib.util.module_from_spec(spec)
spec.loader.exec_module(H)
spread = lambda p: p.max(-1) - p.min(-1)

print('made: a flat rose sheet, level by level. Lightness L*, colour without the fade, with it')
for level in (.02, .05, .1, .2, .4, .8, 1.6):
    light = np.full((200, 200, 3), level, np.float32) * np.float32([1., .38, .5])
    a, l = H.look(light, 0.)
    b, _ = H.look(light, .75)
    print(f'  {level:5}: L* {l[100, 100]:5.1f}   {spread(a)[100, 100]:.3f}  {spread(b)[100, 100]:.3f}')

m = np.rot90(tifffile.memmap(sys.argv[1], mode='r'))
n, pad = 400, 400
s = np.array(m[::8, ::8], np.float32)
h, w = s.shape[0] // 50, s.shape[1] // 50
q = s[:h * 50, :w * 50].reshape(h, 50, w, 50, 3).transpose(0, 2, 1, 3, 4).reshape(h * w, 2500, 3)
r, g, b = (q[..., k] for k in range(3))
rose = ((r > 1.5 * g) & (b > 1.05 * g) & (r > .08)).mean(1)          # rose: red over green, blue over green too, and lit
print(f'the {n} px squares of the animal with the most lit rose. Share over L* 84, colour there without and with the fade')
rows = []
for k in np.argsort(-rose)[:6]:
    y, x = (int(v) * n for v in divmod(k, w))
    if min(x, y) < pad or y + n + pad > m.shape[0] or x + n + pad > m.shape[1]:
        continue
    light = np.array(m[y - pad:y + n + pad, x - pad:x + n + pad], np.float32)
    (a, l), (c, _) = H.look(light, 0.), H.look(light, .75)
    cut = np.s_[pad:pad + n, pad:pad + n]
    f = light[cut]
    lit = (l[cut] > 84) & (f[..., 0] > 1.5 * f[..., 1]) & (f[..., 2] > 1.05 * f[..., 1])
    print(f'  rose {100 * rose[k]:.0f} % of the square; rose and over L* 84: {100 * lit.mean():.1f} %; {spread(a[cut])[lit].mean():.3f}  {spread(c[cut])[lit].mean():.3f}')
    rows.append(np.hstack([a[cut], np.zeros((n, 8, 3)), c[cut]]))
v = np.vstack(rows[:2])
v = np.where(v > .0031308, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - .055, v * 12.92)
cv2.imwrite(sys.argv[2], (v * 255 + .5).astype(np.uint8)[..., ::-1])
