"""The two tries of ../pass-lines-b.md on the green scarab, by calls of the bench. S2 and the beetle's three were struck by the reader after Gate 0.

    python -B tries.py S1|S3 PLACE.npz W.npy FINAL.tif OUT_FOLDER

One step: W, the look made again over the merge's own light, comes in inside A, eased in over 3 px from its rim: final + R * (W - final). It is a step of `retouch` with its mask, so another lane's steps can stand in the same file.
`retouch` gets the sharp shot and never accept=, so an edge that it makes stops the try, and that is told. Nothing is drawn anew. The step can carry one mark, 'chosen'; which px are drawn, as in the final, is told beside it from E."""
import json
import pathlib
import sys

import numpy as np
import tifffile

import checks
from bench import field, retouch

which, place, new, final, to = sys.argv[1:]
assert which in ('S1', 'S3')
to = pathlib.Path(to)
to.mkdir(parents=True, exist_ok=True)
p, a, W = checks.Place('scarab', place), tifffile.imread(final), np.load(new, mmap_mode='r')
checks.same_masks(p)
E = p.edge(4 if which == 'S3' else 2)
x, y, w, h = p.box
W = np.array(W[y:y + h, x:x + w])
x += checks.FRAME['scarab']
cut = np.s_[y:y + h, x:x + w]


def part(name, m):
    """Light can be given for a named part alone, and a part must have joints, though nothing turns here."""
    whole = np.zeros(a.shape[:2], np.float32)
    whole[cut] = m
    i, j = np.argwhere(m > .5).mean(0)
    return field(final, name, whole, joints=[(x + j, y + i), (x + j + 5, y + i)])


sharp = a.copy()
sharp[cut] = np.where((p.one > 0).any(-1, keepdims=True), np.uint16(np.clip(p.one * 257 + .5, 0, 65535)), a[cut])
one = retouch(final, part('skin that the old fill took', p.R), by=retouch.given(W, "the merge's own light, through the same finish", at=(x, y), mark='chosen'),
              out=to / f'scarab-{which}.tif', why='the old fill covered more than the thing', sharp=sharp)
print(one)
got, v = tifffile.imread(one.file), a[cut].astype(np.float64)
off = (got != a).any(-1)
print('final + R * (W - final), px off:', int((got[cut] != np.rint(v + p.R[..., None] * (W - v)).astype(np.uint16)).any(-1).sum()), '; px outside A off:', int(off.sum() - (off[cut] & p.A).sum()))
account = dict(file=one.file, drawn_as_in_the_final=int((p.A & (E > 0)).sum()), chosen_the_merges_own=int((p.A & (E == 0)).sum()), px_that_differ_from_the_final=int(off.sum()))
print(account)
(to / f'scarab-{which}.json').write_text(json.dumps(account), 'utf-8')
