"""After the fact, for no line: the two masters' own px at the outside places, in DN, and the fall of the first read's sum by size at the two pink spots.

    python -B own-px.py CURED UNSET

It keeps a sheet for the author's own eye in scratch. No judgement rests on it."""
import sys
import third as T
import cv2, numpy as np
H = T.H
W = dict(zip(('cured', 'unset'), sys.argv[1:3]))
R = T.R
sheet = []
for n in ('the blot', '3026,1533', '2995,1508'):
    x, y = T.PLACES[n]
    up = {k: np.rot90(T.rows(f, x - R, x + R)[:, 9504 - y - R:9504 - y + R, :3], 1) * 14848 for k, f in W.items()}
    z = np.load(H.OUT / f'third-{n.replace(",", "-").replace(" ", "-")}.npz')
    p, far = z['piece'], H.far(R)
    mid = lambda v, on: np.median(v[on], 0).round(1).tolist()
    ring = (far > 30) & (far <= 60) & (np.minimum(up['cured'].max(-1), up['unset'].max(-1)) > 20)
    d = lambda on: np.abs(np.log((np.maximum(up['cured'][on], 0) + 5) / (np.maximum(up['unset'][on], 0) + 5)))
    print(n, 'piece', int(p.sum()), 'px; masters DN, middle', {k: mid(v, p) for k, v in up.items()}, '; files, steps', {k: mid(z[k], p) for k in ('second', 'chosen')})
    print('   the two masters part, log of the light, middle over px by colour: in the piece', np.median(d(p), 0).round(2).tolist(), 'lit px 30 to 60 away', np.median(d(ring), 0).round(2).tolist())
    a = (z['second'] - z['chosen'])[p]
    b = np.log((np.maximum(up['cured'][p], 0) + 5) / (np.maximum(up['unset'][p], 0) + 5))
    print('   px of the piece whose greatest change of colour goes the same way in the masters', round(float(np.mean(np.sign(a[np.arange(len(a)), np.abs(a).argmax(1)]) == np.sign(b[np.arange(len(a)), np.abs(a).argmax(1)]))), 2))
    show = [z['second'], z['chosen']] + [255 * np.clip(up[k] / max(float(np.percentile(up['unset'], 99)), 60), 0, 1) ** (1 / 2.2) for k in ('cured', 'unset')]
    c = np.s_[R - 50:R + 50, R - 50:R + 50]
    sheet.append(np.concatenate([cv2.resize(np.clip(s[c], 0, 255).astype(np.uint8), None, fx=4, fy=4, interpolation=cv2.INTER_NEAREST) for s in show], 1))
cv2.imwrite(str(H.OUT / 'own-px.png'), np.concatenate(sheet)[..., ::-1])
# the first sum by size
from called import by_size
F = T.F
low, pair = np.load(F.OUT / 'low.npy', mmap_mode='r'), np.load(F.MINE / 'p3/pair.npy', mmap_mode='r')
total = np.load(F.OUT / 'sum-1.npz')['light']
import blot as B
for spot, (x, y, r) in B.SPOTS.items():
    a, b = x - F.AT[0], y - F.AT[1]
    a0, b0 = min(max(a - 256, 0), F.SIDE - 512), min(max(b - 256, 0), F.SIDE - 512)
    s = np.s_[b0:b0 + 512, a0:a0 + 512]
    on = np.zeros((F.SIDE, F.SIDE), bool)
    on[b - B.R:b + B.R, a - B.R:a + B.R] = B.pinks('arm 2', x, y, r)
    d = np.asarray(total[s]) - np.asarray(pair[s])
    print(spot, 'the first sum, no clamp, middle', np.median(total[on], 0).round(0).tolist(), 'least', np.median(low[on], 0).round(0).tolist(), 'pair', np.median(pair[on], 0).round(0).tolist(), '; less the pair by size 2, 4, 8 .. and broader', [np.mean(q[on[s][::2, ::2]], 0).round(0).tolist() for q in by_size(d)])
