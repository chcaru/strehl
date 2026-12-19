"""Review qf-review-veil, attack 1 (from the lane's own committed data, no render): the band read at the SAME absolute
positions in the fold and in every single frame.

    python -I abs_positions.py <lane cause-m1.json>

The lane's cause.py reads every array on the rebuilt fold's edges ("fixed"), each on its own baseline 100-150 master
px into the eye. The hunt's and the lane's headline compared the fold on its own edges with plane 47 on ITS own edges,
which are 5 plane px (10 master px) further into the eye: so the headline compares different places near the edge.
This prints, per distance from the fold's edge: the fold, the eye's sharp frames (median of 42-50), the darkest frame
and which one, and the spread over frames 21-48 (where a value that stays flat through 28 planes of focus is light
present in the scene, not spill that moves with focus).
"""
import json
import sys

import numpy as np

d = json.load(open(sys.argv[1]))
s = d['single']
fr = np.array(sorted(int(k) for k in s))
keys = ['-80', '-64', '-48', '-32', '-24', '-16', '-8']
A = np.array([[s[str(f)][k] for k in keys] for f in fr])
fold = np.array([d['fixed_rebuilt'][k] for k in keys])
eye = np.median(A[(fr >= 42) & (fr <= 50)], 0)
mid = A[(fr >= 21) & (fr <= 48)]
print('master px from the fold edge ', keys)
print('fold (rebuilt)               ', np.round(fold, 3).tolist())
print('eye frames 42-50, median     ', np.round(eye, 3).tolist())
print('fold minus eye frames        ', np.round(fold - eye, 3).tolist())
print('darkest frame, value         ', np.round(A.min(0), 3).tolist(), [int(fr[i]) for i in A.argmin(0)])
print('frames 21-48: min / max      ', np.round(mid.min(0), 3).tolist(), np.round(mid.max(0), 3).tolist())
print('frames 0-12: min / max       ', np.round(A[fr <= 12].min(0), 3).tolist(), np.round(A[fr <= 12].max(0), 3).tolist())
print('lane arm "eye frames at levels >= 2"', [d['arms']['eye planes at levels >= 2'][k] for k in keys])
print('fold edge (plane px)', d['rebuilt']['edge_x_median'])
