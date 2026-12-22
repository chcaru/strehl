"""qf-hotsites: every frame's value at the listed sites and round them.

    python -X faulthandler series.py <capture folder> <tier> <sites json (x, y)> <out npz>

Saves a 7 x 7 box round every site in every frame (int16 DN over black), with the frames' plane, member, shutter and time."""
import json
import sys
import numpy as np
sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import hs

folder, tier, sites, out = sys.argv[1:5]
S = json.load(open(sites))
x, y = np.array([s['x'] for s in S]), np.array([s['y'] for s in S])
gs = [g for g in hs.groups(folder) if tier in ('all', g['tier'])]
names = [(g, m, f) for g in gs for m, f in enumerate(g['files'])]
dy, dx = np.mgrid[-3:4, -3:4]
yy, xx = np.clip(y[:, None, None] + dy, 0, hs.H - 1), np.clip(x[:, None, None] + dx, 0, hs.W - 1)
B = np.stack([a[yy, xx] for a in hs.frames(folder, [n[2] for n in names])])
np.savez_compressed(out, box=B, x=x, y=y, plane=[n[0]['ordinal'] for n in names], member=[n[1] for n in names],
                    shutter=[n[0]['shutter'] for n in names], ms=[n[0]['ms'] for n in names])
print(B.shape)
