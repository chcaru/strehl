"""Old master over new, at each fault: master (x 2^STOPS, then one shoulder for both), then the versions as files.
python faults.py OUTDIR OLD NEW ZOOM : at zoom 1 crops are 400 px, at zoom 4 100 px"""
import sys, os, cv2, numpy as np
from see import load, enc
from where import W
P = [('1-patches-crescents', 2500, 2900, 2380, 2930, 7), ('2-toothed-rims', 1770, 5300, 1770, 5300, 1), ('3-block-edges', 2250, 5500, 2180, 5470, 2), ('4-calm-wing', 1800, 7600, 1800, 7600, 6),
     ('5-patches-right', 3800, 3130, 3800, 3130, 7), ('6-patches-top', 4150, 2460, 4150, 2460, 7), ('7-shield-front', 2900, 1950, 2900, 1950, 7), ('8-dark-wing', 4000, 7600, 4000, 7600, 6)]
o, old, new, z = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]); n = 400 // z
def master(name, x, y, ev):
    c = np.maximum(np.asarray(np.load(W + 'm/' + name + '/up.npy', mmap_mode='r')[y - n // 2:y + n // 2, x - n // 2:x + n // 2]), 0) * 2. ** ev
    m = c.max(-1, keepdims=True); return enc(c * (1 - np.exp(-m)) / np.maximum(m, 1e-9))
def pic(f, x, y): a = load(f); return np.asarray(a[y - n // 2:y + n // 2, x - n // 2:x + n // 2]) / 65535.
V = {old: ('a1.tiff', 'b1.tiff', 'c1.tiff'), new: tuple('out/%s/%s.tiff' % (new, i) for i in ('a-tone-only', 'b-showpiece', 'c-full-light'))}
os.makedirs(o, exist_ok=True)
for t, x, y, x4, y4, ev in P:
    if z > 1: x, y = x4, y4
    rows = []
    for m in (old, new):
        r = [('master ' + m, master(m, x, y, ev))] + [(k + ' ' + m, pic(f, x, y)) for k, f in zip('ABC', V[m])]
        rows.append(np.hstack([label((i[..., ::-1] * 255 + .5).astype(np.uint8), s) for s, i in r]) if 0 else np.hstack([np.pad(cv2.resize((i[..., ::-1] * 255 + .5).astype(np.uint8), None, fx=z, fy=z, interpolation=cv2.INTER_NEAREST), ((20, 0), (0, 6), (0, 0)), constant_values=60) for s, i in r]))
        for j, (s, _) in enumerate(r): cv2.putText(rows[-1], s, (j * 406 + 4, 14), 0, .45, (255, 255, 255), 1)
    cv2.imwrite('%s/%s-x%d-y%d-zoom%d.jpg' % (o, t, x, y, z), np.vstack(rows), [1, 93])
