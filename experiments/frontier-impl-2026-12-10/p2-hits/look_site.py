"""Lane p2-hits: print a repaired photosite's neighbourhood in every member of its group (raw DN over black).

    python -I look_site.py <stack> <frame name> <x> <y> [r=3]

<frame name> is one member (e.g. frame-000708.ARW); the group is the base group holding it (census frames.py
base_groups). Each member's (2 r + 1) square around the same sensor site (x, y) (active-area coordinates, which
strehl-raw and rawpy agree on), decoded with rawpy from a copy restored into scratch; the capture is only read.
Prints the A7CR sequence offset of each member so the scene point can be followed.
"""
import os
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
SCR = pathlib.Path('C:/strehl-scratch/impl/p2-hits')
os.environ['AUDIT_SCRATCH'] = str(SCR / 'tmp' / 'audit')
sys.path.insert(0, str(HERE.parents[1] / 'frontier-2026-12-10' / 'census'))
import frames  # noqa: E402

pos = [s for s in sys.argv[1:] if '=' not in s]
kv = dict(s.split('=', 1) for s in sys.argv[1:] if '=' in s)
stack, name, x, y = pos[0], pos[1], int(pos[2]), int(pos[3])
r = int(kv.get('r', 3))
g = next(g for g in frames.base_groups(stack).values() if name in g['files'])
np.set_printoptions(linewidth=200)
for mi, f in enumerate(g['files']):
    cfa, cl, colour, wb = frames.decode(stack, f, SCR / 'tmp' / 'look')
    w = cfa[y - r:y + r + 1, x - r:x + r + 1]
    print('member %d %s (sequence (sy, sx) %s)%s' % (mi, f, frames.SEQ[mi], '  <- the repaired frame' if f == name else ''))
    print(np.array2string(np.round(w).astype(int)))
    print('colours at the centre row:', ''.join(colour[y % 2, (x + d) % 2][0] for d in range(-r, r + 1)))
