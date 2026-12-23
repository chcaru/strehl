"""The schedule of coverage.py with lamps one could build: 8 to 64 fixed sectors, each on or off for a whole plane.

    python sectors.py OUT.json

stray: of the shell that is out of focus (more than 4 planes away) and would mirror a lit sector, the share still lit. loss: shell in focus whose sector is off (each sector that
serves under 3 % of a plane's sharp cells stays dark; those cells wait for the next plane, or stay as dark as the rest). Control: slopes dealt out at random over the depths.
near: how far from a plane a cell still counts as sharp, in planes of 24 units."""
import json
import sys

import numpy as np

from sources import ball
from shape import SCALE, mirror, surface

s = surface(8)
e = s['elytra']
r, z = mirror(s['n'])[e], (s['z'] / SCALE)[e]
rng = np.random.default_rng(2)
out = {}
for n in (13, 26, 52, 104, 400):
    t = ball(n)
    t = t[(t[:, 2] < np.cos(np.radians(14))) & (t[:, 2] > np.cos(np.radians(112)))]
    a = (r @ t.T).argmax(1)
    for name, k in (('shell', a), ('control', rng.permutation(a))):
        lit = tot = loss = ntot = on = 0
        P = np.arange(np.floor(np.percentile(z, .5)), np.ceil(np.percentile(z, 99.5)) + 1)
        for p in P:
            c = np.bincount(k[np.abs(z - p) <= 1], minlength=len(t))
            if c.sum() < 20:
                continue
            go = c > .03 * c.sum()
            far = np.abs(z - p) > 4
            tot += far.sum(); lit += go[k[far]].sum()
            loss += c[~go].sum(); ntot += c.sum(); on += go.sum()
        out['%d sectors, %s' % (len(t), name)] = dict(stray=lit / tot, loss=loss / ntot, sectors_on=on / len(P))
for k, v in out.items():
    print('%-26s' % k, {a: round(float(b), 3) for a, b in v.items()})
json.dump({k: {a: float(b) for a, b in v.items()} for k, v in out.items()}, open(sys.argv[1], 'w'), indent=1)
