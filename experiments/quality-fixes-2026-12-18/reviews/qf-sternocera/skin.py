"""Question 1, the noise: does the full pass carry more noise than its thinned arms on dark SKIN too?   python skin.py DOSE.npz OUT.json ARM[ ARM ...]
Unshared power of an arm = its power less the part coherent with the witness (the other pass: other frames, so its noise is not shared). Classes: ground cells, then body cells by the witness's power in the
finest band (tenths). Ratio = arm over full, amplitude, median of cells. On textured skin the unshared part is mostly structure drawn differently, so only the faintest tenths speak of noise."""
import json
import sys

import numpy as np

z = np.load(sys.argv[1])
un = lambda x, p: np.maximum(p - np.maximum(x, 0) ** 2 / z['pW'], 0)      # noqa: E731
F = un(z['xF'], z['pF'])
b = z['ins'] == 1
e = np.percentile(z['pW'][b, 2], np.arange(0, 101, 10))
g = z['ins'] == 0
ref = np.median(F[g], 0)
cl = {'ground': g} | {'body, tenth %d' % (i + 1): b & (z['pW'][:, 2] >= e[i]) & (z['pW'][:, 2] < e[i + 1]) for i in (0, 1, 2, 4, 9)}
res = {}
for n, k in cl.items():
    r = {'cells': int(k.sum()), 'unshared amplitude of the full pass, ground = 1': np.sqrt(np.median(F[k], 0) / ref).round(2).tolist(), 'shared share of its power': np.median(1 - F[k] / z['pF'][k], 0).round(3).tolist()}
    for a in sys.argv[3:]:
        r['arm %s over full' % a] = np.sqrt(np.median(un(z['x' + a], z['p' + a])[k] / F[k], 0)).round(3).tolist()
    res[n] = r
    print(n, json.dumps(r))
json.dump(res, open(sys.argv[2], 'w'), indent=1)
