"""Lane expose-long: the glint place for the crops: the 384 px window (on a 64 px grid of the visible image) holding
the most clipped sites of B7's member-1 RAWs (results/clip-B7.json, from clip_count.py). The crop's centre is that
window's centre, read in the reference render's grid (B7's offset from B5 is a few pixels; crops.py places each
render by its own affine fit).

  python glint_place.py <clip-B7.json> <out.json>

(A first rule, the window with most pixels over the 1 s master's 99.995th green percentile, picked the bright
defocused pronotum, lane pair's "smooth" place, which holds no glint; it was not used.)
"""
import json
import pathlib
import sys

import numpy as np

d = json.loads(pathlib.Path(sys.argv[1]).read_text())
P = np.array([p for r in d['rows'] for p in r['clipped_yx']])
S = 384
best = []
for y in range(0, 6336 - S, 64):
    for x in range(0, 9504 - S, 64):
        n = int(((P[:, 0] >= y) & (P[:, 0] < y + S) & (P[:, 1] >= x) & (P[:, 1] < x + S)).sum())
        best.append((n, y, x))
best.sort(reverse=True)
n, y, x = best[0]
res = dict(clipped_total=len(P), in_window=n, window_yx=[y, x], centre_yx=[y + S // 2, x + S // 2],
           runners_up=best[1:6])
pathlib.Path(sys.argv[2]).write_text(json.dumps(res, indent=1) + '\n')
print(json.dumps(res))
