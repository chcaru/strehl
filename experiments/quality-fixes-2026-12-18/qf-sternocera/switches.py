"""Item 5: one switch against the baseline on pass B, in blocks of 64 px.

    python switches.py BASE.tiff ARM.tiff BODY.npy OUT.json OUT.png [SIZE]

Light: the block mean of green, arm over baseline. Detail: the band of finer.py, its rms, arm over baseline. A block counts as changed when its
light moves by more than 3 % and 5e-5 or its detail by more than 10 %. This says how much and where, not which arm is right: truth.py
does that with single planes. The picture: the three blocks of largest rise and the three of largest fall in light, baseline above, arm below,
SIZE px round each, one display transform a column. Control: the baseline against itself gives no changed block."""
import json
import sys

import numpy as np
import tifffile
from PIL import Image

import finer as fp

b, a = (tifffile.memmap(f) for f in sys.argv[1:3])
size = int(sys.argv[6]) if len(sys.argv) > 6 else 300
gb, ga = np.array(b[..., 1]), np.array(a[..., 1])
H, V, s = 99, 148, 64
cell = lambda v: v[:H * s, :V * s].reshape(H, s, V, s).mean((1, 3))      # noqa: E731
lb, la = cell(gb), cell(ga)
db, da = (np.sqrt(cell(fp.band(v) ** 2)) for v in (gb, ga))
body = np.load(sys.argv[3])[:H * 8, :V * 8].reshape(H, 8, V, 8).mean((1, 3)) == 1
lr, dr = la / lb - 1, da / db - 1
ch = ((np.abs(lr) > .03) & (np.abs(la - lb) > 5e-5)) | (np.abs(dr) > .1)
o = {'px that differ': float((np.abs(ga - gb) > 0).mean()), 'body blocks': int(body.sum()), 'changed': int((ch & body).sum()),
     'light up over 3 %': int(((lr > .03) & (la - lb > 5e-5) & body).sum()), 'light down over 3 %': int(((lr < -.03) & (lb - la > 5e-5) & body).sum()),
     'detail up over 10 %': int(((dr > .1) & body).sum()), 'detail down over 10 %': int(((dr < -.1) & body).sum()), 'changed in the ground': int((ch & (np.load(sys.argv[3])[:H * 8, :V * 8].reshape(H, 8, V, 8).mean((1, 3)) == 0)).sum())}
d = np.where(body, la - lb, 0)
w = np.where(body & (lb < np.percentile(lb[body], 90)), np.sign(lr) * np.sqrt(np.abs(la - lb) * np.abs(lr)), 0)
pick = []
for sign in (1, -1):
    t = (w * sign).copy()
    for _ in range(3):
        y, x = np.unravel_index(np.argmax(t), t.shape)
        pick.append((y, x))
        t[max(0, y - 6):y + 7, max(0, x - 6):x + 7] = 0
cols = []
o['places'] = []
for y, x in pick:
    r, c = min(max(y * s + 32 - size // 2, 0), gb.shape[0] - size), min(max(x * s + 32 - size // 2, 0), gb.shape[1] - size)
    p = [np.rot90(np.array(v[r:r + size, c:c + size])) for v in (b, a)]
    wh = max(np.percentile(p[0], 99), np.percentile(p[1], 99))
    cols.append(np.vstack([np.pad((np.clip(q / wh, 0, 1) ** (1 / 2.2) * 255 + .5).astype('u1'), ((0, 6), (0, 6), (0, 0)), constant_values=128) for q in p]))
    o['places'].append({'upright origin': [int(r), int(9504 - c - size)], 'light': round(float(lr[y, x]), 3), 'detail': round(float(dr[y, x]), 3), 'white': round(float(wh), 4)})
print(json.dumps(o, indent=1))
json.dump(o, open(sys.argv[4], 'w'), indent=1)
Image.fromarray(np.hstack(cols)).save(sys.argv[5])
np.savez_compressed(sys.argv[4].replace('.json', '.npz'), lr=lr, dr=dr, lb=lb, body=body)
