"""qf-hotsites: the large patches off every path, does the picture get lighter there, and is it the ground key?

    python patches.py <changed.npz> <off avif> <floor avif> <on avif> <off master> <on master> <out json> <least px>

Patches are `changed.py`'s places (over 2 codes) of <least px> or more, off every path, on the animal, largest change over
10 codes. For each, over all its pixels: light (brightest channel, nits) off, floor build and on; share exactly black;
share of pixels lighter with the switch on; and the change of the linear master as a share of its brightest channel.
The floor build repairs sites but keeps the switched-off threshold: a patch made by the key must not change there.
Last line: exactly black pixels of the animal's box in each file, for the direction over the whole picture."""
import json
import pathlib
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import pairs

z = np.load(sys.argv[1])
A, F, B = (pairs.load(p).max(-1) for p in sys.argv[2:5])
least = int(sys.argv[8])
P = lambda v: (1023 * ((3424 / 4096 + 2413 / 128 * (v / 1e4) ** (2610 / 16384)) / (1 + 2392 / 128 * (v / 1e4) ** (2610 / 16384))) ** (2523 / 32))  # noqa: E731
a3, b3 = pairs.load(sys.argv[2]), pairs.load(sys.argv[4])
d = np.abs(P(a3) - P(b3)).max(-1) > 2.5
del a3, b3
lab, n = ndi.label(d, np.ones((3, 3)))
assert n == len(z['px']), (n, len(z['px']))
want = np.nonzero((z['codes'] > 10) & ~z['hit'] & (z['around'] >= .02) & (z['px'] >= least))[0]
want = want[np.argsort(-z['px'][want])]
box = ndi.find_objects(lab)
M = [tifffile.imread(p) for p in sys.argv[5:7]]
assert M[0].shape[:2] == A.shape == M[1].shape[:2], (M[0].shape, A.shape)
rows = []
for i in want:
    s = box[i]
    k = lab[s] == i + 1
    a, f, b = A[s][k], F[s][k], B[s][k]
    ma, mb = (m[s][k].astype(np.float64) for m in M)
    rel = np.abs(ma - mb).max(-1) / (np.abs(ma).max(-1) + 1e-4)
    rows.append(dict(x=int(z['x'][i]), y=int(z['y'][i]), px=int(k.sum()), off=round(float(np.median(a)), 3), floor=round(float(np.median(f)), 3),
                     on=round(float(np.median(b)), 3), black=[round(float((v == 0).mean()), 3) for v in (a, f, b)],
                     lighter_on=round(float((b > a).mean()), 3), lighter_floor=round(float((f > a).mean()), 3),
                     mean_change_on=round(float((b - a).mean()), 4), mean_change_floor=round(float((f - a).mean()), 4),
                     master_median=float('%.2g' % np.median(rel)), master_p99=float('%.2g' % np.percentile(rel, 99))))
q = lambda key: [round(float(v), 4) for v in np.percentile([r[key] for r in rows], [5, 50, 95])]        # noqa: E731
rec = dict(patches=len(rows), least_px=least, pixels=sum(r['px'] for r in rows),
           lighter_on=sum(r['mean_change_on'] > 0 for r in rows),
           p5_50_95={key: q(key) for key in ('off', 'floor', 'on', 'mean_change_on', 'mean_change_floor', 'master_median', 'master_p99')},
           black_pixels_whole_file=[int((v == 0).sum()) for v in (A, F, B)], rows=rows)
json.dump(rec, open(sys.argv[7], 'w', newline='\n'), indent=1)
print(json.dumps({k: v for k, v in rec.items() if k != 'rows'}, indent=1))
for r in rows[:12]:
    print(r)
