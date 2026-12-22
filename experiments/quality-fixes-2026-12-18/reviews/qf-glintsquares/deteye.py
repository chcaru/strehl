"""Detector check by eye: python deteye.py <picture> <n>. Sheets of the base master, 32 px at x6, detected and undetected glints
shuffled together (key in work/). Left the glint over 1/2 its peak clipped with its hue kept, right its outline's weak channel alone
(the channel with the least light in the 7 x 7 core), scaled to its own largest value there."""
import json, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from rl import LANE, MASTERS, S, body, master, up
pic, n = sys.argv[1], int(sys.argv[2])
m = master(MASTERS[pic][0])
det = json.load(open(LANE / 'counts' / {'n11': 'n11-c22.json', 'gs': 'gs.json'}[pic]))['list']
pk = np.nan_to_num(np.asarray(m[..., 0]))
for c in (1, 2):
    np.maximum(pk, np.nan_to_num(np.asarray(m[..., c])), out=pk)
b = np.maximum(body(pk), .01)
c = (pk == ndi.maximum_filter(pk, 9)) & (pk >= 8 * b)
c[:21] = c[-21:] = False; c[:, :21] = c[:, -21:] = False
ys, xs = np.nonzero(c)
D = {(d['x'], d['y']) for d in det}
rng = np.random.default_rng(7)
un = [(int(x), int(y)) for x, y in zip(xs, ys) if (x, y) not in D]
rng.shuffle(un)
dl = sorted(D); rng.shuffle(dl)
P = [(int(x), int(y), 1) for x, y in dl[:n // 3]] + [(x, y, 0) for x, y in un[:n - n // 3]]
rng.shuffle(P)
json.dump([list(map(int, p)) for p in P], open(S / 'work' / ('deteye-%s.json' % pic), 'w'))
enc = lambda v: (np.where(v <= .0031308, 12.92 * v, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - .055) * 255 + .5).astype(np.uint8)
cells = []
for i, (x, y, _) in enumerate(P):
    v = np.maximum(np.nan_to_num(np.asarray(m[y - 16:y + 16, x - 16:x + 16])), 0)
    k = v[11:22, 11:22].sum((0, 1)).argmin()
    s = v / (.5 * v[8:24, 8:24].max()); s = s / np.maximum(s.max(-1, keepdims=True), 1)
    w = np.clip(v[..., k] / max(v[8:24, 8:24, k].max(), 1e-6), 0, 1)
    im = np.pad(np.concatenate([up(enc(s), 6), up(enc(np.stack([w] * 3, -1)), 6)], 1), ((12, 0), (0, 8), (0, 0)))
    p = Image.fromarray(im); ImageDraw.Draw(p).text((2, 0), '%d %s' % (i, 'RGB'[k]), fill=(255, 255, 0)); cells.append(np.asarray(p))
for t in range(0, len(cells), 18):
    q = cells[t:t + 18]; q += [np.zeros_like(q[0])] * (-len(q) % 3)
    Image.fromarray(np.concatenate([np.concatenate(q[j:j + 3], 1) for j in range(0, len(q), 3)], 0)).save(S / 'crops' / ('deteye-%s-%d.png' % (pic, t // 18)))
print(len(ys), len(P))
