"""The tries of ../pass-lines-b.md, by calls of the bench. Not run before the lines and Gate 0 have the reader's word.

    python -B tries.py scarab|beetle S1|S2|S3|B1|B2|B3 PLACE.npz FINAL.tif OUT_FOLDER

First step, all tries: the merge's own light comes back in A, outside E. Second step, but for S1 and S3: E is covered. `retouch` gets the sharp shot and never accept=, so an edge that it makes stops the try, and that is told.
Fixed here before any of them ran: the line of B2 and the patch of B3."""
import json
import pathlib
import sys

import numpy as np
import tifffile

import checks
from bench import field, retouch

LINE, PATCH = ((4465, 3208), (4508, 3272)), None                                # B2, along the fibre; B3, (dx, dy) to the skin that is copied

animal, which, place, final, to = sys.argv[1:]
to = pathlib.Path(to)
to.mkdir(parents=True, exist_ok=True)
p, a = checks.Place(animal, place), tifffile.imread(final)
E = p.edge(4 if which == 'S3' else 2)
x, y, w, h = p.box
x += checks.FRAME[animal]
cut = np.s_[y:y + h, x:x + w]


def whole(m):
    out = np.zeros(a.shape[:2], np.float32)
    out[cut] = m
    return out


def part(name, m):
    """Light can be given for a named part alone, and a part must have joints, though nothing turns here."""
    i, j = np.argwhere(m > .5).mean(0)
    return field(final, name, whole(m), joints=[(x + j, y + i), (x + j + 5, y + i)])


sharp = a.copy()
sharp[cut] = np.where((p.one > 0).any(-1, keepdims=True), np.uint16(np.clip(p.one * 257 + .5, 0, 65535)), a[cut])
one = retouch(final, part('skin that the old fill took', np.where(p.A, 1 - E, 0)), by=retouch.given(p.sixteen['open'], "the merge's own light, through the same finish", at=(x, y), mark='chosen'),
              out=to / f'{animal}-{which}-1.tif', why='the old fill covered more than the thing', sharp=sharp)
print(one)
if which not in ('S1', 'S3'):
    how = dict(out=to / f'{animal}-{which}-2.tif', why='the crumb' if animal == 'scarab' else 'the fibre', sharp=sharp)
    if which == 'B3':
        dx, dy = PATCH
        one = retouch(one, part('the fibre', E), by=retouch.given(np.roll(p.sixteen['final'], (-dy, -dx), (0, 1)), f'skin of this picture from {dx}, {dy} px away, named by hand', at=(x, y)), **how)
    else:
        one = retouch(one, whole(E), along=LINE if which == 'B2' else None, **how)
        dx, dy = one.steps[-1]['said']['source']
        i, j = np.nonzero(E > 0)
        print('px of the patch that were taken out of A:', int(p.A[i + dy, j + dx].sum()))
    print(one)
(to / f'{animal}-{which}.json').write_text(json.dumps(dict(file=one.file, px=one.shares)), 'utf-8')
