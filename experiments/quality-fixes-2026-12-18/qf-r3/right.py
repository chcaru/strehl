"""Line 1.0: is the last state of a square the finished file px for px?

    python -B right.py              the six places, the four of line 2.1, the patch and the straight side, and the two
                                    inputs that must fail
    python -B right.py CARDS.json   the squares of the deck: a list of {"at": [x, y of the file]}"""
import json
import sys

import states as t
from states import np, s

FILE = t.both.of_the_file(t.W.FINAL, s.file.shape)                              # the TIFF itself, and not the lane's array
off = sum(int((FILE[i:i + 512] != s.file[i:i + 512]).any(-1).sum()) for i in range(0, len(FILE), 512))
print('the finished file and the kept array of it: px that differ', off, 'of', FILE.shape[0] * FILE.shape[1], flush=True)


def told(what, x, y, **how):
    box = t.around(x, y)
    a, b, w, h = box
    end = FILE[b + t.Y - t.BOX:b + t.Y + h + t.BOX, a - t.BOX:a + w + t.BOX]
    mine = t.last(box, **how)
    off = (mine != end).any(-1)
    most = round(float(np.abs(mine.astype(int) - end.astype(int)).max()) / 257, 2)
    print(what, (x, y), 'px off', int(off.sum()), 'of', off.size, '| most, steps', most, flush=True)
    return int(off.sum())


if len(sys.argv) > 1:
    some = json.loads(open(sys.argv[1], encoding='utf-8').read())
    bad = [p['at'] for p in some if told('card', *p['at'])]
    print('squares', len(some), 'missed', bad)
else:
    for k, (x, y, _) in t.PLACES.items():
        told(f'place {k}', x, y)
    for x, y in t.FOUR:
        told('line 2.1', x, y)
    told('patch', *t.PATCH)
    told('straight side', *t.CORNER)
    print('must fail:')
    told('place 4, the light moved by 1 px', *t.PLACES[4][:2], shift=1)
    told('place 5, its mend left out', *t.PLACES[5][:2], mends=False)
