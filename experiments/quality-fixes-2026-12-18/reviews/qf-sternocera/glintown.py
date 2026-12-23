"""Question 4: the light of glints, the reviewer's own sample and apertures.   python glintown.py OUT.json P=ONE.tiff [...] -- NAME=MASTER.tiff ...

The author took every local maximum and a box of 15 px. Here: glints that stand alone (no other maximum over a fifth of theirs within 16 px), round apertures of 4, 8 and 12 px radius about the
light's own centre in each picture (so a glint drawn a pixel aside is not dimmed), the surround from the ring 14 to 19 px, all three colours, and a random half of them read apart. Reference: the single plane
(author's oneplane.py, base with its two short frames) where the glint's 3 x 3 mean is greatest, an inner plane. Null: the reference plane two further along against the same reference: a glint out of focus
keeps its light in 12 px but not in 4."""
import json
import sys

import numpy as np
import tifffile
from scipy import ndimage as nd

i = sys.argv.index('--')
ones = [(a.split('=')[0], np.array(tifffile.memmap(a.split('=')[1]))) for a in sys.argv[2:i]]
arms = [(a.split('=')[0], np.array(np.rot90(tifffile.memmap(a.split('=')[1])))) for a in sys.argv[i + 1:]]
S = [nd.uniform_filter(v[..., 1], 3) for _, v in ones]
top, arg = np.max(S, 0), np.argmax(S, 0)
mx = nd.maximum_filter(top, 33)
second = np.where(top == nd.maximum_filter(top, 7), top, 0)
H, W = top.shape
b = np.median(top[:H // 32 * 32, :W // 32 * 32].reshape(H // 32, 32, W // 32, 32).swapaxes(1, 2).reshape(H // 32, W // 32, -1), -1)
b = np.kron(b, np.ones((32, 32), np.float32))
b = np.pad(b, ((0, H - b.shape[0]), (0, W - b.shape[1])), mode='edge')
k = (second == mx) & (second > .15) & (second > 8 * b)
k[:40] = k[-40:] = k[:, :40] = k[:, -40:] = False
yy, xx = np.mgrid[-22:23, -22:23]
rows = []
for y, x in zip(*np.nonzero(k)):
    p = arg[y, x]
    if not 0 < p < len(ones) - 1:
        continue
    o = second[y - 16:y + 17, x - 16:x + 17].copy()
    o[14:19, 14:19] = 0
    if o.max() > .2 * top[y, x]:
        continue

    def read(v):
        c = v[y - 22:y + 23, x - 22:x + 23]
        r0 = np.hypot(yy, xx)
        s = np.median(c[(r0 > 14) & (r0 < 19)], 0)
        c = c - s
        g = np.maximum(c[..., 1], 0) * (r0 < 7)
        cy, cx = (g * yy).sum() / g.sum(), (g * xx).sum() / g.sum()
        r = np.hypot(yy - cy, xx - cx)
        return [c[r < q].sum(0) for q in (4, 8, 12)]
    try:
        ref = read(ones[p][1])
        far = read(ones[p + 1 if p + 1 < len(ones) else p - 1][1])
        rows.append((x, y, p, top[y, x], *[np.array(read(v)) / np.array(ref) for _, v in arms], np.array(far) / np.array(ref), np.array(ref)[1, [0, 2]] / ref[1][1]))
    except (ValueError, ZeroDivisionError):
        pass
pk = np.array([r[3] for r in rows])
Q = np.array([[r[4 + j] for j in range(len(arms) + 1)] for r in rows])          # glint, arm, aperture, colour
res = {'glints that stand alone': len(rows)}
half = np.random.default_rng(5).random(len(rows)) < .5
for n, s in (('clipped in the base (over 1.07)', pk > 1.07), ('over 5', pk > 5), ('0.15 to 1.07', pk <= 1.07)):
    res[n] = {'number': int(s.sum()), 'red and blue over green in the plane itself, 8 px, median': np.median(np.array([r[-1] for r in rows])[s], 0).round(3).tolist()}
    for j, (a, _) in enumerate(arms + [('null: the next plane read', None)]):
        res[n][a] = {'light in 4, 8, 12 px radius, green, median': np.nanmedian(Q[s, j, :, 1], 0).round(3).tolist(), '8 px, red and blue': np.nanmedian(Q[s, j, 1][:, [0, 2]], 0).round(3).tolist(),
                     '8 px, green, the two halves': [round(float(np.nanmedian(Q[s & h, j, 1, 1])), 3) for h in (half, ~half)], '8 px, share under 0.7, over 1.3': [round(float((Q[s, j, 1, 1] < .7).mean()), 3), round(float((Q[s, j, 1, 1] > 1.3).mean()), 3)]}
print(json.dumps(res, indent=1))
json.dump(res, open(sys.argv[1], 'w'), indent=1)
