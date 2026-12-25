"""The made pits of the planted window (five floors beside a made glint, five under its haze): how the engine holds each floor's grain, today and with the form, against the plane that it was drawn over.
WIN=planted python madepits.py     strength / likeness of the fine grain within 14 px, planted.py's own measure (`tm`); a floor holds from 0.5 and 0.5 on."""
import json

import blocks as b
import numpy as np
import replay as r

P = [x for x in json.load(open(r.HOME / 'run/plant.json')) if x['kind'] != 'hair']
w0 = r.bench.Window(r.HOME / 'store/beetle').wide
run = lambda w, n: np.load(r.HOME / f'run/{w}/out/{n}.npy', mmap_mode='r')[..., 1]
A = {'no pit, today': run('beetle', 'my-rule'), 'no pit, form': run('beetle', 'v-Q3'), 'pit, today': run('planted', 'my-rule'), 'pit, form': run('planted', 'v-Q3'), 'pit, placebo': run('planted', 'v-placebo')}


def tm(v, q, m):
    f, g = b.fine(np.ascontiguousarray(v))[m], b.fine(np.ascontiguousarray(q))[m]
    return f.std() / g.std(), np.corrcoef(f, g)[0, 1]


yy, xx = np.ogrid[-40:40, -40:40]
held = dict.fromkeys(A, 0)
for x in P:
    i, j = x['floor']
    s, m = np.s_[i - 40:i + 40, j - 40:j + 40], np.hypot(yy, xx) < 14
    p = w0.planes[x['plane']][..., 1][s]
    t = {n: tm(v[s], p, m) for n, v in A.items()}
    for n in A:
        held[n] += min(t[n]) >= .5
    print('%-4s floor at plane %3d, light %3.0f |' % (x['kind'], x['plane'], p[m].mean()), '; '.join('%s %.2f/%.2f' % (n, *q) for n, q in t.items()))
print('hold, of %d:' % len(P), held)
