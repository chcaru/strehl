"""The refused floor's list (qf-pitfloor/scripts/costs.py): the hairs, streaks and sparks that a contrast floor cost. Four of its twelve real things lie in the dragonfly's kept window; the
others are on two subjects that no window is kept of.   python floorlist.py <program> <arm> ...
Its two figures: green light over 6 x 6 px, and that light over the darkest fifth of 20 x 20 px round it, less 1. The first arm is what the others are held against."""
import json
import sys

import numpy as np
from pic import G

LIST = {'94 wing patch': (7481, 2835, 394), '47 wing spark': (7238, 2818, 425), '127 mark': (6423, 2867, 272), '91 mark': (6298, 2893, 211)}      # lying master px, that lane's own `today`
who, *arms = sys.argv[1:]
rows = {}
for arm in arms:
    d = G / 'folds' / f'{who}-dragonfly-{arm}'
    a = json.load(open(d / 'fold.json'))
    w, h = a['size']
    at = [2 * v for v in json.load(open(G / 'judge/store/dragonfly/window.json'))['rect'][:2]]
    pic = np.empty((2 * h, 2 * w), np.float32)
    seen = np.zeros((2, 2), bool)
    for p, (dx, dy, c) in zip(np.fromfile(d / 'light-processor.f32', '<f4').reshape(-1, h, w), a['sites']):
        if c == 1:
            pic[dy::2, dx::2] = p
            seen[dy, dx] = True
    assert seen.all()
    for n, (x, y, _) in LIST.items():
        i, j = y - at[1], x - at[0]
        v = pic[i - 3:i + 3, j - 3:j + 3].mean()
        rows.setdefault(n, []).append((v, v / np.percentile(pic[i - 10:i + 10, j - 10:j + 10], 20) - 1))
print('%-14s that lane\'s today | %s' % ('', ' | '.join('%-24s' % a for a in arms)))
for n, r in rows.items():
    print('%-14s %17d | %s' % (n, LIST[n][2], ' | '.join('%5.0f (%.2f) %5.2f (%.2f)' % (v, v / r[0][0], s, s / r[0][1]) for v, s in r)))
