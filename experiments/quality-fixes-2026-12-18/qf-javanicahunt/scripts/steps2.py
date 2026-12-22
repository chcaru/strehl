"""Of the stepped edges (steps.py), those on the animal and bright: median light within 40 px over 0.3 nits, brightest within 12 px over 30."""
import json
import pathlib
import sys

import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import view as V  # noqa: E402

a = np.load(V.W / 'work' / 'hdr.npy', mmap_mode='r')
R = json.load(open(sys.argv[1]))
out = {}
for k, p in R.items():
    g = []
    for x, y, n in p:
        b = np.asarray(a[max(y - 40, 0):y + 41, max(x - 40, 0):x + 41]) @ V.LUM
        c = np.asarray(a[max(y - 12, 0):y + 13, max(x - 12, 0):x + 13]) @ V.LUM
        if np.median(b) > .3 and c.max() > 30:
            g.append([x, y, n, round(float(c.max()))])
    out[k] = g
    print(k, len(g), 'on the animal and bright,', sum(q[2] >= 10 for q in g), 'with 10 px or more of stepped edge')
    print('  ', g[:24])
json.dump(out, open(sys.argv[2], 'w'))
