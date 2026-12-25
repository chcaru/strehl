"""The blind sheet: twelve places at native pixels, today's key against a cure, left and right by lot; and the crop pairs for the owner.

    python blind.py ARM SEED       crops/blind-ARM.png, the key to it in blind-key-ARM.txt ; crops/owner-SUBJECT.png

The places: the four worst of the dragonfly, the four worst of the Cyphogastra, and four drawn by lot from the other three subjects' worst places
and places of hair. 240 px each; under them the same pair with all codes times 3, since the loss is dark.
"""
import json
import pathlib
import sys

import numpy as np

import common as K
from lines import HAIRS
from measure import T

arm, seed = sys.argv[1], int(sys.argv[2])
Q = pathlib.Path(__file__).parent
rng = np.random.default_rng(seed)
r = json.loads((T / 'measure-on.json').read_text())
box = lambda w: (int(np.clip(w[0] - 88, 0, K.WD - 240)), int(np.clip(w[1] - 88, 0, K.HT - 240)))
at = [(s, *box(w)) for s in ('dragonfly', 'crossed') for w in r[s]['worst'][:4]]
pool = [(s, *box(w)) for s in ('sternocera', 'scarab') for w in r[s]['worst'][:4]] + [(s, *p) for s in ('sternocera', 'scarab', 'lanternfly') for p in HAIRS[s]]
at += [pool[i] for i in rng.choice(len(pool), 4, replace=False)]
at = [at[i] for i in rng.permutation(12)]
rows, key = [], []
for n in range(0, 12, 3):
    one, two = [], []
    for j, (s, x, y) in enumerate(at[n:n + 3]):
        a = ['on', arm]
        if rng.random() < .5:
            a.reverse()
        key.append('%2d: %s at %d,%d ; left %s, right %s' % (n + j + 1, s, x, y, *['the cure' if i == arm else "today's key" for i in a]))
        c = [K.crop8(s, i, x, y, 240) for i in a]
        one += [('%d left' % (n + j + 1), c[0]), ('%d right' % (n + j + 1), c[1])]
        two += [('%d left x3' % (n + j + 1), K.lift(c[0], 3)), ('%d right x3' % (n + j + 1), K.lift(c[1], 3))]
    rows += [one, two]
K.sheet(rows, Q / 'crops' / ('blind-%s.png' % arm))
(Q / ('blind-key-%s.txt' % arm)).write_text('\n'.join(key) + '\n', 'utf-8', newline='\n')
for s in K.SUBJ:
    w = (r[s]['worst'] or [(4350, 5750, 0)])[0]
    x, y = int(np.clip(w[0] - 168, 0, K.WD - 400)), int(np.clip(w[1] - 168, 0, K.HT - 400))
    K.sheet([[('%s, today, at %d,%d, 400 px' % (K.NAME[s], x, y), K.crop8(s, 'on', x, y, 400)), ('with the cure "%s"' % arm, K.crop8(s, arm, x, y, 400))]],
            Q / 'crops' / ('owner-%s.png' % s))
print('sheet written')
