"""What the last clamp still writes where the form acts: the review's figure (`stillout.py`), by the engine's own map of it (`by-clamp-processor.u8`).
    python -B clamped.py <program's tag> <arm,arm> <window> ...
Inside 300 px from the cut edges, as the review had it, and in boxes round its places. Its own figures: scarab 0.125 (today 0.46), beetle 0.042 (0.23); 3950,3940 0.94 (0.95), 4500,4720 0.69 (0.98), 4371,4937 0.07 (0.92)."""
import sys

import numpy as np
from pic import CORNER, G, mask

GREEN = 4, 1, 2, 11                                                             # the greens' planes in the merge (SITE_LIFT_SLOTS)
# The review's boxes: x, y, width, height, master px. It counts every px under the least plane there, the engine's map only those far under: so this reads a little lower.
BOXES = {'scarab': {'3950,3940': (3942, 3928, 18, 22), '4500,4720': (4471, 4720, 24, 31), '4371,4937': (4362, 4926, 20, 18), '4290,4640': (4305, 4639, 10, 10), '4484,5320': (4485, 5301, 15, 22)},
         'beetle': {'4945,3577': (4937, 3569, 16, 16), '4587,3807': (4579, 3799, 16, 16)}, 'dragonfly': {}}


def px(bits, sites, first):
    h, w = bits.shape
    out = np.empty((2 * h, 2 * w), bool)
    for s, c in enumerate(GREEN):
        dx, dy, colour = sites[c]
        assert colour == 1
        out[dy::2, dx::2] = bits >> (first + s) & 1
    return np.rot90(out)


if __name__ == '__main__':
    import json
    tag, arms, *windows = sys.argv[1:]
    for w in windows:
        for arm in arms.split(','):
            d = G / 'folds' / f'{tag}-{w}-{arm}'
            head, m = json.load(open(d / 'fold.json')), mask(d.name)
            bits = np.fromfile(d / 'by-clamp-processor.u8', np.uint8).reshape(m.shape)
            acts = np.rot90((m > .5).repeat(2, 0).repeat(2, 1))
            now, was = (px(bits, head['sites'], f) for f in (0, 4))
            told = head['processor']['pits']
            whole = [(a & acts).sum() / acts.sum() for a in (now, was)]
            assert abs(whole[0] - told['written_by_clamp']) < 1e-9 and abs(whole[1] - told['written_by_clamp_today']) < 1e-9
            (X, Y), i = CORNER[w], (slice(300, -300),) * 2
            print('%s %s: whole window %.3f (today %.3f); inside %.3f (%.3f)' % (w, arm, *whole, *[(a & acts)[i].sum() / acts[i].sum() for a in (now, was)]), '| boxes:',
                  '; '.join('%s %.2f (%.2f), acts %.2f' % (n, *[a[y - Y:y - Y + high, x - X:x - X + wide].mean() for a in (now, was, acts)]) for n, (x, y, wide, high) in BOXES[w].items()))
