"""The union's linear master with the hot-site correction against the one without: what changed, where, and on the animal.

    python hscompare.py <plain master> <corrected master> <crops folder> [<x,y> ...]     (places of pairs, top left corner)

Both must have the same alignment (checked: the shift between them by phase correlation in six windows; a planted 1 px shift must read 1).
The corrected master is divided by the median ratio on lit places (each master carries its own white level). A correction may only take
light out, so places that gained light are counted apart. `changed`: over 50e-6 and over 3 % of the light there.
"""
import sys

import cv2
import numpy as np
import tifffile
from PIL import Image, ImageDraw, ImageFont

import keyholes as K

a, b = (tifffile.memmap(p) for p in sys.argv[1:3])
out = sys.argv[3]
print('sizes', a.shape, b.shape)
ya, yb = (np.asarray(v) @ K.LUM for v in (a, b))
for n, d in (('shift', 0), ('control, planted 1 px', 1)):
    r = []
    for u, v in ((1000, 4000), (4000, 2500), (6000, 3500), (7300, 1100), (3000, 1400), (5000, 4800)):
        p, q = (np.log2(np.maximum(t, 1e-5)).astype(np.float32) for t in (ya[v:v + 512, u + d:u + d + 512], yb[v:v + 512, u:u + 512]))
        r.append(cv2.phaseCorrelate(p, q, cv2.createHanningWindow((512, 512), cv2.CV_32F))[0])
    print(n, np.round(r, 3).tolist())
lit = ya > .005
s = float(np.median(yb[lit][::7] / ya[lit][::7]))
print('white: corrected over plain, median ratio %.5f' % s)
D = np.asarray(b) / s - np.asarray(a)
G = K.ground(ya, .000142, [(9000, 5000), (9000, 600), (2500, 150), (100, 300), (6300, 150)])
animal = cv2.erode((~G).astype(np.uint8), np.ones((25, 25), np.uint8)) > 0
top = np.abs(D).max(-1)
hit = (top > 50e-6) & (top > .03 * np.maximum(np.asarray(a).max(-1), 1e-9))
wide = cv2.dilate(hit.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
for n, m in (('animal', animal), ('ground', G)):
    rel = top[m] / np.maximum(ya[m], 2e-4)
    q = m & ~wide
    print('%s: changed pixels %.4f %%; relative change, all pixels, 50/90/99/99.9 %% %.5f %.5f %.5f %.5f; over 4 px from a changed place 50/99/99.9 %% %.5f %.5f %.5f (%.1f %% of it)' % (
        n, 100 * hit[m].mean(), *np.percentile(rel, (50, 90, 99, 99.9)), *np.percentile(top[q] / np.maximum(ya[q], 2e-4), (50, 99, 99.9)), 100 * q.sum() / m.sum()))
k = np.abs(D).argmax(-1)
sg = np.take_along_axis(D, k[..., None], -1)[..., 0]
for n, m in (('light taken out', hit & (sg < 0)), ('light added', hit & (sg > 0))):
    for w, t in (('animal', animal), ('ground', G)):
        c, _, st, cen = cv2.connectedComponentsWithStats((m & t).astype(np.uint8), connectivity=8)
        print('%s, %s: %d spots, %d px, sum of light x1e6 %.0f, strongest x1e6 %.0f' % (n, w, c - 1, (m & t).sum(), 1e6 * sg[m & t].sum(), 1e6 * np.abs(sg[m & t]).max() if (m & t).any() else 0))
t = np.where(animal & hit, np.abs(sg), 0)
print('strongest changes on the animal: place, colour, plain and corrected x1e6, change over light')
for _ in range(16):
    v, u = np.unravel_index(t.argmax(), t.shape)
    c = k[v, u]
    print('  (%4d, %4d) %s %.0f -> %.0f  %.0f %%' % (u, v, 'rgb'[c], 1e6 * a[v, u, c], 1e6 * b[v, u, c] / s, 100 * sg[v, u] / max(a[v, u, c], 1e-9)))
    t[max(v - 40, 0):v + 41, max(u - 40, 0):u + 41] = 0
q = cv2.boxFilter(np.where(animal, np.minimum(np.abs(sg) * hit, .02), 0).astype(np.float32), -1, (400, 400))
for _ in range(6):
    v, u = np.unravel_index(q[200:-200, 200:-200].argmax(), q[200:-200, 200:-200].shape)
    print('window with most change on the animal: (%d, %d)' % (u, v))
    q[max(v - 200, 0):v + 600, max(u - 200, 0):u + 600] = 0
f = ImageFont.load_default(13)
for p in sys.argv[4:]:
    u, v = (int(t) for t in p.split(','))
    x, y = np.asarray(a[v:v + 400, u:u + 400]), np.asarray(b[v:v + 400, u:u + 400]) / s
    g = .6 / np.percentile(x.max(-1), 97)
    sheet = Image.new('RGB', (1212, 422), (40, 40, 40))
    for i, (n, c) in enumerate((('plain union', x * g), ('hot sites corrected', y * g), ('change x4 round grey', .18 + 4 * g * (y - x)))):
        c = np.clip(c, 0, 1)
        sheet.paste(Image.fromarray((np.where(c <= .0031308, 12.92 * c, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055) * 255 + .5).astype(np.uint8)), (406 * i, 22))
        ImageDraw.Draw(sheet).text((406 * i + 4, 3), '%s, light x%.1f' % (n, g), (230, 230, 230), font=f)
    sheet.save('%s/hotsites-union_master_x%d_y%d_400x1.png' % (out, u, v))
    print('pair', p)
