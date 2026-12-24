"""The newest beetle taken apart into form (the shell's own body light) and things (every glint, pit and hair), and put together again otherwise.
    python form.py OUT-DIR"""
import sys

import cv2
import numpy as np

import kit
from tree import Tree, unlevel

out = sys.argv[1]
q = np.maximum(kit.small('stern', 2) - 2.9e-4, 0)
q, k = np.rot90(q).copy(), np.rot90(kit.keep('stern', 2)).copy()
y = kit.lum(q)
UM = 2 * kit.PITCH / kit.LIFE['stern']
T = Tree(y, shots=8)
dia = 2 * np.sqrt(T.area / np.pi) * UM
wide = T.width * UM
h = T.top.astype(np.int32) - T.base.astype(np.int32)                          # height over what it sits on, in sigmas of the noise
r = unlevel(T.top.astype(np.float32), 8) / np.maximum(unlevel(T.base.astype(np.float32), 8), 1e-6)
t, rows = T.pick((dia < 220) & (wide < 60) & (h > 6) & (r > 1.25))              # things: under 0.22 mm, narrower than 60 um, over the noise, a third of a stop up
print(len(rows), 'things on', round(100 * float((t >= 0).mean()), 1), '% of the picture')
form = np.maximum(T.regain(T.spread(t, (rows, np.zeros(len(rows), np.float32)))), 0)
things = y - form
print('form + things - capture, largest:', float(np.abs(form + things - y).max()))
col = q / np.maximum(y, 1e-9)[..., None]
B = lambda a, s: cv2.GaussianBlur(a, (0, 0), s)      # noqa: E731
body = (k > .5).astype(np.float32)
fc = (B(q * (form / np.maximum(y, 1e-9))[..., None] * body[..., None], 5) / np.maximum(B(form * body, 5), 1e-9)[..., None])      # the form's colour is broad
W = .30
F = lambda g: cv2.GaussianBlur(g, (0, 0), 1.0)      # noqa: E731
lift = lambda H, p: W * np.power(np.maximum(H, 0) / W, p)      # noqa: E731
f1 = fc * F(form)[..., None]
f2 = fc * F(lift(form, .62))[..., None]
th = col * things[..., None]
A = dict(capture=q, form=f2, things=th * 4, together=f2 + th * 3)
im = {n: kit.show(v, W, k) for n, v in A.items()}
for n, v in im.items():
    kit.save(v, f'{out}/form-{n}.jpg', 93)
kit.save(cv2.resize(np.hstack([im[n] for n in A]), None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA), f'{out}/form-row.jpg', 93)
P = dict(neck=(1300, 1150), mirror=(700, 1900), back=(1500, 2700), rim=(2150, 2300))
kit.sheet([[(f'{p}: {n}; ({x},{yy})', v[yy:yy + 400, x:x + 400]) for n, v in im.items()] for p, (x, yy) in P.items()], f'{out}/form-crops.jpg')
