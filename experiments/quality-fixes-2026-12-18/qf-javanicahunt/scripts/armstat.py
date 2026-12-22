"""The clamp off against the clamp on: what comes back and what breaks. Full-picture: under the lock, after kept.py read and arm.py.

    python armstat.py <kept folder> <arm folder> <out json>
  kept     share of textured blocks holding under 0.3 / 0.6 of the sharp plane's fine detail (kept.py), both masters
  least    pixels of the half-size master whose green lies under 0.7 of the least light over the planes (1 px blur in both), by region
  black    pixels of the linear master with a channel at or under zero, on the animal and off it
  export   pixels at exact black on the animal, and lit pixels on what the default leaves black, both exports
  colour   pieces of 6 px or more, over 5 nits in either, whose colour share (R, G or B of the sum) moved by over 0.15
  dark     pieces of 6 px or more, over 0.5 nits by default, that fell under a quarter of the default's light
  bright   pieces of 6 px or more over 1 nit that rose over four times the default's light
"""
import json
import pathlib
import sys

import cv2
import numpy as np
import tifffile

K_, A_, OUT = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), sys.argv[3]
sys.argv = ['kept.py', '-']
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import kept as K  # noqa: E402
import view as V  # noqa: E402

z = np.load(K_ / 'kept.npz')
k, p, kd, tex = K.judge(z['P'], z['Q'])
on = K.animal(z['L'])
use = tex & on
sharp = np.load(K_ / 'sharp.npy').astype(np.float32)
low = np.load(K_ / 'low.npy').astype(np.float32)
R, M = {'textured_blocks': int(use.sum())}, {}
keep = {}
for n, path in (('default', K.MAS), ('unclamped', A_ / 'nohull' / 'master.tiff')):
    m = tifffile.memmap(path, mode='r')
    F, neg, negpx = [], [], 0
    for i in range(0, 6336, 64):
        s = np.asarray(m[i:i + 64, :, :3], np.float32)
        b = (s <= 0).any(-1)
        neg.append(b.reshape(32, 2, 4752, 2).sum((1, 3)).astype(np.uint8))
        F.append(s.reshape(32, 2, 4752, 2, 3).mean((1, 3)))
    F, neg = np.concatenate(F), np.concatenate(neg)
    q = (K.det(F[..., 1] / K.PER) * sharp).mean((2, 3)) / np.maximum(p, 1e-9)
    keep[n] = q
    g = cv2.GaussianBlur(F[..., 1] / K.PER, (0, 0), 1)
    big = np.repeat(np.repeat(on, 16, 0), 16, 1)
    under = np.zeros(g.shape, bool)
    under[:big.shape[0], :big.shape[1]] = (g < .7 * low[..., 1])[:big.shape[0], :big.shape[1]] & big
    pad = np.zeros(g.shape, bool)
    pad[:big.shape[0], :big.shape[1]] = big
    R[n] = {'kept_median': round(float(np.median(q[use])), 3), **{'under_%.1f_%%' % t: round(100 * float((q[use] < t).mean()), 2) for t in (.3, .6)},
            'under_0.7_of_least_%': round(100 * under.sum() / pad.sum(), 3),
            'master_px_with_a_channel_at_or_under_zero_on_animal': int(neg[pad].sum()), 'off_animal': int(neg[~pad].sum())}
    M[n] = under
    del F, g
lost = use & (kd < .3)
R['lost_blocks_kept_now'] = {'blocks': int(lost.sum()), 'quartiles': [round(float(v), 2) for v in np.percentile(keep['unclamped'][lost], (25, 50, 75))]}
new = use & (kd > .8) & (keep['unclamped'] < .5)
R['held_blocks_lost_now'] = int(new.sum())
np.savez(A_ / 'keptarm.npz', use=use, k=k, default=kd, unclamped=keep['unclamped'], on=on)
a, b = np.load(V.W / 'work' / 'hdr.npy', mmap_mode='r'), np.load(A_ / 'hdr.npy', mmap_mode='r')
ya, yb = np.concatenate([a[i:i + 256] @ V.LUM for i in range(0, 6336, 256)]), np.concatenate([b[i:i + 256] @ V.LUM for i in range(0, 6336, 256)])
body = cv2.morphologyEx((cv2.boxFilter((ya > 0).astype(np.float32), -1, (31, 31)) > .5).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((61, 61), np.uint8)) > 0
R['export'] = {'exact_black_on_animal': [int(((v <= 0) & body).sum()) for v in (ya, yb)], 'lit_off_animal_over_0.02_nits': [int(((v > .02) & ~body).sum()) for v in (ya, yb)],
               'brightest_off_animal_where_default_is_black': round(float(yb[~body & (ya <= 0)].max()), 3), 'lit_now_where_default_black_off_animal': int(((yb > .02) & (ya <= 0) & ~body).sum()),
               'light_on_animal_median': [round(float(np.median(v[body])), 3) for v in (ya, yb)]}


def pieces(w, score, least=6):
    n, lab, st, ce = cv2.connectedComponentsWithStats(w.astype(np.uint8), connectivity=8)
    o = [q for q in range(1, n) if st[q, 4] >= least]
    sc = {q: float(score[st[q, 1]:st[q, 1] + st[q, 3], st[q, 0]:st[q, 0] + st[q, 2]].sum()) for q in o}
    o.sort(key=lambda q: -sc[q])
    return {'pieces': len(o), 'pixels': int(st[o, 4].sum()) if o else 0, 'worst': [[int(ce[q][0]), int(ce[q][1]), int(st[q, 4]), round(sc[q], 1)] for q in o[:40]]}


h = np.zeros(ya.shape, np.float32)
for i in range(0, 6336, 256):
    s, t = np.asarray(a[i:i + 256]), np.asarray(b[i:i + 256])
    h[i:i + 256] = np.abs(s / np.maximum(s.sum(-1, keepdims=True), 1e-3) - t / np.maximum(t.sum(-1, keepdims=True), 1e-3)).max(-1)
bright = np.maximum(ya, yb)
R['colour'] = pieces((h > .15) & (bright > 5), h * np.log2(bright + 1))
R['dark'] = pieces((ya > .5) & (yb < ya / 4), np.log2((ya + .1) / (yb + .1)) * (ya > .5))
R['bright'] = pieces((yb > 1) & (yb > 4 * ya), np.log2((yb + .1) / (ya + .1)) * (yb > 1))
json.dump(R, open(OUT, 'w'), indent=1)
print(json.dumps(R)[:5000])
