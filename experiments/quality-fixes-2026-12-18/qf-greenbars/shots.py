"""shots.py MASTER.tiff WINDOW OUT.json BARS.json : the sharpest single shot of each bar's place, taken through the finish in the merge's stead. Is the bar still there?"""
import json, pathlib, sys
import numpy as np
here = pathlib.Path(__file__).resolve().parent; sys.path[:0] = [str(here.parents[2] / 'scripts'), str(here)]
from bench import *; from bars import find
from bench import pace; pace.BELOW_NORMAL = 0x20
master, place, out, bars = sys.argv[1:5]; t = through('black-jewel-beetle-b-deep', on=stack(master)); w = window(place); w = getattr(w, 'wide', w); x0, y0 = w.where(0, 0); h, wd = w.shape
b = [k for k in json.load(open(bars)) if 20 < k['x'] - x0 < wd - 20 and 20 < k['y'] - y0 < h - 20]; R = 2; sharp = np.zeros((len(b), len(w.numbers)))
for n in range(len(w.numbers)):
    p = w.planes[n]
    for i, k in enumerate(b): g = np.array(p[k['y'] - y0 - R:k['y'] - y0 + R + 1, k['x'] - x0 - R:k['x'] - x0 + R + 1, 1], np.float32); sharp[i, n] = (np.diff(g, axis=0) ** 2).sum() + (np.diff(g, axis=1) ** 2).sum()
    del p
lay = [(w, w.numbers[int(s.argmax())], (k['x'], k['y'], 14)) for k, s in zip(b, sharp)]; s = t.lay(*lay); print(s); r = 12; res = []
for k, l in zip(b, lay):
    said = []
    for v in (t, s): a = v.at(k['x'], k['y'], 2 * r); f = [q for q in find(a) if q['way'] == k['way'] and any(abs(x - r) <= 1 and abs(y - r) <= 1 for x, y in q['px'])]; e = a.astype(np.float32) / 257; e = e[..., 1] - (e[..., 0] + e[..., 2]) / 2; said += [len(f) > 0, round(float(e[r, r]), 1), a[r, r - 2:r + 3].tolist() if k['way'] == 'upright' else a[r - 2:r + 3, r].tolist()]
    res.append(dict(x=k['x'], y=k['y'], way=k['way'], plane=int(l[1]), picture=said[:3], shot=said[3:])); print(k['x'], k['y'], k['way'], 'plane', l[1], 'in the picture', said[:2], 'in the shot through the finish', said[3:5])
json.dump(res, open(out, 'w')); print('bars', len(b), '; the shot has a bar there', sum(q['shot'][0] for q in res), '; it is green there by 8', sum(q['shot'][1] >= 8 for q in res))
np.savez(out.replace('.json', '.npz'), picture=np.stack([t.at(k['x'], k['y'], 24) for k in b]), shot=np.stack([s.at(k['x'], k['y'], 24) for k in b]))
