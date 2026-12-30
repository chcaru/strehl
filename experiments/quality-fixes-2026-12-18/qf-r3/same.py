"""Where the restored merge and the file are one picture, no fill, grid piece, mend or disc has a part. No height and no eye.

    python -B same.py      every asked square of deck.json, over the box of its ticks grown by 3 px, and the two sides
                           at 2139,3067 with 2 px to each side of them. The input that must fail: place 5, which has a mend"""
import json

import states as t
from states import np, s


def off(x, y):
    """After the look, 100 px round x, y of the file: the most that any colour differs at each px, in steps of 255."""
    box = t.around(x, y)
    return np.abs(np.float32(t.look(t.restored(box), box)) - np.float32(s.shown(box))).max(-1) / 257


def told(what, d):
    print(what, '| px that differ', int((d > 0).sum()), 'of', d.size, '| the most, in steps', round(float(d.max()), 3), flush=True)
    return not d.any()


same = []
for c in json.loads((t.LOCAL / 'deck.json').read_text('utf-8'))['cards']:
    if c['group'] == 'asked' and c['kind'] != 'side':
        r = c['half'] + 3
        same.append((c['what'], told(f"{c['what']} {c['at']}", off(*c['at'])[50 - r:50 + r, 50 - r:50 + r])))
print('the same px for px:', sum(v for _, v in same), 'of', len(same), '; not:', [n for n, v in same if not v])
d = off(*t.CORNER)
told('top side at 2139,3067, 24 px', d[48:53, 50:74])
told('left side at 2137,3067, 24 px', d[50:74, 46:51])
told('must fail: place 5', off(*t.PLACES[5][:2])[36:64, 36:64])
