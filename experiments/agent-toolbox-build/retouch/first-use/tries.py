"""The tries of ../pass-lines-b.md, by calls of the bench. Not run before the lines and Gate 0 have the reader's word.

    python -B tries.py scarab|beetle S1|S2|S3|B1|B2|B3 PLACE.npz W.npy FINAL.tif OUT_FOLDER

First step, all tries: W, the look made again over the merge's own light, comes in inside A, eased in over 3 px from its rim: final + R * (W - final). Second step, but for S1 and S3: E is covered. Each is a step of `retouch` with its
mask, so another lane's steps can stand in the same file. `retouch` gets the sharp shot and never accept=, so an edge that it makes stops the try, and that is told.
Fixed here before any of them ran: the line of B2 and the patch of B3."""
import json
import pathlib
import sys

import numpy as np
import tifffile

import checks
from bench import field, retouch

LINE, PATCH = ((4465, 3208), (4508, 3272)), (58, -40)                           # B2, along the fibre; B3, (dx, dy) to the skin that is copied, dark and without a thread

animal, which, place, new, final, to = sys.argv[1:]
to = pathlib.Path(to)
to.mkdir(parents=True, exist_ok=True)
p, a, W = checks.Place(animal, place), tifffile.imread(final), np.load(new, mmap_mode='r')
E = p.edge(4 if which == 'S3' else 2)
x, y, w, h = p.box
W = np.array(W[y:y + h, x:x + w])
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
one = retouch(final, part('skin that the old fill took', p.R), by=retouch.given(W, "the merge's own light, through the same finish", at=(x, y), mark='chosen'),
              out=to / f'{animal}-{which}-1.tif', why='the old fill covered more than the thing', sharp=sharp)
print(one)
if which not in ('S1', 'S3'):
    how = dict(out=to / f'{animal}-{which}-2.tif', why='the crumb' if animal == 'scarab' else 'the fibre, and the hair at its end', sharp=sharp)
    if which == 'B3':
        dx, dy = PATCH
        far = np.roll(p.sixteen['final'], (-dy, -dx), (0, 1))
        one = retouch(one, part('the fibre', E), by=retouch.given(far, f'skin of this picture from {dx}, {dy} px away, named by hand', at=(x, y)), **how)
    else:
        one = retouch(one, whole(E), along=LINE if which == 'B2' else None, **how)
        dx, dy = one.steps[-1]['said']['source']
        i, j = np.nonzero(E > 0)
        print('px of the patch that were taken out of A:', int(p.A[i + dy, j + dx].sum()))
    print(one)
got = tifffile.imread(one.file)
v = a[cut].astype(np.float64)
print('the first step is final + R * (W - final), px off:', int((tifffile.imread(to / f'{animal}-{which}-1.tif')[cut] != np.rint(v + p.R[..., None] * (W - v)).astype(np.uint16)).any(-1).sum()), '; px outside A off:', int((got != a).any(-1).sum() - ((got != a).any(-1)[cut] & p.A).sum()))
(to / f'{animal}-{which}.json').write_text(json.dumps(dict(file=one.file, px=one.shares)), 'utf-8')
